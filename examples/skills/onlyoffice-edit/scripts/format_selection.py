#!/usr/bin/env python3
"""Apply bold / italic / underline / highlight to runs covering selected text."""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_docx import find_hits, runs_covering, set_run_highlight  # noqa: E402
from docx import Document  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", required=True)
    ap.add_argument("--text", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--bold", action="store_true")
    ap.add_argument("--italic", action="store_true")
    ap.add_argument("--underline", action="store_true")
    ap.add_argument("--highlight", default=None, help="e.g. YELLOW, GREEN, RED")
    args = ap.parse_args()

    if not any([args.bold, args.italic, args.underline, args.highlight]):
        print("error: specify --bold/--italic/--underline/--highlight", file=sys.stderr)
        return 2

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.file, out)
    doc = Document(str(out))
    hits = find_hits(doc, args.text)
    if not hits or args.index >= len(hits):
        print("error: not found / bad index", file=sys.stderr)
        return 1
    h = hits[args.index]
    runs = runs_covering(h.paragraph, args.text, offset=h.offset)
    if not runs:
        print("error: cannot map runs (complex content)", file=sys.stderr)
        return 1
    for run in runs:
        if args.bold:
            run.bold = True
        if args.italic:
            run.italic = True
        if args.underline:
            run.underline = True
        if args.highlight:
            set_run_highlight(run, args.highlight)
    doc.save(str(out))
    print(f"formatted [{args.index}] {h.label} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
