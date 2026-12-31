"""The index of the search bar that answers while somebody types (previewer/page/find.js): one small file with each page of the wiki and its parts, a line about each, and the words people ask with.
It is made from the same source as the page "Find it" of the wiki, and written when a page of our own is started, so it is never old. Nothing is sent anywhere.

    runtime\\python.exe aurora_mcp\\findindex.py --site FOLDER     the whole search page, for GitHub Pages
"""
import functools
import hashlib
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "aurora_mcp"))  # first: the bundled Python knows a folder of that name itself, and in a copy of the project that is the one of the original
sys.path.append(str(ROOT / "docs"))

import examples  # noqa: E402
import plainwords  # noqa: E402
import study  # noqa: E402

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


def tools_in(text, covers=()):
    """The tools that somebody needs for what stands there, those it is about first"""
    return list(dict.fromkeys([*(one for one in covers if one in examples.takes()), *(tool for _, tool, _ in examples.in_text(text))]))


def sections(text, headings):
    """[(anchor, text)] of each part of the second level"""
    return zip([anchor for level, _, anchor in headings(text) if level == 2], [part for head, part in study.parts(text) if head])


def index():
    """{"wiki": where the pages are, "stop": words that say nothing, "same": [[what is said, what it is called here]], "calls": {tool: a call of it},
    "pages": [[title, address, one line, words of its own, words that lead to what it covers, [the tools that it calls or covers]]]}"""
    import wiki_find
    import wiki_look
    for path in sorted((ROOT / "aurora_mcp" / "libraries").glob("*/guides/*.md")):
        wiki_look.of_library(path)
    pages = study.pages()
    own, borrowed = learned([*sorted((ROOT / "aurora_mcp").glob("questions.txt")), *sorted((ROOT / "aurora_mcp" / "libraries").glob("*/questions.txt"))], pages)
    rows = [[page.title, page.address, page.about, " ".join([name.replace("_", " "), *own.get(name, []), *(one.replace("_", " ") for one in page.covers)]), " ".join(borrowed.get(name, [])), tools_in(page.text, page.covers)] for name, page in pages.items()]
    rows += [[page.title, page.name, page.about, "", "", []] for key, page in wiki_look.looks().items()]
    texts = {page.address: (page.title, page.about, page.text) for page in pages.values()}
    its = {f"{page.address}#{anchor}": text for page in pages.values() for anchor, text in sections(page.text, wiki_look.headings)}
    rows += [[words, address, about, "", "", tools_in(its.get(address, ""))] for words, address, about in wiki_find.topics(texts, wiki_look.headings) if "#" in address]
    same = [[[one.strip() for one in part.split(",")] for part in line.split(":", 1)] for line in (ROOT / "aurora_mcp" / "synonyms.txt").read_text("utf-8").splitlines() if ":" in line and not line.startswith("#")]
    return {"wiki": WIKI, "stop": sorted(plainwords.STOP | plainwords.WEAK), "same": same, "calls": examples.of_tools(), "pages": rows}


def pages():
    """{address: {"title", "text", "calls": {code: [tool, what is given to it]}}} of each page that can be read in a window of ours (previewer/page/wikipage.js). calls: those that can be tried there.
    None in the tests of the code, as in study.files: each of them that opens a page would hang on all of the docs then"""
    if os.environ.get("AURORA_STUDY") == "none":
        return {}
    import make_wiki
    return {address: {"title": title, "text": text, "calls": {code: [tool, given] for code, tool, given in examples.in_text(text) if given is not None and examples.can_be_tried(tool)}}
            for address, (title, text) in make_wiki.readable(WIKI.removesuffix("/wiki/")).items()}


