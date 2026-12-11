"""Urai rekaman serial program utama: hasil replay (T-RPL-01) dan bentuk pesannya.

  .venv\\Scripts\\python tools\\olah_replay.py --log hasil/serial_replay_mentah.log
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"),
                str(Path(__file__).resolve().parent)]
import muat
from kuantisasi import peluang
from tangkap_serial_m4 import ambil_blok

TIPE = {"schema_version": str, "device_id": str, "msg_id": str, "ts": str, "ts_sync": bool,
        "uptime_ms": int, "fw_version": str, "mode": str, "synthetic": bool, "model_id": str,
        "model_sha256": str, "tugas": str, "label": str, "label_idx": int, "skor": list,
        "nilai": type(None), "nilai_satuan": type(None), "latensi_inferensi_us": int,
        "sumber_cuplikan": str}


def periksa_pesan(topik, teks, kelas):
    """Daftar pelanggaran kontrak MQTT pada satu pesan telemetry/inference."""
    p = json.loads(teks)
    galat = [f"medan {k}" for k in TIPE.keys() | p.keys()
             if k not in TIPE or k not in p or type(p[k]) is not TIPE[k]]
    if galat:
        return galat
    if topik != f"iot5/kelompok-7/{p['device_id']}/telemetry/inference":
        galat.append("topik")
    if len(teks.encode()) > 4096:
        galat.append("ukuran")
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", p["ts"]):
        galat.append("ts")
    if len(p["skor"]) != len(kelas) or abs(sum(p["skor"]) - 1) > 1e-4:
        galat.append("skor")
    elif int(np.argmax(p["skor"])) != p["label_idx"] or kelas[p["label_idx"]] != p["label"]:
        galat.append("label")
    if p["mode"] != "replay" or p["synthetic"]:
        galat.append("mode")
    return galat


def utama():
    a = argparse.ArgumentParser()
    a.add_argument("--log", type=Path, required=True)
    a.add_argument("--keluaran", type=Path, default=muat.AKAR / "hasil",
                   help="Folder keluaran; bawaan hasil/ (bukti resmi)")
    arg = a.parse_args()
    teks = arg.log.read_text(encoding="utf-8", errors="replace").splitlines()
    hasil_dir = arg.keluaran
    hasil_dir.mkdir(parents=True, exist_ok=True)
    blok = ambil_blok(teks, "===MULAI_REPLAY===", "===SELESAI_REPLAY===")
    baris = list(csv.DictReader(blok))

    with open(muat.AKAR / "hasil/vektor_acuan.csv", encoding="utf-8") as f:
        acuan = {r["sumber"]: r for r in csv.DictReader(f)}
    kelas = [k[3:] for k in next(iter(acuan.values())) if k.startswith("py_")]
    tahan = {k for k, r in acuan.items() if r["jenis"] == "asli-uji"}
    if {f"exp{r['exp']}" for r in baris} != tahan or len(baris) != len(tahan):
        sys.exit("GAGAL: cuplikan replay bukan tepat sampel batch yang ditahan.")
    py = np.array([[float(acuan[f"exp{r['exp']}"][f"py_{k}"]) for k in kelas] for r in baris])
    papan = np.array([[float(r[f"s{i}"]) for i in range(len(kelas))] for r in baris])
    selisih = float(np.abs(peluang(papan) - peluang(py)).max())
    beda = sum(r["label_prediksi"] != kelas[i] for r, i in zip(baris, py.argmax(axis=1)))
    benar = sum(r["label_prediksi"] == r["label_acuan"] for r in baris)
    ambang = muat.baca_konfigurasi()["model_papan"]["ambang"]
    lulus_replay = (selisih <= ambang["selisih_peluang_maks_papan_vs_python_f32"]
                    and beda <= ambang["beda_label_maks_pada_sampel_asli"])

    pesan = [t.split(" ", 2)[1:] for t in teks if t.startswith("PESAN ")]
    galat = [g for t, p in pesan for g in periksa_pesan(t, p, kelas)]
    ids = [json.loads(p)["msg_id"] for _, p in pesan]
    if len(set(ids)) != len(ids):
        galat.append("msg_id berulang")

    ringkasan = {
        "kode_uji": "T-RPL-01",
        "jumlah_cuplikan": len(baris),
        "batch": sorted({r["batch"] for r in baris}),
        "selisih_peluang_maks_vs_python": selisih,
        "beda_label_vs_python": beda,
        "benar_terhadap_label_dataset": benar,
        "batas_klaim": "Angka ini berasal dari data arsip UCI, bukan akurasi mengenali gas nyata.",
        "pesan_diperiksa": len(pesan),
        "pelanggaran_kontrak_draf": galat,
        "status": "LULUS" if lulus_replay and pesan and not galat else "GAGAL"}
    (hasil_dir / "replay_hasil.csv").write_text("\n".join(blok) + "\n",
                                                encoding="utf-8", newline="\n")
    (hasil_dir / "replay_ringkasan.json").write_text(json.dumps(ringkasan, indent=2) + "\n",
                                                     encoding="utf-8", newline="\n")
    print(json.dumps(ringkasan, indent=2))
    return 0 if ringkasan["status"] == "LULUS" else 1


if __name__ == "__main__":
    sys.exit(utama())
