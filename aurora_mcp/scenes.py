"""What the preview page shows: people, things, items, areas, plans of areas, tilesets and any model of the game. A scene is a few lines of .json that name models,
and every model is converted only once. Nothing here changes a module, a hak or the game."""
import copy
import functools
import hashlib
import itertools
import json
import math
import struct
import time
from collections import Counter
from pathlib import Path
from typing import Callable, NamedTuple

from nwn import gff
from PIL import Image, ImageStat

import colors
import colortext
import doll
import earshot
import flags
import gamesounds
import hakbox
import loadpane
import modelbox
import modeltext
import motionsense
import palette
import stage
import terrain
import tilebook
import tilesense
import walk
import wardrobe
import wavebox
import ways
import windowbook
from gamepictures import read_picture
from module_check import load_gff
from palette import palette_name
from shelf import Hook
from terrain import TILE

UPRIGHT = [1 / math.sqrt(3)] * 3 + [2 * math.pi / 3]  # from the way it lies in the hand to a blade that points up and shows its flat side
LYING = (0.02, 0.35, 0.6)  # gaps between small, middling and large things that stand side by side
STATES = ("default", "open", "close", "dead", "on", "off")  # AnimationState of a placeable
BIG = 0.6  # meters: beside anything larger somebody can stand, to compare
FLAME = "fx_flame01"  # burns where a tile has its source lights, in a color for each number
VOID, NIGHT = ["#000000", "#000000"], ["#0d1222", "#1b2338"]  # behind an indoor area, behind one that lies in the night
HALL = {"around": "#3c3c3c", "sun": "#aaaaaa", "sky": VOID}  # inside, as the toolset begins an area
SUN = [4000, 7000, -4500]  # the game has its sun and its moon at x 4000, y 4500, z 7000: always in the northeast. Here as east, up, south
OUTSIDE = {"day": {"around": "#323264", "sun": "#ffffff"}, "night": {"around": "#000000", "sun": "#6464c8"}}
MAIN, SECOND, SOURCE = 4, 14, 3  # rows of lightcolor.2da that new indoor tiles mostly get
CLOTHES = "nw_cloth001"  # what somebody wears who only shows a helmet or a cloak
CROWD, TOGETHER = 24, 8  # so many of those who come later are drawn at most, and so many meters are between two groups of them that get words of their own
number = itertools.count(1)


class Piece(NamedTuple):
    """One thing that is shown"""
    thing: dict  # as the page takes it
    low: tuple  # its box where it stands, in meters
    high: tuple
    facts: list = []  # [name, value, a color or nothing, a picture or nothing]
    notes: list = []
    voice: tuple | None = None  # (table, row) that says how it sounds
    portrait: str = ""  # the picture that players see when they talk to them, as a file of the page
    tells: list = []  # [title, words]: what one doesn't see on somebody, see TELLS
    plan: Callable | None = None  # lays out what somebody has with them, see Stage.planned. Only asked for whoever is shown alone
    view: list | None = None  # from where one looks at it first, if it is shown alone: [turned to the side, down] in degrees

    def in_short(self, number):
        """One line about it, among others"""
        name, (_, value, *color) = self.thing.get("name") or str(number), self.facts[0] if self.facts else ("", "")
        return [name, value, *((color or [""])[:1] + [self.portrait] if self.portrait else color[:1])]


def told_of(fields):
    """What libraries know about somebody, or about an item, that one doesn't see: [[title, words]], see TELLS"""
    return [list(one) for tells in TELLS for one in tells(fields)]


def in_one(tells):
    return "; ".join(f"{title}: {words}" for title, words in tells)


def adjusted(entry):
    """What the toolset's window Adjust Location does to a look besides its spot: {"scale": [x, y, z], "tilt": degrees [like a top, to its front, to its left], "off": meters},
    as far as it does"""
    look, out = next(iter(entry.get("VisTransformList") or ()), {}), {}
    for name, field, usual in (("scale", "Scale", 1), ("tilt", "Rotate", 0), ("off", "Translate", 0)):
        values = [round(float((look.get(field + axis) or {}).get("ValueTo", usual)), 3) for axis in "XYZ"]
        if values != [usual] * 3:
            out[name] = values
    return out


def sized(tilt=(0, 0, 0), off=(0, 0, 0), times=1):
    """How the toolset saves that something is tilted, moved beside its spot, and so many times as large"""
    still = lambda value: gff.Struct(0, TimerType=gff.Int(0), ValueTo=gff.Float(value), LerpType=gff.Int(0))
    return gff.List([gff.Struct(6, Scope=gff.Int(0), AnimationSpeed=still(1), **{f"{what}{axis}": still(value) for what, values in (("Scale", [times] * 3), ("Rotate", tilt), ("Translate", off)) for axis, value in zip("XYZ", values)})])

AFTER = Hook("scenes.AFTER", tools=False)  # libraries that know after which picture an item was built: after(its fields) -> [(title, PIL.Image)], shown beside it, for whoever compares the two
TELLS = Hook("scenes.TELLS")  # libraries that know more about somebody or an item than one sees: tells(entry) -> [(title, words)] for the card beside the picture
SEE_THROUGH = Hook("scenes.SEE_THROUGH", tools=False)  # libraries that know through whom one sees in the game, which no model says: clear(entry) -> bool. The preview draws them so
def alike(move):
    """The names of a movement in a model: those of a creature that is one whole model begin with c, and such a one lies there as "cdead" -> (its name, others in their order)"""
    return (move, f"c{move}", *(["cdead"] if move == "deadbck" else ())) if move else ()


