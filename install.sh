#!/usr/bin/env bash
# چشم (Chashm) installer — user-level, no root required.
# Copies the app, launcher, icon and desktop entry, then adds marked Hyprland
# blocks (idempotent) without touching the rest of your configuration.
set -euo pipefail

REPO_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$HOME/.local/share/lens-eye"
BIN_DIR="$HOME/.local/bin"
LAUNCHER="$BIN_DIR/lens-eye"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
APPS_DIR="$HOME/.local/share/applications"
DESKTOP="$APPS_DIR/lens-eye.desktop"
HYPR_DIR="$HOME/.config/hypr"
STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/lens-eye"
STAMP="$(date +%Y%m%d-%H%M%S)"

SKIP_DEPS=0
NO_HYPR=0
NO_RELOAD=0

say()  { printf '  \033[32m•\033[0m %s\n' "$*"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$*" >&2; }
fail() { printf '\033[31mError:\033[0m %s\n' "$*" >&2; exit 1; }

usage() {
  cat <<'EOF'
چشم (Chashm) installer

Usage: ./install.sh [options]

Options:
  --skip-deps     Install files even if some dependencies are missing
  --no-hypr       Do not edit Hyprland configuration files
  --no-reload     Do not run `hyprctl reload` at the end
  -h, --help      Show this help

Installs (user-level only):
  ~/.local/share/lens-eye/overlay.py
  ~/.local/bin/lens-eye
  ~/.local/share/icons/hicolor/scalable/apps/lens-eye.svg
  ~/.local/share/applications/lens-eye.desktop
  marked blocks in ~/.config/hypr/{bindings,looknfeel,hyprland}.*
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --skip-deps) SKIP_DEPS=1 ;;
    --no-hypr)   NO_HYPR=1 ;;
    --no-reload) NO_RELOAD=1 ;;
    -h|--help)   usage; exit 0 ;;
    *)           usage >&2; fail "Unknown option: $1" ;;
  esac
  shift
done

[[ -f "$REPO_DIR/overlay.py" ]] || fail "overlay.py not found next to install.sh"
[[ -f "$REPO_DIR/bin/lens-eye" ]] || fail "bin/lens-eye not found next to install.sh"

printf '\n\033[1mچشم (Chashm) installer\033[0m\n\n'

