"""A weapon or a shield after a picture: the one that the user took, or one of their own. Its shape, its proportions and its paint are those of the picture, see carved.py. How long it is, where the hand holds it,
its damage and its magic are those of the game's own of that kind. None of the game's shapes stands in for it"""
import contextlib
import functools
import math
import re
from pathlib import Path
from typing import NamedTuple

import allowed
import carved
import colors
import colortext
import footprint
import glb
import modelbox
import modeltext
import naming
import paintbox
import painting
import reshaped
import wardrobe
import wording
from nwn import gff
from PIL import Image, ImageDraw, ImageFont
from shelf import Maker, Thing, bench

MARK = "after the picture: "  # in the comment of an item made here: MARK, the picture's file | the sentence | what was changed later | ...
KIND_OF = {cls: kind for some, kind in {
    "wblhw wblhl": "hammer", "waxbt waxgr waxhn wthax wdbax": "axe", "wblml wblms wblcl wdbma wblfl wblfh": "mace", "wswss wswls wswbs wswgs wswka wswrp wswsc wswdg wspku wspka wspsc wdbsw": "blade",
    "wplhb wplss wplsc wpltr": "pole", "wdbqs wmgst wmgrd wmgwn": "staff", "wbwln wbwsh": "bow", "ashsw ashlw ashto": "shield"}.items() for cls in some.split()}  # how carved.py builds each ItemClass of baseitems.2da
FILE = re.compile(r"""["'“]?(?<![\w.])((?:[A-Za-z]:[\\/]|/|~/)[^"'“”<>|*?\n]+?\.(?:png|jpe?g|webp|bmp))["'”]?""", re.I)
NAME = re.compile(r"""["'“]([^"'“”<>|*?:\n]+\.(?:png|jpe?g|webp|bmp))["'”]|([^"'“”<>|*?:\n]+?\.(?:png|jpe?g|webp|bmp))\b""", re.I)  # of one in the folder workspace, see allowed.place
AFTER = r"\s*(?:,\s*)?\b(?:exactly |just )?(?:after|like|from|as (?:on|in)|modell?ed (?:after|on)|based on|by)\s+(?:the |my |this |that |their |her |his |a )?(?:picture|image|photo|drawing|sketch|painting)?\s*$"
WITHOUT = r"\b(?:without|not (?:after|like|from)|no|instead of|rather than)\s+(?:the |my |that |this |any |a )?(?:picture|image|painting|sketch|drawing)\b|\b(?:shape|look)s? of the game\b|\bthe game'?s own\b"
SIZES = ((r"huge|giant|gigantic|massive|enormous|oversized", 1.2), (r"large|big|long|great", 1.1), (r"small|little|short|tiny", 0.85))
METERS = re.compile(r"\b(\d+(?:[.,]\d+)?)\s*(m|meters?|metres?|cm)\b(?:\s+(?:long|tall|high))?", re.I)
DULL = re.compile(r"\b(?:stone|granite|marble|wood(?:en)?|bone|oak|clay|leather|rust(?:y|ed)|training)\b(?! (?:handle|shaft|grip|haft|hilt))")  # what it is of doesn't mirror
SHINES = r"glow\w*|shin(?:ing|es?)|luminous|radiant|burning|gleaming|lit|pulsing"


class Meant(NamedTuple):
    file: Path        # the picture
    row: dict         # the item of the game whose damage, size and magic it has, a row of the palette
    cls: str          # its kind, such as "wblhw"
    said: str         # the sentence without the picture's file
    code: str = ""    # the item of the module that it changes
    history: tuple = ()


# ---- which picture, and which kind of item ---------------------------------------------------------------------------------
def item_in(text, own, haks):
    """(the palette's row, the ItemClass) of what is meant: the last words of "an old dwarven war hammer" that are the name of something in the game, or (None, "")"""
    import palette
    rows = [row for row in palette.rows("item", own or {}, list(haks)) if row["tab"] != "Custom"]
    words = re.findall(r"[a-z0-9+'-]+", wording.head_of(text.lower()))
    for end in range(len(words), 0, -1):
        for long in (3, 2, 1):
            if end >= long and (row := wardrobe.found(" ".join(words[end - long:end]), rows)):
                return row, str(wardrobe.base_items(haks).get(int(wardrobe.blueprint(row["resref"], {}, haks)["BaseItem"]), {}).get("ItemClass", "")).lower()
    return None, ""


