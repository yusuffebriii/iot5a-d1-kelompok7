"""Pelatihan P1 dengan validasi silang bersarang menurut batch.

Lingkar luar : lipatan dari hasil/manifes_uji.json, untuk menilai.
Lingkar dalam: satu batch latih bergantian menjadi validasi, untuk menyetel.

  .venv\\Scripts\\python src\\latih.py [--hasil FOLDER]
"""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import argparse
import csv
import itertools
import json
import platform
import sys
import warnings
from collections import Counter
from importlib.metadata import distributions
from pathlib import Path

import numpy as np
from sklearn.exceptions import ConvergenceWarning

import muat
from evaluasi import hitung_metrik, matriks_kerancuan
from praproses import buat_model, perkiraan_byte

METRIK = ("macro_f1", "balanced_accuracy", "akurasi")


def muat_data():
    """Muat data dan manifes; berhenti bila salah satu berubah sejak dibekukan."""
    cfg = muat.baca_konfigurasi()
    p_manifes = muat.AKAR / "hasil/manifes_uji.json"
    tercatat = (muat.AKAR / "hasil/manifes_uji.json.sha256").read_text().split()[0]
    if muat.sha256(p_manifes) != tercatat:
        sys.exit("BERHENTI: manifes_uji.json berubah sejak dibekukan.")
    manifes = json.loads(p_manifes.read_text(encoding="utf-8"))
    p_fitur = muat.AKAR / "data/mentah" / cfg["dataset"]["berkas_fitur"]
    if muat.sha256(p_fitur) != manifes["sha256_fitur"]:
        sys.exit("BERHENTI: features.csv berbeda dari yang dipakai manifes.")
    baris, fitur = muat.baca_fitur(p_fitur)
    X = np.array([[float(b[k]) for k in fitur] for b in baris])
    y = np.array([b["lab"] for b in baris])
    batch = np.array([b["batch"] for b in baris])
    exp = np.array([int(b["exp"]) for b in baris])
    return cfg, manifes, X, y, batch, exp


def kombinasi(ruang):
    return [dict(zip(ruang, v)) for v in itertools.product(*ruang.values())]


def latih_satu(nama, hiper, cfg, X, y, catatan):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        model = buat_model(nama, hiper, cfg).fit(X, y)
    catatan["pelatihan"] += 1
    catatan["tidak_konvergen"] += any(issubclass(x.category, ConvergenceWarning) for x in w)
    return model


def setel(nama, cfg, X, y, batch, kelas, catatan):
    """Pilih hiperparameter hanya dari data latih luar. Bila seri, yang pertama menang;
    daftar di konfigurasi diurutkan dari regularisasi terkuat."""
    terbaik = (-1.0, None)
    for hiper in kombinasi(cfg["model"][nama]):
        skor = []
        for b in sorted(set(batch)):
            val = batch == b
            m = latih_satu(nama, hiper, cfg, X[~val], y[~val], catatan)
            skor.append(hitung_metrik(y[val], m.predict(X[val]), kelas)["macro_f1"])
        if np.mean(skor) > terbaik[0] + 1e-12:
            terbaik = (float(np.mean(skor)), hiper)
    return terbaik


def tulis_csv(path, judul, baris):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(judul)
        w.writerows(baris)


