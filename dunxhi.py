
#!/usr/bin/env python3
# ============================================================
# DUNXHI MUSIC DOWNLOADER
# VERSION 3.0 | PREMIUM PYTHON EDITION
# Developer: @dun.xhi
# ============================================================

import os
import re
import sys
import json
import time
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlparse
from datetime import datetime

import yt_dlp
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import (
    Progress, SpinnerColumn, TextColumn,
    BarColumn, DownloadColumn,
    TransferSpeedColumn, TimeRemainingColumn
)
from rich.prompt import Prompt, Confirm
from rich.align import Align
from rich import box

# ================= CONFIG =================

APP = "DUNXHI MUSIC DOWNLOADER"
VERSION = "3.0"

BASE = Path.home() / "dunxhi-music-v3"
DOWNLOAD = Path.home() / "storage/shared/Music/DUNXHI"
HISTORY = BASE / "history.json"

BASE.mkdir(parents=True, exist_ok=True)
DOWNLOAD.mkdir(parents=True, exist_ok=True)

console = Console()

FORMATS = {
    "1": "mp3",
    "2": "wav",
    "3": "original"
}

QUALITY = {
    "1": "320",
    "2": "256",
    "3": "192"
}

# ================= DATA =================

def load_history():
    try:
        with open(HISTORY, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []

history = load_history()


def save_history():
    with open(HISTORY, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=4, ensure_ascii=False)


# ================= UI =================

def banner():
    console.clear()

    console.print(
        Panel(
            Align.center(
                "[bold bright_cyan]D U N X H I[/bold bright_cyan]\n"
                "[bold white]MUSIC DOWNLOADER[/bold white]\n"
                "[dim]PREMIUM AUDIO EXPERIENCE[/dim]\n\n"
                f"[cyan]VERSION {VERSION}[/cyan]  "
                "[white]|[/white]  [green]PYTHON ‹𝟹[/green]"
            ),
            border_style="bright_cyan",
            padding=(1, 3)
        )
    )


def section(title):
    console.print(
        Panel(
            title,
            border_style="bright_cyan",
            padding=(0, 2)
        )
    )


def pause():
    Prompt.ask(
        "\n[cyan]ENTER untuk kembali[/cyan]",
        default=""
    )


def main_menu():
    banner()

    console.print(
        f"[green]●[/green] ENGINE: [white]YT-DLP[/white]  "
        f"[green]●[/green] HISTORY: [white]{len(history)}[/white]"
    )

    console.print(
        f"[green]●[/green] OUTPUT: [white]{DOWNLOAD}[/white]\n"
    )

    console.print(
        Panel(
            "[1] Download Music\n"
            "[2] Music Library\n"
            "[3] Download History\n"
            "[4] Download Settings\n"
            "[5] Open Music Folder\n"
            "[0] Exit",
            title="[bold cyan]MAIN MENU[/bold cyan]",
            border_style="bright_cyan"
        )
    )

    return Prompt.ask(
         "[bold bright_green]root@dunxhi[/bold bright_green]"
         "[bold white]:~$[/bold white]",
        choices=["0", "1", "2", "3", "4", "5"],
        default="1"
    )


# ================= URL VALIDATION =================

def valid_url(url):
    try:
        parsed = urlparse(url)

        if parsed.scheme not in ("http", "https"):
            return False

        host = (parsed.hostname or "").lower()

        return (
            host == "youtu.be"
            or host.endswith("youtube.com")
            or host == "soundcloud.com"
            or host.endswith(".soundcloud.com")
        )

    except Exception:
        return False


# ================= DOWNLOAD =================

class QuietLogger:
    def debug(self, msg):
        pass

    def warning(self, msg):
        pass

    def error(self, msg):
        console.print(f"[red]YT-DLP ERROR:[/red] {msg}")

def download_music():
    banner()
    section("MUSIC URL DOWNLOADER")

    console.print(
        "[cyan]Supported:[/cyan] YouTube / SoundCloud\n"
        "[dim]Single-track download only.[/dim]\n"
    )

    url = Prompt.ask("[bold cyan]Paste Music URL[/bold cyan]").strip()

    if not valid_url(url):
        console.print("[red]URL tidak valid atau situs tidak didukung.[/red]")
        pause()
        return

    if not Confirm.ask("Mulai download audio?", default=True):
        return

    # FORMAT

    console.print("\n[bold cyan]SELECT AUDIO FORMAT[/bold cyan]")
    console.print("[1] MP3")
    console.print("[2] WAV")
    console.print("[3] ORIGINAL")

    fmt_choice = Prompt.ask(
        "Pilih format",
        choices=["1", "2", "3"],
        default="1"
    )

    audio_format = FORMATS[fmt_choice]

    # QUALITY

    quality = "Original"

    if audio_format == "mp3":
        console.print("\n[bold cyan]MP3 QUALITY[/bold cyan]")
        console.print("[1] 320 kbps")
        console.print("[2] 256 kbps")
        console.print("[3] 192 kbps")

        q = Prompt.ask(
            "Pilih kualitas",
            choices=["1", "2", "3"],
            default="1"
        )

        quality = QUALITY[q]

    # SETTINGS

    console.print()

    settings = Table(
        title="DOWNLOAD SETTINGS",
        box=box.ROUNDED,
        border_style="bright_cyan"
    )

    settings.add_column("SETTING", style="cyan")
    settings.add_column("VALUE", style="white")

    settings.add_row("Format", audio_format.upper())
    settings.add_row("Quality", quality + (" kbps" if quality != "Original" else ""))
    settings.add_row("Cover Art", "Enabled")
    settings.add_row("Metadata", "Enabled")
    settings.add_row("Playlist", "Disabled")
    settings.add_row("Output", str(DOWNLOAD))

    console.print(settings)

    if not Confirm.ask("\nLanjutkan download?", default=True):
        return

    # POSTPROCESSORS

    postprocessors = []

    if audio_format == "mp3":
        postprocessors.append({
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": quality
        })

    elif audio_format == "wav":
        postprocessors.append({
            "key": "FFmpegExtractAudio",
            "preferredcodec": "wav",
            "preferredquality": "0"
        })

    postprocessors.append({
        "key": "FFmpegMetadata",
        "add_metadata": True
    })

    # MP3 / ORIGINAL: EMBED COVER
    # WAV: KEEP COVER AS A SEPARATE IMAGE

    if audio_format != "wav":
        postprocessors.append({
            "key": "EmbedThumbnail",
            "already_have_thumbnail": False
        })

    # PROGRESS

    progress = Progress(
        SpinnerColumn(style="bright_cyan"),
        TextColumn("[bold cyan]{task.description}"),
        BarColumn(bar_width=25),
        DownloadColumn(),
        TransferSpeedColumn(),
        TimeRemainingColumn(),
        console=console
    )

    task_id = None

    def progress_hook(data):
        nonlocal task_id

        status = data.get("status")

        if status == "downloading":
            downloaded = data.get("downloaded_bytes", 0)
            total = (
                data.get("total_bytes")
                or data.get("total_bytes_estimate")
            )

            if task_id is None:
                task_id = progress.add_task(
                    "Downloading",
                    total=total
                )

            progress.update(
                task_id,
                completed=downloaded,
                total=total,
                description="Downloading Audio"
            )

        elif status == "finished":
            if task_id is not None:
                progress.update(
                    task_id,
                    description="Processing Audio & Cover"
                )

    def postprocessor_hook(data):
        if task_id is not None:
            progress.update(
                task_id,
                description="Processing Metadata"
            )

    # YT-DLP CONFIG

    options = {
        "format": "bestaudio/best",
        "outtmpl": str(
            DOWNLOAD / "%(title).180B [%(id)s].%(ext)s"
        ),
        "noplaylist": True,
        "ignoreerrors": False,
        "quiet": True,
        "no_warnings": True,
        "windowsfilenames": False,
        "overwrites": False,
        "writethumbnail": True,
        "postprocessors": postprocessors,
        "progress_hooks": [progress_hook],
        "postprocessor_hooks": [postprocessor_hook],
        "retries": 3,
        "fragment_retries": 3,
        "socket_timeout": 30,
        "continuedl": True,
        "logger": QuietLogger()
    }

    # DOWNLOAD START

    console.print("\n[bold green]● DOWNLOAD STARTED[/bold green]\n")

    progress.start()

    started = time.time()

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)

        if not info:
            raise RuntimeError("Informasi audio tidak ditemukan.")

        title = info.get("title") or "Unknown Title"
        artist = (
            info.get("artist")
            or info.get("creator")
            or info.get("uploader")
            or "Unknown Artist"
        )

        elapsed = time.time() - started

        history.append({
            "title": title,
            "artist": artist,
            "format": audio_format.upper(),
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "source": info.get("extractor_key", "Unknown")
        })

        save_history()

        progress.stop()

        console.print(
            Panel(
                "[bold green]DOWNLOAD SUCCESSFUL[/bold green]\n\n"
                f"[cyan]Title:[/cyan] {title}\n"
                f"[cyan]Artist:[/cyan] {artist}\n"
                f"[cyan]Format:[/cyan] {audio_format.upper()}\n"
                f"[cyan]Time:[/cyan] {elapsed:.1f} seconds\n\n"
                f"[green]Saved to:[/green]\n{DOWNLOAD}",
                title="DUNXHI DOWNLOAD COMPLETE",
                border_style="green"
            )
        )

    except Exception as e:
        progress.stop()

        console.print(
            Panel(
                "[bold red]DOWNLOAD FAILED[/bold red]\n\n"
                f"[white]{str(e)[:1000]}[/white]\n\n"
                "[yellow]Periksa URL, koneksi, dan versi yt-dlp.[/yellow]",
                border_style="red"
            )
        )

    pause()


