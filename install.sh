#!/bin/bash
# Install the pinned engine and download the two models. Safe to run again.
#   ROOT    where everything goes        (default ~/glimmer15)
#   WHEELS  a folder with the wheels, instead of downloading the release
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
. "$HERE/pins.env"
ROOT=${ROOT:-$HOME/glimmer15}
[ "$(uname -sm)" = "Darwin arm64" ] || { echo "This recipe needs a Mac with Apple Silicon."; exit 1; }
[ "$(sw_vers -productVersion | cut -d. -f1)" -ge 15 ] || { echo "This recipe needs macOS 15 or newer."; exit 1; }
command -v uv > /dev/null || { echo "Install uv first: https://docs.astral.sh/uv/getting-started/installation/"; exit 1; }
mkdir -p "$ROOT/models" "$ROOT/wheels"
need=$((20 - $(du -sg "$ROOT/models" | cut -f1))); free=$(df -g "$ROOT" | tail -1 | awk '{print $4}')
[ "$need" -le 0 ] || [ "$free" -gt "$need" ] || { echo "The models need $need GB more, $free GB are free."; exit 1; }

echo "== engine"
while read -r sum name; do
  f="$ROOT/wheels/$name"
  if [ -n "${WHEELS:-}" ]; then cp "$WHEELS/$name" "$f"; fi
  [ -f "$f" ] && [ "$(shasum -a 256 "$f" | cut -d' ' -f1)" = "$sum" ] || curl -fL --retry 3 -o "$f" "$RELEASE_URL/$name"
  [ "$(shasum -a 256 "$f" | cut -d' ' -f1)" = "$sum" ] || { echo "wrong checksum: $name"; exit 1; }
done < "$HERE/wheels.sha256"
uv venv -q --clear --managed-python --python "$PYTHON_VERSION" "$ROOT/venv"
(cd "$ROOT/wheels" && uv pip install -q --no-deps --python "$ROOT/venv/bin/python" -r "$HERE/requirements.lock" $(awk '{print $2}' "$HERE/wheels.sha256"))
"$ROOT/venv/bin/python" "$HERE/check_engine.py"

echo "== models"
"$ROOT/venv/bin/hf" download "$TARGET_REPO" --revision "$TARGET_REV" --local-dir "$ROOT/models/glimmer15" > /dev/null
"$ROOT/venv/bin/hf" download "$DRAFT_REPO" --revision "$DRAFT_REV" --local-dir "$ROOT/drafter" > /dev/null
"$ROOT/venv/bin/python" "$HERE/check_models.py" "$ROOT"
echo "Installed in $ROOT. Start it with ./serve.sh"
