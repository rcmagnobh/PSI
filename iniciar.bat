@echo off
chcp 65001 >nul
title PSI - Consultorio de Psicologia
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo  [ERRO] Python nao encontrado. Instale em https://www.python.org/downloads/
  echo         marcando a opcao "Add Python to PATH".
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo  Primeira execucao: preparando ambiente...
  python -m venv .venv || (echo Falha ao criar venv & pause & exit /b 1)
  ".venv\Scripts\python.exe" -m pip install --quiet --upgrade pip
  ".venv\Scripts\python.exe" -m pip install --quiet -r requirements.txt || (echo Falha ao instalar dependencias & pause & exit /b 1)
)

".venv\Scripts\python.exe" app.py
pause
