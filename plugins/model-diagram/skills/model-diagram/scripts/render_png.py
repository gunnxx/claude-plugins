import argparse
from pathlib import Path

import cairosvg


def main():
    """Render an SVG figure, or one region of it, to a PNG for a visual check."""
    parser = argparse.ArgumentParser(description="Render an SVG figure or a crop of it to PNG.")
    parser.add_argument("figure", type=Path, help="SVG figure")
    parser.add_argument("output", type=Path, help="PNG file to write")
    parser.add_argument("--scale", type=float, default=1.5, help="pixels of the PNG per pixel of the figure")
    parser.add_argument("--crop", type=float, nargs=4, metavar=("X0", "Y0", "X1", "Y1"),
                        help="region to keep, in pixels of the figure; use it with a scale of 3 or more to check arrows")
    args = parser.parse_args()

    cairosvg.svg2png(url=str(args.figure), write_to=str(args.output), scale=args.scale)
    if args.crop:
        from PIL import Image

        image = Image.open(args.output)
        image.crop(tuple(int(v * args.scale) for v in args.crop)).save(args.output)


if __name__ == "__main__":
    main()
