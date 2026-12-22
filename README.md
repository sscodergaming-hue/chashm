<p align="center">
  <img src="docs/banner.png" alt="چشم — Chashm: local AI lens for Hyprland" width="100%">
</p>

<p align="center">
  <b>English</b> ·
  <a href="README.fa.md">فارسی</a> ·
  <a href="README.ar.md">العربية</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.zh.md">中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.tr.md">Türkçe</a> ·
  <a href="README.ko.md">한국어</a>
</p>

# چشم (Chashm) — AI Lens for your screen

**Point at anything on your screen. Ask anything.**

Chashm is a local-first, Google Lens–style overlay for **Hyprland / Omarchy on Wayland**. Press `SUPER + SHIFT + Z`, drag a region of your screen (or grab the whole screen / paste an image), and a streaming answer appears in a frosted glass panel — powered by **any OpenAI-compatible vision API** (GapGPT by default). Your API key stays on your computer.

> Status: **v1.0 “Prime”** — tested statically and offscreen; no live overlay was launched while preparing the release.

![Selection overlay](docs/preview-select.png)

![Result panel in Persian (RTL)](docs/preview-result.png)

*Top: selecting a chart with the magnifier (English UI). Bottom: streaming answer with tools and quick chips (Persian RTL UI). Previews are rendered from the real widgets; your desktop wallpaper and screen content stay yours.*

---

## ✨ Features

- **One-key overlay** — `SUPER + SHIFT + Z` toggles a borderless, translucent dark overlay; «چشم» is also in the app menu, with a separate **Chashm Settings** action.
- **Select, full screen, or paste** — drag a region and release to analyze; `Ctrl+A` uses the whole screen; `Ctrl+V` uses an image from the clipboard.
- **Magnifier lens** — zoom from **1.5× to 5.0×** with the mouse wheel or `+` / `-`; the lens shows the current zoom level and follows the cursor.
- **Streaming answers** — responses appear token by token with Markdown headings, lists, numbered lists, quotes, links and fenced code. A scanning eye and image card animate while the model thinks.
- **Ask follow-ups** — the conversation keeps context; the selected image stays attached to the first turn.
- **Quick chips** — *What's this?*, *Read text* (OCR), *Translate* (into your chosen answer language), *Details*, *Summarize*.
- **Action tools** — copy answer, copy image, save image (PNG/JPEG), retry after an error, rescan a new region, open settings.
- **Persistent Wayland clipboard** — text/image copies go through `wl-copy` when available, so they survive closing the overlay (Qt clipboard as fallback).
- **42 answer languages, 19 UI languages** — separate interface and answer languages, RTL/LTR layout, automatic direction per answer, and script-aware fonts.
- **Bring your own provider** — default base URL `https://api.gapgpt.ir/v1`; any OpenAI-compatible vision endpoint works. Fetch the model list with one click or type a model name manually.
- **Local & private** — API key stored only in `~/.config/lens-eye/config.json` with mode `600` (atomic writes); no telemetry, no history on disk; screenshots go only to the provider you configure.
- **Hardened networking** — SSE and non-SSE responses, wrong `Content-Type`, list-style content parts, clean error messages, cancellation of stale requests, and history rollback when a request fails.

---

## 🧠 Languages

**Answer languages (42):** Persian, English, Arabic, Turkish, Russian, Chinese (Simplified), Japanese, Korean, Spanish, French, German, Italian, Portuguese, Hindi, Indonesian, Dutch, Ukrainian, Hebrew, Urdu, Vietnamese, Polish, Swedish, Danish, Norwegian, Finnish, Czech, Slovak, Romanian, Hungarian, Greek, Bulgarian, Croatian, Serbian, Catalan, Bengali, Thai, Malay, Filipino, Swahili, Azerbaijani, Kurdish (Sorani), Pashto.

**Interface languages (19, complete translations):** فارسی, English, العربية, Türkçe, Русский, 简体中文, 日本語, 한국어, Español, Français, Deutsch, Italiano, Português, हिन्दी, Bahasa Indonesia, Nederlands, Українська, עברית, اردو.

