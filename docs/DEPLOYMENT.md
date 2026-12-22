# Deploying the Chashm server (v2.0)

Chashm v2.0 adds accounts, subscription plans, card-to-card payments with
admin approval, an admin panel and a quota-enforcing AI proxy. All of this
lives in the `server/` folder (Flask + SQLite + Pillow) and is served as a
web app / PWA. The Linux/Windows desktop app and the Android app connect to
this server in **Chashm account** mode; BYOK mode keeps working without a
server.

> **A server is required for subscriptions.** The desktop/Android apps do not
> embed any payment or AI credentials. You need a host with a domain (or a
> reachable IP) and HTTPS for public use.

## What you get

| Page / app | URL | What it does |
|---|---|---|
| Landing page | `/` | Bilingual (fa/en, RTL/LTR) marketing and pricing page |
| User panel | `/app` | AI lens (image/text search), quota, plan upgrade, card-to-card payment, receipt upload, payment history, account & sessions |
| Admin panel | `/admin` | Approve/reject payments (with receipt viewer), manage users, plans, prices, card details, upstream AI settings, audit log |
| PWA | `/manifest.webmanifest`, `/sw.js` | Installable on Android/desktop browsers with offline shell |
| API | `/api/*` | JSON API for web, desktop and mobile clients |
| Health | `/api/health` | `{"status":"ok","service":"chashm","version":"2.0.0"}` |

The default plans (editable by the admin) are: **Free** — 2 searches per week;
**Plus Monthly** — 300 searches / 30 days; **Pro Monthly** — 2,000 searches /
30 days with a separate Pro model. Prices are in Iranian Toman (IRT).

## Quick start with Docker (recommended)

Requirements: Docker Engine 24+ with Compose v2.

```bash
git clone https://github.com/sscodergaming-hue/chashm.git
cd chashm
cp .env.example .env
# Edit .env: set a strong CHASHM_ADMIN_PASSWORD (letters + digits, 8+ chars).
# You may set the upstream AI key now or later in the admin panel.
docker compose up -d --build
```

Check it:

```bash
curl http://127.0.0.1:8787/api/health
# {"service":"chashm","status":"ok","version":"2.0.0"}
```

The container:

- creates the first administrator from `CHASHM_ADMIN_USERNAME` /
  `CHASHM_ADMIN_PASSWORD` only if no admin exists yet;
- serves gunicorn on port `8787` inside the container, published on
  `127.0.0.1:8787` only;
- stores the SQLite database and receipt images in the `chashm-data` volume
  mounted at `/data`;
- runs as a non-root `chashm` user with a health check on `/api/health`.

### Put HTTPS in front

Public deployments should always use HTTPS: the session cookie gets the
`Secure` flag, Android/Windows clients can trust the connection, and receipt
uploads are encrypted in transit. Ready-to-edit configs are in
[`server/examples/Caddyfile`](../server/examples/Caddyfile) and
[`server/examples/nginx.conf`](../server/examples/nginx.conf).

Caddy (automatic TLS):

```bash
sudo cp server/examples/Caddyfile /etc/caddy/Caddyfile
sudo nano /etc/caddy/Caddyfile     # replace chashm.example.com
sudo systemctl reload caddy
```

In `.env` set `CHASHM_BEHIND_PROXY=1`, then run `docker compose up -d` so the
app trusts the proxy's `X-Forwarded-Proto`/`X-Forwarded-Host` headers. For
Nginx, also keep `proxy_buffering off` for `/` so the AI answer stream
(Server-Sent Events) is not buffered. Make sure `client_max_body_size` is at
least 16 MB for receipt photos.

If you use Caddy/Nginx inside Docker instead of on the host, remove the
`ports:` mapping from `docker-compose.yml` and attach both containers to the
same Docker network.

### Manual install without Docker

Requirements: Python 3.10+ (3.12 recommended), pip, and a process supervisor
(systemd or similar).

```bash
python3 -m venv /opt/chashm-venv
/opt/chashm-venv/bin/pip install -r server/requirements.txt
sudo useradd --system --no-create-home --home-dir /opt/chashm --shell /usr/sbin/nologin chashm
sudo mkdir -p /opt/chashm/data
sudo cp -r server /opt/chashm/server
sudo chown -R chashm:chashm /opt/chashm
```

Create `/etc/chashm.env` (mode `600`, owner `root:chashm`) with:

```ini
CHASHM_DATA_DIR=/opt/chashm/data
CHASHM_DB=/opt/chashm/data/chashm.db
CHASHM_UPLOADS=/opt/chashm/data/receipts
CHASHM_ADMIN_USERNAME=admin
CHASHM_ADMIN_PASSWORD=change-me-now-12345
CHASHM_BEHIND_PROXY=1
```

