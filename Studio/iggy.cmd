@echo off
setlocal
set "py=%~dp0..\.venv\Scripts\python.exe"
if not exist "%py%" set "py=python"
if defined IGGY_PYTHON set "py=%IGGY_PYTHON%"
if /i "%~1"=="publish" goto publish
if /i "%~1"=="check" goto check
"%py%" "%~dp0editkit.py" %*
exit /b %errorlevel%
:check
"%py%" "%~dp0Engine\export_check.py" "%~2"
exit /b %errorlevel%
:publish
"%py%" "%~dp0publish.py" "%~2"
exit /b %errorlevel%
