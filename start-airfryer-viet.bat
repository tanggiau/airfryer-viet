@echo off
chcp 65001 >nul
title Khoi dong AIRFRYER VIET (Backend + Frontend)
echo ========================================================
echo   DANG KHOI DONG HE THONG AIRFRYER VIET...
echo ========================================================

cd /d "%~dp0"

start "AirFryer Viet - Backend (:8000)" cmd /k "cd /d "%~dp0backend" && .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000"
timeout /t 2 /nobreak >nul

start "AirFryer Viet - Frontend (:3000)" cmd /k "cd /d "%~dp0frontend" && npm.cmd run start"
timeout /t 3 /nobreak >nul

start "" "http://localhost:3000"
echo Da mo trinh duyet tai http://localhost:3000 !
echo Trang quan tri Admin: http://localhost:3000/admin
pause
