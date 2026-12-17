# Uji I2: rekam log serial papan selama telemetri (bawaan 33 menit), lalu hitung pesan per topik.
#   powershell -ExecutionPolicy Bypass -File tools\rekam_i2.ps1
#   powershell -ExecutionPolicy Bypass -File tools\rekam_i2.ps1 -Menit 2      (uji coba singkat)
# Hasil: hasil\i2\log_serial_i2.log dan hasil\i2\hitung_i2.json.
# Log ditulis sambil berjalan, jadi Ctrl+C di tengah jalan tetap menyisakan log yang bisa diolah.
param([int]$Menit = 33, [string]$Port = 'COM4')
$akar = Split-Path $PSScriptRoot -Parent
$folder = "$akar\hasil\i2"
New-Item -ItemType Directory -Force $folder | Out-Null
$log = "$folder\log_serial_i2.log"

$serial = New-Object System.IO.Ports.SerialPort $Port, 115200
$serial.ReadBufferSize = 1MB
$serial.Encoding = [Text.Encoding]::UTF8
$serial.DtrEnable = $false
$serial.RtsEnable = $false
try { $serial.Open() } catch {
    Write-Host "GAGAL: $Port sedang dipakai. Tutup monitor (Ctrl+C) atau Arduino IDE dulu."
    exit 1
}
$tulis = New-Object IO.StreamWriter($log, $false, (New-Object Text.UTF8Encoding($false)))
$tulis.WriteLine("# Uji I2 papan g07-b01, mulai $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') waktu laptop, rencana $Menit menit")
$sisa = ''
$jam = [Diagnostics.Stopwatch]::StartNew()
$terakhir = -1
Write-Host "Merekam $Menit menit. Biarkan papan tercolok dan hotspot menyala. Baris HITUNG muncul tiap menit:"
try {
    while ($jam.Elapsed.TotalMinutes -lt $Menit) {
        Start-Sleep -Milliseconds 200
        $sisa += $serial.ReadExisting()
        $baris = $sisa -split "`n"
        $sisa = $baris[-1]
        foreach ($b in $baris[0..($baris.Count - 2)]) {
            $b = $b.TrimEnd("`r")
            # Nama jaringan WiFi tidak ikut disimpan.
            if ($b -match 'connected with|ssid') { continue }
            $tulis.WriteLine($b)
            if ($b -match '^HITUNG') { Write-Host "  $b" }
        }
        $tulis.Flush()
        $menitKe = [int][math]::Floor($jam.Elapsed.TotalMinutes)
        if ($menitKe -ne $terakhir -and $menitKe % 5 -eq 0) {
            $terakhir = $menitKe
            Write-Host "[$menitKe/$Menit menit]"
        }
    }
} finally {
    $tulis.Close()
    $serial.Close()
}
Write-Host "Log tersimpan: $log"
& "$akar\.venv\Scripts\python.exe" "$PSScriptRoot\olah_i2.py" --log $log --keluaran "$folder\hitung_i2.json"
