@echo off
title Connect to Mainframe 3270
set PORT=2323

:: Reads the server IP automatically saved when starting the server
set "IP_FILE=%~dp0data\server_ip.txt"
if exist "%IP_FILE%" (
    set /p HOST=<"%IP_FILE%"
) else (
    set HOST=127.0.0.1
    echo [WARNING] File data\server_ip.txt not found.
    echo           Using 127.0.0.1 (local connection).
    echo           Start the server first to generate the IP automatically.
    echo.
)

echo Connecting to Mainframe at %HOST%:%PORT%...

:: Searches for the pw3270 executable in standard locations
if exist "%ProgramFiles%\pw3270\pw3270.exe" (
    start "" "%ProgramFiles%\pw3270\pw3270.exe" %HOST%:%PORT%
    exit /b 0
)
if exist "%ProgramFiles(x86)%\pw3270\pw3270.exe" (
    start "" "%ProgramFiles(x86)%\pw3270\pw3270.exe" %HOST%:%PORT%
    exit /b 0
)
if exist "%LOCALAPPDATA%\Programs\pw3270\pw3270.exe" (
    start "" "%LOCALAPPDATA%\Programs\pw3270\pw3270.exe" %HOST%:%PORT%
    exit /b 0
)

:: Tries to execute directly if it is in the PATH
where pw3270 >nul 2>nul
if %errorlevel% equ 0 (
    start "" pw3270 %HOST%:%PORT%
    exit /b 0
)

:: If pw3270 was not found
echo ===============================================================
echo  EMULATOR pw3270 NOT FOUND ON THIS COMPUTER
echo ===============================================================
echo  To access the system on this computer, install pw3270:
echo  1. Download the pw3270 installer for Windows
echo  2. After installing, run this shortcut again
echo.
echo  Server Host : %HOST%
echo  Port        : %PORT%
echo ===============================================================
pause
