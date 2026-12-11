//! Data kecil yang bertahan setelah papan dimatikan (NVS): nomor boot dan WiFi.
//! NVS tidak dienkripsi, jadi orang yang memegang papan dapat membaca isinya.

use esp_idf_svc::nvs::{EspDefaultNvs, EspDefaultNvsPartition};
use esp_idf_svc::sys::EspError;

const RUANG: &str = "simpul";

pub struct Wifi {
    pub ssid: String,
    pub sandi: String,
}

/// Naikkan nomor boot dan kembalikan nilainya, supaya `msg_id` tidak pernah berulang.
pub fn nomor_boot_baru(partisi: &EspDefaultNvsPartition) -> Result<u32, EspError> {
    let nvs = EspDefaultNvs::new(partisi.clone(), RUANG, true)?;
    let nomor = nvs.get_u32("boot")?.unwrap_or(0) + 1;
    nvs.set_u32("boot", nomor)?;
    Ok(nomor)
}

pub fn simpan_wifi(partisi: &EspDefaultNvsPartition, wifi: &Wifi) -> Result<(), EspError> {
    let nvs = EspDefaultNvs::new(partisi.clone(), RUANG, true)?;
    nvs.set_str("wifi_ssid", &wifi.ssid)?;
    nvs.set_str("wifi_sandi", &wifi.sandi)
}

/// `None` bila WiFi belum pernah diatur.
pub fn baca_wifi(partisi: &EspDefaultNvsPartition) -> Result<Option<Wifi>, EspError> {
    let nvs = EspDefaultNvs::new(partisi.clone(), RUANG, true)?;
    let mut a = [0u8; 33];
    let mut b = [0u8; 65];
    let ssid = nvs.get_str("wifi_ssid", &mut a)?.unwrap_or("").to_owned();
    let sandi = nvs.get_str("wifi_sandi", &mut b)?.unwrap_or("").to_owned();
    Ok((!ssid.is_empty()).then_some(Wifi { ssid, sandi }))
}
