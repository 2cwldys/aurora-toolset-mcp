"""A model of one's own for every place on the body: what Blender gets to begin with, and what comes back from there. begun() writes a .glb with the thing as it is now, the body around it, how far it may go, and a sample of
each material that takes a color of the wearer. A sentence names what comes back, "boots from NAME.glb": kept_in() looks it over and keeps it, and from then on it is a form like those of armorforms.py. So it comes in
other colors, fits every body, has its picture in the inventory, and a later change goes on from there. How such a thing sits stands in slots.SHAPES"""
import functools
import hashlib
import json
import math
import re
from pathlib import Path
from typing import NamedTuple

from PIL import Image

import allowed
import armorforms as forms
import armory
import colors
import doll
import dyelayers
import fingers
import gameplay
import glb
import grips
import hakbox
import modelbox
import palette
import shells
import slots
import wardrobe
from module_check import load_gff
from relief import DYE, Relief
from shelf import bench
from slots import SHAPES, SIDED

HELP = re.compile(rf"(?:body_(?:head|{'|'.join(modelbox.BODY)})|limit_[\w ]+|color_[\w ]+)(?:\.\d+)?", re.I)  # what only helps while one models: it is left out on the way back
LAYERS = ("metal1", "metal2", "cloth1", "cloth2", "leather1", "leather2")
MANY = 1500, 4000  # triangles of one piece: more than the first is told, more than the second is made less
SHEET = 3000, 5000  # the same for a cloak, which has two sides and hangs in folds
THROUGH = {"": 0.25, "neck": 0.6, "cloak": 0.01}  # so much of what one sees of a piece may be covered by the body beside it: a gorget stands in the torso, and an arm that comes out of a cloak is always wrong
LAID = grips.LAID
GAP = 0.02  # m: so much of the naked body may be missing at the end of a piece before one sees through
NAMES = {"helm": "helmet", "sho": "sho", "pauldron": "sho", "bicep": "bicep", "upperarm": "bicep", "fore": "fore", "bracer": "fore", "hand": "hand", "glove": "hand", "leg": "leg", "thigh": "leg", "shin": "shin", "greave": "shin",
         "foot": "foot", "feet": "foot", "chest": "chest", "torso": "chest", "neck": "neck", "belt": "belt", "pelvis": "pelvis", "hip": "pelvis"}  # how the name of an object begins: the piece it is


def folder():
    return bench.data / "for_blender"


def store():
    """Where the models are that something was made from: a later change begins with them"""
    return folder() / "kept"


# ---- a piece on the figure, and at its joint ------------------------------------------------------------------------------------------------------------
def full_name(piece, side="r"):
    """Its name in modelbox.BODY"""
    return f"{piece}{side}" if piece in SIDED else piece


def joint_of(piece, side="r", body="pmh0"):
    if piece in slots.HELD:  # a cloak hangs on the whole body, and a shield is modeled at its own origin
        return 0.0, 0.0, 0.0
    return modelbox.joints(body)["head_g" if piece == "helmet" else modelbox.BODY[full_name(piece, side)][0]]


def in_place(part, piece, side="r", body="pmh0"):
    """A piece from its joint's own directions onto the figure, as Blender shows it"""
    joint = joint_of(piece, side, body)
    return part.moved(lambda q: modelbox.FACING(tuple(a + b for a, b in zip(q, joint))), modelbox.FACING)


def at_joint(part, piece, side="r", body="pmh0"):
    """The way back"""
    joint = joint_of(piece, side, body)
    return part.moved(lambda q: tuple(a - b for a, b in zip(modelbox.FACING(q), joint)), modelbox.FACING)


@functools.lru_cache(64)
def naked_of(piece, side="r"):
    return [p for p in modelbox.figure() if p.name == ("body_head" if piece == "helmet" else f"body_{full_name(piece, side)}")]


def around(piece):
    """The naked body where the thing sits: shoulders lie over the upper arm. For a cloak it is the usual cloth"""
    return [cloth()] if piece == "cloak" else naked_of("bicep" if piece == "sho" else piece)


# ---- the pictures of a start: gray, and which color of the wearer goes where ----------------------------------------------------------------------------
def sheet_kept(light, numbers, clear=None):
    """Keeps a gray picture and its numbers. Blender shows it dyed, and what comes back gets this one again -> its name"""
    page = Image.merge("RGBA", (light.convert("L"), numbers, Image.new("L", light.size), clear or Image.new("L", light.size, 255)))
    name = hashlib.sha256(page.tobytes()).hexdigest()[:8]
    store().mkdir(parents=True, exist_ok=True)
    if not (path := store() / f"sheet_{name}.png").is_file():
        page.save(path)
    return name


def sheet_of(material):
    """The name of its kept picture, "" if it has none"""
    return hit[1] if (hit := re.match(r"as_before_([0-9a-f]{8})", material.name.lower())) else ""


def sheet_read(name):
    try:
        return Image.open(store() / f"sheet_{name}.png")
    except OSError:
        raise ValueError(f"The picture as_before_{name} belongs to a start that was made on another computer, or is gone. Ask for a new start, or give those surfaces another material. Nothing was made") from None


def as_before(whole, dyes=None):
    """The part with its picture in color, under a name that leads back to the gray one. dyes None: it stays gray"""
    picture, numbers = whole.material.picture, whole.material.numbers
    name = sheet_kept(picture, numbers, picture.getchannel("A") if picture.mode == "RGBA" else None)
    new = whole.like(whole.spots, whole.normals, whole.laid, whole.faces, None, glb.Material(f"as_before_{name}", (1, 1, 1, 1), modelbox.dyed(picture, numbers, dyes) if dyes else picture, False))
    new.name = whole.name
    return new


# ---- what helps while one models --------------------------------------------------------------------------------------------------------------------------
def brick(low, high, look, name):
    spots, normals, faces = [], [], []
    for axis in range(3):
        for end in (0, 1):
            a, b = (axis + 1) % 3, (axis + 2) % 3
            first, corners = len(spots), ((0, 0), (1, 0), (1, 1), (0, 1))
            for i, k in corners if end else corners[::-1]:
                spot = [0.0] * 3
                spot[axis], spot[a], spot[b] = (low, high)[end][axis], (low, high)[i][a], (low, high)[k][b]
                spots.append(tuple(spot))
                normals.append(tuple((2 * end - 1) * float(n == axis) for n in range(3)))
            faces += [(first, first + 1, first + 2), (first, first + 2, first + 3)]
    return glb.Part(look, spots, normals, [(0.5, 0.5)] * len(spots), faces, name)


def box_of(low, high, name, thick=0.0025):
    """The edges of a box as thin bars, to see how far something may go"""
    look, out = glb.Material("limit", (0.95, 0.45, 0.1, 1), None, True), []
    for axis in range(3):
        a, b = (axis + 1) % 3, (axis + 2) % 3
        for u in (low[a], high[a]):
            for v in (low[b], high[b]):
                start, end = [0.0] * 3, [0.0] * 3
                start[axis], end[axis], start[a], end[a], start[b], end[b] = low[axis], high[axis], u - thick, u + thick, v - thick, v + thick
                out.append(brick(start, end, look, name))
    return out


def linear(rgb):
    return tuple((v / 255 / 12.92) if v <= 10 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in rgb)


def looks_so(layer, number):
    """(red, green, blue) of a color of the chart, as one sees it on somebody"""
    return colors.seen(dyelayers.spoken(layer))[number]


def samples(dyes, at):
    """A small cube for each material that takes a color of the wearer, in the color that it has now. The number stands in its name, for two of the chart may look the same"""
    out = []
    for n, layer in enumerate(LAYERS):
        low, number = (at[0] + 0.09 * n, at[1], at[2]), dyes.get(layer, 0)
        out.append(brick(low, tuple(v + 0.06 for v in low), glb.Material(layer, (*linear(looks_so(layer, number)), 1), None, False), f"color_{layer}_{number}"))
    return out


def ready_ones(at):
    """The same for a weapon: materials by their names"""
    return [brick(low := (at[0] + 0.09 * n, at[1], at[2]), tuple(v + 0.06 for v in low), glb.Material(name, (*rgb, 1), None, "light" in name), f"color_{name}") for n, (name, rgb) in enumerate(grips.READY.items())]


def limits(job, kind=""):
    """((x, y, z), (x, y, z)): how far the thing usually goes, from the naked body it lies around. kind: of slots.SHIELDS"""
    shape = SHAPES[job]
    if job == "weapon":
        return grips.limits(kind)
    if job == "shield":
        wide, high = slots.SHIELDS[kind or "large shield"]
        return (-wide / 2, -0.24, -high / 2), (wide / 2, 0.06, high / 2)
    low, high = glb.box([p for piece in shape.parts[:1 if job == "gloves" else None] for p in around(piece)])
    side, deep, down, up = shape.far
    low, high = [low[0] - side, low[1] - deep, low[2] - down], [high[0] + side, high[1] + deep, high[2] + up]
    if shape.parts[0] in SIDED:  # not over to the other leg, and not to the neck
        high[0] = min(high[0], -0.004 if shape.parts[0] in ("leg", "shin", "foot") else -0.09)
    return tuple(low), tuple(high)


