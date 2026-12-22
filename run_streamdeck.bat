@echo off
cd /d "%~dp0"

set "PY=python"
where py >nul 2>nul && set "PY=py -3"

%PY% main.py
if not errorlevel 1 exit /b 0

echo.
echo StreamDeck Emkytods n'a pas pu demarrer.
echo Verifiez que Python est installe, puis les dependances :
echo   %PY% -m pip install -r requirements.txt
pause
