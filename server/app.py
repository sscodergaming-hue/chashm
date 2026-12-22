"""Chashm v2 backend — Flask application (API-only).

Endpoints are grouped into:
  * auth & account       /api/auth/*, /api/me
  * plans & payments     /api/plans, /api/payments/*, /api/payment-info
  * AI proxy with quota  /api/chat
  * admin panel          /api/admin/*

The desktop app is the client. Run locally:  python3 -m server.app
(or use gunicorn: server.app:app)
"""
from __future__ import annotations

import csv
import hmac
import io
import json
import logging
import os
import re
import secrets
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from flask import (Flask, Response, current_app, g, jsonify, redirect, request,
                   send_from_directory, stream_with_context)
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from . import core
from .upstream import (MessageError, error_detail, is_image_unsupported_error, list_upstream_models,
                       open_upstream, probe_upstream, sanitize_messages, trim_history, valid_upstream_url)

try:  # Pillow is only needed for receipt processing
    from PIL import Image, ImageOps, UnidentifiedImageError
except Exception:  # pragma: no cover - surfaced as a clear error at upload time
    Image = None  # type: ignore

log = logging.getLogger("chashm")

COOKIE_NAME = "chashm_session"
MAX_RECEIPT_BYTES = 8 * 1024 * 1024
MAX_REQUEST_BYTES = 16 * 1024 * 1024
PAYMENT_STATUSES = ("pending_receipt", "pending_review", "approved", "rejected", "cancelled")
_IP_HEADER = "X-Forwarded-For"

# A dummy hash keeps login timing similar when the account does not exist.
_DUMMY_HASH = core.hash_password("chashm-dummy-password-987654321")


# ---------------------------------------------------------------------------
# errors
# ---------------------------------------------------------------------------
class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, **extra: Any):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.extra = extra


def fail(status: int, code: str, message: str, **extra: Any) -> None:
    raise ApiError(status, code, message, **extra)


