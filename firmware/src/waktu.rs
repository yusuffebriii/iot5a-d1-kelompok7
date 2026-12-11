//! Penanda waktu UTC ISO 8601. Tanpa ketergantungan, jadi bisa diuji di laptop:
//!   rustc --test firmware/src/waktu.rs

/// Ubah detik sejak 1970-01-01 UTC menjadi teks seperti `2026-12-12T08:30:00Z`.
pub fn iso8601(detik: u64) -> String {
    let (mut hari, sisa) = (detik / 86400, detik % 86400);
    let mut tahun = 1970;
    loop {
        let panjang = if kabisat(tahun) { 366 } else { 365 };
        if hari < panjang {
            break;
        }
        hari -= panjang;
        tahun += 1;
    }
    let februari = if kabisat(tahun) { 29 } else { 28 };
    let mut bulan = 1;
    for panjang in [31, februari, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31] {
        if hari < panjang {
            break;
        }
        hari -= panjang;
        bulan += 1;
    }
    format!(
        "{tahun:04}-{bulan:02}-{:02}T{:02}:{:02}:{:02}Z",
        hari + 1,
        sisa / 3600,
        sisa / 60 % 60,
        sisa % 60
    )
}

fn kabisat(tahun: u64) -> bool {
    tahun % 4 == 0 && (tahun % 100 != 0 || tahun % 400 == 0)
}

#[cfg(test)]
mod uji {
    use super::iso8601;

    #[test]
    fn tanggal_yang_diketahui() {
        assert_eq!(iso8601(0), "1970-01-01T00:00:00Z");
        assert_eq!(iso8601(951_782_400), "2000-02-29T00:00:00Z");
        assert_eq!(iso8601(1_735_689_599), "2024-12-31T23:59:59Z");
        assert_eq!(iso8601(1_735_689_600), "2025-01-01T00:00:00Z");
        assert_eq!(iso8601(1_800_001_800), "2027-01-15T08:30:00Z");
    }
}
