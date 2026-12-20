@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\rekam_i6.ps1" -Uji demo -Folder demo %*
