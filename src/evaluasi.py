"""Metrik P1. Rata-rata makro hanya atas kelas yang HADIR di data uji (Bagian 6.2.1)."""
import numpy as np


def matriks_kerancuan(acuan, prediksi, kelas):
    """Baris = kelas acuan, kolom = kelas prediksi."""
    idx = {k: i for i, k in enumerate(kelas)}
    m = np.zeros((len(kelas), len(kelas)), dtype=int)
    for a, p in zip(acuan, prediksi):
        m[idx[a], idx[p]] += 1
    return m


def hitung_metrik(acuan, prediksi, kelas):
    m = matriks_kerancuan(acuan, prediksi, kelas)
    benar, n_acuan, n_prediksi = np.diag(m), m.sum(axis=1), m.sum(axis=0)
    hadir = n_acuan > 0
    recall = np.divide(benar, n_acuan, out=np.zeros(len(kelas)), where=hadir)
    presisi = np.divide(benar, n_prediksi, out=np.zeros(len(kelas)), where=n_prediksi > 0)
    f1 = 2 * benar / np.maximum(n_acuan + n_prediksi, 1)
    return {
        "macro_f1": float(f1[hadir].mean()),
        "balanced_accuracy": float(recall[hadir].mean()),
        "akurasi": float(benar.sum() / m.sum()),
        "kelas_hadir": int(hadir.sum()),
        "per_kelas": {k: {"presisi": float(presisi[i]), "recall": float(recall[i]),
                          "f1": float(f1[i]), "jumlah": int(n_acuan[i])}
                      for i, k in enumerate(kelas) if hadir[i]},
    }