WAITS = ["pause1", "cpause1"]  # all the movements that somebody needs who isn't there yet
COMES = Hook("scenes.COMES")  # libraries that know who isn't there yet, but will come: comes(the fields of a .git) -> [(blueprint, x, y, z, where they look to in degrees from north against the clock, words such as "Ambush 1, at once")]
SHOWS = Hook("scenes.SHOWS", tools=False)  # libraries that let texts appear for a moment: shows(the fields of a .are, of its .git) -> [{"text", "how", "at", "seconds", "color": "#ff8800", "fades", "chat", "title", "when": in words, "spot": [x, y, z]}], the newest one last, see previewer/page/messages.js
REELS = Hook("scenes.REELS", tools=False)  # libraries that have films in an area: reels(the fields of a .are, of its .git) -> [{"name", "when": in words, "lasts", "black", "actors": {number: [x, y, z]}, "moments": [{"do", "from", "for", ...}]}], see previewer/page/reel.js
LETTERS = Hook("scenes.LETTERS", tools=False)  # letters of one's own on the screen: letters(font, text) -> what somebody reads there, "" if it is only a picture, None if the font isn't theirs. A script writes them with characters that mean nothing by themselves
LINES = Hook("scenes.LINES")  # libraries that draw ways and spots onto an area when somebody asks to see them, "Old Crypt > patrols": lines(the words behind the >, the files, haks, the area) -> None if they mean something else, or
# ([{"who", "said", "night", "stops": [[x, y, z, words, the way it points if that counts]], "ways": [[[x, y, z]]], "gaps": the same for where no way leads, "lost": [[x, y, z, words]]}], [what to say])
POSERS = Hook("scenes.POSERS")  # libraries that know how somebody who was placed is seen: poser(entry, the placeables and waypoints of the area) -> (the name of a movement or "", the thing they sit on or None, or {"X", "Y", "Z", "Bearing"} of where they lie)


def lined(lines, are, room=12.0, least=40.0):
    """What the page needs for an area with such lines on it: seen from above, and as near as all of them allow. are: the fields of the area"""
    spots = [spot[:2] for one in lines for way in (one["stops"], one["lost"], *one["ways"], *one["gaps"]) for spot in way]
    if not spots:
        return {}
    box = []
    for n, side in enumerate((int(are["Width"]) * TILE, int(are["Height"]) * TILE)):
        low, high = min(spot[n] for spot in spots) - room, max(spot[n] for spot in spots) + room
        low, high = (low, high) if high - low >= least else ((low + high - least) / 2, (low + high + least) / 2)
        box.append((max(0.0, low), min(float(side), high)))
    return {"lines": lines, "view": [12, 62], "shot": [1100, 760], "size": [[box[0][0], box[1][0], 0], [box[0][1], box[1][1], 6.0]]}


PLANS = Hook("scenes.PLANS")  # libraries that lay out what belongs to somebody, each thing in its place and with its picture: plan(the Stage, their fields) -> what planned() describes, or None

DOLLS = {}  # {(what they were made with, who): as in Stage.creature}: a wish has a new Stage for each of its steps, and putting somebody together takes half a second
LOOKLESS = (".are", ".git", ".gic", ".ifo", ".dlg", ".jrl", ".fac", ".itp", ".nss", ".ncs", ".utc")


@functools.lru_cache(maxsize=24)
def table_in(data):
    """Only to be read"""
    return hakbox.Table(data)


