#!/usr/bin/env python3
"""Render DD Word per GB/T 9704-2012 口径（references/output-format-gbt9704.md）.

体例：封面（只几栏一页）→ 目录 → 正文自然连排；默认无落款；表题；固定行距 28 磅。

Usage:
  python render_report_docx.py --dir /path/to/dd_output
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

SZ_ER = 22
SZ_SAN = 16
SZ_XIAOSI = 12
SZ_SI = 14
LINE = Pt(28)
INDENT_2CHARS = Pt(32)
SP_LINE = 28.0
SP_HALF = 14.0

C_BLACK = RGBColor(0x00, 0x00, 0x00)
C_MUTED = RGBColor(0x66, 0x66, 0x66)
SEVERE = {"重大关注", "偏弱", "较高风险"}
# 正文允许保留加粗的语义词（通用集，非逐条特判）
EMPHASIS_KEEP = ("重大关注", "较高风险", "一票否决", "不能替代", "不能")

RE_CAPTION = re.compile(r"^表[\d一二三四五六七八九十附]+[-－—]\d+\s*.+")
# 纯数字/金额/比率 —— 禁止残留 **加粗**
RE_NUMERIC_BOLD = re.compile(
    r"\*\*("
    r"[-+]?\d{1,3}(?:,\d{3})*(?:\.\d+)?%?"
    r"|[-+]?\d+(?:\.\d+)?(?:%|x|倍|万元|亿元|万股|股)?"
    r"|约?\s*[-+]?\d[\d,.]*(?:\.\d+)?(?:%|x|倍|万元|亿元)?"
    r")\*\*"
)
RE_H1 = re.compile(r"^##\s+(.+)$")
RE_COVER_START = re.compile(r"^【封面】\s*$")
RE_COVER_END = re.compile(r"^【/封面】\s*$")
RE_SIGN_START = re.compile(r"^【落款】\s*$")
RE_SIGN_END = re.compile(r"^【/落款】\s*$")


def _rfonts(run, east_asia: str, ascii_font: str = "Times New Roman"):
    run.font.name = ascii_font
    r = run._element.get_or_add_rPr()
    rFonts = r.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        r.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), ascii_font)
    rFonts.set(qn("w:hAnsi"), ascii_font)
    rFonts.set(qn("w:eastAsia"), east_asia)
    rFonts.set(qn("w:cs"), ascii_font)


def _font(run, size_pt: float, east_asia: str, *, bold=False, color=None):
    run.bold = bold
    run.font.size = Pt(size_pt)
    run.font.color.rgb = color if color is not None else C_BLACK
    _rfonts(run, east_asia)


def _pfmt(
    p,
    *,
    first_indent=None,
    left_indent=None,
    space_before=0,
    space_after=0,
    align=WD_ALIGN_PARAGRAPH.LEFT,
    line=LINE,
):
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = line
    pf.left_indent = left_indent if left_indent is not None else Pt(0)
    pf.right_indent = Pt(0)
    pf.first_line_indent = Pt(0) if first_indent is None else first_indent
    p.alignment = align
    pPr = p._p.get_or_add_pPr()
    for tag, val in (("w:autoSpaceDE", "0"), ("w:autoSpaceDN", "0")):
        el = pPr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            pPr.append(el)
        el.set(qn("w:val"), val)
    snap = pPr.find(qn("w:snapToGrid"))
    if snap is None:
        snap = OxmlElement("w:snapToGrid")
        pPr.append(snap)
    snap.set(qn("w:val"), "0")


def _shade(cell, fill: str | None):
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag == qn("w:shd"):
            tcPr.remove(child)
    if not fill:
        return
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    shd.set(qn("w:val"), "clear")
    tcPr.append(shd)


def _cell_border(cell, sz: str = "4"):
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag == qn("w:tcBorders"):
            tcPr.remove(child)
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), sz)
        el.set(qn("w:color"), "000000")
        el.set(qn("w:space"), "0")
        borders.append(el)
    tcPr.append(borders)


def _v_align_center(cell):
    tcPr = cell._tc.get_or_add_tcPr()
    v = OxmlElement("w:vAlign")
    v.set(qn("w:val"), "center")
    tcPr.append(v)


def _cm_to_dxa(cm: float) -> int:
    return int(round(cm * 1440 / 2.54))


def _cell_pad(cell, *, top=40, bottom=40, left=80, right=80):
    """单元格内边距（twips）。OnlyOffice 对无 pad 的密表观感很差。"""
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag == qn("w:tcMar"):
            tcPr.remove(child)
    mar = OxmlElement("w:tcMar")
    for edge, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tcPr.append(mar)


def _set_widths(table, widths_cm: list[float]):
    """固定列宽：必须同时写 tblGrid + tblW + 各格 tcW。

    只设 cell.width（tcW）时，OnlyOffice/部分 Word 仍按均分 tblGrid 排版，
    宽表会全部塌成等宽——这是客户侧「表格拉胯」的主因。
    """
    table.autofit = False
    tbl = table._tbl
    tblPr = tbl.tblPr
    if tblPr is None:
        tblPr = OxmlElement("w:tblPr")
        tbl.insert(0, tblPr)

    for tag in ("w:tblLayout", "w:tblW", "w:jc"):
        for child in list(tblPr):
            if child.tag == qn(tag):
                tblPr.remove(child)

    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)

    widths_dxa = [_cm_to_dxa(w) for w in widths_cm]
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:type"), "dxa")
    tblW.set(qn("w:w"), str(sum(widths_dxa)))
    tblPr.append(tblW)

    for child in list(tbl):
        if child.tag == qn("w:tblGrid"):
            tbl.remove(child)
            break
    grid = OxmlElement("w:tblGrid")
    for w in widths_dxa:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(w))
        grid.append(gc)
    # tblGrid 紧跟 tblPr
    tblPr_idx = list(tbl).index(tblPr)
    tbl.insert(tblPr_idx + 1, grid)

    for row in table.rows:
        for i, cell in enumerate(row.cells):
            if i >= len(widths_cm):
                continue
            cell.width = Cm(widths_cm[i])
            tcPr = cell._tc.get_or_add_tcPr()
            for child in list(tcPr):
                if child.tag == qn("w:tcW"):
                    tcPr.remove(child)
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:type"), "dxa")
            tcW.set(qn("w:w"), str(widths_dxa[i]))
            tcPr.insert(0, tcW)


def _infer_col_widths(header: list[str], ncols: int, content_w: float = 15.6) -> list[float]:
    """按表头语义分配列宽（通用启发式，不绑某一客户表）。"""
    heads = [(header[i] if i < len(header) else "").strip() for i in range(ncols)]

    if ncols == 2:
        # 标签 | 内容
        return [3.8, 11.8]
    if ncols == 3:
        h0 = heads[0]
        if h0 in ("序", "序号", "排序"):
            return [1.2, 5.4, 9.0]
        return [4.0, 4.2, 7.4]
    if ncols == 4 and heads[0] in ("序", "序号", "排序"):
        return [1.2, 4.2, 2.8, 7.4]

    weights: list[float] = []
    for h in heads:
        if h in ("序", "序号", "排序", "#", "No", "NO"):
            weights.append(0.7)
        elif any(k in h for k in ("风险事项", "事项", "股东名称", "名称", "资料名称", "文件名", "说明", "内容", "措施", "具体")):
            weights.append(3.6)
        elif any(k in h for k in ("评估", "状态", "性质", "类别", "来源", "风险程度")):
            weights.append(2.0)
        elif any(k in h for k in ("质押", "冻结", "数量", "持股数量")):
            weights.append(2.4)
        elif any(k in h for k in ("比例", "优先级", "严重", "可能", "紧迫", "评分", "得分")):
            weights.append(1.4)
        elif re.search(r"(20\d{2}|年度|季度|期间|时点|日期)", h):
            weights.append(1.7)
        elif h in ("项目", "指标", "核查项目", "维度"):
            weights.append(3.0)
        else:
            weights.append(1.6)

    s = sum(weights) or float(ncols)
    widths = [content_w * w / s for w in weights]
    # 序号列上限，避免挤占正文列
    for i, h in enumerate(heads):
        if h in ("序", "序号", "排序", "#") and widths[i] > 1.4:
            extra = widths[i] - 1.2
            widths[i] = 1.2
            # 补给最宽列
            j = max(range(ncols), key=lambda k: weights[k])
            widths[j] += extra
    return widths


def _is_numeric_cell(raw: str) -> bool:
    s = raw.strip()
    if not s:
        return False
    return bool(
        re.fullmatch(
            r"[-+]?\d[\d,.]*%?"
            r"|[-+]?\d+\.\d+x"
            r"|—|-|/"
            r"|约?\s*[\d,]+(?:\.\d+)?(?:\s*(?:万元?|亿元?|万股|股|倍))?"
            r"|[\d,]+(?:\.\d+)?/(?:\s*)?[\d,]+(?:\.\d+)?",
            s,
        )
    )


def _add_table(doc: Document, rows: list[list[str]], fonts: dict):
    if not rows:
        return
    ncols = max(len(r) for r in rows)
    # 补齐短行，避免空单元格错位
    norm = [list(r) + [""] * (ncols - len(r)) for r in rows]
    widths = _infer_col_widths(norm[0], ncols)

    table = doc.add_table(rows=len(norm), cols=ncols)
    _set_widths(table, widths)

    for ri, row in enumerate(norm):
        for ci in range(ncols):
            raw = row[ci] if ci < len(row) else ""
            cell = table.rows[ri].cells[ci]
            cell.text = ""
            _v_align_center(cell)
            _cell_border(cell)
            _cell_pad(cell)
            _shade(cell, "F2F2F2" if ri == 0 else None)
            p = cell.paragraphs[0]
            for child in list(p._p):
                if child.tag == qn("w:r"):
                    p._p.remove(child)
            _pfmt(p, first_indent=Pt(0), space_before=0, space_after=0, line=Pt(20))
            is_header = ri == 0
            severe = (not is_header) and raw.strip() in SEVERE
            run = p.add_run(raw)
            _font(run, SZ_XIAOSI, fonts["hei"] if is_header else fonts["fang"], bold=is_header or severe)
            if is_header:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            elif ci == 0 and re.fullmatch(r"\d+", raw.strip()):
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            elif _is_numeric_cell(raw):
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT

    sp = doc.add_paragraph()
    _pfmt(sp, first_indent=Pt(0), space_before=0, space_after=SP_HALF)


def _strip_md_bold(text: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"\1", text)


def _normalize_emphasis(text: str) -> str:
    """通用：去掉数字/金额上的 **；仅保留语义强调词的加粗标记。"""
    text = RE_NUMERIC_BOLD.sub(r"\1", text)
    plain = _strip_md_bold(text)
    for kw in EMPHASIS_KEEP:
        if kw in plain:
            plain = plain.replace(kw, f"**{kw}**")
    return plain


def _split_title_body(item: str) -> tuple[str, str]:
    """通用：按首个全角/半角冒号拆「短标题 | 正文」；无冒号则整段为标题。"""
    plain = _strip_md_bold(item).strip()
    for sep in ("：", ":"):
        if sep in plain:
            a, b = plain.split(sep, 1)
            # 短标题：冒号前 ≤ 24 字，避免误切正文
            if 0 < len(a) <= 24:
                return a.strip() + "：", b.strip()
    return plain, ""


def _runs(p, text: str, size: float, east: str, *, bold=False):
    text = _normalize_emphasis(text)
    parts = re.split(r"(\*\*.+?\*\*)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = p.add_run(part[2:-2])
            _font(run, size, east, bold=True)
        else:
            run = p.add_run(part)
            _font(run, size, east, bold=bold)


def _add_numbered_item(doc: Document, n: int, item: str, fonts: dict):
    """GB/T 9704-2012 §7.3.3 口径（通用，非 case-by-case）：

    - 第三层序数「1.」用**三号仿宋**，标准**未要求加粗**（加粗是机关土规定，本 skill 不采用）
    - 作正文条款排：每个自然段**左空二字**，**回行顶格**（禁止悬挂缩进、禁止表格冒充列表）
    - 剥掉数字上的 **
    """
    F_FANG = fonts["fang"]
    plain = _strip_md_bold(item).strip()
    p = doc.add_paragraph()
    _pfmt(
        p,
        first_indent=INDENT_2CHARS,  # 左空二字
        left_indent=Pt(0),
        space_before=0,
        space_after=0,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    )
    r = p.add_run(f"{n}. {plain}")
    _font(r, SZ_SAN, F_FANG, bold=False)


def _parse_table(lines: list[str]) -> list[list[str]]:
    rows = []
    for line in lines:
        if re.match(r"^\|[\s\-:|]+\|$", line.strip()):
            continue
        rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    return rows


def _page_margins(sec):
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(3.7)
    sec.bottom_margin = Cm(3.5)
    sec.left_margin = Cm(2.8)
    sec.right_margin = Cm(2.6)
    sec.header_distance = Cm(1.5)
    sec.footer_distance = Cm(1.75)


def _force_section_next_page(sec) -> None:
    """显式 nextPage：部分编辑器（如 OnlyOffice）在缺省 type 时会当成 continuous，导致封面/目录粘页。"""
    sectPr = sec._sectPr
    typ = sectPr.find(qn("w:type"))
    if typ is None:
        typ = OxmlElement("w:type")
        sectPr.insert(0, typ)
    typ.set(qn("w:val"), "nextPage")


def _force_all_sectpr_next_page(doc: Document) -> None:
    for el in doc.element.body.iter(qn("w:sectPr")):
        typ = el.find(qn("w:type"))
        if typ is None:
            typ = OxmlElement("w:type")
            el.insert(0, typ)
        typ.set(qn("w:val"), "nextPage")


def _clear_pf(p):
    p.text = ""


def _set_header(sec, subject: str, fonts: dict, *, show: bool):
    sec.header.is_linked_to_previous = False
    hp = sec.header.paragraphs[0]
    _clear_pf(hp)
    if not show:
        return
    _pfmt(hp, first_indent=Pt(0), align=WD_ALIGN_PARAGRAPH.RIGHT, line=Pt(18))
    r0 = hp.add_run("内部")
    _font(r0, SZ_XIAOSI, fonts["fang"], color=C_MUTED)
    r1 = hp.add_run(f"　　{subject} · 尽职调查报告")
    _font(r1, SZ_XIAOSI, fonts["fang"], color=C_MUTED)


def _add_page_field(paragraph, fonts: dict):
    """标准 PAGE 域：begin / instr / separate / 占位结果 / end（分 run，OO/Word 都能刷页码）。"""
    def _run_with_font():
        r = paragraph.add_run()
        _font(r, SZ_SI, fonts["song"], color=C_MUTED)
        return r

    r_begin = _run_with_font()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    r_begin._r.append(fld_begin)

    r_instr = _run_with_font()
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    r_instr._r.append(instr)

    r_sep = _run_with_font()
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    r_sep._r.append(fld_sep)

    r_res = paragraph.add_run("1")  # 占位；打开后由域更新
    _font(r_res, SZ_SI, fonts["song"], color=C_MUTED)

    r_end = _run_with_font()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r_end._r.append(fld_end)


def _set_footer_page(sec, fonts: dict, *, show: bool, start_at: int | None = None):
    sec.footer.is_linked_to_previous = False
    fp = sec.footer.paragraphs[0]
    _clear_pf(fp)
    if not show:
        return
    _pfmt(fp, first_indent=Pt(0), align=WD_ALIGN_PARAGRAPH.CENTER, line=Pt(18))
    r0 = fp.add_run("— ")
    _font(r0, SZ_SI, fonts["song"], color=C_MUTED)
    _add_page_field(fp, fonts)
    r2 = fp.add_run(" —")
    _font(r2, SZ_SI, fonts["song"], color=C_MUTED)
    if start_at is not None:
        sectPr = sec._sectPr
        pgNum = sectPr.find(qn("w:pgNumType"))
        if pgNum is None:
            pgNum = OxmlElement("w:pgNumType")
            sectPr.append(pgNum)
        pgNum.set(qn("w:start"), str(start_at))


def _fonts() -> dict:
    return {
        "xiaobiao": "华文中宋",
        "fang": "仿宋_GB2312",
        "fang_fb": "华文仿宋",
        "kai": "楷体_GB2312",
        "kai_fb": "华文楷体",
        "hei": "黑体",
        "song": "宋体",
    }


def _resolve(fonts: dict, key: str) -> str:
    if key == "fang":
        return fonts["fang_fb"]
    if key == "kai":
        return fonts["kai_fb"]
    if key == "xiaobiao":
        return fonts["xiaobiao"]
    if key == "hei":
        return fonts["hei"]
    return fonts["song"]


def _norm_num_prefix(s: str) -> str:
    """1． → 1. ；全角数字点规范为半角编号."""
    s = re.sub(r"^(\d+)．\s*", r"\1. ", s)
    s = re.sub(r"^(\d+)\.\s*", r"\1. ", s)
    return s


def _split_blocks(md: str) -> tuple[list[str], list[str], list[str], list[str]]:
    """Return cover_lines, body_lines, sign_lines, h1_titles."""
    lines = md.replace("\r\n", "\n").split("\n")
    cover: list[str] = []
    sign: list[str] = []
    body: list[str] = []
    i = 0
    in_cover = False
    in_sign = False
    while i < len(lines):
        raw = lines[i]
        if RE_COVER_START.match(raw.strip()):
            in_cover = True
            i += 1
            continue
        if RE_COVER_END.match(raw.strip()):
            in_cover = False
            i += 1
            continue
        if RE_SIGN_START.match(raw.strip()):
            in_sign = True
            i += 1
            continue
        if RE_SIGN_END.match(raw.strip()):
            in_sign = False
            i += 1
            continue
        if in_cover:
            cover.append(raw)
        elif in_sign:
            sign.append(raw)
        else:
            body.append(raw)
        i += 1

    # 无封面标记时：兼容旧稿——首个 # 标题 + 紧随文头表当封面素材
    if not cover:
        j = 0
        while j < len(body) and not body[j].strip():
            j += 1
        if j < len(body) and body[j].startswith("# "):
            cover.append(body[j])
            j += 1
            while j < len(body) and (body[j].strip().startswith("|") or not body[j].strip() or body[j].strip() == "---"):
                if body[j].strip().startswith("|"):
                    cover.append(body[j])
                j += 1
            body = body[j:]

    h1s = []
    for ln in body:
        m = RE_H1.match(ln.strip())
        if m:
            title = m.group(1).strip()
            if title != "目录":
                h1s.append(title)
    return cover, body, sign, h1s


def _no_border(cell):
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag == qn("w:tcBorders"):
            tcPr.remove(child)
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "nil")
        el.set(qn("w:sz"), "0")
        el.set(qn("w:color"), "auto")
        el.set(qn("w:space"), "0")
        borders.append(el)
    tcPr.append(borders)


def _write_cover_value(p, val: str, fang: str):
    """内容常规字重；括号补充说明缩小半号（通用规则）。"""
    parts = re.split(r"(（[^）]*）|\([^)]*\))", val)
    for part in parts:
        if not part:
            continue
        if (part.startswith("（") and part.endswith("）")) or (part.startswith("(") and part.endswith(")")):
            r = p.add_run(part)
            _font(r, SZ_XIAOSI, fang, bold=False)  # 小四，弱化
        else:
            r = p.add_run(part)
            _font(r, SZ_SAN, fang, bold=False)


# 封面死栏：只渲染这些键，多写的忽略（保一页）
COVER_KEYS = (
    "目标企业",
    "证券代码",
    "统一社会信用代码",
    "报告性质",
    "财务基准日",
    "报告日期",
)


def _render_cover(doc: Document, cover_lines: list[str], fonts: dict, issuer: str = ""):
    """封面独占一页：密级右上；文题；仅 COVER_KEYS 双列。"""
    del issuer  # 封面不用出具单位
    F_TITLE, F_FANG, F_HEI = fonts["xiaobiao"], fonts["fang"], fonts["hei"]
    secrecy = "内部"
    meta: dict[str, str] = {}
    title = ""
    for ln in cover_lines:
        s = ln.strip()
        if s.startswith("密级：") or s.startswith("密级:"):
            secrecy = re.split(r"[：:]", s, 1)[1].strip() or secrecy
        elif s.startswith("# "):
            title = s[2:].strip()
        elif ("：" in s or ":" in s) and not s.startswith("|"):
            k, v = re.split(r"[：:]", s, 1)
            k, v = k.strip(), v.strip()
            if k in COVER_KEYS and v:
                meta[k] = v

    if not title:
        title = "尽职调查报告"

    p = doc.add_paragraph()
    _pfmt(p, first_indent=Pt(0), align=WD_ALIGN_PARAGRAPH.RIGHT, space_before=0, space_after=0)
    r = p.add_run(secrecy)
    _font(r, SZ_XIAOSI, F_HEI, bold=True)

    p = doc.add_paragraph()
    _pfmt(p, first_indent=Pt(0), align=WD_ALIGN_PARAGRAPH.CENTER, space_before=120, space_after=SP_LINE)
    r = p.add_run(title)
    _font(r, SZ_ER, F_TITLE, bold=False)

    rows = [(k, meta[k]) for k in COVER_KEYS if k in meta]
    if rows:
        table = doc.add_table(rows=len(rows), cols=2)
        _set_widths(table, [4.2, 11.4])
        for ri, (key, val) in enumerate(rows):
            c0, c1 = table.rows[ri].cells[0], table.rows[ri].cells[1]
            for cell in (c0, c1):
                _no_border(cell)
                _v_align_center(cell)
                _shade(cell, None)
                cell.text = ""
                for child in list(cell.paragraphs[0]._p):
                    if child.tag == qn("w:r"):
                        cell.paragraphs[0]._p.remove(child)
            p0 = c0.paragraphs[0]
            _pfmt(p0, first_indent=Pt(0), space_before=4, space_after=4, align=WD_ALIGN_PARAGRAPH.RIGHT, line=LINE)
            r0 = p0.add_run(f"{key}：")
            _font(r0, SZ_SAN, F_FANG, bold=True)
            p1 = c1.paragraphs[0]
            _pfmt(p1, first_indent=Pt(0), space_before=4, space_after=4, align=WD_ALIGN_PARAGRAPH.LEFT, line=LINE)
            _write_cover_value(p1, val, F_FANG)


def _render_toc(doc: Document, h1s: list[str], fonts: dict):
    """目录独占一页；条目左空二字、固定行距。"""
    F_HEI, F_FANG = fonts["hei"], fonts["fang"]
    p = doc.add_paragraph()
    _pfmt(p, first_indent=Pt(0), align=WD_ALIGN_PARAGRAPH.CENTER, space_before=72, space_after=SP_LINE)
    r = p.add_run("目录")
    _font(r, SZ_SAN, F_HEI, bold=False)
    for t in h1s:
        p = doc.add_paragraph()
        _pfmt(
            p,
            first_indent=INDENT_2CHARS,
            align=WD_ALIGN_PARAGRAPH.LEFT,
            space_before=0,
            space_after=SP_HALF,
        )
        r = p.add_run(t)
        _font(r, SZ_SAN, F_FANG, bold=False)


def _render_signoff(doc: Document, sign_lines: list[str], fonts: dict):
    F_FANG = fonts["fang"]
    if not sign_lines:
        return
    sp = doc.add_paragraph()
    _pfmt(sp, first_indent=Pt(0), space_before=SP_LINE, space_after=0)
    for ln in sign_lines:
        s = ln.strip()
        if not s:
            continue
        p = doc.add_paragraph()
        _pfmt(p, first_indent=Pt(0), align=WD_ALIGN_PARAGRAPH.RIGHT, space_before=0, space_after=SP_HALF)
        r = p.add_run(s)
        _font(r, SZ_SAN, F_FANG, bold=False)


def _add_page_break(doc: Document):
    p = doc.add_paragraph()
    _pfmt(p, first_indent=Pt(0))
    run = p.add_run()
    run.add_break(WD_BREAK.PAGE)


def render(md_path: Path, out_path: Path, subject: str) -> None:
    base = _fonts()
    F_TITLE = _resolve(base, "xiaobiao")
    F_FANG = _resolve(base, "fang")
    F_KAI = _resolve(base, "kai")
    F_HEI = _resolve(base, "hei")
    F_SONG = _resolve(base, "song")
    fontmap = {"fang": F_FANG, "kai": F_KAI, "hei": F_HEI, "song": F_SONG, "xiaobiao": F_TITLE}

    md = md_path.read_text(encoding="utf-8")
    cover_lines, body_lines, sign_lines, h1s = _split_blocks(md)

    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.size = Pt(SZ_SAN)
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), F_FANG)

    # 分页死规定：封面 1 页（只几栏）| 目录 1 页 | 其余自然连排
    sec0 = doc.sections[0]
    _page_margins(sec0)
    _force_section_next_page(sec0)
    _set_header(sec0, subject, fontmap, show=False)
    _set_footer_page(sec0, fontmap, show=False)
    _render_cover(doc, cover_lines, fontmap)

    # —— 节2：目录（独占一页，无页码）——
    sec1 = doc.add_section(WD_SECTION.NEW_PAGE)
    _page_margins(sec1)
    _force_section_next_page(sec1)
    _set_header(sec1, subject, fontmap, show=False)
    _set_footer_page(sec1, fontmap, show=False)
    _render_toc(doc, h1s, fontmap)

    # —— 节3：正文+附件（页码自 1，自然排版）——
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    _page_margins(sec2)
    _force_section_next_page(sec2)
    _set_header(sec2, subject, fontmap, show=True)
    _set_footer_page(sec2, fontmap, show=True, start_at=1)

    list_buf: list[str] = []
    list_ordered = False
    pending_caption: str | None = None
    i = 0
    lines = body_lines

    def flush_list():
        nonlocal list_buf, list_ordered
        if not list_buf:
            return
        for n, item in enumerate(list_buf, 1):
            _add_numbered_item(doc, n, item, fontmap)
        list_buf = []
        list_ordered = False

    while i < len(lines):
        raw = lines[i].rstrip()
        strip = raw.strip()

        if strip == "---" or strip == "## 目录" or strip.startswith("## 目录"):
            flush_list()
            i += 1
            continue

        if raw.startswith("# "):
            # 正文中勿再出主标题（封面已有）
            flush_list()
            i += 1
            continue

        if raw.startswith("## "):
            flush_list()
            title = raw[3:].strip()
            if title == "目录":
                i += 1
                continue
            # 一级标题只换段，不分页
            p = doc.add_paragraph()
            _pfmt(
                p,
                first_indent=Pt(0),
                space_before=SP_LINE,
                space_after=SP_HALF,
                align=WD_ALIGN_PARAGRAPH.LEFT,
            )
            run = p.add_run(title)
            _font(run, SZ_SAN, F_HEI, bold=False)
            i += 1
            continue

        if raw.startswith("### "):
            flush_list()
            p = doc.add_paragraph()
            _pfmt(
                p,
                first_indent=Pt(0),
                space_before=SP_HALF,
                space_after=0,
                align=WD_ALIGN_PARAGRAPH.LEFT,
            )
            run = p.add_run(raw[4:].strip())
            _font(run, SZ_SAN, F_KAI, bold=False)
            i += 1
            continue

        # 表题
        if RE_CAPTION.match(strip) or strip.startswith("表") and re.match(r"^表[\d一二三四五六七八九十]", strip):
            flush_list()
            pending_caption = strip
            i += 1
            continue

        if strip.startswith("|"):
            flush_list()
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i])
                i += 1
            rows = _parse_table(block)
            if pending_caption:
                p = doc.add_paragraph()
                _pfmt(
                    p,
                    first_indent=Pt(0),
                    space_before=SP_HALF,
                    space_after=SP_HALF,
                    align=WD_ALIGN_PARAGRAPH.CENTER,
                )
                r = p.add_run(pending_caption)
                _font(r, SZ_XIAOSI, F_HEI, bold=False)
                pending_caption = None
            if rows:
                _add_table(doc, rows, fontmap)
            continue

        # 空行：不打断编号列表（模型常在 1. 条目间空行，旧逻辑会每条都编成「1.」）
        if not strip:
            i += 1
            continue

        m_num = re.match(r"^(\d+)[.\．]\s+(.*)$", _norm_num_prefix(strip))
        m_bul = re.match(r"^[-*]\s+(.*)$", strip)
        if m_num:
            if list_buf and not list_ordered:
                flush_list()
            list_ordered = True
            list_buf.append(m_num.group(2))
            i += 1
            continue
        if m_bul:
            if list_buf and not list_ordered:
                flush_list()
            list_ordered = True
            list_buf.append(m_bul.group(1))
            i += 1
            continue

        flush_list()
        p = doc.add_paragraph()
        _pfmt(
            p,
            first_indent=INDENT_2CHARS,
            space_before=0,
            space_after=0,
            align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        )
        clean = strip
        for kw in ("重大关注", "较高风险", "一票否决"):
            if kw in clean and f"**{kw}**" not in clean:
                clean = clean.replace(kw, f"**{kw}**")
        _runs(p, clean, SZ_SAN, F_FANG, bold=False)
        i += 1

    flush_list()
    _render_signoff(doc, sign_lines, fontmap)
    # 再次写死所有 sectPr 为 nextPage，防止粘页
    _force_all_sectpr_next_page(doc)
    doc.save(str(out_path))
    print(f"OK {out_path}")
    print(f"fonts: title={F_TITLE} body={F_FANG} h1={F_HEI} h2={F_KAI}")
    print(f"structure: cover={bool(cover_lines)} toc_entries={len(h1s)} signoff={bool(sign_lines)} sections=3")


def _resolve_subject(md_path: Path, risks_path: Path | None) -> str:
    """页眉简称：通用解析，禁止写死某一客户.

    优先级：03.short_name → 文稿「证券简称」→ 03.name 去后缀截断 → 封面目标企业 → 默认.
    """
    text = md_path.read_text(encoding="utf-8") if md_path.exists() else ""
    m_abbr = re.search(r"证券简称[：:]\s*([^\s，,）)]+)", text)

    if risks_path and risks_path.exists():
        subj = json.loads(risks_path.read_text(encoding="utf-8")).get("subject") or {}
        if isinstance(subj, dict):
            for key in ("short_name", "shortName", "abbr", "ticker_name"):
                v = (subj.get(key) or "").strip()
                if v:
                    return v[:16]
            if m_abbr:
                return m_abbr.group(1)[:16]
            name = (subj.get("name") or "").strip()
            if name:
                short = re.sub(
                    r"(股份有限公司|有限责任公司|有限公司|集团|公司)$",
                    "",
                    name,
                ).strip()
                return (short or name)[:10]

    if m_abbr:
        return m_abbr.group(1)[:16]
    m = re.search(r"^目标企业[：:]\s*(.+)$", text, re.M)
    if m:
        raw = m.group(1).strip()
        short = re.sub(r"(股份有限公司|有限责任公司|有限公司|集团|公司).*$", "", raw).strip()
        return (short or raw)[:10]
    return "尽调报告"


def main() -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from artifact_paths import default_out_beside, resolve

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dir", type=Path)
    ap.add_argument("--md", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument(
        "--annotate",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="渲染后按风险 JSON 插入 Word 批注（需 python-docx≥1.2；--no-annotate 关闭）",
    )
    ap.add_argument("--risks", type=Path, help="风险评分 JSON；默认从 --dir 解析")
    args = ap.parse_args()
    risks_p: Path | None = args.risks
    if args.dir:
        md = args.md or resolve(args.dir, "report_md")
        if md is None:
            print(f"missing report md in {args.dir}", file=sys.stderr)
            return 1
        out = args.out or default_out_beside(md, ".docx")
        risks_p = risks_p or resolve(args.dir, "risks")
    elif args.md:
        md = args.md
        out = args.out or default_out_beside(md, ".docx")
    else:
        print("provide --dir or --md", file=sys.stderr)
        return 2
    if not md.exists():
        print(f"missing {md}", file=sys.stderr)
        return 1
    render(md, out, _resolve_subject(md, risks_p))

    if args.annotate:
        if not risks_p or not risks_p.exists():
            print("annotate: skip（无风险 JSON）")
        else:
            from annotate_docx_comments import annotate_docx

            risks = json.loads(risks_p.read_text(encoding="utf-8"))
            try:
                r = annotate_docx(out, risks, out_path=out)
                print(
                    f"annotate: added={r['added']} skipped={len(r['skipped'])} "
                    f"errors={len(r['errors'])}"
                )
            except RuntimeError as e:
                print(f"annotate: skip ({e})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