# ---- what somebody asks for --------------------------------------------------------------------------------------------------------------------------
BEGIN = r"^(?:an? |the |some |my |one )?(?:start|starts|template|base|guide|beginning|model|scene)s? (?:for|of|to make|to model) "
NEW = r"^(?:(?:an?|the|some|my|his|her|their|its|new|own|another|plain|empty|pair of|set of) )+"


def job_for(words):
    """Which of slots.SHAPES words such as "a pair of clawed gauntlets" are about, "armor" for a whole suit, the place itself for what has no model of this kind, "" for something else"""
    words = re.sub(NEW, "", words.strip(), flags=re.I)
    place, pieces = slots.meant(words)
    if place == "arms" and pieces == ("forearms",):
        return "bracers"
    if job := slots.OF_THINGS.get(place):
        return job
    if place in ("right hand", "") and grips.base_of(words):
        return "weapon"
    if place == "left hand" and re.search(r"(?:shield|buckler)s?$", re.split(r"[,;]|\b(?:with|in|of|that|which|made)\b", words)[0].strip(), re.I):
        return "shield"
    if place == "chest":
        return next((slots.OF_PIECES[one] for one in pieces), "robe" if re.search(r"\b(?:robe|gown|dress|coat)s?$", words, re.I) else "armor")
    return place


class Wish(NamedTuple):
    job: str      # of slots.SHAPES, or "armor", or the place of what has no such model
    who: str      # whose it is: somebody, or the name of the thing itself, "" for nobody
    new: bool     # whether they need not have one yet
    words: str = ""  # what it is, "black boots with spurs"
    whole: str = ""  # the same if nobody is called as `who` says: "belt of skulls"


def asked(words):
    """-> Wish: "the helmet of Sir Aldric" is ("helmet", "Sir Aldric", False), "a start for new boots" ("boots", "", True). None if it is about no thing that somebody wears"""
    low = re.sub(BEGIN, "", " ".join(str(words).split()).strip(" .!?\"'"), flags=re.I)
    new = bool(re.match(r"(?:an?|some|new|another|plain|empty|other)\b|.*?\bnew\b", low, re.I))
    if hit := re.fullmatch(r"(?:what|all(?: that)?|everything(?: that)?) (?P<who>.+?) (?:wears|has on|is wearing)", low, re.I):
        return Wish("armor", hit["who"], False)
    plain_ = lambda text: re.sub(NEW, "", text, flags=re.I)
    for form in (r"(?P<thing>.+?) (?:of|from|worn by|on|for) (?P<who>.+)", r"(?P<thing>.+?) (?:that|which) (?P<who>.+?) (?:wears?|has|carries|holds)(?: on)?", r"(?P<who>.+?)(?:'s|(?<=s)') (?P<thing>.+)"):
        if (hit := re.fullmatch(form, low, re.I)) and (job := job_for(hit["thing"])):
            return Wish(job, re.sub(r"^(?:the|an?) ", "", hit["who"], flags=re.I), new, plain_(hit["thing"]), plain_(low))
    if re.fullmatch(r"(?:[\w-]+ )*?chests?", low, re.I):  # without anybody who wears it, that is one for treasure
        return None
    job = job_for(low)
    return Wish(job, "", True, plain_(low), plain_(low)) if job else None


def called(words, on):
    """The same for the name of a thing of this module: "the Ranger Boots", "a start for the Belt of the Skull". None if nothing is called so"""
    name = re.sub(r"^(?:the|my|his|her|their|its) ", "", re.sub(BEGIN, "", " ".join(str(words).split()).strip(" .!?\"'"), flags=re.I), flags=re.I)
    for file, data in on.own.items():
        if name and file.endswith(".uti") and name.lower().encode("utf-8") in data.lower() and palette.spoken((fields := load_gff(data)[0]).get("LocalizedName")).lower() == name.lower():
            label, _, places = wardrobe.kind_of(fields, on.haks)
            place = next(iter(places), "")
            job = "shield" if shield_kind(fields, on) else "armor" if "ArmorPart_Torso" in fields else "bracers" if re.search("bracer", label, re.I) else slots.OF_THINGS.get(place, place)
            return Wish(job, name, False) if job in SHAPES or job == "armor" or job in slots.UNMADE else None
    return None


def finder(on):
    """What modelbox.of_game asks for files that go before those of the game"""
    class Files:
        get = staticmethod(on.pictures.find)
    return Files


def pieces_of(job):
    """The pieces that a start for it has. The forearm belongs to gloves only once somebody models a cuff for it"""
    return [*forms.PIECES, "sho"] if job == "armor" else SHAPES[job].parts[:1 if job == "gloves" else None]


def worn_now(job, who, on, new=False):
    """-> (the fields of the thing or None, those of the armor or None, what it is called), None if nobody and nothing has that name. who: somebody of the module, or the name of a thing. new: they need not have one yet"""
    for _, person in gameplay.people(who, on.own):
        things = wardrobe.worn_by(person, on.item)[0]
        place = next((place for place, one in slots.OF_THINGS.items() if one == job), {"bracers": "arms", "cloak": "cloak", "shield": "left hand", "weapon": "right hand"}.get(job, "chest"))
        thing, armor = (things.get(wardrobe.SLOTS[one][1]) for one in (place, "chest"))
        thing = None if job == "shield" and thing and not shield_kind(thing, on) else thing  # a torch is none
        if not new and not thing and (job in ("helmet", "armor", *slots.HELD) or not armor):
            raise ValueError(f"{who} has nothing there. \"a start for a new {job}\" begins with a plain one")
        return thing, armor, f"{who}'s {job}"
    for file, data in on.own.items():
        if file.endswith(".uti") and palette.spoken((fields := load_gff(data)[0]).get("LocalizedName")).lower() == who.lower():
            return fields, fields if "ArmorPart_Torso" in fields else None, who
    return None


def of_armor(armor, piece, on, side="r"):
    """[Part] of a piece of somebody's armor on the figure, as the game keeps it, and its dyes"""
    field = modelbox.BODY[full_name(piece, side)][2]
    dyes = dyes_of(armor) | doll.own_dyes(armor, field)
    number = doll.number_in(armor, f"ArmorPart_{field}")
    some = modelbox.of_game(f"pmh0_{full_name(piece, side)}{number:03}", finder(on)) if number else []
    return [in_place(p.moved(modelbox.FACING, modelbox.FACING), piece, side) for p in some], dyes


def dyes_of(thing):
    return {layer: doll.number_in(thing, f"{layer[:-1].title()}{layer[-1]}Color") for layer in LAYERS}


def plain(job, words="", kind=""):
    """({(piece, side): [Part] on the figure}, dyes, whether the words say a color): one of our own to begin with. As far as the forms that need no Blender know what is said of it it has that already, "black boots with
    spurs". kind: of slots.SHIELDS"""
    import mantles  # which needs this file, as the next one does
    import outfits
    if job == "weapon":
        return {("weapon", ""): grips.usual(kind)}, {}, True
    if job == "cloak":
        order = mantles.understood(words or "cloak")
        return {("cloak", ""): [cloth(order.cape)]}, mantles.numbers_of(order), bool(order.dyes)
    if job == "helmet":
        order = armory.understood(words, piece="helmet")
        form = order.helm if any(re.search(rf"\b(?:{one.words})\b", words, re.I) for one in forms.HELMS.values()) else "great"
        return {("helmet", ""): [in_place(shells.packed(forms.helmet(order.look, form, order.helm_more))[0], "helmet")]}, armory.numbers_of(order), bool(order.main or order.dyes)
    if job in ("boots", "gloves", "bracers", "belt"):
        order = outfits.order_of(f"{outfits.OUTFIT}; {words or job}")
        want = next((one for one in order.things if one.what == job), None)
        return shaped(order, job), armory.numbers_of(outfits.alone(order, want) if want else order), bool(want and (want.color or want.trim))
    order = armory.understood(re.sub(r"\b(?:(?:small|large|tower|round|kite) )?(?:shield|buckler)s?\b", "plate", words, flags=re.I) if job == "shield" else words, like="leather" if job in ("feet", "shins") else "plate")
    return {("shield", ""): [board(kind or "large shield")]} if job == "shield" else shaped(order, job), armory.numbers_of(order), bool(order.main or order.dyes)


def shaped(order, job):
    """{(piece, side): [Part] on the figure} as armorforms.py makes it"""
    import outfits  # which needs this file
    made = forms.suit(shells.Body("pmh0"), outfits.on_body(order) if order.things else order.look, pieces_of(job))
    return {(piece, "r" if piece in SIDED else ""): [in_place(made[full_name(piece)][0], piece)] for piece in pieces_of(job)}


@functools.lru_cache(4)
def cloth(cape=None):
    """A cloak from words around the man, the usual one if nothing is said"""
    import capes  # which needs this file
    whole = capes.built("pmh0", cape or capes.Cape())
    part = whole.like(list(whole.spots), list(whole.normals), list(whole.laid), list(whole.faces))
    part.links = None
    return in_place(part, "cloak")


