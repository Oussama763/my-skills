# My Skills

## What for?
Skills are directories with structured files that you add in your prompts to guide the AI agent through a specific task.

This repo is going to be the place where I include every "skill" I feel like I frequently need in my prompts.


## Usage
You need to have `npx` on your computer (install it if you don't)

1. Go to your CLI and type this:
```bash
npx skills add Oussama763/my-skills
```

2. Pick the skill(s) you want to add (see [Skills](#skills))

3. Pick the agent you want to use it with (claude code, github copilot, ...)

4. Pick Global or Local installation (Global recommended, allows you to use the skill inside any project in your home directory)

5. Finish the installation

## Skills

### `report-writer`
Turns notes, data, code and figures into a full LaTeX report and a compiled PDF. The agent always ends with a self-contained `report/` directory:

```
report/
├── report.tex        # options + cover metadata + chapter list
├── chapters/         # one .tex file per chapter
├── logos/            # logos shown on the first page (left → right)
├── figures/
├── cpgereport.sty  cpgecolor.sty  <palette>colors.tex   # styling, copied from cpgekit
└── report.pdf
```

- **First page:** logos row, institution/department, report type, title, authors, supervisors/tutors, jury, academic year.
- **Your choices win:** anything you ask for (structure, language, template, colors, engine…) overrides the skill's defaults; you can also bring your own template/class.
- **Any environment:** pdflatex, xelatex, lualatex or tectonic; Linux, macOS, Windows (TeX Live or MiKTeX); no TeX installed → zip for Overleaf.
- **Self-check loop:** the build script checks logos/images/placeholders, compiles, parses the log and renders page previews the agent inspects before delivering.

Layout of the skill:

| path | role |
|---|---|
| `SKILL.md` | the workflow the agent follows (intake → scaffold → cover → content → build/check → deliver) |
| `scripts/init_report.py` | creates `report/` from the template and copies the style files (fetches cpgekit if missing) |
| `scripts/build_report.py` | precheck, engine detection/fallback, latexmk or manual passes + bibtex/biber, log parsing, PNG previews, `--zip` for Overleaf |
| `templates/` | `report.tex` and starter chapters |
| `references/cpgereport.md` | styling reference: options, cover keys, palettes, environments |
| `references/environments.md` | install commands per OS, manual compile, image conversion, common errors |
| `cpgekit/` | embedded LaTeX kit (git submodule); `cpgereport.sty` is the report layer added on top of its palettes |

Scripts need only Python 3.8+ (stdlib). Optional: `latexmk`, `pdftoppm` (poppler) or `pymupdf` for previews.

Manual use without an agent:
```bash
python3 skills/report-writer/scripts/init_report.py --dir report --palette nord --lang french --logos uni.png company.png
python3 skills/report-writer/scripts/build_report.py report --preview 1
```
(On Windows use `py -3` instead of `python3`.)

If the `cpgekit/` folder is empty after installing, run `git submodule update --init` in this repo or `git clone https://github.com/Oussama763/cpgekit.git` into `skills/report-writer/cpgekit` (`init_report.py` tries this automatically).

### `brainstorming`
See `skills/brainstorming/SKILL.md`.

## 🛠️ Help Wanted / Upcoming Tasks (for the `report-writer` skill)

Your help will be appreciated with any task, I suggest the following:

1. Add an `examples/` directory with complete, compiled `report/` folders for specific report types (internship, final-year project, lab report…) and say in `SKILL.md` when to use each.

2. Add cover variants or palettes to `cpgekit/cpgereport.sty` / `cpgekit/colors/` and document them in `references/cpgereport.md`.

3. Try the skill on edge cases (Windows + MiKTeX, Overleaf only, RTL languages, many logos, no Python) and give feedback.

4. Improve the build/self-check loop in `scripts/build_report.py`.

5. If you make any changes in your contribution, add when to use them in `SKILL.md` while keeping it short (details belong in `references/`).


## Credits

The `report-writer` skill uses an embedded repo `cpgekit` that I forked from the original `cpgekit` by [texbouja](https://github.com/texbouja). The `cpgereport.sty` report layer was added on top of it.
