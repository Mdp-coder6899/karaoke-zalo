@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ========================================================
echo   KARAOKE YOUTUBE -^> MP3 ZALO GIA DINH (WEB APP)
echo ========================================================
echo.

if not exist "backend\.venv\Scripts\python.exe" (
    echo [1/2] Dang tao moi truong Python va cai thu vien lan dau...
    python -m venv backend\.venv
    backend\.venv\Scripts\pip.exe install -r backend\requirements.txt
)

echo.
echo [OK] Dang khoi dong may chu...
echo - Mo tren may tinh nay: http://localhost:8000
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /i "IPv4"') do (
    for /f "tokens=* delims= " %%b in ("%%a") do echo - Mo tren dien thoai cung Wi-Fi: http://%%b:8000
)
echo - De nut "Gui len Zalo ngay" hoat dong 1 cham tren dien thoai, hay chay them file start_tunnel.bat!
echo.

cd backend
.venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000
pause
