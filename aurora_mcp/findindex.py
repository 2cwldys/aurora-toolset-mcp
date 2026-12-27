"""The index of the search bar that answers while somebody types (previewer/page/find.js): one small file with each page of the wiki and its parts, a line about each, and the words people ask with.
It is made from the same source as the page "Find it" of the wiki, and written when a page of our own is started, so it is never old. Nothing is sent anywhere.

    runtime\\python.exe aurora_mcp\\findindex.py --site FOLDER     the whole search page, for GitHub Pages
"""
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

import plainwords
import study

ROOT = Path(__file__).resolve().parent.parent
WIKI = "https://github.com/2cwldys/aurora-toolset-mcp/wiki/"


def learned(files, pages):
    """({name of a study page: [what people ask in its lesson]}, {the same: [what leads to a guide or a tool that it covers]})"""
    own, borrowed, about = {}, {}, {}
    for name, page in pages.items():
        for topic in page.covers:
            about.setdefault(topic, name)  # as study.about says it, which reads all pages for each question
    for path in files:
        for line in path.read_text("utf-8").splitlines():
            if found := re.match(r"(lesson|guide|about) ([\w.-]+)(?: ~ [^:]+)?: (.+)", line):
                if name := found[2] if found[1] == "lesson" else about.get(found[2]):
                    (own if found[1] == "lesson" else borrowed).setdefault(name, []).append(found[3].replace(";", " "))
    return own, borrowed


def index():
    """{"wiki": where the pages are, "stop": words that say nothing, "same": [[what is said, what it is called here]], "pages": [[title, address, one line, words of its own, words that lead to what it covers]]}"""
    sys.path.append(str(ROOT / "docs"))
    import wiki_find
    import wiki_look
    for path in sorted((ROOT / "aurora_mcp" / "libraries").glob("*/guides/*.md")):
        wiki_look.of_library(path)
    pages = study.pages()
    own, borrowed = learned([*sorted((ROOT / "aurora_mcp").glob("questions.txt")), *sorted((ROOT / "aurora_mcp" / "libraries").glob("*/questions.txt"))], pages)
    rows = [[page.title, page.address, page.about, " ".join([name.replace("_", " "), *own.get(name, []), *(one.replace("_", " ") for one in page.covers)]), " ".join(borrowed.get(name, []))] for name, page in pages.items()]
    rows += [[page.title, page.name, page.about, "", ""] for key, page in wiki_look.looks().items()]
    texts = {page.address: (page.title, page.about, page.text) for page in pages.values()}
    rows += [[words, address, about, "", ""] for words, address, about in wiki_find.topics(texts, wiki_look.headings) if "#" in address]
    same = [[[one.strip() for one in part.split(",")] for part in line.split(":", 1)] for line in (ROOT / "aurora_mcp" / "synonyms.txt").read_text("utf-8").splitlines() if ":" in line and not line.startswith("#")]
    return {"wiki": WIKI, "stop": sorted(plainwords.STOP | plainwords.WEAK), "same": same, "pages": rows}


def write(folder):
    """find.json in this folder, or nothing if the docs aren't there: the search is a help, and whoever starts a page goes on without it"""
    try:
        text = json.dumps(index(), ensure_ascii=False, separators=(",", ":"))
        Path(folder).mkdir(parents=True, exist_ok=True)
        part = Path(folder) / f"find.json.{os.getpid()}"
        part.write_text(text, "utf-8")
        for tries in range(20):
            try:
                part.replace(Path(folder) / "find.json")
                break
            except PermissionError:  # a virus scanner or another page of ours looks into it right now
                if tries == 19:
                    raise
                time.sleep(0.1)
    except (OSError, ImportError, ValueError):
        return False
    return True


def site(folder):
    """The search page by itself: its HTML, the same script and styles as in our own pages, and the index"""
    folder = Path(folder)
    if not write(folder / "find"):
        raise SystemExit("The index couldn't be made.")
    for name in ("find.js", "find.css"):
        shutil.copy(ROOT / "previewer" / "page" / name, folder / name)
    shutil.copy(ROOT / "docs" / "site" / "index.html", folder / "index.html")


if __name__ == "__main__":
    if sys.argv[1:2] != ["--site"] or len(sys.argv) != 3:
        raise SystemExit(__doc__)
    site(sys.argv[2])
