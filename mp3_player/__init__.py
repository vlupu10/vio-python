"""
mp3_player – Reusable Python components for audio playback.

This package provides shared logic for use across multiple projects
(e.g. TODO, V-See): audio playback, utilities, and an optional PyQt6 widget.
"""

from mp3_player.mp3_player import (
    SoundPlayer,
    format_seconds,
    get_audio_duration_seconds,
    load_sound_files,
    AUDIO_EXTENSIONS,
)

__all__ = [
    "SoundPlayer",
    "format_seconds",
    "get_audio_duration_seconds",
    "load_sound_files",
    "AUDIO_EXTENSIONS",
]

try:
    from mp3_player.qt_player_widget import Mp3PlayerWidget
    __all__.append("Mp3PlayerWidget")
except ImportError:
    Mp3PlayerWidget = None  # type: ignore[misc, assignment]
