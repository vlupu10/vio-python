"""
PyQt6 MP3 player widget with navigation controls.

Provides a compact control bar with: first, previous, stop, pause, play, next, last.
Use with a list of audio paths; playback is delegated to mp3_player.SoundPlayer.

Requires: pip install mp3-player[qt]
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional, Sequence

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QSizePolicy,
    QWidget,
)

from mp3_player.mp3_player import SoundPlayer, load_sound_files


class Mp3PlayerWidget(QWidget):
    """
    Compact MP3 player UI with 7 navigation buttons.

    Buttons: first song | previous | stop | pause | play | next | last song.
    Manages a playlist (list of Path) and uses SoundPlayer for playback.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._paths: list[Path] = []
        self._current_index = 0
        self._player: Optional[SoundPlayer] = None
        self._loop = True  # loop playlist
        self._volume = 1.0  # 0.0–1.0
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        # Unicode symbols for media controls
        buttons = [
            ("⏮", "First song", self._on_first),
            ("⏪", "Previous song", self._on_previous),
            ("⏹", "Stop", self._on_stop),
            ("⏸", "Pause", self._on_pause),
            ("▶", "Play", self._on_play),
            ("⏩", "Next song", self._on_next),
            ("⏭", "Last song", self._on_last),
        ]

        for symbol, tooltip, slot in buttons:
            btn = QPushButton(symbol, self)
            btn.setToolTip(tooltip)
            btn.setFixedSize(36, 36)
            btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            btn.clicked.connect(slot)
            layout.addWidget(btn)

        layout.addSpacing(12)
        vol_label = QLabel("Vol", self)
        vol_label.setToolTip("Volume")
        layout.addWidget(vol_label)
        self._volume_slider = QSlider(Qt.Orientation.Horizontal, self)
        self._volume_slider.setRange(0, 100)
        self._volume_slider.setValue(100)
        self._volume_slider.setFixedWidth(80)
        self._volume_slider.setToolTip("Volume")
        self._volume_slider.valueChanged.connect(self._on_volume_value)
        self._volume_slider.sliderReleased.connect(self._on_volume_released)
        layout.addWidget(self._volume_slider)

        layout.addStretch(1)

    def _on_volume_value(self, value: int) -> None:
        """Update stored volume (0–100). Applied on sliderReleased when playing."""
        self._volume = value / 100.0

    def _on_volume_released(self) -> None:
        """Apply volume change when user releases slider; restart playback if active."""
        if self._player and self._player.process and self._player.process.poll() is None:
            pos = self._player.get_position()
            path = self._paths[self._current_index] if self._paths else None
            if path:
                self._player.volume = self._volume
                self._player.play(start_at=pos, volume=self._volume)

    def set_playlist(self, paths: Sequence[Path]) -> None:
        """Set the list of audio file paths. Clears current playback."""
        self._on_stop()
        self._paths = list(paths)
        self._current_index = 0

    def set_playlist_from_folder(
        self, music_folder: Path, start_from_name: str | None = None
    ) -> None:
        """
        Load playlist from a music folder (mp3, wav, etc.).

        If start_from_name is given (filename without extension), set the
        current index to that song. Call start_playback() to begin playing.
        """
        songs = load_sound_files(music_folder)
        names = sorted(songs.keys())
        paths = [songs[n] for n in names]
        self._on_stop()
        self._paths = paths
        if start_from_name and start_from_name in songs:
            self._current_index = names.index(start_from_name)
        else:
            self._current_index = 0

    def start_playback(self) -> None:
        """Start playing the current track. No-op if playlist is empty."""
        if self._paths:
            self._play_current()

    def is_playing(self) -> bool:
        """Return True if playback is active (not stopped, not paused at end)."""
        if self._player is None:
            return False
        if self._player.process is None:
            return False
        return self._player.process.poll() is None

    def stop_playback(self) -> None:
        """Stop playback and reset to the beginning."""
        self._on_stop()

    def _on_first(self) -> None:
        if not self._paths:
            return
        self._current_index = 0
        self._play_current()

    def _on_previous(self) -> None:
        if not self._paths:
            return
        self._current_index = (self._current_index - 1) % len(self._paths)
        self._play_current()

    def _on_stop(self) -> None:
        if self._player:
            self._player.stop()
            self._player = None

    def _on_pause(self) -> None:
        if self._player:
            self._player.pause()

    def _on_play(self) -> None:
        if self._player and self._player.paused:
            self._player.resume()
        elif self._player and self._player.process and self._player.process.poll() is None:
            return  # already playing, do nothing
        elif self._paths:
            self._play_current()

    def _on_next(self) -> None:
        if not self._paths:
            return
        self._current_index = (self._current_index + 1) % len(self._paths)
        self._play_current()

    def _on_last(self) -> None:
        if not self._paths:
            return
        self._current_index = len(self._paths) - 1
        self._play_current()

    def _play_current(self) -> None:
        if not self._paths:
            return
        self._on_stop()  # stop any current playback before starting
        path = self._paths[self._current_index]

        def on_finished() -> None:
            # Called from daemon thread; schedule on main thread
            QTimer.singleShot(0, self._on_track_finished)

        self._player = SoundPlayer(path, loop=False, on_finished=on_finished)
        self._player.volume = self._volume
        self._player.play(volume=self._volume)

    def _on_track_finished(self) -> None:
        """Advance to next track when current finishes. Loops to first when playlist ends."""
        if not self._paths or self._player is None:
            return
        self._current_index = (self._current_index + 1) % len(self._paths)
        self._play_current()
