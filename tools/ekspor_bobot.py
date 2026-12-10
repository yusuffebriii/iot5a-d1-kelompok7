"""Bangkitkan firmware/src/model.rs dari hasil/model_P1.json."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import muat
from kuantisasi import kuantisasi


def baca_model():
    p = muat.AKAR / "hasil/model_P1.json"
    m = json.loads(p.read_text(encoding="utf-8"))
    for k in ("rerata", "skala", "bobot", "bias"):
        m[k] = np.array(m[k])
    return m, muat.sha256(p)


def f32(x):
    """Teks terpendek yang kembali ke nilai f32 yang sama."""
    return np.format_float_scientific(np.float32(x), unique=True, trim="0")


def larik(nilai, per_baris=8):
    teks = [str(v) for v in nilai]
    return "".join("    " + ", ".join(teks[i:i + per_baris]) + ",\n"
                   for i in range(0, len(teks), per_baris))


def utama():
    m, h = baca_model()
    q, s = kuantisasi(m["bobot"])
    n_kelas, n_fitur = q.shape
    byte = q.size + 4 * (1 + n_kelas + 2 * n_fitur)
    maks = muat.baca_konfigurasi()["anggaran_papan"]["bobot_maks_byte"]
    if byte > maks:
        sys.exit(f"BERHENTI: {byte} byte melampaui anggaran {maks}.")
    nama = ", ".join(f'"{k}"' for k in m["kelas"])
    isi = f"""// DIBANGKITKAN OLEH tools/ekspor_bobot.py -- JANGAN DIEDIT MANUAL.
// sumber_model : hasil/model_P1.json
// seed         : {m["seed"]}
// skema        : int8 simetris, satu skala; sisanya f32
// ukuran       : {byte} byte

pub const MODEL_ID: &str = "{m["model_id"]}";
pub const MODEL_SHA256: &str = "{h}";
pub const JUMLAH_FITUR: usize = {n_fitur};
pub const JUMLAH_KELAS: usize = {n_kelas};
pub static NAMA_KELAS: [&str; JUMLAH_KELAS] = [{nama}];

// Parameter penskalaan dihitung HANYA dari data latih.
pub static FITUR_RERATA: [f32; JUMLAH_FITUR] = [
{larik(map(f32, m["rerata"]))}];
pub static FITUR_SKALA: [f32; JUMLAH_FITUR] = [
{larik(map(f32, m["skala"]))}];

pub const BOBOT_SKALA: f32 = {f32(s)};
pub static BIAS: [f32; JUMLAH_KELAS] = [
{larik(map(f32, m["bias"]))}];
pub static BOBOT_Q: [[i8; JUMLAH_FITUR]; JUMLAH_KELAS] = [
{"".join("[" + chr(10) + larik(b, 24) + "]," + chr(10) for b in q)}];
"""
    p = muat.AKAR / "firmware/src/model.rs"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(isi, encoding="utf-8", newline="\n")
    print(f"model.rs: {byte} byte dari anggaran {maks}, sha256 {muat.sha256(p)}")


if __name__ == "__main__":
    utama()
