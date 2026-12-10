"""Kuantisasi int8 simetris satu skala, dan simulasi inferensi papan di Python.

simulasi_int8() harus mengikuti firmware/src/inferensi.rs operasi demi operasi:
seluruhnya f32, penjumlahan berurutan dari fitur ke-0.
"""
import numpy as np

F32 = np.float32


def kuantisasi(bobot):
    skala = F32(np.abs(bobot).max() / 127)
    q = np.clip(np.rint(bobot / np.float64(skala)), -127, 127).astype(np.int8)
    return q, skala


def skor_python(model, X):
    """Acuan Python sebelum kuantisasi."""
    z = (np.asarray(X, dtype=np.float64) - model["rerata"]) / model["skala"]
    return z @ model["bobot"].T + model["bias"]


def simulasi_int8(model, X):
    q, s = kuantisasi(model["bobot"])
    rerata, skala, bias = (model[k].astype(F32) for k in ("rerata", "skala", "bias"))
    z = (np.asarray(X, dtype=F32) - rerata) / skala
    hasil = np.empty((len(z), len(q)), dtype=F32)
    for k in range(len(q)):
        # add.accumulate menjumlah berurutan; np.sum memakai urutan berpasangan.
        jumlah = np.add.accumulate(q[k].astype(F32) * z, axis=1, dtype=F32)[:, -1]
        hasil[:, k] = bias[k] + s * jumlah
    return hasil


def peluang(skor):
    e = np.asarray(skor, dtype=np.float64)
    e = np.exp(e - e.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)
