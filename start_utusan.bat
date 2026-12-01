@echo off
setlocal EnableExtensions
chcp 65001 >nul
title TUAH AI - UTUSAN (dipencenkan)
cd /d "%~dp0"

echo.
echo  ============================================================
echo   UTUSAN telah DIPENCENKAN (2 Dis 2026)
echo  ============================================================
echo.
echo   Antara muka Telegram kini disediakan oleh Hermes gateway:
echo     TUAH   - profil default  (bot sendiri)
echo     JEBAT  - profil jebat    (bot sendiri)
echo     LEKIR  - profil lekir    (bot sendiri)
echo.
echo   Menjalankan UTUSAN akan mencipta pengundi kedua pada bot yang sama
echo   dan menyebabkan ralat Telegram 409 Conflict - jawapan bercampur antara
echo   ejen. Itulah punca jawapan TUAH muncul dalam chat JEBAT.
echo.
echo   Notifikasi keluar TUAH AI masih berfungsi melalui TUAH_TELEGRAM_TOKEN
echo   (sendMessage sahaja, tanpa polling) - lihat gerak/README.md.
echo.
echo   Kod lama disimpan untuk rujukan:
echo     utusan\               (modul)
echo     utusan\start_utusan.legacy.bat
echo.
echo   Untuk ujian tempatan sahaja (TIDAK disyorkan):
echo     set TUAH_UTUSAN_LEGACY=1 ^&^& .venv\Scripts\python.exe -m utusan.utama
echo.
pause
exit /b 1
