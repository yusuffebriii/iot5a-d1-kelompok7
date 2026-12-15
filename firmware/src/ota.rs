//! Klien OTA sesuai kontrak/kontrak_ota_v1.0.md.
//!
//! Alur berhasil: IDLE > OFFERED > DOWNLOADING > VERIFYING > READY_TO_BOOT > REBOOTING >
//! SELF_TEST > CONFIRMED > IDLE. Potongan ditulis ke posisi `seq x chunk_size_byte` di slot
//! pasif, jadi potongan ganda atau tidak berurutan tidak merusak hasil. Slot aktif tidak pernah
//! disentuh. Firmware baru wajib lulus uji mandiri sebelum dikonfirmasi; bila gagal atau
//! terlambat, papan kembali ke slot lama (bootloader rollback).
//!
//! Keadaan yang harus bertahan melewati mulai ulang (kampanye, tahap) disimpan di NVS ruang "ota".

use crate::akuisisi;
use crate::inferensi::inferensi;
use crate::jaringan::{self, MqttKlien};
use crate::telemetri::{self, Penyusun, FW_VERSION};
use esp_idf_svc::mqtt::client::QoS;
use esp_idf_svc::nvs::{EspDefaultNvs, EspDefaultNvsPartition};
use esp_idf_svc::sys::{self, EspError};
use serde_json::Value;
use std::ffi::CStr;
use std::time::{Duration, Instant};
use std::{ptr, thread};

const RUANG_NVS: &str = "ota";
const UKURAN_POTONGAN_MAKS: usize = 2048;
const TIMEOUT_UNDUH_BAKU_S: u64 = 300;
const TIMEOUT_UJI_BAKU_S: u64 = 90;
/// Waktu memberi kesempatan pesan QoS 1 terakhir terkirim sebelum papan mulai ulang.
const JEDA_SEBELUM_MULAI_ULANG: Duration = Duration::from_secs(3);

/// Pesan OTA dari broker, diteruskan oleh callback MQTT ke lingkar utama.
pub enum Masuk {
    Offer(Vec<u8>),
    Chunk(Vec<u8>),
}

/// Tahap yang tersimpan di NVS supaya diketahui setelah mulai ulang.
mod tahap {
    /// Firmware baru sudah ditandai untuk boot, papan akan mulai ulang.
    pub const BOOT_BARU: &str = "boot_baru";
    /// Firmware baru gagal uji mandiri dan sudah memerintahkan rollback.
    pub const DIBATALKAN: &str = "dibatalkan";
}

struct Unduhan {
    id: String,
    versi: String,
    sha: [u8; 32],
    ukuran: usize,
    ukuran_potongan: usize,
    jumlah: usize,
    timeout_uji_s: u64,
    batas: Instant,
    partisi: *const sys::esp_partition_t,
    pegangan: sys::esp_ota_handle_t,
    diterima: Vec<bool>,
    n_diterima: usize,
}

/// Uji mandiri pada boot pertama dari slot baru.
struct UjiMandiri {
    id: String,
    asal: String,
    batas: Instant,
    terlapor: bool,
}

/// Laporan yang ditunda sampai MQTT tersambung (setelah boot).
enum Tunda {
    Tidak,
    /// Papan kembali ke slot lama setelah firmware baru gagal.
    Rollback { id: String, sasaran: String, alasan: String, perlu_rolled_back: bool },
}

pub struct Ota {
    nvs: EspDefaultNvs,
    state: &'static str,
    unduhan: Option<Unduhan>,
    uji: Option<UjiMandiri>,
    tunda: Tunda,
}

