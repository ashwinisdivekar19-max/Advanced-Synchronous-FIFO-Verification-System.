@echo off
cd /d "%~dp0"
python app.py
if errorlevel 1 (
  echo.
  echo Could not launch the FIFO Digital Design Lab.
  echo Check Python 3.10+ and Tkinter installation.
  pause
)
