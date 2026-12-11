# Panduan sidang progres P1 (kelompok 7, kelas 5A)

## Sebelum sidang (5 menit)
1. Colok ESP32-S3 ke laptop lewat **port USB yang berlabel "COM"/"UART"**. Kalau dipindah ke port lain,
   cek nomornya di Device Manager → Ports (COM & LPT) dan ganti `COM4` di perintah bawah.
2. Buka folder `F:\iot5a` di File Explorer, klik kolom alamat, ketik `powershell`, Enter.
   Jendela PowerShell terbuka di folder proyek.
3. Uji cepat sekali sebelum masuk ruangan (tanpa jeda, ±8 menit):
   ```
   powershell -ExecutionPolicy Bypass -File tools\demo.ps1 -TanpaJeda
   ```
   Kalau ujungnya `DEMO SELESAI`, semuanya siap.

## Saat dosen minta "demo dari nol"
```
powershell -ExecutionPolicy Bypass -File tools\demo.ps1
```
Setiap langkah berhenti dan menampilkan penjelasan; tekan **Enter** untuk menjalankannya.
Kalau terputus di tengah, lanjutkan dari langkah tertentu, misalnya langkah 6:
```
powershell -ExecutionPolicy Bypass -File tools\demo.ps1 -Mulai 6
```
Hasil demo disimpan di `t\demo`, jadi bukti resmi di folder `hasil` tidak berubah.

## Apa yang ditunjukkan tiap langkah dan apa yang kamu ucapkan
| Langkah | Yang tampil | Kalimat untuk dosen |
|---|---|---|
| 1. Hash data | `cocok` untuk 3 berkas UCI | "Data D1 sama persis dengan yang kami unduh, dicek pakai SHA-256." |
| 2. Riwayat Git | daftar commit dari awal | "Manifes data uji dikunci **sebelum** pelatihan, jadi data uji tidak dipakai menyetel model." |
| 3. Validasi silang | tabel Macro-F1 per batch | "Satu batch utuh dipakai menguji, empat lainnya melatih. Regresi logistik 0,73, jauh di atas tebakan mayoritas." |
| 4. Uji di laptop | `status: LULUS` | "Kode Rust yang sama dengan di papan memberi hasil sama dengan Python." |
| 5. Papan | `ESP32-S3`, flash 16 MB | "Ini papan kami, terbaca lewat USB." |
| 6. Uji M4 | median ±0,78 ms, `LULUS` | "Di papan, 100 vektor acuan: 0 label beda dengan Python. Satu inferensi kurang dari 1 ms." |
| 7. Replay | 8 cuplikan, 6 benar, 8 pesan sesuai kontrak | "Sampel dari batch yang tidak dipakai melatih. Ini data arsip, **bukan** akurasi mengenali gas nyata." |
| 8. Rollback | `UJI_ROLLBACK_SELESAI LULUS` | "Firmware baru yang tidak dikonfirmasi otomatis dibatalkan, papan kembali ke versi lama." |

## Kalau ditanya "apa yang belum?"
Jawab jujur:
- **MQTT**: pesan sudah tersusun sesuai kontrak, dan alamat broker serta nilai kontrak sudah dijawab 5C (`kel-07` / `g07-b01`). Seluruh parameter teknis kontrak sudah disepakati 5C (tanpa TLS, self-test 90 detik, alarm `inferensi_lambat`). Klien MQTT di papan sudah dibuat, tetapi belum diuji ke broker karena kata sandi MQTT masih menunggu DM dari 5C. Kontrak tinggal ditandatangani dan dibekukan resmi.
- **Kenapa tanpa TLS?** Disepakati dengan 5C karena tidak sempat sebelum tenggat. Pengamannya akun per papan dan ACL broker: papan hanya bisa menulis ke topiknya sendiri dan tidak bisa mengirim firmware OTA. Ini dicatat sebagai keterbatasan.
- **WiFi**: programnya ada dan sudah diuji dengan jaringan palsu (tidak macet). Belum disambung ke jaringan sungguhan.
- **OTA**: partisi dua slot dan rollback bootloader sudah lulus; klien unduh OTA belum.
- **Mode live** (sensor gas sungguhan): menunggu ketetapan tipe sensor dan ADC dari dosen.
- **Laporan LaTeX**: belum.

## Kalau ada yang gagal saat sidang
- `papan tidak terbaca di COM4`: cabut-colok kabel, cek nomor COM, lalu `-Port COM5` (atau sesuai Device Manager).
- Mengisi papan gagal: tekan tahan tombol **BOOT**, tekan **RST**, lepas BOOT, lalu ulangi dengan `-Mulai` di langkah yang gagal.
- Langkah 6–8 butuh papan. Langkah 1–4 tetap bisa ditunjukkan tanpa papan.

## Peta folder singkat
| Folder | Isi |
|---|---|
| `data` | data D1 dan hash-nya |
| `src` | Python: muat data, latih, kuantisasi |
| `firmware` | program Rust untuk ESP32-S3 |
| `hasil` | semua angka bukti (CSV/JSON/log) |
| `kontrak` | draf kontrak MQTT dan OTA dengan 5C |
| `tests` | uji kode Rust di laptop |
| `tools` | skrip bantu, termasuk `demo.ps1` |
| `dok` | bahan laporan (data grafik dan skrip gnuplot) |
