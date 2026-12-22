<p align="center">
  <img src="docs/banner.png" alt="چشم — Chashm: lokale KI-Lupe für Hyprland" width="100%">
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.fa.md">فارسی</a> ·
  <a href="README.ar.md">العربية</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <b>Deutsch</b> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.zh.md">中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.tr.md">Türkçe</a> ·
  <a href="README.ko.md">한국어</a>
</p>

# چشم (Chashm) — eine KI-Lupe für deinen Bildschirm

**Zeige auf irgendetwas auf deinem Bildschirm. Frag, was du willst.**

Chashm ist ein lokales Overlay im Stil von an AI screen lens für **Hyprland / Omarchy unter Wayland**. Drücke `SUPER + SHIFT + Z`, ziehe einen Bereich auf (oder nimm den ganzen Bildschirm / füge ein Bild ein), und eine Streaming-Antwort erscheint in einem Milchglas-Panel — über **jede OpenAI-kompatible Vision-API** (standardmäßig GapGPT). Dein API-Schlüssel bleibt auf deinem Rechner.

> Status: **v2.0** — Konten, Abonnements, admin-geprüfte Zahlungen, Web-Panel/PWA, Konto-Modus auf dem Desktop sowie Windows- und Android-Releases. Geprüft mit Backend-/Frontend-/Packaging-Tests, Offscreen-Qt-Tests und lokalen Mock-Servern; bei der Vorbereitung dieses Releases wurden weder das Overlay live noch eine echte API oder ein Produktionsserver gestartet.

![Auswahl-Overlay](docs/preview-select.png)

![Ergebnispanel auf Persisch (RTL)](docs/preview-result.png)

*Erstes Bild: Diagramm mit der Lupe auswählen (englische Oberfläche). Zweites Bild: Streaming-Antwort mit Werkzeugen und Schnellaktionen (persische RTL-Oberfläche). Die Vorschauen wurden aus den echten Widgets gerendert; dein Desktop bleibt unberührt.*

---

## 🆕 Neu in 2.0

Version 2.0 ergänzt **Chashm-Konten** auf einem selbst gehosteten Server: Tarife Free / Plus / Pro mit Wochen- oder Monatskontingenten, Karten-zu-Karte-Zahlung mit Admin-Freigabe und Beleg-Upload, ein zweisprachiges Web-Panel (`(desktop account panel)`), ein Admin-Panel (`(desktop admin panel)`), eine PWA sowie Desktop im Modus **Chashm-Konto (Abonnement)** neben **Eigener API-Schlüssel (BYOK)**. Es gibt jetzt auch Releases für **Windows** (`Chashm.exe`) und **Android** (`Chashm-Android.apk`).

> **Abonnements brauchen einen bereitgestellten Server.** Anleitung: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) · [`docs/DEPLOYMENT.fa.md`](docs/DEPLOYMENT.fa.md). Keine App enthält KI-Schlüssel oder Zahlungsdaten; BYOK funktioniert weiterhin ohne Server.

---

## ✨ Funktionen

