@echo off
rem Abre el visor con datos inventados, sin cuenta (doble clic).
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 visor.py --demo
) else (
  python visor.py --demo
)
if errorlevel 1 pause
