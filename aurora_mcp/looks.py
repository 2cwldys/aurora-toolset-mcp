"""How the first picture of a preview looks, in a few numbers, each with a limit: can one see it, is there something in it, are the people in it? A picture can have the right size and show the top of a wall in the dark.
A kept result can hold these numbers (kept.py, "drawn:"), so no later change makes previews ugly unnoticed. What only the page knows it tells itself (looks in previewer/page/album.js): how many of the people one
sees, and whether a wall is right before the eye. The rest is measured here, in the finished picture. Engine: it knows no library."""
import os
import re
from typing import NamedTuple

from PIL import Image, ImageStat

import browser

EYE = 0.3, 0.55, 0.15, 0  # how bright a color is, as the page reckons it
CELL = 8                  # so many dots in a row count as one: noise and the grain of a JPEG are gone then
BLACK, SAME = 22, 9       # of 255: what is darker is nearly black. What differs less from the backdrop is the backdrop
GOALS = {"area": 84, "thing": 52}  # so bright the page makes what it shows, by day: LIGHT in album.js. A fifth less is still good
PATIENCE = 90             # seconds for one picture. The processor draws it, and it may only have a small share of that


class Look(NamedTuple):
    seen: int     # so many people are seen
    people: int   # of so many who belong into it
    tall: int     # % of its height that the tallest of them takes
    blocked: int  # % of it that shows only what is right before the eye
    bright: int   # its middle, of 255
    black: int    # % of it that is nearly black
    corner: int   # its darkest corner, of 255
    wide: int     # % of its width and of its height that is taken by what it shows, which is all but the backdrop
    high: int


class Seen(NamedTuple):
    look: Look
    faults: list            # what is ugly about it, in words
    picture: Image.Image


OFF = Look(0, 0, 3, 4, 8, 4, 10, 5, 5)  # so far a number may be off: another browser draws a little differently
WORDS = "people {} of {}, the tallest {} %, blocked {} %, bright {}, black {} %, darkest corner {}, fills {} x {} %"


def read(picture, told=None):
    """-> its Look. told: what the page says of it, {"people": [seen, all], "tall": share of the height, "blocked": share}"""
    small = picture.convert("RGB").resize((max(8, picture.width // CELL), max(8, picture.height // CELL)), Image.Resampling.BOX)
    gray, dots, (wide, high) = small.convert("L", EYE), small.load(), small.size
    near = lambda one, other: max(abs(a - b) for a, b in zip(one, other)) <= SAME
    empty = [near(dots[0, y], dots[wide - 1, y]) for y in range(high)]  # the backdrop has another color above than below, but the same one at both ends of a row
    there = [(x, y) for y in range(high) for x in range(wide) if not (empty[y] and near(dots[x, y], dots[0, y]))]
    share = lambda some, whole: round(100 * (max(some) - min(some) + 1) / whole) if some else 0
    middle = lambda *box: round(ImageStat.Stat(gray.crop(box)).mean[0])
    side, foot, told = max(1, wide // 20), max(1, high // 20), told or {}
    corners = [middle(x, y, x + side, y + foot) for x in (0, wide - side) for y in (0, high - foot)]
    percent = lambda name: round(100 * float(told.get(name) or 0))
    return Look(*(told.get("people") or (0, 0)), percent("tall"), percent("blocked"), middle(round(wide * 0.15), round(high * 0.3), round(wide * 0.85), high), round(100 * sum(gray.histogram()[:BLACK]) / (wide * high)),
                min(corners), share([x for x, _ in there], wide), share([y for _, y in there], high))


def faults(look, area=False, inside=False):
    """[what is ugly about it, in the words of somebody who opens it], [] if all of it is within the limits. area: it shows one, not only things or people. inside: an area with walls around it"""
    goal, fills, out = round(GOALS["area" if area else "thing"] * 0.8), max(look.wide, look.high), []
    for wrong, words in (
            (look.bright < goal, f"it is too dark to see much: its middle has {look.bright} of 255, and {goal} is the least"),
            (look.black > 25, f"{look.black} % of it is nearly black, and 25 is the most"),
            (inside and look.corner <= 8, f"behind the room there is nothing but black: its darkest corner has {look.corner} of 255"),
            (inside and look.blocked >= 20, f"a wall is right before the eye and takes {look.blocked} % of it"),
            (not inside and fills < 60, f"what it shows is small in the middle of nothing: it takes {fills} % of the width or the height, and 60 is the least"),
            (look.people and look.seen < max(1, look.people / 4), f"only {look.seen} of {look.people} people are seen"),
            (look.seen and look.tall < 10, f"its people are too small to be recognized: the tallest takes {look.tall} % of the height, and 10 is the least")):
        out += [words] if wrong else []
    return out


def told(look):
    """Its numbers in one line, as they are kept"""
    return WORDS.format(*look)


def kept(line):
    """The Look that such a line tells of"""
    if not (hit := re.fullmatch(re.escape(WORDS).replace(r"\{\}", r"(\d+)"), line.strip())):
        raise ValueError(f"These are no numbers of a picture: {line!r}")
    return Look(*map(int, hit.groups()))


def apart(old, new):
    """[what is different, in words] beyond what another browser does. old, new: two Looks"""
    names = "how many people are seen", "how many people there are", "how much of the height the tallest takes, in %", "how much of it a wall right before the eye takes, in %", "how bright its middle is, of 255", \
        "how much of it is nearly black, in %", "how bright its darkest corner is, of 255", "how much of its width is filled, in %", "how much of its height is filled, in %"
    return [f"{name}: {was} was kept, {now} is it now" for name, was, now, off in zip(names, old, new, OFF) if abs(was - now) > off]


def can_be_drawn():
    """Whether a browser of this computer draws without a window. Only on Windows: there it is found by its place, elsewhere by its name, and a module on paper finds no program by its name"""
    return os.name == "nt" and bool(browser.on_windows())


def taken(server, scenes):
    """{title: Seen}: the first picture of each of these previews, as the phone gets it. server: aurora_mcp, in which they were made. What one reads or hears has none"""
    out, before = {}, browser.in_the_way
    browser.in_the_way = lambda: browser.BUSY[3]  # so the processor draws it: each graphics card does it in its own way, and the user may need theirs
    try:
        for scene in dict.fromkeys(scenes):
            about = server.page.about(scene)
            if about.get("read") or about.get("sounds"):
                continue
            got = server.phone.take(scene, "view", seconds=PATIENCE)
            with Image.open(server.phone.folder / got["photo"]) as file:
                picture = file.convert("RGB")
            look = read(picture, got["looks"])
            out[" ".join(about["title"].split())] = Seen(look, faults(look, bool(about.get("tiles")), bool(about.get("inside"))), picture)
    finally:
        server.phone.stop()
        server.page.close()
        browser.in_the_way = before
    return out
