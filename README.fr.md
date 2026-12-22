<p align="center">
  <img src="docs/banner.png" alt="چشم — Chashm : loupe IA locale pour Hyprland" width="100%">
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.fa.md">فارسی</a> ·
  <a href="README.ar.md">العربية</a> ·
  <a href="README.es.md">Español</a> ·
  <b>Français</b> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.zh.md">中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.tr.md">Türkçe</a> ·
  <a href="README.ko.md">한국어</a>
</p>

# چشم (Chashm) — une loupe IA pour votre écran

**Visez n'importe quoi sur votre écran. Demandez ce que vous voulez.**

Chashm est une surcouche locale de type an AI screen lens pour **Hyprland / Omarchy sur Wayland**. Appuyez sur `SUPER + SHIFT + Z`, sélectionnez une zone (ou prenez tout l'écran / collez une image), et une réponse en streaming apparaît dans un panneau en verre dépoli — via **n'importe quelle API de vision compatible OpenAI** (GapGPT par défaut). Votre clé API reste sur votre machine.

> État : **v2.0** — comptes, abonnements, paiements approuvés par l'administrateur, panneau web/PWA, mode compte sur ordinateur et versions Windows et Android. Vérifié par des tests backend/frontend/packaging, des tests Qt offscreen et des serveurs factices locaux ; ni la surcouche en direct, ni une API réelle, ni un serveur de production n'ont été lancés lors de la préparation.

![Écran de sélection](docs/preview-select.png)

![Panneau de réponse en persan (RTL)](docs/preview-result.png)

*Première image : sélection d'un graphique avec la loupe (interface anglaise). Deuxième : réponse en streaming avec outils et boutons rapides (interface persane RTL). Les aperçus sont générés à partir des vrais widgets ; votre bureau n'est pas touché.*

---

## 🆕 Nouveautés de la version 2.0

La version 2.0 ajoute des **comptes Chashm** sur un serveur auto-hébergé : formules Free / Plus / Pro avec quotas hebdomadaires ou mensuels, paiement par virement de carte à carte approuvé par l'administrateur avec envoi du reçu, panneau web bilingue (`(desktop account panel)`), panneau d'administration (`(desktop admin panel)`), PWA, et bureau avec le mode **Compte Chashm (abonnement)** en plus de **Ma propre clé API (BYOK)**. Des versions **Windows** (`Chashm.exe`) et **Android** (`Chashm-Android.apk`) sont également disponibles.

> **Les abonnements nécessitent un serveur déployé.** Guide : [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) · [`docs/DEPLOYMENT.fa.md`](docs/DEPLOYMENT.fa.md). Aucune application n'embarque de clé IA ni de données de paiement ; le mode BYOK fonctionne toujours sans serveur.

---

## ✨ Fonctionnalités

- **Surcouche en une touche** — `SUPER + SHIFT + Z` ouvre/ferme une surcouche sombre translucide sans bordure ; « چشم » figure aussi dans le menu des applications, avec une action séparée **Chashm Settings**.
- **Sélection, plein écran ou presse-papiers** — glissez-relâchez pour analyser une zone ; `Ctrl+A` prend tout l'écran ; `Ctrl+V` analyse l'image du presse-papiers.
- **Loupe** — zoom de **1,5× à 5,0×** à la molette ou avec `+` / `-` ; le niveau de zoom s'affiche près du curseur.
- **Réponses en streaming** — le texte arrive mot à mot avec titres, listes, listes numérotées, citations, liens et blocs de code Markdown. Un œil animé et une carte d'image « scannent » pendant la réflexion.
- **Questions de suivi** — la conversation garde le contexte ; l'image sélectionnée reste jointe au premier tour.
- **Boutons rapides** — *C'est quoi ?*, *Lire le texte* (OCR), *Traduire* (vers la langue de réponse choisie), *Détails*, *Résumer*.
- **Outils** — copier la réponse, copier l'image, enregistrer l'image (PNG/JPEG), réessayer après une erreur, choisir une nouvelle zone, ouvrir les réglages.
- **Presse-papiers Wayland persistant** — sur Wayland, `wl-copy` conserve texte/image après la fermeture de la surcouche (repli sur le presse-papiers Qt).
- **42 langues de réponse, 19 langues d'interface** — langues d'interface et de réponse séparées, RTL/LTR, direction automatique par réponse, polices adaptées à chaque écriture.
- **Votre fournisseur** — URL de base par défaut `https://api.gapgpt.ir/v1` ; toute API de vision compatible OpenAI fonctionne. Récupérez la liste des modèles en un clic ou saisissez un nom à la main.
- **Local et privé** — clé API stockée uniquement dans `~/.config/lens-eye/config.json` (mode `600`, écriture atomique) ; aucune télémétrie, aucun historique sur disque ; les captures ne vont qu'au fournisseur configuré.
- **Réseau robuste** — SSE et réponses classiques, `Content-Type` incorrect, contenu sous forme de liste, messages d'erreur clairs, annulation des requêtes obsolètes et retour arrière de l'historique en cas d'échec.

---

## 🧠 Langues

**Langues de réponse (42) :** persan, anglais, arabe, turc, russe, chinois simplifié, japonais, coréen, espagnol, français, allemand, italien, portugais, hindi, indonésien, néerlandais, ukrainien, hébreu, ourdou, vietnamien, polonais, suédois, danois, norvégien, finnois, tchèque, slovaque, roumain, hongrois, grec, bulgare, croate, serbe, catalan, bengali, thaï, malais, philippin, swahili, azerbaïdjanais, kurde (sorani), pachto.

**Langues d'interface (19, traductions complètes) :** فارسی, English, العربية, Türkçe, Русский, 简体中文, 日本語, 한국어, Español, Français, Deutsch, Italiano, Português, हिन्दी, Bahasa Indonesia, Nederlands, Українська, עברית, اردو.

- **Langue de réponse = Auto** (défaut) : répond dans la langue de votre dernier message, ou dans celle de l'interface pour les messages générés par l'application.
- **Langue de réponse = fixe** : répond toujours dans la langue choisie tout en citant le texte de l'image dans sa langue d'origine.
- La direction de l'interface (RTL/LTR) suit uniquement la **langue d'interface** ; chaque réponse a sa propre direction ; les blocs de code restent toujours LTR.
- Des carrés `□□□` ? Installez les polices Noto de l'écriture concernée (voir [Prérequis](#-prérequis)).

---

## 📦 Prérequis

| Composant | Utilité | Remarques |
|---|---|---|
| **Hyprland sur Wayland** | Surcouche plein écran, règles de fenêtres, détection d'écran | Développé sur Omarchy ; l'installateur gère les configurations Lua et `hyprland.conf` classique |
| **Python ≥ 3.9** | Exécution | `overlay.py` est une application PySide6 en un seul fichier |
| **PySide6 (Qt 6)** | Interface | Paquet Arch `pyside6` ou pip `PySide6` |
| **grim** | Capture d'écran | `grim -o <monitor> -` capture l'écran actif |
| **wl-clipboard** (`wl-copy`) | Presse-papiers persistant | Fortement recommandé ; sans lui, le presse-papiers Qt ne dure que tant que la surcouche est ouverte |
| **Polices Noto + JetBrains Mono Nerd** | Texte multilingue net | Recommandé : `noto-fonts`, `ttf-jetbrains-mono-nerd` ; ajoutez des polices CJK pour le chinois/japonais/coréen |

### Arch Linux / Omarchy

```bash
sudo pacman -S --needed python pyside6 grim wl-clipboard noto-fonts ttf-jetbrains-mono-nerd
# Optionnel pour les glyphes CJK (sur Omarchy : noto-fonts-cjk-vf)
sudo pacman -S --needed noto-fonts-cjk
```

### Debian / Ubuntu (les noms de paquets varient selon la version)

```bash
sudo apt install python3 python3-pyside6.qtwidgets python3-pyside6.qtgui \
  grim wl-clipboard fonts-noto-core fonts-noto-cjk fonts-jetbrains-mono
```

### Fedora

```bash
sudo dnf install python3 python3-pyside6 grim wl-clipboard \
  google-noto-sans-fonts google-noto-cjk-fonts jetbrains-mono-fonts
```

> L'installateur vérifie `python3`, `PySide6`, `grim` et `wl-copy` et affiche ces commandes en cas de manque. Pour ignorer la vérification : `./install.sh --skip-deps`.

---

## 🚀 Installation

```bash
git clone https://github.com/sscodergaming-hue/chashm.git
cd chashm
./install.sh
```

C'est tout. L'installateur s'exécute avec votre utilisateur (sans root) et :

1. Copie `overlay.py` dans `~/.local/share/lens-eye/overlay.py`.
2. Installe le lanceur dans `~/.local/bin/lens-eye`.
3. Installe l'icône dans `~/.local/share/icons/hicolor/scalable(desktop account panel)s/lens-eye.svg`.
4. Installe l'entrée de bureau (avec l'action **Settings**) dans `~/.local/share(desktop account panel)lications/lens-eye.desktop`.
5. Ajoute un bloc balisé et idempotent à votre configuration Hyprland :
   - Configuration Lua/Omarchy : `~/.config/hypr/bindings.lua` et `~/.config/hypr/looknfeel.lua`
   - Configuration classique : `~/.config/hypr/hyprland.conf`
   - Une sauvegarde horodatée de chaque fichier modifié est placée dans `~/.local/state/lens-eye/backups/`.
