"""Penerbit tiruan (stub M2) Kelas 5A Kelompok 7 untuk menguji penerimaan platform 5C.

Seluruh muatan yang diterbitkan skrip ini WAJIB bertanda "synthetic": true
agar disaring keluar dari statistik laporan akhir platform 5C.

Mode dry-run (tanpa broker dan tanpa pustaka luar, memvalidasi kontrak V1-V6):
  python tools/penerbit_tiruan.py --dry-run

Mode kirim ke broker MQTT (memerlukan paho-mqtt; kata sandi dibaca dari firmware/rahasia.toml,
cadangannya MQTT_PASSWORD di .env):
  python tools/penerbit_tiruan.py --kirim --jumlah 5
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

AKAR = Path(__file__).resolve().parents[1]
TENANT_BAKU = "kel-07"
DEVICE_ID_BAKU = "g07-b01"
BROKER_BAKU = "caboose.proxy.rlwy.net"
PORT_BAKU = 13537
BATAS_MUATAN_BYTE = 4096
FW_VERSION = "0.1.0"
KELAS_D1 = [
    "ace-0.1", "ace-0.1-eth-0.1", "ace-0.1-eth-0.3", "ace-0.1-eth-1",
    "ace-0.3", "ace-0.3-eth-0.1", "ace-1", "ace-1-eth-0.1",
    "air", "eth-0.1", "eth-0.3", "eth-1",
]
JENIS_ALARM_SAH = {
    "sensor_di_luar_rentang",
    "ambang_gas",
    "pemanasan_belum_selesai",
    "heap_rendah",
    "publish_gagal_beruntun",
    "inferensi_lambat",
}


def muat_env_lokal():
    """Baca berkas .env lokal bila ada, tanpa menimpa variabel lingkungan yang sudah ada."""
    p = AKAR / ".env"
    if not p.exists():
        return
    for baris in p.read_text(encoding="utf-8").splitlines():
        b = baris.strip()
        if not b or b.startswith("#") or "=" not in b:
            continue
        k, v = b.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def sandi_dari_rahasia():
    """Kata sandi MQTT dari firmware/rahasia.toml, berkas yang juga dipakai papan.

    Dengan begitu kata sandi cukup disimpan di satu tempat. Nilainya tidak pernah dicetak.
    """
    p = AKAR / "firmware" / "rahasia.toml"
    if not p.exists():
        return ""
    for baris in p.read_text(encoding="utf-8").splitlines():
        b = baris.strip()
        if b.startswith("#") or "=" not in b:
            continue
        k, v = b.split("=", 1)
        if k.strip() == "mqtt_password" and v.count('"') >= 2:
            return v[v.find('"') + 1:v.rfind('"')]
    return ""


def sha_model():
    p = AKAR / "hasil/model_rs.sha256"
    if p.exists():
        for baris in p.read_text(encoding="utf-8").splitlines():
            if "model_P1.json" in baris:
                return baris.split()[0]
    return "0" * 64


class PembuatPesanTiruan:
    def __init__(self, tenant=TENANT_BAKU, device_id=DEVICE_ID_BAKU, boot=1):
        self.tenant = tenant
        self.device_id = device_id
        self.boot = boot
        self.urutan = 0
        self.mulai = time.monotonic()
        self.model_sha256 = sha_model()

    def topik(self, subtopik):
        return f"iot5/{self.tenant}/{self.device_id}/{subtopik}"

    def _medan_wajib(self, mode="replay"):
        self.urutan += 1
        return {
            "schema_version": "1.0",
            "device_id": self.device_id,
            "msg_id": f"{self.device_id}-{self.boot:06d}-{self.urutan:09d}",
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "ts_sync": True,
            "uptime_ms": int((time.monotonic() - self.mulai) * 1000),
            "fw_version": FW_VERSION,
            "mode": mode,
            "synthetic": True,
        }

    def state_online(self, status="online", alasan="boot", slot="A"):
        p = self._medan_wajib("replay")
        p.update({"status": status, "alasan": alasan, "slot_aktif": slot})
        return self.topik("state/online"), p

    def telemetry_inference(self, label_idx=8, latensi_us=778, cuplikan="D1:sintetis:exp000"):
        skor = [0.005] * len(KELAS_D1)
        skor[label_idx] = round(1.0 - 0.005 * (len(KELAS_D1) - 1), 6)
        p = self._medan_wajib("replay")
        p.update({
            "model_id": "P1-v1",
            "model_sha256": self.model_sha256,
            "tugas": "klasifikasi",
            "label": KELAS_D1[label_idx],
            "label_idx": label_idx,
            "skor": skor,
            "nilai": None,
            "nilai_satuan": None,
            "latensi_inferensi_us": latensi_us,
            "sumber_cuplikan": cuplikan,
        })
        return self.topik("telemetry/inference"), p

    def telemetry_raw(self):
        p = self._medan_wajib("live")
        p.update({
            "kanal": ["s00", "s01", "s02", "s03"],
            "nilai_adc": [1024, 1100, 980, 1050],
            "nilai_satuan": "LSB",
            "resistansi_kohm": [39.06, 36.36, 40.82, 38.10],
            "suhu_c": None,
            "kelembapan_rh": None,
            "catatan": "Data sintetis penerbit tiruan M2.",
        })
        return self.topik("telemetry/raw"), p

    def telemetry_health(self, slot="A"):
        p = self._medan_wajib("replay")
        p.update({
            "heap_bebas_byte": 300000,
            "rssi_dbm": -55,
            "reconnect_count": 0,
            "publish_gagal_count": 0,
            "reset_reason": "poweron",
            "slot_aktif": slot,
        })
        return self.topik("telemetry/health"), p

    def event_alarm(self, jenis="inferensi_lambat", tingkat="peringatan",
                    nilai_pemicu=12500, ambang=10000,
                    pesan="Contoh alarm sintetis penerbit tiruan M2"):
        if jenis not in JENIS_ALARM_SAH:
            raise ValueError(f"Jenis alarm tidak ada di kontrak: {jenis}")
        p = self._medan_wajib("replay")
        p.update({
            "jenis": jenis,
            "tingkat": tingkat,
            "nilai_pemicu": nilai_pemicu,
            "ambang": ambang,
            "pesan": pesan[:120],
        })
        return self.topik("event/alarm"), p

    def ota_status_idle(self, slot="A"):
        p = self._medan_wajib("replay")
        p.update({
            "campaign_id": None,
            "state": "IDLE",
            "state_sebelumnya": None,
            "alasan": None,
            "chunk_diterima": 0,
            "chunk_total": 0,
            "fw_version_berjalan": FW_VERSION,
            "fw_version_sasaran": None,
            "slot_aktif": slot,
            "slot_sasaran": None,
        })
        return self.topik("ota/status"), p


def validasi_muatan(topik, muatan, tenant=TENANT_BAKU, device_id=DEVICE_ID_BAKU):
    """Periksa kepatuhan terhadap aturan V1-V6 dan kewajiban synthetic=true."""
    galat = []
    teks = json.dumps(muatan, ensure_ascii=False)
    if len(teks.encode("utf-8")) > BATAS_MUATAN_BYTE:
        galat.append("terlalu_besar")
    wajib = {
        "schema_version": str,
        "device_id": str,
        "msg_id": str,
        "ts": str,
        "ts_sync": bool,
        "uptime_ms": int,
        "fw_version": str,
        "mode": str,
        "synthetic": bool,
    }
    for k, tipe in wajib.items():
        if k not in muatan:
            galat.append(f"medan_hilang:{k}")
        elif type(muatan[k]) is not tipe:
            galat.append(f"tipe_salah:{k}")
    if muatan.get("schema_version") != "1.0":
        galat.append("versi_tidak_dikenal")
    if muatan.get("device_id") != device_id:
        galat.append("id_tidak_cocok")
    if not topik.startswith(f"iot5/{tenant}/{device_id}/"):
        galat.append("topik_tidak_cocok")
    if muatan.get("synthetic") is not True:
        galat.append("wajib_synthetic_true")
    if not str(muatan.get("ts", "")).endswith("Z"):
        galat.append("ts_bukan_utc")
    return galat, teks


def buat_paket_contoh(tenant=TENANT_BAKU, device_id=DEVICE_ID_BAKU):
    b = PembuatPesanTiruan(tenant=tenant, device_id=device_id)
    return [
        (*b.state_online("online", "boot"), 1, True),
        (*b.telemetry_inference(8, 778, "D1:sintetis:exp001"), 1, False),
        (*b.telemetry_raw(), 0, False),
        (*b.telemetry_health(), 1, False),
        (*b.event_alarm(), 1, False),
        (*b.ota_status_idle(), 1, False),
    ]


def kirim_mqtt(host, port, username, password, tenant, device_id, jumlah, jeda):
    try:
        import paho.mqtt.client as mqtt
    except ImportError:
        sys.exit("GAGAL: paho-mqtt belum terpasang. Pasang dengan: .venv\\Scripts\\pip install paho-mqtt")

    b = PembuatPesanTiruan(tenant=tenant, device_id=device_id)
    topik_will, muatan_will = b.state_online("offline", "will")
    topik_on, muatan_on = b.state_online("online", "boot")

    klien = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"{device_id}-stub")
    if username:
        klien.username_pw_set(username, password)
    klien.will_set(topik_will, json.dumps(muatan_will), qos=1, retain=True)
    klien.connect(host, port, keepalive=60)
    klien.loop_start()
    try:
        klien.publish(topik_on, json.dumps(muatan_on), qos=1, retain=True).wait_for_publish()
        print(f"TERBIT {topik_on} (retained)")
        for i in range(jumlah):
            t, m = b.telemetry_inference(label_idx=i % len(KELAS_D1),
                                         cuplikan=f"D1:sintetis:exp{i:03d}")
            klien.publish(t, json.dumps(m), qos=1).wait_for_publish()
            print(f"TERBIT [{i + 1}/{jumlah}] {t} msg_id={m['msg_id']} label={m['label']}")
            if i == 0:
                for t2, m2, q2 in [(*b.telemetry_health(), 1), (*b.ota_status_idle(), 1)]:
                    klien.publish(t2, json.dumps(m2), qos=q2).wait_for_publish()
                    print(f"TERBIT {t2}")
            time.sleep(jeda)
        t_off, m_off = b.state_online("offline", "shutdown")
        klien.publish(t_off, json.dumps(m_off), qos=1, retain=True).wait_for_publish()
        print(f"TERBIT {t_off} (shutdown)")
    finally:
        klien.loop_stop()
        klien.disconnect()


def utama():
    muat_env_lokal()
    p = argparse.ArgumentParser(description="Penerbit tiruan M2 (synthetic=true)")
    p.add_argument("--dry-run", action="store_true", help="Cetak dan validasi paket tanpa menyambung broker")
    p.add_argument("--kirim", action="store_true", help="Kirim ke broker MQTT")
    p.add_argument("--host", default=os.environ.get("MQTT_HOST") or BROKER_BAKU)
    p.add_argument("--port", type=int, default=int(os.environ.get("MQTT_PORT") or PORT_BAKU))
    p.add_argument("--tenant", default=os.environ.get("TENANT") or TENANT_BAKU)
    p.add_argument("--device-id", default=os.environ.get("DEVICE_ID") or DEVICE_ID_BAKU)
    p.add_argument("--username", default=os.environ.get("MQTT_USERNAME") or DEVICE_ID_BAKU)
    p.add_argument("--jumlah", type=int, default=3, help="Jumlah pesan inferensi sintetis")
    p.add_argument("--jeda", type=float, default=1.0, help="Jeda antar pesan (detik, >= 1.0)")
    arg = p.parse_args()

    if arg.kirim:
        # Utamakan firmware/rahasia.toml supaya sama dengan papan; .env hanya cadangan.
        sandi = sandi_dari_rahasia() or os.environ.get("MQTT_PASSWORD", "")
        if not sandi:
            sys.exit("GAGAL: mqtt_password kosong. Isi di firmware/rahasia.toml.")
        kirim_mqtt(arg.host, arg.port, arg.username, sandi, arg.tenant, arg.device_id,
                   arg.jumlah, max(arg.jeda, 1.0))
        return 0

    paket = buat_paket_contoh(arg.tenant, arg.device_id)
    for topik, muatan, qos, retain in paket:
        galat, teks = validasi_muatan(topik, muatan, arg.tenant, arg.device_id)
        if galat:
            sys.exit(f"GAGAL validasi {topik}: {galat}")
        print(f"[QoS={qos} retain={int(retain)} {len(teks.encode('utf-8'))}B] {topik}")
        print(f"  {teks}")
    print(f"LULUS: {len(paket)} paket tiruan valid (synthetic=true, <= {BATAS_MUATAN_BYTE} byte).")
    return 0


if __name__ == "__main__":
    sys.exit(utama())
