# Kontrak Manifes dan Protokol OTA v1.0

**Status: DRAF FINAL. Seluruh parameter teknis sudah disepakati 5A dan 5C (pesan 12-12-2026); tinggal pengisian nama perwakilan dan pembekuan resmi M2.**

Disalin dan dilengkapi dari Lampiran B panduan penugasan. Nama topik, QoS, dan medan bersama mengikuti
`kontrak_mqtt_v1.0.md`. Angka bertanda (usulan) boleh diubah sebelum kontrak dibekukan.

## 1. Nilai yang disepakati

| Butir | Nilai | Alasan |
|---|---|---|
| `chunk_size_byte` | 2048 (disetujui 5C) | setelah base64 tetap di bawah batas muatan 4096 byte |
| Laju `ota/chunk` | paling cepat 10/detik (usulan) | memberi waktu papan menulis flash |
| `timeout_unduh_s` | 300 (dari 5C) | dihitung sejak DOWNLOADING; firmware ±1 MB perlu ±1 menit |
| `timeout_self_test_s` | 90 (disetujui 5C) | cukup untuk menyambung WiFi + MQTT (30–40 detik) dan uji mandiri |
| `ota/ack` | satu pesan per potongan, QoS 1 (disetujui 5C) | paling mudah dilacak |
| Kirim ulang | potongan yang belum di-ack dikirim ulang paling banyak 3 putaran (dari 5C) | |
| `fw_crc32` | ada di manifes (dari 5C), tidak wajib diperiksa papan | verifikasi wajib tetap `fw_sha256` |
| Ukuran firmware maksimum | 4194304 byte | ukuran slot di `firmware/partisi.csv` |
| `fw_version_code` | mayor x 10000 + minor x 100 + patch (usulan) | `1.2.3` menjadi 10203 |

Potongan terakhir boleh lebih pendek dari `chunk_size_byte`. Nomor `seq` dimulai dari 0.

## 2. `ota/offer`: manifes dari 5C

Nilai nol dan teks dalam `<...>` adalah penanda, bukan angka sebenarnya.

```json
{
  "schema_version": "1.0",
  "campaign_id": "ota-0000-01",
  "device_id": "g07-b01",
  "ts": "2026-12-12T08:30:00Z",
  "fw_version": "0.0.0",
  "fw_version_code": 0,
  "fw_sha256": "<isi hash biner firmware>",
  "fw_crc32": "<isi CRC32 biner firmware>",
  "fw_size_byte": 0,
  "chunk_size_byte": 2048,
  "chunk_count": 0,
  "chunk_encoding": "base64",
  "min_fw_version_code": 0,
  "allow_downgrade": false,
  "timeout_unduh_s": 300,
  "timeout_self_test_s": 90,
  "catatan": ""
}
```

Pemeriksaan di papan:

| Pemeriksaan | Bila gagal |
|---|---|
| Medan lengkap, tipe benar, `device_id` cocok, `chunk_count` sesuai ukuran | FAILED, `manifes_tidak_sah` |
| `fw_version_code` lebih tinggi dari yang berjalan, kecuali `allow_downgrade` = `true` | FAILED, `versi_turun` |
| Versi yang berjalan tidak lebih rendah dari `min_fw_version_code` | FAILED, `manifes_tidak_sah` (usulan) |
| `fw_size_byte` muat di slot pasif | FAILED, `ukuran_melebihi_slot`; slot pasif tidak dihapus |
| Semua potongan tiba sebelum tenggat | FAILED, `unduh_tidak_lengkap` |
| `fw_sha256` cocok, diperiksa sebelum slot ditandai dapat di-boot | FAILED, `hash_tidak_cocok` |

## 3. `ota/chunk`: potongan dari 5C

```json
{
  "schema_version": "1.0",
  "campaign_id": "ota-0000-01",
  "device_id": "g07-b01",
  "seq": 0,
  "total": 0,
  "data": "<potongan biner tersandi base64>",
  "chunk_sha256": "<isi hash potongan ini>"
}
```

`chunk_sha256` dihitung dari byte asli, sebelum base64 (usulan). Papan menulis ke posisi
`seq x chunk_size_byte`, sehingga potongan ganda tidak merusak hasil.

