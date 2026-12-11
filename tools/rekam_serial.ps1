# Mulai ulang papan dan rekam keluaran serialnya sampai penanda akhir muncul.
#   powershell -ExecutionPolicy Bypass -File tools\rekam_serial.ps1 -Keluaran hasil\serial_m4_mentah.log
# Tutup dulu program lain yang memakai port yang sama.
param(
    [Parameter(Mandatory)][string]$Keluaran,
    [string]$Port = 'COM4',
    [string]$PenandaAkhir = '===SELESAI_SEMUA_UJI_M4===',
    [int]$BatasDetik = 60
)
$ErrorActionPreference = 'Stop'
if (-not [IO.Path]::IsPathRooted($Keluaran)) { $Keluaran = Join-Path (Get-Location).Path $Keluaran }

$serial = New-Object System.IO.Ports.SerialPort $Port, 115200
$serial.ReadBufferSize = 1MB
$serial.Encoding = [Text.Encoding]::UTF8
$serial.DtrEnable = $false
$serial.Open()
$teks = New-Object Text.StringBuilder
try {
    # RTS terhubung ke pin reset pada papan DevKitC-1.
    $serial.RtsEnable = $true
    Start-Sleep -Milliseconds 150
    $serial.DiscardInBuffer()
    $serial.RtsEnable = $false
    $jam = [Diagnostics.Stopwatch]::StartNew()
    do {
        Start-Sleep -Milliseconds 100
        [void]$teks.Append($serial.ReadExisting())
        $selesai = $teks.ToString().Contains($PenandaAkhir)
    } until ($selesai -or $jam.Elapsed.TotalSeconds -ge $BatasDetik)
    # Ambil sisa baris penanda.
    Start-Sleep -Milliseconds 300
    [void]$teks.Append($serial.ReadExisting())
} finally {
    $serial.Close()
}
if (-not $selesai) {
    Write-Host "GAGAL: penanda tidak muncul dalam $BatasDetik detik. Berkas tidak ditulis. Keluaran terakhir:"
    Write-Host $teks.ToString().Substring([Math]::Max(0, $teks.Length - 1500))
    exit 1
}
[IO.File]::WriteAllText($Keluaran, $teks.ToString().Replace("`r`n", "`n"))
Write-Host "Rekaman disimpan: $Keluaran ($($teks.Length) karakter)"
