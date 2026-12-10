"""Pembacaan dataset D1. Hanya memakai pustaka standar Python."""
import csv
import gzip
import hashlib
import json
import math
import re
from pathlib import Path

AKAR = Path(__file__).resolve().parents[1]
POLA_FITUR = re.compile(r"^S\d+_(max|r\d+_A[lh]f)$")
POLA_DERET = re.compile(r"^dR_t\d+$")
KOLOM_META = ["exp", "batch", "ace_conc", "eth_conc", "lab", "gas"]


def baca_konfigurasi():
    # Isi berkas ditulis dengan sintaks JSON (bagian sah dari YAML),
    # sehingga dapat dibaca tanpa memasang PyYAML.
    return json.loads((AKAR / "src/konfigurasi.yaml").read_text(encoding="utf-8"))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for potongan in iter(lambda: f.read(1 << 20), b""):
            h.update(potongan)
    return h.hexdigest()


def ke_angka(teks):
    """Kembalikan float, atau None bila kosong, NA, atau tidak berhingga."""
    try:
        nilai = float(teks)
    except (TypeError, ValueError):
        return None
    return nilai if math.isfinite(nilai) else None


def baca_fitur(path):
    """Baca features.csv. Hasil: (daftar baris, daftar nama kolom fitur)."""
    with open(path, newline="", encoding="utf-8") as f:
        pembaca = csv.DictReader(f)
        kolom = pembaca.fieldnames or []
        baris = list(pembaca)
    hilang = [k for k in KOLOM_META if k not in kolom]
    if hilang:
        raise ValueError(f"Kolom wajib tidak ada di {path}: {hilang}")
    fitur = [k for k in kolom if POLA_FITUR.match(k)]
    if not fitur:
        raise ValueError(f"Tidak ada kolom fitur yang dikenali di {path}")
    return baris, fitur


def ringkas_mentah(path):
    """Ringkas rawdata.csv.gz baris demi baris, tanpa memuat semuanya."""
    jumlah, hilang, sampel = 0, 0, {}
    with gzip.open(path, "rt", newline="", encoding="utf-8") as f:
        pembaca = csv.reader(f)
        kolom = next(pembaca)
        idx_deret = [i for i, k in enumerate(kolom) if POLA_DERET.match(k)]
        i_sampel, i_sensor = kolom.index("sample"), kolom.index("sensor")
        for b in pembaca:
            if len(b) != len(kolom):
                raise ValueError(f"Baris data ke-{jumlah + 1} berisi {len(b)} kolom, "
                                 f"seharusnya {len(kolom)}")
            jumlah += 1
            sampel.setdefault(b[i_sampel], []).append(b[i_sensor])
            hilang += sum(ke_angka(b[i]) is None for i in idx_deret)
    return {
        "baris": jumlah,
        "titik_per_deret": len(idx_deret),
        "jumlah_sampel": len(sampel),
        "sensor_per_sampel": sorted({len(set(s)) for s in sampel.values()}),
        "pasangan_ganda": sum(len(s) - len(set(s)) for s in sampel.values()),
        "nilai_hilang": hilang,
    }
