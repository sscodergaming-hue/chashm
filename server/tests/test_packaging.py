"""Static checks for release packaging (Android, Windows, Docker, CI, docs).

These tests never execute Gradle, PyInstaller, Docker or the live overlay; they
validate that the shipped build definitions, manifests, icons, workflow and
documentation stay complete and internally consistent.
"""
from __future__ import annotations

import json
import re
import struct
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ANDROID = ROOT / "android"
ANDROID_NS = "{http://schemas.android.com/apk/res/android}"


def load_yaml(path: Path):
    try:
        import yaml  # type: ignore
    except Exception:
        return None
    return yaml.safe_load(path.read_text(encoding="utf-8"))


class AndroidPackagingTests(unittest.TestCase):
    def test_project_files_and_versions(self):
        for rel in (
            "settings.gradle", "build.gradle", "gradle.properties",
            "app/build.gradle", "app/proguard-rules.pro",
            "app/src/main/AndroidManifest.xml",
            "app/src/main/java/com/chashm/app/MainActivity.java",
            "app/src/main/res/layout/activity_main.xml",
            "README.md",
        ):
            self.assertTrue((ANDROID / rel).is_file(), f"missing android/{rel}")
        app_gradle = (ANDROID / "app/build.gradle").read_text(encoding="utf-8")
        self.assertIn("namespace 'com.chashm.app'", app_gradle)
        self.assertIn('applicationId "com.chashm.app"', app_gradle)
        self.assertIn("compileSdk 35", app_gradle)
        self.assertIn("minSdk 24", app_gradle)
        self.assertIn('versionName "2.0.0"', app_gradle)
        self.assertIn("signingConfig signingConfigs.debug", app_gradle)
        # The wrapper must stay dependency-free (framework WebView only).
        self.assertNotRegex(app_gradle, r"(?m)^\s*implementation\s")

    def test_manifest_permissions_and_activity(self):
        tree = ET.parse(ANDROID / "app/src/main/AndroidManifest.xml")
        manifest = tree.getroot()
        self.assertEqual(manifest.attrib.get("package", ""), "")
        permissions = [el.attrib.get(f"{ANDROID_NS}name") for el in manifest.findall("uses-permission")]
        self.assertEqual(permissions, ["android.permission.INTERNET"])
        app = manifest.find("application")
        self.assertIsNotNone(app)
        self.assertEqual(app.attrib[f"{ANDROID_NS}usesCleartextTraffic"], "true")
        self.assertEqual(app.attrib[f"{ANDROID_NS}allowBackup"], "false")
        self.assertEqual(app.attrib[f"{ANDROID_NS}supportsRtl"], "true")
        activities = app.findall("activity")
        self.assertEqual(len(activities), 1)
        act = activities[0]
        self.assertEqual(act.attrib[f"{ANDROID_NS}name"], ".MainActivity")
        self.assertEqual(act.attrib[f"{ANDROID_NS}exported"], "true")
        actions = [a.attrib[f"{ANDROID_NS}name"] for a in act.findall(".//action")]
        self.assertIn("android.intent.action.MAIN", actions)

    def test_all_xml_resources_parse_and_translations_match(self):
        xml_files = list((ANDROID / "app/src/main").rglob("*.xml"))
        self.assertGreaterEqual(len(xml_files), 6)
        for path in xml_files:
            ET.parse(path)  # raises on malformed XML
        strings = (ANDROID / "app/src/main/res/values/strings.xml").read_text(encoding="utf-8")
        strings_fa = (ANDROID / "app/src/main/res/values-fa/strings.xml").read_text(encoding="utf-8")
        keys = re.findall(r'<string name="([^"]+)">', strings)
        keys_fa = re.findall(r'<string name="([^"]+)">', strings_fa)
        self.assertGreaterEqual(len(keys), 12)
        self.assertEqual(set(keys), set(keys_fa), "fa Android strings must cover the same keys")
        self.assertEqual(len(keys), len(set(keys)))

    def test_native_chrome_handles_uploads_navigation_and_setup(self):
        src = (ANDROID / "app/src/main/java/com/chashm/app/MainActivity.java").read_text(encoding="utf-8")
        self.assertIn("package com.chashm.app;", src)
        self.assertIn("extends Activity", src)
        for token in (
            "onShowFileChooser", "ACTION_GET_CONTENT", "onActivityResult",
            "shouldOverrideUrlLoading", "setJavaScriptEnabled(true)",
            "setDomStorageEnabled(true)", "setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW)",
            "setAcceptThirdPartyCookies(webView, false)", "setAllowFileAccess(false)",
            "showSetupDialog", "normalizeServer", "onReceivedError",
            "ACTION_VIEW", "CookieManager.getInstance().flush()", "onBackPressed",
        ):
            self.assertIn(token, src, f"MainActivity is missing {token}")
        # Only http(s) URLs are accepted as the server address.
        self.assertIn('"http".equals(scheme)', src)
        self.assertIn('"https".equals(scheme)', src)

    def test_launcher_icons_are_valid_pngs_at_expected_sizes(self):
        expected = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
        for density, size in expected.items():
            path = ANDROID / f"app/src/main/res/mipmap-{density}/ic_launcher.png"
            self.assertTrue(path.is_file(), path)
            data = path.read_bytes()
            self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
            width, height = struct.unpack(">II", data[16:24])
            self.assertEqual((width, height), (size, size), f"{density} icon size")


