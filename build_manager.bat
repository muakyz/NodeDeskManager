@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% --version || goto error
if not exist .venv\Scripts\python.exe %PY% -m venv .venv || goto error
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto error
set "REPO=%~1"
if not defined REPO set /p "REPO=GitHub owner/repo (bos ise yerel kurulum): "
.venv\Scripts\python.exe build_release.py --repo "%REPO%" || goto error
echo Kurulum: release\NodeDeskManager-Setup.exe
pause
exit /b 0
:error
echo Derleme basarisiz.
pause
exit /b 1
