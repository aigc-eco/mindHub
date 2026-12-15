#!/usr/bin/env python3
"""Agent 原语：在 Word 任意锚点插批注（不绑定风险 JSON）。

单条：
  python add_docx_comment.py --docx report.docx \\
    --anchor "资产负债率" --comment "材料内核查：见年报附注X" --out report.docx

多条（JSON 数组文件，每项 anchor/comment，可选 index/author）：
  python add_docx_comment.py --docx report.docx --batch comments.json --out report.docx

先查命中（不写文件）：
  python add_docx_comment.py --docx report.docx --anchor "短期偿债" --dry-run
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from docx import Document

from lib_docx_comment import add_comment_at, find_hits, require_comment_api


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--docx", required=True, type=Path)
    ap.add_argument("--out", type=Path, help="默认覆盖 --docx")
    ap.add_argument("--anchor", help="要挂批注的原文（精确子串）")
    ap.add_argument("--comment", help="批注正文")
    ap.add_argument("--index", type=int, default=0, help="第几次命中（从 0）")
    ap.add_argument("--batch", type=Path, help="JSON 数组 [{anchor,comment,index?}, …]")
    ap.add_argument("--author", default="尽调助手")
    ap.add_argument("--initials", default="DD")
    ap.add_argument("--dry-run", action="store_true", help="只打印命中，不写批注")
    args = ap.parse_args()

    if not args.docx.exists():
        print(f"missing {args.docx}", file=sys.stderr)
        return 1

    try:
        require_comment_api()
    except RuntimeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    jobs: list[dict] = []
    if args.batch:
        raw = json.loads(args.batch.read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            print("batch 须为 JSON 数组", file=sys.stderr)
            return 1
        jobs = raw
    elif args.anchor:
        jobs = [
            {
                "anchor": args.anchor,
                "comment": args.comment or "",
                "index": args.index,
            }
        ]
    else:
        print("提供 --anchor/--comment 或 --batch", file=sys.stderr)
        return 1

    if args.dry_run:
        doc = Document(str(args.docx))
        any_hit = False
        for i, job in enumerate(jobs):
            anchor = (job.get("anchor") or "").strip()
            hits = find_hits(doc, anchor)
            any_hit = any_hit or bool(hits)
            print(f"[{i}] anchor={anchor!r} hits={len(hits)}")
            for j, h in enumerate(hits[:5]):
                print(f"    #{j} {h.label}: …{h.preview}…")
        return 0 if any_hit else 1

    out = args.out or args.docx
    if out.resolve() != args.docx.resolve():
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(args.docx, out)

    doc = Document(str(out))
    ok = 0
    for i, job in enumerate(jobs):
        if not isinstance(job, dict):
            print(f"[{i}] skip: not object", file=sys.stderr)
            continue
        anchor = (job.get("anchor") or "").strip()
        comment = (job.get("comment") or "").strip()
        index = int(job.get("index") or 0)
        author = job.get("author") or args.author
        initials = job.get("initials") or args.initials
        if args.batch and not comment:
            print(f"[{i}] skip: empty comment", file=sys.stderr)
            continue
        if not args.batch and not comment:
            print("单条模式必须给 --comment", file=sys.stderr)
            return 1
        try:
            hit = add_comment_at(
                doc,
                anchor=anchor,
                comment=comment,
                index=index,
                author=str(author),
                initials=str(initials),
            )
            print(f"OK [{i}] @{hit.label} anchor={anchor[:40]!r}")
            ok += 1
        except ValueError as e:
            print(f"FAIL [{i}] {e}", file=sys.stderr)

    doc.save(str(out))
    print(f"done added={ok}/{len(jobs)} -> {out}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
