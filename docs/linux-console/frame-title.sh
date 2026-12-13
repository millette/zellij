#!/usr/bin/env bash
# Does a pane frame style hide a one-row borderless pane at the top?
# Runs a throwaway zellij inside a throwaway tmux, which serves as the screen.
# Usage: frame-title.sh [ZELLIJ_BINARY]     (default: the zellij in PATH)
set -euo pipefail

zellij=$(command -v "${1:-zellij}")
tmp=$(mktemp -d)
screen=(tmux -L "zframe-$$" -f /dev/null)
isolated=(env -u ZELLIJ -u ZELLIJ_SESSION_NAME "ZELLIJ_SOCKET_DIR=$tmp/s" "ZELLIJ_CONFIG_DIR=$tmp"
  "XDG_CACHE_HOME=$tmp/cache" "XDG_DATA_HOME=$tmp/data")
cleanup() {
  for style in titles full none; do
    "${isolated[@]}" "$zellij" kill-session "frame-$style" >/dev/null 2>&1 || true
  done
  "${screen[@]}" kill-server 2>/dev/null || true
  rm -rf "$tmp"
}
trap cleanup EXIT

printf 'show_startup_tips false\nshow_release_notes false\nsession_serialization false\n' > "$tmp/config.kdl"
cat > "$tmp/layout.kdl" <<'KDL'
layout {
    pane size=1 borderless=true {
        command "sh"
        args "-c" "while printf '\\r\\033[KCLOCK-LINE'; do sleep 1; done"
    }
    pane split_direction="vertical" {
        pane command="cat" focus=true
        pane command="cat"
    }
}
KDL

"$zellij" --version
for style in titles full none; do
  "${screen[@]}" new-session -d -s "$style" -x 100 -y 30 \
    "${isolated[@]}" "$zellij" --config "$tmp/config.kdl" --session "frame-$style" \
    --new-session-with-layout "$tmp/layout.kdl" options --pane-frame-style "$style"
  sleep 6
  shown=$("${screen[@]}" capture-pane -p -t "$style" | head -3)
  if [[ $shown == *CLOCK-LINE* ]]; then verdict=visible; else verdict=HIDDEN; fi
  printf '\n%s: clock line %s\n%s\n' "$style" "$verdict" "$shown"
done
