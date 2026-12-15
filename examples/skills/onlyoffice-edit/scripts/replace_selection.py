#!/usr/bin/env python3
"""Replace selected text in a .docx (run-aware). Supports nth hit, all, dry-run, require-unique."""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_docx import find_hits, replace_in_paragraph  # noqa: E402
from docx import Document  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", required=True)
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--out", help="Output path (required unless --dry-run)")
    ap.add_argument("--index", type=int, default=None, help="0-based hit index from find_text")
    ap.add_argument("--all", action="store_true", help="Replace every occurrence")
    ap.add_argument("--require-unique", action="store_true", help="Fail if hit count != 1")
    ap.add_argument("--dry-run", action="store_true", help="Only report what would change")
    ap.add_argument("--label", default=None, help="Optional paragraph label filter (substring)")
    args = ap.parse_args()

    if not args.old:
        print("error: --old is empty", file=sys.stderr)
        return 2
    if not args.dry_run and not args.out:
        print("error: --out is required unless --dry-run", file=sys.stderr)
        return 2

    doc = Document(args.file)
    hits = find_hits(doc, args.old)
    if args.label:
        hits = [h for h in hits if args.label in h.label]

    if args.require_unique and len(hits) != 1:
        print(f"error: require-unique but found {len(hits)} hit(s)", file=sys.stderr)
        for i, h in enumerate(hits):
            print(f"  [{i}] {h.label} @{h.offset}: {h.preview}", file=sys.stderr)
        return 1
    if not hits:
        print("error: selected text not found", file=sys.stderr)
        return 1

    if args.all:
        targets = list(enumerate(hits))
    elif args.index is not None:
        if args.index < 0 or args.index >= len(hits):
            print(f"error: --index {args.index} out of range (0..{len(hits)-1})", file=sys.stderr)
            return 1
        targets = [(args.index, hits[args.index])]
    else:
        targets = [(0, hits[0])]

    if args.dry_run:
        print(f"dry-run: would replace {len(targets)} occurrence(s)")
        for i, h in targets:
            print(f"  [{i}] {h.label} @{h.offset}: {h.preview!r} -> new len={len(args.new)}")
        return 0

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    src = Path(args.file)
    if src.resolve() != out.resolve():
        shutil.copy2(src, out)
        doc = Document(str(out))
        hits = find_hits(doc, args.old)
        if args.label:
            hits = [h for h in hits if args.label in h.label]
        if args.all:
            targets = list(enumerate(hits))
        elif args.index is not None:
            targets = [(args.index, hits[args.index])]
        else:
            targets = [(0, hits[0])]

    # Replace from the end so earlier offsets stay valid within the same paragraph.
    # Across paragraphs, each hit is independent; still reverse for safety on --all.
    count = 0
    for _i, h in sorted(targets, key=lambda t: (t[1].label, -t[1].offset)):
        if replace_in_paragraph(h.paragraph, args.old, args.new, offset=h.offset):
            count += 1
        else:
            print(f"error: failed at {h.label} @{h.offset}", file=sys.stderr)
            return 1

    doc.save(str(out))
    print(f"replaced: {count} occurrence(s) -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
