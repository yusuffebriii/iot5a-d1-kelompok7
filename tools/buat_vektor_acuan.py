"""Buat 100 vektor acuan: 58 sampel asli D1 dan 42 vektor SINTETIS.

Vektor sintetis hanya untuk membandingkan keluaran, bukan untuk menghitung akurasi.
Keluaran: hasil/vektor_acuan.csv dan firmware/src/vektor_acuan.rs
"""
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"),
                str(Path(__file__).resolve().parent)]
import latih
import muat
from ekspor_bobot import baca_model, f32, larik
from kuantisasi import simulasi_int8, skor_python


def utama():
    cfg, _, X, y, batch, exp = latih.muat_data()
    m, _ = baca_model()
    total = cfg["model_papan"]["jumlah_vektor"]
    sumber = [(f"exp{e}", "asli-uji" if b == m["batch_ditahan"] else "asli-latih", k)
              for e, b, k in zip(exp, batch, y)]
    tambahan = [("semua_minimum", X.min(axis=0)), ("semua_maksimum", X.max(axis=0)),
                ("semua_nol", np.zeros(X.shape[1])), ("rerata_latih", m["rerata"])]
    acak = np.random.default_rng(cfg["seed"])
    while len(X) + len(tambahan) < total:
        i, j = acak.choice(len(X), 2, replace=False)
        w = acak.uniform()
        tambahan.append((f"campuran_exp{exp[i]}_exp{exp[j]}", w * X[i] + (1 - w) * X[j]))
    sumber += [(n, "sintetis", "") for n, _ in tambahan]
    V = np.vstack([X, [v for _, v in tambahan]]).astype(np.float32)

    a, s = skor_python(m, V), simulasi_int8(m, V)
    kelas = m["kelas"]
    judul = ["idx", "sumber", "jenis", "label_acuan", "label_python", "label_int8",
             *(f"py_{k}" for k in kelas), *(f"int8_{k}" for k in kelas), *m["fitur"]]
    latih.tulis_csv(muat.AKAR / "hasil/vektor_acuan.csv", judul, [
        [i, *sumber[i], kelas[a[i].argmax()], kelas[s[i].argmax()],
         *map(repr, map(float, a[i])), *map(f32, s[i]), *map(f32, V[i])]
        for i in range(total)])
    isi = "".join("[\n" + larik(map(f32, v)) + "],\n" for v in V)
    (muat.AKAR / "firmware/src/vektor_acuan.rs").write_text(
        "// DIBANGKITKAN OLEH tools/buat_vektor_acuan.py -- JANGAN DIEDIT MANUAL.\n"
        "// Indeks 0-57 sampel asli D1, 58-99 vektor SINTETIS.\n"
        f"pub static VEKTOR_UJI: [[f32; {V.shape[1]}]; {total}] = [\n{isi}];\n",
        encoding="utf-8", newline="\n")
    jenis = [x[1] for x in sumber]
    print({k: jenis.count(k) for k in sorted(set(jenis))})


if __name__ == "__main__":
    utama()
