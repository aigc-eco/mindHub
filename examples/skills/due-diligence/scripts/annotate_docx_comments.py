#!/usr/bin/env python3
"""按风险 JSON 批量插批注（自动化路径）。

Agent 若要「自己选锚点写批注」，用 add_docx_comment.py，不要改本脚本。

Usage:
  python annotate_docx_comments.py --docx report.docx --risks risks.json
  python annotate_docx_comments.py --dir /path/to/dd_output
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from docx import Document

from lib_docx_comment import add_comment_at, require_comment_api

LIGHT_ZH = {
    "red": "重大关注",
    "yellow": "需关注",
    "green": "观察",
}
DIM_ZH = {
    "finance_profit": "财务·盈利",
    "finance_solvency": "财务·偿债",
    "finance_cash": "财务·现金流",
    "finance_ops": "财务·营运",
    "commercial": "业务",
    "legal": "法律合规",
    "mgmt": "治理",
    "sentiment": "舆情",
    "tax": "税务",
    "it": "信息技术",
    "esg": "ESG",
    "hr": "人力",
    "abc": "反腐合规",
    "other": "其他",
}


def _anchor_candidates(title: str) -> list[str]:
    t = (title or "").strip()
    if not t:
        return []
    out: list[str] = []
    seen: set[str] = set()

    def add(s: str):
        s = s.strip()
        if len(s) < 4 or s in seen:
            return
        seen.add(s)
        out.append(s)

    add(t)
    bare = re.sub(r"（[^）]*）|\([^)]*\)", "", t).strip(" ，,;；")
    add(bare)
    for sep in ("：", ":", "——", "—", "-"):
        if sep in bare:
            add(bare.split(sep, 1)[0])
            break
    if len(bare) > 12:
        add(bare[:12])
    return out


def _comment_body(item: dict) -> str:
    light = (item.get("light") or "").lower()
    tag = LIGHT_ZH.get(light, light or "关注")
    if item.get("veto"):
        tag = "一票否决"
    dim = DIM_ZH.get(item.get("dimension") or "", item.get("dimension") or "")
    lines = [f"【{tag}】{item.get('title') or item.get('id') or ''}"]
    if dim:
        lines.append(f"维度：{dim}")
    sev, lik, urg, pri = (
        item.get("severity"),
        item.get("likelihood"),
        item.get("urgency"),
        item.get("priority_score"),
    )
    scores = []
    if sev is not None:
        scores.append(f"严重性{sev}")
    if lik is not None:
        scores.append(f"可能性{lik}")
    if urg is not None:
        scores.append(f"紧迫性{urg}")
    if pri is not None:
        scores.append(f"优先级{pri}")
    if scores:
        lines.append("评分：" + " / ".join(scores))
    summary = (item.get("summary") or "").strip()
    if summary:
        lines.append(summary)
    rec = (item.get("recommendation") or "").strip()
    if rec:
        lines.append(f"建议：{rec}")
    eids = item.get("evidence_ids") or []
    if isinstance(eids, list) and eids:
        lines.append("证据：" + "；".join(str(x) for x in eids[:8]))
    rid = item.get("id")
    if rid:
        lines.append(f"风险ID：{rid}")
    return "\n".join(lines)


def annotate_docx(
    docx_path: Path,
    risks: dict,
    *,
    out_path: Path | None = None,
    lights: set[str] | None = None,
    author: str = "尽调助手",
    initials: str = "DD",
    include_green: bool = False,
) -> dict:
    require_comment_api()
    lights = {x.lower() for x in (lights or {"red", "yellow"})}
    if include_green:
        lights.add("green")

    items = risks.get("risk_items") or []
    if not isinstance(items, list):
        raise ValueError("risks.risk_items 须为数组")

    doc = Document(str(docx_path))
    added = 0
    skipped: list[str] = []
    errors: list[str] = []

    for it in items:
        if not isinstance(it, dict):
            continue
        light = (it.get("light") or "").lower()
        if not it.get("veto") and light not in lights:
            skipped.append(f"{it.get('id')}:light={light}")
            continue
        title = (it.get("title") or "").strip()
        if not title:
            skipped.append(f"{it.get('id')}:no-title")
            continue

        body = _comment_body(it)
        placed = False
        last_err = ""
        for cand in _anchor_candidates(title):
            try:
                add_comment_at(
                    doc,
                    anchor=cand,
                    comment=body,
                    index=0,
                    author=author,
                    initials=initials,
                )
                added += 1
                placed = True
                break
            except ValueError as e:
                last_err = str(e)
                continue
        if not placed:
            skipped.append(f"{it.get('id')}:anchor-miss:{title[:24]} ({last_err})")

    dest = out_path or docx_path
    dest.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(dest))
    return {"added": added, "skipped": skipped, "errors": errors, "out": str(dest)}


def main() -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from artifact_paths import resolve

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dir", type=Path)
    ap.add_argument("--docx", type=Path)
    ap.add_argument("--risks", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--lights", default="red,yellow")
    ap.add_argument("--include-green", action="store_true")
    ap.add_argument("--author", default="尽调助手")
    ap.add_argument("--initials", default="DD")
    args = ap.parse_args()

    docx_p = args.docx
    risks_p = args.risks
    if args.dir:
        docx_p = docx_p or resolve(args.dir, "report_docx")
        risks_p = risks_p or resolve(args.dir, "risks")
    if not docx_p or not docx_p.exists():
        print("missing docx", file=sys.stderr)
        return 1
    if not risks_p or not risks_p.exists():
        print("missing risks", file=sys.stderr)
        return 1

    risks = json.loads(risks_p.read_text(encoding="utf-8"))
    lights = {x.strip().lower() for x in args.lights.split(",") if x.strip()}
    try:
        result = annotate_docx(
            docx_p,
            risks,
            out_path=args.out,
            lights=lights,
            author=args.author,
            initials=args.initials,
            include_green=args.include_green,
        )
    except RuntimeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    print(
        f"OK comments added={result['added']} "
        f"skipped={len(result['skipped'])} errors={len(result['errors'])} -> {result['out']}"
    )
    for s in result["skipped"][:12]:
        print(f"  skip {s}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