6. Lance `hyprctl reload` et vérifie `hyprctl configerrors` (si Hyprland est actif).

Options :

| Option | Effet |
|---|---|
| `--skip-deps` | Installe même si la vérification des dépendances échoue |
| `--no-hypr` | Ne modifie pas la configuration Hyprland (ajoutez un extrait de `hypr/` vous-même) |
| `--no-reload` | N'exécute pas `hyprctl reload` |
| `--help` | Affiche l'aide |

**Configuration manuelle :** copiez le bon fichier depuis [`hypr/`](hypr/) : `bindings.lua.snippet` + `looknfeel.lua.snippet` pour Lua/Omarchy, ou `hyprland.conf.snippet` pour la configuration classique. Remplacez `@LAUNCHER@` par le chemin absolu de `~/.local/bin/lens-eye`, puis rechargez Hyprland.

### Premier lancement

1. Appuyez sur **`SUPER + SHIFT + Z`** ou ouvrez **چشم / Chashm (AI Lens)** depuis le menu des applications.
2. Au premier lancement, la fenêtre **Réglages** s'ouvre automatiquement :
   - **URL de base de l'API** — par défaut `https://api.gapgpt.ir/v1` (à changer pour OpenAI, OpenRouter, un serveur local, etc.).
   - **Clé API** — collez la vôtre (stockée uniquement en local).
   - **Modèle** — cliquez sur **Récupérer les modèles** ou saisissez un modèle de vision (p. ex. `gpt-4o-mini`).
   - **Langue de l'interface** et **Langue de réponse** — l'aperçu se met à jour en direct.
