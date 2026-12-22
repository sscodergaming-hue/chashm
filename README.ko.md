<p align="center">
  <img src="docs/banner.png" alt="چشم — Chashm: Hyprland용 로컬 AI 렌즈" width="100%">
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
  <a href="README.ja.md">日本語</a> ·
  <a href="README.tr.md">Türkçe</a> ·
  <b>한국어</b>
</p>

# چشم (Chashm) — 화면을 위한 AI 렌즈

**화면의 무엇이든 가리키고, 무엇이든 물어보세요.**

Chashm은 **Wayland의 Hyprland / Omarchy**를 위한 an AI screen lens 스타일의 로컬 우선 오버레이입니다. `SUPER + SHIFT + Z`를 누르고 영역을 드래그하거나(또는 전체 화면 캡처 / 클립보드 이미지 붙여넣기) 하면, 반투명 유리 패널에 스트리밍 답변이 나타납니다. **OpenAI 호환 비전 API라면 무엇이든** 사용할 수 있습니다(기본값 GapGPT). API 키는 사용자의 컴퓨터에만 저장됩니다.

> 상태: **v2.0** — 계정, 구독, 관리자 승인 결제, 웹 패널/PWA, 데스크톱 계정 모드, Windows/Android 릴리스를 추가했습니다. 백엔드/프런트엔드/패키징 테스트, 오프스크린 Qt 테스트, 로컬 모의 서버로 검증했으며, 릴리스 준비 중에는 오버레이 실실행, 실제 API, 운영 서버를 사용하지 않았습니다.

![영역 선택 오버레이](docs/preview-select.png)

![페르시아어(RTL) 답변 패널](docs/preview-result.png)

*첫 번째: 돋보기로 차트 선택(영어 UI). 두 번째: 도구와 빠른 버튼이 있는 스트리밍 답변(페르시아어 RTL UI). 미리보기는 실제 위젯에서 오프스크린으로 렌더링했으며 데스크톱은 건드리지 않습니다.*

---

## 🆕 v2.0의 새로운 기능

v2.0은 자체 호스팅 서버 기반 **Chashm 계정**을 추가합니다. 무료 / Plus / Pro 요금제(주간·월간 할당량), 관리자 승인을 거치는 카드 간 계좌이체와 영수증 업로드, 이중 언어 웹 패널(`(desktop account panel)`), 관리자 패널(`(desktop admin panel)`), PWA, 그리고 기존 **내 API 키(BYOK)**와 함께 쓰는 **Chashm 계정(구독)** 모드를 갖춘 데스크톱 앱을 제공합니다. **Windows**(`Chashm.exe`)와 **Android**(`Chashm-Android.apk`) 빌드도 있습니다.

> **구독을 사용하려면 서버를 배포해야 합니다.** 안내: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) · [`docs/DEPLOYMENT.fa.md`](docs/DEPLOYMENT.fa.md). 앱에는 AI 키나 결제 정보가 포함되지 않으며, BYOK는 서버 없이도 계속 동작합니다.

---

## ✨ 기능

