#!/usr/bin/env bash
# Runs Hallmark's sloplint and lists its findings in the UI files a branch changes.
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

report="$(node "$sloplint" . --json "$@" || true)"
jq -e '.findings | type == "array"' >/dev/null 2>&1 <<<"$report" \
  || { echo "sloplint did not produce a report; its errors are above." >&2; exit 2; }
findings="$(jq -r --arg changed "$changed" '
  ($changed | split("\n")) as $files
  | .findings[]
  | select(.grade != "NOTE" and .grade != "WAIVER")
  | select(.gate | IN("20", "7b", "8") | not)
  | select(.file as $f | $files | index($f))
  | "\(.grade) \(.gate) \(.file):\(.line) \(.evidence) | fix: \(.fix)"
' <<<"$report")"

if [ -z "$findings" ]; then echo "sloplint: nothing in the changed UI files."
else echo "$findings"; fi
