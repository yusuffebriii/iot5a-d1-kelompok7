//! Program utama simpul P1 (Kelas 5A Kelompok 7).
//! 1. Jalankan seluruh cuplikan replay sekali tanpa jaringan, cetak CSV (T-RPL-01).
//! 2. Nyalakan WiFi (dan klien MQTT bila kredensial broker sudah disimpan ke NVS).
//! 3. Susun dan kirim 1 pesan `telemetry/inference` per detik, `telemetry/health` per menit,
//!    `state/online` retained + pesan wasiat (Last Will), dan `event/alarm` (jeda >= 10 dtk/jenis).
//! 4. Layani kampanye OTA dari 5C (`ota/offer`, `ota/chunk`) di sela inferensi; lihat ota.rs.

use esp_idf_svc::eventloop::EspSystemEventLoop;
use esp_idf_svc::hal::peripherals::Peripherals;
use esp_idf_svc::mqtt::client::QoS;
use esp_idf_svc::nvs::EspDefaultNvsPartition;
use esp_idf_svc::sys::{self, EspError};
use simpul_p1::akuisisi::{self, Cuplikan};
use simpul_p1::inferensi::{inferensi, Hasil};
use simpul_p1::{jaringan, model, ota, simpanan, telemetri};
use std::sync::mpsc::{self, RecvTimeoutError};
use std::{hint::black_box, thread, time::{Duration, Instant}};

/// Batas laju sesuai kontrak v1.0 5C:
/// inference <= 1/detik, health <= 1/menit, alarm >= 10 detik per jenis.
const JEDA_PESAN: Duration = Duration::from_secs(1);
const JEDA_HEALTH: Duration = Duration::from_secs(60);
const JEDA_ALARM: Duration = Duration::from_secs(10);

/// Ringkasan jumlah pesan per topik di log serial (uji I2).
const JEDA_HITUNG: Duration = Duration::from_secs(60);

const AMBANG_LATENSI_US: i64 = 10_000;
const AMBANG_HEAP_BYTE: i64 = 32_768;
const AMBANG_GAGAL_BERUNTUN: u32 = 5;

