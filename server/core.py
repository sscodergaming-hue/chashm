"""Core database, auth, plan and quota helpers for the Chashm backend.

Uses only the Python standard library plus Werkzeug's password hashing.
All timestamps are stored as UTC ISO-8601 strings (``YYYY-MM-DDTHH:MM:SS+00:00``)
so that lexicographic SQLite comparisons are safe.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import struct
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import quote

from werkzeug.security import check_password_hash, generate_password_hash

# ---------------------------------------------------------------------------
# constants / defaults
# ---------------------------------------------------------------------------
CURRENCY = "IRT"  # Iranian Toman
PLAN_IDS = ("free", "plus", "pro")
PAID_PLAN_IDS = ("plus", "pro")
SESSION_DAYS = 30
SESSION_DAYS_SHORT = 7
MAX_LOGIN_FAILURES = 8
LOGIN_WINDOW_MINUTES = 15
CHAT_RATE_LIMIT_PER_MINUTE = 20
DEFAULT_MAX_TOKENS = {"free": 400, "plus": 800, "pro": 1600}
DEFAULT_HISTORY_MESSAGES = {"free": 6, "plus": 12, "pro": 24}
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
CARD_DIGITS_RE = re.compile(r"^\d{16}$")
REF_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

DEFAULT_PLANS: list[dict[str, Any]] = [
    {
        "id": "free",
        "name_fa": "رایگان",
        "name_en": "Free",
        "price": 0,
        "currency": CURRENCY,
        "duration_days": 0,
        "quota": 2,
        "period": "week",
        "features_fa": "۲ جستجوی هوشمند در هفته\nتحلیل تصویر، OCR و ترجمه\nپاسخ‌های چندزبانه (۴۲ زبان)\nحریم خصوصی و پردازش امن",
        "features_en": "2 smart searches per week\nImage analysis, OCR & translation\nMultilingual answers (42 languages)\nPrivacy-first & secure processing",
        "active": 1,
        "sort": 0,
    },
    {
        "id": "plus",
        "name_fa": "پلاس ماهانه",
        "name_en": "Plus Monthly",
        "price": 149000,
        "currency": CURRENCY,
        "duration_days": 30,
        "quota": 150,
        "period": "month",
        "features_fa": "۱۵۰ جستجو در ماه\nمدل بینایی قوی‌تر\nپاسخ‌های کامل‌تر (توکن بیشتر)\nتاریخچه گفتگو طولانی‌تر\nپشتیبانی اولویت‌دار",
        "features_en": "150 searches per month\nStronger vision model\nLonger answers (higher token limit)\nLonger chat history\nPriority support",
        "active": 1,
        "sort": 1,
    },
    {
        "id": "pro",
        "name_fa": "پرو ماهانه",
        "name_en": "Pro Monthly",
        "price": 349000,
        "currency": CURRENCY,
        "duration_days": 30,
        "quota": 800,
        "period": "month",
        "features_fa": "۸۰۰ جستجو در ماه\nبهترین مدل با دقت بالاتر\nپاسخ‌های خیلی طولانی و تحلیل عمیق\nتاریخچه طولانی‌تر برای گفتگوهای پیچیده\nپشتیبانی سریع‌تر + دسترسی زودهنگام",
        "features_en": "800 searches per month\nBest higher-accuracy model\nVery long answers & deep analysis\nLonger history for complex chats\nFaster support + early access",
        "active": 1,
        "sort": 2,
    },
]

DEFAULT_SETTINGS: dict[str, str] = {
    "site_name": "چشم | Chashm",
    "card_number": "",
    "card_holder": "",
    "bank_name": "",
    "payment_note_fa": (
        "مبلغ را دقیقاً به شماره کارت بالا کارت‌به‌کارت کنید، سپس تصویر رسید، تاریخ واریز و "
        "در صورت وجود شمارهٔ پیگیری را ارسال کنید. تایید مدیر معمولاً کمتر از ۳۰ دقیقه طول می‌کشد."
    ),
    "payment_note_en": (
        "Transfer the exact amount to the card above, then upload the receipt photo, transfer date "
        "and (optionally) the tracking number. Admin approval usually takes less than 30 minutes."
    ),
    "support_contact": "",
    "registration_open": "1",
    "maintenance_mode": "0",
    "upstream_base_url": "https://api.gapgpt.ir/v1",
    "upstream_model": "",
    "upstream_model_free": "",
    "upstream_model_plus": "",
    "upstream_model_pro": "",
    "upstream_api_key": "",
    "max_tokens_free": "400",
    "max_tokens_plus": "800",
    "max_tokens_pro": "1600",
    "history_free": "6",
    "history_plus": "12",
    "history_pro": "24",
    "latest_version": "",
    "latest_version_url": "",
    "latest_version_message_fa": "",
    "latest_version_message_en": "",
    "latest_version_force": "0",
}
PUBLIC_PAYMENT_KEYS = (
    "card_number", "card_holder", "bank_name", "payment_note_fa",
    "payment_note_en", "support_contact",
)
SECRET_SETTING_KEYS = {"upstream_api_key"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    email TEXT UNIQUE COLLATE NOCASE,
    phone TEXT UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user','admin')),
    permissions TEXT,
    is_owner INTEGER NOT NULL DEFAULT 0,
    plan TEXT NOT NULL DEFAULT 'free',
    plan_started_at TEXT,
    plan_expires_at TEXT,
    disabled INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    last_login_at TEXT,
    totp_secret TEXT,
    totp_enabled INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    csrf_token TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'web',
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    ip TEXT,
    user_agent TEXT
);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);

CREATE TABLE IF NOT EXISTS plans (
    id TEXT PRIMARY KEY,
    name_fa TEXT NOT NULL,
    name_en TEXT NOT NULL,
    price INTEGER NOT NULL DEFAULT 0,
    currency TEXT NOT NULL DEFAULT 'IRT',
    duration_days INTEGER NOT NULL DEFAULT 0,
    quota INTEGER NOT NULL DEFAULT 1,
    period TEXT NOT NULL DEFAULT 'month' CHECK(period IN ('week','month')),
    features_fa TEXT NOT NULL DEFAULT '',
    features_en TEXT NOT NULL DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1,
    sort INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plan_id TEXT NOT NULL,
    plan_name TEXT NOT NULL,
    amount INTEGER NOT NULL,
    currency TEXT NOT NULL DEFAULT 'IRT',
    ref_code TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'pending_receipt',
    method TEXT NOT NULL DEFAULT 'card_to_card',
    receipt_path TEXT,
    receipt_mime TEXT,
    receipt_name TEXT,
    receipt_size INTEGER,
    transfer_date TEXT,
    tracking_code TEXT,
    user_note TEXT,
    admin_note TEXT,
    card_snapshot TEXT,
    plan_applied INTEGER NOT NULL DEFAULT 0,
    reviewed_by INTEGER,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    reviewed_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_payments_user ON payments(user_id, created_at);
CREATE INDEX IF NOT EXISTS idx_payments_status ON payments(status);

CREATE TABLE IF NOT EXISTS payment_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payment_id INTEGER NOT NULL REFERENCES payments(id) ON DELETE CASCADE,
    actor_id INTEGER,
    actor_role TEXT NOT NULL DEFAULT 'user',
    status TEXT NOT NULL,
    note TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_payment_events_payment ON payment_events(payment_id);

CREATE TABLE IF NOT EXISTS usage_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    model TEXT,
    status TEXT NOT NULL DEFAULT 'reserved',
    period_key TEXT
);
CREATE INDEX IF NOT EXISTS idx_usage_user_created ON usage_events(user_id, created_at);

CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id INTEGER,
    actor_username TEXT,
    action TEXT NOT NULL,
    target TEXT,
    detail TEXT,
    ip TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_log(created_at);

CREATE TABLE IF NOT EXISTS login_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    identifier TEXT NOT NULL,
    ip TEXT,
    success INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_login_attempts_created ON login_attempts(created_at);

CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    subject TEXT NOT NULL,
    priority TEXT NOT NULL DEFAULT 'normal' CHECK(priority IN ('low','normal','medium','critical')),
    status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','answered','closed')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    last_message_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_tickets_user ON tickets(user_id, updated_at);
CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets(status, updated_at);

CREATE TABLE IF NOT EXISTS ticket_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id INTEGER NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
    sender_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    sender_role TEXT NOT NULL DEFAULT 'user',
    message TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ticket_messages_ticket ON ticket_messages(ticket_id, id);
"""