Create the admin once and start gunicorn:

```bash
sudo -u chashm bash -c 'set -a; . /etc/chashm.env; set +a; cd /opt/chashm && /opt/chashm-venv/bin/python -m server.manage bootstrap-admin'
sudo -u chashm bash -c 'set -a; . /etc/chashm.env; set +a; cd /opt/chashm && /opt/chashm-venv/bin/gunicorn --bind 127.0.0.1:8787 --workers 2 --threads 4 --timeout 120 server.wsgi:app'
```

A minimal systemd unit can run that gunicorn command with
`EnvironmentFile=/etc/chashm.env`, `WorkingDirectory=/opt/chashm`,
`User=chashm` and `ExecStart=... gunicorn ... server.wsgi:app`. Put Caddy or
Nginx in front for TLS. Running `python3 -m server.app` directly is fine for
local development (`CHASHM_HOST=127.0.0.1`, `CHASHM_PORT=8787`) but uses
Flask's development server, so do not expose it to the internet.

### First-run checklist for the admin

1. Open `https://your-domain/` and sign in at `/admin` with the admin account.
2. **Settings → Payment**: enter the 16-digit card number, card holder name,
   bank name, payment instructions (fa/en) and support contact. Users see
   these on the upgrade page.
3. **Settings → AI upstream**: set the OpenAI-compatible base URL, the model
   name, the Pro model name (optional) and the API key. The key is stored
   server-side, is never sent to clients, and can instead be supplied through
   `CHASHM_UPSTREAM_*` environment variables (environment overrides the
   panel). `/api/health` only checks the app itself; verify a real search in
   `/app` after saving.
4. **Plans**: adjust names, prices, duration, quota, period and feature
   lists. Changes apply to new searches and new payments immediately.
5. Ask a test user to register and run a search; then create a test payment,
   upload a receipt, approve it in **Payments**, and confirm the plan/quota
   changes. Rejecting requires a short note (3–500 chars) shown to the user,
   and the user can resubmit a new receipt.
6. Point clients at `https://your-domain`:
   - Linux/Windows desktop: **Settings → Connection → Chashm account
     (subscription)**, enter the server URL and sign in.
   - Android: install `Chashm-Android.apk`, enter the server URL on first run.
   - Browser/PWA: open the site and optionally install it from the browser menu.

## How payments and quotas work

- **Registration** creates a free account; passwords must be 8–128 chars
  with at least one letter and one digit. Login is rate-limited (8 failed
  attempts per 15 minutes, per account/IP). Password hashing uses Werkzeug
  scrypt; sessions are stored hashed. Web sessions use an HttpOnly cookie
  plus a CSRF token; desktop/mobile use a hashed Bearer token.
- **Free quota** is 2 searches per calendar week (UTC), counted from the week
  start. **Paid quota** is counted from `plan_started_at` until
  `plan_expires_at`; when a paid plan expires the account returns to free.
- **Creating a payment:** a signed-in user picks a paid plan, sees the card
  details and exact amount, and creates a payment order (max 3 open payments
  per user). They transfer the amount card-to-card and upload a receipt photo
  (JPG/PNG/WebP, max 8 MB, re-encoded to JPEG, stored outside the static
  folder with `0600` permissions), the transfer date (between 180 days ago
  and tomorrow), and optionally a tracking reference.
- **Review:** the payment moves to `pending_review`. Only an admin can view
  the receipt or approve/reject.
  - **Approve** activates the plan: same plan still active extends by the
    plan duration (30 days by default); a new/different plan starts now. The
    operation is idempotent and recorded in the audit log.
  - **Reject** requires a note (3–500 chars); the user can fix the receipt
    and resubmit, or cancel the order.
- **Quota enforcement and refunds:** each AI request reserves one search
  inside a transaction before calling the upstream. If the upstream is not
  reachable, returns an error, or fails before any data is delivered, the
  search is refunded automatically. Successful responses include
  `X-Chashm-Quota-Remaining`, `X-Chashm-Quota-Limit`, `X-Chashm-Plan` and
  `X-Chashm-Model` headers, which the desktop app shows in its header.
- **AI proxy:** clients send OpenAI-style messages to `POST /api/chat`;
  the server validates roles/sizes, accepts only data-URL images, refuses
  remote image URLs, proxies the streaming response and picks the Pro model
  for active Pro accounts.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `CHASHM_DATA_DIR` | `server/data` | Base data directory (Docker: `/data`) |
