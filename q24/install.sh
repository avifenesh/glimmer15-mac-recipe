#!/bin/bash
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
[ "$(uname -sm)" = "Darwin arm64" ] || { echo 'This recipe needs Apple Silicon.' >&2; exit 1; }
command -v uv >/dev/null || { echo 'Install uv from https://docs.astral.sh/uv/' >&2; exit 1; }
exec uv run --no-project --managed-python --python 3.12 python -B "$HERE/recipe.py" install "$@"
