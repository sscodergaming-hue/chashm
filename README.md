<p align="center">
  <img src="docs/banner.png" alt="چشم — Chashm: AI lens for Hyprland, Windows, Android and the web" width="100%">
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

Chashm is a Google Lens–style screen overlay for **Hyprland / Omarchy on Wayland** and **Windows 10/11**, plus a web app/PWA and an **Android** app. Press `SUPER + SHIFT + Z`, drag a region of your screen (or grab the whole screen / paste an image), and a streaming answer appears in a frosted glass panel.

Version 2.0 adds **optional Chashm accounts**: a self-hosted server with Free / Plus / Pro plans, weekly or monthly quotas, **card-to-card payments approved by an admin**, receipt uploads, an admin panel and a polished bilingual web panel. You can still use your own OpenAI-compatible API key (BYOK) with no server at all.

> Status: **v2.0** — accounts, subscriptions, admin-reviewed payments, web panel/PWA, desktop account mode, and Windows/Android releases. Verified with backend/frontend/packaging tests, offscreen Qt tests and local mock HTTP servers; no live overlay, real API or production server was launched while preparing this release.

![Selection overlay](docs/preview-select.png)

![Result panel in Persian (RTL)](docs/preview-result.png)

*Top: selecting a chart with the magnifier (English UI). Bottom: streaming answer with tools and quick chips (Persian RTL UI). Previews are rendered from the real widgets; your desktop wallpaper and screen content stay yours.*

---

## 🆕 What's new in 2.0

- **Accounts & secure login** — registration, scrypt password hashes, HttpOnly cookie sessions with CSRF protection for the web, hashed Bearer tokens for desktop/mobile, login rate limiting, session management and password change.
- **Plans & quotas managed by the admin** — Free (2 searches per week), Plus Monthly (300/month by default), Pro Monthly (2,000/month + a separate Pro model). Names, prices, durations, quotas and feature lists are editable in the admin panel.
- **Card-to-card payments with approval** — the admin publishes card number, card holder, bank and instructions; users create a payment order, transfer the exact amount, upload a receipt photo and transfer date; the admin reviews the receipt image and approves or rejects with a note. Approval activates or extends the plan; rejected payments can be resubmitted.
- **Admin panel (`/admin`)** — overview stats, pending payments queue with receipt viewer/time-line, user management (plan, quota, enable/disable, role), plan & price editor, payment and AI settings, audit log.
- **User panel + PWA (`/app`)** — AI lens in the browser, live quota, upgrade and payment history, drag-and-drop receipt upload, account/sessions; installable on Android and desktop with an offline shell.
- **Desktop account mode** — the overlay's Settings now has **Connection → Chashm account (subscription)** alongside **My own API key (BYOK)**. The panel header shows plan, remaining/total quota and model; expired sessions and exhausted quotas show clear messages with an upgrade link.
- **Windows release** — PyInstaller build (`Chashm.exe`) with Qt screen capture and system clipboard; the Linux overlay keeps Hyprland/grim integration.
- **Android release** — a tiny dependency-free WebView app with first-run server setup, receipt image picker, RTL support, dark theme and external-link handling.
- **Self-hosted backend** — Flask + SQLite + Pillow, streaming AI proxy with strict message validation and quota refund on upstream errors, Docker/Compose, Caddy/Nginx examples, and `.github/workflows/release.yml` that tests and builds Linux, Windows and Android artifacts.

Full release notes: [`docs/RELEASE_NOTES.md`](docs/RELEASE_NOTES.md).

---

## ✨ Features

