@echo off
title Mizan check
cd /d "%~dp0"
if not exist "python\python.exe" (
  echo Extract the whole ZIP first, then open CHECK.bat from the new folder.
  pause
  exit /b 1
)
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONNOUSERSITE=1"
set "PYTHONUTF8=1"
echo.
echo   Testing every page and every model on this computer. This can take a few minutes.
echo.
"python\python.exe" -m pytest -q -p no:cacheprovider -W ignore tests
if errorlevel 1 (
  echo.
  echo   NOT READY. Take a photo of this window.
) else (
  echo.
  echo   READY. Everything works on this computer. Now open MIZAN.bat
)
echo.
pause