def board(kind):
    """A plain shield: round, or with a point below, or tall. A rim around it, and wood behind"""
    (wide, high), rows = slots.SHIELDS[kind], []
    power, dome = {"small shield": (2, 0.07), "large shield": (3.4, 0.06), "tower shield": (6, 0.05)}[kind]
    around = []
    for n in range(28):
        s, c = math.sin(2 * math.pi * n / 28), math.cos(2 * math.pi * n / 28)
        far = (abs(s) ** power + abs(c) ** power) ** (-1 / power)
        x, z = wide / 2 * far * s, high / 2 * far * c
        around.append((x * (1 - 0.97 * (-2 * z / high) ** 2.2) if kind == "large shield" and z < 0 else x, z))
    y = lambda x, share: 0.085 + dome * (1 - share * share) + (0.07 * (1 - (2 * x / wide) ** 2) if kind == "tower shield" else 0.0)  # its outside looks to +y, as people of the game do
    ring = lambda share, out: [(x * share, y(x * share, share) + out, z * share) for x, z in around]
    front, back = shells.Grid([ring(share, 0.0) for share in (1.0, 0.8, 0.5, 0.2, 0.01)]), shells.Grid([ring(share, -0.014) for share in (0.01, 0.4, 0.8, 1.0)])
    rim = shells.Grid([[(x * (1 + much), y(x, 1.0) + deep, z * (1 + much)) for x, z in around] for much, deep in ((-0.05, 0.013), (0.0, 0.018), (0.02, 0.0), (0.0, -0.022), (-0.05, -0.018))])
    out = []
    for n, (grid, layer, cover) in enumerate(((front, "metal1", "plate"), (back, "leather1", "leather"), (rim, "metal2", "plate"))):
        relief = Relief(256 if not n else 128, (128, 64, 16)[n], grid.real, layer, forms.COVERS[cover].tone, forms.COVERS[cover].gloss, n + 2)
        forms.COVERS[cover].paint(relief, relief.band(0, 1))
        out.append((grid, relief, None))
    return in_place(shells.packed(out)[0], "shield")


def shield_kind(thing, on):
    """Of slots.SHIELDS, "" if a thing is none"""
    label = str(wardrobe.base_items(on.haks).get(int(thing.get("BaseItem", -1)), {}).get("label") or "").lower()
    return next((kind for kind in slots.SHIELDS if kind.replace(" ", "") == label), "")


def suit_kind(armor, wish, on):
    """Of armorforms.KINDS: what the words say, or what somebody wears. The game knows it only as a number of armor class"""
    if wish.new or not armor:
        return armory.understood(wish.whole, like="plate").look.kind
    if known := armory.known_as("", armor):
        return armory.order_of(known.said, known.piece).look.kind
    table, number = hakbox.read_table("parts_chest", on.haks)[0], doll.number_in(armor, "ArmorPart_Torso")
    protects = float(table.rows[number][table.column("ACBONUS")] or 0) if number < len(table.rows) else 0
    return min(("plate", "half plate", "banded", "chain", "scale", "studded", "leather", "padded", "cloth"), key=lambda kind: abs(forms.KINDS[kind].ac - protects))


def kind_said(said, name, piece):
    """The base item of a shield or a weapon: what its sentence calls it, for a shield else what its model is as large as"""
    if piece == "weapon":
        return next(filter(None, (grips.base_of(without(text)[0]) for text in reversed(said))), "longsword")
    low, high = glb.box([p for some in pieces_in(name).values() for p in some])
    return next(filter(None, map(slots.shield_in, reversed(said))), "") or min(slots.SHIELDS, key=lambda kind: abs(slots.SHIELDS[kind][1] - high[2] + low[2]))


def model_in(thing, job):
    """The kept model that a thing of ours was made from, "" if it was made from words alone"""
    if job == "cloak":
        import mantles  # which needs this file
        said = next((one.said for one in mantles.those_of({"cloak.uti": thing["Comment"].encode()}, lambda _: thing)), ()) if thing and thing.get("Comment") else ()
        name = mantles.order_of(said).cape.model if said else ""
        return name if name and (store() / name).is_file() else ""
    known = armory.known_as("", thing) if thing else None
    look = armory.order_of(known.said, known.piece) if known else None
    if not look:
        return ""
    import outfits  # which needs this file
    want = outfits.want_of(look, known.piece)
    models = [want.model] if want and want.model else [look.look.models.get(piece, "") for piece in pieces_of(job)]
    return next((name for name in models if name and (store() / name).is_file()), "")


def dyes_now(job, thing, armor, piece):
    """The colors that a thing of ours has now: "black instead" was told to the item, and its model still has those from Blender"""
    if job in ("helmet", "cloak", "armor") or armor and job != "shield":
        worn = thing if job in ("helmet", "cloak") else armor
        return dyes_of(worn) | (doll.own_dyes(worn, modelbox.BODY[full_name(piece)][2]) if full_name(piece) in modelbox.BODY else {})
    import outfits  # which needs this file
    known = armory.known_as("", thing)
    order = armory.order_of(known.said, known.piece)
    return armory.numbers_of(outfits.alone(order, want) if (want := outfits.want_of(order, known.piece)) else order)


def tinted(part, dyes):
    """A part of a kept model in these colors"""
    material = part.material
    if name := sheet_of(material):
        light, numbers, _, clear = sheet_read(name).split()
        look = material.like(modelbox.dyed(Image.merge("RGBA", (light, light, light, clear)), numbers, dyes))
    elif material.picture is None and (hit := cover_of(material)) and hit[0] in dyes:
        look = material.like(None, (*linear(looks_so(hit[0], dyes[hit[0]])), 1.0))
    else:
        return part
    return part.like(part.spots, part.normals, part.laid, part.faces, None, look)


def now_there(job, thing, armor, on, title):
    """The same of what somebody has on, or of a thing"""
    if name := model_in(thing, job) or model_in(armor, job):  # as it came from Blender, with the names of its materials
        some = {key: some for key, some in pieces_in(name).items() if key[0] in pieces_of(job) or key[0] == "fore" and job == "gloves"}
        dyes = {piece: {} if job == "weapon" else dyes_now(job, thing, armor, piece) for piece, _ in some}
        return {key: [tinted(part, dyes[key[0]]) for part in parts] for key, parts in some.items()}, next(iter(dyes.values()))
    known = armory.known_as("", thing) if thing and not armor and job in slots.OF_THINGS.values() and job != "helmet" else None
    if known:  # made from words, and nobody wears it
        return shaped(armory.order_of(known.said, known.piece), job), dyes_now(job, thing, None, pieces_of(job)[0])
    if job == "cloak":
        row = on.row("cloakmodel", doll.number_in(thing, "ModelPart1"))
        some, paint = modelbox.of_game(f"pmh0_cloak_{int(row.get('MODEL') or 0):03}", finder(on)), on.pictures.find(f"cloak_{int(row.get('TEXTURE') or 0):03}.plt")
        if not some:
            raise ValueError(f"{title} has no model")
        for part in some if paint else ():
            part.material.picture, part.material.numbers = modelbox.painted("cloak", paint)
        return {("cloak", ""): some}, dyes_of(thing)
    if job in ("shield", "weapon"):  # in its file it lies as the arm carries it
        if not (some := grips.upright(thing, on.haks, finder(on))):
            raise ValueError(f"{title} has no model")
        return {(job, ""): some}, plain("shield")[1] if job == "shield" else {}  # its fields for colors mean nothing
    if job == "helmet":
        if not (some := modelbox.of_game(f"helm_{doll.number_in(thing, 'ModelPart1'):03}", finder(on))):
            raise ValueError(f"{title} has no model")
        return {("helmet", ""): [in_place(p.moved(modelbox.FACING, modelbox.FACING), "helmet") for p in some]}, dyes_of(thing)
    if not armor:
        raise ValueError(f"{title} is only a picture in the inventory, and what one sees of it belongs to the clothes. \"a start for new {job}\" begins with something plain")
    out, dyes = {}, {}
    for piece in pieces_of(job):
        some, theirs = of_armor(armor, piece, on)
        if some:
            out[piece, "r" if piece in SIDED else ""] = some
            dyes = dyes or theirs
    if not out:
        raise ValueError(f"One sees nothing of {title}: they are bare there. \"a start for a new {job}\" begins with a plain one")
    return out, dyes


