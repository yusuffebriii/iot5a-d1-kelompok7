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


if __name__ == "__main__":
    DAT.mkdir(parents=True, exist_ok=True)
    for nama, isi in (skor_per_lipatan(), waktu_inferensi_cdf()):
        (DAT / nama).write_text("\n".join(isi) + "\n", encoding="utf-8", newline="\n")
        print(f"dok/dat/{nama}: {len(isi) - 2} baris")