- **원키 오버레이** — `SUPER + SHIFT + Z`로 테두리 없는 반투명 어두운 오버레이를 열고 닫습니다. «چشم»은 앱 메뉴에도 있으며 별도의 **Chashm Settings** 동작이 있습니다.
- **영역 선택, 전체 화면 또는 클립보드** — 드래그 후 놓으면 자동 분석, `Ctrl+A`는 전체 화면, `Ctrl+V`는 클립보드 이미지.
- **돋보기** — 마우스 휠 또는 `+` / `-`로 **1.5×–5.0×** 확대, 현재 배율이 커서 옆에 표시됩니다.
- **스트리밍 답변** — 단어 단위로 표시되며 Markdown 제목, 목록, 번호 목록, 인용, 링크, 코드 블록을 지원합니다. 모델이 생각하는 동안 애니메이션 눈과 이미지 카드가 스캔됩니다.
- **후속 질문** — 대화가 문맥을 유지하며 선택한 이미지는 첫 턴에 계속 연결됩니다.
- **빠른 버튼** — *이게 뭐야?*, *텍스트 읽기*(OCR), *번역*(선택한 답변 언어로), *자세히*, *요약*.
- **도구** — 답변 복사, 이미지 복사, 이미지 저장(PNG/JPEG), 오류 후 재시도, 새 영역 선택, 설정 열기.
- **Wayland 영구 클립보드** — Wayland에서는 `wl-copy`를 사용해 오버레이를 닫은 뒤에도 텍스트/이미지가 클립보드에 남습니다(Qt 클립보드는 대체).
- **답변 언어 42개, UI 언어 19개** — UI 언어와 답변 언어 분리, RTL/LTR 지원, 답변별 자동 방향, 문자 체계에 맞는 글꼴.
- **내 프로바이더** — 기본 Base URL은 `https://api.gapgpt.ir/v1`; OpenAI 호환 비전 엔드포인트라면 무엇이든 됩니다. 모델 목록을 한 번에 가져오거나 직접 입력하세요.
- **로컬 및 비공개** — API 키는 `~/.config/lens-eye/config.json`(권한 `600`, 원자적 쓰기)에만 저장됩니다. 텔레메트리 없음, 디스크 기록 없음, 스크린샷은 설정한 프로바이더로만 전송됩니다.
- **견고한 네트워크** — SSE 및 일반 응답, 잘못된 `Content-Type`, 목록형 콘텐츠, 명확한 오류 메시지, 오래된 요청 취소, 실패 시 대화 기록 롤백.

---

## 🧠 언어

**답변 언어(42개):** 페르시아어, 영어, 아랍어, 튀르키예어, 러시아어, 중국어(간체), 일본어, 한국어, 스페인어, 프랑스어, 독일어, 이탈리아어, 포르투갈어, 힌디어, 인도네시아어, 네덜란드어, 우크라이나어, 히브리어, 우르두어, 베트남어, 폴란드어, 스웨덴어, 덴마크어, 노르웨이어, 핀란드어, 체코어, 슬로바키아어, 루마니아어, 헝가리어, 그리스어, 불가리아어, 크로아티아어, 세르비아어, 카탈루냐어, 벵골어, 태국어, 말레이어, 필리핀어, 스와힐리어, 아제르바이잔어, 쿠르드어(소라니), 파슈토어.

**UI 언어(19개, 완역):** فارسی, English, العربية, Türkçe, Русский, 简体中文, 日本語, 한국어, Español, Français, Deutsch, Italiano, Português, हिन्दी, Bahasa Indonesia, Nederlands, Українська, עברית, اردو.

