#!/usr/bin/env bash
# Build wqy-zenhei-sc.ttc with Simplified Chinese family names.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
BIN="$(cd "$ROOT/../fonts-bin" && pwd)"
mkdir -p "$BIN"
OUT="$BIN/wqy-zenhei-sc.ttc"
IMG="${ONLYOFFICE_IMAGE:-onlyoffice/documentserver:latest}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "Extracting wqy-zenhei from $IMG ..."
docker run --rm -v "$TMP:/out" --entrypoint bash "$IMG" -c \
  'cp /var/www/onlyoffice/documentserver/core-fonts/wqy-zenhei/wqy-zenhei.ttc /out/'

python3 - "$TMP/wqy-zenhei.ttc" "$OUT" <<'PY'
import sys
from fontTools.ttLib import TTCollection

src, dst = sys.argv[1], sys.argv[2]
repl = {"文泉驛": "文泉驿", "等寬": "等宽", "點陣": "点阵", "正黑體": "正黑体"}
families = ["文泉驿正黑", "文泉驿等宽正黑", "文泉驿点阵正黑"]
zh_cn = 0x0804

col = TTCollection(src)
for i, font in enumerate(col.fonts):
    name = font["name"]
    for rec in list(name.names):
        try:
            text = rec.toUnicode()
        except Exception:
            continue
        new = text
        for a, b in repl.items():
            new = new.replace(a, b)
        if new != text:
            name.setName(new, rec.nameID, rec.platformID, rec.platEncID, rec.langID)
    fam = families[i]
    for nid in (1, 4, 16):
        name.setName(fam, nid, 3, 1, zh_cn)
col.save(dst)
print("wrote", dst)
PY
