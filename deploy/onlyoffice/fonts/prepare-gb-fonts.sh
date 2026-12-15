#!/usr/bin/env bash
# Build GB/T-named font files into fonts-bin for OnlyOffice (local mount, not committed).
# Uses macOS Songti / Heiti as glyph sources and rewrites name tables to match
# due-diligence render_report_docx.py (华文仿宋 / 华文楷体 / 华文中宋 / 黑体 / 宋体).
#
# Not a perfect 仿宋/楷体 cut — OO preview will show Chinese without tofu and
# pick the names the docx asks for. Replace with real 仿宋_GB2312 etc. when available.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
BIN="$(cd "$ROOT/../fonts-bin" && pwd)"
mkdir -p "$BIN"

SONGTI="${SONGTI_SRC:-/System/Library/Fonts/Supplemental/Songti.ttc}"
HEITI="${HEITI_SRC:-/System/Library/Fonts/STHeiti Medium.ttc}"

for f in "$SONGTI" "$HEITI"; do
  if [[ ! -f "$f" ]]; then
    echo "missing source font: $f" >&2
    echo "On non-macOS, put real 仿宋/楷体/黑体/宋体 into $BIN and recreate onlyoffice." >&2
    exit 1
  fi
done

python3 - "$SONGTI" "$HEITI" "$BIN" <<'PY'
import sys
from pathlib import Path
from fontTools.ttLib import TTCollection, TTFont

songti_path, heiti_path, out_dir = sys.argv[1], sys.argv[2], Path(sys.argv[3])
zh = 0x0804  # zh-CN


def set_family(font, family, full=None):
    """Replace family names so OO/allfontsgen does not keep 宋體-簡 / 黑體-簡."""
    full = full or family
    name = font["name"]
    # Drop every existing Family / Full / Typographic Family record (all langs).
    name.names = [
        r for r in name.names
        if r.nameID not in (1, 4, 16, 17)
    ]
    # Windows Unicode only (Mac Roman cannot encode CJK).
    for lang in (zh, 0x409):
        name.setName(family, 1, 3, 1, lang)
        name.setName(full, 4, 3, 1, lang)
        name.setName(family, 16, 3, 1, lang)
        name.setName("Regular", 2, 3, 1, lang)
        name.setName("Regular", 17, 3, 1, lang)


def first_face(path: str) -> TTFont:
    col = TTCollection(path)
    # Prefer a "Regular" / medium face when names hint at it.
    for f in col.fonts:
        try:
            fam = next(
                (r.toUnicode() for r in f["name"].names if r.nameID == 1),
                "",
            )
            style = next(
                (r.toUnicode() for r in f["name"].names if r.nameID == 2),
                "",
            )
        except Exception:
            fam = style = ""
        if "SC" in fam or "简" in fam:
            if style.lower() in ("regular", "medium", "标准体", "常规体", "中黑", ""):
                return f
    return col.fonts[0]


def write_named(src: TTFont, family: str, dest: Path) -> None:
    # TTFont from collection shares tables; save via clone by round-trip bytes.
    import io
    buf = io.BytesIO()
    src.save(buf)
    font = TTFont(io.BytesIO(buf.getvalue()))
    set_family(font, family)
    dest.parent.mkdir(parents=True, exist_ok=True)
    font.save(str(dest))
    print(f"wrote {dest.name}  family={family!r}  ({dest.stat().st_size} bytes)")


song = first_face(songti_path)
hei = first_face(heiti_path)

# Serif source → 宋体 / 小标宋回退 / 仿宋回退 / 楷体回退
write_named(song, "宋体", out_dir / "weknora-song.ttf")
write_named(song, "华文中宋", out_dir / "weknora-xiaobiao.ttf")
write_named(song, "华文仿宋", out_dir / "weknora-fang.ttf")
write_named(song, "华文楷体", out_dir / "weknora-kai.ttf")
# Also register GB2312 primary names used in docs (docx resolves to 华文* today,
# but keep both so either name hits).
write_named(song, "仿宋_GB2312", out_dir / "weknora-fang-gb.ttf")
write_named(song, "楷体_GB2312", out_dir / "weknora-kai-gb.ttf")

# Heiti source → 黑体
write_named(hei, "黑体", out_dir / "weknora-hei.ttf")

print("done →", out_dir)
PY

echo
echo "fonts-bin now:"
ls -lh "$BIN"
echo
echo "Next: recreate OnlyOffice (no image rebuild):"
echo "  docker compose -f docker-compose.yml -f docker-compose.onlyoffice.yml \\"
echo "    -f docker-compose.dev-images.yml up -d --force-recreate onlyoffice"
