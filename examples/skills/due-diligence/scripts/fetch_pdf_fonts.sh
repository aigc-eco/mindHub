#!/usr/bin/env bash
# 兼容入口：实际逻辑在 install_deps.py（WeKnora skill.install 会跑那个）
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
exec python3 "$ROOT/scripts/install_deps.py" --yes --fonts
