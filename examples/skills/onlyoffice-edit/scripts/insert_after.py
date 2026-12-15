#!/usr/bin/env python3
"""Insert text immediately after a selected occurrence (same paragraph)."""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_docx import find_hits, insert_after_in_paragraph  # noqa: E402
from docx import Document  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", required=True)
    ap.add_argument("--after", required=True, help="Selected anchor text")
    ap.add_argument("--insert", required=True, help="Text to insert after anchor")
    ap.add_argument("--out", required=True)
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--as-new-paragraph", action="store_true",
                    help="Insert a new paragraph after the one containing the anchor")
    args = ap.parse_args()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.file, out)
    doc = Document(str(out))
    hits = find_hits(doc, args.after)
    if not hits:
        print("error: anchor not found", file=sys.stderr)
        return 1
    if args.index < 0 or args.index >= len(hits):
        print("error: index out of range", file=sys.stderr)
        return 1
    h = hits[args.index]

    if args.as_new_paragraph:
        # Only works reliably for body paragraphs via insert_paragraph_before on next sibling.
        # Simpler approach: append after current paragraph in body by cloning style.
        new_p = h.paragraph.insert_paragraph_before(args.insert)
        # insert_paragraph_before puts BEFORE; move content by swapping with a following insert.
        # python-docx has no insert_after; emulate: insert before next, or add after via XML.
        # Cleaner: insert_paragraph_before on the NEXT paragraph if any.
        # Undo the accidental before-insert: set new_p to empty and put text on a true after.
        # Actually: insert_paragraph_before(anchor) creates BEFORE anchor. We want AFTER.
        # Delete the wrongly placed para text and use XML addnext.
        new_p.text = ""
        # Remove empty paragraph we just added
        new_p._element.getparent().remove(new_p._element)
        from docx.oxml import OxmlElement
        from docx.text.paragraph import Paragraph as P

        new_el = OxmlElement("w:p")
        h.paragraph._element.addnext(new_el)
        created = P(new_el, h.paragraph._parent)
        created.add_run(args.insert)
        if h.paragraph.style is not None:
            try:
                created.style = h.paragraph.style
            except Exception:
                pass
    else:
        if not insert_after_in_paragraph(h.paragraph, args.after, args.insert, offset=h.offset):
            print("error: insert failed", file=sys.stderr)
            return 1

    doc.save(str(out))
    print(f"inserted after [{args.index}] {h.label} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
