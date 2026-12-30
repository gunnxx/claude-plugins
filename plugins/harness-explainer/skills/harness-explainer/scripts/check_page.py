import argparse
import logging
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

logger = logging.getLogger(__name__)

VOID_TAGS = frozenset({"meta", "link", "br", "img", "path", "rect", "circle", "line", "input", "hr", "source"})
"""Tags that have no closing tag in the pages of this skill."""


class PageCheck(HTMLParser):
    """Collects the structural problems of one HTML page while it is parsed."""

    def __init__(self):
        """Constructor."""
        super().__init__()
        self.problems: list[str] = []
        self.ids: set[str] = set()
        self.anchors: set[str] = set()
        self.remote: set[str] = set()
        self._open: list[str] = []

    # ==============
    # Parser Methods
    # ==============

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]):
        """Record the ids, links and remote sources of a tag and push it on the stack.

        Args:
            tag: Name of the tag.
            attrs: Attribute names and values of the tag.
        """
        given = dict(attrs)

        # Two elements with one id make an anchor ambiguous
        if ident := given.get("id"):
            if ident in self.ids:
                self.problems.append(f"the id {ident!r} is used twice")
            self.ids.add(ident)

        # A link inside the page must have a target; anything loaded from another site breaks a standalone page
        for name in ("href", "src"):
            value = given.get(name) or ""
            if tag == "a" and value.startswith("#"):
                self.anchors.add(value[1:])
            elif tag != "a" and value.startswith(("http://", "https://", "//")):
                self.remote.add(value)

        if tag not in VOID_TAGS:
            self._open.append(tag)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]):
        """Treat a self-closed tag as opened and closed at once.

        Args:
            tag: Name of the tag.
            attrs: Attribute names and values of the tag.
        """
        self.handle_starttag(tag, attrs)
        if tag not in VOID_TAGS:
            self._open.pop()

    def handle_endtag(self, tag: str):
        """Pop a closing tag off the stack, or report that it does not match.

        Args:
            tag: Name of the tag.
        """
        if tag in VOID_TAGS:
            return
        if self._open and self._open[-1] == tag:
            self._open.pop()
        else:
            line, _ = self.getpos()
            self.problems.append(f"line {line}: </{tag}> closes nothing; open tags end with {self._open[-3:]}")

    # ==============
    # Public Methods
    # ==============

    def finish(self) -> list[str]:
        """Add the problems that are only known at the end of the page.

        Returns:
            Every problem found, in the order it was met.
        """
        if self._open:
            self.problems.append(f"never closed: {self._open}")
        for missing in sorted(self.anchors - self.ids):
            self.problems.append(f"a link points to #{missing}, which no element has as id")
        for url in sorted(self.remote):
            self.problems.append(f"loads from another site: {url}")
        return self.problems


def check(path: Path) -> list[str]:
    """Check one explainer or viewer page.

    Args:
        path: The HTML file.

    Returns:
        The problems found: unbalanced tags, duplicate ids, links without a target, files loaded from another
        site, placeholders left from the skeleton, and local images or videos that do not exist.
    """
    text = path.read_text("utf-8")
    parser = PageCheck()
    parser.feed(text)
    problems = parser.finish()

    # The skeleton marks what is to be filled in with words in capitals and with double braces
    visible = re.sub(r"(?s)<(script|style)\b.*?</\1>|<!--.*?-->|<[^>]+>", " ", text)
    for found in sorted(set(re.findall(r"\{\{\w+\}\}|\b[A-Z]{4,}(?: [A-Z]{2,}){2,}\b", visible))):
        problems.append(f"placeholder left in the text: {found!r}")

    # A page opened from disk shows a broken picture when a relative file is missing; sources that a script
    # builds are not known here
    markup = re.sub(r"(?s)<script\b.*?</script>", " ", text)
    for source in re.findall(r"""<(?:img|video|source)\b[^>]*?\bsrc=["']([^"']+)["']""", markup):
        if not source.startswith(("data:", "http", "//")) and not (path.parent / source).is_file():
            problems.append(f"missing file: {source}")
    return problems


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description="Check the structure of explainer and viewer pages.")
    parser.add_argument("pages", type=Path, nargs="+", help="HTML files to check")
    failed = False
    for page in parser.parse_args().pages:
        found = check(page)
        failed = failed or bool(found)
        logger.info("%s: %s", page, "ok" if not found else f"{len(found)} problems")
        for problem in found:
            logger.info("  %s", problem)
    sys.exit(1 if failed else 0)
