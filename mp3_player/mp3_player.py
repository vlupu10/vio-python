"""
MP3 / audio playback component (no UI).

Provides SoundPlayer (wrapper around system playback), duration reading,
and helpers for use by any UI (CustomTkinter, PyQt, etc.).

Originally implemented in TODO; extracted for reuse in V-See and other projects.

Platform note: current implementation uses macOS afplay/afinfo. See README
for cross-platform options.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Callable, Optional

# Supported audio extensions for load_sound_files
AUDIO_EXTENSIONS = (".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac")

# Cached play command: (executable, is_afplay) for _spawn
_play_cmd: tuple[str | None, bool] | None = None


def _get_play_command() -> tuple[str | None, bool]:
    """Return (executable_path, is_afplay). Prefer afplay on macOS, ffplay as fallback."""
    global _play_cmd
    if _play_cmd is not None:
        return _play_cmd
    is_afplay = False
    if sys.platform == "darwin" and shutil.which("afplay"):
        _play_cmd = ("afplay", True)
        return _play_cmd
    if shutil.which("ffplay"):
        _play_cmd = ("ffplay", False)
        return _play_cmd
    # Last resort: try afplay anyway (macOS)
    if shutil.which("afplay"):
        _play_cmd = ("afplay", True)
        return _play_cmd
    _play_cmd = (None, False)
    return _play_cmd


def load_sound_files(sound_dir: Path) -> dict[str, Path]:
    """Return a mapping of display name (filename without extension) -> audio file path."""
    try:
        if not sound_dir.exists() or not sound_dir.is_dir():
            return {}
    except OSError:
        return {}
    sound_files: dict[str, Path] = {}
    ext_lower = tuple(e.lower() for e in AUDIO_EXTENSIONS)
    try:
        for path in sorted(sound_dir.iterdir(), key=lambda p: p.name.lower()):
            if path.is_file() and path.suffix.lower() in ext_lower:
                sound_files[path.stem] = path
    except (PermissionError, OSError):
        pass
    return sound_files


def get_audio_duration_seconds(path: Path) -> Optional[float]:
    """Read the audio duration using macOS afinfo."""
    try:
        result = subprocess.run(
            ["afinfo", str(path)],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        return None

    if result.returncode != 0:
        return None

    match = re.search(r"estimated duration:\s+([\d.]+)\s+s", result.stdout)
    if match:
        return float(match.group(1))

    match = re.search(r"duration:\s+([\d.]+)\s+s", result.stdout)
    if match:
        return float(match.group(1))

    return None


def format_seconds(seconds: float) -> str:
    """Format seconds as M:SS."""
    seconds_int = max(0, int(seconds))
    minutes = seconds_int // 60
    remaining = seconds_int % 60
    return f"{minutes}:{remaining:02d}"


@dataclass
class SoundPlayer:
    """Simple audio player wrapper. Uses afplay (macOS) or ffplay (cross-platform)."""

    path: Path
    loop: bool
    on_finished: Optional[Callable[[], None]] = None  # Called when track ends (not when stopped)
    process: Optional[subprocess.Popen[str]] = None
    position: float = 0.0
    start_time: Optional[float] = None
    paused: bool = False
    volume: float = 1.0
    _stop_event: threading.Event = field(default_factory=threading.Event)

    def play(self, start_at: Optional[float] = None, volume: Optional[float] = None) -> None:
        """Start or restart playback from a given offset. Volume 0.0–1.0 (1.0 = full)."""
        if start_at is not None:
            self.position = max(0.0, start_at)
        if volume is not None:
            self.volume = max(0.0, min(1.0, volume))
        self.stop()
        self._stop_event.clear()
        self._spawn(self.position)

    def _spawn(self, start_at: float) -> None:
        exe, is_afplay = _get_play_command()
        if exe is None:
            raise FileNotFoundError(
                "No audio player found. Install ffmpeg (ffplay) or use macOS (afplay)."
            )
        vol = max(0.0, min(1.0, self.volume))
        if is_afplay:
            args = [exe]
            if vol < 1.0:
                args.extend(["-v", f"{vol}"])
            if start_at > 0:
                args.extend(["-s", f"{start_at}"])
            args.append(str(self.path))
        else:
            args = [exe, "-nodisp", "-autoexit", "-loglevel", "quiet"]
            args.extend(["-volume", f"{int(vol * 100)}"])
            if start_at > 0:
                args.extend(["-ss", f"{start_at}"])
            args.append(str(self.path))
        kwargs: dict = {}
        if sys.platform != "win32":
            kwargs["start_new_session"] = True
        self.process = subprocess.Popen(args, **kwargs)
        self.start_time = time.monotonic()
        self.paused = False
        threading.Thread(target=self._monitor, daemon=True).start()

    def _monitor(self) -> None:
        if not self.process:
            return
        self.process.wait()
        if self._stop_event.is_set():
            return
        if self.loop and not self.paused:
            self.position = 0.0
            self._spawn(0.0)
        elif self.on_finished is not None:
            self.on_finished()

    def pause(self) -> None:
        """Pause playback and keep the current position. Unix only (SIGSTOP)."""
        if not self.process or self.process.poll() is not None or self.paused:
            return
        if sys.platform == "win32":
            return  # SIGSTOP not supported on Windows
        if self.start_time is not None:
            self.position += time.monotonic() - self.start_time
        os.kill(self.process.pid, signal.SIGSTOP)
        self.paused = True

    def resume(self) -> None:
        """Resume playback from the paused position. Unix only (SIGCONT)."""
        if not self.process or self.process.poll() is not None or not self.paused:
            return
        if sys.platform == "win32":
            return  # SIGCONT not supported on Windows
        self.start_time = time.monotonic()
        os.kill(self.process.pid, signal.SIGCONT)
        self.paused = False

    def stop(self) -> None:
        """Stop playback and reset to the beginning."""
        self._stop_event.set()
        if self.process and self.process.poll() is None:
            pid = self.process.pid
            try:
                if sys.platform != "win32":
                    try:
                        os.killpg(os.getpgid(pid), signal.SIGKILL)
                    except (ProcessLookupError, OSError, ValueError):
                        os.kill(pid, signal.SIGKILL)
                else:
                    self.process.kill()
            except (ProcessLookupError, OSError):
                self.process.terminate()
            finally:
                try:
                    self.process.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    self.process.kill()
        self.process = None
        self.start_time = None
        self.position = 0.0
        self.paused = False

    def get_position(self) -> float:
        """Return the current playback position in seconds."""
        if self.paused or not self.process or self.start_time is None:
            return self.position
        return self.position + (time.monotonic() - self.start_time)
