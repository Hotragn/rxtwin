#!/usr/bin/env bash
# Usage: team/bin/kick.sh <window> <text>   Paste text into a Claude session in tmux and submit it.
set -euo pipefail
win="$1"; shift
tmux set-buffer -b kick "$*"
tmux paste-buffer -b kick -t "relate-cto:$win"
sleep 1
tmux send-keys -t "relate-cto:$win" Enter
