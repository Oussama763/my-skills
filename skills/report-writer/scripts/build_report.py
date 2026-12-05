#!/usr/bin/env python3
"""Check, compile and preview a LaTeX report on any OS (stdlib only, Python 3.8+).

usage: python build_report.py [report/report.tex | report/] [--engine auto|pdflatex|xelatex|lualatex|tectonic]
                              [--preview 1,2 | 1-3 | all] [--dpi 80] [--check-only] [--clean] [--zip]

Engine choice: --engine > '% !TEX program = X' line > auto (xelatex/lualatex if the source
needs fontspec/unicode-math/polyglossia, else pdflatex) > whatever engine is installed.
Uses latexmk when it and perl exist, otherwise runs the engine (+bibtex/biber) itself.
Prints one JSON object: status, engine, pdf, errors, missing_packages, warnings, previews, hints.
Exit codes: 0 ok, 1 check/compile failed, 2 no TeX engine found.
"""
import argparse, json, os, platform, re, shutil, subprocess, sys, zipfile
from pathlib import Path

ENGINES = ["pdflatex", "xelatex", "lualatex", "tectonic"]
UNICODE_HINTS = re.compile(r"\\usepackage(\[[^\]]*\])?\{(fontspec|unicode-math|polyglossia)\}|mainfont\s*=")
AUX = [".aux", ".toc", ".lof", ".lot", ".out", ".fls", ".fdb_latexmk", ".bbl", ".blg", ".bcf",
       ".run.xml", ".synctex.gz", ".xdv", ".nav", ".snm"]
IMG_EXT = ["", ".pdf", ".png", ".jpg", ".jpeg", ".eps", ".PNG", ".JPG"]
PLACEHOLDERS = ["TODO", "Project Title", "University Name", "First Author", "Pr. Supervisor One",
                "Optional subtitle", "keyword one"]


def strip_comments(t):
    return re.sub(r"(?<!\\)%.*", "", t)


def gather_sources(main):
    """main file + every \\input/\\include reachable from it."""
    seen, todo, out = set(), [main], []
    while todo:
        f = todo.pop()
        if f in seen or not f.is_file():
            continue
        seen.add(f)
        txt = strip_comments(f.read_text(encoding="utf-8", errors="replace"))
        out.append((f, txt))
        for m in re.finditer(r"\\(?:input|include|subfile)\{([^}]+)\}", txt):
            p = main.parent / m.group(1)
            todo.append(p if p.suffix == ".tex" else p.with_name(p.name + ".tex"))
    return out


def find_image(base, name):
    for d in ["", "figures/", "logos/", "images/"]:
        for e in IMG_EXT:
            if (base / (d + name + e)).is_file():
                return True
    return False


def precheck(main, sources):
    errors, warnings = [], []
    base = main.parent
    alltxt = "\n".join(t for _, t in sources)
    for m in re.finditer(r"\\includegraphics\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}", alltxt):
        if "#" not in m.group(1) and "\\" not in m.group(1) and not find_image(base, m.group(1).strip()):
            errors.append("image not found: %s" % m.group(1))
    logos = re.search(r"logos\s*=\s*\{([^}]*)\}", alltxt)
    used = set()
    if logos:
        for l in [x.strip() for x in logos.group(1).split(",") if x.strip()]:
            used.add(Path(l).name)
            if not (base / l).is_file():
                errors.append("logo not found: %s (put the file in report/logos/)" % l)
    if (base / "logos").is_dir():
        for f in (base / "logos").iterdir():
            if f.is_file() and f.name not in used and f.name not in alltxt:
                warnings.append("logos/%s is not used on the cover (add it to logos={...})" % f.name)
    for p in PLACEHOLDERS:
        if p in alltxt:
            warnings.append("template placeholder still present: %r" % p)
    if "cpgereport" in alltxt and not (base / "cpgereport.sty").is_file():
        errors.append("cpgereport.sty missing next to the .tex: run init_report.py --style-only")
    if re.search(r"\\bibliography\{", alltxt):
        for b in re.search(r"\\bibliography\{([^}]+)\}", alltxt).group(1).split(","):
            if not (base / (b.strip() + ("" if b.strip().endswith(".bib") else ".bib"))).is_file():
                errors.append("bibliography file not found: %s.bib" % b.strip())
    return errors, warnings


def choose_engine(req, main_txt, raw_main):
    avail = {e: shutil.which(e) for e in ENGINES}
    magic = re.search(r"^%\s*!TEX\s+(?:TS-)?program\s*=\s*(\w+)", raw_main, re.M | re.I)
    needs_unicode = bool(UNICODE_HINTS.search(main_txt))
    if req != "auto":
        order = [req]
    elif magic and magic.group(1).lower() in ENGINES:
        order = [magic.group(1).lower()]
    else:
        order = ["xelatex", "lualatex"] if needs_unicode else ["pdflatex"]
    # fallbacks: any engine that can still compile this source
    order += [e for e in (["xelatex", "lualatex", "tectonic"] if needs_unicode else ENGINES) if e not in order]
    for e in order:
        if avail[e]:
            return e, (e != order[0]), needs_unicode
    return None, False, needs_unicode