impl Ota {
    /// Periksa hasil kampanye sebelumnya (dari NVS dan status partisi) saat boot.
    pub fn mulai(partisi: &EspDefaultNvsPartition) -> Result<Self, EspError> {
        let nvs = EspDefaultNvs::new(partisi.clone(), RUANG_NVS, true)?;
        let mut ota = Self { nvs, state: "IDLE", unduhan: None, uji: None, tunda: Tunda::Tidak };

        let tahap = ota.baca("tahap");
        if menunggu_konfirmasi() {
            let id = ota.baca("kamp");
            let asal = ota.baca("asal");
            let t = ota.baca("t_uji").parse().unwrap_or(TIMEOUT_UJI_BAKU_S);
            log::info!("OTA: boot pertama dari slot baru, uji mandiri paling lama {t} detik");
            ota.state = "SELF_TEST";
            ota.uji = Some(UjiMandiri {
                id,
                asal,
                batas: Instant::now() + Duration::from_secs(t),
                terlapor: false,
            });
        } else if !tahap.is_empty() && ada_slot_dibatalkan() {
            let alasan = match ota.baca("alasan") {
                a if a.is_empty() => "boot_gagal_watchdog".to_owned(),
                a => a,
            };
            log::warn!("OTA: firmware baru dibatalkan ({alasan}), papan kembali ke slot lama");
            ota.tunda = Tunda::Rollback {
                id: ota.baca("kamp"),
                sasaran: ota.baca("sasaran"),
                alasan,
                perlu_rolled_back: tahap != tahap::DIBATALKAN,
            };
        } else if !tahap.is_empty() {
            // Kampanye lama sudah selesai (misalnya papan mati tepat setelah konfirmasi).
            ota.hapus_catatan();
        }
        Ok(ota)
    }

    /// Topik yang perlu dilanggan setiap kali MQTT tersambung.
    pub fn topik_langganan() -> [String; 2] {
        [telemetri::topik("ota/offer"), telemetri::topik("ota/chunk")]
    }

    /// Dipanggil setiap MQTT (baru) tersambung: terbitkan keadaan saat ini.
    pub fn saat_tersambung(&mut self, k: &mut MqttKlien, p: &mut Penyusun) {
        match std::mem::replace(&mut self.tunda, Tunda::Tidak) {
            Tunda::Rollback { id, sasaran, alasan, perlu_rolled_back } => {
                if perlu_rolled_back {
                    self.kirim_status(k, p, "ROLLED_BACK", "SELF_TEST", Some(&alasan),
                        Some(&id), Some(&sasaran), 0, 0);
                }
                self.kirim_status(k, p, "CONFIRMED", "ROLLED_BACK", Some("rollback_selesai"),
                    Some(&id), Some(&sasaran), 0, 0);
                self.kirim_status(k, p, "IDLE", "CONFIRMED", Some("kampanye_selesai"),
                    None, None, 0, 0);
                self.hapus_catatan();
                self.state = "IDLE";
            }
            Tunda::Tidak => {
                if self.uji.is_none() && self.unduhan.is_none() {
                    self.kirim_status(k, p, self.state, "IDLE", None, None, None, 0, 0);
                }
            }
        }
    }

    pub fn tangani(&mut self, pesan: Masuk, k: &mut MqttKlien, p: &mut Penyusun) {
        match pesan {
            Masuk::Offer(b) => self.tangani_offer(&b, k, p),
            Masuk::Chunk(b) => self.tangani_chunk(&b, k, p),
        }
    }

    /// Diperiksa berkala: tenggat unduh dan uji mandiri.
    pub fn periksa(&mut self, k: &mut MqttKlien, p: &mut Penyusun) {
        if let Some(u) = &self.unduhan {
            if Instant::now() > u.batas {
                let (n, total) = (u.n_diterima, u.jumlah);
                log::warn!("OTA: unduhan belum lengkap ({n}/{total}) saat tenggat");
                self.gagal(k, p, "unduh_tidak_lengkap", n, total);
            }
        }
        if self.uji.is_some() {
            self.jalankan_uji(k, p);
        }
    }

    // ------------------------------------------------------------------ offer

