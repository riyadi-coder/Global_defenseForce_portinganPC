@echo off
rem GDF Native Launcher - (c) 2026 ry.riyadi. Builds "GDF Native Launcher.exe" (PyInstaller, one folder) and the release ZIP.
cd /d "%~dp0"
python -m pip install --upgrade pyinstaller || goto :fail
python -m PyInstaller --noconfirm --clean --windowed --onedir ^
  --name "GDF Native Launcher" ^
  --paths launcher ^
  --icon launcher\assets\ry.ico --add-data "launcher\assets;assets" ^
  --hidden-import gdf_cheat_page --hidden-import gdf_cheats --hidden-import gdf_config --hidden-import gdf_ctl --hidden-import gdf_engine --hidden-import gdf_i18n --hidden-import gdf_iso --hidden-import gdf_keys --hidden-import gdf_pad --hidden-import gdf_pad_editor ^
  --hidden-import gdf_paths --hidden-import gdf_saves --hidden-import gdf_setup --hidden-import gdf_theme ^
  launcher\gdf_launcher.py || goto :fail

set "OUT=dist\GDF Native Launcher"
rem never ship the builder's own settings, saves or artwork
if exist "%OUT%\user" rmdir /s /q "%OUT%\user"
copy /y LICENSE "%OUT%\LICENSE.txt" >nul
copy /y README.md "%OUT%\README.md" >nul
copy /y NOTICE.md "%OUT%\NOTICE.md" >nul
copy /y CHANGELOG.md "%OUT%\CHANGELOG.md" >nul
copy /y "CARA PAKAI.txt" "%OUT%\CARA PAKAI.txt" >nul

for /f "usebackq delims=" %%v in (`python -c "import sys; sys.path.insert(0, 'launcher'); import gdf_paths; print(gdf_paths.APP_VERSION)"`) do set "VER=%%v"
set "ZIP=dist\GDF-Native-Launcher-v%VER%-Windows.zip"
if exist "%ZIP%" del /q "%ZIP%"
powershell -NoProfile -Command "Compress-Archive -Path 'dist\GDF Native Launcher' -DestinationPath '%ZIP%'" || goto :fail

echo.
echo Jadi:
echo   %OUT%\GDF Native Launcher.exe
echo   %ZIP%   ^<-- file ini yang di-upload ke GitHub Releases
if /i not "%~1"=="nopause" pause
exit /b 0
:fail
echo Build gagal.
if /i not "%~1"=="nopause" pause
exit /b 1
