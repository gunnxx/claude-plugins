import argparse
import re
from pathlib import Path

import cairosvg

A4 = (210.0, 297.0)
"""Width and height of an A4 page in millimetres, portrait."""

MARGIN = 6.0
"""Margin of the page in millimetres."""

GAP = 8.0
"""Distance between two figures on one page in millimetres. The separator runs through its middle."""

TEXT_MM = 0.085
"""Width of the outline that makes the text heavier, in millimetres on paper."""

LINE_MM = 0.30
"""Width of arrows and lines on paper, in millimetres."""


def for_print(body: str, scale: float) -> str:
    """Make the lines and the text of a figure heavier and its grey darker, without changing the layout.

    Args:
        body: Inner markup of the SVG figure.
        scale: Millimetres on paper per pixel of the figure.

    Returns:
        The markup for print.
    """
    line, text = LINE_MM / scale, TEXT_MM / scale

    # Arrow heads of a fixed size whose tip lies beyond the end of the line, so that the heavier line does not blunt it
    body = re.sub(
        r"<marker.*?</marker>",
        '<marker id="head" markerUnits="userSpaceOnUse" markerWidth="10" markerHeight="9" refX="6.5" refY="4.5" '
        'orient="auto"><path d="M 0 0 L 10 4.5 L 0 9 z" fill="#333333"/></marker>',
        body,
    )

    # Heavier lines and box outlines
    body = re.sub(r'stroke-width="1\.[0-9]"', f'stroke-width="{line:.2f}"', body)
    body = re.sub(
        r'<rect ([^>]*stroke="#[0-9a-f]+"[^>]*)/>',
        lambda m: m.group(0) if "stroke-width" in m.group(1) else f'<rect {m.group(1)} stroke-width="{0.8 * line:.2f}"/>',
        body,
    )

    # Heavier text: an outline in the color of the glyphs, which keeps their width
    outline = rf'fill="\2" stroke="\2" stroke-width="{text:.2f}"'
    body = re.sub(r'<text ([^>]*)fill="(#[0-9a-f]+)"', rf"<text \1{outline}", body)
    body = re.sub(r'<path (d="[^"]*") fill="(#[0-9a-f]+)"/>', rf"<path \1 {outline}/>", body)

    # Darker grey for the notes
    return body.replace("#888888", "#4d4d4d")


def main():
    """Put one figure on a portrait A4 page, or several side by side on a landscape one."""
    parser = argparse.ArgumentParser(description="One-page A4 PDF of one or more SVG figures, made heavier for print.")
    parser.add_argument("output", type=Path, help="PDF file to write")
    parser.add_argument("figures", type=Path, nargs="+", help="SVG figures, from left to right")
    parser.add_argument("--plain", action="store_true", help="keep the lines and the text as they are in the SVG")
    args = parser.parse_args()

    # Read the size and the inner markup of each figure
    parts = []
    for source in args.figures:
        svg = source.read_text()
        w, h = (float(v) for v in re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups())
        parts.append((w, h, svg[svg.index(">") + 1 : svg.rindex("</svg>")]))

    # One figure stands upright; several lie side by side and share one scale, so that their text has one size
    page_w, page_h = A4 if len(parts) == 1 else A4[::-1]
    free_w = page_w - 2 * MARGIN - GAP * (len(parts) - 1)
    scale = min(free_w / sum(w for w, _, _ in parts), (page_h - 2 * MARGIN) / max(h for _, h, _ in parts))
    used_w = sum(w for w, _, _ in parts) * scale + GAP * (len(parts) - 1)
    x, top = (page_w - used_w) / 2, (page_h - max(h for _, h, _ in parts) * scale) / 2

    # Place the figures, all starting at the same height, with a thin line between neighbours
    page = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{page_w}mm" height="{page_h}mm" viewBox="0 0 {page_w} {page_h}">'
        f'<rect width="{page_w}" height="{page_h}" fill="#ffffff"/>'
    )
    for i, (w, h, body) in enumerate(parts):
        body = body if args.plain else for_print(body, scale)
        if i:
            mid = x - GAP / 2
            page += f'<line x1="{mid}" y1="{top}" x2="{mid}" y2="{page_h - top}" stroke="#333333" stroke-width="0.35"/>'
        page += f'<svg x="{x}" y="{top}" width="{w * scale}" height="{h * scale}" viewBox="0 0 {w} {h}">{body}</svg>'
        x += w * scale + GAP
    cairosvg.svg2pdf(bytestring=(page + "</svg>").encode(), write_to=str(args.output))
    print(f"{args.output}: {scale:.3f} mm per pixel, so 11 px text prints at {11 * scale / 0.3528:.1f} pt")


if __name__ == "__main__":
    main()
