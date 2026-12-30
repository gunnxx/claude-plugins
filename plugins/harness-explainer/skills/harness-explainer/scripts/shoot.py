import argparse
import logging
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

logger = logging.getLogger(__name__)

SLICE_HEIGHT = 1500
"""Height in pixels of one screenshot slice, small enough to be read as one image."""


def shoot(page: Path, out: Path, width: int, height: int, themes: tuple[str, ...]) -> list[Path]:
    """Screenshot a page with headless Firefox and cut the picture into slices.

    A Firefox installed as a snap cannot read ``/tmp``, so the profile and the picture are made in a folder under
    the home folder, which is removed afterwards. The page itself is opened where it is, so its relative images,
    videos and data files load.

    Args:
        page: The HTML file.
        out: Folder for the PNG slices.
        width: Width of the window in pixels.
        height: Height of the window in pixels; a page longer than this is cut off.
        themes: The themes to shoot, each ``light`` or ``dark``.

    Returns:
        Paths of the slices, in reading order, theme after theme.
    """
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="harness-explainer-shot-", dir=Path.home()))
    paths = []
    try:
        for theme in themes:
            # Force the theme in a copy next to the page, so relative files still load
            html = page.read_text("utf-8")
            forced = re.sub(r"<html\b([^>]*)>", rf'<html\1 data-theme="{theme}">', html, count=1)
            copy = page.with_name(f".shot-{theme}-{page.name}")
            copy.write_text(forced, "utf-8")

            # Take one tall screenshot
            profile = work / f"profile-{theme}"
            profile.mkdir()
            shot = work / f"{theme}.png"
            try:
                subprocess.run(
                    ["firefox", "--headless", "--no-remote", "--profile", str(profile), "--window-size",
                     f"{width},{height}", "--screenshot", str(shot), copy.as_uri()],
                    check=True, timeout=180, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
            finally:
                copy.unlink()

            # Drop the empty rows below the page, then cut what is left into slices
            image = Image.open(shot).convert("RGB")
            pixels = image.load()
            bottom = image.height - 1
            while bottom > 0 and all(pixels[x, bottom] == pixels[5, bottom] for x in range(0, image.width, 20)):
                bottom -= 1
            for index, top in enumerate(range(0, bottom + 1, SLICE_HEIGHT)):
                path = out / f"{page.stem}-{theme}-{index:02d}.png"
                image.crop((0, top, image.width, min(bottom + 1, top + SLICE_HEIGHT))).save(path)
                paths.append(path)
    finally:
        shutil.rmtree(work)
    return paths


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description="Screenshot an explainer or viewer page in light and dark mode.")
    parser.add_argument("page", type=Path, help="HTML file")
    parser.add_argument("out", type=Path, help="folder for the PNG slices")
    parser.add_argument("--width", type=int, default=1100, help="window width in pixels")
    parser.add_argument("--height", type=int, default=16000, help="window height in pixels")
    parser.add_argument("--themes", nargs="+", default=["light", "dark"], choices=["light", "dark"])
    args = parser.parse_args()
    for made in shoot(args.page.resolve(), args.out.resolve(), args.width, args.height, tuple(args.themes)):
        logger.info("%s", made)
