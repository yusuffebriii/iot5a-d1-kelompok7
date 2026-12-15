//! Sambungan WiFi, penyamaan jam (SNTP), dan klien MQTT (kontrak v1.0).
//! WiFi berjalan di utas sendiri; MQTT memakai enqueue non-blocking sehingga
//! inferensi tetap berjalan walaupun broker hilang selama beberapa menit.

use crate::ota::Masuk;
use crate::simpanan;
use crate::telemetri;
use esp_idf_svc::eventloop::EspSystemEventLoop;
use esp_idf_svc::hal::modem::Modem;
use esp_idf_svc::mqtt::client::{
    Details, EspMqttClient, EventPayload, LwtConfiguration, MqttClientConfiguration, QoS,
};
use esp_idf_svc::sntp::EspSntp;
use esp_idf_svc::sys::{EspError, ESP_ERR_INVALID_ARG};
use esp_idf_svc::wifi::{
    AuthMethod, BlockingWifi, ClientConfiguration, Configuration, EspWifi,
};
use std::sync::atomic::{AtomicBool, AtomicI32, AtomicU32, Ordering::Relaxed};
use std::sync::mpsc::SyncSender;
use std::{thread, time::Duration};

static WIFI_TERSAMBUNG: AtomicBool = AtomicBool::new(false);
static WAKTU_SINKRON: AtomicBool = AtomicBool::new(false);
static RSSI_DBM: AtomicI32 = AtomicI32::new(-127);

static MQTT_TERSAMBUNG: AtomicBool = AtomicBool::new(false);
static MQTT_PERNAH_SAMBUNG: AtomicBool = AtomicBool::new(false);
static MQTT_PERLU_ONLINE: AtomicBool = AtomicBool::new(false);
static RECONNECT_COUNT: AtomicU32 = AtomicU32::new(0);

const JEDA_PERIKSA: Duration = Duration::from_secs(2);
const JEDA_ULANG_MAKS: Duration = Duration::from_secs(60);
const BATAS_MUATAN_BYTE: usize = 4096;

pub fn tersambung() -> bool {
    WIFI_TERSAMBUNG.load(Relaxed)
}

pub fn mqtt_tersambung() -> bool {
    MQTT_TERSAMBUNG.load(Relaxed)
}

/// `false` sampai jam papan pernah disamakan dengan server waktu sejak boot ini.
pub fn waktu_sinkron() -> bool {
    WAKTU_SINKRON.load(Relaxed)
}

pub fn rssi_dbm() -> i32 {
    RSSI_DBM.load(Relaxed)
}

pub fn reconnect_count() -> u32 {
    RECONNECT_COUNT.load(Relaxed)
}

/// Bernilai `true` sekali setiap klien MQTT baru tersambung (atau tersambung ulang),
/// agar lingkar utama menerbitkan pesan retained `state/online` dan `ota/status`.
pub fn ambil_perlu_online() -> bool {
    MQTT_PERLU_ONLINE.swap(false, Relaxed)
}

pub fn mulai(modem: Modem<'static>, kejadian: EspSystemEventLoop, wifi: simpanan::Wifi) {
    let utas = thread::Builder::new()
        .name("wifi".into())
        .stack_size(8192)
        .spawn(move || {
            if let Err(e) = jalankan_wifi(modem, kejadian, &wifi) {
                log::error!("WiFi berhenti: {e}");
            }
        });
    if let Err(e) = utas {
        log::error!("Utas WiFi gagal dibuat: {e}");
    }
}

