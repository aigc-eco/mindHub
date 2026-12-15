#!/usr/bin/env python3
"""GB/T 9704—2012 公文版式原语（Agent 禁止临时手写等效逻辑）。

常量与函数供 render / lint / normalize 共用。口径见 references/format-gbt9704.md。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

# —— 字号（磅）——
SZ_HONGTOU = 42     # 发文机关标志（红头，约小初）
SZ_ER = 22          # 二号 · 标题
SZ_SAN = 16         # 三号 · 正文/层次
SZ_SI = 14          # 四号 · 页码
SZ_XIAOSI = 12      # 小四 · 表题/表内
SZ_XIAOWU = 9       # 小五 · 表注

# —— 行距 / 缩进 ——
LINE_BODY = Pt(28)          # 正文固定 28 磅
LINE_TITLE = Pt(36)         # 标题约 36 磅
LINE_HONGTOU = Pt(52)       # 红头标志行距
INDENT_2CHARS = Pt(32)      # 三号字约 2 字符首行缩进
SP_LINE = 28.0
SP_HALF = 14.0

# —— 页边距 cm ——
MARGIN_TOP = 3.7
MARGIN_BOTTOM = 3.5
MARGIN_LEFT = 2.8
MARGIN_RIGHT = 2.6
HEADER_DIST = 1.5
FOOTER_DIST = 1.75

C_BLACK = RGBColor(0x00, 0x00, 0x00)
C_RED = RGBColor(0xFF, 0x00, 0x00)  # 红头 / 红色分隔线

# —— 层次 / 要素识别 ——
RE_L1 = re.compile(r"^([一二三四五六七八九十百千]+)[、．.]\s*(.*)$")
RE_L2 = re.compile(r"^（([一二三四五六七八九十百千]+)）\s*(.*)$")
RE_L2_BAD_DUN = re.compile(r"^（([一二三四五六七八九十百千]+)）[、，,]\s*")
RE_L3 = re.compile(r"^(\d+)[.\．]\s+(.*)$")
RE_L3_BAD_DUN = re.compile(r"^(\d+)[、，,]\s*")
RE_L4 = re.compile(r"^（(\d+)）\s*(.*)$")
RE_L4_BAD_DUN = re.compile(r"^（(\d+)）[、，,]\s*")
RE_ATTACH = re.compile(r"^附件[：:]\s*(.*)$")
RE_DATE = re.compile(r"^(\d{4})年(\d{1,2})月(\d{1,2})日$")
RE_NOTE = re.compile(r"^（.+）$")
RE_CAPTION = re.compile(r"^表[\d一二三四五六七八九十附]+[-－—]?\d*\s*.+")
RE_MD_H1 = re.compile(r"^#\s+(.+)$")
RE_MD_H2 = re.compile(r"^##\s+(.+)$")
RE_MD_H3 = re.compile(r"^###\s+(.+)$")
RE_MD_BULLET = re.compile(r"^[-*]\s+(.+)$")

BLOCK_MARKERS = {
    "sign_start": re.compile(r"^【落款】\s*$"),
    "sign_end": re.compile(r"^【/落款】\s*$"),
    "note_start": re.compile(r"^【附注】\s*$"),
    "note_end": re.compile(r"^【/附注】\s*$"),
    "banji_start": re.compile(r"^【版记】\s*$"),
    "banji_end": re.compile(r"^【/版记】\s*$"),
    "meta_start": re.compile(r"^【版头】\s*$"),
    "meta_end": re.compile(r"^【/版头】\s*$"),
}


def default_fonts() -> dict[str, str]:
    """写入 docx 的东亚字体名（打开端需具备；缺字形时用华文* 兜底名）。"""
    return {
        "xiaobiao": "华文中宋",      # 小标宋缺省
        "fang": "仿宋_GB2312",
        "fang_fb": "华文仿宋",
        "kai": "楷体_GB2312",
        "kai_fb": "华文楷体",
        "hei": "黑体",
        "song": "宋体",
    }


def resolve_fonts(prefer_gb: bool = True) -> dict[str, str]:
    """返回渲染用短名 → 实际字体名。prefer_gb=False 时直接华文兜底（OO 常见）。"""
    base = default_fonts()
    if prefer_gb:
        return {
            "xiaobiao": base["xiaobiao"],
            "fang": base["fang"],
            "kai": base["kai"],
            "hei": base["hei"],
            "song": base["song"],
        }
    return {
        "xiaobiao": base["xiaobiao"],
        "fang": base["fang_fb"],
        "kai": base["kai_fb"],
        "hei": base["hei"],
        "song": base["song"],
    }


# ---------------------------------------------------------------------------
# 文本层：序号规范化 / 分类 / lint（不依赖 docx 排版）
# ---------------------------------------------------------------------------

def normalize_serial_line(line: str) -> str:
    """把常见错误序号改成国标口径；无法判断则原样返回。"""
    s = line.strip()
    if not s:
        return line

    # （一）、 → （一）
    m = re.match(r"^（([一二三四五六七八九十百千]+)）[、，,]\s*(.*)$", s)
    if m:
        return f"（{m.group(1)}）{m.group(2)}"

    # （1）、 → （1）
    m = re.match(r"^（(\d+)）[、，,]\s*(.*)$", s)
    if m:
        return f"（{m.group(1)}）{m.group(2)}"

    # 1、 / 1， → 1.
    m = re.match(r"^(\d+)[、，,]\s*(.*)$", s)
    if m:
        return f"{m.group(1)}. {m.group(2)}"

    # 1． → 1.
    m = re.match(r"^(\d+)．\s*(.*)$", s)
    if m:
        return f"{m.group(1)}. {m.group(2)}"

    # 一. / 一． → 一、
    m = re.match(r"^([一二三四五六七八九十百千]+)[.\．]\s*(.*)$", s)
    if m:
        return f"{m.group(1)}、{m.group(2)}"

    # 附件: → 附件：；去掉名称后句号
    m = re.match(r"^附件[:：]\s*(.*)$", s)
    if m:
        name = re.sub(r"[。．.]+$", "", m.group(1).strip())
        return f"附件：{name}" if name else "附件："

    # 2026/11/9 或 2026-11-09 → 公文日期（仅整行是日期时）
    m = re.match(r"^(\d{4})[./-](\d{1,2})[./-](\d{1,2})$", s)
    if m:
        return format_wenshu_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))

    return s


def strip_md_inline(s: str) -> str:
    """去掉行内 Markdown 标记（** * `），避免泄漏进 docx。数字强调也剥掉。"""
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    return s


def normalize_text(text: str) -> str:
    """逐行 normalize_serial_line；保留空行；剥行内 md。"""
    lines = text.replace("\r\n", "\n").split("\n")
    out = []
    for ln in lines:
        # 块标记、markdown 标题不改结构，但仍剥行内 **
        st = ln.strip()
        if any(rx.match(st) for rx in BLOCK_MARKERS.values()):
            out.append(ln)
            continue
        if st.startswith("#"):
            # 保留 # 前缀，剥标题内 **
            m = re.match(r"^(#{1,6}\s+)(.*)$", ln.rstrip("\n"))
            if m:
                out.append(m.group(1) + strip_md_inline(m.group(2)))
            else:
                out.append(strip_md_inline(ln))
            continue
        if st.startswith("|"):
            out.append(strip_md_inline(ln))
            continue
        if not st:
            out.append(ln)
            continue
        out.append(strip_md_inline(normalize_serial_line(ln)))
    return "\n".join(out)


@dataclass
class LintHit:
    line_no: int
    code: str
    message: str
    excerpt: str


_GENRE_SUFFIXES = (
    "请示",
    "报告",
    "通知",
    "通报",
    "批复",
    "意见",
    "函",
    "纪要",
    "决定",
    "决议",
    "命令",
    "令",
    "公报",
    "公告",
    "通告",
    "议案",
)


def detect_genre_from_text(text: str) -> str | None:
    """从 Markdown「# 标题」末尾推断文种。"""
    for raw in text.replace("\r\n", "\n").split("\n"):
        m = RE_MD_H1.match(raw.strip())
        if not m:
            continue
        title = m.group(1).strip()
        for g in _GENRE_SUFFIXES:
            if title.endswith(g):
                return g
    return None


def lint_text(text: str) -> list[LintHit]:
    """静态扫描高频版式/标点/文种错误（交稿前必跑）。"""
    hits: list[LintHit] = []
    lines = text.replace("\r\n", "\n").split("\n")
    for i, raw in enumerate(lines, 1):
        s = raw.strip()
        if not s or s.startswith("#") or s.startswith("|"):
            continue
        if any(rx.match(s) for rx in BLOCK_MARKERS.values()):
            continue

        if RE_L2_BAD_DUN.match(s):
            hits.append(LintHit(i, "serial_l2_dun", "（一）后不得加顿号/逗号", s[:60]))
        if RE_L4_BAD_DUN.match(s):
            hits.append(LintHit(i, "serial_l4_dun", "（1）后不得加顿号/逗号", s[:60]))
        if RE_L3_BAD_DUN.match(s):
            hits.append(LintHit(i, "serial_l3_dun", "阿拉伯序号须用半角点「1.」而非顿号", s[:60]))
        if re.match(r"^[一二三四五六七八九十百千]+[.\．]\s*", s):
            hits.append(LintHit(i, "serial_l1_dot", "一层须用全角顿号「一、」而非点号", s[:60]))
        if re.match(r"^附件:.*", s):
            hits.append(LintHit(i, "attach_colon", "「附件」后须用全角冒号", s[:60]))
        if re.match(r"^附件[：:].+[。．.]$", s):
            hits.append(LintHit(i, "attach_period", "附件名称后不加句号", s[:60]))
        if re.match(r"^[-*]\s+", s):
            hits.append(
                LintHit(
                    i,
                    "md_bullet",
                    "禁止用 Markdown 无序项冒充公文层次，改写为一、/（一）/1.（normalize 不自动改）",
                    s[:60],
                )
            )
        if re.search(r"[\u4e00-\u9fff],", s) or re.search(r"[\u4e00-\u9fff]\.(?!\d)", s):
            hits.append(LintHit(i, "punct_mix", "中文语境疑似混用英文逗号/句号", s[:60]))

    in_sign = False
    has_date = False
    for i, raw in enumerate(lines, 1):
        st = raw.strip()
        if BLOCK_MARKERS["sign_start"].match(st):
            in_sign = True
            continue
        if BLOCK_MARKERS["sign_end"].match(st):
            in_sign = False
            continue
        if in_sign and RE_DATE.match(st):
            has_date = True
        if in_sign and re.match(r"^\d{4}[./-]\d{1,2}[./-]\d{1,2}$", st):
            hits.append(LintHit(i, "date_fmt", "成文日期须为「YYYY年M月D日」阿拉伯数字齐全", st))
    if any(BLOCK_MARKERS["sign_start"].match(x.strip()) for x in lines) and not has_date:
        hits.append(LintHit(0, "date_missing", "【落款】块内未见「YYYY年M月D日」", ""))

    genre = detect_genre_from_text(text)
    body = "\n".join(lines)
    has_note = any(BLOCK_MARKERS["note_start"].match(x.strip()) for x in lines)
    note_blob = ""
    in_note = False
    meta_blob = ""
    in_meta = False
    for raw in lines:
        st = raw.strip()
        if BLOCK_MARKERS["note_start"].match(st):
            in_note = True
            continue
        if BLOCK_MARKERS["note_end"].match(st):
            in_note = False
            continue
        if in_note:
            note_blob += st
        if BLOCK_MARKERS["meta_start"].match(st):
            in_meta = True
            continue
        if BLOCK_MARKERS["meta_end"].match(st):
            in_meta = False
            continue
        if in_meta:
            meta_blob += st + "\n"

    if genre == "请示":
        if not has_note or ("联系人" not in note_blob and "联系电话" not in note_blob):
            hits.append(
                LintHit(0, "qingshi_note", "请示须在【附注】标注联系人及电话，如（联系人：…；联系电话：…）", "")
            )
        if not re.search(r"请批示|请批复|妥否", body):
            hits.append(LintHit(0, "qingshi_ending", "请示结语宜用「妥否，请批示」或「请批复」等", ""))
        if meta_blob.strip() and "签发人" not in meta_blob:
            hits.append(LintHit(0, "qingshi_issuer", "上行文【版头】宜标注签发人", ""))
        if re.search(r"请审阅", body) and not re.search(r"请批示|请批复", body):
            hits.append(LintHit(0, "qingshi_shenyue", "请示不要用「请审阅」代替请示结语", ""))

    if genre == "报告" and re.search(r"请批示|请批复|妥否，请", body):
        hits.append(LintHit(0, "baogao_pishi", "报告不要求批复，禁止写「请批示/请批复」", ""))

    if genre == "批复":
        if not re.search(r"收悉", body):
            hits.append(LintHit(0, "pifu_cite", "批复正文应引述来文并写「收悉」", ""))
        if "{文号待补}" in body:
            hits.append(LintHit(0, "pifu_wh", "批复引述的请示文号仍为占位，请换成实号", ""))

    if genre == "函" and re.search(r"请认真贯彻执行|请遵照执行", body):
        hits.append(LintHit(0, "han_tone", "函对不相隶属单位不宜用通知式命令口吻", ""))

    return hits


def classify_body_line(strip: str) -> tuple[str, str]:
    """返回 (kind, payload)。kind: title|main_to|l1|l2|l3|l4|attach|body|caption|empty|skip"""
    if not strip:
        return "empty", ""
    if strip == "---":
        return "skip", ""
    m = RE_MD_H1.match(strip)
    if m:
        return "title", m.group(1).strip()
    m = RE_MD_H2.match(strip)
    if m:
        # ## 一、xxx → 当一层；否则当一层标题文本
        inner = m.group(1).strip()
        if RE_L1.match(inner):
            return classify_body_line(inner)
        return "l1", inner
    m = RE_MD_H3.match(strip)
    if m:
        inner = m.group(1).strip()
        if RE_L2.match(inner):
            return classify_body_line(inner)
        return "l2", inner
    m = RE_ATTACH.match(strip)
    if m:
        return "attach", m.group(1).strip()
    if RE_CAPTION.match(strip) or (strip.startswith("表") and re.match(r"^表[\d一二三四五六七八九十]", strip)):
        return "caption", strip
    m = RE_L1.match(strip)
    if m:
        rest = m.group(2)
        return "l1", f"{m.group(1)}、{rest}".rstrip("、") if rest else f"{m.group(1)}、"
    m = RE_L2.match(strip)
    if m:
        rest = m.group(2)
        return "l2", f"（{m.group(1)}）{rest}"
    m = RE_L3.match(strip)
    if m:
        return "l3", f"{m.group(1)}. {m.group(2)}"
    m = RE_L4.match(strip)
    if m:
        rest = m.group(2)
        return "l4", f"（{m.group(1)}）{rest}"
    # 主送：短行且以全角冒号结尾、无「附件」
    if strip.endswith("：") and len(strip) <= 80 and "附件" not in strip[:4]:
        return "main_to", strip
    return "body", strip


def split_gongwen_blocks(md: str) -> dict[str, list[str]]:
    """拆 【版头】【落款】【附注】【版记】与主体行。"""
    lines = md.replace("\r\n", "\n").split("\n")
    buckets = {"meta": [], "body": [], "sign": [], "note": [], "banji": []}
    mode = "body"
    for raw in lines:
        st = raw.strip()
        if BLOCK_MARKERS["meta_start"].match(st):
            mode = "meta"
            continue
        if BLOCK_MARKERS["meta_end"].match(st):
            mode = "body"
            continue
        if BLOCK_MARKERS["sign_start"].match(st):
            mode = "sign"
            continue
        if BLOCK_MARKERS["sign_end"].match(st):
            mode = "body"
            continue
        if BLOCK_MARKERS["note_start"].match(st):
            mode = "note"
            continue
        if BLOCK_MARKERS["note_end"].match(st):
            mode = "body"
            continue
        if BLOCK_MARKERS["banji_start"].match(st):
            mode = "banji"
            continue
        if BLOCK_MARKERS["banji_end"].match(st):
            mode = "body"
            continue
        buckets[mode].append(raw)
    return buckets


def format_wenshu_date(year: int, month: int, day: int) -> str:
    return f"{year}年{month}月{day}日"


def parse_wenshu_date(s: str) -> str | None:
    m = RE_DATE.match(s.strip())
    if not m:
        return None
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    return f"{y}年{mo}月{d}日"


@dataclass
class BanotouFields:
    """版头字段。style: hongtou=红头 / baitou=白头 / none=无版头。"""

    agency_mark: str = ""           # 发文机关标志，如「××市××局文件」
    doc_number: str = ""            # 发文字号
    copies: str = ""                # 份号
    secrecy: str = ""               # 密级和保密期限
    urgency: str = ""               # 紧急程度
    issuer: str = ""                # 签发人（上行文）
    kind: str = "file"              # file=××文件；jiyao=会议纪要
    style: str = "hongtou"          # hongtou | baitou | none


_BANOTOU_KEYS = {
    "发文机关标志": "agency_mark",
    "机关标志": "agency_mark",
    "红头": "agency_mark",
    "发文字号": "doc_number",
    "文号": "doc_number",
    "份号": "copies",
    "密级": "secrecy",
    "密级和保密期限": "secrecy",
    "紧急程度": "urgency",
    "签发人": "issuer",
    "版头类型": "kind",
    "版式": "style",
    "版头样式": "style",
}


def _norm_banotou_style(v: str) -> str:
    s = (v or "").strip().lower()
    if s in ("白头", "baitou", "white", "黑头"):
        return "baitou"
    if s in ("无", "无版头", "none", "正文", "draft", "白纸"):
        return "none"
    if s in ("红头", "hongtou", "red", "套红"):
        return "hongtou"
    return "hongtou"


def parse_banotou(meta_lines: list[str]) -> BanotouFields:
    """解析【版头】键值行。支持「键：值」或「键:值」。"""
    fields = BanotouFields()
    for raw in meta_lines:
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if "：" in s:
            k, v = s.split("：", 1)
        elif ":" in s:
            k, v = s.split(":", 1)
        else:
            if not fields.agency_mark:
                fields.agency_mark = s
            continue
        key = _BANOTOU_KEYS.get(k.strip())
        if key == "style":
            fields.style = _norm_banotou_style(v)
        elif key:
            setattr(fields, key, v.strip())
    if fields.kind in ("纪要", "会议纪要", "jiyao"):
        fields.kind = "jiyao"
    else:
        fields.kind = "file"
    fields.style = _norm_banotou_style(fields.style)
    return fields


def synthesize_banotou(
    *,
    org_from_sign: str = "",
    doc_number: str = "{文号待补}",
    issuer: str = "",
    kind: str = "file",
    style: str = "hongtou",
) -> BanotouFields:
    """按落款机关合成版头（仍不伪造真实文号）。"""
    org = org_from_sign.strip() or "××单位"
    if kind == "jiyao":
        mark = org if ("纪要" in org) else f"{org}会议纪要"
    else:
        mark = org if org.endswith("文件") else f"{org}文件"
    return BanotouFields(
        agency_mark=mark,
        doc_number=doc_number or "{文号待补}",
        issuer=issuer,
        kind=kind,
        style=_norm_banotou_style(style),
    )


# ---------------------------------------------------------------------------
# docx 原语
# ---------------------------------------------------------------------------

def set_run_font(
    run,
    size_pt: float,
    east_asia: str,
    *,
    bold: bool = False,
    ascii_font: str = "Times New Roman",
    color: RGBColor | None = None,
):
    run.bold = bold
    run.font.size = Pt(size_pt)
    run.font.color.rgb = color if color is not None else C_BLACK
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


def set_paragraph_format(
    p,
    *,
    first_indent=None,
    left_indent=None,
    space_before: float = 0,
    space_after: float = 0,
    align=WD_ALIGN_PARAGRAPH.LEFT,
    line=LINE_BODY,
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


def apply_page_margins(sec) -> None:
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(MARGIN_TOP)
    sec.bottom_margin = Cm(MARGIN_BOTTOM)
    sec.left_margin = Cm(MARGIN_LEFT)
    sec.right_margin = Cm(MARGIN_RIGHT)
    sec.header_distance = Cm(HEADER_DIST)
    sec.footer_distance = Cm(FOOTER_DIST)


def _add_page_field(paragraph, song: str) -> None:
    def _run():
        r = paragraph.add_run()
        set_run_font(r, SZ_SI, song, ascii_font="Times New Roman")
        return r

    r_begin = _run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    r_begin._r.append(fld_begin)

    r_instr = _run()
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    r_instr._r.append(instr)

    r_sep = _run()
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    r_sep._r.append(fld_sep)

    r_res = paragraph.add_run("1")
    set_run_font(r_res, SZ_SI, song)

    r_end = _run()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r_end._r.append(fld_end)


def _write_page_number_runs(paragraph, fonts: dict[str, str]) -> None:
    """写入 — PAGE — （四号半角宋体）。"""
    song = fonts["song"]
    r0 = paragraph.add_run("— ")
    set_run_font(r0, SZ_SI, song)
    _add_page_field(paragraph, song)
    r2 = paragraph.add_run(" —")
    set_run_font(r2, SZ_SI, song)


def _write_page_footer_para(
    fp,
    fonts: dict[str, str],
    *,
    align,
    leading_space: bool = False,
    trailing_space: bool = False,
) -> None:
    """国标：单页码居右空一字、双页码居左空一字。"""
    fp.text = ""
    set_paragraph_format(fp, first_indent=Pt(0), align=align, line=Pt(18))
    song = fonts["song"]
    if leading_space:
        r = fp.add_run("　")
        set_run_font(r, SZ_SI, song)
    _write_page_number_runs(fp, fonts)
    if trailing_space:
        r = fp.add_run("　")
        set_run_font(r, SZ_SI, song)


def set_gongwen_footer(
    sec,
    fonts: dict[str, str],
    *,
    show: bool,
    start_at: int | None = None,
    different_first_page: bool = True,
    odd_even: bool = True,
    doc: Document | None = None,
) -> None:
    """页码 — N — ；四号宋体。首页无页码；奇右偶左各空一字。

    奇偶页开关在 document.settings（非 section）。
    """
    sec.footer.is_linked_to_previous = False
    if different_first_page:
        sec.different_first_page_header_footer = True
        try:
            ff = sec.first_page_footer
            ff.is_linked_to_previous = False
            ff.paragraphs[0].text = ""
        except Exception:
            pass

    if not show:
        sec.footer.paragraphs[0].text = ""
        return

    if odd_even:
        if doc is not None:
            doc.settings.odd_and_even_pages_header_footer = True
        # 奇数页 footer：居右空一字
        _write_page_footer_para(
            sec.footer.paragraphs[0],
            fonts,
            align=WD_ALIGN_PARAGRAPH.RIGHT,
            trailing_space=True,
        )
        try:
            ef = sec.even_page_footer
            ef.is_linked_to_previous = False
            _write_page_footer_para(
                ef.paragraphs[0],
                fonts,
                align=WD_ALIGN_PARAGRAPH.LEFT,
                leading_space=True,
            )
        except Exception:
            _write_page_footer_para(
                sec.footer.paragraphs[0],
                fonts,
                align=WD_ALIGN_PARAGRAPH.CENTER,
            )
    else:
        _write_page_footer_para(
            sec.footer.paragraphs[0],
            fonts,
            align=WD_ALIGN_PARAGRAPH.CENTER,
        )

    if start_at is not None:
        sectPr = sec._sectPr
        pgNum = sectPr.find(qn("w:pgNumType"))
        if pgNum is None:
            pgNum = OxmlElement("w:pgNumType")
            sectPr.append(pgNum)
        pgNum.set(qn("w:start"), str(start_at))


def clear_header(sec) -> None:
    sec.header.is_linked_to_previous = False
    sec.header.paragraphs[0].text = ""


def add_banotou_separator(doc: Document, *, color_hex: str = "FF0000") -> None:
    """版头与主体之间的分隔线（红头用红线，白头用黑线）。"""
    p = doc.add_paragraph()
    set_paragraph_format(p, first_indent=Pt(0), space_before=SP_HALF, space_after=SP_LINE, line=Pt(12))
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "24")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), color_hex)
    pBdr.append(bottom)
    pPr.append(pBdr)


def add_red_separator(doc: Document) -> None:
    """兼容旧名：红色分隔线。"""
    add_banotou_separator(doc, color_hex="FF0000")


def _set_cell_no_border(cell) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for child in list(tcPr):
        if child.tag == qn("w:tcBorders"):
            tcPr.remove(child)
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "nil")
        borders.append(el)
    tcPr.append(borders)


def add_doc_number_and_issuer(doc: Document, fonts: dict[str, str], doc_no: str, issuer: str) -> None:
    """上行文：发文字号居左空一字、签发人居右空一字（无框双栏表，通用正规排法）。"""
    table = doc.add_table(rows=1, cols=2)
    table.autofit = True
    content_w = 21.0 - MARGIN_LEFT - MARGIN_RIGHT
    # 粗略均分；不依赖客户模板
    try:
        from docx.shared import Cm as _Cm

        table.columns[0].width = _Cm(content_w * 0.55)
        table.columns[1].width = _Cm(content_w * 0.45)
    except Exception:
        pass

    c0, c1 = table.rows[0].cells
    for c in (c0, c1):
        _set_cell_no_border(c)
        c.text = ""

    p0 = c0.paragraphs[0]
    set_paragraph_format(p0, first_indent=Pt(0), space_before=SP_HALF, space_after=0)
    # 居左空一字
    r0 = p0.add_run("　" + doc_no)
    set_run_font(r0, SZ_SAN, fonts["fang"], bold=False)

    p1 = c1.paragraphs[0]
    set_paragraph_format(p1, first_indent=Pt(0), space_before=SP_HALF, space_after=0, align=WD_ALIGN_PARAGRAPH.RIGHT)
    r1 = p1.add_run(f"签发人：{issuer}　")
    set_run_font(r1, SZ_SAN, fonts["fang"], bold=False)


def add_banotou(doc: Document, fonts: dict[str, str], fields: BanotouFields) -> None:
    """绘制版头：份号/密级/紧急程度 → 发文机关标志 → 文号（及签发人）→ 分隔线。

    style=hongtou → 标志与分隔线为红色；baitou → 均为黑色。
    style=none 时本函数不应被调用。不绘制公章。
    """
    if fields.style == "none":
        return
    mark_color = C_RED if fields.style == "hongtou" else C_BLACK
    line_hex = "FF0000" if fields.style == "hongtou" else "000000"

    top_bits = []
    if fields.copies.strip():
        top_bits.append(fields.copies.strip() if fields.copies.strip().isdigit() else f"份号：{fields.copies.strip()}")
    if fields.secrecy.strip():
        top_bits.append(fields.secrecy.strip())
    if fields.urgency.strip():
        top_bits.append(fields.urgency.strip())
    if top_bits:
        p = doc.add_paragraph()
        set_paragraph_format(p, first_indent=Pt(0), space_before=0, space_after=SP_HALF, align=WD_ALIGN_PARAGRAPH.LEFT)
        r = p.add_run("　".join(top_bits) if len(top_bits) == 1 else "　　".join(top_bits))
        set_run_font(r, SZ_SAN, fonts["hei"] if fields.secrecy else fonts["fang"], bold=False)

    mark = fields.agency_mark.strip() or "××单位文件"
    p_mark = doc.add_paragraph()
    set_paragraph_format(
        p_mark,
        first_indent=Pt(0),
        space_before=SP_LINE,
        space_after=SP_HALF,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        line=LINE_HONGTOU,
    )
    r_mark = p_mark.add_run(mark)
    set_run_font(r_mark, SZ_HONGTOU, fonts["xiaobiao"], bold=False, color=mark_color)

    doc_no = fields.doc_number.strip() or "{文号待补}"
    issuer = fields.issuer.strip()
    if issuer:
        add_doc_number_and_issuer(doc, fonts, doc_no, issuer)
    else:
        p = doc.add_paragraph()
        set_paragraph_format(p, first_indent=Pt(0), space_before=SP_HALF, space_after=0, align=WD_ALIGN_PARAGRAPH.CENTER)
        r = p.add_run(doc_no)
        set_run_font(r, SZ_SAN, fonts["fang"], bold=False)

    add_banotou_separator(doc, color_hex=line_hex)


def add_hongtou(doc: Document, fonts: dict[str, str], fields: BanotouFields) -> None:
    """兼容旧名：按 fields.style 绘制版头（默认红头）。"""
    if not fields.style or fields.style == "hongtou":
        fields = BanotouFields(**{**fields.__dict__, "style": "hongtou"})
    add_banotou(doc, fonts, fields)


def add_title(doc: Document, text: str, fonts: dict[str, str]) -> None:
    p = doc.add_paragraph()
    set_paragraph_format(
        p,
        first_indent=Pt(0),
        space_before=SP_LINE,
        space_after=SP_LINE,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        line=LINE_TITLE,
    )
    r = p.add_run(text.strip())
    set_run_font(r, SZ_ER, fonts["xiaobiao"], bold=False)


def add_main_to(doc: Document, text: str, fonts: dict[str, str]) -> None:
    """主送：顶格，全角冒号结尾。"""
    s = text.strip()
    if not s.endswith("：") and s.endswith(":"):
        s = s[:-1] + "："
    elif not s.endswith("："):
        s = s + "："
    p = doc.add_paragraph()
    set_paragraph_format(p, first_indent=Pt(0), space_before=0, space_after=SP_HALF, align=WD_ALIGN_PARAGRAPH.LEFT)
    r = p.add_run(s)
    set_run_font(r, SZ_SAN, fonts["fang"], bold=False)


def add_l1(doc: Document, text: str, fonts: dict[str, str]) -> None:
    p = doc.add_paragraph()
    set_paragraph_format(
        p, first_indent=Pt(0), space_before=SP_LINE, space_after=SP_HALF, align=WD_ALIGN_PARAGRAPH.LEFT
    )
    r = p.add_run(text.strip())
    set_run_font(r, SZ_SAN, fonts["hei"], bold=False)


def add_l2(doc: Document, text: str, fonts: dict[str, str]) -> None:
    p = doc.add_paragraph()
    set_paragraph_format(
        p, first_indent=Pt(0), space_before=SP_HALF, space_after=0, align=WD_ALIGN_PARAGRAPH.LEFT
    )
    r = p.add_run(text.strip())
    set_run_font(r, SZ_SAN, fonts["kai"], bold=False)


def add_body_or_l3(doc: Document, text: str, fonts: dict[str, str]) -> None:
    """正文自然段或 1./（1）：首行缩进 2 字符、回行顶格、仿宋不加粗。"""
    p = doc.add_paragraph()
    set_paragraph_format(
        p,
        first_indent=INDENT_2CHARS,
        left_indent=Pt(0),
        space_before=0,
        space_after=0,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    )
    r = p.add_run(text.strip())
    set_run_font(r, SZ_SAN, fonts["fang"], bold=False)


# 「附件：」三字宽度约等于 3 个汉字；续行与附件名称首字对齐
INDENT_ATTACH_CONT = Pt(48)


def add_attach_block(doc: Document, items: list[str], fonts: dict[str, str]) -> None:
    """附件说明正规排法：首行「附件：1. …」，续行「2. …」与名称首字对齐；名称后无句号。"""
    cleaned: list[str] = []
    for it in items:
        s = re.sub(r"[。．.]+$", "", it.strip())
        s = re.sub(r"^附件[：:]\s*", "", s)
        if s:
            cleaned.append(s)
    if not cleaned:
        return
    for i, s in enumerate(cleaned):
        p = doc.add_paragraph()
        if i == 0:
            set_paragraph_format(
                p, first_indent=INDENT_2CHARS, space_before=SP_LINE, space_after=0, align=WD_ALIGN_PARAGRAPH.LEFT
            )
            r = p.add_run(f"附件：{s}")
        else:
            set_paragraph_format(
                p,
                first_indent=Pt(0),
                left_indent=INDENT_ATTACH_CONT,
                space_before=0,
                space_after=0,
                align=WD_ALIGN_PARAGRAPH.LEFT,
            )
            r = p.add_run(s)
        set_run_font(r, SZ_SAN, fonts["fang"], bold=False)


def add_attach_line(doc: Document, payload: str, fonts: dict[str, str]) -> None:
    """单条附件（兼容旧调用）；多条请用 add_attach_block。"""
    add_attach_block(doc, [payload], fonts)


def add_signoff(
    doc: Document,
    org: str,
    date: str,
    fonts: dict[str, str],
    *,
    seal_placeholder: bool = False,
) -> None:
    """署名在上、成文日期在下；右空四字。可选「（印章）」文字占位（不画假章）。"""
    sp = doc.add_paragraph()
    set_paragraph_format(sp, first_indent=Pt(0), space_before=SP_LINE, space_after=0)

    if org.strip():
        p = doc.add_paragraph()
        set_paragraph_format(p, first_indent=Pt(0), align=WD_ALIGN_PARAGRAPH.RIGHT, space_before=0, space_after=0)
        r = p.add_run(org.strip() + "　　　　")
        set_run_font(r, SZ_SAN, fonts["fang"], bold=False)

    if seal_placeholder:
        p_seal = doc.add_paragraph()
        set_paragraph_format(p_seal, first_indent=Pt(0), align=WD_ALIGN_PARAGRAPH.RIGHT, space_before=0, space_after=0)
        rs = p_seal.add_run("（印章）　　　　")
        set_run_font(rs, SZ_SAN, fonts["fang"], bold=False)

    d = parse_wenshu_date(date) or date.strip()
    p2 = doc.add_paragraph()
    set_paragraph_format(p2, first_indent=Pt(0), align=WD_ALIGN_PARAGRAPH.RIGHT, space_before=0, space_after=0)
    r2 = p2.add_run(d + "　　　　")
    set_run_font(r2, SZ_SAN, fonts["fang"], bold=False)


def add_note(doc: Document, text: str, fonts: dict[str, str]) -> None:
    s = text.strip()
    if not (s.startswith("（") and s.endswith("）")):
        s = f"（{s}）"
    p = doc.add_paragraph()
    set_paragraph_format(
        p, first_indent=INDENT_2CHARS, space_before=0, space_after=0, align=WD_ALIGN_PARAGRAPH.LEFT
    )
    r = p.add_run(s)
    set_run_font(r, SZ_SAN, fonts["fang"], bold=False)


def add_black_separator(doc: Document, *, space_before: float = SP_LINE) -> None:
    """版记分隔线（黑色，与版心同宽意图）。"""
    p = doc.add_paragraph()
    set_paragraph_format(p, first_indent=Pt(0), space_before=space_before, space_after=SP_HALF, line=Pt(10))
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "12")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "000000")
    pBdr.append(bottom)
    pPr.append(pBdr)


def add_banji_lines(doc: Document, lines: Iterable[str], fonts: dict[str, str]) -> None:
    """版记：先黑分隔线；抄送左右各空一字、回行与冒号后首字对齐意图；印发机关/日期同行。"""
    nonempty = [ln.strip() for ln in lines if ln.strip()]
    if not nonempty:
        return
    add_black_separator(doc)
    for s in nonempty:
        # 抄送：回行缩进到冒号后（「抄送：」约 3 字）
        p = doc.add_paragraph()
        if s.startswith("抄送：") or s.startswith("抄送:"):
            body = re.sub(r"^抄送[:：]\s*", "", s)
            set_paragraph_format(p, first_indent=Pt(0), space_before=0, space_after=0, line=Pt(22))
            r = p.add_run(f"　抄送：{body}　")
            set_run_font(r, SZ_SI, fonts["fang"], bold=False)
        elif "印发" in s or re.search(r"\d{4}年", s):
            # 印发机关左空一字、日期右空一字：无框双栏
            set_paragraph_format(p, first_indent=Pt(0), space_before=0, space_after=0, line=Pt(22))
            # 若写成「机关　日期」或「机关|日期」
            if "|" in s:
                left, right = [x.strip() for x in s.split("|", 1)]
            elif "　" in s:
                parts = [x for x in s.split("　") if x]
                left, right = (parts[0], parts[-1]) if len(parts) >= 2 else (s, "")
            else:
                left, right = s, ""
            if right:
                # 用一段左右排布近似
                r = p.add_run(f"　{left}")
                set_run_font(r, SZ_SI, fonts["fang"], bold=False)
                # 右侧日期：另起用右对齐段更清晰
                p2 = doc.add_paragraph()
                set_paragraph_format(p2, first_indent=Pt(0), align=WD_ALIGN_PARAGRAPH.RIGHT, space_before=0, space_after=0, line=Pt(22))
                r2 = p2.add_run(f"{right}　")
                set_run_font(r2, SZ_SI, fonts["fang"], bold=False)
                continue
            r = p.add_run(f"　{s}　")
            set_run_font(r, SZ_SI, fonts["fang"], bold=False)
        else:
            set_paragraph_format(p, first_indent=Pt(0), space_before=0, space_after=0, line=Pt(22))
            r = p.add_run(f"　{s}　")
            set_run_font(r, SZ_SI, fonts["fang"], bold=False)
    # 末条分隔线
    add_black_separator(doc, space_before=SP_HALF)


def parse_md_table(lines: list[str]) -> list[list[str]]:
    rows = []
    for line in lines:
        if re.match(r"^\|[\s\-:|]+\|$", line.strip()):
            continue
        rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    return rows


def _cm_to_dxa(cm: float) -> int:
    return int(round(cm * 1440 / 2.54))


def _set_tbl_widths(table, widths_cm: list[float]) -> None:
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
    tbl.insert(list(tbl).index(tblPr) + 1, grid)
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


def _cell_border(cell, sz: str = "4") -> None:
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


def _v_align_center(cell) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    v = OxmlElement("w:vAlign")
    v.set(qn("w:val"), "center")
    tcPr.append(v)


def add_table(doc: Document, rows: list[list[str]], fonts: dict[str, str], *, caption: str | None = None) -> None:
    if caption:
        p = doc.add_paragraph()
        set_paragraph_format(p, first_indent=Pt(0), space_before=SP_HALF, space_after=SP_HALF, align=WD_ALIGN_PARAGRAPH.CENTER)
        r = p.add_run(caption.strip())
        set_run_font(r, SZ_XIAOSI, fonts["hei"], bold=False)
    if not rows:
        return
    ncols = max(len(r) for r in rows)
    norm = [list(r) + [""] * (ncols - len(r)) for r in rows]
    content_w = 21.0 - MARGIN_LEFT - MARGIN_RIGHT
    widths = [content_w / ncols] * ncols
    table = doc.add_table(rows=len(norm), cols=ncols)
    _set_tbl_widths(table, widths)
    for ri, row in enumerate(norm):
        for ci in range(ncols):
            raw = row[ci]
            cell = table.rows[ri].cells[ci]
            cell.text = ""
            _v_align_center(cell)
            _cell_border(cell)
            p = cell.paragraphs[0]
            set_paragraph_format(p, first_indent=Pt(0), space_before=0, space_after=0, line=Pt(20))
            run = p.add_run(raw)
            is_header = ri == 0
            set_run_font(run, SZ_XIAOSI, fonts["hei"] if is_header else fonts["fang"], bold=is_header)
            if is_header:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            elif re.fullmatch(r"[-+]?\d[\d,.]*%?", raw.strip()):
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
