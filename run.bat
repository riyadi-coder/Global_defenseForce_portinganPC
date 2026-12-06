@echo off
cd /d "%~dp0"
python launcher\gdf_launcher.py
if errorlevel 1 pause
