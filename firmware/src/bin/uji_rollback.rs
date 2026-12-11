//! Uji bootloader: apakah firmware yang tidak dikonfirmasi dikembalikan ke slot lama?
//!
//! Slot A menyalin dirinya ke slot B lalu boot dari sana. Slot B sengaja memulai ulang
//! tanpa konfirmasi, sehingga bootloader wajib kembali ke slot A.
//!
//! Ini hanya menguji bootloader dan partisi. Ini BUKAN bukti T-OTA-04 atau T-OTA-05,
//! yang memerlukan klien OTA dan status di MQTT.

use esp_idf_svc::sys::{self, esp};
use std::{ffi::CStr, ptr, thread, time::Duration};

/// Cukup untuk seluruh firmware; esp_ota_end tetap memeriksa keutuhan hasil salinan.
const UKURAN_SALIN: usize = 1024 * 1024;
const POTONGAN: usize = 4096;

fn nama(p: *const sys::esp_partition_t) -> String {
    if p.is_null() {
        return "tidak ada".into();
    }
    unsafe { CStr::from_ptr((*p).label.as_ptr()) }
        .to_string_lossy()
        .into_owned()
}

fn salin(
    asal: *const sys::esp_partition_t,
    tujuan: *const sys::esp_partition_t,
) -> Result<(), sys::EspError> {
    let mut pegangan: sys::esp_ota_handle_t = 0;
    let mut data = vec![0u8; POTONGAN];
    unsafe {
        esp!(sys::esp_ota_begin(tujuan, UKURAN_SALIN, &mut pegangan))?;
        for posisi in (0..UKURAN_SALIN).step_by(POTONGAN) {
            esp!(sys::esp_partition_read(
                asal,
                posisi,
                data.as_mut_ptr().cast(),
                POTONGAN
            ))?;
            esp!(sys::esp_ota_write(
                pegangan,
                data.as_ptr().cast(),
                POTONGAN
            ))?;
        }
        esp!(sys::esp_ota_end(pegangan))?;
        esp!(sys::esp_ota_set_boot_partition(tujuan))
    }
}

fn main() {
    sys::link_patches();
    thread::sleep(Duration::from_millis(500));

    let jalan = unsafe { sys::esp_ota_get_running_partition() };
    let batal = unsafe { sys::esp_ota_get_last_invalid_partition() };
    let mut keadaan: sys::esp_ota_img_states_t = 0;
    let terbaca = unsafe { sys::esp_ota_get_state_partition(jalan, &mut keadaan) } == sys::ESP_OK;
    let menunggu = terbaca && keadaan == sys::esp_ota_img_states_t_ESP_OTA_IMG_PENDING_VERIFY;
    println!(
        "ROLLBACK slot={} menunggu_konfirmasi={} slot_dibatalkan={}",
        nama(jalan),
        menunggu,
        nama(batal)
    );

    match (nama(jalan).as_str(), batal.is_null()) {
        ("ota_0", true) => {
            let tujuan = unsafe { sys::esp_ota_get_next_update_partition(ptr::null()) };
            println!("ROLLBACK menyalin ota_0 ke {}", nama(tujuan));
            match salin(jalan, tujuan) {
                Ok(()) => {
                    println!("ROLLBACK salinan sah, boot ke {}", nama(tujuan));
                    mulai_ulang();
                }
                Err(e) => println!("===UJI_ROLLBACK_SELESAI=== GAGAL menyalin: {e}"),
            }
        }
        ("ota_1", _) if menunggu => {
            println!("ROLLBACK sengaja mulai ulang tanpa konfirmasi");
            mulai_ulang();
        }
        ("ota_0", false) if nama(batal) == "ota_1" => {
            println!("===UJI_ROLLBACK_SELESAI=== LULUS");
        }
        _ => println!("===UJI_ROLLBACK_SELESAI=== GAGAL: keadaan tidak sesuai"),
    }
    loop {
        thread::sleep(Duration::from_secs(10));
    }
}

fn mulai_ulang() -> ! {
    thread::sleep(Duration::from_millis(300));
    unsafe { sys::esp_restart() }
}
