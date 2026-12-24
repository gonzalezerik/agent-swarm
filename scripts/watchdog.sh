#!/usr/bin/env bash
# Nudges the coordinator when it is idle and STATUS.md is old. Ends at DONE or after 24 hours.
#   SWARM_COORD   coordinator tab (default coord)   SWARM_STALE   seconds before a nudge (default 2400)
#   SWARM_READY   regex on screen when the coordinator is at an empty prompt. Set this for your tool.
# Also uses SWARM_SESSION, SWARM_DIR, SWARM_BUSY and SWARM_ASKING as in watch.sh.
set -uo pipefail
S=${SWARM_SESSION:?set SWARM_SESSION}
cd "${SWARM_DIR:-.}" || exit 1
TAB="=$S:=${SWARM_COORD:-coord}"
STALE=${SWARM_STALE:-2400}
READY=${SWARM_READY:-auto mode on|\? for shortcuts}
BUSY=${SWARM_BUSY:-Working|esc to (cancel|interrupt)}
ASKING=${SWARM_ASKING:-Do you want to|Esc to cancel|Enter to confirm}
[[ -e STATUS.md ]] || { echo 'watchdog: no STATUS.md here' >&2; exit 1; }
end=$(( $(date +%s) + 86400 ))

while [[ $(date +%s) -lt $end ]]; do
  if head -n 1 STATUS.md | grep -q '^DONE'; then echo "$(date '+%F %T') done"; exit 0; fi
  age=$(( $(date +%s) - $(stat -c %Y STATUS.md) ))
  text=$(tmux capture-pane -p -t "$TAB" 2>/dev/null) || { echo 'watchdog: coordinator tab is gone' >&2; exit 1; }
  # only at an empty prompt: never type into a dialog or a running turn
  if [[ $age -gt $STALE ]] && grep -qE "$READY" <<<"$text" && ! grep -qE "$BUSY|$ASKING" <<<"$text"; then
    tmux send-keys -t "$TAB" -l 'Watchdog: STATUS.md is old and you are idle. Read RUN.md and STATUS.md, check the worker tabs and go on.'
    sleep 1
    tmux send-keys -t "$TAB" Enter
    echo "$(date '+%F %T') nudged (status is ${age}s old)"
  fi
  sleep "${SWARM_CHECK:-1200}"
done
