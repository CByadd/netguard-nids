@echo off
setlocal

REM Captures real traffic on this PC's network interface and feeds it
REM through the real detection pipeline into the same database start.bat's
REM backend is using. Needs Administrator privileges (packet capture always
REM does) - if not already elevated, this relaunches itself with a UAC
REM prompt so you don't have to remember to right-click "Run as administrator".
REM
REM Usage:
REM   start_live_capture.bat                 - auto-detects the interface
REM   start_live_capture.bat "Ethernet 4"     - use this exact interface
REM (auto-detection can pick the wrong adapter on machines with several
REM real + virtual ones - VPN, Docker, WSL, a disconnected Wi-Fi card that's
REM still nominally "up" - see docs/deployment.md. If so, run
REM   backend\.venv\Scripts\python collector\collectors\live_collector.py --list-interfaces
REM cross-checked against `ipconfig`'s real IPv4/Default Gateway, and pass
REM the right name here.)

cd /d "%~dp0"

net session >nul 2>&1
if not %errorlevel%==0 (
    echo Requesting Administrator privileges - a Windows prompt will appear...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList '%*' -Verb RunAs"
    exit /b
)

if not exist backend\.venv (
    echo Run start.bat first to set up the project - then run this again.
    pause
    exit /b 1
)

if not exist backend\.env (
    echo Run start.bat first to set up the project - then run this again.
    pause
    exit /b 1
)

echo Installing capture dependencies - first run only, needs Npcap installed:
echo   https://npcap.com/#download - check "Install Npcap in WinPcap API-compatible mode"
echo.
backend\.venv\Scripts\pip install -q -r collector\requirements.txt

set IFACE_ARG=
if not "%~1"=="" set IFACE_ARG=--interface "%~1"

echo.
if "%~1"=="" (
    echo Starting live capture - auto-detecting your active network interface.
) else (
    echo Starting live capture on interface: %~1
)
echo Writes into the same database the backend from start.bat uses.
echo Press Ctrl+C to stop; this does not affect the rest of the app.
echo.

REM Run with cwd=backend so it finds backend\.env and resolves a relative
REM sqlite DATABASE_URL to the exact same file the backend server uses.
pushd backend
.venv\Scripts\python ..\collector\collectors\live_collector.py %IFACE_ARG%
popd

pause
