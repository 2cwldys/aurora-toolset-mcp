"""Buildings of a new tileset after a picture of their front: "a village with a cottage like C:\\inn.png", or the one that the user took from image help. housed.py builds them, here is where a sentence names them"""
import re
from pathlib import Path

import allowed
import glb
import housed
import masonry
import modeled
import painting
import wording
from PIL import Image

MARK = "picturedfront"
NO_HOUSE = re.compile(r"\b(?:walls?|bridges?|gates?|ships?|tents?|roads?|streets?|floors?|roofs?)\W*$", re.I)
SAID = re.compile(rf"\b{MARK}(\d+)\b", re.I)


def marked(text):
    """-> (the sentence with a mark in place of each picture that a building goes by, [its file]). A picture for a floor, a wall or a roof stays where it is"""
    files, begin = [], 0
    while hit := modeled.file_in(text[begin:]):
        start, end, file, called = hit
        start, end = begin + start, begin + end
        before = text[:start]
        piece = re.split(r"[,;]|\b(?:with|and)\b", re.sub(modeled.AFTER, " ", before, flags=re.I))[-1]
        if not re.search(modeled.AFTER, before, re.I) or wording.kind_of(piece).name not in ("front", "building") or NO_HOUSE.search(wording.head_of(piece)):
            begin = end
            continue
        if not file:
            raise ValueError(f"There is no picture {called!r}, so nothing was made. The user can put it into {allowed.WORKSPACE}: then its name is enough. Or name its whole path.")
        text = f"{re.sub(modeled.AFTER, ' ', before, flags=re.I).rstrip()} {MARK}{len(files)} {text[end:].lstrip()}".strip()
        begin = text.index(f"{MARK}{len(files)}") + len(MARK) + 1
        files.append(Path(file))
    return text, files


def plain(text):
    """Without the marks"""
    return " ".join(SAID.sub(" ", text).split())


def form_of(piece, form):
    """The building of a piece with a mark: its name is what they call it, and its size comes from the picture"""
    words = plain(piece)
    its = re.sub(r"^(?:(?:an?|the|some|one|my|our|their)\s+)+", "", wording.head_of(words), flags=re.I)
    name = " ".join(re.sub(r"[^A-Za-z0-9 -]", "", its).split()).title()[:32].strip() or "House"
    return (form or masonry.FORMS[-1])._replace(name=name, doors=True, solid=True, blocks=())


def taken(form):
    """The picture of such a building that the user took from image help, if nothing was made after it yet, or None"""
    was = painting.chosen()
    file = Path(was.get("file", ""))
    if not was or was.get("used") or not file.is_file() or wording.kind_of(was["what"]).name != "front":
        return None
    return file if re.search(rf"\b(?:{form.words})\b", wording.head_of(was["what"]), re.I) else None


def built(form, file, path):
    """Writes the building after that picture as a .glb -> (the form with its size in tiles, what it became)"""
    with Image.open(allowed.opened(str(file))) as page:
        page.load()
        picture = page.convert("RGBA") if page.has_transparency_data else page.convert("RGB")
    parts, seen, size = housed.house(picture, form.name)
    glb.write(path, parts)
    painting.used(file)
    low, high = glb.box(parts)
    many = tuple(2 if high[n] - low[n] > 9.9 else 1 for n in (0, 1))
    roof = {"flat": "a flat roof", "gable": "a gable over its front", "hip": "a pointed roof", "long": "a roof with its ridge from left to right"}[seen.roof]
    return form._replace(size=many), (f"after {Path(file).name}: {high[0] - low[0]:.0f} x {high[1] - low[1]:.0f} m and {high[2] - low[2]:.0f} m high, {roof}"
                                      + (f", with {len(seen.above)} {'chimney' if len(seen.above) == 1 else 'chimneys'} or the like on it" if seen.above and not seen.teeth else ", with the teeth of a wall around it" if seen.teeth else "")
                                      + ("" if seen.found else ". No door is to be seen on the picture, so it has one in the middle"))
