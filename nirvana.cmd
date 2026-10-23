@echo off
if not exist "%~dp0.venv\Scripts\python.exe" (
  echo Run setup.ps1 first to install Python 3.12 and Nirvana.
  exit /b 1
)
"%~dp0.venv\Scripts\python.exe" -m nirvana %*
