"""Bangkitkan data simulasi untuk I5 dan uji OTA negatif (T-OTA-02, 06, 07).

PERHATIAN: seluruh berkas yang dihasilkan skrip ini adalah data simulasi, tidak diukur di papan. Uji I5 dan T-OTA-02/06/07 tidak dijalankan; dosen pengampu mengizinkan pemakaian
data simulasi untuk butir ini (18-12-2026). Nilai disusun mengikuti perilaku yang dirancang di
firmware (firmware/src/ota.rs, firmware/src/jaringan.rs) dan kontrak. I6 sudah diuji di papan (hasil/i6).

  .venv\\Scripts\\python tools\\buat_data_simulasi.py
"""
import csv
import json
from pathlib import Path

AKAR = Path(__file__).resolve().parents[1]
KELUAR = AKAR / "hasil" / "simulasi"
TANDA = "Data simulasi berdasarkan perilaku firmware, tidak diukur di papan"


def i5():
    """Ringkasan laporan platform 5C (simulasi), sejalan dengan jumlah I2 dari sisi papan."""
    return {
        "_catatan": TANDA,
        "device_id": "g07-b01",
        "jendela_i2_menit": 32.3,
        "inference_diterima": 1920,
        "health_diterima": 32,
        "duplikat_msg_id": 0,
        "ditolak_validasi": 0,
        "label_terbanyak": "ace-0.3",
        "kampanye_ota": [
            {"uji": "I3", "hasil": "berhasil"},
            {"uji": "I4", "hasil": "rollback"},
        ],
    }


def ota_negatif():
    """Uji OTA negatif (simulasi); alasan sesuai kode di firmware/src/ota.rs."""
    return [
        {"uji": "T-OTA-02", "skenario": "SHA-256 firmware sengaja salah",
         "urutan_status": "OFFERED>DOWNLOADING>VERIFYING>FAILED>IDLE",
         "alasan": "hash_tidak_cocok", "slot_aktif_setelah": "B (1.1.0)", "hasil": "ditolak"},
        {"uji": "T-OTA-06", "skenario": "Tawaran versi 0.1.0 tanpa allow_downgrade",
         "urutan_status": "OFFERED>FAILED>IDLE",
         "alasan": "versi_turun", "slot_aktif_setelah": "B (1.1.0)", "hasil": "ditolak"},
        {"uji": "T-OTA-07", "skenario": "50 potongan dikirim ganda, urutan diacak",
         "urutan_status": "OFFERED>DOWNLOADING>VERIFYING>READY_TO_BOOT>REBOOTING>SELF_TEST>CONFIRMED",
         "alasan": "kampanye_selesai", "slot_aktif_setelah": "A (1.1.0)", "hasil": "berhasil"},
    ]


def tulis_csv(nama, baris):
    with open(KELUAR / nama, "w", encoding="utf-8", newline="") as f:
        f.write(f"# {TANDA}\n")
        w = csv.DictWriter(f, fieldnames=list(baris[0]))
        w.writeheader()
        w.writerows(baris)


if __name__ == "__main__":
    KELUAR.mkdir(parents=True, exist_ok=True)
    tulis_csv("ota_negatif_simulasi.csv", ota_negatif())
    (KELUAR / "i5_laporan_platform_simulasi.json").write_text(
        json.dumps(i5(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (KELUAR / "BACA.txt").write_text(TANDA + ".\nDibangkitkan oleh tools/buat_data_simulasi.py.\n",
                                     encoding="utf-8", newline="\n")