def plain(text):
    """The words of a sentence that say something about a thing"""
    return {word for word in re.findall(r"[a-z]{3,}", text.lower()) if word not in ("the", "and", "with", "its", "own", "for", "that", "which", "into", "from", "has", "have")}


def taken_for(text, cls, own, haks):
    """The picture that the user took for this thing, or None. One that nothing was made after yet is for whatever of its kind comes next. Later on the words have to be about the same thing"""
    was = painting.chosen()
    file = Path(was.get("file", ""))
    if not was or not file.is_file() or item_in(was["what"], own, haks)[1] != cls:
        return None
    noun = plain(wording.head_of(was["what"])) & plain(wording.head_of(text))
    more = (plain(was["what"]) - noun) & (plain(text) - noun)
    return file if not was.get("used") or more or plain(was["what"]) <= noun else None


def file_in(sentence):
    """The picture file that a sentence names, by its whole path or, if it lies in the folder workspace, by its name alone -> (where it begins, where it ends, the file or None if there is none, its name), or None"""
    if hit := FILE.search(sentence):
        return *hit.span(), allowed.file(hit[1]), hit[1]
    if not (hit := NAME.search(sentence)):
        return None
    if hit[1]:
        return *hit.span(), allowed.file(hit[1]), hit[1]
    starts = [0, *(space.end() for space in re.finditer(r"\s+", hit[2]))]
    for start in starts:  # "a hammer like my old sword.png": the longest that is the name of a file
        if file := allowed.file(hit[2][start:]):
            return hit.start() + start, hit.end(), file, hit[2][start:]
    return hit.start() + starts[-1], hit.end(), None, hit[2][starts[-1]:]


def meant(name, sentence, own):
    """-> Meant, or None if this is nothing to be built after a picture"""
    haks, own = tuple(bench.module_haks()), own or {}
    old = next((one for one in those_of(own) if name and name.strip().lower() in (one.title.lower(), one.code)), None)
    begin, end, path, called = file_in(sentence) or (0, 0, None, "")
    said = " ".join(re.sub(AFTER, " ", sentence[:begin]).split() + sentence[end:].split()) if called else sentence
    file = Path(path) if path else None
    row, cls = item_in(said, own, haks) if said.strip() else (None, "")
    if called and not file and (cls in KIND_OF or old):
        raise ValueError(f"There is no picture {called!r}, so nothing was made. The user can put it into {allowed.WORKSPACE}: then its name is enough. Or name its whole path.")
    if old and (not row or not file and cls == old.cls and not re.search(WITHOUT, said, re.I)):  # what shall be different about it
        fresh = taken_for(said, old.cls, own, haks) if row else None
        return Meant(file or fresh or old.file, old.row, old.cls, said, old.code, old.history)
    if not row or cls not in KIND_OF or re.search(WITHOUT, said, re.I):
        return None
    file = file or taken_for(said, cls, own, haks)
    return Meant(file, row, cls, said, old.code if old and old.cls == cls else "") if file else None


class Known(NamedTuple):
    code: str
    title: str
    file: Path
    row: dict
    cls: str
    history: tuple


def those_of(own):
    """[Known] of what was made here"""
    from module_check import load_gff
    out, haks = [], tuple(bench.module_haks())
    for name, data in (own or {}).items():
        if name.endswith(".uti") and MARK.encode() in data:
            fields = load_gff(data)[0]
            file, *history = footprint.wish_in(fields.get("Comment", ""), MARK).split(" | ")
            row, cls = item_in(history[0] if history else "", {}, haks)
            if row:
                out.append(Known(name[:-4], colortext.title(fields["LocalizedName"], name[:-4]), painting.home() / file if "/" not in file and "\\" not in file else Path(file), row, cls, tuple(history)))
    return out


# ---- what the words say about it -------------------------------------------------------------------------------------------
def light_in(text):
    """The color in which something on it shines, as the words say it: (red, green, blue), True if only that it shines, None if nothing does"""
    text = paintbox.in_order(text.lower())
    if not (hit := re.search(rf"\b(?:{SHINES})\b", text)):
        return None
    before, after = re.findall(r"[#\w-]+", text[:hit.start()])[-3:], re.findall(r"[#\w-]+", re.split(r"[,.;]", text[hit.end():])[0])[:4]
    for some in ([after[a:b] for a in (0, 1) for b in (a + 3, a + 2, a + 1) if after[a:b]] + [before[-n:] for n in (3, 2, 1) if before]):
        words = " ".join(some)
        if (color := colors.meant(words)) and paintbox.is_look(words) and not paintbox.materials_in(words):
            return colors.rgb(color)
    return True