    fn tangani_offer(&mut self, b: &[u8], k: &mut MqttKlien, p: &mut Penyusun) {
        let Ok(m) = serde_json::from_slice::<Value>(b) else {
            log::warn!("OTA: manifes bukan JSON");
            self.kirim_status(k, p, "FAILED", self.state, Some("manifes_tidak_sah"),
                None, None, 0, 0);
            self.kirim_status(k, p, "IDLE", "FAILED", Some("kampanye_dibatalkan"),
                None, None, 0, 0);
            return;
        };
        let id = m["campaign_id"].as_str().unwrap_or("").to_owned();
        let versi = m["fw_version"].as_str().unwrap_or("").to_owned();

        if self.uji.is_some() {
            log::warn!("OTA: manifes {id} diabaikan, uji mandiri sedang berjalan");
            return;
        }
        if let Some(u) = &self.unduhan {
            if u.id == id {
                log::info!("OTA: manifes {id} diterima ulang, unduhan diteruskan");
                return;
            }
            log::warn!("OTA: kampanye {} dihentikan, diganti {id}", u.id);
            self.batalkan_unduhan();
        }

        let sasaran = Some(versi.as_str());
        let tolak = |ota: &mut Self, k: &mut MqttKlien, p: &mut Penyusun, alasan: &str| {
            log::warn!("OTA: manifes {id} ditolak ({alasan})");
            ota.kirim_status(k, p, "FAILED", "IDLE", Some(alasan), Some(&id), sasaran, 0, 0);
            ota.kirim_status(k, p, "IDLE", "FAILED", Some("kampanye_dibatalkan"),
                None, None, 0, 0);
            ota.state = "IDLE";
        };

        let ukuran = m["fw_size_byte"].as_u64().unwrap_or(0) as usize;
        let ukuran_potongan = m["chunk_size_byte"].as_u64().unwrap_or(0) as usize;
        let jumlah = m["chunk_count"].as_u64().unwrap_or(0) as usize;
        let kode = m["fw_version_code"].as_u64();
        let min_kode = m["min_fw_version_code"].as_u64().unwrap_or(0);
        let turun_boleh = m["allow_downgrade"].as_bool().unwrap_or(false);
        let sha = m["fw_sha256"].as_str().and_then(hex32);
        let lengkap = !id.is_empty()
            && !versi.is_empty()
            && m["device_id"].as_str() == Some(telemetri::DEVICE_ID)
            && m["chunk_encoding"].as_str() == Some("base64")
            && ukuran > 0
            && (1..=UKURAN_POTONGAN_MAKS).contains(&ukuran_potongan)
            && jumlah == ukuran.div_ceil(ukuran_potongan.max(1))
            && kode.is_some()
            && sha.is_some();
        let berjalan = u64::from(kode_versi(FW_VERSION));
        if !lengkap || berjalan < min_kode {
            return tolak(self, k, p, "manifes_tidak_sah");
        }
        let (kode, sha) = (kode.unwrap_or(0), sha.unwrap_or([0; 32]));
        if kode <= berjalan && !turun_boleh {
            return tolak(self, k, p, "versi_turun");
        }

        let partisi = unsafe { sys::esp_ota_get_next_update_partition(ptr::null()) };
        if partisi.is_null() || ukuran > unsafe { (*partisi).size } as usize {
            return tolak(self, k, p, "ukuran_melebihi_slot");
        }

        self.kirim_status(k, p, "OFFERED", "IDLE", None, Some(&id), sasaran, 0, jumlah as u32);
        self.state = "OFFERED";

        // esp_ota_begin menghapus slot pasif sebesar ukuran firmware (beberapa detik).
        let mut pegangan: sys::esp_ota_handle_t = 0;
        if let Err(e) = sys::esp!(unsafe { sys::esp_ota_begin(partisi, ukuran, &mut pegangan) }) {
            log::error!("OTA: gagal menyiapkan slot pasif: {e}");
            self.kirim_status(k, p, "FAILED", "OFFERED", Some("tulis_flash_gagal"),
                Some(&id), sasaran, 0, jumlah as u32);
            self.kirim_status(k, p, "IDLE", "FAILED", Some("kampanye_dibatalkan"),
                None, None, 0, 0);
            self.state = "IDLE";
            return;
        }

        let t_unduh = m["timeout_unduh_s"].as_u64().unwrap_or(TIMEOUT_UNDUH_BAKU_S);
        let t_uji = m["timeout_self_test_s"].as_u64().unwrap_or(TIMEOUT_UJI_BAKU_S);
        log::info!(
            "OTA: kampanye {id}, versi {versi}, {ukuran} byte dalam {jumlah} potongan ke {}",
            nama_partisi(partisi)
        );
        self.unduhan = Some(Unduhan {
            id: id.clone(),
            versi: versi.clone(),
            sha,
            ukuran,
            ukuran_potongan,
            jumlah,
            timeout_uji_s: t_uji,
            batas: Instant::now() + Duration::from_secs(t_unduh),
            partisi,
            pegangan,
            diterima: vec![false; jumlah],
            n_diterima: 0,
        });
        self.kirim_status(k, p, "DOWNLOADING", "OFFERED", None, Some(&id), sasaran,
            0, jumlah as u32);
        self.state = "DOWNLOADING";
    }

