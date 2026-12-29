@echo off
cd /d "%~dp0"
if not exist "venv\Scripts\pythonw.exe" (echo Primero ejecuta instalar.bat. & pause & exit /b 1)
"venv\Scripts\python.exe" conversor.py --salir >nul 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0crear_acceso_directo.ps1" || (pause & exit /b 1)
start "" "%~dp0venv\Scripts\pythonw.exe" "%~dp0Conversor.pyw"
echo Listo.
timeout /t 2 >nul
