#!/usr/bin/env python3
"""Find / replace text in .pptx shapes (python-pptx)."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

try:
    from pptx import Presentation
except ImportError:
    print("error: python-pptx required (see requirements.txt)", file=sys.stderr)
    raise SystemExit(2)


def iter_shapes(shapes, path=""):
    for i, shape in enumerate(shapes):
        label = f"{path}/s{i}"
        if shape.has_text_frame:
            yield label, shape
        if shape.shape_type is not None and shape.has_table:
            pass
        if hasattr(shape, "shapes"):
            yield from iter_shapes(shape.shapes, label)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", required=True)
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--slide", type=int, default=None, help="0-based slide index")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    prs = Presentation(args.file)
    hits = []
    slides = list(enumerate(prs.slides))
    if args.slide is not None:
        slides = [slides[args.slide]]

    for si, slide in slides:
        for label, shape in iter_shapes(slide.shapes, f"slide{si}"):
            for pi, para in enumerate(shape.text_frame.paragraphs):
                text = "".join(run.text for run in para.runs) or para.text
                if args.old in (text or ""):
                    hits.append({"slide": si, "shape": label, "para": pi, "text": text})

    if args.new is None or args.dry_run:
        if args.json:
            print(json.dumps({"count": len(hits), "hits": hits}, ensure_ascii=False, indent=2))
        else:
            print(f"hits: {len(hits)}")
            for i, h in enumerate(hits):
                print(f"[{i}] slide{h['slide']} {h['shape']}/p{h['para']}: {h['text']!r}")
        if args.new is None:
            return 0 if hits else 1
        print(f"dry-run: would replace up to {len(hits) if args.all else 1}")
        return 0

    if not args.out:
        print("error: --out required", file=sys.stderr)
        return 2
    if not hits:
        print("error: not found", file=sys.stderr)
        return 1

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.file, out)
    prs = Presentation(str(out))
    n = 0
    for h in hits:
        slide = prs.slides[h["slide"]]
        # Re-find shape by walking same order
        shapes = list(iter_shapes(slide.shapes, f"slide{h['slide']}"))
        match = next((s for lab, s in shapes if lab == h["shape"]), None)
        if match is None:
            continue
        para = match.text_frame.paragraphs[h["para"]]
        # Prefer run-level replace when single run holds all text
        full = "".join(run.text for run in para.runs)
        if args.old in full and para.runs:
            left = full.find(args.old)
            # Put replacement into first run; clear others if whole para is one logical string
            if len(para.runs) == 1:
                para.runs[0].text = full.replace(args.old, args.new, 0 if args.all else 1) if False else (
                    full.replace(args.old, args.new) if args.all else full.replace(args.old, args.new, 1)
                )
            else:
                # Collapse to first run for multi-run paragraphs (format approx)
                new_full = full.replace(args.old, args.new) if args.all else full.replace(args.old, args.new, 1)
                para.runs[0].text = new_full
                for r in para.runs[1:]:
                    r.text = ""
            n += 1
            if not args.all:
                break
    prs.save(str(out))
    print(f"replaced: {n} -> {out}")
    return 0 if n else 1


if __name__ == "__main__":
    raise SystemExit(main())
