# IoT 5A, Kelompok 7, Tugas P1

Klasifikasi 12 kelas sampel gas dari dataset D1 (Gas sensor array under flow modulation).
Penetapan P1 untuk kelompok 7 masih menunggu konfirmasi dosen.

## 1. Anggota dan pembagian kerja

| Nama | NRP | Pekerjaan yang sebenarnya |
|---|---|---|
| [ISI] | [ISI] | [ISI] |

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

Kompilasi laporan: [BELUM ADA]

## 3. Versi alat

Python dan pustakanya: `hasil/lingkungan.txt` dan `requirements.txt`. Versi lain: [ISI]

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

## 5. Butir yang belum selesai

Uji 100 vektor dan waktu inferensi di ESP32-S3, firmware, telemetri MQTT, OTA, mode replay dan live,
uji integrasi, dan laporan LaTeX.

## 6. Pernyataan [PERLU VERIFIKASI]

Penetapan P1 untuk kelompok 7: tidak tertulis di panduan, menunggu dosen.

Anggaran papan di `src/konfigurasi.yaml`: ditetapkan sebelum pelatihan, belum dicocokkan
dengan lembar data papan.

Pemakaian 42 vektor sintetis untuk mencapai 100 vektor acuan: menunggu dosen.

## 7. Kredensial

[Diisi setelah pemindaian arsip dan riwayat commit sebelum penyerahan.]
