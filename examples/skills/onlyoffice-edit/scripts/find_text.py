#!/usr/bin/env python3
"""Find occurrences of selected text in a .docx (body + tables)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_docx import find_hits  # noqa: E402
from docx import Document  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", required=True)
    ap.add_argument("--text", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if not args.text.strip():
        print("error: --text is empty", file=sys.stderr)
        return 2

    hits = find_hits(Document(args.file), args.text)
    payload = {
        "count": len(hits),
        "hits": [
            {"index": i, "label": h.label, "offset": h.offset, "preview": h.preview}
            for i, h in enumerate(hits)
        ],
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"hits: {len(hits)}")
        for i, h in enumerate(hits):
            print(f"[{i}] {h.label} @{h.offset}: …{h.preview}…")
    return 0 if hits else 1


if __name__ == "__main__":
    raise SystemExit(main())
