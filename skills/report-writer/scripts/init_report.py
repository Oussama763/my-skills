#!/usr/bin/env python3
"""Scaffold a self-contained report/ directory (Linux, macOS, Windows; stdlib only).

usage: python init_report.py [--dir report] [--palette default] [--lang english]
                             [--logos a.png b.svg ...] [--style-only] [--force]

Creates  <dir>/report.tex, chapters/, logos/, figures/  and copies the cpgekit style
files (cpgereport.sty, cpgecolor.sty, <palette>colors.tex) next to report.tex so the
folder compiles anywhere (local TeX, Overleaf) without TEXINPUTS. Existing files are
never overwritten unless --force. Prints a JSON summary.
"""
import argparse, json, shutil, subprocess, sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
KIT = SKILL / "cpgekit"
KIT_URL = "https://github.com/Oussama763/cpgekit.git"
STYLE = ["cpgereport.sty", "cpgecolor.sty"]


def ensure_kit():
    """cpgekit is a git submodule; installers may skip it. Try to fetch it."""
    if (KIT / "cpgereport.sty").is_file():
        return None
    git = shutil.which("git")
    if not git:
        return "cpgekit missing and git not found: download %s into %s" % (KIT_URL, KIT)
    try:
        if (SKILL.parent.parent / ".gitmodules").is_file():
            subprocess.run([git, "submodule", "update", "--init", str(KIT)], cwd=SKILL.parent.parent,
                           check=False, capture_output=True, timeout=180)
        if not (KIT / "cpgereport.sty").is_file():
            if KIT.exists() and not any(KIT.iterdir()):
                KIT.rmdir()
            if not KIT.exists():
                subprocess.run([git, "clone", "--depth", "1", KIT_URL, str(KIT)],
                               check=False, capture_output=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired) as e:
        return "could not fetch cpgekit: %s" % e
    if not (KIT / "cpgereport.sty").is_file():
        return "cpgekit/cpgereport.sty not found; run: git clone %s %s" % (KIT_URL, KIT)
    return None


def copy(src, dst, force, log):
    if dst.exists() and not force:
        log["kept"].append(str(dst))
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    log["created"].append(str(dst))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default="report")
    ap.add_argument("--palette", default="default")
    ap.add_argument("--lang", default=None, help="babel language written into report.tex")
    ap.add_argument("--logos", nargs="*", default=[], help="image files to copy into logos/")
    ap.add_argument("--style-only", action="store_true", help="only copy style files (user brings own .tex)")
    ap.add_argument("--force", action="store_true", help="overwrite existing files")
    a = ap.parse_args()

    out = Path(a.dir).resolve()
    log = {"report_dir": str(out), "created": [], "kept": [], "warnings": []}
    err = ensure_kit()
    if err:
        log["status"] = "CPGEKIT_MISSING"
        log["error"] = err
        print(json.dumps(log, indent=2))
        return 2

    palettes = sorted(p.name[:-len("colors.tex")] for p in (KIT / "colors").glob("*colors.tex"))
    if a.palette not in palettes:
        log["warnings"].append("unknown palette %r, using default; available: %s" % (a.palette, ", ".join(palettes)))
        a.palette = "default"

    for d in ("logos", "figures"):
        (out / d).mkdir(parents=True, exist_ok=True)
    for f in STYLE:
        copy(KIT / f, out / f, a.force, log)
    for p in {"default", a.palette}:
        copy(KIT / "colors" / (p + "colors.tex"), out / (p + "colors.tex"), a.force, log)

    if not a.style_only:
        main_tex = out / "report.tex"
        new = a.force or not main_tex.exists()
        copy(SKILL / "templates" / "report.tex", main_tex, a.force, log)
        if new:
            t = main_tex.read_text(encoding="utf-8").replace("palette=default,", "palette=%s," % a.palette)
            if a.lang:
                t = t.replace("lang=english,", "lang=%s," % a.lang)
            main_tex.write_text(t, encoding="utf-8")
        for f in sorted((SKILL / "templates" / "chapters").glob("*.tex")):
            copy(f, out / "chapters" / f.name, a.force, log)

    for lg in a.logos:
        src = Path(lg)
        if src.is_file():
            copy(src, out / "logos" / src.name, a.force, log)
        else:
            log["warnings"].append("logo not found: %s" % lg)

    log["palettes_available"] = palettes
    log["status"] = "OK"
    print(json.dumps(log, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
