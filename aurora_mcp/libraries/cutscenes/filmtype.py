"""The letters of a film: big ones for titles, smaller ones for what people say, and the black bars above and below. They are drawn from the game's own letters into three pictures that lie in a hak, for its script function
PostString takes nothing else, and the preview page draws with the same pictures. scripts/au_scene.nss knows the same tables.

PostString counts in slots, all of one width. So that letters still stand as close as in a book, each has as many narrow slots as it needs, and each slot is a character of its own: an "i" has one or two, a "W" has six."""
import io
import json
import unicodedata
import zlib
from functools import cache
from typing import NamedTuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import modelbox
import terrain

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,!?':;-()&*ÄÖÜßäöüéèáóíñç"
LINE, GEM = "\ue130", "\ue131"  # the ornament below a title
CODES = "".join(chr(n) for n in range(33, 127) if n not in (34, 37, 60, 62, 92)) + bytes(n for n in range(128, 160) if n not in (129, 141, 143, 144, 157)).decode("cp1252") + "".join(chr(n) for n in range(160, 256))
SAME = {"’": "'", "‘": "'", "“": "'", "”": "'", '"': "'", "–": "-", "—": "-", "…": "...", "\u00a0": " ", "[": "(", "]": ")", "/": "-"}
BAR = "au_film_bar"
BLOCK = (64, 32)  # pixels of a slot of the bars


class Face(NamedTuple):
    file: str       # how the picture is called in the hak
    font: str       # the letters of the game
    slot: int       # pixels
    tall: int       # of a line
    size: int
    space: int      # slots between two words
    wide: int       # pixels that a line may have
    counts: str     # how many slots each of LETTERS has, then the line and the gem


BIG = Face("au_film_big", "fnt_maintext.ttf", 19, 100, 80, 2, 1480, "323322431132434243233343332222222211213223222222322222223222221112111222323432222222212213")
SMALL = Face("au_film_sml", "fnt_default.ttf", 11, 52, 38, 1, 1380, "322322331132333233223332222222222211214222222222322232223222231112211222323332222222212213")


def font(face):
    try:
        return ImageFont.truetype(io.BytesIO(terrain.found_file(face.font)[0]), face.size)
    except (LookupError, OSError, TypeError, ValueError):
        return ImageFont.load_default(face.size)  # where no game is


def measured(face, gap):
    """How many slots each letter wants. That is where the tables come from"""
    one = font(face)
    return [max(1, round((one.getlength(letter) + gap) / face.slot)) for letter in LETTERS] + [1, 3]


def plain(text):
    """The text in letters that there are. What nobody can write is left out"""
    out = []
    for letter in "".join(SAME.get(one, one) for one in text):
        if letter not in LETTERS and not letter.isspace():
            letter = "".join(one for one in unicodedata.normalize("NFD", letter) if one in LETTERS)
        out.append(letter)
    return "".join(out)


def readable(text):
    """Whether these letters can say it. Who writes in Greek or Polish gets the game's plain ones"""
    known = [one for one in text if not one.isspace()]
    return bool(known) and sum(bool(plain(one)) for one in known) >= 0.97 * len(known)


def slots(text, face):
    return sum(int(face.counts[LETTERS.index(one)]) if one in LETTERS else face.space for one in plain(text))


