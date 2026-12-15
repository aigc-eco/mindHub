#!/usr/bin/env python3
"""Find / replace cell text in .xlsx (openpyxl)."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

try:
    from openpyxl import load_workbook
except ImportError:
    print("error: openpyxl required (see requirements.txt)", file=sys.stderr)
    raise SystemExit(2)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file", required=True)
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", default=None, help="If omitted, find-only")
    ap.add_argument("--out", default=None)
    ap.add_argument("--sheet", default=None, help="Sheet name (default: all)")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    wb = load_workbook(args.file)
    sheets = [wb[args.sheet]] if args.sheet else wb.worksheets
    hits = []
    for ws in sheets:
        for row in ws.iter_rows():
            for cell in row:
                val = cell.value
                if isinstance(val, str) and args.old in val:
                    hits.append(
                        {
                            "sheet": ws.title,
                            "coord": cell.coordinate,
                            "value": val,
                        }
                    )

    if args.new is None or args.dry_run:
        if args.json:
            print(json.dumps({"count": len(hits), "hits": hits}, ensure_ascii=False, indent=2))
        else:
            print(f"hits: {len(hits)}")
            for i, h in enumerate(hits):
                print(f"[{i}] {h['sheet']}!{h['coord']}: {h['value']!r}")
        if args.new is None:
            return 0 if hits else 1
        if args.dry_run:
            print(f"dry-run: would replace {len(hits) if args.all else min(1, len(hits))}")
            return 0

    if not args.out:
        print("error: --out required for replace", file=sys.stderr)
        return 2
    if not hits:
        print("error: not found", file=sys.stderr)
        return 1

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.file, out)
    wb = load_workbook(str(out))
    n = 0
    for h in hits:
        ws = wb[h["sheet"]]
        cell = ws[h["coord"]]
        if isinstance(cell.value, str) and args.old in cell.value:
            cell.value = cell.value.replace(args.old, args.new) if args.all else cell.value.replace(args.old, args.new, 1)
            n += 1
            if not args.all:
                break
    wb.save(str(out))
    print(f"replaced cells: {n} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
