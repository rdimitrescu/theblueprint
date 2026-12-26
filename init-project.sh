#!/usr/bin/env bash
# Run once per repo: adds the factory's files and GitHub labels. Safe to run again;
# it never overwrites a file that already exists.
#
# Usage: ./init-project.sh <repo> [--to-main]
#   --to-main  ticket PRs go straight to main (the human still merges each one)
set -euo pipefail

repo="" merge_into="feature-branch"
while [ $# -gt 0 ]; do
  case "$1" in
    --to-main) merge_into="main"; shift ;;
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
put "$templates/docs-agents/issue-tracker.md" docs/agents/issue-tracker.md
put "$templates/docs-agents/domain.md" docs/agents/domain.md

echo "== Factory config"
if [ -e "$repo/factory.yml" ]; then echo "kept     factory.yml"
else sed "s/MERGE_INTO/$merge_into/" "$templates/factory.yml" > "$repo/factory.yml"; echo "added    factory.yml (merge_into: $merge_into)"; fi

echo "== Ignored agent output"
for ignored in .playwright-cli/ .factory/ports.env; do
  if grep -qxF "$ignored" "$repo/.gitignore" 2>/dev/null; then echo "kept     $ignored in .gitignore"
  else echo "$ignored" >> "$repo/.gitignore"; echo "added    $ignored to .gitignore"; fi
done

echo "== ./check and ./setup"
modules=()
for dir in "$repo" "$repo"/*/; do
  dir="${dir%/}"
  case "$(basename "$dir")" in node_modules|vendor|dist|build) continue ;; esac
  rel="${dir#"$repo"}"; rel="${rel#/}"; rel="${rel:-.}"
  [ -f "$dir/go.mod" ] && modules+=("go:$rel")
  [ -f "$dir/package.json" ] && modules+=("node:$rel")
  { [ -f "$dir/pyproject.toml" ] || [ -f "$dir/requirements.txt" ]; } && modules+=("python:$rel")
  if [[ " ${modules[*]} " != *" c:. "* ]] && { [ -f "$dir/CMakeLists.txt" ] || compgen -G "$dir/*.c" >/dev/null; }; then
    modules+=("c:$rel")
  fi
done
if [ "${#modules[@]}" -eq 0 ]; then echo "stack    none found yet (/factory-bootstrap sets it up)"; fi
for m in "${modules[@]}"; do echo "module   ${m%%:*} in ${m#*:}"; done

script_head() {
  # shellcheck disable=SC2016
  printf '#!/usr/bin/env bash\n# %s\nset -euo pipefail\ncd "$(dirname "$0")"\n# shellcheck source=/dev/null\n. ./.factory/lib.sh\n\n' "$1"
}
write_script() {
  local name="$1" body="$2"
  if [ -e "$repo/$name" ]; then echo "kept     $name"; return; fi
  printf '%s' "$body" > "$repo/$name"
  chmod +x "$repo/$name"
  echo "added    $name"
}

put "$templates/factory-lib.sh" .factory/lib.sh
put "$templates/with-slot" .factory/with-slot
check="$(script_head "The gate every change passes: lint, types, format, build, tests, secrets.")"$'\n\n'"hold_test_slot"$'\n'
setup="$(script_head "Prepares a fresh worktree: dependencies and local env.")"$'\n\n'
dirs=()
for m in "${modules[@]}"; do
  check+="check_${m%%:*} ${m#*:}"$'\n'
  setup+="setup_${m%%:*} ${m#*:}"$'\n'
  [ "${m#*:}" = . ] || dirs+=("${m#*:}")
done
if [ "${#modules[@]}" -eq 0 ]; then
  check+='red "no modules yet: add check_go, check_node, check_python or check_c lines for this project"'$'\n'
fi
check+="check_secrets"$'\n'"echo; echo \"./check is green\""$'\n'
setup+="setup_env . ${dirs[*]}"$'\n'"setup_ports"$'\n'
write_script check "$check"
write_script setup "$setup"

echo "== Ask before merging (Claude agents)"
put "$templates/claude/hooks/ask-before-merge.sh" .claude/hooks/ask-before-merge.sh
settings="$repo/.claude/settings.json"
if [ ! -e "$settings" ]; then
  put "$templates/claude/settings.json" .claude/settings.json
elif grep -q 'ask-before-merge.sh' "$settings"; then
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
approved|5319e7|To-main mode: waiting for the human to merge
escalated|b60205|Three rejections: the human decides
lint-rule|c5def5|Turn a "never do X" comment into a lint rule
EOF
else
  echo "skipped  no GitHub remote that gh can reach; rerun after 'gh auth login' and adding origin"
fi

echo
echo "Project ready. Commit the new files, then start the planner with the /factory-plan skill"
echo "(it runs /factory-bootstrap first on a project without PROJECT.md)."