# ---------------------------------------------------------------------------
# app factory
# ---------------------------------------------------------------------------
def create_app(config: dict[str, Any] | None = None) -> Flask:
    base_dir = Path(__file__).resolve().parent
    app = Flask(__name__, static_folder=str(base_dir / "static"), static_url_path="/static")
    data_dir = Path(os.environ.get("CHASHM_DATA_DIR") or (base_dir / "data"))
    cfg = {
        "DB_PATH": os.environ.get("CHASHM_DB") or str(data_dir / "chashm.db"),
        "UPLOAD_DIR": os.environ.get("CHASHM_UPLOADS") or str(data_dir / "receipts"),
        "COOKIE_SECURE": "auto",
        "BEHIND_PROXY": os.environ.get("CHASHM_BEHIND_PROXY", "").lower() in ("1", "true", "yes"),
        "MAX_CONTENT_LENGTH": MAX_REQUEST_BYTES,
        "JSON_AS_ASCII": False,
    }
    if config:
        cfg.update(config)
    app.config.update(cfg)

    if app.config.get("BEHIND_PROXY"):
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    Path(app.config["DB_PATH"]).parent.mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_DIR"]).mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(Path(app.config["UPLOAD_DIR"]), 0o700)
    except Exception:
        pass
    core.init_db(app.config["DB_PATH"])

    # ------------------------------------------------------------------ db
    def db() -> sqlite3.Connection:
        if "db" not in g:
            g.db = core.connect_db(current_app.config["DB_PATH"])
        return g.db

    @app.teardown_appcontext
    def _close_db(_exc):
        conn = g.pop("db", None)
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass

    def client_ip() -> str:
        return (request.remote_addr or "")[:64]

    def cookie_secure() -> bool:
        val = current_app.config.get("COOKIE_SECURE", "auto")
        if isinstance(val, bool):
            return val
        if str(val).lower() in ("1", "true", "yes"):
            return True
        if str(val).lower() in ("0", "false", "no"):
            return False
        return request.is_secure

    def upload_dir() -> Path:
        p = Path(current_app.config["UPLOAD_DIR"])
        p.mkdir(parents=True, exist_ok=True)
        return p

    # -------------------------------------------------------------- auth core
    def auth(optional: bool = False, admin: bool = False):
        """Authenticate via Bearer token (native clients) or cookie (web)."""
        raw_token = ""
        via_cookie = False
        header = request.headers.get("Authorization", "")
        if header.lower().startswith("bearer "):
            raw_token = header[7:].strip()
        if not raw_token:
            cookie = request.cookies.get(COOKIE_NAME, "")
            if cookie:
                raw_token = cookie
                via_cookie = True
        if not raw_token:
            if optional:
                return None, None, False
            fail(401, "not_authenticated", "Authentication required.")
        conn = db()
        session = core.session_for_token(conn, raw_token)
        if session is None:
            if optional:
                return None, None, False
            fail(401, "session_expired", "Your session has expired. Please sign in again.")
        user = conn.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
        if user is None:
            core.delete_session(conn, session["id"])
            if optional:
                return None, None, False
            fail(401, "session_expired", "Your session has expired. Please sign in again.")
        if user["disabled"]:
            fail(403, "account_disabled", "This account has been disabled. Contact support.")
        if via_cookie and session["kind"] == "web" and request.method not in ("GET", "HEAD", "OPTIONS"):
            csrf = request.headers.get("X-CSRF-Token", "")
            if not csrf or not hmac.compare_digest(csrf, session["csrf_token"]):
                fail(403, "csrf_invalid", "Invalid or missing CSRF token.")
        if admin and user["role"] != "admin":
            fail(403, "admin_required", "Administrator access is required.")
        if not admin and user["role"] != "admin":
            settings = core.get_settings(conn)
            if str(settings.get("maintenance_mode", "0")) == "1":
                fail(503, "maintenance_mode", "Service is temporarily under maintenance. Please try again later.")
        last_seen = core.parse_iso(session["last_seen_at"])
        if last_seen is None or (core.utcnow() - last_seen).total_seconds() > 60:
            try:
                with core.transaction(conn, immediate=True):
                    conn.execute("UPDATE sessions SET last_seen_at = ? WHERE id = ?",
                                 (core.iso(), session["id"]))
            except Exception:
                pass
        return user, session, via_cookie

    def me_payload(conn: sqlite3.Connection, user: sqlite3.Row, session: sqlite3.Row) -> dict[str, Any]:
        quota = core.quota_state(conn, user)
        profile = core.public_user(user)
        if quota["paid"]:
            profile["plan"] = quota["plan_id"]
            profile["plan_expires_at"] = quota["plan_expires_at"]
        else:
            profile["plan"] = "free"
            profile["plan_started_at"] = None
            profile["plan_expires_at"] = None
        return {
            "user": profile,
            "quota": quota,
            "isAdmin": user["role"] == "admin",
            "csrfToken": session["csrf_token"],
            "sessionKind": session["kind"],
            "totpEnabled": bool(user["totp_enabled"]),
        }

    def set_session_cookie(resp: Response, raw_token: str, remember: bool) -> Response:
        resp.set_cookie(
            COOKIE_NAME, raw_token,
            max_age=(core.SESSION_DAYS if remember else core.SESSION_DAYS_SHORT) * 86400,
            httponly=True, samesite="Lax", secure=cookie_secure(), path="/",
        )
        return resp

    def check_login_rate(conn: sqlite3.Connection, identifier: str, ip: str) -> None:
        since = core.iso(core.utcnow() - timedelta(minutes=core.LOGIN_WINDOW_MINUTES))
        ident = identifier.strip().lower()
        row = conn.execute(
            "SELECT COUNT(*) AS c FROM login_attempts WHERE success = 0 AND created_at >= ? "
            "AND (identifier = ? OR ip = ?)", (since, ident, ip),
        ).fetchone()
        ip_row = conn.execute(
            "SELECT COUNT(*) AS c FROM login_attempts WHERE success = 0 AND created_at >= ? AND ip = ?",
            (since, ip),
        ).fetchone()
        if row["c"] >= core.MAX_LOGIN_FAILURES or ip_row["c"] >= 30:
            fail(429, "too_many_attempts",
                 "Too many failed sign-in attempts. Please wait a few minutes and try again.",
                 retry_after=core.LOGIN_WINDOW_MINUTES * 60)

    def record_login(conn: sqlite3.Connection, identifier: str, ip: str, success: bool) -> None:
        try:
            with core.transaction(conn, immediate=True):
                conn.execute(
                    "INSERT INTO login_attempts (identifier, ip, success, created_at) VALUES (?, ?, ?, ?)",
                    (identifier.strip().lower()[:254], ip, 1 if success else 0, core.iso()),
                )
                # Opportunistic cleanup of old rows.
                conn.execute(
                    "DELETE FROM login_attempts WHERE created_at < ?",
                    (core.iso(core.utcnow() - timedelta(days=2)),),
                )
        except Exception:
            log.exception("could not record login attempt")

    def fail_password_problem(problem: str) -> None:
        if problem == "password_length":
            fail(400, "password_length", "Password must be between 8 and 128 characters.")
        if problem == "password_invalid":
            fail(400, "password_invalid", "Password is invalid.")
        fail(400, "password_weak",
             "Password must contain uppercase and lowercase letters and at least one digit.")

    def verify_credentials(conn: sqlite3.Connection, identifier: Any, password: Any,
                           totp: Any = "") -> sqlite3.Row:
        ident = identifier.strip() if isinstance(identifier, str) else ""
        if not ident or not isinstance(password, str) or len(password) > 512:
            fail(400, "credentials_required", "Username/email and password are required.")
        ip = client_ip()
        check_login_rate(conn, ident, ip)
        user = core.find_user_by_identifier(conn, ident)
        if user is None:
            core.verify_password(_DUMMY_HASH, password)
            record_login(conn, ident, ip, False)
            fail(401, "invalid_credentials", "Incorrect username/email or password.")
        if not core.verify_password(user["password_hash"], password):
            record_login(conn, ident, ip, False)
            fail(401, "invalid_credentials", "Incorrect username/email or password.")
        if user["disabled"]:
            record_login(conn, ident, ip, False)
            fail(403, "account_disabled", "This account has been disabled. Contact support.")
        if user["totp_enabled"]:
            if not isinstance(totp, str) or not totp.strip():
                fail(401, "totp_required", "Enter the 6-digit code from your authenticator app.")
            if not core.verify_totp(user["totp_secret"] or "", totp):
                record_login(conn, ident, ip, False)
                fail(401, "totp_invalid", "The two-factor authentication code is invalid.")
        record_login(conn, ident, ip, True)
        with core.transaction(conn, immediate=True):
            conn.execute("UPDATE users SET last_login_at = ? WHERE id = ?", (core.iso(), user["id"]))
        return conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()

    def json_body() -> dict[str, Any]:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            fail(400, "invalid_json", "Request body must be a JSON object.")
        return data

    # ------------------------------------------------------------ error handlers
    @app.errorhandler(ApiError)
    def _api_error(err: ApiError):
        body = {"error": err.message, "code": err.code}
        body.update(err.extra)
        resp = jsonify(body)
        resp.status_code = err.status
        if err.status == 429:
            resp.headers["Retry-After"] = str(int(err.extra.get("retry_after", 60)))
        return resp

    @app.errorhandler(404)
    def _not_found(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Not found.", "code": "not_found"}), 404
        return _serve_page("index.html", 404)

    @app.errorhandler(405)
    def _method_not_allowed(_err):
        return jsonify({"error": "Method not allowed.", "code": "method_not_allowed"}), 405

    @app.errorhandler(413)
    def _too_large(_err):
        return jsonify({"error": "Request is too large.", "code": "request_too_large"}), 413

    @app.errorhandler(Exception)
    def _unexpected(err):
        if isinstance(err, HTTPException):
            return err
        log.exception("unhandled error on %s %s", request.method, request.path)
        if request.path.startswith("/api/"):
            return jsonify({"error": "Internal server error.", "code": "server_error"}), 500
        return "Internal server error", 500

    # ------------------------------------------------------------- security headers
    @app.after_request
    def _headers(resp: Response):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "no-referrer")
        resp.headers.setdefault("Permissions-Policy", "camera=(self), microphone=(), geolocation=()")
        resp.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        resp.headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
        resp.headers.setdefault("X-Permitted-Cross-Domain-Policies", "none")
        resp.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; connect-src 'self'; font-src 'self'; worker-src 'self'; "
            "manifest-src 'self'; media-src 'self' blob:; frame-ancestors 'none'; base-uri 'self'; "
            "form-action 'self'",
        )
        if request.is_secure:
            resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        if request.path.startswith("/api/"):
            resp.headers.setdefault("Cache-Control", "no-store")
        return resp

    # ======================================================================
    # public + static (web panel for Android/WebView + API)
    # ======================================================================
    static_dir = base_dir / "static"

    def _is_client_request() -> bool:
        ua = str(request.user_agent.string or "")
        if "ChashmAndroid/" in ua or "ChashmDesktop/" in ua:
            return True
        # QtWebEngine (desktop embedded panel) is allowed.
        if "QtWebEngine/" in ua:
            return True
        # Explicit client hint (used by embedded clients / tests when needed).
        if request.headers.get("X-Chashm-Client") == "1":
            return True
        return False

    def _serve_page(name: str, status: int = 200):
        resp = send_from_directory(static_dir, name, mimetype="text/html")
        resp.headers["Cache-Control"] = "no-cache"
        resp.status_code = status
        return resp

    @app.get("/")
    def page_index():
        # Embedded clients should land in the app panel, not the public download page.
        if _is_client_request():
            return redirect("/app", code=302)
        return _serve_page("index.html")

    @app.get("/app")
    def page_app():
        if not _is_client_request():
            return redirect("/", code=302)
        return _serve_page("app.html")

    @app.get("/admin")
    def page_admin():
        if not _is_client_request():
            return redirect("/", code=302)
        return _serve_page("admin.html")

    @app.get("/manifest.webmanifest")
    def manifest():
        resp = send_from_directory(static_dir, "manifest.webmanifest", mimetype="application/manifest+json")
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    @app.get("/sw.js")
    def service_worker():
        resp = send_from_directory(static_dir, "sw.js", mimetype="text/javascript")
        resp.headers["Cache-Control"] = "no-cache"
        resp.headers["Service-Worker-Allowed"] = "/"
        return resp

    @app.get("/favicon.ico")
    def favicon():
        icon = static_dir / "icons" / "favicon.ico"
        if icon.exists():
            return send_from_directory(icon.parent, icon.name, mimetype="image/x-icon")
        return redirect("/static/icons/icon-192.png")

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "chashm", "version": "2.4.1"})

    @app.get("/api/app-update")
    def app_update():
        conn = db()
        s = core.get_settings(conn)
        return jsonify({
            "latest_version": (s.get("latest_version") or "").strip(),
            "url": (s.get("latest_version_url") or "").strip(),
            "message_fa": (s.get("latest_version_message_fa") or "").strip(),
            "message_en": (s.get("latest_version_message_en") or "").strip(),
            "force": str(s.get("latest_version_force", "0")) == "1",
        })

    @app.get("/api/plans")
    def plans_public():
        conn = db()
        plans = core.list_plans(conn, only_active=True)
        return jsonify({"plans": plans, "currency": core.CURRENCY})

    # ======================================================================
    # auth endpoints
    # ======================================================================
    @app.post("/api/auth/register")
    def auth_register():
        conn = db()
        settings = core.get_settings(conn)
        if str(settings.get("registration_open", "1")) != "1":
            fail(403, "registration_closed", "Registration is currently closed.")
        data = json_body()
        username = data.get("username")
        problem = core.username_problem(username)
        if problem:
            fail(400, problem, "Username must be 3–32 characters: letters, digits, dot, dash or underscore.")
        username = username.strip()
        problem = core.password_problem(data.get("password"))
        if problem:
            fail_password_problem(problem)
        problem = core.email_problem(data.get("email"), required=False)
        if problem:
            fail(400, problem, "Please enter a valid email address.")
        email = (data.get("email") or "").strip().lower() or None
        problem = core.phone_problem(data.get("phone"), required=True)
        if problem:
            fail(400, problem, "Please enter a valid mobile number.")
        phone = core.normalize_phone(data.get("phone"))
        native_client = data.get("client") == "native"

        ip = client_ip()
        # Limit registrations per IP to 10 per hour.
        hour_ago = core.iso(core.utcnow() - timedelta(hours=1))
        recent = conn.execute(
            "SELECT COUNT(*) AS c FROM login_attempts WHERE identifier = ? AND created_at >= ?",
            (f"register:{ip}", hour_ago),
        ).fetchone()["c"]
        if recent >= 10:
            fail(429, "too_many_attempts", "Too many registration attempts. Try again later.")

        try:
            user = core.create_user(conn, username, data["password"], email=email, phone=phone)
        except sqlite3.IntegrityError:
            existing = conn.execute("SELECT id FROM users WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
            if existing:
                fail(409, "username_taken", "This username is already taken.")
            existing = conn.execute("SELECT id FROM users WHERE email = ? COLLATE NOCASE", (email,)).fetchone() if email else None
            if existing:
                fail(409, "email_taken", "This email is already registered.")
            existing = conn.execute("SELECT id FROM users WHERE phone = ?", (phone,)).fetchone()
            if existing:
                fail(409, "phone_taken", "This mobile number is already registered.")
            fail(409, "conflict", "This account already exists.")
        with core.transaction(conn, immediate=True):
            conn.execute(
                "INSERT INTO login_attempts (identifier, ip, success, created_at) VALUES (?, ?, 1, ?)",
                (f"register:{ip}", ip, core.iso()),
            )
            core.add_audit(conn, user, "user.register", target=f"user:{user['id']}", ip=ip)

        if native_client:
            raw, _csrf = core.create_session(conn, user["id"], kind="native", remember=True, ip=ip,
                                             user_agent=request.headers.get("User-Agent", ""))
            session = core.session_for_token(conn, raw)
            payload = me_payload(conn, user, session)
            payload["token"] = raw
            return jsonify(payload), 201

        raw, _csrf = core.create_session(conn, user["id"], kind="web", remember=False, ip=ip,
                                         user_agent=request.headers.get("User-Agent", ""))
        session = core.session_for_token(conn, raw)
        resp = jsonify(me_payload(conn, user, session))
        resp.status_code = 201
        return set_session_cookie(resp, raw, remember=False)

    @app.post("/api/auth/login")
    def auth_login():
        conn = db()
        data = json_body()
        remember = bool(data.get("remember"))
        user = verify_credentials(conn, data.get("identifier"), data.get("password"), data.get("totp"))
        raw, _csrf = core.create_session(
            conn, user["id"], kind="web", remember=remember, ip=client_ip(),
            user_agent=request.headers.get("User-Agent", ""),
        )
        session = core.session_for_token(conn, raw)
        try:
            with core.transaction(conn, immediate=True):
                core.add_audit(conn, user, "auth.login", target=f"user:{user['id']}", detail="kind=web",
                               ip=client_ip())
        except Exception:
            log.exception("could not write login audit")
        resp = jsonify(me_payload(conn, user, session))
        return set_session_cookie(resp, raw, remember=remember)

    @app.post("/api/auth/token")
    def auth_token():
        """Native client login (desktop/mobile): returns a Bearer token instead of a cookie."""
        conn = db()
        data = json_body()
        remember = bool(data.get("remember", True))
        user = verify_credentials(conn, data.get("identifier"), data.get("password"), data.get("totp"))
        raw, _csrf = core.create_session(
            conn, user["id"], kind="native", remember=remember, ip=client_ip(),
            user_agent=request.headers.get("User-Agent", ""),
        )
        session = core.session_for_token(conn, raw)
        try:
            with core.transaction(conn, immediate=True):
                core.add_audit(conn, user, "auth.login", target=f"user:{user['id']}", detail="kind=native",
                               ip=client_ip())
        except Exception:
            log.exception("could not write login audit")
        payload = me_payload(conn, user, session)
        payload["token"] = raw
        return jsonify(payload)

    @app.post("/api/auth/logout")
    def auth_logout():
        conn = db()
        user, session, _via_cookie = auth()
        core.delete_session(conn, session["id"])
        try:
            with core.transaction(conn, immediate=True):
                core.add_audit(conn, user, "auth.logout", target=f"user:{user['id']}", ip=client_ip())
        except Exception:
            log.exception("could not write logout audit")
        resp = jsonify({"ok": True})
        resp.delete_cookie(COOKIE_NAME, path="/")
        return resp

    @app.post("/api/auth/logout-all")
    def auth_logout_all():
        conn = db()
        user, _session, _via_cookie = auth()
        with core.transaction(conn, immediate=True):
            cur = conn.execute("DELETE FROM sessions WHERE user_id = ?", (user["id"],))
            revoked = cur.rowcount
            core.add_audit(conn, user, "auth.logout_all", target=f"user:{user['id']}",
                           detail=f"revoked={revoked}", ip=client_ip())
        resp = jsonify({"ok": True, "revoked": revoked})
        resp.delete_cookie(COOKIE_NAME, path="/")
        return resp

    @app.post("/api/auth/2fa/setup")
    def auth_2fa_setup():
        conn = db()
        user, _session, _via_cookie = auth()
        data = json_body()
        password = data.get("password")
        if not isinstance(password, str) or not core.verify_password(user["password_hash"], password):
            fail(400, "current_password_wrong", "Your current password is incorrect.")
        if user["totp_enabled"]:
            fail(409, "totp_already_enabled", "Two-factor authentication is already enabled.")
        secret = core.totp_secret()
        with core.transaction(conn, immediate=True):
            conn.execute("UPDATE users SET totp_secret = ?, totp_enabled = 0 WHERE id = ?",
                         (secret, user["id"]))
            core.add_audit(conn, user, "auth.2fa_setup", target=f"user:{user['id']}", ip=client_ip())
        return jsonify({
            "secret": secret,
            "otpauthUri": core.totp_uri(secret, user["username"]),
            "issuer": "Chashm",
            "account": user["username"],
        })

    @app.post("/api/auth/2fa/enable")
    def auth_2fa_enable():
        conn = db()
        user, session, _via_cookie = auth()
        data = json_body()
        if user["totp_enabled"]:
            fail(409, "totp_already_enabled", "Two-factor authentication is already enabled.")
        if not user["totp_secret"]:
            fail(400, "totp_setup_required", "Start two-factor setup first.")
        if not core.verify_totp(user["totp_secret"], data.get("code")):
            fail(400, "totp_invalid", "The two-factor authentication code is invalid.")
        with core.transaction(conn, immediate=True):
            conn.execute("UPDATE users SET totp_enabled = 1 WHERE id = ?", (user["id"],))
            conn.execute("DELETE FROM sessions WHERE user_id = ? AND id != ?", (user["id"], session["id"]))
            core.add_audit(conn, user, "auth.2fa_enabled", target=f"user:{user['id']}", ip=client_ip())
        return jsonify({"ok": True, "totpEnabled": True,
                        "message": "Two-factor authentication enabled. Other sessions were signed out."})

    @app.post("/api/auth/2fa/disable")
    def auth_2fa_disable():
        conn = db()
        user, _session, _via_cookie = auth()
        data = json_body()
        if not user["totp_enabled"]:
            fail(409, "totp_not_enabled", "Two-factor authentication is not enabled.")
        password = data.get("password")
        if not isinstance(password, str) or not core.verify_password(user["password_hash"], password):
            fail(400, "current_password_wrong", "Your current password is incorrect.")
        if not core.verify_totp(user["totp_secret"] or "", data.get("code")):
            fail(400, "totp_invalid", "The two-factor authentication code is invalid.")
        with core.transaction(conn, immediate=True):
            conn.execute("UPDATE users SET totp_secret = NULL, totp_enabled = 0 WHERE id = ?", (user["id"],))
            core.add_audit(conn, user, "auth.2fa_disabled", target=f"user:{user['id']}", ip=client_ip())
        return jsonify({"ok": True, "totpEnabled": False})

    @app.get("/api/me")
    def me():
        conn = db()
        user, session, _via_cookie = auth()
        return jsonify(me_payload(conn, user, session))

    @app.post("/api/auth/change-password")
    def change_password():
        conn = db()
        user, session, _via_cookie = auth()
        data = json_body()
        current = data.get("currentPassword")
        new = data.get("newPassword")
        if not isinstance(current, str) or not core.verify_password(user["password_hash"], current):
            fail(400, "current_password_wrong", "Your current password is incorrect.")
        problem = core.password_problem(new)
        if problem:
            fail_password_problem(problem)
        if current == new:
            fail(400, "password_same", "The new password must be different from the current one.")
        with core.transaction(conn, immediate=True):
            conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (core.hash_password(new), user["id"]))
            conn.execute(
                "DELETE FROM sessions WHERE user_id = ? AND id != ?", (user["id"], session["id"])
            )
            core.add_audit(conn, user, "auth.password_changed", target=f"user:{user['id']}", ip=client_ip())
        return jsonify({"ok": True, "message": "Password updated. Other sessions were signed out."})

    def session_json(row: sqlite3.Row, current_id: int) -> dict[str, Any]:
        return {
            "id": row["id"],
            "kind": row["kind"],
            "created_at": row["created_at"],
            "last_seen_at": row["last_seen_at"],
            "expires_at": row["expires_at"],
            "ip": row["ip"] or "",
            "user_agent": row["user_agent"] or "",
            "current": row["id"] == current_id,
        }

    @app.get("/api/auth/sessions")
    def auth_sessions():
        conn = db()
        user, session, _via_cookie = auth()
        rows = conn.execute(
            "SELECT * FROM sessions WHERE user_id = ? AND expires_at > ? ORDER BY last_seen_at DESC",
            (user["id"], core.iso()),
        ).fetchall()
        return jsonify({"sessions": [session_json(r, session["id"]) for r in rows]})

    @app.delete("/api/auth/sessions/<int:sid>")
    def auth_session_delete(sid: int):
        conn = db()
        user, session, via_cookie = auth()
        row = conn.execute("SELECT * FROM sessions WHERE id = ? AND user_id = ?", (sid, user["id"])).fetchone()
        if row is None:
            fail(404, "session_not_found", "Session not found.")
        core.delete_session(conn, sid)
        with core.transaction(conn, immediate=True):
            core.add_audit(conn, user, "auth.session_revoked", target=f"session:{sid}", ip=client_ip())
        resp = jsonify({"ok": True})
        if sid == session["id"] and via_cookie:
            resp.delete_cookie(COOKIE_NAME, path="/")
        return resp

    def _parse_limit(default: int = 50, high: int = 200) -> int:
        try:
            return max(1, min(high, int(request.args.get("limit", default))))
        except Exception:
            return default

    def _csv_response(header: list[str], rows: list[list[Any]], filename: str) -> Response:
        buf = io.StringIO()
        buf.write("\ufeff")
        writer = csv.writer(buf)
        writer.writerow([core.csv_safe(h) for h in header])
        for row in rows:
            writer.writerow([core.csv_safe(v) for v in row])
        resp = Response(buf.getvalue(), mimetype="text/csv; charset=utf-8")
        resp.headers["Content-Disposition"] = f'attachment; filename="{filename}"'
        resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.get("/api/me/usage")
    def my_usage():
        conn = db()
        user, _session, _via = auth()
        limit = _parse_limit(50, 200)
        rows = conn.execute(
            "SELECT id, created_at, model, status, period_key FROM usage_events "
            "WHERE user_id = ? ORDER BY id DESC LIMIT ?", (user["id"], limit),
        ).fetchall()
        ok = conn.execute(
            "SELECT COUNT(*) AS c FROM usage_events WHERE user_id = ? AND status = 'ok'",
            (user["id"],),
        ).fetchone()["c"]
        refunded = conn.execute(
            "SELECT COUNT(*) AS c FROM usage_events WHERE user_id = ? AND status = 'refunded'",
            (user["id"],),
        ).fetchone()["c"]
        return jsonify({
            "events": [dict(r) for r in rows],
            "summary": {"ok": int(ok), "refunded": int(refunded)},
        })

    @app.get("/api/me/usage.csv")
    def my_usage_csv():
        conn = db()
        user, _session, _via = auth()
        rows = conn.execute(
            "SELECT created_at, status, model, period_key FROM usage_events "
            "WHERE user_id = ? ORDER BY id DESC LIMIT 5000", (user["id"],),
        ).fetchall()
        return _csv_response(
            ["created_at", "status", "model", "period_key"],
            [[r["created_at"], r["status"], r["model"] or "", r["period_key"] or ""] for r in rows],
            "chashm-usage.csv",
        )

    # ======================================================================
    # payments (user side)
    # ======================================================================
    def get_payment_owned(conn: sqlite3.Connection, pid: int, user_id: int) -> sqlite3.Row:
        row = conn.execute("SELECT * FROM payments WHERE id = ? AND user_id = ?", (pid, user_id)).fetchone()
        if row is None:
            fail(404, "payment_not_found", "Payment not found.")
        return row

    def payment_with_events(conn: sqlite3.Connection, row: sqlite3.Row) -> dict[str, Any]:
        data = core.payment_for_user(row)
        events = conn.execute(
            "SELECT status, actor_role, note, created_at FROM payment_events WHERE payment_id = ? ORDER BY id ASC",
            (row["id"],),
        ).fetchall()
        data["events"] = [dict(e) for e in events]
        return data


    @app.post("/api/me/profile")
    def me_profile_update():
        conn = db()
        user, session, _via = auth()
        data = json_body()
        current = data.get("currentPassword")
        if not isinstance(current, str) or not core.verify_password(user["password_hash"], current):
            fail(400, "current_password_wrong", "Your current password is incorrect.")
        changes = []
        with core.transaction(conn, immediate=True):
            fresh = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
            if "username" in data and data.get("username") is not None:
                username = str(data.get("username") or "").strip()
                problem = core.username_problem(username)
                if problem:
                    fail(400, problem, "Username must be 3–32 characters: letters, digits, dot, dash or underscore.")
                if username.lower() != (fresh["username"] or "").lower():
                    exists = conn.execute("SELECT 1 FROM users WHERE username = ? COLLATE NOCASE AND id != ?", (username, user["id"])).fetchone()
                    if exists:
                        fail(409, "username_taken", "This username is already taken.")
                    conn.execute("UPDATE users SET username = ? WHERE id = ?", (username, user["id"]))
                    changes.append(f"username={username}")
            if "phone" in data and data.get("phone") is not None:
                problem = core.phone_problem(data.get("phone"), required=True)
                if problem:
                    fail(400, problem, "Please enter a valid mobile number.")
                phone = core.normalize_phone(data.get("phone"))
                if phone != (fresh["phone"] or ""):
                    exists = conn.execute("SELECT 1 FROM users WHERE phone = ? AND id != ?", (phone, user["id"])).fetchone()
                    if exists:
                        fail(409, "phone_taken", "This mobile number is already registered.")
                    conn.execute("UPDATE users SET phone = ? WHERE id = ?", (phone, user["id"]))
                    changes.append("phone=updated")
            if "email" in data and data.get("email") is not None:
                problem = core.email_problem(data.get("email"), required=False)
                if problem:
                    fail(400, problem, "Please enter a valid email address.")
                email = (str(data.get("email") or "").strip().lower() or None)
                if email != (fresh["email"] or None):
                    if email:
                        exists = conn.execute("SELECT 1 FROM users WHERE email = ? COLLATE NOCASE AND id != ?", (email, user["id"])).fetchone()
                        if exists:
                            fail(409, "email_taken", "This email is already registered.")
                    conn.execute("UPDATE users SET email = ? WHERE id = ?", (email, user["id"]))
                    changes.append("email=updated")
            if not changes:
                fail(400, "nothing_to_update", "No changes were provided.")
            core.add_audit(conn, fresh, "user.profile_updated", target=f"user:{user['id']}", detail=", ".join(changes), ip=client_ip())
            updated = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
        return jsonify(me_payload(conn, updated, session))

    # ======================================================================
    # tickets
    # ======================================================================
    def ticket_json(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"], "user_id": row["user_id"], "subject": row["subject"],
            "priority": row["priority"], "status": row["status"],
            "created_at": row["created_at"], "updated_at": row["updated_at"], "last_message_at": row["last_message_at"],
            "username": row["username"] if "username" in row.keys() else None,
        }

    def ticket_message_json(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"], "ticket_id": row["ticket_id"], "sender_id": row["sender_id"],
            "sender_role": row["sender_role"], "message": row["message"], "created_at": row["created_at"],
            "sender_username": row["sender_username"] if "sender_username" in row.keys() else None,
        }

    @app.get("/api/tickets")
    def tickets_list():
        conn = db()
        user, _session, _via = auth()
        rows = conn.execute(
            """SELECT t.*, u.username FROM tickets t JOIN users u ON u.id=t.user_id
               WHERE t.user_id=? ORDER BY t.updated_at DESC LIMIT 200""", (user["id"],)
        ).fetchall()
        return jsonify({"tickets": [ticket_json(r) for r in rows]})

    @app.post("/api/tickets")
    def tickets_create():
        conn = db()
        user, _session, _via = auth()
        data = json_body()
        subject = str(data.get("subject") or "").strip()
        message = str(data.get("message") or "").strip()
        priority = str(data.get("priority") or "normal").strip().lower()
        if len(subject) < 3 or len(subject) > 120:
            fail(400, "ticket_invalid", "Subject must be 3-120 characters.")
        if len(message) < 5 or len(message) > 4000:
            fail(400, "ticket_invalid", "Message must be 5-4000 characters.")
        if priority not in ("low", "normal", "medium", "critical"):
            fail(400, "ticket_invalid", "Invalid priority.")
        now = core.iso()
        with core.transaction(conn, immediate=True):
            cur = conn.execute(
                "INSERT INTO tickets (user_id, subject, priority, status, created_at, updated_at, last_message_at) VALUES (?,?,?,?,?,?,?)",
                (user["id"], subject, priority, "open", now, now, now)
            )
            tid = cur.lastrowid
            conn.execute(
                "INSERT INTO ticket_messages (ticket_id, sender_id, sender_role, message, created_at) VALUES (?,?,?,?,?)",
                (tid, user["id"], "user", message, now)
            )
            core.add_audit(conn, user, "ticket.created", target=f"ticket:{tid}", detail=f"priority={priority}", ip=client_ip())
            row = conn.execute("SELECT t.*, u.username FROM tickets t JOIN users u ON u.id=t.user_id WHERE t.id=?", (tid,)).fetchone()
        return jsonify({"ticket": ticket_json(row)}), 201

    @app.get("/api/tickets/<int:tid>")
    def ticket_detail(tid: int):
        conn = db()
        user, _session, _via = auth()
        row = conn.execute("SELECT t.*, u.username FROM tickets t JOIN users u ON u.id=t.user_id WHERE t.id=? AND t.user_id=?", (tid, user["id"])).fetchone()
        if not row:
            fail(404, "not_found", "Ticket not found.")
        msgs = conn.execute(
            """SELECT m.*, u.username AS sender_username FROM ticket_messages m
               LEFT JOIN users u ON u.id=m.sender_id WHERE m.ticket_id=? ORDER BY m.id ASC""", (tid,)
        ).fetchall()
        return jsonify({"ticket": ticket_json(row), "messages": [ticket_message_json(m) for m in msgs]})

    @app.post("/api/tickets/<int:tid>/messages")
    def ticket_reply(tid: int):
        conn = db()
        user, _session, _via = auth()
        data = json_body()
        message = str(data.get("message") or "").strip()
        if len(message) < 1 or len(message) > 4000:
            fail(400, "ticket_invalid", "Message must be 1-4000 characters.")
        row = conn.execute("SELECT * FROM tickets WHERE id=? AND user_id=?", (tid, user["id"])).fetchone()
        if not row:
            fail(404, "not_found", "Ticket not found.")
        if row["status"] == "closed":
            fail(400, "ticket_closed", "Ticket is closed.")
        now = core.iso()
        with core.transaction(conn, immediate=True):
            conn.execute("INSERT INTO ticket_messages (ticket_id, sender_id, sender_role, message, created_at) VALUES (?,?,?,?,?)",
                         (tid, user["id"], "user", message, now))
            conn.execute("UPDATE tickets SET updated_at=?, last_message_at=?, status='open' WHERE id=?", (now, now, tid))
        return jsonify({"ok": True})

    @app.post("/api/tickets/<int:tid>/close")
    def ticket_close(tid: int):
        conn = db()
        user, _session, _via = auth()
        row = conn.execute("SELECT * FROM tickets WHERE id=? AND user_id=?", (tid, user["id"])).fetchone()
        if not row:
            fail(404, "not_found", "Ticket not found.")
        with core.transaction(conn, immediate=True):
            conn.execute("UPDATE tickets SET status='closed', updated_at=? WHERE id=?", (core.iso(), tid))
        return jsonify({"ok": True})

    # admin tickets
    @app.get("/api/admin/tickets")
    def admin_tickets():
        conn = db()
        auth(admin=True)
        status = (request.args.get("status") or "").strip()
        q = "SELECT t.*, u.username FROM tickets t JOIN users u ON u.id=t.user_id"
        args = []
        if status:
            q += " WHERE t.status=?"
            args.append(status)
        q += " ORDER BY CASE t.priority WHEN 'critical' THEN 0 WHEN 'medium' THEN 1 WHEN 'normal' THEN 2 ELSE 3 END, t.updated_at DESC LIMIT 300"
        rows = conn.execute(q, args).fetchall()
        return jsonify({"tickets": [ticket_json(r) for r in rows]})

    @app.get("/api/admin/tickets/<int:tid>")
    def admin_ticket_detail(tid: int):
        conn = db()
        auth(admin=True)
        row = conn.execute("SELECT t.*, u.username FROM tickets t JOIN users u ON u.id=t.user_id WHERE t.id=?", (tid,)).fetchone()
        if not row:
            fail(404, "not_found", "Ticket not found.")
        msgs = conn.execute(
            """SELECT m.*, u.username AS sender_username FROM ticket_messages m
               LEFT JOIN users u ON u.id=m.sender_id WHERE m.ticket_id=? ORDER BY m.id ASC""", (tid,)
        ).fetchall()
        return jsonify({"ticket": ticket_json(row), "messages": [ticket_message_json(m) for m in msgs]})

    @app.post("/api/admin/tickets/<int:tid>/reply")
    def admin_ticket_reply(tid: int):
        conn = db()
        admin, _session, _via = auth(admin=True)
        data = json_body()
        message = str(data.get("message") or "").strip()
        new_status = str(data.get("status") or "answered").strip().lower()
        if len(message) < 1 or len(message) > 4000:
            fail(400, "ticket_invalid", "Message must be 1-4000 characters.")
        if new_status not in ("open", "answered", "closed"):
            fail(400, "ticket_invalid", "Invalid status.")
        row = conn.execute("SELECT * FROM tickets WHERE id=?", (tid,)).fetchone()
        if not row:
            fail(404, "not_found", "Ticket not found.")
        now = core.iso()
        with core.transaction(conn, immediate=True):
            conn.execute("INSERT INTO ticket_messages (ticket_id, sender_id, sender_role, message, created_at) VALUES (?,?,?,?,?)",
                         (tid, admin["id"], "admin", message, now))
            conn.execute("UPDATE tickets SET updated_at=?, last_message_at=?, status=? WHERE id=?", (now, now, new_status, tid))
            core.add_audit(conn, admin, "ticket.replied", target=f"ticket:{tid}", detail=f"status={new_status}", ip=client_ip())
        return jsonify({"ok": True})

    @app.get("/api/payment-info")
    def payment_info():
        auth()
        conn = db()
        return jsonify(core.payment_info_public(core.get_settings(conn)))

    @app.post("/api/payments")
    def payments_create():
        conn = db()
        user, _session, _via = auth()
        data = json_body()
        plan_id = data.get("plan_id")
        if plan_id not in core.PAID_PLAN_IDS:
            fail(400, "plan_invalid", "Choose a valid paid plan.")
        settings = core.get_settings(conn)
        info = core.payment_info_public(settings)
        if not info["configured"]:
            fail(409, "payment_not_configured", "Card-to-card payment details have not been configured by the administrator yet.")
        plan = core.get_plan(conn, plan_id)
        if plan is None or not plan["active"]:
            fail(400, "plan_inactive", "This plan is not available right now.")
        if int(plan["price"]) <= 0 or int(plan["duration_days"]) <= 0:
            fail(400, "plan_not_purchasable", "This plan cannot be purchased.")

        snapshot = {
            "card_number": info["card_number"],
            "card_holder": info["card_holder"],
            "bank_name": info["bank_name"],
            "payment_note_fa": info["payment_note_fa"],
            "payment_note_en": info["payment_note_en"],
        }
        now = core.iso()
        with core.transaction(conn, immediate=True):
            open_count = conn.execute(
                "SELECT COUNT(*) AS c FROM payments WHERE user_id = ? AND status IN ('pending_receipt','pending_review')",
                (user["id"],),
            ).fetchone()["c"]
            if open_count >= 3:
                fail(409, "too_many_pending_payments", "You already have 3 open payment requests. Complete or cancel one first.")
            ref_code = ""
            for _ in range(12):
                candidate = core.new_ref_code()
                if conn.execute("SELECT 1 FROM payments WHERE ref_code = ?", (candidate,)).fetchone() is None:
                    ref_code = candidate
                    break
            if not ref_code:
                fail(500, "ref_code_failed", "Could not create a payment reference. Try again.")
            cur = conn.execute(
                """INSERT INTO payments (user_id, plan_id, plan_name, amount, currency, ref_code, status,
                       method, card_snapshot, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, 'pending_receipt', 'card_to_card', ?, ?, ?)""",
                (user["id"], plan["id"], plan["name_en"], int(plan["price"]), plan["currency"] or core.CURRENCY,
                 ref_code, json.dumps(snapshot, ensure_ascii=False), now, now),
            )
            pid = cur.lastrowid
            core.add_payment_event(conn, pid, "pending_receipt", user["id"], "user",
                                   "Payment request created.", core.utcnow())
            core.add_audit(conn, user, "payment.created", target=f"payment:{pid}",
                           detail=f"plan={plan['id']} amount={plan['price']} ref={ref_code}", ip=client_ip())
        row = get_payment_owned(conn, pid, user["id"])
        payload = payment_with_events(conn, row)
        payload["payment_info"] = info
        return jsonify(payload), 201

    @app.get("/api/payments")
    def payments_list():
        conn = db()
        user, _session, _via = auth()
        rows = conn.execute(
            "SELECT * FROM payments WHERE user_id = ? ORDER BY id DESC LIMIT 100", (user["id"],)
        ).fetchall()
        settings = core.get_settings(conn)
        return jsonify({
            "payments": [payment_with_events(conn, r) for r in rows],
            "payment_info": core.payment_info_public(settings),
        })

    @app.get("/api/payments/<int:pid>")
    def payment_detail(pid: int):
        conn = db()
        user, _session, _via = auth()
        row = get_payment_owned(conn, pid, user["id"])
        return jsonify(payment_with_events(conn, row))

    @app.get("/api/payments/<int:pid>/receipt")
    def payment_receipt(pid: int):
        conn = db()
        user, _session, _via = auth()
        row = get_payment_owned(conn, pid, user["id"])
        return _send_receipt(row)

    def _send_receipt(row: sqlite3.Row) -> Response:
        if not row["receipt_path"]:
            fail(404, "receipt_not_found", "No receipt has been uploaded yet.")
        path = upload_dir() / Path(row["receipt_path"]).name
        if not path.is_file():
            fail(404, "receipt_not_found", "Receipt file is missing on the server.")
        resp = send_from_directory(path.parent, path.name, mimetype=row["receipt_mime"] or "image/jpeg")
        resp.headers["Cache-Control"] = "private, no-store"
        resp.headers["Content-Disposition"] = f'inline; filename="receipt-{row["id"]}.jpg"'
        return resp

    def _save_receipt_file(raw: bytes, pid: int) -> tuple[str, str, int]:
        if Image is None:
            fail(500, "receipt_processing_unavailable", "Receipt image processing is unavailable on the server.")
        if not raw:
            fail(400, "receipt_missing", "Choose a receipt image to upload.")
        if len(raw) > MAX_RECEIPT_BYTES:
            fail(413, "receipt_too_large", "Receipt image must be 8 MB or smaller.")
        try:
            probe = Image.open(io.BytesIO(raw))
            fmt = (probe.format or "").upper()
            probe.verify()
            if fmt not in ("JPEG", "PNG", "WEBP"):
                fail(400, "receipt_type_invalid", "Receipt must be a JPG, PNG or WebP image.")
            img = Image.open(io.BytesIO(raw))
            img = ImageOps.exif_transpose(img)
            if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
                rgba = img.convert("RGBA")
                background = Image.new("RGB", rgba.size, (255, 255, 255))
                background.paste(rgba, mask=rgba.split()[-1])
                img = background
            elif img.mode != "RGB":
                img = img.convert("RGB")
            img.thumbnail((2200, 2200), Image.Resampling.LANCZOS)
            out = io.BytesIO()
            img.save(out, "JPEG", quality=88, optimize=True)
            processed = out.getvalue()
        except ApiError:
            raise
        except Exception:
            fail(400, "receipt_invalid", "The receipt file is not a valid image.")
        name = f"pay-{pid}-{secrets.token_hex(10)}.jpg"
        target = upload_dir() / name
        tmp = upload_dir() / (name + ".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(processed)
            os.chmod(tmp, 0o600)
            tmp.replace(target)
        except Exception:
            try:
                tmp.unlink()
            except Exception:
                pass
            raise
        return name, "image/jpeg", len(processed)

    @app.post("/api/payments/<int:pid>/receipt")
    def payment_submit_receipt(pid: int):
        conn = db()
        user, _session, _via = auth()
        row = get_payment_owned(conn, pid, user["id"])
        if row["status"] not in ("pending_receipt", "rejected"):
            if row["status"] in ("pending_review",):
                fail(409, "receipt_locked", "This receipt is already waiting for admin review.")
            fail(409, "invalid_payment_status", "A receipt cannot be submitted for this payment anymore.")
        if "receipt" not in request.files:
            fail(400, "receipt_missing", "Choose a receipt image to upload.")
        file = request.files["receipt"]
        raw = file.read(MAX_RECEIPT_BYTES + 1)
        if len(raw) > MAX_RECEIPT_BYTES:
            fail(413, "receipt_too_large", "Receipt image must be 8 MB or smaller.")

        transfer_raw = (request.form.get("transfer_date") or "").strip()
        try:
            transfer_day = date.fromisoformat(transfer_raw[:10])
        except Exception:
            fail(400, "transfer_date_invalid", "Enter the transfer date as YYYY-MM-DD.")
        today = core.utcnow().date()
        if transfer_day > today + timedelta(days=1) or transfer_day < today - timedelta(days=180):
            fail(400, "transfer_date_invalid", "The transfer date is out of the allowed range.")
        tracking = (request.form.get("tracking_code") or "").strip()[:80]
        user_note = (request.form.get("user_note") or "").strip()[:500]

        name, mime, size = _save_receipt_file(raw, pid)
        old_name = row["receipt_path"]
        now = core.iso()
        try:
            with core.transaction(conn, immediate=True):
                fresh = conn.execute("SELECT * FROM payments WHERE id = ?", (pid,)).fetchone()
                if fresh["status"] not in ("pending_receipt", "rejected"):
                    raise ApiError(409, "invalid_payment_status", "This payment changed state. Reload and try again.")
                conn.execute(
                    """UPDATE payments SET receipt_path = ?, receipt_mime = ?, receipt_name = ?, receipt_size = ?,
                           transfer_date = ?, tracking_code = ?, user_note = ?, status = 'pending_review',
                           admin_note = '', reviewed_by = NULL, reviewed_at = NULL, updated_at = ?
                       WHERE id = ?""",
                    (name, mime, (file.filename or "receipt")[:120], size, transfer_day.isoformat(),
                     tracking, user_note, now, pid),
                )
                core.add_payment_event(conn, pid, "pending_review", user["id"], "user",
                                       "Receipt submitted; waiting for admin approval.", core.utcnow())
                core.add_audit(conn, user, "payment.receipt_submitted", target=f"payment:{pid}",
                               detail=f"transfer_date={transfer_day.isoformat()} size={size}", ip=client_ip())
        except Exception:
            try:
                (upload_dir() / name).unlink()
            except Exception:
                pass
            raise
        if old_name and old_name != name:
            try:
                (upload_dir() / Path(old_name).name).unlink()
            except Exception:
                pass
        fresh = get_payment_owned(conn, pid, user["id"])
        return jsonify(payment_with_events(conn, fresh))

    @app.post("/api/payments/<int:pid>/cancel")
    def payment_cancel(pid: int):
        conn = db()
        user, _session, _via = auth()
        with core.transaction(conn, immediate=True):
            row = get_payment_owned(conn, pid, user["id"])
            if row["status"] not in ("pending_receipt", "rejected"):
                fail(409, "invalid_payment_status", "Only payments that are not under review can be cancelled.")
            now = core.iso()
            conn.execute(
                "UPDATE payments SET status = 'cancelled', updated_at = ?, reviewed_at = ? WHERE id = ?",
                (now, now, pid),
            )
            core.add_payment_event(conn, pid, "cancelled", user["id"], "user", "Cancelled by user.", core.utcnow())
            core.add_audit(conn, user, "payment.cancelled", target=f"payment:{pid}", ip=client_ip())
        row = get_payment_owned(conn, pid, user["id"])
        return jsonify(payment_with_events(conn, row))

    # ======================================================================
    # AI chat proxy with quota enforcement
    # ======================================================================
    @app.post("/api/chat")
    def chat():
        conn = db()
        user, _session, _via = auth()
        data = json_body()
        try:
            messages = sanitize_messages(data.get("messages"))
        except MessageError as exc:
            fail(400, exc.code, str(exc))
        stream = bool(data.get("stream", True))

        up = core.upstream_config(conn)
        if not up["api_key"] or not up["base_url"]:
            fail(503, "upstream_not_configured", "The AI service has not been configured by the administrator yet.")
        if not valid_upstream_url(up["base_url"]):
            fail(503, "upstream_not_configured", "The AI service URL is invalid.")
        try:
            rate_limit = int(os.environ.get("CHASHM_CHAT_RATE_LIMIT") or core.CHAT_RATE_LIMIT_PER_MINUTE)
        except Exception:
            rate_limit = core.CHAT_RATE_LIMIT_PER_MINUTE
        rate_limit = max(1, min(10000, rate_limit))

        db_path = current_app.config["DB_PATH"]
        quota_after: dict[str, Any] = {}
        history_limit = core.DEFAULT_HISTORY_MESSAGES["free"]
        max_tokens = 400
        with core.transaction(conn, immediate=True):
            state = core.quota_state(conn, user)
            if state["quota_used"] >= state["quota_limit"]:
                fail(402, "quota_exceeded",
                     "Your search quota is finished. Upgrade your plan to keep going.",
                     quota=state)
            minute_ago = core.iso(core.utcnow() - timedelta(seconds=60))
            recent = conn.execute(
                "SELECT COUNT(*) AS c FROM usage_events WHERE user_id = ? AND created_at >= ? "
                "AND status != 'refunded'", (user["id"], minute_ago),
            ).fetchone()["c"]
            if recent >= rate_limit:
                fail(429, "rate_limited",
                     "Too many searches in a short time. Please wait a minute and try again.",
                     retry_after=60)
            model = core.model_for_plan(up, state["plan_id"])
            if not model:
                fail(503, "upstream_not_configured",
                     "No AI model is configured for your plan yet. Contact the administrator.")
            max_tokens = core.max_tokens_for_plan(up, state["plan_id"])
            history_limit = core.history_for_plan(up, state["plan_id"])
            cur = conn.execute(
                "INSERT INTO usage_events (user_id, created_at, model, status, period_key) VALUES (?, ?, ?, 'reserved', ?)",
                (user["id"], core.iso(), model, state["period_key"]),
            )
            event_id = cur.lastrowid
            quota_after = dict(state)
            quota_after["quota_used"] = state["quota_used"] + 1
            quota_after["quota_remaining"] = max(0, state["quota_limit"] - state["quota_used"] - 1)
        messages = trim_history(messages, history_limit)

        def refund_usage() -> None:
            try:
                upd = core.connect_db(db_path)
                try:
                    with core.transaction(upd, immediate=True):
                        upd.execute("UPDATE usage_events SET status = 'refunded' WHERE id = ?", (event_id,))
                finally:
                    upd.close()
            except Exception:
                log.exception("could not refund usage event %s", event_id)

        def mark_used() -> None:
            try:
                upd = core.connect_db(db_path)
                try:
                    with core.transaction(upd, immediate=True):
                        upd.execute("UPDATE usage_events SET status = 'ok' WHERE id = ?", (event_id,))
                finally:
                    upd.close()
            except Exception:
                log.exception("could not mark usage event %s", event_id)

        up_cfg = dict(up, model=model)
        try:
            up_conn, up_resp = open_upstream(up_cfg, messages, stream=stream, max_tokens=max_tokens)
        except Exception as exc:
            refund_usage()
            fail(502, "upstream_unreachable", f"Could not reach the AI service: {str(exc)[:120]}")

        if not (200 <= up_resp.status < 300):
            try:
                raw = up_resp.read().decode("utf-8", "replace")
            except Exception:
                raw = ""
            try:
                up_conn.close()
            except Exception:
                pass
            refund_usage()
            fail(502, "upstream_error", "AI service error: " + error_detail(raw))

        quota_headers = {
            "X-Chashm-Quota-Remaining": str(quota_after["quota_remaining"]),
            "X-Chashm-Quota-Limit": str(quota_after["quota_limit"]),
            "X-Chashm-Plan": quota_after["plan_id"],
            "X-Chashm-Model": model,
        }

        if not stream:
            try:
                raw = up_resp.read()
            except Exception as exc:
                refund_usage()
                try:
                    up_conn.close()
                except Exception:
                    pass
                fail(502, "upstream_unreachable", f"AI service connection failed: {str(exc)[:120]}")
            try:
                up_conn.close()
            except Exception:
                pass
            raw_text = raw.decode("utf-8", "replace")
            try:
                parsed = json.loads(raw_text)
            except Exception:
                refund_usage()
                fail(502, "invalid_upstream_response", "The AI service returned an invalid response.")
            if not isinstance(parsed, dict) or parsed.get("error"):
                refund_usage()
                detail = error_detail(raw_text)
                fail(502, "upstream_error", "AI service error: " + detail)
            # Some providers return image-unsupported failures as a normal 200 completion.
            assistant_text = ""
            try:
                choices = parsed.get("choices") or []
                msg0 = (choices[0] or {}).get("message") or {} if choices else {}
                content = msg0.get("content")
                if isinstance(content, str):
                    assistant_text = content
                elif isinstance(content, list):
                    assistant_text = "".join(
                        p.get("text", "") for p in content if isinstance(p, dict) and isinstance(p.get("text"), str)
                    )
            except Exception:
                assistant_text = ""
            if assistant_text and is_image_unsupported_error(assistant_text):
                refund_usage()
                detail = error_detail(assistant_text)
                fail(502, "upstream_error", "AI service error: " + detail)
            mark_used()
            resp = jsonify(parsed)
            for key, value in quota_headers.items():
                resp.headers[key] = value
            return resp

        upstream_ctype = up_resp.getheader("Content-Type") or "text/event-stream"

        def generate():
            delivered = False
            buffered = b""
            inspected = False
            try:
                while True:
                    try:
                        chunk = up_resp.read1(1024)  # type: ignore[attr-defined]
                    except AttributeError:
                        chunk = up_resp.read(1024)
                    if not chunk:
                        break
                    if not inspected:
                        buffered += chunk
                        sample = buffered.decode("utf-8", "replace")
                        # If the very first payload is an image-unsupported error, replace it with a
                        # friendly mapped error and refund quota. Otherwise flush immediately.
                        if is_image_unsupported_error(sample):
                            # Wait briefly for the rest of the small error payload so detection is stable.
                            if len(buffered) < 8192 and b"[DONE]" not in buffered and b"\n\n" not in buffered:
                                continue
                            inspected = True
                            msg = error_detail(sample)
                            err_payload = {"error": {"message": msg, "type": "invalid_request_error", "code": "unsupported_image_input"}}
                            yield ("data: " + json.dumps(err_payload, ensure_ascii=False) + "\n\n").encode("utf-8")
                            yield b"data: [DONE]\n\n"
                            return
                        inspected = True
                        if not delivered:
                            delivered = True
                            mark_used()
                        yield buffered
                        buffered = b""
                        continue
                    if not delivered:
                        delivered = True
                        mark_used()
                    yield chunk
                if buffered and not inspected:
                    sample = buffered.decode("utf-8", "replace")
                    if is_image_unsupported_error(sample):
                        msg = error_detail(sample)
                        err_payload = {"error": {"message": msg, "type": "invalid_request_error", "code": "unsupported_image_input"}}
                        yield ("data: " + json.dumps(err_payload, ensure_ascii=False) + "\n\n").encode("utf-8")
                        yield b"data: [DONE]\n\n"
                        return
                    if not delivered:
                        delivered = True
                        mark_used()
                    yield buffered
            except GeneratorExit:
                raise
            except Exception:
                log.exception("streaming from upstream failed")
            finally:
                try:
                    up_resp.close()
                except Exception:
                    pass
                try:
                    up_conn.close()
                except Exception:
                    pass
                if not delivered:
                    refund_usage()

        resp = Response(stream_with_context(generate()), content_type=upstream_ctype)
        resp.headers["Cache-Control"] = "no-cache, no-transform"
        resp.headers["X-Accel-Buffering"] = "no"
        for key, value in quota_headers.items():
            resp.headers[key] = value
        return resp

    # ======================================================================
    # admin endpoints
    # ======================================================================
    def user_admin_json(conn: sqlite3.Connection, row: sqlite3.Row) -> dict[str, Any]:
        quota = core.quota_state(conn, row)
        data = core.public_user(row)
        if not quota["paid"]:
            data["plan"] = "free"
            data["plan_expires_at"] = None
        else:
            data["plan"] = quota["plan_id"]
            data["plan_expires_at"] = quota["plan_expires_at"]
        data["quota"] = quota
        data["has_email"] = bool(row["email"])
        return data

    @app.get("/api/admin/overview")
    def admin_overview():
        conn = db()
        auth(admin=True)
        now = core.utcnow()
        total_users = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        users = conn.execute("SELECT * FROM users").fetchall()
        paid_users = sum(1 for u in users if core.quota_state(conn, u)["paid"])
        week_ago = core.iso(now - timedelta(days=7))
        day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        new_users_week = conn.execute("SELECT COUNT(*) AS c FROM users WHERE created_at >= ?", (week_ago,)).fetchone()["c"]
        searches_today = conn.execute(
            "SELECT COUNT(*) AS c FROM usage_events WHERE created_at >= ? AND status != 'refunded'",
            (core.iso(day_start),),
        ).fetchone()["c"]
        searches_week = conn.execute(
            "SELECT COUNT(*) AS c FROM usage_events WHERE created_at >= ? AND status != 'refunded'",
            (core.iso(core.week_start(now)),),
        ).fetchone()["c"]
        status_counts = {s: 0 for s in PAYMENT_STATUSES}
        for row in conn.execute("SELECT status, COUNT(*) AS c FROM payments GROUP BY status"):
            status_counts[row["status"]] = row["c"]
        revenue = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS s FROM payments WHERE status = 'approved'"
        ).fetchone()["s"]
        pending_rows = conn.execute(
            "SELECT p.*, u.username, u.email FROM payments p JOIN users u ON u.id = p.user_id "
            "WHERE p.status = 'pending_review' ORDER BY p.updated_at ASC LIMIT 8"
        ).fetchall()
        pending = []
        for row in pending_rows:
            item = core.payment_for_admin(row)
            item["username"] = row["username"]
            item["email"] = row["email"] or ""
            pending.append(item)
        recent_audit = [dict(r) for r in conn.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT 8"
        ).fetchall()]
        settings = core.get_settings(conn)
        return jsonify({
            "totals": {
                "users": total_users,
                "paidUsers": paid_users,
                "pendingPayments": status_counts["pending_review"],
                "revenue": int(revenue or 0),
                "searchesToday": searches_today,
                "searchesWeek": searches_week,
                "newUsersWeek": new_users_week,
            },
            "paymentCounts": status_counts,
            "pending": pending,
            "recentAudit": recent_audit,
            "paymentConfigured": core.payment_info_public(settings)["configured"],
            "upstreamConfigured": all(core.upstream_config(conn)[k] for k in ("api_key", "base_url", "model")),
        })

    @app.get("/api/admin/payments")
    def admin_payments():
        conn = db()
        auth(admin=True)
        status = (request.args.get("status") or "all").strip()
        q = (request.args.get("q") or "").strip()
        sql = ("SELECT p.*, u.username, u.email FROM payments p JOIN users u ON u.id = p.user_id ")
        where, params = [], []
        if status in PAYMENT_STATUSES:
            where.append("p.status = ?")
            params.append(status)
        if q:
            where.append("(p.ref_code LIKE ? OR u.username LIKE ? OR u.email LIKE ?)")
            like = f"%{q}%"
            params += [like, like, like]
        if where:
            sql += "WHERE " + " AND ".join(where) + " "
        sql += "ORDER BY p.id DESC LIMIT 200"
        rows = conn.execute(sql, params).fetchall()
        out = []
        for row in rows:
            item = core.payment_for_admin(row)
            item["username"] = row["username"]
            item["email"] = row["email"] or ""
            out.append(item)
        return jsonify({"payments": out})

    @app.get("/api/admin/payments/<int:pid>")
    def admin_payment_detail(pid: int):
        conn = db()
        auth(admin=True)
        row = conn.execute(
            "SELECT p.*, u.username, u.email FROM payments p JOIN users u ON u.id = p.user_id WHERE p.id = ?",
            (pid,),
        ).fetchone()
        if row is None:
            fail(404, "payment_not_found", "Payment not found.")
        item = core.payment_for_admin(row)
        item["username"] = row["username"]
        item["email"] = row["email"] or ""
        item["events"] = [dict(e) for e in conn.execute(
            "SELECT status, actor_role, actor_id, note, created_at FROM payment_events WHERE payment_id = ? ORDER BY id ASC",
            (pid,),
        ).fetchall()]
        return jsonify(item)

    @app.get("/api/admin/payments/<int:pid>/receipt")
    def admin_payment_receipt(pid: int):
        conn = db()
        auth(admin=True)
        row = conn.execute("SELECT * FROM payments WHERE id = ?", (pid,)).fetchone()
        if row is None:
            fail(404, "payment_not_found", "Payment not found.")
        return _send_receipt(row)

    @app.post("/api/admin/payments/<int:pid>/approve")
    def admin_payment_approve(pid: int):
        conn = db()
        admin, _session, _via = auth(admin=True)
        data = request.get_json(silent=True) or {}
        note = str(data.get("note") or "").strip()[:500]
        with core.transaction(conn, immediate=True):
            row = conn.execute("SELECT * FROM payments WHERE id = ?", (pid,)).fetchone()
            if row is None:
                fail(404, "payment_not_found", "Payment not found.")
            if row["status"] == "approved" and row["plan_applied"]:
                user = core.public_user(conn.execute("SELECT * FROM users WHERE id = ?", (row["user_id"],)).fetchone())
                return jsonify({"ok": True, "already": True, "payment": core.payment_for_admin(row), "user": user})
            if row["status"] != "pending_review":
                fail(409, "invalid_payment_status", "Only payments waiting for review can be approved.")
            if not row["receipt_path"]:
                fail(409, "receipt_missing", "This payment has no receipt to review.")
            now = core.utcnow()
            expiry = core.apply_plan_payment(conn, row, now)
            conn.execute(
                """UPDATE payments SET status = 'approved', plan_applied = 1, admin_note = ?,
                       reviewed_by = ?, reviewed_at = ?, updated_at = ? WHERE id = ?""",
                (note, admin["id"], core.iso(now), core.iso(now), pid),
            )
            core.add_payment_event(conn, pid, "approved", admin["id"], "admin",
                                   note or "Approved by administrator.", now)
            core.add_audit(conn, admin, "payment.approved", target=f"payment:{pid}",
                           detail=f"user={row['user_id']} plan={row['plan_id']} amount={row['amount']} expiry={expiry}",
                           ip=client_ip())
            row = conn.execute("SELECT * FROM payments WHERE id = ?", (pid,)).fetchone()
            user_row = conn.execute("SELECT * FROM users WHERE id = ?", (row["user_id"],)).fetchone()
        return jsonify({
            "ok": True,
            "already": False,
            "payment": core.payment_for_admin(row),
            "user": user_admin_json(conn, user_row),
        })

    @app.post("/api/admin/payments/<int:pid>/reject")
    def admin_payment_reject(pid: int):
        conn = db()
        admin, _session, _via = auth(admin=True)
        data = request.get_json(silent=True) or {}
        note = str(data.get("note") or "").strip()
        if len(note) < 3 or len(note) > 500:
            fail(400, "note_required", "Please write a short reason for rejecting the receipt (3–500 characters).")
        with core.transaction(conn, immediate=True):
            row = conn.execute("SELECT * FROM payments WHERE id = ?", (pid,)).fetchone()
            if row is None:
                fail(404, "payment_not_found", "Payment not found.")
            if row["status"] == "rejected":
                return jsonify({"ok": True, "already": True, "payment": core.payment_for_admin(row)})
            if row["status"] != "pending_review":
                fail(409, "invalid_payment_status", "Only payments waiting for review can be rejected.")
            now = core.utcnow()
            conn.execute(
                """UPDATE payments SET status = 'rejected', admin_note = ?, reviewed_by = ?,
                       reviewed_at = ?, updated_at = ? WHERE id = ?""",
                (note, admin["id"], core.iso(now), core.iso(now), pid),
            )
            core.add_payment_event(conn, pid, "rejected", admin["id"], "admin", note, now)
            core.add_audit(conn, admin, "payment.rejected", target=f"payment:{pid}", detail=note, ip=client_ip())
            row = conn.execute("SELECT * FROM payments WHERE id = ?", (pid,)).fetchone()
        return jsonify({"ok": True, "already": False, "payment": core.payment_for_admin(row)})

    @app.get("/api/admin/users")
    def admin_users():
        conn = db()
        auth(admin=True)
        q = (request.args.get("q") or "").strip()
        if q:
            like = f"%{q}%"
            rows = conn.execute(
                "SELECT * FROM users WHERE username LIKE ? OR email LIKE ? ORDER BY id DESC LIMIT 200",
                (like, like),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM users ORDER BY id DESC LIMIT 200").fetchall()
        return jsonify({"users": [user_admin_json(conn, r) for r in rows]})

    @app.patch("/api/admin/users/<int:uid>")
    def admin_user_update(uid: int):
        conn = db()
        admin, _session, _via = auth(admin=True)
        data = json_body()
        with core.transaction(conn, immediate=True):
            target = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
            if target is None:
                fail(404, "user_not_found", "User not found.")
            changes: list[str] = []

            if "plan" in data:
                new_plan = data.get("plan")
                if new_plan not in core.PLAN_IDS:
                    fail(400, "plan_invalid", "Invalid plan.")
                if uid == admin["id"]:
                    fail(400, "cannot_modify_self", "You cannot change your own plan or status here.")
                core.normalize_plan_for_user(conn, uid, new_plan)
                changes.append(f"plan={new_plan}")

            if "extend_days" in data and data.get("extend_days") not in (None, "", 0, "0"):
                try:
                    days = int(data.get("extend_days"))
                except Exception:
                    fail(400, "extend_days_invalid", "Extension days must be an integer.")
                if days < 1 or days > 3650:
                    fail(400, "extend_days_invalid", "Extension days must be between 1 and 3650.")
                fresh = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
                if fresh["plan"] not in core.PAID_PLAN_IDS:
                    fail(400, "plan_invalid", "Extend days is only available for paid plans.")
                now = core.utcnow()
                old = core.parse_iso(fresh["plan_expires_at"])
                base = old if old is not None and old > now else now
                new_expiry = core.iso(base + timedelta(days=days))
                conn.execute("UPDATE users SET plan_expires_at = ? WHERE id = ?", (new_expiry, uid))
                changes.append(f"extend_days={days}")

            if "role" in data:
                if not bool(admin["is_owner"]):
                    fail(403, "owner_only", "Only the main admin can change roles.")
                new_role = str(data.get("role") or "").strip().lower()
                if new_role not in ("user", "admin"):
                    fail(400, "role_invalid", "Invalid role.")
                if uid == admin["id"] and new_role != "admin":
                    fail(400, "cannot_modify_self", "You cannot demote your own account.")
                if target["role"] == "admin" and new_role != "admin":
                    other_admins = conn.execute(
                        "SELECT COUNT(*) AS c FROM users WHERE role='admin' AND disabled=0 AND id!=?", (uid,)
                    ).fetchone()["c"]
                    if other_admins == 0:
                        fail(400, "last_admin", "The last active administrator cannot be demoted.")
                conn.execute("UPDATE users SET role=? WHERE id=?", (new_role, uid))
                changes.append(f"role={new_role}")

            if "permissions" in data:
                if not bool(admin["is_owner"]):
                    fail(403, "owner_only", "Only the main admin can change permissions.")
                perms = data.get("permissions")
                if perms is None:
                    perms_val = None
                elif isinstance(perms, list):
                    allowed = {"users","payments","plans","settings","tickets","audit","exports"}
                    clean = [str(p).strip() for p in perms if str(p).strip() in allowed]
                    perms_val = json.dumps(sorted(set(clean)))
                else:
                    fail(400, "permissions_invalid", "Permissions must be a list.")
                conn.execute("UPDATE users SET permissions=? WHERE id=?", (perms_val, uid))
                changes.append("permissions=updated")

            if "disabled" in data:
                if uid == admin["id"] and bool(data.get("disabled")):
                    fail(400, "cannot_modify_self", "You cannot disable your own account.")
                disabled = 1 if bool(data.get("disabled")) else 0
                if disabled and target["role"] == "admin":
                    other_admins = conn.execute(
                        "SELECT COUNT(*) AS c FROM users WHERE role = 'admin' AND disabled = 0 AND id != ?",
                        (uid,),
                    ).fetchone()["c"]
                    if other_admins == 0:
                        fail(400, "last_admin", "The last active administrator cannot be disabled.")
                conn.execute("UPDATE users SET disabled = ? WHERE id = ?", (disabled, uid))
                changes.append(f"disabled={disabled}")

            if not changes:
                fail(400, "nothing_to_update", "No supported changes were provided.")
            note = str(data.get("note") or "").strip()[:300]
            core.add_audit(conn, admin, "user.updated", target=f"user:{uid}",
                           detail=", ".join(changes) + (f" — {note}" if note else ""), ip=client_ip())
            target = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
        return jsonify({"user": user_admin_json(conn, target)})

    @app.get("/api/admin/plans")
    def admin_plans():
        conn = db()
        auth(admin=True)
        return jsonify({"plans": core.list_plans(conn)})

    @app.put("/api/admin/plans/<plan_id>")
    def admin_plan_update(plan_id: str):
        conn = db()
        admin, _session, _via = auth(admin=True)
        if plan_id not in core.PLAN_IDS:
            fail(404, "plan_not_found", "Plan not found.")
        data = json_body()
        existing = core.get_plan(conn, plan_id)
        if existing is None:
            fail(404, "plan_not_found", "Plan not found.")
        try:
            name_fa = str(data.get("name_fa", existing["name_fa"])).strip()
            name_en = str(data.get("name_en", existing["name_en"])).strip()
            price = int(data.get("price", existing["price"]))
            quota = int(data.get("quota", existing["quota"]))
            duration_days = int(data.get("duration_days", existing["duration_days"]))
            period = str(data.get("period", existing["period"]))
            features_fa = str(data.get("features_fa", existing["features_fa"])).strip()
            features_en = str(data.get("features_en", existing["features_en"])).strip()
            active = 1 if bool(data.get("active", bool(existing["active"]))) else 0
            sort = int(data.get("sort", existing["sort"]))
        except (TypeError, ValueError):
            fail(400, "plan_invalid", "Plan values have an invalid type.")
        if not (1 <= len(name_fa) <= 80 and 1 <= len(name_en) <= 80):
            fail(400, "plan_invalid", "Plan names must be 1–80 characters.")
        if price < 0 or price > 10**12:
            fail(400, "plan_invalid", "Price is out of range.")
        if plan_id == "free" and price != 0:
            fail(400, "plan_invalid", "The free plan must cost 0.")
        if quota < 1 or quota > 1_000_000:
            fail(400, "plan_invalid", "Quota must be between 1 and 1,000,000.")
        if period not in ("week", "month"):
            fail(400, "plan_invalid", "Period must be 'week' or 'month'.")
        if plan_id == "free":
            duration_days = 0
        elif duration_days < 1 or duration_days > 3650:
            fail(400, "plan_invalid", "Paid plan duration must be 1–3650 days.")
        if len(features_fa) > 3000 or len(features_en) > 3000:
            fail(400, "plan_invalid", "Features text is too long.")
        with core.transaction(conn, immediate=True):
            conn.execute(
                """UPDATE plans SET name_fa = ?, name_en = ?, price = ?, duration_days = ?, quota = ?,
                       period = ?, features_fa = ?, features_en = ?, active = ?, sort = ?, updated_at = ?
                   WHERE id = ?""",
                (name_fa, name_en, price, duration_days, quota, period, features_fa, features_en,
                 active, sort, core.iso(), plan_id),
            )
            core.add_audit(conn, admin, "plan.updated", target=f"plan:{plan_id}",
                           detail=f"price={price} quota={quota} period={period} active={active}", ip=client_ip())
        return jsonify({"plan": dict(core.get_plan(conn, plan_id))})

    @app.post("/api/admin/users/<int:uid>/reset-password")
    def admin_user_reset_password(uid: int):
        conn = db()
        admin, _session, _via = auth(admin=True)
        data = json_body()
        generated = False
        supplied = data.get("password")
        if supplied in (None, ""):
            password = "Ch-" + secrets.token_urlsafe(9) + "9aZ!"
            generated = True
        else:
            if not isinstance(supplied, str):
                fail(400, "password_invalid", "Password is invalid.")
            problem = core.password_problem(supplied)
            if problem:
                fail_password_problem(problem)
            password = supplied
        with core.transaction(conn, immediate=True):
            target = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
            if target is None:
                fail(404, "user_not_found", "User not found.")
            if uid == admin["id"]:
                fail(400, "cannot_modify_self", "Use change-password to update your own password.")
            conn.execute(
                "UPDATE users SET password_hash = ?, totp_secret = NULL, totp_enabled = 0 WHERE id = ?",
                (core.hash_password(password), uid),
            )
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (uid,))
            core.add_audit(conn, admin, "admin.password_reset", target=f"user:{uid}",
                           detail=f"username={target['username']}" + (" generated=1" if generated else ""),
                           ip=client_ip())
        payload: dict[str, Any] = {
            "ok": True, "userId": uid, "username": target["username"],
            "generated": generated, "totpReset": True,
        }
        if generated:
            payload["temporaryPassword"] = password
        return jsonify(payload)

    @app.get("/api/admin/upstream/models")
    def admin_upstream_models():
        conn = db()
        auth(admin=True)
        up = core.upstream_config(conn)
        if not up["api_key"] or not up["base_url"] or not valid_upstream_url(up["base_url"]):
            fail(400, "upstream_not_configured", "Save the AI service URL and API key first.")
        try:
            models = list_upstream_models({"base_url": up["base_url"], "api_key": up["api_key"]})
        except Exception as exc:
            fail(502, "upstream_error", "Could not fetch models: " + str(exc)[:180])
        return jsonify({"models": models, "count": len(models)})

    @app.post("/api/admin/upstream/test")
    def admin_upstream_test():
        conn = db()
        auth(admin=True)
        data = request.get_json(silent=True) or {}
        up = core.upstream_config(conn)
        base = up["base_url"]
        key = up["api_key"]
        cfg = dict(up)
        if isinstance(data.get("base_url"), str) and data["base_url"].strip():
            base = data["base_url"].strip().rstrip("/")
        if isinstance(data.get("api_key"), str) and data["api_key"].strip():
            key = data["api_key"].strip()
        for field in ("model", "model_free", "model_plus", "model_pro"):
            if isinstance(data.get(field), str) and data[field].strip():
                cfg[field] = data[field].strip()
            elif isinstance(data.get(field), str):
                cfg[field] = ""
        model = (str(data.get("model") or "").strip()
                 or core.model_for_plan(cfg, "plus") or cfg.get("model") or "")
        if not base or not key or not model:
            fail(400, "upstream_not_configured", "Base URL, API key and at least one model are required.")
        if not valid_upstream_url(base):
            fail(400, "setting_invalid", "Upstream base URL must start with http:// or https://.")
        result = probe_upstream({"base_url": base, "api_key": key, "model": model})
        return jsonify(result)

    @app.get("/api/admin/export/users.csv")
    def admin_export_users_csv():
        conn = db()
        auth(admin=True)
        rows = []
        for u in conn.execute("SELECT * FROM users ORDER BY id ASC").fetchall():
            quota = core.quota_state(conn, u)
            rows.append([
                u["id"], u["username"], u["email"] or "", u["role"], quota["plan_id"],
                u["plan_started_at"] or "", quota["plan_expires_at"] or "",
                1 if u["disabled"] else 0, u["created_at"], u["last_login_at"] or "",
                1 if u["totp_enabled"] else 0, quota["quota_used"], quota["quota_limit"],
            ])
        return _csv_response(
            ["id", "username", "email", "role", "plan", "plan_started_at", "plan_expires_at",
             "disabled", "created_at", "last_login_at", "totp_enabled", "quota_used", "quota_limit"],
            rows, "chashm-users.csv",
        )

    @app.get("/api/admin/export/payments.csv")
    def admin_export_payments_csv():
        conn = db()
        auth(admin=True)
        rows = []
        for p in conn.execute(
            "SELECT p.*, u.username, u.email FROM payments p JOIN users u ON u.id = p.user_id ORDER BY p.id ASC"
        ).fetchall():
            rows.append([
                p["id"], p["user_id"], p["username"], p["email"] or "", p["plan_id"],
                p["amount"], p["currency"], p["ref_code"], p["status"], p["transfer_date"] or "",
                p["tracking_code"] or "", p["created_at"], p["updated_at"], p["reviewed_at"] or "",
            ])
        return _csv_response(
            ["id", "user_id", "username", "email", "plan_id", "amount", "currency", "ref_code",
             "status", "transfer_date", "tracking_code", "created_at", "updated_at", "reviewed_at"],
            rows, "chashm-payments.csv",
        )

    def admin_settings_payload(conn: sqlite3.Connection) -> dict[str, Any]:
        settings = core.get_settings(conn, include_secret=False)
        env_key = bool(os.environ.get("CHASHM_UPSTREAM_API_KEY"))
        key_row = conn.execute("SELECT value FROM settings WHERE key = 'upstream_api_key'").fetchone()
        db_key = bool(key_row and key_row["value"])
        settings["upstream_api_key_set"] = env_key or db_key
        settings["upstream_api_key_source"] = "env" if env_key else ("db" if db_key else "none")
        settings["upstream_env_overrides"] = {
            "base_url": bool(os.environ.get("CHASHM_UPSTREAM_BASE_URL")),
            "model": bool(os.environ.get("CHASHM_UPSTREAM_MODEL")),
            "model_free": bool(os.environ.get("CHASHM_UPSTREAM_MODEL_FREE")),
            "model_plus": bool(os.environ.get("CHASHM_UPSTREAM_MODEL_PLUS")),
            "model_pro": bool(os.environ.get("CHASHM_UPSTREAM_MODEL_PRO")),
        }
        return settings

    @app.get("/api/admin/settings")
    def admin_settings_get():
        conn = db()
        auth(admin=True)
        return jsonify(admin_settings_payload(conn))

    @app.put("/api/admin/settings")
    def admin_settings_put():
        conn = db()
        admin, _session, _via = auth(admin=True)
        data = json_body()
        updates: dict[str, str] = {}

        def text_field(key: str, max_len: int, required: bool = False) -> None:
            if key not in data:
                return
            value = data.get(key)
            if value is None:
                value = ""
            if not isinstance(value, str):
                fail(400, "setting_invalid", f"{key} must be a string.")
            value = value.strip()
            if required and not value:
                fail(400, "setting_invalid", f"{key} is required.")
            if len(value) > max_len:
                fail(400, "setting_invalid", f"{key} is too long (max {max_len}).")
            updates[key] = value

        def bool_field(key: str) -> None:
            if key not in data:
                return
            updates[key] = "1" if bool(data.get(key)) else "0"

        bool_field("registration_open")
        bool_field("maintenance_mode")

        if "card_number" in data:
            raw_card = data.get("card_number")
            if not isinstance(raw_card, str):
                fail(400, "card_number_invalid", "Card number must be a string.")
            card = raw_card.strip()
            digits = re.sub(r"[\s-]", "", card)
            if card and (not core.CARD_DIGITS_RE.match(digits)):
                fail(400, "card_number_invalid", "Card number must contain exactly 16 digits.")
            updates["card_number"] = card
        text_field("card_holder", 80)
        text_field("bank_name", 60)
        text_field("payment_note_fa", 1000)
        text_field("payment_note_en", 1000)
        text_field("support_contact", 160)
        text_field("site_name", 80)
        text_field("upstream_model", 120)
        text_field("upstream_model_free", 120)
        text_field("upstream_model_plus", 120)
        text_field("upstream_model_pro", 120)
        text_field("latest_version", 40)
        text_field("latest_version_url", 500)
        text_field("latest_version_message_fa", 500)
        text_field("latest_version_message_en", 500)
        bool_field("latest_version_force")

        def int_field(key: str, low: int, high: int) -> None:
            if key not in data:
                return
            value = data.get(key)
            if isinstance(value, bool) or value is None or value == "":
                fail(400, "setting_invalid", f"{key} must be an integer between {low} and {high}.")
            try:
                number = int(str(value).strip())
            except Exception:
                fail(400, "setting_invalid", f"{key} must be an integer between {low} and {high}.")
            if number < low or number > high:
                fail(400, "setting_invalid", f"{key} must be between {low} and {high}.")
            updates[key] = str(number)

        for key in ("max_tokens_free", "max_tokens_plus", "max_tokens_pro"):
            int_field(key, 64, 8192)
        for key in ("history_free", "history_plus", "history_pro"):
            int_field(key, 2, 64)
        if "upstream_base_url" in data:
            base = data.get("upstream_base_url")
            if not isinstance(base, str):
                fail(400, "setting_invalid", "upstream_base_url must be a string.")
            base = base.strip().rstrip("/")
            if base and not valid_upstream_url(base):
                fail(400, "setting_invalid", "Upstream base URL must start with http:// or https://.")
            updates["upstream_base_url"] = base
        if "upstream_api_key" in data:
            key = data.get("upstream_api_key")
            if not isinstance(key, str):
                fail(400, "setting_invalid", "upstream_api_key must be a string.")
            key = key.strip()
            if len(key) > 400:
                fail(400, "setting_invalid", "upstream_api_key is too long.")
            if key:
                updates["upstream_api_key"] = key
        if data.get("clear_upstream_api_key") is True:
            updates["upstream_api_key"] = ""

        if updates:
            core.set_settings(conn, updates)
            with core.transaction(conn, immediate=True):
                changed = ", ".join(sorted(k for k in updates if k != "upstream_api_key"))
                if "upstream_api_key" in updates:
                    changed += (", upstream_api_key" if changed else "upstream_api_key")
                core.add_audit(conn, admin, "settings.updated", target="settings",
                               detail=f"changed fields: {changed}", ip=client_ip())
        return jsonify(admin_settings_payload(conn))

    @app.get("/api/admin/audit")
    def admin_audit():
        conn = db()
        auth(admin=True)
        try:
            limit = max(1, min(500, int(request.args.get("limit", 150))))
        except Exception:
            limit = 150
        rows = [dict(r) for r in conn.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()]
        return jsonify({"entries": rows})

    return app


# WSGI entry point used by gunicorn (`server.app:app`).
app = create_app()


if __name__ == "__main__":  # pragma: no cover - manual local run
    logging.basicConfig(level=logging.INFO)
    host = os.environ.get("CHASHM_HOST", "127.0.0.1")
    port = int(os.environ.get("CHASHM_PORT", "8787"))
    app.run(host=host, port=port, threaded=True, debug=False)
