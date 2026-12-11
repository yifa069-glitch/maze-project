@echo off
setlocal
cd /d "%~dp0"
set "maze_python=..\.maze-venv\Scripts\python.exe"
if exist "%maze_python%" goto run
set "maze_python=..\..\.maze-venv\Scripts\python.exe"
if exist "%maze_python%" goto run
set "maze_python=python"
:run
"%maze_python%" main.py
if errorlevel 1 pause
