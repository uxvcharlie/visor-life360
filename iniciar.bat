@echo off
rem Abre el visor en Windows (doble clic).
rem Desde una terminal tambien sirve: iniciar.bat token  /  iniciar.bat --demo
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 visor.py %*
) else (
  python visor.py %*
)
if errorlevel 1 (
  echo.
  echo Algo salio mal. Si dice que no encuentra Python, instalalo desde https://www.python.org/downloads/
  echo y marca la casilla "Add python.exe to PATH".
  pause
)