- **답변 언어 = 자동**(기본): 마지막 메시지의 언어로 답하며, 앱이 생성한 프롬프트에는 UI 언어를 사용합니다.
- **답변 언어 = 고정**: 항상 선택한 언어로 답하고 이미지 속 텍스트는 원문 그대로 인용합니다.
- UI 방향(RTL/LTR)은 **UI 언어**만 따릅니다. 각 답변은 자체 방향을 가지며 코드 블록은 항상 LTR입니다.
- `□□□`가 보인다면 해당 문자 체계의 Noto 글꼴을 설치하세요([요구 사항](#-요구-사항)).

---

## 📦 요구 사항

| 구성 요소 | 용도 | 참고 |
|---|---|---|
| **Wayland의 Hyprland** | 전체 화면 오버레이, 창 규칙, 모니터 감지 | Omarchy에서 개발; 설치 스크립트는 Lua 설정과 클래식 `hyprland.conf` 모두 지원 |
| **Python ≥ 3.9** | 앱 실행 | `overlay.py`는 단일 파일 PySide6 앱 |
| **PySide6 (Qt 6)** | UI | Arch 패키지 `pyside6` 또는 pip `PySide6` |
| **grim** | 화면 캡처 | `grim -o <monitor> -`로 활성 모니터 캡처 |
| **wl-clipboard** (`wl-copy`) | 영구 클립보드 | 강력 권장; 없으면 Qt 클립보드는 오버레이가 열려 있는 동안만 유효 |
| **Noto 글꼴 + JetBrains Mono Nerd** | 선명한 다국어 텍스트 | 권장: `noto-fonts`, `ttf-jetbrains-mono-nerd`; 중국어/일본어/한국어는 CJK 글꼴 추가 |

### Arch Linux / Omarchy

```bash
sudo pacman -S --needed python pyside6 grim wl-clipboard noto-fonts ttf-jetbrains-mono-nerd
# CJK 글리프 선택 사항 (Omarchy: noto-fonts-cjk-vf)
sudo pacman -S --needed noto-fonts-cjk
```

### Debian / Ubuntu (패키지 이름은 버전에 따라 다를 수 있음)

```bash
sudo apt install python3 python3-pyside6.qtwidgets python3-pyside6.qtgui \
  grim wl-clipboard fonts-noto-core fonts-noto-cjk fonts-jetbrains-mono
```

### Fedora

```bash
sudo dnf install python3 python3-pyside6 grim wl-clipboard \
  google-noto-sans-fonts google-noto-cjk-fonts jetbrains-mono-fonts
```

> 설치 스크립트는 `python3`, `PySide6`, `grim`, `wl-copy`를 확인하고 부족하면 위 명령을 보여 줍니다. 확인을 건너뛰려면: `./install.sh --skip-deps`.

---

## 🚀 설치

```bash
git clone https://github.com/sscodergaming-hue/chashm.git
cd chashm
./install.sh
```

끝입니다. 설치 스크립트는 일반 사용자로 실행되며(root 불필요) 다음을 수행합니다.

1. `overlay.py`를 `~/.local/share/lens-eye/overlay.py`에 복사.
2. 런처를 `~/.local/bin/lens-eye`에 설치.
3. 아이콘을 `~/.local/share/icons/hicolor/scalable(desktop account panel)s/lens-eye.svg`에 설치.
4. 데스크톱 항목(**Settings** 동작 포함)을 `~/.local/share(desktop account panel)lications/lens-eye.desktop`에 설치.
5. Hyprland 설정에 표시가 있는 멱등 블록 추가:
   - Lua/Omarchy: `~/.config/hypr/bindings.lua`, `~/.config/hypr/looknfeel.lua`
   - 클래식: `~/.config/hypr/hyprland.conf`
   - 수정한 각 파일의 타임스탬프 백업이 `~/.local/state/lens-eye/backups/`에 저장됩니다.
6. Hyprland가 실행 중이면 `hyprctl reload` 후 `hyprctl configerrors` 확인.

옵션:

| 옵션 | 효과 |
|---|---|
| `--skip-deps` | 의존성 확인이 실패해도 파일 설치 |
| `--no-hypr` | Hyprland 설정을 수정하지 않음 (`hypr/` 스니펫을 직접 추가) |
| `--no-reload` | `hyprctl reload` 실행 안 함 |
| `--help` | 도움말 표시 |

**수동 설정:** [`hypr/`](hypr/)에서 적절한 파일을 복사하세요. Lua/Omarchy는 `bindings.lua.snippet` + `looknfeel.lua.snippet`, 클래식은 `hyprland.conf.snippet`입니다. `@LAUNCHER@`를 `~/.local/bin/lens-eye`의 절대 경로로 바꾸고 Hyprland를 다시 불러오세요.

### 첫 실행

1. **`SUPER + SHIFT + Z`**를 누르거나 앱 메뉴에서 **چشم / Chashm (AI Lens)**를 엽니다.
2. 첫 실행 시 **설정** 창이 자동으로 열립니다:
   - **API Base URL** — 기본 `https://api.gapgpt.ir/v1` (OpenAI, OpenRouter, 로컬 서버 등으로 변경 가능).
   - **API 키** — 자신의 키를 붙여넣기(로컬에만 저장).
   - **모델** — **모델 가져오기**를 누르거나 비전 지원 모델 이름 입력(예: `gpt-4o-mini`).
   - **UI 언어**와 **답변 언어** — 미리보기가 즉시 갱신됩니다.
3. **저장**을 누르면 오버레이가 열립니다.

설정은 패널의 **설정** 버튼, 앱 메뉴의 **Chashm Settings**, 또는 다음 명령으로 언제든 다시 열 수 있습니다:

```bash
lens-eye --settings
```

> 설정을 열어도 이미 열린 오버레이는 닫히지 않습니다.

---

## 🕹️ 사용법

### 선택 화면

| 동작 | 효과 |
|---|---|
| **마우스 왼쪽 버튼 드래그** | 영역 선택; 놓으면 자동 분석 |
| **Enter** | 현재 선택 확정 |
| **`Ctrl + A`** | 전체 화면 분석 |
| **`Ctrl + V`** | 클립보드의 이미지 분석 |
| **`R`** 또는 **오른쪽 클릭** | 선택 초기화 |
| **마우스 휠** 또는 **`+` / `-`** | 돋보기 확대(1.5×–5.0×) |
| **`Esc`** | 오버레이 닫기 |

24×24 px보다 작은 선택은 무시됩니다.

### 결과 패널

- **빠른 버튼:** 이게 뭐야? / 텍스트 읽기 / 번역 / 자세히 / 요약 — 클릭하면 바로 전송됩니다.
- **후속 질문 입력:** 질문을 입력하고 `Enter` 또는 **보내기**; 이미지는 대화 내내 문맥에 유지됩니다.
- **답변 복사 / 이미지 복사:** Wayland에서는 `wl-copy`를 사용해 오버레이를 닫은 뒤에도 클립보드에 남습니다.
- **이미지 저장:** 선택 영역을 PNG 또는 JPEG로 저장; 기본 폴더는 `~/Pictures`(없으면 홈), 파일 이름은 `chashm-YYYYMMDD-HHMMSS.png` 형식.
- **재시도:** 오류 후 나타나며 마지막 질문을 다시 보냅니다.
- **다시 선택 / 설정 / ×:** 새 영역 선택, 설정 편집 또는 오버레이 닫기.
- **`Esc`**로 오버레이를 닫습니다.

---

## 🔑 설정

설정은 `~/.config/lens-eye/config.json`에 저장됩니다(첫 저장 시 생성, 항상 권한 `600`):

```json
{
  "baseUrl": "https://api.gapgpt.ir/v1",
  "apiKey": "sk-your-api-key-here",
  "model": "gpt-4o-mini",
  "uiLang": "ko",
  "answerLang": "auto"
}
```

| 키 | 의미 | 값 |
|---|---|---|
| `baseUrl` | OpenAI 호환 API 기본 주소(프로바이더가 요구하는 버전 경로 포함) | `http://` 또는 `https://` URL |
| `apiKey` | 프로바이더 키 | 문자열; 이 로컬 파일에만 저장 |
| `model` | 비전 지원 모델 이름 | 문자열, 예: `gpt-4o-mini` |
| `uiLang` | UI 언어 | 19개 코드 중 하나 (`fa`, `en`, `ar`, `tr`, `ru`, `zh`, `ja`, `ko`, `es`, `fr`, `de`, `it`, `pt`, `hi`, `id`, `nl`, `uk`, `he`, `ur`) |
| `answerLang` | 답변 언어 | `"auto"` 또는 42개 언어 코드 중 하나 |

- **모델 가져오기**는 키와 함께 `GET <baseUrl>/models`를 호출합니다.
- 직접 편집한 파일의 잘못된 값은 안전한 기본값으로 되돌아가며, 권한이 느슨한 이전 파일은 로드 시 `600`으로 조정됩니다.
- 템플릿은 [`config/config.example.json`](config/config.example.json)에 있습니다. 실제 키는 절대 커밋하지 마세요.
- 설치 시 설정 파일이 생성되지 않으며, 설정에서 **저장**을 누르기 전에는 아무것도 기록되지 않습니다.

---

## 🔒 개인정보

- **스크린샷**은 사용자가 설정한 API 엔드포인트로만, 사용자의 키로 전송됩니다.
- **API 키**는 `~/.config/lens-eye/config.json`(권한 `600`)에만 저장되며 앱 로그나 이 저장소에 포함되지 않습니다.
- **대화 기록**은 메모리에만 존재하며 오버레이를 닫거나 새 영역을 선택하면 지워집니다. 이미지는 **이미지 저장**을 누를 때만 디스크에 기록됩니다.
- **텔레메트리, 분석, 계정, 백그라운드 네트워크 활동이 없습니다.** 네트워크 호출은 설정한 Base URL의 `/chat/completions`와 요청 시 `/models`뿐입니다.
- 기본 프로바이더는 GapGPT(`https://api.gapgpt.ir/v1`)이며, `baseUrl`을 호환 프로바이더나 로컬 서버로 바꿀 수 있습니다.

---

## 🛠️ 문제 해결

| 문제 | 해결 |
|---|---|
| `SUPER + SHIFT + Z`가 반응 없음 | `./install.sh` 다시 실행, `hyprctl reload`, `hyprctl configerrors`, 로그 `${XDG_RUNTIME_DIR:-/tmp}/lens-eye.log` 확인 |
| 로그에 `overlay.py not found` | `./install.sh` 다시 실행; 런처는 `~/.local/share/lens-eye/overlay.py`를 기대 |
| 오버레이 화면이 검게 나옴 | Hyprland 세션에서 `grim`과 `hyprctl`이 동작하는지 확인 |
| 설정 창이 전체 화면 또는 테두리로 열림 | Hyprland 규칙이 로드되지 않음; 표시된 블록을 확인하고 다시 불러오기 |
| 단축키가 열린 오버레이를 닫음 | 의도된 동작(토글). 열려 있을 때는 **설정** 버튼 사용 |
| 글자가 `□□□`로 보임 | 해당 문자 체계의 Noto 글꼴 설치(중국어/일본어/한국어는 CJK 포함) |
| `HTTP 401/403` | API 키 오류 또는 누락; 설정에서 다시 입력 |
| `HTTP 404` 또는 «모델을 찾을 수 없음» | `baseUrl` 확인(보통 `/v1` 필요), **모델 가져오기** 후 비전 지원 모델 선택 |
| 빈 답변 또는 스트림 끊김 | 프로바이더 할당량/네트워크 확인 후 **재시도**; 실패한 턴은 기록에서 제거 |
| 복사가 오버레이가 열려 있을 때만 동작 | `wl-clipboard`를 설치해 Wayland에서 `wl-copy` 사용 |
| `lens-eye: command not found` | `~/.local/bin`을 `PATH`에 추가하거나 `~/.local/bin/lens-eye` 직접 실행 |
| Hyprland 외 환경에서 오버레이가 안 보임 | 지원 대상은 Hyprland/Wayland; 감지는 `hyprctl`, 캡처는 `grim` 사용 |

---

## 🧪 테스트

```bash
QT_QPA_PLATFORM=offscreen python3 tests/test_offscreen.py
python3 -m py_compile overlay.py
bash -n install.sh uninstall.sh bin/lens-eye
```

오프스크린 테스트는 19개 UI 번역 표, RTL/LTR 로직, Markdown 렌더링과 이스케이프, 설정 보안과 검증, 로컬 모의 HTTP 서버를 통한 스트리밍·모델 가져오기, 모든 언어의 설정 창, 패널 도구(복사/저장/재시도/RTL), 빈 답변·빈 클립보드 예외 상황을 확인합니다. **오버레이를 열지 않고, 화면을 캡처하지 않으며, 실제 API를 호출하지 않습니다.**

---

## 🧹 제거

```bash
./uninstall.sh            # 앱 파일과 Hyprland 블록 제거, 설정/키 유지
./uninstall.sh --purge    # ~/.config/lens-eye와 백업도 삭제
```

제거 스크립트는 자신이 추가한 표시 블록만 삭제하고 필요 시 Hyprland를 다시 불러오며, PID 파일이 설치된 `overlay.py`를 가리킬 때만 실행 중인 오버레이를 멈추고 나머지 설정은 건드리지 않습니다.

---

## 📄 라이선스

[MIT](LICENSE) © 2026 sscodergaming-hue

Chashm은 독립 프로젝트이며 an AI screen lens 또는 GapGPT와 관련이 없습니다. «OpenAI 호환»은 일반적인 `/chat/completions` 형식을 사용한다는 뜻이며, 프로바이더는 사용자가 선택합니다.
