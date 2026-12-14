#!/usr/bin/env bash
# Run by ttyd for every visit. dtach attaches to the one running hx (or starts
# it). dtach only passes bytes through, so a new visit's terminal starts blank
# and does not know hx's modes (alternate screen, mouse, paste, kitty keys).
# SIGCONT makes hx claim the terminal again: it re-sends all of those and
# redraws the whole screen, the same as after coming back from Ctrl+Z.
here="$(cd "$(dirname "$0")" && pwd)"
code="${HELIDE_ROOT:-$HOME}"
sock="${HELIDE_SOCK:-${XDG_RUNTIME_DIR:-/tmp}/helide-web.sock}"
( sleep 0.5; pkill -CONT -f -- "-c $here/helix-web.toml" ) &
exec dtach -A "$sock" -E -z -r none \
  hx -c "$here/helix-web.toml" -w "$code"