# ================= MUSIC LIBRARY =================

def music_library():
    banner()
    section("MUSIC LIBRARY")

    files = sorted(
        [
            p for p in DOWNLOAD.iterdir()
            if p.is_file()
            and p.suffix.lower() in (
                ".mp3", ".wav", ".m4a",
                ".flac", ".opus", ".ogg",
                ".webm"
            )
        ],
        key=lambda p: p.name.lower()
    )

    if not files:
        console.print("[yellow]Music Library masih kosong.[/yellow]")
        pause()
        return

    table = Table(
        box=box.ROUNDED,
        border_style="bright_cyan"
    )

    table.add_column("#", justify="center")
    table.add_column("FILE")
    table.add_column("SIZE", justify="right")

    for i, file in enumerate(files, 1):
        size = file.stat().st_size / (1024 * 1024)

        table.add_row(
            str(i),
            file.name,
            f"{size:.2f} MB"
        )

    console.print(table)
    console.print(f"\n[cyan]TOTAL FILES:[/cyan] {len(files)}")
    pause()


# ================= HISTORY =================

def show_history():
    banner()
    section("DOWNLOAD HISTORY")

    if not history:
        console.print("[yellow]Belum ada riwayat download.[/yellow]")
        pause()
        return

    table = Table(
        box=box.ROUNDED,
        border_style="bright_cyan"
    )

    table.add_column("#")
    table.add_column("TITLE")
    table.add_column("ARTIST")
    table.add_column("FORMAT")
    table.add_column("DATE")

    for i, item in enumerate(reversed(history), 1):
        table.add_row(
            str(i),
            item.get("title", "-"),
            item.get("artist", "-"),
            item.get("format", "-"),
            item.get("date", "-")
        )

    console.print(table)
    pause()


