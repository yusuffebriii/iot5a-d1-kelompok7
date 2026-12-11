//! Salin kredensial WiFi (dan MQTT bila diisi) dari firmware/rahasia.toml ke NVS papan.
//! Dipisah dari program utama supaya firmware yang dikirim lewat OTA tidak memuat kata sandi.
//! Jalankan lewat tools/atur_wifi.ps1. Jangan membagikan biner program ini.

use esp_idf_svc::nvs::EspDefaultNvsPartition;
use esp_idf_svc::sys;
use simpul_p1::simpanan::{self, Mqtt, Wifi};
use std::{thread, time::Duration};

const ISI: &str = include_str!("../../rahasia.toml");

/// Ambil teks di antara kutip pertama dan terakhir pada baris `kunci = "nilai"`.
fn ambil_teks(kunci: &str) -> Option<&'static str> {
    ISI.lines().find_map(|b| {
        let b = b.trim();
        if b.starts_with('#') {
            return None;
        }
        let (k, v) = b.split_once('=')?;
        if k.trim() != kunci {
            return None;
        }
        let (awal, akhir) = (v.find('"')?, v.rfind('"')?);
        v.get(awal + 1..akhir)
    })
}

/// Ambil angka bulat pada baris `kunci = 1883`.
fn ambil_u16(kunci: &str) -> Option<u16> {
    ISI.lines().find_map(|b| {
        let b = b.trim();
        if b.starts_with('#') {
            return None;
        }
        let (k, v) = b.split_once('=')?;
        if k.trim() != kunci {
            return None;
        }
        v.split('#').next()?.trim().parse::<u16>().ok()
    })
}

fn atur() -> Result<bool, String> {
    let ssid = ambil_teks("wifi_ssid").ok_or("wifi_ssid tidak ditemukan")?;
    let sandi = ambil_teks("wifi_password").ok_or("wifi_password tidak ditemukan")?;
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
    simpanan::simpan_wifi(&nvs, &wifi).map_err(|e| e.to_string())?;

    let host = ambil_teks("mqtt_host").unwrap_or("");
    if host.is_empty() {
        return Ok(false);
    }
    let port = ambil_u16("mqtt_port").unwrap_or(1883);
    let pengguna = ambil_teks("mqtt_username").unwrap_or("");
    let sandi_mqtt = ambil_teks("mqtt_password").unwrap_or("");
    if host.len() > 128 || pengguna.len() > 64 || sandi_mqtt.len() > 128 {
        return Err("kredensial MQTT terlalu panjang untuk buffer NVS".into());
    }
    let mqtt = Mqtt {
        host: host.into(),
        port,
        pengguna: pengguna.into(),
        sandi: sandi_mqtt.into(),
    };
    simpanan::simpan_mqtt(&nvs, &mqtt).map_err(|e| e.to_string())?;
    Ok(true)
}

fn main() {
    sys::link_patches();
    thread::sleep(Duration::from_millis(500));
    // Nilainya sengaja tidak pernah dicetak.
    match atur() {
        Ok(true) => println!("WiFi tersimpan di papan (beserta kredensial MQTT)"),
        Ok(false) => println!("WiFi tersimpan di papan (MQTT belum diisi)"),
        Err(e) => println!("GAGAL: {e}"),
    }
    println!("===SELESAI_ATUR_RAHASIA===");
    loop {
        thread::sleep(Duration::from_secs(10));
    }
}
