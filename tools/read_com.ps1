param(
    [string]$Port = "COM20",
    [int]$Seconds = 8,
    [int]$Baud = 115200
)
# Чтение лога загрузки CG_Scale: сбрасывает ESP32 по RTS (EN) и печатает порт.
# Порт смотреть в `arduino-cli board list` (25.12.2026 — COM20, USB-SERIAL CH340).
# Лог дублируется в %TEMP%\opencode\read_com.log
$sp = New-Object System.IO.Ports.SerialPort($Port, $Baud, [System.IO.Ports.Parity]::None, 8, [System.IO.Ports.StopBits]::One)
$sp.Handshake = [System.IO.Ports.Handshake]::None
$sp.ReadTimeout = 300
$sp.DtrEnable = $false
$sp.RtsEnable = $false
$sp.Open()
Start-Sleep -Milliseconds 150
$sp.DiscardInBuffer()
# сброс: EN (RTS) в 0, затем отпустить; DTR не трогаем (GPIO0 = высокий -> обычная загрузка)
$sp.RtsEnable = $true
Start-Sleep -Milliseconds 120
$sp.RtsEnable = $false
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$sb = New-Object System.Text.StringBuilder
while ($sw.Elapsed.TotalSeconds -lt $Seconds) {
    try {
        $s = $sp.ReadExisting()
        if ($s) { [void]$sb.Append($s) }
    } catch { }
    Start-Sleep -Milliseconds 30
}
$sp.Close()
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$text = $sb.ToString()
$logDir = Join-Path $env:TEMP "opencode"
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir | Out-Null }
[System.IO.File]::WriteAllText((Join-Path $logDir "read_com.log"), $text, (New-Object System.Text.UTF8Encoding($false)))
Write-Output $text