fn jalankan_wifi(
    modem: Modem<'static>,
    kejadian: EspSystemEventLoop,
    wifi: &simpanan::Wifi,
) -> Result<(), EspError> {
    let salah = |_| EspError::from_infallible::<ESP_ERR_INVALID_ARG>();
    // NVS tidak diberikan ke pustaka WiFi, supaya kata sandi tidak tersimpan dua kali.
    let mut w = BlockingWifi::wrap(EspWifi::new(modem, kejadian.clone(), None)?, kejadian)?;
    w.set_configuration(&Configuration::Client(ClientConfiguration {
        ssid: wifi.ssid.as_str().try_into().map_err(salah)?,
        password: wifi.sandi.as_str().try_into().map_err(salah)?,
        auth_method: if wifi.sandi.is_empty() {
            AuthMethod::None
        } else {
            AuthMethod::WPA2Personal
        },
        ..Default::default()
    }))?;
    w.start()?;

    let _sntp = EspSntp::new_with_callback(&Default::default(), |_| {
        if !WAKTU_SINKRON.swap(true, Relaxed) {
            log::info!("Jam sudah sinkron (SNTP)");
        }
    })?;

    let mut jeda = JEDA_PERIKSA;
    let mut pernah = false;
    loop {
        match w.connect().and_then(|()| w.wait_netif_up()) {
            Ok(()) => {
                WIFI_TERSAMBUNG.store(true, Relaxed);
                if pernah {
                    RECONNECT_COUNT.fetch_add(1, Relaxed);
                }
                pernah = true;
                jeda = JEDA_PERIKSA;
                if let Ok(r) = w.wifi().get_rssi() {
                    RSSI_DBM.store(r, Relaxed);
                }
                log::info!("WiFi tersambung, sinyal {} dBm", rssi_dbm());
                while w.is_up()? {
                    if let Ok(r) = w.wifi().get_rssi() {
                        RSSI_DBM.store(r, Relaxed);
                    }
                    thread::sleep(JEDA_PERIKSA);
                }
                WIFI_TERSAMBUNG.store(false, Relaxed);
                RSSI_DBM.store(-127, Relaxed);
                log::warn!("WiFi terputus");
            }
            Err(e) => {
                log::warn!("WiFi gagal tersambung ({e}), coba lagi {} detik", jeda.as_secs());
                let _ = w.disconnect();
                lapor_pindai(&mut w, &wifi.ssid);
                thread::sleep(jeda);
                jeda = (jeda * 2).min(JEDA_ULANG_MAKS);
            }
        }
        // Abaikan galat: papan mungkin memang sudah terputus.
        let _ = w.disconnect();
    }
}

/// Diagnosis saat gagal tersambung: apakah jaringan tujuan terlihat di 2,4 GHz, dengan kanal,
/// sinyal, dan jenis keamanannya. Nama jaringan sengaja tidak dicetak.
fn lapor_pindai(w: &mut BlockingWifi<EspWifi<'static>>, ssid: &str) {
    match w.scan() {
        Ok(daftar) => {
            let cocok: Vec<_> = daftar.iter().filter(|ap| ap.ssid.as_str() == ssid).collect();
            if cocok.is_empty() {
                log::warn!(
                    "Pindai: {} jaringan 2,4 GHz terlihat, jaringan tujuan TIDAK terlihat \
                     (mungkin hanya 5 GHz, terlalu jauh, atau nama berbeda)",
                    daftar.len()
                );
            }
            for ap in cocok {
                log::warn!(
                    "Pindai: jaringan tujuan terlihat, kanal {}, sinyal {} dBm, keamanan {:?}",
                    ap.channel,
                    ap.signal_strength,
                    ap.auth_method
                );
            }
        }
        Err(e) => log::warn!("Pindai WiFi gagal: {e}"),
    }
}

pub struct MqttKlien {
    klien: EspMqttClient<'static>,
    pub gagal_total: u32,
    pub gagal_beruntun: u32,
}

