"""What make_thing does with a sentence once maker.py has understood it: names, the light it gives, all files for the hak, and a picture beside a person."""
import functools
import io
import json
import math
import re
from collections import namedtuple

from PIL import Image, ImageDraw

import glb
import hakbox
import maker
import modelbox
from nwn import gff
from mender import across

Made = namedtuple("Made", "code title sentence parts size use told said film file fresh many", defaults=[1])
FIRE = 6, 4  # the light the game's own braziers and candles give, in lightcolor.2da


def lines_of(what):
    """[(name or "", sentence)] of a text with one thing in each line, or with semicolons between them. "Old Chest: a mossy oak chest" gives it a name"""
    out = []
    for line in re.split(r"[\n;]+", str(what)):
        line, name = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", line).strip(), ""
        if (named := re.match(r"[\"“']?([^:\"“”]{2,40}?)[\"”']?\s*:\s+(\S.{2,})$", line)) and not re.search(r"^an? |^i |\b(says?|reads?|saying|reading|words?|text|with)$", named[1], re.I):
            name, line = named[1], named[2]
        elif named := re.search(r",?\s*(?:(?:that|which) is |it is |it's )?\b(?:called|named)\s+(?:it\s+)?(?:[\"“']([^\"“”]+?)[\"”']|((?:the )?[^,.;]+?))\s*(?=[,.;!]|$)", line, re.I):
            name, line = named[1] or named[2], (line[:named.start()] + line[named.end():]).strip(" ,.")
        if line:
            out.append((name.strip(), line))
    return out


