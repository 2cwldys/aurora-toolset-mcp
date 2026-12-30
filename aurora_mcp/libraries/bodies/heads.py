"""New heads from heads of the game: "a braided red beard and a mohawk", "a scar over the left eye", "long pointed ears". Understands which entries of hairforms.py and faceforms.py are meant,
chooses the head they grow on, takes off its old hair or beard, and keeps in each file what it was made of. Horns from bodyforms.py sit on the same heads: growths.py brings them along."""
import math
import random
import re
from typing import NamedTuple

import faceforms
import facewords
import hairforms
import limbs
import modelbox
import modeltext
import stage

TABLES = {"hair": hairforms.HAIR, "beard": hairforms.BEARDS, "scar": faceforms.SCARS, "ears": faceforms.EARS, "teeth": faceforms.TEETH, "nose": faceforms.NOSES, "eye": faceforms.EYES, "paint": faceforms.PAINTS}
HAIRY = 0.6  # so much of a loose piece is painted as hair, then it is hair
NOUNS = {"beard": r"beard(?:ed|s)?|mou?stach\w*|mustached?|goatee|whiskers|clean shaven|beardless", "scar": r"scar(?:s|red)?|claw ?marks", "ears": r"ears?|eared", "teeth": r"tusk(?:s|ed)?|fang(?:s|ed)?", "nose": r"noses?|nosed",
         "eye": r"eye ?patch|patch over|one eyed|(?<!over )(?<!above )(?<!below )(?<!under )(?<!around )(?<!near )(?<!keeps )(?<!keep )(?<!keeping )(?:one|a single|a missing|a blind) eye(?! (?:on|open|closed|half)\b)", "paint": r"war ?paint(?:ed)?|face ?paint|painted (?:face|(?:on|across|over)(?: (?:the|his|her|its|their))? (?:face|eyes?|cheeks?|brows?|forehead|chin|mouth|nose))",
         "hair": r"hair(?:ed|s)?|pony ?tail(?:ed|s)?|braids?|plaits?|pig ?tails|dread ?locks|dreadlocked|dreads|matted locks|mohawk|mohican|iroquois|bun|chignon|top ?knot|scalp ?lock|crew ?cut|buzz ?cut|bald(?: headed)?|hairless|shave[dn] head|bangs|bob cut|page ?boy|(?:side|middle|center) parting"}
NONE = r"\b(?:no|not|without|remove|removes|loses?|shaved? off|cuts? off)\b"
OFF = {"beard": rf"{NONE}|\bclean shaven\b|\bbeardless\b", "hair": rf"{NONE}|\bbald\b|\bhairless\b|\bshave[dn] head\b"}
FLAT = r"\b(?:flat|solid|even|pure|unshaded|bright white|glowing)\b|\b(?:no|without) (?:any )?(?:shading|shadows?|strands)\b"  # who says so gets hair of one bright color
PLAIN = {"beard": "full", "scar": "cheek", "paint": "band", "eye": "patch"}
# heads of the game that something can grow on, the best ones first. b: bald; B: a beard or moustache that stays; h: its hair stays, so only for beards; x: has something striking, only if it is chosen anyway
GROUND = {"pmh0": "17b 10 22 5 32 1 24x 27bx 30bB 23B 6xB 18B 13h 16h 28h 4h 12bx 25bx 26hx", "pfh0": "5 24 21 17 16 7 25x 20x 19x", "pmd0": "1b 13bB 11bB 8bB 9bB 12bx 7h", "pfd0": "1 9 4x 6x",
          "pme0": "18 1 14x 17bx 4h 6h 7h 12h", "pfe0": "6 16x 11x 10x 12x", "pmo0": "13b 11b 3 5 2bB 4h 12h", "pfo0": "10 9", "pmg0": "12b 13 1bB 11bB", "pfg0": "9 7", "pma0": "2 4B 1B 7bB 10bx", "pfa0": "11 1 8x"}


class Wish(NamedTuple):
    form: str = ""  # a key of its table, "" is the usual one
    color: str = ""  # of all of it: words, or a dye; of what sits on one side of a face: "left" or "right"; of hair and beards: "flat" if no strands are wanted, for their color is that of the person
    tip: str = ""  # of what sits on it
    much: float = 1.0
    games: bool = False  # the one of the game is wanted