    // ------------------------------------------------------------------ chunk

    fn tangani_chunk(&mut self, b: &[u8], k: &mut MqttKlien, p: &mut Penyusun) {
        let Ok(m) = serde_json::from_slice::<Value>(b) else {
            log::warn!("OTA: potongan bukan JSON, diabaikan");
            return;
        };
        let id = m["campaign_id"].as_str().unwrap_or("");
        let Some(seq) = m["seq"].as_u64().map(|s| s as usize) else {
            log::warn!("OTA: potongan tanpa seq, diabaikan");
            return;
        };
        let Some(u) = self.unduhan.as_mut().filter(|u| u.id == id) else {
            // Potongan sisa kampanye lama atau datang sebelum manifes.
            log::warn!("OTA: potongan {seq} kampanye {id} tidak sedang diunduh, diabaikan");
            return;
        };

        let id = u.id.clone();
        let (diterima, cocok) = if seq >= u.jumlah {
            (false, false)
        } else {
            let harap = if seq + 1 == u.jumlah {
                u.ukuran - seq * u.ukuran_potongan
            } else {
                u.ukuran_potongan
            };
            let data = m["data"].as_str().and_then(base64);
            let sha = m["chunk_sha256"].as_str().and_then(hex32);
            match (data, sha) {
                (Some(d), Some(s)) if d.len() == harap && sha256(&d) == s => {
                    if u.diterima[seq] {
                        (true, true)
                    } else {
                        let posisi = seq * u.ukuran_potongan;
                        let hasil = sys::esp!(unsafe {
                            sys::esp_ota_write_with_offset(
                                u.pegangan,
                                d.as_ptr().cast(),
                                d.len(),
                                posisi as u32,
                            )
                        });
                        match hasil {
                            Ok(()) => {
                                u.diterima[seq] = true;
                                u.n_diterima += 1;
                                (true, true)
                            }
                            Err(e) => {
                                log::error!("OTA: gagal menulis potongan {seq}: {e}");
                                let (n, total) = (u.n_diterima, u.jumlah);
                                let ack = p.ota_ack("replay", &id, seq, false, true);
                                k.terbit(&telemetri::topik("ota/ack"), QoS::AtLeastOnce, false, &ack);
                                self.gagal(k, p, "tulis_flash_gagal", n, total);
                                return;
                            }
                        }
                    }
                }
                (Some(d), Some(_)) if d.len() == harap => (false, false),
                _ => (false, false),
            }
        };
        if !diterima {
            log::warn!("OTA: potongan {seq} ditolak (hash atau panjang tidak cocok)");
        }
        let ack = p.ota_ack("replay", &id, seq, diterima, cocok);
        k.terbit(&telemetri::topik("ota/ack"), QoS::AtLeastOnce, false, &ack);

        let Some(u) = self.unduhan.as_ref() else { return };
        if u.n_diterima > 0 && (u.n_diterima % 100 == 0 || u.n_diterima == u.jumlah) {
            log::info!("OTA: {}/{} potongan diterima", u.n_diterima, u.jumlah);
        }
        if u.n_diterima == u.jumlah {
            self.selesaikan_unduhan(k, p);
        }
    }

