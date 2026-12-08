@echo off
REM Chay may chu Karaoke o che do nen, tu khoi dong lai neu bi tat ngang.
REM File nay duoc goi an boi chay_an.vbs khi mo Windows - khong can bam tay.
chcp 65001 >nul
cd /d "%~dp0backend"

if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    .venv\Scripts\pip.exe install -r requirements.txt
)

if not exist "..\data" mkdir "..\data"

:loop
echo [%date% %time%] Khoi dong may chu Karaoke >> "..\data\may_chu.log"
.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 >> "..\data\may_chu.log" 2>&1
echo [%date% %time%] May chu dung, tu bat lai sau 5 giay >> "..\data\may_chu.log"
REM ping thay cho timeout: timeout khong cho doi khi chay an (khong co cua so)
ping -n 6 127.0.0.1 >nul
goto loop