# ---- the file for Blender ----------------------------------------------------------------------------------------------------------------------------
def begun(words, on):
    """modelbox.STARTS"""
    if not (wish := called(words, on) or asked(words)):
        return None
    job, who, new = wish[:3]
    if job in slots.UNMADE:
        raise ValueError(slots.UNMADE[job])
    if not (whose := worn_now(job, who, on, new) if who else None) and who and not new:
        raise ValueError(f"Nobody and nothing in this module is called {who!r}. inspect_module names all")
    thing, armor, title = whose or (None, None, "")  # "a belt of skulls" is the belt of nobody
    kind = (shield_kind(thing, on) if thing and not new else slots.shield_in(words)) or "large shield" if job == "shield" else suit_kind(armor, wish, on) if job == "armor" else ""
    if job == "weapon":
        kind = str(wardrobe.kind_of(thing, on.haks)[0]).lower() if thing and not new else grips.base_of(wish.words if whose else wish.whole)
    what = re.sub(r"^(?:plain|simple|empty) ", "", (wish.words if whose else wish.whole).lower())
    title = title or (what if len(what.split()) > len((kind or job).split()) else f"plain {kind or job}")
    if new:
        things, dyes, said = plain(job, what, kind)
        dyes = dyes if said or not (armor or thing) else dyes_of(armor or thing)  # in the colors that they wear
    else:
        things, dyes = now_there(job, thing, armor, on, title)
    own, taken = [], {full_name(piece, side) for piece, side in things} | ({"head"} if job == "helmet" else set())
    for (piece, side), some in things.items():
        for one in some:
            one = as_before(one, dyes) if one.material.numbers is not None else one
            one.name = f"{piece}_{side}" if side else piece
            own.append(one)
    guide = arm(armor, on) if job == "shield" else arm(armor, on, "r") if job == "weapon" else [p for p in dressed(armor, on) if p.name.removeprefix("body_") not in taken]
    helps = [*(box_of(*limits(job, kind), f"limit_{job}") if job in SHAPES else []), *(ready_ones((-0.27, 0.0, -0.5)) if job == "weapon" else samples(dyes, (-0.27, 0.0, -0.12 if job != "shield" else -0.85)))]
    joints = {"head": "head_g"} | {piece: modelbox.BODY[full_name(piece)][0] for piece in ("neck", "chest", "bicep", "fore", "hand", "pelvis", "leg", "shin", "foot")}
    bones = {} if job in ("shield", "weapon") else {f"bone_{name}": (None, modelbox.joints("pmh0")[joint], (0.0, 0.0, 0.0, 1.0)) for name, joint in joints.items()}
    path = folder() / f"{re.sub(r'[^a-z0-9]+', '_', re.sub(r"'s?\b", "", f'{"new " * new}{title}'.lower())).strip('_')[:60]}.glb"
    path.parent.mkdir(parents=True, exist_ok=True)
    glb.write(path, [*own, *guide, *helps], bones)
    return modelbox.Start(path, own, guide, told(job, who if whose else "", ("a plain one" if title.startswith("plain ") else title) if new else f"the {job} of {who}" if title != who else who, path, own, dyes, armor, kind, None if new else thing), seen(own, guide, 180 if job == "cloak" else 25))


def dressed(armor, on):
    """[Part] of the body around it, in what they have on: a boot has to go with the plate above it"""
    out = []
    for one in modelbox.figure():
        name = one.name.removeprefix("body_")
        some = []
        if armor and name != "head":
            piece, side = (name[:-1], name[-1]) if name[:-1] in SIDED else (name, "")
            number = doll.number_in(armor, f"ArmorPart_{modelbox.BODY[name][2]}")
            some, dyes = of_armor(armor, piece, on, side) if number > 1 else ([], {})
            for part in some:
                part.name = one.name
                if part.material.numbers is not None:
                    part.material.picture, part.material.color = modelbox.dyed(part.material.picture, part.material.numbers, {"skin": 3, **dyes}), (1, 1, 1, 1)
        out += some or [one]
    return out


def arm(armor, on, side="l"):
    """[Part] of the left arm as it lies behind a shield, or of the right one around a weapon"""
    joint = modelbox.joints("pmh0")["lforearm" if side == "l" else "rhand"]
    put = lambda q: LAID(tuple(a - b for a, b in zip(modelbox.FACING(q), joint)))
    return [p.moved(put, lambda n: LAID(modelbox.FACING(n))) for p in dressed(armor, on) if p.name in (f"body_bicep{side}", f"body_fore{side}", f"body_hand{side}")]


def told(job, who, title, path, own, dyes, armor, kind="", thing=None):
    shape, names = SHAPES.get(job), [*dict.fromkeys(p.name for p in own)]
    low, high = limits(job, kind) if shape else glb.box(own)
    known = armory.known_as("", armor) if armor else None
    noun, person = f"a {kind or job}" if job in ("helmet", "belt", "cloak", "shield", "weapon") else {"cloth": "clothes"}.get(kind, f"{kind or 'plate'} armor") if job == "armor" else job, who and title != who
    back = f"make_thing(\"{noun} from NAME.glb\", name=\"its title\")"
    if job not in ("helmet", "boots", "gloves", "bracers", "belt", "armor", *slots.HELD):  # a piece of the armor is no thing of its own
        back = f"make_thing(\"{noun} from NAME.glb\", name={known.title!r})" if known else f"make_thing(\"black plate with {noun} from NAME.glb\", name=\"its title\")"
    elif person:
        back += f", or make_person(\"{noun} from NAME.glb\", name={who!r}) to put it on"
    if thing and "Comment" in thing and (armory.known_as("", thing) or job == "cloak" and model_in(thing, job)):  # made here: then it can be changed in place
        back = f"make_thing(\"{noun} from NAME.glb\", name={palette.spoken(thing.get('LocalizedName'))!r}) changes it"
    return (f"Written: {path}. In Blender: file import, change it, export all of it as NAME.glb into the same folder (NAME in one word, night_boots). Then {back}.\n"
            f"- {', '.join(names)}: {title} to change, or delete it and model anew in its place. "
            + ("Only the right side: the left is its mirror, unless you model one with _l. " if any(name.endswith("_r") for name in names) else "")
            + (f"More objects are fine, their names begin with their piece. " if len(names) > 1 and job != "boots" else "More objects are fine, whatever they are called. ")
            + f"{shape.rule if shape else 'Each piece moves with its own bone, so what goes over a joint is cut there'}.\n"
            f"- {f'limit_{job}: so far it usually goes, ' if shape else ''}{' x '.join(f'{b - a:.2f}' for a, b in zip(low, high))} m from z {low[2]:.2f} to {high[2]:.2f}. 1 is 1 m, people look to -y. Up to {(SHEET if job == 'cloak' else MANY)[0]} triangles for each piece.\n"
            f"- body_...: what is around it, to compare{', and bone_... where the joints are' if job not in ('shield', 'weapon') else ''}. They and the cubes color_... are left out by themselves.\n"
            + ("- Materials: called by what they are, in the color that they have in Blender: dark iron, bronze, old oak, brown leather, bone, ruby, \"steel with runes\". glowing blue light shines at night. One with a picture keeps it." if job == "weapon" else
               f"- Materials: one that is called {', '.join(LAYERS)} takes that color of the wearer, now {', '.join(f'{layer} {colors.called(looks_so(layer, number))}' for layer, number in dyes.items() if layer in LAYERS)}. "
            f"A word more gives it that surface: \"metal2 scales\", \"leather1 fur\", also chain, quilted, cloth, leaves, feathers. as_before_... keeps the picture that it has: leave that name."
               + (" On a shield also dark iron, bronze, old oak and the like, in their own colors." if job == "shield" else "")))


def seen(own, guide, alone=25, side=300):
    """The thing with what is around it, from two sides, and alone"""
    low, high = glb.box(own)
    room = 0.12
    near = [p for p in guide if all(a < d + room and c - room < b for a, b, c, d in zip(*glb.box([p]), low, high))]
    page = Image.new("RGB", (side * 4, side), "#20242e")
    for n, (parts, view) in enumerate((([*own, *near], (25, 12)), ([*own, *near], (155, 12)), (own, (alone, 12)), (own, (-90, 5)))):
        page.paste(glb.draw(parts, (side - 8, side - 8), glb.angle(*view), back="#343a48", frame=own), (side * n + 4, 4))
    return page


# ---- what comes back ---------------------------------------------------------------------------------------------------------------------------------
MODEL = re.compile(r"""\bfrom (?:the )?(?:file |model )?["'“]?((?:(?!\bfrom\b)[^"'“”\n;])+?\.glb)["'”]?(?![\w-])""", re.I)
KEPT = re.compile(r"\s*\bfrom ([a-z0-9_]+-[0-9a-f]{8}\.glb)(?!\w)")  # as the sentence of an item keeps it


def noun_of(words):
    """What stands before "from NAME.glb": the last thing of "black plate with shoulders" """
    return job_for(re.split(r"[,;:]|\b(?:and|with|in|has|wears|gets)\b", words)[-1])


def is_about(sentence, what=(*(job for job in SHAPES if job != "cloak"), "armor")):
    """Whether it makes such a thing from a model. mantles.py makes the cloaks, armory.py all others"""
    return any(noun_of(sentence[:hit.start()]) in what for hit in MODEL.finditer(sentence))


def file_of(name):
    """The file that somebody means: the start's own folder comes first, for there the guide lets them put it. ValueError if there is none"""
    path = next((path for path in (folder() / name, bench.data / "sculpting" / name) if path.is_file()), None) or allowed.file(name)
    if not path or not Path(path).is_file():
        raise ValueError(f"There is no file {name!r}, neither in {folder().as_posix()} nor in the folder workspace. Export it from Blender as .glb into the first one, or give its whole path. Nothing was made")
    return Path(path)


def kept_in(sentence, job=""):
    """The sentence with the models it names looked over and kept: "boots from Night Boots.glb" becomes "boots from night_boots-1a2b3c4d.glb", which a later change reads again. job: what it is about if no word says it"""
    def put(hit):
        name, before = hit[1].strip(), sentence[:hit.start()]
        noun = noun_of(before)
        noun = noun if noun in (*SHAPES, "armor") else ""
        if KEPT.fullmatch(f" from {name.lower()}") and (store() / name.lower()).is_file():
            name = name.lower()
        else:
            path = file_of(name)
            name = keep(path, noun or job or job_in(path))
        said = "" if noun else f"{note_of(name)['job']} "  # "from X.glb" alone, about a helmet that is there
        return f"{said if not before.strip() or before.rstrip().endswith((',', ':')) else ''}from {name}"
    return MODEL.sub(put, sentence)


