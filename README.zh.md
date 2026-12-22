<p align="center">
  <img src="docs/banner.png" alt="چشم — Chashm：适用于 Hyprland 的本地 AI 镜头" width="100%">
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.fa.md">فارسی</a> ·
  <a href="README.ar.md">العربية</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.ru.md">Русский</a> ·
  <b>中文</b> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.tr.md">Türkçe</a> ·
  <a href="README.ko.md">한국어</a>
</p>

# چشم（Chashm）— 屏幕上的 AI 镜头

**指向屏幕上的任何内容，想问什么就问什么。**

Chashm 是一款面向 **Wayland 上的 Hyprland / Omarchy** 的本地优先、类似 an AI screen lens 的全屏浮层。按 `SUPER + SHIFT + Z`，框选屏幕区域（或截取整个屏幕 / 粘贴剪贴板图片），回答就会以流式方式显示在磨砂玻璃面板中——支持**任何兼容 OpenAI 的视觉 API**（默认 GapGPT）。API 密钥只保存在你的电脑上。

> 状态：**v2.0**——新增账户、订阅、管理员审核付款、网页版面板/PWA、桌面端账户模式以及 Windows 和 Android 版本。已通过后端/前端/打包测试、离屏 Qt 测试和本地模拟服务器验证；准备发布期间未实际启动浮层、真实 API 或生产服务器。

![框选浮层](docs/preview-select.png)

![波斯语（RTL）回答面板](docs/preview-result.png)

*第一张：用放大镜框选图表（英文界面）。第二张：带工具按钮和快捷按钮的流式回答（波斯语 RTL 界面）。预览图由真实控件离屏渲染，不会触碰你的桌面。*

---

## 🆕 2.0 新功能

2.0 版新增基于自托管服务器的 **Chashm 账户**：免费 / Plus / Pro 套餐（按周或按月配额）、管理员审核的银行卡转账付款与回执上传、双语网页面板（`(desktop account panel)`）、管理面板（`(desktop admin panel)`）、PWA，以及桌面端在 **自带 API 密钥（BYOK）** 之外新增的 **Chashm 账户（订阅）** 模式。同时提供 **Windows**（`Chashm.exe`）和 **Android**（`Chashm-Android.apk`）版本。

