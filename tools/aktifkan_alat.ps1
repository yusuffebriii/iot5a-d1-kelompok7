# Arahkan alat ESP32-S3 ke folder .alat di proyek ini, hanya untuk terminal ini.
#   . .\tools\aktifkan_alat.ps1
$alat = Join-Path (Split-Path $PSScriptRoot -Parent) '.alat'
$env:RUSTUP_HOME = "$alat\rustup"
$env:CARGO_HOME = "$alat\cargo"
$env:Path = "$alat\bin;C:\Program Files\Git\cmd;$env:Path"
# espup menulis letak libclang ke berkas ini.
if (Test-Path "$alat\export-esp.ps1") { . "$alat\export-esp.ps1" }
