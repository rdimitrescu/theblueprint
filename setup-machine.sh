#!/usr/bin/env bash
# Run once per computer: installs the agent tools, fetches the pinned upstream skills and
# Hallmark's slop linter, links every skill for Claude and Gemini, guards and auto-approves
# the Gemini reviewer, and stores this machine's worker limit.
#
# Usage: ./setup-machine.sh [--max-workers N] [--test-slots N]
#   max-workers defaults to 6, test-slots to one per 6 GiB of RAM beyond 6; a rerun keeps the last values.
set -euo pipefail

UPSTREAM_REPO="https://github.com/mattpocock/skills.git"
UPSTREAM_SHA="688f28b1fffc493a91d0d92f4a41ec1a8a853194"
UPSTREAM_SKILLS=(
  productivity/grilling
  productivity/grill-me
  engineering/grill-with-docs
  engineering/domain-modeling
  engineering/to-tickets
)
HALLMARK_REPO="https://github.com/Nutlope/hallmark.git"
HALLMARK_SHA="04977e15f3dfd6ee4b74c887dac3eb52665d6c92"
NPM_TOOLS=("@playwright/cli:playwright-cli" "@excalidraw/cli:excalidraw")
SYSTEM_TOOLS=(git gh jq rg gitleaks node npm)

max_workers=""
test_slots=""
while [ $# -gt 0 ]; do
  case "$1" in
    --max-workers) max_workers="${2:?--max-workers needs a number}"; shift 2 ;;
    --test-slots) test_slots="${2:?--test-slots needs a number}"; shift 2 ;;
    -h|--help) sed -n '2,6p' "$0"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 1 ;;
  esac
done

here="$(cd "$(dirname "$0")" && pwd)"
common_git_dir="$(git -C "$here" rev-parse --path-format=absolute --git-common-dir)"
blueprint="${THEBLUEPRINT_DIR:-$(dirname "$common_git_dir")}"
if [ "$blueprint" != "$here" ]; then
  echo "Linking skills to the main checkout $blueprint, not this worktree."
fi
if [ ! -d "$blueprint/skills" ]; then
  echo "$blueprint has no skills/ folder: merge and pull this blueprint there first." >&2
  exit 1
fi

data_dir="${XDG_DATA_HOME:-$HOME/.local/share}/theblueprint"
vendor="$data_dir/mattpocock-skills"
config_dir="${XDG_CONFIG_HOME:-$HOME/.config}/theblueprint"
agent_dirs=("$HOME/.claude/skills" "$HOME/.gemini/config/skills")
problems=()

echo "== System tools"
for tool in "${SYSTEM_TOOLS[@]}"; do
  if command -v "$tool" >/dev/null; then echo "ok       $tool"; else echo "missing  $tool"; problems+=("install $tool (see tools/README.md)"); fi
done

echo "== npm tools"
if command -v npm >/dev/null; then
  for entry in "${NPM_TOOLS[@]}"; do
    pkg="${entry%%:*}" bin="${entry##*:}"
    if command -v "$bin" >/dev/null; then echo "ok       $bin"
    else echo "install  $pkg"; npm install -g "$pkg@latest" || problems+=("npm install -g $pkg failed"); fi
  done
fi

checkout_pinned() {
  local repo="$1" sha="$2" dir="$3"
  if [ ! -d "$dir/.git" ]; then
    mkdir -p "$(dirname "$dir")"
    git clone --quiet "$repo" "$dir"
  fi
  git -C "$dir" fetch --quiet origin "$sha" 2>/dev/null || git -C "$dir" fetch --quiet origin
  git -C "$dir" -c advice.detachedHead=false checkout --quiet "$sha"
}

echo "== Upstream skills at ${UPSTREAM_SHA:0:7}"
checkout_pinned "$UPSTREAM_REPO" "$UPSTREAM_SHA" "$vendor"

echo "== Hallmark's slop linter at ${HALLMARK_SHA:0:7}, for reviews (the skill itself stays unlinked)"
checkout_pinned "$HALLMARK_REPO" "$HALLMARK_SHA" "$data_dir/hallmark"