# ---- understanding -----------------------------------------------------------------------------------------------------
def heard(text, sizes, shade):
    """What a sentence says about hair, beard and face -> {"hair": Wish}, and "said": Wish(all words it was in). A Wish("none") takes it away. sizes: {words: how much}; shade(words) -> the color in them"""
    out, used = {}, []
    for piece in re.split(r"\s*[,;.:]\s*|\s+(?:and|with|but|in(?! (?:\w+ )?(?:stripes|lines|two|twin|a band))|wearing|who)\s+", text.lower().replace("-", " ")):
        for what, noun in NOUNS.items():
            if not re.search(rf"\b(?:{noun})\b", piece) or what == "hair" and re.search(rf"\b(?:{NOUNS['beard']})\b", piece) and not re.search(r"\bbald|\bhairless", piece):
                continue
            if what in out and out[what].form:
                used.append(piece)
                if what == "hair" and re.search(hairforms.HAIR["fringe"].words, piece) and out[what].form in ("long", "wavy", "cropped"):  # "long hair with bangs"
                    out[what] = out[what]._replace(form="bob" if out[what].form == "cropped" else "fringe")
                continue
            if what in OFF and re.search(OFF[what], re.sub(FLAT, " ", piece)):  # "without shading" isn't without hair
                out[what] = Wish("none")
                used.append(piece)
                continue
            left = re.sub(NOUNS["scar"], " ", piece) if what == "scar" else piece
            form = next((name for name, style in TABLES[what].items() if re.search(rf"\b(?:{style.words})\b", left)), "")
            if what == "hair" and form in ("wavy", "long") and re.search(r"\bshort\b", piece):
                form = "cropped"
            if what == "scar" and re.search(r"\b(?:scars|claw ?marks)\b", piece) and form in ("", "cheek"):
                form = "claws"
            if not form and what not in PLAIN:
                continue  # "black hair", "a big nose" is an entry, "a nose" is none
            much = next((size for words, size in sizes.items() if re.search(rf"\b(?:{words})\b", piece)), 1.0) if what in ("hair", "beard") and form not in ("long", "wavy") else 1.25 if re.search(r"\bvery long|waist\b", piece) else 1.0
            side = "right" if re.search(r"\bright\b", piece) else "left"
            used.append(piece)
            out[what] = Wish(form, shade(piece) if what == "paint" else side if what in ("scar", "eye") else "flat" if what in ("hair", "beard") and re.search(FLAT, piece) else "", "", round(much, 2))
    if face := facewords.heard(text):
        number = next((key.partition("=")[2] for key in face[0].split() if key.startswith("number=")), "")
        out["face"], used = Wish(" ".join(key for key in face[0].split() if not key.startswith("number=")), str(max(1, int(number))) if number else ""), [*used, *(piece for piece in face[1] if piece not in used)]
        for what, forms in (("nose", ("hooked", "big")), ("ears", ("pointed", "long"))):  # a face of its own has them from the beginning
            if what in out and out[what].form in forms:
                del out[what]
        if "hair" not in out and re.search(r"\bshort(?: \w+){0,2} hair", text.lower()):
            out["hair"] = Wish("cropped")
    return out | {"said": Wish(" ".join(used))} if out else {}


def style_of(what, wish):
    return TABLES[what][wish.form or PLAIN[what]]


def lacking(wishes, unused):
    """The wishes that the head which was chosen for somebody doesn't fulfill. unused: the words that no head of the game fulfills"""
    out = {}
    for what, wish in wishes.items():
        if wish.form == "none":
            continue
        style = style_of(what, wish)
        tags = style.tag if wish.form or what != "scar" else "scar"
        if not tags or set(tags.split()) & set(unused) or any(re.search(rf"\b(?:{NOUNS[what]})\b", words) and (not wish.form or re.search(rf"\b(?:{style.words})\b", words)) for words in (one.lower().replace("-", " ") for one in unused)):
            out[what] = wish
    return out


