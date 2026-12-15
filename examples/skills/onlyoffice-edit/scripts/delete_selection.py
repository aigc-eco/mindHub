#!/usr/bin/env python3
"""Delete selected text from a .docx (run-aware)."""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_docx import delete_in_paragraph, find_hits  # noqa: E402
from docx import Document  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", required=True)
    ap.add_argument("--text", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--require-unique", action="store_true")
    args = ap.parse_args()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.file, out)
    doc = Document(str(out))
    hits = find_hits(doc, args.text)
    if args.require_unique and len(hits) != 1:
        print(f"error: require-unique but found {len(hits)}", file=sys.stderr)
        return 1
    if not hits:
        print("error: not found", file=sys.stderr)
        return 1

    targets = hits if args.all else [hits[args.index]]
    n = 0
    for h in sorted(targets, key=lambda x: (x.label, -x.offset)):
        if delete_in_paragraph(h.paragraph, args.text, offset=h.offset):
            n += 1
    doc.save(str(out))
    print(f"deleted: {n} -> {out}")
    return 0 if n else 1


if __name__ == "__main__":
    raise SystemExit(main())
