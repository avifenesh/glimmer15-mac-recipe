#!/bin/bash
# Serve the model on http://127.0.0.1:8017/v1 as "glimmer15".
#   ROOT      install folder                      (default ~/glimmer15)
#   PORT      port                                (default 8017)
#   SESSIONS  requests decoded at the same time   (default 3)
#   CACHE_GB  disk for stored sessions            (default 50, about 46 GB per 1M tokens of context)
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=${ROOT:-$HOME/glimmer15}; PORT=${PORT:-8017}; SESSIONS=${SESSIONS:-3}; CACHE_GB=${CACHE_GB:-50}
mkdir -p "$ROOT/state" "$ROOT/cache"
"$ROOT/venv/bin/python" "$HERE/configure.py" "$ROOT"
exec "$ROOT/venv/bin/omlx" serve --base-path "$ROOT/state" --model-dir "$ROOT/models" --host 127.0.0.1 --port "$PORT" \
  --max-concurrent-requests "$SESSIONS" --memory-guard aggressive \
  --paged-ssd-cache-dir "$ROOT/cache" --paged-ssd-cache-max-size "${CACHE_GB}GB" --hot-cache-max-size 0 "$@"
