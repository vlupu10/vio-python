# Implementation Analysis: Multi-Root Workspace + vio-python MP3 Component

## What Was Done

1. **vio-python library** – New package under `vio-python/` with:
   - `vio` package and `vio.audio` module (MP3 player logic from TODO, no UI).
   - Same API as TODO’s `audio.py`: `SoundPlayer`, `format_seconds`, `get_audio_duration_seconds`, `load_sound_files`.
   - `pyproject.toml` for editable install (`pip install -e ./vio-python`).

2. **Multi-root workspace** – A workspace file at **vldesign** root (`vldesign-multiroot.code-workspace`) so that the five folders (V-See, TODO, Portraits, Project_Robert, vio-python) are all roots when you open **vldesign** as the workspace.

3. **V-See** – Can use the MP3 player by installing `vio` and importing `SoundPlayer` (and helpers) from `vio`; UI stays in V-See (PyQt6). No V-See code was changed yet; README and this doc describe how.

---

## Issues and Considerations

### 1. Workspace file location and paths

- Your current **.code-workspace** lives under **mindsharewebsite/**.
- In VS Code/Cursor, folder paths in a `.code-workspace` file are **relative to the directory that contains the workspace file**.
- So with `mindsharewebsite/.code-workspace` and `"path": "TODO"`, the editor looks for **mindsharewebsite/TODO**, not **vldesign/TODO**.
- Your actual layout has TODO, Project-photo-viewer, Portraits, Project_Robert, and vio-python as **siblings under vldesign**, not under mindsharewebsite.

**Options:**

- **A)** Open the **vldesign** folder in Cursor and use **vldesign-multiroot.code-workspace** (File → Open Workspace from File → `vldesign/vldesign-multiroot.code-workspace`). Then all five roots resolve correctly.
- **B)** Keep using the workspace inside mindsharewebsite: then either move/copy the four projects and vio-python under mindsharewebsite, or change the paths in that workspace to go up one level, e.g. `"path": "../TODO"` (relative to mindsharewebsite). That only works if you open the workspace from a context where `../` is vldesign.

Recommendation: use **vldesign** as the workspace root and **vldesign-multiroot.code-workspace** so the five folders are siblings and paths are straightforward.

---

### 2. macOS-only audio implementation

- **SoundPlayer** uses **`afplay`** (subprocess) for playback.
- **`get_audio_duration_seconds`** uses **`afinfo`** (parses stdout).
- Both are **macOS-only**. On Windows/Linux they will fail (e.g. `FileNotFoundError` for `afplay`/`afinfo`).

**Implications:**

- **TODO** and **V-See** will only have working MP3 playback on macOS until you add a fallback.
- For cross-platform support you could:
  - Use **ffmpeg/ffplay** (if installed) on all platforms, or
  - Use a Python library (e.g. **pygame**, **pydub** with playback, or **miniaudio**) and implement a small backend abstraction in `vio.audio` that chooses `afplay` on macOS and the fallback elsewhere.

No fallback is implemented yet; the library is “same as TODO” and macOS-only.

---

### 3. V-See and TODO use different UI frameworks

- **V-See**: PyQt6.
- **TODO**: CustomTkinter.

The shared code in **vio** is UI-agnostic (no Qt or CTk imports), so both can use the same `SoundPlayer` and helpers. Each app builds its own UI (sliders, play/pause, time labels) and only calls the vio API. No issue here.

---

### 4. How each project gets `vio`

- **Editable install from repo root:**  
  From **vldesign**:  
  `pip install -e ./vio-python`  
  Then in both TODO and V-See (and any other venv that has this install):  
  `from vio import SoundPlayer, ...`

- **Virtual environments:**  
  If TODO and V-See use separate venvs, install vio in each venv (e.g. `pip install -e /path/to/vldesign/vio-python`). No conflict.

- **PyInstaller / frozen builds:**  
  V-See already uses PyInstaller (`v-see.spec`). If you import `vio`, you must include the `vio` package in the bundle (e.g. add it to `hiddenimports` or ensure the package is on the analysis path). Same for TODO if you freeze it later.

---

### 5. TODO switching to vio

- Today TODO uses **`src/app/services/audio.py`** and **`from ..services.audio import ...`** in `sound_test_panel.py`, `notification_popup.py`, and `ui.py`.
- To use the library instead:
  1. Install vio in TODO’s environment: `pip install -e /path/to/vldesign/vio-python`.
  2. Replace `from ..services.audio import ...` with `from vio import ...` in those files.
  3. Optionally remove or thin out `TODO/src/app/services/audio.py` (e.g. re-export from vio for a while, then delete).

No API change; only import path and source of the implementation.

---

### 6. Adding the MP3 player to V-See

- V-See has no audio today. To add it:
  1. Add `vio` to V-See’s environment (editable install from vio-python).
  2. In V-See, create a small **service** (e.g. `photo_viewer/services/audio.py` or re-use a “media” service) that wraps `SoundPlayer` and helpers from `vio`.
  3. Build your UI (e.g. a dock widget or dialog with play/pause, seek, time display) and call that service.

The README in vio-python shows a minimal example of using `SoundPlayer` and `format_seconds`/`get_audio_duration_seconds` from Python; you can mirror the same pattern in PyQt (e.g. QTimer for position updates, QSlider for seek).

---

### 7. Summary table

| Topic | Status / Issue |
|-------|-----------------|
| Multi-root workspace | Use `vldesign-multiroot.code-workspace` from **vldesign** root so all 5 folders resolve. |
| vio-python package | Created; same API as TODO’s audio; install with `pip install -e ./vio-python`. |
| macOS-only audio | Yes; afplay/afinfo. Add ffplay or a Python backend for Windows/Linux if needed. |
| V-See using vio | Not implemented yet; only documented. Add a service + UI that import from `vio`. |
| TODO using vio | Optional: change imports to `vio` and remove or re-export local `audio.py`. |
| Frozen builds | Include `vio` in PyInstaller (or equivalent) when building V-See/TODO. |

---

## Next steps (optional)

1. **Open the multi-root workspace**  
   Open **vldesign** in Cursor and load **vldesign-multiroot.code-workspace** so all five roots are correct.

2. **Install vio in V-See’s environment**  
   `pip install -e ./vio-python` from vldesign (with V-See’s venv active if you use one).

3. **Add MP3 UI to V-See**  
   Implement a small audio service and a PyQt widget that use `from vio import SoundPlayer, format_seconds, get_audio_duration_seconds`.

4. **Optional: make audio cross-platform**  
   In `vio.audio`, detect platform and use `afplay` on macOS and a fallback (e.g. ffplay or a Python library) elsewhere.

5. **Optional: migrate TODO to vio**  
   Switch imports to `vio` and remove or re-export `TODO/src/app/services/audio.py`.
