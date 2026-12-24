#!/usr/bin/env bash
# One line to your phone through ntfy (https://ntfy.sh). Call it from your agent's "stopped" and "needs input" hooks.
#   notify.sh finished | needs-you
#   NTFY_URL         topic address, e.g. https://ntfy.example.org/agents
#   NTFY_TOKEN_FILE  optional file with an access token (letters, digits and _ only)
#   SWARM_QUIET=1    set this for workers, so only the coordinator reports
set -uo pipefail
[[ -z "${SWARM_QUIET:-}" ]] || exit 0
case "${1:-}" in
  finished)  priority=default text=finished ;;
  needs-you) priority=high text='needs you' ;;
  *) echo 'usage: notify.sh finished|needs-you' >&2; exit 2 ;;
esac
: "${NTFY_URL:?set NTFY_URL}"
session=no-tmux
if [[ -n "${TMUX:-}" ]]; then session=$(tmux display-message -p -t "${TMUX_PANE:-}" '#S'); fi
config=
if [[ -n "${NTFY_TOKEN_FILE:-}" ]]; then
  IFS= read -r token <"$NTFY_TOKEN_FILE" || true
  [[ "$token" =~ ^[A-Za-z0-9_]+$ ]] || { echo 'notify: no valid token in NTFY_TOKEN_FILE' >&2; exit 1; }
  config="header = \"Authorization: Bearer $token\""
fi
# the token goes through stdin, so it never shows up in the process list
printf '%s\n' "$config" |
  curl -sSf --max-time 10 -o /dev/null -K - -H "Priority: $priority" --data-raw "$session: $(basename "$PWD") $text" "$NTFY_URL"
