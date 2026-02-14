# mp3-player (vio-python)

Reusable Python components for audio playback, for use across TODO, V-See, and other vldesign projects.

## Installation (editable, for development)

From the **vldesign** repo root (parent of `vio-python`, `TODO`, `Project-photo-viewer`, etc.):

```bash
pip install -e ./vio-python
```

For PyQt6 MP3 player widget (V-See slideshow):

```bash
pip install -e "./vio-python[qt]"
```

Or from inside `vio-python`:

```bash
pip install -e .
# or with Qt widget:
pip install -e ".[qt]"
```

Then in any project:

```python
from mp3_player import SoundPlayer, format_seconds, get_audio_duration_seconds, load_sound_files
# or with Qt widget:
from mp3_player import Mp3PlayerWidget
```

## Components

### Audio backend (mp3_player.mp3_player)

- **`SoundPlayer(path, loop)`** – Play/pause/resume/stop, seek via `play(start_at=...)`, volume via `play(volume=0.0–1.0)`, `get_position()`.
- **`get_audio_duration_seconds(path)`** – Duration in seconds (macOS: uses `afinfo`).
- **`format_seconds(seconds)`** – Format as `M:SS`.
- **`load_sound_files(sound_dir)`** – `dict[str, Path]` of mp3, wav, m4a, aac, ogg, flac in a directory.

**Platform:** Uses `afplay` on macOS and `ffplay` (from ffmpeg) as a cross‑platform fallback. Install [ffmpeg](https://ffmpeg.org/) on Windows/Linux if afplay is unavailable. `get_audio_duration_seconds` still uses macOS `afinfo`.

### PyQt6 widget (mp3_player.qt_player_widget)

- **`Mp3PlayerWidget`** – Compact control bar with: first | previous | stop | pause | play | next | last, plus a volume slider (0–100%).
  - `set_playlist(paths)` or `set_playlist_from_folder(music_folder)` to load songs.
  - `start_playback()` / `stop_playback()` for programmatic control.
  - Requires `pip install mp3-player[qt]` (adds PyQt6).

## Usage in V-See (PyQt6)

Example: use the shared player in a PyQt widget (no UI code in mp3_player backend):

```python
from pathlib import Path
from mp3_player import SoundPlayer, format_seconds, get_audio_duration_seconds

# In your widget or service:
self._player = SoundPlayer(Path("/path/to/file.mp3"), loop=False)
self._player.play()
# ... later: self._player.pause(), .resume(), .stop(), .get_position()
# Seek: self._player.play(start_at=30.0)
# Volume (0.0–1.0): self._player.play(volume=0.5)
```

Or use the ready-made widget:

```python
from mp3_player import Mp3PlayerWidget
widget = Mp3PlayerWidget(parent)
widget.set_playlist_from_folder(Path("/path/to/music/folder"))
```

## Usage in TODO (CustomTkinter)

TODO can switch to the library by installing `mp3-player` and replacing:

```python
# Before (local service)
from ..services.audio import SoundPlayer, format_seconds, get_audio_duration_seconds

# After (shared library)
from mp3_player import SoundPlayer, format_seconds, get_audio_duration_seconds
```

UI components stay in TODO; only the backend lives in mp3_player.
