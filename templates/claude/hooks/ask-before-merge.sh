#!/usr/bin/env bash
cmd="$(jq -r '.tool_input.command // empty')"
command_start='(^|[;&|(])[[:space:]]*'

ask() {
  jq -n --arg reason "$1" '{hookSpecificOutput: {hookEventName: "PreToolUse", permissionDecision: "ask", permissionDecisionReason: $reason}}'
  exit 0
}

if printf '%s' "$cmd" | grep -Eq "${command_start}gh[[:space:]]+pr[[:space:]]+merge([[:space:]]|\$)"; then
  ask "Merging a PR needs the human's yes. Approve only if you asked for this merge."
fi
if printf '%s' "$cmd" | grep -Eq "${command_start}git[[:space:]]+push[^;&|]*[[:space:]:](refs/heads/)?main([[:space:];&|]|\$)"; then
  ask "Pushing to main needs the human's yes. Approve only if you asked for this push."
fi
exit 0