def utama():
    a = argparse.ArgumentParser()
    a.add_argument("--hasil", type=Path, default=muat.AKAR / "hasil")
    arg = a.parse_args()
    arg.hasil.mkdir(parents=True, exist_ok=True)
    dasar, manifes, X, y, batch, exp = muat_data()
    cfg = {**dasar["pelatihan"], "seed": dasar["seed"]}
    kelas = sorted(set(y))
    anggaran = dasar["anggaran_papan"]["bobot_maks_byte"]

    keluar = {"tugas": "P1", "protokol": manifes["protokol"], "seed": cfg["seed"],
              "sha256_manifes": muat.sha256(muat.AKAR / "hasil/manifes_uji.json"),
              "sha256_fitur": manifes["sha256_fitur"], "kelas": kelas, "model": {}}
    skor_csv, prediksi_csv, kerancuan_csv = [], [], []

    for nama in ["tebak_mayoritas", *cfg["model"]]:
        catatan = {"pelatihan": 0, "tidak_konvergen": 0}
        lipatan, semua = [], {}
        for l in manifes["lipatan"]:
            uji = np.isin(exp, l["exp_uji"])
            if set(batch[uji]) & set(batch[~uji]) or uji.sum() != l["jumlah_uji"]:
                sys.exit(f"BERHENTI: lipatan {l['lipatan']} tidak sesuai manifes.")
            info = {"lipatan": l["lipatan"], "batch_uji": l["batch_uji"]}
            if nama == "tebak_mayoritas":
                hitung = Counter(y[~uji])
                tebakan = min(k for k in hitung if hitung[k] == max(hitung.values()))
                pred = np.full(uji.sum(), tebakan)
            else:
                skor_dalam, hiper = setel(nama, cfg, X[~uji], y[~uji], batch[~uji],
                                          kelas, catatan)
                ukuran = perkiraan_byte(nama, hiper, X.shape[1], len(kelas))
                if ukuran > anggaran:
                    sys.exit(f"BERHENTI: {nama} {ukuran} byte melampaui anggaran {anggaran}.")
                pred = latih_satu(nama, hiper, cfg, X[~uji], y[~uji], catatan).predict(X[uji])
                info |= {"hiperparameter": hiper, "macro_f1_dalam": skor_dalam,
                         "perkiraan_byte": ukuran}
            m = hitung_metrik(y[uji], pred, kelas)
            lipatan.append(info | m)
            skor_csv.append([nama, l["lipatan"], l["batch_uji"], int(uji.sum()),
                             m["kelas_hadir"], *(f"{m[k]:.6f}" for k in METRIK)])
            for e, p in zip(exp[uji], pred):
                semua[int(e)] = str(p)
            print(f"{nama:17s} {l['batch_uji']:16s} F1={m['macro_f1']:.3f} "
                  f"BA={m['balanced_accuracy']:.3f} {info.get('hiperparameter', '')}")
        pred_semua = [semua[int(e)] for e in exp]
        keluar["model"][nama] = {
            "ringkasan": {k: {"rerata": float(np.mean([x[k] for x in lipatan])),
                              "simpangan_baku": float(np.std([x[k] for x in lipatan], ddof=1))}
                          for k in METRIK},
            "gabungan_58_prediksi_uji": hitung_metrik(y, pred_semua, kelas),
            "catatan_pelatihan": catatan, "lipatan": lipatan}
        for e, b, a_, p in zip(exp, batch, y, pred_semua):
            prediksi_csv.append([nama, int(e), b, a_, p, int(a_ == p)])
        for k, r in zip(kelas, matriks_kerancuan(y, pred_semua, kelas)):
            kerancuan_csv.append([nama, k, *map(int, r)])

    (arg.hasil / "metrik_P1.json").write_text(json.dumps(keluar, indent=2) + "\n",
                                              encoding="utf-8", newline="\n")
    tulis_csv(arg.hasil / "skor_per_lipatan.csv",
              ["model", "lipatan", "batch_uji", "jumlah_uji", "kelas_hadir", *METRIK], skor_csv)
    tulis_csv(arg.hasil / "prediksi_uji.csv",
              ["model", "exp", "batch", "acuan", "prediksi", "benar"], prediksi_csv)
    tulis_csv(arg.hasil / "matriks_kerancuan.csv", ["model", "acuan", *kelas], kerancuan_csv)
    pustaka = sorted({f"{d.metadata['Name']}=={d.version}" for d in distributions()})
    (arg.hasil / "lingkungan.txt").write_text(
        "\n".join([f"Python {platform.python_version()}", platform.platform(), *pustaka]) + "\n",
        encoding="utf-8", newline="\n")


if __name__ == "__main__":
    utama()