- **Answer language = Auto** (default): replies in the language of your latest message, or your UI language for app-generated prompts.
- **Answer language = fixed**: always replies in the selected language while quoting image text in its original language.
- UI direction (RTL/LTR) follows the **interface language** only; each answer gets its own direction; code blocks always stay LTR.
- Missing glyphs? Install Noto fonts for your scripts (see [Requirements](#-requirements)).

---

## 📦 Requirements

| Component | Needed for | Notes |
|---|---|---|
| **Hyprland on Wayland** | Fullscreen overlay, window rules, monitor detection | Developed on Omarchy; classic `hyprland.conf` and Lua configs are both supported by the installer |
| **Python ≥ 3.9** | App runtime | `overlay.py` is a single PySide6 application |
| **PySide6 (Qt 6)** | UI | Arch package `pyside6`, pip package `PySide6` |
| **grim** | Screen capture | `grim -o <monitor> -` grabs the active monitor |
| **wl-clipboard** (`wl-copy`) | Persistent clipboard | Strongly recommended; Qt clipboard fallback works only while the overlay is open |
| **Noto fonts + JetBrains Mono Nerd Font** | Crisp multilingual text | Recommended: `noto-fonts`, `ttf-jetbrains-mono-nerd`; add CJK fonts for Chinese/Japanese/Korean |

### Arch Linux / Omarchy

```bash
sudo pacman -S --needed python pyside6 grim wl-clipboard noto-fonts ttf-jetbrains-mono-nerd
# Optional CJK glyphs (on Omarchy: noto-fonts-cjk-vf)
sudo pacman -S --needed noto-fonts-cjk
```

### Debian / Ubuntu (package names vary by release)

```bash
sudo apt install python3 python3-pyside6.qtwidgets python3-pyside6.qtgui \
  grim wl-clipboard fonts-noto-core fonts-noto-cjk fonts-jetbrains-mono
```

### Fedora

```bash
sudo dnf install python3 python3-pyside6 grim wl-clipboard \
  google-noto-sans-fonts google-noto-cjk-fonts jetbrains-mono-fonts
```

> The installer checks the required commands (`python3`, `PySide6`, `grim`, `wl-copy`) and prints these commands if something is missing. Use `./install.sh --skip-deps` to bypass the check.

---

## 🚀 Installation

```bash
git clone https://github.com/sscodergaming-hue/chashm.git
cd chashm
./install.sh
```

That's it. The installer runs entirely as your user (no root) and:

1. Installs `overlay.py` to `~/.local/share/lens-eye/overlay.py`.
2. Installs the launcher to `~/.local/bin/lens-eye`.
3. Installs the icon to `~/.local/share/icons/hicolor/scalable/apps/lens-eye.svg`.
4. Installs the desktop entry (with a **Settings** action) to `~/.local/share/applications/lens-eye.desktop`.
5. Adds a marked, idempotent block to your Hyprland config:
   - Lua/Omarchy setup: `~/.config/hypr/bindings.lua` and `~/.config/hypr/looknfeel.lua`
   - Classic setup: `~/.config/hypr/hyprland.conf`
   - A timestamped backup of each modified file is saved under `~/.local/state/lens-eye/backups/`.
6. Runs `hyprctl reload` and checks `hyprctl configerrors` (when Hyprland is running).

Installer options:

| Option | Effect |
|---|---|
| `--skip-deps` | Install files even if dependency checks fail |
| `--no-hypr` | Don't edit Hyprland configuration (add a snippet from `hypr/` yourself) |
| `--no-reload` | Don't run `hyprctl reload` |
| `--help` | Show help |

**Manual config:** if you prefer to wire Hyprland yourself, copy the relevant file from [`hypr/`](hypr/): `bindings.lua.snippet` + `looknfeel.lua.snippet` for Lua/Omarchy, or `hyprland.conf.snippet` for classic config. Replace `@LAUNCHER@` with the absolute path to `~/.local/bin/lens-eye` and reload Hyprland.

### First run

1. Press **`SUPER + SHIFT + Z`** or open **چشم / Chashm (AI Lens)** from the app menu.
2. On first launch the **Settings** dialog opens automatically:
   - **API Base URL** — default `https://api.gapgpt.ir/v1` (change it for OpenAI, OpenRouter, a local server, etc.).
   - **API Key** — paste your own key (stored locally only).
   - **Model** — click **Fetch models** or type a vision-capable model name (e.g. `gpt-4o-mini`).
   - **Interface language** and **Answer language** — previews update live.
3. Click **Save** and the overlay opens.

You can reopen settings any time from the overlay's **Settings** button, the app menu action **Chashm Settings**, or:

```bash
lens-eye --settings
```

> Opening settings never closes an overlay that is already open.

---

## 🕹️ Usage

### Selection screen

| Action | What it does |
|---|---|
| **Drag left mouse button** | Select a region; release analyzes it automatically |
| **Enter** | Confirm the current selection |
| **`Ctrl + A`** | Analyze the full screen |
| **`Ctrl + V`** | Analyze the image currently in your clipboard |
| **`R`** or **right click** | Reset the selection |
| **Mouse wheel** or **`+` / `-`** | Zoom the magnifier (1.5×–5.0×) |
| **`Esc`** | Close the overlay |

Selections smaller than 24×24 px are ignored.

### Result panel

- **Quick chips:** *What's this?*, *Read text*, *Translate*, *Details*, *Summarize* — click one to send that prompt immediately.
- **Follow-up box:** type a question and press `Enter` or **Send**. The image stays in context for the conversation.
- **Copy answer / Copy image:** copied via `wl-copy` on Wayland so it remains available after closing the overlay.
- **Save image:** saves the selected crop as PNG or JPEG; default folder is `~/Pictures` if it exists, otherwise your home directory, with a name like `chashm-YYYYMMDD-HHMMSS.png`.
- **Retry:** appears after an error and resends the last question.
- **Rescan / Settings / ×:** pick a new region, edit configuration, or close the overlay.
- **`Esc`** closes the overlay.

---

## 🔑 Configuration

Settings are stored in `~/.config/lens-eye/config.json` (created on first save, always mode `600`):

```json
{
  "baseUrl": "https://api.gapgpt.ir/v1",
  "apiKey": "sk-your-api-key-here",
  "model": "gpt-4o-mini",
  "uiLang": "fa",
  "answerLang": "auto"
}
```

| Key | Meaning | Values |
|---|---|---|
| `baseUrl` | OpenAI-compatible API base (must include the version path your provider expects) | `http://` or `https://` URL |
| `apiKey` | Your provider key | string; kept only in this local file |
| `model` | Vision-capable model name | string, e.g. `gpt-4o-mini` |
| `uiLang` | Interface language | one of the 19 UI codes (`fa`, `en`, `ar`, `tr`, `ru`, `zh`, `ja`, `ko`, `es`, `fr`, `de`, `it`, `pt`, `hi`, `id`, `nl`, `uk`, `he`, `ur`) |
| `answerLang` | Answer language | `"auto"` or one of the 42 language codes |

- The **Fetch models** button calls `GET <baseUrl>/models` with your key.
- Non-string/invalid values in a hand-edited config fall back to safe defaults; legacy files with looser permissions are tightened to `600` on load.
- A template lives in [`config/config.example.json`](config/config.example.json). Never commit a real key.
- No config file is created during installation; nothing is saved until you press **Save** in Settings.

---

## 🔒 Privacy

- **Your screenshot** is sent only to the API endpoint you configure, using the key you enter.
- **The API key** is stored only in `~/.config/lens-eye/config.json`, which is always saved with mode `600`. It is never logged by the app or included in this repository.
- **Conversation history** lives only in memory and is cleared when you close the overlay or pick a new region. Saved images are written only when you explicitly use **Save image**.
- **No telemetry, analytics, accounts, or background network activity.** The only network calls are to your configured base URL (`/chat/completions` and, on request, `/models`).
- Default provider is GapGPT (`https://api.gapgpt.ir/v1`); you can point `baseUrl` to any compatible provider or local server.

---

## 🛠️ Troubleshooting

| Problem | Fix |
|---|---|
| `SUPER + SHIFT + Z` does nothing | Re-run `./install.sh`, run `hyprctl reload`, check `hyprctl configerrors`, and look at the log: `${XDG_RUNTIME_DIR:-/tmp}/lens-eye.log` |
| Log says `overlay.py not found` | Run `./install.sh` again; the launcher expects `~/.local/share/lens-eye/overlay.py` |
| Screen is black / no background in the overlay | Make sure `grim` and `hyprctl` work on your Hyprland session; check the log |
| Settings window opens fullscreen or with borders | Hyprland rules didn't load; check the marked blocks in your config and reload Hyprland |
| Overlay shortcut closes an open overlay instead of doing nothing | Intended: the hotkey toggles the overlay. Use the **Settings** button or app-menu action while it is open |
| Boxes `□□□` instead of some scripts | Install Noto fonts for those scripts (e.g. `noto-fonts`, CJK fonts for Chinese/Japanese/Korean, `ttf-jetbrains-mono-nerd`) |
| `HTTP 401/403` | Wrong or missing API key; re-enter it in Settings |
| `HTTP 404` or "model not found" | Check `baseUrl` (often it needs `/v1`), press **Fetch models**, and choose a vision-capable model |
| Empty response / stream breaks | Check your provider quota/network; press **Retry**. The failed turn is removed from the conversation history |
| Copy works only until the overlay closes | Install `wl-clipboard` so the launcher/app can use `wl-copy` on Wayland |
| Terminal says `lens-eye: command not found` | Add `~/.local/bin` to your `PATH`, or run `~/.local/bin/lens-eye` |
| Overlay doesn't appear on a non-Hyprland compositor | Hyprland/Wayland is the supported target; monitor detection uses `hyprctl` and capture uses `grim` |

---

## 🧪 Tests

```bash
QT_QPA_PLATFORM=offscreen python3 tests/test_offscreen.py
python3 -m py_compile overlay.py
bash -n install.sh uninstall.sh bin/lens-eye
```

The offscreen suite checks all 19 UI translation tables (59 keys each and `{lang}` placeholders), RTL/LTR direction logic, Markdown escaping/rendering, config security and validation, streaming and model-fetching against a local mock HTTP server, the Settings dialog in every UI language, answer-panel tools (copy/save/retry/RTL), and empty-response/clipboard edge cases. It **never opens the overlay, never captures the screen, and never calls a real API**.

---

## 🗂️ Project structure

```text
.
├── overlay.py                  # single-file PySide6 app (UI, capture, API client)
├── bin/lens-eye                # launcher + safe toggle / PID handling
├── install.sh                  # user-level installer (marked config blocks)
├── uninstall.sh                # removes files + blocks (--purge deletes config)
├── assets/
│   ├── banner.svg
│   ├── lens-eye.svg            # app icon
│   └── lens-eye.desktop        # desktop entry template
├── hypr/
│   ├── bindings.lua.snippet    # Omarchy/Lua binding
│   ├── looknfeel.lua.snippet   # Omarchy/Lua window rules
│   └── hyprland.conf.snippet   # classic Hyprland config
├── config/config.example.json  # config template (no real key)
├── docs/
│   ├── banner.png              # README banner (rendered from assets/banner.svg)
│   └── preview-*.png           # rendered previews from real widgets
├── tests/test_offscreen.py     # offscreen smoke/regression tests
├── README.md + README.<lang>.md
└── LICENSE                     # MIT
```

---

## 🧹 Uninstall

```bash
./uninstall.sh            # removes app files + Hyprland blocks, keeps your config/API key
./uninstall.sh --purge    # also deletes ~/.config/lens-eye and backups
```

The uninstaller removes only the marked Hyprland blocks it added, reloads Hyprland if needed, stops a running overlay only when its PID file points to the installed `overlay.py`, and leaves the rest of your configuration untouched.

---

## 📄 License

[MIT](LICENSE) © 2026 sscodergaming-hue

Chashm is an independent project and is not affiliated with Google Lens or GapGPT. “OpenAI-compatible” means it speaks the common `/chat/completions` API format; you choose which provider to use.
