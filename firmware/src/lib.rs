//! Modul firmware simpul P1. `inferensi` dan `model` tidak bergantung pada jaringan.

pub mod akuisisi;
#[rustfmt::skip]
pub mod cuplikan_replay;
pub mod inferensi;
pub mod jaringan;
#[rustfmt::skip]
pub mod model;
pub mod ota;
pub mod simpanan;
pub mod telemetri;
#[rustfmt::skip]
pub mod vektor_acuan;
pub mod waktu;
