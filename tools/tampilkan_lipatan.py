"""Tampilkan Macro-F1 per batch uji dari hasil/skor_per_lipatan.csv (untuk demo)."""
import csv
import statistics as st
from pathlib import Path

MODEL = (("tebak_mayoritas", "mayoritas"), ("regresi_logistik", "reg.logistik"),
         ("mlp_kecil", "MLP"))
baris = list(csv.DictReader(open(Path(__file__).resolve().parents[1] / "hasil/skor_per_lipatan.csv",
                                 encoding="utf-8")))
print(f"{'batch uji':17s}" + "".join(f"{n:>14s}" for _, n in MODEL))
for lipatan in sorted({r["lipatan"] for r in baris}):
    s = {r["model"]: r for r in baris if r["lipatan"] == lipatan}
    print(f"{s['regresi_logistik']['batch_uji']:17s}"
          + "".join(f"{float(s[m]['macro_f1']):14.3f}" for m, _ in MODEL))
print(f"{'rata-rata':17s}" + "".join(
    f"{st.mean(float(r['macro_f1']) for r in baris if r['model'] == m):14.3f}" for m, _ in MODEL))
