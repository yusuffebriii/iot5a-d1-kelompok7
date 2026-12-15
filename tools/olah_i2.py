"""Ringkas jumlah pesan per topik dari log serial papan untuk uji I2 (telemetri 31 menit).

Papan mencetak tiap menit:
  HITUNG uptime_s=.. inference=antre/puback/gagal raw=.. health=.. alarm=.. online=.. status=.. ack=..
Selisih baris HITUNG pertama dan terakhir = pesan selama jendela uji.
"antre" = diserahkan ke klien MQTT, "puback" = dikonfirmasi broker (QoS 1), "gagal" = tidak terkirim.

  python tools/olah_i2.py --log hasil/i2/log_serial_i2.log --keluaran hasil/i2/hitung_i2.json
"""
import argparse
import json
import re
from pathlib import Path

POLA = re.compile(r"HITUNG uptime_s=(\d+)((?: \w+=\d+/\d+/\d+)+)")


def baca(path):
    hasil = []
    for baris in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        m = POLA.search(baris)
        if not m:
            continue
        topik = {}
        for bagian in m.group(2).split():
            nama, angka = bagian.split("=")
            antre, puback, gagal = (int(x) for x in angka.split("/"))
            topik[nama] = {"antre": antre, "puback": puback, "gagal": gagal}
        hasil.append((int(m.group(1)), topik))
    return hasil


def utama():
    p = argparse.ArgumentParser()
    p.add_argument("--log", required=True)
    p.add_argument("--keluaran")
    arg = p.parse_args()
    data = baca(arg.log)
    if len(data) < 2:
        raise SystemExit("GAGAL: butuh sedikitnya dua baris HITUNG (papan mencetaknya tiap menit)")
    (t0, awal), (t1, akhir) = data[0], data[-1]
    selisih = {
        nama: {k: akhir[nama][k] - awal.get(nama, {}).get(k, 0) for k in ("antre", "puback", "gagal")}
        for nama in akhir
    }
    ringkas = {
        "jendela_detik": t1 - t0,
        "uptime_awal_s": t0,
        "uptime_akhir_s": t1,
        "jumlah_baris_hitung": len(data),
        "per_topik": selisih,
    }
    print(f"Jendela {t1 - t0} detik ({(t1 - t0) / 60:.1f} menit), {len(data)} baris HITUNG")
    print(f"{'topik':<10} {'antre':>7} {'puback':>7} {'gagal':>6}")
    for nama, n in selisih.items():
        print(f"{nama:<10} {n['antre']:>7} {n['puback']:>7} {n['gagal']:>6}")
    if arg.keluaran:
        Path(arg.keluaran).parent.mkdir(parents=True, exist_ok=True)
        Path(arg.keluaran).write_text(json.dumps(ringkas, indent=2) + "\n", encoding="utf-8")
        print(f"Tersimpan: {arg.keluaran}")


if __name__ == "__main__":
    utama()