class Stage:
    """Converts and keeps what the scenes need. folder: of the page; files: {name: bytes} that are in no hak yet, own: those of the module"""
    def __init__(self, folder, haks=(), files=None, own=None):
        self.folder, self.haks, self.files, self.own = Path(folder), tuple(haks), files or {}, own or {}
        for name in ("models", "scenes"):
            (self.folder / name).mkdir(parents=True, exist_ok=True)
        self.pictures = stage.Pictures(self.folder / "pictures", self.files, haks)
        self.tables, self.dolls, self.there = {}, {}, set()
        self.mark = repr((tilebook.stamps(haks), haks, stage.VERSION))

    @functools.cached_property
    def print(self):
        """Another one if something may look otherwise: a hak, a file that is in none yet, an item of the module"""
        loose = {**{name: data for name, data in self.own.items() if name.endswith(".uti")}, **terrain.over, **self.files}
        return hashlib.sha1(repr((self.mark, str(self.folder), sorted((name, hashlib.sha1(data).hexdigest()) for name, data in loose.items() if name[-4:] not in LOOKLESS))).encode()).hexdigest()

    # ---- what the game would read ------------------------------------------------------------------
    def table(self, name):
        if name not in self.tables:
            data = self.pictures.find(f"{name}.2da")
            if data is None:
                raise ValueError(f"There is no {name}.2da")
            self.tables[name] = table_in(data)
        return self.tables[name]

    def row(self, name, row):
        """{COLUMN: cell}, empty if there is no such row"""
        table = self.table(name)
        return {column.upper(): cell for column, cell in zip(table.columns, table.rows[row])} if 0 <= row < len(table.rows) else {}

    def fields(self, file):
        """Of a blueprint, or None"""
        data = self.data_of(file)
        return load_gff(data)[0] if data else None

    def data_of(self, file):
        """The bytes of any file, as the module, the haks or the game have it, or None"""
        return self.files.get(file) or self.own.get(file) or self.pictures.find(file)

    def sound_file(self, name):
        return self.pictures.find(f"{name}.wav") or gamesounds.data_of(name, self.haks)

    def item(self, code):
        return self.fields(f"{code.lower()}.uti") if code else None

    def light(self, row):
        """The color of a lamp, up to 2"""
        cells = self.row("lightcolor", row)
        return [round(float(cells[name] or 0), 3) for name in ("RED", "GREEN", "BLUE")] if cells else [1, 1, 1]

    # ---- models for the page ---------------------------------------------------------------------------
    def model(self, name, still=False, mirrors="", moves="all"):
        """-> (its file, {size: [low, high], moves: [names], spots: {end of a node's name: [x, y, z, radius]}}). still: a tile, where nothing moves"""
        name = name.lower()
        own = f"{name}.mdl" in self.files
        brought = not still and self.brought(name)
        code = hashlib.sha1(repr((name, still, mirrors, moves, self.print if own else "", self.mark, *(["odd"] if brought else []))).encode()).hexdigest()[:20]  # the same shape in iron has pictures of the same names
        path, about = self.folder / "models" / f"{code}.glb", self.folder / "models" / f"{code}.json"
        if about.exists() and path.exists() and self.whole(path):
            for file in (path, about) if time.time() - path.stat().st_mtime > 1800 else ():
                file.touch()  # so that nobody tidies it away before the scene is written
            return f"models/{path.name}", json.loads(stage.kept(about))
        model = self.pictures.model(name)
        what = [] if still else stage.moves_of(model, self.pictures, None if moves == "all" else moves)
        spots = {}
        if still:
            where = stage.whole_places(model)
            for node in list(model.nodes):
                if (end := node.name.lower()[-3:]) in ("ml1", "ml2", "sl1", "sl2"):  # what burns there is said by the area
                    spots[end] = [round(v, 3) for v in where[node.name.lower()][0]] + [stage.number(node, "radius", 7)]
                    model.nodes.remove(node)
        size = stage.sized(model)
        stage.keep(path, stage.exported(model, self.pictures, what, mirrors=mirrors, still=still, odd=motionsense.of_model(model, what) if brought else None))
        told = {"size": [[round(v, 3) for v in side] for side in size], "moves": [move[0] for move in what], "spots": spots, "void": still and self.is_void(model),
                "missing": self.missing(model) if own else []}
        stage.keep(about, json.dumps(told))
        return f"models/{path.name}", told

    def brought(self, name):
        """Whether somebody made this model: they may still mend how it moves. The game's own are as they are"""
        return f"{name}.mdl" in self.files or any(f"{name}.mdl" in hak for hak in self.pictures.haks)

    def whole(self, path):
        """Whether a model that was made before is still good: all of it, with all its pictures"""
        pictures, names = self.folder / "pictures", stage.named_in(path)
        self.there = self.there or {file.name for file in pictures.iterdir()}
        return names is not None and all(name in self.there or (pictures / name).exists() for name in names)

    def missing(self, model):
        """[what to say about pictures that are nowhere]"""
        names = {str((node.values.get("bitmap") or ["null"])[0]).lower() for node in model.nodes if stage.is_seen(node)} - {"", "null"}
        return [f"The picture {name} is nowhere, so what should have it is white" for name in sorted(names) if not self.pictures.look(name)]

    def is_void(self, model):
        """Whether a tile is only the darkness between the rooms"""
        files = {look.file for node in model.nodes if stage.is_seen(node) if (look := self.pictures.look(str((node.values.get("bitmap") or [""])[0])))}
        return len(files) < 3 and all(max(ImageStat.Stat(Image.open(self.folder / "pictures" / file).convert("RGB")).mean) < 8 for file in files)

    def kept(self, model, moves=(), mirrors=""):
        """The same for a model that was put together here -> (its file, its box)"""
        data = stage.exported(model, self.pictures, moves, mirrors=mirrors, odd=motionsense.of_model(model, moves) if moves and self.brought(model.name.lower()) else None)
        path = self.folder / "models" / f"{hashlib.sha1(data).hexdigest()[:20]}.glb"
        if not path.exists():
            stage.keep(path, data)
        return f"models/{path.name}", stage.sized(model)

    def somebody(self, moves=("pause1",)):
        """A person in plain clothes, as the one who plays"""
        plain = self.item(CLOTHES)
        return self.creature({"Appearance_Type": 6, "Equip_ItemList": [Worn(doll.CHEST, plain)] if plain else []}, moves=[*moves])

    def person(self):
        """Somebody to compare a size with"""
        return self.somebody().thing["model"]

    # ---- one of each kind ----------------------------------------------------------------------------------
    def creature(self, fields, name="", moves=None, start=""):
        """It looks to the south, to whoever looks at the page"""
        key = repr((sorted((k, str(v)) for k, v in fields.items() if k.startswith(("Appearance", "BodyPart", "ArmorPart", "xBodyPart", "xArmorPart", "Color_", "Wings", "Tail", "Gender", "Phenotype", "Equip_"))), moves))
        if key not in self.dolls and (old := DOLLS.get((self.print, key))) and (self.folder / old[1]).exists() and self.whole(self.folder / old[1]):
            self.dolls[key] = old
        if key not in self.dolls:
            made = doll.creature(fields, self, moves)
            file, (low, high) = self.kept(made.model, made.moves, doll.MIRROR if made.mirrors == "default" else made.mirrors)
            self.dolls[key] = made._replace(model=None, moves=[move[0] for move in made.moves]), file, low, high
            if len(DOLLS) > 300:
                DOLLS.clear()
            DOLLS[self.print, key] = self.dolls[key]
        made, file, low, high = self.dolls[key]
        thing = {"model": file, "turn": 180, "looks": 180, "name": name or made.look, "start": next((move for move in alike(start) if move in made.moves), made.start), **({"clear": True} if any(clear(fields) for clear in SEE_THROUGH) else {})}
        return Piece(thing, (-high[0], -high[1], low[2]), (-low[0], -low[1], high[2]), [["Height", f"{high[2] - max(0, low[2]):.2f} m"]], made.notes,
                     ("soundset", fields.get("SoundSetFile", 0xFFFF)), self.portrait(fields), told_of(fields), functools.partial(self.planned, fields))

    def planned(self, fields):
        """What lies beside somebody as a plan, for the page and for the phone: {"title", "wide", "high" (in squares), "places": [{"at": [x, y, wide, high] in squares, "name": of the place, "told": [sentences],
        "beside": [-1 left or 1 right of the figure, the how-manieth from above], if they shall stand around it in a wide window, and if something lies there "what": its name, "picture": see flat, "key": its row
        in the list of the page, which shows it alone}]}, or None"""
        return next((plan for make in PLANS if (plan := make(self, fields))), None)

    def portrait(self, fields):
        """The portrait of a creature, by its row of portraits.2da or by its own name, or "" """
        number = int(fields.get("PortraitId", 0xFFFF))
        try:
            name = str(self.row("portraits", number).get("BASERESREF") or "") if number < 0xFFFE else str(fields.get("Portrait", "")).removeprefix("po_")
        except ValueError:  # a made-up game without that table
            return ""
        look = next((look for size in "hlm" if (look := self.pictures.look(f"po_{name}{size}"))), None) if name else None
        return f"pictures/{look.file}" if look else ""

    def flat(self, picture, clear=False):
        """A picture as it is, for the page: as {"picture": ...} among what can be read there, in a fact or in a plan -> its file. clear: one sees through it where it is empty"""
        picture = picture.convert("RGBA" if clear else "RGB")
        file = f"{hashlib.sha1(repr(picture.size).encode() + picture.tobytes()).hexdigest()[:20]}.{'png' if clear else 'jpg'}"
        if not (self.pictures.folder / file).exists():
            stage.saved(picture, self.pictures.folder / file, *(("PNG",) if clear else ("JPEG",)), **({} if clear else {"quality": 92}))
        return f"pictures/{file}"

    def letters(self, file):
        """The letters of the game as a file for the page, or "" """
        if not (data := self.data_of(file)):
            return ""
        to = self.pictures.folder / f"{hashlib.sha1(data).hexdigest()[:20]}.ttf"
        if not to.exists():
            to.parent.mkdir(parents=True, exist_ok=True)
            to.write_bytes(data)
        return f"pictures/{to.name}"

    def waiting(self, are):
        """The fact that tells what players see while an area loads, or none where the game takes any of its own. are: the fields of its .are"""
        try:
            name = str(self.row("loadscreens", int(are.get("LoadScreenID", 0))).get("BMPRESREF") or "").lower()
        except ValueError:  # a made-up game without that table
            return []
        file = next((file for ending in ("dds", "tga") if name and self.pictures.find(file := f"{name}.{ending}")), "")
        return [["Loading screen", "", "", self.flat(loadpane.unfolded(read_picture(self.pictures.find(file), file))), "wide"]] if file else []

    def placeable(self, fields, name=""):
        cells = self.row("placeables", int(fields.get("Appearance", 0)))
        if not cells.get("MODELNAME"):
            raise ValueError(f"placeables.2da has no look {fields.get('Appearance')}")
        file, about = self.model(cells["MODELNAME"])
        state = STATES[int(fields.get("AnimationState", 0) or 0) % len(STATES)]
        low, high = map(tuple, about["size"])
        thing = {"model": file, "looks": 180, "name": name, "start": next((move for move in (state, "default", "on") if move in about["moves"]), None)}
        if cells.get("LIGHTCOLOR"):
            thing["lamp"] = [*(float(cells.get(f"LIGHTOFFSET{axis}") or 0) for axis in "XYZ"), *self.light(int(cells["LIGHTCOLOR"])), 10]
        facts = [["Size", " × ".join(f"{b - a:.2f}" for a, b in zip(low, high)) + " m"]]
        if {"open", "close"} <= set(about["moves"]):
            facts.append(["Opens", "yes"])
        if thing.get("lamp"):
            facts.append(["Gives light", "yes", hex_of(thing["lamp"][3:6])])
        return Piece(thing, low, high, facts, about.get("missing", []), None if fields.get("Static", 1) else ("placeableobjsnds", cells.get("SOUNDAPPTYPE") or 0))

    def door(self, fields, name=""):
        kind = int(fields.get("Appearance", 0) or 0)
        model = self.row("doortypes", kind).get("MODEL") if kind else self.row("genericdoors", int(fields.get("GenericType_New", fields.get("GenericType", 0)) or 0)).get("MODELNAME")
        if not model:
            raise ValueError("Its tileset gives this door its look, so there is nothing to show")
        file, about = self.model(model)
        low, high = map(tuple, about["size"])
        start = {0: "closed", 1: "opened1", 2: "opened2"}.get(int(fields.get("AnimationState", 0) or 0), "closed")
        return Piece({"model": file, "name": name, "start": start if start in about["moves"] else None}, low, high)

    def any(self, name, title=""):
        """A model of the game by its file name"""
        file, about = self.model(name, mirrors=doll.MIRROR if name.startswith("c_") else "")
        low, high = map(tuple, about["size"])
        thing = {"model": file, "name": title or name, "start": next((move for move in ("cpause1", "pause1", "default", "on", "animloop01") if move in about["moves"]), None)}
        if name.startswith(("c_", "p")) and not name.startswith("plc"):  # creatures look to the north
            thing["looks"] = 180
            thing["turn"], low, high = 180, (-high[0], -high[1], low[2]), (-low[0], -low[1], high[2])
        return Piece(thing, low, high, [["Size", " × ".join(f"{b - a:.2f}" for a, b in zip(low, high)) + " m"]], about.get("missing", []))

    def effect(self, name, title=""):
        """The light of a spell, in the middle of what it does. It is as large as what it gives off gets"""
        file, about = self.model(name)
        wide = 0.6
        for node in modeltext.read(self.pictures.find(f"{name}.mdl")).nodes:
            one = lambda word: (node.numbers(word, (0,)) or [0])[0]
            if node.kind == "emitter" and str((node.values.get("texture") or ["null"])[0]).lower() != "null":
                wide = max(wide, max(one("sizestart"), one("sizeend")) / 2 + max(0, one("velocity") * min(1.5, max(0, one("lifeexp")))) * (0.8 if one("spread") else 0.2), math.hypot(one("xsize"), one("ysize")) / 200)
        wide = min(5.0, wide)
        start = next((move for move in ("impact", "cast01", "conjure01", "travel01", "duration", "cessation") if move in about["moves"] and not (move == "impact" and "duration" in about["moves"])), None)
        since = {"since": 2} if start == "duration" else {}  # what stays is seen as it is after a while: a slow one has given off nothing yet at its beginning
        return Piece({"model": file, "name": title or name, "start": start} | since, (-wide, -wide, 0), (wide, wide, max(1.6, wide)), [["Moment", title]], about.get("missing", []))

    def carried(self, fields, name=""):
        """An item: a weapon or shield on its own, clothes on somebody, all else as the picture it has in the inventory"""
        base = wardrobe.base_items(self.haks).get(int(fields.get("BaseItem", -1)), {})
        kind = str(base.get("label") or "").lower()
        slot = {"armor": doll.CHEST, "helmet": doll.HEAD, "cloak": doll.CLOAK}.get(kind)
        if slot:
            entry = copy.copy(fields)
            clothes = [Worn(doll.CHEST, plain)] if slot != doll.CHEST and (plain := self.item(CLOTHES)) else []
            piece = self.creature({"Appearance_Type": 6, "Equip_ItemList": [Worn(slot, entry), *clothes]}, name)
            return piece._replace(facts=dyes_of(fields, self.haks), tells=told_of(fields), plan=None)
        names = [n for n in [*doll.models_of(fields, self.haks), doll.glow_of(fields, self)] if n and self.pictures.find(f"{n}.mdl")]
        if not names:
            return self.card(fields, name or kind)._replace(tells=told_of(fields))
        whole = modeltext.Model("thing")
        root, hand = modeltext.Node("dummy", "thing", None), modeltext.Node("dummy", "hand", "thing")
        whole.nodes = [root, hand]
        hand.values["orientation"] = UPRIGHT
        for n in names:
            stage.joined(whole, self.pictures.model(n), "hand")
        low, _ = stage.sized(whole)
        hand.values["position"] = [0, 0, 0.03 - low[2]]
        file, (low, high) = self.kept(whole, (), doll.MIRROR)
        after = [[title, "", "", self.flat(picture), "wide"] for known in AFTER for title, picture in known(fields)]
        return Piece({"model": file, "name": name}, low, high, [["Length", f"{high[2] - low[2]:.2f} m"], *after], tells=told_of(fields), view=[-12, 9] if after else None)  # a find with a story looks like any other sword

    def card(self, fields, name):
        """The picture it has in the inventory"""
        look = doll.lying(fields, self)
        if not look:
            raise ValueError(f"The game has no model and no picture for {name}")
        wide, high = (side / modelbox.SLOT * 0.2 for side in look.size)  # 20 cm for each square
        return Piece({"card": self.flat(look, clear=True).rpartition("/")[2], "wide": wide, "high": high, "name": name}, (-wide / 2, -0.01, 0), (wide / 2, 0.01, high + 0.03))

    def picture(self, file):
        """A picture as it lies in its file, one meter wide or high"""
        name, _, ending = file.rpartition(".")
        if (data := self.data_of(file)) is None:
            raise ValueError(f"There is no picture {file}")
        its = modelbox.dyed(*modelbox.painted(name, data), {"skin": 3, "hair": 5}) if ending == "plt" else read_picture(data, f".{ending}")
        return self.card_of(its, file, clear=True)

    def card_of(self, picture, name, clear=False):
        """A picture that stands there by itself, one meter wide or high"""
        wide, high = (side / max(picture.size) for side in picture.size)
        return Piece({"card": self.flat(picture, clear=clear).rpartition("/")[2], "wide": wide, "high": high, "name": name, "size": [*picture.size]}, (-wide / 2, -0.01, 0), (wide / 2, 0.01, high),
                     [["Size", " × ".join(map(str, picture.size))]])

    # ---- scenes ------------------------------------------------------------------------------------------------
    def together(self, name, title, pieces, said="", state="preview", **more):
        """Things side by side"""
        x, highest, things, tags = 0.0, 0.0, [], []
        for piece in pieces:
            wide = piece.high[0] - piece.low[0]
            things.append(piece.thing | {"at": [round(x - piece.low[0], 3), 0, 0]})
            tags.append([x - piece.low[0] if piece.low[0] < 0 < piece.high[0] else x + wide / 2, max(piece.low[1], -0.8), 0, piece.thing.get("name") or ""])
            x += wide + LYING[0 if wide < 0.3 else 1 if wide < 2 else 2]
            highest = max(highest, piece.high[2])
        middle = (x - LYING[0 if wide < 0.3 else 1 if wide < 2 else 2]) / 2
        for thing in things:
            thing["at"][0] = round(thing["at"][0] - middle, 3)
        box = [[-middle, min(p.low[1] for p in pieces), 0], [middle, max(p.high[1] for p in pieces), highest]]
        facts = [*([["", "", "", pieces[0].portrait]] if pieces[0].portrait else []), *pieces[0].facts, *pieces[0].tells] if len(pieces) == 1 else [
            p.in_short(n) for n, p in enumerate(pieces, 1)][:12] + [[p.in_short(n)[0], in_one(p.tells)] for n, p in enumerate(pieces, 1) if p.tells][:12]
        words = [[piece.thing.get("name") or "", in_one(piece.tells)] for piece in pieces if piece.tells]
        more |= {"tells": words} if words else {}  # once more by itself, for who compares results
        scene = {"title": title, "said": said, "state": state, "things": things, "size": box, "facts": facts, "notes": [note for p in pieces for note in p.notes]}
        if len(pieces) > 2:
            scene["view"] = [-12, 9]  # nearly from the front, or the last ones are small and hide one another
        if len(pieces) > 1:
            scene["tags"] = [[round(tag[0] - middle, 3), round(tag[1], 3), 0, tag[3]] for tag in tags]
        if len(pieces) == 1:
            scene |= {"view": pieces[0].view} if pieces[0].view else {}
            scene["heard"] = self.heard(*pieces[0].voice) if pieces[0].voice else None
            more |= {"plan": plan} if pieces[0].plan and (plan := pieces[0].plan()) else {}
        if highest > BIG and not any("pause1" == p.thing.get("start") for p in pieces):
            scene["person"] = self.person()
        return self.written(name, scene | more)

    def acted(self, name, title, things, seconds, best, box, said="", state="preview", **more):
        """A scene that is played again and again, as previewer/page/acting.js says. things: as together() makes them, with acts, seen, on and flies; seconds: how long a round takes; best: when one sees most of it, for the small picture; box: [[x, y, z], [x, y, z]] in meters"""
        return self.written(name, {"title": title, "said": said, "state": state, "things": things, "round": seconds, "size": box} | more | {"magic": best})

    # ---- sounds ------------------------------------------------------------------------------------------------
    def sound(self, data, packed=False):
        """Keeps a sound for the page -> its file, or None if nobody can play it. A browser knows .mp3, but not the packed .wav of the game. packed: the page unpacks that itself (earshot.js), a hundred times as
        fast: 25 s of rain took two seconds here"""
        data = data.removeprefix(wavebox.MARK)
        plain, ending = packed or data[:4] == b"RIFF" and data[20:22] == b"\1\0", "wav" if data[:4] == b"RIFF" else "mp3"
        path = self.folder / "sounds" / f"{'packed_' * packed}{hashlib.sha1(data).hexdigest()[:20]}.{ending}"
        if not path.exists():
            path.parent.mkdir(exist_ok=True)
            try:
                stage.keep(path, data if plain or ending == "mp3" else wavebox.written(wavebox.read(data)))
            except ValueError:
                return None
        return f"sounds/{path.name}"

    def voices_of(self, names):
        """[[what it is, [files]]] from {what it is: names of sounds}"""
        out = []
        for what, some in names.items():
            files = [self.sound(data) for name in dict.fromkeys(filter(None, some)) if (data := self.pictures.find(f"{name.lower()}.wav") or gamesounds.data_of(name))]
            if files := [file for file in files if file]:
                out.append([{"battlecry": "Battle cry", "select": "Selected"}.get(what, what.capitalize()), files])
        return out

    def heard(self, table, row):
        """How a creature or a placeable sounds, from its row in soundset.2da or placeableobjsnds.2da"""
        try:
            cells = self.row(table, int(row))
            if table == "soundset":
                entries = gamesounds.read_set(self.pictures.find(f"{str(cells.get('RESREF')).lower()}.ssf") or b"SSF V1.0" + bytes(32))
                return self.voices_of({what: [entries.get(n, ("",))[0] for n in numbers] for what, numbers in gamesounds.KINDS.items()})
            return self.voices_of({what: [cells.get(column)] for what, column in (("opens", "OPENED"), ("closes", "CLOSED"), ("used", "USED"), ("breaks", "DESTROYED"), ("locked", "LOCKED"))})
        except (ValueError, struct.error):
            return []

    def listen(self, title, rows, **more):
        """A list to listen to. rows: take: what a tool gets, name, from, like, data: the file, wave, loop, parts, variants: names of others of the game like it,
        says: {when: names of sounds} of a whole voice"""
        shown = []
        for row in rows:
            files = [[name, self.sound(data)] for name in row.get("variants", ())[:9] if (data := gamesounds.data_of(name, self.haks))]
            one = {**row, "data": None, "near": None, "file": self.sound(row["data"]), "variants": [pair for pair in files if pair[1]], "says": self.voices_of(row.get("says") or {}), "like": None if row.get("says") else row.get("like")}
            shown.append({key: value for key, value in one.items() if value not in (None, [], False)})
        return self.written(title, {"title": title, "state": "sounds", "sounds": shown} | more)

    def choice(self, title, rows, key, more="", changes=False, **about):
        """Several pictures side by side, of which the user takes one. rows: [(picture, what it is)], key: what the page sends with the number that they take, more: the words of a button for others,
        changes: they can have one of them changed, with words of their own"""
        parts = [{"by": str(n), "picture": self.flat(picture), "text": words, "take": [str(n), "Take this one"]} | ({"change": "Change this one"} if changes else {}) for n, (picture, words) in enumerate(rows, 1)]
        return self.written(title, {"title": title, "state": "choose", "choose": key, "read": [*parts, *([{"take": ["more", more]}] if more else [])]} | about)

    def windowed(self, code):
        """A window of the module's own, with all that it takes to draw it as the game does, see windowbook.py"""
        return windowbook.pictured(windowbook.page(self.data_of(f"{code}.jui"), code), self, read_picture)

    def written(self, name, scene):
        """-> its id. The page reads the file"""
        code = f"{''.join(c if c.isalnum() else '_' for c in colortext.plain(name).lower())[:32]}-{int(time.time()):x}{next(number):x}"
        name = colortext.plain(name)
        scene = {"id": code, "name": name, "flags": flags.carried_on(self.folder, name, scene.get("things") or ())} | colortext.shown(scene)
        stage.keep(self.folder / "scenes" / f"{code}.json", json.dumps({k: v for k, v in scene.items() if v not in (None, "", [])}, ensure_ascii=False))
        return code

    # ---- areas and tilesets ------------------------------------------------------------------------------------------
    def ground(self, tiles, tileset, lights=None, solid=False):
        """[(x, y, tile, quarter turns, meters up)] -> (the tiles for the page, lamps, flames, its box in meters). lights: {(x, y): (main 1, main 2, source 1, source 2)}, rows of
        lightcolor.2da; None: as in a new area. solid: also the tiles of nothing but black rock, which only hide what is behind them"""
        rows, lamps, flames, seen, top, floors = {}, [], [], [], 4, {}
        usual = (MAIN, SECOND, SOURCE, SOURCE) if tileset.interior else (0, 0, 0, 0)
        for x, y, tile, turns, up in tiles:
            if not (name := tileset.models.get(tile)):
                continue
            try:
                file, about = self.model(name, still=True)
            except (ValueError, KeyError, IndexError):  # a tile whose model is missing or broken leaves a hole, as in the game
                continue
            if about["void"] and not solid:
                continue
            middle, top = ((x + 0.5) * TILE, (y + 0.5) * TILE), max(top, up + min(12, about["size"][1][2]))
            seen.append((x, y))
            rows.setdefault(file, []).append([*middle, round(up, 3), turns])
            if not tileset.interior:
                floors[file] = walk.floor_of(name, self.haks)
            for end, row in zip(("ml1", "ml2", "sl1", "sl2"), (lights or {}).get((x, y), usual)):
                if not row or end not in about["spots"]:
                    continue
                a, b, c, radius = about["spots"][end]
                for _ in range(turns):
                    a, b = -b, a
                at = [round(middle[0] + a, 2), round(middle[1] + b, 2), round(up + c, 2)]
                if end[0] == "m":
                    lamps.append([*at, *self.light(row), radius])
                else:
                    flames.append({"model": self.model(FLAME)[0], "at": at, "start": str(row)})
        xs, ys = [x for x, _ in seen] or [0], [y for _, y in seen] or [0]
        box = [[min(xs) * TILE, min(ys) * TILE, 0], [(max(xs) + 1) * TILE, (max(ys) + 1) * TILE, round(top, 1)]]
        usual = Counter(floor for floor in floors.values() if floor is not None).most_common(1)[0][0] if any(floors.values()) else 0
        higher = {file: usual if floor is None else floor for file, floor in floors.items()}  # where the eye of a camera is counted from, see world.js: into
        return [{"model": file, "spots": spots} | ({"floor": higher[file]} if higher.get(file) else {}) for file, spots in rows.items()], lamps, flames, box

    def area(self, name, title, are, git, tileset, stands=None, down=38, news=None, behind=13, coming=True, **words):
        """A whole area. are and git: the fields of its files. stands: (x, y, height, direction) of a player: then it is seen from behind them, so many meters away and so many degrees from above.
        news: changes.News, what the page marks as new, coming: whether those are shown, too, who aren't there yet. A player who stands there never sees them"""
        wide, high = int(are["Width"]), int(are["Height"])
        spots = [((i % wide, i // wide), tile) for i, tile in enumerate(are["Tile_List"])]
        lights = {spot: tuple(int(tile.get(f"Tile_{word}", 0)) for word in ("MainLight1", "MainLight2", "SrcLight1", "SrcLight2")) for spot, tile in spots}
        tiles = [(*spot, int(tile["Tile_ID"]), int(tile["Tile_Orientation"]) % 4, int(tile.get("Tile_Height", 0)) * tileset.step) for spot, tile in spots]
        ground, lamps, flames, box = self.ground(tiles, tileset, lights, solid=bool(stands))
        things, notes = [*flames], []
        strolls = ways.strolling(self.own, name, self.haks) if f"{name}.git" in self.own else {}
        walkers = [(entry, ["walk", "cwalk", *(one[3]["does"] for when in ("day", "night") for one in its[when] if len(one) > 3 and one[3]["does"])])
                   for n, entry in enumerate(git.get("Creature List", ())) if (its := strolls.get(f"creature/{n}"))]
        for kind, entry in placed(git):
            try:
                things.append(self.standing(kind, entry, [*git.get("Placeable List", ()), *git.get("WaypointList", ())], next((moves for one, moves in walkers if one is entry), ())))
            except (ValueError, KeyError, IndexError) as err:
                notes.append(f"{palette_name(entry)}: {err}")
        later, tags, who, broken = self.coming(git) if coming and not stands else ([], [], [], [])
        things, notes = things + later, notes + broken
        for thing in things:
            if lamp := thing.pop("lamp", None):
                lamps.append([thing["at"][0] + lamp[0], thing["at"][1] + lamp[1], thing["at"][2] + lamp[2], *lamp[3:]])
        if stands:
            *at, way = stands
            things += [] if "heart" in words else [self.somebody().thing | {"at": at, "turn": way, "name": ""}]  # at the heart of a scene nobody else stands before the camera
            words |= {"eye": [*at, way, down, behind], "shot": [960, 600]}
        if news:
            words["news"] = news.for_page(things, tileset.step)
        if words.get("rooms"):
            where = lambda kind: [(thing["at"][0], thing["at"][1]) for thing in things if thing.get("is", ("",))[0] == kind]
            words["room"] = main_room(words["rooms"], where("creature") or where("coming"))
        tags = tags + [stop[:4] for one in words.get("lines", ()) for stop in (*one["stops"], *one["lost"])]
        if shows := [one for show in SHOWS for one in show(are, git)]:
            words["shows"] = shows
            tags = tags + [[*one["spot"], f"Text: {colortext.plain(one['text']).splitlines()[0][:34]}"] for one in shows if one.get("spot") and not stands]
        if reels := [one for reel in REELS for one in reel(are, git, self.folder)]:
            words["reels"] = reels
        if tags:
            words["tags"] = tags
        if heard := earshot.of_area(self, git, are):
            words["earshot"] = heard
        light, fixed = lights_of(are, tileset)
        for time, dome in self.domes(are).items():
            light[time] = light[time] | {"dome": dome}
        more = [[palette_name(entry), in_one(told)] for kind, entry in placed(git) if kind == "creature" and (told := told_of(entry))]
        return self.written(name, {"title": title, "area": name, "inside": bool(tileset.interior), "tiles": ground, "lamps": lamps, "things": things, "ground": "none", "size": box, "view": [28, 40],
                                   "light": light, "fixed": fixed, "notes": notes[:6], "facts": [["Size", f"{wide} × {high} tiles"], ["Tileset", tileset.title], *self.waiting(are), *[["" if n else "Pale: not there yet", line] for n, line in enumerate(who)], *more[:12]]} | ({"tells": more} if more else {}) | words)

    def coming(self, git):
        """Who isn't there yet, see COMES -> (the things as the page takes them, [[x, y, z, words]] beside those who come together, [who that is, in a line for each time], [what is wrong])"""
        groups, looks, things, told, wrong, some = [], {}, [], {}, [], [one for comes in COMES for one in comes(git)]
        for n, (code, x, y, z, turn, words) in enumerate(some):
            at, drawn = [round(float(value), 3) for value in (x, y, z)], n < CROWD
            if code not in looks:
                fields = self.fields(f"{code}.utc")
                looks[code] = {"name": palette_name(fields) if fields else code}
                try:
                    if not fields:
                        raise ValueError("no creature has that name")
                    looks[code] = self.creature(fields, looks[code]["name"], WAITS).thing if drawn else looks[code]
                except (ValueError, KeyError, IndexError) as err:
                    wrong.append(f"{looks[code]['name']}, who would come: {err}")
            its = next((group for group in groups if group[0] == words and any(math.dist(at[:2], other[:2]) < TOGETHER for other in group[2])), None)
            if not its and drawn:
                groups.append(its := (words, Counter(), []))
            for names in (told.setdefault(words, Counter()), *(its or ())[1:2]):
                names[looks[code]["name"]] += 1
            if its:
                its[2].append(at)
            if drawn and "model" in looks[code]:
                things.append(looks[code] | {"at": at, "turn": round(turn, 1), "is": ["coming", code, ""], "looks": round(turn) % 360, "comes": words})
        line = lambda words, names: f"{words}: {', '.join(name if many == 1 else f'{many} × {name}' for name, many in names.items())}"
        middle = lambda spots: [round(sum(spot[axis] for spot in spots) / len(spots), 2) for axis in range(3)]
        lines = [line(*one) for one in told.items()]
        return things, [[*middle(spots), line(words, names)] for words, names, spots in groups], [*lines[:8], *([f"{len(some) - CROWD} of them are not drawn"] if len(some) > CROWD else [])], wrong

    def skies(self, are):
        """{day, dusk, night: the name of the model that a player sees as the sky then}, empty if the area has none"""
        try:
            row = self.row("skyboxes", int(are.get("SkyBox", 0)) or -1)
        except ValueError:  # a game without that table
            return {}
        always = None if int(are.get("DayNightCycle", 0)) else "NIGHT" if int(are.get("IsNight", 0)) else "DAY"
        return {time: name.lower() for time in ("day", "dusk", "night") if (name := row.get(always or time.upper(), "").strip("*"))}

    def domes(self, are):
        """The same as files for the page. What is missing or broken is no sky, as in the game"""
        out = {}
        for time, name in self.skies(are).items():
            try:
                out[time] = self.model(name, still=True)[0]
            except (ValueError, KeyError, IndexError):
                continue
        return out

    def standing(self, kind, entry, around=(), moves=()):
        """A placed creature, placeable or door where it stands. around: the things and marks of the area: who sits on one of them, or lies there, is seen there. moves: what a creature does besides once somebody plays"""
        at = [round(float(entry.get(name, entry.get(name[0], 0)) or 0), 3) for name in ("XPosition", "YPosition", "ZPosition")]
        name = palette_name(entry)
        if kind == "creature":
            pose, seat = posed(entry, around)
            piece = self.creature(entry, name, [*dict.fromkeys([*alike(pose), *WAITS, *(one for move in moves for one in alike(move))])], start=pose)
            turn = math.degrees(math.atan2(float(entry.get("YOrientation", 1)), float(entry.get("XOrientation", 0)))) - 90
            if seat is not None:
                at, turn = [round(float(seat.get(name, 0) or 0), 3) for name in "XYZ"], math.degrees(float(seat.get("Bearing", 0) or 0)) + 180
        else:
            piece = self.placeable(entry, name) if kind == "placeable" else self.door(entry, name)
            turn = math.degrees(float(entry.get("Bearing", 0) or 0))
        about = [kind, str(entry.get("TemplateResRef") or "").lower(), str(entry.get("Tag") or "")]
        return piece.thing | {"at": at, "turn": round(turn, 1), "is": about, "looks": round(turn + (0 if kind == "creature" else 180)) % 360} | adjusted(entry)  # a model of a thing looks to the south at first

    def lying(self, name, tileset, tiles):
        """A piece of ground by itself, for a small picture or at somebody's mouse. tiles: [(x, y, tile, quarter turns, meters up)]"""
        ground, _, flames, _ = self.ground(tiles, tileset)
        return self.written(name, {"title": name, "tiles": ground, "things": flames})

    def buildings(self, name, title, tileset, entries, **words):
        """Buildings of a tileset side by side"""
        x = y = deep = 0
        tiles, places, most = [], [], max(9, round(math.sqrt(sum((tileset.groups[e["group"]]["columns"] + 1) * (tileset.groups[e["group"]]["rows"] + 1) for e in entries)) * 1.5))
        for entry in sorted(entries, key=lambda e: -tileset.groups[e["group"]]["rows"]):
            info = tileset.groups[entry["group"]]
            if x and x + info["columns"] > most:
                x, y, deep = 0, y - deep - 1, 0
            for a, b, tile, turns, up in tilesense.group_tiles(tileset, entry["group"]):
                tiles.append((x + a, y - info["rows"] + b, tile, turns, up))
            places.append([x * TILE, (y - info["rows"]) * TILE, (x + info["columns"]) * TILE, y * TILE, entry["path"][-1], f"{info['columns']} × {info['rows']} tiles"])
            x, deep = x + info["columns"] + 1, max(deep, info["rows"])
        ground, lamps, flames, box = self.ground(tiles, tileset)
        light, fixed = lights_of(None, tileset) if tileset.interior else (None, False)  # houses are shown from the front, and out there that is the dark side
        return self.written(name, {"title": title, "tiles": ground, "lamps": lamps, "things": flames, "places": places, "tags": [[(p[0] + p[2]) / 2, p[1], 0, p[4]] for p in places], "shot": [960, 640] if len(places) > 6 else None, "size": box, "view": [-20, 42],
                                   "light": light, "fixed": fixed, "facts": [["Buildings", str(len(entries))], ["Tileset", tileset.title]]} | words)


def posed(entry, around):
    """How somebody who was placed is seen -> (the name of a movement or "", the thing on which they sit or lie, or None)"""
    return next((found for one in POSERS if (found := one(entry, around)) != ("", None)), ("", None))


class Worn(dict):
    """An item in a slot, as a file has it"""
    def __init__(self, slot, fields):
        super().__init__(fields)
        self.struct_id = slot


def main_room(rooms, people):
    """The number of the room that a picture shows first: where most people are, else the largest. rooms: [[number, what it is, its tiles]], people: [(x, y)] in meters"""
    where = [[int(x // TILE), int(y // TILE)] for x, y in people]
    return max(rooms, key=lambda room: (sum(spot in [*map(list, room[2])] for spot in where), len(room[2]), bool(room[1]), -room[0]))[0]


# ---- small helpers ------------------------------------------------------------------------------------------------------
def hex_of(color):
    """[r, g, b] up to 1, or more"""
    most = max(1, *color)
    return "#" + bytes(min(255, round(v / most * 255)) for v in color).hex()


def ints_of(value):
    """A color as a file has it: red comes last"""
    return "#" + bytes((int(value) & 255, int(value) >> 8 & 255, int(value) >> 16 & 255)).hex()


def lights_of(are, tileset):
    """-> ({day, dusk, night}, does it always stay the same) of an area, or of a new one with this tileset"""
    lights, fixed = colors_of(are, tileset)
    for name, light in lights.items():
        sky = "Moon" if name == "night" or fixed and are and int(are.get("IsNight", 0)) else "Sun"
        shadows = int(are.get(f"{sky}Shadows", 0)) * int(are.get("ShadowOpacity", 50)) if are else 0 if tileset.interior else 50
        lights[name] = light | {"from": SUN, "shade": round(shadows / 100, 2)} | ({"fog": haze(are, sky)} if are else {})
    return lights, fixed


def haze(are, sky):
    """What a player sees of the distance, in meters from the eye: "to" the clip distance, where all is fog and nothing is drawn any more. Fog begins a few
    meters before it, and earlier by its amount. With a sky one sees 90 m farther"""
    sky_box = int(are.get("SkyBox", 0)) > 0
    to = float(are.get("FogClipDist", 45)) + 90 * sky_box
    return {"color": ints_of(are.get(f"{sky}FogColor", 0)), "from": max(0, to - 5 - int(are.get(f"{sky}FogAmount", 0))), "to": to, "sky": sky_box}


def colors_of(are, tileset):
    if not are:
        if tileset.interior:
            return {name: HALL for name in ("day", "dusk", "night")}, True
        day, night = OUTSIDE["day"], OUTSIDE["night"]
    else:
        day, night = ({"around": ints_of(are.get(f"{sky}AmbientColor", 0)), "sun": ints_of(are.get(f"{sky}DiffuseColor", 0))} for sky in ("Sun", "Moon"))
        if not int(are.get("DayNightCycle", 0)):
            now = (night if int(are.get("IsNight", 0)) else day) | ({"sky": VOID} if tileset.interior else {"sky": NIGHT, "grid": "#a9bcff"} if int(are.get("IsNight", 0)) else {})
            return {name: now for name in ("day", "dusk", "night")}, True
    middle = lambda a, b: "#" + bytes((p + q) // 2 for p, q in zip(bytes.fromhex(a[1:]), bytes.fromhex(b[1:]))).hex()
    return {"day": day, "dusk": {name: middle(day[name], night[name]) for name in day}, "night": night}, False


def placed(git):
    for word, kind in (("Creature List", "creature"), ("Placeable List", "placeable"), ("Door List", "door")):
        for entry in git.get(word, []):
            yield kind, entry


def dyes_of(fields, haks=()):
    """[name, words, color] of the dyes of clothes"""
    out = []
    for layer in ("Metal 1", "Cloth 1", "Leather 1", "Metal 2", "Cloth 2", "Leather 2"):
        seen = colors.seen(layer, haks)[int(fields.get(f"{layer.replace(' ', '')}Color", 0))]
        out.append([layer, colors.called(seen), "#" + bytes(seen).hex()])
    return out
