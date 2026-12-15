#!/usr/bin/env python3
"""Add a comment on runs covering selected text (python-docx 1.2+)."""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_docx import find_hits, runs_covering  # noqa: E402
from docx import Document  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", required=True)
    ap.add_argument("--text", required=True)
    ap.add_argument("--comment", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--author", default="WeKnora AI")
    ap.add_argument("--initials", default="AI")
    args = ap.parse_args()

    if not hasattr(Document(), "add_comment"):
        print("error: python-docx>=1.2.0 required", file=sys.stderr)
        return 2

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.file, out)
    doc = Document(str(out))
    hits = find_hits(doc, args.text)
    if not hits or args.index >= len(hits):
        print("error: not found", file=sys.stderr)
        return 1
    h = hits[args.index]
    runs = runs_covering(h.paragraph, args.text, offset=h.offset)
    if not runs:
        print("error: cannot map runs", file=sys.stderr)
        return 1
    doc.add_comment(runs, text=args.comment, author=args.author, initials=args.initials)
    doc.save(str(out))
    print(f"commented [{args.index}] {h.label} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