    fn selesaikan_unduhan(&mut self, k: &mut MqttKlien, p: &mut Penyusun) {
        let Some(u) = self.unduhan.take() else { return };
        let sasaran = Some(u.versi.as_str());
        let total = u.jumlah as u32;
        self.kirim_status(k, p, "VERIFYING", "DOWNLOADING", None, Some(&u.id), sasaran,
            total, total);
        self.state = "VERIFYING";

        let sah = match sha256_partisi(u.partisi, u.ukuran) {
            Ok(h) => h == u.sha,
            Err(e) => {
                log::error!("OTA: gagal membaca slot pasif: {e}");
                false
            }
        };
        if !sah {
            log::warn!("OTA: SHA-256 firmware tidak cocok dengan manifes");
            unsafe { sys::esp_ota_abort(u.pegangan) };
            self.kirim_status(k, p, "FAILED", "VERIFYING", Some("hash_tidak_cocok"),
                Some(&u.id), sasaran, total, total);
            self.kirim_status(k, p, "IDLE", "FAILED", Some("kampanye_dibatalkan"),
                None, None, 0, 0);
            self.state = "IDLE";
            return;
        }
        // esp_ota_end memeriksa struktur image; slot baru baru ditandai setelah semuanya sah.
        let akhir = sys::esp!(unsafe { sys::esp_ota_end(u.pegangan) })
            .and_then(|()| sys::esp!(unsafe { sys::esp_ota_set_boot_partition(u.partisi) }));
        if let Err(e) = akhir {
            log::error!("OTA: image tidak dapat ditandai untuk boot: {e}");
            self.kirim_status(k, p, "FAILED", "VERIFYING", Some("tulis_flash_gagal"),
                Some(&u.id), sasaran, total, total);
            self.kirim_status(k, p, "IDLE", "FAILED", Some("kampanye_dibatalkan"),
                None, None, 0, 0);
            self.state = "IDLE";
            return;
        }

        self.kirim_status(k, p, "READY_TO_BOOT", "VERIFYING", None, Some(&u.id), sasaran,
            total, total);
        self.tulis("kamp", &u.id);
        self.tulis("asal", FW_VERSION);
        self.tulis("sasaran", &u.versi);
        self.tulis("t_uji", &u.timeout_uji_s.to_string());
        self.tulis("alasan", "");
        self.tulis("tahap", tahap::BOOT_BARU);
        self.kirim_status(k, p, "REBOOTING", "READY_TO_BOOT", None, Some(&u.id), sasaran,
            total, total);
        log::info!("OTA: firmware {} sah, mulai ulang ke {}", u.versi, nama_partisi(u.partisi));
        thread::sleep(JEDA_SEBELUM_MULAI_ULANG);
        unsafe { sys::esp_restart() };
    }

    // ------------------------------------------------------------- uji mandiri

    fn jalankan_uji(&mut self, k: &mut MqttKlien, p: &mut Penyusun) {
        let Some(uji) = self.uji.as_mut() else { return };
        let (id, sasaran) = (uji.id.clone(), FW_VERSION);

        if Instant::now() > uji.batas {
            return self.batalkan_firmware(k, p, "self_test_timeout");
        }
        // Butir 3 kontrak: WiFi dan MQTT tersambung, dan satu pesan berhasil diterbitkan.
        if !jaringan::mqtt_tersambung() {
            return;
        }
        if !uji.terlapor {
            let terkirim = self.kirim_status(k, p, "SELF_TEST", "REBOOTING", None, Some(&id),
                Some(sasaran), 0, 0);
            if !terkirim {
                return;
            }
            if let Some(u) = self.uji.as_mut() {
                u.terlapor = true;
            }
        }

        // Butir 2: vektor acuan yang ditanam menghasilkan keluaran yang benar.
        let c = akuisisi::replay(0);
        let benar = inferensi(&c.fitur).label_idx == c.label_acuan;
        // Butir 1 (pembacaan ADC) belum berlaku: papan berjalan dalam mode replay tanpa sensor.
        let gagal_sengaja = cfg!(feature = "failtest");
        if !benar || gagal_sengaja {
            if gagal_sengaja {
                log::warn!("OTA: firmware failtest, uji mandiri sengaja digagalkan");
            }
            return self.batalkan_firmware(k, p, "self_test_gagal");
        }

        if let Err(e) = sys::esp!(unsafe { sys::esp_ota_mark_app_valid_cancel_rollback() }) {
            log::error!("OTA: konfirmasi firmware gagal: {e}");
            return;
        }
        log::info!("OTA: uji mandiri lulus, firmware {FW_VERSION} dikonfirmasi");
        self.uji = None;
        self.hapus_catatan();
        self.kirim_status(k, p, "CONFIRMED", "SELF_TEST", None, Some(&id), Some(sasaran), 0, 0);
        self.kirim_status(k, p, "IDLE", "CONFIRMED", Some("kampanye_selesai"), None, None, 0, 0);
        self.state = "IDLE";
    }

