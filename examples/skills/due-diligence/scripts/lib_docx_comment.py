#!/usr/bin/env python3
"""Word 批注底层能力（python-docx≥1.2）。供 Agent 原语与风险批注共用。"""
from __future__ import annotations

from dataclasses import dataclass

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph


@dataclass
class Hit:
    label: str
    paragraph: Paragraph
    offset: int
    preview: str


def require_comment_api() -> None:
    if not hasattr(Document(), "add_comment"):
        raise RuntimeError("需要 python-docx>=1.2.0（Document.add_comment）")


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
            preview = body[max(0, pos - 16) : pos + len(needle) + 16].replace("\n", " ")
            hits.append(Hit(label=label, paragraph=para, offset=pos, preview=preview))
            start = pos + max(1, len(needle))
    return hits


def _char_run_map(para: Paragraph) -> list[tuple[int, int]] | None:
    full = para.text or ""
    mapping: list[tuple[int, int]] = []
    for ri, run in enumerate(para.runs):
        text = run.text or ""
        for oi in range(len(text)):
            mapping.append((ri, oi))
    if len(mapping) != len(full):
        return None
    return mapping


def runs_covering(para: Paragraph, needle: str, offset: int):
    full = para.text or ""
    if full[offset : offset + len(needle)] != needle:
        return None
    mapping = _char_run_map(para)
    if mapping is None:
        return None
    end = offset + len(needle)
    if end > len(mapping):
        return None
    first_ri = mapping[offset][0]
    last_ri = mapping[end - 1][0]
    return para.runs[first_ri : last_ri + 1]


def add_comment_at(
    doc: Document,
    *,
    anchor: str,
    comment: str,
    index: int = 0,
    author: str = "尽调助手",
    initials: str = "DD",
) -> Hit:
    """在第 index 次出现的 anchor 文本上插批注。失败抛 ValueError。"""
    require_comment_api()
    anchor = (anchor or "").strip()
    comment = (comment or "").strip()
    if not anchor:
        raise ValueError("anchor 不能为空")
    if not comment:
        raise ValueError("comment 不能为空")
    hits = find_hits(doc, anchor)
    if not hits:
        raise ValueError(f"未找到锚点原文：{anchor[:60]}")
    if index < 0 or index >= len(hits):
        raise ValueError(f"index={index} 越界（共 {len(hits)} 处命中）")
    hit = hits[index]
    runs = runs_covering(hit.paragraph, anchor, hit.offset)
    if not runs:
        if hit.paragraph.runs:
            runs = [hit.paragraph.runs[0]]
        else:
            raise ValueError(f"无法映射 run：{hit.label}")
    doc.add_comment(runs, text=comment, author=author, initials=initials)
    return hit
