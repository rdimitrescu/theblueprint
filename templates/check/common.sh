# shellcheck shell=bash
step() {
  printf '\n== %s\n' "$1"
  shift
  "$@" || { printf '\n./check is red: %s failed\n' "$*" >&2; exit 1; }
}

secrets() {
  command -v gitleaks >/dev/null || { echo "./check is red: install gitleaks (see the blueprint's tools/README.md)" >&2; exit 1; }
  step "secrets" gitleaks detect --no-banner --redact --source .
}