3. Cliquez sur **Enregistrer** : la surcouche s'ouvre.

Vous pouvez rouvrir les réglages depuis le bouton **Réglages** du panneau, l'action **Chashm Settings** du menu, ou :

```bash
lens-eye --settings
```

> Ouvrir les réglages ne ferme jamais une surcouche déjà ouverte.

---

## 🕹️ Utilisation

### Écran de sélection

| Action | Effet |
|---|---|
| **Glisser avec le bouton gauche** | Sélectionne une zone ; le relâchement lance l'analyse |
| **Entrée** | Valide la sélection en cours |
| **`Ctrl + A`** | Analyse tout l'écran |
| **`Ctrl + V`** | Analyse l'image du presse-papiers |
| **`R`** ou **clic droit** | Efface la sélection |
| **Molette** ou **`+` / `-`** | Zoome la loupe (1,5×–5,0×) |
| **`Échap`** | Ferme la surcouche |

Les sélections inférieures à 24×24 px sont ignorées.

### Panneau de résultat

- **Boutons rapides :** C'est quoi ? / Lire le texte / Traduire / Détails / Résumer — un clic envoie le prompt immédiatement.
- **Champ de suivi :** saisissez votre question puis `Entrée` ou **Envoyer** ; l'image reste dans le contexte.
- **Copier la réponse / Copier l'image :** passe par `wl-copy` sur Wayland pour rester disponible après fermeture de la surcouche.
- **Enregistrer l'image :** enregistre la sélection en PNG ou JPEG ; dossier par défaut `~/Pictures` s'il existe, sinon le dossier personnel, avec un nom du type `chashm-YYYYMMDD-HHMMSS.png`.
- **Réessayer :** apparaît après une erreur et renvoie la dernière question.
- **Nouvelle sélection / Réglages / × :** choisir une autre zone, modifier la configuration ou fermer la surcouche.
- **`Échap`** ferme la surcouche.

---

## 🔑 Configuration

Les réglages sont stockés dans `~/.config/lens-eye/config.json` (créé au premier enregistrement, toujours en mode `600`) :

```json
{
  "baseUrl": "https://api.gapgpt.ir/v1",
  "apiKey": "sk-your-api-key-here",
  "model": "gpt-4o-mini",
  "uiLang": "fr",
  "answerLang": "auto"
}
```

| Clé | Signification | Valeurs |
|---|---|---|
| `baseUrl` | URL de base de l'API compatible OpenAI (incluez le chemin de version attendu par le fournisseur) | URL `http://` ou `https://` |
| `apiKey` | Clé du fournisseur | chaîne ; reste dans ce fichier local |
| `model` | Nom du modèle de vision | chaîne, p. ex. `gpt-4o-mini` |
| `uiLang` | Langue de l'interface | l'un des 19 codes (`fa`, `en`, `ar`, `tr`, `ru`, `zh`, `ja`, `ko`, `es`, `fr`, `de`, `it`, `pt`, `hi`, `id`, `nl`, `uk`, `he`, `ur`) |
| `answerLang` | Langue de réponse | `"auto"` ou l'un des 42 codes de langue |

