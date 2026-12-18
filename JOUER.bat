@echo off
cd /d "%~dp0"
title Brigade Hudson

if exist ".venv\pret.txt" goto jouer

echo Premiere utilisation : installation en cours, une minute environ.
set PY=
py -3 --version >nul 2>nul && set PY=py -3
if not defined PY python --version >nul 2>nul && set PY=python
if not defined PY (
  echo Python est introuvable. Installez-le depuis https://www.python.org/downloads/
  echo en cochant "Add python.exe to PATH", puis relancez ce fichier.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" %PY% -m venv .venv
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
if errorlevel 1 (
  echo L'installation a echoue. Verifiez votre connexion internet.
  pause
  exit /b 1
)
where ollama >nul 2>nul
if errorlevel 1 (
  echo Ollama est introuvable. Installez-le depuis https://ollama.com/download
  pause
  exit /b 1
)
echo Verification du modele d'IA...
ollama pull ministral-3:3b
if errorlevel 1 (
  echo Ouvrez l'application Ollama, puis relancez ce fichier.
  pause
  exit /b 1
)
echo ok> ".venv\pret.txt"

:jouer
echo Le jeu s'ouvre dans votre navigateur. Gardez cette fenetre ouverte.
".venv\Scripts\python.exe" serveur.py
pause
