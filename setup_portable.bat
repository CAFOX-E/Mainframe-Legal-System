@echo off
title Portable Setup - Mainframe 3270
cd /d "%~dp0"

echo.
echo ===============================================================
echo   PORTABLE SETUP - MAINFRAME 3270 - LEGAL SYSTEM
echo ===============================================================
echo.
echo   This script prepares the computer to run the server.
echo   Run it ONLY ONCE on each new computer.
echo.
echo ===============================================================
echo.

:: 1. Check if Python is installed
echo [1/3] Checking Python...
python --version >nul 2>nul
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Python NOT found on this computer!
    echo.
    echo   To install Python:
    echo   1. Go to: https://www.python.org/downloads/
    echo   2. Download the latest version for Windows
    echo   3. IMPORTANT: Check "Add Python to PATH" during installation
    echo   4. After installing, run this script again
    echo.
    pause
    exit /b 1
)
for /f "tokens=*" %%i in ('python --version 2^>^&1') do echo        %%i found. [OK]
echo.

:: 2. Allow Firewall (requests admin)
echo [2/3] Allowing port 2323 in Firewall...
echo        (If UAC popup appears, click YES)
echo.

:: Checks if it already has admin privileges
net session >nul 2>nul
if %errorlevel% equ 0 (
    :: Already admin - execute directly
    netsh advfirewall firewall delete rule name="Mainframe 3270 Server (Port 2323)" >nul 2>nul
    netsh advfirewall firewall add rule name="Mainframe 3270 Server (Port 2323)" dir=in action=allow protocol=TCP localport=2323 >nul 2>nul
    if %errorlevel% equ 0 (
        echo        Firewall allowed. [OK]
    ) else (
        echo        [WARNING] Could not allow. Run allow_firewall_admin.bat as Admin.
    )
) else (
    :: Requests elevation
    echo        Opening firewall allowance as Administrator...
    powershell -Command "Start-Process '%~dp0allow_firewall_admin.bat' -Verb RunAs -Wait" 2>nul
    if %errorlevel% equ 0 (
        echo        Firewall allowed. [OK]
    ) else (
        echo        [WARNING] Run allow_firewall_admin.bat manually as Administrator.
    )
)
echo.

:: 3. Done
echo [3/3] Setup completed!
echo.
echo ===============================================================
echo   ALL SET! Now you can:
echo.
echo   * Start the server:  start_server.bat
echo   * Connect locally:   Connect_Mainframe.bat
echo.
echo   Other computers on the same network can connect
echo   using the IP address displayed on the server terminal.
echo ===============================================================
echo.
pause
