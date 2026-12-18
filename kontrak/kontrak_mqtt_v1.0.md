# Kontrak Topik dan Muatan MQTT v1.0

**Status: DRAF FINAL. Seluruh parameter teknis sudah disepakati 5A dan 5C (pesan 12-12-2026); tinggal pengisian nama perwakilan dan pembekuan resmi M2.**

Disalin dan dilengkapi dari Lampiran A panduan penugasan. Seluruh nilai yang semula diusulkan 5A
telah disetujui 5C (12-12-2026).

## 1. Nilai yang disepakati

| Butir | Nilai | Status |
|---|---|---|
| `tenant` | `kel-07` | dari 5C; [PERLU VERIFIKASI] panduan: ditetapkan dosen |
| `device_id` | `g07-b01` | dari 5C; papan berikutnya `g07-b02` |
| Alamat dan port broker | `caboose.proxy.rlwy.net:13537` (Railway; semula `85.211.192.117:1883` di Azure sampai 16-12-2026) | dari 5C |
| TLS | tidak (port 1883) | disepakati 5A & 5C; keamanan pakai akun per papan + ACL broker (dicatat sebagai keterbatasan laporan) |
| Nama pengguna MQTT | sama dengan `device_id` | dari 5C |
| Ukuran muatan maksimum | 4096 byte | disetujui 5C |
| `schema_version` | `"1.0"` | tetap |

Kata sandi broker **tidak** ditulis di sini. 5C memberikannya langsung; 5A menyimpannya di
`firmware/rahasia.toml` (masuk `.gitignore`) lalu ke NVS papan, tidak di dalam biner firmware.

## 2. Topik

Pola: `iot5/{tenant}/{device_id}/{kategori}/{subtopik}`

Contoh: `iot5/kel-07/g07-b01/telemetry/inference`

| Subtopik | Terbit | QoS | Retained | Laju maksimum |
|---|---|---|---|---|
| `telemetry/inference` | 5A | 1 | tidak | 1/detik |
| `telemetry/raw` | 5A | 0 | tidak | 10/detik |
| `telemetry/health` | 5A | 1 | tidak | 1/menit |
| `event/alarm` | 5A | 1 | tidak | saat kejadian, jeda minimum 10 detik per `jenis` |
| `ota/status` | 5A | 1 | tidak | setiap transisi keadaan |
| `ota/ack` | 5A | 1 | tidak | satu per potongan |
| `ota/offer` | 5C | 1 | tidak | setiap kampanye |
| `ota/chunk` | 5C | 1 | tidak | 10/detik |
| `state/online` | 5A | 1 | **ya** | saat sambung dan putus |

Laju dibatasi di sisi pengirim. Hak akses papan hanya `iot5/kel-07/g07-b01/#`. Isi topik
`ota/*` diatur di `kontrak_ota_v1.0.md`.

## 3. Medan wajib pada setiap muatan dari perangkat

Muatan berformat JSON UTF-8.

| Medan | Tipe | Aturan |
|---|---|---|
| `schema_version` | string | `"1.0"` |
| `device_id` | string | sama dengan yang ada di topik |
| `msg_id` | string | unik per perangkat; `{device_id}-{nomor boot 6 angka}-{urutan 9 angka}` |
| `ts` | string | UTC ISO 8601, mis. `"2026-12-12T08:30:00Z"` |
| `ts_sync` | boolean | `false` bila jam belum tersinkronisasi; platform lalu memakai waktu terima |
| `uptime_ms` | integer | milidetik sejak boot |
| `fw_version` | string | versi firmware yang berjalan |
| `mode` | string | `"replay"` atau `"live"` |
| `synthetic` | boolean | `true` hanya untuk penerbit tiruan dan uji beban |

Nomor boot disimpan di NVS supaya `msg_id` tidak berulang setelah papan dimulai ulang.

## 4. Muatan per topik

Semua angka di contoh bersifat ilustratif, bukan hasil pengukuran.

### 4.1 `telemetry/inference`

```json
{
  "schema_version": "1.0",
  "device_id": "g07-b01",
  "msg_id": "g07-b01-000001-000000001",
  "ts": "2026-12-12T08:30:00Z",
  "ts_sync": true,
  "uptime_ms": 0,
  "fw_version": "0.0.0",
  "mode": "replay",
  "synthetic": false,
  "model_id": "P1-v1",
  "model_sha256": "<isi hash berkas bobot>",
  "tugas": "klasifikasi",
  "label": "ace-0.1",
  "label_idx": 0,
  "skor": [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
  "nilai": null,
  "nilai_satuan": null,
  "latensi_inferensi_us": 0,
  "sumber_cuplikan": "D1:day-4-afternoon:exp000"
}
```

- `skor`: 12 peluang softmax, tanpa satuan, rentang 0 sampai 1, urut menurut `label_idx`.
- `latensi_inferensi_us`: mikrodetik, rentang 0 sampai 1000000.
- `sumber_cuplikan`: `D1:{batch}:exp{nomor}` pada mode `replay`, `null` pada mode `live`.
- `nilai` dan `nilai_satuan` selalu `null` karena tugas D1 adalah klasifikasi.

