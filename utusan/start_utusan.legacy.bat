@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul
title TUAH AI - UTUSAN (Telegram)
cd /d "%~dp0"

echo.
echo  ============================================================
echo   UTUSAN  -  antara muka Telegram untuk TUAH AI
echo  ============================================================
echo.

set "PY=%~dp0.venv\Scripts\python.exe"

echo [1/4] Memeriksa virtual environment...
if not exist "%PY%" (
  echo   GAGAL: %PY% tidak dijumpai. Jalankan start_tuah.bat dahulu.
  pause
  exit /b 1
)

echo [2/4] Memeriksa .env...
if not exist ".env" (
  echo   GAGAL: .env tiada. Salin .env.example kepada .env dan isi nilainya.
  pause
  exit /b 1
)
set "ADA_TOKEN="
set "ADA_USERS="
for /f "usebackq tokens=2 delims==" %%A in (`findstr /b /c:"TELEGRAM_BOT_TOKEN=" ".env"`) do if not "%%A"=="" set "ADA_TOKEN=1"
for /f "usebackq tokens=2 delims==" %%A in (`findstr /b /c:"TELEGRAM_ALLOWED_USERS=" ".env"`) do if not "%%A"=="" set "ADA_USERS=1"
if not defined ADA_TOKEN (
  echo   BLOCKER: TELEGRAM_BOT_TOKEN tiada. Cipta bot baharu dengan @BotFather.
  pause
  exit /b 1
)
if not defined ADA_USERS (
  echo   BLOCKER: TELEGRAM_ALLOWED_USERS tiada. Isi dengan ID Telegram berangka Tuan.
  pause
  exit /b 1
)
echo   Token dan senarai kebenaran dikesan ^(nilai tidak dipaparkan^).

echo [3/4] Memeriksa aplikasi TUAH pada port 8765...
"%PY%" -c "import urllib.request,json,sys;d=json.load(urllib.request.urlopen('http://127.0.0.1:8765/api/kesihatan',timeout=4));print('   TUAH:',d['status'],'| warkah sedia:',d['warkah']['sedia'])" 2>nul
if errorlevel 1 (
  echo   AMARAN: TUAH tidak menjawab pada http://127.0.0.1:8765
  echo   UTUSAN akan tetap berjalan, tetapi setiap arahan akan gagal sehingga TUAH dimulakan.
  echo   Jalankan start_tuah.bat dalam tetingkap lain.
)

echo [4/4] Memulakan UTUSAN ^(long polling^)...
echo   Henti: Ctrl+C atau stop_utusan.bat
echo.
"%PY%" -m utusan.utama
set "KOD=%ERRORLEVEL%"
if not "%KOD%"=="0" (
  echo.
  echo   UTUSAN berhenti dengan kod %KOD%.
  echo   Log: data\utusan.log
  pause
)
exit /b %KOD%