## 4. `ota/ack` dan `ota/status`: dari 5A

Listing di Lampiran B tidak memuat semua medan wajib Lampiran A. Usulan: kedua topik ini tetap membawa
seluruh medan wajib supaya lolos aturan V3.

`ota/ack`:

```json
{
  "schema_version": "1.0",
  "device_id": "g07-b01",
  "msg_id": "g07-b01-000001-000000004",
  "ts": "2026-12-12T08:30:00Z",
  "ts_sync": true,
  "uptime_ms": 0,
  "fw_version": "0.0.0",
  "mode": "replay",
  "synthetic": false,
  "campaign_id": "ota-0000-01",
  "seq": 0,
  "diterima": true,
  "chunk_hash_cocok": true
}
```

Bila `diterima` atau `chunk_hash_cocok` bernilai `false`, 5C mengirim ulang potongan `seq` itu (usulan).

`ota/status`:

```json
{
  "schema_version": "1.0",
  "device_id": "g07-b01",
  "msg_id": "g07-b01-000001-000000005",
  "ts": "2026-12-12T08:30:00Z",
  "ts_sync": true,
  "uptime_ms": 0,
  "fw_version": "0.0.0",
  "mode": "replay",
  "synthetic": false,
  "campaign_id": "ota-0000-01",
  "state": "DOWNLOADING",
  "state_sebelumnya": "OFFERED",
  "alasan": null,
  "chunk_diterima": 0,
  "chunk_total": 0,
  "fw_version_berjalan": "0.0.0",
  "fw_version_sasaran": "0.0.0",
  "slot_aktif": "A",
  "slot_sasaran": "B"
}
```

Di luar kampanye, `campaign_id`, `fw_version_sasaran`, dan `slot_sasaran` bernilai `null` (usulan).

## 5. Sepuluh keadaan

| `state` | Kapan diterbitkan | `alasan` yang diizinkan |
|---|---|---|
| `IDLE` | saat boot dan setelah kampanye selesai | `null`, `kampanye_selesai`, `kampanye_dibatalkan` |
| `OFFERED` | manifes diterima dan diperiksa | `null` |
| `DOWNLOADING` | manifes lulus, slot pasif dihapus | `null` |
| `VERIFYING` | semua potongan diterima | `null` |
| `READY_TO_BOOT` | hash cocok, slot ditandai | `null` |
| `REBOOTING` | tepat sebelum mulai ulang | `null` |
| `SELF_TEST` | boot pertama dari slot baru | `null` |
| `CONFIRMED` | uji mandiri lulus | `null`, `rollback_selesai` |
| `FAILED` | gagal sebelum boot | `manifes_tidak_sah`, `versi_turun`, `ukuran_melebihi_slot`, `unduh_tidak_lengkap`, `hash_tidak_cocok`, `tulis_flash_gagal` |
| `ROLLED_BACK` | gagal setelah boot | `self_test_gagal`, `self_test_timeout`, `boot_gagal_watchdog` |

- Jalur berhasil: `IDLE` > `OFFERED` > `DOWNLOADING` > `VERIFYING` > `READY_TO_BOOT` > `REBOOTING` >
  `SELF_TEST` > `CONFIRMED` > `IDLE`.
- Gagal sebelum boot: `FAILED` > `IDLE`. Slot aktif tidak disentuh.
- Gagal setelah boot: `ROLLED_BACK` > `CONFIRMED` dengan `rollback_selesai` > `IDLE`.

## 6. Uji mandiri firmware baru

Ketiganya wajib lulus sebelum `CONFIRMED`:

1. Sedikitnya satu pembacaan ADC berhasil dan berada dalam rentang wajar. Rentang: [ISI], menunggu tipe
   sensor dan ADC.
2. Satu vektor acuan yang ditanam menghasilkan keluaran yang benar.
3. WiFi dan MQTT tersambung, dan satu pesan berhasil diterbitkan.

## 7. Riwayat versi

| Versi | Tanggal | Disetujui 5A | Disetujui 5C | Perubahan |
|---|---|---|---|---|
| 1.0 | [ISI] | [ISI] | [ISI] | Versi awal |
