"""Catat atau periksa hash SHA-256 seluruh berkas di data/mentah.

  python tools/buat_checksums.py            catat
  python tools/buat_checksums.py --periksa  bandingkan dengan catatan (T-DAT-01)
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import muat


def hitung(folder):
    return {p.relative_to(folder).as_posix(): muat.sha256(p)
            for p in sorted(folder.rglob("*")) if p.is_file()}


def utama(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--data", type=Path, default=muat.AKAR / "data")
    a.add_argument("--periksa", action="store_true")
    arg = a.parse_args(argv)
    catatan = arg.data / "checksums.sha256"
    sekarang = {f"mentah/{n}": h for n, h in hitung(arg.data / "mentah").items()}
    if not sekarang:
        print("GAGAL: data/mentah masih kosong.")
        return 1
    if arg.periksa:
        if not catatan.exists():
            print("GAGAL: checksums.sha256 belum ada.")
            return 1
        lama = {}
        for baris in catatan.read_text(encoding="utf-8").splitlines():
            h, nama = baris.split("  ", 1)
            lama[nama] = h
        beda = sorted(n for n in lama.keys() | sekarang.keys()
                      if lama.get(n) != sekarang.get(n))
        print("GAGAL, berbeda: " + ", ".join(beda) if beda
              else f"LULUS: {len(lama)} berkas cocok.")
        return 1 if beda else 0
    if catatan.exists():
        print("DITOLAK: checksums.sha256 sudah ada. Pakai --periksa.")
        return 1
    catatan.write_text("".join(f"{h}  {n}\n" for n, h in sekarang.items()),
                       encoding="utf-8", newline="\n")
    print(f"{len(sekarang)} hash dicatat di {catatan}")
    return 0


if __name__ == "__main__":
    sys.exit(utama())
