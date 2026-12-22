"""Static checks for the Chashm web frontend (PWA shell).

These tests never launch a browser or the live app; they use Flask's test
client to serve the static pages and assert on markup, assets and i18n.
"""
from __future__ import annotations

import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from server.app import create_app

STATIC = Path(__file__).resolve().parents[1] / "static"
JS_FILES = ("common.js", "landing.js", "app.js", "admin.js")


def i18n_tables() -> tuple[dict[str, str], dict[str, str]]:
    src = (STATIC / "js" / "common.js").read_text(encoding="utf-8")
    start = src.index("const I18N = {")
    end = src.index("/* ------------------------------------------------------------------ state */")
    block = src[start:end]
    fa_start = block.index("\n    fa: {")
    en_start = block.index("\n    en: {")
    fa_block = block[fa_start:en_start]
    en_block = block[en_start:]

    def keys(text: str) -> dict[str, str]:
        out: dict[str, str] = {}
        for m in re.finditer(r'^\s*"([^"]+)":\s*"((?:[^"\\]|\\.)*)"', text, re.M):
            out[m.group(1)] = m.group(2)
        return out

    return keys(fa_block), keys(en_block)


class FrontendStaticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="chashm-fe-"))
        cls.app = create_app({
            "TESTING": True,
            "DB_PATH": str(cls.tmp / "fe.db"),
            "UPLOAD_DIR": str(cls.tmp / "receipts"),
            "COOKIE_SECURE": False,
        })
        cls.client = cls.app.test_client()
        # /app and /admin are served only to embedded clients (not public web).
        cls.client.environ_base["HTTP_USER_AGENT"] = "ChashmDesktop/2.0 QtWebEngine/6"
        cls.web_client = cls.app.test_client()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # ---------------------------------------------------------------- pages
    def test_pages_served_with_csp_and_external_scripts(self):
        pages = {
            "/": ("index.html", self.web_client),      # public download page
            "/app": ("app.html", self.client),          # embedded client only
            "/admin": ("admin.html", self.client),      # embedded client only
        }
        for route, (filename, client) in pages.items():
            with self.subTest(route=route):
                res = client.get(route)
                self.assertEqual(res.status_code, 200)
                self.assertIn("text/html", res.headers.get("Content-Type", ""))
                html = res.get_data(as_text=True)
                csp = res.headers.get("Content-Security-Policy", "")
                self.assertIn("default-src 'self'", csp)
                self.assertIn("script-src 'self'", csp)
                self.assertIn("frame-ancestors 'none'", csp)
                self.assertEqual(res.headers.get("X-Frame-Options"), "DENY")
                self.assertEqual(res.headers.get("X-Content-Type-Options"), "nosniff")
                # No inline scripts or inline event handlers (CSP forbids them).
                self.assertEqual(re.findall(r"<script(?![^>]*\bsrc=)[^>]*>", html), [], f"inline script in {filename}")
                self.assertEqual(re.findall(r"\son[a-z]+\s*=", html), [], f"inline handler in {filename}")
                # No inline style="" dependencies for scripts; markup must stay RTL default.
                self.assertIn('lang="fa"', html)
                self.assertIn('dir="rtl"', html)
                self.assertIn('href="/static/css/style.css"', html)
                self.assertIn('href="/manifest.webmanifest"', html)
                self.assertIn('src="/static/js/common.js"', html)
                # Every referenced local asset exists on disk.
                for ref in set(re.findall(r'(?:src|href)="(/static/[^"#?]+)"', html)):
                    path = STATIC / ref[len("/static/"):]
                    self.assertTrue(path.is_file(), f"missing asset referenced by {filename}: {ref}")

    def test_expected_scripts_per_page(self):
        expectations = {
            "/": ["common.js", "landing.js"],
            "/app": ["common.js", "app.js"],
            "/admin": ["common.js", "admin.js"],
        }
        for route, scripts in expectations.items():
            c = self.web_client if route == "/" else self.client
            html = c.get(route).get_data(as_text=True)
            for name in scripts:
                self.assertIn(f'src="/static/js/{name}"', html)
        admin_html = self.client.get("/admin").get_data(as_text=True)
        self.assertIn('name="robots" content="noindex,nofollow"', admin_html)

    def test_panel_pages_blocked_for_public_browser(self):
        # Public web/browser should not see the panel; only embedded clients.
        for route in ("/app", "/admin"):
            res = self.web_client.get(route)
            self.assertIn(res.status_code, (302, 303, 307), route)
            self.assertTrue(res.headers.get("Location", "").endswith("/"), route)
        # Download page remains public.
        res = self.web_client.get("/")
        self.assertEqual(res.status_code, 200)
        # Embedded clients opening root should be sent to the app panel.
        res = self.client.get("/")
        self.assertIn(res.status_code, (302, 303, 307))
        self.assertTrue(res.headers.get("Location", "").endswith("/app"))

    # --------------------------------------------------------------- assets
    def test_static_files_and_mimetypes(self):
        css = self.client.get("/static/css/style.css")
        self.assertEqual(css.status_code, 200)
        self.assertIn("text/css", css.headers.get("Content-Type", ""))
        self.assertGreater(len(css.get_data()), 10000)
        for name in JS_FILES + ("../sw.js",):
            path = "/static/js/" + name if not name.startswith("..") else "/sw.js"
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200, path)
            self.assertIn("javascript", res.headers.get("Content-Type", ""), path)
            body = res.get_data(as_text=True)
            self.assertGreater(len(body), 500, path)
            self.assertNotIn("</script>", body.lower())
        sw = self.client.get("/sw.js")
        self.assertEqual(sw.headers.get("Service-Worker-Allowed"), "/")
        self.assertIn("chashm-v", sw.get_data(as_text=True))

    def test_manifest_and_icons(self):
        res = self.client.get("/manifest.webmanifest")
        self.assertEqual(res.status_code, 200)
        self.assertIn("manifest+json", res.headers.get("Content-Type", ""))
        manifest = json.loads(res.get_data(as_text=True))
        self.assertEqual(manifest["start_url"], "/app")
        self.assertEqual(manifest["display"], "standalone")
        self.assertEqual(manifest["background_color"], "#050907")
        sizes = set()
        for icon in manifest["icons"]:
            self.assertTrue(icon["src"].startswith("/static/icons/"), icon["src"])
            asset = self.client.get(icon["src"])
            self.assertEqual(asset.status_code, 200, icon["src"])
            self.assertIn("image/", asset.headers.get("Content-Type", ""), icon["src"])
            self.assertGreater(len(asset.get_data()), 500, icon["src"])
            if icon.get("purpose") == "any":
                sizes.add(icon["sizes"])
        self.assertTrue({"192x192", "512x512"}.issubset(sizes))
        self.assertTrue(any(i.get("purpose") == "maskable" for i in manifest["icons"]))
        self.assertEqual(len(manifest["shortcuts"]), 3)
        for url in ("/static/icons/icon-192.png", "/static/icons/icon-512.png",
                    "/static/icons/icon-maskable-512.png", "/static/icons/apple-touch-icon.png",
                    "/static/icons/icon.svg"):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        fav = self.client.get("/favicon.ico")
        self.assertEqual(fav.status_code, 200)
        self.assertIn("icon", fav.headers.get("Content-Type", ""))
        # PNG magic bytes confirm the generated icons are real images.
        png = self.client.get("/static/icons/icon-192.png").get_data()
        self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))

    # ------------------------------------------------------------- i18n
    def test_i18n_tables_have_identical_keys(self):
        fa, en = i18n_tables()
        self.assertGreaterEqual(len(fa), 540)
        self.assertEqual(set(fa.keys()), set(en.keys()))
        for table in (fa, en):
            for key, value in table.items():
                self.assertTrue(value.strip(), key)
        for required in ("meta.title", "hero.lead", "pricing.note", "pay.infoTitle",
                         "admin.approve", "admin.reject", "admin.settingsPayment",
                         "lens.quotaTitle", "sec.changePw", "status.pending_review"):
            self.assertIn(required, fa)

    def test_all_markup_keys_exist(self):
        fa, _en = i18n_tables()
        attr_re = re.compile(r'data-i18n(?:-html|-placeholder|-title|-aria-label)?="([\w.\-]+)"')
        for path in (STATIC / "index.html", STATIC / "app.html", STATIC / "admin.html"):
            keys = attr_re.findall(path.read_text(encoding="utf-8"))
            self.assertGreater(len(keys), 20, path.name)
            for key in keys:
                self.assertTrue(key in fa, f"{path.name} uses unknown i18n key {key}")

    def test_all_literal_t_keys_exist(self):
        fa, _en = i18n_tables()
        for name in JS_FILES:
            src = (STATIC / "js" / name).read_text(encoding="utf-8")
            for match in re.finditer(r'\bt\(\s*"([\w.\-]+)"(\s*\+)?', src):
                key, concat = match.group(1), match.group(2)
                if key.endswith(".") or concat:
                    continue  # dynamic prefix such as "admin.event." + action
                self.assertTrue(key in fa, f"{name} uses unknown i18n key {key}")

    def test_no_default_secrets_or_api_keys_in_frontend(self):
        pattern = re.compile(r"sk-[A-Za-z0-9]{16,}|Bearer\s+[A-Za-z0-9._-]{20,}|CHASHM_UPSTREAM_API_KEY\s*=\s*['\"][^'\"]+")
        for path in list(STATIC.rglob("*")):
            if path.suffix.lower() in (".js", ".html", ".css", ".svg", ".json", ".webmanifest", ".md"):
                text = path.read_text(encoding="utf-8", errors="ignore")
                self.assertIsNone(pattern.search(text), f"possible secret in {path}")

    # -------------------------------------------------------- consistency
    def test_app_and_admin_pages_have_required_containers(self):
        app_html = (STATIC / "app.html").read_text(encoding="utf-8")
        for needle in ('id="page-dashboard"', 'id="page-lens"', 'id="page-plans"',
                       'id="page-payments"', 'id="page-security"', 'id="lensMessages"',
                       'id="lensInput"', 'id="pwForm"', 'id="secSessions"', 'class="bottom-nav"'):
            self.assertIn(needle, app_html)
        admin_html = (STATIC / "admin.html").read_text(encoding="utf-8")
        for needle in ('id="page-overview"', 'id="page-payments"', 'id="page-users"',
                       'id="page-plans"', 'id="page-settings"', 'id="page-audit"',
                       'id="paymentSettingsForm"', 'id="upstreamSettingsForm"',
                       'id="adminDenied"', 'id="adminShell"'):
            self.assertIn(needle, admin_html)
        admin_js = (STATIC / "js" / "admin.js").read_text(encoding="utf-8")
        for endpoint in ("/api/admin/overview", "/api/admin/payments", "/api/admin/users",
                         "/api/admin/plans", "/api/admin/settings", "/api/admin/audit"):
            self.assertIn(endpoint, admin_js)
        app_js = (STATIC / "js" / "app.js").read_text(encoding="utf-8")
        for endpoint in ("/api/me", "/api/plans", "/api/payments", "/api/chat",
                         "/api/auth/sessions", "/api/auth/change-password"):
            self.assertIn(endpoint, app_js)

    def test_chat_stream_parser_handles_metadata_only(self):
        app_js = (STATIC / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn("[DONE]", app_js)
        self.assertIn("X-Chashm-Quota-Remaining", app_js)
        self.assertIn("X-CSRF-Token", app_js)
        self.assertIn("quota_exceeded", app_js)
        # Markdown output must escape user/upstream content before formatting.
        common_js = (STATIC / "js" / "common.js").read_text(encoding="utf-8")
        md = common_js[common_js.index("function markdown(src)"):common_js.index("function debounce(")]
        self.assertIn("escapeHtml(text)", md)


if __name__ == "__main__":
    unittest.main()
