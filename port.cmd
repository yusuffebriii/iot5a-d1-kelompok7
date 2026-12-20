@echo off
powershell -NoProfile -Command "[System.IO.Ports.SerialPort]::GetPortNames()"
