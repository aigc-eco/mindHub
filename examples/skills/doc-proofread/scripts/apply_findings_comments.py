#!/usr/bin/env python3
"""把校对 findings.json 写成 Word 审阅批注（python-docx≥1.2）。

findings 项：
  {"anchor": "原文精确子串", "comment": "批注正文", "index": 0}

Usage:
  python apply_findings_comments.py --docx in.docx --findings findings.json --out out.docx
  python apply_findings_comments.py --docx in.docx --findings findings.json --dry-run
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph


@dataclass
class Hit:
    label: str
    paragraph: Paragraph
    offset: int
    preview: str


def _walk(parent, prefix: str = "body"):
    if hasattr(parent, "paragraphs"):
        for i, p in enumerate(parent.paragraphs):
            yield f"{prefix}/p{i}", p
    if hasattr(parent, "tables"):
        for ti, table in enumerate(parent.tables):
            yield from _walk_table(table, f"{prefix}/t{ti}")


def _walk_table(table: Table, prefix: str):
    for ri, row in enumerate(table.rows):
        for ci, cell in enumerate(row.cells):
            cell_prefix = f"{prefix}/r{ri}c{ci}"
            for i, p in enumerate(cell.paragraphs):
                yield f"{cell_prefix}/p{i}", p
            for ni, nested in enumerate(cell.tables):
                yield from _walk_table(nested, f"{cell_prefix}/nt{ni}")


def find_hits(doc: Document, needle: str) -> list[Hit]:
    hits: list[Hit] = []
    if not needle:
        return hits
    for label, para in _walk(doc):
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


def _runs_covering(para: Paragraph, needle: str, offset: int):
    full = para.text or ""
    if full[offset : offset + len(needle)] != needle:
        return None
    mapping: list[tuple[int, int]] = []
    for ri, run in enumerate(para.runs):
        for oi in range(len(run.text or "")):
            mapping.append((ri, oi))
    if len(mapping) != len(full):
        return None
    end = offset + len(needle)
    if end > len(mapping):
        return None
    return para.runs[mapping[offset][0] : mapping[end - 1][0] + 1]


def add_one(doc: Document, *, anchor: str, comment: str, index: int, author: str, initials: str) -> Hit:
    hits = find_hits(doc, anchor)
    if not hits:
        raise ValueError(f"未找到锚点：{anchor[:60]}")
    if index < 0 or index >= len(hits):
        raise ValueError(f"index={index} 越界（命中 {len(hits)}）")
    hit = hits[index]
    runs = _runs_covering(hit.paragraph, anchor, hit.offset)
    if not runs:
        if hit.paragraph.runs:
            runs = [hit.paragraph.runs[0]]
        else:
            raise ValueError(f"无 run：{hit.label}")
    doc.add_comment(runs, text=comment, author=author, initials=initials)
    return hit


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--docx", type=Path, required=True)
    ap.add_argument("--findings", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--author", default="校对助手")
    ap.add_argument("--initials", default="PR")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not hasattr(Document(), "add_comment"):
        print("error: 需要 python-docx>=1.2.0", file=sys.stderr)
        return 2
    if not args.docx.exists() or not args.findings.exists():
        print("missing docx 或 findings", file=sys.stderr)
        return 1

    findings = json.loads(args.findings.read_text(encoding="utf-8"))
    if not isinstance(findings, list):
        print("findings 须为 JSON 数组", file=sys.stderr)
        return 1

    if args.dry_run:
        doc = Document(str(args.docx))
        ok = True
        for i, it in enumerate(findings):
            anchor = (it.get("anchor") or "").strip()
            hits = find_hits(doc, anchor)
            print(f"[{i}] hits={len(hits)} anchor={anchor!r}")
            for j, h in enumerate(hits[:3]):
                print(f"    #{j} {h.label}: {h.preview}")
            if not hits:
                ok = False
        return 0 if ok else 1

    out = args.out or args.docx
    if out.resolve() != args.docx.resolve():
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(args.docx, out)

    doc = Document(str(out))
    added = 0
    for i, it in enumerate(findings):
        if not isinstance(it, dict):
            continue
        anchor = (it.get("anchor") or "").strip()
        comment = (it.get("comment") or "").strip()
        index = int(it.get("index") or 0)
        if not anchor or not comment:
            print(f"[{i}] skip empty", file=sys.stderr)
            continue
        try:
            hit = add_one(
                doc,
                anchor=anchor,
                comment=comment,
                index=index,
                author=it.get("author") or args.author,
                initials=it.get("initials") or args.initials,
            )
            print(f"OK [{i}] @{hit.label}")
            added += 1
        except ValueError as e:
            print(f"FAIL [{i}] {e}", file=sys.stderr)

    doc.save(str(out))
    print(f"done added={added}/{len(findings)} -> {out}")
    return 0 if added else 1


if __name__ == "__main__":
    raise SystemExit(main())
