"""
REXO MEDIA V3
Desktop media downloader/converter for direct media URLs and supported YouTube URLs.
Only use with content you own or are authorized to download. No DRM or protected-stream bypass.
"""
from __future__ import annotations

import os
import re
import sys
import shutil
import threading
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.parse import urlparse, unquote

import requests
import customtkinter as ctk
from tkinter import filedialog, messagebox


APP_NAME = "REXO MEDIA"
APP_VERSION = "3.0.0"
VIDEO_FORMATS = ["MP4", "WEBM"]
AUDIO_FORMATS = ["MP3", "M4A"]
VIDEO_QUALITIES = ["Source", "1080p", "720p", "480p", "360p"]
AUDIO_QUALITIES = ["128 kbps", "192 kbps", "256 kbps", "320 kbps"]
CHUNK_SIZE = 1024 * 512
MAX_DOWNLOAD_BYTES = 8 * 1024 * 1024 * 1024  # 8 GiB safety limit

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


def app_resource(relative: str) -> str:
    """Resolve resources in development and PyInstaller one-file builds."""
    base = getattr(sys, "_MEIPASS", str(Path(__file__).resolve().parent))
    return str(Path(base) / relative)


def locate_ffmpeg() -> str | None:
    bundled = app_resource(str(Path("ffmpeg") / "ffmpeg.exe"))
    if Path(bundled).is_file():
        return bundled
    return shutil.which("ffmpeg")


def clean_filename(value: str) -> str:
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", value).strip(" .")
    return value[:100] or "media"


