@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ========================================================
echo   KHOI DONG TRON BO KARAOKE MP3 CHO DIEN THOAI IPHONE
echo ========================================================
echo.
echo [1/2] Dang bat Backend Server trong cua so moi...
start "Karaoke MP3 Backend" cmd /c "call start_webapp.bat"

timeout /t 3 /nobreak >nul

echo [2/2] Dang bat Link HTTPS Cloudflare cho iPhone...
call start_tunnel.bat
