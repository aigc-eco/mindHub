#!/usr/bin/env python3
"""Fail if any shape extends past the slide canvas (or optional margin).

pptxgenjs writes out-of-canvas coordinates without clamping. Schema validate
and markitdown never see that. Run this after every writeFile() / pack.

Usage:
  python scripts/check_bounds.py deck.pptx
  python scripts/check_bounds.py deck.pptx --margin 0.5
  python scripts/check_bounds.py deck.pptx --json

Exit codes:
  0  all shapes within canvas (and margin if set)
  1  one or more hard overflows (past slide edge)
  2  usage / open error
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

EMU_PER_INCH = 914400


def _inches(emu: int) -> float:
    return emu / EMU_PER_INCH


def _walk(shapes, slide_i: int, prefix: str, sw: float, sh: float, margin: float):
    hard: list[dict] = []
    soft: list[dict] = []
    max_r = max_b = 0.0
    for sp in shapes:
        name = getattr(sp, "name", "?")
        try:
            left = _inches(sp.left)
            top = _inches(sp.top)
            width = _inches(sp.width)
            height = _inches(sp.height)
        except Exception:
            continue
        right = left + width
        bottom = top + height
        max_r = max(max_r, right)
        max_b = max(max_b, bottom)
        text = ""
        if getattr(sp, "has_text_frame", False):
            text = (sp.text_frame.text or "").replace("\n", " ")[:60]

        issues: list[str] = []
        if right > sw + 0.02:
            issues.append(f"right={right:.2f}>{sw:.2f}")
        if bottom > sh + 0.02:
            issues.append(f"bottom={bottom:.2f}>{sh:.2f}")
        if left < -0.02:
            issues.append(f"left={left:.2f}<0")
        if top < -0.02:
            issues.append(f"top={top:.2f}<0")

        rec = {
            "slide": slide_i,
            "name": f"{prefix}{name}",
            "x": round(left, 3),
            "y": round(top, 3),
            "w": round(width, 3),
            "h": round(height, 3),
            "right": round(right, 3),
            "bottom": round(bottom, 3),
            "text": text,
            "issues": issues,
        }
        if issues:
            hard.append(rec)
        elif margin > 0:
            soft_issues: list[str] = []
            if left < margin:
                soft_issues.append("left-margin")
            if top < margin:
                soft_issues.append("top-margin")
            if right > sw - margin:
                soft_issues.append("right-margin")
            if bottom > sh - margin:
                soft_issues.append("bottom-margin")
            if soft_issues:
                soft.append({**rec, "issues": soft_issues})

        if getattr(sp, "shape_type", None) is not None and int(sp.shape_type) == 6:
            try:
                h2, s2, mr, mb = _walk(sp.shapes, slide_i, f"{prefix}{name}/", sw, sh, margin)
                hard.extend(h2)
                soft.extend(s2)
                max_r = max(max_r, mr)
                max_b = max(max_b, mb)
            except Exception:
                pass
    return hard, soft, max_r, max_b


def check_bounds(path: Path, margin: float = 0.0) -> dict:
    try:
        from pptx import Presentation
    except ImportError as e:
        raise SystemExit(f"python-pptx required: {e}") from e

    prs = Presentation(str(path))
    sw = _inches(prs.slide_width)
    sh = _inches(prs.slide_height)

    if abs(sw - 10) < 0.05 and abs(sh - 5.625) < 0.05:
        layout = "LAYOUT_16x9"
    elif abs(sw - 13.333) < 0.08 and abs(sh - 7.5) < 0.08:
        layout = "LAYOUT_WIDE"
    else:
        layout = "CUSTOM"

    hard: list[dict] = []
    soft: list[dict] = []
    max_r = max_b = 0.0
    for i, slide in enumerate(prs.slides, 1):
        h, s, mr, mb = _walk(slide.shapes, i, "", sw, sh, margin)
        hard.extend(h)
        soft.extend(s)
        max_r = max(max_r, mr)
        max_b = max(max_b, mb)

    wide_coords_on_16x9 = layout == "LAYOUT_16x9" and (max_r > 11.5 or max_b > 6.2)

    by_slide: dict[int, int] = {}
    for item in hard:
        by_slide[item["slide"]] = by_slide.get(item["slide"], 0) + 1

    return {
        "file": str(path),
        "canvas_in": [round(sw, 3), round(sh, 3)],
        "layout": layout,
        "max_right_in": round(max_r, 3),
        "max_bottom_in": round(max_b, 3),
        "hard_overflow_count": len(hard),
        "soft_margin_count": len(soft),
        "wide_coords_on_16x9": wide_coords_on_16x9,
        "hard_by_slide": {str(k): v for k, v in sorted(by_slide.items())},
        "hard_overflows": hard,
        "soft_margin": soft if margin > 0 else [],
        "ok": len(hard) == 0,
        "hint": (
            "Canvas is LAYOUT_16x9 (10×5.625) but shapes use LAYOUT_WIDE-scale "
            "coordinates (up to ~13.3×7.5). Set pres.layout to match, or rescale "
            "every x/w/y/h into the canvas before writeFile()."
            if wide_coords_on_16x9
            else (
                "Shapes extend past the slide edge. Clamp so x+w ≤ slide_width "
                "and y+h ≤ slide_height (leave margin). pptxgenjs does not clamp."
                if hard
                else "All shapes within slide canvas."
            )
        ),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pptx", type=Path, help="path to .pptx")
    ap.add_argument(
        "--margin",
        type=float,
        default=0.0,
        help="also report shapes inside canvas but closer than N inches to edge (default 0=off)",
    )
    ap.add_argument("--json", action="store_true", help="machine-readable report")
    ap.add_argument(
        "--fail-soft",
        action="store_true",
        help="exit 1 also when --margin soft issues exist",
    )
    args = ap.parse_args()

    if not args.pptx.is_file():
        print(f"error: not a file: {args.pptx}", file=sys.stderr)
        return 2

    report = check_bounds(args.pptx, margin=args.margin)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"file:   {report['file']}")
        print(f"canvas: {report['canvas_in'][0]}\" × {report['canvas_in'][1]}\"  ({report['layout']})")
        print(f"extent: max right={report['max_right_in']}\"  max bottom={report['max_bottom_in']}\"")
        print(f"hard overflows: {report['hard_overflow_count']}")
        if args.margin > 0:
            print(f"soft margin (<{args.margin}\"): {report['soft_margin_count']}")
        if report["wide_coords_on_16x9"]:
            print("FLAG:   WIDE_COORDS_ON_16x9")
        if report["hard_by_slide"]:
            print("by slide:", ", ".join(f"s{k}={v}" for k, v in report["hard_by_slide"].items()))
        for item in report["hard_overflows"][:40]:
            print(
                f"  HARD s{item['slide']} {item['name']}: "
                f"x={item['x']} y={item['y']} w={item['w']} h={item['h']} "
                f"| {', '.join(item['issues'])} | {item['text']!r}"
            )
        if len(report["hard_overflows"]) > 40:
            print(f"  ... +{len(report['hard_overflows']) - 40} more")
        print(f"hint: {report['hint']}")
        print("PASS" if report["ok"] else "FAIL")

    if not report["ok"]:
        return 1
    if args.fail_soft and report["soft_margin_count"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
