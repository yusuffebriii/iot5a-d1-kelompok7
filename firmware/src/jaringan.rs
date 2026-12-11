//! Sambungan WiFi dan penyamaan jam (SNTP). Berjalan di utas sendiri, sehingga inferensi
//! tetap jalan walaupun WiFi mati. MQTT menyusul setelah kontrak disetujui 5C.

use crate::simpanan;
use esp_idf_svc::eventloop::EspSystemEventLoop;
use esp_idf_svc::hal::modem::Modem;
use esp_idf_svc::sntp::EspSntp;
use esp_idf_svc::sys::{EspError, ESP_ERR_INVALID_ARG};
use esp_idf_svc::wifi::{
    AuthMethod, BlockingWifi, ClientConfiguration, Configuration, EspWifi,
};
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::{thread, time::Duration};

static TERSAMBUNG: AtomicBool = AtomicBool::new(false);
static WAKTU_SINKRON: AtomicBool = AtomicBool::new(false);

const JEDA_PERIKSA: Duration = Duration::from_secs(2);
const JEDA_ULANG_MAKS: Duration = Duration::from_secs(60);

pub fn tersambung() -> bool {
    TERSAMBUNG.load(Relaxed)
}

/// `false` sampai jam papan pernah disamakan dengan server waktu sejak boot ini.
pub fn waktu_sinkron() -> bool {
    WAKTU_SINKRON.load(Relaxed)
}

pub fn mulai(modem: Modem<'static>, kejadian: EspSystemEventLoop, wifi: simpanan::Wifi) {
    let utas = thread::Builder::new()
        .name("wifi".into())
        .stack_size(8192)
        .spawn(move || {
            if let Err(e) = jalankan(modem, kejadian, &wifi) {
                log::error!("WiFi berhenti: {e}");
            }
        });
    if let Err(e) = utas {
        log::error!("Utas WiFi gagal dibuat: {e}");
    }
}

fn jalankan(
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
            log::info!("Jam sudah sinkron");
        }
    })?;

    let mut jeda = JEDA_PERIKSA;
    loop {
        match w.connect().and_then(|()| w.wait_netif_up()) {
            Ok(()) => {
                TERSAMBUNG.store(true, Relaxed);
                jeda = JEDA_PERIKSA;
                log::info!("WiFi tersambung, sinyal {:?} dBm", w.wifi().get_rssi().ok());
                while w.is_up()? {
                    thread::sleep(JEDA_PERIKSA);
                }
                TERSAMBUNG.store(false, Relaxed);
                log::warn!("WiFi terputus");
            }
            Err(e) => {
                log::warn!("WiFi gagal tersambung ({e}), coba lagi {} detik", jeda.as_secs());
                thread::sleep(jeda);
                jeda = (jeda * 2).min(JEDA_ULANG_MAKS);
            }
        }
        // Abaikan galat: papan mungkin memang sudah terputus.
        let _ = w.disconnect();
    }
}
