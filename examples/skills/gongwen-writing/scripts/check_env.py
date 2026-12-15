#!/usr/bin/env python3
"""Check packages for gongwen-writing skill.

Exit 0 = ready; 1 = missing hard deps.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PACKAGES = [
    ("docx", "python-docx", "Word 渲染 render_gongwen_docx.py"),
]

WORD_NAMES = [
    "仿宋_GB2312 / 华文仿宋",
    "楷体_GB2312 / 华文楷体",
    "黑体",
    "华文中宋（或小标宋）",
    "宋体",
]


def main() -> int:
    print(f"skill root: {ROOT}")
    hard_fail = False

    print("\n== Python packages ==")
    for mod, pip_name, why in PACKAGES:
        try:
            m = importlib.import_module(mod)
            ver = getattr(m, "__version__", "?")
            print(f"  OK  {pip_name:14} ({mod} {ver}) — {why}")
        except ImportError:
            print(f"  MISSING {pip_name:14} — {why}")
            print(f"         → pip install -r {ROOT / 'requirements.txt'}")
            hard_fail = True

    print("\n== Word 字体名（打开端 / OnlyOffice）==")
    print("  docx 只写入字体名，不内嵌。请确认打开端有：")
    for n in WORD_NAMES:
        print(f"    · {n}")
    print("  OnlyOffice：见仓库 deploy/onlyoffice/fonts/README.md")
    print("  缺 GB2312 名时：render_gongwen_docx.py --fallback-fonts")

    print()
    if hard_fail:
        print("RESULT: FAIL — 先安装 requirements.txt")
        return 1
    print("RESULT: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
