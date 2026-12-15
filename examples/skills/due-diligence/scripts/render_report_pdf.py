#!/usr/bin/env python3
"""Render due-diligence final report PDF (default deliverable).

Typography: references/output-format-pdf.md（商业报告风；全集菜单、子集有则转）.
NOT GB/T Word layout — that is render_report_docx.py.

Usage:
  python render_report_pdf.py --dir /workspace/output/dd/acme
  python render_report_pdf.py --md report.md --out report.pdf
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]

C_H1 = colors.HexColor("#1F4E79")
C_H2 = colors.HexColor("#2E75B6")
C_BODY = colors.HexColor("#222222")
C_MUTED = colors.HexColor("#666666")
C_HEAD_BG = colors.HexColor("#1F4E79")
C_ZEBRA = colors.HexColor("#F5F7FA")
C_BORDER = colors.HexColor("#999999")
SEVERE = {"重大关注", "偏弱"}

RE_COVER_START = re.compile(r"^【封面】\s*$")
RE_COVER_END = re.compile(r"^【/封面】\s*$")
RE_SIGN_START = re.compile(r"^【落款】\s*$")
RE_SIGN_END = re.compile(r"^【/落款】\s*$")
RE_CAPTION = re.compile(r"^表[\d\-]+")
LATIN_PROBE = "0123456789Aa.,/%-"


def _font_has_latin(path: Path) -> bool:
    """Reject pure-CJK fallbacks (e.g. DroidSansFallback) that drop digits."""
    try:
        from fontTools.ttLib import TTCollection, TTFont
    except ImportError:
        # No fontTools: still reject known-bad names.
        low = path.name.lower()
        if "droidsansfallback" in low or "fallbackfull" in low:
            return False
        return True
    try:
        if path.suffix.lower() == ".ttc":
            font = TTCollection(str(path)).fonts[0]
        else:
            font = TTFont(str(path), fontNumber=0)
        cmap = font.getBestCmap() or {}
        return all(ord(ch) in cmap for ch in LATIN_PROBE)
    except Exception:
        low = path.name.lower()
        return "droidsansfallback" not in low


def _find_font() -> tuple[str, str]:
    """Return (regular, bold) registered names. Require Latin+CJK when possible."""
    font_dir = ROOT / "references" / "fonts"
    candidates = [
        (font_dir / "NotoSansSC-Regular.ttf", font_dir / "NotoSansSC-Bold.ttf"),
        (font_dir / "NotoSansSC-Regular.otf", font_dir / "NotoSansSC-Bold.otf"),
        (Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"), None),
        (Path("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"), None),
        (Path("/Library/Fonts/Arial Unicode.ttf"), None),
        (Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf"), None),
        (Path("/System/Library/Fonts/PingFang.ttc"), None),
        # Explicitly listed so Latin-check can SKIP them (never silent-accept).
        (Path("/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"), None),
        (Path("/system/fonts/DroidSansFallback.ttf"), None),
    ]
    for reg, bold in candidates:
        if not reg or not reg.exists():
            continue
        if not _font_has_latin(reg):
            print(
                f"WARN: skip font without Latin glyphs: {reg.name}",
                file=sys.stderr,
            )
            continue
        try:
            pdfmetrics.registerFont(TTFont("DDFont", str(reg)))
            if bold and Path(bold).exists() and _font_has_latin(Path(bold)):
                pdfmetrics.registerFont(TTFont("DDFont-Bold", str(bold)))
            else:
                pdfmetrics.registerFont(TTFont("DDFont-Bold", str(reg)))
            print(f"font: {reg}", file=sys.stderr)
            return "DDFont", "DDFont-Bold"
        except Exception as exc:
            print(f"WARN: cannot register {reg}: {exc}", file=sys.stderr)
            continue

    # Built-in Asian CID fonts ship with reportlab (CJK + Latin digits). Prefer over
    # Helvetica (no CJK) or DroidSansFallback (no Latin).
    try:
        from reportlab.pdfbase.cidfonts import UnicodeCIDFont

        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
        print("font: CID STSong-Light (reportlab built-in)", file=sys.stderr)
        return "STSong-Light", "STSong-Light"
    except Exception as exc:
        print(f"WARN: CID font unavailable: {exc}", file=sys.stderr)

    return "Helvetica", "Helvetica-Bold"


def _escape(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _inline_md(s: str) -> str:
    s = _escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"`(.+?)`", r"<font face='Courier' size='8'>\1</font>", s)
    return s


def _make_styles(font: str, font_bold: str) -> dict:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "DDTitle", parent=base["Title"], fontName=font_bold, fontSize=20,
            textColor=C_H1, alignment=TA_CENTER, spaceBefore=8, spaceAfter=14, leading=26,
        ),
        "h1": ParagraphStyle(
            "DDH1", parent=base["Heading1"], fontName=font_bold, fontSize=13,
            textColor=C_H1, spaceBefore=16, spaceAfter=8, leading=18,
        ),
        "h2": ParagraphStyle(
            "DDH2", parent=base["Heading2"], fontName=font_bold, fontSize=11,
            textColor=C_H2, spaceBefore=11, spaceAfter=5, leading=15,
        ),
        "body": ParagraphStyle(
            "DDBody", parent=base["Normal"], fontName=font, fontSize=10,
            textColor=C_BODY, leading=16, spaceAfter=6, firstLineIndent=20,
            alignment=TA_LEFT,
        ),
        "meta": ParagraphStyle(
            "DDMeta", parent=base["Normal"], fontName=font, fontSize=9.5,
            textColor=C_BODY, leading=14, spaceAfter=3, firstLineIndent=0,
        ),
        "meta_right": ParagraphStyle(
            "DDMetaR", parent=base["Normal"], fontName=font, fontSize=9.5,
            textColor=C_MUTED, leading=14, spaceAfter=4, alignment=TA_RIGHT,
        ),
        "toc_item": ParagraphStyle(
            "DDToc", parent=base["Normal"], fontName=font, fontSize=10,
            textColor=C_BODY, leading=16, spaceAfter=4, leftIndent=12, firstLineIndent=0,
        ),
        "caption": ParagraphStyle(
            "DDCap", parent=base["Normal"], fontName=font_bold, fontSize=9.5,
            textColor=C_BODY, leading=13, spaceBefore=6, spaceAfter=3, firstLineIndent=0,
        ),
        "sign": ParagraphStyle(
            "DDSign", parent=base["Normal"], fontName=font, fontSize=10,
            textColor=C_BODY, leading=16, spaceAfter=4, alignment=TA_RIGHT, firstLineIndent=0,
        ),
        "muted": ParagraphStyle(
            "DDMuted", parent=base["Normal"], fontName=font, fontSize=8,
            textColor=C_MUTED, leading=11, spaceBefore=8, spaceAfter=4,
        ),
        "cell": ParagraphStyle(
            "DDCell", parent=base["Normal"], fontName=font, fontSize=8.5,
            textColor=C_BODY, leading=12,
        ),
        "cell_header": ParagraphStyle(
            "DDCellH", parent=base["Normal"], fontName=font_bold, fontSize=8.5,
            textColor=colors.white, leading=12, alignment=TA_CENTER,
        ),
        "bullet": ParagraphStyle(
            "DDBullet", parent=base["Normal"], fontName=font, fontSize=10,
            textColor=C_BODY, leading=15, spaceAfter=3,
            leftIndent=14, firstLineIndent=-10,
        ),
        "number": ParagraphStyle(
            "DDNumber", parent=base["Normal"], fontName=font, fontSize=10,
            textColor=C_BODY, leading=15, spaceAfter=3,
            leftIndent=20, firstLineIndent=-20,
        ),
    }


def _parse_md_table(lines: list[str]) -> list[list[str]]:
    rows = []
    for line in lines:
        line = line.strip()
        if not line.startswith("|"):
            continue
        if re.match(r"^\|[\s\-:|]+\|$", line):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        rows.append(cells)
    return rows


def _infer_pdf_col_widths(header: list[str], ncols: int, content_w: float) -> list[float]:
    """与 docx 同思路：按表头语义分配，避免宽表等分难看。"""
    heads = [(header[i] if i < len(header) else "").strip() for i in range(ncols)]
    if ncols == 2:
        return [content_w * 0.28, content_w * 0.72]
    if ncols == 3:
        if heads[0] in ("序", "序号", "排序"):
            return [content_w * 0.08, content_w * 0.35, content_w * 0.57]
        return [content_w * 0.26, content_w * 0.27, content_w * 0.47]
    if ncols == 4 and heads[0] in ("序", "序号", "排序"):
        return [content_w * 0.08, content_w * 0.27, content_w * 0.18, content_w * 0.47]
    weights: list[float] = []
    for h in heads:
        if h in ("序", "序号", "排序", "#"):
            weights.append(0.7)
        elif any(k in h for k in ("风险事项", "事项", "股东名称", "名称", "资料", "文件", "说明", "内容", "措施")):
            weights.append(3.6)
        elif any(k in h for k in ("评估", "状态", "性质", "类别", "来源", "风险程度")):
            weights.append(2.0)
        elif any(k in h for k in ("质押", "冻结", "数量")):
            weights.append(2.4)
        elif any(k in h for k in ("比例", "优先级", "严重", "可能", "紧迫", "评分")):
            weights.append(1.4)
        elif re.search(r"(20\d{2}|年度|季度|期间|时点)", h):
            weights.append(1.7)
        elif h in ("项目", "指标", "核查项目", "维度"):
            weights.append(3.0)
        else:
            weights.append(1.6)
    s = sum(weights) or float(ncols)
    return [content_w * w / s for w in weights]


def _table_flowable(rows: list[list[str]], styles: dict, content_w: float) -> Table:
    if not rows:
        return Table([[""]])
    ncols = max(len(r) for r in rows)
    norm = [r + [""] * (ncols - len(r)) for r in rows]
    col_widths = _infer_pdf_col_widths(norm[0], ncols, content_w)
    data = []
    for ri, row in enumerate(norm):
        cells = []
        for raw in row:
            if ri == 0:
                cells.append(Paragraph(_inline_md(raw), styles["cell_header"]))
            elif raw.strip() in SEVERE:
                cells.append(Paragraph(f"<b>{_escape(raw.strip())}</b>", styles["cell"]))
            else:
                cells.append(Paragraph(_inline_md(raw), styles["cell"]))
        data.append(cells)

    t = Table(data, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), C_HEAD_BG),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), styles["cell_header"].fontName),
        ("GRID", (0, 0), (-1, -1), 0.4, C_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if len(norm) > 2:
        for r in range(2, len(norm), 2):
            style_cmds.append(("BACKGROUND", (0, r), (-1, r), C_ZEBRA))
    t.setStyle(TableStyle(style_cmds))
    return t


def _collect_h1_titles(lines: list[str]) -> list[str]:
    titles = []
    for raw in lines:
        if raw.startswith("## "):
            t = raw[3:].strip()
            if t and t != "目录" and not t.startswith("目录"):
                titles.append(t)
    return titles


def _render_cover(cover_lines: list[str], styles: dict, story: list) -> None:
    """Commercial cover: 密级右上、文题居中、要素左齐。子集：有块才调用。"""
    secrecy = ""
    title = ""
    metas: list[str] = []
    for raw in cover_lines:
        s = raw.strip()
        if not s or s.startswith("<!--") or s.startswith("-->"):
            continue
        if s.startswith("密级：") or s.startswith("密级:"):
            secrecy = s
            continue
        if s.startswith("# "):
            title = s[2:].strip()
            continue
        metas.append(s)
    if secrecy:
        story.append(Paragraph(_escape(secrecy), styles["meta_right"]))
    if title:
        story.append(Spacer(1, 6))
        story.append(Paragraph(_inline_md(title), styles["title"]))
        story.append(HRFlowable(width="100%", thickness=1.2, color=C_H1, spaceBefore=0, spaceAfter=10))
    for m in metas:
        story.append(Paragraph(_inline_md(m), styles["meta"]))
    story.append(Spacer(1, 8))


def _render_toc(h1s: list[str], styles: dict, story: list) -> None:
    story.append(Paragraph("目录", styles["h1"]))
    story.append(HRFlowable(width="100%", thickness=0.4, color=C_BORDER, spaceBefore=0, spaceAfter=6))
    if not h1s:
        story.append(Paragraph("（本章节从略）", styles["muted"]))
        return
    for t in h1s:
        story.append(Paragraph(_inline_md(t), styles["toc_item"]))
    story.append(Spacer(1, 6))


def _render_sign(sign_lines: list[str], styles: dict, story: list) -> None:
    story.append(Spacer(1, 16))
    for raw in sign_lines:
        s = raw.strip()
        if s:
            story.append(Paragraph(_inline_md(s), styles["sign"]))


def md_to_story(md: str, styles: dict, content_w: float, risks: dict | None) -> list:
    """全集菜单、子集有则转。见 output-format-pdf.md §0。"""
    del risks
    story: list = []
    lines = md.replace("\r\n", "\n").split("\n")
    h1s = _collect_h1_titles(lines)
    i = 0
    list_buf: list[str] = []
    list_ordered = False

    def flush_list():
        nonlocal list_buf, list_ordered
        if not list_buf:
            return
        if list_ordered:
            for n, item in enumerate(list_buf, 1):
                story.append(Paragraph(f"{n}. {_inline_md(item)}", styles["number"]))
        else:
            for item in list_buf:
                story.append(Paragraph(f"· {_inline_md(item)}", styles["bullet"]))
        list_buf = []
        list_ordered = False

    while i < len(lines):
        raw = lines[i].rstrip()
        strip = raw.strip()

        # —— 封面子集 ——
        if RE_COVER_START.match(strip):
            flush_list()
            block: list[str] = []
            i += 1
            while i < len(lines) and not RE_COVER_END.match(lines[i].strip()):
                block.append(lines[i].rstrip())
                i += 1
            if i < len(lines):
                i += 1  # skip end marker
            _render_cover(block, styles, story)
            continue

        # —— 落款子集 ——
        if RE_SIGN_START.match(strip):
            flush_list()
            block = []
            i += 1
            while i < len(lines) and not RE_SIGN_END.match(lines[i].strip()):
                block.append(lines[i].rstrip())
                i += 1
            if i < len(lines):
                i += 1
            _render_sign(block, styles, story)
            continue

        if strip == "---":
            flush_list()
            story.append(HRFlowable(width="100%", thickness=0.6, color=C_H1, spaceBefore=8, spaceAfter=10))
            i += 1
            continue

        if raw.startswith("# "):
            flush_list()
            # 封面外的一级标题（少见）；封面内 # 已在封面处理
            story.append(Paragraph(_inline_md(raw[2:].strip()), styles["title"]))
            story.append(HRFlowable(width="100%", thickness=1.2, color=C_H1, spaceBefore=0, spaceAfter=10))
            i += 1
            continue

        if raw.startswith("## "):
            flush_list()
            title = raw[3:].strip()
            if title == "目录" or title.startswith("目录"):
                _render_toc(h1s, styles, story)
            else:
                story.append(Paragraph(_inline_md(title), styles["h1"]))
                story.append(HRFlowable(width="100%", thickness=0.4, color=C_BORDER, spaceBefore=0, spaceAfter=6))
            i += 1
            continue

        if raw.startswith("### "):
            flush_list()
            story.append(Paragraph(_inline_md(raw[4:].strip()), styles["h2"]))
            i += 1
            continue

        if strip.startswith("|"):
            flush_list()
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i])
                i += 1
            rows = _parse_md_table(block)
            if rows:
                story.append(Spacer(1, 2))
                story.append(_table_flowable(rows, styles, content_w))
                story.append(Spacer(1, 8))
            continue

        # 空行不打断编号列表（与 docx 一致；避免全变成 1.）
        if not strip:
            i += 1
            continue
        if strip.startswith("<!--"):
            i += 1
            continue

        m_num = re.match(r"^(\d+)\.\s+(.*)$", strip)
        m_bul = re.match(r"^[-*]\s+(.*)$", strip)
        if m_num:
            if list_buf and not list_ordered:
                flush_list()
            list_ordered = True
            list_buf.append(m_num.group(2))
            i += 1
            continue
        if m_bul:
            if list_buf and list_ordered:
                flush_list()
            list_ordered = False
            list_buf.append(m_bul.group(1))
            i += 1
            continue

        flush_list()
        if RE_CAPTION.match(strip):
            story.append(Paragraph(_inline_md(strip), styles["caption"]))
        else:
            story.append(Paragraph(_inline_md(strip), styles["body"]))
        i += 1

    flush_list()
    return story


def _header_footer(canvas, doc, subject: str, font: str):
    canvas.saveState()
    canvas.setFont(font, 8)
    canvas.setFillColor(C_MUTED)
    w, h = A4
    canvas.drawString(18 * mm, h - 12 * mm, "内部资料")
    canvas.drawRightString(w - 18 * mm, h - 12 * mm, f"{subject} · 尽职调查报告")
    canvas.setStrokeColor(C_BORDER)
    canvas.setLineWidth(0.4)
    canvas.line(18 * mm, h - 14 * mm, w - 18 * mm, h - 14 * mm)
    canvas.line(18 * mm, 15 * mm, w - 18 * mm, 15 * mm)
    canvas.drawCentredString(w / 2, 10 * mm, f"商业尽调参考稿 · 非审计/非法律意见    —  {doc.page}  —")
    canvas.restoreState()


def _title_from_md(md: str) -> str:
    m = re.search(r"^#\s+(.+)$", md, re.M)
    if m:
        return m.group(1).strip()
    return "尽职调查报告"


def _subject_from_inputs(md: str, risks: dict | None) -> str:
    if risks and isinstance(risks.get("subject"), dict):
        subj = risks["subject"]
        for key in ("short_name", "shortName", "abbr", "ticker_name"):
            v = (subj.get(key) or "").strip()
            if v:
                return v[:16]
    m = re.search(r"证券简称[：:]\s*([^\s，,）)]+)", md)
    if m:
        return m.group(1)[:16]
    if risks and isinstance(risks.get("subject"), dict):
        name = (risks["subject"].get("name") or "").strip()
        if name:
            short = re.sub(
                r"(股份有限公司|有限责任公司|有限公司|集团|公司)$",
                "",
                name,
            ).strip()
            return (short or name)[:10]
    return "尽调报告"


def render(md_path: Path, out_path: Path, risks_path: Path | None = None) -> None:
    font, font_bold = _find_font()
    if font == "Helvetica":
        print(
            "WARN: no CJK+Latin font found; Chinese may render as boxes.\n"
            "      → python scripts/install_deps.py --yes --fonts && python scripts/check_env.py",
            file=sys.stderr,
        )

    styles = _make_styles(font, font_bold)
    risks = None
    if risks_path and risks_path.exists():
        risks = json.loads(risks_path.read_text(encoding="utf-8"))

    md = md_path.read_text(encoding="utf-8")
    subject = _subject_from_inputs(md, risks)
    doc_title = _title_from_md(md)
    margin = 18 * mm
    content_w = A4[0] - 2 * margin

    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=20 * mm,
        bottomMargin=18 * mm,
        title=doc_title,
        author="",
    )
    story = md_to_story(md, styles, content_w, risks)

    def _hf(c, d):
        _header_footer(c, d, subject, font)

    doc.build(story, onFirstPage=_hf, onLaterPages=_hf)
    print(f"OK {out_path}")


def main() -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from artifact_paths import default_out_beside, resolve

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dir", type=Path, help="DD output directory")
    ap.add_argument("--md", type=Path, help="Report markdown path")
    ap.add_argument("--out", type=Path, help="Output PDF path")
    ap.add_argument("--risks", type=Path, help="Optional risks json")
    args = ap.parse_args()

    if args.dir:
        md = args.md or resolve(args.dir, "report_md")
        if md is None:
            print(f"missing report md in {args.dir}", file=sys.stderr)
            return 1
        out = args.out or default_out_beside(md, ".pdf")
        risks = args.risks or resolve(args.dir, "risks")
    else:
        if not args.md:
            print("provide --dir or --md", file=sys.stderr)
            return 2
        md = args.md
        out = args.out or default_out_beside(md, ".pdf")
        risks = args.risks

    if not md.exists():
        print(f"missing {md}", file=sys.stderr)
        return 1
    risks_ok = risks if risks and Path(risks).exists() else None
    render(md, out, risks_ok)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