def longer(said, noun):
    """(how many times as long as the usual one, or meters, whether these are meters) as the words say it"""
    if hit := METERS.search(said):
        meters = float(hit[1].replace(",", ".")) / (100 if hit[2].lower() == "cm" else 1)
        if 0.1 <= meters <= 4:
            return meters, True
    before = re.sub(rf"\b{re.escape(noun.lower())}\b.*$", "", wording.head_of(said.lower()))
    return next((much for words, much in SIZES if re.search(rf"\b(?:{words})\b", before)), 1.0), False


@functools.cache
def reach(cls, haks=()):
    """(low end, high end, back, front) in meters of the game's own of a kind, seen from the hand that holds them upright: the usual ones"""
    ends, three = [], cls[:3] != "ash" and cls != "wthsh"
    for shape in range(1, 26):
        names = [f"{cls}_{part}_{shape:02}1" for part in "bmt"] if three else [f"{cls}_{shape:03}"]
        if all(f"{name}.mdl" in modelbox.game() for name in names) and (spots := [p for name in names for part in modelbox.of_game(name) or () for p in part.spots]):
            ends.append((-max(p[1] for p in spots), -min(p[1] for p in spots), min(p[0] for p in spots), max(p[0] for p in spots)))
    return tuple(sorted(end[i] for end in ends)[len(ends) // 2] for i in range(4)) if ends else (-0.2, 0.8, -0.05, 0.05)


# ---- does it fit the hand -----------------------------------------------------------------------------------------------------
SHAFTS = ("hammer", "axe", "mace", "pole", "staff")  # of these kinds the hand holds a shaft. A blade has a grip as flat as it is painted
STOUT = re.compile(r"\b(?:thick|thicker|stout|massive|oversized|huge|giant|gigantic|enormous)\b", re.I)  # they want it larger than what fits a hand
HAND = 0.06  # so far above and below the origin the hand reaches, in meters
CORNER = math.cos(math.pi / 8)  # a shaft has eight sides: from side to side it is so much of what it is from corner to corner


def section(parts):
    """((left, right), (front, back)) of what is in the hand, in meters, or None if nothing is there"""
    found = ([], [])
    for part in parts:
        for face in part.faces:
            spots = [part.spots[n] for n in face[:3]]
            for a, b in zip(spots, spots[1:] + spots[:1]):
                for z in (-HAND, 0, HAND):
                    if a[2] != b[2] and (a[2] - z) * (b[2] - z) <= 0:
                        for axis in (0, 1):
                            found[axis].append(a[axis] + (z - a[2]) / (b[2] - a[2]) * (b[axis] - a[axis]))
    return tuple((min(some), max(some)) for some in found) if found[0] else None


@functools.cache
def fist():
    """How thick a shaft can be that is out of sight in every fist, in meters, or None without the game. A fist of the game is one solid piece, so this is the room between the spot where it holds something and
    its skin, and it counts for the smallest of them: what is made is for everybody"""
    rooms = []
    for body in (f"p{sex}{race}0" for sex in "mf" for race in "hedago"):
        bones, hand = (modelbox.game().get(f"{name}.mdl") for name in (body, f"{body}_handr001"))
        if not bones or not hand or not (joint := modeltext.read(bones).node("rhand")):
            continue
        spot, near = joint.place[0], []
        for node in modeltext.read(hand).nodes:
            spots = [[float(value) + node.place[0][n] - spot[n] for n, value in enumerate(row[:3])] for row in node.tables.get("verts", ())]
            for face in node.tables.get("faces", ()):
                three = [spots[int(n)] for n in face[:3]]
                ends = [(a[0] - a[1] / (b[1] - a[1]) * (b[0] - a[0]), a[2] - a[1] / (b[1] - a[1]) * (b[2] - a[2])) for a, b in zip(three, three[1:] + three[:1]) if a[1] * b[1] < 0]
                if len(ends) == 2:
                    (x, y), (dx, dy) = ends[0], (ends[1][0] - ends[0][0], ends[1][1] - ends[0][1])
                    along = max(0.0, min(1.0, -(x * dx + y * dy) / (dx * dx + dy * dy or 1)))
                    near.append(math.hypot(x + along * dx, y + along * dy))
        if near:
            rooms.append(2 * min(near))
    return min(rooms) if rooms else None


def head_of(parts):
    """How broad the upper third is, in meters"""
    low, high = glb.box(parts)
    some = [spot for part in parts for spot in part.spots if spot[2] > high[2] - 0.35 * (high[2] - low[2])]
    return max(max(spot[axis] for spot in some) - min(spot[axis] for spot in some) for axis in (0, 1))


@functools.cache
def held(cls, haks=()):
    """(how thick the game's own of a kind are in the hand, usually, and the thickest, how broad their heads are), in meters, or None if it has none"""
    grips, heads = [], []
    for shape in range(1, 26):
        names = [f"{cls}_{part}_{shape:02}1" for part in "bmt"]
        if all(f"{name}.mdl" in modelbox.game() for name in names):
            parts = [part.moved(lambda q: (q[0], q[2], -q[1])) for name in names for part in modelbox.of_game(name) or () if part.spots]
            if parts and (cut := section(parts)):
                grips.append(max(high - low for low, high in cut))
                heads.append(head_of(parts))
    return (sorted(grips)[len(grips) // 2], max(grips), sorted(heads)[len(heads) // 2]) if grips else None


def in_hand(parts, cls, words="", haks=()):
    """A picture shows a shaft as thick as it was painted, and no hand would close around it: here it gets so thin that every fist of the game closes around it, see fist(), and a head that is far too broad for its kind gets smaller. What lies
    farther out, such as the outer points of a trident, stays where it is. Whoever says "thicker" or "massive" gets it as it was painted -> ([glb.Part], what is said about it)"""
    if KIND_OF.get(cls) not in SHAFTS or not (usual := held(cls, haks)) or not (cut := section(parts)):
        return parts, []
    most = min(usual[0] * 1.05, room * CORNER) if (room := fist()) else usual[0] * 1.05
    thick, broad = max(high - low for low, high in cut), head_of(parts)
    if STOUT.search(words):
        return parts, [f"It is {thick * 100:.0f} cm thick in the hand, because they wanted it large. A hand has room for {most * 100:.0f} cm, so the fingers sink into it"] if thick > most * 1.03 else []
    thin, small = min(1.0, most / thick), min(1.0, usual[2] * 1.25 / broad)
    if thin > 0.97 and small > 0.97:
        return parts, []
    middle = [(low + high) / 2 for low, high in cut]

    def slimmer(bulge):
        """bulge: so much thicker than in the hand the shaft may be above and below it. What is thicker there pulls the sides outward again on their way through the hand"""
        inner = thick / 2 * bulge
        outer, less = max(broad / 2, inner + 0.001), min(1.0, thin / bulge)

        def nearer(value, axis):
            far = abs(value - middle[axis])
            new = far * less if far <= inner or outer - inner <= 0.01 else inner * less + (far - inner) * max(0.0, outer * small - inner * less) / (outer - inner)
            return middle[axis] + (new if value > middle[axis] else -new)
        return [part.moved(lambda q: (nearer(q[0], 0), nearer(q[1], 1), q[2])) for part in parts]
    tries = [slimmer(bulge) for bulge in (1 + n / 40 for n in range(21))] if thin <= 0.97 else [slimmer(1)]
    fits = [one for one in tries if max(high - low for low, high in section(one)) <= most * 1.02]
    return ((fits or tries[-1:])[0],
            [f"So that it fits a hand, it is thinner than on the picture: {most * 100:.1f} cm, so that every hand closes around it. \"As thick as on the picture\" leaves it as it was painted" if thin <= 0.97 else "Its head is smaller than on the picture, nearer to those of the game"])


# ---- the thing ------------------------------------------------------------------------------------------------------------
def carve(wish, haks=()):
    """-> ([glb.Part], what is said about it)"""
    usual_low, usual_high, back, _ = reach(wish.cls, haks)
    with Image.open(wish.file) as file:
        picture = file.copy()
    picture, sized, left, grown = as_said(picture, KIND_OF[wish.cls], (*wish.history[1:], wish.said) if wish.code and wish.history else (), plain(" ".join((*wish.history, *wish.row["path"]))))
    whole, part = (one * other for one, other in zip(painting.grown_of(wish.file), grown))
    low, high = ends(usual_low, usual_high, KIND_OF[wish.cls], *longer(" ".join((*wish.history, wish.said)), wish.row["path"][-1]), whole, part)
    light = light_in(" ".join((*wish.history, wish.said)))
    metal = not DULL.search(" ".join((*wish.history, wish.said)).lower())
    blades = wording.flanges(" ".join((*wish.history, wish.said))) if KIND_OF[wish.cls] == "mace" else 0
    parts = carved.carve(picture, KIND_OF[wish.cls], low, high, light, metal, blades)
    if light not in (None, True) and len(parts) == 1:  # they had the runes painted red since they asked for blue ones
        parts = carved.carve(picture, KIND_OF[wish.cls], low, high, True, metal, blades)
    if wish.cls.startswith("ash"):  # the hand is behind it
        near = max(p[1] for p in parts[0].spots)
        parts = [part.moved(lambda q: (q[0], q[1] - near - max(0.03, back), q[2])) for part in parts]
    parts, fitted = in_hand(parts, wish.cls, " ".join((*wish.history, wish.said)), haks)
    usual = usual_high - usual_low
    said = [f"Its outline, its proportions and its paint are those of the picture. It is {high - low:.2f} m long{f', where the usual one of the game has {usual:.2f} m' if abs(high - low - usual) > 0.02 else ' like those of the game'}. "
            "A picture shows one side, so how deep it is was chosen for its kind"]
    said += fitted
    said += [f"Changed on the picture before that: {', '.join(sized)}"] if sized else []
    said += [f"NOT DONE: {', '.join(left)!r}: colors and ornaments are those of the picture. imagine(what, like={str(wish.file)!r}, different=\"these words\") changes the picture, they take it, and this same call builds after it"] if left else []
    if light:
        said.append("What shines on the picture shines by itself, also in the dark" if len(parts) > 1 else "NOT DONE: nothing on the picture shines in that color, so nothing glows. Paint it again with different=\"the runes glow brightly\"")
    return parts, said


def ends(low, high, kind, much, meters, whole, part):
    """Where it begins and ends, from the hand that holds it. much: as the words for it say, or meters. whole: how many times as large they wanted all of it. part: how many times as long it is by "a longer blade" """
    long = high - low
    whole = much / long if meters else much * whole
    share = whole if meters else max(painting.SHORT, min(painting.LONG, whole * part))
    if kind in ("staff", "shield", "bow"):  # held in its middle
        return low * share, high * share
    begin = low * max(painting.SHORT, min(1.0, whole))  # a longer blade leaves the grip where it is
    return begin, begin + long * share


def as_said(picture, kind, sentences, known=frozenset()):
    """What they wanted otherwise since it was built -> (the picture with these sizes, what was done, what no size is, (how many times as large all of it, how many times as long by a part of it)).
    known: the words that it was made from. Who says all of it once more, with one thing changed, wants only that"""
    sized, left, large, long = [], [], 1.0, 1.0
    for words in sentences:
        sizes, rest = reshaped.wished(METERS.sub(" ", words))  # longer() has these
        rest = "" if plain(rest) <= known else rest
        whole = [size for size in sizes if reshaped.is_all(size)]
        picture, done, longer = reshaped.reshaped(picture, kind, sizes) if sizes else (picture, [], 1.0)
        large, long = large * math.prod(size.much for size in whole), long * longer
        sized += [re.sub(r"^it\s+", "", size.said) for size in sizes if size in done or size in whole]
        left += [size.said for size in sizes if size not in done and size not in whole] + [rest] * bool(rest and words == sentences[-1])
    return picture, sized, left, (large, long)


def beside(file, parts, title, kind):
    """The picture and the model side by side, for whoever has to compare them"""
    high, back = 520, "#2a2f3c"
    with Image.open(file) as one:
        painted = carved.upright(one.convert("RGB"), carved.cut_out(one.copy(), kind == "shield"), kind)[0]
    painted = painted.resize((max(1, round(painted.width * high / painted.height)), high), Image.Resampling.LANCZOS)
    views = [glb.draw(parts, (round(high * wide), high), glb.angle(turn, tilt), 0.04) for turn, tilt, wide in ((0, 0, max(0.3, min(1.0, painted.width / high))), (40, 14, 0.62), (90, 0, 0.4))]
    page = Image.new("RGB", (painted.width + sum(view.width for view in views) + 40, high + 40), back)
    page.paste(painted, (8, 34))
    at = painted.width + 16
    draw, font = ImageDraw.Draw(page), ImageFont.load_default(18)
    draw.text((10, 8), "The picture", fill="#f5d995", font=font)
    draw.text((at + 4, 8), f"The model: {title}"[:40], fill="#f5d995", font=font)
    for view in views:
        page.paste(view, (at, 34), view)
        at += view.width + 8
    return page


def shown_beside(fields):
    """scenes.AFTER: the picture that an item was built after, so that everybody can compare the two"""
    if MARK not in str(fields.get("Comment", "")):
        return []
    file = Path(footprint.wish_in(fields["Comment"], MARK).split(" | ")[0])
    file = file if file.is_absolute() else painting.home() / file
    try:
        with Image.open(file) as one:
            return [("The picture", one.convert("RGB"))]
    except OSError:  # it was cleared away
        return []


# ---- for the shelf --------------------------------------------------------------------------------------------------------
def claims(name, sentence, own):
    return bool(meant(name, sentence, own))


def behind(name, sentence):
    """What it goes by besides these words: another picture makes another thing of them"""
    was = painting.chosen()
    file = Path(was.get("file", ""))
    return [str(file), file.stat().st_mtime_ns] if was and file.is_file() else None


def made(rows, tools):
    files, blueprints, out = {}, {}, []
    for n, (name, sentence) in enumerate(rows):
        if not (wish := meant(name, sentence, tools.own | blueprints)):
            raise ValueError(f"There is no picture to build {sentence!r} after. Nothing was made. Name its file in the sentence, or let the user take one: guide(\"pictures\").")
        parts, said = carve(wish, tools.haks)
        noun = wish.row["path"][-1]
        old = tools.opened((tools.own | blueprints)[f"{wish.code}.uti"]) if wish.code else None
        title = colortext.title(old["LocalizedName"], wish.code) if old else name or wardrobe.titled(re.sub(r"^(?:an?|the)\s+", "", wording.head_of(wish.said.lower())))
        code = wish.code or tools.code(wardrobe.unmistakable(title), {*blueprints, *files})
        about = None if old else f"{title}."
        label = wardrobe.base_items(tools.haks)[int(wardrobe.blueprint(wish.row["resref"], {}, tools.haks)["BaseItem"])]["label"]
        more, told, seen, icon = modelbox.item(code, title, parts, label, tools.hak, tools.haks, None, None, about, None, tools.table("baseitems"), False, old, {*files, *getattr(tools, "also", ())})
        fields = tools.opened(more.pop(f"{code}.uti"))
        if not old:  # "a longsword +2" keeps what makes it one
            like = wardrobe.blueprint(wish.row["resref"], {}, tools.haks)
            fields |= {key: like[key] for key in ("PropertiesList", "Cost", "AddCost", "Charges", "Cursed", "Plot", "Stolen") if key in like}
        at_home = wish.file.name if wish.file.parent == painting.home() else str(wish.file)
        history = (*wish.history, wish.said.replace(" | ", ", ")) if wish.said.strip() and wish.said not in wish.history else wish.history
        fields["Comment"] = gff.CExoString(footprint.with_wish(old.get("Comment", "") if old else "", " | ".join((at_home, *history)), MARK))
        blueprints[f"{code}.uti"] = tools.packed(fields, b"UTI ")
        files |= more
        model = painting.home() / f"{code}.glb"
        with contextlib.suppress(OSError):
            model.parent.mkdir(parents=True, exist_ok=True)
            glb.write(model, parts)
        look = " ".join(one for one in told if one.startswith("LOOK"))
        out.append(Thing(n, code, title, not old, f"{'Changed' if old else 'Made'} {title!r}, blueprint {code}, a {noun} after the picture {wish.file.name}. {'. '.join(said)}. {look}".strip(),
                         beside(wish.file, parts, title, KIND_OF[wish.cls]) if tools.pictures else None,
                         hint=f"Compare the two and say what differs. To go on with it in Blender: {model}, then make_item with that file. One of the game's own shapes instead: the same call with \"without the picture\"."))
        painting.used(wish.file)
    return files, blueprints, out


MAKER = Maker(claims, made, apart=True, behind=behind)