    fn batalkan_firmware(&mut self, k: &mut MqttKlien, p: &mut Penyusun, alasan: &str) {
        let Some(uji) = self.uji.take() else { return };
        log::warn!("OTA: uji mandiri gagal ({alasan}), kembali ke firmware {}", uji.asal);
        self.tulis("alasan", alasan);
        let terkirim = self.kirim_status(k, p, "ROLLED_BACK", "SELF_TEST", Some(alasan),
            Some(&uji.id), Some(FW_VERSION), 0, 0);
        // Bila ROLLED_BACK sudah terkirim, firmware lama cukup melaporkan CONFIRMED.
        if terkirim {
            self.tulis("tahap", tahap::DIBATALKAN);
        }
        thread::sleep(JEDA_SEBELUM_MULAI_ULANG);
        unsafe { sys::esp_ota_mark_app_invalid_rollback_and_reboot() };
        // Hanya sampai di sini bila tidak ada slot lain yang sah.
        log::error!("OTA: rollback tidak dapat dilakukan");
    }

    // ----------------------------------------------------------------- bantuan

    fn gagal(&mut self, k: &mut MqttKlien, p: &mut Penyusun, alasan: &str, n: usize, total: usize) {
        let (id, versi) = match &self.unduhan {
            Some(u) => (u.id.clone(), u.versi.clone()),
            None => return,
        };
        self.batalkan_unduhan();
        self.kirim_status(k, p, "FAILED", "DOWNLOADING", Some(alasan), Some(&id), Some(&versi),
            n as u32, total as u32);
        self.kirim_status(k, p, "IDLE", "FAILED", Some("kampanye_dibatalkan"), None, None, 0, 0);
        self.state = "IDLE";
    }

    fn batalkan_unduhan(&mut self) {
        if let Some(u) = self.unduhan.take() {
            unsafe { sys::esp_ota_abort(u.pegangan) };
        }
    }

    #[allow(clippy::too_many_arguments)]
    fn kirim_status(
        &mut self,
        k: &mut MqttKlien,
        p: &mut Penyusun,
        state: &'static str,
        sebelumnya: &str,
        alasan: Option<&str>,
        kampanye: Option<&str>,
        sasaran: Option<&str>,
        diterima: u32,
        total: u32,
    ) -> bool {
        log::info!("OTA: {sebelumnya} > {state}{}", alasan.map_or(String::new(), |a| format!(" ({a})")));
        // Firmware sasaran yang sedang berjalan (SELF_TEST, CONFIRMED) ada di slot aktif;
        // selain itu sasaran adalah slot pasif.
        let aktif = telemetri::slot_aktif();
        let pasif = if aktif == "A" { "B" } else { "A" };
        let slot_sasaran = kampanye.map(|_| if sasaran == Some(FW_VERSION) { aktif } else { pasif });
        let muatan = p.ota_status(
            "replay", state, sebelumnya, alasan, kampanye, sasaran, slot_sasaran, diterima, total,
        );
        k.terbit(&telemetri::topik("ota/status"), QoS::AtLeastOnce, false, &muatan)
    }

    fn baca(&self, kunci: &str) -> String {
        let mut b = [0u8; 65];
        self.nvs.get_str(kunci, &mut b).ok().flatten().unwrap_or("").to_owned()
    }

    fn tulis(&self, kunci: &str, nilai: &str) {
        if let Err(e) = self.nvs.set_str(kunci, nilai) {
            log::error!("OTA: gagal menyimpan {kunci} ke NVS: {e}");
        }
    }

    fn hapus_catatan(&self) {
        for kunci in ["tahap", "kamp", "asal", "sasaran", "t_uji", "alasan"] {
            let _ = self.nvs.remove(kunci);
        }
    }
}

/// `true` bila firmware yang berjalan baru dipasang lewat OTA dan belum dikonfirmasi.
fn menunggu_konfirmasi() -> bool {
    let jalan = unsafe { sys::esp_ota_get_running_partition() };
    let mut keadaan: sys::esp_ota_img_states_t = 0;
    let hasil = unsafe { sys::esp_ota_get_state_partition(jalan, &mut keadaan) };
    hasil == sys::ESP_OK && keadaan == sys::esp_ota_img_states_t_ESP_OTA_IMG_PENDING_VERIFY
}