class WindowsPackagingTests(unittest.TestCase):
    def test_spec_icon_and_version_info(self):
        spec = (ROOT / "packaging/windows/chashm.spec").read_text(encoding="utf-8")
        self.assertIn('name="Chashm"', spec)
        self.assertIn("console=False", spec)
        self.assertIn('"overlay.py"', spec)
        self.assertIn('"assets" / "chashm.ico"', spec)
        self.assertIn('"version_info.txt"', spec)
        self.assertIn("SPECPATH", spec)
        ico = (ROOT / "assets/chashm.ico").read_bytes()
        self.assertEqual(ico[:4], b"\x00\x00\x01\x00")
        count = struct.unpack("<H", ico[4:6])[0]
        self.assertGreaterEqual(count, 5)
        version = (ROOT / "packaging/windows/version_info.txt").read_text(encoding="utf-8")
        self.assertIn("filevers=(2, 0, 0, 0)", version)
        self.assertIn("prodvers=(2, 0, 0, 0)", version)
        self.assertIn("'Chashm.exe'", version)
        reqs = (ROOT / "packaging/windows/requirements-build.txt").read_text(encoding="utf-8")
        self.assertIn("PySide6", reqs)
        self.assertIn("pyinstaller", reqs.lower())
        build = (ROOT / "packaging/windows/build.ps1").read_text(encoding="utf-8")
        self.assertIn("packaging\\windows\\chashm.spec", build)
        self.assertTrue((ROOT / "packaging/windows/README.md").is_file())

    def test_overlay_has_windows_capture_fallback(self):
        src = (ROOT / "overlay.py").read_text(encoding="utf-8")
        self.assertIn("windows", src.lower())
        self.assertIn("QGuiApplication.primaryScreen()", src)
        self.assertIn("screen.grabWindow(0)", src)
        # Wayland-specific platform is only forced on Linux.
        self.assertIn('if sys.platform.startswith("linux"):', src)


