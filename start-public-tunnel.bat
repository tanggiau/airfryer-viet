@echo off
title AirFryer Viet - Public Cloudflare Tunnel
echo ====================================================
echo   AIRFRYER VIET - MO LINK CONG KHAI (CLOUDFLARE)
echo ====================================================
echo Dam bao ban da chay start-airfryer-viet.bat truoc!
echo Link HTTPS cong khai (*.trycloudflare.com) se hien ben duoi:
echo.
"%~dp0tools\cloudflared.exe" tunnel --url http://127.0.0.1:3000 --no-autoupdate
pause
