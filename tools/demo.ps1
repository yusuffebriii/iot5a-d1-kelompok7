# Demo sidang progres P1, langkah demi langkah. Hasil demo masuk ke t\demo, sehingga bukti
# resmi di folder hasil tidak berubah.
#   powershell -ExecutionPolicy Bypass -File tools\demo.ps1
#   powershell -ExecutionPolicy Bypass -File tools\demo.ps1 -Mulai 6     (mulai dari langkah 6)
param(
    [string]$Port = 'COM4',
    [int]$Mulai = 1,
    [switch]$TanpaJeda
)
$akar = Split-Path $PSScriptRoot -Parent
Set-Location $akar
$env:PYTHONDONTWRITEBYTECODE = '1'
$py = "$akar\.venv\Scripts\python.exe"
$demo = "$akar\t\demo"
New-Item -ItemType Directory -Force $demo | Out-Null
. "$PSScriptRoot\aktifkan_alat.ps1"

function Show-Langkah([int]$n, [string]$judul, [string]$penjelasan) {
    Write-Host ''
    Write-Host ('=' * 70) -ForegroundColor Cyan
    Write-Host "LANGKAH $n. $judul" -ForegroundColor Cyan
    Write-Host ('=' * 70) -ForegroundColor Cyan
    Write-Host $penjelasan
    if (-not $TanpaJeda) { Read-Host 'Tekan Enter untuk menjalankan' | Out-Null }
}
function Stop-Gagal([string]$pesan) {
    Write-Host "GAGAL: $pesan" -ForegroundColor Red
    exit 1
}
function Invoke-Papan([string]$program) {
    & "$PSScriptRoot\isi_papan.ps1" -Program $program -Port $Port 2>&1 |
        Select-String 'Flashing has completed|SHA-256|GAGAL|error' | ForEach-Object { $_.Line }
    if ($LASTEXITCODE) { Stop-Gagal "mengisi $program ke papan" }
}
function Invoke-Rekam([string]$berkas, [string]$penanda, [int]$detik = 60) {
    & "$PSScriptRoot\rekam_serial.ps1" -Port $Port -Keluaran $berkas -PenandaAkhir $penanda -BatasDetik $detik
    if ($LASTEXITCODE) { Stop-Gagal 'merekam keluaran papan' }
}

if ($Mulai -le 1) {
    Show-Langkah 1 'Data D1 tidak berubah sejak diunduh' @'
Hash SHA-256 ketiga berkas UCI dihitung ulang lalu dicocokkan dengan data\checksums.sha256.
Bila satu byte saja berubah, hasilnya GAGAL.
'@
    & $py "$PSScriptRoot\buat_checksums.py" --periksa
    if ($LASTEXITCODE) { Stop-Gagal 'hash data' }
}

if ($Mulai -le 2) {
    Show-Langkah 2 'Data uji dikunci sebelum model disetel' @'
Riwayat Git dari commit pertama. Perhatikan urutannya: manifes uji (M3: bekukan manifes)
di-commit SEBELUM skrip pelatihan dan sebelum ada hasil model.
'@
    git -C $akar log --reverse --format='%h  %ad  %s' --date=format:'%d-%m %H:%M' | Select-Object -First 6
}

if ($Mulai -le 3) {
    Show-Langkah 3 'Hasil validasi silang menurut batch' @'
Setiap baris: satu batch utuh dipakai menguji, empat batch lain melatih.
Pembanding: tebakan kelas terbanyak. Angka dibaca dari hasil\skor_per_lipatan.csv.
'@
    & $py "$PSScriptRoot\tampilkan_lipatan.py"
    if ($LASTEXITCODE) { Stop-Gagal 'tabel validasi silang' }
}

if ($Mulai -le 4) {
    Show-Langkah 4 'Kode inferensi Rust diuji di laptop' @'
File firmware\src\inferensi.rs dan model.rs dikompilasi untuk laptop, dijalankan atas
100 vektor acuan, lalu dibandingkan dengan Python. Ambangnya ditetapkan sebelum uji.
'@
    & $py "$akar\tests\uji_acuan_host.py" 2>$null | Select-String '"(beda_label|status)"'
    if ($LASTEXITCODE) { Stop-Gagal 'uji di laptop' }
}

if ($Mulai -le 5) {
    Show-Langkah 5 'Papan ESP32-S3 terdeteksi' @'
Membaca identitas papan lewat USB: tipe chip dan ukuran flash.
'@
    espflash board-info --port $Port --non-interactive 2>&1 | Select-String 'Chip type|Flash size|MAC'
    if ($LASTEXITCODE) { Stop-Gagal "papan tidak terbaca di $Port" }
}

if ($Mulai -le 6) {
    Show-Langkah 6 'Inferensi di papan: 100 vektor dan 1000 pengukuran waktu' @'
Program uji_m4 diisi ke papan. Papan menjalankan model atas 100 vektor acuan dan
mengukur waktu 1000 kali. Hasilnya dikirim lewat USB lalu dibandingkan dengan Python.
Sekitar 1 sampai 2 menit.
'@
    Invoke-Papan 'uji_m4'
    Invoke-Rekam "$demo\m4.log" '===SELESAI_SEMUA_UJI_M4==='
    & $py "$PSScriptRoot\tangkap_serial_m4.py" --log "$demo\m4.log" --keluaran $demo |
        Select-String '"(median_us|p95_us|maks_us|cpu_freq_mhz|beda_label_asli|status)"'
    if ($LASTEXITCODE) { Stop-Gagal 'uji 100 vektor di papan' }
}

if ($Mulai -le 7) {
    Show-Langkah 7 'Mode replay dan pesan telemetri' @'
Program utama diisi ke papan. Papan menjalankan 8 sampel batch day-4-afternoon yang tidak
dipakai melatih, lalu menyusun pesan JSON sesuai draf kontrak MQTT.
Angka benar ini dari data arsip, BUKAN akurasi mengenali gas nyata.
'@
    Invoke-Papan 'simpul-p1'
    Invoke-Rekam "$demo\replay.log" '===SELESAI_SIKLUS_PESAN==='
    & $py "$PSScriptRoot\olah_replay.py" --log "$demo\replay.log" --keluaran $demo |
        Select-String '"(jumlah_cuplikan|beda_label_vs_python|benar_terhadap_label_dataset|pesan_diperiksa|status)"'
    if ($LASTEXITCODE) { Stop-Gagal 'mode replay' }
    Write-Host 'Contoh satu pesan:'
    Select-String "$demo\replay.log" -Pattern '^PESAN' | Select-Object -First 1 | ForEach-Object { $_.Line }
}

if ($Mulai -le 8) {
    Show-Langkah 8 'Bootloader rollback' @'
Program uji_rollback menyalin dirinya ke slot B lalu boot dari sana, tetapi sengaja tidak
mengonfirmasi. Bootloader harus mengembalikan papan ke slot A.
Ini menguji bootloader, belum uji OTA T-OTA-04/05. Program utama dipasang lagi sesudahnya.
'@
    Invoke-Papan 'uji_rollback'
    Invoke-Rekam "$demo\rollback.log" '===UJI_ROLLBACK_SELESAI==='
    Select-String "$demo\rollback.log" -Pattern '^ROLLBACK|UJI_ROLLBACK_SELESAI' | ForEach-Object { $_.Line }
    Invoke-Papan 'simpul-p1'
}

Write-Host ''
Write-Host 'DEMO SELESAI. Rekaman demo ada di t\demo.' -ForegroundColor Green
