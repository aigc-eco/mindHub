#!/bin/bash
# ============================================================================
# dev-rebuild.sh — Rebuild the WeKnora binary inside the running container
# and restart the app. Use after editing Go source code on the host.
#
# PREREQUISITES (one-time setup):
#   docker build -f docker/Dockerfile.dev-live -t weknora-app-dev-live:latest .
#
# USAGE:
#   ./docker/dev-rebuild.sh
#   ./docker/dev-rebuild.sh --no-restart   # rebuild only, don't restart
#   ./docker/dev-rebuild.sh --logs         # rebuild, restart, then tail logs
# ============================================================================
set -euo pipefail

COMPOSE_FILES="-f docker-compose.dev.yml -f docker-compose.source.yml"
RESTART=true
TAIL_LOGS=false

for arg in "$@"; do
  case "$arg" in
    --no-restart) RESTART=false ;;
    --logs) TAIL_LOGS=true ;;
    *) echo "Unknown argument: $arg"; exit 1 ;;
  esac
done

echo "=== [dev-rebuild] Building WeKnora inside container ==="
docker compose $COMPOSE_FILES exec -T app make build-prod GO_BUILD_TAGS=anydoc
echo "=== [dev-rebuild] Build complete ==="

if $RESTART; then
  echo "=== [dev-rebuild] Restarting app ==="
  docker compose $COMPOSE_FILES restart app
  echo "=== [dev-rebuild] App restarted ==="
fi

if $TAIL_LOGS; then
  echo "=== [dev-rebuild] Tailing logs (Ctrl+C to stop) ==="
  docker compose $COMPOSE_FILES logs -f app
fi