# cpgereport reference

`cpgekit/cpgereport.sty` is the report layer of cpgekit. It reuses cpgekit's color engine
(`cpgecolor.sty`) and palettes (`cpgekit/colors/<name>colors.tex`). `init_report.py` copies
those files next to `report.tex`, so the folder compiles anywhere. Base class: `report`
(or `book`). Engine-aware: pdflatex, xelatex, lualatex.

## Package options — `\usepackage[...]{cpgereport}`

| option | values (default first) | notes |
|---|---|---|
| `palette` | `default` nord gruv material forest cosmic pine az chocolate minimal nb | file `<name>colors.tex` must sit next to report.tex (`init_report.py --palette X`, or copy it from `cpgekit/colors/`) |
| `lang` | `english`, any babel name | `french` also switches cover labels |
| `font` | `lmodern` palatino times libertine charter sans | falls back to Latin Modern with a warning if the font is missing |
| `mainfont` | any installed font name | xelatex/lualatex only (set `% !TEX program = xelatex`) |
| `cover` | `classic` (centered), `modern` (left-aligned, colored side band) | |
| `paper`, `margins`, `spacing` | `a4paper`/`letterpaper`, `2.5cm`, `1.1` | |
| `screen`, `dark` | flags | colored page from the palette; `dark` = dark mode. Screen reading only, never for print |
| `sectionnumbers=false` | | unnumbered headings |

## Metadata — `\reportsetup{key=value, ...}` (preamble)

`title`, `subtitle`, `type` (e.g. "Final Year Project Report"), `institution`, `department`,
`program`, `authors`, `supervisors`, `jury` (comma separated; brace a name containing a comma),
`year` (shown as "Academic year …"; otherwise `date`, default `\today`), `logos` (comma separated
paths, displayed left→right: 1 logo centered, 2+ spread edge to edge), `logoheight` (2cm),
`background` (full-page cover image), `shorttitle` (running header), `keywords` (under the abstract),
`primary`, `secondary` (hex like `1F4E79` or any xcolor name: brand colors override the palette).
Label overrides: `authorslabel`, `supervisorslabel`, `jurylabel`, `yearlabel`, `abstractname`, `ackname`.
Unset keys print nothing.

## Commands and environments

- `\makecover` — first page: logos row, institution block, type, title, subtitle, authors (left),
  supervisors (right), jury, year/date.
- `\reportfrontmatter` / `\reportmainmatter` — roman / arabic page numbers.
- `acknowledgements`, `reportabstract` envs — unnumbered chapters listed in the TOC.
- `\unnumberedchapter{Title}` — `\chapter*` that appears in the TOC and header.
- `keybox` env, `\begin{keybox}[Title] … \end{keybox}` — highlighted block (tcolorbox if available).
- Loaded for you: amsmath, amssymb, graphicx (`\graphicspath` = figures/, logos/, images/), float (`[H]`),
  caption, subcaption, booktabs, tabularx, longtable, multirow, enumitem, listings (styled; UTF-8
  accents handled under pdflatex), xcolor (`table` option), titlesec, fancyhdr, hyperref (load last;
  add packages that must precede hyperref before `cpgereport`).
- Colors usable in content: `rptprimary`, `rptsecondary`, `rptlight`, `rptmuted`, and the palette's
  `cpgeblue cpgered cpgegreen cpgeorange cpgeyellow cpgemagenta cpgecyan`.

## Overriding anything

Anything the user wants differently goes after `\usepackage{cpgereport}`: `\titleformat`,
`\fancyhead`, `\captionsetup`, `\lstset`, `\hypersetup`, `\geometry{...}`. To redesign the cover,
write a `titlepage` environment in report.tex instead of `\makecover`; the metadata macros are
internal, so put the text directly.

## Other cpgekit classes

`cpgedev` (exam/exercise sheets, `\cpgegeometry{print|2print|lsprint|tablet|phone}`,
`\cpgetheme[palette=…,dark]{curve}`), `cpgedoc` (course notes), `cpgenote`. They are French
CPGE classes with heavy font requirements: use them only when the user asks for that style; see
`cpgekit/README.md`, `cpgekit/docs/Manuel.md`, `cpgekit/misc/test.tex`.
