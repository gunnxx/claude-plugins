---
name: model-diagram
description: Draw one complete, detailed and still readable architecture figure of a machine-learning model as SVG, with the real shapes, token counts and layer sizes taken from the source code, and put figures on print-ready A4 PDF pages. Use this whenever the user asks for an architecture diagram, a "complete picture" or "whole model" figure, a flow diagram of a network, policy, VLA, transformer, U-Net or diffusion / flow-matching model, a side-by-side comparison of two models, or a printable one-page version of such figures, and whenever they ask to fix, annotate or extend one (awkward arrows, missing dropout, "how many tokens", "add this explanation to the figure").
---

# Complete model diagrams

The result is one figure per model that a reader can follow from the inputs to the output without the code open:
every step is a box that says what it does and what shape comes out, and the numbers are the real ones. A second
result, when asked for, is an A4 PDF of one or two such figures that prints well.

Bundled files, paths relative to this skill's folder:

| File | Use |
| --- | --- |
| `scripts/figure.py` | The drawing library: `Figure` with boxes, frames, arrows, columns, chains, token strips, residual branches. Import it, do not copy it. |
| `scripts/render_png.py` | Renders an SVG, or a crop of it, to PNG for the visual check. Needs `cairosvg` and `pillow`. |
| `scripts/make_pdf.py` | One-page A4 PDF: one figure upright, or several side by side, made heavier for print. Needs `cairosvg`. |
| `assets/example.py` | A small complete figure in the layout described below. Run it and read it before the first figure. |

Run the scripts with the project's Python plus the extra packages, for example
`uv run --with cairosvg --with pillow python <skill>/scripts/render_png.py fig.svg fig.png`. The library needs
`matplotlib` only for labels that hold `$...$`.

## 1. Collect the facts from the source

A figure is only worth printing if its numbers are right, so read before drawing.

- Read the model code and the configuration of the released checkpoint, not only the class defaults: the two
  often differ in the horizon, the action dimension or the number of blocks. If the code is not on the machine,
  fetch the public repository at the tag of the release.
- For every step note the operation, the input and output shape, and where the conditioning enters (as a token,
  through a norm, by cross-attention).
- Count tokens instead of writing a letter. If a count depends on the input (image size, prompt length), find
  the rule, run the tokenizer or the processor on an example, and draw that example with the rule next to it.
- Note what attends to what: the mask, whether it is causal, and whether a module reads every layer of another
  or only its last output.
- Keep a list of what you could not verify. It goes in the footnote and in the hand-over message.

## 2. Lay out the flow

Use a canvas 1100 wide. A height near 1550 fills an A4 page upright; two figures that share a landscape page
should have about the same height.

- **Numbered parts in reading order.** Each part is a white dashed frame with a bold title that says what
  happens in it ("2. The state and the noisy actions become 51 tokens"). The reader goes from part 1 at the top
  to the output at the bottom.
- **One straight stream.** The tokens that end up as the output run down the middle in one line of arrows, from
  the box that forms them, through the blocks, to the output. Never leave a gap that the reader has to bridge
  with a label such as "tokens after block 15".
- **Conditioning from the sides.** What is read but not transformed (context tokens, a time embedding) runs
  along one side as a rail with an arrow into every block that reads it, and a short label on each arrow saying
  what part of it that block sees. A block with no arrow from a rail visibly does not read it.
- **Repeated blocks once.** Draw one period of the pattern as real boxes, then one dashed box "blocks 4 to 31:
  these four, 7 more times". Give the inside of a block its own detail frame.
- **Loops dashed.** A path taken only at run time (the sampler feeding its output back) is a dashed arrow along
  the outer margin, with the update written on it.
- **Detail frames below the flow.** A frame that explains one box is filled with the light version of that
  box's color, so a blue block is explained in a pale blue frame. Parts of the model stay white.
- **Formulas last.** Training and run-time equations go in a final frame, as short numbered or labelled lines.
- **Footnotes.** Under the figure, in grey: the source (repository, release, config), the example behind any
  variable count, what is trained and what is frozen, and how the model differs from a sibling the reader knows.

When two models are siblings (two versions, or two designs for the same job), give them the same layout so that
the differences are what stands out.

## 3. What goes in a box

- An operation with its sizes: `linear 32 → 1024`, `SigLIP: 27 blocks, D = 1152`, `GeGLU MLP: 2048 → 16384 → 2048`.
- A tensor with its shape: `prefix tokens: (B, 816, 2048)`. Say what a sequence is made of:
  `tokens = [state, 50 actions]`.
