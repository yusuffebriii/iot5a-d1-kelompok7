# IoT 5A, Kelompok 7, Tugas D1

Klasifikasi 12 kelas sampel gas dari dataset D1 (Gas sensor array under flow modulation).

Keputusan yang dicatat pada 10 Desember 2026:

- Kelompok 7 mengerjakan D1.
- Vektor acuan boleh dilengkapi 42 vektor sintetis karena D1 hanya berisi 58 sampel.
- Hanya D1 yang diunduh; D2 dan D3 tidak diperlukan untuk D1.

## 1. Anggota dan pembagian kerja

| Nama | NRP | Pekerjaan yang sebenarnya |
|---|---|---|
| Yusuf Febri Andrian | 2042241043 | Firmware Rust, MQTT, OTA, uji I2–I4 |
| Mohammad Eka Jauhar Ismail | 2042241054 | Pelatihan model Python, gnuplot, laporan |

## 2. Perintah

Jalankan dari folder proyek, setelah berkas D1 ada di `data/mentah/`:

1. `python tools/buat_checksums.py`
2. `python tools/buat_kartu_data.py --tanggal-unduh YYYY-MM-DD`
3. `python tools/bekukan_uji.py`, lalu **commit sebelum menyetel model**

Periksa hash: `python tools/buat_checksums.py --periksa`

Latih dan nilai model (sekitar 5 menit):

1. `python -m venv .venv`
2. `.venv\Scripts\python -m pip install -r requirements.txt`
3. `.venv\Scripts\python src\latih.py`

Siapkan model untuk papan (lipatan `day-4-afternoon` ditahan):

1. `.venv\Scripts\python tools\latih_final.py`
2. `.venv\Scripts\python tools\ekspor_bobot.py`
3. `.venv\Scripts\python tools\buat_vektor_acuan.py`
4. `.venv\Scripts\python tests\uji_acuan_host.py` (uji kode Rust di laptop, **bukan** di ESP32-S3)

Uji skrip dengan data sintetis: `python tests/uji_alur.py` dan
`.venv\Scripts\python tests\uji_latih.py`

Build dan uji M4 di papan ESP32-S3 N16R8 (PowerShell, dari folder proyek; ganti `-Port` bila bukan COM4):

1. Build dan isi papan: `powershell -ExecutionPolicy Bypass -File tools\isi_papan.ps1 -Program uji_m4 -Port COM4`
2. Rekam keluaran serial: `powershell -ExecutionPolicy Bypass -File tools\rekam_serial.ps1 -Port COM4 -Keluaran hasil\serial_m4_mentah.log`
3. Urai dan bandingkan: `.venv\Scripts\python tools\tangkap_serial_m4.py --log hasil\serial_m4_mentah.log --biner t\uji_m4.bin`

Program utama, mode replay (`T-RPL-01`): 8 sampel `day-4-afternoon` yang tidak dipakai melatih model papan.

1. `powershell -ExecutionPolicy Bypass -File tools\isi_papan.ps1`
2. `powershell -ExecutionPolicy Bypass -File tools\rekam_serial.ps1 -Keluaran hasil\serial_replay_mentah.log -PenandaAkhir ===SELESAI_SIKLUS_PESAN===`
3. `.venv\Scripts\python tools\olah_replay.py --log hasil\serial_replay_mentah.log`

Atur WiFi (2,4 GHz) dan kredensial MQTT: salin `firmware\rahasia.contoh.toml` menjadi `firmware\rahasia.toml`, isi, lalu jalankan
`powershell -ExecutionPolicy Bypass -File tools\atur_wifi.ps1`. Kata sandi WiFi dan MQTT disimpan di NVS papan oleh program
terpisah, sehingga tidak ikut di firmware utama yang dikirim lewat OTA. NVS tidak dienkripsi.

Penerbit tiruan M2 (`"synthetic": true`) untuk menguji platform 5C:

1. Validasi lokal tanpa broker: `.venv\Scripts\python tools\penerbit_tiruan.py --dry-run` dan `.venv\Scripts\python tests\uji_penerbit_tiruan.py`
2. Kirim ke broker 5C (kata sandi dibaca dari `firmware\rahasia.toml`): `.venv\Scripts\python tools\penerbit_tiruan.py --kirim --jumlah 5`

Uji bootloader rollback (slot B sengaja tidak dikonfirmasi, papan harus kembali ke slot A):

1. `powershell -ExecutionPolicy Bypass -File tools\isi_papan.ps1 -Program uji_rollback`
2. `powershell -ExecutionPolicy Bypass -File tools\rekam_serial.ps1 -Keluaran hasil\uji_rollback_bootloader.log -PenandaAkhir ===UJI_ROLLBACK_SELESAI===`

Uji reproduktibilitas dua jalan (`T-VAL-04`): `.venv\Scripts\python tools\uji_reproduktibilitas.py`
Hasil build ada di folder `t/`. Jalur proyek harus pendek karena ESP-IDF di Windows menolak
jalur hasil build yang lebih dari 88 karakter.

Kompilasi laporan: [BELUM ADA]

## 3. Versi alat