class ContainerAndCITests(unittest.TestCase):
    def test_dockerfile_is_hardened_and_has_healthcheck(self):
        dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
        self.assertIn("USER chashm", dockerfile)
        self.assertIn("HEALTHCHECK", dockerfile)
        self.assertIn("/api/health", dockerfile)
        self.assertIn("gunicorn", dockerfile)
        self.assertIn("server.manage bootstrap-admin", dockerfile)
        self.assertIn("CHASHM_DB=/data/chashm.db", dockerfile)
        self.assertIn("CHASHM_UPLOADS=/data/receipts", dockerfile)
        self.assertIn("server.wsgi:app", dockerfile)
        dockerignore = (ROOT / ".dockerignore").read_text(encoding="utf-8")
        for pattern in (".git", ".env", "server/data", "*.db"):
            self.assertIn(pattern, dockerignore)

    def test_compose_definition(self):
        compose_path = ROOT / "docker-compose.yml"
        text = compose_path.read_text(encoding="utf-8")
        self.assertIn("127.0.0.1:${CHASHM_PORT:-8787}:8787", text)
        self.assertIn("chashm-data:/data", text)
        data = load_yaml(compose_path)
        if data is not None:
            svc = data["services"]["chashm"]
            self.assertEqual(svc["ports"], ["127.0.0.1:${CHASHM_PORT:-8787}:8787"])
            env = svc["environment"]
            for key in ("CHASHM_ADMIN_USERNAME", "CHASHM_ADMIN_PASSWORD",
                        "CHASHM_UPSTREAM_API_KEY", "CHASHM_BEHIND_PROXY"):
                self.assertIn(key, env)
            self.assertIn("chashm-data", data["volumes"])

    def test_env_example_has_no_real_secrets(self):
        env = (ROOT / ".env.example").read_text(encoding="utf-8")
        for key in ("CHASHM_ADMIN_USERNAME", "CHASHM_ADMIN_PASSWORD",
                    "CHASHM_UPSTREAM_API_KEY", "CHASHM_BEHIND_PROXY", "CHASHM_WORKERS"):
            self.assertRegex(env, rf"(?m)^{key}=")
        values = dict(re.findall(r"(?m)^([A-Z0-9_]+)=(.*)$", env))
        self.assertTrue(values["CHASHM_ADMIN_PASSWORD"].startswith("change-me"))
        self.assertEqual(values["CHASHM_UPSTREAM_API_KEY"], "")
        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn(".env", gitignore)
        self.assertIn("!.env.example", gitignore)
        self.assertIn("server/data/", gitignore)

    def test_proxy_examples_cover_sse_and_uploads(self):
        caddy = (ROOT / "server/examples/Caddyfile").read_text(encoding="utf-8")
        self.assertIn("reverse_proxy 127.0.0.1:8787", caddy)
        self.assertIn("flush_interval -1", caddy)
        nginx = (ROOT / "server/examples/nginx.conf").read_text(encoding="utf-8")
        self.assertIn("proxy_pass http://127.0.0.1:8787", nginx)
        self.assertIn("proxy_buffering off", nginx)
        self.assertIn("client_max_body_size 16m", nginx)
        self.assertIn("X-Forwarded-Proto", nginx)

    def test_github_workflow_builds_and_publishes_all_platforms(self):
        path = ROOT / ".github/workflows/release.yml"
        text = path.read_text(encoding="utf-8")
        for token in (
            "QT_QPA_PLATFORM: offscreen", "python tests/test_offscreen.py",
            "unittest discover -s server/tests", "packaging/windows/chashm.spec",
            "Chashm-Windows-x64.zip", "assembleRelease", "Chashm-Android.apk",
            "Chashm-Linux.tar.gz", "body_path: docs/RELEASE_NOTES.md",
            "startsWith(github.ref, 'refs/tags/v')",
        ):
            self.assertIn(token, text)
        data = load_yaml(path)
        if data is not None:
            # PyYAML parses bare "on" as boolean True in YAML 1.1.
            triggers = data.get("on", data.get(True))
            self.assertIn("workflow_dispatch", triggers)
            self.assertIn("v*", triggers["push"]["tags"])
            jobs = data["jobs"]
            for job in ("test", "linux-package", "windows-build", "android-build", "release"):
                self.assertIn(job, jobs)
            self.assertEqual(set(jobs["release"]["needs"]),
                             {"test", "linux-package", "windows-build", "android-build"})
            self.assertEqual(jobs["release"]["permissions"]["contents"], "write")
            self.assertEqual(jobs["windows-build"]["runs-on"], "windows-latest")
            self.assertEqual(jobs["android-build"]["runs-on"], "ubuntu-latest")

    def test_docs_and_release_notes_exist(self):
        for rel in ("docs/DEPLOYMENT.md", "docs/DEPLOYMENT.fa.md", "docs/RELEASE_NOTES.md",
                    "android/README.md", "packaging/windows/README.md"):
            path = ROOT / rel
            self.assertTrue(path.is_file(), rel)
            self.assertGreater(len(path.read_text(encoding="utf-8")), 500, rel)
        en = (ROOT / "docs/DEPLOYMENT.md").read_text(encoding="utf-8")
        fa = (ROOT / "docs/DEPLOYMENT.fa.md").read_text(encoding="utf-8")
        for token in ("docker compose up -d --build", "CHASHM_ADMIN_PASSWORD",
                      "CHASHM_BEHIND_PROXY", "card-to-card", "Chashm-Android.apk",
                      "Chashm-Windows-x64.zip", "backup"):
            self.assertIn(token, en, token)
        for token in ("docker compose up -d --build", "CHASHM_ADMIN_PASSWORD",
                      "CHASHM_BEHIND_PROXY", "کارت‌به‌کارت", "Chashm-Android.apk",
                      "Chashm-Windows-x64.zip", "پشتیبان"):
            self.assertIn(token, fa, token)
        notes = (ROOT / "docs/RELEASE_NOTES.md").read_text(encoding="utf-8")
        for asset in ("Chashm-Linux.tar.gz", "Chashm-Windows-x64.zip", "Chashm-Android.apk"):
            self.assertIn(asset, notes)

    def test_config_example_has_v2_fields_and_no_real_key(self):
        data = json.loads((ROOT / "config/config.example.json").read_text(encoding="utf-8"))
        self.assertEqual(data["mode"], "byok")
        self.assertTrue(data["apiKey"].startswith("sk-your"))
        self.assertEqual(data["token"], "")
        self.assertEqual(data["serverUrl"], "")
        for key in ("username", "plan", "quota_remaining", "quota_limit"):
            self.assertIn(key, data["account"])
        self.assertIn(data["uiLang"], ("fa", "en"))
        self.assertEqual(data["answerLang"], "auto")