impl MqttKlien {
    /// Buat klien MQTT dengan pesan wasiat (Last Will) retained pada `state/online`.
    /// Pesan masuk `ota/offer` dan `ota/chunk` diteruskan lewat `ota_masuk`; antrean dibatasi,
    /// jadi potongan yang datang saat antrean penuh dibuang (tanpa ack, 5C mengirim ulang).
    pub fn mulai(
        cfg: &simpanan::Mqtt,
        pesan_wasiat: &str,
        ota_masuk: SyncSender<Masuk>,
    ) -> Result<Self, EspError> {
        let url = format!("mqtt://{}:{}", cfg.host, cfg.port);
        let topik_online = telemetri::topik("state/online");
        let topik_offer = telemetri::topik("ota/offer");
        let topik_chunk = telemetri::topik("ota/chunk");
        let conf = MqttClientConfiguration {
            client_id: Some(telemetri::DEVICE_ID),
            username: (!cfg.pengguna.is_empty()).then_some(cfg.pengguna.as_str()),
            password: (!cfg.sandi.is_empty()).then_some(cfg.sandi.as_str()),
            keep_alive_interval: Some(Duration::from_secs(30)),
            reconnect_timeout: Some(Duration::from_secs(5)),
            buffer_size: BATAS_MUATAN_BYTE,
            out_buffer_size: BATAS_MUATAN_BYTE,
            lwt: Some(LwtConfiguration {
                topic: &topik_online,
                payload: pesan_wasiat.as_bytes(),
                qos: QoS::AtLeastOnce,
                retain: true,
            }),
            ..Default::default()
        };

        let klien = EspMqttClient::new_cb(&url, &conf, move |event| match event.payload() {
            EventPayload::Connected(_) => {
                MQTT_TERSAMBUNG.store(true, Relaxed);
                MQTT_PERLU_ONLINE.store(true, Relaxed);
                if MQTT_PERNAH_SAMBUNG.swap(true, Relaxed) {
                    RECONNECT_COUNT.fetch_add(1, Relaxed);
                    log::info!("MQTT tersambung ulang");
                } else {
                    log::info!("MQTT tersambung ke broker");
                }
            }
            EventPayload::Disconnected => {
                MQTT_TERSAMBUNG.store(false, Relaxed);
                log::warn!("MQTT terputus");
            }
            EventPayload::Error(e) => {
                log::warn!("Galat MQTT: {e}");
            }
            EventPayload::Received { topic: Some(t), data, details: Details::Complete, .. } => {
                let pesan = if t == topik_chunk {
                    Masuk::Chunk(data.to_vec())
                } else if t == topik_offer {
                    Masuk::Offer(data.to_vec())
                } else {
                    return;
                };
                if ota_masuk.try_send(pesan).is_err() {
                    log::warn!("Antrean OTA penuh, pesan di {t} dibuang");
                }
            }
            EventPayload::Received { .. } => {
                log::warn!("Pesan masuk terpotong (lebih dari {BATAS_MUATAN_BYTE} byte), dibuang");
            }
            _ => {}
        })?;

        log::info!("Klien MQTT dimulai ke {}:{} (tanpa TLS)", cfg.host, cfg.port);
        Ok(Self {
            klien,
            gagal_total: 0,
            gagal_beruntun: 0,
        })
    }

    pub fn langganan(&mut self, topik: &str) {
        match self.klien.subscribe(topik, QoS::AtLeastOnce) {
            Ok(_) => log::info!("Berlangganan {topik}"),
            Err(e) => log::warn!("Gagal berlangganan {topik}: {e}"),
        }
    }

    /// Antrekan pesan ke broker tanpa memblokir lingkar inferensi.
    pub fn terbit(&mut self, topik: &str, qos: QoS, retain: bool, muatan: &str) -> bool {
        if muatan.len() > BATAS_MUATAN_BYTE {
            log::error!("Muatan melebihi {BATAS_MUATAN_BYTE} byte pada {topik}, tidak dikirim");
            self.gagal_total += 1;
            self.gagal_beruntun += 1;
            return false;
        }
        if !mqtt_tersambung() {
            self.gagal_total += 1;
            self.gagal_beruntun += 1;
            return false;
        }
        match self.klien.enqueue(topik, qos, retain, muatan.as_bytes()) {
            Ok(_) => {
                self.gagal_beruntun = 0;
                true
            }
            Err(e) => {
                log::warn!("Gagal mengirim ke {topik}: {e}");
                self.gagal_total += 1;
                self.gagal_beruntun += 1;
                false
            }
        }
    }
}
