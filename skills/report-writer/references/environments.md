# Environments: install, compile, troubleshoot

## Python command
Linux/macOS: `python3`. Windows: `py -3` or `python`. Scripts are stdlib only (3.8+), paths may use `/`.
No Python at all: skip the scripts, copy `templates/` and `cpgekit/{cpgereport.sty,cpgecolor.sty,colors/<palette>colors.tex}`
into report/ by hand and compile with the commands below.

## Manual compile (from inside report/)
- latexmk available (needs Perl; on Windows MiKTeX install Strawberry Perl first):
  `latexmk -pdf report.tex` | `latexmk -xelatex report.tex` | `latexmk -lualatex report.tex`
- No latexmk: `pdflatex report.tex` → `bibtex report` (only with a .bib) → `pdflatex report.tex` twice.
  Replace pdflatex by xelatex/lualatex when needed.
- tectonic (single binary, fetches packages itself): `tectonic report.tex`.
- PowerShell: same commands; chain with `;`, not `&&` (Windows PowerShell 5).

## Which engine
- pdflatex: fastest, default. Text in Latin scripts with accents is fine.
- xelatex / lualatex: needed for system fonts (`mainfont=`), Arabic/CJK/Cyrillic-heavy text, emoji, `fontspec`.
  For Arabic, CJK: add `\usepackage{polyglossia}` or babel `\babelprovide` settings as the user requires.
- tectonic: when no TeX distribution and the user cannot install one, but internet is available.
- Overleaf (no local install): `build_report.py report --check-only --zip`, upload the zip, then set
  Menu → Compiler to match the `% !TEX program` line (Overleaf ignores that line).

## Installing TeX (ask the user before installing anything)
| OS | full install | small install + packages |
|---|---|---|
| Debian/Ubuntu | `sudo apt install texlive-full` | `sudo apt install texlive-latex-extra texlive-fonts-recommended texlive-lang-french latexmk` |
| Arch | `sudo pacman -S texlive` | `sudo pacman -S texlive-basic texlive-latex texlive-latexextra texlive-fontsrecommended texlive-langfrench` |
| Fedora | `sudo dnf install texlive-scheme-full` | `sudo dnf install texlive-scheme-medium latexmk` |
| macOS | `brew install --cask mactex-no-gui` | `brew install --cask basictex` then `sudo tlmgr install <pkgs>` |
| Windows | `winget install MiKTeX.MiKTeX` (installs missing packages on the fly) | TeX Live installer from tug.org |
| any | `cargo install tectonic` / `brew install tectonic` / `conda install -c conda-forge tectonic` | |

Packages cpgereport needs beyond a basic install: pgfopts, xstring, titlesec, fancyhdr, tcolorbox (optional),
enumitem, caption, listings, eso-pic, setspace, babel-<lang>, lmodern; fonts: tex-gyre, libertine,
xcharter (only for those font choices).

## Missing package (`File 'x.sty' not found`)
build_report.py lists them in `missing_packages` with an install hint:
TeX Live `tlmgr install x` (system TeX Live on Linux: use the distro package instead; `tlmgr` may be
disabled), MiKTeX `miktex packages install x` or MiKTeX Console. If installing is impossible, remove the
feature that needs it (e.g. switch `font=` back to lmodern) and tell the user.

## Images
- pdflatex/xelatex/lualatex: PNG, JPG, PDF. EPS: pdflatex converts via epstopdf (usually automatic).
- SVG is not supported directly: convert with `rsvg-convert -f pdf -o logo.pdf logo.svg`,
  `inkscape logo.svg --export-type=pdf`, or `python -m cairosvg logo.svg -o logo.pdf`; otherwise ask the
  user for a PNG/PDF.
- WEBP/GIF/HEIC: convert to PNG (`magick in.webp out.png`, Pillow, or `sips -s format png` on macOS).

## Previews (self-check)
`--preview` renders with `pdftoppm` (poppler: `apt install poppler-utils`, `brew install poppler`)
or falls back to PyMuPDF (`pip install pymupdf`, the easy option on Windows). If neither is available,
inspect the PDF text with any PDF tool you have, or ask the user to look at page 1.

## Common errors
| log message | fix |
|---|---|
| `Undefined control sequence` | typo or command from an unloaded package |
| `Missing $ inserted` | escape `_ % & # $ ^` in text: `\_ \% \& \# \$ \^{}` |
| `File ... not found` (image) | path relative to report/, check case (Linux/macOS are case-sensitive) |
| `Unicode character ... not set up` (pdflatex) | switch to xelatex/lualatex or replace the character |
| `Font ... not found` (xelatex) | use a font that `fc-list` (Linux/macOS) shows, or drop `mainfont` |
| `Overfull \hbox` | long URL/code/table: `\url{}`, `breaklines`, `tabularx`, `\small` |
| run hangs / TIMEOUT | a missing file prompt: always use nonstopmode (the script does) |
