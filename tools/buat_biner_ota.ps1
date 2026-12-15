# Bangun tiga biner app untuk uji OTA 5C (I3/I4), lengkap dengan SHA-256, CRC32, dan ukuran.
#   powershell -ExecutionPolicy Bypass -File tools\buat_biner_ota.ps1
# Hasil: hasil\ota\simpul-p1-<versi>.bin dan hasil\ota\biner_ota.json
#   0.1.0          versi dasar yang dipasang di papan (juga untuk uji turun versi)
#   1.1.0          versi normal lebih tinggi
#   1.2.0-failtest uji mandiri sengaja gagal, papan wajib kembali ke versi lama
$akar = Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot\aktifkan_alat.ps1"
$keluar = "$akar\hasil\ota"
New-Item -ItemType Directory -Force $keluar | Out-Null
$rilis = "$akar\t\xtensa-esp32s3-espidf\release"

$daftar = @(
    @{ Versi = '0.1.0'; Fitur = '' },
    @{ Versi = '1.1.0'; Fitur = '' },
    @{ Versi = '1.2.0-failtest'; Fitur = 'failtest' }
)
$catatan = @()
foreach ($d in $daftar) {
    $env:SIMPUL_FW_VERSION = $d.Versi
    $opsi = @(); if ($d.Fitur) { $opsi = '--features', $d.Fitur }
    Push-Location "$akar\firmware"
    try { cargo build --release --bin simpul-p1 @opsi; $kode = $LASTEXITCODE } finally { Pop-Location }
    if ($kode) { Write-Host "GAGAL: build $($d.Versi)"; exit 1 }
    $biner = "$keluar\simpul-p1-$($d.Versi).bin"
    espflash save-image --chip esp32s3 --flash-size 16mb "$rilis\simpul-p1" $biner
    if ($LASTEXITCODE) { Write-Host "GAGAL: membuat biner $($d.Versi)"; exit 1 }
    $catatan += "$($d.Versi)=$biner"
}
Remove-Item Env:SIMPUL_FW_VERSION -ErrorAction SilentlyContinue
# SHA-256, CRC32, dan jumlah potongan dihitung dengan Python (zlib) supaya sama dengan cara 5C.
& "$akar\.venv\Scripts\python.exe" "$PSScriptRoot\ringkas_biner_ota.py" --keluaran "$keluar\biner_ota.json" @catatan
if ($LASTEXITCODE) { Write-Host 'GAGAL: meringkas biner'; exit 1 }