def behind(name, sentence):
    """shelf.Maker.behind: the same words mean another thing once the file is another one"""
    found = []
    for hit in MODEL.finditer(sentence):
        try:
            found.append(hashlib.sha256(file_of(hit[1].strip()).read_bytes()).hexdigest()[:12])
        except (ValueError, OSError):  # whoever makes it says so
            pass
    return " ".join(found) or None


def models_in(text):
    """-> (the text without its models, {piece: the file}): "black plate with shoulders from storm-1a2b3c4d.glb" -> ("black plate with shoulders", {"sho": ..})"""
    found = {}
    for hit in KEPT.finditer(text):
        found |= {one: hit[1] for one in parts_in(hit[1], noun_of(text[:hit.start()]))}
    return KEPT.sub("", text), found


def without(text):
    """-> (the text without its model, the file of that or "")"""
    hit = KEPT.search(text)
    return (KEPT.sub("", text), hit[1]) if hit else (text, "")


def named(said, noun):
    """What a thing is called of which only the file says more: "Night Boots" of "boots from night_boots-1a2b3c4d.glb" """
    rest, name = without(said)
    if not name or not re.fullmatch(rf"(?:(?:small|large|tower|round|kite|heater) )?{re.escape(noun)}", rest.strip()):
        return rest
    words = name[:-13].replace("_", " ")
    return words if re.search(rf"\b{re.escape(noun.rstrip('s'))}s?$", words) or job_for(words) == (job_for(noun) or noun) else f"{words} {noun}"


def job_of(piece):
    """What a new model for a thing is about that is there already. piece: as armory.Known has it"""
    what = piece.rstrip("0123456789")
    return what if what in SHAPES else "armor" if what in ("armor", "over") else ""


def spoken(text):
    """A sentence of an item for people: "boots from the model night_boots" """
    return KEPT.sub(lambda hit: f" from the model {hit[1][:-13]}", text)


def keep(path, job):
    """Looks a model over and keeps it, sorted into pieces and without its faults -> its name in store(). ValueError with everything that is wrong"""
    if not job:
        raise ValueError(f"What is {path.name} a model of? Say it in the sentence: \"boots from {path.name}\". There can be {', '.join(SHAPES)}, or armor")
    data = path.read_bytes()
    name = f"{re.sub(r'[^a-z0-9]+', '_', path.stem.lower()).strip('_') or 'model'}-{hashlib.sha256(data + job.encode() + VERSION).hexdigest()[:8]}.glb"
    note = store() / f"{name[:-4]}.json"
    if not (note.is_file() and (store() / name).is_file()):
        pieces, dyes, said = looked_over(path, job)
        store().mkdir(parents=True, exist_ok=True)
        some = []
        for (piece, side), parts in pieces.items():
            for part in parts:
                part.name = f"{piece}_{side}" if side else piece
                some.append(part)
        glb.write(store() / name, some)
        much = {}
        for part in some:
            large = outside(part, some, job)
            for layer, share in (shares(part.material) if job not in ("shield", "weapon") or of_layer(part.material) else {grips.words_of(part.material): 1.0}).items():
                much[layer] = much.get(layer, 0) + large * share
        note.write_text(json.dumps({"job": job, "pieces": sorted({piece for piece, _ in pieces}), "layers": sorted(much, key=lambda one: -much[one]), "dyes": dyes, "said": said, "whole hand": any(line.startswith(fingers.OPENED) for line in said)}), "utf-8")
    return name


VERSION = b"2"  # of what keep() does with a model


def outside(part, every, job):
    """How much of a part one sees on somebody, in square meters: not the wood behind a shield, nor the lining of a belt. So "blue instead" means the front of it"""
    (x0, y0, _), (x1, y1, _) = glb.box([p for p in every if p.name == part.name])
    middle, much = ((x0 + x1) / 2, (y0 + y1) / 2), 0.0
    for a, b, c in part.faces:
        spot = part.spots[a]
        (ux, uy, uz), (vx, vy, vz) = ([q - p for p, q in zip(spot, part.spots[other])] for other in (b, c))
        cross = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        if (-cross[1] if job == "shield" else cross[0] * (spot[0] - middle[0]) + cross[1] * (spot[1] - middle[1])) > 0:
            much += math.hypot(*cross) / 2
    return much


def shares(material):
    """{layer: how much of it} of a material of a kept model"""
    if name := sheet_of(material):
        many = sheet_read(name).getchannel("G").histogram()
        return {layer: many[DYE[layer]] / sum(many) for layer in LAYERS if many[DYE[layer]]}
    return {cover_of(material)[0]: 1.0}


NOUNS = {"boots": ("foot", "shin"), "gloves": ("hand",), "bracers": ("fore",)}  # of what a thing is seen as, if its note is gone


