#!/usr/bin/env bash
# Resume any team session that stopped on an API error. Prints one line per resume.
cd /workspace/relate/product
declare -A lastkick
while true; do
  for w in $(tmux list-windows -t relate-cto -F '#W' 2>/dev/null); do
    [ "$w" = cto ] && continue
    pane=$(tmux capture-pane -t "relate-cto:$w" -p | grep -v '^\s*$' | tail -6)
    if echo "$pane" | grep -q "API Error" && ! echo "$pane" | grep -q "esc to interrupt"; then
      now=$(date +%s)
      if [ $(( now - ${lastkick[$w]:-0} )) -gt 600 ]; then
        team/bin/kick.sh "$w" "The connection dropped mid-response. Continue your brief from where you were."
        lastkick[$w]=$now
        echo "resumed $w at $(TZ=America/New_York date +%H:%M)"
      fi
    fi
  done
  sleep 60
done
