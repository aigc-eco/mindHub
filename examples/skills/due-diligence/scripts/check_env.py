#!/usr/bin/env python3
"""Check Python packages + PDF fonts for due-diligence skill.

Exit 0 = ready for render; exit 1 = missing hard deps; exit 2 = soft warn (PDF fonts).
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "references" / "fonts"

PACKAGES = [
    ("docx", "python-docx", "Word 渲染 / --docx 校验"),
    ("reportlab", "reportlab", "PDF 渲染"),
    ("yaml", "PyYAML", "calc_ratios --weights-profile"),
]

PDF_CANDIDATES = [
    FONTS / "NotoSansSC-Regular.otf",
    Path("/Library/Fonts/Arial Unicode.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf"),
    Path("/System/Library/Fonts/PingFang.ttc"),
    Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
    Path("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"),
]
LATIN_PROBE = "0123456789Aa"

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
    soft_fail = False

    print("\n== Python packages ==")
    for mod, pip_name, why in PACKAGES:
        try:
            m = importlib.import_module(mod)
            ver = getattr(m, "__version__", getattr(m, "Version", "?"))
            print(f"  OK  {pip_name:14} ({mod} {ver}) — {why}")
            if pip_name == "python-docx":
                # 1.2+ 才有 Document.add_comment；与 requirements.txt 对齐
                parts = str(ver).split(".")
                minor = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else -1
                from docx import Document as _Doc

                if minor < 2 or not hasattr(_Doc(), "add_comment"):
                    print("  FAIL python-docx 需 >=1.2.0（当前无 add_comment，无法插批注）")
                    print(f"         → pip install -U 'python-docx>=1.2.0,<2'")
                    hard_fail = True
        except ImportError:
            print(f"  MISSING {pip_name:14} — {why}")
            print(f"         → python {ROOT / 'scripts' / 'install_deps.py'} --yes --packages")
            print(f"            (or: pip install -r {ROOT / 'requirements.txt'})")
            hard_fail = True

    print("\n== PDF font CJK+Latin (render_report_pdf) ==")
    found = None
    for p in PDF_CANDIDATES:
        if not p.exists():
            continue
        ok_latin = True
        try:
            from fontTools.ttLib import TTCollection, TTFont
            font = TTCollection(str(p)).fonts[0] if p.suffix.lower() == ".ttc" else TTFont(str(p), fontNumber=0)
            cmap = font.getBestCmap() or {}
            ok_latin = all(ord(c) in cmap for c in LATIN_PROBE)
        except Exception:
            if "droidsansfallback" in p.name.lower():
                ok_latin = False
        if not ok_latin:
            print(f"  SKIP {p} — 缺 Latin（数字会丢，类 DroidSansFallback）")
            continue
        found = p
        break
    if found:
        print(f"  OK  {found} (CJK+Latin)")
    else:
        print("  MISSING — 需含中文+数字的字体（禁止纯 CJK fallback）")
        print(f"         → python {ROOT / 'scripts' / 'install_deps.py'} --yes --fonts")
        soft_fail = True

    print("\n== Word 字体名（打开端机器 / OnlyOffice 需具备）==")
    print("  docx 只写入字体名，不内嵌。请确认打开端有：")
    for n in WORD_NAMES:
        print(f"    · {n}")
    print("  OnlyOffice：见仓库 deploy/onlyoffice/fonts/README.md")

    print()
    if hard_fail:
        print("RESULT: FAIL — 先安装 requirements.txt")
        return 1
    if soft_fail:
        print("RESULT: WARN — 包已齐，PDF 字体未就绪（可先出 Word）")
        return 2
    print("RESULT: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
