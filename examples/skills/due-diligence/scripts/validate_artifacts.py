#!/usr/bin/env python3
"""Validate DD artifacts: JSON schema + 04_report.md 文面/格式 + 可选 docx 结构.

Usage:
  python validate_artifacts.py --dir /workspace/output/dd/acme
  python validate_artifacts.py --dir /path --skip-report   # 仅 JSON
  python validate_artifacts.py --dir /path --docx          # 含 docx 结构
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "references" / "schemas"

RE_TABLE_CAPTION = re.compile(r"^表[\d一二三四五六七八九十附]+[-－—]\d+")
RE_NUMERIC_BOLD = re.compile(r"\*\*[-+]?\d[\d,.]*%?\*\*")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def check_fields(doc: dict) -> list[str]:
    errs: list[str] = []
    for k in ("subject", "extracted_at", "fields"):
        if k not in doc:
            errs.append(f"01_fields missing `{k}`")
    if not isinstance(doc.get("fields"), list):
        return errs
    red_missing = []
    for i, f in enumerate(doc["fields"]):
        if not isinstance(f, dict):
            errs.append(f"fields[{i}] not object")
            continue
        for req in ("key", "label", "status"):
            if req not in f:
                errs.append(f"fields[{i}] missing `{req}`")
        st = f.get("status")
        if st not in ("ok", "NOT_FOUND", "NOT_QUERIED", "partial"):
            errs.append(f"fields[{i}] bad status={st}")
        if f.get("miss_impact") == "red" and st == "NOT_FOUND":
            red_missing.append(f.get("key"))
        if st == "ok" and not f.get("evidence"):
            errs.append(f"fields[{i}] status=ok but evidence empty ({f.get('key')})")
    if red_missing and not doc.get("halted"):
        errs.append(f"red NOT_FOUND {red_missing} but halted!=true")
    return errs


def check_ratios(doc: dict) -> list[str]:
    errs: list[str] = []
    for k in ("computed_at", "inputs", "ratios", "lights"):
        if k not in doc:
            errs.append(f"02_ratios missing `{k}`")
    return errs


def check_risks(doc: dict) -> list[str]:
    errs: list[str] = []
    for k in ("subject", "scored_at", "composite_score", "risk_level", "risk_items"):
        if k not in doc:
            errs.append(f"03_risk_items missing `{k}`")
    level = doc.get("risk_level")
    if level not in ("low", "medium", "elevated", "high_veto", "halted", None):
        errs.append(f"bad risk_level={level}")
    items = doc.get("risk_items") or []
    if not isinstance(items, list):
        errs.append("risk_items not array")
        return errs
    for i, it in enumerate(items):
        if not isinstance(it, dict):
            errs.append(f"risk_items[{i}] not object")
            continue
        for req in ("id", "title", "dimension", "light", "evidence_ids"):
            if req not in it:
                errs.append(f"risk_items[{i}] missing `{req}`")
        light = it.get("light")
        eids = it.get("evidence_ids") or []
        if light in ("yellow", "red") and (not isinstance(eids, list) or len(eids) < 1):
            errs.append(f"risk_items[{i}] {light} requires non-empty evidence_ids")
        if it.get("veto") and level not in ("high_veto", "halted"):
            errs.append("veto item present but risk_level not high_veto/halted")
    if doc.get("veto") and level != "high_veto":
        errs.append("veto=true requires risk_level=high_veto")
    return errs


def check_report_md(text: str) -> list[str]:
    """04_report.md 文面/格式门禁（output-style + gbt9704 可机器检查部分）。"""
    errs: list[str] = []
    if "【封面】" not in text or "【/封面】" not in text:
        errs.append("04_report.md 缺少 【封面】…【/封面】")
    # 【落款】可选：有则成对；无则不强制
    has_sign_o = "【落款】" in text
    has_sign_c = "【/落款】" in text
    if has_sign_o != has_sign_c:
        errs.append("【落款】与【/落款】须成对出现（或整段省略）")
    if not re.search(r"^#\s+\S", text, re.M):
        errs.append("04_report.md 缺少一级标题 `# 报告标题`（须由底稿提供，脚本不写死）")
    if not re.search(r"^##\s+目录\s*$", text, re.M):
        errs.append("04_report.md 缺少 `## 目录` 占位")
    if not re.search(r"^##\s+一、", text, re.M):
        errs.append("04_report.md 缺少 `## 一、`")
    # 封面只几栏 → 保一页
    cover_keys_ok = {
        "目标企业",
        "证券代码",
        "统一社会信用代码",
        "报告性质",
        "财务基准日",
        "报告日期",
    }
    if "【封面】" in text and "【/封面】" in text:
        cover = text.split("【封面】", 1)[1].split("【/封面】", 1)[0]
        if "出具单位" in cover:
            errs.append("封面不要写「出具单位」")
        if re.search(r"^##\s+", cover, re.M):
            errs.append("封面内不要写 ## 标题（只许密级 + # 文题 + 固定键）")
        if "|" in cover:
            errs.append("封面内不要表格")
        for ln in cover.splitlines():
            s = ln.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("密级：") or s.startswith("密级:"):
                continue
            if "：" in s or ":" in s:
                key = re.split(r"[：:]", s, 1)[0].strip()
                if key not in cover_keys_ok:
                    errs.append(f"封面多余栏「{key}」（只许：{' / '.join(sorted(cover_keys_ok))}）")
            elif s and not s.startswith("|"):
                errs.append(f"封面非键值行：{s[:40]}")

    # 底稿禁止元话语（与是否落款无关）
    if "<!--" in text or "-->" in text:
        errs.append("底稿禁止 HTML 注释（<!-- -->）；规范只写在 SKILL/references，勿写入交付 md")
    if re.search(r"(Writer\s*注意|Agent\s*注意|给自己的备注|内部提示)", text, re.I):
        errs.append("底稿禁止 Writer/Agent 备忘或内部提示语")

    # 每个 markdown 表前应有表题
    lines = text.replace("\r\n", "\n").split("\n")
    table_starts = [i for i, ln in enumerate(lines) if ln.strip().startswith("|") and i > 0]
    # group consecutive
    i = 0
    while i < len(lines):
        if lines[i].strip().startswith("|"):
            # look back skip blank for caption
            j = i - 1
            while j >= 0 and not lines[j].strip():
                j -= 1
            cap = lines[j].strip() if j >= 0 else ""
            if not RE_TABLE_CAPTION.match(cap):
                errs.append(f"表格缺少表题（行{i+1}前），须 `表章-序　题名`")
            while i < len(lines) and lines[i].strip().startswith("|"):
                i += 1
            continue
        i += 1

    if RE_NUMERIC_BOLD.search(text):
        errs.append("禁止对纯数字/比率包 **（如 **0.55**）")

    # 编号标点：全角点 1．
    if re.search(r"^\d＋|^(\d+)．", text, re.M) or re.search(r"^\d＋", text, re.M):
        errs.append("三级编号勿用全角点「1．」，须半角「1. 」")
    if re.search(r"^（[一二三四五六七八九十]+）、", text, re.M):
        errs.append("二级标题「（一）」后勿加顿号")

    # 流水线话术
    ban = ("skill", "Agent", "流水线", "中间件", "calc_ratios", "weights_profile")
    body = re.sub(r"【封面】.*?【/封面】", "", text, flags=re.S)
    for b in ban:
        if b in body and "工作底稿" not in body[max(0, body.find(b) - 20) : body.find(b) + 20]:
            # allow in 附件底稿索引 filenames
            if b in ("calc_ratios",) and "02_ratios" in body:
                continue
            if any(x in body for x in ("00_sources", "01_fields", "02_ratios", "03_risk")):
                # soft: only flag if in 执行摘要 region
                pass
    if re.search(r"(红灯|绿灯|黄灯|traffic.?light)", text, re.I):
        errs.append("对外文面禁止红/黄/绿灯号用语")

    return errs


def check_report_docx(path: Path) -> list[str]:
    """docx 结构门禁（依赖 python-docx）。"""
    errs: list[str] = []
    try:
        from docx import Document
        from docx.oxml.ns import qn
    except ImportError:
        errs.append("未安装 python-docx，跳过 docx 检查")
        return errs

    d = Document(str(path))
    if len(d.sections) != 3:
        errs.append(f"docx sections={len(d.sections)}，定版须 3（封面/目录/正文）")

    for i, el in enumerate(d.element.body.iter(qn("w:sectPr"))):
        typ = el.find(qn("w:type"))
        v = typ.get(qn("w:val")) if typ is not None else None
        if v != "nextPage":
            errs.append(f"sectPr#{i} type={v}，须 nextPage")

    pb = sum(
        1
        for p in d.paragraphs
        for r in p.runs
        for br in r._r.findall(qn("w:br"))
        if br.get(qn("w:type")) == "page"
    )
    if pb != 0:
        errs.append(f"正文内手工分页符 {pb} 个（定版禁止章章分页）")

    # cover: until first section end
    cover_texts: list[str] = []
    for child in d.element.body.iterchildren():
        tag = child.tag.split("}")[-1]
        if tag == "p":
            t = "".join(x.text or "" for x in child.findall(".//" + qn("w:t")))
            pPr = child.find(qn("w:pPr"))
            if pPr is not None and pPr.find(qn("w:sectPr")) is not None:
                if t.strip():
                    cover_texts.append(t.strip())
                break
            if t.strip():
                cover_texts.append(t.strip())
        elif tag == "tbl":
            cover_texts.append("[table]")
    blob = "\n".join(cover_texts)
    if "出具单位" in blob:
        errs.append("封面含「出具单位」")
    if "目录" in blob:
        errs.append("封面节混入「目录」")

    for t in d.tables:
        c0 = t.rows[0].cells[0].text.strip()
        if c0.rstrip(".").isdigit():
            errs.append("发现用表格冒充 1. 编号列表")
            break

    for p in d.paragraphs:
        t = p.text.strip()
        if re.match(r"^1\.\s+\S", t) and len(t) > 20:
            if p.runs and p.runs[0].bold:
                errs.append(f"三级条款被加粗：{t[:24]}…")
            break

    # 落款可选：有【落款】渲染则可能有出具单位；无则不强制

    return errs


def check_data_consistency(dir_path: Path) -> list[str]:
    """风险 JSON 与报告底稿浅层一致（分数等）。"""
    errs: list[str] = []
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from artifact_paths import resolve

    risks_p = resolve(dir_path, "risks")
    md_p = resolve(dir_path, "report_md")
    if not risks_p or not md_p:
        return errs
    risks = _load(risks_p)
    md = md_p.read_text(encoding="utf-8")
    score = risks.get("composite_score")
    if score is not None and not re.search(rf"\b{re.escape(str(score))}\s*/\s*100\b", md):
        errs.append(f"报告底稿未出现综合分 {score}/100（与风险 JSON 不一致）")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dir", type=Path, help="Directory containing 01/02/03/04")
    ap.add_argument("--fields", type=Path)
    ap.add_argument("--ratios", type=Path)
    ap.add_argument("--risks", type=Path)
    ap.add_argument("--report", type=Path, help="04_report.md")
    ap.add_argument("--skip-report", action="store_true", help="跳过 md/docx 格式检查")
    ap.add_argument("--docx", action="store_true", help="检查 04_report.docx 结构")
    args = ap.parse_args()

    paths = {
        "fields": args.fields,
        "ratios": args.ratios,
        "risks": args.risks,
        "report": args.report,
    }
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from artifact_paths import resolve

    if args.dir:
        paths["fields"] = paths["fields"] or resolve(args.dir, "fields")
        paths["ratios"] = paths["ratios"] or resolve(args.dir, "ratios")
        paths["risks"] = paths["risks"] or resolve(args.dir, "risks")
        paths["report"] = paths["report"] or resolve(args.dir, "report_md")

    all_errs: list[str] = []

    if paths["fields"] and Path(paths["fields"]).exists():
        all_errs += check_fields(_load(Path(paths["fields"])))
    elif args.dir or args.fields:
        all_errs.append(f"missing fields json ({paths['fields']})")

    if paths["ratios"] and Path(paths["ratios"]).exists():
        all_errs += check_ratios(_load(Path(paths["ratios"])))
    elif args.dir or args.ratios:
        all_errs.append(f"missing ratios json ({paths['ratios']})")

    if paths["risks"] and Path(paths["risks"]).exists():
        all_errs += check_risks(_load(Path(paths["risks"])))
    elif args.dir or args.risks:
        all_errs.append(f"missing risks json ({paths['risks']})")

    if not args.skip_report:
        if paths["report"] and Path(paths["report"]).exists():
            all_errs += check_report_md(Path(paths["report"]).read_text(encoding="utf-8"))
        elif args.dir or args.report:
            all_errs.append(f"missing report md ({paths['report']})")
        if args.dir:
            all_errs += check_data_consistency(args.dir)
        if args.docx and args.dir:
            docx_p = resolve(args.dir, "report_docx")
            if docx_p and docx_p.exists():
                all_errs += check_report_docx(docx_p)
            else:
                all_errs.append("missing report docx")

    if not any(paths.values()) and not args.dir:
        print("provide --dir or file paths", file=sys.stderr)
        return 2

    if all_errs:
        print("INVALID")
        for e in all_errs:
            print(f"- {e}")
        return 1
    print("OK")
    print(f"schemas dir: {SCHEMA_DIR}")
    print("checked: json" + ("" if args.skip_report else " + report.md") + (" + docx" if args.docx else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
