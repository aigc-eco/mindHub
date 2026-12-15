#!/usr/bin/env bash
# Docker-image workflow (compile inside Dockerfile, then recreate containers).
# COMPOSE_FILE in .env stacks OnlyOffice overlay — you never pass -f by hand.
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "[wk] created .env from .env.example"
fi

if ! grep -q '^COMPOSE_FILE=' .env 2>/dev/null; then
  echo 'COMPOSE_FILE=docker-compose.yml:docker-compose.onlyoffice.yml' >> .env
  echo "[wk] appended COMPOSE_FILE to .env"
fi

# Same metadata start_all / make docker-build-* inject into image labels.
export VITE_FRONTEND_COMMIT="${VITE_FRONTEND_COMMIT:-$(git rev-parse --short HEAD 2>/dev/null || echo unknown)}"
export COMMIT_ID_ARG="${COMMIT_ID_ARG:-$(git rev-parse --short HEAD 2>/dev/null || echo unknown)}"
export BUILD_TIME_ARG="${BUILD_TIME_ARG:-$(date -u +%Y-%m-%dT%H:%M:%SZ)}"

cmd="${1:-}"
shift || true

case "$cmd" in
  up)
    # Start whole stack from existing images (no rebuild).
    docker compose up -d "$@"
    ;;
  down)
    docker compose down "$@"
    ;;
  refresh|rebuild)
    # Code changed → docker build app+frontend images → recreate those two.
    # postgres / redis / onlyoffice stay up (--no-deps).
    echo "[wk] docker build app + frontend, then recreate containers…"
    docker compose up -d --build --no-deps app frontend "$@"
    ;;
  app)
    echo "[wk] docker build app image, then recreate container…"
    docker compose up -d --build --no-deps app "$@"
    ;;
  frontend|fe)
    echo "[wk] docker build frontend image, then recreate container…"
    docker compose up -d --build --no-deps frontend "$@"
    ;;
  logs)
    docker compose logs -f "$@"
    ;;
  ps|status)
    docker compose ps "$@"
    ;;
  ""|-h|--help|help)
    cat <<'EOF'
Usage: ./scripts/wk.sh <command>   (or: make up / make refresh / …)

All rebuild paths compile INSIDE Docker (Dockerfile.app / frontend/Dockerfile).
Host go/npm is not used.

  up         Start full stack (no rebuild)
  down       Stop stack
  refresh    docker build app+frontend images → recreate those containers
  app        docker build app only → recreate
  frontend   docker build frontend only → recreate
  logs       Tail logs
  ps         Status

Daily:
  make up          # first time / bring stack up
  make refresh     # after you change Go and/or Vue
  make wk-app      # Go only
  make wk-frontend # Vue only
EOF
    ;;
  *)
    echo "Unknown command: $cmd (try: ./scripts/wk.sh help)" >&2
    exit 1
    ;;
esac
