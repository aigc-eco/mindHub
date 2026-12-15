#!/usr/bin/env python3
"""Markdown → GB/T 9704 口径 Word（onlyoffice-edit 独立脚本）。调研/报告默认 --style none；公文可红头/白头。禁止模型手写排版。

版头三态（不是凡事都红头）：
  - hongtou：正式套红发文（红标志 + 红线）
  - baitou：白头（黑标志 + 黑线，送审/内部常见）
  - none：无版头，只排正文（底稿、只要正文时）

判定：【版头】里写「版式：红头|白头|无」；有【版头】未写版式→红头；
无【版头】→默认无版头（不自动伪造红头）。可用 --style 覆盖。

Usage:
  python render_gbt_docx.py -i draft.md -o out.docx
  python render_gbt_docx.py -i draft.md -o out.docx --style baitou
  python render_gbt_docx.py -i draft.md -o out.docx --style none
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt

_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

import lib_gbt9704 as gbt  # noqa: E402


def _guess_title(body_lines: list[str]) -> tuple[str | None, list[str]]:
    lines = list(body_lines)
    i = 0
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i >= len(lines):
        return None, lines
    st = lines[i].strip()
    m = gbt.RE_MD_H1.match(st)
    if m:
        return m.group(1).strip(), lines[:i] + lines[i + 1 :]
    kind, _ = gbt.classify_body_line(st)
    if kind == "title":
        return st[2:].strip() if st.startswith("# ") else st, lines[:i] + lines[i + 1 :]
    if kind == "body" and len(st) <= 40 and not st.endswith("："):
        return st, lines[:i] + lines[i + 1 :]
    return None, lines


def _parse_sign(sign_lines: list[str]) -> tuple[str, str]:
    org, date = "", ""
    for raw in sign_lines:
        s = raw.strip()
        if not s:
            continue
        if gbt.RE_DATE.match(s) or gbt.parse_wenshu_date(s):
            date = gbt.parse_wenshu_date(s) or s
        elif re.match(r"^\d{4}[./-]", s):
            date = s
        else:
            org = s if not org else org
    return org, date


def _resolve_banotou(
    meta_lines: list[str],
    sign_org: str,
    *,
    kind_hint: str = "file",
    style_override: str | None = None,
) -> gbt.BanotouFields | None:
    """返回版头字段；style=none 或无【版头】且未强制 style 时返回 None（不画版头）。"""
    has_meta = any(ln.strip() for ln in meta_lines)
    if not has_meta and not style_override:
        return None
    if not has_meta and style_override == "none":
        return None

    if has_meta:
        fields = gbt.parse_banotou(meta_lines)
        if not fields.agency_mark:
            syn = gbt.synthesize_banotou(org_from_sign=sign_org, kind=fields.kind or kind_hint)
            fields.agency_mark = syn.agency_mark
        if not fields.doc_number:
            fields.doc_number = "{文号待补}"
    else:
        fields = gbt.synthesize_banotou(org_from_sign=sign_org, kind=kind_hint, style=style_override or "hongtou")

    if style_override:
        fields.style = gbt._norm_banotou_style(style_override)
    if fields.style == "none":
        return None
    return fields


def render(
    md_path: Path,
    out_path: Path,
    *,
    fallback_fonts: bool = False,
    style: str | None = None,
    kind_hint: str = "file",
    seal_placeholder: bool = False,
) -> None:
    fonts = gbt.resolve_fonts(prefer_gb=not fallback_fonts)
    raw = md_path.read_text(encoding="utf-8")
    raw = gbt.normalize_text(raw)
    blocks = gbt.split_gongwen_blocks(raw)
    title, body_lines = _guess_title(blocks["body"])
    org, date = _parse_sign(blocks["sign"])

    hint = kind_hint
    probe = f"{title or ''}{md_path.name}"
    if hint == "file" and ("纪要" in probe or "jiyao" in md_path.name.lower()):
        hint = "jiyao"

    banotou = _resolve_banotou(blocks["meta"], org, kind_hint=hint, style_override=style)
    has_banotou = banotou is not None

    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.size = Pt(gbt.SZ_SAN)
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), fonts["fang"])

    sec0 = doc.sections[0]
    gbt.apply_page_margins(sec0)
    gbt.clear_header(sec0)
    # 有套红/白头版头时：首页不显示页码
    gbt.set_gongwen_footer(
        sec0,
        fonts,
        show=True,
        start_at=1,
        different_first_page=has_banotou,
        odd_even=True,
        doc=doc,
    )

    if banotou is not None:
        gbt.add_banotou(doc, fonts, banotou)
        print(
            f"banotou: style={banotou.style} mark={banotou.agency_mark!r} "
            f"no={banotou.doc_number!r} issuer={banotou.issuer!r} kind={banotou.kind}"
        )
    else:
        print("banotou: none（仅正文；正式发文请加【版头】或 --style hongtou/baitou）")

    if title:
        gbt.add_title(doc, title, fonts)

    pending_caption: str | None = None
    attach_buf: list[str] = []
    i = 0
    lines = body_lines
    main_to_done = False

    def flush_attach() -> None:
        nonlocal attach_buf
        if attach_buf:
            gbt.add_attach_block(doc, attach_buf, fonts)
            attach_buf = []

    while i < len(lines):
        raw_ln = lines[i].rstrip()
        strip = raw_ln.strip()
        kind, payload = gbt.classify_body_line(strip)

        if kind == "empty" or kind == "skip":
            # 空行不打断附件续行采集
            i += 1
            continue

        if strip.startswith("|"):
            flush_attach()
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i])
                i += 1
            rows = gbt.parse_md_table(block)
            gbt.add_table(doc, rows, fonts, caption=pending_caption)
            pending_caption = None
            continue

        if kind == "caption":
            flush_attach()
            pending_caption = payload
            i += 1
            continue

        if kind == "title":
            flush_attach()
            gbt.add_title(doc, payload, fonts)
            i += 1
            continue

        if kind == "main_to" and not main_to_done:
            flush_attach()
            gbt.add_main_to(doc, payload, fonts)
            main_to_done = True
            i += 1
            continue

        if kind == "attach":
            attach_buf.append(payload)
            i += 1
            # 续行：紧随的「2. xxx」或「附件：2. xxx」并入附件块
            while i < len(lines):
                nxt = lines[i].strip()
                if not nxt:
                    i += 1
                    continue
                if nxt.startswith("附件：") or nxt.startswith("附件:"):
                    attach_buf.append(re.sub(r"^附件[:：]\s*", "", nxt))
                    i += 1
                    continue
                if re.match(r"^\d+[.\．]\s+", nxt):
                    attach_buf.append(nxt)
                    i += 1
                    continue
                break
            flush_attach()
            continue

        if kind == "l1":
            flush_attach()
            gbt.add_l1(doc, payload, fonts)
            i += 1
            continue

        if kind == "l2":
            flush_attach()
            gbt.add_l2(doc, payload, fonts)
            i += 1
            continue

        if kind in ("l3", "l4", "body"):
            flush_attach()
            gbt.add_body_or_l3(doc, payload, fonts)
            i += 1
            continue

        flush_attach()
        gbt.add_body_or_l3(doc, strip, fonts)
        i += 1

    flush_attach()

    if org or date:
        gbt.add_signoff(
            doc,
            org,
            date or "{成文日期待补}",
            fonts,
            seal_placeholder=seal_placeholder,
        )

    for ln in blocks["note"]:
        s = ln.strip()
        if s:
            gbt.add_note(doc, s, fonts)

    if blocks["banji"]:
        gbt.add_banji_lines(doc, blocks["banji"], fonts)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    leak = _markdown_leak_in_docx(out_path)
    if leak:
        out_path.unlink(missing_ok=True)
        raise ValueError(f"docx quality gate failed (markdown leaked): {leak}")
    print(f"OK {out_path}")
    print(f"fonts: title={fonts['xiaobiao']} body={fonts['fang']} l1={fonts['hei']} l2={fonts['kai']}")
    print(
        f"structure: banotou={'yes' if has_banotou else 'no'} "
        f"title={bool(title)} sign={bool(org or date)} note={bool(blocks['note'])}"
    )


def _markdown_leak_in_docx(path: Path) -> str | None:
    """docx 正文不得残留 Markdown 标记。"""
    d = Document(str(path))
    chunks: list[str] = []
    for p in d.paragraphs:
        if p.text and p.text.strip():
            chunks.append(p.text)
    for table in d.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text and cell.text.strip():
                    chunks.append(cell.text)
    for t in chunks:
        if "**" in t or "__" in t or "`" in t or re.search(r"(?m)^#{1,6}\s", t):
            return t.strip().replace("\n", " ")[:80]
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Render Markdown to GB/T 9704 docx (onlyoffice-edit)")
    ap.add_argument("--input", "-i", required=True, type=Path)
    ap.add_argument("--output", "-o", required=True, type=Path)
    ap.add_argument("--fallback-fonts", action="store_true", help="用华文仿宋/楷体等兜底名")
    ap.add_argument(
        "--style",
        choices=("hongtou", "baitou", "none", "红头", "白头", "无"),
        default=None,
        help="覆盖版头样式：红头/白头/无（默认看【版头】；无【版头】则无版头）",
    )
    ap.add_argument("--no-hongtou", action="store_true", help="同 --style none（兼容旧参数）")
    ap.add_argument(
        "--kind",
        choices=("file", "jiyao"),
        default="file",
        help="合成版头时：file=××文件 / jiyao=会议纪要",
    )
    ap.add_argument(
        "--seal-placeholder",
        action="store_true",
        help="落款加「（印章）」文字占位（不画假章）",
    )
    args = ap.parse_args()
    if not args.input.exists():
        print(f"FAIL missing input: {args.input}", file=sys.stderr)
        return 1
    style = args.style
    if args.no_hongtou:
        style = "none"
    try:
        render(
            args.input,
            args.output,
            fallback_fonts=args.fallback_fonts,
            style=style,
            kind_hint=args.kind,
            seal_placeholder=args.seal_placeholder,
        )
    except ValueError as e:
        print(f"FAIL {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
