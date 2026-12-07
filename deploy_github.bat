@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ========================================================
echo   DAY CODE LEN GITHUB VA LAY LINK KARAOKE-ZALO (24/7)
echo ========================================================
echo.

gh auth status >nul 2>&1
if errorlevel 1 (
    echo [Buoc 1/3] Dang mo trinh duyet de dang nhap GitHub...
    echo ^(Hay chon GitHub.com -^> HTTPS -^> Login with a web browser^)
    echo.
    gh auth login -h github.com -p https -w
    if errorlevel 1 (
        echo [!] Chua dang nhap GitHub thanh cong. Vui long thu lai.
        pause
        exit /b 1
    )
)

echo.
echo [Buoc 2/3] Dang cap nhat Git va day kho 'karaoke-zalo' len GitHub...
git add -A
git diff --cached --quiet || git commit -m "Update Karaoke MP3 to Zalo family app"

git remote get-url origin >nul 2>&1
if errorlevel 1 (
    gh repo create karaoke-zalo --private --source=. --remote=origin --push
) else (
    git push -u origin main
)

echo.
echo [Buoc 3/3] Dang mo trang Render Blueprint de kich hoat link https://karaoke-zalo.onrender.com ...
echo ^(Tren trang Render vua mo: Chon kho 'karaoke-zalo' -^> Bam Apply la xong!^)
start "" "https://dashboard.render.com/select-repo?type=blueprint"
echo.
pause
