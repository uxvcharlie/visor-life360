@echo off
rem Crea un acceso directo "Visor Life360" en el Escritorio (Windows). Doble clic.
cd /d "%~dp0.."
powershell -NoProfile -ExecutionPolicy Bypass -Command "$c=(Get-Location).Path; $s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Visor Life360.lnk'); $s.TargetPath=(Join-Path $c 'iniciar.bat'); $s.WorkingDirectory=$c; $s.WindowStyle=7; $s.Save()"
if errorlevel 1 (
  echo No se pudo crear el acceso directo.
) else (
  echo Listo: tienes "Visor Life360" en el Escritorio.
)
pause
