"""Ringkas tiap kampanye OTA dari log serial: urutan keadaan, alasan, potongan, dan jamnya.

  python tools/olah_ota.py --log hasil/ota/log_serial_ota_negatif.log --keluaran hasil/ota/ringkas_ota_negatif.json
"""
import argparse
import json
import re
from pathlib import Path

PINDAH = re.compile(r"OTA: ([A-Z_]+) > ([A-Z_]+)(?: \((\w+)\))?")


def utama():
    p = argparse.ArgumentParser()
    p.add_argument("--log", type=Path, required=True)
    p.add_argument("--keluaran", type=Path, required=True)
    arg = p.parse_args()
    semua, k = [], None
    for baris in arg.log.read_text(encoding="utf-8", errors="replace").splitlines():
        jam, isi = baris[11:19], baris[24:]
        tolak = re.search(r"manifes (\S+) ditolak \((\w+)\)", isi)
        mulai = re.search(r"kampanye (\S+), versi (\S+), (\d+) byte dalam (\d+) potongan", isi)
        pindah = PINDAH.search(isi)
        if tolak:
            k = {"kampanye": tolak[1], "keadaan": []}
            semua.append(k)
        elif pindah and pindah[2] == "OFFERED":
            k = {"kampanye": None, "keadaan": []}
            semua.append(k)
        if k is None:
            continue
        if mulai:
            k.update(kampanye=mulai[1], versi=mulai[2], ukuran_byte=int(mulai[3]), potongan=int(mulai[4]))
        n = re.search(r"OTA: (\d+)/\d+ potongan diterima|belum lengkap \((\d+)/", isi)
        if n:
            k["potongan_diterima"] = int(n[1] or n[2])
        if "MQTT terputus" in isi and k["keadaan"][-1:] and k["keadaan"][-1]["ke"] == "DOWNLOADING":
            k["mqtt_putus_saat_unduh"] = k.get("mqtt_putus_saat_unduh", 0) + 1
        if "Brownout detector" in isi:
            k["brownout"] = k.get("brownout", 0) + 1
        fw = re.search(r"g07-b01 fw (\S+) slot (\w) boot ke-(\d+)", isi)
        if fw and "brownout" not in k:
            k.setdefault("boot", []).append({"jam": jam, "fw": fw[1], "slot": fw[2], "nomor": int(fw[3])})
        if pindah:
            k["keadaan"].append({"jam": jam, "ke": pindah[2], "alasan": pindah[3]})
            if pindah[2] == "IDLE":
                k = None
        elif "brownout" in k and "MQTT tersambung ke broker" in isi:
            k = None  # kampanye hilang karena papan mulai ulang
    arg.keluaran.write_text(json.dumps(semua, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    for k in semua:
        print(k["kampanye"], k.get("versi", "-"), f"{k.get('potongan_diterima', 0)}/{k.get('potongan', 0)}",
              " > ".join(s["ke"] + (f"({s['alasan']})" if s["alasan"] else "") for s in k["keadaan"]),
              {a: k[a] for a in ("mqtt_putus_saat_unduh", "brownout", "boot") if a in k})


if __name__ == "__main__":
    utama()
