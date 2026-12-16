# The cheat sheet version

A second, optional output of the skill. It is a landscape sheet of three columns of titled boxes, at
most four pages long unless the user names another limit, so twelve columns in all. It is not a
conversion of the HTML page. It is a rewrite, in LaTeX, of the guide as a slightly more compact
reading. Whatever its name suggests, it keeps the storyline of the guide and is not a list of facts.

## Contents
1. Where the template comes from
2. Keeping the storyline and choosing what stays
3. Writing main.tex
4. Building and checking

## 1. Where the template comes from

The layout and the macro interface follow the Overleaf "Cheat Sheet Template" by stanlrt, licensed
CC BY 4.0, at `overleaf.com/latex/templates/cheat-sheet-template/ffgyfsvvkfhb`. Its `main.tex`
loads three style files, `dependencies`, `formatting` and `cheatsheet`. The gallery page publishes
only `main.tex`, so the three files in `assets/latex/cheatsheet/` are written to match that
interface and the look of the template's preview. Keep the attribution comment at the top of
`dependencies.sty`. Additions to the template are `\cheatsheetfont`, the `cheat` environment, the
code block styles, `\cheatfig`, `\cheatdiagram`, `\cheatbreak`, `\cheatcode`, `\cheathead`, `\gap`,
`\cheatsection`, `\cheatnosection`, `\boxeq`, `\keyeq`, `\keytable`, `\keystar` and the column type `R`.
The columns are built by `cheatsheet.sty` itself and not by `multicol`, so that a box can continue
in the next column, and so that the free room of a column can be spread over its boxes.

## 2. Keeping the storyline and choosing what stays

The sheet is still a proper reading. A reader should be able to follow it from the first box to the
last without the guide.

- Keep the storyline. Open with what the document is for and a short map of its steps. Give each
  step the same arc as the guide, which is the problem, what fails, the repair, and one closing
  line that says where things stand and leads into the next step. Close with a box that tells the
  whole story in one paragraph.
- Compact the prose a little and cut detail, not narrative. Good candidates to cut are
  implementation details with a low chance of being needed, repeated examples, source
  attributions and the reading list.
- Keep figures and add more. A plot of the experiment that a step describes, or a small diagram of
  a structure, explains faster than a paragraph. Aim for at least one per step.
- Keep the derivations the user flagged as important, written out.
- When it is unclear what the sheet is for, or which sections matter, ask. Users often want to
  pick the sections themselves, so offer the list of boxes after the first version.
- Explain a side point in words only, without a numeric example, unless the user asks for one.
- Leave no empty space. See the end of section 3 for how to fill a sheet.
- Tell the user what was cut when delivering.

## 3. Writing main.tex

Copy `assets/latex/cheatsheet/main.tex` to `<out_dir>/cheatsheet/main.tex` and replace its
sample boxes. The build script copies the three style files beside it.

- A box is `\begin{cheat}{title}{stretch} ... \end{cheat}`. One idea per box, with a title of two to
  six words, in the order of the guide. Use the standard term of the field in the title, such as
  `The null-space projector`, because the reader looks for that word.
- **Colour the sections.** Open every section with `\cheatsection{secA}{2.1}{title}`, which draws a
  coloured banner across the column with the number of the section in the guide. All boxes up to the
  next banner take its colour, so the reader sees at once whether the next box is still the same
  section. Give neighbouring sections different colours, `secA` to `secH` in order. The opening box
  stands before the first banner and the closing boxes follow `\cheatnosection`, and they are black.
- **Frame the important formulas and star the main ones.** There are two tiers.
  - `\boxeq{...}` sets a formula in a tinted frame of the section's colour. Use it for every formula
    that is important, also when it is not a main one, such as an error rate, a bound, a steady error
    or a rule of thumb with its number.
  - `\keyeq{...}` adds a gold star to the frame. Keep it for the main, general formulas, such as the
    equation of motion, the design equation of each controller and the central definitions.
  - `\keytable{\begin{tabular}...\end{tabular}}` frames and stars a table that is as important as a
    main formula, for example one that sets the control laws side by side. The frame takes 12 pt of
    the width.

  Steps of a derivation and formulas of an example stay in `\[ ... \]`. When most frames have a star,
  demote some, because the star must tell the two tiers apart. A listing cannot go inside a frame.
  When there is room, close the sheet with a box that lists the main formulas with their section
  numbers, and mark the starred ones there with `\keystar`.
