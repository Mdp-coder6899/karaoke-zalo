@echo off
chcp 65001 >nul
cd /d "%~dp0zalo-bot"

echo ========================================================
echo   BOT ZALO GIA DINH (TUY CHON - DUNG NICK ZALO PHU!)
echo ========================================================
echo.
echo LUU Y: Hay chay start_webapp.bat truoc de bat Backend API.
echo.

if not exist "node_modules" (
    echo Dang cai dat thu vien Node.js cho Zalo Bot lan dau...
    call npm install
)

node index.js
pause
