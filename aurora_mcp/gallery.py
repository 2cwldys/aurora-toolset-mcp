"""All that can be made with this, for a person who looks around: each study page about a feature as a picture, a line, and the sentences that one says for it. Nothing here is written twice: it comes out of
the first line of a page and its part "Say it like this". Engine."""
import re

import study
from findindex import WIKI

SAYS = "Say it like this"
QUOTED = re.compile(r"[\"\u201c]([^\"\u201d\n]{8,260})[\"\u201d]")
WHOLE = re.compile(r"^\*([^*]{8,260})\*$")  # a cell that is nothing but what one says
CODE = re.compile(r"^```.*?^```$", re.S | re.M)
MARKS = re.compile(r"\*\*|(?<!\w)\*|\*(?!\w)|`|</?\w+[^>]*>")
BELOW = re.compile(r"[:,.]? \(?[Ss]ee below\)?")  # there is no below in the window
LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")
IN = ("feature", "journey")  # the others are about how it works, and how to help


def plain(text):
    return BELOW.sub("", MARKS.sub("", LINK.sub(r"\1", text))).strip()


def listed():
    """[[name, title, a line about it, its picture, what kind of page it is]]"""
    return [[page.name, page.title, page.about, page.picture, study.KINDS[page.kind].part] for page in study.pages().values() if page.kind in IN]


def one(name):
    """What a click on it shows. says: [[what one says, what comes of it]]"""
    page = study.pages().get(name)
    if page is None or page.kind not in IN:
        raise ValueError(f"There is no page {name!r}")
    says = [[plain(words), ""] for words in re.findall(r"^> (.+)$", page.text, re.M)] if page.kind == "journey" else []
    for line in CODE.sub("", dict(study.parts(page.text)).get(SAYS, "")).split("\n"):
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")] if line.lstrip().startswith("|") else [line]
        where, said = next(((n, found) for n, cell in enumerate(cells) if (found := QUOTED.findall(plain(cell)) or WHOLE.findall(cell))), (0, []))
        rest = plain(" ".join(cell for n, cell in enumerate(cells) if n != where)) if len(cells) > 1 else ""
        says += [[words, rest] for words in said]
    says = sorted(dict.fromkeys(map(tuple, says)), key=lambda row: len(row[0].split()) < 4 or "..." in row[0])  # whole wishes first, then the words that belong into one
    return {"title": page.title, "about": page.about, "picture": page.picture, "address": WIKI + page.address, "says": [list(row) for row in says]}
