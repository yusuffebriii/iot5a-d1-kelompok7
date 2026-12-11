# Simpan WiFi dari firmware/rahasia.toml ke papan, lalu pasang lagi program utama.
#   powershell -ExecutionPolicy Bypass -File tools\atur_wifi.ps1
param([string]$Port = 'COM4')
$akar = Split-Path $PSScriptRoot -Parent
if (-not (Test-Path "$akar\firmware\rahasia.toml")) {
    Write-Host 'GAGAL: salin firmware\rahasia.contoh.toml menjadi firmware\rahasia.toml, lalu isi.'
    exit 1
}
$sementara = [IO.Path]::GetTempFileName()
try {
    & "$PSScriptRoot\isi_papan.ps1" -Program atur_rahasia -Port $Port
    if ($LASTEXITCODE) { exit 1 }
    & "$PSScriptRoot\rekam_serial.ps1" -Port $Port -Keluaran $sementara -PenandaAkhir '===SELESAI_ATUR_RAHASIA==='
    if ($LASTEXITCODE) { exit 1 }
    $baris = Select-String -Path $sementara -Pattern '^(WiFi tersimpan|GAGAL)' | Select-Object -First 1
    Write-Host $baris.Line
    if ($baris.Line -notlike 'WiFi tersimpan*') { exit 1 }
} finally {
    Remove-Item $sementara -Force
    # Biner ini memuat kata sandi, jadi tidak ditinggal di folder t.
    Remove-Item "$akar\t\atur_rahasia.bin" -Force -ErrorAction SilentlyContinue
}
& "$PSScriptRoot\isi_papan.ps1" -Program simpul-p1 -Port $Port
exit $LASTEXITCODE
