@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto nopy
py -3 run.py simulate
goto end
:nopy
python run.py simulate
:end
echo.
echo Server stopped.
pause
