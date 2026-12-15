#!/usr/bin/env python3
"""Resolve DD artifact paths by role — 可读文件名优先，兼容旧 00–04 流水号。

推荐命名（由 Agent 按主体生成，禁止对外交付用 04_report 这种流水号）：
  {简称}_资料清单.md
  {简称}_字段抽取.json
  {简称}_财务比率.json
  {简称}_风险评分.json
  {简称}_尽职调查报告.md / .pdf / .docx
可选日期：{简称}_尽职调查报告_20261106.docx
"""
from __future__ import annotations

import re
from pathlib import Path

# 每类：优先匹配列表（越前越优先）；含旧名兼容
ROLE_PATTERNS: dict[str, list[str]] = {
    "sources": ["*_资料清单.md", "*_sources.md", "00_sources.md"],
    "fields": ["*_字段抽取.json", "*_fields.json", "01_fields.json"],
    "ratios": ["*_财务比率.json", "*_ratios.json", "02_ratios.json"],
    "risks": ["*_风险评分.json", "*_risk_items.json", "*_risks.json", "03_risk_items.json"],
    "report_md": ["*_尽职调查报告.md", "*_尽调报告.md", "*_report.md", "04_report.md"],
    "report_pdf": ["*_尽职调查报告.pdf", "*_尽调报告.pdf", "*_report.pdf", "04_report.pdf"],
    "report_docx": ["*_尽职调查报告.docx", "*_尽调报告.docx", "*_report.docx", "04_report.docx"],
}


def safe_slug(name: str, max_len: int = 24) -> str:
    """主体简称 → 文件名可用片段（去路径非法字符）。"""
    s = (name or "").strip()
    s = re.sub(r'[\\/:*?"<>|\s]+', "", s)
    return (s or "未命名主体")[:max_len]


def suggested_names(subject_short: str, *, date: str | None = None) -> dict[str, str]:
    """给定简称，返回推荐文件名（Agent 应采用或按用户要求微调）。"""
    slug = safe_slug(subject_short)
    suffix = f"_{date}" if date else ""
    return {
        "sources": f"{slug}_资料清单.md",
        "fields": f"{slug}_字段抽取.json",
        "ratios": f"{slug}_财务比率.json",
        "risks": f"{slug}_风险评分.json",
        "report_md": f"{slug}_尽职调查报告{suffix}.md",
        "report_pdf": f"{slug}_尽职调查报告{suffix}.pdf",
        "report_docx": f"{slug}_尽职调查报告{suffix}.docx",
    }


def _candidates(directory: Path, patterns: list[str]) -> list[Path]:
    found: list[Path] = []
    seen: set[Path] = set()
    for pat in patterns:
        for p in sorted(directory.glob(pat), key=lambda x: x.stat().st_mtime, reverse=True):
            if p.is_file() and p not in seen:
                found.append(p)
                seen.add(p)
    return found


def resolve(directory: Path, role: str) -> Path | None:
    """在目录中解析某一角色的最新匹配文件；无则 None。"""
    pats = ROLE_PATTERNS.get(role)
    if not pats:
        raise KeyError(role)
    cands = _candidates(directory, pats)
    return cands[0] if cands else None


def resolve_required(directory: Path, role: str) -> Path:
    p = resolve(directory, role)
    if p is None:
        raise FileNotFoundError(
            f"目录 {directory} 中未找到 {role}（尝试 {ROLE_PATTERNS[role]}）"
        )
    return p


def default_out_beside(md: Path, ext: str) -> Path:
    """渲染输出：与底稿同主名换扩展名（保留 Agent 起的可读名）。"""
    return md.with_suffix(ext)
