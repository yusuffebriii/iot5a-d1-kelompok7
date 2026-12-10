//! Inferensi regresi logistik P1. Tidak memakai jaringan, heap, maupun `std`,
//! sehingga kode yang sama dapat diuji di laptop dan di ESP32-S3.

use crate::model::{
    BIAS, BOBOT_Q, BOBOT_SKALA, FITUR_RERATA, FITUR_SKALA, JUMLAH_FITUR, JUMLAH_KELAS,
};

pub struct Hasil {
    /// Indeks ke `model::NAMA_KELAS`.
    pub label_idx: usize,
    /// Skor sebelum softmax. Kelas dengan skor terbesar yang dipilih.
    pub skor: [f32; JUMLAH_KELAS],
}

pub fn inferensi(fitur: &[f32; JUMLAH_FITUR]) -> Hasil {
    // Penskalaan sama dengan StandardScaler di Python.
    let mut z = [0.0f32; JUMLAH_FITUR];
    for j in 0..JUMLAH_FITUR {
        z[j] = (fitur[j] - FITUR_RERATA[j]) / FITUR_SKALA[j];
    }

    let mut skor = [0.0f32; JUMLAH_KELAS];
    for k in 0..JUMLAH_KELAS {
        let mut jumlah = 0.0f32;
        for j in 0..JUMLAH_FITUR {
            jumlah += BOBOT_Q[k][j] as f32 * z[j];
        }
        skor[k] = BIAS[k] + BOBOT_SKALA * jumlah;
    }

    let mut label_idx = 0;
    for k in 1..JUMLAH_KELAS {
        if skor[k] > skor[label_idx] {
            label_idx = k;
        }
    }
    Hasil { label_idx, skor }
}
