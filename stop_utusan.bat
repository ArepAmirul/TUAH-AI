@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul
title TUAH AI - Hentikan UTUSAN
cd /d "%~dp0"

set "LOCK=%~dp0data\utusan.lock"
if not exist "%LOCK%" (
  echo Tiada fail kunci UTUSAN. Bot mungkin tidak berjalan.
  echo Jika proses masih hidup, semak: tasklist ^| findstr python
  pause
  exit /b 0
)

set "PID="
for /f "usebackq tokens=2 delims=:" %%A in (`findstr /c:"pid" "%LOCK%"`) do set "PID=%%A"
set "PID=%PID:,=%"
set "PID=%PID: =%"

if not defined PID (
  echo Fail kunci tidak sah. Padam %LOCK% secara manual jika bot sudah berhenti.
  pause
  exit /b 1
)

echo Menghentikan UTUSAN (PID %PID%)...
taskkill /PID %PID% /T /F >nul 2>&1
if errorlevel 1 (
  echo   Proses tidak dijumpai. Fail kunci lama akan dipadam.
)
del /q "%LOCK%" >nul 2>&1
echo Selesai.
pause
exit /b 0