# --------------------------------------------------------------------------
# 1. Dependency check
# --------------------------------------------------------------------------
if [[ "$SKIP_DEPS" -eq 0 ]]; then
  missing=()
  if ! command -v python3 >/dev/null 2>&1; then
    missing+=("python3 (>= 3.9)")
  elif ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>/dev/null; then
    missing+=("python3 (>= 3.9)")
  elif ! python3 -c 'import PySide6' 2>/dev/null; then
    missing+=("PySide6 (Qt 6 Python bindings)")
  fi
  command -v grim >/dev/null 2>&1 || missing+=("grim (screen capture)")
  command -v wl-copy >/dev/null 2>&1 || missing+=("wl-clipboard / wl-copy (persistent clipboard)")

  if (( ${#missing[@]} > 0 )); then
    printf '\033[31mMissing dependencies:\033[0m\n' >&2
    for m in "${missing[@]}"; do printf '  - %s\n' "$m" >&2; done
    cat >&2 <<'EOF'

Install them first, then run ./install.sh again:

  Arch / Omarchy:
    sudo pacman -S --needed python pyside6 grim wl-clipboard noto-fonts ttf-jetbrains-mono-nerd
    # For Chinese / Japanese / Korean glyphs also install noto-fonts-cjk
    # (on Omarchy: noto-fonts-cjk-vf).

  Debian / Ubuntu:
    sudo apt install python3 python3-pyside6.qtwidgets python3-pyside6.qtgui grim wl-clipboard fonts-noto-core fonts-noto-cjk fonts-jetbrains-mono

  Fedora:
    sudo dnf install python3 python3-pyside6 grim wl-clipboard google-noto-sans-fonts google-noto-cjk-fonts jetbrains-mono-fonts

Or force installation with: ./install.sh --skip-deps
EOF
    exit 1
  fi
  say "Dependencies look good (Python $(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))'), PySide6, grim, wl-copy)."
else
  say "Skipping dependency check (--skip-deps)."
fi

# --------------------------------------------------------------------------
# 2. Install app files
# --------------------------------------------------------------------------
mkdir -p "$APP_DIR" "$BIN_DIR" "$ICON_DIR" "$APPS_DIR"
install -m 0644 "$REPO_DIR/overlay.py" "$APP_DIR/overlay.py"
install -m 0755 "$REPO_DIR/bin/lens-eye" "$LAUNCHER"
install -m 0644 "$REPO_DIR/assets/lens-eye.svg" "$ICON_DIR/lens-eye.svg"

python3 - "$REPO_DIR/assets/lens-eye.desktop" "$DESKTOP" "$LAUNCHER" <<'PY'
import sys
from pathlib import Path

src, dst, launcher = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
exec_path = f'"{launcher}"' if any(ch.isspace() for ch in launcher) else launcher
out = []
for line in src.read_text(encoding="utf-8").splitlines():
    if line.startswith("Exec=lens-eye"):
        line = "Exec=" + exec_path + line[len("Exec=lens-eye"):]
    out.append(line)
dst.write_text("\n".join(out) + "\n", encoding="utf-8")
PY
chmod 0644 "$DESKTOP"
if command -v desktop-file-validate >/dev/null 2>&1; then
  desktop-file-validate "$DESKTOP" >/dev/null 2>&1 || warn "desktop-file-validate reported a warning for $DESKTOP"
fi
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
fi
say "Installed overlay, launcher, icon and desktop entry."

if [[ ":$PATH:" != *":$BIN_DIR:"* ]]; then
  warn "$BIN_DIR is not in your PATH; the app menu and shortcut still work, but add it to use 'lens-eye' in a terminal."
fi

# --------------------------------------------------------------------------
# 3. Hyprland integration (marked, idempotent blocks)
# --------------------------------------------------------------------------
# Prints one of: added | updated | unchanged | error
inject_block() {
  local file="$1" snippet="$2" is_lua="$3"
  python3 - "$file" "$snippet" "$LAUNCHER" "$is_lua" "$STATE_DIR/backups/$STAMP" "$HOME" <<'PY'
import re
import shutil
import sys
from pathlib import Path

file = Path(sys.argv[1])
snippet = Path(sys.argv[2])
launcher = sys.argv[3]
is_lua = sys.argv[4] == "1"
backup_root = Path(sys.argv[5])
home = Path(sys.argv[6])

block = snippet.read_text(encoding="utf-8")
if is_lua:
    lua_launcher = launcher.replace("\\", "\\\\").replace('"', '\\"')
    block = block.replace("@LAUNCHER@", lua_launcher)
else:
    block = block.replace("@LAUNCHER@", launcher)
if not block.endswith("\n"):
    block += "\n"

existing = file.read_text(encoding="utf-8") if file.exists() else ""
pattern = re.compile(r"(?ms)^(?:#|--)[ \t]*>>> lens-eye:begin[^\n]*\n.*?^(?:#|--)[ \t]*<<< lens-eye:end[^\n]*\n?")
had_block = bool(pattern.search(existing))
if had_block:
    new = pattern.sub(lambda _m: block, existing, count=1)
else:
    prefix = existing
    if prefix and not prefix.endswith("\n"):
        prefix += "\n"
    if prefix and not prefix.endswith("\n\n"):
        prefix += "\n"
    new = prefix + block

if new == existing:
    print("unchanged")
    sys.exit(0)

if file.exists():
    try:
        rel = file.resolve().relative_to(home.resolve())
    except ValueError:
        rel = Path(file.name)
    dest = backup_root / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(file, dest)

file.parent.mkdir(parents=True, exist_ok=True)
file.write_text(new, encoding="utf-8")
print("updated" if had_block else "added")
PY
}

configure_hypr_file() {
  local file="$1" snippet="$2" is_lua="$3"
  local result
  result="$(inject_block "$file" "$snippet" "$is_lua" 2>/dev/null)" || {
    warn "Could not update $file"
    return 0
  }
  case "$result" in
    added|updated) say "Hyprland config ${result}: ${file/#$HOME/~}" ;;
    unchanged)     say "Hyprland config already up to date: ${file/#$HOME/~}" ;;
    *)             warn "Unexpected result while updating $file" ;;
  esac
}

