//! Program percobaan: memastikan alat build berfungsi dan papan bisa menyala.
//! Pengujian 100 vektor, MQTT, dan OTA belum ada di sini.

#[allow(dead_code)]
mod inferensi;
#[allow(dead_code)]
mod model;

use std::{thread, time::Duration};

fn main() {
    esp_idf_svc::sys::link_patches();
    esp_idf_svc::log::EspLogger::initialize_default();

    // Masukan sama dengan rerata latih, jadi skornya harus sama dengan BIAS.
    let h = inferensi::inferensi(&model::FITUR_RERATA);
    let cocok = h.skor == model::BIAS;
    log::info!(
        "Papan menyala. Model {}, {} fitur, {} kelas. Uji singkat inferensi: {}",
        model::MODEL_ID,
        model::JUMLAH_FITUR,
        model::JUMLAH_KELAS,
        if cocok { "cocok" } else { "TIDAK COCOK" }
    );

    loop {
        thread::sleep(Duration::from_secs(5));
        log::info!("masih hidup");
    }
}
