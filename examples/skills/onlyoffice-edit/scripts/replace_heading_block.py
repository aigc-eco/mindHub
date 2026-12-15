#!/usr/bin/env python3
"""Replace all body text under a heading (keeps the heading paragraph)."""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_docx import heading_block_range  # noqa: E402
from docx import Document  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", required=True)
    ap.add_argument("--heading", required=True, help="Exact heading paragraph text")
    ap.add_argument("--new", required=True, help="New body text (use \\n for paragraphs)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.file, out)
    doc = Document(str(out))
    rng = heading_block_range(doc, args.heading)
    if rng is None:
        print("error: heading not found", file=sys.stderr)
        return 1
    start, end = rng
    # Delete paragraphs (start+1 .. end-1) from the end
    body = doc.paragraphs
    for i in range(end - 1, start, -1):
        el = body[i]._element
        el.getparent().remove(el)

    # Refresh paragraphs after deletion
    heading = doc.paragraphs[start]
    parts = args.new.replace("\\n", "\n").split("\n")
    # Insert after heading using addnext
    from docx.oxml import OxmlElement
    from docx.text.paragraph import Paragraph as P

    anchor = heading._element
    for part in reversed(parts):
        if part == "" and len(parts) == 1:
            continue
        new_el = OxmlElement("w:p")
        anchor.addnext(new_el)
        p = P(new_el, heading._parent)
        if part:
            p.add_run(part)

    doc.save(str(out))
    print(f"replaced block under heading[{start}] -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
