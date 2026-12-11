//! Program utama simpul P1.
//! 1. Jalankan semua cuplikan replay sekali tanpa jaringan, cetak sebagai CSV (T-RPL-01).
//! 2. Nyalakan WiFi bila sudah diatur lewat `atur_rahasia`.
//! 3. Susun satu pesan inferensi per detik. Pesan baru dicetak ke serial, belum dikirim
//!    ke MQTT, karena kontraknya menunggu persetujuan 5C.

use esp_idf_svc::eventloop::EspSystemEventLoop;
use esp_idf_svc::hal::peripherals::Peripherals;
use esp_idf_svc::nvs::EspDefaultNvsPartition;
use esp_idf_svc::sys::{self, EspError};
use simpul_p1::akuisisi::{self, Cuplikan};
use simpul_p1::inferensi::{inferensi, Hasil};
use simpul_p1::{jaringan, model, simpanan, telemetri};
use std::{hint::black_box, thread, time::Duration};

/// Batas laju telemetry/inference di kontrak: 1 pesan per detik.
const JEDA_PESAN: Duration = Duration::from_secs(1);

fn main() -> Result<(), EspError> {
    sys::link_patches();
    esp_idf_svc::log::EspLogger::initialize_default();

    let nvs = EspDefaultNvsPartition::take()?;
    let boot = simpanan::nomor_boot_baru(&nvs)?;
    log::info!(
        "{} fw {} boot ke-{boot}",
        telemetri::DEVICE_ID,
        telemetri::FW_VERSION
    );

    cetak_replay();

    match simpanan::baca_wifi(&nvs)? {
        Some(wifi) => jaringan::mulai(
            Peripherals::take()?.modem,
            EspSystemEventLoop::take()?,
            wifi,
        ),
        None => log::warn!("WiFi belum diatur; jalankan tools/atur_wifi.ps1"),
    }

    let mut penyusun = telemetri::Penyusun::new(boot);
    let topik = telemetri::topik("telemetry/inference");
    for n in 0.. {
        let c = akuisisi::replay(n);
        let (h, us) = ukur(c);
        println!("PESAN {topik} {}", penyusun.inferensi_replay(c, &h, us));
        if n + 1 == akuisisi::jumlah_replay() {
            println!("===SELESAI_SIKLUS_PESAN===");
        }
        thread::sleep(JEDA_PESAN);
    }
    Ok(())
}

fn ukur(c: &Cuplikan) -> (Hasil, i64) {
    let t0 = unsafe { sys::esp_timer_get_time() };
    let h = black_box(inferensi(black_box(&c.fitur)));
    (h, unsafe { sys::esp_timer_get_time() } - t0)
}

fn cetak_replay() {
    println!("===MULAI_REPLAY===");
    print!("exp,batch,label_acuan,label_prediksi,benar,waktu_us");
    for k in 0..model::JUMLAH_KELAS {
        print!(",s{k}");
    }
    println!();
    for n in 0..akuisisi::jumlah_replay() {
        let c = akuisisi::replay(n);
        let (h, us) = ukur(c);
        print!(
            "{},{},{},{},{},{us}",
            c.exp,
            c.batch,
            model::NAMA_KELAS[c.label_acuan],
            model::NAMA_KELAS[h.label_idx],
            u8::from(c.label_acuan == h.label_idx)
        );
        for s in h.skor {
            print!(",{s}");
        }
        println!();
    }
    println!("===SELESAI_REPLAY===");
}
