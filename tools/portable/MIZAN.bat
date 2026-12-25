@echo off
title Mizan
cd /d "%~dp0"
if not exist "python\python.exe" goto :extract
if not exist "app\main.py" goto :extract
if /i "%PROCESSOR_ARCHITECTURE%"=="x86" if not defined PROCESSOR_ARCHITEW6432 goto :bits

rem Use only the Python and libraries inside this folder
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONNOUSERSITE=1"
set "PYTHONUTF8=1"

echo.
echo   Mizan is starting. The first time can take a minute.
echo   The browser opens by itself. Keep this window open while you use Mizan.
echo   To stop: close this window.
echo.
"python\python.exe" -m streamlit run app/main.py --server.fileWatcherType none
echo.
echo   Mizan stopped. If you see an error above, take a photo of this window.
pause
exit /b

:extract
echo.
echo   Files are missing. Extract the whole ZIP first:
echo   right-click the ZIP file, choose "Extract All", then open MIZAN.bat from the new folder.
echo.
pause
exit /b 1

:bits
echo.
echo   This computer runs 32-bit Windows. Mizan needs 64-bit Windows 10 or 11.
echo.
pause
exit /b 1
