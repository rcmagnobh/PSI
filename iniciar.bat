@echo off
chcp 65001 >nul
title PSI - Consultorio de Psicologia
cd /d "%~dp0"

rem Verifica/instala Python, ambiente virtual e dependencias (ver preparar_ambiente.ps1)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0preparar_ambiente.ps1"
if errorlevel 1 (
  echo  Nao foi possivel preparar o ambiente. Leia a mensagem acima.
  pause
  exit /b 1
)

".venv\Scripts\python.exe" app.py
pause
