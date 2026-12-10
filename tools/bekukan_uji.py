"""Bekukan pembagian GroupKFold menurut batch ke hasil/manifes_uji.json.

Satu batch utuh menjadi data uji pada tiap lipatan luar. Jalankan SATU KALI dan
commit hasilnya sebelum penyetelan model. Manifes yang sudah ada tidak ditimpa.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import muat


def buat_lipatan(baris):
    semua_exp = [b["exp"] for b in baris]
    if len(set(semua_exp)) != len(semua_exp):
        raise ValueError("Nomor exp tidak unik, tidak dapat menjadi pengenal sampel.")
    kelas = {b["lab"] for b in baris}
    hasil = []
    for i, nama in enumerate(sorted({b["batch"] for b in baris}), 1):
        uji = [b for b in baris if b["batch"] == nama]
        latih = [b for b in baris if b["batch"] != nama]
        hasil.append({
            "lipatan": i,
            "batch_uji": nama,
            "jumlah_latih": len(latih),
            "jumlah_uji": len(uji),
            "exp_uji": sorted(int(b["exp"]) for b in uji),
            "kelas_absen_di_uji": sorted(kelas - {b["lab"] for b in uji}),
            "kelas_absen_di_latih": sorted(kelas - {b["lab"] for b in latih}),
        })
    return hasil


def utama(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--data", type=Path, default=muat.AKAR / "data")
    a.add_argument("--hasil", type=Path, default=muat.AKAR / "hasil")
    arg = a.parse_args(argv)
    keluar = arg.hasil / "manifes_uji.json"
    if keluar.exists():
        print("DITOLAK: manifes sudah dibekukan dan tidak boleh ditimpa.")
        return 1
    cfg = muat.baca_konfigurasi()
    fitur = arg.data / "mentah" / cfg["dataset"]["berkas_fitur"]
    baris, _ = muat.baca_fitur(fitur)
    manifes = {
        "schema_version": "1.0",
        "dataset": cfg["dataset"]["kode"],
        "dataset_doi": cfg["dataset"]["doi"],
        "sha256_fitur": muat.sha256(fitur),
        "protokol": "groupkfold-batch",
        "jumlah_sampel": len(baris),
        "seed": cfg["seed"],
        "dibekukan_pada": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "lipatan": buat_lipatan(baris),
    }
    arg.hasil.mkdir(parents=True, exist_ok=True)
    keluar.write_text(json.dumps(manifes, indent=2) + "\n", encoding="utf-8", newline="\n")
    (arg.hasil / "manifes_uji.json.sha256").write_text(
        f"{muat.sha256(keluar)}  manifes_uji.json\n", encoding="utf-8", newline="\n")
    for l in manifes["lipatan"]:
        print(f"Lipatan {l['lipatan']}: uji {l['batch_uji']} ({l['jumlah_uji']}), "
              f"latih {l['jumlah_latih']}, absen di uji: {l['kelas_absen_di_uji']}")
    return 0


if __name__ == "__main__":
    sys.exit(utama())