fn ada_slot_dibatalkan() -> bool {
    !unsafe { sys::esp_ota_get_last_invalid_partition() }.is_null()
}

fn nama_partisi(p: *const sys::esp_partition_t) -> String {
    if p.is_null() {
        return "tidak ada".into();
    }
    unsafe { CStr::from_ptr((*p).label.as_ptr()) }.to_string_lossy().into_owned()
}

/// "1.2.0-failtest" menjadi 10200 (mayor x 10000 + minor x 100 + patch).
pub fn kode_versi(versi: &str) -> u32 {
    let inti = versi.split(['-', '+']).next().unwrap_or("");
    let mut bagian = inti.split('.').map(|s| s.parse::<u32>().unwrap_or(0));
    let (a, b, c) = (
        bagian.next().unwrap_or(0),
        bagian.next().unwrap_or(0),
        bagian.next().unwrap_or(0),
    );
    a * 10000 + b * 100 + c
}

fn hex32(s: &str) -> Option<[u8; 32]> {
    let s = s.trim();
    if s.len() != 64 {
        return None;
    }
    let mut o = [0u8; 32];
    for (i, b) in o.iter_mut().enumerate() {
        *b = u8::from_str_radix(s.get(i * 2..i * 2 + 2)?, 16).ok()?;
    }
    Some(o)
}

fn base64(s: &str) -> Option<Vec<u8>> {
    fn nilai(c: u8) -> Option<u32> {
        Some(match c {
            b'A'..=b'Z' => c - b'A',
            b'a'..=b'z' => c - b'a' + 26,
            b'0'..=b'9' => c - b'0' + 52,
            b'+' => 62,
            b'/' => 63,
            _ => return None,
        } as u32)
    }
    let b: Vec<u8> = s.bytes().filter(|c| !c.is_ascii_whitespace()).collect();
    if b.len() % 4 != 0 {
        return None;
    }
    let mut o = Vec::with_capacity(b.len() / 4 * 3);
    for (i, kelompok) in b.chunks(4).enumerate() {
        let terakhir = i + 1 == b.len() / 4;
        let isi = kelompok.iter().take_while(|&&c| c != b'=').count();
        if isi < 2 || (isi < 4 && !terakhir) || kelompok[isi..].iter().any(|&c| c != b'=') {
            return None;
        }
        let mut n = 0u32;
        for &c in &kelompok[..isi] {
            n = (n << 6) | nilai(c)?;
        }
        n <<= 6 * (4 - isi) as u32;
        let byte = [(n >> 16) as u8, (n >> 8) as u8, n as u8];
        o.extend_from_slice(&byte[..isi - 1]);
    }
    Some(o)
}

fn sha256(data: &[u8]) -> [u8; 32] {
    let mut o = [0u8; 32];
    unsafe { sys::mbedtls_sha256(data.as_ptr(), data.len(), o.as_mut_ptr(), 0) };
    o
}

/// SHA-256 dari `ukuran` byte pertama partisi, dibaca langsung dari flash.
fn sha256_partisi(p: *const sys::esp_partition_t, ukuran: usize) -> Result<[u8; 32], EspError> {
    let mut ctx = sys::mbedtls_sha256_context::default();
    let mut buf = vec![0u8; 4096];
    let mut o = [0u8; 32];
    unsafe {
        sys::mbedtls_sha256_init(&mut ctx);
        sys::mbedtls_sha256_starts(&mut ctx, 0);
        let mut posisi = 0;
        while posisi < ukuran {
            let n = (ukuran - posisi).min(buf.len());
            if let Err(e) = sys::esp!(sys::esp_partition_read(p, posisi, buf.as_mut_ptr().cast(), n)) {
                sys::mbedtls_sha256_free(&mut ctx);
                return Err(e);
            }
            sys::mbedtls_sha256_update(&mut ctx, buf.as_ptr(), n);
            posisi += n;
        }
        sys::mbedtls_sha256_finish(&mut ctx, o.as_mut_ptr());
        sys::mbedtls_sha256_free(&mut ctx);
    }
    Ok(o)
}