- **One-key overlay (Linux)** — `SUPER + SHIFT + Z` toggles a borderless, translucent dark overlay; «چشم» is also in the app menu, with a separate **Chashm Settings** action.
- **Select, full screen, or paste** — drag a region and release to analyze; `Ctrl+A` uses the whole screen; `Ctrl+V` uses an image from the clipboard. On Windows, screen capture uses Qt and **Settings** is always available from the result panel.
- **Magnifier lens** — zoom from **1.5× to 5.0×** with the mouse wheel or `+` / `-`; the lens shows the current zoom level and follows the cursor.
- **Streaming answers** — responses appear token by token with Markdown headings, lists, numbered lists, quotes, links and fenced code. A scanning eye and image card animate while the model thinks.
- **Ask follow-ups** — the conversation keeps context; the selected image stays attached to the first turn.
- **Quick chips** — *What's this?*, *Read text* (OCR), *Translate* (into your chosen answer language), *Details*, *Summarize*.
- **Action tools** — copy answer, copy image, save image (PNG/JPEG), retry after an error, rescan a new region, open settings.
- **Persistent Wayland clipboard** — text/image copies go through `wl-copy` when available, so they survive closing the overlay (Qt clipboard as fallback; native clipboard on Windows).
- **42 answer languages, 19 UI languages (desktop)** — separate interface and answer languages, RTL/LTR layout, automatic direction per answer, and script-aware fonts. The web panel is fully bilingual Persian/English with RTL/LTR.
- **Two connection modes** — bring your own OpenAI-compatible key (BYOK, default) or sign in to your Chashm account on your self-hosted server (subscription, quota displayed live).
- **Local & private (BYOK)** — API key stored only in `~/.config/lens-eye/config.json` with mode `600` (atomic writes); no telemetry, no history on disk; screenshots go only to the provider you configure.
- **Hardened networking** — SSE and non-SSE responses, wrong `Content-Type`, list-style content parts, clean error messages, cancellation of stale requests, and history rollback when a request fails.

---

## 🧭 How to use Chashm

