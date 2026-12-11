//! Salin nama dan kata sandi WiFi dari firmware/rahasia.toml ke NVS papan.
//! Dipisah dari program utama supaya firmware yang dikirim lewat OTA tidak memuat kata sandi.
//! Jalankan lewat tools/atur_wifi.ps1. Jangan membagikan biner program ini.

use esp_idf_svc::nvs::EspDefaultNvsPartition;
use esp_idf_svc::sys;
use simpul_p1::simpanan::{self, Wifi};
use std::{thread, time::Duration};

const ISI: &str = include_str!("../../rahasia.toml");

/// Ambil teks di antara kutip pertama dan terakhir pada baris `kunci = "nilai"`.
fn ambil(kunci: &str) -> Option<&'static str> {
    ISI.lines().find_map(|b| {
        let (k, v) = b.split_once('=')?;
        if k.trim() != kunci {
            return None;
        }
        let (awal, akhir) = (v.find('"')?, v.rfind('"')?);
        v.get(awal + 1..akhir)
    })
}

fn atur() -> Result<(), String> {
    let ssid = ambil("wifi_ssid").ok_or("wifi_ssid tidak ditemukan")?;
    let sandi = ambil("wifi_password").ok_or("wifi_password tidak ditemukan")?;
    if ssid.is_empty() || ssid.len() > 32 {
        return Err("wifi_ssid kosong atau lebih dari 32 karakter".into());
    }
    if !sandi.is_empty() && !(8..=63).contains(&sandi.len()) {
        return Err("wifi_password harus 8 sampai 63 karakter".into());
    }
    let nvs = EspDefaultNvsPartition::take().map_err(|e| e.to_string())?;
    let wifi = Wifi {
        ssid: ssid.into(),
        sandi: sandi.into(),
    };
    simpanan::simpan_wifi(&nvs, &wifi).map_err(|e| e.to_string())
}

fn main() {
    sys::link_patches();
    thread::sleep(Duration::from_millis(500));
    // Nilainya sengaja tidak pernah dicetak.
    match atur() {
        Ok(()) => println!("WiFi tersimpan di papan"),
        Err(e) => println!("GAGAL: {e}"),
    }
    println!("===SELESAI_ATUR_RAHASIA===");
    loop {
        thread::sleep(Duration::from_secs(10));
    }
}
