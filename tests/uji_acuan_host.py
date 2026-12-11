"""Kompilasi inferensi firmware untuk LAPTOP, jalankan atas semua vektor acuan,
tulis hasil/uji_acuan_host.csv, lalu bandingkan dengan Python.

  .venv\\Scripts\\python tests\\uji_acuan_host.py

Hanya untuk Windows x86-64. Ini bukan bukti pengujian di ESP32-S3.
"""
import csv
import ctypes
import subprocess
import sys
from pathlib import Path

import numpy as np

AKAR = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(AKAR / "src"), str(AKAR / "tools")]
import bandingkan_acuan


def utama():
    folder = AKAR / "firmware/target/uji_host"
    folder.mkdir(parents=True, exist_ok=True)
    dll = folder / "uji_acuan_host.dll"
    subprocess.run(
        ["rustc", "--edition", "2021", "--crate-type", "cdylib",
         "-C", "opt-level=2", "-C", "panic=abort", "-C", "linker=rust-lld",
         "-C", "link-arg=/NOENTRY", "-C", "link-arg=/NODEFAULTLIB",
         "-o", str(dll), str(AKAR / "tests/uji_acuan_host.rs")],
        check=True, cwd=AKAR / "firmware")  # memakai rust-toolchain.toml di sana

    with open(AKAR / "hasil/vektor_acuan.csv", encoding="utf-8") as f:
        pembaca = csv.DictReader(f)
        n_kelas = sum(k.startswith("int8_") for k in pembaca.fieldnames)
        n_vektor = sum(1 for _ in pembaca)
    fungsi = ctypes.CDLL(str(dll)).uji_vektor
    fungsi.argtypes = [ctypes.c_size_t, ctypes.POINTER(ctypes.c_float)]
    fungsi.restype = ctypes.c_int32

    keluar = AKAR / "hasil/uji_acuan_host.csv"
    skor = (ctypes.c_float * n_kelas)()
    with open(keluar, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["idx", "label_idx", *(f"s{k}" for k in range(n_kelas))])
        for i in range(n_vektor):
            label = fungsi(i, skor)
            if label < 0:
                sys.exit(f"GAGAL: vektor {i} tidak ada di vektor_acuan.rs")
            w.writerow([i, label, *(np.format_float_scientific(np.float32(s), unique=True)
                                    for s in skor)])
    if fungsi(n_vektor, skor) != -1:
        sys.exit("GAGAL: vektor_acuan.rs berisi lebih banyak vektor daripada CSV.")
    return bandingkan_acuan.utama(keluar)


if __name__ == "__main__":
    sys.exit(utama())
