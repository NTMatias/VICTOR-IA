@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Primero ejecuta instalar.bat.
    pause
    exit /b 1
)
rem Usar este entorno directamente: activate.bat puede conservar una ruta antigua.
call "%~dp0iniciar_moderno.bat"
if errorlevel 1 (
    echo.
    echo VICTOR.IA no pudo arrancar. Revisa el mensaje anterior y data\victor.log.
    pause
    exit /b 1
)
endlocal