link_skill() {
  local name="$1" target="$2" keep_existing="${3:-}" dir link
  for dir in "${agent_dirs[@]}"; do
    mkdir -p "$dir"
    link="$dir/$name"
    if [ -L "$link" ] && [ "$(readlink "$link")" = "$target" ]; then
      echo "ok       $link"
    elif [ -n "$keep_existing" ] && [ -f "$link/SKILL.md" ]; then
      echo "kept     $link (your own install)"
    elif [ -L "$link" ] || [ -e "$link" ]; then
      echo "skip     $link (already exists and points elsewhere)"
      problems+=("$link exists: remove it yourself if it should point to $target")
    else
      ln -s "$target" "$link"
      echo "linked   $link"
    fi
  done
}

echo "== Linking skills"
shopt -s nullglob
for skill in "$blueprint"/skills/*/; do
  skill="${skill%/}"
  link_skill "$(basename "$skill")" "$skill"
done
for path in "${UPSTREAM_SKILLS[@]}"; do
  link_skill "$(basename "$path")" "$vendor/skills/$path" keep-existing
done
if command -v playwright-cli >/dev/null; then
  [ -f "$HOME/.agents/skills/playwright-cli/SKILL.md" ] \
    || (cd "$(mktemp -d)" && playwright-cli install --skills agents -g >/dev/null)
  link_skill playwright-cli "$HOME/.agents/skills/playwright-cli" keep-existing
fi

echo "== Gemini reviewer: merge guard, then auto mode"
gemini_hooks="$HOME/.gemini/config/hooks.json"
gemini_settings="$HOME/.gemini/antigravity-cli/settings.json"
guard="$blueprint/templates/gemini/hooks/block-merge-to-main.sh"
if command -v jq >/dev/null && [ -x "$guard" ]; then
  mkdir -p "$(dirname "$gemini_hooks")" "$(dirname "$gemini_settings")"
  [ -s "$gemini_hooks" ] || echo '{}' > "$gemini_hooks"
  [ -s "$gemini_settings" ] || echo '{}' > "$gemini_settings"
  jq --arg guard "$guard" \
    '.theblueprint = {PreToolUse: [{matcher: "*", hooks: [{type: "command", command: $guard, timeout: 30}]}]}' \
    "$gemini_hooks" > "$gemini_hooks.tmp" && mv "$gemini_hooks.tmp" "$gemini_hooks"
  echo "ok       $gemini_hooks blocks merges and pushes to main"
  jq '.agentMode = "auto"' "$gemini_settings" > "$gemini_settings.tmp" && mv "$gemini_settings.tmp" "$gemini_settings"
  echo "ok       $gemini_settings starts every Antigravity session in auto mode"
else
  problems+=("install jq, then rerun to set up the Gemini merge guard and auto mode")
fi

echo "== Machine config"
if [ -f "$config_dir/factory.yml" ]; then
  [ -n "$max_workers" ] || max_workers="$(sed -n 's/^max_workers: *//p' "$config_dir/factory.yml")"
  [ -n "$test_slots" ] || test_slots="$(sed -n 's/^test_slots: *//p' "$config_dir/factory.yml")"
fi
max_workers="${max_workers:-6}"
if [ -z "$test_slots" ]; then
  if [ -r /proc/meminfo ]; then gib="$(awk '/^MemTotal:/ { print int($2 / 1048576) }' /proc/meminfo)"
  else gib=$(($(sysctl -n hw.memsize) / 1073741824)); fi
  test_slots=$(((gib - 6) / 6))
  [ "$test_slots" -ge 1 ] || test_slots=1
fi
case "$max_workers$test_slots" in *[!0-9]*) echo "--max-workers and --test-slots must be numbers" >&2; exit 1 ;; esac
mkdir -p "$config_dir"
cat > "$config_dir/factory.yml" <<EOF
blueprint: $blueprint
max_workers: $max_workers
test_slots: $test_slots
EOF
echo "wrote    $config_dir/factory.yml (max_workers: $max_workers, test_slots: $test_slots)"

echo
if [ "${#problems[@]}" -eq 0 ]; then
  echo "Machine ready. Next: ./init-project.sh <repo>"
else
  echo "Finish these by hand, then run this script again:"
  printf '  - %s\n' "${problems[@]}"
  exit 1
fi