Python dan pustakanya: `hasil/lingkungan.txt` dan `requirements.txt`.
Firmware: Rust Xtensa 1.100.0.0, ESP-IDF 5.5.5, espup 0.19.0, espflash 4.7.0, ldproxy 0.3.2.
Alat ini dipasang di `.alat/` dan `firmware/.embuild/`, tidak ikut Git. Linker laptop berasal dari
Visual Studio Build Tools 2022. Versi gnuplot: 6.0.5 (gambar `dok/gbr/*.pdf`); LaTeX: Overleaf [ISI versi]

`src/konfigurasi.yaml` ditulis dengan sintaks JSON, yang juga YAML sah, agar terbaca
tanpa pustaka tambahan.

## 4. Peta berkas ke angka laporan

| Tabel/gambar di laporan | Berkas sumber |
|---|---|
| Skor per batch | `hasil/skor_per_lipatan.csv` |
| Rerata dan simpangan baku | `hasil/metrik_P1.json`, kunci `model.*.ringkasan` |
| Matriks kerancuan | `hasil/matriks_kerancuan.csv` |
| Prediksi tiap sampel | `hasil/prediksi_uji.csv` |
| Vektor acuan: 58 asli, 42 sintetis | `hasil/vektor_acuan.csv` |
| Selisih Rust di laptop terhadap Python | `hasil/uji_acuan_host_ringkasan.json` |
| Selisih Rust di ESP32-S3 terhadap Python (100 vektor) | `hasil/uji_acuan_papan.csv`, `hasil/uji_acuan_papan_ringkasan.json` |
| Sebaran waktu inferensi ESP32-S3 (1000 pengulangan) | `hasil/waktu_inferensi.csv`, `hasil/waktu_inferensi_ringkasan.json` |
| Hash berkas bobot dan biner firmware M4 | `hasil/model_rs.sha256`, `hasil/firmware_m4.sha256` |
| Mode replay: hasil per sampel dan ringkasan | `hasil/replay_hasil.csv`, `hasil/replay_ringkasan.json` |
| Uji bootloader rollback, **bukan** bukti T-OTA-04/05 | `hasil/uji_rollback_bootloader.log` |
| I2: hitungan papan dan penerimaan 5C | `hasil/i2/hitung_i2.json`, `hasil/i2/diterima_5c.json` |
| I3, I4: OTA dan rollback | `hasil/ota/log_serial_I3_I4.log` |
| I5: laporan otomatis platform 5C | `hasil/i5/laporan_platform_I5_20261217.pdf` |
| I6: gangguan WiFi, daya, dan broker | `hasil/i6/ringkas_i6.json`, `hasil/i6/i6_per_menit.csv` |
| T-OTA-02, 03, 05, 06, 07 | `hasil/ota/ringkas_ota_negatif.json`, `hasil/ota/log_serial_ota_negatif.log`, `hasil/ota/urutan_kirim_T-OTA-07.csv` dan `hasil/ota/diterima_5c.json` (dari 5C) |
| Bukti reproduktibilitas dua jalan (`T-VAL-04`) | `hasil/uji_reproduktibilitas.json` |

## 5. Status pekerjaan

Sudah selesai: klien MQTT tersambung ke broker 5C (I1), telemetri I2 32,3 menit
tanpa pesan gagal (`hasil/i2/`), kontrak MQTT/OTA v1.0 ditandatangani 5A dan 5C (versi cetak), klien OTA dengan pembaruan I3 dan rollback I4 lulus dari server OTA 5C
(`hasil/ota/`), laporan platform I5 (`hasil/i5/`), uji gangguan I6 (`hasil/i6/`), uji OTA T-OTA-02/03/05/06/07
di papan (`hasil/ota/`), serta gambar gnuplot 6.0.5 (`dok/gbr/`).

## 6. Hasil pemeriksaan pernyataan

- Tenant `kel-07` dan `device_id` `g07-b01`: tercantum di kontrak MQTT/OTA v1.0 yang sudah ditandatangani
  kelas 5A dan 5C, dan dipakai platform 5C selama uji I1–I6.
- Anggaran papan di `src/konfigurasi.yaml` (32 KB bobot, 8 KB penyangga, 10 ms) ditetapkan sebelum
  pelatihan. Papan teridentifikasi sebagai `ESP32-S3 (revision v0.2)` dengan flash `16MB`
  (`espflash board-info`). Pemakaian terukur di dalam anggaran: bobot 8 692 byte, penyangga 1 776 byte,
  waktu inferensi maksimum 1 057 µs.

## 7. Kredensial

Pemindaian 19-12-2026 sebelum penyerahan, atas berkas kerja dan seluruh 50 commit yang ada saat itu:

- Nilai kata sandi WiFi dan MQTT dari `firmware/rahasia.toml` dicari di setiap commit: 0 temuan
  (pencocokan dilakukan tanpa mencetak nilainya).
- Pola kunci privat dan token (`PRIVATE KEY`, `ghp_`, `AKIA`): 0 temuan.
- `firmware/rahasia.toml`, `.env`, dan `wifi_config.txt` tercantum di `.gitignore` dan tidak pernah di-commit.
  Repo hanya memuat contoh kosong `firmware/rahasia.contoh.toml` dan `.env.contoh`.
- Alamat broker 5C tercantum di kontrak dan skrip; aksesnya tetap memerlukan akun dan kata sandi per papan.