| `label_idx` | `label` | `label_idx` | `label` |
|---|---|---|---|
| 0 | `ace-0.1` | 6 | `ace-1` |
| 1 | `ace-0.1-eth-0.1` | 7 | `ace-1-eth-0.1` |
| 2 | `ace-0.1-eth-0.3` | 8 | `air` |
| 3 | `ace-0.1-eth-1` | 9 | `eth-0.1` |
| 4 | `ace-0.3` | 10 | `eth-0.3` |
| 5 | `ace-0.3-eth-0.1` | 11 | `eth-1` |

`ace` = aseton, `eth` = etanol, angka = konsentrasi dalam vol.%, `air` = udara.

### 4.2 `telemetry/raw`

```json
{
  "schema_version": "1.0",
  "device_id": "g07-b01",
  "msg_id": "g07-b01-000001-000000002",
  "ts": "2026-12-12T08:30:00Z",
  "ts_sync": true,
  "uptime_ms": 0,
  "fw_version": "0.0.0",
  "mode": "live",
  "synthetic": false,
  "kanal": ["s00"],
  "nilai_adc": [0],
  "nilai_satuan": "LSB",
  "resistansi_kohm": [0.0],
  "suhu_c": null,
  "kelembapan_rh": null,
  "catatan": ""
}
```

Jumlah dan tipe sensor: [ISI], menunggu ketentuan dosen. Daftar `kanal` tetap selama satu sesi, dan
ketiga larik selalu sama panjang. `suhu_c` dalam derajat Celsius, `kelembapan_rh` dalam persen.

### 4.3 `telemetry/health`

Medan tambahan:

| Medan | Tipe | Satuan | Rentang |
|---|---|---|---|
| `heap_bebas_byte` | integer | byte | 0 atau lebih |
| `rssi_dbm` | integer | dBm | -127 sampai 0 |
| `reconnect_count` | integer | kali sejak boot | 0 atau lebih |
| `publish_gagal_count` | integer | kali sejak boot | 0 atau lebih |
| `reset_reason` | string | - | - |
| `slot_aktif` | string | - | `"A"` atau `"B"` |

### 4.4 `event/alarm`

Medan tambahan: `jenis`, `tingkat` (`"info"`, `"peringatan"`, `"kritis"`), `nilai_pemicu`, `ambang`, dan
`pesan` (paling banyak 120 karakter, wajib dibersihkan platform sebelum ditampilkan).

| `jenis` (dari 5C) | Satuan `nilai_pemicu` dan `ambang` | Berlaku di |
|---|---|---|
| `heap_rendah` | byte | replay dan live |
| `publish_gagal_beruntun` | jumlah publikasi gagal berturut-turut | replay dan live |
| `sensor_di_luar_rentang` | [ISI] menunggu tipe sensor | live |
| `ambang_gas` | [ISI] menunggu tipe sensor | live |
| `pemanasan_belum_selesai` | detik sejak sensor menyala | live |
| `inferensi_lambat` | mikrodetik (`nilai_pemicu` = latensi, `ambang` = batas) | replay dan live; **disetujui 5C & masuk skema** |

Nilai ambang setiap jenis: [ISI].

### 4.5 `state/online` (retained)

```json
{
  "schema_version": "1.0",
  "device_id": "g07-b01",
  "msg_id": "g07-b01-000001-000000003",
  "ts": "2026-12-12T08:30:00Z",
  "ts_sync": true,
  "uptime_ms": 0,
  "fw_version": "0.0.0",
  "mode": "replay",
  "synthetic": false,
  "status": "online",
  "alasan": "boot",
  "slot_aktif": "A"
}
```

| Keadaan | `status` | `alasan` | Pengirim |
|---|---|---|---|
| Tersambung | `online` | `boot` | perangkat |
| Dimatikan dengan benar | `offline` | `shutdown` | perangkat, sebelum memutus sambungan |
| Hilang kontak | `offline` | `will` | broker, dari pesan wasiat |

Pesan wasiat dibuat saat papan tersambung, jadi `ts` di dalamnya adalah waktu sambung. Untuk
`alasan: "will"`, platform memakai waktu terima sebagai waktu putus.

## 5. Aturan validasi platform

| Kode | Keadaan | Tindakan |
|---|---|---|
| V1 | Bukan JSON sah | tolak, `json_tidak_sah` |
| V2 | `schema_version` tidak dikenal | tolak, `versi_tidak_dikenal` |
| V3 | Medan wajib hilang | tolak, `medan_hilang` beserta nama medan |
| V4 | Tipe salah | tolak, `tipe_salah` |
| V5 | `device_id` berbeda dengan topik | tolak, `id_tidak_cocok` |
| V6 | Lebih dari 4096 byte | tolak, `terlalu_besar` |
| V7 | `msg_id` sudah ada untuk perangkat itu | buang sebagai duplikat, hitung terpisah dari penolakan |
| V8 | Angka di luar rentang | simpan, tandai `di_luar_rentang` |

Setiap pesan yang ditolak disimpan utuh beserta alasannya.

## 6. Riwayat versi

| Versi | Tanggal | Disetujui 5A | Disetujui 5C | Perubahan |
|---|---|---|---|---|
| 1.0 | [ISI] | [ISI] | [ISI] | Versi awal |