def state():
    """Changes with each file that the list and the pages are made of"""
    files = [Path(__file__), examples.__file__, *(ROOT / "docs").glob("*.md"), *(ROOT / "docs").glob("*.py"), *(ROOT / "aurora_mcp").glob("*.txt"), *(ROOT / "aurora_mcp").glob("*/*.md"), *(ROOT / "aurora_mcp" / "kept").rglob("*.txt"),
             ROOT / "README.md", examples.SERVER, *examples.LIBRARIES.glob("*/*.txt"), *examples.LIBRARIES.glob("*/*.py"), *examples.LIBRARIES.glob("*/guides/*.md"), *examples.LIBRARIES.glob("*/study/*.md"), *examples.LIBRARIES.glob("*/kept/*.txt")]
    said = os.environ.get("AURORA_STUDY", "") + "".join(f"{path}{there.st_mtime_ns}{there.st_size}" for path in files if (there := os.stat(path)))
    return hashlib.sha256(said.encode()).hexdigest()


def put(path, text):
    """Nobody reads half of it"""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f"{path.name}.{os.getpid()}")
    part.write_text(text, "utf-8")
    for tries in range(20):
        try:
            part.replace(path)
            return
        except PermissionError:  # a virus scanner or another page of ours looks into it right now
            if tries == 19:
                raise
            time.sleep(0.1)


def short(what):
    return json.dumps(what, ensure_ascii=False, separators=(",", ":"))


@functools.lru_cache(1)
def of_now(_):
    """The pages as text, once for each state of the files"""
    return short(pages())


def write(folder, whole=True):
    """find.json in this folder, and pages.json with the pages themselves if whole. False if the docs aren't there: the search is a help, and whoever starts a page goes on without it.
    They are made anew only if something in them has changed, for somebody waits for the page"""
    folder = Path(folder)
    try:
        now, made = state(), folder / "made.txt"
        if whole and made.is_file() and made.read_text("utf-8") == now and all((folder / name).is_file() for name in ("find.json", "pages.json")):
            return True
        made.unlink(missing_ok=True)
        put(folder / "find.json", short(index()))
        if whole:
            put(folder / "pages.json", of_now(now))
            put(made, now)
    except (OSError, ImportError, ValueError):
        return False
    return True


def site(folder):
    """The search page by itself: its HTML, the same script and styles as in our own pages, and the index"""
    folder = Path(folder)
    if not write(folder / "find", whole=False):
        raise SystemExit("The index couldn't be made.")
    for name in ("find.js", "find.css"):
        shutil.copy(ROOT / "previewer" / "page" / name, folder / name)
    shutil.copy(ROOT / "docs" / "site" / "index.html", folder / "index.html")
    for_programs(folder)


SITE = "https://2cwldys.github.io/aurora-toolset-mcp/"


def for_programs(folder):
    """What a program finds that only knows the address of the site: llms.txt with a line about each page, the pages themselves as text, and sitemap.xml with the addresses of all that"""
    made, about = pages(), {}
    for title, address, line, *_ in index()["pages"]:
        about.setdefault(address, line)
    for address, page in made.items():
        put(folder / "wiki" / f"{address}.md", f"{page['text'].strip()}\n")
    line = lambda address: f"- [{made[address]['title']}]({SITE}wiki/{address}.md)" + (f": {about[address]}" if about.get(address) else "")
    guides, others = [one for one in made if one.startswith("Guide-")], [one for one in made if not one.startswith("Guide-")]
    put(folder / "llms.txt", "\n".join([
        "# Aurora toolset MCP", "", "> Builds modules for Neverwinter Nights: Enhanced Edition from plain words: areas, people, talks, quests, items, scripts. An MCP server for Claude and for local models, and a toolset of its own.", "",
        f"The wiki for people: {WIKI}. All its pages lie here as Markdown.",
        f"The list for a search, as JSON: {SITE}find/find.json. Each row of `pages`: title, address, one line about it, words that people ask with, words that lead to it, the tools it needs. `calls` has one example for each tool.",
        "Once an hour is often enough: it only changes with an update.", "", "## Pages", "", *map(line, others), "", "## Guides, short and for agents", "", *map(line, guides), ""]))
    there = [SITE, f"{SITE}llms.txt", f"{SITE}find/find.json", *(f"{SITE}wiki/{address}.md" for address in made)]
    put(folder / "sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{escape(one)}</loc></url>\n" for one in there) + "</urlset>\n")


if __name__ == "__main__":
    if sys.argv[1:2] != ["--site"] or len(sys.argv) != 3:
        raise SystemExit(__doc__)
    site(sys.argv[2])
