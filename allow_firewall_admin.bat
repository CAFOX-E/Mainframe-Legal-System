@echo off
title Allow Port 2323 in Windows Firewall
echo Requesting Administrator privileges to allow port 2323...

:: Removes old rule (if exists) to avoid duplicates
netsh advfirewall firewall delete rule name="Mainframe 3270 Server (Port 2323)" >nul 2>nul

:: Creates new rule
netsh advfirewall firewall add rule name="Mainframe 3270 Server (Port 2323)" dir=in action=allow protocol=TCP localport=2323

if %errorlevel% equ 0 (
    echo [OK] Port 2323 successfully allowed in Windows Firewall!
    echo      Other computers on the network will be able to connect to the server.
) else (
    echo [WARNING] Run this file by right-clicking -^> "Run as Administrator".
)

pause
