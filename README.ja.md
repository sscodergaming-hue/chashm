<p align="center">
  <img src="docs/banner.png" alt="چشم — Chashm：Hyprland 向けローカル AI レンズ" width="100%">
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.fa.md">فارسی</a> ·
  <a href="README.ar.md">العربية</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.zh.md">中文</a> ·
  <b>日本語</b> ·
  <a href="README.tr.md">Türkçe</a> ·
  <a href="README.ko.md">한국어</a>
</p>

# چشم（Chashm）— 画面のための AI レンズ

**画面上の何にでも狙いを定めて、何でも聞けます。**

Chashm は **Wayland 上の Hyprland / Omarchy** 向けの、Google レンズ風のローカルファーストなオーバーレイです。`SUPER + SHIFT + Z` を押して範囲をドラッグ（または画面全体を取得／クリップボードの画像を貼り付け）すると、すりガラス調のパネルにストリーミング回答が表示されます。**OpenAI 互換のビジョン API なら何でも**利用可能（既定は GapGPT）。API キーはあなたの PC にだけ保存されます。

> 状態：**v2.0** — アカウント、サブスクリプション、管理者承認の支払い、Web パネル/PWA、デスクトップのアカウントモード、Windows・Android 版を追加。バックエンド／フロントエンド／パッケージングのテスト、オフスクリーン Qt テスト、ローカルのモックサーバーで検証済み。リリース準備中にオーバーレイの実起動、実際の API、本番サーバーは使用していません。

![範囲選択オーバーレイ](docs/preview-select.png)

![ペルシア語（RTL）の回答パネル](docs/preview-result.png)

*1 枚目：拡大鏡でグラフを選択（英語 UI）。2 枚目：ツールとクイックボタン付きのストリーミング回答（ペルシア語 RTL UI）。プレビューは実際のウィジェットからオフスクリーンで描画したもので、デスクトップには触れません。*

---

## 🆕 v2.0 の新機能

v2.0 では、セルフホスト型サーバーによる **Chashm アカウント** を追加しました。無料 / Plus / Pro プラン（週次・月次の利用枠）、管理者承認付きのカード間振込とレシート画像アップロード、バイリンガルの Web パネル（`(desktop account panel)`）、管理パネル（`(desktop admin panel)`）、PWA、そして **Chashm アカウント（サブスクリプション）** モード（従来の **自分の API キー（BYOK）** と併存）を備えたデスクトップ版です。**Windows**（`Chashm.exe`）と **Android**（`Chashm-Android.apk`）向けビルドも提供します。

