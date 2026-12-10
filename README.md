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

Uji skrip dengan data sintetis: `python tests/uji_alur.py`

Kompilasi laporan: [BELUM ADA]

## 3. Versi alat

Python 3.13. Skrip saat ini hanya memakai pustaka standar. Versi lain: [ISI]

`src/konfigurasi.yaml` ditulis dengan sintaks JSON, yang juga YAML sah, agar terbaca
tanpa pustaka tambahan.

## 4. Peta berkas ke angka laporan

| Tabel/gambar di laporan | Berkas sumber |
|---|---|
| [ISI] | [ISI] |

## 5. Butir yang belum selesai

Pelatihan model, ekspor bobot, firmware, telemetri MQTT, OTA, mode replay dan live,
uji integrasi, dan laporan LaTeX.

## 6. Pernyataan [PERLU VERIFIKASI]

Penetapan P1 untuk kelompok 7: tidak tertulis di panduan, menunggu dosen.

## 7. Kredensial

[Diisi setelah pemindaian arsip dan riwayat commit sebelum penyerahan.]
