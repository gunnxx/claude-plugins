import html
from pathlib import Path

# ======
# Colors
# ======

COLORS = {
    "text": "#cfe6fb",
    "image": "#efd6f2",
    "action": "#d5efcf",
    "time": "#fff1b8",
    "attention": "#fcd9b6",
    "plain": "#e6e6e6",
    "white": "#ffffff",
    "text_light": "#edf5fd",
    "image_light": "#f9eefa",
    "action_light": "#eef8ec",
    "time_light": "#fffae3",
    "attention_light": "#fef0e2",
}
"""Fills by the kind of thing a box holds. The ``_light`` fills are for the frame that explains a box of that kind."""

STROKE = "#333333"
"""Color of lines, outlines and text."""

GREY = "#888888"
"""Color of notes and of the outlines of grid cells."""

FONT = 'font-family="Helvetica, Arial, sans-serif"'
"""Font attribute of every plain label."""

# ======
# Layout
# ======

BOX_H = 34
"""Height of a box of a column or a chain, in pixels."""

HEAD = 2
"""Distance at which an arrow stops before the box it points to, so that its head stays clear of the outline."""


class Figure:
    """An SVG figure built from boxes, frames, arrows and labels.

    Coordinates are pixels with the origin at the top left. A label that holds ``$...$`` is typeset with
    matplotlib's mathtext and drawn as a path, so it looks the same in every viewer; every other label is SVG text.

    Args:
        width: Width of the canvas.
        height: Height of the canvas.
    """

    def __init__(self, width: float, height: float):
        """Constructor."""
        self.width = width
        self.height = height
        self._items: list[str] = []

    # =====
    # Boxes
    # =====

    def box(
        self, x: float, y: float, w: float, h: float, label: str = "", color: str = "plain", size: int = 12,
        dash: bool = False,
    ):
        """Draw a rounded box with a centred label.

        Args:
            x: Left edge.
            y: Top edge.
            w: Width.
            h: Height.
            label: Text in the box.
            color: Fill, a key of :data:`COLORS`.
            size: Font size of the label.
            dash: Whether the outline is dashed, for something that stands for several things.
        """
        style = ' stroke-dasharray="5,4"' if dash else ""
        self._items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{COLORS[color]}" stroke="{STROKE}"{style}/>'
        )
        if label:
            self.text(x + w / 2, y + h / 2 + size * 0.35, label, size)

    def frame(self, x: float, y: float, w: float, h: float, title: str = "", color: str = "white"):
        """Draw a dashed panel with a bold title in its top left corner.

        Draw a frame before its contents and before any line that crosses it: a frame is filled and hides
        whatever was drawn earlier.

        Args:
            x: Left edge.
            y: Top edge.
            w: Width.
            h: Height.
            title: Title of the panel.
            color: Fill, a key of :data:`COLORS`. White for a part of the model, a ``_light`` fill for a detail.
        """
        self.box(x, y, w, h, color=color, dash=True)
        if title:
            self.text(x + 16, y + 20, title, 13, "start", bold=True)

    def cell(self, x: float, y: float, w: float, h: float, color: str = "white", label: str = "", size: int = 11):
        """Draw a cell with square corners, for a mask grid or a strip of tokens.

        Args:
            x: Left edge.
            y: Top edge.
            w: Width.
            h: Height.
            color: Fill, a key of :data:`COLORS`.
            label: Text in the cell.
            size: Font size of the label.
        """
        self._items.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{COLORS[color]}" stroke="{GREY}"/>'
        )
        if label:
            self.text(x + w / 2, y + h / 2 + size * 0.35, label, size)

    def card(self, x: float, y: float, w: float, title: str, lines: list[str], color: str = "white") -> float:
        """Draw a box that describes one module: a bold title and its settings, one per line.

        Args:
            x: Left edge.
            y: Top edge.
            w: Width.
            title: Name of the module.
            lines: Settings of the module.
            color: Fill, a key of :data:`COLORS`.

        Returns:
            The y of the bottom of the card.
        """
        height = 34 + 18 * len(lines)
        self.box(x, y, w, height, color=color)
        self.text(x + 12, y + 20, title, 12, "start", bold=True)
        for i, line in enumerate(lines):
            self.text(x + 12, y + 40 + 18 * i, line, 11, "start")
        return y + height

    # ====
    # Text
    # ====

    def text(
        self, x: float, y: float, label: str, size: int = 12, anchor: str = "middle", color: str = STROKE,
        bold: bool = False,
    ):
        """Write one line of text.

        Args:
            x: The x of the anchor.
            y: The y of the baseline.
            label: Text. With ``$...$`` in it the whole label is typeset by mathtext.
            size: Font size.
            anchor: ``start``, ``middle`` or ``end``.
            color: Color of the glyphs.
            bold: Whether the text is bold.
        """
        if "$" in label:
            self._items.append(_math_path(x, y, label, size, anchor, color, bold))
            return
        weight = ' font-weight="bold"' if bold else ""
        self._items.append(
            f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}" {FONT}{weight}>'
            f"{html.escape(label, quote=False)}</text>"
        )

    def note(self, x: float, y: float, lines: list[str], size: int = 12):
        """Write grey lines of explanation, left-aligned.

        Args:
            x: Left edge.
            y: Baseline of the first line.
            lines: Lines of text.
            size: Font size.
        """
        for i, line in enumerate(lines):
            self.text(x, y + 20 * i, line, size, "start", GREY)

    # =====
    # Lines
    # =====

    def arrow(self, x1: float, y1: float, x2: float, y2: float, dash: bool = False):
        """Draw a straight arrow.

        Args:
            x1: Start x.
            y1: Start y.
            x2: End x, where the head points.
            y2: End y.
            dash: Whether the line is dashed, for a path taken only at run time or only in training.
        """
        self.line([(x1, y1), (x2, y2)], arrow=True, dash=dash)

    def line(self, points: list[tuple[float, float]], arrow: bool = False, dash: bool = False, color: str = STROKE):
        """Draw a line through points, with square corners.

        Args:
            points: Corners of the line.
            arrow: Whether the line ends in an arrow head.
            dash: Whether the line is dashed.
            color: Color of the line.
        """
        style = ' stroke-dasharray="5,4"' if dash else ""
        head = ' marker-end="url(#head)"' if arrow else ""
        d = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
        self._items.append(f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="1.4"{style}{head}/>')

    def dot(self, x: float, y: float):
        """Mark the point where a line branches off another.

        Keep a dot at least 14 pixels away from an arrow head on the same line, or the branch seems to leave
        from the head.

        Args:
            x: Centre x.
            y: Centre y.
        """
        self._items.append(f'<circle cx="{x}" cy="{y}" r="3" fill="{STROKE}"/>')

    # ======
    # Groups
    # ======

    def column(
        self, x: float, y: float, w: float, rows: list[tuple[str, str]], pitch: float = 60, size: int = 11
    ) -> float:
        """Draw boxes from top to bottom, joined by arrows.

        Args:
            x: Left edge of the boxes.
            y: Top edge of the first box.
            w: Width of the boxes.
            rows: Boxes from top to bottom, each ``(label, color)``.
            pitch: Distance between the tops of two boxes. Below 56 the arrows are little more than their heads.
            size: Font size of the labels.

        Returns:
            The y of the bottom of the last box.
        """
        for i, (label, color) in enumerate(rows):
            top = y + pitch * i
            if i:
                self.arrow(x + w / 2, top - pitch + BOX_H, x + w / 2, top - HEAD)
            self.box(x, top, w, BOX_H, label, color, size)
        return y + pitch * (len(rows) - 1) + BOX_H

    def chain(
        self, x: float, y: float, cells: list[tuple[str, float, str]], h: float = BOX_H, gap: float = 26, size: int = 12
    ) -> float:
        """Draw boxes from left to right, joined by arrows.

        Args:
            x: Left edge of the first box.
            y: Top edge of the boxes.
            cells: Boxes from left to right, each ``(label, width, color)``.
            h: Height of the boxes.
            gap: Distance between two boxes.
            size: Font size of the labels.

        Returns:
            The x of the right edge of the last box.
        """
        for i, (label, w, color) in enumerate(cells):
            if i:
                self.arrow(x - gap, y + h / 2, x - HEAD, y + h / 2)
            self.box(x, y, w, h, label, color, size)
            x += w + gap
        return x - gap

    def strip(self, x: float, y: float, cells: list[tuple[str, float, str]], h: float = BOX_H) -> float:
        """Draw one sequence of tokens as touching cells, to show what it is made of and in which order.

        Args:
            x: Left edge of the first cell.
            y: Top edge of the cells.
            cells: Segments from left to right, each ``(label, width, color)``. Put the token count in the label.
            h: Height of the cells.

        Returns:
            The x of the right edge of the last cell.
        """
        for label, w, color in cells:
            self.cell(x, y, w, h, color, label)
            x += w
        return x

    def branch(self, sx: float, y: float, start: float, cells: list[tuple[str, float, str]]) -> float:
        """Draw one residual branch: it leaves a vertical stream, runs through layers and is added back.

        Args:
            sx: The x of the stream.
            y: The y of the centre of the layers.
            start: The y at which the stream arrives from above.
            cells: Layers from left to right, each ``(label, width, color)``.

        Returns:
            The y of the bottom of the ``+`` box, where the stream goes on.
        """
        self.arrow(sx, start, sx, y + 38 - HEAD)
        self.dot(sx, y)
        self.arrow(sx, y, sx + 40 - HEAD, y)
        end = self.chain(sx + 40, y - 16, cells, h=32, gap=14)
        last = end - cells[-1][1] / 2
        self.line([(last, y + 16), (last, y + 50), (sx + 12 + HEAD, y + 50)], arrow=True)
        self.box(sx - 12, y + 38, 24, 24, "+", "white", size=13)
        return y + 62

    # ===========
    # Whole figure
    # ===========

    def mark(self) -> int:
        """Return a mark of what has been drawn so far, for :meth:`shift`."""
        return len(self._items)

    def shift(self, start: int, dy: float, end: int | None = None):
        """Move everything drawn between two marks down, to make room after a part above has grown.

        Args:
            start: Mark taken before the part to move.
            dy: Distance to move it down.
            end: Mark taken after the part, or None for everything drawn since ``start``.
        """
        end = len(self._items) if end is None else end
        self._items[start:end] = [f'<g transform="translate(0,{dy})">', *self._items[start:end], "</g>"]

    def save(self, path: str | Path):
        """Write the figure as an SVG file.

        Args:
            path: File to write.
        """
        head = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" '
            f'viewBox="0 0 {self.width} {self.height}">'
            '<defs><marker id="head" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto">'
            f'<path d="M 0 0 L 8 4 L 0 8 z" fill="{STROKE}"/></marker></defs>'
            f'<rect width="{self.width}" height="{self.height}" fill="{COLORS["white"]}"/>'
        )
        Path(path).write_text(head + "".join(self._items) + "</svg>\n")


# ===============
# Private helpers
# ===============


def _math_path(x: float, y: float, label: str, size: int, anchor: str, color: str, bold: bool) -> str:
    """Typeset a label that holds ``$...$`` formulas with mathtext and return it as an SVG path."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath

    prop = FontProperties(family="DejaVu Sans", weight="bold" if bold else "normal")
    path = TextPath((0, 0), label, size=size, prop=prop)
    extents = path.get_extents()
    left = {"start": x - extents.x0, "middle": x - (extents.x0 + extents.x1) / 2, "end": x - extents.x1}[anchor]
    parts = []
    for points, code in path.iter_segments():
        xy = " ".join(f"{left + px:.2f},{y - py:.2f}" for px, py in zip(points[0::2], points[1::2]))
        parts.append({1: "M", 2: "L", 3: "Q", 4: "C", 79: "Z"}[code] + ("" if code == 79 else xy))
    return f'<path d="{" ".join(parts)}" fill="{color}"/>'
