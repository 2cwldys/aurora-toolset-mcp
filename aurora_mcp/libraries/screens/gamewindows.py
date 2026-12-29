"""The game's own windows by plain names: "the inventory", "the shop", "the main menu". Which of the game's files each is made of, which pictures it shares with others, and how one that is found by
words is shown. windows.txt has the names; what belongs to a window is read from the user's own game"""
import functools
import re
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageDraw

import flatview
from flatview import there

LIST = Path(__file__).with_name("windows.txt")
NAMED = "only when they are named"  # the heading of the pointers, for what a hand or a sword over somebody means is known by its color, and of the buttons, for each window brings its own
BEFORE = "before a module is loaded"  # the heading of those that no hak can change: the game shows them before it opens one
WHOLE = re.compile(r"^(?:all(?: (?:of )?(?:the )?(?:game'?s?|its)?(?: own)?)?(?: windows| screens| menus)?|everything|every (?:window|screen|menu)|the (?:whole )?(?:ui|interface|user interface|hud)|(?:the )?(?:game'?s )?(?:own )?windows)$")
BUT = re.compile(r"^(.+?)\s+(?:but|except(?: for)?|apart from|without)\s+(.+)$")
FILLERS = r"\b(?:the|a|an|of|game'?s?|own|windows?|screens?|panels?|menus?|pictures?|its|my|our|for|in|on|when|one|with)\b"
MOST = 40  # pictures on one sheet
SHEET = 900  # dots
FAINT = 32  # of 255: the edge of a window made smaller is a little seen in the row beside it
MANY = 4  # pages of one window, such as the options, that are shown
ROOM = "#35322c"  # what is behind a window, for one sees through most of them: as bright as a room by torchlight


class Window(NamedTuple):
    """title: as people say it. words: other names. files: its .gui without the ending. names: patterns of pictures that no .gui tells of. when: the heading it stands under"""
    title: str
    words: tuple
    files: tuple
    names: tuple
    when: str


@functools.lru_cache
def windows():
    out, when = [], ""
    for line in LIST.read_text("utf-8").splitlines():
        if line.startswith("## "):
            when = line[3:].strip()
        elif line and not line.startswith("#"):
            names, _, files = line.partition(" = ")
            title, *words = [one.strip() for one in names.split(";")]
            its = files.split()
            out.append(Window(title, tuple(words), tuple(one for one in its if "*" not in one and not one.startswith("+")), tuple(one.lstrip("+") for one in its if "*" in one or one.startswith("+")), when))
    return out


def fits(name, pattern):
    return name.startswith(pattern[:-1]) if pattern.endswith("*") else name == pattern


def pictures(window):
    """The names of its pictures, the most used first"""
    return _pictures(window, there())


@functools.lru_cache(maxsize=256)
def _pictures(window, files):
    found = []
    for one in window.files:
        if f"{one}.gui" in files:
            found += flatview.pictures(one)
    if window.names:
        found += sorted({name[:-4] for name in files if name.endswith((".tga", ".dds")) and any(fits(name[:-4], pattern) for pattern in window.names)})
    return tuple(name for name in dict.fromkeys(found) if f"{name}.tga" in files or f"{name}.dds" in files)


@functools.lru_cache(maxsize=4)
def _of_windows(files):
    return frozenset(name for one in windows() for name in _pictures(one, files))


def of_windows():
    """The names of all pictures that some window has. The game has thirty thousand others, and "load", "black" and "grass" are among them"""
    return _of_windows(there())


def by_title():
    return {one.title: one for one in windows()}


def stems(text):
    return {word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word for word in re.findall(r"[a-z]+", re.sub(FILLERS, " ", text.lower()))}