# ================= SETTINGS =================

def settings():
    banner()
    section("SYSTEM SETTINGS")

    console.print(f"[cyan]Application:[/cyan] {APP}")
    console.print(f"[cyan]Version:[/cyan] {VERSION}")
    console.print(f"[cyan]Engine:[/cyan] yt-dlp")
    console.print(f"[cyan]FFmpeg:[/cyan] {'Installed' if shutil.which('ffmpeg') else 'Missing'}")
    console.print(f"[cyan]Deno:[/cyan] {'Installed' if shutil.which('deno') else 'Missing'}")
    console.print(f"[cyan]Download Folder:[/cyan] {DOWNLOAD}")

    if Confirm.ask("\nUpdate yt-dlp sekarang?"):
        console.print("[yellow]Updating yt-dlp...[/yellow]")

        subprocess.run([
            sys.executable,
            "-m", "pip",
            "install", "-U", "yt-dlp"
        ])

        console.print("[green]Update process selesai.[/green]")

    pause()


# ================= OPEN FOLDER =================

def open_folder():
    DOWNLOAD.mkdir(parents=True, exist_ok=True)

    opener = shutil.which("termux-open") or shutil.which("termux-open-url")

    if opener:
        subprocess.Popen(
            [opener, str(DOWNLOAD)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        console.print("[green]Membuka Music Folder...[/green]")
    else:
        console.print(f"[cyan]Folder: {DOWNLOAD}[/cyan]")

    pause()


# ================= MAIN =================

def main():
    while True:
        choice = main_menu()

        if choice == "1":
            download_music()

        elif choice == "2":
            music_library()

        elif choice == "3":
            show_history()

        elif choice == "4":
            settings()

        elif choice == "5":
            open_folder()

        elif choice == "0":
            save_history()
            console.print(
                "\n[bold cyan]DUNXHI MUSIC DOWNLOADER SHUTDOWN[/bold cyan]"
            )
            break


if __name__ == "__main__":
    try:
        main()

    except KeyboardInterrupt:
        save_history()
        console.print(
            "\n[yellow]Application stopped safely.[/yellow]"
        )

