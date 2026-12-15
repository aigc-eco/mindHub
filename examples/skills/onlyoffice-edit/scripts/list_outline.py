#!/usr/bin/env python3
"""List heading outline of a .docx."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib_docx import list_outline  # noqa: E402
from docx import Document  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    items = list_outline(Document(args.file))
    if args.json:
        print(json.dumps(items, ensure_ascii=False, indent=2))
    else:
        print(f"headings: {len(items)}")
        for it in items:
            print(f"  [{it['index']}] {it['style']}: {it['text'][:80]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
