# Build firmware, lalu isi ke slot A papan beserta bootloader rollback dan partisi A/B.
#   powershell -ExecutionPolicy Bypass -File tools\isi_papan.ps1
#   powershell -ExecutionPolicy Bypass -File tools\isi_papan.ps1 -Program uji_m4
param(
    [ValidateSet('simpul-p1', 'uji_m4', 'uji_rollback', 'atur_rahasia')][string]$Program = 'simpul-p1',
    [string]$Port = 'COM4'
)
$akar = Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot\aktifkan_alat.ps1"

Push-Location "$akar\firmware"
$opsi = @(); if ($Program -eq 'atur_rahasia') { $opsi = '--features', 'rahasia' }
try { cargo build --release --bin $Program @opsi; $kode = $LASTEXITCODE } finally { Pop-Location }
if ($kode) { Write-Host 'GAGAL: build'; exit 1 }

$rilis = "$akar\t\xtensa-esp32s3-espidf\release"
$biner = "$akar\t\$Program.bin"
espflash save-image --chip esp32s3 --flash-size 16mb "$rilis\$Program" $biner
if ($LASTEXITCODE) { Write-Host 'GAGAL: membuat biner'; exit 1 }

# otadata dihapus supaya papan selalu mulai dari slot A.
espflash flash --port $Port --chip esp32s3 --flash-size 16mb --non-interactive `
    --bootloader "$rilis\bootloader.bin" --partition-table "$akar\firmware\partisi.csv" `
    --target-app-partition ota_0 --erase-parts otadata "$rilis\$Program"
if ($LASTEXITCODE) { Write-Host 'GAGAL: mengisi papan'; exit 1 }
Write-Host "SHA-256 $Program.bin: $((Get-FileHash $biner).Hash.ToLower())"
