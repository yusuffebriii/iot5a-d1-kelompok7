//! Penyusun pesan sesuai kontrak/kontrak_mqtt_v1.0.md dan kontrak_ota_v1.0.md.
//! Modul ini hanya menyusun teks JSON; pengirimannya dilakukan oleh modul jaringan.

use crate::akuisisi::Cuplikan;
use crate::inferensi::Hasil;
use crate::{jaringan, model, waktu};
use esp_idf_svc::sys;
use serde_json::{json, Value};
use std::ffi::CStr;
use std::time::{SystemTime, UNIX_EPOCH};

pub const TENANT: &str = "kel-07";
pub const DEVICE_ID: &str = "g07-b01";
/// Versi firmware. Biner OTA dibangun dengan `SIMPUL_FW_VERSION` (mis. 1.1.0) lewat
/// tools/buat_biner_ota.ps1; tanpa itu dipakai versi di Cargo.toml.
pub const FW_VERSION: &str = match option_env!("SIMPUL_FW_VERSION") {
    Some(v) => v,
    None => env!("CARGO_PKG_VERSION"),
};

pub fn topik(akhiran: &str) -> String {
    format!("iot5/{TENANT}/{DEVICE_ID}/{akhiran}")
}

/// Slot firmware yang sedang berjalan ("A" untuk ota_0, "B" untuk ota_1).
pub fn slot_aktif() -> &'static str {
    let p = unsafe { sys::esp_ota_get_running_partition() };
    if p.is_null() {
        return "A";
    }
    let label = unsafe { CStr::from_ptr((*p).label.as_ptr()) }.to_string_lossy();
    if label == "ota_1" {
        "B"
    } else {
        "A"
    }
}

/// Alasan mulai ulang terakhir dari perangkat keras ESP32-S3.
pub fn reset_reason() -> &'static str {
    match unsafe { sys::esp_reset_reason() } {
        sys::esp_reset_reason_t_ESP_RST_POWERON => "poweron",
        sys::esp_reset_reason_t_ESP_RST_EXT => "ext_reset",
        sys::esp_reset_reason_t_ESP_RST_SW => "sw_reset",
        sys::esp_reset_reason_t_ESP_RST_PANIC => "panic",
        sys::esp_reset_reason_t_ESP_RST_INT_WDT
        | sys::esp_reset_reason_t_ESP_RST_TASK_WDT
        | sys::esp_reset_reason_t_ESP_RST_WDT => "watchdog",
        sys::esp_reset_reason_t_ESP_RST_DEEPSLEEP => "deepsleep",
        sys::esp_reset_reason_t_ESP_RST_BROWNOUT => "brownout",
        sys::esp_reset_reason_t_ESP_RST_USB => "usb",
        _ => "lainnya",
    }
}

pub struct Penyusun {
    boot: u32,
    urutan: u32,
}

impl Penyusun {
    pub fn new(boot: u32) -> Self {
        Self { boot, urutan: 0 }
    }

    /// Medan wajib yang ada di setiap pesan (Lampiran A.2).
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

    pub fn state_online(&mut self, mode: &str, status: &str, alasan: &str) -> String {
        let mut p = self.medan_wajib(mode);
        p["status"] = json!(status);
        p["alasan"] = json!(alasan);
        p["slot_aktif"] = json!(slot_aktif());
        p.to_string()
    }

    pub fn health(
        &mut self,
        mode: &str,
        rssi_dbm: i32,
        reconnect_count: u32,
        publish_gagal_count: u32,
    ) -> String {
        let mut p = self.medan_wajib(mode);
        p["heap_bebas_byte"] = json!(unsafe { sys::esp_get_free_heap_size() });
        p["rssi_dbm"] = json!(rssi_dbm);
        p["reconnect_count"] = json!(reconnect_count);
        p["publish_gagal_count"] = json!(publish_gagal_count);
        p["reset_reason"] = json!(reset_reason());
        p["slot_aktif"] = json!(slot_aktif());
        p.to_string()
    }

    pub fn alarm(
        &mut self,
        mode: &str,
        jenis: &str,
        tingkat: &str,
        nilai_pemicu: i64,
        ambang: i64,
        pesan: &str,
    ) -> String {
        let mut p = self.medan_wajib(mode);
        let ringkas: String = pesan.chars().take(120).collect();
        p["jenis"] = json!(jenis);
        p["tingkat"] = json!(tingkat);
        p["nilai_pemicu"] = json!(nilai_pemicu);
        p["ambang"] = json!(ambang);
        p["pesan"] = json!(ringkas);
        p.to_string()
    }

    #[allow(clippy::too_many_arguments)]
    pub fn ota_status(
        &mut self,
        mode: &str,
        state: &str,
        sebelumnya: &str,
        alasan: Option<&str>,
        kampanye: Option<&str>,
        sasaran: Option<&str>,
        slot_sasaran: Option<&str>,
        chunk_diterima: u32,
        chunk_total: u32,
    ) -> String {
        let mut p = self.medan_wajib(mode);
        p["campaign_id"] = json!(kampanye);
        p["state"] = json!(state);
        p["state_sebelumnya"] = json!(sebelumnya);
        p["alasan"] = json!(alasan);
        p["chunk_diterima"] = json!(chunk_diterima);
        p["chunk_total"] = json!(chunk_total);
        p["fw_version_berjalan"] = json!(FW_VERSION);
        p["fw_version_sasaran"] = json!(sasaran);
        p["slot_aktif"] = json!(slot_aktif());
        p["slot_sasaran"] = json!(slot_sasaran);
        p.to_string()
    }

    pub fn ota_ack(
        &mut self,
        mode: &str,
        kampanye: &str,
        seq: usize,
        diterima: bool,
        hash_cocok: bool,
    ) -> String {
        let mut p = self.medan_wajib(mode);
        p["campaign_id"] = json!(kampanye);
        p["seq"] = json!(seq);
        p["diterima"] = json!(diterima);
        p["chunk_hash_cocok"] = json!(hash_cocok);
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
