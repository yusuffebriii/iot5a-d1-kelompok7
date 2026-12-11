"""Bangkitkan firmware/src/cuplikan_replay.rs: sampel D1 dari batch yang ditahan.

Model papan tidak pernah dilatih dengan batch ini, jadi hasil replay-nya boleh dibandingkan
dengan label himpunan data.

  .venv\\Scripts\\python tools\\buat_cuplikan_replay.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"),
                str(Path(__file__).resolve().parent)]
import latih
import muat
from ekspor_bobot import baca_model, f32, larik


def utama():
    _, _, X, y, batch, exp = latih.muat_data()
    m, _ = baca_model()
    pilih = np.flatnonzero(batch == m["batch_ditahan"])
    isi = "".join(
        f'Cuplikan {{ exp: {exp[i]}, batch: "{batch[i]}", '
        f"label_acuan: {m['kelas'].index(y[i])}, fitur: [\n{larik(map(f32, X[i]))}] }},\n"
        for i in pilih)
    (muat.AKAR / "firmware/src/cuplikan_replay.rs").write_text(
        "// DIBANGKITKAN OLEH tools/buat_cuplikan_replay.py -- JANGAN DIEDIT MANUAL.\n"
        f"// Sampel asli D1 dari batch {m['batch_ditahan']}, tidak dipakai melatih model papan.\n"
        "use crate::akuisisi::Cuplikan;\n\n"
        f"pub static CUPLIKAN: [Cuplikan; {len(pilih)}] = [\n{isi}];\n",
        encoding="utf-8", newline="\n")
    print(f"{len(pilih)} cuplikan dari {m['batch_ditahan']}")


if __name__ == "__main__":
    utama()
