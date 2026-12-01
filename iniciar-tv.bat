@echo off
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
  py -3 iniciar-tv.py
  pause
  exit /b
)
where python >nul 2>nul
if not errorlevel 1 (
  python iniciar-tv.py
  pause
  exit /b
)
echo Python 3 nao encontrado. Instale Python 3 e execute novamente.
pause
