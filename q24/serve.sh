#!/bin/bash
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=${ROOT:-$HOME/glimmer15-q24}
[ -x "$ROOT/venv/bin/python" ] || { echo 'Run q24/install.sh with the same ROOT first.' >&2; exit 1; }
exec "$ROOT/venv/bin/python" -B "$HERE/recipe.py" serve "$@"