| `CHASHM_DB` | `<data>/chashm.db` | SQLite database path |
| `CHASHM_UPLOADS` | `<data>/receipts` | Receipt image directory |
| `CHASHM_BEHIND_PROXY` | `0` | `1` behind one trusted reverse proxy (uses `X-Forwarded-*`) |
| `CHASHM_ADMIN_USERNAME` / `CHASHM_ADMIN_EMAIL` / `CHASHM_ADMIN_PASSWORD` | — | Used only by `manage bootstrap-admin` (container start) when no admin exists |
| `CHASHM_UPSTREAM_API_KEY` | — | Upstream AI key; overrides the admin panel value |
| `CHASHM_UPSTREAM_BASE_URL` | panel / `https://api.gapgpt.ir/v1` | OpenAI-compatible base URL; overrides panel |
| `CHASHM_UPSTREAM_MODEL` / `CHASHM_UPSTREAM_MODEL_PRO` | panel | Model for Plus/Free and for Pro; overrides panel |
| `CHASHM_WORKERS` | `2` | Gunicorn worker count in the container |
| `CHASHM_HOST` / `CHASHM_PORT` | `127.0.0.1` / `8787` | Dev server bind (not used by gunicorn) |

Secrets belong in `.env` / the host environment or the admin panel only —
never in git. `.env` is ignored by git.

## Operations

```bash
# List users, plans and expiries
docker compose exec chashm python3 -m server.manage list-users

# Create another admin (prompts for a password unless --password is given)
docker compose exec chashm python3 -m server.manage create-admin --username support

# Reset a password and sign out all of that user's sessions
docker compose exec chashm python3 -m server.manage reset-password --username ali

# Logs / restart / upgrade
docker compose logs -f chashm
docker compose restart chashm
git pull && docker compose up -d --build
```

### Backup and restore

Back up both the SQLite database and the receipt images; together they are the
entire service state. Database and receipts are private user data.

```bash
# Consistent SQLite snapshot, then copy it + receipts out of the container
docker compose exec chashm python3 -c \
  "import sqlite3; s=sqlite3.connect('/data/chashm.db'); d=sqlite3.connect('/data/backup.db'); s.backup(d); d.close(); s.close()"
docker compose cp chashm:/data/backup.db ./chashm-backup.db
docker compose cp chashm:/data/receipts ./chashm-receipts
docker compose exec chashm rm -f /data/backup.db
```

To restore, stop the container, copy the database file back to the volume as
`chashm.db`, restore the receipts folder, then start the container. Keep
backups encrypted/private because they contain password hashes and receipts.

## Security notes

- Use HTTPS in production, a strong unique admin password, and a long random
  upstream key.
- `CHASHM_BEHIND_PROXY=1` only when a trusted proxy is the sole route to the
  app; otherwise clients could spoof forwarded headers.
- The CSP forbids inline scripts, pages are same-origin only, receipts are
  never in the static directory and are downloadable only by their owner or
  an admin. Login attempts are rate-limited.
- Receipts contain personal/financial data: restrict backup access, review
  and clear old data according to your retention policy.
- There is no public sign-up verification email (no SMTP dependency); treat
  usernames/emails as self-asserted and moderate via the admin panel.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `503 upstream_not_configured` in the panel | Admin → Settings → AI upstream: set base URL, model and API key (or env vars) |
| `402 quota_exceeded` | Plan quota finished; upgrade in `/app#plans` (admin approves the receipt) |
| Login works but later requests say `csrf_invalid` | You are behind a proxy; set `CHASHM_BEHIND_PROXY=1` and forward `Host` + `X-Forwarded-Proto` |
| Answers arrive all at once instead of streaming | Disable proxy buffering (`proxy_buffering off` / Caddy `flush_interval -1`) |
| Receipt upload returns 413 | Raise proxy `client_max_body_size` (≥16 MB) and keep images ≤8 MB |
| `501` / "sign-in failed" from desktop app | Server URL must be the root URL (`https://chashm.example.com`, no trailing `/api`) and reachable from the client |
| Android app cannot connect on LAN | Use the server's LAN IP and allow port 8787/443 in the firewall; HTTPS still recommended |
| Container starts but admin login fails | Confirm `CHASHM_ADMIN_*` was set on **first** start, or run `create-admin`/`reset-password` with `server.manage` |

## Android and Windows builds

- **Android:** see [`android/README.md`](../android/README.md). CI builds
  `Chashm-Android.apk` (minSdk 24, Android 7.0+).
- **Windows:** see [`packaging/windows/README.md`](../packaging/windows/README.md).
  CI builds `Chashm.exe` with PyInstaller into `Chashm-Windows-x64.zip`.
- **Linux:** run `./install.sh` as before, or use the source tarball attached
  to the release.

Release builds are produced by `.github/workflows/release.yml` on version
tags (`v*`), which runs the test suite, builds the Linux archive, Windows
executable and Android APK, and attaches all of them to a GitHub release.