- A box that does not fit in the rest of a column continues at the top of the next one under a tab in
  a lighter shade that reads `title, continued`. So boxes may be long. A table, a picture, a displayed formula
  and a paragraph of up to three lines never break. Use `\cheatbreak` between two boxes to start
  the next one in a new column.
- The prose rules of the guide still hold. Write complete sentences, with no colons, semicolons or
  dashes, and bold a term where it is defined.
- Math is `$...$` inline and `\[ ... \]` displayed. Use the smaller stretch for a box that is
  mostly displays.
- Tables use `tabular` with `@{}` at both ends and `R{...}` columns whose widths are fractions of
  `\linewidth` and sum to at most 0.93 after counting the `l` columns. Put a rule between the rows
  of a comparison table, as the sample does with `\rowline`. When the cells hold stacked sub- and
  superscripts, make the rows taller with `\renewcommand{\arraystretch}{1.75}` inside a group.
- Code goes in a `lstlisting` environment, which draws a shaded block with coloured keywords,
  strings and comments. Python is the default and `[style=cheatsh]` is for shell commands. Write
  the code as it is, with no escaping, starting at the left margin of the file. Separate the
  chunks of a longer snippet with a blank line and a comment that names each chunk. A line holds
  about 60 characters. To keep a listing from breaking across columns, wrap it in `\vbox{ ... }`.
  A listing cannot be used inside the older `\cheatbox{title}{stretch}{contents}` macro.
- A plot is a PDF file drawn at the inner width of a column, 3.2 inches, with 5 to 6 pt text,
  placed with `\cheatfig{figures/name}{caption}`. Draw the plots with a script kept beside
  `main.tex`, from the real data or simulator of the project when there is one, and say so in the
  caption when a plot comes from a toy model instead. When two curves coincide, draw one wide and
  the other thin on top of it. Crop the blank margin above and below the plot when saving it, and
  keep the full width so that all plots have the same scale.
- A diagram is drawn in TikZ for a width of at most 8.2 cm with 5 to 5.5 pt labels. Do not reuse
  the TikZ of the guide's figures, because they are drawn for a full page and their text becomes
  unreadable when scaled down.
- Captions are full sentences in the caption style of `\cheatfig`.
- Do not shrink the font to make the page limit. Cut content instead. Blank margins of figures and
  table cells that wrap for one word are the first place to look.

**Filling the empty space.** The style file spreads the room that is left at the foot of a column over
the lines, the gaps and the displays inside its boxes, up to a limit. What exceeds the limit stays as a
gap between boxes, and a column of tables and listings cannot stretch at all. So take care of the
larger gaps by hand, in this order.

1. Raise the body font, in steps of 0.2 pt up to about 8.2 pt, and the code font to about 6.8 pt, when
   the sheet ends well before its page limit. Take the largest size that still fits.
2. Use what is left on the last page for the list of main formulas and a table of symbols.
3. Make the rows of the tables in a column that is still short a little taller, with `\arraystretch`.
4. When one tall listing, table or figure jumps to the next column and leaves a hole, shorten the text
   before it by a line or two, so that it fits.

Use `\gap` between two thoughts in a box and not a fixed `\vspace`, because only `\gap` can stretch.

## 4. Building and checking

```bash
<skill>/scripts/build_cheatsheet.sh <out_dir>/cheatsheet/main.tex 4
uv run --no-project --with pillow --with pymupdf python <skill>/scripts/shoot.py <out_dir>/cheatsheet/main.pdf <shots_dir>
```

The build fails on a LaTeX error, on an overfull box and on more pages than the limit. Read every
page image, and crop each diagram at a higher resolution, because labels that collide are not
visible at page scale. Check these points.

- No code line or table cell leaves its box, and a double hyphen in a command is still two hyphens.
- No caption is separated from its figure, and no heading is left alone at the foot of a column.
- No continuation holds only a line or two. Move a sentence or use `\cheatbreak` when one does.
- Every curve named in a legend can be seen.
- The last page is filled to its last column, or nearly, and no wide gap is left between two boxes.
- Every section starts with its banner, and no banner stands alone at the foot of a column.
- Only the main formulas carry a star, and the stars in the closing list match those in the boxes.

Deliver the PDF beside the guide's PDF, and keep the `cheatsheet/` folder with `main.tex`, the
figures, the script that draws them and the three style files so the user can recompile.
