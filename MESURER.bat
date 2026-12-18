@echo off
cd /d "%~dp0"
title Mesures de l'IA
if not exist ".venv\pret.txt" (
  echo Lancez d'abord JOUER.bat une fois.
  pause
  exit /b 1
)
echo Mesures en cours. Comptez 5 a 10 minutes, sans jouer en meme temps.
".venv\Scripts\python.exe" mesurer.py arbitre
".venv\Scripts\python.exe" mesurer.py suspects --nombre 12 --temperature 0.2
".venv\Scripts\python.exe" mesurer.py suspects --nombre 12 --temperature 0.6
".venv\Scripts\python.exe" mesurer.py suspects --nombre 12 --temperature 1.2
".venv\Scripts\python.exe" mesurer.py affaires --nombre 3
echo.
echo Termine. Les resultats sont dans journaux\mesures.md
pause
