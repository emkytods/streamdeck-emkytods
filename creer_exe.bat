@echo off
rem Cree "StreamDeck Emkytods.exe" ici, puis un raccourci sur le Bureau.
cd /d "%~dp0"

set "PY=python"
where py >nul 2>nul && set "PY=py -3"

%PY% -c "import sys; sys.path.insert(0, 'src'); import build_exe as b; b.exe_name = lambda s: 'StreamDeck Emkytods'; b.build('main.py')"
if errorlevel 1 (echo. & echo Echec de la conversion. Fermez l'application puis relancez. & pause & exit /b 1)

set "SD_DIR=%CD%"
powershell -NoProfile -Command "$l = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'StreamDeck Emkytods.lnk')); $l.TargetPath = Join-Path $env:SD_DIR 'StreamDeck Emkytods.exe'; $l.WorkingDirectory = $env:SD_DIR; $l.Save()"
if errorlevel 1 (echo Exe cree, mais pas le raccourci.) else (echo Termine : raccourci ajoute sur le Bureau.)
echo.
echo Ecran tactile mal associe ? Lancez : control /name Microsoft.TabletPCSettings
pause
