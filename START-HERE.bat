@echo off
setlocal EnableExtensions DisableDelayedExpansion
title GTA 6 Save Forge
cd /d "%~dp0"
call "%~dp0gta6forge.cmd" menu
set "EXITCODE=%ERRORLEVEL%"
if not "%EXITCODE%"=="0" pause
exit /b %EXITCODE%
