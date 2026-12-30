@echo off
setlocal
cd /d "%~dp0"
if not exist "ffmpeg\ffmpeg.exe" (
  echo Put a Windows ffmpeg.exe in the ffmpeg folder first.
  pause
  exit /b 1
)
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py -m PyInstaller --noconfirm --clean --onefile --windowed --name RexoMedia --add-binary "ffmpeg\ffmpeg.exe;ffmpeg" main.py
if errorlevel 1 (
  echo Build failed.
  pause
  exit /b 1
)
echo Ready: dist\RexoMedia.exe
pause
