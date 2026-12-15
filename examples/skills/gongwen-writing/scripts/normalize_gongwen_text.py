#!/usr/bin/env python3
"""自动纠正可机械修复的序号/冒号错误（（一）、→（一）；1、→1. 等）。

Usage:
  python normalize_gongwen_text.py --input draft.md --output draft.norm.md
  python normalize_gongwen_text.py --input draft.md --inplace
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

import lib_gbt9704 as gbt  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Normalize gongwen serial marks / colons")
    ap.add_argument("--input", "-i", required=True, type=Path)
    ap.add_argument("--output", "-o", type=Path)
    ap.add_argument("--inplace", action="store_true")
    args = ap.parse_args()
    if not args.inplace and not args.output:
        print("FAIL need --output or --inplace", file=sys.stderr)
        return 1
    raw = args.input.read_text(encoding="utf-8")
    out = gbt.normalize_text(raw)
    dest = args.input if args.inplace else args.output
    assert dest is not None
    dest.write_text(out, encoding="utf-8")
    print(f"OK {dest}")
    if raw != out:
        print("changed: yes")
    else:
        print("changed: no")
    return 0


if __name__ == "__main__":
    sys.exit(main())
