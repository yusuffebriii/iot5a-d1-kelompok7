//! Penyusun pesan sesuai kontrak/kontrak_mqtt_v1.0.md (masih DRAF).
//! Modul ini hanya menyusun teks; pengirimannya bukan tugas modul ini.

use crate::akuisisi::Cuplikan;
use crate::inferensi::Hasil;
use crate::{jaringan, model, waktu};
use esp_idf_svc::sys;
use serde_json::{json, Value};
use std::time::{SystemTime, UNIX_EPOCH};

pub const TENANT: &str = "kelompok-7";
pub const DEVICE_ID: &str = "kelompok-7-b01";
pub const FW_VERSION: &str = env!("CARGO_PKG_VERSION");

pub fn topik(akhiran: &str) -> String {
    format!("iot5/{TENANT}/{DEVICE_ID}/{akhiran}")
}

pub struct Penyusun {
    boot: u32,
    urutan: u32,
}

impl Penyusun {
    pub fn new(boot: u32) -> Self {
        Self { boot, urutan: 0 }
    }

    /// Medan wajib yang ada di setiap pesan.
    fn medan_wajib(&mut self, mode: &str) -> Value {
        self.urutan += 1;
        let detik = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map_or(0, |d| d.as_secs());
        json!({
            "schema_version": "1.0",
            "device_id": DEVICE_ID,
            "msg_id": format!("{DEVICE_ID}-{:06}-{:09}", self.boot, self.urutan),
            "ts": waktu::iso8601(detik),
            "ts_sync": jaringan::waktu_sinkron(),
            "uptime_ms": unsafe { sys::esp_timer_get_time() } / 1000,
            "fw_version": FW_VERSION,
            "mode": mode,
            "synthetic": false,
        })
    }

    pub fn inferensi_replay(&mut self, c: &Cuplikan, h: &Hasil, latensi_us: i64) -> String {
        let mut p = self.medan_wajib("replay");
        p["model_id"] = json!(model::MODEL_ID);
        p["model_sha256"] = json!(model::MODEL_SHA256);
        p["tugas"] = json!("klasifikasi");
        p["label"] = json!(model::NAMA_KELAS[h.label_idx]);
        p["label_idx"] = json!(h.label_idx);
        p["skor"] = json!(peluang(&h.skor));
        p["nilai"] = Value::Null;
        p["nilai_satuan"] = Value::Null;
        p["latensi_inferensi_us"] = json!(latensi_us);
        p["sumber_cuplikan"] = json!(format!("D1:{}:exp{}", c.batch, c.exp));
        p.to_string()
    }
}

/// Softmax, dibulatkan ke 6 angka di belakang koma supaya pesannya ringkas.
fn peluang(skor: &[f32; model::JUMLAH_KELAS]) -> Vec<f64> {
    let maks = skor.iter().copied().fold(f32::MIN, f32::max);
    let e: Vec<f64> = skor.iter().map(|s| f64::from(s - maks).exp()).collect();
    let jumlah: f64 = e.iter().sum();
    e.iter()
        .map(|x| (x / jumlah * 1e6).round() / 1e6)
        .collect()
}
