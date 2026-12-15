#!/usr/bin/env python3
"""Apply a paragraph style to the paragraph containing selected text (or by heading index)."""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_docx import find_hits  # noqa: E402
from docx import Document  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--style", required=True, help='e.g. "Heading 1", "Normal"')
    ap.add_argument("--text", default=None, help="Locate paragraph by selected text")
    ap.add_argument("--index", type=int, default=0, help="Hit index when using --text")
    ap.add_argument("--paragraph-index", type=int, default=None, help="Body paragraph index")
    args = ap.parse_args()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.file, out)
    doc = Document(str(out))

    if args.paragraph_index is not None:
        if args.paragraph_index < 0 or args.paragraph_index >= len(doc.paragraphs):
            print("error: paragraph-index out of range", file=sys.stderr)
            return 1
        para = doc.paragraphs[args.paragraph_index]
    elif args.text:
        hits = find_hits(doc, args.text)
        if not hits or args.index >= len(hits):
            print("error: text not found", file=sys.stderr)
            return 1
        para = hits[args.index].paragraph
    else:
        print("error: need --text or --paragraph-index", file=sys.stderr)
        return 2

    try:
        para.style = args.style
    except Exception as e:
        print(f"error: cannot apply style {args.style!r}: {e}", file=sys.stderr)
        return 1
    doc.save(str(out))
    print(f"style={args.style!r} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
