# Developer Guide – ReadComicOnline Downloader

This document is for **developers** who want to modify or extend the
ReadComicOnline Downloader project.

Normal users should just read `README.md`.

---

## Project Overview

Main entry points:

- `comic_gui.py` – Tkinter GUI + download logic
- `config.json` – (optional) runtime configuration created/edited via the GUI
- `build_exe.bat` – helper script to build a portable Windows `.exe`

Key technologies:

- Python 3
- Selenium + webdriver-manager (Chrome driver)
- Tkinter (GUI)
- PyInstaller (for building the `.exe`)

---

## Local Development Setup

1. **Clone the repo**

   ```powershell
   git clone <your-repo-url>
   cd readcomiconline-downloader
   ```

2. **Create and activate a virtual environment** (recommended)

   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

3. **Install dependencies**

   ```powershell
   pip install -r requirements.txt
   ```

4. **Run the GUI in dev mode**

   ```powershell
   python comic_gui.py
   ```

The GUI window should open. Use this during development to verify changes.

---

## Code Structure

### `comic_gui.py`

Contains three main parts:

1. **Config utilities**
   - `DEFAULT_CONFIG`, `load_config()`, `save_config()`
   - Stores settings in `config.json` (created automatically when you use
     the Settings dialog).

2. **GUI classes**
   - `ConsoleRedirector` – pipes `print()` output into the log text box.
   - `SettingsDialog` – pop‑up window for adjusting selectors, timeouts,
     headless mode, etc.
   - `ComicDownloaderApp` – main Tkinter window, handles:
     - URL input
     - Start download button
     - Progress bar
     - Log area
     - Opening Settings / downloads folder

3. **Downloader logic**
   - `get_driver()` – creates a Selenium Chrome WebDriver in headless or
     visible mode, depending on config.
   - `download_comic_logic(url, config, progress_callback)` – core function
     that:
     - Forces `readType=1`/`quality=hq` parameters (configurable)
     - Loads the issue page
     - Finds all image elements using the configured CSS selector
     - Scrolls, waits for lazy loading, and screenshots each page
     - Writes pages as `page_XXX.png` and a `<title>.cbz` archive

`ComicDownloaderApp` calls `download_comic_logic` in a **worker thread** so
that the GUI stays responsive.

---

## Making Changes Safely

Some guidelines when modifying the code:

- **Keep all user‑tunable values in config**, not hard‑coded:
  - CSS selectors
  - Extra URL parameters
  - Timeouts
  - Headless / window size

- **Don’t hard‑code secrets** (API keys, cookies, etc.) in the repo.

- **Avoid blocking the Tkinter main thread**:
  - Long‑running work must stay in `download_process` / worker threads.
  - Use `progress_callback` / `root.after` for UI updates.

- **Log clearly**:
  - Use `print()` for steps and errors – they appear in the Log panel.
  - This makes it easier for users to report what went wrong.

---

## Building a Portable EXE

The `build_exe.bat` script wraps PyInstaller for you.

Steps:

1. Ensure your venv is active and dependencies are installed.

   ```powershell
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Run the build script:

   ```powershell
   .\build_exe.bat
   ```

3. After a successful build, the executable will be at:

   ```text
   dist\ReadComicOnlineDownloader.exe
   ```

You can test it by running that `.exe` directly.

---

## Testing Changes

There are no automated tests yet.
For manual testing:

- Try a few different comics/issues.
- Test with **Headless ON** and **OFF**.
- Intentionally break selectors in **Settings** to see how error messages
  look and improve them if needed.

---

## Contributing

If you publish this on GitHub and accept contributions:

- Ask contributors to:
  - Keep public functions documented with short docstrings.
  - Avoid introducing new dependencies unless necessary.
  - Keep UI text simple and user‑friendly.
- Consider adding a `CONTRIBUTING.md` later if the project grows.
