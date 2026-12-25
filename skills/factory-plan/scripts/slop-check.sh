#!/usr/bin/env bash
# Runs Hallmark's sloplint and lists its findings on the UI lines a branch adds or changes.
# Usage: slop-check.sh <base-ref> [--scope app|component]
# Gates 20, 7b and 8 rely on Hallmark's own stamp, palette and build log
# (https://github.com/Nutlope/hallmark/blob/main/skills/hallmark/references/gates.md).
set -euo pipefail

base="${1:?usage: slop-check.sh <base-ref> [--scope app|component]}"
shift
sloplint="${XDG_DATA_HOME:-$HOME/.local/share}/theblueprint/hallmark/skills/hallmark/scripts/sloplint.mjs"
[ -f "$sloplint" ] || { echo "sloplint is missing: run setup-machine.sh from the blueprint." >&2; exit 2; }

cd "$(git rev-parse --show-toplevel)"
changed="$(git diff --name-only --diff-filter=d "$base"...HEAD -- \
  '*.html' '*.css' '*.jsx' '*.tsx' '*.vue' '*.svelte' '*.astro')"
[ -n "$changed" ] || { echo "No UI files changed."; exit 0; }
mapfile -t files <<<"$changed"
changed_lines="$(git diff -U0 --diff-filter=d "$base"...HEAD -- "${files[@]}" | awk '
  /^\+\+\+ b\// { file = substr($0, 7) }
  /^@@/ {
    split($3, range, ","); start = substr(range[1], 2); count = (2 in range) ? range[2] : 1
    for (i = 0; i < count; i++) print file ":" (start + i)
  }')"

report="$(node "$sloplint" . --json "$@" || true)"
jq -e '.findings | type == "array"' >/dev/null 2>&1 <<<"$report" \
  || { echo "sloplint did not produce a report; its errors are above." >&2; exit 2; }
findings="$(jq -r --arg lines "$changed_lines" '
  ($lines | split("\n")) as $changed
  | .findings[]
  | select(.grade != "NOTE" and .grade != "WAIVER")
  | select(.gate | IN("20", "7b", "8") | not)
  | select("\(.file):\(.line)" as $at | $changed | index([$at]))
  | "\(.grade) \(.gate) \(.file):\(.line) \(.evidence) | fix: \(.fix)"
' <<<"$report")"

if [ -z "$findings" ]; then echo "sloplint: nothing on the changed UI lines."
else echo "$findings"; fi
