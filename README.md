<p align="center">
  <img src="./drayy-2-0.svg?v=1" alt="drayy 2.0 pixel art banner" width="100%" />
</p>


# Drayple Task Manager

A desktop task manager built with Python, a WebEngine-based UI (`splash.html` + `qwebchannel.js`), SQLite (`database.py`), and PyInstaller packaging (`build_exe.py`, `Drayple Tasks.spec`)[cite: 3].

## Features
- Views for All Tasks, Today, Upcoming, and Completed[cite: 3]
- Dark / Light mode toggle[cite: 3]
- Splash screen and Python–JS bridge integration[cite: 3]

## How to Use
1. Download or clone the repository.
2. Install the required Python packages (such as `PyQt6` and `PyQt6-WebEngine`).
3. Run `python main.py`[cite: 3].

## Build Windows `.exe`
1. Install `pyinstaller`.
2. Run `python build_exe.py` (or use `Drayple Tasks.spec`)[cite: 3].
3. Open the generated app from the `dist/` folder.
