#!/usr/bin/env bash
# Antigravity runs a command its hook answered "ask" when no one is there to approve
# (seen with agy 2026-12 in print mode), so this hook denies instead.
payload="$(cat)"
[ "$(jq -r '.toolCall.name // empty' <<<"$payload")" = run_command ] || { echo '{}'; exit 0; }
cmd="$(jq -r '.toolCall.args.CommandLine // empty' <<<"$payload")"
cwd="$(jq -r '.cwd // empty' <<<"$payload")"
command_start='(^|[;&|(])[[:space:]]*'
protected='main|master'

deny() {
  jq -cn --arg reason "$1" '{decision: "deny", reason: $reason}'
  exit 0
}

pr_base() {
  local args=("$@") view=(gh pr view)
  local i=0 target=""
  while [ $i -lt ${#args[@]} ]; do
    case "${args[$i]}" in
      -R|--repo) view+=(--repo "${args[$((i + 1))]}"); i=$((i + 2)) ;;
      --repo=*) view+=("${args[$i]}"); i=$((i + 1)) ;;
      -t|--subject|-b|--body|-F|--body-file|-A|--author-email|--match-head-commit) i=$((i + 2)) ;;
      -*) i=$((i + 1)) ;;
      *) [ -z "$target" ] && target="${args[$i]}"; i=$((i + 1)) ;;
    esac
  done
  [ -n "$target" ] && view+=("$target")
  (cd "${cwd:-.}" && "${view[@]}" --json baseRefName -q .baseRefName 2>/dev/null)
}

if grep -Eq "${command_start}git[[:space:]]+push[^;&|]*[[:space:]:](refs/heads/)?(${protected})([[:space:];&|]|\$)" <<<"$cmd"; then
  deny "Pushing to main is the human's job. Stop and report that this needs their merge."
fi
if grep -Eq "pulls/[0-9]+/merge" <<<"$cmd"; then
  deny "Merge PRs with gh pr merge, so this hook can check the target branch."
fi
while IFS= read -r merge; do
  [ -n "$merge" ] || continue
  read -ra words <<<"${merge#*merge}"
  base="$(pr_base "${words[@]}")"
  if [ -z "$base" ]; then
    deny "Could not look up this PR's target branch, so the merge is blocked. Check the PR number and try again."
  fi
  if grep -Eqx "$protected" <<<"$base"; then
    deny "This PR targets $base. Merging into $base is the human's job: stop and report that the PR is approved and waits for their merge."
  fi
done < <(grep -oE "${command_start}gh[[:space:]]+pr[[:space:]]+merge([[:space:]]+[^;&|)]*)?" <<<"$cmd")
echo '{}'