def lines(text, face):
    """The text in lines that fit, about equally long, as in a film -> [line]"""
    out = []
    for part in text.split("\n"):
        words, whole = plain(part).split(), slots(part, face) * face.slot
        most = max(face.wide * 0.45, whole / max(1, -(-whole // face.wide)) * 1.12)
        row = ""
        for word in words:
            if row and slots(f"{row} {word}", face) * face.slot > min(most, face.wide):
                out.append(row)
                row = ""
            row = f"{row} {word}".strip()
        out.append(row)
    return out


def spelled(line, face):
    """The characters that PostString gets for a line. au_scene.nss does the same"""
    out = ""
    for one in line:
        at = (LETTERS + LINE + GEM).find(one)
        out += " " * face.space if at < 0 else CODES[(begin := sum(map(int, face.counts[:at]))):begin + int(face.counts[at])]
    return out


def read(font, text):
    """scenes.LETTERS: the letters of which these characters are the slots"""
    if font == BAR:
        return ""
    if not (face := next((one for one in (BIG, SMALL) if one.file == font), None)):
        return None
    begins = {CODES[sum(map(int, face.counts[:n]))]: letter for n, letter in enumerate(LETTERS)}
    return " ".join("".join(" " if one == " " else begins.get(one, "") for one in text).split())


def ornament(long):
    """The line below a title that has so many slots"""
    return spelled(LINE * (long // 3) + GEM + LINE * (long // 3), BIG)


@cache
def drawn(face):
    """-> (the picture with white letters and their dark edge, {character: (left, top) of its slot})"""
    letter, spots, x, y = font(face), {}, 0, 0
    wide = 1024 if face.slot > 10 else 512
    places = []
    for one, many in zip(LETTERS + LINE + GEM, map(int, face.counts), strict=True):
        if x + many * face.slot > wide:
            x, y = 0, y + face.tall
        places.append((one, x, y, many * face.slot))
        for n in range(many):
            spots[CODES[len(spots)]] = (x + n * face.slot, y)
        x += many * face.slot
    high = 64
    while high < y + face.tall:
        high *= 2
    solid = Image.new("L", (wide, high))
    up, _ = letter.getmetrics()
    base = round(face.tall * 0.76)
    for one, left, top, room in places:
        cell = Image.new("L", (room * 4, face.tall))
        pen = ImageDraw.Draw(cell)
        if one == LINE:
            pen.rectangle((0, face.tall // 4, room, face.tall // 4 + 1), fill=190)
        elif one == GEM:
            middle, at, reach = room / 2, face.tall // 4 + 0.5, face.slot * 0.42
            pen.rectangle((0, int(at), middle - reach * 1.7, int(at) + 1), fill=190)
            pen.rectangle((middle + reach * 1.7, int(at), room, int(at) + 1), fill=190)
            pen.polygon([(middle - reach, at), (middle, at - reach), (middle + reach, at), (middle, at + reach)], fill=255)
        else:
            box = letter.getbbox(one)
            ink, side = box[2] - box[0], 3 if face.slot > 10 else 1
            width = max(ink, 1)
            glyph = Image.new("L", (width + 2, face.tall))
            ImageDraw.Draw(glyph).text((1 - box[0], base - up), one, font=letter, fill=255)
            fits = min(room - 2 * side, round(glyph.width * 1.16))  # a little narrower or wider, so that all stand equally close
            if fits != glyph.width and one not in ".,!':;-iIlj1":
                glyph = glyph.resize((fits, face.tall), Image.Resampling.LANCZOS)
            cell.paste(glyph, ((room - glyph.width) // 2, 0))
        solid.paste(cell.crop((0, 0, room, face.tall)), (left, top))
    shade = Image.new("L", solid.size)
    for _, left, top, room in places:  # each for itself, or the edge of one letter would lie in the slot of its neighbour
        part = solid.crop((left, top, left + room, top + face.tall))
        shade.paste(part.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.1)).point(lambda v: min(230, v * 2)), (left, top))
    light = Image.composite(solid.point(lambda v: 255 if v else 0), solid, solid)
    over = Image.merge("RGBA", (*[light.point(lambda v: v)] * 3, Image.composite(Image.new("L", solid.size, 255), shade, solid)))
    return over, spots


def txi(tall, wide, high, spots, slot):
    """What the game reads beside such a picture. Its meters are hundredths of a pixel, and up is up"""
    of = lambda x, y: f"{x / wide:.6f} {1 - y / high:.6f} 0"
    known = [spots.get(bytes([n]).decode("cp1252", "replace")) for n in range(256)]
    return "\n".join(["mipmap 0", "filter 0", "downsamplemax 0", "downsamplemin 0", "numchars 256", f"fontheight {tall / 100:.6f}", f"baselineheight {tall * 0.76 / 100:.6f}", f"texturewidth {wide / 100:.6f}", "spacingR 0.000000", "spacingB 0.000000",
                      "upperleftcoords 256", *(of(*one) if one else of(wide - slot, high - tall) for one in known), "lowerrightcoords 256", *(of(one[0] + slot, one[1] + tall) if one else of(wide, high) for one in known), ""]).encode("ascii")


@cache
def files():
    """{name: data}: what has to lie in a hak"""
    out = {}
    for face in (BIG, SMALL):
        page, spots = drawn(face)
        if (page.width - face.slot, page.height - face.tall) in spots.values():
            raise AssertionError("the last slot has to stay empty: every blank shows it")
        out |= {f"{face.file}.tga": modelbox.tga(page), f"{face.file}.txi": txi(face.tall, *page.size, spots, face.slot)}
    wide, tall = BLOCK
    every = {bytes([n]).decode("cp1252", "replace"): (0, 0) for n in range(33, 256)}
    return out | {f"{BAR}.tga": modelbox.tga(Image.new("RGBA", BLOCK, (255, 255, 255, 255))), f"{BAR}.txi": txi(tall, wide, tall, every, wide)}


def known(haks):
    """Whether these haks have all of it"""
    for name in files():
        try:
            if terrain.found_file(name, haks)[0] != files()[name]:
                return False
        except (LookupError, OSError, ValueError, TypeError):
            return False
    return True


def for_page(folder):
    """The same pictures for the preview page -> what reel.js has to know of them"""
    out = {}
    for name, face in (("big", BIG), ("small", SMALL)):
        page, spots = drawn(face)
        data = io.BytesIO()
        page.save(data, "PNG", compress_level=6)
        file = f"film-{name}-{zlib.crc32(data.getvalue()):08x}.png"
        if not (folder / "pictures" / file).is_file():
            (folder / "pictures").mkdir(parents=True, exist_ok=True)
            (folder / "pictures" / file).write_bytes(data.getvalue())
        out[name] = {"picture": file, "slot": face.slot, "tall": face.tall, "spots": {one: list(at) for one, at in spots.items()}}
    return out


def tables():
    """What stands in au_scene.nss, line by line: a test holds both together"""
    said = lambda text: json.dumps(text, ensure_ascii=False)
    return [f"const string {name} = {said(value)};" for name, value in (("LETTERS", LETTERS), ("SLOTS_BIG", BIG.counts), ("SLOTS_SMALL", SMALL.counts), ("CODES", CODES))]