hypr_changed=0
hypr_found=0
if [[ "$NO_HYPR" -eq 0 ]]; then
  if [[ -f "$HYPR_DIR/bindings.lua" || -f "$HYPR_DIR/hyprland.lua" ]]; then
    hypr_found=1
    if [[ -f "$HYPR_DIR/bindings.lua" ]]; then
      before="$(md5sum "$HYPR_DIR/bindings.lua" 2>/dev/null | cut -d' ' -f1 || true)"
      configure_hypr_file "$HYPR_DIR/bindings.lua" "$REPO_DIR/hypr/bindings.lua.snippet" 1
      after="$(md5sum "$HYPR_DIR/bindings.lua" 2>/dev/null | cut -d' ' -f1 || true)"
      [[ "$before" != "$after" ]] && hypr_changed=1
    else
      warn "$HYPR_DIR/bindings.lua not found; add $REPO_DIR/hypr/bindings.lua.snippet manually."
    fi
    if [[ -f "$HYPR_DIR/looknfeel.lua" ]]; then
      before="$(md5sum "$HYPR_DIR/looknfeel.lua" 2>/dev/null | cut -d' ' -f1 || true)"
      configure_hypr_file "$HYPR_DIR/looknfeel.lua" "$REPO_DIR/hypr/looknfeel.lua.snippet" 1
      after="$(md5sum "$HYPR_DIR/looknfeel.lua" 2>/dev/null | cut -d' ' -f1 || true)"
      [[ "$before" != "$after" ]] && hypr_changed=1
    else
      warn "$HYPR_DIR/looknfeel.lua not found; add $REPO_DIR/hypr/looknfeel.lua.snippet manually."
    fi
  elif [[ -f "$HYPR_DIR/hyprland.conf" ]]; then
    hypr_found=1
    before="$(md5sum "$HYPR_DIR/hyprland.conf" 2>/dev/null | cut -d' ' -f1 || true)"
    configure_hypr_file "$HYPR_DIR/hyprland.conf" "$REPO_DIR/hypr/hyprland.conf.snippet" 0
    after="$(md5sum "$HYPR_DIR/hyprland.conf" 2>/dev/null | cut -d' ' -f1 || true)"
    [[ "$before" != "$after" ]] && hypr_changed=1
  else
    warn "No Hyprland config found in ${HYPR_DIR/#$HOME/~}. Copy a snippet from hypr/ into your config manually."
  fi
elif [[ "$NO_HYPR" -eq 1 ]]; then
  say "Skipped Hyprland configuration (--no-hypr). Press SUPER+SHIFT+Z after adding a snippet from hypr/."
fi

reload_hypr() {
  if [[ "$NO_RELOAD" -eq 1 ]]; then
    say "Skipped Hyprland reload (--no-reload). Run 'hyprctl reload' when convenient."
    return 0
  fi
  if ! command -v hyprctl >/dev/null 2>&1; then
    warn "hyprctl not found; reload Hyprland manually if needed."
    return 0
  fi
  if hyprctl reload >/dev/null 2>&1; then
    sleep 0.3
    local errs=""
    errs="$(hyprctl configerrors 2>/dev/null || true)"
    if [[ -n "${errs//[[:space:]]/}" ]]; then
      warn "Hyprland reported configuration errors:"
      printf '%s\n' "$errs" >&2
    else
      say "Hyprland reloaded; configerrors is empty."
    fi
  else
    warn "Could not reload Hyprland (is it running?). Changes apply after 'hyprctl reload' or next login."
  fi
}

if [[ "$hypr_found" -eq 1 && "$hypr_changed" -eq 1 ]]; then
  reload_hypr
elif [[ "$hypr_found" -eq 1 ]]; then
  say "No Hyprland reload needed (configuration unchanged)."
fi

# --------------------------------------------------------------------------
# 4. Next steps
# --------------------------------------------------------------------------
BOLD=$'\033[1m'
RESET=$'\033[0m'
cat <<EOF

${BOLD}Installed.${RESET} Next steps:
  1. Press  SUPER + SHIFT + Z  (or open «چشم» from the app menu).
  2. On first launch the Settings dialog opens. Enter your API key and model.
     Default provider: https://api.gapgpt.ir/v1 — any OpenAI-compatible vision API works.
  3. Drag a region, press Ctrl+A for the whole screen, or Ctrl+V to paste an image.
  4. Settings also live in the app menu action "Chashm Settings" or: lens-eye --settings

Config (created with mode 600 on first save): ~/.config/lens-eye/config.json
Log: ${XDG_RUNTIME_DIR:-/tmp}/lens-eye.log
Uninstall: ./uninstall.sh   (add --purge to also delete your API key/config)

EOF
