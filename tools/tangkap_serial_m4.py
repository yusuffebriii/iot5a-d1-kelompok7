"""Urai rekaman serial uji M4 dari ESP32-S3 menjadi berkas CSV dan ringkasan.

Pemakaian:
  .venv\\Scripts\\python tools\\tangkap_serial_m4.py --log hasil/serial_m4_mentah.log
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [
    str(Path(__file__).resolve().parents[1] / "src"),
    str(Path(__file__).resolve().parent),
]
import bandingkan_acuan
import muat


def ambil_blok(baris, awal, akhir):
    i0 = i1 = None
    for i, b in enumerate(baris):
        t = b.strip()
        if t == awal:
            i0 = i + 1
        elif t == akhir and i0 is not None:
            i1 = i
            break
    if i0 is None or i1 is None:
        sys.exit(f"GAGAL: penanda {awal} .. {akhir} tidak lengkap pada log.")
    return [b.strip() for b in baris[i0:i1] if b.strip()]


def utama():
    p = argparse.ArgumentParser()
    p.add_argument("--log", type=Path, required=True, help="Berkas rekaman serial mentah")
    p.add_argument("--biner", type=Path, default=None, help="Opsional: biner firmware untuk SHA-256")
    p.add_argument("--keluaran", type=Path, default=muat.AKAR / "hasil",
                   help="Folder keluaran; bawaan hasil/ (bukti resmi)")
    arg = p.parse_args()

    teks = arg.log.read_text(encoding="utf-8", errors="replace").splitlines()
    acuan_baris = ambil_blok(teks, "===MULAI_UJI_ACUAN===", "===SELESAI_UJI_ACUAN===")
    meta_baris = ambil_blok(teks, "===MULAI_META_M4===", "===SELESAI_META_M4===")
    waktu_baris = ambil_blok(teks, "===MULAI_WAKTU_INFERENSI===", "===SELESAI_WAKTU_INFERENSI===")

    hasil_dir = arg.keluaran
    hasil_dir.mkdir(parents=True, exist_ok=True)

    p_acuan = hasil_dir / "uji_acuan_papan.csv"
    p_acuan.write_text("\n".join(acuan_baris) + "\n", encoding="utf-8", newline="\n")

    p_waktu = hasil_dir / "waktu_inferensi.csv"
    p_waktu.write_text("\n".join(waktu_baris) + "\n", encoding="utf-8", newline="\n")

    meta = {}
    for b in meta_baris:
        if "=" in b:
            k, v = b.split("=", 1)
            meta[k.strip()] = int(v) if v.strip().isdigit() else v.strip()

    with open(p_waktu, encoding="utf-8") as f:
        baris_waktu = list(csv.DictReader(f))
    if len(baris_waktu) < 1000:
        sys.exit(f"GAGAL: jumlah pengulangan waktu hanya {len(baris_waktu)}, wajib >= 1000.")

    w_us = np.array([float(r["waktu_us"]) for r in baris_waktu], dtype=np.float64)
    cfg = muat.baca_konfigurasi()
    anggaran = cfg["anggaran_papan"]

    p95_ms = float(np.percentile(w_us, 95) / 1000.0)
    penyangga_byte = int(meta.get("penyangga_kerja_byte", 0))
    ringkasan_waktu = {
        "berkas": p_waktu.name,
        "meta_papan": meta,
        "jumlah_pengulangan": int(len(w_us)),
        "min_us": float(w_us.min()),
        "median_us": float(np.median(w_us)),
        "rerata_us": float(w_us.mean()),
        "p95_us": float(np.percentile(w_us, 95)),
        "p99_us": float(np.percentile(w_us, 99)),
        "maks_us": float(w_us.max()),
        "median_ms": float(np.median(w_us) / 1000.0),
        "p95_ms": p95_ms,
        "maks_ms": float(w_us.max() / 1000.0),
        "anggaran_waktu_maks_ms": anggaran["waktu_inferensi_maks_ms"],
        "anggaran_penyangga_maks_byte": anggaran["penyangga_maks_byte"],
        "lulus_anggaran_waktu": bool(p95_ms <= anggaran["waktu_inferensi_maks_ms"]),
        "lulus_anggaran_penyangga": bool(
            penyangga_byte > 0 and penyangga_byte <= anggaran["penyangga_maks_byte"]
        ),
    }
    if arg.biner and arg.biner.exists():
        ringkasan_waktu["firmware_biner"] = arg.biner.name
        ringkasan_waktu["firmware_sha256"] = muat.sha256(arg.biner)

    p_ringkasan = hasil_dir / "waktu_inferensi_ringkasan.json"
    p_ringkasan.write_text(
        json.dumps(ringkasan_waktu, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    print("=== RINGKASAN WAKTU INFERENSI ESP32-S3 ===")
    print(json.dumps(ringkasan_waktu, indent=2))
    print("\n=== VERIFIKASI 100 VEKTOR ACUAN ESP32-S3 VS PYTHON ===")
    return bandingkan_acuan.utama(p_acuan)


if __name__ == "__main__":
    sys.exit(utama())