| Way | Needs a Chashm server? | Best for |
|---|---|---|
| **Desktop overlay — BYOK** | No | You have an OpenAI-compatible API key and want a local-first lens on Linux/Windows |
| **Desktop overlay — Chashm account** | Yes (yours or your provider's) | Subscription plans, quota, card-to-card payments, one account across devices |
| **Desktop Account/Admin Panel** | Yes (for account mode) | Manage account, plans, payments/receipts and admin tasks directly inside the desktop app (`lens-eye --account`) |

> **No web panel.** The server is API-only for desktop clients. Deploy it on your VPS and point desktop apps to it.

> **Subscriptions need a deployed server.** See [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) (English) or [`docs/DEPLOYMENT.fa.md`](docs/DEPLOYMENT.fa.md) (فارسی). The apps contain no AI keys or payment details; the server holds them.

---

## 🧠 Languages

**Answer languages (42):** Persian, English, Arabic, Turkish, Russian, Chinese (Simplified), Japanese, Korean, Spanish, French, German, Italian, Portuguese, Hindi, Indonesian, Dutch, Ukrainian, Hebrew, Urdu, Vietnamese, Polish, Swedish, Danish, Norwegian, Finnish, Czech, Slovak, Romanian, Hungarian, Greek, Bulgarian, Croatian, Serbian, Catalan, Bengali, Thai, Malay, Filipino, Swahili, Azerbaijani, Kurdish (Sorani), Pashto.

**Desktop interface languages (19, complete translations):** فارسی, English, العربية, Türkçe, Русский, 简体中文, 日本語, 한국어, Español, Français, Deutsch, Italiano, Português, हिन्दी, Bahasa Indonesia, Nederlands, Українська, עברית, اردو.

**Web panel:** Persian and English (RTL/LTR), with 42 answer languages available through the lens. **Android native chrome:** English and Persian; the web content inside is bilingual.

- **Answer language = Auto** (default): replies in the language of your latest message, or your UI language for app-generated prompts.
- **Answer language = fixed**: always replies in the selected language while quoting image text in its original language.
- UI direction (RTL/LTR) follows the **interface language** only; each answer gets its own direction; code blocks always stay LTR.
- Missing glyphs? Install Noto fonts for your scripts (see [Requirements](#-requirements)).

---

## 📦 Requirements

### Desktop app

| Component | Needed for | Notes |
|---|---|---|
| **Linux: Hyprland on Wayland** | Fullscreen overlay, window rules, monitor detection | Developed on Omarchy; classic `hyprland.conf` and Lua configs are both supported by the installer |
| **Windows 10/11 (64-bit)** | Prebuilt `Chashm.exe` | No Python needed; build from source with the PyInstaller spec |
| **Python ≥ 3.9** (Linux source run) | App runtime | `overlay.py` is a single PySide6 application |
| **PySide6 (Qt 6)** | UI | Arch package `pyside6`, pip package `PySide6` (bundled in the Windows exe) |
| **grim** (Linux) | Screen capture | `grim -o <monitor> -` grabs the active monitor; Windows uses Qt capture |
| **wl-clipboard** (`wl-copy`, Linux) | Persistent clipboard | Strongly recommended; Qt clipboard fallback works only while the overlay is open |
| **Noto fonts + JetBrains Mono Nerd Font** | Crisp multilingual text | Recommended: `noto-fonts`, `ttf-jetbrains-mono-nerd`; add CJK fonts for Chinese/Japanese/Korean |

### Server (only for accounts, plans and payments)

- **Docker + Compose v2** (recommended), or Python 3.10+ (3.12 recommended) with `server/requirements.txt` (Flask, Werkzeug, Pillow, gunicorn).
- A domain with **HTTPS** (Caddy or Nginx) for any public deployment.
- An **OpenAI-compatible vision API key** configured by the admin on the server (or via environment variables).
- Persistent storage for the SQLite database and receipt images (the Docker volume `chashm-data`).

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

### Linux (Hyprland / Omarchy)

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

### Windows (10/11, 64-bit)

1. Download **`Chashm-Windows-x64.zip`** from the [latest release](https://github.com/sscodergaming-hue/chashm/releases).
2. Extract it and run **`Chashm.exe`** — portable, no Python installation needed.
3. On first launch the Settings dialog opens. Pick **Chashm account (subscription)** and enter your server URL, or **My own API key (BYOK)**.
4. Use the gear button in the result panel to reopen Settings. Windows may show a SmartScreen warning for the unsigned portable exe: choose **More info → Run anyway**, or build it yourself with [`packaging/windows/README.md`](packaging/windows/README.md).

### Android (7.0+)

1. Download **`Chashm-Android.apk`** from the [latest release](https://github.com/sscodergaming-hue/chashm/releases).
2. Allow installation from this source if prompted, install and open it.
3. Enter your Chashm server address on first run (for example `https://chashm.example.com`) and sign in / register in the web panel.
4. Back on the first page offers **Change server** and **Exit**. Details and build instructions: [`android/README.md`](android/README.md).

> The web app is also a PWA: open your server in Chrome/Edge and choose **Install app / Add to Home screen** for an auto-updating install without an APK.

### Server (for accounts, subscriptions and payments)

```bash
cp .env.example .env        # set CHASHM_ADMIN_PASSWORD and optionally upstream AI vars
docker compose up -d --build
curl http://127.0.0.1:8787/api/health
```

Put Caddy or Nginx in front for HTTPS (examples in `server/examples/`), set `CHASHM_BEHIND_PROXY=1`, then open `https://your-domain/admin` to configure the card details, plans and AI upstream. Full guide, manual (non-Docker) install, backups and troubleshooting: **[`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md)** · **[`docs/DEPLOYMENT.fa.md`](docs/DEPLOYMENT.fa.md)**.

### First run (desktop)

1. Press **`SUPER + SHIFT + Z`** (Linux) or run **`Chashm.exe`** (Windows) / open **چشم / Chashm (AI Lens)** from the app menu.
2. On first launch the **Settings** dialog opens automatically. Choose **Connection**:
   - **My own API key (BYOK)** — set **API Base URL** (default `https://api.gapgpt.ir/v1`), **API Key** (stored locally only) and **Model** (click **Fetch models** or type e.g. `gpt-4o-mini`).
   - **Chashm account (subscription)** — enter **Chashm server URL**, **Username or email**, **Password** and press **Sign in**. After sign-in the dialog shows your account, plan and remaining searches, with a link to the web panel for plans/payments.
   - Pick **Interface language** and **Answer language** — previews update live.
3. Click **Save** and the overlay opens.

You can reopen settings any time from the overlay's **Settings** button, the app menu action **Chashm Settings**, or:

```bash
lens-eye --settings
```

> Opening settings never closes an overlay that is already open. Switching to a different server requires a fresh sign-in; the old token is cleared.

---

## 🕹️ Usage

### Selection screen (desktop)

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
- **Header:** in account mode shows `@username · Plan · remaining/limit · model`; updated after every answer from the server's quota headers.
- **Copy answer / Copy image:** copied via `wl-copy` on Wayland so it remains available after closing the overlay (system clipboard on Windows).
- **Save image:** saves the selected crop as PNG or JPEG; default folder is `~/Pictures` if it exists, otherwise your home directory, with a name like `chashm-YYYYMMDD-HHMMSS.png`.
- **Retry:** appears after an error and resends the last question.
- **Rescan / Settings / ×:** pick a new region, edit configuration, or close the overlay.
- **`Esc`** closes the overlay.

### Web panel (`/app`)

- **Lens tab:** attach/paste/drag an image (or ask a text-only question), pick a quick action or write your own prompt, and get a streaming answer. The current plan, quota bar and remaining searches update live.
- **Plans tab:** compare Free / Plus / Pro and start an upgrade.
- **Payment flow:** select a paid plan → the panel shows the admin's card number, card holder, bank, exact amount and instructions → transfer the amount card-to-card → upload the receipt photo (JPG/PNG/WebP, ≤ 8 MB), choose the transfer date, optionally add a tracking reference → submit. The payment moves to **Pending review**. If rejected, read the admin's note and resubmit a new receipt.
- **Payments/Account tabs:** track payment status and history, change password, view/revoke sessions, sign out.
- **PWA:** `manifest.webmanifest` + service worker cache the shell; pages remain network-first and `/api/` is never cached. Install from the browser menu or use the Android wrapper.

### Admin panel (`/admin`)

- **Overview:** user/plan/payment counts, pending review queue, revenue-ready stats, warnings when the card number or AI upstream is not configured.
- **Payments:** filter by status, open a payment to see the receipt image, card snapshot, timeline and user info; **Approve** activates or extends the plan, **Reject** requires a note (3–500 chars).
- **Users:** search, edit plan/quota/expiry/role, disable or enable accounts (disabled accounts are blocked immediately but their sessions are kept for re-enabling).
- **Plans & settings:** edit plan names, prices (Toman), duration, quota, period and features; configure card details, payment notes, support contact, upstream base URL, models and API key. Environment variables override panel values for the upstream when set; secrets are never returned by the API.
- **Audit:** review administrative and payment events.

---

## 🔑 Configuration (desktop)

Settings are stored in `~/.config/lens-eye/config.json` (`%USERPROFILE%\.config\lens-eye\config.json` on Windows; created on first save, always mode `600`):

```json
{
  "mode": "byok",
  "baseUrl": "https://api.gapgpt.ir/v1",
  "apiKey": "sk-your-api-key-here",
  "model": "gpt-4o-mini",
  "serverUrl": "",
  "token": "",
  "account": {
    "username": "",
    "plan": "free",
    "quota_remaining": null,
    "quota_limit": null
  },
  "uiLang": "fa",
  "answerLang": "auto"
}
```

| Key | Meaning | Values |
|---|---|---|
| `mode` | Connection mode | `"byok"` (default) or `"service"` |
| `baseUrl` | BYOK OpenAI-compatible API base (include the version path) | `http://` or `https://` URL |
| `apiKey` | BYOK provider key | string; kept only in this local file |
| `model` | BYOK vision-capable model | string, e.g. `gpt-4o-mini` |
| `serverUrl` | Chashm server root URL (service mode) | `http://` or `https://` URL, no trailing slash |
| `token` | Native Bearer token for service mode | string; stored only in this local `600` file, cleared on sign-out or server change |
| `account` | Cached display info (`username`, `plan`, `quota_remaining`, `quota_limit`) | refreshed from server headers; never contains your password |
| `uiLang` | Interface language | one of the 19 UI codes (`fa`, `en`, `ar`, `tr`, `ru`, `zh`, `ja`, `ko`, `es`, `fr`, `de`, `it`, `pt`, `hi`, `id`, `nl`, `uk`, `he`, `ur`) |
| `answerLang` | Answer language | `"auto"` or one of the 42 language codes |

- The **Fetch models** button (BYOK) calls `GET <baseUrl>/models` with your key.
- Non-string/invalid values in a hand-edited config fall back to safe defaults; an invalid `serverUrl` also clears the token so it is never sent to an unintended host; legacy files with looser permissions are tightened to `600` on load.
- A template lives in [`config/config.example.json`](config/config.example.json). Never commit a real key or token.
- No config file is created during installation; nothing is saved until you press **Save** or sign in.

### Server configuration

Server settings (card details, plans, AI upstream, admin account) are managed in `/admin` or via environment variables. See the environment table and security checklist in [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md#environment-variables). Never commit `.env` — only [`.env.example`](.env.example) is tracked.

---

## 🔒 Privacy

- **BYOK mode:** your screenshot is sent only to the API endpoint you configure, using the key you enter. The key stays in `~/.config/lens-eye/config.json` (mode `600`). No telemetry, analytics, accounts or background network activity — only `/chat/completions` and, on request, `/models` on the base URL you chose.
- **Account (service) mode:** your screenshot, prompt and follow-up messages go to **the Chashm server you configure**, which forwards them to the AI provider chosen by that server's administrator. Your server stores your account details, usage counters and payment/receipt records. Your password is never stored on the device; the Bearer token lives only in the local `600` config, and logging out revokes it server-side.
- **Receipts:** stored on the server outside the static folder with `0600` permissions and re-encoded as JPEG; only the payment owner and admins can view them. The apps never bundle AI keys or payment credentials, and the admin panel never returns stored secret keys.
- **Conversation history** lives only in memory in the overlay and is cleared when you close it or pick a new region. Saved images are written only when you explicitly use **Save image**.
- Default BYOK provider is GapGPT (`https://api.gapgpt.ir/v1`); you can point `baseUrl` to any compatible provider or local server. The project has no analytics, ads or trackers.

---

## 🛠️ Troubleshooting

| Problem | Fix |
|---|---|
| `SUPER + SHIFT + Z` does nothing (Linux) | Re-run `./install.sh`, run `hyprctl reload`, check `hyprctl configerrors`, and look at the log: `${XDG_RUNTIME_DIR:-/tmp}/lens-eye.log` |
| Log says `overlay.py not found` | Run `./install.sh` again; the launcher expects `~/.local/share/lens-eye/overlay.py` |
| Screen is black / no background in the overlay (Linux) | Make sure `grim` and `hyprctl` work on your Hyprland session; check the log |
| Settings window opens fullscreen or with borders | Hyprland rules didn't load; check the marked blocks in your config and reload Hyprland |
| Overlay shortcut closes an open overlay instead of doing nothing | Intended: the hotkey toggles the overlay. Use the **Settings** button or app-menu action while it is open |
| Boxes `□□□` instead of some scripts | Install Noto fonts for those scripts (e.g. `noto-fonts`, CJK fonts for Chinese/Japanese/Korean, `ttf-jetbrains-mono-nerd`) |
| `HTTP 401/403` in BYOK mode | Wrong or missing API key; re-enter it in Settings |
| `HTTP 404` or "model not found" in BYOK mode | Check `baseUrl` (often it needs `/v1`), press **Fetch models**, and choose a vision-capable model |
| Empty response / stream breaks | Check your provider quota/network; press **Retry**. The failed turn is removed from the conversation history |
| "Your session has expired" (account mode) | Open Settings and sign in again; the server may have been restarted/redeployed or the session revoked |
| "Your search quota is finished" | Upgrade the plan in the web panel (`/app#plans`) and wait for admin approval of your receipt |
| `503 upstream_not_configured` / `502` from the server | The admin must configure the AI upstream in `/admin` → Settings (or `CHASHM_UPSTREAM_*` env vars) and check the provider key |
| Windows SmartScreen warning | The portable exe is unsigned: **More info → Run anyway**, or build it yourself with the [`packaging/windows/chashm.spec`](packaging/windows/chashm.spec) spec (see `packaging/windows/README.md`) |
| Android app cannot reach the server | Use the full `https://` (or LAN `http://IP:8787`) address with no `/api` suffix; open the port in the firewall; HTTPS is recommended |
| Copy works only until the overlay closes (Linux) | Install `wl-clipboard` so the launcher/app can use `wl-copy` on Wayland |
| Terminal says `lens-eye: command not found` | Add `~/.local/bin` to your `PATH`, or run `~/.local/bin/lens-eye` |
| Server deployment issues | See [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md#troubleshooting) / [`docs/DEPLOYMENT.fa.md`](docs/DEPLOYMENT.fa.md) |

---

## 🧪 Tests

```bash
QT_QPA_PLATFORM=offscreen python3 tests/test_offscreen.py
python3 -m unittest discover -s server/tests -t .
python3 -m py_compile overlay.py server/*.py
bash -n install.sh uninstall.sh bin/lens-eye
```

- **Offscreen Qt suite:** checks all 19 UI translation tables (identical key sets across all languages and `{lang}` placeholders), RTL/LTR direction logic, Markdown escaping/rendering, config security/validation, BYOK streaming and model fetching against a local mock HTTP server, account mode (mock `/api/auth/token`, `/api/me`, `/api/chat` with quota headers and 401/402/403 handling), the Settings dialog in every UI language including service mode sign-in/out, answer-panel tools, and empty-response/clipboard edge cases. It **never opens the full overlay, never captures the screen, and never calls a real API**.
- **Backend tests (Flask test client + mock upstream):** registration/login/sessions/CSRF/Bearer tokens, plans and quotas, payment creation/receipt validation/admin approval/extension/rejection/resubmission, upstream validation, streaming and quota refunds, admin users/plans/settings/audit, and disabled-account behavior.
- **Frontend/packaging static tests:** CSP and external scripts, bilingual key equality, HTML containers/actions, PWA manifest/service worker/icons, Android project/strings/icons, PyInstaller spec/icon/Windows version info, Docker/Compose hardening, CI workflow and deployment docs. No browser, Gradle, PyInstaller or Docker is executed by the tests.

---

## 🗂️ Project structure

```text
.
├── overlay.py                  # single-file PySide6 desktop app (UI, capture, API/service client)
├── bin/lens-eye                # Linux launcher + safe toggle / PID handling
├── install.sh / uninstall.sh   # user-level Linux installer (marked Hyprland blocks) and uninstaller
├── assets/
│   ├── banner.svg
│   ├── lens-eye.svg / lens-eye.desktop  # Linux icon + desktop entry
│   └── chashm.ico              # Windows icon
├── hypr/                       # Omarchy/Lua and classic Hyprland snippets
├── config/config.example.json  # v2 config template (BYOK + account fields, no real secrets)
├── server/                     # Flask backend, web panel, PWA, tests
│   ├── app.py / core.py / upstream.py / manage.py / wsgi.py
│   ├── static/                 # index.html, app.html, admin.html, css/js, icons, manifest, sw.js
│   ├── examples/               # Caddyfile, nginx.conf
│   └── tests/                  # backend, frontend and packaging tests
├── android/                    # Android WebView wrapper (Gradle, Java, resources, icons)
├── packaging/windows/          # PyInstaller spec, version info, build.ps1, README
├── Dockerfile / docker-compose.yml / .env.example / .dockerignore
├── .github/workflows/release.yml  # tests + Linux/Windows/Android build + GitHub release
├── docs/
│   ├── DEPLOYMENT.md / DEPLOYMENT.fa.md  # server deployment and operations guide
│   ├── RELEASE_NOTES.md        # v2.0 release notes
│   └── banner.png / preview-*.png
├── tests/test_offscreen.py     # offscreen Qt/mock tests
├── README.md + README.<lang>.md
└── LICENSE                     # MIT
```

---

## 🧹 Uninstall

```bash
./uninstall.sh            # removes Linux app files + Hyprland blocks, keeps your config/token
./uninstall.sh --purge    # also deletes ~/.config/lens-eye and backups
```

The uninstaller removes only the marked Hyprland blocks it added, reloads Hyprland if needed, stops a running overlay only when its PID file points to the installed `overlay.py`, and leaves the rest of your configuration untouched. On Windows, delete `Chashm.exe` and optionally `%USERPROFILE%\.config\lens-eye`. On Android, uninstall the app normally. To remove a self-hosted server **and all its data**, run `docker compose down -v` on the server host (this deletes the database and receipts).

---

## 📄 License

[MIT](LICENSE) © 2026 sscodergaming-hue

Chashm is an independent project and is not affiliated with Google Lens or GapGPT. “OpenAI-compatible” means it speaks the common `/chat/completions` API format; you choose which provider to use.
