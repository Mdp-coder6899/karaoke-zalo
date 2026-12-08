@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Cai dat may chu Karaoke tai nha

echo ========================================================
echo   CAI DAT MAY NAY LAM MAY CHU KARAOKE (CHI LAM 1 LAN)
echo ========================================================
echo.

REM ---- 1. Ma PIN gia dinh ----
set "CUR_PIN="
for /f "usebackq tokens=1,* delims==" %%a in (".env") do (
    if /i "%%a"=="FAMILY_PIN" set "CUR_PIN=%%b"
)
if "%CUR_PIN%"=="" (
    echo [1/4] Dat ma PIN gia dinh - nen dung DUNG ma da nhap tren Render
    echo       de dien thoai cua ca nha khong phai nhap lai.
    set /p "NEW_PIN=      Nhap ma PIN roi bam Enter: "
    call :save_pin
) else (
    echo [1/4] Ma PIN gia dinh: da co san.
)

REM ---- 2. Tu bat khi mo Windows ----
echo [2/4] Cai tu bat may chu khi mo Windows...
REM Duong dan co dau tieng Viet: shortcut .lnk lam mat dau (thanh "?") nen dung 1 file .vbs
REM luu dang Unicode trong thu muc Startup, duong dan truyen qua bien moi truong.
set "KARAOKE_DIR=%~dp0"
powershell -NoProfile -Command "$st=[Environment]::GetFolderPath('Startup'); Remove-Item -LiteralPath ($st+'\Karaoke Zalo may chu.lnk') -ErrorAction SilentlyContinue; $v=$env:KARAOKE_DIR+'chay_an.vbs'; ('CreateObject(\"WScript.Shell\").Run \"wscript.exe \"\"'+$v+'\"\"\", 0, False') | Out-File -Encoding Unicode -LiteralPath ($st+'\Karaoke Zalo may chu.vbs')"

REM ---- 3. Bat may chu ngay bay gio ----
echo [3/4] Dang bat may chu...
wscript.exe "%~dp0chay_an.vbs"

REM ---- 4. Khong cho may ngu khi cam sac ----
echo [4/4] Cai may KHONG tu ngu khi dang cam dien (man hinh van tu tat)...
powershell -NoProfile -Command "powercfg /change standby-timeout-ac 0; powercfg /change hibernate-timeout-ac 0"

echo.
echo [XONG] May chu se tu chay moi khi bat may tinh.
echo        Nhat ky: data\may_chu.log
pause
exit /b 0

:save_pin
powershell -NoProfile -Command "$p=$env:NEW_PIN.Trim(); (Get-Content .env) -replace '^FAMILY_PIN=.*', ('FAMILY_PIN='+$p) | Set-Content -Encoding ascii .env"
exit /b 0