- **Overlay per Tastendruck** — `SUPER + SHIFT + Z` öffnet/schließt ein rahmenloses, dunkles, halbtransparentes Overlay; „چشم“ steht auch im App-Menü, mit einer eigenen Aktion **Chashm Settings**.
- **Auswahl, Vollbild oder Zwischenablage** — Bereich aufziehen und loslassen; `Ctrl+A` nimmt den ganzen Bildschirm; `Ctrl+V` ein Bild aus der Zwischenablage.
- **Lupe** — Zoom von **1,5× bis 5,0×** per Mausrad oder `+` / `-`; die Zoomstufe wird neben dem Cursor angezeigt.
- **Streaming-Antworten** — Text erscheint Wort für Wort mit Markdown-Überschriften, Listen, nummerierten Listen, Zitaten, Links und Codeblöcken. Ein animiertes Auge und eine Bildkarte „scannen“ während des Denkens.
- **Folgefragen** — die Unterhaltung behält den Kontext; das gewählte Bild bleibt an die erste Runde gebunden.
- **Schnellaktionen** — *Was ist das?*, *Text lesen* (OCR), *Übersetzen* (in die gewählte Antwortsprache), *Details*, *Zusammenfassen*.
- **Werkzeuge** — Antwort kopieren, Bild kopieren, Bild speichern (PNG/JPEG), nach Fehler erneut versuchen, neuen Bereich wählen, Einstellungen öffnen.
- **Persistente Wayland-Zwischenablage** — unter Wayland übernimmt `wl-copy`, damit Text/Bild nach dem Schließen des Overlays erhalten bleibt (Qt-Zwischenablage als Rückfall).
- **42 Antwortsprachen, 19 Oberflächensprachen** — Oberflächen- und Antwortsprache getrennt, RTL/LTR, automatische Richtung pro Antwort, schriftgerechte Schriften.
- **Eigener Anbieter** — Standard-Basis-URL `https://api.gapgpt.ir/v1`; jeder OpenAI-kompatible Vision-Endpunkt funktioniert. Modellliste per Klick laden oder Namen von Hand eingeben.
- **Lokal und privat** — API-Schlüssel nur in `~/.config/lens-eye/config.json` (Modus `600`, atomares Schreiben); keine Telemetrie, kein Verlauf auf der Festplatte; Screenshots gehen nur an den konfigurierten Anbieter.
- **Robustes Netzwerk** — SSE und klassische Antworten, falscher `Content-Type`, listenförmige Inhalte, klare Fehlermeldungen, Abbruch veralteter Anfragen und Zurückrollen des Verlaufs bei Fehlern.

---

## 🧠 Sprachen

**Antwortsprachen (42):** Persisch, Englisch, Arabisch, Türkisch, Russisch, Chinesisch (vereinfacht), Japanisch, Koreanisch, Spanisch, Französisch, Deutsch, Italienisch, Portugiesisch, Hindi, Indonesisch, Niederländisch, Ukrainisch, Hebräisch, Urdu, Vietnamesisch, Polnisch, Schwedisch, Dänisch, Norwegisch, Finnisch, Tschechisch, Slowakisch, Rumänisch, Ungarisch, Griechisch, Bulgarisch, Kroatisch, Serbisch, Katalanisch, Bengalisch, Thailändisch, Malaiisch, Filipino, Swahili, Aserbaidschanisch, Kurdisch (Sorani), Paschtu.

**Oberflächensprachen (19, vollständige Übersetzungen):** فارسی, English, العربية, Türkçe, Русский, 简体中文, 日本語, 한국어, Español, Français, Deutsch, Italiano, Português, हिन्दी, Bahasa Indonesia, Nederlands, Українська, עברית, اردو.

