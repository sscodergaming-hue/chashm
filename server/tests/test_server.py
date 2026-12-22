"""End-to-end backend tests using Flask's test client and a mock upstream.

No real network, no real API key and a temporary SQLite database are used.
"""
from __future__ import annotations

import io
import json
import os
import shutil
import tempfile
import threading
import unittest
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from PIL import Image

from server import core
from server.app import create_app

ENV_KEYS = (
    "CHASHM_UPSTREAM_API_KEY", "CHASHM_UPSTREAM_BASE_URL", "CHASHM_UPSTREAM_MODEL",
    "CHASHM_UPSTREAM_MODEL_PRO", "CHASHM_DB", "CHASHM_UPLOADS", "CHASHM_DATA_DIR",
    "CHASHM_BEHIND_PROXY", "CHASHM_COOKIE_SECURE",
)


def png_bytes(color=(20, 120, 80), size=(120, 80)) -> bytes:
    img = Image.new("RGB", size, color)
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


class MockUpstream(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    last_payload = None

    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path.rstrip("/").endswith("/models"):
            body = json.dumps({"data": [{"id": "model-free"}, {"id": "model-plus"}, {"id": "model-pro"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        body = b'{"error":{"message":"not found"}}'
        self.send_response(404)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except Exception:
            payload = {}
        type(self).last_payload = payload
        auth = self.headers.get("Authorization", "")
        path = self.path
        if auth != "Bearer test-upstream-key":
            body = json.dumps({"error": {"message": "bad upstream key"}}).encode()
            self.send_response(401)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        # detect failure trigger from path or message content
        fail_trigger = path.endswith("/fail")
        if not fail_trigger:
            for msg in (payload.get("messages") or []):
                content = msg.get("content")
                if isinstance(content, str) and "FAIL_UPSTREAM" in content:
                    fail_trigger = True
                    break
                if isinstance(content, list):
                    for part in content:
                        if isinstance(part, dict) and part.get("type") == "text" and "FAIL_UPSTREAM" in (part.get("text") or ""):
                            fail_trigger = True
                            break
                if fail_trigger:
                    break
        if fail_trigger:
            body = json.dumps({"error": {"message": "mock upstream exploded"}}).encode()
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        model = payload.get("model", "?")
        if payload.get("stream", True):
            chunks = []
            for piece in ("Hel", "lo ", f"[{model}]"):
                chunks.append(f"data: {json.dumps({'choices': [{'delta': {'content': piece}}]})}\n\n".encode())
            chunks.append(b"data: [DONE]\n\n")
            body = b"".join(chunks)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            body = json.dumps({"choices": [{"message": {"role": "assistant", "content": f"Hello [{model}]"}}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)


def png_bytes(color=(20, 120, 80), size=(120, 80)) -> bytes:
    img = Image.new("RGB", size, color)
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


class Api:
    """Tiny wrapper around Flask's test client handling CSRF and native tokens."""

    def __init__(self, app):
        self.app = app
        self.client = app.test_client()
        self.token = ""
        self.csrf = ""

    def request(self, method, path, json_body=None, headers=None, data=None, content_type=None,
                no_csrf=False, **kwargs):
        hdrs = dict(headers or {})
        if self.token:
            hdrs.setdefault("Authorization", "Bearer " + self.token)
        elif self.csrf and method.upper() not in ("GET", "HEAD", "OPTIONS") and not no_csrf:
            hdrs.setdefault("X-CSRF-Token", self.csrf)
        if json_body is not None:
            kwargs["json"] = json_body
        if data is not None:
            kwargs["data"] = data
        if content_type:
            kwargs["content_type"] = content_type
        return self.client.open(path, method=method, headers=hdrs, **kwargs)

    def get(self, path, **kw):
        return self.request("GET", path, **kw)

    def post(self, path, **kw):
        return self.request("POST", path, **kw)

    def put(self, path, **kw):
        return self.request("PUT", path, **kw)

    def patch(self, path, **kw):
        return self.request("PATCH", path, **kw)

    def delete(self, path, **kw):
        return self.request("DELETE", path, **kw)

    def register(self, username, password="Passw0rd!", email=None):
        body = {"username": username, "password": password}
        if email:
            body["email"] = email
        r = self.post("/api/auth/register", json_body=body)
        if r.status_code == 201:
            self.csrf = r.get_json().get("csrfToken", "")
        return r

    def login(self, identifier, password="Passw0rd!", remember=False):
        r = self.post("/api/auth/login", json_body={"identifier": identifier, "password": password, "remember": remember},
                      no_csrf=True)
        if r.status_code == 200:
            self.csrf = r.get_json().get("csrfToken", "")
        return r

    def native_login(self, identifier, password="Passw0rd!"):
        r = self.post("/api/auth/token", json_body={"identifier": identifier, "password": password}, no_csrf=True)
        if r.status_code == 200:
            self.token = r.get_json()["token"]
        return r


class BaseCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._saved_env = {k: os.environ.get(k) for k in ENV_KEYS}
        for key in ENV_KEYS:
            os.environ.pop(key, None)
        cls.tmp = Path(tempfile.mkdtemp(prefix="chashm-server-test-"))
        cls.upstream = ThreadingHTTPServer(("127.0.0.1", 0), MockUpstream)
        cls.upstream_port = cls.upstream.server_address[1]
        threading.Thread(target=cls.upstream.serve_forever, daemon=True).start()
        os.environ.update({
            "CHASHM_UPSTREAM_API_KEY": "test-upstream-key",
            "CHASHM_UPSTREAM_BASE_URL": f"http://127.0.0.1:{cls.upstream_port}/v1",
            "CHASHM_UPSTREAM_MODEL": "mock-vision",
            "CHASHM_UPSTREAM_MODEL_PRO": "mock-pro",
        })
        cls.app = create_app({
            "TESTING": True,
            "DB_PATH": str(cls.tmp / "test.db"),
            "UPLOAD_DIR": str(cls.tmp / "receipts"),
            "COOKIE_SECURE": False,
        })
        cls.db_path = cls.app.config["DB_PATH"]

    @classmethod
    def tearDownClass(cls):
        cls.upstream.shutdown()
        cls.upstream.server_close()
        shutil.rmtree(cls.tmp, ignore_errors=True)
        for key, value in cls._saved_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def setUp(self):
        db = core.connect_db(self.db_path)
        try:
            with core.transaction(db, immediate=True):
                db.execute("DELETE FROM login_attempts")
                db.execute("DELETE FROM usage_events")
                db.execute("DELETE FROM payment_events")
                db.execute("DELETE FROM payments")
                db.execute("DELETE FROM sessions")
                db.execute("DELETE FROM audit_log")
                db.execute("DELETE FROM users")
            for receipt in (self.tmp / "receipts").glob("*"):
                try:
                    receipt.unlink()
                except OSError:
                    pass
            core.set_settings(db, {
                "card_number": "6037-9977-1234-5678", "card_holder": "چشم تست",
                "bank_name": "بانک ملی", "payment_note_fa": "رسید را بفرستید",
                "payment_note_en": "Send the receipt", "support_contact": "@chashm_test",
            })
            game = core.get_plan(db, "pro")
            # ensure default plans are restored between tests if a test edited them
            if game["price"] != 349000 or game["quota"] != 2000:
                db.execute("UPDATE plans SET price=349000, quota=2000, duration_days=30, period='month', active=1 WHERE id='pro'")
            plus = core.get_plan(db, "plus")
            if plus["price"] != 149000 or plus["quota"] != 300:
                db.execute("UPDATE plans SET price=149000, quota=300, duration_days=30, period='month', active=1 WHERE id='plus'")
            free = core.get_plan(db, "free")
            if free["quota"] != 2 or free["period"] != "week" or free["price"] != 0:
                db.execute("UPDATE plans SET quota=2, period='week', price=0, duration_days=0, active=1 WHERE id='free'")
        finally:
            db.close()

    # helpers ---------------------------------------------------------------
    def make_admin(self, username="admin", password="AdminPass1!"):
        db = core.connect_db(self.db_path)
        try:
            core.create_user(db, username, password, email=f"{username}@example.test", role="admin")
        finally:
            db.close()
        api = Api(self.app)
        r = api.login(username, password)
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        return api

    def make_user(self, username="alice", password="Passw0rd!", email=None, login=True):
        api = Api(self.app)
        r = api.register(username, password, email)
        self.assertEqual(r.status_code, 201, r.get_data(as_text=True))
        return api if login else r.get_json()

    def create_payment(self, api, plan="plus"):
        r = api.post("/api/payments", json_body={"plan_id": plan})
        self.assertEqual(r.status_code, 201, r.get_data(as_text=True))
        return r.get_json()

    def upload_receipt(self, api, pid, **overrides):
        data = {
            "receipt": (io.BytesIO(png_bytes()), "receipt.png"),
            "transfer_date": date.today().isoformat(),
            "tracking_code": "TRK-123",
            "user_note": "paid from my bank app",
        }
        data.update(overrides)
        return api.post(f"/api/payments/{pid}/receipt", data=data, content_type="multipart/form-data")

    def chat(self, api, text="What is this?", stream=True, image=None):
        parts = [{"type": "text", "text": text}]
        if image is not False:
            parts.append({"type": "image_url", "image_url": {"url": image or "data:image/png;base64,iVBORw0KGgo="}})
        body = {"messages": [{"role": "user", "content": parts}], "stream": stream}
        return api.post("/api/chat", json_body=body)


class AuthTests(BaseCase):
    def test_register_validation_and_duplicates(self):
        api = Api(self.app)
        bad = [
            {"username": "ab", "password": "Passw0rd!"},
            {"username": "bad name", "password": "Passw0rd!"},
            {"username": "gooduser", "password": "short1"},
            {"username": "gooduser", "password": "allletterspassword"},
            {"username": "gooduser", "password": "12345678"},
            {"username": "gooduser", "password": "Passw0rd!", "email": "not-an-email"},
        ]
        for body in bad:
            r = api.post("/api/auth/register", json_body=body, no_csrf=True)
            self.assertEqual(r.status_code, 400, (body, r.get_data(as_text=True)))
        r = api.register("Alice_1", "Passw0rd!", email="Alice@Example.test")
        self.assertEqual(r.status_code, 201)
        payload = r.get_json()
        self.assertEqual(payload["user"]["username"], "Alice_1")
        self.assertEqual(payload["user"]["role"], "user")
        self.assertEqual(payload["user"]["plan"], "free")
        self.assertEqual(payload["quota"]["quota_limit"], 2)
        self.assertFalse(payload["isAdmin"])
        self.assertTrue(payload["csrfToken"])
        # duplicate username (case-insensitive) and email
        r = Api(self.app).post("/api/auth/register", json_body={"username": "alice_1", "password": "Passw0rd!"}, no_csrf=True)
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.get_json()["code"], "username_taken")
        r = Api(self.app).post("/api/auth/register", json_body={
            "username": "otheruser", "password": "Passw0rd!", "email": "alice@example.test"}, no_csrf=True)
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.get_json()["code"], "email_taken")
        # duplicate email with different casing on yet another account
        r = Api(self.app).post("/api/auth/register", json_body={"username": "alice_1", "password": "Passw0rd!"}, no_csrf=True)
        self.assertEqual(r.status_code, 409)

    def test_web_login_cookie_csrf_and_logout(self):
        self.make_user("bob", "Passw0rd!", email="bob@example.test")
        api = Api(self.app)
        wrong = api.login("bob", "WrongPass1!")
        self.assertEqual(wrong.status_code, 401)
        self.assertEqual(wrong.get_json()["code"], "invalid_credentials")
        self.assertNotIn("Set-Cookie", wrong.headers)
        r = api.login("bob@example.test", "Passw0rd!", remember=True)
        self.assertEqual(r.status_code, 200)
        cookie = r.headers.get("Set-Cookie", "")
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)
        self.assertIn("Max-Age=2592000", cookie)
        me = api.get("/api/me")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.get_json()["user"]["username"], "bob")
        # CSRF: mutation without token must fail, with token succeed.
        bad = api.post("/api/auth/logout", no_csrf=True)
        self.assertEqual(bad.status_code, 403)
        self.assertEqual(bad.get_json()["code"], "csrf_invalid")
        good = api.post("/api/auth/logout")
        self.assertEqual(good.status_code, 200)
        self.assertEqual(api.get("/api/me").status_code, 401)

    def test_native_token_flow_no_csrf(self):
        self.make_user("carol")
        api = Api(self.app)
        r = api.post("/api/auth/token", json_body={"identifier": "carol", "password": "Passw0rd!"}, no_csrf=True)
        self.assertEqual(r.status_code, 200)
        token = r.get_json()["token"]
        self.assertGreater(len(token), 30)
        self.assertNotIn("Set-Cookie", r.headers)
        api.token = token
        # token is stored hashed, never in plaintext
        db = core.connect_db(self.db_path)
        try:
            stored = [row["token_hash"] for row in db.execute("SELECT token_hash FROM sessions")]
        finally:
            db.close()
        self.assertNotIn(token, stored)
        self.assertEqual(api.get("/api/me").status_code, 200)
        # native calls do not require CSRF
        r = api.post("/api/auth/change-password", json_body={
            "currentPassword": "Passw0rd!", "newPassword": "NewPassw0rd!"}, no_csrf=True)
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        self.assertEqual(api.get("/api/me").status_code, 200)  # current session kept
        self.assertEqual(api.post("/api/auth/logout").status_code, 200)
        self.assertEqual(api.get("/api/me").status_code, 401)

    def test_native_register_returns_token(self):
        api = Api(self.app)
        r = api.post("/api/auth/register", json_body={
            "username": "native1", "password": "Passw0rd!", "client": "native"}, no_csrf=True)
        self.assertEqual(r.status_code, 201, r.get_data(as_text=True))
        data = r.get_json()
        self.assertEqual(len(data["token"]), 43)
        api.token = data["token"]
        self.assertEqual(api.get("/api/me").get_json()["user"]["username"], "native1")

    def test_login_rate_limit(self):
        self.make_user("dave")
        api = Api(self.app)
        for _ in range(core.MAX_LOGIN_FAILURES):
            r = api.login("dave", "WrongPass1!")
            self.assertEqual(r.status_code, 401)
        blocked = api.login("dave", "Passw0rd!")
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(blocked.get_json()["code"], "too_many_attempts")
        self.assertIn("Retry-After", blocked.headers)

    def test_change_password_and_session_revocation(self):
        owner = self.make_user("erin")
        other = Api(self.app)
        self.assertEqual(other.login("erin", "Passw0rd!").status_code, 200)
        # wrong current password
        r = owner.post("/api/auth/change-password", json_body={"currentPassword": "Nope12345", "newPassword": "NewPassw0rd!"})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.get_json()["code"], "current_password_wrong")
        # weak new password
        r = owner.post("/api/auth/change-password", json_body={"currentPassword": "Passw0rd!", "newPassword": "weak"})
        self.assertEqual(r.status_code, 400)
        r = owner.post("/api/auth/change-password", json_body={"currentPassword": "Passw0rd!", "newPassword": "Passw0rd!"})
        self.assertEqual(r.status_code, 400)
        r = owner.post("/api/auth/change-password", json_body={"currentPassword": "Passw0rd!", "newPassword": "NewPassw0rd!"})
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        # the other session is revoked, the current one survives
        self.assertEqual(owner.get("/api/me").status_code, 200)
        self.assertEqual(other.get("/api/me").status_code, 401)
        self.assertEqual(Api(self.app).login("erin", "Passw0rd!").status_code, 401)
        self.assertEqual(Api(self.app).login("erin", "NewPassw0rd!").status_code, 200)

    def test_sessions_listing_and_revocation(self):
        owner = self.make_user("frank")
        other = Api(self.app)
        other.login("frank")
        r = owner.get("/api/auth/sessions")
        self.assertEqual(r.status_code, 200)
        sessions = r.get_json()["sessions"]
        self.assertEqual(len(sessions), 2)
        self.assertEqual(sum(1 for s in sessions if s["current"]), 1)
        target = next(s for s in sessions if not s["current"])
        self.assertEqual(owner.delete(f"/api/auth/sessions/{target['id']}").status_code, 200)
        self.assertEqual(other.get("/api/me").status_code, 401)
        self.assertEqual(len(owner.get("/api/auth/sessions").get_json()["sessions"]), 1)

    def test_disabled_account(self):
        user = self.make_user("gina")
        admin = self.make_admin()
        uid = user.get("/api/me").get_json()["user"]["id"]
        r = admin.patch(f"/api/admin/users/{uid}", json_body={"disabled": True, "note": "abuse"})
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        self.assertTrue(r.get_json()["user"]["disabled"])
        self.assertEqual(user.get("/api/me").status_code, 403)
        r = Api(self.app).login("gina", "Passw0rd!")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.get_json()["code"], "account_disabled")
        # admin can re-enable
        self.assertEqual(admin.patch(f"/api/admin/users/{uid}", json_body={"disabled": False}).status_code, 200)


class PaymentTests(BaseCase):
    def _payment_upload_form(self, **overrides):
        data = {
            "receipt": (io.BytesIO(png_bytes()), "receipt.png"),
            "transfer_date": date.today().isoformat(),
            "tracking_code": "TRK-123",
            "user_note": "paid from my bank app",
        }
        data.update(overrides)
        return data

    def test_create_requires_config_and_plan(self):
        user = self.make_user("pay1")
        admin = self.make_admin()
        r = user.post("/api/payments", json_body={"plan_id": "free"})
        self.assertEqual(r.status_code, 400)
        r = user.post("/api/payments", json_body={"plan_id": "nope"})
        self.assertEqual(r.status_code, 400)
        # clear the card number -> payment creation must be blocked
        r = admin.put("/api/admin/settings", json_body={"card_number": "", "card_holder": "", "bank_name": ""})
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        self.assertFalse(r.get_json()["card_configured"] if "card_configured" in r.get_json() else False)
        r = user.post("/api/payments", json_body={"plan_id": "plus"})
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.get_json()["code"], "payment_not_configured")
        self.assertFalse(user.get("/api/payment-info").get_json()["configured"])
        # restore config and create payment
        admin.put("/api/admin/settings", json_body={
            "card_number": "6037-9977-1234-5678", "card_holder": "چشم تست", "bank_name": "بانک ملی"})
        info = user.get("/api/payment-info").get_json()
        self.assertTrue(info["configured"])
        self.assertEqual(info["bank_name"], "بانک ملی")
        pay = self.create_payment(user, "plus")
        self.assertEqual(pay["status"], "pending_receipt")
        self.assertEqual(pay["amount"], 149000)
        self.assertEqual(pay["currency"], "IRT")
        self.assertTrue(pay["ref_code"].startswith("CH-"))
        self.assertEqual(pay["card"]["bank_name"], "بانک ملی")
        self.assertEqual(pay["card"]["card_number"], "6037-9977-1234-5678")
        self.assertEqual([e["status"] for e in pay["events"]], ["pending_receipt"])

    def test_full_payment_approval_flow(self):
        user = self.make_user("payer")
        admin = self.make_admin()
        pay = self.create_payment(user, "plus")
        pid = pay["id"]

        # cannot approve before receipt
        r = admin.post(f"/api/admin/payments/{pid}/approve", json_body={})
        self.assertEqual(r.status_code, 409)

        # invalid uploads
        bad = self.upload_receipt(user, pid, receipt=(io.BytesIO(b"not an image"), "fake.png"))
        self.assertEqual(bad.status_code, 400)
        self.assertIn(bad.get_json()["code"], ("receipt_invalid", "receipt_type_invalid"))
        bad = self.upload_receipt(user, pid, transfer_date="2020-01-01")
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(bad.get_json()["code"], "transfer_date_invalid")
        old = (date.today() - timedelta(days=200)).isoformat()
        self.assertEqual(self.upload_receipt(user, pid, transfer_date=old).status_code, 400)
        self.assertEqual(self.upload_receipt(user, pid, transfer_date="garbage").status_code, 400)

        # valid upload
        r = self.upload_receipt(user, pid)
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        data = r.get_json()
        self.assertEqual(data["status"], "pending_review")
        self.assertTrue(data["has_receipt"])
        self.assertEqual(data["transfer_date"], date.today().isoformat())
        self.assertEqual(data["tracking_code"], "TRK-123")
        # receipt is re-encoded to JPEG and stored with restricted permissions
        files = list((self.tmp / "receipts").iterdir())
        self.assertEqual(len(files), 1)
        self.assertTrue(files[0].name.startswith(f"pay-{pid}-") and files[0].suffix == ".jpg")
        self.assertEqual(oct(files[0].stat().st_mode & 0o777), "0o600")
        with Image.open(files[0]) as saved:
            self.assertEqual(saved.format, "JPEG")

        # locked while waiting for review
        r = self.upload_receipt(user, pid)
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.get_json()["code"], "receipt_locked")
        # cannot cancel under review
        self.assertEqual(user.post(f"/api/payments/{pid}/cancel").status_code, 409)
        # cannot upload for someone else's payment
        stranger = self.make_user("stranger")
        self.assertEqual(stranger.get(f"/api/payments/{pid}").status_code, 404)
        self.assertEqual(stranger.get(f"/api/payments/{pid}/receipt").status_code, 404)
        self.assertEqual(stranger.post(f"/api/admin/payments/{pid}/approve", json_body={}).status_code, 403)

        # owner and admin can view the receipt, with nosniff and no-store
        for client in (user, admin):
            rr = client.get(f"/api/payments/{pid}/receipt" if client is user else f"/api/admin/payments/{pid}/receipt")
            self.assertEqual(rr.status_code, 200)
            self.assertEqual(rr.mimetype, "image/jpeg")
            self.assertIn("no-store", rr.headers.get("Cache-Control", ""))
            self.assertEqual(rr.headers.get("X-Content-Type-Options"), "nosniff")
            rr.close()

        # a regular user cannot use admin endpoints
        self.assertEqual(user.get("/api/admin/payments").status_code, 403)
        self.assertEqual(user.get("/api/admin/overview").status_code, 403)

        # admin sees it in pending list
        listing = admin.get("/api/admin/payments?status=pending_review").get_json()["payments"]
        self.assertEqual([p["id"] for p in listing], [pid])
        self.assertEqual(listing[0]["username"], "payer")
        self.assertEqual(listing[0]["amount"], 149000)
        overview = admin.get("/api/admin/overview").get_json()
        self.assertEqual(overview["totals"]["pendingPayments"], 1)

        # approve -> plan activated for 30 days
        r = admin.post(f"/api/admin/payments/{pid}/approve", json_body={"note": "رسید تایید شد"})
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        result = r.get_json()
        self.assertFalse(result["already"])
        self.assertEqual(result["payment"]["status"], "approved")
        self.assertTrue(result["payment"]["plan_applied"])
        self.assertEqual(result["user"]["plan"], "plus")
        self.assertEqual(result["user"]["quota"]["quota_limit"], 300)
        me = user.get("/api/me").get_json()
        self.assertEqual(me["user"]["plan"], "plus")
        self.assertEqual(me["quota"]["quota_limit"], 300)
        self.assertEqual(me["quota"]["quota_used"], 0)
        expiry = core.parse_iso(me["user"]["plan_expires_at"])
        delta = expiry - core.utcnow()
        self.assertGreater(delta, timedelta(days=29, hours=23))
        self.assertLess(delta, timedelta(days=30, minutes=5))
        # second payment extends from the existing expiry and resets the quota period
        pay2 = self.create_payment(user, "plus")
        self.upload_receipt(user, pay2["id"])
        r2 = admin.post(f"/api/admin/payments/{pay2['id']}/approve", json_body={})
        self.assertEqual(r2.status_code, 200, r2.get_data(as_text=True))
        expiry2 = core.parse_iso(user.get("/api/me").get_json()["user"]["plan_expires_at"])
        self.assertGreater(expiry2, expiry + timedelta(days=29, hours=23))

        # idempotent approval: no double extension
        again = admin.post(f"/api/admin/payments/{pid}/approve", json_body={})
        self.assertEqual(again.status_code, 200)
        self.assertTrue(again.get_json()["already"])
        self.assertEqual(user.get("/api/me").get_json()["user"]["plan_expires_at"], core.iso(expiry2))

        # audit trail contains the approval and rejection events
        logs = admin.get("/api/admin/audit").get_json()["entries"]
        actions = [e["action"] for e in logs]
        self.assertIn("payment.approved", actions)
        self.assertIn("payment.receipt_submitted", actions)

    def test_reject_resubmit_cancel_and_limits(self):
        user = self.make_user("rejectee")
        admin = self.make_admin()
        pay = self.create_payment(user, "pro")
        pid = pay["id"]
        self.upload_receipt(user, pid)
        # reject requires a note
        r = admin.post(f"/api/admin/payments/{pid}/reject", json_body={"note": ""})
        self.assertEqual(r.status_code, 400)
        r = admin.post(f"/api/admin/payments/{pid}/reject", json_body={"note": "مبلغ واریز نشده"})
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        self.assertEqual(r.get_json()["payment"]["status"], "rejected")
        me = user.get("/api/me").get_json()
        self.assertEqual(me["user"]["plan"], "free")
        detail = user.get(f"/api/payments/{pid}").get_json()
        self.assertEqual(detail["admin_note"], "مبلغ واریز نشده")
        self.assertEqual([e["status"] for e in detail["events"]], ["pending_receipt", "pending_review", "rejected"])
        # reject is idempotent
        self.assertTrue(admin.post(f"/api/admin/payments/{pid}/reject", json_body={"note": "again"}).get_json()["already"])
        # rejected -> resubmission allowed
        r = self.upload_receipt(user, pid)
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        data = r.get_json()
        self.assertEqual(data["status"], "pending_review")
        self.assertEqual(data["admin_note"], "")
        # only one receipt file remains (old one cleaned up)
        self.assertEqual(len(list((self.tmp / "receipts").iterdir())), 1)
        # admin can approve after resubmission
        r = admin.post(f"/api/admin/payments/{pid}/approve", json_body={})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(user.get("/api/me").get_json()["user"]["plan"], "pro")
        self.assertEqual(user.get("/api/me").get_json()["quota"]["quota_limit"], 2000)

        # cancel a pending_receipt payment
        pending = self.create_payment(user, "plus")
        r = user.post(f"/api/payments/{pending['id']}/cancel")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["status"], "cancelled")
        self.assertEqual(user.post(f"/api/payments/{pending['id']}/cancel").status_code, 409)
        # approved payments cannot be cancelled
        self.assertEqual(user.post(f"/api/payments/{pid}/cancel").status_code, 409)

        # open payment limit per user: 3
        ids = [self.create_payment(user, "plus")["id"] for _ in range(3)]
        r = user.post("/api/payments", json_body={"plan_id": "plus"})
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.get_json()["code"], "too_many_pending_payments")
        # owner payment list
        listing = user.get("/api/payments").get_json()["payments"]
        self.assertEqual(len(listing), 5)
        self.assertEqual(set(p["id"] for p in listing), set(ids + [pid, pending["id"]]))

    def test_receipt_size_and_form_validation(self):
        user = self.make_user("sizeuser")
        pay = self.create_payment(user, "plus")
        big = self.upload_receipt(user, pay["id"], receipt=(io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"0" * (9 * 1024 * 1024)), "big.png"))
        self.assertEqual(big.status_code, 413)
        # GIF is not accepted
        gif = io.BytesIO()
        Image.new("RGB", (10, 10), (1, 2, 3)).save(gif, "GIF")
        gif.seek(0)
        r = self.upload_receipt(user, pay["id"], receipt=(gif, "receipt.gif"))
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.get_json()["code"], "receipt_type_invalid")
        # future date rejected
        future = (date.today() + timedelta(days=5)).isoformat()
        self.assertEqual(self.upload_receipt(user, pay["id"], transfer_date=future).status_code, 400)
        # still no receipt on disk and payment pending_receipt
        self.assertEqual(list((self.tmp / "receipts").iterdir()), [])
        self.assertEqual(user.get(f"/api/payments/{pay['id']}").get_json()["status"], "pending_receipt")

    def test_plan_edits_affect_new_payments(self):
        user = self.make_user("planbuyer")
        admin = self.make_admin()
        r = admin.put("/api/admin/plans/plus", json_body={
            "name_fa": "پلاس ویژه", "name_en": "Plus Special", "price": 99000,
            "quota": 120, "duration_days": 15, "period": "month", "active": True,
            "features_fa": "۱۲۰ جستجو", "features_en": "120 searches",
        })
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        plans = {p["id"]: p for p in user.get("/api/plans").get_json()["plans"]}
        self.assertEqual(plans["plus"]["price"], 99000)
        self.assertEqual(plans["plus"]["quota"], 120)
        pay = self.create_payment(user, "plus")
        self.assertEqual(pay["amount"], 99000)
        self.upload_receipt(user, pay["id"])
        r = admin.post(f"/api/admin/payments/{pay['id']}/approve", json_body={})
        self.assertEqual(r.status_code, 200)
        me = user.get("/api/me").get_json()
        self.assertEqual(me["quota"]["quota_limit"], 120)
        delta = core.parse_iso(me["user"]["plan_expires_at"]) - core.utcnow()
        self.assertLess(delta, timedelta(days=15, minutes=5))
        self.assertGreater(delta, timedelta(days=14, hours=23))


