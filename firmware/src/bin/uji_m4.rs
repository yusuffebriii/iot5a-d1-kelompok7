//! Mode uji M4 untuk ESP32-S3:
//! 1. Uji kesetaraan 100 vektor acuan terhadap Python (T-INF-01, T-INF-02).
//! 2. Pengukuran waktu inferensi >= 1000 pengulangan (T-INF-03).
//! Dijalankan tanpa Wi-Fi/jaringan; keluaran dikirim lewat serial dalam format CSV.

use simpul_p1::{inferensi, model, vektor_acuan};
use std::{hint::black_box, mem::size_of, thread, time::Duration};

const JUMLAH_ULANG_WAKTU: usize = 1000;

fn main() {
    esp_idf_svc::sys::link_patches();
    esp_idf_svc::log::EspLogger::initialize_default();

    // Tunggu sebentar agar monitor serial sempat terhubung setelah reset.
    thread::sleep(Duration::from_millis(1500));

    let n_vektor = vektor_acuan::VEKTOR_UJI.len();
    let cpu_freq_mhz = esp_idf_svc::sys::CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ;
    let penyangga_kerja_byte =
        size_of::<[f32; model::JUMLAH_FITUR]>() + size_of::<[f32; model::JUMLAH_KELAS]>();
    let heap_awal_byte = unsafe { esp_idf_svc::sys::esp_get_free_heap_size() };

    // 1. Uji 100 vektor acuan (sekaligus memanaskan cache instruksi & data).
    println!("===MULAI_UJI_ACUAN===");
    println!("idx,label_idx,s0,s1,s2,s3,s4,s5,s6,s7,s8,s9,s10,s11");
    let mut waktu_pertama_dingin_us: u32 = 0;

    for i in 0..n_vektor {
        let v = black_box(&vektor_acuan::VEKTOR_UJI[i]);
        let t0 = unsafe { esp_idf_svc::sys::esp_timer_get_time() };
        let h = inferensi::inferensi(v);
        let t1 = unsafe { esp_idf_svc::sys::esp_timer_get_time() };
        if i == 0 {
            waktu_pertama_dingin_us = (t1 - t0) as u32;
        }
        print!("{},{}", i, h.label_idx);
        for s in h.skor.iter() {
            print!(",{}", s);
        }
        println!();
        if (i + 1) % 20 == 0 {
            thread::sleep(Duration::from_millis(5));
        }
    }
    println!("===SELESAI_UJI_ACUAN===");

    // 2. Pengukuran waktu inferensi 1000 pengulangan (cache panas, tanpa I/O di dalam loop).
    let mut waktu_us = vec![0u32; JUMLAH_ULANG_WAKTU];
    for iter in 0..JUMLAH_ULANG_WAKTU {
        let v = black_box(&vektor_acuan::VEKTOR_UJI[iter % n_vektor]);
        let t0 = unsafe { esp_idf_svc::sys::esp_timer_get_time() };
        let h = inferensi::inferensi(v);
        let t1 = unsafe { esp_idf_svc::sys::esp_timer_get_time() };
        black_box(h.label_idx);
        black_box(h.skor);
        waktu_us[iter] = (t1 - t0) as u32;
    }

    let heap_akhir_byte = unsafe { esp_idf_svc::sys::esp_get_free_heap_size() };

    println!("===MULAI_META_M4===");
    println!("model_id={}", model::MODEL_ID);
    println!("model_sha256={}", model::MODEL_SHA256);
    println!("jumlah_fitur={}", model::JUMLAH_FITUR);
    println!("jumlah_kelas={}", model::JUMLAH_KELAS);
    println!("jumlah_vektor={}", n_vektor);
    println!("jumlah_pengulangan={}", JUMLAH_ULANG_WAKTU);
    println!("cpu_freq_mhz={}", cpu_freq_mhz);
    println!("cache_status=panas");
    println!("waktu_pertama_dingin_us={}", waktu_pertama_dingin_us);
    println!("penyangga_kerja_byte={}", penyangga_kerja_byte);
    println!("heap_awal_byte={}", heap_awal_byte);
    println!("heap_akhir_byte={}", heap_akhir_byte);
    println!("===SELESAI_META_M4===");

    println!("===MULAI_WAKTU_INFERENSI===");
    println!("iterasi,vektor_idx,waktu_us");
    for (iter, &w) in waktu_us.iter().enumerate() {
        println!("{},{},{}", iter, iter % n_vektor, w);
        if (iter + 1) % 40 == 0 {
            thread::sleep(Duration::from_millis(5));
        }
    }
    println!("===SELESAI_WAKTU_INFERENSI===");
    println!("===SELESAI_SEMUA_UJI_M4===");

    loop {
        thread::sleep(Duration::from_secs(10));
    }
}
