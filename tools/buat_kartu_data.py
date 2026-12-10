"""Bangkitkan data/kartu_data_D1.md (butir K1-K8) dari berkas yang diunduh.

  python tools/buat_kartu_data.py --tanggal-unduh YYYY-MM-DD
"""
import argparse
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import muat


def tabel(judul, baris):
    garis = ["| " + " | ".join(judul) + " |", "|" + "---|" * len(judul)]
    return garis + ["| " + " | ".join(str(x) for x in b) + " |" for b in baris]


def utama(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--data", type=Path, default=muat.AKAR / "data")
    a.add_argument("--tanggal-unduh", required=True, type=date.fromisoformat)
    arg = a.parse_args(argv)
    ds = muat.baca_konfigurasi()["dataset"]
    laman = ds["metadata_laman"]
    mentah = arg.data / "mentah"
    baris, fitur = muat.baca_fitur(mentah / ds["berkas_fitur"])
    raw = muat.ringkas_mentah(mentah / ds["berkas_mentah"])

    kelas = Counter(b["lab"] for b in baris)
    batch = Counter(b["batch"] for b in baris)
    hilang = sum(muat.ke_angka(b[k]) is None for b in baris for k in fitur)
    luar = 0
    for b in baris:
        for k in ("ace_conc", "eth_conc"):
            v = muat.ke_angka(b[k])
            luar += v is None or not 0 <= v <= 1
    exp_ganda = len(baris) - len({b["exp"] for b in baris})

    banding = [
        ("Sampel di features.csv", laman["jumlah_sampel"], len(baris)),
        ("Kolom fitur", laman["jumlah_fitur"], len(fitur)),
        ("Sampel di rawdata", laman["jumlah_sampel"], raw["jumlah_sampel"]),
        ("Baris rawdata (sampel x sensor)",
         laman["jumlah_sampel"] * laman["jumlah_sensor"], raw["baris"]),
        ("Titik per deret", laman["titik_per_deret"], raw["titik_per_deret"]),
    ]
    for nama, acuan, hitungan in (("Kelas", laman["kelas"], kelas),
                                  ("Batch", laman["batch"], batch)):
        for k in sorted(acuan.keys() | hitungan.keys()):
            banding.append((f"{nama} {k}", acuan.get(k, 0), hitungan.get(k, 0)))
    selisih = [b for b in banding if b[1] != b[2]]

    berkas = [(p.relative_to(mentah).as_posix(), p.stat().st_size, f"`{muat.sha256(p)}`")
              for p in sorted(mentah.rglob("*")) if p.is_file()]
    sedikit = min(kelas.values())
    jarang = ", ".join(sorted(k for k, n in kelas.items() if n == sedikit))

    t = ["# Kartu Data D1", "",
         "Dibangkitkan oleh `tools/buat_kartu_data.py`. Jangan diedit manual.", "",
         "## K1. Identitas", ""]
    t += tabel(["Butir", "Isi"], [
        ("Nama resmi", ds["nama"]), ("Tautan", ds["tautan"]), ("DOI", ds["doi"]),
        ("Lisensi", ds["lisensi"]), ("Donatur", ds["donatur"]),
        ("Tanggal unduh", arg.tanggal_unduh.isoformat())])
    t += ["", "## K2. Berkas", "", f"Jumlah berkas: {len(berkas)}", ""]
    t += tabel(["Berkas", "Ukuran (byte)", "SHA-256"], berkas)
    t += ["", "## K3. Jumlah terbaca (hitungan sendiri)", "",
          f"- `{ds['berkas_fitur']}`: {len(baris)} baris, satu baris per sampel.",
          f"- `{ds['berkas_mentah']}`: {raw['baris']} baris, {raw['jumlah_sampel']} sampel, "
          f"{raw['titik_per_deret']} titik per deret.",
          f"- Jumlah sensor per sampel: {raw['sensor_per_sampel']}; "
          f"pasangan sampel-sensor ganda: {raw['pasangan_ganda']}.",
          "", "## K4. Kolom", ""]
    t += tabel(["Kolom", "Satuan", "Peran"], [
        ("`S<j>_max`, `S<j>_r<k>_Alf`, `S<j>_r<k>_Ahf`",
         "tanpa satuan, turunan (R-R0)/R0", "masukan"),
        ("`lab`", "-", "target P1"),
        ("`batch`", "-", "pengenal kelompok"),
        ("`exp`", "-", "pengenal sampel"),
        ("`ace_conc`, `eth_conc`", "vol.%", "tidak dipakai: membocorkan target"),
        ("`gas`, `col`", "-", "tidak dipakai: membocorkan target")])
    t += ["", "## K5. Distribusi kelas", ""]
    t += tabel(["Kelas", "Jumlah"], sorted(kelas.items()))
    t += ["", f"Kelas paling jarang ({sedikit} sampel): {jarang}.",
          "", "## K6. Mutu data", "",
          f"- Nilai fitur hilang atau tidak berhingga: {hilang}",
          f"- Nilai hilang pada rawdata: {raw['nilai_hilang']}",
          f"- Konsentrasi di luar rentang 0-1 vol.%: {luar}",
          f"- Nomor `exp` ganda: {exp_ganda}",
          "- Baris dibuang: 0. Skrip ini hanya menghitung, tidak membuang baris.",
          "", "## K7. Variabel pengelompokan", "",
          "Satuan pembagian adalah `batch`. Sampel dalam satu batch berbagi kondisi hari "
          "pengukuran, sehingga pembagian acak akan membocorkan kondisi itu ke data uji.", ""]
    t += tabel(["Batch", "Jumlah"], sorted(batch.items()))
    t += ["", "## K8. Selisih terhadap laman UCI", "",
          f"Laman diperiksa pada {laman['diperiksa_pada']}. "
          f"{len(banding)} besaran dibandingkan, {len(selisih)} berbeda.", ""]
    t += tabel(["Besaran", "Laman", "Hitungan", "Selisih"],
               [(n, x, y, y - x) for n, x, y in banding])
    if selisih:
        t += ["", "**[PERLU VERIFIKASI]** Jelaskan penyebab setiap selisih di atas."]

    keluar = arg.data / "kartu_data_D1.md"
    keluar.write_text("\n".join(t) + "\n", encoding="utf-8", newline="\n")
    print(f"Kartu data ditulis ke {keluar}; {len(selisih)} selisih terhadap laman.")
    return 0


if __name__ == "__main__":
    sys.exit(utama())