def left_of(unused, wishes, made):
    """The words that nobody has used yet. made: whether a new head was made"""
    if not made:
        return unused
    used = {word for what, wish in wishes.items() if what in TABLES and wish.form != "none" for word in style_of(what, wish).tag.split()} | set(wishes["said"].form.split()) | {"scar", "tattoo"} & {*wishes, "tattoo" if "paint" in wishes else ""}
    return [words for words in unused if not set(words.lower().replace("-", " ").split()) <= used]


def ground(body, wishes, chosen=(), seed=0, bald=False):
    """The number of the head they grow on. chosen: heads that are taken first if they can carry it: the one somebody has, the one that fits the words; bald: no hair is wanted"""
    table = {int(re.match(r"\d+", one)[0]): re.sub(r"\d", "", one) for one in GROUND.get(body, "").split()}
    fits = lambda marks: not (("hair" in wishes or bald) and "h" in marks or "beard" in wishes and "B" in marks or bald and "b" not in marks and any("b" in other for other in table.values()))
    if not bald and not {"hair", "beard"} & set(wishes) and chosen:
        return chosen[0]
    for one in chosen:
        if one in table and fits(table[one]):
            return one
    good = [n for n, marks in table.items() if fits(marks) and "x" not in marks]
    wants = bald or "hair" in wishes and style_of("hair", wishes["hair"]).bald
    if (wants or "hair" not in wishes) and any(("b" in table[n]) == wants for n in good):
        good = [n for n in good if ("b" in table[n]) == wants]
    if not good:
        return chosen[0] if chosen else 1
    return good[seed % min(len(good), 4)]


def told_of(what, wish):
    style = style_of(what, wish)
    return style.title.format(side=wish.color or "left") + (f", {wish.color}" if what == "paint" and wish.color else "")


# ---- making --------------------------------------------------------------------------------------------------------------


def pieces(node):
    """[[number of a face]] of what hangs together in a mesh"""
    same, up = {}, []
    ids = [same.setdefault(tuple(round(float(v), 4) for v in row[:3]), len(same)) for row in node.tables["verts"]]
    up = list(range(len(same)))

    def first(n):
        while up[n] != n:
            up[n] = up[up[n]]
            n = up[n]
        return n
    faces = [[ids[int(c)] for c in face[:3]] for face in node.tables["faces"]]
    for a, b, c in faces:
        up[first(a)] = first(b)
        up[first(b)] = first(c)
    out = {}
    for n, face in enumerate(faces):
        out.setdefault(first(face[0]), []).append(n)
    return list(out.values())


def share(node, faces, numbers, dye="hair"):
    """How much of these faces is painted in that dye"""
    (w, h), hits, all_ = numbers.size, 0, 0
    wanted, laid = modelbox.DYES.index(dye), node.tables["tverts"]
    for n in faces:
        a, b, c = ([float(v) for v in laid[int(t)][:2]] for t in node.tables["faces"][n][4:7])
        for s, t in ((1 / 3, 1 / 3), (0.6, 0.2), (0.2, 0.6), (0.2, 0.2)):
            u, v = (a[k] + (b[k] - a[k]) * s + (c[k] - a[k]) * t for k in (0, 1))
            hits += numbers.getpixel((int(u % 1 * w) % w, int((1 - v % 1) * h) % h)) == wanted
            all_ += 1
    return hits / max(1, all_)


def is_stick(corners):
    """Whether a loose piece of a head is one of the sticks in a bun: a few faces, long and thin"""
    spots = {tuple(round(v, 4) for v in p) for p in corners}
    if len(spots) > 8:
        return False
    a, b = max(((p, q) for p in spots for q in spots), key=lambda two: math.dist(*two))
    if (long_ := math.dist(a, b)) < 0.25:
        return False
    along = lambda p: sum((p[k] - a[k]) * (b[k] - a[k]) for k in range(3)) / long_ ** 2
    return all(math.dist(p, [a[k] + (b[k] - a[k]) * along(p) for k in range(3)]) < 0.07 * long_ for p in spots)


