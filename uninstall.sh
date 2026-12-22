#!/usr/bin/env bash
# چشم (Chashm) uninstaller — removes installed files and the marked Hyprland blocks.
# Your API key/config is kept unless you pass --purge.
set -euo pipefail

APP_DIR="$HOME/.local/share/lens-eye"
BIN_DIR="$HOME/.local/bin"
LAUNCHER="$BIN_DIR/lens-eye"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
APPS_DIR="$HOME/.local/share/applications"
DESKTOP="$APPS_DIR/lens-eye.desktop"
HYPR_DIR="$HOME/.config/hypr"
STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/lens-eye"
RUNTIME_DIR="${XDG_RUNTIME_DIR:-/tmp}"
PID_FILE="$RUNTIME_DIR/lens-eye-overlay.pid"
LOG="$RUNTIME_DIR/lens-eye.log"
STAMP="$(date +%Y%m%d-%H%M%S)"

PURGE=0
NO_RELOAD=0

say()  { printf '  \033[32m•\033[0m %s\n' "$*"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$*" >&2; }

usage() {
  cat <<'EOF'
چشم (Chashm) uninstaller

Usage: ./uninstall.sh [options]

Options:
  --purge      Also delete ~/.config/lens-eye (including your API key) and backups
  --no-reload  Do not run `hyprctl reload` at the end
  -h, --help   Show this help

Removes installed app files and the `>>> lens-eye:begin ... <<< lens-eye:end`
blocks from Hyprland config files. Other configuration is left untouched.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --purge)     PURGE=1 ;;
    --no-reload) NO_RELOAD=1 ;;
    -h|--help)   usage; exit 0 ;;
    *)           usage >&2; echo "Error: unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done

printf '\n\033[1mچشم (Chashm) uninstaller\033[0m\n\n'

# --------------------------------------------------------------------------
# 1. Stop a running overlay (only if the PID file points at our overlay)
# --------------------------------------------------------------------------
if [[ -r "$PID_FILE" ]]; then
  pid="$(head -n 1 "$PID_FILE" 2>/dev/null | tr -cd '0-9' || true)"
  if [[ "$pid" =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
    args=()
    is_overlay=0
    if mapfile -d '' -t args < "/proc/$pid/cmdline" 2>/dev/null \
       && [[ "${args[0]:-}" == *python3* && "${args[1]:-}" == "$APP_DIR/overlay.py" ]]; then
      is_overlay=1
      for arg in "${args[@]:2}"; do
        [[ "$arg" == "--settings" ]] && is_overlay=0
      done
    fi
    if [[ "$is_overlay" -eq 1 ]]; then
      kill -TERM "$pid" 2>/dev/null || true
      for _ in $(seq 1 12); do
        kill -0 "$pid" 2>/dev/null || break
        sleep 0.05
      done
      kill -0 "$pid" 2>/dev/null && kill -KILL "$pid" 2>/dev/null || true
      say "Stopped the running overlay (PID $pid)."
    fi
  fi
  rm -f "$PID_FILE" 2>/dev/null || true
fi
rm -f "$LOG" 2>/dev/null || true

# --------------------------------------------------------------------------
# 2. Remove marked Hyprland blocks
# --------------------------------------------------------------------------
# Prints one of: changed | unchanged
strip_block() {
  local file="$1"
  python3 - "$file" "$STATE_DIR/backups/uninstall-$STAMP" "$HOME" <<'PY'
import re
import shutil
import sys
from pathlib import Path

file = Path(sys.argv[1])
backup_root = Path(sys.argv[2])
home = Path(sys.argv[3])
if not file.exists():
    print("unchanged")
    sys.exit(0)

text = file.read_text(encoding="utf-8")
pattern = re.compile(r"(?ms)(?:\n)?^(?:#|--)[ \t]*>>> lens-eye:begin[^\n]*\n.*?^(?:#|--)[ \t]*<<< lens-eye:end[^\n]*\n?")
if not pattern.search(text):
    print("unchanged")
    sys.exit(0)

new = pattern.sub("", text, count=1)
try:
    rel = file.resolve().relative_to(home.resolve())
except ValueError:
    rel = Path(file.name)
dest = backup_root / rel
dest.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(file, dest)
file.write_text(new, encoding="utf-8")
print("changed")
PY
}

hypr_changed=0
for f in "$HYPR_DIR/bindings.lua" "$HYPR_DIR/looknfeel.lua" "$HYPR_DIR/hyprland.conf"; do
  [[ -f "$f" ]] || continue
  if [[ "$(strip_block "$f" 2>/dev/null || true)" == "changed" ]]; then
    say "Removed lens-eye block from ${f/#$HOME/~}"
    hypr_changed=1
  fi
done

if [[ "$hypr_changed" -eq 1 && "$NO_RELOAD" -eq 0 ]] && command -v hyprctl >/dev/null 2>&1; then
  if hyprctl reload >/dev/null 2>&1; then
    sleep 0.3
    errs="$(hyprctl configerrors 2>/dev/null || true)"
    if [[ -n "${errs//[[:space:]]/}" ]]; then
      warn "Hyprland reported configuration errors after reload:"
      printf '%s\n' "$errs" >&2
    else
      say "Hyprland reloaded; configerrors is empty."
    fi
  else
    warn "Could not reload Hyprland; changes apply after 'hyprctl reload' or next login."
  fi
elif [[ "$hypr_changed" -eq 1 ]]; then
  say "Skipped Hyprland reload. Run 'hyprctl reload' when convenient."
fi

# --------------------------------------------------------------------------
# 3. Remove installed files
# --------------------------------------------------------------------------
rm -f "$LAUNCHER" "$APP_DIR/overlay.py" "$ICON_DIR/lens-eye.svg" "$DESKTOP"
rmdir "$APP_DIR" 2>/dev/null || true
say "Removed installed files."

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
fi

# --------------------------------------------------------------------------
# 4. Config / backups
# --------------------------------------------------------------------------
if [[ "$PURGE" -eq 1 ]]; then
  rm -rf "$HOME/.config/lens-eye" "$STATE_DIR"
  say "Purged config, API key and backups."
else
  if [[ -d "$HOME/.config/lens-eye" ]]; then
    say "Kept your config and API key in ~/.config/lens-eye (use --purge to delete)."
  fi
  if [[ -d "$STATE_DIR/backups" ]]; then
    say "Kept config backups in ${STATE_DIR/#$HOME/~}/backups."
  fi
fi

printf '\n\033[1mUninstalled.\033[0m\n\n'