def note_of(name):
    """What is known of a kept model. An item may come from another computer: then its colors and its name can still be changed, and only making it anew needs the file"""
    try:
        return json.loads((store() / f"{name[:-4]}.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def told_of(name):
    """What to say of a kept model, once: see said_before"""
    said = note_of(name).get("said")
    return f". From the model {name[:-13]}: {'. '.join(line.rstrip(chr(46)) for line in said) if said else 'nothing was wrong with it'}"


def said_before(told, history):
    """What is told of a thing without what was found in its models when they came: that stands in the answer from then. history: its sentences, the last one is what was said now"""
    for name in {hit[1] for text in history[:-1] for hit in KEPT.finditer(text)} - {hit[1] for hit in KEPT.finditer(history[-1])}:
        told = told.replace(told_of(name), "")
    return told


def shoulders_under(name):
    """The cells of cloakmodel.2da: which shoulders of the armor go under a cloak from Blender"""
    spots, wide = [p for some in pieces_in(name).values() for part in some for p in part.spots], abs(joint_of("bicep")[0])
    return {f"HIDESHO{side}": int(any(way * x > wide - 0.02 and z > joint_of("bicep")[2] - 0.08 for x, _, z in spots)) for side, way in (("R", -1), ("L", 1))}


def parts_in(name, job=""):
    return tuple(note_of(name).get("pieces") or NOUNS.get(job) or (SHAPES[job].parts if job in SHAPES else forms.PIECES))


def in_colors(name, usual, said, main):
    """{"Metal 1": color in words} of a thing that is only this model: as it was in Blender, until a word changes it. main: the color of the whole thing, which goes where most of it is"""
    most = main_layers(name)[0]
    return usual | colors_in(name) | ({dyelayers.spoken(most): main} if main and most in LAYERS else {}) | said


def main_layers(name):
    """(the layer that most of it is made of, the one that comes next), as the words for a color of it and of its trim mean them"""
    some = note_of(name).get("layers") or ["metal1"]
    return some[0], next((one for one in some[1:] if one.startswith("metal")), some[1] if len(some) > 1 else some[0])


def colors_in(name):
    """{"Metal 1": "2 (dark gray)"}: the colors that it had in Blender, as armory.Order keeps colors"""
    return {dyelayers.spoken(layer): f"{number} ({colors.called(looks_so(layer, number))})" for layer, number in note_of(name).get("dyes", {}).items()}


def job_in(path):
    """What a model is, by the names of its objects: the box that shows how far it may go says it, if it is still there"""
    names = [re.sub(r"\.\d+$", "", part.name.lower()) for part in glb.read(path)]
    own = {piece_named(name) for name in names if not HELP.fullmatch(name)} - {""}
    return next((name.removeprefix("limit_").replace("_", " ") for name in names if name.startswith("limit_")), "") or next((job for job, one in SHAPES.items() if own and own == {*one.parts}), "")


def piece_named(name):
    """The piece that an object is by its name, or "" """
    low = re.sub(r"[^a-z]", "", name.lower())
    return next((NAMES[one] for one in sorted(NAMES, key=len, reverse=True) if low.startswith(one)), "")


def side_named(name):
    low = re.sub(r"\.\d+$", "", name.lower())
    hit = re.search(r"(?:^|[^a-z])(left|right|l|r)(?:$|[^a-z])", low) or re.search(r"(?:sho|bicep|fore|hand|leg|shin|foot)(l|r)$", re.sub(r"[\d_ ]+$", "", low))
    return hit[1][0] if hit else ""


def groups(part, alike=lambda a, b: True):
    """[[numbers of triangles]] that hang together. alike: whether two that share an edge may be in one group"""
    near, edges, above = lambda p: tuple(round(v, 4) for v in p), {}, list(range(len(part.faces)))
    for n, face in enumerate(part.faces):
        for one, two in zip(face, face[1:] + face[:1]):
            edges.setdefault(frozenset((near(part.spots[one]), near(part.spots[two]))), []).append(n)

    def top(n):
        while above[n] != n:
            above[n] = above[above[n]]
            n = above[n]
        return n
    for some in edges.values():
        for other in some[1:]:
            if alike(other, some[0]):
                above[top(other)] = top(some[0])
    out = {}
    for n in range(len(part.faces)):
        out.setdefault(top(n), []).append(n)
    return list(out.values())


def clipped(part, low=-9.0, high=9.0):
    """What of a part lies between two heights: a triangle that reaches over is cut there"""
    spots, normals, laid, faces, known = list(part.spots), list(part.normals), list(part.laid), [], {}

    def between(a, b, z):
        a, b = sorted((a, b))
        if (a, b, z) not in known:
            t, known[a, b, z] = (z - spots[a][2]) / (spots[b][2] - spots[a][2]), len(spots)
            for rows in (spots, normals, laid):
                rows.append(tuple(p + (q - p) * t for p, q in zip(rows[a], rows[b])))
        return known[a, b, z]
    for ring in part.faces:
        for z, way in ((low, 1), (high, -1)):
            out, inside = [], [(spots[corner][2] - z) * way >= 0 for corner in ring]
            for n, corner in enumerate(ring):
                other = (n + 1) % len(ring)
                out += [corner] * inside[n] + ([between(corner, ring[other], z)] if inside[n] != inside[other] else [])
            ring = out
        faces += [(ring[0], one, two) for one, two in zip(ring[1:], ring[2:]) if len({ring[0], one, two}) == 3]
    return some_of(part.like(spots, normals, laid, faces), faces)


def some_of(part, faces):
    """Only these triangles of a part"""
    used = {old: new for new, old in enumerate(dict.fromkeys(corner for face in faces for corner in face))}
    take = lambda rows: [rows[old] for old in used]
    return part.like(take(part.spots), take(part.normals), take(part.laid), [tuple(used[corner] for corner in face) for face in faces])


def told_apart(parts, job):
    """{(piece, side): [glb.Part on the figure]}: to which piece of the body each surface belongs. The name of its object says it, else its place"""
    wanted, out, loose = [*forms.PIECES, "sho"] if job == "armor" else SHAPES[job].parts, {}, {}
    low, high = {"boots": ("foot", "shin"), "gloves": ("hand", "fore")}.get(job, ("", ""))
    if low:
        (_, _, least), (_, _, most) = glb.box(naked_of(high))
        cut, above = joint_of(low)[2], least + 0.35 * (most - least)  # the edge of a shoe is no greave
    for part in parts:
        named = piece_named(part.name)
        if low and named and (glb.box([part])[1][2] > above if named == low else glb.box([part])[0][2] < cut - 0.05):  # "glove", or the hand made longer until it reaches the elbow
            named = ""
        if job == "armor" and not named:
            raise ValueError(f"Which piece of the armor is {part.name!r}? The name of an object begins with one of {', '.join(NAMES)}. Nothing was made")
        piece, rows = named if named in wanted else "" if low else wanted[0], {}
        for some in groups(part):  # a cuff may reach over the middle, and still belongs to one leg
            corners = [part.spots[corner][0] for n in some for corner in part.faces[n]]
            rows.setdefault(side_named(part.name) or ("r" if min(corners) + max(corners) < 0 else "l"), []).extend(part.faces[n] for n in some)
        for side, faces in rows.items() if (piece or low) in SIDED else (("", part.faces),):
            (out if piece else loose).setdefault((piece, side) if piece else side, []).append(some_of(part, faces))
    for side, some in loose.items():  # a boot of one piece is cut at the ankle, a glove at the wrist: a little of each goes on under the other, for they turn there
        if glb.box(some)[1][2] < above:
            out.setdefault((low, side), []).extend(some)
            continue
        for piece, ends in ((low, (-9.0, cut + 0.02)), (high, (cut - 0.015, 9.0))):
            if parts_ := [part for one in some if (part := clipped(one, *ends)).faces]:
                out.setdefault((piece, side), []).extend(parts_)
    return out


def looked_over(path, job):
    """-> ({(piece, side): [Part on the figure]}, {layer: the number of its color}, [what to say]). ValueError with what makes it unfit"""
    every = modelbox.read(path)
    parts, said = [p for p in every if not HELP.fullmatch(p.name)], []
    if not parts:
        raise ValueError(f"In {path.name} there is nothing but what helps while one models it: {', '.join(sorted({p.name for p in every})[:6])}. The objects of the thing itself have other names. Nothing was made")
    if job == "weapon":
        size = max(b - a for a, b in zip(*glb.box(parts)))
        if not 0.12 < size < 5:
            raise ValueError(f"It is {size:.2f} m long: 1 in Blender is one meter, and scales are applied before the export. Nothing was made")
        parts, more = grips.held(parts, lambda part: [some_of(part, [part.faces[n] for n in some]) for some in groups(part)])
        said += more
    elif job in SHAPES:
        low, high = limits(job)
        (a, b), usual = glb.box(parts), math.dist(low, high)
        size, large = math.dist(a, b), [max(q - p for p, q in zip(*box)) for box in (glb.box(parts), (low, high))]
        if not usual / 6 < size < usual * 4:
            raise ValueError(f"It is {large[0]:.2f} m large, and a {job} is about {large[1]:.2f} m: 1 in Blender is one meter, and scales are applied before the export. Nothing was made")
        sided = SHAPES[job].parts[0] in SIDED
        middle = [[abs(p + q) / 2 if sided and n == 0 else (p + q) / 2 for n, (p, q) in enumerate(zip(*box))] for box in ((a, b), (low, high))]
        if sided and a[0] < 0 < b[0]:  # both sides are there
            middle[0][0] = middle[1][0]
        if (away := math.dist(*middle)) > usual * 0.75:
            raise ValueError(f"It lies {away:.2f} m away from where a {job} sits. Leave it where the start has it, around the body: from there it is hung on its bone. Nothing was made")
    if hands := [p for p in parts if job == "gloves" or job == "armor" and piece_named(p.name) == "hand"]:
        made, more = fingers.of_both(hands, lambda part: [some_of(part, some) for some in ([part.faces[n] for n in group] for group in groups(part))], clipped,
                                    lambda part: sheet_of(part.material))
        parts, said = [p for p in parts if not any(p is one for one in hands)] + made, said + more
    much = (SHEET if job == "cloak" else MANY)[1] * len({*pieces_of(job)})
    parts, told_ = modelbox.mended(parts, most=much if sum(len(p.faces) for p in parts) > much else None, below=True,
                                   others=() if job in slots.HELD else [tuple(p.spots[corner] for corner in face) for p in modelbox.figure() if p.name.removeprefix("body_") not in ("head", *(full_name(piece, side) for piece in pieces_of(job) for side in "rl")) for face in p.faces])
    if job == "helmet" and (holes := modelbox.openings([at_joint(p, "helmet").moved(modelbox.FACING, modelbox.FACING) for p in parts])):
        raise ValueError(f"The helmet is open: one looks into it from {', '.join(holes)}. The game takes the head away under it, hair and beard too, so close it on that side; behind a slit for the eyes goes a dark plate. Nothing was made")
    dyes, more = layered(parts, every, job)
    pieces = told_apart(parts, job)
    said += [*told_, *more]
    for piece, some in ((one, [p for (name, _), parts_ in pieces.items() if name == one for p in parts_]) for one in dict.fromkeys(piece for piece, _ in pieces)):
        many = sum(len(p.faces) for p in some) // max(1, len([key for key in pieces if key[0] == piece]))
        usual = (SHEET if job == "cloak" else MANY)[0]
        said += [f"LOOK: the {SPOKEN.get(piece, piece)} has {many} triangles, and {usual} are much for one: many people in such a thing make an area slow"] if many > usual else []
    said += comes_through(pieces, job)
    return pieces, dyes, said


def for_good(name, dyes, main=""):
    """[Part] of a shield or a weapon as it is painted for good, for the game dyes none: a picture from Blender stays, what is named for a color of the wearer has that, and all else looks as what it is called. main: a
    new color of the whole thing"""
    some = [p for parts in pieces_in(name).values() for p in parts]
    out = grips.painted([p for p in some if not of_layer(p.material)], lambda parts: flattened(joined(parts)), "" if main_layers(name)[0] in LAYERS else main)
    if rest := [p for p in some if of_layer(p.material)]:
        whole, _ = shells.packed(layers_of(rest))
        out.append(modelbox.in_colors(whole, whole.material.numbers, dyes))
    return out


def layered(parts, every, job):
    """Gives each material the layer of the wearer's colors that its name or its look means, so that all pieces agree -> ({layer: number of its color}, [what to say])"""
    loose, known = [], {}
    for part in parts:
        if job in ("shield", "weapon") and not of_layer(part.material):  # it is painted for good, as what it is called. A picture stays as it is
            continue
        if not sheet_of(part.material) and not (part.material.picture is None and cover_of(part.material)):
            loose.append(part)
    found, said = {}, []
    if loose:
        plain_ = {id(p.material): p.material for p in loose if p.material.picture is None}
        found, said = dyelayers.layered(loose)
        for material in {id(p.material): p.material for p in loose}.values():
            if id(material) in plain_:  # only a color: it gets the surface of its layer
                layer = modelbox.DYES[max(range(256), key=material.numbers.histogram().__getitem__)]
                material.name, material.picture, material.numbers = layer if layer in LAYERS else "leather1", None, None
        for part in loose:
            if part.material.picture is not None:
                if id(part.material) not in known:
                    known[id(part.material)] = as_before(part).material
                part.material = known[id(part.material)]
    if job in ("shield", "weapon") and (odd := sorted({grips.words_of(p.material) for p in parts if p.material.picture is None and not of_layer(p.material) and not grips.is_light(p.material) and not grips.made_of(p.material)[3]})):
        said.append(f"Painted as metal in its color, for these are the names of no material: {', '.join(odd)}")
    if job == "weapon":
        return {}, said
    numbers, its = {layer: number for layer, number in found.items() if layer in LAYERS}, {}
    plain_ = lambda part: part.material.picture is None and not sheet_of(part.material) and part.material.color is not None
    cubes = {hit[1]: (int(hit[2]), p) for p in every if plain_(p) and (hit := re.fullmatch(r"color_((?:metal|cloth|leather)[12])_(\d+)(?:\.\d+)?", p.name.lower()))}  # what color each layer had
    for part in filter(plain_, parts):  # what the thing itself has counts more than the cubes
        if (job != "shield" or of_layer(part.material)) and (hit := cover_of(part.material)) and hit[0] not in numbers:
            much = its.setdefault(hit[0], {})
            much[grips.shown(part.material)] = much.get(grips.shown(part.material), 0) + max(1e-9, outside(part, parts, job))
    its |= {layer: {grips.shown(cube.material): 1.0} for layer, (_, cube) in cubes.items() if layer not in {*its, *numbers}}
    for layer, some in its.items():
        first, *others = sorted(some, key=lambda one: -some[one])
        was = cubes[layer][0] if layer in cubes else None
        near = was is not None and was <= colors.MOST and max(abs(a - b) for a, b in zip(first, looks_so(layer, was))) < 4
        numbers[layer] = was if near else colors.nearest(dyelayers.spoken(layer), colors.lab(first))
        away = [rgb for rgb in others if math.dist(colors.lab(rgb), colors.lab(first)) > 0.1]
        said += [f"LOOK: {layer} is {colors.called(first)} on one thing and {colors.called(away[0])} on another, and a layer has only one color: I took the first. Give the other one a material of another layer"] if away else []
    for layer, (was, _) in cubes.items():
        if was <= colors.MOST and numbers.get(layer, was) != was and (old := sorted({SPOKEN.get(piece_named(p.name), piece_named(p.name) or p.name) for p in parts if sheet_of(p.material) and shares(p.material).get(layer, 0) > 0.1})):
            said.append(f"LOOK: {layer} was {colors.called(looks_so(layer, was))} and is {colors.called(looks_so(layer, numbers[layer]))} now, so what had it in the start changes with it ({', '.join(old)}). For something new a layer that is free would do")
    return numbers, said


def of_layer(material):
    """Whether it takes a color of the wearer by its name: metal1, "cloth2 fur", or a picture of the start"""
    return bool(sheet_of(material) or re.match(r"(?:metal|cloth|leather) ?[12]\b", grips.words_of(material)))


def comes_through(pieces, job):
    """["LOOK: ..."] where the body beside it shows through: drawn in red, and counted where the thing itself would be seen. What the body hides also when it stands 5 cm farther away is only its other side"""
    out, white, red = {}, glb.Material("thing", (1, 1, 1, 1), None, True), glb.Material("body", (1, 0, 0, 1), None, True)
    covered = lambda alone, both: sum(one[3] > 127 and two[0] > 60 and two[1] < two[0] / 3 for one, two in zip(alone, both))
    for (piece, side), some in pieces.items():
        if side == "l" and (piece, "r") in pieces or piece == "weapon":
            continue
        beside = [p for p in (arm(None, None) if piece == "shield" else modelbox.figure()) if p.name.removeprefix("body_") in slots.BESIDE.get(piece, ())]
        if piece == "cloak":  # under it one often wears plate, which is thicker than an arm
            beside = [thicker(p) if re.match("body_(?:bicep|fore)", p.name) else p for p in beside]
        thing = [part.like(part.spots, part.normals, part.laid, part.faces, None, white) for part in some]
        body = [part.like(part.spots, part.normals, part.laid, part.faces, None, red) for part in beside]
        if not body:
            continue
        for name, turn in (("the front", 0), ("the right", 90), ("behind", 180), ("the left", -90)):
            if side and side == ("r" if turn == -90 else "l" if turn == 90 else "") or piece == "shield" and turn or piece == "cloak" and not turn:  # from there the other leg or the chest is before it, or one looks into it
                continue
            away = math.sin(math.radians(turn)), math.cos(math.radians(turn))
            farther = [p.moved(lambda q: (q[0] + 0.05 * away[0], q[1] + 0.05 * away[1], q[2])) for p in body]
            alone, both, other = ([*glb.draw(parts, (90, 90), glb.angle(turn, 5), soft=False, frame=thing).get_flattened_data()] for parts in (thing, [*thing, *body], [*thing, *farther]))
            much = (covered(alone, both) - covered(alone, other)) / max(1, sum(one[3] > 127 for one in alone))
            if much > THROUGH.get(piece, THROUGH[""]):
                out.setdefault(piece, []).append((name, round(100 * much)))
    return [f"LOOK: the body comes through the {SPOKEN.get(piece, piece)}, seen from {' and '.join(name for name, _ in some)}: make it wider there" for piece, some in out.items()]


def thicker(part, much=1.15):
    (x0, y0, _), (x1, y1, _) = glb.box([part])
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    return part.moved(lambda q: (x + (q[0] - x) * much, y + (q[1] - y) * much, q[2]))


SPOKEN = {"sho": "shoulder", "bicep": "upper arm", "fore": "forearm", "leg": "thigh"}


# ---- its pictures: what takes which color of the wearer -----------------------------------------------------------------------------------------------
DOTS = 420  # of a sheet for each meter
USUAL = {"metal": "plate", "cloth": "cloth", "leather": "leather"}  # of armorforms.COVERS


def cover_of(material):
    """(layer, Cover) for a material that is called "metal2 scales" or only "fur", None if its name says nothing"""
    name = re.sub(r"\.\d+$", "", material.name.lower()).replace("_", " ")
    hit = re.match(r"(metal|cloth|leather) ?([12])\b", name)
    words = name[hit.end():] if hit else name
    cover = next((one for one in forms.COVERS.values() if re.search(rf"\b(?:{one.words})\b", words)), None)
    layer = hit[1] + hit[2] if hit else cover and cover.dye or dyelayers.by_name(name)
    if layer not in LAYERS:
        return None
    if not hit and cover and (said := dyelayers.by_name(name)) and said[:-1] == cover.dye[:-1]:  # "gold plate" is the second metal
        layer = said
    return layer, cover or forms.COVERS[USUAL[layer[:-1]]]


def flattened(part, room=0.004):
    """-> (the part with a place of its own for every surface, (wide, high) in m): each group of triangles that look the same way lies flat beside the others, seen from straight ahead, its upper side up"""
    ways = []
    for a, b, c in part.faces:
        u, v = [q - p for p, q in zip(part.spots[a], part.spots[b])], [q - p for p, q in zip(part.spots[a], part.spots[c])]
        cross = u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]
        axis = max(range(3), key=lambda k: abs(cross[k]))
        ways.append((axis, cross[axis] > 0))
    laid = []
    for some in groups(part, lambda a, b: ways[a] == ways[b]):
        (axis, ahead), corners = ways[some[0]], dict.fromkeys(corner for n in some for corner in part.faces[n])
        side = {0: 1, 1: 0, 2: 0}[axis]
        turn = (1 if ahead else -1) * (-1 if axis == 1 else 1)
        flat = {corner: (turn * part.spots[corner][side], part.spots[corner][1 if axis == 2 else 2]) for corner in corners}
        left, low = (min(p[k] for p in flat.values()) for k in (0, 1))
        laid.append((some, {corner: (p[0] - left, p[1] - low) for corner, p in flat.items()}, max(p[0] for p in flat.values()) - left + room, max(p[1] for p in flat.values()) - low + room))
    laid.sort(key=lambda one: -one[3])
    wide = max(max(one[2] for one in laid), math.sqrt(sum(one[2] * one[3] for one in laid)) * 1.06)
    whole, x, y, row, places = part.like([], [], [], []), 0.0, 0.0, 0.0, []
    for some, flat, w, h in laid:
        if x + w > wide + 1e-6:
            x, y, row = 0.0, y + row, 0.0
        new = {}
        for corner, (u, v) in flat.items():
            new[corner] = len(whole.spots)
            whole.spots.append(part.spots[corner])
            whole.normals.append(part.normals[corner])
            places.append((x + u + room / 2, y + v + room / 2))
        whole.faces += [tuple(new[corner] for corner in part.faces[n]) for n in some]
        x, row = x + w, max(row, h)
    high = y + row
    whole.laid = [(u / wide, v / high) for u, v in places]
    return whole, (wide, high)


def draped(part):
    """The same for a cloak: laid out as the cloth hangs, around the shoulders and down. Laid flat each of its folds would be a patch"""
    import capes  # which needs this file
    places = capes.frame_of("pmh0").found(part.spots)
    across, along = [1.7 * turn / 2 for turn, _, _ in places], [-(0.3 if down < 0 else 1.45) * down for _, down, _ in places]
    (left, right), (low, high) = ((min(row), max(row)) for row in (across, along))
    real = max(0.05, right - left), max(0.05, high - low)
    return part.like(list(part.spots), list(part.normals), [((u - left) / real[0], (v - low) / real[1]) for u, v in zip(across, along)], list(part.faces)), real


def folded(part):
    """The part with its picture laid within 0 and 1, wherever it was repeated: a triangle that reaches over the edge gets corners of its own"""
    whole, known = part.like([], [], [], []), {}
    for face in part.faces:
        left, low = (math.floor(min(part.laid[corner][k] for corner in face) + 1e-6) for k in (0, 1))
        for corner in face:
            if (corner, left, low) not in known:
                known[corner, left, low] = len(whole.spots)
                whole.spots.append(part.spots[corner])
                whole.normals.append(part.normals[corner])
                whole.laid.append(tuple(min(1.0, max(0.0, v - back)) for v, back in zip(part.laid[corner], (left, low))))
        whole.faces.append(tuple(known[corner, left, low] for corner in face))
    return whole


def laid_by(part):
    """What shells.packed takes for a Grid: the triangles as they are, on their place of the sheet"""
    return lambda at: part.like(list(part.spots), list(part.normals), [at(u, v) for u, v in part.laid], list(part.faces))


def layers_of(parts, lay=flattened):
    """[(surfaces, Relief, None)] for shells.packed: what has a picture keeps it, and what has only a color gets the surface of what it is called. lay: how that is laid out on its picture"""
    out, sheets, plain_ = [], {}, {}
    for part in parts:
        if name := sheet_of(part.material):
            sheets.setdefault(name, []).append(part)
        else:
            plain_.setdefault(re.sub(r"\.\d+$", "", part.material.name.lower()), []).append(part)
    for n, some in enumerate(plain_.values()):
        layer, cover = cover_of(some[0].material)
        flat, real = lay(joined(some))
        most = min(1.0, 256 / (DOTS * max(real)))
        relief = Relief(*(max(16, round(side * DOTS * most / 8) * 8) for side in real), real, layer, cover.tone, cover.gloss, n + 3)
        cover.paint(relief, relief.band(0, 1))
        if re.search(r"\bdark\b", some[0].material.name.lower()):  # behind the slit of a visor it stays dark in every color
            relief.shade(relief.band(0, 1), -200)
        out.append((laid_by(flat), relief, None))
    for name, some in sheets.items():
        page = sheet_read(name)
        out.append(([laid_by(folded(part)) for part in some], Relief(*page.size, (1, 1)).taken(page.getchannel("R"), page.getchannel("G")), None))
    return out


def joined(parts):
    whole = parts[0].like([], [], [], [])
    for part in parts:
        shells.joined(whole, part)
    return whole


# ---- a form like the others ---------------------------------------------------------------------------------------------------------------------------
@functools.lru_cache(12)
def pieces_in(name):
    """{(piece, side): [Part on the man]} of a kept model"""
    if not (store() / name).is_file():
        raise ValueError(f"The model {name} that this was made from is not on this computer any more. Say it anew with the file: \"... from NAME.glb\". Its colors, its name and its magic can still be changed. Nothing was changed")
    out = {}
    for part in glb.read(store() / name):
        piece, _, side = re.sub(r"\.\d+$", "", part.name).partition("_")
        out.setdefault((piece, side), []).append(part)
    return out


@functools.lru_cache(12)
def under(name):
    """The layer of the cloth that one sees at the open ends of a model: one that the model doesn't use, or a red tabard would make red sleeves"""
    used = {layer for some in pieces_in(name).values() for part in some if part.material.picture is None or sheet_of(part.material) for layer in shares(part.material)}
    return next((layer for layer in ("cloth1", "cloth2", "leather1", "leather2") if layer not in used), "cloth1")


@functools.lru_cache(64)
def layers(name, piece, side="r", body="pmh0", skin=False):
    """The layers of one piece for shells.packed, at its joint, for this body. None if the model has it only for the other side. skin: what it leaves open is bare, else it is the cloth that one wears under it"""
    some = pieces_in(name).get((piece, side if piece in SIDED else ""))
    if not some:
        return None
    fit = lambda part: part if piece == "helmet" or body == "pmh0" else modelbox.fitted([part], body, full_name(piece, side), "pmh0")[0]
    made = layers_of([fit(at_joint(part, piece, side)) for part in some], draped if piece == "cloak" else flattened)
    if bare := bare_in(name, piece, side):
        part = full_name(piece, side)
        (x0, x1), (y0, y1), (least, most) = shells.Body(body).extent(part)
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        for ends in bare:
            open_ = skin or ends == (0.0, 1.0) or piece == "neck" or piece == "hand" and not ends[0]  # sandals, a gorget, gloves without fingers
            surfaces, relief = shells.game_piece(shells.Body(body), part, 1, None if open_ else dict.fromkeys(modelbox.DYES, under(name)))
            thin = shells.turned(surfaces, lambda q: (x + (q[0] - x) * 0.96, y + (q[1] - y) * 0.96, q[2]))
            made.append((lambda at, thin=thin, ends=ends: clipped(thin(at), *(least + end * (most - least) for end in ends)), relief, None))
    return made


@functools.lru_cache(64)
def bare_in(name, piece, side="r"):
    """[(from, to)] of the height of the naked piece, 0 to 1: what of it one goes on to see, for else one would look through somebody. That is where the model ends before its neighbors begin, and all of it under
    what covers little, such as sandals"""
    if piece in ("belt", "helmet", "sho", *slots.HELD) or piece == "hand" and note_of(name).get("whole hand"):  # they lie over other pieces, or there is a hand of its own, and a fist would stand in it
        return []
    some, naked = pieces_in(name)[piece, side if piece in SIDED else ""], naked_of(piece, side)
    (_, _, low), (_, _, high) = glb.box(some)
    (_, _, least), (_, _, most) = glb.box(naked)
    white, red = glb.Material("thing", (1, 1, 1, 1), None, True), glb.Material("body", (1, 0, 0, 1), None, True)
    middle = [(a + b) / 2 for a, b in zip(*glb.box(naked))]  # a smaller leg: through a tight boot the calf would show here and there, and it still is a boot
    inner = [p.moved(lambda q: tuple(m + (v - m) * (0.72, 0.72, 0.9)[k] for k, (v, m) in enumerate(zip(q, middle)))) for p in naked]
    thing, body = [p.like(p.spots, p.normals, p.laid, p.faces, None, white) for p in some], [clipped(p.like(p.spots, p.normals, p.laid, p.faces, None, red), low + GAP, high - GAP) for p in inner]
    seen = whole = 0
    for turn in (0, 90, 180, 270):
        eye, thin = glb.angle(turn, 10), [p for p in body if p.faces]
        if thin:
            alone, both = (glb.draw(parts, (60, 60), eye, soft=False, frame=thin) for parts in (thin, [*thing, *thin]))
            whole += sum(dot[3] > 127 for dot in alone.get_flattened_data())
            seen += sum(dot[3] > 127 and dot[0] > 60 and dot[1] < dot[0] / 3 for dot in both.get_flattened_data())
    if whole and seen / whole > 0.3:
        return [(0.0, 1.0)]
    tall, (under, over) = most - least, slots.CHAIN.get(piece, ("", ""))
    beside = lambda other: [p for key, some in pieces_in(name).items() if other and key[0] == other and key[1] in (side, "") for p in some]
    ends = [] if (parts := beside(under)) and glb.box(parts)[1][2] >= low - 0.005 else [(0.0, (low - least + GAP) / tall)]  # a boot goes on below the ankle, and the calf would only show through it there
    ends += [] if (parts := beside(over)) and glb.box(parts)[0][2] <= high + 0.005 else [((high - least - GAP) / tall, 1.0)]
    return [one for one in ends if one[1] - one[0] > 1.5 * GAP / tall]


def form(body, look, piece):
    """For armorforms.suit: {part of modelbox.BODY: (Part, None)} of the model that this Look has for a piece, with what else is said to be on it"""
    out, name = {}, look.models[piece]
    for side in "rl" if piece in SIDED else ("",):
        if made := layers(name, piece, side, body.name, look.kind == "hide"):
            ready = shells.packed(forms.with_more(piece, made, body, look) if side != "l" else made)
            out[full_name(piece, side)] = ready
    for one, other in (("r", "l"), ("l", "r")):
        if piece in SIDED and piece + one in out and piece + other not in out:
            out[piece + other] = shells.mirrored(out[piece + one])
    return out


def thing(look, what):
    """The layers of boots, gloves, bracers, a belt or a helmet as a thing of its own: all that the model has for the right side, or else for the left, as it sits together, with what else is said to be on it"""
    name, body, out = look.models[what], shells.Body("pmh0"), []
    side = "r" if any(side in ("r", "") for _, side in pieces_in(name)) else "l"
    for piece in dict.fromkeys(piece for piece, one in pieces_in(name) if one in (side, "")):
        joint = (0.0, 0.0, 0.0) if what == "helmet" else joint_of(piece, side)  # the game hangs a helmet on the head by itself
        some = layers_of([at_joint(part, piece, side) for part in pieces_in(name)[piece, side if piece in SIDED else ""]])
        out += [(shells.moved(surfaces, joint), *more) for surfaces, *more in (forms.with_more(piece, some, body, look) if side == "r" else some)]
    return out
