"""Bukti uji T-VAL-04: menjalankan ulang src/latih.py dengan seed sama ke folder
sementara dan membandingkan hash SHA-256 terhadap berkas hasil/metrik_P1.json.

  .venv\\Scripts\\python tools\\uji_reproduktibilitas.py
"""
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import muat


def utama():
    hasil_dir = muat.AKAR / "hasil"
    berkas_uji = ("metrik_P1.json", "skor_per_lipatan.csv", "matriks_kerancuan.csv", "prediksi_uji.csv")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        r = subprocess.run(
            [sys.executable, str(muat.AKAR / "src/latih.py"), "--hasil", str(tmp_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if r.returncode != 0:
            sys.exit(f"GAGAL menjalankan ulang latih.py:\n{r.stdout}\n{r.stderr}")

        perbandingan = {}
        semua_cocok = True
        for nama in berkas_uji:
            h1 = muat.sha256(hasil_dir / nama)
            h2 = muat.sha256(tmp_path / nama)
            cocok = h1 == h2
            semua_cocok = semua_cocok and cocok
            perbandingan[nama] = {
                "sha256_jalan_1": h1,
                "sha256_jalan_2": h2,
                "identik": cocok,
            }

    ringkasan = {
        "kode_uji": "T-VAL-04",
        "diuji_pada": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "seed": muat.baca_konfigurasi()["seed"],
        "berkas": perbandingan,
        "status": "LULUS" if semua_cocok else "GAGAL",
    }
    keluar = hasil_dir / "uji_reproduktibilitas.json"
    keluar.write_text(json.dumps(ringkasan, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(ringkasan, indent=2))
    return 0 if semua_cocok else 1


if __name__ == "__main__":
    sys.exit(utama())
