@echo off
python -m pip install --upgrade pip
pip install -r requirements.txt
pyinstaller --noconfirm --clean --onefile --windowed --name RexoMedia --collect-all yt_dlp --add-binary "ffmpeg\ffmpeg.exe;ffmpeg" main.py
echo Build complete: dist\RexoMedia.exe
pause
