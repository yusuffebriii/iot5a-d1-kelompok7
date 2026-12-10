"""Bandingkan keluaran Rust dengan Python memakai ambang di konfigurasi.

  python tools/bandingkan_acuan.py hasil/uji_acuan_host.csv    (Rust di laptop)
  python tools/bandingkan_acuan.py hasil/uji_acuan_papan.csv   (Rust di ESP32-S3)

Masukan: CSV dengan kolom idx,label_idx,s0..s11 dan 100 baris.
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import muat
from kuantisasi import peluang


def utama(path):
    path = Path(path)
    with open(muat.AKAR / "hasil/vektor_acuan.csv", encoding="utf-8") as f:
        acuan = list(csv.DictReader(f))
    with open(path, encoding="utf-8") as f:
        uji = list(csv.DictReader(f))
    if [int(u["idx"]) for u in uji] != list(range(len(acuan))):
        sys.exit(f"GAGAL: {path.name} harus berisi idx 0-{len(acuan) - 1} berurutan.")
    kelas = [k[3:] for k in acuan[0] if k.startswith("py_")]
    py = np.array([[float(a[f"py_{k}"]) for k in kelas] for a in acuan])
    sim = np.array([[float(a[f"int8_{k}"]) for k in kelas] for a in acuan])
    r = np.array([[float(u[f"s{i}"]) for i in range(len(kelas))] for u in uji])
    label = np.array([int(u["label_idx"]) for u in uji])
    if not np.isfinite(r).all():
        sys.exit("GAGAL: ada skor yang tidak berhingga.")

    asli = np.array([a["jenis"] != "sintetis" for a in acuan])
    beda = label != py.argmax(axis=1)
    d_py, d_sim = np.abs(peluang(r) - peluang(py)), np.abs(peluang(r) - peluang(sim))
    g = muat.baca_konfigurasi()["model_papan"]["ambang"]
    hasil = {
        "berkas": path.name,
        "vs_python_f32": {"selisih_peluang_maks": float(d_py.max()),
                          "selisih_peluang_rerata": float(d_py.mean()),
                          "selisih_skor_maks": float(np.abs(r - py).max()),
                          "beda_label_asli": int((beda & asli).sum()),
                          "beda_label_sintetis": int((beda & ~asli).sum())},
        "vs_simulasi_int8": {"selisih_peluang_maks": float(d_sim.max()),
                             "selisih_skor_maks": float(np.abs(r - sim).max()),
                             "beda_label": int((label != sim.argmax(axis=1)).sum())},
        "ambang": g}
    lulus = (d_py.max() <= g["selisih_peluang_maks_papan_vs_python_f32"]
             and d_sim.max() <= g["selisih_peluang_maks_papan_vs_simulasi_int8"]
             and hasil["vs_python_f32"]["beda_label_asli"] <= g["beda_label_maks_pada_sampel_asli"])
    hasil["status"] = "LULUS" if lulus else "GAGAL"
    path.with_name(path.stem + "_ringkasan.json").write_text(
        json.dumps(hasil, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(hasil, indent=2))
    return 0 if lulus else 1


if __name__ == "__main__":
    sys.exit(utama(sys.argv[1]))
