@echo off
setlocal
cd /d "%~dp0"
if exist "VICTOR.IA.exe" (
  start "" "VICTOR.IA.exe"
  exit /b
)
if exist "desktop\src-tauri\target\release\victor-desktop.exe" (
  start "" "desktop\src-tauri\target\release\victor-desktop.exe"
  exit /b
)
if exist "%USERPROFILE%\.cargo\bin\cargo.exe" set "PATH=%USERPROFILE%\.cargo\bin;%PATH%"
cd desktop
if not exist node_modules (
  echo Instalando dependencias de interfaz...
  call npm.cmd ci
  if errorlevel 1 goto failed
)
call npm.cmd run desktop
if errorlevel 1 goto failed
exit /b
:failed
echo.
echo No se pudo iniciar Tauri. Revisa docs\TAURI_REACT.md.
echo La interfaz anterior sigue disponible con iniciar.bat.
pause
