//! Sumber data untuk inferensi. Saat ini baru mode replay: cuplikan asli D1 dari batch yang
//! TIDAK dipakai melatih model. Mode live menyusul setelah tipe sensor ditetapkan.

use crate::cuplikan_replay::CUPLIKAN;
use crate::model::JUMLAH_FITUR;

pub struct Cuplikan {
    pub exp: u32,
    pub batch: &'static str,
    /// Label dari himpunan data, indeks ke `model::NAMA_KELAS`.
    pub label_acuan: usize,
    pub fitur: [f32; JUMLAH_FITUR],
}

pub fn jumlah_replay() -> usize {
    CUPLIKAN.len()
}

/// Cuplikan ke-`n`; kembali ke awal setelah cuplikan terakhir.
pub fn replay(n: usize) -> &'static Cuplikan {
    &CUPLIKAN[n % CUPLIKAN.len()]
}
