#!/usr/bin/env bash
# 一键：base 增量编译 app+frontend，再启动
set -euo pipefail
cd "$(dirname "$0")/.."

echo "======== 1/2 快速编译（Dockerfile.dev） ========"
./scripts/oo-build.sh

echo ""
echo "======== 2/2 启动 ========"
./scripts/oo-start.sh

echo ""
echo "完成 → http://localhost:${FRONTEND_PORT:-80}"