# ---------------------------------------------------------------------------
# time helpers
# ---------------------------------------------------------------------------
def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime | None = None) -> str:
    """UTC ISO-8601 timestamp with fixed microsecond precision (safe for string comparison)."""
    return (dt or utcnow()).astimezone(timezone.utc).isoformat(timespec="microseconds")


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def week_start(dt: datetime | None = None) -> datetime:
    dt = (dt or utcnow()).astimezone(timezone.utc)
    start = dt.replace(hour=0, minute=0, second=0, microsecond=0)
    return start - timedelta(days=start.weekday())


# ---------------------------------------------------------------------------
# database helpers
# ---------------------------------------------------------------------------
def connect_db(path: str | os.PathLike) -> sqlite3.Connection:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(Path(path).parent, 0o700)
    except Exception:
        pass
    db = sqlite3.connect(str(path), timeout=15, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA busy_timeout = 15000")
    try:
        db.execute("PRAGMA journal_mode = WAL")
    except sqlite3.DatabaseError:
        pass
    return db


def _ensure_columns(db: sqlite3.Connection) -> None:
    """Add columns introduced after the first release to existing databases."""
    migrations = {
        "users": (
            ("totp_secret", "TEXT"),
            ("totp_enabled", "INTEGER NOT NULL DEFAULT 0"),
            ("phone", "TEXT"),
            ("permissions", "TEXT"),
            ("is_owner", "INTEGER NOT NULL DEFAULT 0"),
        ),
    }
    for table, columns in migrations.items():
        existing = {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}
        for name, decl in columns:
            if name not in existing:
                db.execute(f"ALTER TABLE {table} ADD COLUMN {name} {decl}")


def init_db(path: str | os.PathLike) -> None:
    db = connect_db(path)
    try:
        db.executescript(SCHEMA)
        _ensure_columns(db)
        with transaction(db, immediate=True):
            for plan in DEFAULT_PLANS:
                exists = db.execute("SELECT 1 FROM plans WHERE id = ?", (plan["id"],)).fetchone()
                if not exists:
                    db.execute(
                        """INSERT INTO plans (id, name_fa, name_en, price, currency, duration_days,
                               quota, period, features_fa, features_en, active, sort, updated_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (plan["id"], plan["name_fa"], plan["name_en"], plan["price"],
                         plan["currency"], plan["duration_days"], plan["quota"], plan["period"],
                         plan["features_fa"], plan["features_en"], plan["active"], plan["sort"],
                         iso()),
                    )
            for key, value in DEFAULT_SETTINGS.items():
                db.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, value))
    finally:
        db.close()


@contextmanager
def transaction(db: sqlite3.Connection, immediate: bool = False) -> Iterator[None]:
    """Explicit transaction for a connection opened in autocommit mode."""
    db.execute("BEGIN IMMEDIATE" if immediate else "BEGIN")
    try:
        yield
    except Exception:
        db.execute("ROLLBACK")
        raise
    else:
        db.execute("COMMIT")


# ---------------------------------------------------------------------------
# settings
# ---------------------------------------------------------------------------
def get_settings(db: sqlite3.Connection, include_secret: bool = False) -> dict[str, str]:
    data = {k: v for k, v in DEFAULT_SETTINGS.items() if include_secret or k not in SECRET_SETTING_KEYS}
    for row in db.execute("SELECT key, value FROM settings"):
        if not include_secret and row["key"] in SECRET_SETTING_KEYS:
            continue
        data[row["key"]] = row["value"]
    return data


def set_settings(db: sqlite3.Connection, values: dict[str, str]) -> None:
    with transaction(db, immediate=True):
        for key, value in values.items():
            db.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, str(value)),
            )


def payment_info_public(settings: dict[str, str]) -> dict[str, Any]:
    info = {k: settings.get(k, "") for k in PUBLIC_PAYMENT_KEYS}
    info["configured"] = bool(
        re.sub(r"[\s-]", "", info.get("card_number", "")).isdigit()
        and len(re.sub(r"[\s-]", "", info.get("card_number", ""))) == 16
        and info.get("card_holder", "").strip()
        and info.get("bank_name", "").strip()
    )
    info["currency"] = CURRENCY
    return info


def _env_or_setting(env_name: str, settings: dict[str, str], key: str, default: str = "") -> str:
    env_value = os.environ.get(env_name)
    if env_value is not None and env_value.strip():
        return env_value.strip()
    return str(settings.get(key) or default or "").strip()


def _int_setting(settings: dict[str, str], key: str, default: int, low: int, high: int) -> int:
    try:
        value = int(str(settings.get(key, default)).strip())
    except Exception:
        value = default
    return max(low, min(high, value))


def upstream_config(db: sqlite3.Connection) -> dict[str, Any]:
    """Resolve upstream credentials and per-plan AI limits.

    Environment variables win over database settings. Plan-specific models are
    intentionally allowed to be empty so the default ``model`` is used instead.
    """
    s = get_settings(db, include_secret=True)
    cfg: dict[str, Any] = {
        "api_key": _env_or_setting("CHASHM_UPSTREAM_API_KEY", s, "upstream_api_key"),
        "base_url": _env_or_setting("CHASHM_UPSTREAM_BASE_URL", s, "upstream_base_url"),
        "model": _env_or_setting("CHASHM_UPSTREAM_MODEL", s, "upstream_model"),
        "model_free": _env_or_setting("CHASHM_UPSTREAM_MODEL_FREE", s, "upstream_model_free"),
        "model_plus": _env_or_setting("CHASHM_UPSTREAM_MODEL_PLUS", s, "upstream_model_plus"),
        "model_pro": _env_or_setting("CHASHM_UPSTREAM_MODEL_PRO", s, "upstream_model_pro"),
    }
    for plan_id in PLAN_IDS:
        cfg[f"max_tokens_{plan_id}"] = _int_setting(
            s, f"max_tokens_{plan_id}", DEFAULT_MAX_TOKENS[plan_id], 64, 8192
        )
        cfg[f"history_{plan_id}"] = _int_setting(
            s, f"history_{plan_id}", DEFAULT_HISTORY_MESSAGES[plan_id], 2, 64
        )
    return cfg


def model_for_plan(cfg: dict[str, Any], plan_id: str) -> str:
    key = {"free": "model_free", "plus": "model_plus", "pro": "model_pro"}.get(plan_id, "model_free")
    return str(cfg.get(key) or cfg.get("model") or "").strip()


def max_tokens_for_plan(cfg: dict[str, Any], plan_id: str) -> int:
    key = f"max_tokens_{plan_id if plan_id in PLAN_IDS else 'free'}"
    try:
        value = int(cfg.get(key, DEFAULT_MAX_TOKENS.get(plan_id, 400)))
    except Exception:
        value = 400
    return max(64, min(8192, value))


def history_for_plan(cfg: dict[str, Any], plan_id: str) -> int:
    key = f"history_{plan_id if plan_id in PLAN_IDS else 'free'}"
    try:
        value = int(cfg.get(key, DEFAULT_HISTORY_MESSAGES.get(plan_id, 6)))
    except Exception:
        value = 6
    return max(2, min(64, value))


# ---------------------------------------------------------------------------
# TOTP (RFC 6238, SHA-1, 30s steps, 6 digits) — stdlib only
# ---------------------------------------------------------------------------
def totp_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def _totp_key(secret: str) -> bytes:
    clean = re.sub(r"[\s-]", "", str(secret or "")).upper()
    padding = "=" * ((8 - len(clean) % 8) % 8)
    return base64.b32decode(clean + padding, casefold=True)


def totp_code(secret: str, at: float | None = None, step: int = 30, digits: int = 6) -> str:
    key = _totp_key(secret)
    counter = int((time.time() if at is None else at) // step)
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    number = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(number % (10 ** digits)).zfill(digits)


def verify_totp(secret: str, code: Any, window: int = 1, at: float | None = None) -> bool:
    if not isinstance(code, str):
        return False
    clean = re.sub(r"\s", "", code)
    if not re.fullmatch(r"\d{6}", clean):
        return False
    try:
        key = _totp_key(secret)
    except Exception:
        return False
    now = time.time() if at is None else at
    for offset in range(-window, window + 1):
        try:
            candidate = totp_code(secret, at=now + offset * 30)
        except Exception:
            return False
        if hmac.compare_digest(candidate, clean):
            return True
    return False


def totp_uri(secret: str, account: str, issuer: str = "Chashm") -> str:
    label = quote(f"{issuer}:{account}", safe="")
    params = (
        f"secret={quote(str(secret), safe='')}"
        f"&issuer={quote(issuer, safe='')}"
        "&algorithm=SHA1&digits=6&period=30"
    )
    return f"otpauth://totp/{label}?{params}"


def csv_safe(value: Any) -> str:
    """Neutralize spreadsheet formula injection in exported CSV cells."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


# ---------------------------------------------------------------------------
# passwords / users / sessions
# ---------------------------------------------------------------------------
def hash_password(password: str) -> str:
    return generate_password_hash(password, method="scrypt")


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return check_password_hash(password_hash, password)
    except Exception:
        return False


def password_problem(password: Any) -> str | None:
    if not isinstance(password, str):
        return "password_invalid"
    if len(password) < 8 or len(password) > 128:
        return "password_length"
    if (
        not re.search(r"[A-Z]", password)
        or not re.search(r"[a-z]", password)
        or not re.search(r"\d", password)
    ):
        return "password_weak"
    return None


def username_problem(username: Any) -> str | None:
    if not isinstance(username, str) or not USERNAME_RE.match(username.strip()):
        return "username_invalid"
    return None


def email_problem(email: Any, required: bool = False) -> str | None:
    if email is None or (isinstance(email, str) and not email.strip()):
        return "email_required" if required else None
    if not isinstance(email, str) or len(email.strip()) > 254 or not EMAIL_RE.match(email.strip()):
        return "email_invalid"
    return None


PHONE_RE = re.compile(r'^(?:\+98|0098|0)?9\d{9}$')


def normalize_phone(phone: Any) -> str:
    if not isinstance(phone, str):
        return ""
    digits = re.sub(r'[\s\-()]+', '', phone.strip())
    if digits.startswith('+98'):
        digits = '0' + digits[3:]
    elif digits.startswith('0098'):
        digits = '0' + digits[4:]
    if digits.startswith('98') and len(digits) == 12:
        digits = '0' + digits[2:]
    return digits


def phone_problem(phone: Any, required: bool = False) -> str | None:
    if phone is None or (isinstance(phone, str) and not phone.strip()):
        return "phone_required" if required else None
    norm = normalize_phone(phone)
    if not PHONE_RE.match(norm):
        return "phone_invalid"
    return None


def _row_get(row: sqlite3.Row | dict, key: str, default: Any = None) -> Any:
    try:
        return row[key]
    except (KeyError, IndexError):
        return default


def public_user(row: sqlite3.Row | dict) -> dict[str, Any]:
    perms_raw = _row_get(row, "permissions", None)
    perms = None
    if isinstance(perms_raw, str) and perms_raw.strip():
        try:
            perms = json.loads(perms_raw)
        except Exception:
            perms = None
    return {
        "id": row["id"],
        "username": row["username"],
        "email": row["email"] or "",
        "phone": _row_get(row, "phone", "") or "",
        "role": row["role"],
        "is_owner": bool(_row_get(row, "is_owner", 0)),
        "permissions": perms,
        "plan": row["plan"],
        "plan_started_at": row["plan_started_at"],
        "plan_expires_at": row["plan_expires_at"],
        "disabled": bool(row["disabled"]),
        "created_at": row["created_at"],
        "last_login_at": row["last_login_at"],
        "totp_enabled": bool(_row_get(row, "totp_enabled", 0)),
    }


def create_user(
    db: sqlite3.Connection,
    username: str,
    password: str,
    email: str | None = None,
    role: str = "user",
    phone: str | None = None,
    is_owner: bool = False,
    permissions: list[str] | None = None,
) -> sqlite3.Row:
    now = iso()
    username = username.strip()
    email = (email or "").strip().lower() or None
    phone_norm = normalize_phone(phone) if phone else None
    if phone_norm == "":
        phone_norm = None
    perms = json.dumps(permissions) if permissions else None
    with transaction(db, immediate=True):
        cur = db.execute(
            "INSERT INTO users (username, email, phone, password_hash, role, is_owner, permissions, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (username, email, phone_norm, hash_password(password), role, 1 if is_owner else 0, perms, now),
        )
        user_id = cur.lastrowid
    return db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def find_user_by_identifier(db: sqlite3.Connection, identifier: str) -> sqlite3.Row | None:
    ident = (identifier or "").strip()
    if not ident:
        return None
    row = db.execute("SELECT * FROM users WHERE username = ? COLLATE NOCASE", (ident,)).fetchone()
    if row:
        return row
    if "@" in ident:
        return db.execute("SELECT * FROM users WHERE email = ? COLLATE NOCASE", (ident.lower(),)).fetchone()
    # phone lookup
    phone_norm = normalize_phone(ident)
    if phone_norm:
        row = db.execute("SELECT * FROM users WHERE phone = ?", (phone_norm,)).fetchone()
        if row:
            return row
    return None


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(
    db: sqlite3.Connection,
    user_id: int,
    kind: str = "web",
    remember: bool = False,
    ip: str = "",
    user_agent: str = "",
) -> tuple[str, str]:
    """Create a session and return ``(raw_token, csrf_token)``. Only hashes are stored."""
    raw = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(24)
    now = utcnow()
    days = SESSION_DAYS if remember else SESSION_DAYS_SHORT
    with transaction(db, immediate=True):
        db.execute(
            """INSERT INTO sessions (user_id, token_hash, csrf_token, kind, created_at,
                   expires_at, last_seen_at, ip, user_agent)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, _token_hash(raw), csrf, kind, iso(now),
             iso(now + timedelta(days=days)), iso(now), (ip or "")[:64], (user_agent or "")[:256]),
        )
    return raw, csrf


def session_for_token(db: sqlite3.Connection, raw_token: str) -> sqlite3.Row | None:
    if not raw_token or len(raw_token) > 200:
        return None
    row = db.execute(
        "SELECT * FROM sessions WHERE token_hash = ?", (_token_hash(raw_token),)
    ).fetchone()
    if row is None:
        return None
    expires = parse_iso(row["expires_at"])
    if expires is None or expires <= utcnow():
        try:
            with transaction(db, immediate=True):
                db.execute("DELETE FROM sessions WHERE id = ?", (row["id"],))
        except Exception:
            pass
        return None
    return row


def delete_session(db: sqlite3.Connection, session_id: int) -> None:
    with transaction(db, immediate=True):
        db.execute("DELETE FROM sessions WHERE id = ?", (session_id,))


def delete_other_sessions(db: sqlite3.Connection, user_id: int, keep_session_id: int) -> int:
    with transaction(db, immediate=True):
        cur = db.execute(
            "DELETE FROM sessions WHERE user_id = ? AND id != ?", (user_id, keep_session_id)
        )
        return cur.rowcount


def purge_expired_sessions(db: sqlite3.Connection) -> None:
    try:
        with transaction(db, immediate=True):
            db.execute("DELETE FROM sessions WHERE expires_at <= ?", (iso(),))
    except Exception:
        pass


# ---------------------------------------------------------------------------
# plans / quota
# ---------------------------------------------------------------------------
def list_plans(db: sqlite3.Connection, only_active: bool = False) -> list[dict[str, Any]]:
    sql = "SELECT * FROM plans"
    if only_active:
        sql += " WHERE active = 1"
    sql += " ORDER BY sort ASC, price ASC"
    out = []
    for row in db.execute(sql):
        item = dict(row)
        item["active"] = bool(item["active"])
        out.append(item)
    return out


def get_plan(db: sqlite3.Connection, plan_id: str) -> sqlite3.Row | None:
    return db.execute("SELECT * FROM plans WHERE id = ?", (plan_id,)).fetchone()


def effective_plan_row(db: sqlite3.Connection, user: sqlite3.Row | dict, now: datetime | None = None) -> sqlite3.Row:
    now = now or utcnow()
    plan_id = user["plan"] if user["plan"] in PLAN_IDS else "free"
    expires = parse_iso(user["plan_expires_at"]) if user["plan_expires_at"] else None
    if plan_id in PAID_PLAN_IDS and expires is not None and expires > now:
        row = get_plan(db, plan_id)
        if row is not None:
            return row
    return get_plan(db, "free")  # free plan always exists


def quota_state(db: sqlite3.Connection, user: sqlite3.Row | dict, now: datetime | None = None) -> dict[str, Any]:
    now = now or utcnow()
    plan = effective_plan_row(db, user, now)
    if plan["period"] == "week":
        start = week_start(now)
        end = start + timedelta(days=7)
        period_key = "W:" + start.strftime("%G-W%V")
    else:
        started = parse_iso(user["plan_started_at"]) if user["plan_started_at"] else None
        if started is None or started > now:
            started = now
        start = started
        end = start + timedelta(days=30)
        period_key = "M:" + start.strftime("%Y-%m-%dT%H:%M")
    used = db.execute(
        "SELECT COUNT(*) AS c FROM usage_events WHERE user_id = ? AND created_at >= ? AND status != 'refunded'",
        (user["id"], iso(start)),
    ).fetchone()["c"]
    limit = int(plan["quota"])
    expires = parse_iso(user["plan_expires_at"]) if user["plan_expires_at"] else None
    return {
        "plan_id": plan["id"],
        "plan_name_fa": plan["name_fa"],
        "plan_name_en": plan["name_en"],
        "quota_limit": limit,
        "quota_used": int(used),
        "quota_remaining": max(0, limit - int(used)),
        "period": plan["period"],
        "period_key": period_key,
        "period_start": iso(start),
        "period_end": iso(end),
        "plan_expires_at": user["plan_expires_at"] if plan["id"] in PAID_PLAN_IDS else None,
        "paid": plan["id"] in PAID_PLAN_IDS,
        "active": True,
    }


def normalize_plan_for_user(db: sqlite3.Connection, user_id: int, plan_id: str, now: datetime | None = None) -> None:
    """Set a user's plan directly (used by admin tooling). Caller owns the transaction."""
    now = now or utcnow()
    plan = get_plan(db, plan_id)
    if plan is None or plan_id not in PLAN_IDS:
        raise ValueError("plan_invalid")
    if plan_id == "free":
        db.execute(
            "UPDATE users SET plan = 'free', plan_started_at = NULL, plan_expires_at = NULL WHERE id = ?",
            (user_id,),
        )
    else:
        days = int(plan["duration_days"] or 30)
        db.execute(
            "UPDATE users SET plan = ?, plan_started_at = ?, plan_expires_at = ? WHERE id = ?",
            (plan_id, iso(now), iso(now + timedelta(days=days)), user_id),
        )


def apply_plan_payment(db: sqlite3.Connection, payment: sqlite3.Row | dict, now: datetime | None = None) -> str:
    """Apply a paid invoice to its user. Must be called inside an open transaction.

    Returns the new expiry timestamp. Idempotent guard is handled by the caller via ``plan_applied``.
    """
    now = now or utcnow()
    plan = get_plan(db, payment["plan_id"])
    if plan is None or payment["plan_id"] not in PAID_PLAN_IDS:
        raise ValueError("plan_invalid")
    user = db.execute("SELECT * FROM users WHERE id = ?", (payment["user_id"],)).fetchone()
    if user is None:
        raise ValueError("user_missing")
    days = int(plan["duration_days"] or 30)
    old_expires = parse_iso(user["plan_expires_at"]) if user["plan_expires_at"] else None
    if user["plan"] == payment["plan_id"] and old_expires is not None and old_expires > now:
        new_expiry = old_expires + timedelta(days=days)
    else:
        new_expiry = now + timedelta(days=days)
    db.execute(
        "UPDATE users SET plan = ?, plan_started_at = ?, plan_expires_at = ? WHERE id = ?",
        (payment["plan_id"], iso(now), iso(new_expiry), payment["user_id"]),
    )
    return iso(new_expiry)


# ---------------------------------------------------------------------------
# payments helpers
# ---------------------------------------------------------------------------
def new_ref_code() -> str:
    return "CH-" + "".join(secrets.choice(REF_ALPHABET) for _ in range(6))


def add_payment_event(
    db: sqlite3.Connection,
    payment_id: int,
    status: str,
    actor_id: int | None,
    actor_role: str,
    note: str = "",
    now: datetime | None = None,
) -> None:
    db.execute(
        "INSERT INTO payment_events (payment_id, actor_id, actor_role, status, note, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (payment_id, actor_id, actor_role, status, (note or "")[:500], iso(now)),
    )


def add_audit(
    db: sqlite3.Connection,
    actor: sqlite3.Row | dict | None,
    action: str,
    target: str = "",
    detail: str = "",
    ip: str = "",
) -> None:
    db.execute(
        "INSERT INTO audit_log (actor_id, actor_username, action, target, detail, ip, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            actor["id"] if actor is not None else None,
            actor["username"] if actor is not None else "system",
            action[:80], target[:120], detail[:1000], (ip or "")[:64], iso(),
        ),
    )


def payment_for_user(payment: sqlite3.Row, settings: dict[str, str] | None = None) -> dict[str, Any]:
    """Serialize a payment row for its owner (no server filesystem details)."""
    card = {}
    try:
        card = json.loads(payment["card_snapshot"] or "{}")
    except Exception:
        card = {}
    return {
        "id": payment["id"],
        "plan_id": payment["plan_id"],
        "plan_name": payment["plan_name"],
        "amount": payment["amount"],
        "currency": payment["currency"],
        "ref_code": payment["ref_code"],
        "status": payment["status"],
        "method": payment["method"],
        "has_receipt": bool(payment["receipt_path"]),
        "transfer_date": payment["transfer_date"] or "",
        "tracking_code": payment["tracking_code"] or "",
        "user_note": payment["user_note"] or "",
        "admin_note": payment["admin_note"] or "",
        "plan_applied": bool(payment["plan_applied"]),
        "created_at": payment["created_at"],
        "updated_at": payment["updated_at"],
        "reviewed_at": payment["reviewed_at"],
        "card": card,
    }


def payment_for_admin(payment: sqlite3.Row) -> dict[str, Any]:
    data = payment_for_user(payment)
    data.update({
        "user_id": payment["user_id"],
        "receipt_name": payment["receipt_name"] or "",
        "receipt_mime": payment["receipt_mime"] or "",
        "receipt_size": payment["receipt_size"] or 0,
        "reviewed_by": payment["reviewed_by"],
    })
    return data
