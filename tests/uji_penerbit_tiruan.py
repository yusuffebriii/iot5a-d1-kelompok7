"""Uji unit penerbit tiruan M2 (tools/penerbit_tiruan.py).

  python tests/uji_penerbit_tiruan.py
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import penerbit_tiruan as pt


class UjiPenerbitTiruan(unittest.TestCase):
    def test_semua_paket_valid_dan_sintetis(self):
        paket = pt.buat_paket_contoh()
        self.assertEqual(len(paket), 6)
        msg_ids = set()
        for topik, muatan, qos, retain in paket:
            galat, teks = pt.validasi_muatan(topik, muatan)
            self.assertEqual(galat, [], f"{topik} gagal: {galat}")
            self.assertTrue(muatan["synthetic"])
            self.assertLessEqual(len(teks.encode("utf-8")), 4096)
            self.assertNotIn(muatan["msg_id"], msg_ids)
            msg_ids.add(muatan["msg_id"])
            if topik.endswith("telemetry/raw"):
                self.assertEqual(qos, 0)
            else:
                self.assertEqual(qos, 1)
            if topik.endswith("state/online"):
                self.assertTrue(retain)

    def test_jenis_alarm_sesuai_kontrak_5c(self):
        b = pt.PembuatPesanTiruan()
        for jenis in pt.JENIS_ALARM_SAH:
            t, m = b.event_alarm(jenis=jenis)
            galat, _ = pt.validasi_muatan(t, m)
            self.assertEqual(galat, [])
        with self.assertRaises(ValueError):
            b.event_alarm(jenis="jenis_tidak_terdaftar")


if __name__ == "__main__":
    unittest.main()