- Dropout, norms and activations are boxes or named in a box, in the position they have in the code. A reader
  must be able to tell on which side of a layer a dropout sits.
- A sequence built from several sources is drawn with `strip`: one cell per segment, in order, with the token
  count in the cell and one color per kind. This answers "how many tokens come from the image".
- A mask is drawn as a grid of cells with row and column labels and one sentence on what it means.
- A computation with several stages is written as numbered steps, one per line, not as one nested formula.
- Weights that exist once per variant (per embodiment, per stream) carry a short mark that the part's title
  explains.
- One color per kind of thing across the whole figure and across sibling figures: language blue (`text`),
  vision pink (`image`), actions green (`action`), time yellow (`time`), attention orange (`attention`), neutral
  operations grey (`plain`), raw inputs and the final output white.

## 4. Arrows

Most complaints about a figure are about its arrows.

- An arrow ends 2 pixels before the box it points to. An arrow shorter than about 20 pixels is mostly head: use
  a pitch of 56 or more between stacked boxes.
- A branch-off dot sits at least 14 pixels from any arrow head on the same line, and not between a `+` and the
  box right under it without that room.
- No line runs under or through text. Put a heading on the side of a stream that the residual line does not use.
- An arrow that stands for a whole sequence leaves from a bracket under the sequence or from the middle of its
  box, not from under one cell.
- A feed into a rail joins it between two of its arrows, with a dot, so it does not look like a feed into one
  block.
- Frames are filled. Draw every line that crosses from one part into another after all frames, at the end of
  the script, or a frame will cover it.
- Inputs that a loop returns to sit at the edge of their part, on the side the loop comes from.

## 5. Text

- Labels are 11 or 12 pixels, titles 13 bold, the figure title 15 bold. Estimate a plain label at 5.6 pixels per
  character at size 11 and 6.2 at size 12, and a label with `$...$` at about 7; widen the box if it does not fit.
- Use `$...$` only where a formula needs it, since the whole label then changes font. Symbols outside the basic
  set (a circled dot, floor brackets) are written in words or inside `$...$`.
- Notes are full short sentences. Say what a thing is, not that it is important.

## 6. Write the script

Keep one script next to the notes or the code the figure belongs to (`figures/make_figures.py`), one section per
figure, and commit the script and the SVG together. Import the library by path:

```python
import sys
sys.path.insert(0, "<skill>/scripts")
from figure import Figure

fig = Figure(1100, 1550)
fig.frame(20, 40, 1030, 246, "1. Encoder: the image and the instruction become one sequence of tokens")
end = fig.chain(36, 74, [("camera image, 224 × 224", 180, "white"), ("ViT: 12 blocks, D = 768", 300, "image")])
bottom = fig.column(36, 134, 300, [("state (B, 32)", "white"), ("linear 32 → 1024", "action")])
fig.strip(36, 204, [("image: 196", 740, "image"), ("text: 32", 218, "text")])
fig.save("figures/model_complete.svg")
```

When a part grows after the parts under it are written, take `fig.mark()` before the lower parts and call
`fig.shift(mark, dy)` after them instead of renumbering every coordinate. Lines drawn in page coordinates
afterwards must add the same `dy`.

## 7. Check the picture

Never hand over a figure you have not looked at.

1. Render the whole figure with `render_png.py` and read it as the user will: does every arrow start and end on
   something, does any text leave its box, is anything covered.
2. Render crops at `--scale 3` or more of the dense areas (residual taps, rails, the places where parts meet)
   and check each arrow head and dot.
3. After a change to a shared script, confirm that only the intended SVG files changed.

## 8. Print

`make_pdf.py out.pdf a.svg` gives one upright A4 page; `make_pdf.py out.pdf a.svg b.svg` gives one landscape
page with the figures side by side and a thin line between them. Lines and text are made heavier and the grey
darker; `--plain` keeps the SVG as it is. The script prints the size of the text on paper: below about 4.5 pt,
give the figure its own page instead of sharing one. Render the PDF once (`pdftoppm -r 150 -png`) and look at it.

## 9. Hand over

Say where the figure is, what it was drawn from, and which statements in it are not verified against the code.
If drawing the figure meant reading something the user wanted to work out alone (the solutions of an exercise),
say so before they open it.