- **Récupérer les modèles** appelle `GET <baseUrl>/models` avec votre clé.
- Les valeurs invalides d'un fichier modifié à la main reviennent à des valeurs sûres ; les anciens fichiers aux permissions trop larges sont resserrés à `600` au chargement.
- Un modèle se trouve dans [`config/config.example.json`](config/config.example.json). Ne committez jamais une vraie clé.
- L'installation ne crée aucun fichier de configuration ; rien n'est enregistré avant **Enregistrer** dans les réglages.

---

## 🔒 Confidentialité

- **Votre capture** n'est envoyée qu'à l'API que vous configurez, avec votre clé.
- **La clé API** n'est stockée que dans `~/.config/lens-eye/config.json` (mode `600`) ; elle n'est jamais journalisée par l'application ni présente dans ce dépôt.
- **L'historique** reste uniquement en mémoire et est effacé à la fermeture de la surcouche ou lors d'une nouvelle sélection. Une image n'est écrite sur disque que si vous cliquez sur **Enregistrer l'image**.
- **Aucune télémétrie, analyse, compte ni activité réseau en arrière-plan.** Les seuls appels vont vers votre URL de base (`/chat/completions` et, à la demande, `/models`).
- Le fournisseur par défaut est GapGPT (`https://api.gapgpt.ir/v1`) ; vous pouvez pointer `baseUrl` vers tout fournisseur compatible ou serveur local.

---

## 🛠️ Dépannage

| Problème | Solution |
|---|---|
| `SUPER + SHIFT + Z` ne fait rien | Relancez `./install.sh`, exécutez `hyprctl reload`, vérifiez `hyprctl configerrors` et le journal `${XDG_RUNTIME_DIR:-/tmp}/lens-eye.log` |
| Le journal indique `overlay.py not found` | Relancez `./install.sh` ; le lanceur attend `~/.local/share/lens-eye/overlay.py` |
| Écran noir dans la surcouche | Vérifiez que `grim` et `hyprctl` fonctionnent dans votre session Hyprland |
| La fenêtre de réglages est plein écran ou avec bordure | Les règles Hyprland ne sont pas chargées ; vérifiez les blocs balisés et rechargez |
| Le raccourci ferme la surcouche ouverte | C'est voulu : le raccourci bascule. Utilisez le bouton **Réglages** lorsqu'elle est ouverte |
| Des carrés `□□□` remplacent des lettres | Installez les polices Noto de l'écriture (et CJK pour chinois/japonais/coréen) |
| `HTTP 401/403` | Clé API incorrecte ou absente ; ressaisissez-la dans les réglages |
| `HTTP 404` ou « modèle introuvable » | Vérifiez `baseUrl` (souvent `/v1` est nécessaire), cliquez sur **Récupérer les modèles** et choisissez un modèle de vision |
| Réponse vide ou flux interrompu | Vérifiez le quota/réseau du fournisseur et cliquez sur **Réessayer** ; le tour échoué est retiré de l'historique |
| Le copier ne fonctionne que surcouche ouverte | Installez `wl-clipboard` pour utiliser `wl-copy` sur Wayland |
| `lens-eye: command not found` | Ajoutez `~/.local/bin` à votre `PATH` ou lancez `~/.local/bin/lens-eye` |
| La surcouche n'apparaît pas hors Hyprland | La cible prise en charge est Hyprland/Wayland ; la détection utilise `hyprctl` et la capture `grim` |

---

## 🧪 Tests

```bash
QT_QPA_PLATFORM=offscreen python3 tests/test_offscreen.py
python3 -m py_compile overlay.py
bash -n install.sh uninstall.sh bin/lens-eye
```

La suite offscreen vérifie les 19 tables de traduction, la logique RTL/LTR, le rendu et l'échappement Markdown, la sécurité et la validation de la configuration, le streaming et la récupération des modèles face à un serveur HTTP local simulé, la boîte de réglages dans toutes les langues, les outils du panneau (copier/enregistrer/réessayer/RTL) et les cas de réponse vide ou de presse-papiers vide. **Elle n'ouvre jamais la surcouche, ne capture jamais l'écran et n'appelle jamais une vraie API.**

---

## 🧹 Désinstallation

```bash
./uninstall.sh            # retire les fichiers et les blocs Hyprland, conserve config/clé
./uninstall.sh --purge    # supprime aussi ~/.config/lens-eye et les sauvegardes
```

Le désinstalleur ne retire que les blocs balisés qu'il a ajoutés, recharge Hyprland si besoin, n'arrête une surcouche en cours que si son fichier PID pointe vers l'`overlay.py` installé, et laisse le reste de votre configuration intact.

---

## 📄 Licence

[MIT](LICENSE) © 2026 sscodergaming-hue

Chashm est un projet indépendant, sans affiliation avec an AI screen lens ni GapGPT. « Compatible OpenAI » signifie qu'il utilise le format courant `/chat/completions` ; vous choisissez votre fournisseur.
