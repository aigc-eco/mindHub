#!/usr/bin/env python3
"""扫描公文稿序号/标点/日期等高频错误。交稿前必跑；禁止模型口检代替。

Usage:
  python lint_gongwen_text.py --input draft.md
  python lint_gongwen_text.py --input draft.md --json
Exit 0 = 无命中；1 = 有错误。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

import lib_gbt9704 as gbt  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Lint gongwen text against GB/T 9704 hard rules")
    ap.add_argument("--input", "-i", required=True, type=Path)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    text = args.input.read_text(encoding="utf-8")
    hits = gbt.lint_text(text)
    if args.json:
        print(json.dumps([h.__dict__ for h in hits], ensure_ascii=False, indent=2))
    else:
        if not hits:
            print("OK no issues")
        else:
            print(f"FAIL {len(hits)} issue(s)")
            for h in hits:
                loc = f"L{h.line_no}" if h.line_no else "L?"
                print(f"  [{h.code}] {loc}: {h.message}")
                if h.excerpt:
                    print(f"         {h.excerpt}")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
