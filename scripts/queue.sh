#!/usr/bin/env bash
# One active session per GPU. When the active tab goes idle, the next one in the list is told to go on.
#   queue/<gpu>        one tab name per line; the first line is the active one
#   queue-msg/<tab>    optional first message for that tab (removed after sending)
# Uses SWARM_SESSION, SWARM_DIR, SWARM_BUSY and SWARM_EVERY as in watch.sh.
set -uo pipefail
S=${SWARM_SESSION:?set SWARM_SESSION}
cd "${SWARM_DIR:-.}" || exit 1
BUSY=${SWARM_BUSY:-Working|esc to (cancel|interrupt)}
EVERY=${SWARM_EVERY:-20}
mkdir -p queue queue-msg
declare -A idle=()
shopt -s nullglob

while tmux has-session -t "=$S" 2>/dev/null; do
  for list in queue/*; do
    gpu=${list##*/}
    active=$(head -n 1 "$list")
    [[ -n "$active" ]] || continue
    if tmux capture-pane -p -t "=$S:=$active" 2>/dev/null | grep -v '^[[:space:]]*$' | tail -n 14 | grep -qE "$BUSY"; then
      idle[$gpu]=0
      continue
    fi
    idle[$gpu]=$(( ${idle[$gpu]:-0} + 1 ))
    [[ ${idle[$gpu]} -ge 3 ]] || continue
    idle[$gpu]=0
    sed -i 1d "$list"
    next=$(head -n 1 "$list")
    if [[ -z "$next" ]]; then echo "$gpu: $active stopped, list empty"; continue; fi
    message='Go on with your job from where you stopped.'
    if [[ -s "queue-msg/$next" ]]; then message=$(<"queue-msg/$next"); fi
    if tmux send-keys -t "=$S:=$next" -l "$message" && sleep 1 && tmux send-keys -t "=$S:=$next" Enter; then
      rm -f "queue-msg/$next"
      echo "$gpu: $active stopped, resumed $next"
    else
      echo "$gpu: $active stopped, no tab named $next"
    fi
  done
  sleep "$EVERY"
done
