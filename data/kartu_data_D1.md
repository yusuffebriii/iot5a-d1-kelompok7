# Kartu Data D1

Dibangkitkan oleh `tools/buat_kartu_data.py`. Jangan diedit manual.

## K1. Identitas

| Butir | Isi |
|---|---|
| Nama resmi | Gas sensor array under flow modulation |
| Tautan | https://archive.ics.uci.edu/dataset/308/gas+sensor+array+under+flow+modulation |
| DOI | 10.24432/C5BG7G |
| Lisensi | CC BY 4.0 |
| Donatur | Andrey Ziyatdinov, Jordi Fonollosa |
| Tanggal unduh | 2026-12-10 |

## K2. Berkas

Jumlah berkas: 3

| Berkas | Ukuran (byte) | SHA-256 |
|---|---|---|
| features.csv | 206294 | `2bb992aded17f698e84dc34c86dfdb17e7bdbae64ae7ef60d8c3eb47e494f7a7` |
| gas+sensor+array+under+flow+modulation.zip | 4790478 | `7b062960dbef1a9e8aefc62bc7dbac09bdadb8cbb40793cf2b8e122da1862f90` |
| rawdata.csv.gz | 4759977 | `ed2aae124aa733fd475af0ede16431252103e15644fb43d519bb322800c3925d` |

## K3. Jumlah terbaca (hitungan sendiri)

- `features.csv`: 58 baris, satu baris per sampel.
- `rawdata.csv.gz`: 928 baris, 58 sampel, 7500 titik per deret.
- Jumlah sensor per sampel: [16]; pasangan sampel-sensor ganda: 0.

## K4. Kolom

| Kolom | Satuan | Peran |
|---|---|---|
| `S<j>_max`, `S<j>_r<k>_Alf`, `S<j>_r<k>_Ahf` | tanpa satuan, turunan (R-R0)/R0 | masukan |
| `lab` | - | target D1 |
| `batch` | - | pengenal kelompok |
| `exp` | - | pengenal sampel |
| `ace_conc`, `eth_conc` | vol.% | tidak dipakai: membocorkan target |
| `gas`, `col` | - | tidak dipakai: membocorkan target |

## K5. Distribusi kelas

| Kelas | Jumlah |
|---|---|
| ace-0.1 | 6 |
| ace-0.1-eth-0.1 | 4 |
| ace-0.1-eth-0.3 | 5 |
| ace-0.1-eth-1 | 3 |
| ace-0.3 | 6 |
| ace-0.3-eth-0.1 | 5 |
| ace-1 | 3 |
| ace-1-eth-0.1 | 3 |
| air | 8 |
| eth-0.1 | 6 |
| eth-0.3 | 4 |
| eth-1 | 5 |

Kelas paling jarang (3 sampel): ace-0.1-eth-1, ace-1, ace-1-eth-0.1.

## K6. Mutu data

- Nilai fitur hilang atau tidak berhingga: 0
- Nilai hilang pada rawdata: 0
- Konsentrasi di luar rentang 0-1 vol.%: 0
- Nomor `exp` ganda: 0
- Baris dibuang: 0. Skrip ini hanya menghitung, tidak membuang baris.

## K7. Variabel pengelompokan

Satuan pembagian adalah `batch`. Sampel dalam satu batch berbagi kondisi hari pengukuran, sehingga pembagian acak akan membocorkan kondisi itu ke data uji.

| Batch | Jumlah |
|---|---|
| day-1-morning | 19 |
| day-2-afternoon | 10 |
| day-2-morning | 10 |
| day-3-morning | 11 |
| day-4-afternoon | 8 |

## K8. Selisih terhadap laman UCI

Laman diperiksa pada 2026-12-10. 22 besaran dibandingkan, 0 berbeda.

| Besaran | Laman | Hitungan | Selisih |
|---|---|---|---|
| Sampel di features.csv | 58 | 58 | 0 |
| Kolom fitur | 432 | 432 | 0 |
| Sampel di rawdata | 58 | 58 | 0 |
| Baris rawdata (sampel x sensor) | 928 | 928 | 0 |
| Titik per deret | 7500 | 7500 | 0 |
| Kelas ace-0.1 | 6 | 6 | 0 |
| Kelas ace-0.1-eth-0.1 | 4 | 4 | 0 |
| Kelas ace-0.1-eth-0.3 | 5 | 5 | 0 |
| Kelas ace-0.1-eth-1 | 3 | 3 | 0 |
| Kelas ace-0.3 | 6 | 6 | 0 |
| Kelas ace-0.3-eth-0.1 | 5 | 5 | 0 |
| Kelas ace-1 | 3 | 3 | 0 |
| Kelas ace-1-eth-0.1 | 3 | 3 | 0 |
| Kelas air | 8 | 8 | 0 |
| Kelas eth-0.1 | 6 | 6 | 0 |
| Kelas eth-0.3 | 4 | 4 | 0 |
| Kelas eth-1 | 5 | 5 | 0 |
| Batch day-1-morning | 19 | 19 | 0 |
| Batch day-2-afternoon | 10 | 10 | 0 |
| Batch day-2-morning | 10 | 10 | 0 |
| Batch day-3-morning | 11 | 11 | 0 |
| Batch day-4-afternoon | 8 | 8 | 0 |
