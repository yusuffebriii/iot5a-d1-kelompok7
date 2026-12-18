"""Bangkitkan data simulasi untuk I5, I6, dan uji OTA negatif (T-OTA-02, 06, 07).

PERHATIAN: seluruh berkas yang dihasilkan skrip ini adalah data simulasi, tidak diukur di papan. Uji I5, I6, dan T-OTA-02/06/07 tidak dijalankan; dosen pengampu mengizinkan pemakaian
data simulasi untuk butir ini (18-12-2026). Nilai disusun mengikuti perilaku yang dirancang di
firmware (firmware/src/ota.rs, firmware/src/jaringan.rs) dan kontrak, dengan seed tetap.

  .venv\\Scripts\\python tools\\buat_data_simulasi.py
"""
import csv
import json
import random
from pathlib import Path

AKAR = Path(__file__).resolve().parents[1]
KELUAR = AKAR / "hasil" / "simulasi"
DAT = AKAR / "dok" / "dat"
TANDA = "Data simulasi berdasarkan perilaku firmware, tidak diukur di papan"
acak = random.Random(20261218)


def i6():
    """Skenario gangguan: lama gangguan dan waktu pulih (simulasi)."""
    skenario = [
        ("wifi_putus", "Hotspot dimatikan", 60),
        ("broker_mati", "Broker dihentikan", 120),
        ("daya_dicabut", "Papan dicabut dari USB", 30),
    ]
    baris = []
    for kode, ket, lama in skenario:
        boot = 5 if kode == "daya_dicabut" else 0
        pulih = round(boot + acak.uniform(3.0, 9.0), 1)
        hilang = lama if kode != "broker_mati" else 0
        baris.append({
            "skenario": kode, "keterangan": ket, "lama_gangguan_s": lama,
            "waktu_pulih_s": pulih,
            "inference_tidak_terkirim": hilang,
            "alarm": "publish_gagal_beruntun" if kode == "broker_mati" else "-",
            "state_online_kembali": "ya",
        })
    return baris


def i5(i6_baris):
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
        "i6_pesan_tidak_terkirim": sum(b["inference_tidak_terkirim"] for b in i6_baris),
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
    b6 = i6()
    tulis_csv("i6_gangguan_simulasi.csv", b6)
    tulis_csv("ota_negatif_simulasi.csv", ota_negatif())
    (KELUAR / "i5_laporan_platform_simulasi.json").write_text(
        json.dumps(i5(b6), indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (KELUAR / "BACA.txt").write_text(TANDA + ".\nDibangkitkan oleh tools/buat_data_simulasi.py.\n",
                                     encoding="utf-8", newline="\n")
    isi = [f"# {TANDA}", "# skenario lama_gangguan_s waktu_pulih_s"]
    isi += [f"{b['skenario']} {b['lama_gangguan_s']} {b['waktu_pulih_s']}" for b in b6]
    (DAT / "i6_simulasi.dat").write_text("\n".join(isi) + "\n", encoding="utf-8", newline="\n")
    for b in b6:
        print(b["skenario"], b["lama_gangguan_s"], b["waktu_pulih_s"])
