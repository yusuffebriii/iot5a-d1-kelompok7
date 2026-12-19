# Uji I6 (gangguan): rekam log serial, tetap jalan walau USB papan dicabut lalu dicolok lagi.
#   powershell -ExecutionPolicy Bypass -File tools\rekam_i6.ps1
#   ... -Uji ota_negatif -Folder ota     (dipakai juga untuk uji OTA 02/06/07)
# Ctrl+C untuk berhenti. Hasil: hasil\i6\log_serial_i6_<tanggal-jam>.log
# Tiap baris diberi jam laptop. Baris "## " ditulis perekam, bukan papan.
# Membaca port dilakukan proses anak, sebab .NET bisa ikut mati saat port USB hilang mendadak.
# Catatan: membuka port kadang membuat papan mulai ulang; cek uptime_s di baris HITUNG.
param([int]$Menit = 60, [string]$Port = 'COM4', [string]$Log = '',
    [string]$Uji = 'i6', [string]$Folder = 'i6', [switch]$Anak)

function Write-Log([string]$teks) {
    for ($i = 0; $i -lt 20; $i++) {
        try { [IO.File]::AppendAllText($Log, $teks, (New-Object Text.UTF8Encoding($false))); return }
        catch { Start-Sleep -Milliseconds 50 }
    }
}
function Write-Peristiwa([string]$teks) {
    $b = "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss.fff') ## $teks"
    Write-Log "$b`n"
    Write-Host $b -ForegroundColor Yellow
}

if ($Anak) {
    $serial = New-Object System.IO.Ports.SerialPort $Port, 115200
    $serial.ReadBufferSize = 1MB
    $serial.Encoding = [Text.Encoding]::UTF8
    $serial.DtrEnable = $false
    $serial.RtsEnable = $false
    try { $serial.Open() } catch { exit 2 }
    Write-Peristiwa "$Port dibuka"
    $sisa = ''
    while ($true) {
        Start-Sleep -Milliseconds 100
        try { $sisa += $serial.ReadExisting() } catch { exit 3 }
        $baris = $sisa -split "`n"
        if ($baris.Count -lt 2) { continue }
        $sisa = $baris[-1]
        $cap = Get-Date -Format 'yyyy-MM-dd HH:mm:ss.fff'
        $isi = New-Object Text.StringBuilder
        foreach ($b in $baris[0..($baris.Count - 2)]) {
            $b = $b.Trim()
            # Nama jaringan WiFi tidak ikut disimpan.
            if (-not $b -or $b -match 'connected with|ssid') { continue }
            [void]$isi.Append("$cap $b`n")
            if ($b -match '^HITUNG|WiFi (tersambung|terputus|gagal)|MQTT ter|OTA: |boot ke-') {
                Write-Host "$($cap.Substring(11, 8)) $b"
            }
        }
        if ($isi.Length) { Write-Log $isi.ToString() }
    }
}

$akar = Split-Path $PSScriptRoot -Parent
New-Item -ItemType Directory -Force "$akar\hasil\$Folder" | Out-Null
$Log = "$akar\hasil\$Folder\log_serial_${Uji}_$(Get-Date -Format 'yyyyMMdd-HHmmss').log"
Write-Peristiwa "Uji $Uji papan g07-b01 mulai, rencana $Menit menit, zona waktu $([TimeZoneInfo]::Local.BaseUtcOffset)"
$jam = [Diagnostics.Stopwatch]::StartNew()
$ada = $true
$pakaiGagal = $false
$p = $null
try {
    while ($jam.Elapsed.TotalMinutes -lt $Menit) {
        $kini = [IO.Ports.SerialPort]::GetPortNames() -contains $Port
        if ($kini -ne $ada) {
            $ada = $kini
            if ($kini) { Write-Peristiwa "$Port muncul lagi (USB dicolok)" }
            else { Write-Peristiwa "$Port hilang (USB dicabut)" }
        }
        if (-not $kini -and $p -and -not $p.HasExited) { $p.Kill(); $p.WaitForExit() }
        if ($kini -and (-not $p -or $p.HasExited)) {
            if ($p -and $p.ExitCode -eq 2 -and -not $pakaiGagal) {
                $pakaiGagal = $true
                Write-Peristiwa "$Port belum bisa dibuka, dicoba terus (tutup monitor lain kalau ada)"
            }
            $p = Start-Process powershell.exe -NoNewWindow -PassThru -ArgumentList `
                "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" -Anak -Port $Port -Log `"$Log`""
            $null = $p.Handle
        }
        Start-Sleep -Milliseconds 250
    }
} finally {
    if ($p -and -not $p.HasExited) { $p.Kill() }
    Write-Peristiwa 'Perekaman selesai'
    Write-Host "Log tersimpan: $Log"
}
