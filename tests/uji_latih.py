"""Uji unit pelatihan dan metrik dengan data SINTETIS (termasuk T-VAL-03).

  .venv\\Scripts\\python tests\\uji_latih.py
"""
import sys
import unittest
from pathlib import Path

import numpy as np
from sklearn.metrics import f1_score, recall_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import latih
from evaluasi import hitung_metrik
from praproses import buat_model

CFG = {"seed": 1, "max_iter": 500,
       "model": {"regresi_logistik": {"C": [0.1, 1.0]}}}


class UjiLatih(unittest.TestCase):
    def setUp(self):
        r = np.random.default_rng(0)
        self.y = np.array(list("abc") * 20)
        self.batch = np.repeat(["p", "q", "r", "s"], 15)
        self.X = r.normal(size=(60, 5)) + (self.y == "a")[:, None] * 3

    def test_penskala_hanya_dari_latih(self):
        X = self.X.copy()
        X[45:] += 1000  # data uji sengaja sangat berbeda
        m = buat_model("regresi_logistik", {"C": 1.0}, CFG).fit(X[:45], self.y[:45])
        np.testing.assert_allclose(m["penskala"].mean_, X[:45].mean(axis=0))
        np.testing.assert_allclose(m["penskala"].scale_, X[:45].std(axis=0))

    def test_penyetelan_memisahkan_batch(self):
        terlihat = []
        asli = latih.latih_satu

        def intip(nama, hiper, cfg, X, y, catatan):
            terlihat.append({b for b in "pqrs"
                             if any((self.X[self.batch == b][0] == x).all() for x in X)})
            return asli(nama, hiper, cfg, X, y, catatan)

        latih.latih_satu = intip
        self.addCleanup(setattr, latih, "latih_satu", asli)
        latih.setel("regresi_logistik", CFG, self.X, self.y, self.batch, list("abc"),
                    {"pelatihan": 0, "tidak_konvergen": 0})
        self.assertEqual(len(terlihat), 8)  # 2 nilai C x 4 batch validasi
        self.assertTrue(all(len(t) == 3 for t in terlihat))

    def test_metrik_sama_dengan_sklearn(self):
        acuan = ["a", "a", "b", "b", "b"]
        pred = ["a", "c", "b", "b", "a"]  # kelas c tidak hadir di acuan
        m = hitung_metrik(acuan, pred, list("abc"))
        par = {"labels": ["a", "b"], "average": "macro"}
        self.assertAlmostEqual(m["macro_f1"], f1_score(acuan, pred, **par))
        self.assertAlmostEqual(m["balanced_accuracy"], recall_score(acuan, pred, **par))
        self.assertEqual(m["kelas_hadir"], 2)


if __name__ == "__main__":
    unittest.main()
