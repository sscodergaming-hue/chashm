#!/usr/bin/env python3
"""Offscreen static/UI smoke tests for Chashm.

Run from the repository root:

    QT_QPA_PLATFORM=offscreen python3 tests/test_offscreen.py

These tests never open the fullscreen overlay, never capture the screen and
never contact a real API. Network code is exercised against a local mock HTTP
server; configuration is written to a temporary directory.

Requires PySide6, the same dependency as the app itself.
"""
import json
import os
import socket
import stat
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import overlay as o  # noqa: E402
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QColor, QImage  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv)
tmp = Path(tempfile.mkdtemp(prefix="chashm-test-"))
o.CONFIG_PATH = tmp / "config" / "config.json"


def check_i18n():
    en_keys = set(o.TRANSLATIONS["en"])
    for code in o.UI_LANGS:
        tab = o.TRANSLATIONS[code]
        assert set(tab) == en_keys, (code, en_keys ^ set(tab))
        for key, value in tab.items():
            assert isinstance(value, str) and value.strip(), (code, key)
        o.set_language(code, "auto")
        assert "ZZZ" in o.t("prompt_translate", lang="ZZZ"), code
    assert len(o.LANGS) == 42 and len(o.UI_LANGS) == 19
    assert all(code in o.LANG_BY_CODE for code, *_ in o.LANGS)
    assert len({code for code, *_ in o.LANGS}) == len(o.LANGS)
    assert all(rtl is (code in o.RTL_LANGS) for code, _e, _n, rtl in o.LANGS)
    # Invalid language codes never corrupt the state.
    o.set_language("fa", "auto")
    o.set_language("xx", "nope")
    assert o.UI_LANG == "fa" and o.ANSWER_LANG == "auto"
    o.set_language("en", "auto")
    o.set_language("xx", "nope")
    assert o.UI_LANG == "en" and o.ANSWER_LANG == "auto"
    print("i18n tables: OK")


def check_directions():
    o.set_language("fa", "auto")
    assert o.answer_direction("سلام دنیا") == "rtl"
    assert o.answer_direction("hello") == "ltr"
    assert o.answer_direction("") == "rtl"
    assert o.ui_rtl() is True
    o.set_language("en", "auto")
    assert o.answer_direction("سلام") == "rtl"
    assert o.answer_direction("") == "ltr"
    assert o.ui_rtl() is False
    o.set_language("fa", "en")
    assert o.answer_direction("سلام") == "ltr"
    assert o.ui_rtl() is True and o.ui_input_rtl() is True
    prompt = o.build_system_prompt()
    assert "English" in prompt and "Always reply in English" in prompt
    o.set_language("fa", "auto")
    assert "Persian" in o.build_system_prompt()
    o.set_language("en", "ar")
    assert o.answer_direction("hello") == "rtl" and o.ui_rtl() is False
    assert "Arabic" in o.build_system_prompt()
    print("direction helpers: OK")


def check_markdown():
    src = (
        "# T\n- **a**\n1. b\n> q\n---\n[l](https://x.example)\n`x`\n"
        "```py\nx=1\n```\n<!-- -->"
    )
    rendered = o.md_to_html(src, "rtl", cursor=True)
    assert 'dir="rtl"' in rendered and "direction:rtl" in rendered
    assert "text-align:right" in rendered
    assert "<b>a</b>" in rendered and "1.</b>" in rendered
    assert "white-space:pre-wrap" in rendered and "▍" in rendered
    assert rendered.rstrip().endswith("</div>")
    plain = o.md_to_html("hello", "ltr")
    assert 'dir="ltr"' in plain and "text-align:left" in plain and "▍" not in plain
    # Markdown/HTML in model output is escaped; only http(s) links are linkified.
    safe = o.md_to_html("<script>alert(1)</script> [x](javascript:alert(1))", "ltr")
    assert "<script>" not in safe and "&lt;script&gt;" in safe
    assert 'href="javascript' not in safe and 'href="https://x.example"' in rendered
    print("markdown: OK")


