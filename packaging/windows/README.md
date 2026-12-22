# Chashm for Windows

The Windows build packages `overlay.py` and PySide6 into a single `Chashm.exe`
with PyInstaller. It needs **Windows 10/11 (64-bit)** and nothing else at
runtime — no Python installation.

## Download

Grab `Chashm-Windows-x64.zip` from the
[latest GitHub release](https://github.com/sscodergaming-hue/chashm/releases),
extract it and run `Chashm.exe`.

- First launch opens the **Settings** dialog. Choose your connection:
  - **Chashm account (subscription)** — enter your Chashm server URL, then sign
    in with your username/email and password. Quota and plan are shown in the
    header.
  - **My own API key (BYOK)** — use any OpenAI-compatible vision API as on
    Linux.
- The overlay covers the primary screen; drag a region to analyze it. Screen
  capture uses Qt's native Windows capture. Clipboard copy uses the system
  clipboard.
- Config is stored in `%USERPROFILE%\.config\lens-eye\config.json` (user-only
  permissions).
- **Settings** is available from the gear button in the result panel. There is
  no global hotkey installed by the portable exe; pin `Chashm.exe` to the
  taskbar / Start menu or create a shortcut with your preferred key via the
  Windows shortcut properties.

> Windows SmartScreen may warn about an unsigned portable executable. Choose
> **More info → Run anyway**, or build it yourself from source.

## Build from source

On Windows with Python 3.10+ installed:

```powershell
powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1
```

The result is `dist\Chashm.exe`. The CI workflow builds the same spec on
`windows-latest` and attaches the zip to the GitHub release.

Files:

| File | Purpose |
|---|---|
| `chashm.spec` | PyInstaller one-file, windowed build with icon and version info |
| `version_info.txt` | Windows executable metadata (product version 2.0.0) |
| `requirements-build.txt` | Build-time dependencies (PySide6 + PyInstaller) |
| `build.ps1` | Local PowerShell build helper |
| `../../assets/chashm.ico` | Multi-size application icon |