class ReadmeTests(unittest.TestCase):
    LANGUAGES = ("", ".fa", ".ar", ".es", ".fr", ".de", ".ru", ".zh", ".ja", ".tr", ".ko")

    def test_all_readmes_exist_and_link_each_other(self):
        for suffix in self.LANGUAGES:
            path = ROOT / f"README{suffix}.md"
            self.assertTrue(path.is_file(), path.name)
            text = path.read_text(encoding="utf-8")
            for other in self.LANGUAGES:
                if other == suffix:
                    continue
                self.assertIn(f"README{other}.md", text, f"{path.name} missing README{other}.md")

    def test_main_readmes_cover_v2(self):
        en = (ROOT / "README.md").read_text(encoding="utf-8")
        for token in (
            "v2.0", "Free", "Plus", "Pro", "card-to-card", "receipt",
            "Chashm-Android.apk", "Chashm-Windows-x64.zip", "/admin", "/app",
            "docs/DEPLOYMENT.md", "docs/DEPLOYMENT.fa.md", "serverUrl",
            "CHASHM_ADMIN_PASSWORD", "docker compose up -d --build",
            "config/config.example.json", "packaging/windows/README.md",
            "android/README.md", "docs/RELEASE_NOTES.md",
        ):
            self.assertIn(token, en, token)
        fa = (ROOT / "README.fa.md").read_text(encoding="utf-8")
        for token in (
            "۲.۰", "رایگان", "پلاس", "پرو", "کارت‌به‌کارت", "رسید",
            "Chashm-Android.apk", "Chashm-Windows-x64.zip", "/admin", "/app",
            "docs/DEPLOYMENT.fa.md", "docs/DEPLOYMENT.md", "serverUrl",
            "CHASHM_ADMIN_PASSWORD", "docker compose up -d --build",
            "config/config.example.json", "packaging/windows/chashm.spec",
            "android/README.md", "docs/RELEASE_NOTES.md",
        ):
            self.assertIn(token, fa, token)

    def test_localized_readmes_have_v2_summary(self):
        for suffix in (".ar", ".de", ".es", ".fr", ".ja", ".ko", ".ru", ".tr", ".zh"):
            text = (ROOT / f"README{suffix}.md").read_text(encoding="utf-8")
            self.assertIn("2.0", text, suffix)
            for token in (
                "/app", "/admin", "BYOK", "Chashm.exe", "Chashm-Android.apk",
                "docs/DEPLOYMENT.md", "docs/DEPLOYMENT.fa.md", "Chashm",
            ):
                self.assertIn(token, text, f"README{suffix}.md missing {token}")
            self.assertIn("docs/DEPLOYMENT.md", text, suffix)

    def test_main_readme_config_json_matches_example(self):
        en = (ROOT / "README.md").read_text(encoding="utf-8")
        match = re.search(r"```json\n(\{.*?\})\n```", en, re.S)
        self.assertIsNotNone(match)
        documented = json.loads(match.group(1))
        example = json.loads((ROOT / "config/config.example.json").read_text(encoding="utf-8"))
        self.assertEqual(documented, example)


if __name__ == "__main__":
    unittest.main()
