@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Ambiente Python ausente. Crie .venv e instale requirements.txt conforme README.md.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" main.py
