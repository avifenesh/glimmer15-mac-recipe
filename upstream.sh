#!/bin/bash
# Show the current status of the pull requests linked in CHANGES.md.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
numbers=$(sed -nE 's@.*https://github\.com/jundot/omlx/pull/([0-9]+)\).*@\1@p' "$here/CHANGES.md")
[[ -n "$numbers" ]] || { echo "No upstream pull requests found." >&2; exit 1; }
use_gh=false
if command -v gh >/dev/null && gh auth status --active --hostname github.com >/dev/null 2>&1; then
  use_gh=true
fi
for n in $numbers; do
  if "$use_gh"; then
    data=$(gh api --hostname github.com "repos/jundot/omlx/pulls/$n")
  else
    data=$(curl -fsS "https://api.github.com/repos/jundot/omlx/pulls/$n") || {
      echo "Could not read PR #$n. If GitHub rate-limited anonymous requests, try again later or sign in with gh." >&2
      exit 1
    }
  fi
  python3 -c '
import json, sys
p = json.load(sys.stdin)
state = "merged" if p["merged"] else "draft" if p["state"] == "open" and p["draft"] else p["state"]
print("#%s %-6s %s" % (p["number"], state, p["title"]))' <<< "$data"
done
