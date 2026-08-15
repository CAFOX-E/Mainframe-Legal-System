@echo off
title Stop Mainframe 3270 Server
echo Locating server process on port 2323...

for /f "tokens=5" %%a in ('netstat -aon ^| findstr :2323 ^| findstr LISTENING') do (
    echo Terminating process PID: %%a...
    taskkill /F /PID %%a
)

echo [OK] Server terminated.
pause