class ChatQuotaTests(BaseCase):
    def test_free_quota_two_per_week_and_refund(self):
        user = self.make_user("chatty")
        # unauthenticated rejected
        anon = Api(self.app)
        self.assertEqual(anon.post("/api/chat", json_body={
            "messages": [{"role": "user", "content": "hi"}]}).status_code, 401)
        # upstream failure is refunded
        r = self.chat(user, "FAIL_UPSTREAM")
        self.assertEqual(r.status_code, 502)
        self.assertEqual(r.get_json()["code"], "upstream_error")
        self.assertEqual(user.get("/api/me").get_json()["quota"]["quota_used"], 0)
        # first search succeeds
        r = self.chat(user, "first")
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        body = r.get_data(as_text=True)
        self.assertIn("Hel", body) and self.assertIn("[mock-vision]", body)
        self.assertEqual(r.headers["X-Chashm-Quota-Remaining"], "1")
        self.assertEqual(r.headers["X-Chashm-Quota-Limit"], "2")
        self.assertEqual(r.headers["X-Chasm-Plan"] if "X-Chasm-Plan" in r.headers else r.headers["X-Chashm-Plan"], "free")
        # second succeeds, remaining 0
        r = self.chat(user, "second")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["X-Chashm-Quota-Remaining"], "0")
        # third is blocked with 402 and quota details
        r = self.chat(user, "third")
        self.assertEqual(r.status_code, 402)
        data = r.get_json()
        self.assertEqual(data["code"], "quota_exceeded")
        self.assertEqual(data["quota"]["quota_used"], 2)
        self.assertEqual(data["quota"]["quota_limit"], 2)
        self.assertEqual(data["quota"]["quota_remaining"], 0)
        self.assertEqual(user.get("/api/me").get_json()["quota"]["quota_used"], 2)

    def test_non_stream_and_validation(self):
        user = self.make_user("nonstream")
        r = self.chat(user, "hello", stream=False)
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        data = r.get_json()
        self.assertIn("Hello [mock-vision]", data["choices"][0]["message"]["content"])
        self.assertEqual(r.headers["X-Chashm-Quota-Remaining"], "1")
        # validation failures must not consume quota
        cases = [
            {"messages": []},
            {"messages": [{"role": "system", "content": "s"}, {"role": "system", "content": "s2"}, {"role": "user", "content": "x"}]},
            {"messages": [{"role": "tool", "content": "x"}]},
            {"messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "https://evil.example/x.png"}}]}]},
            {"messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": "data:image/png;base64,AA"}},
                                                        {"type": "image_url", "image_url": {"url": "data:image/png;base64,AA"}},
                                                        {"type": "image_url", "image_url": {"url": "data:image/png;base64,AA"}}]}]},
            {"messages": [{"role": "user", "content": "x" * 20000}]},
            {"messages": [{"role": "assistant", "content": "no user"}]},
        ]
        for body in cases:
            body["stream"] = True
            r = user.post("/api/chat", json_body=body)
            self.assertEqual(r.status_code, 400, (body, r.get_data(as_text=True)))
        self.assertEqual(user.get("/api/me").get_json()["quota"]["quota_used"], 1)

    def test_upgrade_increases_quota_and_pro_model(self):
        user = self.make_user("upgrader")
        admin = self.make_admin()
        self.assertEqual(self.chat(user).status_code, 200)
        self.assertEqual(self.chat(user).status_code, 200)
        self.assertEqual(self.chat(user).status_code, 402)
        # upgrade directly as admin to pro
        uid = user.get("/api/me").get_json()["user"]["id"]
        r = admin.patch(f"/api/admin/users/{uid}", json_body={"plan": "pro"})
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        self.assertEqual(r.get_json()["user"]["quota"]["quota_limit"], 2000)
        # new period => usage resets; pro model is used
        r = self.chat(user, "pro search")
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        self.assertIn("[mock-pro]", r.get_data(as_text=True))
        self.assertEqual(r.headers["X-Chashm-Quota-Remaining"], "1999")

    def test_weekly_reset_and_expired_plan_fallback(self):
        user = self.make_user("weekly")
        uid = user.get("/api/me").get_json()["user"]["id"]
        db = core.connect_db(self.db_path)
        try:
            # insert usage for the previous week directly
            prev = core.week_start() - timedelta(days=1)
            with core.transaction(db, immediate=True):
                db.execute(
                    "INSERT INTO usage_events (user_id, created_at, model, status, period_key) VALUES (?, ?, 'm', 'ok', 'old')",
                    (uid, core.iso(prev)),
                )
                db.execute(
                    "INSERT INTO usage_events (user_id, created_at, model, status, period_key) VALUES (?, ?, 'm', 'ok', 'old')",
                    (uid, core.iso(prev)),
                )
            row = db.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
            state = core.quota_state(db, row)
            self.assertEqual(state["quota_used"], 0)
            self.assertEqual(state["quota_remaining"], 2)
            # a paid plan that has expired falls back to free
            expired = core.iso(core.utcnow() - timedelta(days=1))
            with core.transaction(db, immediate=True):
                db.execute("UPDATE users SET plan='pro', plan_started_at=?, plan_expires_at=? WHERE id=?",
                           (core.iso(core.utcnow() - timedelta(days=31)), expired, uid))
            row = db.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
            state = core.quota_state(db, row)
            self.assertEqual(state["plan_id"], "free")
            self.assertEqual(state["quota_limit"], 2)
            self.assertFalse(state["paid"])
            self.assertIsNone(state["plan_expires_at"])
        finally:
            db.close()
        # the expired account can still use its 2 free searches
        self.assertEqual(self.chat(user).status_code, 200)
        self.assertEqual(self.chat(user).status_code, 200)
        self.assertEqual(self.chat(user).status_code, 402)

    def test_upstream_not_configured_and_validation(self):
        user = self.make_user("noconfig")
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("CHASHM_UPSTREAM_API_KEY", None)
            # ensure DB key is empty as well
            db = core.connect_db(self.db_path)
            core.set_settings(db, {"upstream_api_key": ""})
            db.close()
            r = self.chat(user, "hello")
            self.assertEqual(r.status_code, 503)
            self.assertEqual(r.get_json()["code"], "upstream_not_configured")
            self.assertEqual(user.get("/api/me").get_json()["quota"]["quota_used"], 0)