> **订阅功能需要部署服务器。** 指南：[`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) · [`docs/DEPLOYMENT.fa.md`](docs/DEPLOYMENT.fa.md)。应用不包含任何 AI 密钥或支付信息；BYOK 模式无需服务器即可继续使用。

---

## ✨ 功能

- **一键浮层** — `SUPER + SHIFT + Z` 打开/关闭无边框半透明深色浮层；应用菜单中也有「چشم」，并带独立的 **Chashm Settings** 操作。
- **框选、全屏或剪贴板** — 拖动框选后松开即自动分析；`Ctrl+A` 分析全屏；`Ctrl+V` 粘贴剪贴板图片。
- **放大镜** — 用滚轮或 `+` / `-` 在 **1.5× 到 5.0×** 之间缩放，光标旁显示当前倍率。
- **流式回答** — 逐词显示，支持 Markdown 标题、列表、有序列表、引用、链接和代码块。模型思考时，动态眼睛和图片卡片会显示扫描动画。
- **追问** — 对话保留上下文，所选图片在首轮之后仍保留在上下文中。
- **快捷按钮** —「这是什么？」「读取文字」（OCR）「翻译」（译为所选回答语言）「详细说明」「总结」。
- **结果工具** — 复制回答、复制图片、保存图片（PNG/JPEG）、出错后重试、重新框选、打开设置。
- **Wayland 持久剪贴板** — 在 Wayland 上使用 `wl-copy`，关闭浮层后文字/图片仍留在剪贴板（Qt 剪贴板作为后备）。
- **42 种回答语言、19 种界面语言** — 界面语言与回答语言分开设置，支持 RTL/LTR、按回答自动判断方向，并为不同文字选择合适字体。
- **自带服务商** — 默认 Base URL 为 `https://api.gapgpt.ir/v1`；任何兼容 OpenAI 的视觉接口都可以使用。一键获取模型列表，或手动输入模型名称。
- **本地且私密** — API 密钥只保存在 `~/.config/lens-eye/config.json`（权限 `600`，原子写入）；无遥测，不在磁盘保存历史；截图只发送到你配置的服务商。
- **稳健的网络处理** — 支持 SSE 与普通响应、错误的 `Content-Type`、列表形式的内容、清晰的错误信息、取消旧请求以及失败时回滚历史。

---

## 🧠 语言

**回答语言（42 种）：** 波斯语、英语、阿拉伯语、土耳其语、俄语、简体中文、日语、韩语、西班牙语、法语、德语、意大利语、葡萄牙语、印地语、印度尼西亚语、荷兰语、乌克兰语、希伯来语、乌尔都语、越南语、波兰语、瑞典语、丹麦语、挪威语、芬兰语、捷克语、斯洛伐克语、罗马尼亚语、匈牙利语、希腊语、保加利亚语、克罗地亚语、塞尔维亚语、加泰罗尼亚语、孟加拉语、泰语、马来语、菲律宾语、斯瓦希里语、阿塞拜疆语、库尔德语（索拉尼）、普什图语。

**界面语言（19 种，完整翻译）：** فارسی、English、العربية、Türkçe、Русский、简体中文、日本語、한국어、Español、Français、Deutsch、Italiano、Português、हिन्दी、Bahasa Indonesia、Nederlands、Українська、עברית、اردو。

- **回答语言 = 自动**（默认）：用你最后一条消息的语言回答；应用生成的提示则使用界面语言。
- **回答语言 = 固定**：始终用所选语言回答，同时按原文引用图片中的文字。
- 界面方向（RTL/LTR）只跟随**界面语言**；每条回答有自己的方向；代码块始终保持 LTR。
- 出现 `□□□` 方块？请安装对应文字的 Noto 字体（见[环境要求](#-环境要求)）。

---

## 📦 环境要求

| 组件 | 用途 | 说明 |
|---|---|---|
| **Wayland 上的 Hyprland** | 全屏浮层、窗口规则、显示器检测 | 在 Omarchy 上开发；安装脚本同时支持 Lua 配置和经典 `hyprland.conf` |
| **Python ≥ 3.9** | 运行应用 | `overlay.py` 是单文件 PySide6 应用 |
| **PySide6 (Qt 6)** | 界面 | Arch 软件包 `pyside6` 或 pip 包 `PySide6` |
| **grim** | 截屏 | `grim -o <monitor> -` 截取当前显示器 |
| **wl-clipboard**（`wl-copy`） | 持久剪贴板 | 强烈推荐；没有它，Qt 剪贴板只在浮层打开期间有效 |
| **Noto 字体 + JetBrains Mono Nerd** | 清晰的多语言文字 | 推荐：`noto-fonts`、`ttf-jetbrains-mono-nerd`；中日韩需另装 CJK 字体 |

### Arch Linux / Omarchy

```bash
sudo pacman -S --needed python pyside6 grim wl-clipboard noto-fonts ttf-jetbrains-mono-nerd
# 可选：CJK 字形（Omarchy 上为 noto-fonts-cjk-vf）
sudo pacman -S --needed noto-fonts-cjk
```

### Debian / Ubuntu（软件包名称随版本略有不同）

```bash
sudo apt install python3 python3-pyside6.qtwidgets python3-pyside6.qtgui \
  grim wl-clipboard fonts-noto-core fonts-noto-cjk fonts-jetbrains-mono
```

### Fedora

```bash
sudo dnf install python3 python3-pyside6 grim wl-clipboard \
  google-noto-sans-fonts google-noto-cjk-fonts jetbrains-mono-fonts
```

> 安装脚本会检查 `python3`、`PySide6`、`grim` 和 `wl-copy`，缺少时会打印上述命令。跳过检查：`./install.sh --skip-deps`。

---

## 🚀 安装

```bash
git clone https://github.com/sscodergaming-hue/chashm.git
cd chashm
./install.sh
```

完成。安装脚本以当前用户身份运行（无需 root），会：

1. 把 `overlay.py` 安装到 `~/.local/share/lens-eye/overlay.py`。
2. 把启动器安装到 `~/.local/bin/lens-eye`。
3. 把图标安装到 `~/.local/share/icons/hicolor/scalable(desktop account panel)s/lens-eye.svg`。
4. 把桌面入口（含 **Settings** 操作）安装到 `~/.local/share(desktop account panel)lications/lens-eye.desktop`。
5. 向 Hyprland 配置加入带标记、可重复执行的配置块：
   - Lua/Omarchy 配置：`~/.config/hypr/bindings.lua` 和 `~/.config/hypr/looknfeel.lua`
   - 经典配置：`~/.config/hypr/hyprland.conf`
   - 每个被修改文件的带时间戳备份保存在 `~/.local/state/lens-eye/backups/`。
6. 运行 `hyprctl reload` 并检查 `hyprctl configerrors`（如果 Hyprland 正在运行）。

选项：

| 选项 | 作用 |
|---|---|
| `--skip-deps` | 即使依赖检查失败也安装文件 |
| `--no-hypr` | 不修改 Hyprland 配置（可手动添加 `hypr/` 中的片段） |
| `--no-reload` | 不运行 `hyprctl reload` |
| `--help` | 显示帮助 |

**手动配置：** 从 [`hypr/`](hypr/) 复制对应文件：Lua/Omarchy 用 `bindings.lua.snippet` + `looknfeel.lua.snippet`，经典配置用 `hyprland.conf.snippet`。把 `@LAUNCHER@` 替换为 `~/.local/bin/lens-eye` 的绝对路径，然后重新加载 Hyprland。

### 首次运行

1. 按 **`SUPER + SHIFT + Z`**，或从应用菜单打开 **چشم / Chashm (AI Lens)**。
2. 首次启动会自动打开**设置**窗口：
   - **API Base URL** — 默认 `https://api.gapgpt.ir/v1`（可改为 OpenAI、OpenRouter、本地服务器等）。
   - **API 密钥** — 粘贴你自己的密钥（仅保存在本地）。
   - **模型** — 点击**获取模型**，或输入支持视觉的模型名（如 `gpt-4o-mini`）。
   - **界面语言**和**回答语言** — 预览会实时更新。
3. 点击**保存**，浮层即会打开。

之后可随时通过面板上的**设置**按钮、应用菜单中的 **Chashm Settings**，或命令重新打开设置：

```bash
lens-eye --settings
```

> 打开设置永远不会关闭已经打开的浮层。

---

## 🕹️ 使用方法

### 框选界面

| 操作 | 效果 |
|---|---|
| **按住鼠标左键拖动** | 选择区域；松开后自动分析 |
| **Enter** | 确认当前选区 |
| **`Ctrl + A`** | 分析整个屏幕 |
| **`Ctrl + V`** | 分析剪贴板中的图片 |
| **`R`** 或**右键** | 清除选区 |
| **滚轮**或 **`+` / `-`** | 缩放放大镜（1.5×–5.0×） |
| **`Esc`** | 关闭浮层 |

小于 24×24 像素的选区会被忽略。

### 结果面板

- **快捷按钮：** 这是什么？/ 读取文字 / 翻译 / 详细说明 / 总结——点击即发送对应提示。
- **追问输入框：** 输入问题后按 `Enter` 或**发送**；图片会一直保留在上下文中。
- **复制回答 / 复制图片：** 在 Wayland 上通过 `wl-copy` 复制，关闭浮层后仍可使用。
- **保存图片：** 将所选区域保存为 PNG 或 JPEG；默认目录为 `~/Pictures`（若存在），否则为主目录，文件名形如 `chashm-YYYYMMDD-HHMMSS.png`。
- **重试：** 出错后出现，重新发送上一个问题。
- **重新框选 / 设置 / ×：** 选择新区域、修改配置或关闭浮层。
- **`Esc`** 关闭浮层。

---

## 🔑 配置

设置保存在 `~/.config/lens-eye/config.json`（首次保存时创建，权限始终为 `600`）：

```json
{
  "baseUrl": "https://api.gapgpt.ir/v1",
  "apiKey": "sk-your-api-key-here",
  "model": "gpt-4o-mini",
  "uiLang": "zh",
  "answerLang": "auto"
}
```

| 键 | 含义 | 取值 |
|---|---|---|
| `baseUrl` | 兼容 OpenAI 的 API 基础地址（需包含服务商要求的版本路径） | `http://` 或 `https://` URL |
| `apiKey` | 你的服务商密钥 | 字符串；只保存在此本地文件 |
| `model` | 支持视觉的模型名 | 字符串，如 `gpt-4o-mini` |
| `uiLang` | 界面语言 | 19 个代码之一（`fa`, `en`, `ar`, `tr`, `ru`, `zh`, `ja`, `ko`, `es`, `fr`, `de`, `it`, `pt`, `hi`, `id`, `nl`, `uk`, `he`, `ur`） |
| `answerLang` | 回答语言 | `"auto"` 或 42 个语言代码之一 |

- **获取模型**会携带你的密钥调用 `GET <baseUrl>/models`。
- 手动编辑产生的无效或非字符串值会回退到安全默认值；权限过宽的旧文件在加载时会被收紧为 `600`。
- 模板见 [`config/config.example.json`](config/config.example.json)。切勿提交真实密钥。
- 安装时不会创建配置文件；只有在设置中点击**保存**后才会写入。

---

## 🔒 隐私

- **你的截图**只会使用你填写的密钥发送到你配置的 API 地址。
- **API 密钥**只保存在 `~/.config/lens-eye/config.json`（权限 `600`），应用不会记录到日志，也不在本仓库中。
- **对话历史**只存在于内存中，关闭浮层或重新框选时会清空。只有你点击**保存图片**时才会将图片写入磁盘。
- **没有遥测、统计分析、账号或后台网络活动。** 仅会向你的 Base URL 发起请求（`/chat/completions`，以及按需调用 `/models`）。
- 默认服务商是 GapGPT（`https://api.gapgpt.ir/v1`）；你可以把 `baseUrl` 指向任何兼容服务商或本地服务器。

---

## 🛠️ 故障排查

| 问题 | 解决方法 |
|---|---|
| `SUPER + SHIFT + Z` 没有反应 | 重新运行 `./install.sh`，执行 `hyprctl reload`，检查 `hyprctl configerrors` 和日志 `${XDG_RUNTIME_DIR:-/tmp}/lens-eye.log` |
| 日志显示 `overlay.py not found` | 重新运行 `./install.sh`；启动器需要 `~/.local/share/lens-eye/overlay.py` |
| 浮层中屏幕是黑的 | 确认 `grim` 和 `hyprctl` 在 Hyprland 会话中可用 |
| 设置窗口全屏或带边框 | Hyprland 规则未加载；检查带标记的配置块并重新加载 |
| 快捷键关闭了已打开的浮层 | 这是设计行为：快捷键用于切换。浮层打开时请使用**设置**按钮 |
| 部分文字显示为 `□□□` | 安装对应文字的 Noto 字体（中日韩需 CJK 字体） |
| `HTTP 401/403` | API 密钥错误或为空；在设置中重新输入 |
| `HTTP 404` 或「找不到模型」 | 检查 `baseUrl`（通常需要 `/v1`），点击**获取模型**并选择支持视觉的模型 |
| 回答为空或流中断 | 检查服务商额度/网络，点击**重试**；失败的一轮会从历史中移除 |
| 复制只在浮层打开时有效 | 安装 `wl-clipboard`，以便在 Wayland 上使用 `wl-copy` |
| `lens-eye: command not found` | 把 `~/.local/bin` 加入 `PATH`，或直接运行 `~/.local/bin/lens-eye` |
| 在非 Hyprland 合成器上不显示浮层 | 支持的目标是 Hyprland/Wayland；检测使用 `hyprctl`，截图使用 `grim` |

---

## 🧪 测试

```bash
QT_QPA_PLATFORM=offscreen python3 tests/test_offscreen.py
python3 -m py_compile overlay.py
bash -n install.sh uninstall.sh bin/lens-eye
```

离屏测试套件检查全部 19 种界面翻译表、RTL/LTR 方向逻辑、Markdown 渲染与转义、配置安全与校验、通过本地模拟 HTTP 服务器测试流式响应与模型获取、所有语言的设置窗口、面板工具（复制/保存/重试/RTL）以及空回答和空剪贴板边界情况。**它从不打开浮层、从不截屏，也从不调用真实 API。**

---

## 🧹 卸载

```bash
./uninstall.sh            # 删除应用文件和 Hyprland 配置块，保留配置/密钥
./uninstall.sh --purge    # 同时删除 ~/.config/lens-eye 和备份
```

卸载脚本只移除它自己添加的带标记配置块，必要时重新加载 Hyprland；只有当 PID 文件指向已安装的 `overlay.py` 时才会停止正在运行的浮层，不会改动你的其他配置。

---

## 📄 许可

[MIT](LICENSE) © 2026 sscodergaming-hue

Chashm 是独立项目，与 an AI screen lens 或 GapGPT 无关。「兼容 OpenAI」指使用通用的 `/chat/completions` 接口格式；服务商由你选择。
