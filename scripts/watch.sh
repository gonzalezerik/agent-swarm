#!/usr/bin/env bash
# Prints one line when a report is finished, a tab goes idle, or an agent waits for an answer.
#   SWARM_SESSION  tmux session          SWARM_DIR     run folder (default: here)
#   SWARM_SKIP     tabs to ignore, regex SWARM_EVERY   seconds between looks (default 20)
#   SWARM_BUSY     regex on screen while an agent works
#   SWARM_ASKING   regex on screen while it waits for a person
set -uo pipefail
S=${SWARM_SESSION:?set SWARM_SESSION}
cd "${SWARM_DIR:-.}" || exit 1
SKIP=${SWARM_SKIP:-^(coord|watchdog|queue|watch)$}
EVERY=${SWARM_EVERY:-20}
BUSY=${SWARM_BUSY:-Working|esc to (cancel|interrupt)}
ASKING=${SWARM_ASKING:-Do you want to|Run this command|Requesting permission|limit reached}
declare -A idle=() seen=() asked=()
shopt -s nullglob globstar

while tmux has-session -t "=$S" 2>/dev/null; do
  for f in REPORT-*.md reports/**/*.md; do
    key="$f:$(stat -c %Y "$f")"
    [[ -n "${seen[$key]:-}" ]] && continue
    if [[ "$(tail -n 1 "$f")" == DONE ]]; then echo "report finished: $f"; seen[$key]=1; fi
  done
  while IFS=$'\t' read -r id name; do
    [[ "$name" =~ $SKIP ]] && continue
    text=$(tmux capture-pane -p -t "$id" 2>/dev/null | grep -v '^[[:space:]]*$' | tail -n 14)
    if grep -qE "$ASKING" <<<"$text"; then
      sum=$(cksum <<<"$text")
      [[ "${asked[$id]:-}" == "$sum" ]] || echo "waiting for an answer: $name"
      asked[$id]=$sum
    elif grep -qE "$BUSY" <<<"$text"; then
      idle[$id]=0
    else
      idle[$id]=$(( ${idle[$id]:-0} + 1 ))
      [[ ${idle[$id]} -eq 3 ]] && echo "idle: $name"
    fi
  done < <(tmux list-windows -t "=$S" -F $'#{window_id}\t#{window_name}')
  sleep "$EVERY"
done