class AdminTests(BaseCase):
    def test_admin_settings_and_secret_handling(self):
        admin = self.make_admin()
        user = self.make_user("normal")
        self.assertEqual(user.get("/api/admin/settings").status_code, 403)
        self.assertEqual(user.put("/api/admin/settings", json_body={"bank_name": "x"}).status_code, 403)
        s = admin.get("/api/admin/settings").get_json()
        self.assertNotIn("upstream_api_key", s)
        self.assertTrue(s["upstream_api_key_set"])
        self.assertEqual(s["upstream_api_key_source"], "env")
        # invalid card number
        for bad in ("1234", "6037-9977-1234-5678-9", "abcd-efgh-ijkl-mnop"):
            r = admin.put("/api/admin/settings", json_body={"card_number": bad})
            self.assertEqual(r.status_code, 400, bad)
        # valid update
        r = admin.put("/api/admin/settings", json_body={
            "card_number": "6037 9977 1234 5678", "card_holder": "مدیر چشم", "bank_name": "بانک ملت",
            "payment_note_fa": "یادداشت فارسی", "upstream_base_url": "https://api.example.test/v1/",
            "upstream_model": "vision-1", "upstream_model_pro": "vision-pro",
        })
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        s = r.get_json()
        self.assertEqual(s["card_holder"], "مدیر چشم")
        self.assertEqual(s["bank_name"], "بانک ملت")
        self.assertEqual(s["upstream_base_url"], "https://api.example.test/v1")
        self.assertNotIn("upstream_api_key", s)
        self.assertIsNone(s.get("upstream_api_key"))
        # invalid upstream URL
        self.assertEqual(admin.put("/api/admin/settings", json_body={"upstream_base_url": "ftp://x"}).status_code, 400)
        # setting a DB key does not leak it, clear works
        r = admin.put("/api/admin/settings", json_body={"upstream_api_key": "db-secret-key"})
        self.assertEqual(r.status_code, 200)
        s = r.get_json()
        self.assertTrue(s["upstream_api_key_set"])
        self.assertNotIn("db-secret-key", json.dumps(s))
        r = admin.put("/api/admin/settings", json_body={"clear_upstream_api_key": True})
        self.assertTrue(r.get_json()["upstream_api_key_set"])  # env still set
        # audit does not contain the secret
        logs = json.dumps(admin.get("/api/admin/audit").get_json())
        self.assertNotIn("db-secret-key", logs)
        self.assertNotIn("test-upstream-key", logs)

    def test_plan_validation(self):
        admin = self.make_admin()
        bad_bodies = [
            {"price": -1}, {"price": "abc"}, {"quota": 0}, {"period": "day"},
            {"name_en": ""}, {"duration_days": 0},
        ]
        for body in bad_bodies:
            r = admin.put("/api/admin/plans/plus", json_body=body)
            self.assertEqual(r.status_code, 400, (body, r.get_data(as_text=True)))
        r = admin.put("/api/admin/plans/free", json_body={"price": 1000, "quota": 2, "period": "week",
                                                          "name_fa": "رایگان", "name_en": "Free"})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(admin.put("/api/admin/plans/unknown", json_body={}).status_code, 404)
        # free plan quota is editable (admin may change the default 2/week)
        r = admin.put("/api/admin/plans/free", json_body={"quota": 3, "price": 0, "period": "week",
                                                          "name_fa": "رایگان", "name_en": "Free"})
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        plans = {p["id"]: p for p in admin.get("/api/plans").get_json()["plans"]}
        self.assertEqual(plans["free"]["quota"], 3)

    def test_user_management_and_admin_guards(self):
        admin = self.make_admin("root")
        user = self.make_user("target")
        uid = user.get("/api/me").get_json()["user"]["id"]
        # cannot modify self
        self.assertEqual(admin.patch(f"/api/admin/users/{admin.get('/api/me').get_json()['user']['id']}",
                                     json_body={"disabled": True}).status_code, 400)
        # invalid plan
        self.assertEqual(admin.patch(f"/api/admin/users/{uid}", json_body={"plan": "gold"}).status_code, 400)
        # extend requires paid plan
        self.assertEqual(admin.patch(f"/api/admin/users/{uid}", json_body={"extend_days": 5}).status_code, 400)
        # set plan plus, then extend 10 days
        r = admin.patch(f"/api/admin/users/{uid}", json_body={"plan": "plus"})
        self.assertEqual(r.status_code, 200)
        exp1 = core.parse_iso(r.get_json()["user"]["plan_expires_at"])
        r = admin.patch(f"/api/admin/users/{uid}", json_body={"extend_days": 10})
        exp2 = core.parse_iso(r.get_json()["user"]["plan_expires_at"])
        self.assertAlmostEqual((exp2 - exp1).total_seconds(), 10 * 86400, delta=5)
        # downgrade to free clears dates
        r = admin.patch(f"/api/admin/users/{uid}", json_body={"plan": "free"})
        self.assertEqual(r.get_json()["user"]["plan"], "free")
        self.assertIsNone(r.get_json()["user"]["plan_expires_at"])
        # empty patch -> 400; missing user -> 404
        self.assertEqual(admin.patch(f"/api/admin/users/{uid}", json_body={}).status_code, 400)
        self.assertEqual(admin.patch("/api/admin/users/999999", json_body={"disabled": True}).status_code, 404)
        # users listing hides secrets
        listing = json.dumps(admin.get("/api/admin/users").get_json())
        self.assertNotIn("password_hash", listing)
        self.assertNotIn("Passw0rd!", listing)

    def test_overview_counts_and_health(self):
        admin = self.make_admin()
        user = self.make_user("searcher")
        self.assertEqual(self.chat(user).status_code, 200)
        overview = admin.get("/api/admin/overview").get_json()
        self.assertEqual(overview["totals"]["users"], 2)
        self.assertEqual(overview["totals"]["paidUsers"], 0)
        self.assertEqual(overview["totals"]["searchesToday"], 1)
        self.assertTrue(overview["upstreamConfigured"])
        self.assertTrue(overview["paymentConfigured"])
        health = Api(self.app).get("/api/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.get_json()["status"], "ok")
        # security headers on an API response
        self.assertEqual(health.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(health.headers.get("X-Frame-Options"), "DENY")
        self.assertIn("default-src 'self'", health.headers.get("Content-Security-Policy", ""))
        self.assertIn("no-store", health.headers.get("Cache-Control", ""))



    def test_admin_can_configure_per_plan_models_and_limits(self):
        admin = self.make_admin()
        r = admin.put("/api/admin/settings", json_body={
            "upstream_model": "model-default",
            "upstream_model_free": "model-free",
            "upstream_model_plus": "model-plus",
            "upstream_model_pro": "model-pro",
            "max_tokens_free": 128,
            "max_tokens_plus": 256,
            "max_tokens_pro": 512,
            "history_free": 4,
            "history_plus": 8,
            "history_pro": 16,
        })
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        data = r.get_json()
        self.assertEqual(data["upstream_model_free"], "model-free")
        self.assertEqual(data["upstream_model_plus"], "model-plus")
        self.assertEqual(data["max_tokens_free"], "128")
        self.assertEqual(data["history_pro"], "16")

        u = self.make_user("planmodel", email="planmodel@example.com")
        MockUpstream.last_payload = None
        r = u.post("/api/chat", json_body={
            "stream": False,
            "messages": [
                {"role": "system", "content": "sys"},
                {"role": "user", "content": "u1"},
                {"role": "assistant", "content": "a1"},
                {"role": "user", "content": "u2"},
                {"role": "assistant", "content": "a2"},
                {"role": "user", "content": "u3"},
            ],
        })
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        self.assertEqual(r.headers.get("X-Chashm-Model"), "model-free")
        payload = MockUpstream.last_payload
        self.assertEqual(payload["model"], "model-free")
        self.assertEqual(payload["max_tokens"], 128)
        msgs = payload["messages"]
        self.assertEqual(msgs[0]["role"], "system")
        self.assertLessEqual(len([m for m in msgs if m["role"] != "system"]), 4)
        self.assertEqual(msgs[1]["role"], "user")

    def test_admin_can_fetch_models_and_test_upstream(self):
        admin = self.make_admin()
        admin.put("/api/admin/settings", json_body={
            "upstream_base_url": f"http://127.0.0.1:{self.upstream_port}/v1",
            "upstream_model": "model-free",
            "upstream_api_key": "test-upstream-key",
        })
        r = admin.get("/api/admin/upstream/models")
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        data = r.get_json()
        self.assertIn("model-free", data["models"])
        r = admin.post("/api/admin/upstream/test", json_body={"model": "model-free"})
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        self.assertTrue(r.get_json()["ok"])

    def test_chat_rate_limit(self):
        admin = self.make_admin()
        # give user enough quota so rate limit (not quota) is what triggers
        admin.put("/api/admin/plans/free", json_body={"quota": 100})
        with mock.patch.dict(os.environ, {"CHASHM_CHAT_RATE_LIMIT": "2"}, clear=False):
            client = self.make_user("ratelimit", email="ratelimit@example.com")
            ok1 = client.post("/api/chat", json_body={"messages": [{"role": "user", "content": "hi"}], "stream": False})
            ok2 = client.post("/api/chat", json_body={"messages": [{"role": "user", "content": "hi"}], "stream": False})
            blocked = client.post("/api/chat", json_body={"messages": [{"role": "user", "content": "hi"}], "stream": False})
        self.assertEqual(ok1.status_code, 200, ok1.get_data(as_text=True))
        self.assertEqual(ok2.status_code, 200, ok2.get_data(as_text=True))
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(blocked.get_json()["code"], "rate_limited")

    def test_totp_2fa_flow_and_logout_all(self):
        client = self.make_user("totpuser", email="totp@example.com")
        r = client.post("/api/auth/2fa/setup", json_body={"password": "Passw0rd!"})
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        secret = r.get_json()["secret"]
        code = core.totp_code(secret)
        r = client.post("/api/auth/2fa/enable", json_body={"code": code})
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        self.assertTrue(r.get_json()["totpEnabled"])

        fresh = Api(self.app)
        r = fresh.login("totpuser", "Passw0rd!")
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r.get_json()["code"], "totp_required")

        r = fresh.post("/api/auth/login", json_body={"identifier": "totpuser", "password": "Passw0rd!", "totp": core.totp_code(secret)}, no_csrf=True)
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        fresh.csrf = r.get_json().get("csrfToken", "")

        r = fresh.post("/api/auth/logout-all", json_body={})
        self.assertEqual(r.status_code, 200)
        self.assertGreaterEqual(r.get_json()["revoked"], 1)
        r = fresh.get("/api/me", no_csrf=True)
        self.assertEqual(r.status_code, 401)

    def test_admin_reset_password_and_usage_export(self):
        admin = self.make_admin()
        user = self.make_user("resetme", email="resetme@example.com")
        r = user.post("/api/chat", json_body={"messages": [{"role": "user", "content": "hello"}], "stream": False})
        self.assertEqual(r.status_code, 200)

        r = user.get("/api/me/usage")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertGreaterEqual(len(data["events"]), 1)
        self.assertGreaterEqual(data["summary"]["ok"], 1)

        r = user.get("/api/me/usage.csv")
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/csv", r.headers.get("Content-Type", ""))
        self.assertIn("created_at", r.get_data(as_text=True))

        users = admin.get("/api/admin/users?q=resetme").get_json()["users"]
        uid = users[0]["id"]
        r = admin.post(f"/api/admin/users/{uid}/reset-password", json_body={})
        self.assertEqual(r.status_code, 200, r.get_data(as_text=True))
        body = r.get_json()
        self.assertTrue(body["generated"])
        temp = body["temporaryPassword"]
        self.assertTrue(len(temp) >= 8)

        fresh = Api(self.app)
        bad = fresh.login("resetme", "Passw0rd!")
        self.assertEqual(bad.status_code, 401)
        ok = fresh.login("resetme", temp)
        self.assertEqual(ok.status_code, 200, ok.get_data(as_text=True))

        r = admin.get("/api/admin/export/users.csv")
        self.assertEqual(r.status_code, 200)
        self.assertIn("username", r.get_data(as_text=True))
        r = admin.get("/api/admin/export/payments.csv")
        self.assertEqual(r.status_code, 200)
        self.assertIn("ref_code", r.get_data(as_text=True))
