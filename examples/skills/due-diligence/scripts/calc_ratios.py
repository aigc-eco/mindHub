#!/usr/bin/env python3
"""Deterministic financial ratios + traffic lights for DD Financial step.

Usage:
  python calc_ratios.py --input financials.json
  python calc_ratios.py --input financials.json --weights-profile manufacturing
  echo '{...}' | python calc_ratios.py

Input may include levels (current_assets, ...) and optional series:
  revenue_by_year: [100, 120, 150]  # oldest → newest for CAGR
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
WEIGHTS_PATH = ROOT / "references" / "weights.yaml"


def _f(d: dict[str, Any], *keys: str) -> float | None:
    for k in keys:
        if k in d and d[k] is not None:
            try:
                return float(d[k])
            except (TypeError, ValueError):
                return None
    return None


def _div(a: float | None, b: float | None) -> float | None:
    if a is None or b is None or b == 0:
        return None
    return a / b


def _cagr(series: list[float] | None) -> float | None:
    if not series or len(series) < 2:
        return None
    first, last = float(series[0]), float(series[-1])
    if first <= 0 or last <= 0:
        return None
    n = len(series) - 1
    return (last / first) ** (1 / n) - 1


def _band_higher_better(v: float | None, green_gt: float | None = None, green_ge: float | None = None,
                        yellow_ge: float | None = None) -> str | None:
    if v is None:
        return None
    if green_gt is not None and v > green_gt:
        return "green"
    if green_ge is not None and v >= green_ge:
        return "green"
    if yellow_ge is not None and v >= yellow_ge:
        return "yellow"
    return "red"


def _band_lower_better(v: float | None, green_lt: float | None = None, yellow_le: float | None = None) -> str | None:
    if v is None:
        return None
    if green_lt is not None and v < green_lt:
        return "green"
    if yellow_le is not None and v <= yellow_le:
        return "yellow"
    return "red"


def load_ratio_lights(profile: str) -> dict[str, Any]:
    defaults = {
        "current_ratio": {"green_gt": 1.5, "yellow_ge": 1.0},
        "quick_ratio": {"green_gt": 1.0, "yellow_ge": 0.8},
        "net_debt_ebitda": {"green_lt": 2.0, "yellow_le": 4.0},
        "interest_coverage": {"green_gt": 5.0, "yellow_ge": 2.0},
        "cfo_to_ni": {"green_ge": 0.8, "yellow_ge": 0.5},
        "gross_margin": {"green_ge": 0.25, "yellow_ge": 0.15},
        "asset_liability_ratio": {"green_lt": 0.60, "yellow_le": 0.75},
    }
    if not WEIGHTS_PATH.exists():
        return defaults
    try:
        import yaml  # type: ignore
    except ImportError:
        return defaults
    data = yaml.safe_load(WEIGHTS_PATH.read_text(encoding="utf-8")) or {}
    lights = data.get("ratio_lights") or {}
    out = dict(defaults)
    out.update(lights)
    # profile currently only selects dimension weights elsewhere; ratio lights shared
    _ = profile
    return out


def light_for(name: str, v: float | None, cfg: dict[str, Any]) -> str | None:
    c = cfg.get(name) or {}
    if name in ("net_debt_ebitda", "asset_liability_ratio"):
        return _band_lower_better(v, green_lt=c.get("green_lt"), yellow_le=c.get("yellow_le"))
    return _band_higher_better(
        v,
        green_gt=c.get("green_gt"),
        green_ge=c.get("green_ge"),
        yellow_ge=c.get("yellow_ge"),
    )


def score_0_10(light: str | None) -> float | None:
    if light == "green":
        return 9.0
    if light == "yellow":
        return 5.5
    if light == "red":
        return 2.0
    return None


def compute(d: dict[str, Any], weights_profile: str = "default") -> dict[str, Any]:
    cfg = load_ratio_lights(weights_profile)

    revenue = _f(d, "revenue", "营业收入", "sales")
    cost = _f(d, "cost", "营业成本", "cogs")
    ca = _f(d, "current_assets", "流动资产")
    inventory = _f(d, "inventory", "存货")
    cl = _f(d, "current_liabilities", "流动负债")
    total_assets = _f(d, "total_assets", "总资产")
    total_liab = _f(d, "total_liabilities", "总负债")
    nd = _f(d, "net_debt", "净债务")
    ebitda = _f(d, "ebitda", "EBITDA")
    ebit = _f(d, "ebit", "EBIT", "息税前利润")
    interest = _f(d, "interest", "利息费用", "财务费用_利息")
    ni = _f(d, "ni", "net_income", "净利润")
    cfo = _f(d, "cfo", "经营现金流", "经营活动现金流净额")
    ar = _f(d, "accounts_receivable", "应收账款")
    st_debt = _f(d, "short_term_debt", "短期有息负债")
    interest_bearing = _f(d, "interest_bearing_debt", "有息负债合计")

    rev_series = d.get("revenue_by_year") or d.get("营业收入序列")
    if isinstance(rev_series, list):
        try:
            rev_series_f = [float(x) for x in rev_series]
        except (TypeError, ValueError):
            rev_series_f = None
    else:
        rev_series_f = None

    gross_profit = _f(d, "gross_profit", "毛利")
    if gross_profit is None and revenue is not None and cost is not None:
        gross_profit = revenue - cost

    ratios: dict[str, float | None] = {
        "gross_margin": _div(gross_profit, revenue),
        "net_margin": _div(ni, revenue),
        "current_ratio": _div(ca, cl),
        "quick_ratio": _div(None if ca is None else (ca - (inventory or 0)), cl),
        "asset_liability_ratio": _div(total_liab, total_assets),
        "net_debt_ebitda": _div(nd, ebitda),
        "interest_coverage": _div(ebit, interest),
        "cfo_to_ni": _div(cfo, ni),
        "revenue_cagr": _cagr(rev_series_f),
        "ar_to_revenue": _div(ar, revenue),
        "st_debt_ratio": _div(st_debt, interest_bearing),
    }

    lights = {k: light_for(k, v, cfg) for k, v in ratios.items() if k in cfg or k in (
        "current_ratio", "quick_ratio", "net_debt_ebitda", "interest_coverage",
        "cfo_to_ni", "gross_margin", "asset_liability_ratio",
    )}
    # series metrics without thresholds stay null light
    for k in ratios:
        lights.setdefault(k, None)

    scores = {k: score_0_10(lights.get(k)) for k in ratios}

    return {
        "computed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "weights_profile": weights_profile,
        "inputs": {k: d[k] for k in d if not str(k).startswith("_")},
        "ratios": ratios,
        "lights": lights,
        "scores_0_10": scores,
        "thresholds_note": f"Lights from references/weights.yaml ratio_lights (profile={weights_profile})",
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", "-i", help="JSON file; default stdin")
    ap.add_argument("--weights-profile", default="default")
    args = ap.parse_args()
    if args.input:
        data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    else:
        data = json.load(sys.stdin)
    json.dump(compute(data, args.weights_profile), sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
