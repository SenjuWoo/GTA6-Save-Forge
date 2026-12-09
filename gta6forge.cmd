@echo off
setlocal EnableExtensions DisableDelayedExpansion
rem GTA 6 Save Forge launcher. Uses, in order: the forge's .venv, Python on PATH, Save Garage's own Python.
rem No parenthesized block around the python call: %ERRORLEVEL% inside one is expanded before python runs.
set "G6F_ROOT=%~dp0"
set "PYTHONPATH=%G6F_ROOT%src;%PYTHONPATH%"
if exist "%G6F_ROOT%.venv\Scripts\python.exe" goto venv
where python >nul 2>nul
if not errorlevel 1 goto system_python
if exist "%LOCALAPPDATA%\Programs\Save Garage\app\python\python.exe" goto sg_python
echo GTA 6 Save Forge needs Python 3.10+ or Save Garage (which brings its own Python): https://savegarage.dev/download
exit /b 2
:venv
"%G6F_ROOT%.venv\Scripts\python.exe" -m gta6forge %*
exit /b %ERRORLEVEL%
:system_python
python -m gta6forge %*
exit /b %ERRORLEVEL%
:sg_python
"%LOCALAPPDATA%\Programs\Save Garage\app\python\python.exe" -m gta6forge %*
exit /b %ERRORLEVEL%
