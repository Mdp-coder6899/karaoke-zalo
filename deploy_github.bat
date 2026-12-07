@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Dua Karaoke-Zalo len Cloud

echo ========================================================
echo   DAY CODE LEN GITHUB VA LAY LINK KARAOKE-ZALO (24/7)
echo ========================================================
echo.

where gh >nul 2>&1
if errorlevel 1 (
    echo [!] May chua cai GitHub CLI. Mo PowerShell va chay lenh sau roi chay lai file nay:
    echo        winget install --id GitHub.cli
    pause
    exit /b 1
)

gh auth status >nul 2>&1
if not errorlevel 1 goto :logged_in

echo [Buoc 1/3] DANG NHAP GITHUB
echo --------------------------------------------------------
echo  GitHub se hien MA 8 KY TU dang  ABCD-1234
echo.
echo  KHONG CAN GO TAY - ma da duoc CHEP SAN vao bo nho tam:
echo    1. Bam phim ENTER de mo trinh duyet.
echo    2. Neu trang hoi tai khoan: bam "Continue".
echo    3. Bam chuot vao O DAU TIEN, nhan  Ctrl + V  (dan ma).
echo    4. Bam "Continue"  roi  "Authorize github".
echo    5. Quay lai cua so nay, doi chu "Logged in as ...".
echo.
echo  Neu Ctrl+V khong duoc: go tay 8 ky tu ben duoi
echo  (khong can go dau gach ngang, chu hoa/thuong deu duoc).
echo --------------------------------------------------------
echo.
gh auth login --hostname github.com --git-protocol https --web --clipboard
if errorlevel 1 (
    echo.
    echo [!] Chua dang nhap GitHub thanh cong.
    echo     Ma 8 ky tu chi dung duoc khoang 15 phut - hay chay lai file nay de lay ma moi.
    pause
    exit /b 1
)

:logged_in
REM Cho git dung luon tai khoan GitHub vua dang nhap (khong hoi mat khau khi push)
gh auth setup-git >nul 2>&1
for /f "tokens=*" %%u in ('gh api user --jq .login 2^>nul') do set "GH_USER=%%u"
echo [OK] Da dang nhap GitHub: %GH_USER%

echo.
echo [Buoc 2/3] Dang cap nhat Git va day kho 'karaoke-zalo' len GitHub...
git add -A
git diff --cached --quiet || git commit -m "Update Karaoke MP3 to Zalo family app"

git remote get-url origin >nul 2>&1
if errorlevel 1 (
    gh repo view karaoke-zalo >nul 2>&1
    if errorlevel 1 (
        gh repo create karaoke-zalo --private --source=. --remote=origin --push
    ) else (
        git remote add origin https://github.com/%GH_USER%/karaoke-zalo.git
        git push -u origin main
    )
) else (
    git push -u origin main
)
if errorlevel 1 (
    echo.
    echo [!] Day code len GitHub bi loi - xem dong bao loi phia tren.
    pause
    exit /b 1
)

echo.
echo [Buoc 3/3] Mo trang Render de bat link https://karaoke-zalo.onrender.com ...
echo   - Dang nhap Render bang nut "GitHub".
echo   - Chon kho 'karaoke-zalo'  -^>  dien FAMILY_PIN (ma PIN gia dinh)  -^>  bam Apply.
start "" "https://dashboard.render.com/select-repo?type=blueprint"
echo.
pause
