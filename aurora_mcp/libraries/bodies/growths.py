"""The toolset colors only the parts of a body with the wearer's dyes, not what hangs on it: a .plt on a tail or on wings stays white. So their pictures are painted in the
numbers of this person's colors, from the same palettes. Tails, wings and horns from words: "a long forked tail with a black tip", "feathered black wings", "ram horns". Understands which of bodyforms.py is meant, makes what the
user's hak doesn't have yet, and tells a person which one to take. Uses the engine files limbs, modelbox, modeltext and hakbox."""
import contextlib
import hashlib
import math
import re
import zlib
from pathlib import Path

import bodyforms
import colors
import crownforms
import facewords
import hairforms
import hakbox
import heads
import limbs
import modelbox
import modelpack
import modeltext
import races
import skins
import terrain
import visages
from heads import Wish

OWN = {"bone": (204, 192, 160), "ivory": (222, 212, 184), "horn": (150, 120, 84), "ebony": (30, 28, 30), "silver": (176, 182, 192), "gold": (206, 160, 54), "golden": (206, 160, 54), "brass": (186, 146, 66),
       "copper": (176, 98, 58), "bronze": (150, 104, 58), "obsidian": (26, 24, 32), "steel": (130, 136, 146), "iron": (88, 90, 96), "platinum": (196, 200, 204), "leaf": crownforms.LEAF, "white": (228, 226, 220), "black": (36, 34, 38)}
SIZES = {r"very long|huge|enormous|gigantic": 1.18, r"long|large|big|great": 1.1, r"small|little|tiny": 0.8, r"short": 0.72}
NOUNS = {"tail": r"tails?|tailed", "wings": r"wings?|winged", "horns": r"horns?|horned", "crown": r"crown(?:s|ed)?|circlets?|tiaras?|diadems?|coronets?|wreaths?|garlands?|flowers?(?= in (?:his|her|their|its) hair)"}
FORMS = {"tail": bodyforms.TAILS, "wings": bodyforms.WINGS, "horns": bodyforms.HORNS, "crown": crownforms.CROWNS}
PLAIN = {"tail": "spade", "wings": "", "horns": "swept", "crown": "crown"}
ON_TOP = ("horns", "crown")  # what a head of the game can carry as it is
HEAD = (*ON_TOP, "face", *heads.TABLES)  # what sits on a head, and a face of its own
ELSEWHERE = r"emblems?|crests?|signs?|symbols?|chest|breast|front|back|tabard|surcoat|shield|cloak|cape|shoulders?|belt|buckle|banner"
PICTURE = rf"(?:{ELSEWHERE}) (?:with|bearing|showing)(?: \w+){{0,3}}? ?$", rf"(?: \w+){{0,2}}? (?:on|across|over)(?: \w+){{0,2}}? (?:{ELSEWHERE})\b| (?:emblem|crest|sign|symbol)\b| princ"  # what stands before or behind a crown that nobody has on the head
DYES = {"skin": "skin", "hair": "hair", "tattoo": "tattoo1", "tattoos": "tattoo1"}
FILLS = r"(?:an?|the|one|two|pair|pairs|of|with|and|or|his|her|its|their|very|own|colou?r(?:ed|s)?|new|nice|own-made|matching|same|like|in|on|has|have|having|give|him|it|them|made)"
SHADE = "|".join(sorted({*colors.NAMED, *colors.ISH, *OWN, "dark", "light", "deep", "pale", "bright", "vivid", "grey"}, key=lambda one: (len(one), one), reverse=True))
TIPS = r"tips?|spades?|points?|spikes?|thorns?|ridges?|plates?|prongs?|end"
TIP = rf"{TIPS}|tipped|spiked"
COLOR_OF = r"(?<![\w-])(?:in |of )?(?:the |same )*colou?r of (?:his|her|its|their|the) (skin|hair|tattoos?)(?![\w-])"
GAMES = r"(?:the )?(?:game'?s?|original|standard|vanilla|default|usual|stock)(?: own)?"


# ---- understanding -------------------------------------------------------------------------------------------------------
def form_of(what, word):
    return next((name for name, form in FORMS[what].items() if re.fullmatch(form.words, word)), "")


