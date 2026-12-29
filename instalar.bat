@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title Instalar Conversor de formatos
echo.
echo  ===  Conversor de formatos - instalacion  ===
echo.
if not exist "conversor.py" (echo ERROR: falta conversor.py en esta carpeta. & goto :error)
set "PYTEST=import sys; sys.exit(0 if (3, 10) <= sys.version_info[:2] <= (3, 15) else 1)"

echo [1/7] Cerrando la app si esta abierta...
if exist "venv\Scripts\python.exe" "venv\Scripts\python.exe" conversor.py --salir >nul 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Sleep -Milliseconds 800; Get-CimInstance Win32_Process | Where-Object { ($_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe') -and $_.CommandLine -like '*conversor.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"

echo [2/7] Buscando un Python compatible, de la 3.10 a la 3.15...
set "PY="
py -3 -c "%PYTEST%" >nul 2>&1 && set "PY=py -3"
for %%v in (3.12 3.13 3.11 3.14 3.10 3.15) do (
  if not defined PY py -%%v -c "%PYTEST%" >nul 2>&1 && set "PY=py -%%v"
)
if not defined PY python -c "%PYTEST%" >nul 2>&1 && set "PY=python"
if not defined PY (
  echo   No hay un Python compatible. Se instala Python 3.12; los demas Python no se tocan...
  winget install -e --id Python.Python.3.12 --scope user --accept-source-agreements --accept-package-agreements
  py -3.12 -c "%PYTEST%" >nul 2>&1 && set "PY=py -3.12"
)
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PY if exist "%LOCALAPPDATA%\Python\pythoncore-3.12-64\python.exe" set PY="%LOCALAPPDATA%\Python\pythoncore-3.12-64\python.exe"
if not defined PY (echo ERROR: no se pudo instalar Python. Instala Python 3.12 desde python.org y vuelve a ejecutar este archivo. & goto :error)
%PY% -c "import sys; print('  Python ' + sys.version.split()[0])"

echo [3/7] Preparando el entorno propio de la app...
if exist "venv\Scripts\python.exe" (
  "venv\Scripts\python.exe" -c "%PYTEST%" >nul 2>&1 || (
    echo   El entorno usa un Python no compatible, se vuelve a crear...
    rmdir /s /q "venv"
  )
)
if exist "venv\Scripts\python.exe" (
  "venv\Scripts\python.exe" -m pip --version >nul 2>&1 || (
    echo   El entorno no funciona, se vuelve a crear...
    rmdir /s /q "venv"
  )
)
if not exist "venv\Scripts\python.exe" (
  %PY% -m venv "venv" || (echo ERROR: no se pudo crear el entorno. & goto :error)
)
set "VPY=%~dp0venv\Scripts\python.exe"
"%VPY%" -m pip --version >nul 2>&1 || (echo ERROR: el entorno se ha creado pero no funciona. & goto :error)

echo [4/7] Instalando librerias. La primera vez tarda unos minutos...
"%VPY%" -m pip install --disable-pip-version-check -r requirements.txt || (echo ERROR: no se pudieron instalar las librerias. Revisa la conexion a internet. & goto :error)
"%VPY%" -c "import PySide6.QtWidgets, PySide6.QtMultimedia, PySide6.QtNetwork" || (echo ERROR: PySide6 no se ha instalado bien. & goto :error)

echo [5/7] Comprobando FFmpeg...
"%VPY%" conversor.py --comprobar-ffmpeg >nul 2>&1
if errorlevel 1 (
  echo   FFmpeg no encontrado. Instalando con winget...
  winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
  "%VPY%" conversor.py --comprobar-ffmpeg >nul 2>&1 || echo   AVISO: FFmpeg sigue sin aparecer. Cierra sesion o reinicia el PC y vuelve a ejecutar instalar.bat.
)

echo [6/7] Preparando la app para que abra mas rapido...
"%VPY%" -m compileall -q "%~dp0conversor.py" >nul 2>&1

echo [7/7] Creando accesos directos...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0crear_acceso_directo.ps1" || (echo ERROR: no se pudieron crear los accesos directos. & goto :error)

start "" "%~dp0venv\Scripts\pythonw.exe" "%~dp0Conversor.pyw"
echo.
echo  Listo. El Conversor se esta abriendo.
echo  A partir de ahora abrelo desde el escritorio o desde el menu Inicio.
echo.
pause
exit /b 0

:error
echo.
echo  La instalacion NO se ha completado. Revisa el mensaje de arriba.
echo.
pause
exit /b 1