def bared(model, find, hair=False, beard=False, ears=False, sticks=False):
    """Takes loose hair with its ribbon and the sticks in it, a loose beard or loose ears off a head -> whether there was any. sticks: they go, and the hair stays"""
    found, spots = False, [p for face in limbs.surface(model) for p in face]
    low, high = min(p[2] for p in spots), max(p[2] for p in spots)
    behind = sum(p[1] for p in spots) / len(spots)
    for node in model.nodes:
        if "tverts" not in node.tables or not node.values.get("bitmap") or not stage.is_seen(node) or not (data := find(f"{str(node.values['bitmap'][0]).lower()}.plt")):
            continue
        way, numbers = model.ways()[node], modelbox.painted("", data)[1]
        groups, gone = pieces(node), set()
        largest = max(groups, key=len, default=None)
        for group in groups:
            if group is largest:
                continue
            corners = [way(tuple(float(v) for v in node.tables["verts"][int(c)][:3])) for n in group for c in node.tables["faces"][n][:3]]
            x, y, z = (sum(p[k] for p in corners) / len(corners) for k in range(3))
            front, wide = y > behind and z < low + 0.55 * (high - low), max(abs(p[0]) for p in spots)
            ear = abs(x) > 0.55 * wide and abs(y - behind) < 0.09 and share(node, group, numbers, "skin") > 0.6
            ribbon = hair and y < behind - 0.03 and abs(x) < 0.2 * wide and share(node, group, numbers, "skin") < 0.3
            if ears and ear or ribbon or (hair or sticks) and is_stick(corners) or (beard if front else hair) and share(node, group, numbers) >= HAIRY:
                gone |= set(group)
        if gone:
            node.tables["faces"], found = [face for n, face in enumerate(node.tables["faces"]) if n not in gone], True
    return found


def moved(model, skull, shapes):
    """Moves the corners of a head. shapes: [(faceforms.Shape, how much)]"""
    for node in model.nodes:
        if "verts" not in node.tables or not node.tables.get("faces"):
            continue
        low = model.ways()[node]((0.0, 0.0, 0.0))
        for row in node.tables["verts"]:
            spot = tuple(float(v) + w for v, w in zip(row[:3], low))  # the parts of a head are never turned
            for shape, much in shapes:
                spot = shape.move(skull, spot, much)
            row[:3] = [v - w for v, w in zip(spot, low)]


def paint_on(skull, paints):
    """Colors the skin with the tattoo color of whoever wears the head. For painted()"""
    def dot(turn, spot, light):
        high = (spot[2] - skull.mouth) / (skull.eyes - skull.mouth)
        return (modelbox.DYES.index("tattoo1"), light) if max(paint.where(turn, high) for paint in paints) > 0.5 else None
    return dot


def roots_of(skull, styles, beside):
    """Short hair on the skin where a beard begins, thinner and thinner. beside: how light and dark the hair is, see hairforms.shades. For painted()"""
    def dot(turn, spot, light):
        much = max(style.roots(skull, turn, spot[2]) for style in styles)
        column = int(turn * 2.4)  # finer than the dots of the picture, and a little longer than wide
        chance = random.Random(f"{column} {int(spot[2] / skull.size * 560 + 7 * (column % 3))}")
        return (modelbox.DYES.index("hair"), beside[2 + int(4 * chance.random())]) if chance.random() < much else None
    return dot