def check_config():
    assert o.valid_base_url("https://api.gapgpt.ir/v1")
    assert o.valid_base_url("http://127.0.0.1:8080/v1")
    assert not o.valid_base_url("ftp://x")
    assert not o.valid_base_url("not a url")
    assert not o.valid_base_url("")

    o.save_config({
        "baseUrl": "https://api.example/v1",
        "apiKey": "sk-test-1234567890",
        "model": "m1",
        "uiLang": "en",
        "answerLang": "ar",
    })
    assert stat.S_IMODE(o.CONFIG_PATH.stat().st_mode) == 0o600
    leftovers = [p.name for p in o.CONFIG_PATH.parent.iterdir() if p.name != "config.json"]
    assert not leftovers, leftovers
    cfg = o.load_config()
    assert cfg["uiLang"] == "en" and cfg["answerLang"] == "ar" and cfg["model"] == "m1"

    # A legacy file saved with looser permissions is tightened on load.
    os.chmod(o.CONFIG_PATH, 0o644)
    o.load_config()
    assert stat.S_IMODE(o.CONFIG_PATH.stat().st_mode) == 0o600

    # Wrong types fall back safely.
    o.CONFIG_PATH.write_text(json.dumps({
        "baseUrl": 5, "model": 7, "apiKey": [], "uiLang": "zz", "answerLang": "nope",
    }), encoding="utf-8")
    cfg = o.load_config()
    assert cfg["baseUrl"] == o.DEFAULT_BASE_URL and cfg["model"] == "" and cfg["apiKey"] == ""
    assert cfg["uiLang"] == "fa" and cfg["answerLang"] == "auto"

    o.CONFIG_PATH.write_text("not json", encoding="utf-8")
    cfg = o.load_config()
    assert cfg["baseUrl"] == o.DEFAULT_BASE_URL and cfg["uiLang"] == "fa"
    print("config security/validation: OK")


def check_upstream_helpers():
    assert o._error_detail(json.dumps({"error": {"message": "bad key"}})) == "bad key"
    assert o._error_detail(json.dumps({"error": "oops"})) == "oops"
    assert o._error_detail("plain text") == "plain text"
    assert o._content_text("abc") == "abc"
    assert o._content_text([
        {"type": "text", "text": "a"},
        {"type": "image_url", "image_url": {}},
        {"type": "output_text", "text": "b"},
    ]) == "ab"
    assert o._content_text(None) == ""

    history = [
        {"role": "user", "text": "hi", "image": "data:image/jpeg;base64,AAA"},
        {"role": "assistant", "text": "hello", "image": None},
        {"role": "user", "text": "again", "image": None},
    ]
    messages = o.build_messages(history)
    assert messages[0]["role"] == "system"
    assert messages[1]["content"][1]["type"] == "image_url"
    assert messages[2] == {"role": "assistant", "content": "hello"}
    assert messages[3] == {"role": "user", "content": "again"}
    print("upstream helpers: OK")


class MockHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, body, content_type="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.path == "/sse/chat/completions":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            self.wfile.write(b'data: {"choices":[{"delta":{"content":"Hel"}}]}\n\n')
            self.wfile.write(
                b'data: {"choices":[{"delta":{"content":[{"type":"text","text":"lo"}]}}]}\n\n'
            )
            self.wfile.write(b"data: [DONE]\n\n")
        elif self.path == "/plain/chat/completions":
            self._send(200, {"choices": [{"message": {"content": "ok"}}]})
        elif self.path == "/sniff/chat/completions":
            self._send(200, 'data: {"choices":[{"delta":{"content":"sniff"}}]}\n\ndata: [DONE]\n\n', "text/plain")
        elif self.path == "/err/chat/completions":
            self._send(401, {"error": {"message": "invalid key"}})
        elif self.path == "/bad/chat/completions":
            self._send(200, {"error": {"message": "model nope"}})
        else:
            self._send(404, {"error": "not found"})

    def do_GET(self):
        if self.path == "/v1/models":
            self._send(200, {"data": [{"id": "b"}, {"id": "a"}, {"id": "a"}, {"name": "c"}]})
        elif self.path == "/badmodels/models":
            self._send(403, {"error": {"message": "unauthorized"}})
        elif self.path == "/junkmodels/models":
            self._send(200, "not-json", "text/plain")
        else:
            self._send(404, {"error": "not found"})


