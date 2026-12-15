#!/usr/bin/env bash
# 启动全栈（含 OnlyOffice），用 :dev 镜像，不编译
set -euo pipefail
cd "$(dirname "$0")/.."

COMPOSE=(
  docker compose
  -f docker-compose.yml
  -f docker-compose.onlyoffice.yml
  -f docker-compose.dev-images.yml
)

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "[oo-start] created .env from .env.example"
fi

echo "[oo-start] starting…"
"${COMPOSE[@]}" up -d "$@"
echo "[oo-start] done."
"${COMPOSE[@]}" ps
