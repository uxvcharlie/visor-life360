@echo off
rem Guarda tu token de Life360 (doble clic). Pegalo con clic derecho y presiona Enter.
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 visor.py token
) else (
  python visor.py token
)
pause
