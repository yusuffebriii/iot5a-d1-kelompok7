"""Server OTA tiruan untuk menguji klien OTA papan sebelum kampanye resmi 5C.

Menerbitkan `ota/offer` lalu seluruh `ota/chunk` (format kontrak_ota_v1.0) ke broker memakai
akun papan dari firmware/rahasia.toml. Akun papan tidak boleh membaca broker, jadi hasilnya
dilihat dari log serial papan (`ota/status`, ack) atau dasbor 5C.

  python tools/server_ota_tiruan.py --biner hasil/ota/simpul-p1-1.1.0.bin --versi 1.1.0
  python tools/server_ota_tiruan.py --biner ... --versi 0.1.0 --boleh-turun
  python tools/server_ota_tiruan.py --hanya-offer-rusak     (uji manifes_tidak_sah, 1 pesan)
"""
import argparse
import base64
import hashlib
import json
import math
import re
import sys
import time
import zlib
from datetime import datetime, timezone
from pathlib import Path

AKAR = Path(__file__).resolve().parents[1]
TENANT = "kel-07"
DEVICE_ID = "g07-b01"
UKURAN_POTONGAN = 2048


def baca_rahasia():
    teks = (AKAR / "firmware" / "rahasia.toml").read_text(encoding="utf-8")

    def nilai(kunci):
        m = re.search(rf'^\s*{kunci}\s*=\s*"?([^"\n]*)"?\s*$', teks, re.M)
        return m.group(1).strip() if m else ""

    return nilai("mqtt_host"), int(nilai("mqtt_port") or 1883), nilai("mqtt_username"), nilai("mqtt_password")


def kode_versi(versi):
    inti = versi.replace("+", "-").split("-")[0].split(".")
    a, b, c = (int(x) for x in (inti + ["0", "0", "0"])[:3])
    return a * 10000 + b * 100 + c


def topik(akhiran):
    return f"iot5/{TENANT}/{DEVICE_ID}/{akhiran}"


def manifes(kampanye, versi, isi, boleh_turun):
    return {
        "schema_version": "1.0",
        "campaign_id": kampanye,
        "device_id": DEVICE_ID,
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fw_version": versi,
        "fw_version_code": kode_versi(versi),
        "fw_sha256": hashlib.sha256(isi).hexdigest(),
        "fw_crc32": f"{zlib.crc32(isi) & 0xFFFFFFFF:08x}",
        "fw_size_byte": len(isi),
        "chunk_size_byte": UKURAN_POTONGAN,
        "chunk_count": math.ceil(len(isi) / UKURAN_POTONGAN),
        "chunk_encoding": "base64",
        "min_fw_version_code": 0,
        "allow_downgrade": boleh_turun,
        "timeout_unduh_s": 300,
        "timeout_self_test_s": 90,
        "catatan": "uji klien OTA oleh 5A (server tiruan)",
    }


def potongan(kampanye, isi, seq, total):
    data = isi[seq * UKURAN_POTONGAN:(seq + 1) * UKURAN_POTONGAN]
    return {
        "schema_version": "1.0",
        "campaign_id": kampanye,
        "device_id": DEVICE_ID,
        "seq": seq,
        "total": total,
        "data": base64.b64encode(data).decode("ascii"),
        "chunk_sha256": hashlib.sha256(data).hexdigest(),
    }


def utama():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--biner")
    p.add_argument("--versi")
    p.add_argument("--boleh-turun", action="store_true")
    p.add_argument("--jeda-awal", type=float, default=20.0,
                   help="detik menunggu papan menghapus slot pasif sebelum potongan dikirim")
    p.add_argument("--laju", type=float, default=10.0, help="potongan per detik (kontrak: <= 10)")
    p.add_argument("--putaran", type=int, default=2, help="berapa kali seluruh potongan dikirim")
    p.add_argument("--hanya-offer-rusak", action="store_true")
    arg = p.parse_args()

    import paho.mqtt.client as mqtt

    host, port, pengguna, sandi = baca_rahasia()
    if not sandi:
        sys.exit("GAGAL: mqtt_password kosong di firmware/rahasia.toml")
    k = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"{DEVICE_ID}-ota-tiruan")
    k.username_pw_set(pengguna, sandi)
    k.connect(host, port, 30)
    k.loop_start()
    kampanye = "ota-g07-uji-" + datetime.now().strftime("%H%M%S")

    def terbit(akhiran, muatan):
        k.publish(topik(akhiran), json.dumps(muatan, separators=(",", ":")), qos=1).wait_for_publish(10)

    if arg.hanya_offer_rusak:
        terbit("ota/offer", {"schema_version": "1.0", "campaign_id": kampanye, "device_id": DEVICE_ID})
        print(f"Manifes rusak {kampanye} terkirim; papan seharusnya melapor FAILED manifes_tidak_sah")
    else:
        if not (arg.biner and arg.versi):
            sys.exit("GAGAL: --biner dan --versi wajib")
        isi = Path(arg.biner).read_bytes()
        m = manifes(kampanye, arg.versi, isi, arg.boleh_turun)
        total = m["chunk_count"]
        terbit("ota/offer", m)
        print(f"Manifes {kampanye}: versi {arg.versi}, {len(isi)} byte, {total} potongan")
        time.sleep(arg.jeda_awal)
        jeda = 1.0 / min(arg.laju, 10.0)
        for putaran in range(1, arg.putaran + 1):
            awal = time.time()
            for seq in range(total):
                terbit("ota/chunk", potongan(kampanye, isi, seq, total))
                time.sleep(jeda)
            print(f"Putaran {putaran}: {total} potongan dalam {time.time() - awal:.0f} detik")
    k.loop_stop()
    k.disconnect()


if __name__ == "__main__":
    utama()