def check_streaming():
    server = ThreadingHTTPServer(("127.0.0.1", 0), MockHandler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    o.set_language("en", "auto")

    def run_stream(suffix):
        chunks, errors = [], []
        cfg = {"baseUrl": f"http://127.0.0.1:{port}{suffix}", "apiKey": "k", "model": "m"}
        o.stream_chat(cfg, [{"role": "user", "content": "hi"}], chunks.append, errors.append)
        return "".join(chunks), errors

    try:
        text, errors = run_stream("/sse")
        assert text == "Hello" and not errors, (text, errors)
        text, errors = run_stream("/plain")
        assert text == "ok" and not errors, (text, errors)
        text, errors = run_stream("/sniff")
        assert text == "sniff" and not errors, (text, errors)
        text, errors = run_stream("/err")
        assert not text and "invalid key" in errors[0] and "HTTP 401" in errors[0], errors
        text, errors = run_stream("/bad")
        assert not text and "model nope" in errors[0], errors
        text, errors = run_stream("/missing")
        assert not text and errors, errors

        ids = o.fetch_models({"baseUrl": f"http://127.0.0.1:{port}/v1", "apiKey": "k"})
        assert ids == ["a", "b", "c"], ids
        try:
            o.fetch_models({"baseUrl": f"http://127.0.0.1:{port}/badmodels", "apiKey": "k"})
            raise AssertionError("expected an error")
        except RuntimeError as exc:
            assert "unauthorized" in str(exc) and "HTTP 403" in str(exc), str(exc)
        try:
            o.fetch_models({"baseUrl": f"http://127.0.0.1:{port}/junkmodels", "apiKey": "k"})
            raise AssertionError("expected an error")
        except RuntimeError as exc:
            assert "not-json" in str(exc), str(exc)
    finally:
        server.shutdown()
        server.server_close()
    print("streaming + model fetching (mock HTTP): OK")


def check_settings_dialog():
    o.set_language("fa", "auto")
    for code in o.UI_LANGS:
        dlg = o.SettingsDialog()
        assert dlg.windowTitle() == "Chashm Settings"
        index = dlg.uiLang.findData(code)
        assert index >= 0
        dlg.uiLang.setCurrentIndex(index)
        assert o.UI_LANG == code, (code, o.UI_LANG)
        assert (dlg.layoutDirection() == Qt.RightToLeft) == (code in o.RTL_LANGS), code
        assert dlg.titleLabel.text() == o.t("settings_title")
        assert dlg.uiLang.count() == len(o.UI_LANGS)
        assert dlg.answerLang.count() == len(o.LANGS) + 1
        assert dlg.answerLang.itemData(0) == "auto"
        answer_index = dlg.answerLang.findData("en")
        assert answer_index > 0
        dlg.answerLang.setCurrentIndex(answer_index)
        assert o.ANSWER_LANG == "en"
        # Live preview keeps the chosen answer language while switching UI language.
        dlg.uiLang.setCurrentIndex(dlg.uiLang.findData("ar"))
        assert o.UI_LANG == "ar" and o.ANSWER_LANG == "en"
        assert dlg.titleLabel.text() == o.t("settings_title")
        # Rejecting restores the original languages.
        dlg.reject()
        assert o.UI_LANG == "fa" and o.ANSWER_LANG == "auto", (code, o.UI_LANG, o.ANSWER_LANG)
        dlg.deleteLater()
    print("settings dialog (all 19 UI languages): OK")


def check_answer_panel():
    o.set_language("fa", "auto")
    panel = o.AnswerPanel()
    assert panel.layoutDirection() == Qt.RightToLeft
    assert int(panel.input.alignment()) & int(Qt.AlignRight)
    image = QImage(64, 40, QImage.Format_RGB32)
    image.fill(QColor("#123456"))
    panel.set_image(image)
    panel.set_model("gpt-4o-mini")
    panel.start_waiting()
    assert panel.busy and not panel.sendBtn.isEnabled()
    for part in ["# سلام\n", "این **تست** است.\n", "- یک\n- دو\n", "1. سه\n"]:
        panel.append_chunk(part)
    panel._render_stream()
    streamed = panel.answer.toHtml()
    assert "▍" in streamed or "▍" in panel.answer.toPlainText()
    panel.stop_waiting()
    panel.finish()
    assert not panel.busy and panel.sendBtn.isEnabled()
    assert "تست" in panel.raw
    assert panel.copyAnswerBtn.isEnabled() and panel.copyImageBtn.isEnabled()
    assert panel.saveImageBtn.isEnabled()
    assert panel.retryBtn.isHidden()
    assert panel.answer.document().begin().blockFormat().alignment() == Qt.AlignRight

    # Copy answer (offscreen Qt clipboard; wl-copy is never called offscreen).
    assert o._wl_copy(b"x") is False
    panel._copy_answer()
    assert QApplication.clipboard().text() == panel.raw
    assert panel.copyAnswerBtn.text() == o.t("copied")

    # Copy image.
    panel._copy_image()
    assert not QApplication.clipboard().image().isNull()
    assert panel.copyImageBtn.text() == o.t("copied_img")

    # Save image using the selected filter to pick the extension.
    class DummyFileDialog:
        target = None
        selected_filter = ""

        @staticmethod
        def getSaveFileName(*_args, **_kwargs):
            return str(DummyFileDialog.target), DummyFileDialog.selected_filter

    old_dialog = o.QFileDialog
    o.QFileDialog = DummyFileDialog
    try:
        DummyFileDialog.target = tmp / "shot"
        DummyFileDialog.selected_filter = "JPEG (*.jpg *.jpeg)"
        panel._save_image()
        assert (tmp / "shot.jpg").exists() and (tmp / "shot.jpg").stat().st_size > 0
        assert panel.saveImageBtn.text() == o.t("saved")
        DummyFileDialog.target = tmp / "shot2.png"
        DummyFileDialog.selected_filter = "PNG (*.png)"
        panel._save_image()
        assert (tmp / "shot2.png").exists()
    finally:
        o.QFileDialog = old_dialog

    # Error + retry signal.
    retried = []
    panel.retryRequested.connect(lambda: retried.append(1))
    panel.show_error("HTTP 401: bad key")
    assert not panel.retryBtn.isHidden() and "HTTP 401" in panel.answer.toPlainText()
    panel._retry()
    assert retried == [1]

    # UI direction follows UI_LANG, never ANSWER_LANG.
    o.set_language("en", "ar")
    panel.retranslate()
    assert panel.layoutDirection() == Qt.LeftToRight
    assert not (int(panel.input.alignment()) & int(Qt.AlignRight))
    assert panel.sendBtn.text() == "Send" and panel.chips[0][0].text() == "What's this?"
    o.set_language("ar", "en")
    panel.retranslate()
    assert panel.layoutDirection() == Qt.RightToLeft
    assert int(panel.input.alignment()) & int(Qt.AlignRight)

    # Translate chip targets the chosen answer language.
    o.set_language("fa", "ja")
    assert "日本語" in o.t("prompt_translate", lang=o.target_lang_native())
    o.set_language("fa", "auto")
    assert "فارسی" in o.t("prompt_translate", lang=o.target_lang_native())
    panel.deleteLater()
    print("answer panel tools/RTL/retry/save: OK")


class ServiceMockHandler(BaseHTTPRequestHandler):
    """Mock Chashm account server for login + quota-enforced chat tests."""

    def log_message(self, *args):
        pass

    def _json(self, code, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _auth(self):
        return self.headers.get("Authorization") == "Bearer tok-123"

    def do_GET(self):
        if self.path == "/api/me":
            if not self._auth():
                self._json(401, {"error": "Your session has expired.", "code": "session_expired"})
                return
            self._json(200, {
                "user": {"id": 1, "username": "sara", "plan": "plus"},
                "quota": {"plan_id": "plus", "quota_limit": 50, "quota_used": 3, "quota_remaining": 47},
                "isAdmin": False,
            })
            return
        self._json(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        try:
            data = json.loads(raw) if raw else {}
        except Exception:
            data = {}
        if self.path == "/api/auth/token":
            if data.get("identifier") == "sara" and data.get("password") == "pass1234":
                self._json(200, {
                    "token": "tok-123",
                    "user": {"id": 1, "username": "sara", "plan": "plus"},
                    "quota": {"plan_id": "plus", "quota_limit": 50, "quota_used": 3, "quota_remaining": 47},
                    "isAdmin": False,
                })
            elif data.get("identifier") == "off":
                self._json(403, {"error": "This account has been disabled. Contact support.",
                                 "code": "account_disabled"})
            elif data.get("identifier") == "spam":
                self._json(429, {"error": "Too many attempts. Try again later.", "code": "too_many_attempts"})
            else:
                self._json(401, {"error": "Incorrect username/email or password.",
                                 "code": "invalid_credentials"})
            return
        if self.path == "/api/auth/logout":
            self._json(200 if self._auth() else 401, {"ok": True})
            return
        if self.path == "/api/chat":
            if not self._auth():
                self._json(401, {"error": "Your session has expired.", "code": "session_expired"})
                return
            msgs = data.get("messages") or []
            last = json.dumps(msgs[-1] if msgs else {}, ensure_ascii=False)
            if "QUOTA" in last:
                self._json(402, {"error": "Your search quota is finished.", "code": "quota_exceeded"})
                return
            if "DISABLED" in last:
                self._json(403, {"error": "disabled", "code": "account_disabled"})
                return
            if "BOOM" in last:
                self._json(502, {"error": "AI service error: upstream down", "code": "upstream_error"})
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Connection", "close")
            self.send_header("X-Chashm-Quota-Remaining", "46")
            self.send_header("X-Chashm-Quota-Limit", "50")
            self.send_header("X-Chashm-Plan", "plus")
            self.send_header("X-Chashm-Model", "mock-pro")
            self.end_headers()
            for part in ("Hel", "lo"):
                chunk = json.dumps({"choices": [{"delta": {"content": part}}]})
                self.wfile.write(f"data: {chunk}\n\n".encode("utf-8"))
            self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
            self.close_connection = True
            return
        self._json(404, {"error": "not found"})


def check_account_mode():
    # --- config defaults & normalization
    o.save_config({
        "mode": "service", "serverUrl": "http://127.0.0.1:9999/", "token": "tok-123",
        "account": {"username": "sara", "plan": "plus", "quota_remaining": 5, "quota_limit": 50},
        "uiLang": "en", "answerLang": "auto",
    })
    cfg = o.load_config()
    assert cfg["mode"] == "service" and cfg["serverUrl"] == "http://127.0.0.1:9999"
    assert cfg["token"] == "tok-123" and cfg["account"]["username"] == "sara"
    assert cfg["account"]["quota_remaining"] == 5 and cfg["account"]["quota_limit"] == 50
    assert o.config_ready(cfg) is True
    # An invalid server URL clears the token instead of sending it anywhere.
    o.CONFIG_PATH.write_text(json.dumps({"mode": "service", "serverUrl": "ftp://bad", "token": "tok-123"}),
                             encoding="utf-8")
    cfg = o.load_config()
    assert cfg["serverUrl"] == o.DEFAULT_SERVER_URL and cfg["token"] == "" and o.config_ready(cfg) is False
    cfg = {"mode": "byok", "baseUrl": "http://127.0.0.1/v1", "apiKey": "k", "model": "m"}
    assert o.config_ready(cfg) is True
    assert o.config_ready({"mode": "byok", "baseUrl": "http://127.0.0.1/v1", "apiKey": "", "model": "m"}) is False
    assert o.config_ready({"mode": "service", "serverUrl": "https://x.test", "token": ""}) is False

    server = ThreadingHTTPServer(("127.0.0.1", 0), ServiceMockHandler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    o.set_language("en", "auto")
    try:
        data = o.service_login(base, "sara", "pass1234")
        assert data["token"] == "tok-123" and data["quota"]["quota_remaining"] == 47
        me = o.service_me({"serverUrl": base, "token": "tok-123"})
        assert me["user"]["username"] == "sara" and me["quota"]["plan_id"] == "plus"
        for ident, expected in (
            ("wrong", o.t("err_invalid_credentials")),
            ("off", o.t("err_account_disabled")),
            ("spam", o.t("err_too_many_attempts")),
        ):
            try:
                o.service_login(base, ident, "x")
                raise AssertionError("expected login failure")
            except RuntimeError as exc:
                assert str(exc) == expected, (ident, str(exc), expected)
        try:
            o.service_login("not a url", "a", "b")
            raise AssertionError("expected invalid server")
        except RuntimeError as exc:
            assert str(exc) == o.t("status_server_invalid")
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        dead_port = sock.getsockname()[1]
        sock.close()
        try:
            o.service_login(f"http://127.0.0.1:{dead_port}", "a", "b")
            raise AssertionError("expected unreachable server")
        except RuntimeError as exc:
            assert "Could not reach the Chashm server" in str(exc), str(exc)

        # --- streaming chat through the service with quota metadata
        chunks, errors, metas = [], [], []
        scfg = {"mode": "service", "serverUrl": base, "token": "tok-123"}
        o.stream_chat(scfg, [{"role": "user", "content": "hi"}],
                      chunks.append, errors.append, on_meta=metas.append)
        assert "".join(chunks) == "Hello" and not errors, (chunks, errors)
        assert metas == [{"plan_id": "plus", "model": "mock-pro",
                          "quota_remaining": 46, "quota_limit": 50}], metas

        def chat_err(text, cfg=None):
            cs, es = [], []
            o.stream_chat(cfg or scfg, [{"role": "user", "content": text}], cs.append, es.append)
            return cs, es

        _cs, es = chat_err("QUOTA")
        assert es and (base + "/app#plans") in es[0] and "quota" in es[0].lower(), es
        _cs, es = chat_err("DISABLED")
        assert es == [o.t("err_account_disabled")], es
        _cs, es = chat_err("BOOM")
        assert es and "upstream down" in es[0] and "502" in es[0], es
        _cs, es = chat_err("hi", {"mode": "service", "serverUrl": base, "token": "bad"})
        assert es == [o.t("err_service_auth")], es
        _cs, es = chat_err("hi", {"mode": "service", "serverUrl": f"http://127.0.0.1:{dead_port}",
                                  "token": "tok-123"})
        assert es and "Could not reach the Chashm server" in es[0], es
        assert o.service_logout({"serverUrl": base, "token": "tok-123"}) is True
        assert o.service_logout({"serverUrl": base, "token": "bad"}) is False

        # --- settings dialog: switch to service mode, sign in, save, sign out
        o.CONFIG_PATH.unlink()
        o.set_language("en", "auto")
        dlg = o.SettingsDialog()
        assert dlg._current_mode() == "byok"
        assert not dlg.byokBox.isHidden() and dlg.serviceBox.isHidden()
        dlg.mode.setCurrentIndex(dlg.mode.findData("service"))
        assert dlg.byokBox.isHidden() and not dlg.serviceBox.isHidden()
        dlg.serverUrl.setText(base)
        dlg.identifier.setText("sara")
        dlg.password.setText("pass1234")
        dlg._service_login()
        deadline = time.time() + 5
        while dlg._login_worker is not None and time.time() < deadline:
            app.processEvents()
            time.sleep(0.01)
        assert dlg._login_worker is None
        saved = o.load_config()
        assert saved["mode"] == "service" and saved["token"] == "tok-123", saved
        assert saved["account"]["username"] == "sara" and saved["account"]["quota_remaining"] == 47
        assert "sara" in dlg.accountLabel.text() and "47" in dlg.quotaLabel.text()
        assert "app#plans" in dlg.upgradeLabel.text() and not dlg.upgradeLabel.isHidden()
        dlg.uiLang.setCurrentIndex(dlg.uiLang.findData("fa"))
        dlg._save()
        saved = o.load_config()
        assert dlg._result is True and saved["mode"] == "service" and saved["uiLang"] == "fa", saved

        dlg2 = o.SettingsDialog()
        assert dlg2._current_mode() == "service"
        assert "sara" in dlg2.accountLabel.text()
        assert "app#plans" in dlg2.upgradeLabel.text()
        dlg2.serverUrl.setText("https://other.example")
        dlg2._save()
        saved = o.load_config()
        assert saved["token"] == "" and saved["account"]["username"] == "", saved
        dlg2._service_logout()
        assert o.t("service_not_logged_in") in dlg2.accountLabel.text()
        # Sign-in failure keeps the dialog open with a localized error.
        dlg2.serverUrl.setText(base)
        dlg2.identifier.setText("wrong")
        dlg2.password.setText("nope")
        dlg2._service_login()
        deadline = time.time() + 5
        while dlg2._login_worker is not None and time.time() < deadline:
            app.processEvents()
            time.sleep(0.01)
        assert dlg2._login_worker is None
        assert o.t("err_invalid_credentials") in dlg2.status.text()
        assert o.load_config()["token"] == ""
        dlg.reject()
        dlg2.reject()
        dlg.deleteLater()
        dlg2.deleteLater()

        # --- overlay header label & quota meta updates
        o.set_language("en", "auto")
        class StubOverlay:
            _model_label = o.Overlay._model_label
            _req_id = 7
            worker = None
            _quota_meta = {"plan_id": "plus", "quota_remaining": 46, "quota_limit": 50, "model": "mock-pro"}
            cfg = {"mode": "service",
                   "account": {"username": "sara", "plan": "plus", "quota_remaining": 47, "quota_limit": 50}}
            panel = None

        class StubPanel:
            def __init__(self):
                self.label = ""

            def set_model(self, name):
                self.label = name

        stub = StubOverlay()
        label = stub._model_label(stub.cfg)
        assert "@sara" in label and "Plus" in label and "46/50" in label and "mock-pro" in label, label
        stub.panel = StubPanel()
        worker = object()
        stub.worker = worker
        o.Overlay._on_meta(stub, 7, worker,
                           {"plan_id": "pro", "quota_remaining": 99, "quota_limit": 120, "model": "pro-m"})
        assert stub.cfg["account"]["plan"] == "pro" and stub.cfg["account"]["quota_remaining"] == 99
        assert "Pro" in stub.panel.label and "99/120" in stub.panel.label, stub.panel.label
        # A stale worker response is ignored.
        o.Overlay._on_meta(stub, 6, worker, {"plan_id": "free", "quota_remaining": 0, "quota_limit": 2})
        assert stub.cfg["account"]["plan"] == "pro"
    finally:
        server.shutdown()
        server.server_close()
    print("account/service mode, quota streaming & settings sign-in (mock HTTP): OK")


def check_overlay_logic():
    o.set_language("fa", "auto")

    class StubOverlay:
        pass

    stub = StubOverlay()
    stub._req_id = 5
    stub.worker = None
    stub.card = None
    stub.panel = o.AnswerPanel()
    stub.panel.start_waiting()
    stub.history = [{"role": "user", "text": "q", "image": "data:x"}]
    o.Overlay._worker_done(stub, 5, 1, object())
    assert stub.panel.error == o.t("err_empty")
    assert len(stub.history) == 1
    assert not stub.panel.retryBtn.isHidden() and not stub.panel.busy
    stub.panel.deleteLater()

    # Ctrl+V without an image shows a localized hint instead of crashing.
    QApplication.clipboard().clear()

    class StubPaste:
        mode = "select"

        def _flash(self, msg):
            self.flash = msg

    paste = StubPaste()
    o.Overlay._paste(paste)
    assert paste.flash == o.t("no_clipboard_image")
    print("overlay worker/last-error and empty-clipboard handling: OK")


if __name__ == "__main__":
    try:
        check_i18n()
        check_directions()
        check_markdown()
        check_config()
        check_upstream_helpers()
        check_streaming()
        check_settings_dialog()
        check_answer_panel()
        check_account_mode()
        check_overlay_logic()
        print(f"\nALL TESTS PASSED — {len(o.LANGS)} answer languages, {len(o.UI_LANGS)} UI languages")
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