def taken_out(text, before=None):
    """-> (the text without what it says about tails, wings and horns, {"tail": Wish}). before: what was understood until here, for "with a black tip" stands behind its tail. Places in the text
    stay the same: what was used becomes spaces"""
    out = dict(before or {})
    text = re.sub(r"(\w)'s\b", r"\1  ", text)
    if "tail" in out and (hit := re.search(rf"(?<![\w-])((?:(?:{SHADE}|tattoo|hair|skin|colou?r(?:ed)?)[ -]+)+)(?:{TIP})(?![\w-])", text)) and not re.search(r"\btails?\b", text):
        out["tail"] = out["tail"]._replace(tip=wanted_color(hit[1]))
        text = text[:hit.start()] + " " * len(hit[0]) + text[hit.end():]
    whole, dyed = text, [*re.finditer(COLOR_OF, text)]
    without = re.sub(COLOR_OF, lambda hit: " " * len(hit[0]), text)
    kept, without = without, pictures_hidden(without)
    for what, noun in NOUNS.items():
        without = found_in(without, what, noun, out)
    for hit in dyed if out else ():  # it belongs to what stands before it
        _, what = max(((m.end(), what) for what in out for m in re.finditer(rf"(?<![\w-])(?:{NOUNS[what]})(?![\w-])", whole[:hit.start()])), default=(0, [*out][-1]))
        out[what] = out[what]._replace(color=DYES[hit[1]])
    return ("".join(a if b == "#" else b for a, b in zip(kept, without)) if out else text), out


def pictures_hidden(text):
    """The text with # for each crown that is an emblem"""
    return re.sub(rf"\b(?:{NOUNS['crown']})\b", lambda hit: "#" * len(hit[0]) if re.search(PICTURE[0], text[:hit.start()]) or re.match(PICTURE[1], text[hit.end():]) else hit[0], text)


def found_in(text, what, noun, out):
    """The same for one kind of thing"""
    hit = re.search(rf"(?<![\w-])(?:{noun})(?![\w-])", text)
    if not hit or what == "tail" and re.search(r"\b(?:pony|pig|pin)[- ]?$", text[:hit.start()]):
        return text
    words, start, used = list(re.finditer(r"[^\s,;]+", text[:hit.start()])), hit.start(), []
    for word in reversed(words):
        tails = what != "tail" and re.fullmatch(TIPS, word[0]) and (used or not form_of(what, word[0]))  # "a black tip and ram horns": the tip is the tail's
        if not known(what, word[0]) or tails or hit[0] == "crowned" and re.fullmatch(FILLS, word[0]):
            break
        used.insert(0, word[0])
        start = word.start()
    if what == "horns" and not any(form_of(what, w) or re.fullmatch(SHADE, w) or w in DYES or any(re.fullmatch(p, w) for p in SIZES) for w in used):
        return text  # just horns: the game has heads with them
    said = " ".join(used)
    if re.search(rf"\b{GAMES}\b", said) and re.search(r"\b(?:game|original|standard|vanilla|default|stock)", said):
        out[what] = Wish(games=True)
        return text[:start] + re.sub(GAMES, lambda m: " " * len(m[0]), text[start:hit.start()]) + text[hit.start():]
    if what == "crown":
        blooming = "|".join(form.words for form in crownforms.CROWNS.values() if form.metal == "leaf")
        made_of = re.match(rf"\s+(?:made )?of ((?:(?:pure|solid|fresh|dried|wild|{SHADE}|thorns?|spikes|{blooming}|and)\b ?)+)", text[hit.end():])
        out[what] = wish_of(what, f"{made_of[1] if made_of else ''} {said} {'' if re.match('crown|wreath|garland', hit[0]) else hit[0]}")
        if re.match("wreath|garland|flower", hit[0]) and crownforms.CROWNS.get(out[what].form, crownforms.CROWNS["crown"]).metal != "leaf":
            out[what] = out[what]._replace(form="flowers")
        worn = re.match(r"\s+(?:(?:up)?on|in|around) (?:his|her|its|their|the) (?:head|brow|hair)\b", text[hit.end() + len(made_of[0].rstrip() if made_of else ""):])
        end = hit.end() + len(made_of[0].rstrip() if made_of else "") + len(worn[0] if worn else "")
        return text[:start] + " " * (end - start) + text[end:]
    out[what] = wish_of(what, said)
    return text[:start] + " " * (hit.end() - start) + text[hit.end():]


def known(what, word):
    parts = word.split("-") if not form_of(what, word) else [word]
    return all(form_of(what, w) or re.fullmatch(rf"{SHADE}|{FILLS}|{GAMES}|{TIP}|own", w) or w in DYES or any(re.fullmatch(p, w) for p in SIZES) for w in parts if w)


def wish_of(what, said):
    tip = ""
    if what == "tail" and (hit := re.search(rf"((?:(?:{SHADE}|tattoo|hair|skin|colou?red)[ -]+)+)(?:{TIP})\b", said)):  # "a black tipped tail"
        tip, said = wanted_color(hit[1]), said[:hit.start(1)] + said[hit.end(1):]
    much = next((size for words, size in SIZES.items() if re.search(rf"\b(?:{words})\b", said)), 1.0)
    clear = [w for w in said.split() if not any(re.fullmatch(p, w) for p in SIZES)]
    form = next(filter(None, (form_of(what, w) for w in reversed(clear))), "") or next(filter(None, (form_of(what, w) for w in said.split())), "")
    if form in ("short", "stubs"):
        much = 1.0
    return Wish(form, wanted_color(re.sub(rf"\b(?:{FORMS[what][form].words})\b", " ", said) if form else said), tip, much)


