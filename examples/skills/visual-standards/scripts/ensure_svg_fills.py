#!/usr/bin/env python3
"""Inject fill/stroke on bare SVG shapes so exports never render as black blocks.

Usage:
  python ensure_svg_fills.py diagram.svg
  python ensure_svg_fills.py --in-place report.md
  cat diagram.svg | python ensure_svg_fills.py > fixed.svg
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

NEUTRAL = {"fill": "#f5f5f5", "stroke": "#e8e8e8", "text": "#1a1a1a"}
LINE_STROKE = "#5c5c5c"
COLORS = {
    "c-teal": {"fill": "#ccfbf1", "stroke": "#0d9488", "text": "#115e59"},
    "c-purple": {"fill": "#ede9fe", "stroke": "#7c3aed", "text": "#5b21b6"},
    "c-coral": {"fill": "#ffedd5", "stroke": "#ea580c", "text": "#9a3412"},
    "c-pink": {"fill": "#fce7f3", "stroke": "#db2777", "text": "#9d174d"},
    "c-gray": {"fill": "#f3f4f6", "stroke": "#6b7280", "text": "#374151"},
    "c-blue": {"fill": "#dbeafe", "stroke": "#2563eb", "text": "#1d4ed8"},
    "c-green": {"fill": "#dcfce7", "stroke": "#16a34a", "text": "#166534"},
    "c-amber": {"fill": "#fef3c7", "stroke": "#d97706", "text": "#92400e"},
    "c-red": {"fill": "#fee2e2", "stroke": "#dc2626", "text": "#991b1b"},
}
CLASS_RE = re.compile(r"\b(c-(?:teal|purple|coral|pink|gray|blue|green|amber|red))\b", re.I)
SHAPE_RE = re.compile(r"<(rect|ellipse|polygon|circle)(\s[^>]*?)(\s*/?)>", re.I)
LINE_RE = re.compile(r"<(line|polyline)(\s[^>]*?)(\s*/?)>", re.I)
PATH_RE = re.compile(r"<path(\s[^>]*?)(\s*/?)>", re.I)
TEXT_RE = re.compile(r"<text(\s[^>]*?)>", re.I)


def has_attr(attrs: str, name: str) -> bool:
    return re.search(rf"\b{name}\s*=", attrs, re.I) is not None


def infer_color(html: str, index: int) -> dict[str, str]:
    window = html[max(0, index - 500) : index]
    matches = CLASS_RE.findall(window)
    if matches:
        key = matches[-1].lower()
        if key in COLORS:
            return COLORS[key]
    return NEUTRAL


def patch_attrs(attrs: str, patch: dict[str, str]) -> str:
    next_attrs = attrs or ""
    for name, value in patch.items():
        if not has_attr(next_attrs, name):
            next_attrs += f' {name}="{value}"'
    return next_attrs


def ensure_svg_fills(html: str) -> str:
    if not re.search(r"<svg[\s>]", html, re.I):
        return html

    def shape_sub(m: re.Match[str]) -> str:
        color = infer_color(html, m.start())
        attrs = patch_attrs(
            m.group(2),
            {"fill": color["fill"], "stroke": color["stroke"], "stroke-width": "0.5"},
        )
        return f"<{m.group(1)}{attrs}{m.group(3)}>"

    out = SHAPE_RE.sub(shape_sub, html)

    def line_sub(m: re.Match[str]) -> str:
        attrs = patch_attrs(
            m.group(2),
            {"fill": "none", "stroke": LINE_STROKE, "stroke-width": "1.25"},
        )
        return f"<{m.group(1)}{attrs}{m.group(3)}>"

    out = LINE_RE.sub(line_sub, out)

    def path_sub(m: re.Match[str]) -> str:
        attrs = m.group(2)
        needs_fill = not has_attr(attrs, "fill")
        needs_stroke = not has_attr(attrs, "stroke")
        if not needs_fill and not needs_stroke:
            return m.group(0)
        color = infer_color(html, m.start())
        patch: dict[str, str] = {}
        if needs_fill:
            patch["fill"] = "none"
        if needs_stroke:
            stroke = LINE_STROKE if color["stroke"] == NEUTRAL["stroke"] else color["stroke"]
            patch["stroke"] = stroke
            patch["stroke-width"] = "1.25"
        return f"<path{patch_attrs(attrs, patch)}{m.group(3)}>"

    out = PATH_RE.sub(path_sub, out)

    def text_sub(m: re.Match[str]) -> str:
        attrs = m.group(1)
        if has_attr(attrs, "fill"):
            return m.group(0)
        color = infer_color(html, m.start())
        return f"<text{patch_attrs(attrs, {'fill': color['text']})}>"

    return TEXT_RE.sub(text_sub, out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", help="SVG or Markdown file (stdin if omitted)")
    parser.add_argument("--in-place", "-i", action="store_true", help="Overwrite the file")
    args = parser.parse_args()

    if args.path:
        path = Path(args.path)
        raw = path.read_text(encoding="utf-8")
    else:
        raw = sys.stdin.read()

    fixed = ensure_svg_fills(raw)
    if args.in_place:
        if not args.path:
            print("--in-place requires a path", file=sys.stderr)
            return 2
        Path(args.path).write_text(fixed, encoding="utf-8")
    else:
        sys.stdout.write(fixed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
