#!/usr/bin/env bash
# Claude agents in a factory project never merge: the reviewer merges tickets, the human merges main.
cmd="$(jq -r '.tool_input.command // empty')"
if printf '%s' "$cmd" | grep -Eq '(^|[;&|[:space:]])gh[[:space:]]+pr[[:space:]]+merge([[:space:]]|$)'; then
  echo "Blocked: only the reviewer merges a ticket PR, and only a human merges into main. Report worker_done instead." >&2
  exit 2
fi
if printf '%s' "$cmd" | grep -Eq 'git[[:space:]]+push[^;&|]*[[:space:]:](refs/heads/)?main([[:space:];&|]|$)'; then
  echo "Blocked: nothing is pushed to main directly. Open a PR instead." >&2
  exit 2
fi
exit 0
