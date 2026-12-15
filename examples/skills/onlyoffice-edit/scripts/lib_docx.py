"""Shared helpers for docx find/replace (python-docx 1.2+)."""
from __future__ import annotations

from dataclasses import dataclass

from docx import Document
from docx.enum.text import WD_COLOR_INDEX
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.table import Table
from docx.text.paragraph import Paragraph


@dataclass
class Hit:
    label: str
    paragraph: Paragraph
    offset: int
    preview: str


def walk_paragraphs(parent, prefix: str = "body"):
    if hasattr(parent, "paragraphs"):
        for i, p in enumerate(parent.paragraphs):
            yield f"{prefix}/p{i}", p
    if hasattr(parent, "tables"):
        for ti, table in enumerate(parent.tables):
            yield from walk_table(table, f"{prefix}/t{ti}")


def walk_table(table: Table, prefix: str):
    for ri, row in enumerate(table.rows):
        for ci, cell in enumerate(row.cells):
            cell_prefix = f"{prefix}/r{ri}c{ci}"
            for i, p in enumerate(cell.paragraphs):
                yield f"{cell_prefix}/p{i}", p
            for ni, nested in enumerate(cell.tables):
                yield from walk_table(nested, f"{cell_prefix}/nt{ni}")


def find_hits(doc: Document, needle: str) -> list[Hit]:
    hits: list[Hit] = []
    if not needle:
        return hits
    for label, para in walk_paragraphs(doc):
        if not isinstance(para, Paragraph):
            continue
        body = para.text or ""
        start = 0
        while True:
            pos = body.find(needle, start)
            if pos < 0:
                break
            preview = body[max(0, pos - 20) : pos + len(needle) + 20].replace("\n", " ")
            hits.append(Hit(label=label, paragraph=para, offset=pos, preview=preview))
            start = pos + max(1, len(needle))
    return hits


def _char_run_map(para: Paragraph) -> list[tuple[int, int]] | None:
    """Map each char of para.text to (run_index, offset). None if mismatch."""
    full = para.text or ""
    mapping: list[tuple[int, int]] = []
    for ri, run in enumerate(para.runs):
        text = run.text or ""
        for oi in range(len(text)):
            mapping.append((ri, oi))
    if len(mapping) != len(full):
        return None
    return mapping


def runs_covering(para: Paragraph, old: str, offset: int | None = None):
    full = para.text or ""
    idx = full.find(old) if offset is None else offset
    if idx < 0 or old not in full[idx : idx + len(old)]:
        if offset is not None and full[offset : offset + len(old)] != old:
            return None
        if offset is None:
            return None
    mapping = _char_run_map(para)
    if mapping is None:
        return None
    end = idx + len(old)
    if end > len(mapping):
        return None
    first_ri = mapping[idx][0]
    last_ri = mapping[end - 1][0]
    return para.runs[first_ri : last_ri + 1]


def replace_in_paragraph(para: Paragraph, old: str, new: str, offset: int | None = None) -> bool:
    """Replace one occurrence. Prefer exact offset when provided."""
    full = para.text or ""
    idx = offset if offset is not None else full.find(old)
    if idx is None or idx < 0:
        return False
    if full[idx : idx + len(old)] != old:
        return False

    runs = para.runs
    if not runs:
        return False

    mapping = _char_run_map(para)
    if mapping is None:
        if full == old:
            runs[0].text = new
            for r in runs[1:]:
                r.text = ""
            return True
        return False

    end_map = idx + len(old)
    first_ri, first_off = mapping[idx]
    last_ri, last_off = mapping[end_map - 1]

    if first_ri == last_ri:
        run = runs[first_ri]
        t = run.text or ""
        run.text = t[:first_off] + new + t[first_off + len(old) :]
        return True

    first = runs[first_ri]
    last = runs[last_ri]
    prefix = (first.text or "")[:first_off]
    suffix = (last.text or "")[last_off + 1 :]
    first.text = prefix + new
    for ri in range(first_ri + 1, last_ri):
        runs[ri].text = ""
    last.text = suffix
    return True


def delete_in_paragraph(para: Paragraph, old: str, offset: int | None = None) -> bool:
    return replace_in_paragraph(para, old, "", offset=offset)


def insert_after_in_paragraph(para: Paragraph, old: str, insert: str, offset: int | None = None) -> bool:
    return replace_in_paragraph(para, old, old + insert, offset=offset)


def set_run_highlight(run, color_name: str = "YELLOW"):
    color = getattr(WD_COLOR_INDEX, color_name.upper(), WD_COLOR_INDEX.YELLOW)
    run.font.highlight_color = color


def ensure_rPr(run):
    r = run._element
    rPr = r.get_or_add_rPr()
    return rPr


HEADING_STYLES = {f"Heading {i}" for i in range(1, 10)} | {"Title", "Subtitle"}


def list_outline(doc: Document) -> list[dict]:
    out = []
    for i, p in enumerate(doc.paragraphs):
        style = p.style.name if p.style is not None else ""
        if style in HEADING_STYLES or style.startswith("Heading"):
            out.append({"index": i, "style": style, "text": (p.text or "").strip()})
    return out


def heading_block_range(doc: Document, heading_text: str) -> tuple[int, int] | None:
    """Return [start, end) paragraph indices for a heading section."""
    paras = doc.paragraphs
    start = None
    start_level = 99
    for i, p in enumerate(paras):
        style = p.style.name if p.style is not None else ""
        text = (p.text or "").strip()
        if text == heading_text.strip() and (style in HEADING_STYLES or style.startswith("Heading")):
            start = i
            try:
                start_level = int(style.split()[-1])
            except ValueError:
                start_level = 1
            break
    if start is None:
        return None
    end = len(paras)
    for j in range(start + 1, len(paras)):
        style = paras[j].style.name if paras[j].style is not None else ""
        if style.startswith("Heading"):
            try:
                lvl = int(style.split()[-1])
            except ValueError:
                lvl = 1
            if lvl <= start_level:
                end = j
                break
        if style == "Title":
            end = j
            break
    return start, end
