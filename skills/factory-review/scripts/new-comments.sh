#!/usr/bin/env bash
# Lists every comment line a branch adds, as file:line: text.
# Usage: new-comments.sh <base-ref>
set -euo pipefail

base="${1:?usage: new-comments.sh <base-ref>}"

git diff --unified=0 --no-color "$base"...HEAD | awk '
  /^\+\+\+ / { file = substr($0, 7); skip = (file ~ /\.(md|mdx|txt|json|lock|svg|csv|yml|yaml)$/); next }
  /^@@ / {
    split($3, a, ",")
    line = substr(a[1], 2) + 0
    next
  }
  /^\+/ && skip { line++; next }
  /^\+/ {
    text = substr($0, 2)
    stripped = text
    sub(/^[ \t]+/, "", stripped)
    if (stripped ~ /^(\/\/|\/\*|\*|#|<!--|--|"""|'"'"''"'"''"'"')/ && stripped !~ /^#!/ && stripped !~ /^#(include|define|if|ifdef|ifndef|endif|else|elif|pragma|undef)/) {
      print file ":" line ": " stripped
    } else if (text ~ /[^:"'"'"']\/\/ / || text ~ /[ \t]# /) {
      print file ":" line ": " stripped
    }
    line++
  }
'
