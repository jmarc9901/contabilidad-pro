@echo off
rem Inicia Contabilidad Pro desde el codigo fuente.
rem Si existe un entorno virtual .venv lo usa; si no, usa Python del sistema.
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
    set "PY=.venv\Scripts\python.exe"
) else (
    set "PY=python"
)

"%PY%" -X utf8 main.py %*
if errorlevel 1 (
    echo.
    echo No se pudo iniciar la aplicacion. Verifique que Python 3.10 o superior este instalado.
    pause
)
endlocal
