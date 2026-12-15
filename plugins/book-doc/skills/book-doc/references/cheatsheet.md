# The cheat sheet version

A second, optional output of the skill. It is a landscape sheet of three columns of titled boxes, at
most four pages long unless the user names another limit, so twelve columns in all. It is not a
conversion of the HTML page. It is a rewrite, in LaTeX, of the part of the guide that a reader needs
at a glance.

## Contents
1. Where the template comes from
2. Choosing what stays
3. Writing main.tex
4. Building and checking

## 1. Where the template comes from

The layout and the macro interface follow the Overleaf "Cheat Sheet Template" by stanlrt, licensed
CC BY 4.0, at `overleaf.com/latex/templates/cheat-sheet-template/ffgyfsvvkfhb`. Its `main.tex`
loads three style files, `dependencies`, `formatting` and `cheatsheet`. The gallery page publishes
only `main.tex`, so the three files in `assets/latex/cheatsheet/` are written to match that
interface and the look of the template's preview. Keep the attribution comment at the top of
`dependencies.sty`. Additions to the template are `\cheatsheetfont`, `\cheatcode`, `\cheathead`
and the column type `R`.

## 2. Choosing what stays

The sheet holds about a quarter of the guide, so decide before writing.

- Keep what the reader must reproduce or recall under time pressure. That means definitions in
  one sentence, the formulas with their symbols named, the short derivations the user flagged as
  important, the code skeletons, the commands, the rules of thumb with their numbers, and the
  traps.
- Cut the narrative. That means motivation, experiments and their walk-throughs, history, source
  attributions, the reading list, and review questions.
- A figure rarely earns its space. Replace it with a table or one sentence. When a diagram is
  essential, draw it directly in TikZ inside a box.
- Ask what the sheet is for when the purpose is unclear, such as an exam, an interview or daily
  reference, because that decides which details have a low chance of being needed.
- Tell the user what was cut when delivering.

## 3. Writing main.tex

Copy `assets/latex/cheatsheet/main.tex` to `<out_dir>/cheatsheet/main.tex` and replace its
sample boxes. The build script copies the three style files beside it.

- One idea per box, with a title of two to six words. Boxes follow the order of the guide's
  chapters.
- A box cannot break across columns. Keep each one shorter than about two thirds of a column, and
  split a long topic into two boxes.
- The prose rules of the guide still hold. Write short complete sentences, with no colons,
  semicolons or dashes, and bold a term where it is defined.
- Math is `$...$` inline and `\[ ... \]` displayed. Use the smaller stretch for a box that is
  mostly displays.
- Tables use `tabular` with `@{}` at both ends and `R{...}` columns whose widths are fractions of
  `\linewidth` and sum to at most 0.93 after counting the `l` columns.
- Code goes in `\cheatcode{indent}{text}`, one call per line, because verbatim text cannot be
  used inside a box. Escape `_ # % { }` with a backslash. A line holds 62 characters at 7 pt,
  indent included, so break longer statements across lines.
- When prose and code share a box, set the box stretch for the code and wrap the prose in
  `{\rmfamily ... \par}`.
- Do not shrink the font to make the page limit. Cut content instead.

## 4. Building and checking

```bash
<skill>/scripts/build_cheatsheet.sh <out_dir>/cheatsheet/main.tex 4
uv run --no-project --with pillow --with pymupdf python <skill>/scripts/shoot.py <out_dir>/cheatsheet/main.pdf <shots_dir>
```

The build fails on a LaTeX error, on an overfull box and on more pages than the limit. Read every
page image. Check that no box runs off the bottom of a column, that no code line or table cell
leaves its box, that a double hyphen in a command is still two hyphens, and that no column is left
mostly empty by a tall box that moved to the next one. Reorder neighbouring boxes or use
`\columnbreak` to fix the last case. Deliver the PDF beside the guide's PDF, and keep the
`cheatsheet/` folder with `main.tex` and the three style files so the user can recompile.