class RexoMedia(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME}  |  V{APP_VERSION}")
        self.geometry("880x760")
        self.minsize(760, 650)
        self.configure(fg_color="#F5F6F8")

        self.output_folder = str(Path.home() / "Downloads")
        self.busy = False
        self.cancel_event = threading.Event()
        self.process: subprocess.Popen | None = None
        self.current_temp: str | None = None

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=34, pady=(26, 4))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header, text="REXO MEDIA", text_color="#111827",
            font=("Segoe UI", 28, "bold")
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            header, text="MEDIA DOWNLOADER  ·  V3",
            text_color="#64748B", font=("Segoe UI", 10, "bold")
        ).grid(row=0, column=1, sticky="e")

        ctk.CTkLabel(
            self,
            text="A clean workspace for media you’re allowed to download.",
            text_color="#64748B", font=("Segoe UI", 14)
        ).grid(row=1, column=0, sticky="w", padx=36, pady=(0, 20))

        # Main card
        card = ctk.CTkFrame(
            self, fg_color="#FFFFFF", corner_radius=18,
            border_width=1, border_color="#E5E7EB"
        )
        card.grid(row=2, column=0, sticky="nsew", padx=30, pady=4)
        card.grid_columnconfigure(0, weight=1)

        self._section_label(card, "SOURCE URL", 0)
        url_row = ctk.CTkFrame(card, fg_color="transparent")
        url_row.grid(row=1, column=0, sticky="ew", padx=24)
        url_row.grid_columnconfigure(0, weight=1)
        self.url_entry = ctk.CTkEntry(
            url_row, height=46, corner_radius=10,
            border_color="#D1D5DB", fg_color="#FFFFFF",
            text_color="#111827",
            placeholder_text="Paste a YouTube URL or direct media-file URL"
        )
        self.url_entry.grid(row=0, column=0, sticky="ew")
        self.url_entry.bind("<Control-v>", lambda _e: None)

        # Format and quality
        options = ctk.CTkFrame(card, fg_color="transparent")
        options.grid(row=2, column=0, sticky="ew", padx=24, pady=(20, 0))
        options.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(
            options, text="OUTPUT FORMAT", text_color="#475569",
            font=("Segoe UI", 10, "bold")
        ).grid(row=0, column=0, sticky="w", pady=(0, 7))
        ctk.CTkLabel(
            options, text="QUALITY / BITRATE", text_color="#475569",
            font=("Segoe UI", 10, "bold")
        ).grid(row=0, column=1, sticky="w", padx=(12, 0), pady=(0, 7))

        self.format_var = ctk.StringVar(value="MP4")
        self.format_menu = ctk.CTkOptionMenu(
            options, values=VIDEO_FORMATS + AUDIO_FORMATS,
            variable=self.format_var, command=self._on_format_change,
            height=42, corner_radius=9, fg_color="#EEF2F7",
            button_color="#E2E8F0", button_hover_color="#CBD5E1",
            text_color="#111827", dropdown_fg_color="#FFFFFF",
            dropdown_text_color="#111827"
        )
        self.format_menu.grid(row=1, column=0, sticky="ew")

        self.quality_var = ctk.StringVar(value="720p")
        self.quality_menu = ctk.CTkOptionMenu(
            options, values=VIDEO_QUALITIES, variable=self.quality_var,
            height=42, corner_radius=9, fg_color="#EEF2F7",
            button_color="#E2E8F0", button_hover_color="#CBD5E1",
            text_color="#111827", dropdown_fg_color="#FFFFFF",
            dropdown_text_color="#111827"
        )
        self.quality_menu.grid(row=1, column=1, sticky="ew", padx=(12, 0))

        # Save location
        self._section_label(card, "SAVE TO", 3, top=20)
        save_row = ctk.CTkFrame(card, fg_color="transparent")
        save_row.grid(row=4, column=0, sticky="ew", padx=24)
        save_row.grid_columnconfigure(0, weight=1)
        self.folder_label = ctk.CTkLabel(
            save_row, text=self.output_folder, anchor="w",
            text_color="#64748B", font=("Segoe UI", 11)
        )
        self.folder_label.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        ctk.CTkButton(
            save_row, text="Choose folder", width=126, height=38,
            corner_radius=9, fg_color="#F1F5F9",
            hover_color="#E2E8F0", text_color="#1F2937",
            command=self._choose_folder
        ).grid(row=0, column=1)

        # Actions
        actions = ctk.CTkFrame(card, fg_color="transparent")
        actions.grid(row=5, column=0, sticky="ew", padx=24, pady=(25, 12))
        actions.grid_columnconfigure(0, weight=1)
        self.start_button = ctk.CTkButton(
            actions, text="Start processing", height=48,
            corner_radius=10, font=("Segoe UI", 13, "bold"),
            fg_color="#2563EB", hover_color="#1D4ED8",
            command=self._start
        )
        self.start_button.grid(row=0, column=0, sticky="ew")
        self.cancel_button = ctk.CTkButton(
            actions, text="Cancel", width=100, height=48,
            corner_radius=10, fg_color="#F1F5F9",
            hover_color="#E2E8F0", text_color="#334155",
            state="disabled", command=self._cancel
        )
        self.cancel_button.grid(row=0, column=1, padx=(10, 0))

        # Progress and status
        self.progress = ctk.CTkProgressBar(
            card, height=8, corner_radius=8,
            progress_color="#2563EB", fg_color="#E2E8F0"
        )
        self.progress.grid(row=6, column=0, sticky="ew", padx=24, pady=(12, 8))
        self.progress.set(0)
        self.status = ctk.CTkLabel(
            card, text="Ready", text_color="#64748B",
            font=("Segoe UI", 11), anchor="w"
        )
        self.status.grid(row=7, column=0, sticky="ew", padx=24, pady=(0, 22))

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="ew", padx=34, pady=(12, 20))
        footer.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            footer,
            text="YouTube + direct media URLs · Authorized content only",
            text_color="#94A3B8", font=("Segoe UI", 10)
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            footer, text="REXO MEDIA  /  3.0.0",
            text_color="#94A3B8", font=("Segoe UI", 10)
        ).grid(row=0, column=1, sticky="e")

    @staticmethod
    def _section_label(parent, text, row, top=20):
        ctk.CTkLabel(
            parent, text=text, text_color="#475569",
            font=("Segoe UI", 10, "bold")
        ).grid(row=row, column=0, sticky="w", padx=24, pady=(top, 7))

    def _on_format_change(self, selected):
        if selected in AUDIO_FORMATS:
            self.quality_menu.configure(values=AUDIO_QUALITIES)
            self.quality_var.set("192 kbps")
        else:
            self.quality_menu.configure(values=VIDEO_QUALITIES)
            self.quality_var.set("720p")

    def _choose_folder(self):
        folder = filedialog.askdirectory(initialdir=self.output_folder)
        if folder:
            self.output_folder = folder
            self.folder_label.configure(text=folder)

    def _set_status(self, text):
        self.after(0, lambda: self.status.configure(text=text))

    def _set_progress(self, value):
        self.after(0, lambda: self.progress.set(max(0, min(1, value))))

    def _set_busy(self, busy):
        self.busy = busy
        self.start_button.configure(state="disabled" if busy else "normal")
        self.cancel_button.configure(state="normal" if busy else "disabled")

    def _start(self):
        if self.busy:
            return
        url = self.url_entry.get().strip()
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            messagebox.showerror("Invalid URL", "Enter a valid HTTP or HTTPS URL.")
            return
        ffmpeg = locate_ffmpeg()
        if not ffmpeg:
            messagebox.showerror(
                "FFmpeg not found",
                "The bundled FFmpeg file is missing. Rebuild the app using the V3 GitHub workflow."
            )
            return
        fmt = self.format_var.get().lower()
        quality = self.quality_var.get()
        host = (parsed.hostname or "").lower().removeprefix("www.")
        is_youtube = host in {"youtube.com", "m.youtube.com", "youtu.be", "music.youtube.com"} or host.endswith(".youtube.com")
        if not is_youtube and not parsed.path:
            messagebox.showerror("Invalid URL", "Enter a direct media URL or a supported YouTube URL.")
            return
        Path(self.output_folder).mkdir(parents=True, exist_ok=True)
        self.cancel_event.clear()
        self._set_busy(True)
        self.progress.set(0)
        threading.Thread(
            target=self._worker, args=(url, ffmpeg, fmt, quality, is_youtube), daemon=True
        ).start()

    def _cancel(self):
        self.cancel_event.set()
        self._set_status("Cancelling…")
        if self.process and self.process.poll() is None:
            try:
                self.process.terminate()
            except OSError:
                pass

    def _worker(self, url, ffmpeg, fmt, quality, is_youtube):
        temp_path = None
        output_path = None
        temp_dir = None
        try:
            if is_youtube:
                self._set_status("Preparing YouTube download…")
                from yt_dlp import YoutubeDL

                temp_dir = tempfile.mkdtemp(prefix="rexomedia_yt_")
                def progress_hook(data):
                    if self.cancel_event.is_set():
                        raise InterruptedError("Operation cancelled.")
                    state = data.get("status")
                    if state == "downloading":
                        total = data.get("total_bytes") or data.get("total_bytes_estimate")
                        done = data.get("downloaded_bytes", 0)
                        if total:
                            self._set_progress(0.65 * done / total)
                        self._set_status("Downloading YouTube media…")
                    elif state == "finished":
                        self._set_progress(0.65)
                        self._set_status("Download complete · Preparing export…")

                if fmt in AUDIO_FORMATS:
                    format_selector = "bestaudio/best"
                else:
                    if quality == "Source":
                        format_selector = "bestvideo*+bestaudio/best"
                    else:
                        height = int(quality.replace("p", ""))
                        format_selector = f"bestvideo*[height<={height}]+bestaudio/best[height<={height}]/best"

                options = {
                    "format": format_selector,
                    "outtmpl": str(Path(temp_dir) / "source.%(ext)s"),
                    "noplaylist": True,
                    "quiet": True,
                    "no_warnings": True,
                    "ffmpeg_location": ffmpeg,
                    "progress_hooks": [progress_hook],
                    "merge_output_format": "mkv",
                    "max_filesize": MAX_DOWNLOAD_BYTES,
                }
                if self.cancel_event.is_set():
                    raise InterruptedError("Operation cancelled.")
                with YoutubeDL(options) as ydl:
                    ydl.download([url])
                candidates = [p for p in Path(temp_dir).glob("source.*") if p.is_file() and not p.name.endswith(".part")]
                if not candidates:
                    raise RuntimeError("YouTube download finished but no media file was found.")
                temp_path = str(max(candidates, key=lambda p: p.stat().st_size))
                self.current_temp = temp_path
            else:
                self._set_status("Downloading direct media file…")
                suffix = Path(unquote(urlparse(url).path)).suffix
                if not re.fullmatch(r"\.[A-Za-z0-9]{1,8}", suffix or ""):
                    suffix = ".media"
                fd, temp_path = tempfile.mkstemp(prefix="rexomedia_", suffix=suffix)
                os.close(fd)
                self.current_temp = temp_path
                with requests.get(
                    url, stream=True, timeout=(20, 90),
                    headers={"User-Agent": "RexoMedia/3.0"}
                ) as response:
                    response.raise_for_status()
                    content_type = response.headers.get("Content-Type", "").lower()
                    allowed = (
                        content_type.startswith("video/")
                        or content_type.startswith("audio/")
                        or "application/octet-stream" in content_type
                    )
                    if not allowed:
                        raise ValueError(
                            "This looks like a webpage, not a direct media file. "
                            "For YouTube, paste a normal YouTube video URL."
                        )
                    total = int(response.headers.get("Content-Length", "0") or 0)
                    if total > MAX_DOWNLOAD_BYTES:
                        raise ValueError("File exceeds the 8 GiB download limit.")
                    downloaded = 0
                    with open(temp_path, "wb") as out:
                        for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                            if self.cancel_event.is_set():
                                raise InterruptedError("Operation cancelled.")
                            if not chunk:
                                continue
                            downloaded += len(chunk)
                            if downloaded > MAX_DOWNLOAD_BYTES:
                                raise ValueError("Download exceeded the 8 GiB limit.")
                            out.write(chunk)
                            if total:
                                self._set_progress(0.65 * downloaded / total)

            if self.cancel_event.is_set():
                raise InterruptedError("Operation cancelled.")

            stamp = time.strftime("%Y%m%d_%H%M%S")
            output_path = str(Path(self.output_folder) / f"RexoMedia_{stamp}.{fmt}")
            self._set_status("Converting media with FFmpeg…")
            self._set_progress(0.70)

            if fmt in AUDIO_FORMATS:
                bitrate = quality.replace(" kbps", "k")
                command = [
                    ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                    "-i", temp_path, "-vn", "-b:a", bitrate
                ]
                if fmt == "mp3":
                    command += ["-codec:a", "libmp3lame"]
                else:
                    command += ["-codec:a", "aac"]
            else:
                command = [
                    ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                    "-i", temp_path, "-map", "0:v:0?", "-map", "0:a:0?"
                ]
                if quality != "Source":
                    height = int(quality.replace("p", ""))
                    command += ["-vf", f"scale=-2:min({height}\,ih)"]
                if fmt == "mp4":
                    command += [
                        "-c:v", "libx264", "-preset", "medium", "-crf", "23",
                        "-c:a", "aac", "-movflags", "+faststart"
                    ]
                else:
                    command += [
                        "-c:v", "libvpx-vp9", "-crf", "32", "-b:v", "0",
                        "-c:a", "libopus"
                    ]

            command.append(output_path)
            self.process = subprocess.Popen(
                command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                text=True, encoding="utf-8", errors="replace"
            )
            _, stderr = self.process.communicate(timeout=3600)
            if self.cancel_event.is_set():
                raise InterruptedError("Operation cancelled.")
            if self.process.returncode != 0:
                raise RuntimeError((stderr or "FFmpeg conversion failed.")[-1800:])
            if not Path(output_path).is_file() or Path(output_path).stat().st_size == 0:
                raise RuntimeError("FFmpeg did not create a valid output file.")

            self._set_progress(1)
            self.after(0, lambda p=output_path: self._complete_success(p))

        except InterruptedError:
            if output_path and Path(output_path).exists():
                Path(output_path).unlink(missing_ok=True)
            self.after(0, lambda: self._complete_cancelled())
        except Exception as exc:
            if output_path and Path(output_path).exists():
                Path(output_path).unlink(missing_ok=True)
            msg = str(exc)
            if "Sign in to confirm" in msg or "age-restricted" in msg.lower():
                msg = "This video requires sign-in or age verification and cannot be processed by this app."
            self.after(0, lambda m=msg: self._complete_error(m))
        finally:
            if temp_path and Path(temp_path).exists():
                Path(temp_path).unlink(missing_ok=True)
            if temp_dir:
                shutil.rmtree(temp_dir, ignore_errors=True)
            self.current_temp = None
            self.process = None

    def _complete_success(self, path):
        self._set_busy(False)
        self.status.configure(text=f"Complete · Saved to {path}")
        messagebox.showinfo("Export complete", f"Your file is ready:\n\n{path}")

    def _complete_cancelled(self):
        self._set_busy(False)
        self.progress.set(0)
        self.status.configure(text="Cancelled.")

    def _complete_error(self, message):
        self._set_busy(False)
        self.status.configure(text="Something went wrong.")
        messagebox.showerror("Processing failed", message)

    def _on_close(self):
        if self.busy:
            if not messagebox.askyesno(
                "Exit REXO MEDIA", "A task is running. Cancel it and exit?"
            ):
                return
            self.cancel_event.set()
            if self.process and self.process.poll() is None:
                try:
                    self.process.terminate()
                except OSError:
                    pass
        self.destroy()


if __name__ == "__main__":
    app = RexoMedia()
    app.mainloop()
