"""Ringkas log serial uji I6: pesan inferensi per menit dan tiap putus-sambung.

Angka HITUNG bersifat kumulatif sejak boot, jadi tiap baris tabel adalah selisih dengan baris
sebelumnya; setelah boot ulang hitungan mulai dari nol lagi.

  python tools/olah_i6.py --log hasil/i6/log_serial_i6.log --keluaran hasil/i6
"""
import argparse
import csv
import json
import re
from datetime import datetime
from pathlib import Path

HITUNG = re.compile(r"HITUNG uptime_s=(\d+) inference=(\d+)/(\d+)/(\d+)")


def utama():
    p = argparse.ArgumentParser()
    p.add_argument("--log", type=Path, required=True)
    p.add_argument("--keluaran", type=Path, required=True)
    arg = p.parse_args()

    menit, kejadian, boot = [], [], []
    lalu = None  # baris HITUNG sebelumnya
    putus = None  # kejadian yang belum pulih
    for baris in arg.log.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            jam = datetime.strptime(baris[:23], "%Y-%m-%d %H:%M:%S.%f")
        except ValueError:
            continue
        isi = baris[24:]
        m = HITUNG.search(isi)
        if m:
            kini = tuple(int(x) for x in m.groups())
            if lalu is None:
                lalu = kini  # baris pertama hanya jadi titik awal
                continue
            ulang = kini[0] < lalu[0]
            dasar = (0, 0, 0, 0) if ulang else lalu
            selisih = [a - b for a, b in zip(kini, dasar)]
            menit.append({
                "jam_wib": jam.strftime("%H:%M:%S"), "uptime_s": kini[0], "lama_s": selisih[0],
                "terbit": selisih[1], "puback": selisih[2], "gagal": selisih[3],
                "boot_ulang": int(ulang),
            })
            if ulang:
                boot.append({"jam_wib": jam.strftime("%H:%M:%S"), "kumulatif_sebelum": lalu})
            lalu = kini
        elif "WiFi terputus" in isi or "MQTT terputus" in isi or "## COM4 hilang" in isi:
            if putus is None:
                jenis = ("daya" if "COM4" in isi else "wifi" if "WiFi" in isi else "mqtt")
                putus = {"awal_dari": jenis, "putus": jam}
            elif "COM4" in isi:
                putus["awal_dari"] = "daya"
            elif "WiFi" in isi:
                putus["awal_dari"] = "wifi"
        elif "## COM4 muncul lagi" in isi and putus:
            putus["usb_dicolok"] = jam
        elif "MQTT tersambung" in isi and putus:
            k = {"awal_dari": putus["awal_dari"], "putus_wib": putus["putus"].strftime("%H:%M:%S.%f")[:-3]}
            if "usb_dicolok" in putus:
                k["usb_dicolok_wib"] = putus["usb_dicolok"].strftime("%H:%M:%S.%f")[:-3]
            k["pulih_wib"] = jam.strftime("%H:%M:%S.%f")[:-3]
            k["lama_putus_s"] = round((jam - putus["putus"]).total_seconds(), 1)
            kejadian.append(k)
            putus = None

    if not menit:
        raise SystemExit("GAGAL: butuh sedikitnya dua baris HITUNG")
    total = {k: sum(b[k] for b in menit) for k in ("lama_s", "terbit", "puback", "gagal")}
    with open(arg.keluaran / "i6_per_menit.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(menit[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(menit)
    ringkas = {"log": arg.log.name, "kejadian": kejadian, "boot_ulang": boot, "total_inferensi": total,
               "hitungan_akhir": lalu}
    (arg.keluaran / "ringkas_i6.json").write_text(json.dumps(ringkas, indent=2) + "\n", encoding="utf-8")

    for b in menit:
        print(f"{b['jam_wib']}  {b['lama_s']:>4} s  {b['terbit']:>4} {b['puback']:>4} {b['gagal']:>4}"
              + ("  (boot ulang)" if b["boot_ulang"] else ""))
    print(json.dumps(ringkas, indent=1))


if __name__ == "__main__":
    utama()
