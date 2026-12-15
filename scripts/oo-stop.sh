#!/usr/bin/env bash
# 暂停全栈（含 OnlyOffice）：docker compose stop，容器保留，下次 oo-start 可直接起来
# 彻底拆除请加 --down（等价 docker compose down，不删 volume）
set -euo pipefail
cd "$(dirname "$0")/.."

COMPOSE=(
  docker compose
  -f docker-compose.yml
  -f docker-compose.onlyoffice.yml
  -f docker-compose.dev-images.yml
)

mode=stop
args=()
for a in "$@"; do
  case "$a" in
    --down|-d)
      mode=down
      ;;
    -h|--help|help)
      cat <<'EOF'
Usage: ./scripts/oo-stop.sh [options] [service…]

  (默认)     docker compose stop   暂停容器，数据与容器都保留
  --down|-d  docker compose down   拆除容器/网络，保留 volume

Examples:
  ./scripts/oo-stop.sh              # 暂停整栈
  ./scripts/oo-stop.sh app frontend # 只暂停 app / frontend
  ./scripts/oo-stop.sh --down       # 拆除整栈（volume 仍在）
EOF
      exit 0
      ;;
    *)
      args+=("$a")
      ;;
  esac
done

# bash + set -u: empty "${args[@]}" is unbound; use ${args[@]+"${args[@]}"}
if [[ "$mode" == down ]]; then
  echo "[oo-stop] tearing down…"
  "${COMPOSE[@]}" down ${args[@]+"${args[@]}"}
else
  echo "[oo-stop] stopping…"
  "${COMPOSE[@]}" stop ${args[@]+"${args[@]}"}
fi

echo "[oo-stop] done."
"${COMPOSE[@]}" ps
