---
name: report-writer
description: >
  Write a complete LaTeX report and compile it to PDF in a self-contained report/ directory
  (report.tex, chapters/, figures/, logos/), with a first page carrying the institution logos,
  title, authors, supervisors/tutors and year. Use when the user asks for a project, internship,
  thesis, lab, technical or business report, wants notes/data/code/figures turned into a report
  or PDF, or wants LaTeX report styling (cpgekit palettes). Works with pdflatex, xelatex,
  lualatex or tectonic on Linux, macOS, Windows, and Overleaf.
---

# report-writer

Goal: finish with a `report/` directory that compiles anywhere and a checked `report/report.pdf`.

## Rule 0 — the user decides
The user's instructions override everything in this skill: structure, chapter list, language,
class, template, fonts, colors, cover layout, folder name, engine, whether to compile. When they
conflict with a default here, follow the user without arguing; mention a real risk once (e.g. "SVG
logos need converting") and move on. If the user supplies their own template or class (school
template, `.cls`, Overleaf project), use it and keep only the parts of this skill they did not
override (folder layout, build/check loop). Defaults below apply only to what the user left open.

## 0. Paths
`SKILL_DIR` = this file's directory. Run scripts with `python3` (Linux/macOS) or `py -3`/`python`
(Windows). Read `references/environments.md` only when something about the environment is unclear
or fails; read `references/cpgereport.md` when styling beyond the template is needed.

## 1. Intake — one message, only what is still unknown
Gather from the conversation and files first; then ask, in a single batched message:
1. Title (+ subtitle), report type (final-year project, internship, lab, thesis…).
2. Authors; supervisors/tutors; jury (optional).
3. Institution, department, program, academic year or date.
4. Logos: files and left→right order (institution, partner company, lab…).
5. Language (`english`, `french`, …) and outline: chapter titles in order (or "propose one").
6. Style: palette, cover `classic`/`modern`, font, brand colors — or "default".
7. Where/how it is compiled if not obvious: local TeX, no TeX, Overleaf.
If the user does not answer something, use defaults (palette `default`, cover `classic`, English
unless the user writes in another language, outline derived from the material) and say so.
Never invent names, affiliations or results; leave visible `TODO` text instead and list it at the end.

## 2. Scaffold
```
python3 SKILL_DIR/scripts/init_report.py --dir report --palette <name> --lang <babel-lang> --logos <files...>
```
Creates (never overwrites without `--force`):
```
report/
├── report.tex            main file: options + \reportsetup metadata + \input list
├── chapters/             00-acknowledgements, 00-abstract, 01-introduction, …, 99-conclusion
├── logos/                every logo shown on the cover
├── figures/              plots, screenshots, diagrams
├── cpgereport.sty  cpgecolor.sty  <palette>colors.tex   (copied from cpgekit)
└── references.bib        only if there are citations
```
If it reports `CPGEKIT_MISSING`, follow its message (git clone of cpgekit); if impossible, write a
plain `report` class preamble and still produce the same folder. `--style-only` copies only the
style files (user brings their own .tex).

## 3. Cover page and logos
- Put logo files in `report/logos/`, list them in `logos = {logos/a.png, logos/b.png}` in the
  user's order. PDF/PNG/JPG work everywhere; convert SVG/WEBP first (commands in
  references/environments.md). Use the original files; do not redraw or fake logos.
- Fill every `\reportsetup` key the user gave; delete the rest. Labels follow the language and can
  be overridden (`supervisorslabel = {Tutors}`).
- `\makecover` lays out: logos row → institution/department/program → type → title/subtitle →
  authors (left) and supervisors (right) → jury → year. Want another layout? Write it in a
  `titlepage` environment; see references/cpgereport.md.

## 4. Content
- Default skeleton (when the user gave no structure): acknowledgements (only if wanted), abstract
  with keywords, TOC, lists of figures/tables (only if any), Introduction (context, problem,
  objectives, outline), one chapter per user topic, results/discussion, conclusion & future work,
  appendices, references.
- One file per chapter in `chapters/`, `\input` in report.tex in the approved order; `\label` every
  chapter, figure, table, equation and reference them with `\ref`.
- Figures: `figures/`, `[H]` or `[htbp]`, caption + one sentence in the text saying what it shows.
  Generated plots: say which script made them.
- Tables: booktabs, units in headers; large tables → appendix (`longtable`) + summary in the text.
  From CSV/JSON: compute the numbers with a script, never by guessing.
- Code: `lstlisting` with `language=` and a caption; long code → appendix.
- `keybox` for key results; `\cite` only with a real `references.bib` (uncomment the two lines).
- Escape `_ % & # $` in prose. Write in the report's language, including captions.

## 5. Build and self-check loop
```
python3 SKILL_DIR/scripts/build_report.py report --preview 1,<pages with figures/tables>
```
It prechecks (missing images/logos, unused logos, leftover template placeholders), picks the
engine (`--engine` > `% !TEX program =` line in report.tex > auto) and falls back to any installed
engine, uses latexmk when available, runs bibtex/biber, parses the log and renders PNG previews to
`report/.preview/`. Output is JSON: act on `status`.
- `SUCCESS` / `SUCCESS_WITH_WARNINGS`: open the preview PNGs (cover always). Check: all logos
  visible and in order, names spelled right, no text past margins, figures readable, no `??`.
  Fix warnings that affect the reader (undefined refs, overfull lines, placeholders).
- `CHECK_FAILED` / `COMPILE_FAILED`: fix the listed `errors` (file:line given) and rebuild.
- `missing_packages`: give the user the `hint` command, or avoid the package; do not install
  system software without the user's consent.
- `NO_ENGINE`: show the `hint`; offer tectonic or `--check-only --zip` for Overleaf. The report/
  folder is still the deliverable.
Stop after 3–4 rounds on the same error and report it with the log excerpt.
Use `--clean` at the end to remove auxiliary files.

## 6. Deliver
Reply briefly: path to `report/report.pdf` (or why it is not compiled), page count, engine used,
the rebuild command for the user's OS, palette/cover chosen, and every `TODO` or assumption.

## Styling quick reference (full list: references/cpgereport.md)
```latex
\usepackage[palette=nord, lang=french, font=palatino, cover=modern]{cpgereport}
\reportsetup{primary=1F4E79, secondary=C55A11}   % brand colors beat the palette
```
Palettes: default, nord, gruv, material, forest, cosmic, pine, az, chocolate, minimal, nb
(add a palette later: copy `cpgekit/colors/<name>colors.tex` into report/). Fonts: lmodern,
palatino, times, libertine, charter, sans; any system font with `mainfont=` under xelatex/lualatex.
`dark`/`screen` only for on-screen reading. User-specific tweaks (`\titleformat`, `\fancyhead`,
`\geometry`) go after `\usepackage{cpgereport}`.