def painted(model, find, skull, dot):
    """Colors the skin of a head in the front -> find, which knows the new pictures. dot(degrees from the front, spot, how light it is) -> (a dye, how light) or None"""
    new = {}
    for node in model.nodes:
        name = str((node.values.get("bitmap") or [""])[0]).lower()
        if "tverts" not in node.tables or not stage.is_seen(node) or not (data := new.get(f"{name}.plt") or find(f"{name}.plt")):
            continue
        (light, numbers), way = modelbox.painted("", data), model.ways()[node]
        light = light.convert("L")
        (w, h), dots, shine, skin = numbers.size, numbers.load(), light.load(), modelbox.DYES.index("skin")
        for face in node.tables["faces"]:
            spots = [way(tuple(float(v) for v in node.tables["verts"][int(c)][:3])) for c in face[:3]]
            if max(p[1] for p in spots) < 0.2 * skull.nose[1]:
                continue
            (ax, ay), (bx, by), (cx, cy) = ((float(u) * w, (1 - float(v)) * h) for u, v in (node.tables["tverts"][int(t)][:2] for t in face[4:7]))
            whole = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
            if abs(whole) < 1e-9:
                continue
            for y in range(int(min(ay, by, cy)) - 1, int(max(ay, by, cy)) + 2):
                for x in range(int(min(ax, bx, cx)) - 1, int(max(ax, bx, cx)) + 2):
                    s, t = ((x + 0.5 - ax) * (cy - ay) - (cx - ax) * (y + 0.5 - ay)) / whole, ((bx - ax) * (y + 0.5 - ay) - (x + 0.5 - ax) * (by - ay)) / whole
                    if s < -0.05 or t < -0.05 or s + t > 1.05 or dots[x % w, y % h] != skin:
                        continue
                    p = tuple(a + (b - a) * s + (c - a) * t for a, b, c in zip(*spots))
                    at = x % w, y % h
                    if found := dot(abs(math.degrees(math.atan2(p[0], p[1] - 0.25 * skull.nose[1]))), p, shine[at]):
                        dots[at], shine[at] = found
        new[f"{name}.plt"] = modelbox.plt(light, numbers)
    return lambda file: new.get(file) or find(file)


def hair_of(model, find):
    """How light and dark the hair is that a head has already, see hairforms.shades, or None"""
    for node in model.nodes:
        if data := "tverts" in node.tables and node.values.get("bitmap") and find(f"{str(node.values['bitmap'][0]).lower()}.plt"):
            light, numbers = modelbox.painted("", data)
            return hairforms.shades(light.convert("L"), numbers)


def hair_share(model, find):
    """How much of its picture is hair: a head with hair has a third and more"""
    for node in model.nodes:
        if data := "tverts" in node.tables and node.values.get("bitmap") and find(f"{str(node.values['bitmap'][0]).lower()}.plt"):
            numbers = modelbox.painted("", data)[1]
            return numbers.histogram()[modelbox.DYES.index("hair")] / (numbers.width * numbers.height)
    return 0.0


def head_with(data, find, name, styles, colors=None, note="", more=(), flat=()):
    """{file: bytes} of a head of the game, data, with something else on it. styles: [(an entry of a table of hairforms.py or faceforms.py, how much, side: 1 is the right one)]; more(faces) -> other pieces; flat: "hair" or "beard" whose strands
    nobody shall see: all others get the light and the dark of the hair beside them"""
    model = modeltext.read(data)
    model.more, was = [], str(model.name).lower()
    kinds = {what for what, table in TABLES.items() for style, _, _ in styles if style in table.values()}
    bared(model, find, "hair" in kinds, "beard" in kinds, "ears" in kinds and not any(style is faceforms.EARS["beast"] for style, _, _ in styles),
          was.startswith("pfa"))  # girls have these heads, and on them the sticks look like horns
    skull = hairforms.Skull(limbs.surface(model), was) if styles else None
    if shapes := [(style, much) for style, much, _ in styles if isinstance(style, faceforms.Shape)]:
        moved(model, skull, shapes)
    if paints := [style for style, _, _ in styles if isinstance(style, faceforms.Paint)]:
        find = painted(model, find, skull, paint_on(skull, paints))
    grown, beside = [], hair_of(model, find) or hairforms.USUAL
    if skull:
        skull.haired = (hair_share(model, find) > 0.3 or any(style in hairforms.HAIR.values() and style is not hairforms.HAIR["mohawk"] for style, _, _ in styles))
    if rooted := [style for style, _, _ in styles if isinstance(style, hairforms.Style) and style.roots]:
        find = painted(model, find, skull, roots_of(skull, rooted, beside))
    for style, much, side in styles:
        if isinstance(style, hairforms.Style):
            new = style.make(skull, much, side) if style.sided else style.make(skull, much)
            grown += new if any(style in TABLES[what].values() for what in flat) else hairforms.as_light_as(new, beside)
    return limbs.with_more(model, name, [*grown, *(more(limbs.surface(model)) if more else ())], note, colors, find)