def wanted_color(words):
    """The dye, or the words of the color, or "" """
    if dye := next((DYES[w] for w in re.split(r"[\s-]+", words) if w in DYES), ""):
        return dye
    return " ".join(re.findall(rf"(?<![\w-])(?:{SHADE})(?![\w])", words))


def paint_of(words, plain):
    """-> (dye, None) or (dye, (red, green, blue))"""
    if not words:
        return plain if isinstance(plain, tuple) else (plain, None)
    if words in DYES.values():
        return words, None
    if words in OWN:
        return "skin", OWN[words]
    return "skin", tuple(max(0, min(255, round(v))) for v in colors.rgb(colors.meant(words)))


# ---- making ------------------------------------------------------------------------------------------------------------------
class Shelf:
    """What the user's hak has already, and what comes to it. tables: gives a table as the module will have it; find: the bytes of a file of the module's haks or the game"""
    def __init__(self, hak, tables, find, folder, also=None):
        self.contents, self.anywhere = hakbox.all_files(hak) if hak else {}, not hak  # without one all that is found counts as there
        self.there = {name.lower() for name in self.contents}
        self.also = {} if also is None else also  # of others in the same step
        self.tables, self.find, self.folder, self.files, self.rows = tables, find, Path(folder), {}, {}
        self.skin = ""  # what is to be said about the paint of the last face
        self.paints = True  # whether the painter may be asked for a face. Not while somebody only looks

    def has(self, file):
        return file in self.there or file in self.files or file in self.also or self.anywhere and bool(self.find(file))

    def get(self, file):
        return self.files.get(file) or self.also.get(file) or self.contents.get(file) or self.find(file)

    def model(self, name):  # as stage.moves_of asks for them
        if (data := self.get(f"{name.lower()}.mdl")) is None:
            raise ValueError(f"There is no model {name}")
        return modeltext.read(data)

    def numbered(self, values):
        """The rows instead of their labels, for tables that are nowhere yet"""
        out = dict(values)
        for kind, table in (("Wings", "wingmodel"), ("Tail", "tailmodel")):
            if table in self.rows and kind in out:
                labels = [row[self.rows[table].column("LABEL")] for row in self.rows[table].rows]
                out[kind] = str(labels.index(out[kind])) if out[kind] in labels else out[kind]
        return out

    def table(self, name):
        if name not in self.rows:
            self.rows[name] = self.tables(name)
        return self.rows[name]

    def row(self, table, model, label):
        """The label of the row for a model: the one that is there, or a new one"""
        now = self.table(table)
        at, name = now.column("MODEL"), now.column("LABEL")
        if old := next((row[name] for row in now.rows if (row[at] or "").lower() == model), None):
            return old
        taken = {(row[name] or "").lower() for row in now.rows}
        label = next(text for text in (label, *(f"{label} {n}" for n in range(2, 99))) if text.lower() not in taken)
        modelbox.put_row(now, "MODEL", model, {"LABEL": label, "MODEL": model})
        self.files[f"{table}.2da"] = now.data()
        return label


