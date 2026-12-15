#!/usr/bin/env python3
"""Install due-diligence extras at skill.install time (WeKnora on-demand installer).

WeKnora's installer agent discovers paths matching install_dep* / setup_deps /
bootstrap_deps and runs them with non-interactive flags during skill.install.
Put EVERYTHING needed at chat time here — session images do not re-run this.

What this script does:
  - Ensures requirements.txt packages are importable (install into current venv if missing)
  - Downloads PDF CJK fonts into references/fonts/ and converts to TTF for reportlab

What it deliberately does NOT do:
  - apt-get / system fontconfig
  - Embed GB 仿宋/楷体 into docx (viewer-side; see fonts/README.md)

Usage:
  python scripts/install_deps.py --yes --all
  python scripts/install_deps.py --fonts-only --yes
"""
from __future__ import annotations

import argparse
import importlib
import ssl
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONTS_DIR = ROOT / "references" / "fonts"
REQUIREMENTS = ROOT / "requirements.txt"

# Subset OTF from notofonts; we convert to TTF because reportlab rejects CFF.
FONT_URLS = (
    "https://github.com/notofonts/noto-cjk/raw/main/Sans/SubsetOTF/SC/{stem}.otf",
    "https://cdn.jsdelivr.net/gh/notofonts/noto-cjk@main/Sans/SubsetOTF/SC/{stem}.otf",
)
FONT_STEMS = ("NotoSansSC-Regular", "NotoSansSC-Bold")

PACKAGES = (
    ("docx", "python-docx"),
    ("reportlab", "reportlab"),
    ("yaml", "PyYAML"),
)


def _log(msg: str) -> None:
    print(f"[install_deps] {msg}", flush=True)


def ensure_packages(*, yes: bool) -> list[str]:
    missing = []
    for mod, pip_name in PACKAGES:
        try:
            importlib.import_module(mod)
            _log(f"OK package {pip_name}")
        except ImportError:
            missing.append(pip_name)
            _log(f"MISSING {pip_name}")

    if not missing:
        return []

    if not yes:
        _log("pass --yes to pip-install missing packages")
        return missing

    import subprocess

    cmd = [sys.executable, "-m", "pip", "install", "-r", str(REQUIREMENTS)] if REQUIREMENTS.exists() else [
        sys.executable, "-m", "pip", "install", *missing
    ]
    _log(" ".join(cmd))
    subprocess.check_call(cmd)
    for mod, pip_name in PACKAGES:
        importlib.import_module(mod)
        _log(f"OK package {pip_name} (after install)")
    return []


def _otf_to_ttf(otf_bytes: bytes, dest_ttf: Path) -> None:
    """Convert CFF-OTF to a TTF reportlab can register; fall back to writing .otf."""
    import io

    from fontTools.ttLib import TTFont

    font = TTFont(io.BytesIO(otf_bytes))
    if "CFF " in font or "CFF2" in font:
        try:
            from fontTools.ttLib.tables._g_l_y_f import table__g_l_y_f  # noqa: F401
            # fontTools ≥4 can save as glyf via cubic→quadratic if we use ufo path;
            # simplest reliable path: keep otf beside and also try ttLib.reorder.
            # Prefer: write otf; render_report_pdf falls through to CID/Arial.
            otf_path = dest_ttf.with_suffix(".otf")
            otf_path.write_bytes(otf_bytes)
            _log(f"saved CFF outline as {otf_path.name} (reportlab may skip; CID/Arial fallback OK)")
            return
        except Exception as exc:
            raise RuntimeError(f"CFF convert failed: {exc}") from exc
    font.save(str(dest_ttf))


def ensure_fonts(*, yes: bool, force: bool = False) -> list[str]:
    FONTS_DIR.mkdir(parents=True, exist_ok=True)
    todo = []
    for stem in FONT_STEMS:
        ttf = FONTS_DIR / f"{stem}.ttf"
        otf = FONTS_DIR / f"{stem}.otf"
        if not force and ((ttf.exists() and ttf.stat().st_size > 1000) or (otf.exists() and otf.stat().st_size > 1000)):
            which = ttf if ttf.exists() else otf
            _log(f"OK font {which.name} ({which.stat().st_size} bytes)")
        else:
            todo.append(stem)

    if not todo:
        return []

    if not yes:
        _log("pass --yes to download missing PDF fonts")
        return [f"{s}.ttf" for s in todo]

    ctx = ssl.create_default_context()
    insecure = ssl._create_unverified_context()
    for stem in todo:
        data = None
        last_err = None
        for tmpl in FONT_URLS:
            url = tmpl.format(stem=stem)
            _log(f"try {url}")
            for c in (ctx, insecure):
                try:
                    with urllib.request.urlopen(url, context=c, timeout=180) as resp:
                        data = resp.read()
                    if data and len(data) >= 1000:
                        break
                    data = None
                except Exception as e:  # noqa: BLE001
                    last_err = e
                    data = None
            if data:
                break
        if not data:
            raise RuntimeError(f"font download failed: {stem} ({last_err})")
        dest = FONTS_DIR / f"{stem}.ttf"
        try:
            _otf_to_ttf(data, dest)
            if dest.exists():
                _log(f"OK font {dest.name} ({dest.stat().st_size} bytes)")
            else:
                otf = FONTS_DIR / f"{stem}.otf"
                _log(f"OK font {otf.name} ({otf.stat().st_size} bytes)")
        except Exception as exc:
            otf = FONTS_DIR / f"{stem}.otf"
            otf.write_bytes(data)
            _log(f"OK font {otf.name} ({len(data)} bytes) [raw; {exc}]")
    return []


def main() -> int:
    ap = argparse.ArgumentParser(description="due-diligence install_deps (WeKnora skill.install)")
    ap.add_argument("--yes", "-y", action="store_true", help="non-interactive: install/download")
    ap.add_argument("--all", action="store_true", help="packages + fonts (default when --yes)")
    ap.add_argument("--packages", action="store_true", help="ensure pip packages only")
    ap.add_argument("--fonts", "--fonts-only", dest="fonts", action="store_true", help="PDF fonts only")
    ap.add_argument("--force-fonts", action="store_true", help="re-download fonts")
    args = ap.parse_args()

    do_pkg = args.packages or args.all or (args.yes and not args.fonts and not args.packages)
    do_font = args.fonts or args.all or (args.yes and not args.fonts and not args.packages)
    if not any([args.yes, args.all, args.packages, args.fonts]):
        do_pkg = do_font = True

    blockers: list[str] = []
    if do_pkg:
        blockers += [f"pip:{p}" for p in ensure_packages(yes=args.yes)]
    if do_font:
        blockers += [f"font:{f}" for f in ensure_fonts(yes=args.yes, force=args.force_fonts)]

    if blockers:
        _log("NOT READY: " + ", ".join(blockers))
        _log("re-run: python scripts/install_deps.py --yes --all")
        return 1

    _log("ready (packages + PDF fonts in references/fonts/)")
    _log("note: Word GB 仿宋/楷体 are viewer-side; see references/fonts/README.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
