#!/usr/bin/env bash
# Started by helide-web.service. ttyd serves its own page (with helide-web's
# additions, dist/index.html) and runs attach.sh for every visit.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
# Settings (HELIDE_ROOT, HELIDE_PORT, HELIDE_ASSETS_PORT, HELIDE_SOCK) can sit in this file, one
# NAME=value a line. One already set in the environment wins, so a test copy can run beside it.
env_file="${XDG_CONFIG_HOME:-$HOME/.config}/helide-web/env"
if [ -f "$env_file" ]; then
  while IFS='=' read -r name value; do
    case "$name" in
      HELIDE_ROOT|HELIDE_PORT|HELIDE_ASSETS_PORT|HELIDE_SOCK)
        [ -n "${!name:-}" ] || export "$name=${value/#\~/$HOME}" ;;
    esac
  done < "$env_file"
fi
code="${HELIDE_ROOT:-$HOME}"
export HELIDE_ROOT="$code"
export COLORTERM=truecolor
# At boot this service starts before the desktop login gives the user manager its PATH, so hx
# and the agents it starts (claude, opencode) would see only /usr/bin. Use the login shell's.
login_path="$(bash -lc 'printf %s "$PATH"' 2>/dev/null)" && [ -n "$login_path" ] && export PATH="$login_path"
export PATH="$HOME/.local/bin:$PATH"
# When the machine also runs a desktop, the user manager carries its session; without this hx
# would copy to that desktop's clipboard instead of the browser's.
unset DISPLAY WAYLAND_DISPLAY
# Fonts, icon and manifest for the page, and uploads of pasted images: tailscale serve sends /assets here.
python3 "$here/assets-server.py" --port "${HELIDE_ASSETS_PORT:-7689}" --dir "$here/dist/assets" >/dev/null 2>"${XDG_RUNTIME_DIR:-/tmp}/helide-web-assets.log" &
exec ttyd \
  --interface lo --port "${HELIDE_PORT:-7682}" \
  --writable \
  --max-clients 1 \
  --index "$here/dist/index.html" \
  --cwd "$code" \
  --terminal-type xterm-256color \
  -t "theme=$(cat "$here/dist/theme.json")" \
  -t fontSize=15 \
  -t 'fontFamily=Monaspice, Menlo, monospace' \
  -t lineHeight=1.1 \
  -t macOptionIsMeta=true \
  -t titleFixed=helide \
  -t disableLeaveAlert=true \
  -t disableResizeOverlay=true \
  "$here/attach.sh"
