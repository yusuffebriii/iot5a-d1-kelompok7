// Bungkus kode inferensi firmware menjadi pustaka untuk diuji di LAPTOP.
// Dikompilasi dan dipanggil oleh tests/uji_acuan_host.py.
// Ini bukan bukti pengujian di ESP32-S3.
//
// no_std dan tanpa pustaka C, sehingga cukup memakai linker bawaan Rust.
#![no_std]

use core::arch::asm;
use core::ffi::c_void;

#[allow(dead_code)]
#[path = "../firmware/src/inferensi.rs"]
mod inferensi;
#[allow(dead_code)]
#[path = "../firmware/src/model.rs"]
mod model;
#[path = "../firmware/src/vektor_acuan.rs"]
mod vektor_acuan;

/// Jalankan inferensi atas vektor ke-`idx`. Mengembalikan indeks label,
/// atau -1 bila `idx` di luar jangkauan.
///
/// # Safety
/// `skor` harus menunjuk ke ruang tulis sebesar JUMLAH_KELAS buah f32.
#[no_mangle]
pub unsafe extern "C" fn uji_vektor(idx: usize, skor: *mut f32) -> i32 {
    let Some(v) = vektor_acuan::VEKTOR_UJI.get(idx) else {
        return -1;
    };
    let h = inferensi::inferensi(v);
    for (k, s) in h.skor.iter().enumerate() {
        skor.add(k).write(*s);
    }
    h.label_idx as i32
}

#[panic_handler]
fn panik(_: &core::panic::PanicInfo) -> ! {
    loop {}
}

// Simbol yang biasanya disediakan pustaka C.
#[no_mangle]
pub static _fltused: i32 = 0;

#[no_mangle]
pub unsafe extern "C" fn memcpy(tujuan: *mut c_void, asal: *const c_void, n: usize) -> *mut c_void {
    asm!("rep movsb", inout("rcx") n => _, inout("rdi") tujuan => _, inout("rsi") asal => _,
         options(nostack, preserves_flags));
    tujuan
}

#[no_mangle]
pub unsafe extern "C" fn memset(tujuan: *mut c_void, nilai: i32, n: usize) -> *mut c_void {
    asm!("rep stosb", inout("rcx") n => _, inout("rdi") tujuan => _, in("al") nilai as u8,
         options(nostack, preserves_flags));
    tujuan
}