fn main() -> Result<(), EspError> {
    sys::link_patches();
    esp_idf_svc::log::EspLogger::initialize_default();

    let nvs = EspDefaultNvsPartition::take()?;
    let boot = simpanan::nomor_boot_baru(&nvs)?;
    log::info!(
        "{} fw {} slot {} boot ke-{boot}",
        telemetri::DEVICE_ID,
        telemetri::FW_VERSION,
        telemetri::slot_aktif()
    );
    if cfg!(feature = "bootfail") {
        panic!("firmware bootfail: sengaja gagal sebelum uji mandiri (T-OTA-05)");
    }

    cetak_replay();

    let mut ota = ota::Ota::mulai(&nvs)?;
    // Antrean kecil: tanpa PSRAM, potongan OTA tidak boleh menumpuk di memori.
    let (ota_tx, ota_rx) = mpsc::sync_channel::<ota::Masuk>(8);

    let mut penyusun = telemetri::Penyusun::new(boot);

    let wifi_ada = match simpanan::baca_wifi(&nvs)? {
        Some(wifi) => {
            jaringan::mulai(
                Peripherals::take()?.modem,
                EspSystemEventLoop::take()?,
                wifi,
            );
            true
        }
        None => {
            log::warn!("WiFi belum diatur; jalankan tools/atur_wifi.ps1");
            false
        }
    };

    // Klien MQTT baru dibuat setelah WiFi tersambung: sebelum itu tumpukan TCP/IP (lwIP)
    // belum siap, dan membuat klien terlalu awal membuat papan crash lalu restart terus.
    let mut cfg_mqtt = if wifi_ada {
        let cfg = simpanan::baca_mqtt(&nvs)?;
        if cfg.is_none() {
            log::warn!("Kredensial MQTT belum diatur di NVS; pesan hanya dicetak ke serial");
        }
        cfg
    } else {
        None
    };
    let mut mqtt: Option<jaringan::MqttKlien> = None;

    let topik_inf = telemetri::topik("telemetry/inference");
    let topik_health = telemetri::topik("telemetry/health");
    let topik_online = telemetri::topik("state/online");
    let topik_alarm = telemetri::topik("event/alarm");

    let mut terakhir_health: Option<Instant> = None;
    let mut alarm_latensi: Option<Instant> = None;
    let mut alarm_heap: Option<Instant> = None;
    let mut alarm_gagal: Option<Instant> = None;
    let mut perlu_alarm_gagal: u32 = 0;
    let mut terakhir_hitung = Instant::now();

    for n in 0.. {
        let awal_putaran = Instant::now();
        if mqtt.is_none() && jaringan::tersambung() {
            if let Some(cfg) = cfg_mqtt.take() {
                let wasiat = penyusun.state_online("replay", "offline", "will");
                match jaringan::MqttKlien::mulai(&cfg, &wasiat, ota_tx.clone()) {
                    Ok(k) => mqtt = Some(k),
                    Err(e) => log::error!("Klien MQTT gagal dimulai: {e}"),
                }
            }
        }

        let c = akuisisi::replay(n);
        let (h, us) = ukur(c);
        let pesan_inf = penyusun.inferensi_replay(c, &h, us);

        // Pertahankan pencetakan siklus pertama untuk verifikasi T-RPL-01 & skrip demo.
        if n < akuisisi::jumlah_replay() || mqtt.is_none() {
            println!("PESAN {topik_inf} {pesan_inf}");
            if n + 1 == akuisisi::jumlah_replay() {
                println!("===SELESAI_SIKLUS_PESAN===");
            }
        }

        if let Some(k) = mqtt.as_mut() {
            let sekarang = Instant::now();

            if jaringan::ambil_perlu_online() {
                let on = penyusun.state_online("replay", "online", "boot");
                k.terbit(&topik_online, QoS::AtLeastOnce, true, &on);
                for t in ota::Ota::topik_langganan() {
                    k.langganan(&t);
                }
                ota.saat_tersambung(k, &mut penyusun);
            }

            let ok = k.terbit(&topik_inf, QoS::AtLeastOnce, false, &pesan_inf);
            if !ok && k.gagal_beruntun >= AMBANG_GAGAL_BERUNTUN {
                perlu_alarm_gagal = k.gagal_beruntun;
            } else if ok && perlu_alarm_gagal >= AMBANG_GAGAL_BERUNTUN
                && boleh_kirim(alarm_gagal, sekarang, JEDA_ALARM)
            {
                let al = penyusun.alarm(
                    "replay",
                    "publish_gagal_beruntun",
                    "peringatan",
                    i64::from(perlu_alarm_gagal),
                    i64::from(AMBANG_GAGAL_BERUNTUN),
                    "Publikasi MQTT sempat gagal beruntun sebelum pulih",
                );
                k.terbit(&topik_alarm, QoS::AtLeastOnce, false, &al);
                alarm_gagal = Some(sekarang);
                perlu_alarm_gagal = 0;
            }

            if us > AMBANG_LATENSI_US && boleh_kirim(alarm_latensi, sekarang, JEDA_ALARM) {
                let al = penyusun.alarm(
                    "replay",
                    "inferensi_lambat",
                    "peringatan",
                    us,
                    AMBANG_LATENSI_US,
                    "Waktu inferensi melebihi anggaran 10 ms",
                );
                k.terbit(&topik_alarm, QoS::AtLeastOnce, false, &al);
                alarm_latensi = Some(sekarang);
            }

            let heap = i64::from(unsafe { sys::esp_get_free_heap_size() });
            if heap < AMBANG_HEAP_BYTE && boleh_kirim(alarm_heap, sekarang, JEDA_ALARM) {
                let al = penyusun.alarm(
                    "replay",
                    "heap_rendah",
                    "peringatan",
                    heap,
                    AMBANG_HEAP_BYTE,
                    "Sisa heap bebas di bawah 32 KiB",
                );
                k.terbit(&topik_alarm, QoS::AtLeastOnce, false, &al);
                alarm_heap = Some(sekarang);
            }

            if boleh_kirim(terakhir_health, sekarang, JEDA_HEALTH) && jaringan::mqtt_tersambung() {
                let hl = penyusun.health(
                    "replay",
                    jaringan::rssi_dbm(),
                    jaringan::reconnect_count(),
                    k.gagal_total,
                );
                k.terbit(&topik_health, QoS::AtLeastOnce, false, &hl);
                terakhir_health = Some(sekarang);
            }
        }

        // Sisa detik dipakai melayani pesan OTA, supaya potongan (10/detik) tidak menunggu.
        loop {
            let sisa = (awal_putaran + JEDA_PESAN).saturating_duration_since(Instant::now());
            if sisa.is_zero() {
                break;
            }
            match ota_rx.recv_timeout(sisa) {
                Ok(pesan) => {
                    if let Some(k) = mqtt.as_mut() {
                        ota.tangani(pesan, k, &mut penyusun);
                    }
                }
                Err(RecvTimeoutError::Timeout) => break,
                Err(RecvTimeoutError::Disconnected) => {
                    thread::sleep(sisa);
                    break;
                }
            }
        }
        if let Some(k) = mqtt.as_mut() {
            ota.periksa(k, &mut penyusun);
        }
        if terakhir_hitung.elapsed() >= JEDA_HITUNG {
            terakhir_hitung = Instant::now();
            let uptime_s = unsafe { sys::esp_timer_get_time() } / 1_000_000;
            println!("{}", jaringan::ringkasan_hitung(uptime_s));
        }
    }
    Ok(())
}

fn boleh_kirim(terakhir: Option<Instant>, sekarang: Instant, jeda: Duration) -> bool {
    terakhir.map_or(true, |t| sekarang.duration_since(t) >= jeda)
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
