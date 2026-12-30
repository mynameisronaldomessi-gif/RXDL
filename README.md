# REXO MEDIA V2

A minimal Windows desktop application for downloading **direct media-file URLs**
and converting the downloaded file with FFmpeg.

## Important scope

- Accepts direct HTTP/HTTPS media file URLs (for example `.mp4`, `.webm`, `.mp3`, `.m4a`).
- Converts video to MP4 or WebM.
- Extracts audio to MP3 or M4A.
- Offers resolution caps and audio bitrate presets.
- Does not extract media from YouTube page URLs or other streaming webpages.
- Does not bypass DRM, paywalls, login requirements, or access controls.
- Only use it with content you own or have permission to download.

## 1. Requirements

- Windows 10 or 11
- Python 3.10 or newer
- FFmpeg for Windows

Download FFmpeg from: https://ffmpeg.org/download.html

Place `ffmpeg.exe` in this project's `ffmpeg` folder, or install FFmpeg and add it
to your Windows PATH. The FFmpeg executable is not included in this ZIP.

## 2. Run from source

Open Command Prompt in this folder:

```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## 3. Build the EXE

With `ffmpeg.exe` placed in `ffmpeg\ffmpeg.exe`, run:

```bat
build_exe.bat
```

The executable will be created at:

```text
dist\RexoMedia.exe
```

The EXE bundles FFmpeg. Keep the FFmpeg license and notices that apply to the
build you downloaded. FFmpeg licensing depends on how that build was compiled.

## 4. Troubleshooting

- **FFmpeg not found:** put `ffmpeg.exe` in the `ffmpeg` folder or add FFmpeg to PATH.
- **Not a direct media file:** the URL returned a webpage or unsupported content type.
- **Conversion failed:** check that the input is a supported media file and that
  your FFmpeg build contains the needed codecs.
- **No 1080p source:** selecting 1080p sets an output height cap; it cannot create
  missing source detail. A lower-resolution source will not be upscaled.

## Project layout

```text
RexoMedia_V2/
├── main.py
├── requirements.txt
├── build_exe.bat
├── README.md
├── .gitignore
├── assets/
└── ffmpeg/
    └── (place ffmpeg.exe here)
```
