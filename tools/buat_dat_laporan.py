"""Tulis berkas data gambar laporan (dok/dat/*.dat) dari berkas di hasil/.

Gambar dibangkitkan gnuplot dari berkas ini; skrip .gp tidak memuat angka hasil.
  .venv\\Scripts\\python tools\\buat_dat_laporan.py
"""
import csv
from pathlib import Path

AKAR = Path(__file__).resolve().parents[1]
DAT = AKAR / "dok" / "dat"
MODEL = ("tebak_mayoritas", "regresi_logistik", "mlp_kecil")


def skor_per_lipatan():
    with open(AKAR / "hasil/skor_per_lipatan.csv", encoding="utf-8") as f:
        baris = list(csv.DictReader(f))
    isi = ["# sumber: hasil/skor_per_lipatan.csv",
           "# lipatan batch_uji macro_f1_mayoritas macro_f1_reglog macro_f1_mlp"]
    for lip in sorted({r["lipatan"] for r in baris}, key=int):
        s = {r["model"]: r for r in baris if r["lipatan"] == lip}
        isi.append(f"{lip} {s[MODEL[1]]['batch_uji']} "
                   + " ".join(s[m]["macro_f1"] for m in MODEL))
    return "skor_per_lipatan.dat", isi


def waktu_inferensi_cdf():
    with open(AKAR / "hasil/waktu_inferensi.csv", encoding="utf-8") as f:
        us = sorted(int(r["waktu_us"]) for r in csv.DictReader(f))
    isi = ["# sumber: hasil/waktu_inferensi.csv",
           "# waktu_us proporsi_kumulatif (CDF empiris)"]
    isi += [f"{t} {(i + 1) / len(us):.6f}" for i, t in enumerate(us)]
    return "waktu_inferensi_cdf.dat", isi


def matriks_kerancuan_reglog():
    with open(AKAR / "hasil/matriks_kerancuan.csv", encoding="utf-8") as f:
        r = csv.reader(f)
        kepala = next(r)
        baris = [b for b in r if b[0] == "regresi_logistik"]
    kelas = kepala[2:]
    isi = ["# sumber: hasil/matriks_kerancuan.csv (regresi_logistik, gabungan 5 lipatan luar)",
           "# baris=acuan, kolom=prediksi; urutan kelas: " + " ".join(kelas)]
    isi += [" ".join(b[2:]) for b in baris]
    (DAT / "kelas_kerancuan.txt").write_text("\n".join(kelas) + "\n", encoding="utf-8", newline="\n")
    return "matriks_kerancuan_reglog.dat", isi


def waktu_inferensi_histogram(lebar=10):
    with open(AKAR / "hasil/waktu_inferensi.csv", encoding="utf-8") as f:
        us = [int(r["waktu_us"]) for r in csv.DictReader(f)]
    hit = {}
    for t in us:
        k = (t // lebar) * lebar
        hit[k] = hit.get(k, 0) + 1
    isi = ["# sumber: hasil/waktu_inferensi.csv",
           f"# awal_kelas_us jumlah (lebar kelas {lebar} us)"]
    isi += [f"{k} {hit[k]}" for k in sorted(hit)]
    return "waktu_inferensi_histogram.dat", isi


def i2_kumulatif():
    import re
    pola = re.compile(r"^HITUNG uptime_s=(\d+) inference=(\d+)/(\d+)/(\d+) .*health=(\d+)/(\d+)/(\d+)")
    baris = []
    for teks in (AKAR / "hasil/i2/log_serial_i2.log").read_text(encoding="utf-8", errors="replace").splitlines():
        m = pola.match(teks.strip())
        if m:
            baris.append([int(x) for x in m.groups()])
    a = baris[0]
    isi = ["# sumber: hasil/i2/log_serial_i2.log (baris HITUNG, selisih terhadap baris pertama)",
           "# menit inference_antre inference_puback inference_gagal health_antre health_puback"]
    for b in baris:
        isi.append(f"{(b[0]-a[0])/60:.2f} {b[1]-a[1]} {b[2]-a[2]} {b[3]-a[3]} {b[4]-a[4]} {b[5]-a[5]}")
    return "i2_kumulatif.dat", isi


def kesetaraan_skor():
    with open(AKAR / "hasil/vektor_acuan.csv", encoding="utf-8") as f:
        py = {r["idx"]: r for r in csv.DictReader(f)}
    with open(AKAR / "hasil/uji_acuan_papan.csv", encoding="utf-8") as f:
        papan = list(csv.DictReader(f))
    kolom_py = [k for k in next(iter(py.values())) if k.startswith("py_")]
    isi = ["# sumber: hasil/vektor_acuan.csv (Python float) dan hasil/uji_acuan_papan.csv (papan)",
           "# skor_python skor_papan (100 vektor x 12 kelas)"]
    for r in papan:
        for j, k in enumerate(kolom_py):
            isi.append(f"{float(py[r['idx']][k]):.6f} {float(r[f's{j}']):.6f}")
    return "kesetaraan_skor.dat", isi


def ota_unduh():
    import re
    log = (AKAR / "hasil/ota/log_serial_I3_I4.log").read_text(encoding="utf-8", errors="replace").splitlines()
    kampanye, mulai, cur = [], None, None
    for t in log:
        m = re.match(r"I \((\d+)\) .*OTA: OFFERED > DOWNLOADING", t)
        if m:
            mulai, cur = int(m.group(1)), [(0.0, 0)]
            continue
        m = re.match(r"I \((\d+)\) .*OTA: (\d+)/(\d+) potongan diterima", t)
        if m and cur is not None:
            cur.append(((int(m.group(1)) - mulai) / 1000, int(m.group(2))))
            if m.group(2) == m.group(3):
                if int(m.group(3)) > 100:
                    kampanye.append(cur)
                cur = None
    isi = ["# sumber: hasil/ota/log_serial_I3_I4.log",
           "# detik_sejak_DOWNLOADING potongan_diterima; blok 0 = I3 (1.1.0), blok 1 = I4 (1.2.0-failtest)"]
    for i, k in enumerate(kampanye):
        if i:
            isi += ["", ""]
        isi += [f"{d:.2f} {n}" for d, n in k]
    return "ota_unduh.dat", isi


if __name__ == "__main__":
    DAT.mkdir(parents=True, exist_ok=True)
    for nama, isi in (skor_per_lipatan(), waktu_inferensi_cdf(), matriks_kerancuan_reglog(),
                      waktu_inferensi_histogram(), i2_kumulatif(), kesetaraan_skor(), ota_unduh()):
        (DAT / nama).write_text("\n".join(isi) + "\n", encoding="utf-8", newline="\n")
        print(f"dok/dat/{nama}: {len(isi) - 2} baris")
