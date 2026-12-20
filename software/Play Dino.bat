@echo off
title Morse Dynamics - Pulse Box
cd /d "%~dp0"
echo.
echo   MORSE DYNAMICS  -  Pulse Box
echo   ----------------------------
echo   1. Box plugged in, electrodes on.
echo   2. Keep your arm relaxed for 2 seconds.
echo   3. Click the Dino page, then clench to jump.
echo   To stop: close this window.
echo.

python -c "import serial, pynput" 2>nul
if errorlevel 1 (
    echo   First run: installing helpers, one moment...
    python -m pip install --quiet pyserial pynput
)

start "" chrome "chrome://dino"
python emg_to_space.py %*

echo.
pause
