"""Which page of the wiki tells more about a passage that look_up found, and which library stands behind it. So an agent that is asked whether something can be done answers with a link, too.
The names of the pages come from where the wiki takes them: the study pages, the guides and the headings of docs/PITFALLS.md, see docs/make_wiki.py."""
import functools
import re
from pathlib import Path

import catalog
import lookup
import shelf
import study

WIKI = "https://github.com/2cwldys/aurora-toolset-mcp/wiki/"
HERE = Path(__file__).resolve().parent
PITFALLS = HERE.parent / "docs" / "PITFALLS.md"
FILES, PAGES = 3, 3  # so many files of a library are named, and so many pages: the answer stays short


def words(text):
    return "-".join(re.findall(r"[A-Za-z0-9]+", text))


@functools.lru_cache(1)
def headings(path=PITFALLS):
    return tuple(head for head, _ in study.parts(path.read_text("utf-8")) if head) if path.is_file() else ()


def library_of(path):
    """The library that a guide or a study page lies in, or "" """
    parts = Path(path).parts
    return parts[parts.index("libraries") + 1] if "libraries" in parts[:-1] else ""


def of(find):
    """-> (address of its page, library or ""), or None: the wiki says nothing about it"""
    if find.where.startswith(catalog.BUILT):
        head = next((head for head in headings() if find.where.startswith(f"{catalog.BUILT}, {head}")), "")
        return (f"Pitfalls-{words(head)}", "") if head else None
    opened = re.match(r'guide\("(study )?([\w-]+)', find.call)
    if not opened:
        return None
    lesson, name = opened.groups()
    if name == "start" and not lesson:  # the user's own notes open it: no page is about them
        return None
    pages = study.pages()
    tool = not lesson and find.where == f"about {name}"
    page = pages.get(name if lesson else study.about(name))
    library = next((one.name for one in shelf.SHELF.values() if any(t.do.__name__ == name for t in one.tools)), "") if tool else ""
    if page:
        return page.address, library or library_of(page.path)
    if lesson:
        return None
    if tool:
        return f"Tools#{name}", library
    if name == "who":
        return "Who-does-what", ""
    guide = shelf.guides().get(name) or HERE / "guides" / f"{name}.md"
    return (f"Guide-{name.replace('_', '-')}", library_of(guide)) if guide.is_file() else None


@functools.lru_cache(100)
def files(library):
    """Its own code, the sheet last: that is where one looks"""
    there = sorted((path.name for path in (shelf.FOLDER / library).glob("*.py") if not path.name.startswith("test_")), key=lambda name: (name == "library.py", name))
    return ", ".join(there[:FILES]) + (", ..." if len(there) > FILES else "")


def link(topic):
    """The address of the page of a guide or tool, or "" """
    found = of(lookup.Find(f"guide {topic}", f'guide("{topic}")', ""))
    return WIKI + found[0] if found else ""


def lines(finds):
    """One line for each page that belongs to these passages, in their order, each page once"""
    out = {}
    for find in finds:
        if found := of(find):
            page, library = found
            out.setdefault(page, library)
    return [f"On the wiki: {WIKI}{page}" + (f" (library aurora_mcp/libraries/{library}: {files(library)})" if library else "") for page, library in list(out.items())[:PAGES]]
