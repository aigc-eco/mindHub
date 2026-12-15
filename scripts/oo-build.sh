#!/usr/bin/env bash
# 快速编译：走 Dockerfile.dev + mindhub-dev-base（不要走 Dockerfile.app）
#
# 用法：
#   ./scripts/oo-build.sh              # 默认只编 frontend（改 UI / 划词条 / logo 够用）
#   ./scripts/oo-build.sh frontend     # 同上
#   ./scripts/oo-build.sh app          # 只编后端
#   ./scripts/oo-build.sh all          # frontend + app（改两边才需要）
#   ./scripts/oo-build.sh frontend --no-cache   # 透传 docker compose build 参数
#
# 为何仍可能「慢」：
#   - frontend：Vite 生产构建约 6000+ 模块，Docker 里常要 5–10 分钟（任意前端文件变都会整包 rebuild）
#   - app：Go 全量链接；有 BuildKit cache 会快不少，冷 cache 仍可能数分钟
#   - 以前默认 all，UI 小改也白等一遍 app
set -euo pipefail
cd "$(dirname "$0")/.."

COMPOSE=(
  docker compose
  -f docker-compose.yml
  -f docker-compose.onlyoffice.yml
  -f docker-compose.dev-images.yml
)

export VITE_FRONTEND_COMMIT="${VITE_FRONTEND_COMMIT:-$(git rev-parse --short HEAD 2>/dev/null || echo unknown)}"
export COMMIT_ID_ARG="${COMMIT_ID_ARG:-$(git rev-parse --short HEAD 2>/dev/null || echo unknown)}"
export BUILD_TIME_ARG="${BUILD_TIME_ARG:-$(date -u +%Y-%m-%dT%H:%M:%SZ)}"

TARGET="frontend"
EXTRA=()
if [[ $# -gt 0 ]]; then
  case "$1" in
    frontend|app|all)
      TARGET="$1"
      shift
      ;;
  esac
fi
EXTRA=("$@")

SERVICES=()
case "$TARGET" in
  frontend) SERVICES=(frontend) ;;
  app)      SERVICES=(app) ;;
  all)      SERVICES=(frontend app) ;;
esac

echo "[oo-build] target=${TARGET}  services=${SERVICES[*]}"
echo "[oo-build] Dockerfile.dev + base 镜像；改 UI 请用 frontend，勿默认 all"
START=$(date +%s)
# macOS bash 3.2 + set -u：空数组 "${EXTRA[@]}" 会报 unbound variable
if ((${#EXTRA[@]} > 0)); then
  "${COMPOSE[@]}" build "${SERVICES[@]}" "${EXTRA[@]}"
else
  "${COMPOSE[@]}" build "${SERVICES[@]}"
fi
END=$(date +%s)
echo "[oo-build] done in $((END - START))s."
