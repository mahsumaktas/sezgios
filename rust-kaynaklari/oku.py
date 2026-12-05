"""Read an excerpt of the pinned offline Rust documentation."""

import argparse
import re
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

from donanim import DIRECTORY as HARDWARE, TITLES as HARDWARE_TOPICS
from hazirla import CACHE, VERSION


ROOT = CACHE / VERSION / "rust-docs/share/doc/rust/html"
TOPICS = {
    "core": "core/index.html",
    "allocator": "core/alloc/trait.GlobalAlloc.html",
    "cargo-features": "cargo/reference/features.html",
    "arm64": "rustc/platform-support/aarch64-unknown-none.html",
    "unsafe": "reference/unsafe-keyword.html",
    "asm": "reference/inline-assembly.html",
}
LIMIT = 1600
PREFIX = "donanim/"
LEADERS = re.compile(r"(\.\s*){5,}|(\s\.)+\s+\d+\s*$")


class Article(HTMLParser):
    """Both rustdoc and mdBook place their article inside main."""

    blocks = {"p", "div", "li", "tr", "br", "pre", "h1", "h2", "h3", "h4", "dt", "dd"}
    ignored = {"script", "style", "nav", "rustdoc-toolbar", "button"}

    def __init__(self):
        super().__init__()
        self.active = False
        self.hidden = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            self.active = True
        if self.active and tag in self.ignored:
            self.hidden += 1
        if self.active and not self.hidden and tag in self.blocks:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if self.active and tag in self.ignored and self.hidden:
            self.hidden -= 1
        if self.active and not self.hidden and tag in self.blocks:
            self.parts.append("\n")
        if tag == "main":
            self.active = False

    def handle_data(self, data):
        if self.active and not self.hidden:
            self.parts.append(data)

    def text(self):
        lines = (" ".join(line.split()) for line in "".join(self.parts).splitlines())
        return "\n".join(line for line in lines if line)


def clean(raw):
    lines = (" ".join(line.split()) for line in unicodedata.normalize("NFKC", raw).splitlines())
    return "\n".join(line for line in lines if line)


def hardware(parser, topic, find):
    """Read a prepared hardware text (installed by donanim.py) without loading it all."""
    name = topic[len(PREFIX):]
    if name not in HARDWARE_TOPICS:
        parser.error(f"unknown hardware topic: {name!r} (see --list)")
    root = HARDWARE.resolve()
    page = (HARDWARE / f"{name}.txt")
    if page.is_symlink() or page.resolve().parent != root:
        parser.error("expected a regular hardware text inside the hardware cache")
    if not page.is_file():
        parser.exit(1, "Missing hardware text. Run: python3 rust-kaynaklari/donanim.py\n")
    raw = page.read_text(encoding="utf-8", errors="replace")
    if find is None:
        text = clean(raw[:LIMIT * 12])
        if not text:
            parser.exit(1, f"No text in {topic}\n")
        return text[:LIMIT - 1].rstrip()
    words = find.split()
    if not words:
        parser.error("--find requires nonempty text")
    pattern = re.compile(r"\s+".join(re.escape(word) for word in words), re.IGNORECASE)
    hit = None
    for match in pattern.finditer(raw):
        # A missing newline means the match is on the last line, not "drop the last byte".
        end = raw.find("\n", match.end())
        if end < 0:
            end = len(raw)
        line = raw[raw.rfind("\n", 0, match.start()) + 1:end]
        if hit is None:
            hit = match
        if not LEADERS.search(line):  # skip table-of-contents lines
            hit = match
            break
    if hit is None:
        parser.exit(1, f"No match in {topic}\n")
    window = clean(raw[max(0, hit.start() - 600):hit.start() + LIMIT * 6])
    inner = pattern.search(window)
    start = max(0, inner.start() - 120) if inner else 0
    return window[start:start + LIMIT - 1].rstrip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic", nargs="?", help="topic or HTML path relative to the docs root")
    parser.add_argument("--list", action="store_true", help="list topics and HTML paths")
    parser.add_argument("--find", metavar="TEXT", help="show the first match on the selected page")
    args = parser.parse_args()
    if args.list:
        if args.topic or args.find is not None:
            parser.error("--list takes no topic or search term")
        for name, path in TOPICS.items():
            print(name, path, sep="\t")
        for name, title in HARDWARE_TOPICS.items():
            print(PREFIX + name, title, sep="\t")
        return
    if not args.topic:
        parser.error("choose a topic or HTML path (see --list)")
    if args.topic.startswith(PREFIX):
        print(hardware(parser, args.topic, args.find))
        return
    relative = Path(TOPICS.get(args.topic, args.topic))
    root = ROOT.resolve()
    page = (root / relative).resolve()
    if relative.is_absolute() or ".." in relative.parts or relative.suffix != ".html" or root not in page.parents:
        parser.error("expected a relative HTML path inside the docs root")
    if not root.is_dir():
        parser.exit(1, "Missing offline docs. Run: python3 rust-kaynaklari/hazirla.py\n")
    if not page.is_file():
        parser.exit(1, f"Page missing: {relative}\n")
    article = Article()
    article.feed(page.read_text(encoding="utf-8"))
    article.close()
    text = article.text()
    if not text:
        parser.exit(1, f"No article text in {relative}\n")
    start = 0
    if args.find is not None:
        words = args.find.split()
        if not words:
            parser.error("--find requires nonempty text")
        pattern = r"\s+".join(re.escape(word) for word in words)
        match = re.search(pattern, text, re.IGNORECASE)
        if not match:
            parser.exit(1, f"No match in {relative}\n")
        start = max(0, match.start() - 120)
    print(text[start:start + LIMIT - 1].rstrip())


if __name__ == "__main__":
    main()
