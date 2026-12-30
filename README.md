# Albion Online Farm Bot

A Python automation bot for **Albion Online** focused on island farming (personal/guild island garden plots). It locates the game window, captures the screen, and provides humanized mouse/keyboard input with emergency stop and pause/resume hotkeys.

## Features

- **Window management** — finds and tracks the *Albion Online* game window (Linux via `xdotool`, Windows via `win32gui`)
- **Screen capture** — cross-platform capture of the game window region (`MSS` on Linux, `DXcam` on Windows)
- **Humanized input** — mouse movement with curved paths, variable speed, and click jitter; multiple backends (`uinput`/`evdev` for Wayland, `pynput` for X11, `pyautogui` fallback)
- **Hotkeys** — `F9` to pause/resume, `F8` for emergency stop
- **Island configuration** — define islands, travel tab positions, and garden plot coordinates in `config/islands.json`
- **Logging** — console + rotating file logs via Loguru
- **Debug mode** — optional screenshot saving and capture statistics

## Project Structure

```
albionIslandsBot/
├── main.py                  # Bot entry point and main control loop
├── pyproject.toml           # Project metadata and dependencies (uv)
├── requirements.txt         # pip-compatible dependency list
├── test_input.py            # Linux input backend test utility
├── README.md
├── .python-version          # Python 3.12
├── config/
│   ├── settings.py          # Global settings (timing, hotkeys, vision thresholds)
│   └── islands.py           # Island/garden plot configuration (loads islands.json)
├── input/
│   ├── mouse.py             # Humanized mouse with multi-backend support
│   └── keyboard.py          # Keyboard input and hotkey listener
├── utils/
│   ├── window_manager.py    # Finding/monitoring the game window
│   └── logger.py            # Loguru logging configuration
└── vision/
    ├── capturer.py          # Cross-platform screen capture
    └── templates/           # Image templates for vision matching
```

## Requirements

- **Python 3.12+**
- **Linux:** `xdotool` must be installed (`sudo pacman -S xdotool` or `sudo apt install xdotool`)
- **Windows:** `pywin32` (`pip install pywin32`)
- **Wayland (Linux):** `python-uinput` and `evdev` (may require root / input group permissions)

Python dependencies (install via `uv` or `pip`):

```
opencv-python, numpy, mss, pillow, pynput, loguru, bezier,
pyautogui, python-uinput, evdev, python-xlib, dxcam, setuptools<70
```

## Installation

Using **uv** (recommended, as used by this project):

```bash
# Clone the repo
git clone https://github.com/w-wander-r/albion-island-bot.git
cd albion-island-bot

# Install dependencies
uv pip install -r requirements.txt --no-build-isolation
```

Or with **pip**:

```bash
pip install -r requirements.txt
```

## Configuration

1. **`config/settings.py`** — adjust window title, click/action delays, mouse humanization parameters, template match threshold, and hotkeys if needed.
2. **`config/islands.py` / `config/islands.json`** — define your islands, travel tab indices, and garden plot coordinates. On first run a default `islands.json` is created if missing; edit it with your actual UI coordinates.

## How to Run

1. Make sure **Albion Online is running** and its window is titled `Albion Online` (change `GAME_WINDOW_TITLE` in `config/settings.py` if different).
2. On Linux, ensure you are in an **X11** session (or XWayland) and `xdotool` is installed.
3. Run the bot:

```bash
python main.py
```

### Controls

| Key | Action |
|-----|--------|
| `F9` | Pause / resume the bot |
| `F8` | Emergency stop (exits the bot immediately) |
| `Ctrl+C` | Keyboard interrupt shutdown |

The bot will wait for you to press `F9` before starting its main loop.

## Development

Run the input backend test on Linux to verify mouse/keyboard backends:

```bash
python test_input.py
```

## License
Free to use/extend/improve