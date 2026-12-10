"""Uji alur dengan data SINTETIS di folder sementara. Bukan hasil pengukuran.

  python tests/uji_alur.py
"""
import csv
import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path

AKAR = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(AKAR / "src"), str(AKAR / "tools")]
import bekukan_uji
import buat_checksums
import buat_kartu_data
import muat


def buat_sintetis(folder):
    """58 sampel dengan jumlah kelas dan batch seperti laman, nilai fitur buatan."""
    folder.mkdir(parents=True)
    laman = muat.baca_konfigurasi()["dataset"]["metadata_laman"]
    lab = [k for k, n in laman["kelas"].items() for _ in range(n)]
    batch = [k for k, n in laman["batch"].items() for _ in range(n)]
    fitur = [f"S{j}_max" for j in range(1, 17)]
    fitur += [f"S{j}_r{k}_{t}" for j in range(1, 17) for k in range(1, 14)
              for t in ("Alf", "Ahf")]
    with open(folder / "features.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(muat.KOLOM_META + ["col"] + fitur)
        for i in range(58):
            w.writerow([100 + i, batch[i], 0, 0, lab[i], "x", "x"] + [i * 0.01] * len(fitur))
    with gzip.open(folder / "rawdata.csv.gz", "wt", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sensor", "sample"] + [f"dR_t{m}" for m in range(1, 7501)])
        for s in range(1, 59):
            for j in range(1, 17):
                w.writerow([j, s] + ["0"] * 7500)


class UjiAlur(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.data = Path(self._tmp.name) / "data"
        self.hasil = Path(self._tmp.name) / "hasil"
        buat_sintetis(self.data / "mentah")

    def test_hash_mendeteksi_perubahan(self):
        d = ["--data", str(self.data)]
        self.assertEqual(buat_checksums.utama(d), 0)
        self.assertEqual(buat_checksums.utama(d + ["--periksa"]), 0)
        with open(self.data / "mentah/features.csv", "a") as f:
            f.write("\n")
        self.assertEqual(buat_checksums.utama(d + ["--periksa"]), 1)

    def test_kartu_data_dan_selisih(self):
        d = ["--data", str(self.data), "--tanggal-unduh", "2026-01-01"]
        kartu = self.data / "kartu_data_D1.md"
        buat_kartu_data.utama(d)
        self.assertIn(", 0 berbeda", kartu.read_text(encoding="utf-8"))
        # Buang satu sampel: selisih wajib muncul di kartu.
        p = self.data / "mentah/features.csv"
        p.write_text("\n".join(p.read_text().splitlines()[:-1]) + "\n")
        buat_kartu_data.utama(d)
        self.assertIn("PERLU VERIFIKASI", kartu.read_text(encoding="utf-8"))

    def test_batch_tidak_bocor_dan_manifes_beku(self):
        d = ["--data", str(self.data), "--hasil", str(self.hasil)]
        self.assertEqual(bekukan_uji.utama(d), 0)
        m = json.loads((self.hasil / "manifes_uji.json").read_text())
        baris, fitur = muat.baca_fitur(self.data / "mentah/features.csv")
        self.assertEqual(len(fitur), 432)
        batch = {int(b["exp"]): b["batch"] for b in baris}
        semua = []
        for l in m["lipatan"]:
            uji = set(l["exp_uji"])
            latih = set(batch) - uji
            self.assertFalse({batch[e] for e in uji} & {batch[e] for e in latih})
            self.assertEqual(len(latih), l["jumlah_latih"])
            semua += l["exp_uji"]
        self.assertEqual(sorted(semua), sorted(batch))
        self.assertEqual(len(m["lipatan"]), 5)
        self.assertEqual(bekukan_uji.utama(d), 1)  # tidak boleh ditimpa


if __name__ == "__main__":
    unittest.main()
