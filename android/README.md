# Chashm for Android

A small, dependency-free WebView app for the self-hosted Chashm web panel. It
connects to **your** Chashm server (the Flask backend in `server/`), so login,
AI search, quota, card-to-card payments, receipts and the admin panel are the
same everywhere. The APK does not contain any AI key and does not work without
a server.

## Download and install

1. Download `Chashm-Android.apk` from the
   [latest GitHub release](https://github.com/sscodergaming-hue/chashm/releases).
2. On Android 7.0+ allow installing from this source when prompted, then open
   the APK.
3. On first launch enter your server address, for example
   `https://chashm.example.com`.
4. Sign in or create a free account in the web panel. Free accounts get
   2 searches per week.

To change the server later, press **Back** on the first page and choose
**Change server** (or clear the app's data). External links open in your
browser. Receipt photos are picked through Android's document/photo picker;
no storage permission is requested.

## What the wrapper adds

- Server URL setup on first run, stored in app-private preferences.
- JavaScript, DOM storage and cookies enabled for the web panel; third-party
  cookies, file-URL access and mixed content are blocked.
- Same-host navigation stays inside the app; other links open in the browser.
- File chooser bridge so receipt upload (`<input type="file">`) works.
- Connection-error dialog with **Retry** and **Change server**.
- Dark status/navigation bars, RTL support, back-button navigation, and no
  third-party SDKs, trackers or ads.

Cleartext HTTP is permitted so a LAN server can be used during testing.
Always use HTTPS for a public deployment; see
[`docs/DEPLOYMENT.md`](../docs/DEPLOYMENT.md).

The web app is also a PWA: opening your server in Chrome and choosing
**Add to Home screen** gives an installable, always-up-to-date alternative
without installing an APK.

## Build from source

Requirements: JDK 17, Android SDK (platform 35, build-tools 35.0.0) and
Gradle 8.9+ (the project uses Android Gradle Plugin 8.7.3).

```bash
export ANDROID_HOME="$HOME/Android/Sdk"
gradle -p android assembleRelease
# -> android/app/build/outputs/apk/release/app-release.apk
```

Or use the GitHub Actions workflow `.github/workflows/release.yml`, which
builds the APK on every tag push and attaches it to the release as
`Chashm-Android.apk`.

The release build is signed with the standard Android debug key so it can be
sideloaded directly. For Google Play or long-term distribution, create your
own keystore and point `signingConfigs.release` in `android/app/build.gradle`
at it before building.

| File | Purpose |
|---|---|
| `app/src/main/java/com/chashm/app/MainActivity.java` | WebView shell, server setup, uploads, navigation |
| `app/src/main/AndroidManifest.xml` | Permissions (only `INTERNET`), theme, launcher |
| `app/src/main/res/` | Layout, dark theme, icons, English + Persian native strings |
| `app/build.gradle` | Application ID `com.chashm.app`, version 2.4.1, minSdk 24 |
| `settings.gradle`, `build.gradle` | Gradle project configuration |

Changing the web UI does not require a new APK: the wrapper loads the files
served by your Chashm server. Rebuild the APK only for native changes.
