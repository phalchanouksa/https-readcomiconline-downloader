@echo off
setlocal

REM Build single-file Windows EXE for ReadComicOnline Downloader GUI
REM Prerequisites (run once inside your venv):
REM   pip install pyinstaller

REM Change to script directory
cd /d "%~dp0"

REM Activate virtual environment if present
if exist "venv\Scripts\activate.bat" (
    call "venv\Scripts\activate.bat"
)

REM Build executable
pyinstaller --noconfirm --onefile --windowed --name ReadComicOnlineDownloader comic_gui.py

echo.
echo Build finished.
echo You should now have: dist\ReadComicOnlineDownloader.exe
echo.
pause