def mark(*parts):
    """Four letters for what makes it different from others of its form"""
    n = int(hashlib.sha1(repr(parts).encode()).hexdigest(), 16)
    return "".join("0123456789abcdefghijklmnopqrstuvwxyz"[n // 36 ** k % 36] for k in range(4))


def dyes_of(values, before):
    """{dye: number} of somebody: what is said now, else what it has"""
    said = colors.numbers({name: values[name] for name in ("Skin", "Hair", "Tattoo", "Tattoo 1", "Tattoo 2") if str(values.get(name) or "").strip()})[0]
    return {dye: int(said.get(layer, before.get(field, 0)) or 0) for dye, layer, field in (
        ("skin", "Skin", "Color_Skin"), ("hair", "Hair", "Color_Hair"), ("tattoo1", "Tattoo 1", "Color_Tattoo1"), ("tattoo2", "Tattoo 2", "Color_Tattoo2"))}


def note_of(what, form, wish):
    how = wish.color or "strands" if what in ("hair", "beard") else wish.color  # a head without that word is from the time when all new hair was too light: nobody new gets it
    return f"{what} {form}|{how}|{wish.tip}|{wish.much}"


NOTE = re.compile(rb"(?:# | & )([a-z]+) ([a-z0-9= -]*)\|([^|\n]*)\|([^|\n]*)\|([\d.]+)")
GROWN_ON = re.compile(rb"# .+ on (\d+)\r?\n")


def made_before(before, shelf, body):
    """{"tail": Wish} of what somebody has from here already, for new colors need new pictures"""
    out = {}
    for what, table, field in (("tail", "tailmodel", "Tail_New"), ("wings", "wingmodel", "Wings_New")):
        now, n = shelf.table(table), int(before.get(field) or 0)
        model = (now.rows[n][now.column("MODEL")] or "").lower() if n < len(now.rows) else ""
        if model.startswith(("tl_", "wg_")) and (hit := NOTE.match((shelf.get(f"{model}.mdl") or b"")[:200])):
            out[what] = wish_in(hit)
    if GROWN_ON.match(first := modelpack.beginning(shelf.get(head_file(body, head_of(before))))):
        out |= {hit[1].decode(): wish_in(hit) for hit in NOTE.finditer(first.split(b"\n")[0]) if hit[1].decode() in HEAD}
    return out


def head_of(fields):
    return int(fields.get("xAppearance_Head") or fields.get("Appearance_Head") or 0)


def wish_in(hit):
    return Wish(hit[2].decode(), hit[3].decode(), hit[4].decode(), float(hit[5]))


def made_tail(shelf, wish, small, close, dyes):
    form = wish.form or PLAIN["tail"]
    kind, size = bodyforms.TAILS[form], (0.66 if small else 1.0) * wish.much
    (skin, own), (tip, tint) = paint_of("" if wish.color in ("skin", "") and kind.tip or wish.color == "hair" and not kind.tip else wish.color, "skin"), paint_of(wish.tip, "hair")
    if wish.color in DYES.values():
        own, skin = None, wish.color
    used = {dye: dyes[dye] for dye, no in ((skin or "skin", own), (tip, tint)) if not no and (dye != tip or kind.tip or kind.end)}
    ends = mark(own, tint, skin, tip, sorted(used.items()), wish.much)
    where = f"{'s' if small else ''}{'c' if close else ''}"
    name, sway = f"tl_{form[:5]}_{ends}{where}", f"tw_{form}{mark(wish.much) if wish.much != 1 else ''}{where}"
    said = " ".join(filter(None, (f"Tail, {form}", f"{wish.color} all over" if own else "", f"{wish.tip} tip" if wish.tip else "", {1.0: ""}.get(wish.much, "long" if wish.much > 1 else "small"),
                                  "small folk" if small else "", "under a cloak" if close else "", *(f"{dye.rstrip('12')} {n}" for dye, n in used.items()))))
    if not shelf.has(f"{name}.mdl"):
        if not shelf.has(f"{sway}.mdl"):
            path = bodyforms.path_of(form, size, close)
            thick = [limbs.through(bodyforms.thick_of(form, close), (n + 1) / bodyforms.SEVEN)[0] * size for n in range(bodyforms.SEVEN)]
            joints = [f"tailb{n + 1}" for n in range(bodyforms.SEVEN)]
            body = "pmd0" if small else "pmh0"
            shelf.files[f"{sway}.mdl"] = limbs.kept_file(shelf.folder, (2, form, path, thick, kind.stiff, kind.alive, body, close), lambda: limbs.sway_model(sway, path, joints, "tail", limbs.swung(
                limbs.Gait(body, shelf, "tail"), path, thick, stiff=kind.stiff, alive=kind.alive * (0.4 if close else 1), cloak=close)))
        grown = bodyforms.tail(form, size, tip, tint, own, close, skin)
        shelf.files |= limbs.limb_files(name, grown, "tail", sway, dyes, note_of("tail", form, wish))
    return shelf.row("tailmodel", name, said)


def tails_for_all(shelf, wish, usual, many=8):
    """Tails in so many colors for a people whose players choose the color of their skin, as unlike each other as can be, for no tail takes a color -> [the row of tailmodel.2da for each color of skin].
    usual: the color that most of them have"""
    shades = [modelbox.palette_row(0, n)[140] for n in range(176)]
    chosen = [usual]
    while len(chosen) < many:
        far = lambda n: min(math.dist(shades[n], shades[c]) for c in chosen)
        best = max(range(len(shades)), key=far)
        if far(best) < 12:
            break
        chosen.append(best)
    at, rows = shelf.table("tailmodel").column("LABEL"), {}
    for color in chosen:
        label = made_tail(shelf, wish, False, False, {"skin": color, "hair": 0, "tattoo1": 0, "tattoo2": 0})
        rows[color] = next(n for n, row in enumerate(shelf.table("tailmodel").rows) if row[at] == label)
    return [rows[min(chosen, key=lambda c: math.dist(shades[c], shade))] for shade in shades]


def made_wings(shelf, wish, form, dyes):
    kind = bodyforms.WINGS[form]
    dye, tint = paint_of(wish.color, kind.dye or "hair")
    name = f"wg_{form[:7]}_{mark(tint or (dye, dyes[dye]))}"
    if not shelf.has(f"{name}.mdl"):
        shelf.files |= limbs.recolored(kind.model, name, shelf.get, dye, tint, kind.middle, kind.wide, dyes, note_of("wings", form, wish))
    return shelf.row("wingmodel", name, f"Wings, {form}, {wish.color if tint else f'{dye.rstrip(chr(49) + chr(50))} {dyes[dye]}'}")


def on_a_head(fields, haks=()):
    """What of ours has grown on somebody's head: {"crown"}, {"hair", "beard"}. Their fields tell only its number, its model says the rest"""
    number = int(fields.get("xAppearance_Head") or fields.get("Appearance_Head") or 0)
    letter = NUMBERS.get(int(fields.get("Appearance_Type", -1))) or NUMBERS.get(int(fields.get("Race", 6)))  # a child is a human with the body of a halfling
    if number < 200 or not letter:
        return set()
    try:
        first = modelpack.beginning(terrain.found_file(head_file(f"p{'f' if int(fields.get('Gender', 0)) else 'm'}{letter}0", number), haks)[0])
    except ValueError:
        return set()
    return {hit[1].decode() for hit in NOTE.finditer(first.split(b"\n")[0])} if GROWN_ON.match(first) else set()


def head_file(body, number):
    return f"{body}_head{number:03}.mdl"


def made_head(shelf, wishes, body, base, dyes):
    """-> the number of a head with all of this on it. base: the head it grows on"""
    more, own, bodies = [], False, [f"{body[:3]}{build}" for build in (0, 2)] if body[3:] in ("0", "2") else [body]
    for what in (what for what in ON_TOP if what in wishes):
        wish, form = wishes[what], wishes[what].form or PLAIN[what]
        dye, tint = paint_of(wish.color, ("skin", OWN["bone" if what == "horns" else crownforms.CROWNS[form].metal]))
        own = own or bool(tint) or what == "crown"  # its stones have colors of their own
        more.append((lambda faces, form=form, dye=dye, tint=tint, much=wish.much: bodyforms.horns(form, faces, dye, tint, much)) if what == "horns" else
                    lambda faces, form=form, tint=tint, much=wish.much: crownforms.crown(form, faces, tint, much, races.brow_of(shelf.table("phenotype"), body, base)))
    notes = [note_of(what, wish.form or PLAIN.get(what) or heads.PLAIN.get(what, ""), wish) for what, wish in sorted(wishes.items(), key=lambda one: one[0] not in ON_TOP)]
    key = " & ".join(notes) + (f"|{','.join(map(str, dyes.values()))}" if own else "")
    note = re.compile(rb"# (.+) on (\d+)\r?\n")
    mine = {name: found for name, data in {**shelf.contents, **shelf.also, **shelf.files}.items() if name.startswith(f"{bodies[0]}_head") and name.endswith(".mdl") and (found := note.match(modelpack.beginning(data)))}
    if same := next((name for name, found in mine.items() if found[1].decode() == key and int(found[2]) == base and (shelf.has(f"{name[:-4]}.plt") or shelf.has(f"{name[:-4]}.dds"))), None):
        return int(same[-7:-4])
    if not shelf.get(head_file(bodies[0], base)):
        raise ValueError(f"There is no head {base} for this body")
    if on := GROWN_ON.match(modelpack.beginning(shelf.get(head_file(bodies[0], base)))):  # it has something of ours: the new things grow on the head it had before
        return made_head(shelf, wishes, body, int(on[1]), dyes)
    usual = f"{body[:3]}0"  # the toolset takes a .dds for any body from the file of this one, so nobody else may have that number
    number = next((n for n in range(200, 255) if not any(shelf.get(f"{head_file(b, n)[:-4]}.{ending}") for b in {*bodies, usual} for ending in ("mdl", "dds"))), None)
    if number is None:
        raise ValueError("No number is free for another head of an own shape. Nothing was changed.")
    styles = [(heads.style_of(what, wish), wish.much, 1 if wish.color == "right" else -1) for what, wish in wishes.items() if what in heads.TABLES]
    for one in bodies:
        if data := shelf.get(head_file(one, base)):
            find = shelf.get
            if face := wishes.get("face"):
                data, find = faced(data, shelf, one, face)
            shelf.files |= heads.head_with(data, find, head_file(one, number)[:-4], styles, dyes, f"{key} on {base}", lambda faces: [piece for one in more for piece in one(faces)], [what for what in ("hair", "beard") if what in wishes and wishes[what].color == "flat"])
            if picture := shelf.files.get(f"{head_file(one, number)[:-4]}.dds"):
                shelf.files.setdefault(f"{head_file(usual, number)[:-4]}.dds", picture)
    return number


def faced(data, shelf, body, wish):
    """A head with a face of its own in the place of a head of the game, data -> (its model, find, which knows its picture, too)"""
    name, find, seed = f"{body}_face", shelf.get, int(wish.color or 1)
    paint, shelf.skin = skins.of(shelf, wish.form, body, seed)
    face = facewords.face_of(wish.form, body, seed)
    made = visages.files(face, name, hairforms.Skull(limbs.surface(modeltext.read(data))), paint or skins.own(face))
    return made[f"{name}.mdl"], lambda file: made.get(file) or find(file)


def faces_there(shelf, body, kind=""):
    """The numbers of the faces of their own that this body has already: the next one is somebody else. kind: only those with this word, for a child of an elf is none of a dwarf"""
    heads_ = (data[:2000] for name, data in {**shelf.contents, **shelf.also, **shelf.files}.items() if name.startswith(f"{body}_head") and name.endswith(".mdl"))
    return {int(hit[3]) for first in heads_ for hit in NOTE.finditer(first.split(b"\n")[0]) if hit[1] == b"face" and hit[3].isdigit() and (not kind or kind in hit[2].decode().split())}


# ---- for a person -------------------------------------------------------------------------------------------------------------------
SMALL = {"Dwarf": "d", "Gnome": "g", "Halfling": "a"}
LETTERS = {"Human": "h", "Half-Elf": "h", "Elf": "e", "Half-Orc": "o"} | SMALL
YOUNG = {"m": (10,), "f": (1, 8)}  # as people/faces.py: the heads of the game that a child has where nobody makes one
PLAYMATES, OF_OTHERS = 8, 4  # so many children of a module have a face that nobody else has. Then they begin again, for a body has no more than 55 free numbers. OF_OTHERS: of each other race
RACES = {0: "Dwarf", 1: "Elf", 2: "Gnome", 3: "Halfling", 4: "Half-Elf", 5: "Half-Orc", 6: "Human"}  # of racialtypes.2da
NUMBERS = {0: "d", 1: "e", 2: "g", 3: "a", 4: "h", 5: "o", 6: "h"}  # of appearance.2da
CLOAKED = r"\b(?:cloak|cape|mantle)\b"


def is_child(values, before, wears=()):
    """Whether it is a child: somebody of another race with the body of a halfling. A halfling is one in the clothes of a child, for its body is that of the grown ones. The game's own children are models of one piece"""
    before = before or {}
    race = race_of(values, before)
    small = values["Appearance"] == "Halfling" if values.get("Appearance") else int(before.get("Appearance_Type", -1)) == 3
    return small and race in facewords.CHILD_OF and (race != "Halfling" or any(re.search(r"\bchild['’]s\b", one, re.I) for one in wears))


def race_of(values, before):
    return values.get("Race") or RACES.get(int((before or {}).get("Race", -1)), "")


def concerns(wishes, values, before, wears):
    """Whether dressed() has anything to do: something was wished, its race has it, or it has some from here and gets other colors or clothes"""
    ours = before and (int(before.get("Tail_New") or 0) > 14 or int(before.get("Wings_New") or 0) > 6 or int(before.get("Appearance_Head") or 0) >= 200)
    return bool(wishes or not before and is_child(values, before, wears) or values.get("Tail") == "Devil" or values.get("Wings") == "Demon" or ours and (wears or any(name.startswith(("Skin", "Hair", "Tattoo")) for name in values)))


def dressed(wishes, values, before, wears, shelf, unused=(), base=None):
    """What somebody gets -> ({"Tail": label, "Wings": label, "Head": number}, [what to say]). wishes: of taken_out; values: as edit_blueprint takes them, with the game's names for what is usual
    for its race; before: the fields of who is there already, or None; wears: phrases; unused: words that nothing of the game fulfills; base: the fields of the monster that somebody new begins as"""
    out, told, before = {}, [], before or {}
    letter = LETTERS.get(values.get("Appearance")) or NUMBERS.get(int((before or base or {}).get("Appearance_Type", 6)), "")
    if paint := wishes.get("paint"):
        out["Tattoo"] = paint.color or values.get("Tattoo") or ("" if before else "dark blue")
        values, out = values | {name: color for name, color in out.items() if color}, {name: color for name, color in out.items() if color}
    dyes, female = dyes_of(values, before), str(values.get("Gender") or ("Female" if int(before.get("Gender", 0) or 0) == 1 else "Male")) == "Female"
    build = next((int(n) for n in (values.get("Phenotype"), before.get("Phenotype")) if str(n or "").isdigit() and int(n) >= races.FIRST), 0)
    body = f"p{'f' if female else 'm'}{letter}{build}"
    said = {what: wish for what, wish in wishes.items() if what in HEAD}
    if before:
        had = made_before(before, shelf, body)
        if "face" in had and "face" in wishes and wishes["face"].color in ("", had["face"].color):  # with another number it is somebody else, and nothing of the old words counts
            words, same = facewords.joined(had["face"].form, wishes["face"].form)
            wishes = wishes | {"face": Wish(words, had["face"].color if same else "")}
        wishes = {what: wish for what, wish in had.items() if (said or "Head" not in values if what in HEAD else what.title() not in values)} | wishes
    if not letter:
        return out, ["it has a body in one piece, on which no tail, wings or horns can be put"] if wishes else []
    small, close = letter in SMALL.values(), any(re.search(CLOAKED, w, re.I) for w in wears) or any(getattr(i, "struct_id", 0) == 64 for i in before.get("Equip_ItemList", []))
    tail, wings = wishes.get("tail"), wishes.get("wings")
    if tail and not tail.games or not tail and values.get("Tail") == "Devil":
        wish = tail or Wish()
        form = wish.form or PLAIN["tail"]
        kind = bodyforms.TAILS[form]
        out["Tail"] = made_tail(shelf, wish, small, close, dyes)
        colored = f"{wish.color} all over" if wish.color and wish.color not in DYES.values() else f"in the color of its {({'hair': 'hair', 'tattoo1': 'tattoos'}.get(wish.color) or ('skin' if kind.tip else 'hair'))}"
        sits = {"spade": "spade", "forked": "points", "spiked": "spikes", "ridged": "ridge"}.get(form)
        told.append(f"its tail is {kind.title}, {colored}" + (f", the {sits} {'in the color of its ' + {'hair': 'hair', 'tattoo1': 'tattoos', 'skin': 'skin'}[wish.tip or 'hair'] if not wish.tip or wish.tip in DYES.values() else wish.tip}"
                                                                 if sits else "") + (", hanging close under the cloak" if close else ""))
        if not tail:
            told.append(f"other tails: {', '.join(name for name in bodyforms.TAILS if name != form)}, or \"the game's devil tail\", which is brown on everybody")
    usual = {form.label: name for name, form in bodyforms.WINGS.items()}
    if (wings and not wings.games or not wings and values.get("Wings") == "Demon"):
        wish = wings or Wish()
        form = wish.form or usual.get(str(values.get("Wings", "")).partition(",")[0], "dragon" if str(values.get("Wings", "")).startswith("Dragon") else "demon")
        kind = bodyforms.WINGS[form]
        if not wish.color and (not kind.dye or str(values.get("Wings", "")).startswith("Dragon Wing,")) or form == "angel" and wish.color == "white":
            out["Wings"] = values["Wings"] if str(values.get("Wings", "")).startswith("Dragon Wing,") and form == "dragon" else kind.label  # the game has just that
        else:
            out["Wings"] = made_wings(shelf, wish, form, dyes)
            told.append(f"it has {kind.title}, " + (wish.color if wish.color and wish.color not in DYES.values() else f"in the color of its {({'hair': 'hair', 'tattoo1': 'tattoos'}.get(wish.color) or 'skin')}"))
    if head := grown_head(said, wishes, values, before, unused, shelf, body, dyes, told, wears):
        out["Head"] = head
    return out, told


def playmates(wishes, values, many, title, wears, shelf, unused=()):
    """Faces for the others of a group of children, for each of them would have the same one: people.another gives them out. many: how many they are, title: "Girl", or "Child" where they are boys and girls"""
    kind = facewords.CHILD_OF.get(race_of(values, None), "child")
    girls, both = str(values.get("Gender")) == "Female", not re.search(r"\b(?:\w*(?:girl|boy)|sons?|\w*daughters?|\w*sons)\b", title, re.I)
    for n in range(1, min(many, 5 if both else 4)):
        with contextlib.suppress(ValueError):  # no number is free for one more head
            if len(faces_there(shelf, "pfa0" if girls ^ (both and n % 2) else "pma0", kind)) >= (PLAYMATES if kind == "child" else OF_OTHERS) and set(wishes) <= {"said"}:
                continue
            dressed(wishes, values | {"Head": 0, "Gender": "Female" if girls ^ (both and n % 2) else "Male"}, None, wears, shelf, unused)


def grown_head(said, wishes, values, before, unused, shelf, body, dyes, told, wears=()):
    """The number of a new head for somebody, or None if one of the game does. said: what the sentence wishes for the head, wishes: with what grew on it before"""
    grown = {what: wish for what, wish in wishes.items() if what in HEAD and not wish.games and wish.form != "none" and not (what == "ears" and wish.form == "pointed" and body[2] == "e")}
    now, chosen = head_of(before), int(values.get("Head") or 0)
    child = is_child(values, before, wears) and body[3:] == "0" and (before or grown or chosen in (0, *YOUNG[body[1]]))  # who asks for a head by its number gets that one
    if child:  # the faces of halflings are those of grown people
        kind = facewords.CHILD_OF[race_of(values, before)]
        face, there = grown.get("face") or Wish(), sorted(faces_there(shelf, body, kind))
        again = str(there[zlib.crc32(repr(sorted(values.items())).encode()) % len(there)]) if len(there) >= (PLAYMATES if kind == "child" else OF_OTHERS) and not face.form and not before else face.color
        grown["face"] = face._replace(form=" ".join([kind, *(one for one in dict.fromkeys(face.form.split()) if not one.startswith("child"))]), color=again)
    if body[3:] not in ("0", "2") and (none := [what for what in grown if what not in ON_TOP]):  # those are made for the faces of humans
        told.append(f"its head is not a human's: {' and '.join(none)} can't be put on it")
        grown = {what: wish for what, wish in grown.items() if what in ON_TOP}
    own = GROWN_ON.match(modelpack.beginning(shelf.get(head_file(body, now))))  # a face with every measure of its own has a long first line
    if face := grown.get("face"):
        if not face.color:
            grown["face"] = face = face._replace(color=str(facewords.number_for(face.form, body, faces_there(shelf, body))))
        if not own or child and chosen and "hair" not in wishes:  # the head from before had its hair on it, and this one has none
            grown |= {} if "hair" in wishes else {"hair": Wish(facewords.hair_for(body, int(face.color), kind if child else ""))}
            grown |= {"beard": Wish("full")} if body[1:3] == "md" and "beard" not in wishes else {}
    grounded = lambda wishes, chosen: visages.LIKE[body[:3]] if "face" in wishes else (chosen or (1,))[0] if body[3:] not in ("0", "2") else heads.ground(body, wishes, chosen, sum(dyes.values()), "hair" in said and said["hair"].form == "none")
    if own:
        if not grown:
            return int(own[1]) if said and not chosen else None
        base = grounded(grown, (int(own[1]),))
    elif not grown:
        return None
    elif before and (grounded(grown, (now,)) == now or not said):
        base = now
    else:
        lacks = {what: wish for what, wish in heads.lacking({k: w for k, w in grown.items() if k in heads.TABLES}, unused).items()} | {k: w for k, w in grown.items() if k not in heads.TABLES}
        if not lacks:
            return None
        base = grounded(lacks, (chosen or 1,))
        if base == chosen and "face" not in grown:
            grown = lacks  # it has the rest already
        else:
            if body[1:3] == "md" and "beard" not in wishes and not before:
                grown["beard"] = heads.Wish("full")
            base = grounded(grown, (chosen,) if child else ())  # a child keeps its young face
        if before and base != now and "face" not in grown:
            told.append("it has another face now, for new hair can't grow on the head it had" if "hair" in grown else "it has another face now, for a new beard can't grow on the head it had")
    number = made_head(shelf, grown, body, base, dyes)
    pieces = [facewords.told_of(face.form) + (f", {shelf.skin}" if shelf.skin else "")] if face else []
    pieces += [heads.told_of(what, wish) for what, wish in grown.items() if what in heads.TABLES]
    if horns := grown.get("horns"):
        color = horns.color if horns.color and horns.color not in DYES.values() else "of bone" if not horns.color else "in the color of its " + {"tattoo1": "tattoos"}.get(horns.color, horns.color)
        pieces.append(f"{bodyforms.HORNS[horns.form or PLAIN['horns']].title}, {color}")
    if top := grown.get("crown"):
        kind = crownforms.CROWNS[top.form or PLAIN["crown"]]
        color = top.color if top.color and top.color not in DYES.values() else ""
        pieces.append(kind.title.replace(" of ", f" of {color} ").replace("  ", " ") if kind.metal == "leaf" else f"{kind.title} of {color or kind.metal}".replace("golden", "gold"))
    told.append(f"it has {' and '.join(filter(None, (', '.join(pieces[:-1]), pieces[-1])))}, which made the new head {number}")
    return number


def given_to(sentence, names):
    """"give the guard a spiked tail" -> ("Guard", "a spiked tail"), or None. names: of the creatures that are there"""
    if not (hit := re.match(r"\s*(?:please\s+)?(?:give|put(?: on)?|grow|let)\s+(.+)$", sentence, re.I)):
        return None
    rest = hit[1]
    for name in sorted(names, key=len, reverse=True):
        if name and (found := re.match(rf"(?:the\s+)?{re.escape(name)}\s+(?:have\s+|get\s+|grow\s+)?(?=\S)", rest, re.I)):
            left = rest[found.end():]
            _, wishes = taken_out(left.lower())
            if wishes or heads.heard(left, SIZES, wanted_color) or re.search(r"\b(?:tail|wings|horns)\b", left, re.I):
                return name, left
    return None