def run(cmd, cwd, timeout):
    try:
        r = subprocess.run(cmd, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=timeout, stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        return 124, "TIMEOUT after %ss (a prompt may be waiting: check for missing files/packages)" % timeout


def compile_tex(engine, main, alltxt, timeout, use_latexmk):
    cwd, name, stem = main.parent, main.name, main.stem
    flags = ["-interaction=nonstopmode", "-halt-on-error", "-file-line-error"]
    if engine == "tectonic":
        return run(["tectonic", "--keep-logs", "--keep-intermediates", name], cwd, timeout * 3), "tectonic"
    if use_latexmk and shutil.which("latexmk") and shutil.which("perl"):
        mode = {"pdflatex": "-pdf", "xelatex": "-xelatex", "lualatex": "-lualatex"}[engine]
        return run(["latexmk", mode, "-f-", *flags, name], cwd, timeout * 3), "latexmk"
    code, out = run([engine, *flags, name], cwd, timeout)
    if code != 0:
        return (code, out), engine
    if "\\addbibresource" in alltxt and shutil.which("biber"):
        run(["biber", stem], cwd, timeout)
    elif "\\bibliography{" in alltxt and shutil.which("bibtex"):
        run(["bibtex", stem], cwd, timeout)
    for _ in range(3):  # until cross-references settle
        code, out = run([engine, *flags, name], cwd, timeout)
        log = (cwd / (stem + ".log"))
        if code != 0 or not log.is_file() or "Rerun to get" not in log.read_text("utf-8", "replace"):
            break
    return (code, out), engine


def parse_log(log_path):
    res = {"errors": [], "missing_packages": [], "undefined_refs": 0, "overfull": []}
    if not log_path.is_file():
        return res
    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    for i, l in enumerate(lines):
        m = re.search(r"File `([^']+)\.(sty|cls)' not found", l)
        if m:
            res["missing_packages"].append(m.group(1))
        if l.startswith("!") or re.match(r"^\S+\.(tex|sty|cls):\d+: ", l):
            if len(res["errors"]) < 5:
                res["errors"].append(" | ".join(x.strip() for x in lines[i:i + 3] if x.strip()))
        if "undefined" in l and ("Reference" in l or "Citation" in l):
            res["undefined_refs"] += 1
        m = re.match(r"Overfull \\hbox \(([\d.]+)pt too wide\).*lines? (\d+)", l)
        if m and float(m.group(1)) > 5 and len(res["overfull"]) < 8:
            res["overfull"].append("%spt at line %s" % (m.group(1), m.group(2)))
    res["missing_packages"] = sorted(set(res["missing_packages"]))
    return res


def tex_distribution():
    exe = shutil.which("pdflatex") or shutil.which("xelatex") or shutil.which("lualatex")
    if not exe:
        return None
    _, out = run([exe, "--version"], Path.cwd(), 30)
    return "miktex" if "MiKTeX" in out else "texlive"


def install_hint(pkgs):
    system = platform.system()
    dist = tex_distribution()
    p = " ".join(pkgs)
    if dist == "miktex":
        return "MiKTeX: miktex packages install %s  (or enable automatic package installation in MiKTeX Console)" % p
    if system == "Linux":
        return ("tlmgr install %s ; distro TeX Live instead: Debian/Ubuntu 'sudo apt install texlive-latex-extra "
                "texlive-fonts-recommended texlive-lang-french', Arch 'sudo pacman -S texlive-latexextra "
                "texlive-fontsrecommended texlive-langfrench', Fedora 'sudo dnf install texlive-%s'" % (p, pkgs[0]))
    return "tlmgr install %s  (macOS/BasicTeX: sudo tlmgr install %s)" % (p, p)


def no_engine_hint():
    return {
        "Linux": "Install TeX Live: Debian/Ubuntu 'sudo apt install texlive-latex-extra texlive-fonts-recommended "
                 "texlive-lang-french latexmk', Arch 'sudo pacman -S texlive-basic texlive-latex texlive-latexextra "
                 "texlive-fontsrecommended texlive-langfrench', Fedora 'sudo dnf install texlive-scheme-medium latexmk'",
        "Darwin": "Install MacTeX: 'brew install --cask mactex-no-gui' (or BasicTeX + 'sudo tlmgr install <pkgs>')",
        "Windows": "Install MiKTeX: 'winget install MiKTeX.MiKTeX' (auto-installs packages) or TeX Live from tug.org",
    }.get(platform.system(), "Install TeX Live (tug.org/texlive)") + \
        "; portable alternative: tectonic; no install: run with --zip and upload the zip to Overleaf."


def previews(pdf, spec, dpi):
    if not spec or not pdf.is_file():
        return [], None
    outdir = pdf.parent / ".preview"
    outdir.mkdir(exist_ok=True)
    for old in outdir.glob("*.png"):
        old.unlink()
    pages = []
    if spec != "all":
        for part in spec.split(","):
            a, _, b = part.partition("-")
            pages += list(range(int(a), int(b or a) + 1))
    if shutil.which("pdftoppm"):
        ranges = [(1, 9999)] if spec == "all" else [(p, p) for p in pages]
        for f, l in ranges:
            run(["pdftoppm", "-png", "-r", str(dpi), "-f", str(f), "-l", str(l), pdf.name,
                 str(outdir / "page")], pdf.parent, 120)
        return sorted(str(p) for p in outdir.glob("*.png")), None
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(str(pdf))
        sel = range(1, doc.page_count + 1) if spec == "all" else [p for p in pages if p <= doc.page_count]
        out = []
        for p in sel:
            f = outdir / ("page-%02d.png" % p)
            doc[p - 1].get_pixmap(dpi=dpi).save(str(f))
            out.append(str(f))
        return out, None
    except ImportError:
        return [], "no renderer: install poppler (pdftoppm) or 'pip install pymupdf', or open the PDF yourself"


def make_zip(main):
    base = main.parent
    z = base.parent / (base.name + "-overleaf.zip")
    skip = set(AUX + [".log", ".zip"])
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in base.rglob("*"):
            if f.is_file() and ".preview" not in f.parts and f.suffix not in skip \
                    and f != main.with_suffix(".pdf"):
                zf.write(f, f.relative_to(base))
    return str(z)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tex", nargs="?", default="report")
    ap.add_argument("--engine", default="auto", choices=["auto"] + ENGINES)
    ap.add_argument("--preview", default=None, help="pages to render as PNG: 1 | 1,3 | 1-4 | all")
    ap.add_argument("--dpi", type=int, default=80)
    ap.add_argument("--timeout", type=int, default=180, help="seconds per engine run")
    ap.add_argument("--no-latexmk", action="store_true")
    ap.add_argument("--check-only", action="store_true")
    ap.add_argument("--clean", action="store_true", help="delete auxiliary files after a successful build")
    ap.add_argument("--zip", action="store_true", help="zip sources for Overleaf")
    a = ap.parse_args()

    main_tex = Path(a.tex).resolve()
    if main_tex.is_dir():
        cands = [main_tex / "report.tex"] + sorted(main_tex.glob("*.tex"))
        cands = [c for c in cands if c.is_file() and "\\documentclass" in c.read_text("utf-8", "replace")]
        if not cands:
            print(json.dumps({"status": "NO_MAIN_TEX", "dir": str(main_tex)}))
            return 1
        main_tex = cands[0]
    res = {"status": None, "tex": str(main_tex), "os": platform.system()}
    if not main_tex.is_file():
        res["status"] = "NO_MAIN_TEX"
        print(json.dumps(res, indent=2))
        return 1

    sources = gather_sources(main_tex)
    alltxt = "\n".join(t for _, t in sources)
    res["errors"], res["warnings"] = precheck(main_tex, sources)
    if a.zip:
        res["zip"] = make_zip(main_tex)
    if a.check_only or res["errors"]:
        res["status"] = "CHECK_FAILED" if res["errors"] else "CHECK_OK"
        print(json.dumps(res, indent=2))
        return 1 if res["errors"] else 0

    raw = main_tex.read_text(encoding="utf-8", errors="replace")
    engine, fell_back, needs_unicode = choose_engine(a.engine, strip_comments(raw), raw)
    if not engine:
        res.update(status="NO_ENGINE", hint=no_engine_hint())
        print(json.dumps(res, indent=2))
        return 2
    if fell_back:
        res["warnings"].append("requested/preferred engine not installed; using %s" % engine)
    (code, out), driver = compile_tex(engine, main_tex, alltxt, a.timeout, not a.no_latexmk)
    res.update(engine=engine, driver=driver)
    log = parse_log(main_tex.with_suffix(".log"))
    pdf = main_tex.with_suffix(".pdf")
    res["errors"] += log["errors"] or ([out.strip().splitlines()[-1]] if code and out.strip() else [])
    res["missing_packages"] = log["missing_packages"]
    if log["missing_packages"]:
        res["hint"] = install_hint(log["missing_packages"])
    if log["undefined_refs"]:
        res["warnings"].append("%d undefined references/citations" % log["undefined_refs"])
    if log["overfull"]:
        res["warnings"].append("overfull lines (text past margin): " + "; ".join(log["overfull"]))
    ok = code == 0 and pdf.is_file()
    res["status"] = "SUCCESS" if ok and not res["warnings"] else "SUCCESS_WITH_WARNINGS" if ok else "COMPILE_FAILED"
    if ok:
        res["pdf"] = str(pdf)
        res["previews"], note = previews(pdf, a.preview, a.dpi)
        if note:
            res["warnings"].append(note)
        if a.clean:
            for ext in AUX:
                f = main_tex.with_suffix(ext)
                if f.exists():
                    f.unlink()
    print(json.dumps(res, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
