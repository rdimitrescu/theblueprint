#!/usr/bin/env bash
# The checks a ticket's PR must pass before a reviewer starts and again before it merges.
# Run it in the worker's workspace. Usage: review-gate.sh <base-branch> <ticket> [page|component|app]
# Exit 0: passed. Exit 3: stale, the worker rebases. Exit 1: a check failed and the output names it.
# Slop lint WARN lines are printed for the reviewer and do not fail the gate.
set -euo pipefail

base="${1:?usage: review-gate.sh <base-branch> <ticket> [page|component|app]}"
ticket="${2:?usage: review-gate.sh <base-branch> <ticket> [page|component|app]}"
scope="${3:-page}"
here="$(cd "$(dirname "$0")" && pwd)"
fail() { echo "gate failed: $*"; exit 1; }

cd "$(git rev-parse --show-toplevel)"
head="$(git symbolic-ref --quiet --short HEAD)" || fail "the workspace is on a detached HEAD, not the ticket's branch."
[ -z "$(git status --porcelain)" ] || fail "uncommitted changes in the workspace; commit or remove them."
git fetch --quiet origin
git merge --quiet --ff-only "origin/$head" >/dev/null 2>&1 \
  || fail "the local branch and origin/$head have diverged; pull and resolve."
[ "$(git rev-parse HEAD)" = "$(git rev-parse "origin/$head")" ] || fail "commits not pushed to origin/$head."

if ! git merge-base --is-ancestor "origin/$base" HEAD; then
  echo "stale: origin/$base has moved; rebase on it."
  exit 3
fi
echo "ok: up to date with origin/$base"

test_files='(^|/)(tests?|__tests__|spec|e2e)/|[._-](test|spec)[.][^/]+$|(^|/)test_[^/]+$'
allowed="^(Tests for|Fix tests for|Review tests for) #${ticket}([^0-9]|$)"
strict=0
gh issue view "$ticket" --json comments --jq '.comments[].body' | grep -q '^Tests ready' && strict=1
BASE_TESTS="$(git ls-tree -r --name-only "origin/$base" | grep -E "$test_files" || true)"
export BASE_TESTS
breaches="$(git log --reverse --format='@@%h %s' --name-only "origin/$base..HEAD" | awk \
  -v strict="$strict" -v allowed="$allowed" -v tests="$test_files" '
  BEGIN { n = split(ENVIRON["BASE_TESTS"], files, "\n"); for (i = 1; i <= n; i++) on_base[files[i]] = 1 }
  /^@@/ { sha = substr($1, 3); subject = substr($0, length($1) + 2)
          ok = subject ~ allowed; review = subject ~ /^Review tests for/; next }
  NF == 0 || $0 !~ tests { next }
  ok { if (strict || review) protected[$0] = 1; next }
  ($0 in protected) || (strict && ($0 in on_base)) { print sha " \"" subject "\" changes the protected test file " $0 }')"
[ -z "$breaches" ] || fail "test files changed by commits that may not change them:
$breaches"
echo "ok: protected tests untouched"

slop="$("$here/slop-check.sh" "origin/$base" --scope "$scope" 2>&1)" || fail "the slop lint could not run: $slop"
blocking="$(grep -E '^(FAIL|REFLEX) ' <<<"$slop" || true)"
[ -z "$blocking" ] || fail "slop lint findings on the changed UI lines:
$blocking"
grep -E '^WARN ' <<<"$slop" || echo "ok: slop lint"

if ! check_output="$(./check 2>&1)"; then
  tail -n 40 <<<"$check_output"
  fail "./check is red (the end of its output is above)."
fi
echo "ok: ./check"