- **Antwortsprache = Auto** (Standard): antwortet in der Sprache deiner letzten Nachricht, bei App-generierten Nachrichten in der Oberflächensprache.
- **Antwortsprache = fest**: antwortet immer in der gewählten Sprache und zitiert Bildtext in seiner Originalsprache.
- Die Oberflächenrichtung (RTL/LTR) folgt nur der **Oberflächensprache**; jede Antwort hat ihre eigene Richtung; Codeblöcke bleiben immer LTR.
- Kästchen `□□□`? Installiere Noto-Schriften für die jeweilige Schrift (siehe [Voraussetzungen](#-voraussetzungen)).

---

## 📦 Voraussetzungen

| Komponente | Wofür | Hinweise |
|---|---|---|
| **Hyprland unter Wayland** | Vollbild-Overlay, Fensterregeln, Monitorerkennung | Entwickelt auf Omarchy; der Installer unterstützt Lua-Konfiguration und klassische `hyprland.conf` |
| **Python ≥ 3.9** | App-Laufzeit | `overlay.py` ist eine einzelne PySide6-App |
| **PySide6 (Qt 6)** | Oberfläche | Arch-Paket `pyside6` oder pip `PySide6` |
| **grim** | Bildschirmaufnahme | `grim -o <monitor> -` nimmt den aktiven Monitor auf |
| **wl-clipboard** (`wl-copy`) | Persistente Zwischenablage | Sehr empfohlen; ohne es hält die Qt-Zwischenablage nur, solange das Overlay offen ist |
| **Noto-Schriften + JetBrains Mono Nerd** | Klarer mehrsprachiger Text | Empfohlen: `noto-fonts`, `ttf-jetbrains-mono-nerd`; für Chinesisch/Japanisch/Koreanisch CJK-Schriften ergänzen |

### Arch Linux / Omarchy

```bash
sudo pacman -S --needed python pyside6 grim wl-clipboard noto-fonts ttf-jetbrains-mono-nerd
# Optional für CJK-Glyphen (auf Omarchy: noto-fonts-cjk-vf)
sudo pacman -S --needed noto-fonts-cjk
```

### Debian / Ubuntu (Paketnamen variieren je nach Version)

```bash
sudo apt install python3 python3-pyside6.qtwidgets python3-pyside6.qtgui \
  grim wl-clipboard fonts-noto-core fonts-noto-cjk fonts-jetbrains-mono
```

### Fedora

```bash
sudo dnf install python3 python3-pyside6 grim wl-clipboard \
  google-noto-sans-fonts google-noto-cjk-fonts jetbrains-mono-fonts
```

> Der Installer prüft `python3`, `PySide6`, `grim` und `wl-copy` und zeigt diese Befehle, wenn etwas fehlt. Prüfung überspringen: `./install.sh --skip-deps`.

---

## 🚀 Installation

```bash
git clone https://github.com/sscodergaming-hue/chashm.git
cd chashm
./install.sh
```

Fertig. Der Installer läuft als dein Benutzer (kein root) und:

1. kopiert `overlay.py` nach `~/.local/share/lens-eye/overlay.py`,
2. installiert den Starter nach `~/.local/bin/lens-eye`,
3. installiert das Icon nach `~/.local/share/icons/hicolor/scalable(desktop account panel)s/lens-eye.svg`,
4. installiert den Desktop-Eintrag (mit Aktion **Settings**) nach `~/.local/share(desktop account panel)lications/lens-eye.desktop`,
5. fügt deiner Hyprland-Konfiguration einen markierten, idempotenten Block hinzu:
   - Lua/Omarchy: `~/.config/hypr/bindings.lua` und `~/.config/hypr/looknfeel.lua`
   - Klassisch: `~/.config/hypr/hyprland.conf`
   - Eine datierte Sicherung jeder geänderten Datei landet in `~/.local/state/lens-eye/backups/`.
6. führt `hyprctl reload` aus und prüft `hyprctl configerrors` (wenn Hyprland läuft).

Optionen:

| Option | Wirkung |
|---|---|
| `--skip-deps` | Dateien auch installieren, wenn die Abhängigkeitsprüfung fehlschlägt |
| `--no-hypr` | Hyprland-Konfiguration nicht ändern (Snippet aus `hypr/` selbst einfügen) |
| `--no-reload` | Kein `hyprctl reload` |
| `--help` | Hilfe anzeigen |

**Manuelle Konfiguration:** Kopiere die passende Datei aus [`hypr/`](hypr/): `bindings.lua.snippet` + `looknfeel.lua.snippet` für Lua/Omarchy oder `hyprland.conf.snippet` für die klassische Konfiguration. Ersetze `@LAUNCHER@` durch den absoluten Pfad zu `~/.local/bin/lens-eye` und lade Hyprland neu.

### Erster Start

1. Drücke **`SUPER + SHIFT + Z`** oder öffne **چشم / Chashm (AI Lens)** im App-Menü.
2. Beim ersten Start öffnet sich automatisch **Einstellungen**:
   - **API-Basis-URL** — Standard `https://api.gapgpt.ir/v1` (für OpenAI, OpenRouter, einen lokalen Server usw. ändern).
   - **API-Schlüssel** — eigenen Schlüssel einfügen (nur lokal gespeichert).
   - **Modell** — **Modelle abrufen** klicken oder ein Vision-Modell eingeben (z. B. `gpt-4o-mini`).
   - **Oberflächensprache** und **Antwortsprache** — Vorschau aktualisiert sich live.
3. **Speichern** klicken, das Overlay öffnet sich.

Einstellungen lassen sich jederzeit über die Schaltfläche **Einstellungen** im Panel, die Aktion **Chashm Settings** im App-Menü oder folgenden Befehl öffnen:

```bash
lens-eye --settings
```

> Das Öffnen der Einstellungen schließt niemals ein bereits offenes Overlay.

---

## 🕹️ Bedienung

### Auswahlbildschirm

| Aktion | Wirkung |
|---|---|
| **Linke Maustaste ziehen** | Bereich auswählen; Loslassen analysiert automatisch |
| **Enter** | Aktuelle Auswahl bestätigen |
| **`Ctrl + A`** | Gesamten Bildschirm analysieren |
| **`Ctrl + V`** | Bild aus der Zwischenablage analysieren |
| **`R`** oder **Rechtsklick** | Auswahl zurücksetzen |
| **Mausrad** oder **`+` / `-`** | Lupe zoomen (1,5×–5,0×) |
| **`Esc`** | Overlay schließen |

Auswahlen kleiner als 24×24 px werden ignoriert.

### Ergebnispanel

- **Schnellaktionen:** Was ist das? / Text lesen / Übersetzen / Details / Zusammenfassen — ein Klick sendet die Anfrage sofort.
- **Folgefrage-Feld:** Frage eingeben und `Enter` oder **Senden** drücken; das Bild bleibt im Kontext.
- **Antwort kopieren / Bild kopieren:** nutzt unter Wayland `wl-copy`, damit der Inhalt nach dem Schließen verfügbar bleibt.
- **Bild speichern:** speichert den Ausschnitt als PNG oder JPEG; Standardordner `~/Pictures`, falls vorhanden, sonst das Home-Verzeichnis, mit Namen wie `chashm-YYYYMMDD-HHMMSS.png`.
- **Erneut versuchen:** erscheint nach einem Fehler und sendet die letzte Frage erneut.
- **Neu auswählen / Einstellungen / ×:** neuen Bereich wählen, Konfiguration ändern oder Overlay schließen.
- **`Esc`** schließt das Overlay.

---

## 🔑 Konfiguration

Einstellungen liegen in `~/.config/lens-eye/config.json` (wird beim ersten Speichern angelegt, immer Modus `600`):

```json
{
  "baseUrl": "https://api.gapgpt.ir/v1",
  "apiKey": "sk-your-api-key-here",
  "model": "gpt-4o-mini",
  "uiLang": "de",
  "answerLang": "auto"
}
```

| Schlüssel | Bedeutung | Werte |
|---|---|---|
| `baseUrl` | Basis-URL der OpenAI-kompatiblen API (Versionspfad wie beim Anbieter nötig) | `http://`- oder `https://`-URL |
| `apiKey` | Dein Anbieterschlüssel | Zeichenkette; bleibt nur in dieser lokalen Datei |
| `model` | Vision-fähiges Modell | Zeichenkette, z. B. `gpt-4o-mini` |
| `uiLang` | Oberflächensprache | einer der 19 Codes (`fa`, `en`, `ar`, `tr`, `ru`, `zh`, `ja`, `ko`, `es`, `fr`, `de`, `it`, `pt`, `hi`, `id`, `nl`, `uk`, `he`, `ur`) |
| `answerLang` | Antwortsprache | `"auto"` oder einer der 42 Sprachcodes |

- **Modelle abrufen** ruft `GET <baseUrl>/models` mit deinem Schlüssel auf.
- Ungültige Werte in einer von Hand bearbeiteten Datei fallen auf sichere Standardwerte zurück; alte Dateien mit zu offenen Rechten werden beim Laden auf `600` gesetzt.
- Eine Vorlage liegt in [`config/config.example.json`](config/config.example.json). Niemals einen echten Schlüssel committen.
- Die Installation legt keine Konfigurationsdatei an; gespeichert wird erst mit **Speichern** in den Einstellungen.

---

## 🔒 Datenschutz

- **Dein Screenshot** geht nur an den von dir konfigurierten API-Endpunkt, mit deinem Schlüssel.
- **Der API-Schlüssel** liegt nur in `~/.config/lens-eye/config.json` (Modus `600`); er wird nie von der App protokolliert und ist nicht in diesem Repository.
- **Der Gesprächsverlauf** existiert nur im Speicher und wird beim Schließen des Overlays oder bei neuer Auswahl gelöscht. Bilder werden nur auf die Festplatte geschrieben, wenn du **Bild speichern** klickst.
- **Keine Telemetrie, Analyse, Konten oder Hintergrund-Netzaktivität.** Die einzigen Aufrufe gehen an deine Basis-URL (`/chat/completions` und auf Wunsch `/models`).
- Standardanbieter ist GapGPT (`https://api.gapgpt.ir/v1`); du kannst `baseUrl` auf jeden kompatiblen Anbieter oder lokalen Server zeigen lassen.

---

## 🛠️ Fehlerbehebung

| Problem | Lösung |
|---|---|
| `SUPER + SHIFT + Z` bewirkt nichts | `./install.sh` erneut ausführen, `hyprctl reload`, `hyprctl configerrors` und das Protokoll `${XDG_RUNTIME_DIR:-/tmp}/lens-eye.log` prüfen |
| Protokoll meldet `overlay.py not found` | `./install.sh` erneut ausführen; der Starter erwartet `~/.local/share/lens-eye/overlay.py` |
| Bildschirm im Overlay schwarz | Prüfen, ob `grim` und `hyprctl` in deiner Hyprland-Sitzung funktionieren |
| Einstellungsfenster öffnet vollflächig oder mit Rahmen | Hyprland-Regeln wurden nicht geladen; markierte Blöcke prüfen und neu laden |
| Tastenkürzel schließt das offene Overlay | Gewollt: das Kürzel schaltet um. Bei offenem Overlay die Schaltfläche **Einstellungen** nutzen |
| Kästchen `□□□` statt Buchstaben | Noto-Schriften für die Schrift installieren (CJK für Chinesisch/Japanisch/Koreanisch) |
| `HTTP 401/403` | API-Schlüssel falsch oder fehlt; in den Einstellungen neu eingeben |
| `HTTP 404` oder „Modell nicht gefunden“ | `baseUrl` prüfen (oft ist `/v1` nötig), **Modelle abrufen** klicken und ein Vision-Modell wählen |
| Leere Antwort oder Stream bricht ab | Kontingent/Netzwerk des Anbieters prüfen und **Erneut versuchen** klicken; die fehlgeschlagene Runde wird aus dem Verlauf entfernt |
| Kopieren funktioniert nur bei offenem Overlay | `wl-clipboard` installieren, damit unter Wayland `wl-copy` genutzt wird |
| `lens-eye: command not found` | `~/.local/bin` zum `PATH` hinzufügen oder `~/.local/bin/lens-eye` direkt starten |
| Overlay erscheint außerhalb von Hyprland nicht | Unterstütztes Ziel ist Hyprland/Wayland; Erkennung per `hyprctl`, Aufnahme per `grim` |

---

## 🧪 Tests

```bash
QT_QPA_PLATFORM=offscreen python3 tests/test_offscreen.py
python3 -m py_compile overlay.py
bash -n install.sh uninstall.sh bin/lens-eye
```

Die Offscreen-Suite prüft alle 19 Oberflächen-Übersetzungstabellen, RTL/LTR-Logik, Markdown-Rendering und -Escaping, Konfigurationssicherheit und -validierung, Streaming und Modellabruf gegen einen lokalen Mock-HTTP-Server, den Einstellungsdialog in jeder Sprache, die Panel-Werkzeuge (Kopieren/Speichern/Wiederholen/RTL) sowie leere Antworten und leere Zwischenablage. **Sie öffnet nie das Overlay, macht nie Bildschirmaufnahmen und ruft nie eine echte API auf.**

---

## 🧹 Deinstallation

```bash
./uninstall.sh            # entfernt Dateien und Hyprland-Blöcke, behält Konfiguration/Schlüssel
./uninstall.sh --purge    # löscht zusätzlich ~/.config/lens-eye und Sicherungen
```

Der Deinstaller entfernt nur die von ihm eingefügten markierten Blöcke, lädt Hyprland bei Bedarf neu, beendet ein laufendes Overlay nur, wenn dessen PID-Datei auf das installierte `overlay.py` zeigt, und lässt den Rest deiner Konfiguration unangetastet.

---

## 📄 Lizenz

[MIT](LICENSE) © 2026 sscodergaming-hue

Chashm ist ein unabhängiges Projekt und steht in keiner Verbindung zu an AI screen lens oder GapGPT. „OpenAI-kompatibel“ bedeutet, dass das gängige `/chat/completions`-Format verwendet wird; den Anbieter wählst du selbst.
