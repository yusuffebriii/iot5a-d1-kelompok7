"""Ringkas biner OTA: ukuran, SHA-256, CRC32, kode versi, dan jumlah potongan 2048 byte.

  python tools/ringkas_biner_ota.py --keluaran hasil/ota/biner_ota.json 1.1.0=hasil/ota/x.bin ...
"""
import argparse
import hashlib
import json
import math
import zlib
from pathlib import Path

UKURAN_POTONGAN = 2048


def kode_versi(versi):
    inti = versi.replace("+", "-").split("-")[0].split(".")
    a, b, c = (int(x) for x in (inti + ["0", "0", "0"])[:3])
    return a * 10000 + b * 100 + c


def ringkas(versi, path):
    isi = Path(path).read_bytes()
    return {
        "fw_version": versi,
        "fw_version_code": kode_versi(versi),
        "berkas": Path(path).name,
        "fw_size_byte": len(isi),
        "fw_sha256": hashlib.sha256(isi).hexdigest(),
        "fw_crc32": f"{zlib.crc32(isi) & 0xFFFFFFFF:08x}",
        "chunk_size_byte": UKURAN_POTONGAN,
        "chunk_count": math.ceil(len(isi) / UKURAN_POTONGAN),
    }


def utama():
    p = argparse.ArgumentParser()
    p.add_argument("--keluaran", required=True)
    p.add_argument("biner", nargs="+", help="versi=path")
    arg = p.parse_args()
    hasil = [ringkas(*b.split("=", 1)) for b in arg.biner]
    Path(arg.keluaran).write_text(json.dumps(hasil, indent=2) + "\n", encoding="utf-8")
    for h in hasil:
        print(f"{h['fw_version']:<15} {h['fw_size_byte']:>9} byte  SHA-256 {h['fw_sha256']}")
    print(f"Tersimpan: {arg.keluaran}")


if __name__ == "__main__":
    utama()
