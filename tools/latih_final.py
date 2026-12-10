"""Latih model untuk papan tanpa batch yang ditahan, simpan ke hasil/model_P1.json.

Prediksinya pada batch yang ditahan wajib sama dengan hasil/prediksi_uji.csv.
"""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import latih
import muat


def utama():
    cfg, _, X, y, batch, exp = latih.muat_data()
    papan = cfg["model_papan"]
    nama, tahan = papan["model"], papan["batch_ditahan"]
    metrik = json.loads((muat.AKAR / "hasil/metrik_P1.json").read_text(encoding="utf-8"))
    hiper = next(l["hiperparameter"] for l in metrik["model"][nama]["lipatan"]
                 if l["batch_uji"] == tahan)
    uji = batch == tahan
    m = latih.latih_satu(nama, hiper, {**cfg["pelatihan"], "seed": cfg["seed"]},
                         X[~uji], y[~uji], {"pelatihan": 0, "tidak_konvergen": 0})

    with open(muat.AKAR / "hasil/prediksi_uji.csv", encoding="utf-8") as f:
        lama = {int(b["exp"]): b["prediksi"] for b in csv.DictReader(f) if b["model"] == nama}
    if [lama[int(e)] for e in exp[uji]] != list(m.predict(X[uji])):
        sys.exit("BERHENTI: prediksi berbeda dari hasil validasi silang.")

    baris, fitur = muat.baca_fitur(muat.AKAR / "data/mentah" / cfg["dataset"]["berkas_fitur"])
    keluar = {
        "model_id": "P1-v1", "jenis": nama, "hiperparameter": hiper,
        "batch_ditahan": tahan, "jumlah_latih": int((~uji).sum()), "seed": cfg["seed"],
        "sha256_fitur": muat.sha256(muat.AKAR / "data/mentah/features.csv"),
        "kelas": [str(k) for k in m.classes_], "fitur": fitur,
        "rerata": m["penskala"].mean_.tolist(), "skala": m["penskala"].scale_.tolist(),
        "bobot": m["model"].coef_.tolist(), "bias": m["model"].intercept_.tolist()}
    p = muat.AKAR / "hasil/model_P1.json"
    p.write_text(json.dumps(keluar) + "\n", encoding="utf-8", newline="\n")
    print(f"{p.name}: {hiper}, latih {(~uji).sum()}, ditahan {uji.sum()} ({tahan}), "
          f"benar pada batch ditahan {(m.predict(X[uji]) == y[uji]).sum()}/{uji.sum()}")


if __name__ == "__main__":
    utama()