MANY = maker.MANY | {"seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "a dozen": 12, "a couple of": 2, "a few": 3, "a group of": 4, "a stack of": 1, "a pile of": 1}
ONE = r"m\b|cm\b|ft\b|x\b|by\b|%|met(?:er|re)|foot|feet|inch|times\b|(?:legged|poster|handed|sided|headed|armed|stor(?:e?y|ied)|wheeled|step|seat|door|drawer|panel|part|piece|pronged|tier|level|crossed|colou?red|tone)"


def singular(words):
    """"guards" is a guard, "thieves" a thief, "benches" a bench, "zombies" a zombie"""
    for many, one in ((r"(m)en$", r"\1an"), (r"(kni|wi)ves$", r"\1fe"), (r"(thie|shea|loa|[eo]l|hal|cal|dwar|scar|whar|hoo|\blea)ves$", r"\1f"), (r"(sta)ves$", r"\1ff"), (r"(ss|\wch|sh|[^a\W]x)es$", r"\1"),
                      (r"(zomb|pix|gen|aer|brown|cook)ies$", r"\1ie"), (r"([^aeiou\W])ies$", r"\1y"), (r"([^s\W])s$", r"\1")):
        if re.search(many, words, re.I):
            return re.sub(many, one, words, flags=re.I)
    return words


def each_of(title, many):
    """Each of several "Oak Chairs" is an Oak Chair"""
    return " ".join([*title.split()[:-1], singular(title.split()[-1])]) if many > 1 and title.strip() else title


def how_many(sentence):
    """(how many copies, the words about one of them) of "two oak barrels". A "three legged stool" is one, and so are "three candles on a table" and "a pair of boots" """
    names = "|".join(sorted(MANY, key=len, reverse=True))
    found = re.match(rf"\s*(?:(?:please |now |then )?(?:make|build|place|put|add|create|set|give|i want|i need) (?:me |us |down |up )?)?({names}|\d{{1,2}})\s+(?!{ONE})(.+)$", sentence, re.I | re.S)
    if not found or maker.spread(sentence):
        return 1, sentence
    count, rest = found[1].lower(), found[2]
    many = int(count) if count.isdigit() else MANY[count]
    head = re.split(r"\b(?:with|of|on|in|that|which|and|for|from|made)\b|[,.;]", rest.lower())[0]
    if many < 2 or many > 40 or "pair" in count and re.search(r"boots|shoes|gloves|glasses|scissors|scales|tongs|bellows|trousers|pants|stocks|shears", head) \
            or count in ("some", "several", "a few", "a couple of", "a group of") and not re.search(r"(?:[^s'\s]s|men|people|mice|sheep|oxen|geese)\s*$", head):
        return 1, sentence
    return many, rest


# ---- names --------------------------------------------------------------------------------------------------
def those_in(hak):
    """{code: (title, the sentence it was made from)} of the placeables in a hak"""
    path, out = hakbox.hak_path(hak), {}
    if not path.is_file():
        return out
    for file, data in hakbox.contents(path).items():
        if file.endswith(".utp"):
            fields = gff.read(io.BytesIO(data))[0]
            out[file[:-4]] = next(iter(fields["LocName"].entries.values()), ""), str(fields.get("Comment", ""))
    return out


def named(title, sentence, given, there, names, coded=maker.code_of):
    """(its code, its title): a name somebody gave, or the same sentence again, means the same thing; everything else gets a name of its own"""
    if given:
        if same := next((code for code, (old, _) in there.items() if old.lower() == title.lower()), None):
            return same, title
    elif same := next((code for code, (_, before) in there.items() if before.strip().lower() == sentence.lower()), None):
        return same, there[same][0]
    taken, first, n = {old.lower() for old, _ in there.values()}, title, 1
    while title.lower() in taken:
        n += 1
        title = f"{first} {n}"
    base, n = coded(title), 1
    code = base
    while code in there or any(f"{code}{more}.{ending}" in names for more in ("", "_1") for ending in ("mdl", "utp", "uti", "utc", "uts", "tga", "dds", "pwk", "wav")):
        n += 1
        code = f"{base[:13 - len(str(n))]}{n}"
    return code, title


# ---- light ---------------------------------------------------------------------------------------------------
def light_of(parts, table, fire=False):
    """The columns of placeables.2da for the light that comes from what glows, or {}: its color, and where it is. fire: it is ordinary fire"""
    weigh, color, spot = 0.0, [0.0] * 3, [0.0] * 3
    for part in parts:
        if not part.material.shines:
            continue
        dots = [p for p in part.material.image(256).convert("RGBA").resize((64, 64), Image.Resampling.NEAREST).get_flattened_data() if p[3] > 90]
        if not dots:
            continue
        mean, share = [sum(p[k] for p in dots) / len(dots) / 255 for k in range(3)], len(dots) / 64 ** 2 if part.material.name.endswith("_glow") else 1.0
        for face in part.faces:
            a, b, c = (part.spots[i] for i in face)
            much = math.hypot(*across(a, b, c)) / 2 * share
            weigh += much
            for k in range(3):
                color[k] += mean[k] * much
                spot[k] += (a[k] + b[k] + c[k]) / 3 * much
    if not weigh:
        return {}
    color, spot = [v / weigh for v in color], [round(v / weigh, 3) for v in spot]
    strong = weigh > 0.05
    if fire:
        row = FIRE[0] if strong else FIRE[1]
    else:
        at = {name: table.column(name) for name in ("RED", "GREEN", "BLUE", "LABEL")}
        most = lambda c: [v / max(0.01, *c) for v in c]
        far = {}
        for n, line in enumerate(table.rows):
            label = str(line[at["LABEL"]])
            if label not in ("Black", "BrightWhite", "****", "None") and (("Dark" in label or "Dim" in label) != strong):
                try:
                    far[n] = sum((p - q) ** 2 for p, q in zip(most(color), most([float(line[at[k]]) for k in ("RED", "GREEN", "BLUE")])))
                except (TypeError, ValueError):
                    continue
        if not far:
            return {}
        row = min(far, key=far.get)
    return {"LightColor": row, "LightOffsetX": spot[0], "LightOffsetY": spot[1], "LightOffsetZ": spot[2]}


# ---- how it looks -------------------------------------------------------------------------------------------
@functools.lru_cache
def person():
    """Somebody of plain gray, to see how large a thing is"""
    gray, out = glb.Material("person", (0.27, 0.29, 0.34, 1.0), None, False), modelbox.figure("pmh0")
    for part in out:
        part.material = gray
    return out


def beside(parts):
    """The thing with a person to its left, if it is large enough for that"""
    low, high = glb.box(parts)
    if max(b - a for a, b in zip(low, high)) < 0.6:
        return parts
    return [*parts, *(p.moved(lambda q: (q[0] + low[0] - 0.55, q[1] + low[1] + 0.15, q[2])) for p in person())]


def picture_of(things, side=330, most=4):
    """One thing from three sides, or several next to each other"""
    if len(things) == 1:
        parts = things[0].parts
        shown = [(beside(parts), (-32, 18), things[0].title), (parts, (148, 18), "from behind"), (parts, (0, 0), "from the front")]
    else:
        shown = [(beside(one.parts), (-32, 18), f"{one.title} ({one.code})") for one in things]
        side = 330 if len(things) < 3 else 250
    wide = min(most, len(shown))
    page = Image.new("RGB", (side * wide, (side + 16) * -(-len(shown) // wide)), "#20242e")
    pen = ImageDraw.Draw(page)
    for n, (parts, view, text) in enumerate(shown):
        x, y = n % wide * side, n // wide * (side + 16)
        page.paste(glb.draw(parts, (side - 6, side - 6), glb.angle(*view), back="#343a48"), (x + 3, y + 3))
        pen.text((x + 6, y + side), text[:side // 6], fill="#ffffff")
    return page


# ---- all of it ----------------------------------------------------------------------------------------------
def built(what, name="", hak="my_things", haks=(), tables=None, folder=None, size=None, material="", pattern="", trim="", use="", solid=None, parts=None):
    """-> ({file: bytes}, [Made]). tables: gives a table by its name, the same one each time"""
    rows = [(name, " ".join(str(what).split()))] if parts else lines_of(what)
    if not rows:
        raise ValueError('what: say what it is, such as "a box of black metal with an X lattice"')
    if name and len(rows) > 1:
        raise ValueError('With several things the names stand in the lines, such as "Old Chest: a mossy oak chest", and name stays empty')
    if len(rows) > 24:
        raise ValueError("24 things at once are the most")
    files, out, there, names = {}, [], those_in(hak), modelbox.taken(hak, haks)
    mine = {f for f in hakbox.files_of(hakbox.hak_path(hak), missing=())}
    for number, (title, sentence) in enumerate(rows, 1):
        title = name or title
        given = {"size": size, "material": material, "pattern": pattern, "trim": trim}
        try:
            many, one = (1, sentence) if parts else how_many(sentence)
            first = maker.first_of(one, parts, **given)
            title = each_of(title, many)
            code, title_ = named(title or maker.title_of(first), sentence, bool(title), there, names - mine)
            says = title_ if title and first.shape == "sign" and not first.says and not parts else ""  # an inn's sign has the inn's name on it
            shapes, moves, sounds, told, whole = maker.made(one, parts, code=code, says=says, **given)
        except ValueError as err:
            raise ValueError(f"Line {number}, {sentence!r}: {err}" if len(rows) > 1 else str(err)) from None
        path = maker.written(folder / f"{code}.glb", shapes)
        (folder / f"{code}.json").write_text(json.dumps({"title": title_, "what": sentence, "parts": parts, **{k: v for k, v in given.items() if v}}, ensure_ascii=False, indent=1), "utf-8")
        wish, shape = told[0][:2]
        how = use or wish.use or (shape.use if shape else "static")
        cells = light_of(shapes, tables("lightcolor"), any(s and s.fire and not w.light for w, s, *_ in told))
        more, said, seen, film = modelbox.placeable(code, title_, path, None, whole if solid is None else solid, how, haks, tables("placeables"), cells, moves, sounds, tables, comment=sentence)
        files |= more
        low, high = glb.box(shapes)
        said = [s for s in said if not s.startswith("Repaired:")] + ([f"It gives light: {tables('lightcolor').rows[cells['LightColor']][tables('lightcolor').column('LABEL')]}."] if cells else [])
        out.append(Made(code, title_, sentence, seen, tuple(b - a for a, b in zip(low, high)), how, told, said, film, path, code not in there, many))
        there[code] = title_, sentence
    return files, out


def told_of(made, short=False):
    """What was understood, for the answer"""
    lines = []
    for wish, shape, size, many in made.told:
        if shape:
            lines.append((f"{many} x " if many > 1 else "") + maker.told_of(wish, shape, size))
    kinds = {"static": "scenery", "usable": "usable", "container": "a container"}[made.use]
    head = f"{'Made' if made.fresh else 'Changed'} {made.title!r}, blueprint {made.code}, {kinds}, {made.size[0]:.2f} x {made.size[1]:.2f} x {made.size[2]:.2f} m."
    if len(lines) > 6:
        lines = [*lines[:5], f"and {len(lines) - 5} more parts"]
    return " ".join([head, *(f"{line[0].upper()}{line[1:]}." for line in lines), *([] if short else made.said)])