> **サブスクリプションにはサーバーのデプロイが必要です。** 手順：[`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) · [`docs/DEPLOYMENT.fa.md`](docs/DEPLOYMENT.fa.md)。アプリに AI キーや支払い情報は含まれません。BYOK はサーバーなしで引き続き動作します。

---

## ✨ 機能

- **ワンキーのオーバーレイ** — `SUPER + SHIFT + Z` で枠なし・半透明のダークオーバーレイを開閉。「چشم」はアプリメニューにもあり、独立した **Chashm Settings** アクションも用意されています。
- **範囲選択・全画面・クリップボード** — ドラッグして離すと自動で分析。`Ctrl+A` で全画面、`Ctrl+V` でクリップボードの画像。
- **拡大鏡** — ホイールまたは `+` / `-` で **1.5×〜5.0×**。現在の倍率がカーソルのそばに表示されます。
- **ストリーミング回答** — 単語ごとに表示され、Markdown の見出し・リスト・番号付きリスト・引用・リンク・コードブロックに対応。モデルが考える間、アニメーションする目と画像カードがスキャン表示されます。
- **追加質問** — 会話の文脈を保持し、選択した画像は最初のターンに紐づいたままです。
- **クイックボタン** — 「これ何？」「テキストを読む」（OCR）「翻訳」（選択した回答言語へ）「詳しく」「要約」。
- **ツール** — 回答をコピー、画像をコピー、画像を保存（PNG/JPEG）、エラー後に再試行、新しい範囲を選択、設定を開く。
- **Wayland の永続クリップボード** — Wayland では `wl-copy` を使い、オーバーレイを閉じた後もテキスト／画像が残ります（Qt クリップボードはフォールバック）。
- **42 の回答言語、19 の UI 言語** — UI 言語と回答言語を個別に設定、RTL/LTR 対応、回答ごとに自動で方向を判定、文字体系に合ったフォント。
- **自分のプロバイダー** — 既定の Base URL は `https://api.gapgpt.ir/v1`。OpenAI 互換のビジョン API なら何でも使えます。モデル一覧をワンクリックで取得するか、手入力も可能。
- **ローカルでプライベート** — API キーは `~/.config/lens-eye/config.json`（モード `600`、アトミック書き込み）のみに保存。テレメトリなし、履歴のディスク保存なし。スクリーンショットは設定したプロバイダーにだけ送信されます。
- **堅牢なネットワーク処理** — SSE と非 SSE の両方、誤った `Content-Type`、リスト形式のコンテンツ、分かりやすいエラーメッセージ、古いリクエストのキャンセル、失敗時の履歴ロールバック。

---

## 🧠 言語

**回答言語（42）：** ペルシア語、英語、アラビア語、トルコ語、ロシア語、中国語（簡体字）、日本語、韓国語、スペイン語、フランス語、ドイツ語、イタリア語、ポルトガル語、ヒンディー語、インドネシア語、オランダ語、ウクライナ語、ヘブライ語、ウルドゥー語、ベトナム語、ポーランド語、スウェーデン語、デンマーク語、ノルウェー語、フィンランド語、チェコ語、スロバキア語、ルーマニア語、ハンガリー語、ギリシャ語、ブルガリア語、クロアチア語、セルビア語、カタロニア語、ベンガル語、タイ語、マレー語、フィリピン語、スワヒリ語、アゼルバイジャン語、クルド語（ソラニー）、パシュトー語。

**UI 言語（19、完全翻訳）：** فارسی、English、العربية、Türkçe、Русский、简体中文、日本語、한국어、Español、Français、Deutsch、Italiano、Português、हिन्दी、Bahasa Indonesia、Nederlands、Українська、עברית、اردو。

- **回答言語 = 自動**（既定）：最後のメッセージの言語で回答。アプリが生成するプロンプトには UI 言語を使用します。
- **回答言語 = 固定**：常に選んだ言語で回答し、画像内のテキストは原文のまま引用します。
- UI の方向（RTL/LTR）は **UI 言語**にのみ従います。各回答は独自の方向を持ち、コードブロックは常に LTR です。
- `□□□` と表示される場合は、その文字体系の Noto フォントをインストールしてください（[動作環境](#-動作環境)）。

---

## 📦 動作環境

| コンポーネント | 用途 | 備考 |
|---|---|---|
| **Wayland 上の Hyprland** | 全画面オーバーレイ、ウィンドウルール、モニター検出 | Omarchy で開発。インストーラーは Lua 設定と従来の `hyprland.conf` の両方に対応 |
| **Python ≥ 3.9** | アプリの実行 | `overlay.py` は単一ファイルの PySide6 アプリ |
| **PySide6 (Qt 6)** | UI | Arch パッケージ `pyside6` または pip の `PySide6` |
| **grim** | 画面キャプチャ | `grim -o <monitor> -` でアクティブなモニターを取得 |
| **wl-clipboard**（`wl-copy`） | 永続クリップボード | 強く推奨。ない場合、Qt クリップボードはオーバーレイを開いている間だけ有効 |
| **Noto フォント + JetBrains Mono Nerd** | 多言語テキストを鮮明に | 推奨：`noto-fonts`、`ttf-jetbrains-mono-nerd`。中国語・日本語・韓国語には CJK フォントも追加 |

### Arch Linux / Omarchy

```bash
sudo pacman -S --needed python pyside6 grim wl-clipboard noto-fonts ttf-jetbrains-mono-nerd
# CJK グリフ用（任意。Omarchy では noto-fonts-cjk-vf）
sudo pacman -S --needed noto-fonts-cjk
```

### Debian / Ubuntu（パッケージ名はリリースにより異なります）

```bash
sudo apt install python3 python3-pyside6.qtwidgets python3-pyside6.qtgui \
  grim wl-clipboard fonts-noto-core fonts-noto-cjk fonts-jetbrains-mono
```

### Fedora

```bash
sudo dnf install python3 python3-pyside6 grim wl-clipboard \
  google-noto-sans-fonts google-noto-cjk-fonts jetbrains-mono-fonts
```

> インストーラーは `python3`、`PySide6`、`grim`、`wl-copy` を確認し、不足があればこれらのコマンドを表示します。確認をスキップするには `./install.sh --skip-deps`。

---

## 🚀 インストール

```bash
git clone https://github.com/sscodergaming-hue/chashm.git
cd chashm
./install.sh
```

これだけです。インストーラーは一般ユーザーとして実行され（root 不要）、以下を行います。

1. `overlay.py` を `~/.local/share/lens-eye/overlay.py` にコピー。
2. ランチャーを `~/.local/bin/lens-eye` に配置。
3. アイコンを `~/.local/share/icons/hicolor/scalable(desktop account panel)s/lens-eye.svg` に配置。
4. デスクトップエントリ（**Settings** アクション付き）を `~/.local/share(desktop account panel)lications/lens-eye.desktop` に配置。
5. Hyprland 設定にマーカー付き・冪等なブロックを追加：
   - Lua/Omarchy 設定：`~/.config/hypr/bindings.lua` と `~/.config/hypr/looknfeel.lua`
   - 従来の設定：`~/.config/hypr/hyprland.conf`
   - 変更した各ファイルのタイムスタンプ付きバックアップを `~/.local/state/lens-eye/backups/` に保存。
6. `hyprctl reload` を実行し、`hyprctl configerrors` を確認（Hyprland が動作中の場合）。

オプション：

| オプション | 効果 |
|---|---|
| `--skip-deps` | 依存関係チェックに失敗してもファイルをインストール |
| `--no-hypr` | Hyprland 設定を変更しない（`hypr/` のスニペットを手動で追加） |
| `--no-reload` | `hyprctl reload` を実行しない |
| `--help` | ヘルプを表示 |

**手動設定：** [`hypr/`](hypr/) から適切なファイルをコピーします。Lua/Omarchy なら `bindings.lua.snippet` と `looknfeel.lua.snippet`、従来の設定なら `hyprland.conf.snippet`。`@LAUNCHER@` を `~/.local/bin/lens-eye` の絶対パスに置き換え、Hyprland をリロードしてください。

### 初回起動

1. **`SUPER + SHIFT + Z`** を押すか、アプリメニューから **چشم / Chashm (AI Lens)** を開きます。
2. 初回起動時は **設定** ダイアログが自動で開きます：
   - **API Base URL** — 既定は `https://api.gapgpt.ir/v1`（OpenAI、OpenRouter、ローカルサーバーなどに変更可能）。
   - **API キー** — 自分のキーを貼り付け（ローカルにのみ保存）。
   - **モデル** — **モデルを取得** を押すか、ビジョン対応モデル名（例：`gpt-4o-mini`）を入力。
   - **UI 言語** と **回答言語** — プレビューは即時更新。
3. **保存** を押すとオーバーレイが開きます。

設定はパネルの **設定** ボタン、アプリメニューの **Chashm Settings**、または次のコマンドからいつでも開けます：

```bash
lens-eye --settings
```

> 設定を開いても、すでに開いているオーバーレイは閉じません。

---

## 🕹️ 使い方

### 選択画面

| 操作 | 動作 |
|---|---|
| **左ボタンでドラッグ** | 範囲を選択。離すと自動で分析 |
| **Enter** | 現在の選択を確定 |
| **`Ctrl + A`** | 画面全体を分析 |
| **`Ctrl + V`** | クリップボードの画像を分析 |
| **`R`** または **右クリック** | 選択をリセット |
| **ホイール** または **`+` / `-`** | 拡大鏡のズーム（1.5×〜5.0×） |
| **`Esc`** | オーバーレイを閉じる |

24×24 px 未満の選択は無視されます。

### 結果パネル

- **クイックボタン：** これ何？／テキストを読む／翻訳／詳しく／要約 — クリックですぐ送信。
- **追加質問ボックス：** 質問を入力して `Enter` または **送信**。画像は会話の文脈に残ります。
- **回答をコピー／画像をコピー：** Wayland では `wl-copy` を使用するため、オーバーレイを閉じても利用できます。
- **画像を保存：** 選択範囲を PNG または JPEG で保存。既定のフォルダーは `~/Pictures`（存在する場合）、なければホーム。ファイル名は `chashm-YYYYMMDD-HHMMSS.png` の形式。
- **再試行：** エラー後に表示され、最後の質問を再送信します。
- **再選択／設定／×：** 新しい範囲を選ぶ、設定を変更、オーバーレイを閉じる。
- **`Esc`** でオーバーレイを閉じます。

---

## 🔑 設定

設定は `~/.config/lens-eye/config.json` に保存されます（初回保存時に作成、常にモード `600`）：

```json
{
  "baseUrl": "https://api.gapgpt.ir/v1",
  "apiKey": "sk-your-api-key-here",
  "model": "gpt-4o-mini",
  "uiLang": "ja",
  "answerLang": "auto"
}
```

| キー | 意味 | 値 |
|---|---|---|
| `baseUrl` | OpenAI 互換 API のベース URL（プロバイダーが要求するバージョンパスを含める） | `http://` または `https://` の URL |
| `apiKey` | プロバイダーのキー | 文字列。このローカルファイルのみに保存 |
| `model` | ビジョン対応モデル名 | 文字列、例：`gpt-4o-mini` |
| `uiLang` | UI 言語 | 19 のコードのいずれか（`fa`, `en`, `ar`, `tr`, `ru`, `zh`, `ja`, `ko`, `es`, `fr`, `de`, `it`, `pt`, `hi`, `id`, `nl`, `uk`, `he`, `ur`） |
| `answerLang` | 回答言語 | `"auto"` または 42 の言語コードのいずれか |

- **モデルを取得** はキー付きで `GET <baseUrl>/models` を呼び出します。
- 手編集した設定の不正な値は安全な既定値に戻り、権限が緩い古いファイルは読み込み時に `600` に引き締められます。
- テンプレートは [`config/config.example.json`](config/config.example.json)。実際のキーは絶対にコミットしないでください。
- インストール時に設定ファイルは作成されません。設定で **保存** を押すまで何も書き込まれません。

---

## 🔒 プライバシー

- **スクリーンショット** は設定した API エンドポイントにだけ、あなたのキーで送信されます。
- **API キー** は `~/.config/lens-eye/config.json`（モード `600`）のみに保存され、アプリのログにもこのリポジトリにも含まれません。
- **会話履歴** はメモリー内のみで、オーバーレイを閉じるか新しい範囲を選ぶと消去されます。画像がディスクに書き込まれるのは **画像を保存** を押したときだけです。
- **テレメトリ、解析、アカウント、バックグラウンド通信はありません。** 通信は設定した Base URL への `/chat/completions` と、要求時の `/models` のみです。
- 既定のプロバイダーは GapGPT（`https://api.gapgpt.ir/v1`）。`baseUrl` は任意の互換プロバイダーやローカルサーバーに変更できます。

---

## 🛠️ トラブルシューティング

| 問題 | 解決方法 |
|---|---|
| `SUPER + SHIFT + Z` が効かない | `./install.sh` を再実行し、`hyprctl reload`、`hyprctl configerrors`、ログ `${XDG_RUNTIME_DIR:-/tmp}/lens-eye.log` を確認 |
| ログに `overlay.py not found` | `./install.sh` を再実行。ランチャーは `~/.local/share/lens-eye/overlay.py` を期待します |
| オーバーレイの画面が真っ黒 | Hyprland セッションで `grim` と `hyprctl` が動作するか確認 |
| 設定ウィンドウが全画面になる／枠が付く | Hyprland ルールが読み込まれていません。マーカー付きブロックを確認してリロード |
| ショートカットで開いているオーバーレイが閉じる | 仕様です（トグル）。開いている間は **設定** ボタンを使用 |
| 文字が `□□□` になる | その文字体系の Noto フォントをインストール（中国語・日本語・韓国語は CJK も） |
| `HTTP 401/403` | API キーが誤りまたは未入力。設定で再入力 |
| `HTTP 404` または「モデルが見つからない」 | `baseUrl` を確認（多くの場合 `/v1` が必要）、**モデルを取得** を押してビジョン対応モデルを選択 |
| 回答が空／ストリームが途切れる | プロバイダーの残量・ネットワークを確認し **再試行**。失敗したターンは履歴から削除されます |
| コピーがオーバーレイを開いている間だけ有効 | `wl-clipboard` をインストールして Wayland で `wl-copy` を使う |
| `lens-eye: command not found` | `~/.local/bin` を `PATH` に追加するか、`~/.local/bin/lens-eye` を直接実行 |
| Hyprland 以外でオーバーレイが出ない | 対応環境は Hyprland/Wayland。検出は `hyprctl`、キャプチャは `grim` を使用 |

---

## 🧪 テスト

```bash
QT_QPA_PLATFORM=offscreen python3 tests/test_offscreen.py
python3 -m py_compile overlay.py
bash -n install.sh uninstall.sh bin/lens-eye
```

オフスクリーンスイートは、19 の UI 翻訳テーブル、RTL/LTR ロジック、Markdown の描画とエスケープ、設定の安全性と検証、ローカルのモック HTTP サーバーに対するストリーミングとモデル取得、全言語の設定ダイアログ、パネルツール（コピー／保存／再試行／RTL）、空回答・空クリップボードのエッジケースを確認します。**オーバーレイを開かず、画面をキャプチャせず、実際の API も呼び出しません。**

---

## 🧹 アンインストール

```bash
./uninstall.sh            # アプリファイルと Hyprland ブロックを削除、設定/キーは保持
./uninstall.sh --purge    # ~/.config/lens-eye とバックアップも削除
```

アンインストーラーは自分が追加したマーカー付きブロックだけを削除し、必要なら Hyprland をリロードします。実行中のオーバーレイは PID ファイルがインストール済みの `overlay.py` を指している場合のみ停止し、その他の設定には触れません。

---

## 📄 ライセンス

[MIT](LICENSE) © 2026 sscodergaming-hue

Chashm は独立したプロジェクトであり、an AI screen lens や GapGPT とは提携していません。「OpenAI 互換」とは一般的な `/chat/completions` 形式を使うという意味で、プロバイダーはあなたが選べます。
