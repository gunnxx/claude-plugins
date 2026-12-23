import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from figure import Figure

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
"""Folder the figure is written to."""


def toy_policy():
    """Draw a small made-up policy: a vision-language encoder, and action tokens that read it by cross-attention."""
    fig = Figure(1100, 840)
    fig.text(550, 26, "Toy policy: the flow from the inputs to the actions", 15, bold=True)

    # Part 1: one row per modality, then the sequence they form, with the token count of every segment
    fig.frame(20, 40, 1030, 246, "1. Encoder: the image and the instruction become one sequence of tokens")
    fig.chain(36, 74, [("camera image, 224 × 224", 180, "white"), ("ViT: 16 × 16 patches, 12 blocks, D = 768", 300, "image"),
                       ("linear 768 → 512", 200, "image"), ("196 image tokens", 230, "image")])
    end = fig.chain(36, 134, [("instruction", 180, "white"), ("tokenizer: at most 32 ids", 300, "plain"),
                              ("embedding table, D = 512", 200, "text"), ("32 text tokens", 230, "text")])
    fig.line([(end, 91), (end + 16, 91), (end + 16, 221), (end - 34 + 2, 221)], arrow=True)
    fig.arrow(end - 115, 168, end - 115, 202)
    fig.strip(36, 204, [("image: 196", 740, "image"), ("text: 32", 218, "text")])
    fig.note(36, 258, ["One sequence of 228 tokens. Pink: image tokens. Blue: text tokens. It is the context c (B, 228, 512)."])

    # Part 2: the tokens that run through the decoder
    fig.frame(20, 300, 1030, 146, "2. The noisy actions become 16 tokens")
    fig.box(728, 334, 300, 34, r"noisy actions $A^{t}$ (B, 16, 7)", "white")
    fig.arrow(728, 351, 684, 351)
    fig.box(382, 334, 300, 34, "linear 7 → 512", "action")
    fig.arrow(382, 351, 338, 351)
    fig.box(36, 334, 300, 34, "+ learned position", "plain")
    fig.arrow(186, 368, 186, 392)
    fig.box(36, 394, 992, 36, "tokens x: (B, 16, 512)", "action")

    # Part 3: the stream runs straight down; the context comes from the left and the time from the right
    fig.frame(20, 460, 1030, 250, "3. Decoder: 6 blocks, width 512")
    for i, (label, color, dash) in enumerate((("block 0: cross-attention to c, then MLP", "attention", False),
                                              ("blocks 1 to 5: the same block, 5 more times", "plain", True),
                                              ("linear 512 → 7", "action", False))):
        y = 500 + 70 * i
        fig.box(380, y, 410, 44, label, color, dash=dash)
        if i:
            fig.arrow(585, y - 26, 585, y - 2)
        if i < 2:
            fig.arrow(820, y + 22, 792, y + 22)
    fig.column(850, 500, 184, [(r"time $t$ (B,)", "time"), ("sine-cosine, MLP: (B, 512)", "time")])
    fig.line([(850, 577), (820, 577)])
    fig.dot(820, 577)
    fig.line([(820, 522), (820, 592)])
    fig.box(380, 730, 410, 36, "velocity v (B, 16, 7)", "white")
    fig.arrow(585, 684, 585, 728)
    fig.note(36, 800, ["Toy model with made-up sizes, to show the layout: numbered parts, one straight stream, conditioning from the sides.",
                       "A real figure names its source here: the repository, the commit or release, and the config the numbers come from."])

    # Lines that cross the parts come last, so that no frame covers them
    fig.arrow(585, 430, 585, 498)
    fig.line([(36, 221), (10, 221), (10, 592)])
    for y, label in ((522, "all 228 tokens"), (592, "all 228 tokens")):
        fig.dot(10, y)
        fig.arrow(10, y, 378, y)
        fig.text(205, y - 8, label, 11)
    fig.line([(790, 748), (1075, 748), (1075, 351), (1030, 351)], arrow=True, dash=True)
    fig.text(1066, 740, "run time: A ← A + 0.1 v, then again", 11, "end")
    fig.save(OUT / "toy_policy.svg")


if __name__ == "__main__":
    toy_policy()