def found(what):
    """[Window] for "the inventory, the shop" or "all windows". ValueError if one is none"""
    what = " ".join(what.lower().split()).strip(" .")
    if not what or WHOLE.match(what):
        if not (some := [one for one in windows() if one.when not in (BEFORE, NAMED) and pictures(one)]):
            raise ValueError("The pictures of the game's windows weren't found, so there is nothing to show or to change here.")
        return some
    if hit := BUT.match(what):
        less = found(hit[2])
        if not (some := [one for one in found(hit[1]) if one not in less]):
            raise ValueError(f"Nothing is left of {what!r}. Nothing was changed.")
        return some
    out = []
    for part in re.split(r"\s*(?:,|;|\band\b|\+)\s*", what):
        asked, plain = stems(part), re.sub(r"^the ", "", part.strip())
        exact = [one for one in windows() if plain in (re.sub(r"^the ", "", name) for name in (one.title, *one.words))]  # word for word first: "load" and "load screen" are two
        exact = exact or [one for one in windows() if part.strip() in one.files or asked and any(asked == stems(name) for name in (one.title, *one.words))]
        near = exact or [one for one in windows() if asked and any(asked <= stems(name) for name in (one.title, *one.words, one.when))]
        if not near:
            raise ValueError(f"The game has no window {part!r}. It has: {', '.join(one.title for one in windows())}. Nothing was changed.")
        out += [one for one in near if one not in out]
    return out


def shared(names, but=()):
    """The titles of the other windows that show one of these pictures"""
    return [one.title for one in windows() if one not in but and one.when != NAMED and set(names) & set(pictures(one))]


def view(window, haks=None, other=None, tint=None, most=MANY):
    """The window as players see it. One that no .gui tells of comes as a sheet of its pictures. most: so many of its pages at once"""
    drawn = [picture for one in window.files if f"{one}.gui" in there() and (picture := flatview.drawn(one, haks, other, tint)).width > 1]
    drawn = [one.crop(one.getbbox()) for one in drawn[:most] if one.getbbox()]
    if not drawn:
        return sheet(pictures(window), haks, other)
    whole, *rest = drawn
    if len(rest) == 1 and (at := hole(whole, rest[0])) is not None:
        whole.alpha_composite(rest.pop(), (0, at))
    return beside([(None, one) for one in (whole, *rest)])


def hole(outer, inner):
    """How far down in a window of the same width there is room for another one, as what one wears lies in the middle of what one carries. None: nowhere"""
    if abs(outer.width - inner.width) > 5 or outer.height <= inner.height:
        return None
    rows, start = outer.getchannel("A").resize((1, outer.height), Image.Resampling.BOX).tobytes(), None
    for y, seen in enumerate((*rows, 255)):
        if seen > FAINT:
            if start is not None and y - start >= inner.height - 5:
                return min(start, outer.height - inner.height)
            start = None
        elif start is None:
            start = y
    return None


def beside(some, wide=1200, gap=14):
    """Several pictures on one page, each with its title: [(title or None, picture)]"""
    rows, x = [[]], 0
    for title, picture in some:
        if x and x + picture.width > wide:
            rows.append([])
            x = 0
        rows[-1].append((x, title, picture))
        x += picture.width + gap
    titled = any(title for title, _ in some)
    type_, high, edge = flatview.letters(16), 24 if titled else 0, gap if titled else 0  # without titles it is a part of another page, and stays clear
    size = max(row[-1][0] + row[-1][2].width for row in rows) + 2 * edge, sum(max(one.height for _, _, one in row) + high + gap for row in rows) - gap + 2 * edge
    page = Image.new("RGBA", size, ROOM if titled else (0, 0, 0, 0))
    y = edge
    for row in rows:
        for x, title, picture in ((edge + x, title, picture) for x, title, picture in row):
            if title:
                ImageDraw.Draw(page).text((x + 2, y + 2), title, "#e8dcc0", type_)
            page.alpha_composite(picture, (x, y + high))
        y += max(one.height for _, _, one in row) + high + gap
    return page


def sheet(names, haks=None, other=None):
    """Loose pictures side by side, small ones twice as large"""
    some = []
    for name in names[:MOST]:
        if page := flatview.page_of(name, haks, other):
            page = page.convert("RGBA")
            some.append((None, page.resize((page.width * 2, page.height * 2), Image.Resampling.NEAREST) if max(page.size) <= 64 else page if max(page.size) <= 256 else page.resize(
                tuple(max(1, round(side * 256 / max(page.size))) for side in page.size), Image.Resampling.LANCZOS)))
    return beside(some, SHEET, 8) if some else Image.new("RGBA", (1, 1))
