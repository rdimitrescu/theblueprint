#!/usr/bin/env bash
# Run once per repo: adds the factory's files and GitHub labels. Safe to run again;
# it never overwrites a file that already exists.
#
# Usage: ./init-project.sh <repo> [--fast]
#   --fast  ticket PRs go straight to main (the human still merges each one)
set -euo pipefail

repo="" merge_into="feature-branch"
while [ $# -gt 0 ]; do
  case "$1" in
    --fast) merge_into="main"; shift ;;
    -h|--help) sed -n '2,6p' "$0"; exit 0 ;;
    -*) echo "Unknown option: $1" >&2; exit 1 ;;
    *) repo="$1"; shift ;;
  esac
done
[ -n "$repo" ] || { sed -n '5,6p' "$0"; exit 1; }
git -C "$repo" rev-parse --git-dir >/dev/null 2>&1 || { echo "$repo is not a git repository" >&2; exit 1; }
repo="$(cd "$repo" && pwd)"

blueprint="$(cd "$(dirname "$0")" && pwd)"
templates="$blueprint/templates"
vendor="${XDG_DATA_HOME:-$HOME/.local/share}/theblueprint/mattpocock-skills"
tracker_templates="$vendor/skills/engineering/setup-matt-pocock-skills"

put() {
  local src="$1" dest="$repo/$2"
  if [ -e "$dest" ] || [ -L "$dest" ]; then echo "kept     $2"; return; fi
  mkdir -p "$(dirname "$dest")"
  cp -p "$src" "$dest"
  echo "added    $2"
}

block() {
  local start="<!-- theblueprint:start -->" end="<!-- theblueprint:end -->"
  printf '%s\n' "$start"
  sed -n '/^## /,$p' "$blueprint/AGENTS.md"
  echo
  cat "$templates/agent-skills.md"
  printf '%s\n' "$end"
}

echo "== Agent rules"
agents="$repo/AGENTS.md" claude="$repo/CLAUDE.md"
if [ ! -e "$agents" ] && [ ! -e "$claude" ]; then
  { echo "# Rules for every agent"; echo; block; } > "$agents"
  ln -s AGENTS.md "$claude"
  echo "added    AGENTS.md, CLAUDE.md -> AGENTS.md"
else
  target="$agents"
  if [ ! -e "$agents" ]; then
    target="$claude"
    ln -s CLAUDE.md "$agents"
    echo "added    AGENTS.md -> CLAUDE.md"
  fi
  if grep -q 'theblueprint:start' "$target"; then
    echo "kept     $(basename "$target") (already has the blueprint block)"
  else
    { echo; block; } >> "$target"
    echo "appended blueprint block to $(basename "$target")"
  fi
fi

echo "== Tracker docs"
if [ -d "$tracker_templates" ]; then
  put "$tracker_templates/issue-tracker-github.md" docs/agents/issue-tracker.md
  put "$tracker_templates/domain.md" docs/agents/domain.md
else
  echo "skipped  docs/agents (run setup-machine.sh first)"
fi

echo "== Factory config"
if [ -e "$repo/factory.yml" ]; then echo "kept     factory.yml"
else sed "s/MERGE_INTO/$merge_into/" "$templates/factory.yml" > "$repo/factory.yml"; echo "added    factory.yml (merge_into: $merge_into)"; fi

echo "== ./check and ./setup"
if [ -f "$repo/package.json" ]; then stack=node
elif [ -f "$repo/pyproject.toml" ] || [ -f "$repo/requirements.txt" ]; then stack=python
else stack=generic; fi
echo "stack    $stack"
put "$templates/check/common.sh" .factory/check-common.sh
put "$templates/check/$stack" check
put "$templates/setup/$stack" setup

echo "== Merge guard for Claude agents"
put "$templates/claude/hooks/block-merge.sh" .claude/hooks/block-merge.sh
settings="$repo/.claude/settings.json"
if [ ! -e "$settings" ]; then
  put "$templates/claude/settings.json" .claude/settings.json
elif grep -q 'block-merge.sh' "$settings"; then
  echo "kept     .claude/settings.json"
else
  tmp="$(mktemp)"
  jq --slurpfile add "$templates/claude/settings.json" \
    '.hooks.PreToolUse = ((.hooks.PreToolUse // []) + $add[0].hooks.PreToolUse)' "$settings" > "$tmp"
  mv "$tmp" "$settings"
  echo "merged   hook into .claude/settings.json"
fi

echo "== GitHub labels"
if (cd "$repo" && gh repo view --json nameWithOwner >/dev/null 2>&1); then
  while IFS='|' read -r name color desc; do
    (cd "$repo" && gh label create "$name" --color "$color" --description "$desc" --force >/dev/null) && echo "label    $name"
  done <<'EOF'
ready|0e8a16|Ticket published, waiting for its blockers
in-progress|fbca04|A worker is on it
in-review|1d76db|PR open, ./check green
changes-requested|d93f0b|See the latest review comment
approved|5319e7|Fast mode: waiting for the human to merge
escalated|b60205|Three rejections: the human decides
lint-rule|c5def5|Turn a "never do X" comment into a lint rule
EOF
else
  echo "skipped  no GitHub remote that gh can reach; rerun after 'gh auth login' and adding origin"
fi

echo
echo "Project ready. Commit the new files, then start the planner with the factory-plan skill"
echo "(it runs factory-bootstrap first on a project without PROJECT.md)."
