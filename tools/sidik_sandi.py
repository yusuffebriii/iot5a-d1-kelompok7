"""Cetak sidik jari kata sandi MQTT, sha256(sandi)[:8], untuk dicocokkan dengan 5C tanpa
menyebut sandinya. Sandi dibaca dari firmware/rahasia.toml dan tidak pernah dicetak.

  python tools/sidik_sandi.py
"""
import hashlib
import re
from pathlib import Path

teks = (Path(__file__).resolve().parents[1] / "firmware" / "rahasia.toml").read_text(encoding="utf-8")
m = re.search(r'^\s*mqtt_password\s*=\s*"(.*)"\s*$', teks, re.M)
sandi = m.group(1) if m else ""
if not sandi:
    raise SystemExit("mqtt_password masih kosong di firmware/rahasia.toml")
print("sidik jari sha256[:8] =", hashlib.sha256(sandi.encode("utf-8")).hexdigest()[:8])
