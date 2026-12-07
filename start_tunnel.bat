@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ========================================================
echo   MO LINK HTTPS MIEN PHI CHO DIEN THOAI (CLOUDFLARE)
echo ========================================================
echo.

set "CF_CMD="
if exist "bin\cloudflared.exe" (
    set "CF_CMD=bin\cloudflared.exe"
) else (
    where cloudflared >nul 2>&1
    if not errorlevel 1 set "CF_CMD=cloudflared"
)

if "%CF_CMD%"=="" (
    echo [!] Dang tai tu dong cloudflared.exe lan dau...
    if not exist "bin" mkdir bin
    powershell -Command "Invoke-WebRequest -Uri 'https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe' -OutFile 'bin\cloudflared.exe'"
    set "CF_CMD=bin\cloudflared.exe"
)

REM Doc CLOUDFLARE_TUNNEL_TOKEN tu file .env neu co (dung cho link ngan co dinh)
set "CF_TOKEN="
if exist ".env" (
    for /f "usebackq tokens=1,* delims==" %%a in (".env") do (
        if /i "%%a"=="CLOUDFLARE_TUNNEL_TOKEN" set "CF_TOKEN=%%b"
    )
)

if not "%CF_TOKEN%"=="" (
    echo [OK] Dang mo link ngan co dinh qua Cloudflare Named Tunnel...
    "%CF_CMD%" tunnel --no-autoupdate run --token %CF_TOKEN%
) else (
    echo Dang tao link HTTPS mien phi tro vao http://127.0.0.1:8000 ...
    echo ^(Meo: Dien CLOUDFLARE_TUNNEL_TOKEN vao .env neu muon dung link ngan co dinh karaoke-zalo...^)
    echo.
    "%CF_CMD%" tunnel --no-autoupdate --url http://127.0.0.1:8000
)
pause
