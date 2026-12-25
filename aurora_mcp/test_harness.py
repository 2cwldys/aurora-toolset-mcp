"""Tests everything except the Windows layer, through a real MCP client and a pretend toolset."""
import asyncio
import contextlib
import io
import json
import math
import os
import re
from struct import pack as bits, unpack_from
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
import wave
import zipfile
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

HOME = Path(tempfile.mkdtemp())
for sub in ("hak", "tlk", "modules"):
    (HOME / sub).mkdir()
os.environ["NWN_HOME"] = str(HOME)

from mcp import Client
from nwn import FileMagic, GenderedLanguage, erf, gff
from PIL import Image, ImageDraw, ImageStat

import allowed
import aurora_mcp
import brief
import cloaks
import dialogs
import colors
import content
import compiler
import creatures
import faces
import gameplay
import gamesounds
import driver
import glb
import hakbox
import hardplaces
import ingame
import jobs
import land
import levels
import maker
import mender
import modelbox
import modeltext
import monsters
import moves
import module_check
import naming
import paintbox
import palette
import people
import plans
import recipes
import rulebook
import seen
import shelf
import settings
import popups
import preview
import sharper
import shapebox
import shield
import smithy
import swatchbook
import terrain
import tilebook
import tilemix
import tilesense
import tilesets
import things
import walk
import whereto
from whereto import Where
import wardrobe
import workshop
from leftovers import Leftovers
from panic import PanicKey
from copies import working_copy
from driver import Driver
from terrain import Tileset, View, read_corners



def glb_of(boxes):
    """A .glb as Blender writes it: one box used several times. boxes: (place, half its size, material, maybe a name) in Blender's directions"""
    spots, normals, laid, faces = [], [], [], []
    for axis in range(3):
        for sign in (-1, 1):
            at = len(spots)
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                spot = [0, 0, 0]
                spot[axis], spot[(axis + 1) % 3], spot[(axis + 2) % 3] = sign, a, b
                spots.append(spot)
                normals.append([sign if i == axis else 0 for i in range(3)])
                laid.append((a, b))
            faces += [at, at + 1, at + 2, at, at + 2, at + 3] if sign > 0 else [at, at + 2, at + 1, at, at + 3, at + 2]
    paint = io.BytesIO()
    Image.effect_noise((64, 64), 60).convert("RGB").save(paint, "PNG")
    packed = [b"".join(bits("<3f", *p) for p in spots), b"".join(bits("<3f", *p) for p in normals),
              b"".join(bits("<2f", *p) for p in laid), bits(f"<{len(faces)}H", *faces), paint.getvalue()]
    views, raw = [], b""
    for piece in packed:
        views.append({"buffer": 0, "byteOffset": len(raw), "byteLength": len(piece)})
        raw += piece + b"\0" * (-len(piece) % 4)
    form = lambda view, kind, code, count: {"bufferView": view, "componentType": code, "count": count, "type": kind}
    look = {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}
    what = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": list(range(len(boxes)))}], "buffers": [{"byteLength": len(raw)}], "bufferViews": views,
            "accessors": [form(0, "VEC3", 5126, 24), form(1, "VEC3", 5126, 24), form(2, "VEC2", 5126, 24), form(3, "SCALAR", 5123, 36)],
            "images": [{"bufferView": 4, "mimeType": "image/png"}], "textures": [{"source": 0}],
            "materials": [{"name": "stone", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}, {"name": "lamp", "emissiveFactor": [1, 0.8, 0.4]}],
            "meshes": [{"primitives": [{"attributes": look, "indices": 3, "material": m}]} for m in (0, 1)],
            "nodes": [{"mesh": m, "translation": [x, z, -y], "scale": [sx, sz, sy], **({"name": name[0]} if name else {})} for (x, y, z), (sx, sy, sz), m, *name in boxes]}
    text = json.dumps(what).encode()
    text += b" " * (-len(text) % 4)
    return (bits("<4sII", b"glTF", 2, 28 + len(text) + len(raw)) + bits("<I4s", len(text), b"JSON") + text
            + bits("<I4s", len(raw), b"BIN\0") + raw)


def template(kind, **fields):
    """A small blueprint in place of the game's"""
    say = lambda v: gff.CExoLocString(0xFFFFFFFF, {GenderedLanguage.from_id(0): v}) if type(v) is str else v
    out = io.BytesIO()
    gff.write(out, gff.Struct(0, TemplateResRef=gff.ResRef("x"), Tag=gff.CExoString("X"), Comment=gff.CExoString(""), **{k: say(v) for k, v in fields.items()}), FileMagic(kind.encode()))
    return out.getvalue()


CODE = 'void main()\n{\n\tSpeakString("hi");\n}\n'
NCS = b"NCS V1.0B" + b"\0" * 20
# Tile 0 is all grass. Tile 1 has water on its top-left corner only.
SET = b"""[GENERAL]
Name=TEST
Interior=0
[TERRAIN0]
Name=Grass
[TERRAIN1]
Name=Water
[CROSSER0]
Name=Road
[TILE0]
Model=a
TopLeft=Grass
TopLeftHeight=0
TopRight=Grass
TopRightHeight=0
BottomLeft=Grass
BottomLeftHeight=0
BottomRight=Grass
BottomRightHeight=0
[TILE1]
Model=b
TopLeft=Water
TopRight=Grass
BottomLeft=Grass
BottomRight=Grass
[GROUP0]
Name=Inn
Rows=2
Columns=2
Tile0=0
"""


def hill_set():
    """Grass, water and hills of one step in every mix, roads on flat grass and straight up a slope, a Hut, and a Gate that needs a road."""
    parts = ["[GENERAL]\nName=THILL\nHasHeightTransition=1\nTransition=5\nDisplayName=1606", "[TERRAIN0]\nName=Grass", "[TERRAIN1]\nName=Water",
             "[CROSSER0]\nName=Road"]
    names, number = ("TopLeft", "TopRight", "BottomRight", "BottomLeft"), 0

    def tile(corners, edges=("", "", "", "")):
        nonlocal number
        parts.append(f"[TILE{number}]\nModel=m{number}\n" + "\n".join(f"{n}={t}\n{n}Height={h}" for n, (t, h) in zip(names, corners))
                     + "\n" + "\n".join(f"{n}={e}" for n, e in zip(("Top", "Right", "Bottom", "Left"), edges)))
        number += 1
        return number - 1
    for bits in range(16):
        on = [bits >> k & 1 for k in range(4)]
        tile([("Water" if b else "Grass", 0) for b in on])
        if bits:
            tile([("Grass", b) for b in on])
            tile([("Grass", 0)] * 4, ["Road" if b else "" for b in on])
    tile([("Grass", 1), ("Grass", 1), ("Grass", 0), ("Grass", 0)], ("Road", "", "Road", ""))
    hut, gate = tile([("Grass", 0)] * 4), tile([("Grass", 0)] * 4, ("", "Road", "", "Road"))
    parts += [f"[GROUP{n}]\nName={name}\nRows=1\nColumns=1\nTile0={t}" for n, (name, t) in enumerate((("Hut", hut), ("Gate", gate)))]
    return "\n".join(parts).encode()


def field(width, height, tileset, tiles=None):
    """A flat, empty area of grass, with some other tiles: {(x, y): (tile, turns)}."""
    tiles = tiles or {}
    data = as_gff(struct(Width=gff.Int(width), Height=gff.Int(height), Tile_List=gff.List([
        gff.Struct(1, Tile_ID=gff.Int(tiles.get((x, y), (0, 0))[0]), Tile_Orientation=gff.Int(tiles.get((x, y), (0, 0))[1]), Tile_Height=gff.Int(0))
        for y in range(height) for x in range(width)])), b"ARE ")
    return land.Land(data, tileset)


class FailSafeException(Exception):
    pass


def as_gff(root, magic):
    buf = io.BytesIO()
    gff.write(buf, root, FileMagic(magic))
    return buf.getvalue()


def pack(path, magic, files):
    with open(path, "wb") as handle, erf.Writer(handle, FileMagic(magic)) as out:
        for name, data in files.items():
            out.add_file_data(name, data)


def struct(**fields):
    return gff.Struct(0xFFFFFFFF, **fields)


def write_mod(path, extra=None, haks=("top", "core"), tiles=None):
    guard = gff.Struct(4, Tag=gff.CExoString("GUARD"), TemplateResRef=gff.ResRef("guard"),
                       XPosition=gff.Float(5), YPosition=gff.Float(6), ZPosition=gff.Float(0))
    # 2x2 area; water where all four tiles meet, i.e. corner (1, 1)
    tiles = tiles or [(1, 3), (1, 0), (1, 2), (1, 1)]
    are = struct(Tag=gff.CExoString("Area1"), Tileset=gff.ResRef("ttest"), Width=gff.Int(2), Height=gff.Int(2),
                 Tile_List=gff.List([gff.Struct(1, Tile_ID=gff.Int(i), Tile_Orientation=gff.Int(o), Tile_Height=gff.Int(0))
                                     for i, o in tiles]))
    ifo = struct(Mod_OnModLoad=gff.ResRef("my_load"), Mod_DawnHour=gff.Byte(6), Mod_CustomTlk=gff.CExoString("ceptext"),
                 Mod_HakList=gff.List([gff.Struct(8, Mod_Hak=gff.CExoString(h)) for h in haks]))
    pack(path, b"MOD ", {"area1.git": as_gff(struct(**{"Creature List": gff.List([guard])}), b"GIT "),
                         "area1.are": as_gff(are, b"ARE "), "module.ifo": as_gff(ifo, b"IFO "), **(extra or {})})


class FakeDesktop:
    """A 3200x2000 screen shown at half size, with one window."""
    def __init__(self):
        self.size, self.did, self.garble, self.corner, self.on_save = (1600, 1000), [], False, False, None
        self.moved, self.panic, self.takes_mouse = False, PanicKey(), True
        self.win = {"hwnd": 1, "class": "TMain", "title": "NWN", "rect": (100, 100, 3100, 1900)}

    def windows(self): return [self.win]
    def _box(self, rect): return [side // 2 for side in rect]
    def view_mark(self, points): return {"points": points}
    def view_moved(self, mark): return self.moved
    def front(self): return "TMain"
    def controls(self): return "WINDOW TMain"
    def screenshot(self):
        image, self.shots = Image.effect_noise((1600, 1000), 90).convert("RGB"), getattr(self, "shots", 0) + 1
        image.paste((self.shots * 50 % 256, 0, 0), (0, 0, 1200, 900))  # no two are the same
        return image
    def zoom(self, region): return Image.new("RGB", (800, 400))
    def window_at(self, p):
        l, t, r, b = self.win["rect"]
        if not (l <= p[0] < r and t <= p[1] < b):
            raise RuntimeError("not part of the toolset")
        return self.win
    def to_screen(self, p):
        if not (0 <= p[0] < 1600 and 0 <= p[1] < 1000):
            raise ValueError("outside")
        return p[0] * 2, p[1] * 2
    def click(self, p, button, count, held, then=()):
        self.panic.check()
        if self.corner:
            raise FailSafeException()
        self.did += [("click", place, held) for place in (p, *then)]
    def scroll(self, p, direction, amount, held): self.did.append(("scroll", p))
    def type(self, text): self.did.append(("type", text))
    def press(self, keys, repeat=1):
        self.did.append(("key", keys))
        if keys == "ctrl+s" and self.on_save:
            self.on_save()
    def save(self): self.press("ctrl+s")
    def replace_editor_text(self, code): return "junk" if self.garble else code.replace("\n", "\r\n")


# never the user's own, in any test of any file
allowed.FILE, settings.FILE, shelf.bench.data, aurora_mcp.DATA = HOME / "permissions.txt", HOME / "settings.txt", HOME / "data", HOME / "data"
aurora_mcp.page.folder, aurora_mcp.recipes.path = HOME / "data" / "stage", HOME / "data" / "stage" / "shown.json"
ingame.LIST, allowed.WORKSPACE = HOME / "data" / "in_game.json", HOME / "workspace"


class Tests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(dir=HOME))  # in the user folder, where the agent may go
        self.mod = self.dir / "t_agent.mod"
        write_mod(self.mod)
        pack(HOME / "hak" / "core.hak", b"HAK ", {"ttest.set": SET})
        self.desk = FakeDesktop()
        aurora_mcp.DATA, tilesense.NOTES = self.dir / "data", self.dir / "data" / "tile_notes"
        aurora_mcp.session = self.drv = Driver(self.desk, self.mod, self.dir / "data")
        aurora_mcp.eyes.__init__()

    def call(self, name, /, **args):
        """-> (is_error, text, number of pictures), the way a client sees it"""
        async def go():
            async with Client(aurora_mcp.mcp) as client:
                return await client.call_tool(name, args)
        result = asyncio.run(go())
        texts = [c.text for c in result.content if c.type == "text"]
        images = [c for c in result.content if c.type == "image"]
        self.assertTrue(all(len(i.data) < 1_000_000 for i in images))
        return result.is_error, "\n".join(texts), len(images)

    def calibrate(self):
        return self.call("calibrate_view", area="area1", southwest=[400, 800], southeast=[800, 800],
                         northeast=[800, 400], northwest=[400, 400])

    def test_action_returns_picture_and_readable_errors(self):
        self.assertEqual(self.call("click", x=300, y=200)[::2], (False, 1))
        self.assertEqual(self.desk.did, [("click", (600, 400), None)])
        error, text, _ = self.call("click", x=5, y=5)
        self.assertTrue(error)
        self.assertIn("not part of the toolset", text)

    def test_a_picture_shows_what_is_new(self):
        eyes, main, dialog, view = seen.Eyes(), (1, (0, 0, 1600, 960)), (2, (400, 200, 1000, 700)), (200, 100, 1360, 820)
        area = Image.new("RGB", (1600, 960), "#808080")
        area.paste(Image.effect_noise((1160, 720), 60).convert("RGB"), view)
        places = lambda image, *windows, **more: [place for _, place in eyes.news(image, windows, **more)[0]]
        self.assertEqual(places(area, main, view=view), [None])  # nothing is known yet
        self.assertEqual(eyes.news(area, [main], view), ([], "Picture: nothing changed since the last one."))
        ripples = area.copy()
        ripples.paste(area.crop(view).point(lambda v: min(255, v + 9)), view)
        self.assertEqual(places(ripples, main, view=view), [])
        with_tree = ripples.copy()
        with_tree.paste("white", (20, 300, 90, 320))
        with_tree.paste("red", (700, 400, 760, 470))  # something new in the area
        tree, thing = places(with_tree, main, view=view)
        for (left, top, right, bottom), (x0, y0, x1, y1) in ((tree, (20, 300, 90, 320)), (thing, (700, 400, 760, 470))):
            self.assertTrue(left <= x0 and top <= y0 and right >= x1 and bottom >= y1 and (right - left) * (bottom - top) < 20_000, (left, top, right, bottom))
        asks = with_tree.copy()
        asks.paste("white", dialog[1])
        parts, words = eyes.news(asks, [dialog, main], view)
        self.assertEqual([(part.size, place) for part, place in parts], [((600, 500), dialog[1])])
        self.assertIn("the window that opened, at x, y 400, 200 to 1000, 700", words)
        typed = asks.copy()
        typed.paste("black", (450, 250, 500, 262))
        self.assertEqual(len(places(typed, dialog, main, view=view)), 1)
        self.assertEqual(places(with_tree, main, view=view), [])  # it is closed, and all looks as before
        night = with_tree.copy()
        night.paste("#101030", view)
        parts, words = eyes.news(night, [main], view)
        self.assertEqual([(part.size, place) for part, place in parts], [((640, 397), view)])
        self.assertIn("the area, at 55% of its size", words)
        self.assertEqual([part.size for part, _ in eyes.news(with_tree, [main], view, near=True)[0]], [(1160, 720)])  # the view was asked for
        self.assertEqual(places(Image.new("RGB", (1600, 960)), main), [None])
        eyes.__init__()
        whole = [n for n in range(seen.AGAIN + 9) if None in places(area if n % 2 else with_tree, main, view=view, near=True)]
        self.assertEqual(whole, [0, seen.AGAIN + 1])  # now and then all of it, since an agent forgets

    def test_the_tools_cost_little(self):
        """What every talk with the tools costs before anything is done. If this fails: details belong behind an empty line in the description, where guide(tool) finds them."""
        tools = asyncio.run(aurora_mcp.mcp.list_tools())
        spent = {tool.name: len(tool.description) + len(json.dumps(tool.input_schema, separators=(",", ":"))) for tool in tools}
        self.assertLess(sum(spent.values()), 56_000, sorted(spent.items(), key=lambda one: -one[1])[:8])
        self.assertLess(max(spent.values()), 2300)
        for tool in tools:
            self.assertNotIn('"type": "null"', json.dumps(tool.input_schema), tool.name)
        self.assertEqual(aurora_mcp.slim({"anyOf": [{"type": "number"}, {"type": "null"}], "default": None}), {"type": "number"})
        self.assertEqual(aurora_mcp.slim({"properties": {"a": {"default": 2, "type": "integer"}, "b": {"default": "", "type": "string"}}, "required": ["a"]}),
                         {"properties": {"a": {"default": 2, "type": "integer"}, "b": {"type": "string"}}, "required": ["a"]})
        self.assertIn("nodding forward", self.call("guide", topic="make_monster")[1])
        self.assertIn("The torso decides", self.call("guide", topic="change_armor")[1])
        self.assertIn("There are: start, windows", self.call("guide", topic="nonsense")[1])

    def test_long_lists_become_short_tables(self):
        rows = [{"tag": f"T{n}", "z": 0.0, "open": n == 1, "items": ["gold", "gold", "ring"] if n else []} for n in range(3)]
        self.assertEqual(brief.table(rows), "All 3: z 0.0\ntag | open | items\nT0 | no | -\nT1 | yes | 2 x gold, ring\nT2 | no | 2 x gold, ring")
        self.assertEqual(brief.table([]), "none")
        self.assertEqual(brief.word({"a": [{"b": 1}, {"b": 2}], "c": None}), "a: b: 1; b: 2, c: -")
        self.assertRegex(brief.table([{"n": n, "text": "x" * 50} for n in range(99)], 500), r"(?s)^All 99: text x+\nn\n0\n1\n.*98$")
        self.assertRegex(brief.table([{"n": n, "text": f"{n}" * 50} for n in range(99)], 500), r"\n\.\.\. and 9\d more$")
        check = self.drv.check
        check.before_save()
        write_mod(self.mod, extra={"new.nss": b"void main() {}"})
        self.assertEqual(check.changes(), "new new.nss")
        self.assertIn("The latest save: new new.nss\n1 areas:\narea | tag", check.inspect())
        self.assertIn("kind | tag | resref", check.inspect("area1.git"))

    def test_every_guide_loads(self):
        for topic in aurora_mcp.GUIDES:
            self.assertFalse(self.call("guide", topic=topic)[0])
        home = Path(aurora_mcp.__file__).parent
        self.assertEqual(sorted(aurora_mcp.GUIDES), sorted(p.stem for p in [*home.glob("guides/*.md"), *home.glob("libraries/*/guides/*.md")]))

    def test_tables_are_changed_in_a_hak_of_our_own(self):
        table = '2DA V2.0\r\n\r\n   LABEL Cost\r\n0  Barrel 5\r\n1  "Big Barrel" ****\r\n'
        pack(HOME / "hak" / "core.hak", b"HAK ", {"ttest.set": SET, "things.2da": table.encode()})
        again = hakbox.Table(hakbox.Table(table.encode()).data())
        self.assertEqual((again.columns, again.rows), (["LABEL", "Cost"], [["Barrel", "5"], ["Big Barrel", None]]))
        self.assertIn("1: LABEL=Big Barrel", self.call("read_2da", table="things", contains="big")[1])
        changes = [{"row": 1, "set": {"cost": 7}}, {"row": "new", "copy_of": 0, "set": {"LABEL": "Tun"}}]
        error, text, _ = self.call("change_2da", table="things", changes=changes, hak="core")
        self.assertTrue(error and "someone else" in text, text)
        error, text, _ = self.call("change_2da", table="things", changes=changes, hak="mine")
        self.assertIn("add_haks(['mine'])", text)
        self.call("change_2da", table="things", changes=[{"row": 0, "set": {"Cost": None}}], hak="mine")  # goes on with what was made
        self.assertEqual(hakbox.Table(hakbox.contents(HOME / "hak" / "mine.hak")["things.2da"]).rows, [["Barrel", None], ["Big Barrel", "7"], ["Tun", "5"]])
        self.assertEqual(len(list((self.dir / "data" / "backups").glob("mine_*.hak"))), 1)
        self.assertIn("1 rows added", hakbox.compare(hakbox.read_table("things", ["mine"])[0], hakbox.Table(table.encode())))
        for bad, why in (({"row": 9, "set": {"Cost": 1}}, "no row 9"), ({"row": 0, "set": {"Price": 1}}, "no column"), ({"row": 0}, "set says")):
            self.assertIn(why, self.call("change_2da", table="things", changes=[bad], hak="mine")[1])
        (HOME / "hak" / "mine.hak").unlink()

    def tilesets_to_mix(self):
        """thill with a palette and its ground 5 m up; vill, a tileset of the tile maker with a Tent that has a door"""
        flat = lambda name, picture, up: "\n".join((
            f"# Made by nwntilemaker\nnewmodel {name}\nbeginmodelgeom {name}\nnode dummy {name}\n  parent NULL\nendnode", f"node trimesh {name}_floor",
            f"  parent {name}", f"  position 0.0 0.0 {up}", "  orientation 0 1 0 0", f"  bitmap {picture}", "  render 1", "  verts 4", "    -5 -5 0", "    5 -5 0",
            "    5 5 0", "    -5 5 0", "  tverts 4", "    0 0 0", "    2 0 0", "    2 2 0", "    0 2 0", "  faces 2", "    0 1 2 1 0 1 2 1", "    0 2 3 1 0 2 3 1",
            "endnode", f"endmodelgeom {name}", f"donemodel {name}", ""))
        entry = lambda name, model: gff.Struct(0, NAME=gff.CExoString(name), RESREF=gff.ResRef(model))
        folder = lambda number, name, rows: gff.Struct(0, NAME=gff.CExoString(name), ID=gff.Byte(number), LIST=gff.List(rows))
        hills = Tileset(hill_set())
        hut, gate = (hills.models[ids[0]] for ids in hills.group_tiles)
        pack(HOME / "hak" / "core.hak", b"HAK ", {
            "ttest.set": SET, "thill.set": hill_set(), "m0.mdl": flat("m0", "meadow", "5.0").encode(),
            "thillpalstd.itp": as_gff(struct(MAIN=gff.List([folder(1, "Features", [entry("Shepherd's Hut", hut), entry("Gate", gate)]), folder(2, "Groups", [])])), b"ITP ")})
        tent = ("[GENERAL]\nName=VILL\nDefault=Floor\nFloor=Floor\n[TERRAIN0]\nName=Floor\n[TILES]\nCount=1\n[TILE0]\nModel=vill_01\nTopLeft=Floor\nTopRight=Floor\n"
                "BottomLeft=Floor\nBottomRight=Floor\nDoors=1\n[TILE0DOOR0]\nType=0\nX=0\nY=-3\nZ=0.00\nOrientation=180\n[GROUP0]\nName=Tent\nRows=1\nColumns=1\nTile0=0\n")
        pack(HOME / "hak" / "vill.hak", b"HAK ", {"vill.set": tent.encode(), "vill_01.mdl": flat("vill_01", "vill_floor", "0.00000").encode(), "vill_floor.tga": b"x",
                                                   "vill_01.wok": b"beginwalkmeshgeom vill_01\nnode aabb vill_01_wg\n  position 0.0 0.0 0.0\nendnode\n"})
        self.addCleanup(lambda: [(HOME / "hak" / f"{n}.hak").unlink(missing_ok=True) for n in ("vill", "mine")])
        return hills

    def cliff_to_build_into(self, cap=None):
        """thill with a real cliff: low ground in the south, a steep face in the middle, and the ground 5 m higher behind it, with a bush. cap: the ground up there
        has a hole below a boulder, and one plate in it, which fades like this"""
        hills = self.tilesets_to_mix()
        files = hakbox.contents(HOME / "hak" / "core.hak")
        grass, cliff = hills.models[0], hills.models[next(n for n, t in hills.tiles.items() if t == [("grass", 1)] * 2 + [("grass", 0)] * 2 and not any(hills.edges.get(n, ())))]
        rows = lambda word, lines: f"  {word} {len(lines)}\n" + "".join(f"    {line}\n" for line in lines)
        def mesh(name, picture, quads):
            verts = [" ".join(map(str, p)) for q in quads for p in q]
            faces = [f"{4 * n} {4 * n + 1} {4 * n + 2} 1 {4 * n} {4 * n + 1} {4 * n + 2} 0\n    {4 * n} {4 * n + 2} {4 * n + 3} 1 {4 * n} {4 * n + 2} {4 * n + 3} 0" for n in range(len(quads))]
            return (f"node trimesh {name}\n  parent MODEL\n  position 0 0 0\n  orientation 0 0 0 0\n  bitmap {picture}\n  diffuse 0.8 0.7 0.7\n  ambient 0.8 0.7 0.7\n  render 1\n"
                    + rows("verts", verts) + rows("tverts", ["0 0 0", "1 0 0", "1 1 0", "0 1 0"] * len(quads)) + f"  faces {2 * len(quads)}\n    " + "\n    ".join(faces) + "\nendnode\n")
        def model(name, meshes, floor):
            """floor: [(four corners, material)]"""
            body = f"newmodel {name}\nsetsupermodel {name} NULL\nclassification TILE\nsetanimationscale 1\nbeginmodelgeom {name}\nnode dummy {name}\n  parent NULL\nendnode\n"
            walk = (f"node aabb {name}_wok\n  parent {name}\n  position 0 0 0\n  orientation 0 0 0 0\n  bitmap NULL\n" + rows("verts", [" ".join(map(str, p)) for q, _ in floor for p in q])
                    + f"  faces {2 * len(floor)}\n" + "".join(f"    {4 * n} {4 * n + 1} {4 * n + 2} 1 0 0 0 {kind}\n    {4 * n} {4 * n + 2} {4 * n + 3} 1 0 0 0 {kind}\n" for n, (_, kind) in enumerate(floor)))
            files[f"{name}.mdl"] = (body + "".join(meshes).replace("MODEL", name) + walk + f"endnode\nendmodelgeom {name}\ndonemodel {name}\n").encode()
            files[f"{name}.wok"] = f"beginwalkmeshgeom {name}\n{walk}endnode\nendwalkmeshgeom {name}\n".encode()
        low, face, top = ([(-5, a, h), (5, a, h), (5, b, k), (-5, b, k)] for a, h, b, k in ((-5, 0, 0, 0), (0, 0, 0.5, 5), (0.5, 5, 5, 5)))
        flat = [(-5, -5, 0), (5, -5, 0), (5, 5, 0), (-5, 5, 0)]
        plate = lambda x1, y1, x2, y2, z: [(x1, y1, z), (x2, y1, z), (x2, y2, z), (x1, y2, z)]
        above, around = [mesh("top", "meadow", [top])], [(2, 1, 5), (4, 1, 5), (4, 3, 5), (2, 3, 5)]
        if cap is not None:
            above = [mesh("top", "meadow", [plate(-5, 0.5, 2, 5, 5), plate(4, 0.5, 5, 5, 5), plate(2, 0.5, 4, 1, 5), plate(2, 3, 4, 5, 5)]),
                     mesh("boulder", "crag_rock", [[a, b, (3, 2, 6.4), (3, 2, 6.4)] for a, b in zip(around, [*around[1:], around[0]])]),
                     mesh("cap", "crag_black", [plate(2, 1, 4, 3, 5)]).replace("  render 1\n", f"  render 1\n  tilefade {cap}\n")]
        model(cliff, [mesh("low", "meadow", [low]), mesh("rock", "crag", [face]), *above, mesh("bush", "leaf_bush", [[(0.2, -3.6, 0), (0.6, -3.6, 0), (0.6, -3.6, 0.6), (0.2, -3.6, 0.6)]])],
              [(low, 3), (face, 7), (top, 3)])
        model(grass, [mesh("low", "meadow", [flat])], [(flat, 3)])
        pack(HOME / "hak" / "core.hak", b"HAK ", files)
        walk.solid.cache_clear()
        self.addCleanup(walk.solid.cache_clear)
        with mock.patch.object(walk, "found_file", lambda name, haks=(): (b"2DA V2.0\n\n  Label Walk\n3 Grass 1\n4 Stone 1\n7 Nonwalk 0\n", "here")):
            walk.solid()  # known from now on, also without the game
        return hills

    def test_a_building_is_set_into_a_cliff(self):
        hills = self.cliff_to_build_into()
        error, text, _ = self.call("study_places", tileset="thill")
        self.assertFalse(error, text)
        self.assertIn("cliff", text)
        error, text, pictures = self.call("study_places", tileset="thill", place="cliff")
        self.assertEqual((error, pictures), (False, 1), text)
        self.assertIn("crag", text)
        where = HOME / "hut.glb"
        house = [((0, 0, 1.5), (2, 3, 1.5), 0, "house"), ((0, -3, 1), (0.6, 0.02, 1), 0, "door_1")]
        where.write_bytes(glb_of(house))
        error, text, pictures = self.call("build_into", base="thill", hak="mine", name="Cliff Hut", place="cliff", model=str(where))
        self.assertEqual((error, pictures), (False, 1), text)
        self.assertRegex(text, r"Door 1 at \(0\.0, -3\.0, 0\.0\) can be reached")
        self.assertIn("leaf_bush", text)  # it stood before the door
        self.assertNotIn("WRONG", text)
        files, last = hakbox.contents(HOME / "hak" / "mine.hak"), max(hills.tiles) + 1
        made = Tileset(files["thill.set"])
        self.assertEqual({n: made.tiles[n] for n in hills.tiles}, hills.tiles)  # all others are as before
        self.assertEqual((made.groups[-1]["name"], made.group_tiles[-1], made.models[last]), ("Cliff Hut", [last], "xthill_b001"))
        self.assertEqual(sorted(made.tiles[last]), sorted([("grass", 0)] * 2 + [("grass", 1)] * 2))
        (x, y, z, facing, _), = made.doors[last]
        self.assertAlmostEqual(math.hypot(x, y), 3, 2)
        # its walk map: before the door one can stand, inside the house not, and on the cliff behind it again
        model = modeltext.read(files["xthill_b001.mdl"])
        floor = [([tuple(map(float, n.tables["verts"][int(c)][:3])) for c in f[:3]], int(f[7])) for n in modeltext.nodes_of(files["xthill_b001.wok"].decode()) for f in n.tables["faces"]]
        turn = next(k for k in range(4) if all(abs(p - q) < 0.01 for p, q in zip(hardplaces.around((0, -3, 0), -k), (x, y, 0))))
        solid = lambda x, y: {k in hardplaces.solid() for t, k in floor if hardplaces.inside(hardplaces.around((x, y, 0), -turn)[:2], [p[:2] for p in t])}
        self.assertEqual([solid(0, -4), solid(0.3, -1), solid(-4, -2), solid(3, 4)], [{False}, {True}, {False}, {False}])
        self.assertNotIn("leaf_bush", files["xthill_b001.mdl"].decode())
        self.assertTrue(any(n.kind == "aabb" and n.tables["aabb"] for n in model.nodes))
        # the same name again renews it where it is, and in another kind of place it is refused
        where.write_bytes(glb_of([*house, ((3.5, 0, 1), (0.8, 2.5, 1), 0, "cut_way"), ((3.5, -0.3, 0.02), (0.8, 2.9, 0.02), 0, "walk_stone_way")]))
        text = self.call("build_into", base="thill", hak="mine", name="Cliff Hut", place="cliff", model=str(where))[1]
        self.assertIn("were cut away", text)
        self.assertRegex(text, "WRONG: where the rock or ground was cut away one looks into nothing")  # nothing closes the hole
        again = Tileset(hakbox.contents(HOME / "hak" / "mine.hak")["thill.set"])
        self.assertEqual((len(again.tiles), len(again.groups)), (len(made.tiles), len(made.groups)))
        for wrong, why in ((dict(place="only grass"), "another kind of place"), (dict(place="volcano"), "volcano"), (dict(at=(4, 0, 0)), "over the edge"), (dict(wide=9), "wide is 1 to 4")):
            error, text, _ = self.call("build_into", **{**dict(base="thill", hak="mine", name="Cliff Hut", place="cliff", model=str(where)), **wrong})
            self.assertTrue(error)
            self.assertRegex(text, why)

    def test_a_walk_map_ends_with_its_tile(self):
        """What lies across the edge between two tiles is cut there, so that each of them has its own part of it, and none reaches beyond"""
        self.cliff_to_build_into()
        where = HOME / "hut.glb"
        where.write_bytes(glb_of([((0, 0, 1.5), (2, 3, 1.5), 0, "house"), ((0, -3, 1), (0.6, 0.02, 1), 0, "door_1"), ((0, -3.9, 0.02), (3, 0.9, 0.02), 0, "walk_stone_way")]))
        error, text, _ = self.call("build_into", base="thill", hak="mine", name="Wide Hut", place="cliff", wide=2, model=str(where))
        self.assertFalse(error, text)
        files = hakbox.contents(HOME / "hak" / "mine.hak")
        maps = [files[name].decode() for name in sorted(files) if name.endswith(".wok")]
        self.assertEqual(len(maps), 2)
        for text in maps:
            self.assertLess(rulebook.of_walk_map(text), 0.001)
            stone = [corners for corners, kind in walk.triangles(text) if kind == "4"]
            self.assertAlmostEqual(sum(hardplaces.flat(t) for t in stone), 3 * 1.8, 1)  # half of the way lies in each
        square = [(-1.0, -1.0, 0.0), (1.0, -1.0, 0.0), (1.0, 1.0, 0.0), (-1.0, 1.0, 0.0)]
        four = hardplaces.parted([(square, 4)], [-10, 0, 10], [-10, 0, 10])
        self.assertEqual([(round(hardplaces.area_of(piece), 6), kind) for piece, kind in four], [(1, 4)] * 4)

    def test_a_rock_that_hides_a_hole_stays(self):
        """Below it lies only a cap that shows while the rock fades away: without the rock one would look into nothing. Where there is ground below it, it can go"""
        where = HOME / "hut.glb"
        where.write_bytes(glb_of([((0, 0, 3.5), (2.5, 3, 3.5), 0, "house"), ((0, -3, 1), (0.6, 0.02, 1), 0, "door_1")]))
        for cap, stays in ((2, True), (0, False)):
            with self.subTest(cap=cap):
                self.cliff_to_build_into(cap)
                error, text, _ = self.call("build_into", base="thill", hak="mine", name="Tall Hut", place="cliff", model=str(where))
                self.assertFalse(error, text)
                self.assertIn("leaf_bush", text)
                self.assertEqual("crag_rock" not in text, stays, text)
                self.assertNotIn("WRONG", text)
                self.assertEqual(b"bitmap crag_rock" in hakbox.contents(HOME / "hak" / "mine.hak")["xthill_b001.mdl"], stays)

    def test_a_door_in_the_depth_of_a_tunnel_looks_out_of_it(self):
        part = lambda name, *quads: types.SimpleNamespace(name=name, spots=[p for q in quads for p in q], faces=[(4 * n + a, 4 * n + b, 4 * n + c) for n in range(len(quads)) for a, b, c in ((0, 1, 2), (0, 2, 3))])
        side = lambda x, turn: [(x, -4, 0), (x, 4, 0), (x, 4, 3), (x, -4, 3)][::turn]
        end = [(-1, 4, 0), (1, 4, 0), (1, 4, 3), (-1, 4, 3)]
        door = part("door_1", [(-0.7, 3.5, 0), (0.7, 3.5, 0), (0.7, 3.5, 2.2), (-0.7, 3.5, 2.2)])
        looks = lambda *parts, name="door_1": hardplaces.doors_of(None, [types.SimpleNamespace(name=name, spots=door.spots, faces=door.faces)], parts)[0][3]
        self.assertEqual(looks(part("tunnel", side(-1, 1), side(1, -1), end)), 270)  # to the south, though it is at the north end
        self.assertEqual(looks(part("gate", side(-1, 1), side(1, -1))), 90)  # both ways are open: to the side where it is
        self.assertEqual(looks(part("tunnel", side(-1, 1), side(1, -1), end), name="door_back"), 90)  # its name decides

    def test_rails_are_walked_over_and_a_wall_is_not(self):
        self.cliff_to_build_into()  # the kinds of ground are known then
        floor = [([(-5, -5, 0), (5, -5, 0), (5, 5, 0)], 3), ([(-5, -5, 0), (5, 5, 0), (-5, 5, 0)], 3)]
        def shut(high):
            """m2 nobody can walk on when a beam lies there that is so high"""
            (HOME / "rail.glb").write_bytes(glb_of([((0, 0, high / 2), (3, 0.1, high / 2), 0, "rail")]))
            beam, = glb.read(HOME / "rail.glb")
            return sum(hardplaces.flat(t) for piece, kind in hardplaces.walked(floor, [beam], [], []) if kind in hardplaces.solid() for t in [piece])
        self.assertEqual(shut(0.2), 0)
        self.assertGreater(shut(0.8), 1)

    def test_a_model_is_read_and_written_whole(self):
        """Every kind of node keeps its words and tables, and movements their keys"""
        numbers = lambda *rows: "\n".join("    " + " ".join(map(str, r)) for r in rows)
        spots = numbers((0, 0, 0), (1, 0, 0), (0, 1, 0))
        shape = f"  verts 3\n{spots}\n  tverts 3\n{spots}\n  faces 1\n    0 1 2 1 0 1 2 3"
        text = "\n".join(("newmodel zz", "setsupermodel zz c_wolf", "classification CHARACTER", "setanimationscale 0.9", "beginmodelgeom zz", "node dummy zz", "  parent NULL", "endnode",
            "node trimesh body", "  parent zz", "  position 1 2 3", "  orientation 0 0 1 1.5", "  bitmap fur", "  alpha 0.5", shape, "endnode",
            "node danglymesh tail", "  parent body", "  bitmap fur", "  period 5", "  tightness 2", "  displacement 0.3", "  constraints 3", numbers((0,), (128,), (255,)), shape, "endnode",
            "node skin coat", "  parent zz", "  bitmap fur", "  weights 3", "    body 1.0", "    body 0.5 tail 0.5", "    tail 1.0", shape, "endnode",
            "node light lamp", "  parent zz", "  radius 5", "  multiplier 1", "  color 1 0.8 0.5", "endnode",
            "node emitter smoke", "  parent zz", "  update Fountain", "  render Normal", "  birthrate 12", "  lifeexp 2", "endnode", "endmodelgeom zz",
            "newanim walk zz", "  length 1", "  transtime 0.25", "  animroot zz", "  event 0.5 snd_footstep", "node dummy zz", "  parent NULL", "endnode",
            "node dummy body", "  parent zz", "  positionkey 2", numbers((0, 1, 2, 3), (1, 1, 2, 4)), "  orientationkey 2", numbers((0, 0, 0, 1, 0), (1, 0, 0, 1, 1.5)), "endnode",
            "doneanim walk zz", "donemodel zz", ""))
        one = modeltext.read(text.encode())
        two = modeltext.read(modeltext.write(one))
        word = lambda v: float(v) if re.fullmatch(r"-?[\d.]+", str(v)) else str(v).lower()
        whole = lambda n: {**({"position": [0.0] * 3, "orientation": [0.0] * 4} if n.parent else {}), **{k: list(map(word, vs)) for k, vs in n.values.items()}}
        look = lambda model: (model.name, model.over, model.scale, [(n.kind, n.name, n.parent, whole(n),
                                                                     {k: [list(map(word, r)) for r in rows] for k, rows in n.tables.items()}) for n in model.nodes])
        self.assertEqual(look(one), look(two))
        self.assertEqual([(n.kind, n.name) for n in two.nodes], [("dummy", "zz"), ("trimesh", "body"), ("danglymesh", "tail"), ("skin", "coat"), ("light", "lamp"), ("emitter", "smoke")])
        self.assertEqual([(m.name, len(m.nodes)) for m in two.moves], [("walk", 2)])
        self.assertIn(b"positionkey", modeltext.write(two))
        self.assertIn(b"snd_footstep", modeltext.write(two))
        for got, want in zip(one.ways()[one.node("tail")]((1, 0, 0)), (1 + math.cos(1.5), 2 + math.sin(1.5), 3)):
            self.assertAlmostEqual(got, want, 5)

    def test_models_of_the_game_are_read_and_written_whole(self):
        """Binary ones become text with the same shape, for a few of every kind"""
        try:
            found = terrain.game_files()
            datas = {n: terrain.found_file(f"{n}.mdl")[0] for n in ("c_wolf", "plc_chest1", "ttr01_h02_01", "pmh0", "a_ba", "vim_fire", "tcn01_a01_01")
                     if found and f"{n}.mdl" in found}
        except Exception:
            datas = {}
        if not datas:
            self.skipTest("the game isn't here")
        for name, data in datas.items():
            one = modeltext.read(data)
            two = modeltext.read(modeltext.write(one))
            count = lambda model: (model.over, len(model.nodes), [(n.kind, n.name, n.parent, len(n.tables.get("verts", ())), len(n.tables.get("faces", ()))) for n in model.nodes],
                                   [(m.name, len(m.nodes)) for m in model.moves])
            self.assertEqual(count(one), count(two), name)

    def test_a_tileset_is_changed_without_moving_its_tiles(self):
        hills = self.tilesets_to_mix()
        error, text, pictures = self.call("change_tileset", base="thill", hak="mine", add=[{"from": "vill", "ground": {"Floor": "Grass"}}], hide=["Shepherd's Hut"])
        self.assertEqual((error, pictures), (False, 1), text)
        files = hakbox.contents(HOME / "hak" / "mine.hak")
        made, last = Tileset(files["thill.set"]), max(hills.tiles) + 1
        self.assertEqual(({n: made.tiles[n] for n in hills.tiles}, made.group_tiles[:2]), (hills.tiles, hills.group_tiles))
        self.assertEqual((made.group_tiles[2], made.models[last], made.tiles[last]), ([last], "xthill_n001", [("grass", 0)] * 4))
        self.assertNotRegex(files["thill.set"].decode(), r"(?<!\r)\n")  # the toolset crashes on the others
        self.assertIn(f"[TILE{last}DOOR0]\r\nType=0\r\nX=0\r\nY=-3\r\nZ=5.00", files["thill.set"].decode())
        # its floor lies as high as the ground around it and shows the same picture, in the same place
        (picture, corners), *_ = tilemix.meshes(files["xthill_n001.mdl"])
        self.assertEqual((picture, corners[0][0][2]), ("meadow", 5))
        for got, want in zip(sum(tilemix.layout_of(corners), ()), (.2, 0, 1, 0, .2, 1)):
            self.assertAlmostEqual(got, want, 4)
        self.assertIn(b"position 0.0 0.0 5.0", files["xthill_n001.wok"])
        self.assertEqual([e["path"][-1] for e in tilebook.load("thill", ["mine", "core"]).entries], ["Gate", "Tent"])
        # again: it adds up, and no model is overwritten. With a code it is a tileset of its own.
        self.call("change_tileset", base="thill", hak="mine", add=[{"from": "vill", "ground": {"floor": "grass"}}])
        self.assertIn("xthill_n002.mdl", hakbox.contents(HOME / "hak" / "mine.hak"))
        text = self.call("change_tileset", base="thill", hak="mine", code="myr01", title="Mine: Hills")[1]
        self.assertIn("tileset myr01, Mine - Hills", text)
        for wrong, why in ((dict(add=[{"from": "vill", "what": ["Tower"]}]), "Nothing is called 'Tower'"), (dict(code="thill"), "already"), (dict(), "Say what"),
                           (dict(add=[{"from": "thill", "what": ["Gate"]}], base="ttest"), "ttestpalstd.itp (wasn't found|isn't in)")):
            error, text, _ = self.call("change_tileset", **{"base": "thill", "hak": "mine", **wrong})
            self.assertTrue(error, wrong)
            self.assertRegex(text, why)

    def test_new_buildings_wear_the_materials_of_their_neighbors(self):
        """A tileset with one house of its own, and a new one with a brown roof, light walls, and a window that shines"""
        side = lambda name, picture, wide, tall, slope=0, more="", back=0: "\n".join((
            f"node trimesh {name}", "  parent home", f"  position 0 {back} 0", f"  bitmap {picture}", *([more] if more else []), "  verts 4", f"    0 0 {3 * bool(slope)}",
            f"    {wide} 0 {3 * bool(slope)}", f"    {wide} {slope} {tall + 3 * bool(slope)}", f"    0 {slope} {tall + 3 * bool(slope)}", "  faces 2", "    0 1 2 1 0 1 2 1",
            "    0 2 3 1 0 2 3 1", "  tverts 4", "    0 0 0", "    4 0 0", "    4 4 0", "    0 4 0", "endnode"))
        home = lambda *sides: "\n".join(("newmodel home", "beginmodelgeom home", "node dummy home\n  parent NULL\nendnode", *sides, "endmodelgeom home", "donemodel home", "")).encode()
        paint = lambda color: tilemix.dds(Image.new("RGBA", (128, 128), (*color, 255)))

        def tga(color):
            out = io.BytesIO()
            Image.new("RGB", (128, 128), color).save(out, "TGA")
            return out.getvalue()
        pack(HOME / "hak" / "core.hak", b"HAK ", {"thill.set": hill_set(), **{f"{name}.dds": paint(color) for name, color in (
            ("abc01_roof1", (240, 240, 250)), ("abc01_roof2", (90, 50, 30)), ("abc01_plaster1", (220, 210, 190)), ("abc01_wood1", (90, 60, 30)), ("abc01_carved", (90, 60, 120)))},
            f"{Tileset(hill_set()).models[Tileset(hill_set()).group_tiles[0][0]]}.mdl": home(
                side("a", "abc01_roof1", 16, 10, 10), side("b", "abc01_roof2", 12, 6, 6), side("c", "abc01_plaster1", 16, 16), side("d", "abc01_wood1", 12, 12),
                side("e", "abc01_carved", 12, 12), side("f", "abc01_lost", 12, 12), side("g", "abc01_black", 12, 12))})
        shine = "  selfillumcolor 1.00 1.00 1.00"
        new = home(side("top", "mine_a", 8, 5, 5), side("wall", "mine_b", 8, 8), side("pane", "mine_c", 8, 8, more=shine), side("home_floor", "mine_f", 8, 8, 0.0)).decode()
        hills = tilebook.load("thill", ["core"])
        self.assertEqual(tilemix.others(hills), ["abc01_carved"])  # its name says no material. One has no picture, and one is only a shadow
        self.assertEqual((hardplaces.worn(hills)[-1], ("wood", "abc01_wood1") in hardplaces.worn(hills)), (("also", "abc01_carved"), True))
        files = {f"mine_{k}.tga": tga(c) for k, c in (("a", (90, 50, 30)), ("b", (215, 205, 180)), ("c", (255, 220, 150)), ("f", (60, 110, 40)))}
        text, worn = tilemix.dress(new, files, hills)
        self.assertEqual(worn, {"mine_a": ("abc01_roof1", "roof"), "mine_b": ("abc01_plaster1", "plaster")})  # the roof most have, not the one like ours
        now = tilemix.measured(tilemix.meshes(text.encode()))
        self.assertAlmostEqual(now["abc01_plaster1"]["scale"], 4, 2)  # 16 m for 4 repeats, as on the house that is there; ours had 2
        self.assertAlmostEqual(now["mine_c"]["scale"], 2, 2)
        text, worn = tilemix.dress(new, files, hills, {"mine_a": "abc01_roof2", "mine_b": None})
        self.assertEqual(worn, {"mine_a": ("abc01_roof2", "as asked")})
        for wish, why in (({"mine_z": "abc01_roof2"}, "has no picture mine_z"), ({"mine_a": "abc01_roof9"}, "no picture abc01_roof9")):
            with self.assertRaisesRegex(ValueError, why):
                tilemix.dress(new, files, hills, wish)

    def test_a_model_becomes_a_placeable(self):
        """An arch: two posts and a beam on top, the right post a mirrored copy, with a painted material and one that shines"""
        path = HOME / "arch.glb"
        path.write_bytes(glb_of([((-1, 0, 1), (0.2, 0.2, 1), 0), ((1, 0, 1), (-0.2, 0.2, 1), 0), ((0, 0, 2.2), (1.2, 0.2, 0.2), 1)]))
        parts = glb.read(path)
        self.assertEqual(glb.box(parts)[0], (-1.2, -0.2, 0))  # z is up again, and the front looks to -y
        for part in parts:  # every side looks outward, also of what is mirrored
            middle = [sum(p[i] for p in part.spots) / len(part.spots) for i in range(3)]
            for face in part.faces:
                a, b, c = (part.spots[i] for i in face)
                u, v = [q - p for p, q in zip(a, b)], [q - p for p, q in zip(a, c)]
                normal = u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]
                self.assertGreater(sum(n * (p - m) for n, p, m in zip(normal, a, middle)), 0)
        table = hakbox.Table(b"2DA V2.0\n\n Label StrRef ModelName Static SoundAppType\n0 Chest 5645 PLC_A01 0 1\n")
        with mock.patch.object(modelbox, "original_blueprint", lambda file: template("UTP ", LocName="x", Appearance=gff.Dword(3), Static=gff.Byte(1),
                                                                                    Useable=gff.Byte(0), HasInventory=gff.Byte(0), PortraitId=gff.Word(5))):
            files, said, parts, film = modelbox.placeable("my_arch", "Old Arch", path, height=4.8, use="usable", table=table)
        self.assertEqual(sorted(files), ["my_arch.dds", "my_arch.mdl", "my_arch.pwk", "my_arch.utp", "my_arch_1.dds", "placeables.2da"])
        seen = tilemix.meshes(files["my_arch.mdl"])
        self.assertEqual((len(seen), {name for name, _ in seen}), (36, {"my_arch", "my_arch_1"}))
        self.assertIsNone(film)  # nothing of it moves, but it shakes when it is hit, and is gone when it breaks
        self.assertEqual(set(things.checked(files["my_arch.mdl"].decode(), "my_arch")), {"default", "damage", "die", "dead"})
        self.assertAlmostEqual(max(p[2] for _, corners in seen for p, _ in corners), 4.8, 3)
        self.assertIn(b"selfillumcolor 1 1 1", files["my_arch.mdl"])
        self.assertIn("2 separate parts", " ".join(said))  # people can walk through it
        self.assertEqual(files["my_arch.pwk"].count(b"  1  0 0 0  7"), 4)
        blueprint = gff.read(io.BytesIO(files["my_arch.utp"]))[0]
        self.assertEqual((blueprint["Appearance"], blueprint["Useable"], str(blueprint["LocName"]), blueprint["Tag"]), (1, 1, "Old Arch", "MY_ARCH"))
        again = hakbox.Table(files["placeables.2da"])
        modelbox.put_row(again, "ModelName", "my_arch", {"Label": "New Arch", "NoSuchColumn": 1})
        self.assertEqual([r[0] for r in again.rows], ["Chest", "New Arch"])  # the same row
        self.assertGreater(modelbox.sheet(parts).getcolors(1 << 20).__len__(), 20)
        with self.assertRaisesRegex(ValueError, "small letters"):
            modelbox.placeable("My Arch!", "x", path, table=table)
        (HOME / "no.glb").write_bytes(b"not a model at all")
        with self.assertRaisesRegex(ValueError, "no .glb"):
            glb.read(HOME / "no.glb")

    def test_tables_and_haks_are_understood(self):
        """A small game with spells, icons and placeables; one hak with mistakes in it, and one that has the same table"""
        rows = lambda *lines: "\n".join(("2DA V2.0", "", *lines)).encode()
        spells = rows(" Label Name IconResRef School TargetType Counter1 Category FeatID", "0 Bless 201 is_bless V 0x09 1 1 ****", "1 Bane 202 is_bane E 0x02 0 2 65537",
                      "2 Light 203 is_light V 0x01 **** 1 0", "3 Dark 204 is_bane N 0x3 2 1 ****")
        game = {"spells.2da": spells, "categories.2da": rows(" Category", "0 Harm", "1 Help"), "feat.2da": rows(" LABEL FEAT", "0 Alert 301", "1 Brave 302"),
                "iprp_spells.2da": rows(" Label Name SpellIndex", "0 Bane_(3) 202 1"), "is_bless.tga": b"", "is_bane.tga": b"", "is_light.tga": b"",
                "placeables.2da": rows(" Label StrRef ModelName Static", "0 Chest 5645 plc_a01 0", *(f"{n} **** **** USER ****" for n in range(1, 71)), "71 Late 1 plc_a01 0"),
                "plc_a01.mdl": b"", "plc_a01.pwk": b"", "wood.tga": b""}
        box = lambda picture: modelbox.model("x", [modelbox.mesh(glb.Part(glb.Material("m", (1, 1, 1, 1), None, False), [(0, 0, 0), (1, 0, 0), (0, 0, 1)], [(0, 1, 0)] * 3,
                                                                          [(0, 0)] * 3, [(0, 1, 2)]), "g", "x", picture)])
        texts = {201: "Bless", 202: "Bane", 203: "Light", 204: "Darkness", 301: "Alertness", 302: "Bravery", 5645: "Chest"}
        with mock.patch.object(rulebook, "base", lambda: game), mock.patch.object(palette, "text_of", lambda n: texts.get(n, "")):
            shelf = rulebook.Shelf()
            whole = rulebook.about_table(shelf, "spells")
            for part in ("Every spell", "Name: text in the game", "IconResRef: icon, 32 x 32, name of a picture", "row of spells.2da", "used by: spells (SubRadSpell1", "iprp_spells (SpellIndex)",
                         "go to the end"):
                self.assertIn(part, whole)
            self.assertIn("Free for your own rows: 1-70", rulebook.about_table(shelf, "placeables"))
            row = rulebook.about_row(shelf, "spells", "bane")
            for part in ('Name = 202; "Bane"', "School = E; enchantment", "TargetType = 0x02; creature", "Counter1 = 0; spells 0 Bless", "Category = 2; categories 1 Help", "FeatID = 65537; feat 1 Brave",
                         "iprp_spells 0 Bane_(3) (SpellIndex)", "spells 0 Bless (Counter1)"):
                self.assertIn(part, row)
            self.assertNotIn("BROKEN", row)
            with self.assertRaisesRegex(ValueError, "Similar: .*Light"):
                rulebook.about_row(shelf, "spells", "lihgt")
            with self.assertRaisesRegex(ValueError, "Similar: spells"):
                rulebook.about_table(shelf, "spels")

            table = hakbox.Table(spells)
            hakbox.change_table(table, [{"row": "new", "copy_of": 0, "set": {"Label": "Blast", "IconResRef": "is_blast", "Counter1": 44}}, {"row": 2, "set": {"School": "N"}}])
            things_in = hakbox.Table(game["placeables.2da"])
            self.assertEqual(modelbox.put_row(things_in, "ModelName", "my_box", {"Label": "Box", "ModelName": "my_box", "Static": 1}), 1)  # where the game keeps room
            self.assertEqual((len(things_in.rows), things_in.rows[1]), (72, ["Box", None, "my_box", "1"]))
            self.assertEqual(modelbox.put_row(things_in, "ModelName", "my_box", {"Label": "Boxes"}), 1)  # the same one again
            hakbox.write("zz_one", {"spells.2da": table.data(), "placeables.2da": things_in.data(), "my_box.mdl": box("wood"), "my_tree.mdl": box("bark"), "idle.tga": b"",
                                    "my_box.utp": template("UTP ", Appearance=gff.Dword(1)), "my_lost.utp": template("UTP ", Appearance=gff.Dword(9))})
            shelf = rulebook.Shelf(["zz_one"])
            said = rulebook.check(shelf, "zz_one")
            for part in ("1 placeables", "my_tree.mdl: the picture bark is missing", "row 4 Blast, IconResRef: there is no picture is_blast", "Counter1: spells.2da has no row 44",
                         "my_lost.utp: placeables.2da has no row 9", "my_box has no walk map", "nothing in this hak uses: idle"):
                self.assertIn(part, said)
            self.assertNotIn("my_box.utp", said)
            self.assertNotIn("Light", said)  # changed, but nothing wrong with it
            self.assertIn("BROKEN: Counter1", rulebook.about_row(shelf, "spells", 4))
            self.assertIn("Changed from the game's: School V -> N", rulebook.about_row(shelf, "spells", 2))

            other = hakbox.Table(spells)
            hakbox.change_table(other, [{"row": "new", "copy_of": 1, "set": {"Label": "Gust"}}, {"row": "new", "copy_of": 1, "set": {"Label": "Rain"}}, {"row": 2, "set": {"IconResRef": "is_bless"}}])
            hakbox.write("zz_two", {"spells.2da": other.data()})
            shelf = rulebook.Shelf(["zz_one", "zz_two", "zz_none"])
            self.assertRegex(" ".join(rulebook.order(shelf)), "zz_one wins over zz_two: spells.2da .*merge_2da.*aren't installed: zz_none")
            both, said, clashes = rulebook.merged(shelf, "spells", shelf.haks)
            self.assertEqual([r[0] for r in both.rows], ["Bless", "Bane", "Light", "Dark", "Blast", "Rain"])
            self.assertEqual((both.rows[2][2], both.rows[2][3], clashes), ("is_bless", "N", 1))  # what each of them changed
            self.assertIn("CLASH in row 4: zz_one (Blast) wins over zz_two", " ".join(said))
            with self.assertRaisesRegex(ValueError, "only one of them, zz_one"):
                rulebook.merged(shelf, "placeables", shelf.haks)
        for hak in ("zz_one", "zz_two"):
            hakbox.hak_path(hak).unlink()

    def test_what_the_tables_mean_fits_the_game(self):
        """Every column that is explained exists, and every row it points to too"""
        game = rulebook.base()
        if "spells.2da" not in game:
            self.skipTest("the game isn't here")
        shelf = rulebook.Shelf()
        for name, cells in rulebook.meanings.COLUMNS.items():
            table = shelf.table(name)
            for column in rulebook.columns(shelf, name):
                if column.to:
                    there = shelf.table(column.to)
                    numbers = [int(v) for v in column.values if v.isdigit()]
                    self.assertGreater(sum(n % 65536 - column.back < len(there.rows) for n in numbers), 0.9 * len(numbers) - 1, (name, column.name))
            self.assertEqual({c.lower() for c in cells} - {c.lower() for c in table.columns}, set(), name)

    # ---- repairing models ----
    def solid(self, low=(-0.5, -0.5, 0), high=(0.5, 0.5, 1), material=None, name="box", laid=1.0):
        """A closed box of 12 triangles that is fine: laid so many times for a meter"""
        spots, normals, rows, faces = [], [], [], []
        for axis in range(3):
            for end, sign in ((low, -1), (high, 1)):
                at, (u, v) = len(spots), ((axis + 1) % 3, (axis + 2) % 3)
                for a, b in ((low[u], low[v]), (high[u], low[v]), (high[u], high[v]), (low[u], high[v])):
                    spots.append(tuple({axis: end[axis], u: a, v: b}[i] for i in range(3)))
                    normals.append(tuple(sign if i == axis else 0 for i in range(3)))
                    rows.append((a * laid, b * laid))
                faces += [(at, at + 1, at + 2), (at, at + 2, at + 3)] if sign > 0 else [(at, at + 2, at + 1), (at, at + 3, at + 2)]
        return glb.Part(material or self.stuff(), spots, normals, rows, faces, name)

    def stuff(self, name="stone", picture=None, color=(1, 1, 1, 1)):
        """A material whose picture fits together at its edges"""
        if picture is None:
            noise = Image.effect_noise((64, 64), 40).convert("RGB")
            picture = Image.merge("RGBA", (*noise.split(), Image.new("L", (64, 64), 255)))
        return glb.Material(name, color, picture, False)

    def outward(self, parts):
        """How much of the triangles looks away from the middle of its own piece"""
        good = every = 0
        for p in parts:
            middle = [sum(s[i] for s in p.spots) / len(p.spots) for i in range(3)]
            for a, b, c in p.faces:
                way = mender.across(p.spots[a], p.spots[b], p.spots[c])
                good += mender.dot(way, mender.less(p.spots[a], middle)) > 0
                every += 1
        return good / every

    def test_a_sound_model_is_left_alone(self):
        for parts in ([self.solid()], [self.solid(), self.solid((-0.6, -0.6, 1), (0.6, 0.6, 1.2), name="lid")]):
            out, done, left = mender.mended(parts)
            self.assertEqual((done, left), ([], []))
            self.assertEqual([(p.spots, p.normals, p.laid, p.faces) for p in out], [(p.spots, p.normals, p.laid, p.faces) for p in parts])

    def test_the_shape_of_a_model_is_repaired(self):
        box = self.solid()
        inside_out = box.like(box.spots, [tuple(-v for v in n) for n in box.normals], box.laid, [(a, c, b) for a, b, c in box.faces])
        out, done, _ = mender.mended([inside_out])
        self.assertIn("12 triangles of 12 showed the back", done[0])
        self.assertEqual(self.outward(out), 1)
        self.assertEqual({n for p in out for n in p.normals}, set(box.normals))

        one_side = box.like(box.spots, box.normals, box.laid, [(a, c, b) if n in (2, 3) else (a, b, c) for n, (a, b, c) in enumerate(box.faces)])
        out, done, _ = mender.mended([one_side])
        self.assertIn("2 triangles of 12", done[0])
        self.assertEqual(self.outward(out), 1)

        at = len(box.spots)  # a triangle that is there twice, one without a surface, and a crumb far away
        crumb = [(3, 3, 3), (3.0005, 3, 3), (3, 3.0005, 3)]
        messy = box.like(box.spots + crumb, box.normals + [(0, 0, 1)] * 3, box.laid + [(0, 0)] * 3, [*box.faces, box.faces[0], (0, 0, 1), (at, at + 1, at + 2)])
        out, done, _ = mender.mended([messy])
        self.assertEqual(sum(len(p.faces) for p in out), 12)
        self.assertEqual(len([d for d in done if "removed" in d]), 3)

        half = lambda x: [glb.Part(box.material, [(x, 0, 0), (x + 1, 0, 0), (x + 1, 0, 1), (x, 0, 1)], [(0, -1, 0)] * 4, [(x, 0), (x + 1, 0), (x + 1, 1), (x, 1)], [(0, 1, 2), (0, 2, 3)], "wall")]
        out, done, _ = mender.mended([*half(0), *half(1.002)])  # two millimeters apart
        self.assertTrue(any("almost touched joined" in d for d in done), done)
        self.assertEqual(len({round(p[0], 4) for q in out for p in q.spots}), 3)

        out, done, _ = mender.mended(half(0))  # like a flag: whoever goes around it sees nothing
        self.assertTrue(any("got a back" in d for d in done), done)
        self.assertEqual(sum(len(p.faces) for p in out), 4)

        plate = glb.Part(self.stuff("sign"), [(-0.2, -0.5, 0.4), (0.2, -0.5, 0.4), (0.2, -0.5, 0.7), (-0.2, -0.5, 0.7)], [(0, -1, 0)] * 4, [(0, 0), (0.4, 0), (0.4, 0.3), (0, 0.3)],
                         [(0, 1, 2), (0, 2, 3)], "sign")
        out, done, _ = mender.mended([box, plate])
        self.assertTrue(any("flicker" in d for d in done), done)
        self.assertLess(max(p[1] for q in out if q.name == "sign" for p in q.spots), -0.501)
        self.assertEqual({p for q in out if q.name == "box" for p in q.spots}, set(box.spots))  # the larger one stays
        self.assertEqual(mender.mended(out)[1], [])

        dark = box.like(box.spots, [(0, 0, 0)] * len(box.spots), box.laid, box.faces)
        out, done, _ = mender.mended([dark])
        self.assertIn("without a direction for the light", done[0])
        self.assertEqual({tuple(round(v, 3) + 0.0 for v in n) for p in out for n in p.normals}, {tuple(v + 0.0 for v in n) for n in box.normals})

    def ball(self, r=1.0, at=(0, 0, 0), rings=12, material=None, name="ball"):
        spots = [tuple(m + r * v for m, v in zip(at, (math.sin(math.pi * i / rings) * math.cos(2 * math.pi * j / rings), math.sin(math.pi * i / rings) * math.sin(2 * math.pi * j / rings),
                                                       math.cos(math.pi * i / rings)))) for i in range(rings + 1) for j in range(rings + 1)]
        faces = [f for i in range(rings) for j in range(rings) for n in (i * (rings + 1) + j,) for f in ((n, n + rings + 1, n + 1), (n + 1, n + rings + 1, n + rings + 2))]
        faces = [f for f in faces if len({tuple(round(v, 6) for v in spots[c]) for c in f}) == 3]
        return glb.Part(material or self.stuff(), spots, [glb.unit(mender.less(p, at)) for p in spots], [(j / rings * 2, 1 - i / rings) for i in range(rings + 1) for j in range(rings + 1)], faces, name)

    def test_holes_are_closed_and_eyes_stay(self):
        ball = self.ball(rings=24)
        hole = next(n for n, f in enumerate(ball.faces) if all(abs(ball.spots[c][2]) < 0.6 and ball.spots[c][1] < -0.5 for c in f))
        open_ = ball.like(ball.spots, ball.normals, ball.laid, [f for n, f in enumerate(ball.faces) if n not in (hole, hole + 1)])
        out, done, _ = mender.mended([open_])
        self.assertTrue(any("1 small hole closed" in d for d in done), done)
        self.assertEqual([e for e, both in mender.Body(out).edges.items() if len(both) == 1], [])
        middle = [sum(ball.spots[c][i] for n in (hole, hole + 1) for c in ball.faces[n]) / 6 for i in range(3)]
        eye = self.ball(0.25, [v * 0.8 for v in middle], 8, self.stuff("eye"), "eye")
        out, done, _ = mender.mended([open_, eye])
        self.assertFalse(any("hole" in d for d in done), done)

    def test_missing_halves_are_closed_and_openings_stay(self):
        box = self.solid(material=self.stuff("wood"))
        around = [n for n, f in enumerate(box.faces) if {(0.5, -0.5, 1), (0.5, 0.5, 1)} <= {box.spots[c] for c in f}]  # both at the edge between the top and the right side
        halves = box.like(box.spots, box.normals, box.laid, [f for n, f in enumerate(box.faces) if n not in around])
        self.assertEqual(len(halves.faces), 10)
        out, done, _ = mender.mended([halves])
        self.assertIn("1 small hole closed.", done)
        self.assertEqual([e for e, both in mender.Body(out).edges.items() if len(both) != 2], [])
        laid = lambda parts: {(tuple(round(v, 4) + 0.0 for v in p.spots[c]), tuple(round(v, 4) + 0.0 for v in p.laid[c]), p.normals[c]) for p in parts for f in p.faces for c in f}
        self.assertEqual(laid(out), laid([box]))  # the picture goes on as it was
        top = [n for n, f in enumerate(box.faces) if all(box.spots[c][2] == 1 for c in f)]
        self.assertEqual(mender.holes(mender.Body([box.like(box.spots, box.normals, box.laid, [f for n, f in enumerate(box.faces) if n not in top])]))[1], 0)  # no lid
        spots = [(x, 0, z) for z in range(4) for x in range(4)]
        wall = glb.Part(self.stuff(), spots, [(0, -1, 0)] * 16, [(x / 3, z / 3) for x, _, z in spots],
                        [f for z in range(3) for x in range(3) if (x, z) != (1, 1) for n in (4 * z + x,) for f in ((n, n + 1, n + 5), (n, n + 5, n + 4))], "wall")
        self.assertEqual(mender.holes(mender.Body([wall]))[1], 0)  # a window

    def test_too_many_triangles_become_fewer(self):
        ball = self.ball(rings=40)
        out, done, _ = mender.mended([ball], most=700)
        self.assertLessEqual(sum(len(p.faces) for p in out), 700)
        self.assertTrue(all(0.93 < math.hypot(*p) < 1.01 for q in out for p in q.spots))
        self.assertIn("became", done[0])
        with mock.patch.object(modelbox, "HUGE", 100), self.assertRaisesRegex(ValueError, "more than 100 are refused"):
            modelbox.mended([ball])
        with mock.patch.object(modelbox, "MOST", 1000), mock.patch.object(modelbox, "EASY", 500):
            self.assertLessEqual(sum(len(p.faces) for p in modelbox.mended([ball])[0]), 500)
            with self.assertRaisesRegex(ValueError, "more than 1000 are refused"):
                modelbox.mended([ball], repair=False)

    def test_a_room_keeps_its_open_walls(self):
        """In a room one looks at walls from inside. What stands in it is still turned around if it is inside out"""
        room = self.solid((-4, -4, 0), (4, 4, 3), name="room")
        room = room.like(room.spots, room.normals, room.laid, [(a, c, b) for a, b, c in room.faces])
        pot = self.solid((-0.3, -0.3, 0.1), (0.3, 0.3, 0.8), name="pot")
        pot = pot.like(pot.spots, pot.normals, pot.laid, [(a, c, b) for a, b, c in pot.faces])
        out, done, _ = mender.mended([room, pot], room=True)
        self.assertIn("12 triangles of 24 showed the back", done[0])
        self.assertEqual([round(self.outward([p])) for p in out], [0, 1])

    def test_the_pictures_of_a_model_are_repaired(self):
        boards = Image.new("RGB", (64, 64), "#7a5a3a")
        pen = ImageDraw.Draw(boards)
        for x in range(0, 64, 16):
            pen.line((x, 0, x, 63), fill="#2a1a0a", width=2)
        wood = lambda: self.stuff("wood", boards.convert("RGBA"))
        box = self.solid(material=wood())
        none = box.like(box.spots, box.normals, [(0.3, 0.3)] * len(box.spots), box.faces, material=box.material)
        out, done, _ = mender.mended([none])
        self.assertIn("was not laid on 100% of the surface", " ".join(done))
        dots = [h[0] for p in out for h in mender.laid_out(p, (64, 64))]
        self.assertLess(max(dots) / min(dots), 1.01)  # everywhere at the same scale
        self.assertEqual(mender.mended(out)[1], [])

        long = self.solid((-2, -0.5, 0), (2, 0.5, 1), wood())  # one side is drawn out over four meters
        smeared = long.like(long.spots, long.normals, [(u * 0.02, v) if long.normals[n][1] < 0 else (u, v) for n, (u, v) in enumerate(long.laid)], long.faces)
        out, done, _ = mender.mended([smeared])
        self.assertIn("drawn out of shape", " ".join(done))
        self.assertLess(max(h[1] for p in out for h in mender.laid_out(p, (64, 64))), 2)

        noise = Image.effect_noise((128, 128), 60).convert("RGBA")
        painted = noise.copy()  # for this model: different scales are meant
        painted.paste("#402010", (0, 40, 128, 90))
        self.assertEqual([mender.same_all_over(p) for p in (noise, painted, boards)], [True, False, True])
        for picture in (noise, painted):
            skin = self.ball(material=self.stuff("skin", picture))
            skin.laid = [(u / 2, v) for u, v in skin.laid]
            self.assertEqual(mender.mended([skin])[1], [])

        def three(picture, much, last):  # three boxes with one picture, the last one laid in another way
            parts, stuff = [self.solid((n * 1.2, 0, 0), (n * 1.2 + 1, 1, 1), name=f"box{n}", laid=much) for n in range(3)], self.stuff("skin", picture)
            parts[2].laid = [last(u, v) for u, v in parts[2].laid]
            return [p.like(p.spots, p.normals, p.laid, p.faces, material=stuff) for p in parts]
        out, done, _ = mender.mended(three(noise, 1.7, lambda u, v: (u * 5, v * 5)))  # the same stuff all over
        self.assertIn("was far too large or too small on 33% of the surface", " ".join(done))
        dots = [h[0] for p in out for h in mender.laid_out(p, noise.size)]
        self.assertLess(max(dots) / min(dots), 1.01)
        tiny = [p.like(p.spots, p.normals, [(u * 20, v * 20) for u, v in p.laid] if n else p.laid, p.faces) for n, p in enumerate(three(noise, 1.7, lambda u, v: (u, v)))]
        out, done, _ = mender.mended(tiny)  # the one that can be right counts, not the most
        self.assertTrue(all(128 * 1.4 < h[0] < 128 * 2.1 for p in out for h in mender.laid_out(p, noise.size)), done)
        self.assertEqual(mender.mended(three(painted, 0.25, lambda u, v: (0.2, 0.9)))[1], [])  # takes its color from one spot of the picture
        self.assertIn("is wrong on 33% of the surface", " ".join(mender.mended(three(painted, 0.25, lambda u, v: (0, 0)))[2]))  # has no layout

        own = glb.Material("game:tcn01_wall01", (1, 1, 1, 1), painted, False)
        own.of_game = "tcn01_wall01"
        wall = self.solid((0, 0, 0), (4, 0.3, 3), own)
        smeared = wall.like(wall.spots, wall.normals, [(u * 0.02, v * 3) for u, v in wall.laid], wall.faces)
        self.assertEqual(mender.layouts([smeared])[1], [])
        out, done, _ = mender.layouts([smeared], lambda name: 2.0)  # the game repeats it every 2 m, so it was never painted for this wall
        self.assertIn("2 m for one repeat", " ".join(done))
        self.assertTrue(all(48 < h[0] < 90 and h[1] < 1.5 for h in mender.laid_out(out[0], (128, 128))))

        slope = Image.merge("RGBA", (*[Image.linear_gradient("L").rotate(90).resize((64, 64))] * 3, Image.new("L", (64, 64), 255)))
        wide = self.solid((-2, -0.5, 0), (2, 0.5, 1), self.stuff("slope", slope))
        out, done, _ = mender.mended([wide])
        self.assertIn("left and right edges didn't fit", " ".join(done))
        self.assertTrue(mender.seam(slope, 0) and not mender.seam(out[0].material.picture, 0))

        leaf = Image.new("RGBA", (64, 64), (255, 255, 255, 0))
        ImageDraw.Draw(leaf).ellipse((12, 12, 52, 52), fill=(30, 90, 20, 255))
        out, done, _ = mender.mended([self.solid(material=self.stuff("leaf", leaf))])
        self.assertIn("a rim of another color", " ".join(done))
        page = out[0].material.picture
        self.assertEqual(page.getchannel("A").tobytes(), leaf.getchannel("A").tobytes())
        self.assertLess(page.getpixel((10, 32))[0], 60)  # beside the leaf it is green now, too

        same = [self.stuff("a", boards.convert("RGBA")), self.stuff("b", boards.convert("RGBA"))]
        out, done, _ = mender.mended([self.solid(material=same[0]), self.solid((1, 0, 0), (2, 1, 1), same[1], "other")])
        self.assertIn("1 picture that was there twice is used once now.", done)
        self.assertEqual(len({id(p.material) for p in out}), 1)

        pink = self.stuff("pink", Image.new("RGBA", (64, 64), "#ff40ff"))
        pink.picture.paste("#e030e0", (0, 0, 32, 32))
        out, done, _ = mender.mended([self.solid(material=pink)], like=[(90, 80, 70), (110, 100, 90)])  # among gray stones
        self.assertIn("its color was far from what is around it", " ".join(done))
        self.assertLess(mender.light(out[0].material.picture.getpixel((40, 40))), 140)
        self.assertGreater(mender.compared([none], out).width, 1000)

    def gltf_with_everything(self, path, **material):
        """A file with an object in another one, mirrored; bones with weights; a shape key; painted corners; a movement; and two layouts"""
        box, raw, views, forms = self.solid(), bytearray(), [], []

        def put(rows, kind, code="f"):
            data = bits(f"<{len(rows) * len(rows[0])}{code}", *(v for row in rows for v in row))
            views.append({"buffer": 0, "byteOffset": len(raw), "byteLength": len(data)})
            raw.extend(data + b"\0" * (-len(data) % 4))
            forms.append({"bufferView": len(views) - 1, "componentType": {"f": 5126, "H": 5123}[code], "count": len(rows), "type": kind})
            return len(forms) - 1
        flip = lambda p: (p[0], p[2], -p[1])
        many = len(box.spots)
        weights = [(p[2], 1 - p[2], 0, 0) for p in box.spots]
        faces = [(c,) for f in box.faces[1:] + [(box.faces[0][0], box.faces[0][2], box.faces[0][1])] for c in f]  # one triangle is turned the wrong way
        piece = {"attributes": {"POSITION": put([flip(p) for p in box.spots], "VEC3"), "NORMAL": put([flip(n) for n in box.normals], "VEC3"),
                                "TEXCOORD_0": put([(0.5, 0.5)] * many, "VEC2"), "TEXCOORD_1": put([(u, 1 - v) for u, v in box.laid], "VEC2"),
                                "JOINTS_0": put([(1, 0, 0, 0)] * many, "VEC4", "H"), "WEIGHTS_0": put(weights, "VEC4"),
                                "COLOR_0": put([(0.5, 0.25, 1.0)] * many, "VEC3")},
                 "indices": put(faces, "SCALAR", "H"), "material": 0, "targets": [{"POSITION": put([(0, p[2] * 0.1, 0) for p in box.spots], "VEC3")}]}
        still = [1.0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
        times, turns = put([(0.0,), (0.5,), (1.0,)], "SCALAR"), put([(0, 0, 0, 1), (0, 0.7071, 0, 0.7071), (0, 0, 0, 1)], "VEC4")
        what = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "bufferViews": views, "accessors": forms,
                "nodes": [{"name": "root", "translation": [1, 2, 3], "rotation": [0, 0.3826834, 0, 0.9238795], "children": [1, 2]},
                          {"name": "coat", "mesh": 0, "skin": 0, "scale": [-2, 1, 0.5], "translation": [0, 1, 0]},
                          {"name": "hip", "children": [3]}, {"name": "head", "translation": [0, 1, 0]}],
                "skins": [{"joints": [2, 3], "inverseBindMatrices": put([still, still], "MAT4")}], "meshes": [{"name": "coat", "primitives": [piece], "weights": [0.0]}],
                "animations": [{"name": "nod", "samplers": [{"input": times, "output": turns}], "channels": [{"sampler": 0, "target": {"node": 3, "path": "rotation"}}]}],
                "materials": [{"name": "cloth", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0, "texCoord": 1, "extensions": {"KHR_texture_transform": {"offset": [0.25, 0], "scale": [2, 2]}}}}, **material}],
                "textures": [{"source": 0}], "images": [{"uri": "pictures/cloth%20one.png"}]}
        what["buffers"] = [{"byteLength": len(raw), "uri": "data.bin"}]
        (path.parent / "pictures").mkdir(parents=True, exist_ok=True)
        painted = Image.effect_noise((32, 32), 50).convert("RGB")
        painted.paste("#503010", (0, 0, 16, 32))
        painted.save(path.parent / "pictures" / "cloth one.png")
        (path.parent / "data.bin").write_bytes(raw)
        path.write_text(json.dumps(what))
        return path

    def test_a_repaired_file_keeps_bones_and_movements(self):
        """Also of a .gltf with its files beside it: objects, origins, weights, shape keys, movements and painted corners stay, and only the fault is gone"""
        path = self.gltf_with_everything(HOME / "whole" / "coat.gltf")
        target, said, page = modelbox.repaired(path, HOME / "mended")
        self.assertEqual(target, HOME / "mended" / "coat.glb")
        self.assertIn("1 triangle of 12 showed the back", " ".join(said))
        one, two = glb.File(path), glb.File(target)
        before, after = glb.read(one), glb.read(two)
        near = lambda rows: {tuple(round(v, 4) + 0.0 for v in row) for row in rows}
        self.assertEqual(near(before[0].spots), near(after[0].spots))
        self.assertEqual(near(before[0].laid), near(after[0].laid))  # the change that the material made to the layout is in it once
        self.assertEqual(self.outward(after), 1)
        self.assertEqual({n: (node.above, near([node.spot, node.turn])) for n, node in glb.nodes(path).items()}, {n: (node.above, near([node.spot, node.turn])) for n, node in glb.nodes(target).items()})
        self.assertEqual(glb.animations(path).keys(), glb.animations(target).keys())
        self.assertEqual(near(v for _, v in glb.animations(target)["nod"][1]["head"]["turn"]), near(v for _, v in glb.animations(path)["nod"][1]["head"]["turn"]))
        piece = two.what["meshes"][two.what["nodes"][1]["mesh"]]["primitives"][0]
        heights = [p[1] for p in two.rows(piece["attributes"]["POSITION"])]
        for name, want in (("WEIGHTS_0", lambda h: (h, 1 - h, 0, 0)), ("COLOR_0", lambda h: (0.5, 0.25, 1)), ("JOINTS_0", lambda h: (1, 0, 0, 0)), ("TEXCOORD_0", lambda h: (0.5, 0.5))):
            for h, row in zip(heights, two.rows(piece["attributes"][name]), strict=True):
                for a, b in zip(row, want(h)):
                    self.assertAlmostEqual(a, b, 5)
        self.assertEqual([round(v[1], 4) for v in two.rows(piece["targets"][0]["POSITION"])], [round(h * 0.1, 4) for h in heights])
        self.assertEqual(two.what["skins"][0]["joints"], [2, 3])
        self.assertEqual(after[0].material.picture.tobytes(), before[0].material.picture.tobytes())
        self.assertTrue(any("its corners are painted, too" in line for line in said), said)
        self.assertGreater(page.width, 500)
        # in the same folder the file itself stays
        again, said, _ = modelbox.repaired(target, target.parent)
        self.assertIsNone(again)
        self.assertIn("Nothing had to be repaired.", said)
        copy = (HOME / "mended" / "bad.glb")
        copy.write_bytes(glb_of([((0, 0, 1), (1, 1, 1), 0), ((0, 0, 1), (1, 1, 1), 0)]))
        self.assertEqual(modelbox.repaired(copy, copy.parent)[0].name, "bad_2.glb")

    def test_files_with_something_missing(self):
        path = self.gltf_with_everything(HOME / "missing" / "coat.gltf")
        (path.parent / "pictures" / "cloth one.png").unlink()
        parts = glb.read(path)
        self.assertIsNone(parts[0].material.picture)
        self.assertIn("Find Missing Files", parts[0].material.trouble)
        _, said = modelbox.mended(parts)
        self.assertTrue(any(line.startswith("LOOK: cloth: ") for line in said), said)
        (HOME / "secret.png").write_bytes(b"x")
        what = json.loads(path.read_text())
        what["images"][0]["uri"] = "../secret.png"  # only its own folder is looked at
        path.write_text(json.dumps(what))
        self.assertIn("not beside it", glb.read(path)[0].material.trouble)
        what["extensionsRequired"] = ["KHR_draco_mesh_compression"]
        path.write_text(json.dumps(what))
        with self.assertRaisesRegex(ValueError, "without compression"):
            glb.read(path)

    def test_painted_corners_become_a_picture(self):
        """The game doesn't draw them. Blender writes no layout then"""
        box = self.solid(material=glb.Material("paint", (1, 1, 1, 1), None, False))
        box.origin, box.paint = (0, 0), [(1, 0, 0) if p[2] > 0.5 else (0, 0, 1) for p in box.spots]
        out, done, left = mender.mended([box])
        self.assertIn("the painted corners became a picture", " ".join(done))
        self.assertEqual(left, [])
        look = out[0].material.picture
        wide, high = look.size
        top = next(f for f in out[0].faces if all(out[0].spots[c][2] > 0.9 for c in f))
        r, g, b, _ = look.getpixel((int(out[0].laid[top[0]][0] * wide), int((1 - out[0].laid[top[0]][1]) * high)))
        self.assertTrue(r > 240 and g < 10 and b < 10, (r, g, b))

    def test_what_moves_gets_a_back(self):
        """Behind a lid nothing is seen until it opens"""
        body, lid = self.solid((-0.5, -0.3, 0), (0.5, 0.3, 0.5), name="body"), self.solid((-0.5, -0.3, 0.5), (0.5, 0.3, 0.7), name="lid")
        open_ = [p.like(p.spots, p.normals, p.laid, [f for f in p.faces if not all(abs(p.spots[c][2] - 0.5) < 1e-6 for c in f)]) for p in (body, lid)]
        self.assertEqual(mender.mended(open_)[1], [])
        out, done, _ = mender.mended(open_, moving=["lid"])
        self.assertIn("seen from behind when lid moves got a back", " ".join(done))

    def test_repair_can_be_left_out(self):
        """The tools repair by themselves, say what, and leave everything as it is if asked"""
        box = self.solid()
        path = HOME / "turned.glb"
        glb.write(path, [box.like(box.spots, box.normals, box.laid, [(a, c, b) for a, b, c in box.faces])])
        table = lambda: hakbox.Table(b"2DA V2.0\n\n Label StrRef ModelName Static SoundAppType\n0 Chest 5645 PLC_A01 0 1\n")
        with mock.patch.object(modelbox, "original_blueprint", lambda file: template("UTP ", LocName="x", Appearance=gff.Dword(3), Static=gff.Byte(1), Useable=gff.Byte(0),
                                                                                    HasInventory=gff.Byte(0), PortraitId=gff.Word(5))):
            _, said, parts, _ = modelbox.placeable("a_box", "Box", path, table=table())
            _, plain, as_it_was, _ = modelbox.placeable("a_box", "Box", path, table=table(), repair=False)
        self.assertTrue(any(line.startswith("Repaired: 12 triangles of 12") for line in said), said)
        self.assertEqual((self.outward(parts), self.outward(as_it_was)), (1, 0))
        self.assertFalse(any("epaired" in line for line in plain), plain)
        with mock.patch.object(aurora_mcp, "DATA", HOME / "data"):
            text, page = aurora_mcp.repair_model(str(path))
            self.assertIn("Written: ", text)
            self.assertEqual(self.outward(glb.read(HOME / "data" / "repaired" / "turned.glb")), 1)
            text, page = aurora_mcp.repair_model(str(HOME / "data" / "repaired" / "turned.glb"))
        self.assertNotIn("Written", text)

    def test_models_of_a_new_tileset_are_repaired(self):
        """What the tile maker gets: no faults, the game's picture and the color of the material in a picture, and in a room open walls stay open"""
        grain, seen, told = Image.new("RGBA", (64, 64), "#804020"), {}, []
        box = self.solid(material=glb.Material("game:tcn01_wood04", (1, 1, 1, 1), None, False))
        path = HOME / "tower.glb"
        glb.write(path, [box.like(box.spots, box.normals, box.laid, [(a, c, b) for a, b, c in box.faces])])

        def run(command, *args):
            if command == "save":
                wish = json.loads(Path(args[0]).read_text("utf-8"))
                seen.update({name: glb.read(source) for name, source in wish["files"].items() if name.endswith(".glb")}, design=wish["design"], files=wish["files"])
                return "a line\n" + json.dumps({"prefix": "ztf77", "id": "ztf77_x", "hak": "x"})
            return "ok"
        with mock.patch.object(tilesets, "run", run), mock.patch.object(modelbox, "game", lambda: {"tcn01_wood04.dds": tilemix.dds(grain)}), \
                mock.patch.object(modelbox, "repeats", lambda name: 2.0):
            design = {"name": "X", "interior": False}
            _, _, said = tilesets.make(design, {"art/tower.glb": str(path), "art/floor.png": str(HOME / "floor.png")})
            self.assertEqual(seen["design"], design)
            self.assertEqual(self.outward(seen["art/tower.glb"]), 1)
            self.assertEqual(seen["art/tower.glb"][0].material.picture.getpixel((5, 5)), Image.open(io.BytesIO(modelbox.tga(tilemix.read_picture(tilemix.dds(grain), ".dds")))).convert("RGBA").getpixel((5, 5)))
            self.assertIn("art/tower.glb: Repaired: 12 triangles", said)
            self.assertFalse(Path(seen["files"]["art/tower.glb"]).exists())  # it was only for the tile maker
            _, _, said = tilesets.make(design, {"art/tower.glb": str(path)}, repair=False)
            self.assertEqual((self.outward(seen["art/tower.glb"]), said), (0, "ok"))
            self.assertIsNotNone(seen["art/tower.glb"][0].material.picture)  # the game's picture comes along anyway
        self.assertTrue(tilesets.indoors({}))
        self.assertFalse(tilesets.indoors({"interior": False, "prefix": "ztf01"}))
        self.assertFalse(tilesets.indoors({"prefix": "ztf10"}))
        self.assertTrue(path.is_file())

    # ---- pictures of the game by words ----
    def test_pictures_are_found_by_words(self):
        rows = swatchbook.swatches()
        self.assertGreater(len(rows), 1500)
        self.assertGreater(sum(s.seen for s in rows.values()), 450)
        self.assertEqual({s.same for s in rows.values() if s.same} - set(rows), set())
        first = lambda what: swatchbook.found(what)[0]
        for what, kind, words in (("black metal", "metal", "black"), ("old oak", "wood", "oak"), ("red roof tiles", "roof", "red"), ("church window", "glass", "church"), ("ivy", "leaves", "ivy"),
                                  ("leather", "hide", "leather"), ("a carpet", "cloth", "carpet"), ("Marble", "stone", "marble"), ("lava", "lava", "lava")):
            self.assertEqual((first(what).kind, words in first(what).words), (kind, True), what)
        self.assertEqual([s.name for s in swatchbook.found("game:tcn01_wood05")], ["tcn01_wood05"])
        self.assertTrue(all(s.name.startswith("ttr01_wood") for s in swatchbook.found("ttr01_wood*")))
        self.assertEqual(swatchbook.found("qwertz"), [])
        self.assertIn("repeats every 4.51 m", rows["tcn01_wood05"].text())
        self.assertIn("one covers", rows["tin01_door065"].text())
        self.assertEqual([swatchbook.color_words(c) for c in ((0, 0, 0), (250, 250, 250), (90, 60, 40), (30, 30, 90), (200, 40, 30), (60, 110, 50))],
                         ["black", "white", "brown", "dark blue", "red", "green"])

    def test_the_picture_tool(self):
        noise = Image.effect_noise((64, 64), 60).convert("RGBA")
        with mock.patch.object(swatchbook, "opened", lambda name, haks=(): noise), mock.patch.object(aurora_mcp, "DATA", HOME / "data"):
            text, page = aurora_mcp.find_textures("dark planks")
            self.assertIn("1. ", text)
            self.assertGreater(Image.open(io.BytesIO(page.data)).width, 800)
            out = aurora_mcp.find_textures(write=["game:tcn01_wood05", "../../tcn01_wood04"])
            self.assertEqual((len(out), sorted(p.name for p in (HOME / "data" / "for_blender").glob("*.png"))), (1, ["tcn01_wood04.png", "tcn01_wood05.png"]))
        for wrong in ({}, {"what": "qwertz"}):
            with self.assertRaises(aurora_mcp.ToolError):
                aurora_mcp.find_textures(**wrong)

    def test_a_material_of_the_game(self):
        """game:NAME takes a picture of the game: no file of its own, and a wrong name is told"""
        grain = Image.new("RGBA", (64, 64), "#804020")
        grain.paste("#c08040", (0, 0, 32, 32))
        there = {"tcn01_wood04.dds": tilemix.dds(grain), "tcn01_roof01.dds": b""}
        path, read = HOME / "barn.glb", glb.read

        def named(name):
            return lambda file: [setattr(p.material, "name", name) or p for p in read(file)]
        path.write_bytes(glb_of([((0, 0, 1), (1, 1, 1), 0)]))
        with mock.patch.object(modelbox, "game", lambda: there):
            with mock.patch.object(glb, "read", named("game:TCN01_wood04.001")):
                parts, _ = modelbox.opened(path)
            self.assertEqual((parts[0].material.of_game, parts[0].material.picture.size, parts[0].material.color), ("tcn01_wood04", (64, 64), (1, 1, 1, 1)))
            self.assertEqual(modelbox.pictures(parts, "my_barn"), (["tcn01_wood04"] * len(parts), {}))
            with mock.patch.object(glb, "read", named("game:tcn01_wod04")), self.assertRaisesRegex(ValueError, "Similar: tcn01_wood04"):
                modelbox.opened(path)
        self.assertEqual(modelbox.opened(path)[0][0].material.of_game, None)

    def test_sharper_textures(self):
        """Which pictures belong to a name, and that a long job goes on where it stopped. The model itself is played by a plain enlargement."""
        grain = Image.effect_noise((64, 64), 60).convert("RGBA")
        numbers = Image.new("L", (64, 64), 4)
        numbers.paste(2, (0, 0, 32, 64))
        clear = Image.new("L", (64, 64), 1)
        clear.paste(0, (0, 0, 64, 8))
        box = modelbox.mesh(glb.Part(glb.Material("m", (1, 1, 1, 1), None, False), [(0, 0, 0), (1, 0, 0), (0, 0, 1)], [(0, 1, 0)] * 3, [(0, 0)] * 3, [(0, 1, 2)]), "g", "x", "aa_wood")
        there = {"aa_wood.dds": tilemix.dds(grain), "aa_plain.dds": tilemix.dds(Image.new("RGBA", (64, 64), "red")), "aa_big.dds": tilemix.dds(grain.resize((1024, 1024))),
                 "aa_steel.plt": modelbox.plt(grain.convert("L"), numbers, clear), "iwaa_icon.tga": b"", "x.mdl": modelbox.model("x", [box]),
                 "aa01.set": b"[TILE0]\nModel=X\n[TILE1]\nModel=x\n", "wswls_t_011.mdl": modelbox.model("x", [box]), "pmh0_head001.plt": b"", "pmh0_head001.mdl": b"\0" * 60,
                 "pmh0_chest001.mdl": modelbox.model("x", [box])}
        files = mock.Mock(get=there.get)
        forget = lambda: [kept.cache_clear() for kept in (sharper.pictures_there, sharper.group)]
        forget()
        self.addCleanup(forget)
        with mock.patch.object(monsters, "Files", lambda haks: files), mock.patch.object(sharper, "game", lambda: there):
            for wish, found in (("aa_wood.dds", ["aa_wood"]), ("X", ["aa_wood"]), ("tileset:aa01", ["aa_wood"]), ("*aa_*", ["aa_big", "aa_plain", "aa_steel", "aa_wood"]),
                                ("wswls_*", ["aa_wood"]), ("all faces", ["pmh0_head001"]), ("the original weapons", ["aa_wood"]), ("the whole world", ["aa_wood"])):
                self.assertEqual(sharper.names_for([wish], ())[0], found)
            self.assertEqual([sharper.groups_in(w) for w in ("all armors of the game", "everything", "troll")], [["armor"], list(sharper.WHOLE), []])
            with self.assertRaisesRegex(ValueError, "no tileset"):
                sharper.names_for(["tileset:zz"], ())
            names = sharper.names_for(["aa_*"], ())[0]
        folder, asked = HOME / "upscaler", []
        with mock.patch.object(sharper, "FOLDER", folder), self.assertRaisesRegex(ValueError, "ask the user"):
            sharper.sharpen(names, files)

        def one_picture(command, **_):
            """What upscale.py does in the time it has: one picture for each call"""
            job = json.loads(Path(command[-1]).read_text("utf-8"))
            asked.append(len(job["pictures"]))
            old, new = job["pictures"][0]
            with Image.open(old) as picture:
                picture.resize((256, 256)).save(new)
            return mock.Mock(returncode=0, stdout=json.dumps({"runs_on": "CPU"}) + "\n" + json.dumps({"done": new, "share": 0.5}) + "\n", stderr="")
        for name in ("model", "packages"):
            (folder / name).mkdir(parents=True)
        with mock.patch.object(sharper, "FOLDER", folder), mock.patch.object(sharper, "KEPT", HOME / "sharper"), mock.patch.object(sharper.subprocess, "run", one_picture):
            done, left, said, page = sharper.sharpen(names, files, most=1024)
            self.assertEqual((list(done), left), (["aa_steel.plt"], ["aa_wood"]))
            self.assertRegex(" ".join(said), "1 of 2 pictures.*The other 1 take about 1 minutes.*Large enough already: aa_big.*Only a color.*aa_plain.*milder")
            self.assertEqual(sorted(p.suffix for p in (HOME / "sharper").iterdir()), [".json", ".plain", ".plt"])
            done, left, _, page = sharper.sharpen(names, files, most=1024)
            self.assertEqual((sorted(done), left, asked), (["aa_steel.plt", "aa_wood.dds"], [], [2, 1]))
            sharper.sharpen(names, files, most=1024)
            self.assertEqual(len(asked), 2)  # everything is kept
            self.assertEqual(tilemix.read_picture(done["aa_wood.dds"].read_bytes(), "aa_wood.dds").size, (256, 256))
            self.assertEqual(list(sharper.sharpen(["aa_wood"], files, most=1024, as_png=True)[0]), ["aa_wood.png"])
            self.assertEqual([len(share) for share in sharper.shared_out(done, 1000)], [1, 1])
            sharper.tidy({done["aa_steel.plt"]}, 0)
            self.assertEqual([p.name for p in (HOME / "sharper").iterdir()], [done["aa_steel.plt"].name])
        light, colors, seen = sharper.read_plt(done["aa_steel.plt"].read_bytes())
        self.assertEqual((light.size, colors.getpixel((10, 200)), colors.getpixel((250, 200)), seen.getpixel((9, 9)), seen.getpixel((9, 99))), ((256, 256), 2, 4, 0, 1))
        self.assertEqual({v for _, v in colors.crop((0, 40, 256, 256)).getcolors()}, {2, 4})  # no number in between, which would be another color
        self.assertEqual(page.size, (1200, 300))

    def chest(self, named, back=0.0):
        """A box with a lid on it, as a .glb with names. back: where the lid has its origin"""
        def box(name, low, high):
            spots = [tuple((low, high)[n >> i & 1][i] for i in range(3)) for n in range(8)]
            faces = [(0, 2, 3), (0, 3, 1), (4, 5, 7), (4, 7, 6), (0, 1, 5), (0, 5, 4), (2, 6, 7), (2, 7, 3), (0, 4, 6), (0, 6, 2), (1, 3, 7), (1, 7, 5)]
            return glb.Part(wood, spots, [(0, 0, 1)] * 8, [(0, 0)] * 8, faces, name)
        wood = glb.Material("wood", (0.4, 0.2, 0.1, 1), None, False)
        path = HOME / named
        glb.write(path, [box("body", (-0.5, -0.3, 0), (0.5, 0.3, 0.5)), box("lid", (-0.5, -0.3, 0.5), (0.5, 0.3, 0.7))])
        return path

    PLACEABLES = b"2DA V2.0\n\n Label StrRef ModelName Static SoundAppType\n0 Chest 5645 PLC_A01 0 1\n"
    NOISES = b"2DA V2.0\n\n Label ArmorType Opened Closed Destroyed Used Locked\n0 chest_large wood op cl br **** lk\n1 lever wood **** **** br us lk\n"

    def thing(self, path, use="usable", **more):
        old = template("UTP ", LocName="x", Appearance=gff.Dword(3), Static=gff.Byte(1), Useable=gff.Byte(0), HasInventory=gff.Byte(0), PortraitId=gff.Word(5),
                       AnimationState=gff.Byte(0), OnUsed=gff.ResRef(""), Plot=gff.Byte(0))
        with mock.patch.object(modelbox, "original_blueprint", lambda file: old), mock.patch.object(gamesounds, "data_of", lambda name, haks=(): b"" if name == "as_creak" else None):
            files, said, parts, film = modelbox.placeable("my_box", "My Box", path, use=use, table=hakbox.Table(self.PLACEABLES),
                                                          tables=lambda name: hakbox.Table(self.NOISES), **more)
        return files, " ".join(said), things.checked(files["my_box.mdl"].decode(), "my_box"), gff.read(io.BytesIO(files["my_box.utp"]))[0], film

    def test_a_placeable_opens(self):
        path = self.chest("chest.glb")
        with wave.open(str(HOME / "shut.wav"), "wb") as file:
            file.setparams((1, 2, 8000, 0, "NONE", ""))
            file.writeframes(bytes(range(256)) * 20)
        files, said, made, blueprint, film = self.thing(path, wanted={"open": {"seconds": 0.6, "parts": {"lid": [-90, 0, 0]}}, "hinges": {"lid": "back bottom"}},
                                                        sounds={"open": "as_creak", "close": str(HOME / "shut.wav")})
        self.assertEqual(set(made), {"default", "close", "close2open", "open", "open2close", "damage", "die", "dead"})
        there = {"my_box.mdl": files["my_box.mdl"]}
        with mock.patch.object(monsters, "game", lambda: there), mock.patch.object(moves, "game", lambda: there):
            bones, _, _ = monsters.skeleton("my_box")
            opened = moves.places_at(bones, made["open"], 0)
            shut = moves.places_at(bones, made["close2open"], 0)
            self.assertEqual([round(v, 3) for v in opened["lid"][0]], [0, 0.3, 0.5])  # it turns around the edge at the back
            front = moves.rotated((0, -0.6, 0), opened["lid"][1])
            self.assertEqual([round(v, 3) for v in front], [0, 0, 0.6])  # and its front is on top
            self.assertEqual([round(v, 3) for v in moves.rotated((0, -0.6, 0), shut["lid"][1])], [0, -0.6, 0])
            self.assertIn("lid 90°", " ".join(moves.studied(bones, moves.found_in("my_box", None))))
        self.assertEqual((blueprint["Static"], blueprint["Useable"], blueprint["AnimationState"], str(blueprint["OnUsed"])), (0, 1, 2, "x2_plc_used_opn"))
        noises = hakbox.Table(files["placeableobjsnds.2da"])
        self.assertEqual(noises.rows[2], ["my_box", "wood", "as_creak", "my_box_c", "br", None, "lk"])
        self.assertEqual(files["my_box_c.wav"][:4], b"RIFF")
        self.assertEqual(hakbox.Table(files["placeables.2da"]).rows[1][-1], "2")
        self.assertEqual((film.width, film.height), (6 * 170, 184))
        self.assertNotIn("CHECK", said)
        text = files["my_box.mdl"].decode()  # a state that doesn't fit the next one is found
        broken = re.sub(r"(newanim open .*?node dummy lid\n.*?orientationkey\n)[^\n]+", r"\1      0.0 1 0 0 0.3", text, count=1, flags=re.S)
        with self.assertRaisesRegex(ValueError, "lid jumps from close2open to open"):
            things.checked(broken, "my_box")

    def test_a_placeable_is_switched_and_never_stops(self):
        path = self.chest("lamp.glb")
        files, said, made, blueprint, _ = self.thing(path, wanted={"switch": {"seconds": 1, "slide": {"lid": [0, 0, 0.4]}, "glow": {"lid": [0.2, 0.8, 1]}},
                                                     "on": {"seconds": 4, "parts": {"lid": [[0, 0, 0, 0], [4, 0, 0, 360]]}, "glow": {"lid": [[0, 0.2, 0.8, 1], [4, 0.2, 0.8, 1]]}}})
        self.assertEqual(set(made) - {"damage", "die", "dead", "default"}, {"on", "off", "on2off", "off2on"})
        self.assertAlmostEqual(moves.widest(made["on"])[1][0], 90, 0)  # a whole turn in 4 s, always at the same speed
        self.assertAlmostEqual(made["on"].places["lid"][0][1][2], 0.4, 3)  # and as high as the switch has lifted it
        self.assertEqual((blueprint["AnimationState"], str(blueprint["OnUsed"])), (5, "x2_plc_used_act"))
        text = files["my_box.mdl"].decode()
        state = lambda name: text.split(f"newanim {name} ")[1].split(f"doneanim {name} ")[0]
        self.assertIn("selfillumcolorkey\n      0.0000 0.000 0.000 0.000\n      1.0000 0.200 0.800 1.000", state("off2on"))
        self.assertIn("selfillumcolorkey\n      0.0000 0.000 0.000 0.000\n    endlist", state("off"))
        files, said, made, blueprint, _ = self.thing(path, use="static", wanted={"idle": {"seconds": 2, "parts": {"lid": [[0, 0, 0, 0], [1, 0, 0, 40]]}}})
        self.assertIn("goes back to its beginning", said)
        self.assertEqual((blueprint["Static"], blueprint["Plot"]), (0, 1))
        for wanted, wrong in (({"jump": {}}, "No movement 'jump'"), ({"open": {"parts": {"door": [0, 0, 9]}}}, "No object fits 'door'"),
                              ({"open": {"part": {}}}, "A movement has"), ({"open": {"glow": {"lid": [0, 0, 3]}}}, "0 to 1")):
            with self.assertRaisesRegex(ValueError, wrong):
                self.thing(path, wanted=wanted)

    def test_movements_keyframed_in_blender(self):
        """The lid turns by 90 degrees around the height in one second, and jerks when the keys are too close"""
        data = self.chest("keyed.glb").read_bytes()
        size, = unpack_from("<I", data, 12)
        what, raw = json.loads(data[20:20 + size]), data[28 + size:]
        for seconds, jerks in ((1.0, False), (0.05, True)):
            made, more = json.loads(json.dumps(what)), bits("<2f", 0, seconds) + bits("<8f", 0, 0, 0, 1, 0, math.sin(math.pi / 4), 0, math.cos(math.pi / 4))
            at = len(made["accessors"])
            made["bufferViews"] += [{"buffer": 0, "byteOffset": len(raw), "byteLength": 8}, {"buffer": 0, "byteOffset": len(raw) + 8, "byteLength": 32}]
            made["accessors"] += [{"bufferView": len(made["bufferViews"]) - 2, "componentType": 5126, "count": 2, "type": "SCALAR"},
                                  {"bufferView": len(made["bufferViews"]) - 1, "componentType": 5126, "count": 2, "type": "VEC4"}]
            lid = next(n for n, node in enumerate(made["nodes"]) if node["name"] == "lid")
            made["animations"] = [{"name": "open.001", "samplers": [{"input": at, "output": at + 1}], "channels": [{"sampler": 0, "target": {"node": lid, "path": "rotation"}}]}]
            text = json.dumps(made).encode()
            text += b" " * (-len(text) % 4)
            path = HOME / "keyed2.glb"
            path.write_bytes(bits("<4sII", b"glTF", 2, 28 + len(text) + len(raw + more)) + bits("<I4s", len(text), b"JSON") + text + bits("<I4s", len(raw + more), b"BIN\0") + raw + more)
            _, said, states, _, _ = self.thing(path)
            self.assertEqual("jerks" in said, jerks)
            self.assertEqual([round(v, 3) for v in moves.rotated((1, 0, 0), states["open"].turns["lid"][0][1])], [0, 1, 0])  # against the clock from above, as in Blender

    def test_a_model_becomes_an_item(self):
        """A stick of 1 m with a crossbar: as a sword, and as a helmet with a picture or with the player's colors"""
        patch = mock.patch.object(modelbox, "openings", lambda parts: [])  # that has a test of its own
        patch.start()
        self.addCleanup(patch.stop)
        rows = [b"0 1 longsword 1 4 2 WSwLs 10 100", b"1 2 helmet 2 2 1 helm 0 50", b"2 3 miscmedium 2 2 0 it_midmisc 0 200", b"3 4 armor 2 3 3 AArCl 0 100"]
        table = hakbox.Table(b"2DA V2.0\n\n Name label InvSlotWidth InvSlotHeight ModelType ItemClass MinRange MaxRange\n" + b"\n".join(rows))
        path = HOME / "stick.glb"
        path.write_bytes(glb_of([((0, 0, 0.4), (0.03, 0.01, 0.5), 0), ((0, 0, 0.1), (0.15, 0.02, 0.02), 1)]))
        there = {"wswls_b_011.mdl": b"", "helm_001.mdl": b"", "it_midmisc_001.mdl": b""}
        own = template("UTI ", LocalizedName="x", BaseItem=gff.Int(0), PropertiesList=gff.List([gff.Struct(0)]))
        plain = template("UTI ", LocalizedName="x", BaseItem=gff.Int(0), Cost=gff.Dword(30), ModelPart1=gff.Byte(1), PropertiesList=gff.List([]))
        self.assertEqual((modelbox.field(own, "BaseItem"), modelbox.field(own, "PropertiesList")[1], modelbox.field(plain, "PropertiesList")[1]), ((0, 0), 1, 0))
        bright = lambda number, color: [(v, v // 2 if number == 2 else v, 0) for v in range(256)]
        modelbox.plain_items.cache_clear()
        self.addCleanup(modelbox.plain_items.cache_clear)
        with mock.patch.object(modelbox, "game", lambda: {**there, "nw_a.uti": own, "nw_b.uti": plain}), mock.patch.object(modelbox, "palette_row", bright), \
                mock.patch.object(modelbox, "original_blueprint", lambda file: plain if file == "nw_b.uti" else self.fail(file)):
            files, said, _, icon = modelbox.item("stick", "Big Stick", path, "Longsword", "sticks", table=table)
            self.assertEqual(sorted(n for n in files if n.startswith("iw")), ["iwswls_b_021.tga", "iwswls_m_021.tga", "iwswls_t_021.tga"])  # 011 is taken
            corners = [p for _, face in tilemix.meshes(files["wswls_m_021.mdl"]) for p, _ in face]
            for axis, (low, high) in enumerate(((-0.02, 0.02), (-0.1, 0.9), (-0.15, 0.15))):  # the blade along y, its flat side to x
                self.assertAlmostEqual(min(p[axis] for p in corners), low, 4)
                self.assertAlmostEqual(max(p[axis] for p in corners), high, 4)
            self.assertEqual(tilemix.meshes(files["wswls_t_021.mdl"]), [])
            self.assertEqual((icon.size, Image.open(io.BytesIO(files["iwswls_m_021.tga"])).mode), ((32, 128), "RGBA"))
            self.assertEqual(Image.open(io.BytesIO(files["iwswls_b_021.tga"])).getextrema()[3], (0, 0))
            blueprint = gff.read(io.BytesIO(files["stick.uti"]))[0]
            self.assertEqual((blueprint["ModelPart1"], blueprint["ModelPart3"], blueprint["Cost"]), (21, 21, 30))
            hakbox.write("sticks", files)
            self.addCleanup((HOME / "hak" / "sticks.hak").unlink)
            self.assertIn("wswls_m_021.mdl", modelbox.item("stick", "Stick", path, "longsword", "sticks", table=table)[0])  # the same number again
            self.assertIn("wswls_m_031.mdl", modelbox.item("stick2", "Stick", path, "longsword", "sticks", table=table)[0])

            files, *_ = modelbox.item("hat", "Hat", path, "helmet", "sticks", table=table)
            self.assertEqual(sorted(files), ["hat.uti", "helm_002.dds", "helm_002.mdl", "ihelm_002.tga"])  # one picture, named like the model
            self.assertEqual({name for name, _ in tilemix.meshes(files["helm_002.mdl"])}, {"helm_002"})
            read = glb.read

            def named(path):
                parts = read(path)
                for part, name in zip(parts, ("metal1", "Cloth_2.001")):
                    part.material.name = name
                return parts
            with mock.patch.object(glb, "read", named):
                files, said, _, icon = modelbox.item("hat", "Hat", path, "helmet", "sticks", colors={"metal1": 3}, table=table)
            self.assertEqual(sorted(files), ["hat.uti", "helm_002.mdl", "helm_002.plt", "ihelm_002.plt"])
            self.assertEqual(set(files["helm_002.plt"][25::2]), {2, 5})  # metal1 and cloth2
            self.assertEqual((len(files["ihelm_002.plt"]), files["ihelm_002.plt"][24:26]), (24 + 64 * 64 * 2, b"\xff\0"))
            self.assertEqual(gff.read(io.BytesIO(files["hat.uti"]))[0]["Metal1Color"], 3)
            with mock.patch.object(glb, "read", lambda path: (parts := read(path), setattr(parts[0].material, "name", "metal1"))[0]):
                with self.assertRaisesRegex(ValueError, "all or none"):
                    modelbox.item("hat", "Hat", path, "helmet", "sticks", table=table)
            for base, why in (("armor", "make_armor"), ("spoon", "There are: armor, helmet")):
                with self.assertRaisesRegex(ValueError, why):
                    modelbox.item("x1", "x", path, base, "sticks", table=table)
            with self.assertRaisesRegex(ValueError, "0 to 175"):
                modelbox.item("x1", "x", path, "helmet", "sticks", colors={"metal1": 900}, table=table)

    def test_open_helmets_are_refused(self):
        path, skin = HOME / "hood.glb", glb.Material("plain", (1, 1, 1, 1), None, False)
        ball = lambda r, keep=lambda x, y, z: True: (lambda spots, faces: glb.Part(skin, spots, modelbox.normals_of(spots, faces), [(0, 0)] * len(spots), faces, "hood"))(
            spots := [(r * math.cos(a) * math.cos(b), r * math.sin(a) * math.cos(b), 0.06 + r * math.sin(b)) for b in (math.radians(15 * t) for t in range(-6, 7))
                      for a in (math.radians(20 * s) for s in range(18))],
            [f for t in range(12) for s in range(18) for a, b in ((t * 18 + s, t * 18 + (s + 1) % 18),) for f in ((a, b, b + 18), (a, b + 18, a + 18))
             if keep(*(sum(spots[c][i] for c in f) / 3 for i in range(3)))])
        shapes = {"closed": [ball(0.13)], "open": [ball(0.13, lambda x, y, z: y > -0.05)], "slit": [ball(0.13, lambda x, y, z: not (y < -0.08 and 0.06 < z < 0.1))]}
        shapes["dark"] = [*shapes["slit"], ball(0.125)]  # a plate behind the slit
        table = hakbox.Table(b"2DA V2.0\r\n\r\n name label InvSlotWidth InvSlotHeight ModelType ItemClass MinRange MaxRange\r\n0 2 helmet 2 2 1 helm 0 50\r\n")
        plain = template("UTI ", LocalizedName="x", BaseItem=gff.Int(0), PropertiesList=gff.List([]))
        with mock.patch.object(modelbox, "of_game", lambda name: [ball(0.1)]), mock.patch.object(modelbox, "game", dict), \
                mock.patch.object(modelbox, "plain_items", lambda: {0: "p"}), mock.patch.object(modelbox, "original_blueprint", lambda file: plain):
            seen = {name: modelbox.openings(parts) for name, parts in shapes.items()}
            self.assertEqual((seen["closed"], seen["dark"]), ([], []))
            self.assertTrue("the front" in seen["open"] and "the front" in seen["slit"] and "behind" not in seen["open"])
            for name, parts in shapes.items():
                with mock.patch.object(glb, "read", lambda path: list(parts)):
                    if seen[name]:
                        with self.assertRaisesRegex(ValueError, "The helmet is open: one looks into it from the front"):
                            modelbox.item("hood", "Hood", path, "helmet", "hoods", table=table)
                    else:
                        self.assertIn("helm_001.mdl", modelbox.item("hood", "Hood", path, "helmet", "hoods", table=table)[0])
        black = glb.Part(glb.Material("metal1 dark", (0.004, 0.004, 0.004, 1), None, False), *[getattr(ball(0.1), n) for n in ("spots", "normals", "laid", "faces")])
        steel = glb.Part(glb.Material("metal1", (0.5, 0.5, 0.5, 1), None, False), *[getattr(ball(0.1), n) for n in ("spots", "normals", "laid", "faces")])
        light = modelbox.one_sheet([black, steel])[0].material.picture.getchannel("R").getextrema()
        self.assertTrue(light[0] < 30 and 110 < light[1] < 140)

    def test_single_pieces_of_armor(self):
        self.assertEqual(modelbox.piece_fields({"shoulder pads": 5, "Left Hand": 4, "torso": 30, "boots": 12, "thigh": 1}),
                         {"Right Shoulder": "Part 005", "Left Shoulder": "Part 005", "Left Hand": "Part 004", "cbTorso": "Part 030", "Feet": "Part 012", "Thighs": "Part 001"})
        for wrong in ({"wing": 2}, {"left torso": 2}, {"torso": "blue"}, {"feet": 300}):
            with self.assertRaises(ValueError):
                modelbox.piece_fields(wrong)
        box = glb.Part(glb.Material("m", (1, 1, 1, 1), None, False), [(0, 0, 0), (1, 0, 0), (0, 0, 1)], [(0, 1, 0)] * 3, [(0, 0)] * 3, [(0, 1, 2), (2, 1, 0)])
        model = modelbox.model("x", [modelbox.mesh(box, "g", "x", "m")])
        table = hakbox.Table(b"2DA V2.0\n\n COSTMODIFIER ACBONUS\n0 0 ****\n1 0 0.0\n2 0 8.0\n")
        with mock.patch.object(modelbox, "game", lambda: {f"pmh0_{n}.mdl": model for n in ("chest001", "chest002", "shor007", "head001")}), \
                mock.patch.object(hakbox, "read_table", lambda name, haks: (table, "")):
            page, numbers, protects = modelbox.pieces("torso")
            self.assertEqual((numbers, protects), ([1, 2], [(1, 0.0), (2, 8.0)]))
            self.assertEqual(page.width, 224)
            self.assertEqual(modelbox.pieces("shoulder")[1], [7])

    def test_armor_is_fitted_to_every_body(self):
        """A chest and a left hand around a figure; the other body is half as wide, and its joints are elsewhere"""
        skeleton = lambda name, up: "\n".join((f"beginmodelgeom {name}", f"node dummy {name}\n  parent NULL\nendnode",
            f"node dummy torso_g\n  parent {name}\n  position 0 0 {up}\nendnode", "node dummy lhand_g\n  parent torso_g\n  position -0.25 0 -0.2\nendnode",
            f"endmodelgeom {name}")).encode()
        naked = lambda half: modelbox.model("x", [modelbox.mesh(glb.Part(glb.Material("m", (1, 1, 1, 1), None, False),
            [(-half, -0.1, 0), (half, -0.1, 0), (half, 0.1, 0.5)], [(0, 0, 1)] * 3, [(0, 0), (1, 0), (1, 1)], [(0, 1, 2)]), "g", "x", "m")])
        there = {"pmh0.mdl": skeleton("pmh0", 1.2), "pma0.mdl": skeleton("pma0", 0.8), "pmh0_chest001.mdl": naked(0.2), "pma0_chest001.mdl": naked(0.1)}
        path = HOME / "vest.glb"
        path.write_bytes(glb_of([((0, 0, 1.45), (0.22, 0.12, 0.25), 0), ((0.25, 0, 1), (0.05, 0.05, 0.05), 0), ((0, 0, 0.5), (1, 1, 1), 0)]))
        read = glb.read

        def named(path):
            parts = read(path)
            for part, name in zip(parts, ("Chest_plate.001", "hand_L", "body_figure")):
                part.name, part.material.name = name, "metal1"
            return parts
        tables = {}
        table = lambda name: tables.setdefault(name, hakbox.Table(b"2DA V2.0\n\n COSTMODIFIER ACBONUS\n0 0 ****\n"))
        plain = template("UTI ", LocalizedName="x", BaseItem=gff.Int(16), ArmorPart_Torso=gff.Byte(1), ArmorPart_Belt=gff.Byte(4))
        for cache in (modelbox.joints, modelbox.extent, modelbox.measured):
            cache.cache_clear()
            self.addCleanup(cache.cache_clear)
        with mock.patch.object(modelbox, "game", lambda: there), mock.patch.object(modelbox, "BODIES", ["pmh0", "pma0", "pfh0"]), mock.patch.object(glb, "read", named), \
                mock.patch.object(modelbox, "original_blueprint", lambda file: plain), mock.patch.object(modelbox, "palette_row", lambda n, c: [(v, v, v) for v in range(256)]):
            files, said, parts, icon = modelbox.armor("vest", "Vest", path, "vests", ac=4, colors={"metal1": 7}, tables=table)
            wide = lambda file: [round(f([p[0] for _, face in tilemix.meshes(files[file]) for p, _ in face]), 3) for f in (min, max)]
            self.assertEqual((wide("pmh0_chest180.mdl"), wide("pma0_chest180.mdl")), ([-0.22, 0.22], [-0.11, 0.11]))
            self.assertEqual(wide("pmh0_handl180.mdl"), [-0.05, 0.05])  # around its own joint, which is at -x in the game
            self.assertEqual({name for name, _ in tilemix.meshes(files["pfh0_chest180.mdl"])}, {"pfh0_chest180"})  # women look for their own picture
            self.assertEqual(sorted(n for n in files if n.endswith(".plt")), ["ipf_chest180.plt", "ipm_chest180.plt", "pfh0_chest180.plt", "pfh0_handl180.plt",
                                                                             "pmh0_chest180.plt", "pmh0_handl180.plt"])
            chest = hakbox.Table(files["parts_chest.2da"])
            self.assertEqual((len(chest.rows), chest.rows[180]), (181, ["0", "4.00"]))
            blueprint = gff.read(io.BytesIO(files["vest.uti"]))[0]
            self.assertEqual([blueprint[f"ArmorPart_{p}"] for p in ("Torso", "LHand", "Belt")] + [blueprint["Metal1Color"]], [180, 180, 4, 7])
            self.assertIn("belt 4", " ".join(said))
            self.assertEqual((icon.size, icon.getextrema()[3][1]), ((64, 128), 255))
            with mock.patch.object(glb, "read", lambda path: (parts := named(path), setattr(parts[0], "name", "hat"))[0]):
                with self.assertRaisesRegex(ValueError, "Which part of the body are these objects for: hat"):
                    modelbox.armor("vest", "Vest", path, "vests", tables=table)
        with mock.patch.object(modelbox, "game", lambda: there):  # and a model of the game goes the other way
            path, parts = modelbox.for_blender("pmh0_chest001", HOME / "for_blender")
            self.assertEqual([tuple(round(v, 3) for v in p) for p in glb.box(glb.read(path))], [(-0.2, -0.1, 0), (0.2, 0.1, 0.5)])
            self.assertEqual(glb.read(path)[0].name, "pmh0_chest001")
            with self.assertRaisesRegex(ValueError, "Similar: pmh0_chest001"):
                modelbox.for_blender("pmh0_chest002", HOME / "for_blender")

    def test_a_monster_gets_bones(self):
        """A creature with a trunk and an arm that is turned by 90 degrees; the new one is a box around each, and an eye that names its bone"""
        box = lambda x, y, z: modelbox.mesh(glb.Part(glb.Material("m", (1, 1, 1, 1), None, False), [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (0, 1)],
            [(0, 0, 1)] * 8, [(0, 0)] * 8, [(0, 1, 2), (3, 2, 1), (4, 5, 6), (7, 6, 5)]), "g", "x", "m").split("position 0 0 0\n  orientation 0 0 0 0\n", 1)[1]
        beast = "\n".join(("newmodel c_test", "setsupermodel c_test c_older", "setanimationscale 0.5", "beginmodelgeom c_test", "node dummy c_test\n  parent NULL\nendnode",
            "node trimesh trunk\n  parent c_test\n  position 0 0 1\n  orientation 0 0 0 0\n" + box(0.2, 0.2, 1),
            "node trimesh arm\n  parent trunk\n  position 0.2 0 0.8\n  orientation 0 1 0 1.570796\n" + box(0.1, 0.1, 1),
            "node dummy head\n  parent trunk\n  position 0 0 1\nendnode", "endmodelgeom c_test", "donemodel c_test")).encode()
        there = {"c_test.mdl": beast, "nw_test.utc": template("UTC ", FirstName="x", LastName="y", Appearance_Type=gff.Word(1), PortraitId=gff.Word(0))}
        path = HOME / "beast.glb"  # in Blender the front is -y, so the arm is at -x
        path.write_bytes(glb_of([((0, 0, 1.5), (0.25, 0.25, 0.5), 0), ((-0.8, 0, 1.8), (0.4, 0.1, 0.1), 0), ((0, -0.2, 2.1), (0.05, 0.05, 0.05), 0), ((0, 0, 9), (1, 1, 1), 0)]))
        read = glb.read

        def named(path):
            parts = read(path)
            for part, name in zip(parts, ("body", "body.001", "head eye.002", "base_trunk")):
                part.name = name
            return parts
        tables = {"appearance": hakbox.Table(b"2DA V2.0\n\n LABEL STRING_REF NAME RACE ENVMAP MODELTYPE HEIGHT PORTRAIT RACIALTYPE\n0 Human 1 x P **** P 2 **** 6\n"
                                             b"1 Test_Beast 5 x c_test default S 2.0 po_x_ 7\n"),
                  "portraits": hakbox.Table(b"2DA V2.0\n\n BaseResRef Sex Race InanimateType Plot LowGore\n0 x_ 4 7 **** 0 ****\n")}
        monsters.blueprints.cache_clear()
        self.addCleanup(monsters.blueprints.cache_clear)
        with mock.patch.object(monsters, "game", lambda: there), mock.patch.object(modelbox, "game", lambda: there), mock.patch.object(glb, "read", named), \
                mock.patch.object(modelbox, "original_blueprint", lambda file: there[file]):
            files, said, parts, face, film = monsters.monster("my_beast", "My Beast", path, "test beast", 2, tables=tables.get)
            text = files["my_beast.mdl"].decode()
            self.assertIn("setsupermodel my_beast c_older\n", text)
            self.assertIn("setanimationscale 1.0000\n", text)  # 0.5 of the creature, twice as large
            self.assertRegex(text, r"node dummy arm\n  parent trunk\n  position 0.40000 0.00000 1.60000\n  orientation 0.0+ 1.0+ 0.0+ 1.5707")
            self.assertEqual([tuple(round(v, 2) for v in p) for p in glb.box(parts)], [(-2.4, -0.5, 2), (0.5, 0.5, 4.3)])
            files_bones = {"x.mdl": files["my_beast.mdl"]}
            with mock.patch.object(monsters, "game", lambda: files_bones):
                bones, _, _ = monsters.skeleton("x")
            eye = [b for b in bones if b.above and b.above.name == "head"]
            self.assertEqual([[round(f(p[i] for p in eye[0].spots), 2) for f in (min, max)] for i in range(3)], [[-0.1, 0.1], [0.3, 0.5], [4.1, 4.3]])
            tips = [w for b in bones if b.links for p, w in zip(b.spots, b.weights) if p[0] > 2] + [{b.above.name: 1} for b in bones if b.spots and b.above.name == "arm"]
            self.assertTrue(tips and all(max(w, key=w.get) == "arm" for w in tips))
            self.assertTrue(all(abs(sum(w.values()) - 1) < 0.001 and len(w) <= 4 for b in bones for w in b.weights))
            appearance = hakbox.Table(files["appearance.2da"])
            self.assertEqual(appearance.rows[2], ["My_Beast", None, "my_beast", "my_beast", None, "S", "4.000", "po_my_beast_", "7"])
            made = gff.read(io.BytesIO(files["my_beast.utc"]))[0]
            self.assertEqual((made["Appearance_Type"], made["PortraitId"]), (2, 1))
            self.assertEqual([Image.open(io.BytesIO(files[f"po_my_beast_{c}.tga"])).size for c in "hlmst"], [(256, 512), (128, 256), (64, 128), (32, 64), (16, 32)])
            self.assertNotIn("CHECK", " ".join(said))
            older = "\n".join(f"newanim {name} c_test\n  length {long}\n  transtime 0.2\n  animroot c_test\n{more}  node dummy c_test\n    parent NULL\n  endnode\n"
                              "  node dummy trunk\n    parent c_test\n  endnode\n  node dummy arm\n    parent trunk\n    orientationkey\n      0.0 0 1 0 1.5708\n"
                              f"      {long / 2} 0 1 0 1.2\n      {long} 0 1 0 1.5708\n    endlist\n  endnode\n  node dummy head\n    parent trunk\n  endnode\n"
                              f"doneanim {name} c_test" for name, long, more in (("cpause1", 2.0, ""), ("ca1slashl", 1.0, "  event 0.5 hit\n")))
            there["c_older.mdl"] = beast.replace(b"c_test", b"c_older").replace(b"donemodel", older.replace("c_test", "c_older").encode() + b"\ndonemodel")
            moves.whole.cache_clear()
            self.addCleanup(moves.whole.cache_clear)
            with mock.patch.object(moves, "game", lambda: there):
                moved, told, *_, film = monsters.monster("my_beast", "My Beast", path, "test beast", 2, tables=tables.get, wanted={
                    "idle": {"seconds": 4, "bones": {"head": [[0, 0, 0, 0], [2, 0, 0, 30]]}}, "attack": {"bones": {"arm": [[0, 0, 0, 0], [0.5, 0, 40, 0], [1, 0, 0, 0]]}}})
                self.assertIn("all 2 movements there, 2 of them its own", " ".join(told))
                own = moved["my_beast.mdl"].decode()
                idle = moves.from_text("cpause1", own.split("newanim cpause1")[1].split("doneanim")[0], 1.0)
                self.assertEqual((idle.long, idle.turns["head"][0][1], idle.turns["head"][-1][1]), (4, idle.turns["head"][-1][1], idle.turns["head"][0][1]))  # a loop
                self.assertIn("event 0.5000 hit", own.split("newanim ca1slashl")[1])  # the moment of the blow stays
                self.assertEqual(film.height, 2 * 184)
                for bad, why in ((own.replace("event 0.5000 hit", "event 0.5000 miss"), "lost its events"), (own.replace("newanim ca1slashl", "newanim cslap"), "is no movement"),
                                 (own.replace("  node dummy arm\n    parent trunk", "  node dummy arm\n    parent head", 1), "other bones")):
                    with self.assertRaisesRegex(ValueError, why):
                        moves.compatible(bad, "my_beast", monsters.skeleton("c_test")[0], "c_test", 2)
                with self.assertRaisesRegex(ValueError, "The game times ca1slashl itself"):
                    monsters.monster("my_beast", "x", path, 1, tables=tables.get, wanted={"attack": {"seconds": 3}})
            again = monsters.monster("my_beast", "My Beast", path, 1, tables=tables.get)[0]  # made again: the same row
            self.assertEqual(len(hakbox.Table(again["appearance.2da"]).rows), 3)
            written, parts, points = monsters.for_blender(1, tables["appearance"], HOME / "for_blender")
            self.assertEqual([p.name for p in read(written)], ["base_trunk", "base_arm"])
            self.assertEqual([round(v, 2) for v in points["arm"]], [-0.2, 0, 1.8])
            with self.assertRaisesRegex(ValueError, "Similar: Test_Beast"):
                monsters.found(tables["appearance"], "beast")

    def test_pictures_stand_the_right_way_up(self):
        two = Image.new("RGBA", (64, 64), (250, 0, 0, 255))
        two.paste((0, 0, 250, 255), (0, 32, 64, 64))  # blue is below
        made = tilemix.dds(two)
        color = int.from_bytes(made[20:22], "little")  # the first block of the file
        self.assertGreater(color & 31, color >> 11)  # is blue: the game begins with the lowest line
        self.assertGreater(tilemix.read_picture(made, "x.dds").getpixel((5, 5))[0], 200)

    def test_a_flat_surface_and_a_round_one_are_shaded_right(self):
        around = lambda n: [(math.cos(k * math.tau / n), math.sin(k * math.tau / n)) for k in range(n)]
        spots, normals, faces = [], [], []
        for x, y in around(12):  # a tube: round at the side
            spots += [(x, y, 0), (x, y, 1)]
            normals += [(x, y, 0)] * 2
        for k in range(12):
            a, b = 2 * k, 2 * (k + 1) % 24
            faces += [(a, b, b + 1), (a, b + 1, a + 1)]
        top = len(spots)
        spots += [(x, y, 1) for x, y in around(12)]
        normals += [(0, 0, 1)] * 12
        faces += [(top, top + k, top + k + 1) for k in range(1, 11)]
        groups = modelbox.smooth(glb.Part(None, spots, normals, [(0, 0)] * len(spots), faces))
        self.assertEqual((len(set(groups[:24])), len(set(groups[24:])), len(set(groups))), (1, 1, 2))

    def test_the_games_pictures_are_read_and_repainted(self):
        grass = Image.new("RGBA", (16, 8), (100, 100, 100, 255))
        pack(HOME / "hak" / "core.hak", b"HAK ", {"ttest.set": SET, "meadow.dds": tilemix.dds(grass)})
        made = tilemix.repainted({"meadow": [2, 1, 0.5]}, ["core"])
        self.assertEqual(list(made), ["meadow.dds"])
        for got, want in zip(tilemix.read_picture(made["meadow.dds"], "meadow.dds").getpixel((5, 5)), (200, 100, 50, 255)):
            self.assertAlmostEqual(got, want, delta=8)
        with self.assertRaisesRegex(ValueError, "no picture nothing"):
            tilemix.repainted({"nothing": [1, 1, 1]}, ["core"])

    def test_buildings_go_by_the_names_of_the_palette(self):
        self.tilesets_to_mix()
        hills = tilebook.load("thill", ["core"])
        for name in ("Shepherd's Hut", "features > shepherd's hut", "Hut"):
            self.assertEqual([e["group"] for e in tilebook.find(hills, name)], [0], name)
        text = self.call("describe_tileset", tileset="thill")[1]
        self.assertIn("Shepherd's Hut", text)
        self.assertIn("Grass meadow", text)
        self.assertEqual(self.call("describe_tileset", tileset="thill", what="Gate", pictures=True)[2], 1)
        self.assertRegex(self.call("list_tilesets")[1], "(?s)thill.*ttest")
        # ground made ready for a building: the hut needs it even
        ground = field(6, 6, hills)
        ground.set_heights({(3, 3): 1})
        self.assertTrue(ground.group_problem(0, 3, 3, 0))
        self.assertIsNone(ground.prepared(0, 3, 3, 0).group_problem(0, 3, 3, 0))

    def test_what_tiles_show_is_known_and_used(self):
        """Grass with looks of its own: 0 bare, 1 a tree, 2 a boulder, 3 a rock all the way across that nobody passes"""
        box = lambda picture, size, high, x=0, y=0: "\n".join((
            f"node trimesh {picture}x", "  parent tile", f"  position {x} {y} 0", f"  bitmap {picture}", "  verts 4", f"    {-size} 0 0", f"    {size} 0 0", f"    {size} 0 {high}",
            f"    {-size} 0 {high}", "  tverts 1", "    0 0 0", "  faces 2", "    0 1 2 1 0 0 0 1", "    0 2 3 1 0 0 0 1", "endnode"))
        flat = "node trimesh floor\n  parent tile\n  bitmap tst01_grass02\n  verts 4\n    -5 -5 0\n    5 -5 0\n    5 5 0\n    -5 5 0\n  tverts 1\n    0 0 0\n  faces 2\n    0 1 2 1 0 0 0 1\n    0 2 3 1 0 0 0 1\nendnode"
        model = lambda *more: "\n".join(("newmodel tile", "beginmodelgeom tile", "node dummy tile\n  parent NULL\nendnode", flat, *more, "endmodelgeom tile", "donemodel tile", "")).encode()
        walls = lambda *rows: ("beginwalkmeshgeom a\nnode aabb a_wg\n  position 0 0 0\n  verts 8\n    -5 -5 0\n    5 -5 0\n    5 0 0\n    -5 0 0\n    -5 1 0\n    5 1 0\n    5 5 0\n    -5 5 0\n"
                               f"  faces {len(rows)}\n" + "".join(f"    {row}\n" for row in rows) + "endnode\n").encode()
        free = walls("0 1 6 0 0 0 0 1", "0 6 7 0 0 0 0 1")
        across = walls("0 1 2 0 0 0 0 1", "0 2 3 0 0 0 0 1", "4 5 6 0 0 0 0 1", "4 6 7 0 0 0 0 1")
        tile = lambda n: f"[TILE{n}]\nModel=look{n}\n" + "".join(f"{c}=Grass\n{c}Height=0\n" for c in ("TopLeft", "TopRight", "BottomLeft", "BottomRight"))
        pack(HOME / "hak" / "core.hak", b"HAK ", {
            "ttest.set": ("[GENERAL]\nName=TEST\nInterior=0\n[TERRAIN0]\nName=Grass\n" + "".join(map(tile, range(4)))).encode(),
            "look0.mdl": model(), "look1.mdl": model(box("tst01_bark01", 0.3, 4, 3), box("tst01_treefol04", 3, 7, 3)), "look2.mdl": model(box("tst01_stone06", 2, 1.5, y=-3)),
            "look3.mdl": model(box("tst01_rock01", 5, 3)), **{f"look{n}.wok": across if n == 3 else free for n in range(4)}, "surfacemat.2da": b"2DA V2.0\n\n  Label Walk\n0 Dirt 0\n1 Dirt 1\n"})
        grass = tilebook.load("ttest", ["core"])
        with mock.patch.object(walk, "solid", lambda: {0}):
            self.assertEqual([tilesense.in_words(grass, n) for n in (0, 1, 2)], ["bare ground", "trees up to 7 m (east)", "rocks (south)"])
            self.assertEqual(tilesense.in_words(grass, 1, 1), "trees up to 7 m (north)")
            self.assertIn("trees on 1", self.call("describe_tiles", tileset="ttest")[1])
            self.assertEqual(self.call("describe_tiles", tileset="ttest", what="boulders", pictures=True)[1:], ("2: rocks (south); on Grass\n3: rocks up to 3 m; on Grass", 1))
            self.call("describe_tiles", tileset="ttest", note={3: "a wall of rock, a hideout behind it"})
            self.assertIn('hideout behind it"', self.call("describe_tiles", tileset="ttest", what="hideout")[1])
            # asked for by what it shows, and never the same beside itself
            ground = field(6, 6, grass)
            ground.plan([{"do": "look", "what": "trees", "box": [0, 0, 2, 2]}, {"do": "look", "what": "varied", "box": [2, 0, 6, 6]}, {"do": "look", "what": "a dragon", "box": [0, 4, 1, 5]}])
            chosen, without = tilesense.choose(ground)
            self.assertEqual(([chosen[t] for t in ((0, 0), (1, 1))], without), ([{1}, {1}], {"a dragon": [(0, 4)]}))
            self.assertFalse([t for t in chosen if t[0] >= 2 and chosen[t] == chosen.get((t[0] + 1, t[1]))])
            # a wall of rock from west to east: the smaller part behind it can't be reached
            shut = {(x, 2): (3, 0) for x in range(6)}
            look = lambda tiles, things=(): " ".join(text for _, text in tilesense.review(as_gff(struct(Width=gff.Int(6), Height=gff.Int(6), Tile_List=gff.List([
                gff.Struct(1, Tile_ID=gff.Int(tiles.get((x, y), (0, 0))[0]), Tile_Orientation=gff.Int(tiles.get((x, y), (0, 0))[1]), Tile_Height=gff.Int(0))
                for y in range(6) for x in range(6)])), b"ARE "), grass, things)[0])
            self.assertRegex(look(shut, [("the door Vault", 25, 5)]), "Nobody can walk from the main part of the area to the door Vault")
            self.assertNotIn("Nobody", look({(2, 2): (3, 0)}, [("the door Vault", 25, 5)]))
            self.assertRegex(look({}), "Nothing but bare ground on 6 x 6 tiles")
            write_mod(self.mod, tiles=[(0, 0), (1, 0), (2, 0), (1, 1)])
            error, text, pictures = self.call("review_area", area="area1")
            self.assertEqual((error, pictures), (False, 1), text)
            self.assertEqual(self.call("area_map", area="area1", picture_too=True, seen_from="east")[2], 1)

    def test_painting_hits_the_right_pixels(self):
        self.assertIn("isn't calibrated", self.call("click_world", spots=[{"x": 1, "y": 1}], mode="corner")[1])
        self.assertFalse(self.calibrate()[0])
        self.call("click_world", spots=[{"x": 1, "y": 1}, {"x": 0, "y": 2}], mode="corner")
        self.call("click_world", spots=[{"x": 0, "y": 0}], mode="tile")
        self.call("click_world", spots=[{"x": 5, "y": 5}, {"x": 10, "y": 10}, {"x": 20, "y": 0}], mode="meters", keep_active=True)
        self.assertEqual(self.desk.did, [("click", (1200, 1200), None), ("click", (800, 800), None),
                                         ("click", (1000, 1400), None),
                                         ("click", (1000, 1400), "shift"), ("click", (1200, 1200), "shift"), ("click", (1600, 1600), None)])

    def test_bad_spot_clicks_nothing_and_camera_move_expires_view(self):
        self.calibrate()
        self.assertTrue(self.call("click_world", spots=[{"x": 1, "y": 1}, {"x": 9, "y": 1}], mode="corner")[0])
        self.assertEqual(self.desk.did, [])
        self.call("press_key", keys="num5")
        self.assertIn("isn't calibrated", self.call("click_world", spots=[{"x": 1, "y": 1}], mode="corner")[1])

    def test_view_moved_by_other_means_clicks_nothing(self):
        self.calibrate()
        self.desk.moved = True
        self.assertIn("Nothing was clicked", self.call("click_world", spots=[{"x": 1, "y": 1}], mode="corner")[1])
        self.assertEqual(self.desk.did, [])

    def test_attach_refuses_another_module(self):
        import background
        shown, real, asks = ["Aurora - t.mod"], background.BackgroundWindow, [None]

        root = os.environ.get("NWN_ROOT")
        os.environ["NWN_ROOT"] = root or str(HOME)  # so that it doesn't need the game
        self.addCleanup(lambda: os.environ.__setitem__("NWN_ROOT", root) if root else os.environ.pop("NWN_ROOT", None))

        class Attached(FakeDesktop):
            def __init__(self, *args, **kwargs):
                super().__init__()
                self.takes_mouse, self.shielded = False, True
            def titles(self): return shown
            def form(self): return self.win
            shows_module = real.shows_module
            def settle(self): pass
            def question(self): return asks[0]
            def press_button(self, *_): asks[0] = None
            def lists(self): return [(1, "TTreeView", None)]
            def branch(self, hwnd, path): return [["Areas", "One"]] if path else [["Areas"]]
        background.BackgroundWindow = Attached
        try:
            error, text, _ = self.call("open_module", module=str(self.mod), attach=True)
            self.assertTrue(error)
            self.assertIn("Nothing was touched", text)
            self.assertIs(aurora_mcp.session, self.drv)
            shown[0] = "Aurora - t_agent.mod"
            self.assertFalse(self.call("open_module", module=str(self.mod), attach=True)[0])
            self.assertEqual(len(list((self.dir / "data" / "backups").glob("*.mod"))), 1)
            asks[0], began = ("Confirmation", "The toolset did not close properly", ["Yes", "No"]), time.time()
            text = self.call("open_module", module=str(self.mod), attach=True)[1]
            self.assertIn("NOT open yet", text)  # at once, not after waiting for a module that can't open
            self.assertIn("did not close properly", text)
            self.assertLess(time.time() - began, 5)
            self.assertIn("It is ready", self.call("press_button", text="No")[1])
            asks[0], copy = ("Confirmation", "The toolset did not close properly", ["Yes", "No"]), self.dir / "data" / "backups" / "not_closed_1"
            with mock.patch.object(aurora_mcp.Leftovers, "put_by", lambda left, backups: copy):  # it was the agent's own
                text = self.call("open_module", module=str(self.mod), attach=True)[1]
            self.assertIn("It is ready", text)
            self.assertIn("not_closed_1", text)
        finally:
            background.BackgroundWindow = real

    def test_blocked_keys_have_no_side_door(self):
        from toolset_window import parse_keys
        for combo in ("alt+f4", "altleft+f4", "altright+tab", "winleft", "ctrlleft+esc"):
            with self.assertRaises(ValueError):
                parse_keys(combo)
        self.assertEqual(parse_keys("ctrl+s"), ["ctrl", "s"])

    def test_perspective_view(self):
        view = View([(0, 0), (80, 0), (80, 80), (0, 80)], [(100, 900), (900, 900), (700, 300), (300, 300)], (8, 8))
        self.assertEqual(view.pixel(80, 80), (700, 300))
        x, y = view.pixel(40, 40)
        self.assertEqual(x, 500)
        self.assertEqual(y, 500)  # where the diagonals cross, not halfway up
        with self.assertRaises(ValueError):
            View([(0, 0), (80, 0), (80, 80), (0, 80)], [(0, 0), (9, 9), (9, 0), (0, 9)], (8, 8))

    def test_terrain_is_read_back_from_a_hak_tileset(self):
        _, _, seen, clashes = read_corners(self.drv.check.files()["area1.are"], Tileset(SET))
        self.assertEqual((seen[(1, 1)][0], seen[(0, 0)][0], clashes), ("water", "grass", []))
        self.assertTrue(self.call("verify_terrain", area="area1", corners=[{"x": 1, "y": 1, "terrain": "Water"}])[1]
                        .startswith("PASSED"))
        self.assertTrue(self.call("verify_terrain", area="area1", corners=[{"x": 0, "y": 1, "terrain": "Water"}])[1]
                        .startswith("FAILED"))
        self.assertIn("water", self.call("area_map", area="area1")[1])
        self.assertIn("Inn", self.call("describe_tileset", tileset="ttest")[1])

    def test_ground_is_planned_with_the_tiles_there_are(self):
        hills = Tileset(hill_set())
        ground = field(8, 8, hills)
        self.assertEqual(ground.missing(), [])
        ground.plan([{"do": "raise", "box": [4, 4, 6, 6]}, {"do": "paint", "what": "water", "box": [1, 1, 2, 2]},
                     {"do": "path", "what": "road", "tiles": [[3, 0], [5, 4]]}])
        self.assertEqual(ground.missing(), [])
        self.assertEqual((ground.corner[(5, 5)], ground.corner[(1, 1)], ground.high_at(50, 50), ground.high_at(50, 35)),
                         (("grass", 1), ("water", 0), 1, 0.5))
        self.assertIn((5, 4, "h"), ground.edge)  # up the slope, from the south, as there is no other tile for it
        brushes = [(brush, button) for brush, button, _ in ground.clicks()]
        self.assertEqual(brushes, [("water", "left"), ("Raise/Lower", "left"), ("road", "left")])
        for step, why in (({"do": "path", "what": "road", "tiles": [[0, 0], [5, 5]]}, "no way for road.*could get to"),
                          ({"do": "paint", "what": "lava", "box": [0, 0, 1, 1]}, "has: Grass, Water"), ({"do": "raise", "box": [0, 0, 9, 9]}, "outside"),
                          ({"do": "paint", "box": [0, 0, 1, 1]}, "'what' is missing"), ({"do": "dig"}, "not 'dig'")):
            with self.assertRaisesRegex(ValueError, f"Step 1: .*{why}"):
                other = field(8, 8, hills)
                other.set_heights({(5, 5): 1})
                other.plan([step])
        # Water on a slope: this tileset has no tile for it, and that is known before a click.
        ground.plan([{"do": "paint", "what": "Water", "corners": [[4, 4]]}])
        self.assertIn("no tile has", ground.missing()[0][1])

    def test_ground_is_lowered_with_the_other_button_and_leveled(self):
        ground = field(6, 6, Tileset(hill_set()), {(2, 2): (1, 0)})
        ground.set_heights({(3, 3): 3})
        self.assertEqual([ground.corner[(x, 3)][1] for x in range(7)], [0, 1, 2, 3, 2, 1, 0])  # the ground around follows
        ground.was = dict(ground.corner), dict(ground.edge)
        ground.plan([{"do": "level", "box": [0, 0, 6, 6], "height": 0}])
        (brush, button, spots), = ground.clicks()
        self.assertEqual((brush, button, spots[0]), ("Raise/Lower", "right", (30, 30, 3)))
        with self.assertRaisesRegex(ValueError, "flat"):
            field(3, 3, Tileset(SET)).set_heights({(1, 1): 1})

    def test_buildings_only_where_the_toolset_takes_them(self):
        hills = Tileset(hill_set())
        hut, gate = (group[0] for group in hills.group_tiles)
        ground = field(6, 6, hills, {(1, 1): (hut, 0)})
        self.assertRegex(ground.group_problem(0, 1, 1, 0), "Hut stands there")
        self.assertRegex(ground.group_problem(0, 6, 1, 0), "outside")
        self.assertIsNone(ground.group_problem(1, 3, 3, 0))  # the road beside the gate comes along
        self.assertRegex(ground.group_problem(1, 3, 3, 0, exact=True), "needs road")
        self.assertRegex(ground.group_problem(1, 2, 1, 0), "needs road")  # there the hut is in the way
        ground.link([(3, 4), (4, 4), (5, 4)], "road")
        self.assertEqual(ground.spots_for(1), [(4, 4, 0), (4, 4, 2)])  # where a road is, only there
        ground.set_heights({(4, 1): 1})
        self.assertRegex(ground.group_problem(0, 3, 1, 0), "ground of tile")
        ground.plan([{"do": "remove", "tiles": [[1, 1]]}, {"do": "clear", "box": [0, 0, 2, 2]}])
        self.assertEqual((ground.remove, len(ground.clear), ground.fixed), ([(1, 1)], 4, {}))
        self.assertEqual(ground.clicks()[0][:2], ("Eraser", "left"))

    def test_new_objects_and_tags_are_told_apart(self):
        barrel = lambda tag, name=None: gff.Struct(9, Tag=gff.CExoString(tag), LocName=gff.CExoLocString(
            0xFFFFFFFF, {GenderedLanguage.from_id(0): name or "Barrel"}), X=gff.Float({"ONE": 1, "TWO": 2, "THREE": 3}[tag]))
        self.drv.check = mock.Mock(files=lambda: {"a.git": as_gff(struct(**{"Placeable List": gff.List(
            [barrel("ONE"), barrel("TWO"), barrel("THREE", "Keg")])}), b"GIT ")}, fields=lambda *_: "A")
        work, tried = jobs.Jobs(self.drv, None, None), []
        rows = [("Barrel", 11), ("Keg", 12), ("Barrel", 13)]
        self.desk.branch_rows = lambda hwnd, path: rows
        where = {"ONE": 1, "TWO": 2, "THREE": 3}
        self.desk.fields = lambda: [{"part": "ePositionX", "value": f"{where[tried[-1]]},00"}, {"part": "ePositionY", "value": "0.00"}]
        def do(name, **data):
            if name == "choose":
                tried.append({1: "TWO", 2: "ONE"}[data["number"]])  # the list's order differs from the file's
        with mock.patch.multiple(work, tree=lambda module: 1, do=do, opened=lambda: None):
            self.assertEqual(work.find_object("a", "three"), (["Areas", "A", "Placeables", "Keg"], None))
            self.assertEqual(tried, [])  # there is only one: no need to look
            self.assertEqual(work.find_object("a", "ONE"), (["Areas", "A", "Placeables", "Barrel"], 2))
            self.assertEqual(tried, ["TWO", "ONE"])
            with self.assertRaisesRegex(ValueError, "0 objects"):
                work.find_object("a", "FOUR")
            with self.assertRaisesRegex(ValueError, "2 objects in a have the tag 'Barrel'. Say which: Barrel at 1, 0, Barrel at 2, 0"):
                work.find_object("a", "Barrel")  # the name people see
            self.assertEqual(work.find_object("a", "Barrel at 2.1, 0")[1], 1)
            self.assertEqual(work.find_object("a", "T - hree")[0][-1], "Keg")  # a window of the toolset makes "Three" of such a tag

    def test_a_job_that_failed_leaves_no_window_behind(self):
        """Behind the open Creature Properties nothing else could be done, and a small model tried for fifteen minutes"""
        server, there, pressed = aurora_mcp, [{"hwnd": 1, "class": "TfrmFrame"}, {"hwnd": 2, "class": "TdlgOptions"}], []
        busy = [False]

        def form():
            if busy[0]:
                raise RuntimeError("No toolset window takes input. It is busy")
            return there[-1]
        drv = types.SimpleNamespace(desktop=types.SimpleNamespace(windows=lambda: list(there), form=form), question=lambda: None, act=lambda name, data: pressed.append((data["text"], there.pop()["hwnd"])))
        with mock.patch.object(server, "session", drv), mock.patch.dict(server.left_open, clear=True):
            before = server.dialogs_open()
            there.append({"hwnd": 3, "class": "TdlgCreatureEdit"})
            busy[0] = True
            server.tidied(before, "edit_blueprint")
            self.assertEqual((pressed, [*server.left_open]), ([], [3]))
            busy[0] = False
            server.tidied(server.dialogs_open(), "place")  # the next one begins
            self.assertEqual(pressed, [("Cancel", 3)])  # and the window of the user stays
            there.append({"hwnd": 4, "class": "TdlgCreatureEdit"})
            server.tidied(server.dialogs_open(), "place")
            server.left_open[4] = 1e12
            server.tidied({}, "press_button")  # somebody works in it
            self.assertEqual((pressed, server.left_open), ([("Cancel", 3)], {}))

    def test_red_eyes_are_no_beholder(self):
        read = people.Reader([], [{"path": ["Monsters", "Aberrations", name], "resref": "x"} for name in ("Gorm, the All-Seeing Eye", "Troll Chieftain")], {})
        for text, found in ((" a gaunt old man with glowing red eyes ", None), (" an eye ", None), (" a huge troll chieftain ", "Troll Chieftain")):
            read.text = text
            self.assertEqual((read.monster() or (0, {"path": [None]}))[1]["path"][-1], found, text)

    def test_a_tall_book_is_no_thick_one(self):
        book, table = recipes.SHAPES["book"], recipes.SHAPES["table"]
        self.assertAlmostEqual(max(maker.sized(book, {2: 0.25})), 0.25)
        self.assertAlmostEqual(maker.sized(table, {2: 0.9})[2], 0.9)
        self.assertEqual([name for *_, name in maker.shapes_in("a dusty old journal")], ["book"])

    def test_placed_objects_are_turned_and_sized(self):
        work, did, boxes = jobs.Jobs(self.drv, None, None), [], {}
        work.do, work.opened, work.waiting = lambda name, **data: did.append((name, *data.values())) or name == "field" and boxes.update({data["id"]: data["value"]}), lambda: None, lambda: None
        self.desk.fields = lambda: [{"part": part, "value": value} for part, value in boxes.items()]
        work.on_ground = lambda area, x, y: 5.0
        work.meant = lambda area, name, *at: (10, 10, 0, (-1, -1, 3, 1))  # its middle is at 11, 10
        self.desk.field_hits = lambda name: [7]
        work.locate("a", "placeable", ["Areas", "A", "Placeables", "Chair"], 2, {"facing": "south", "scale": 1.5, "z": 0.8}, (3, 4))
        self.assertEqual(did, [("choose", ["Areas", "A", "Placeables", "Chair"], 2, "Adjust Location"), ("field", "eBearing", "0.00"), ("field", "eScale", "1.50"), ("field", "ePositionZ", "5.80"), ("button", "OK")])
        did.clear()
        self.desk.field_hits, work.edit = lambda name: [7] if "edit" in did else [], lambda path, values, number: did.append("edit") or self.assertEqual(values, {"Static": False})
        work.locate("a", "placeable", ["Chair"], None, {"scale": 2}, (3, 4))  # static scenery has no size of its own
        self.assertEqual([step if step == "edit" else step[-1] for step in did], ["Adjust Location", "Cancel", "edit", "Adjust Location", "2.00", "OK"])
        self.assertIn("not static any more", work.notes[0])
        did.clear()
        boxes.clear()
        self.desk.fields = lambda: [{"part": "eBearing", "value": "90.00"}]  # the window kept what it had
        with self.assertRaisesRegex(ValueError, "The toolset doesn't take 0 for facing of Chair: 90.00 stays there"):
            work.locate("a", "placeable", ["Chair"], None, {"facing": "south"}, (3, 4))
        self.assertEqual(did[-1], ("button", "Cancel"))
        did.clear()
        boxes.update(ePositionX="5.04", ePositionY="4.10", ePositionZ="5,01", eBearing="90.0")
        self.desk.fields = lambda: [{"part": part, "value": value} for part, value in boxes.items()]
        work.locate("a", "placeable", ["Chair"], None, {"x": 5, "y": 4, "z": 0, "facing": "east"}, (5, 4), 0.06)
        self.assertEqual([step[1:] for step in did if step[0] == "field"], [("ePositionY", "4.00")])  # what is near enough stays
        turn = lambda kind, facing, at=(11, 5): work.bearing("a", kind, facing, at)
        self.assertEqual([turn("creature", facing) for facing in ("north", "South-West", "the east", 90, "-90", (1, 5), "Well")], [0, 135, 270, 90, 270, 90, 0])
        self.assertEqual([turn("placeable", facing) for facing in ("north", "south", "Well", (11, 0))], [180, 0, 180, 0])  # the front of a model looks to the south at first
        self.assertEqual([turn("creature", facing) for facing in ("1, 5", "11.0, 9.5", "CHAIR at 10, 10")], [90, 0, 0])  # also a spot in words

    def test_things_go_exactly_to_a_spot_or_beside_the_right_one(self):
        self.drv.check = mock.Mock(fields=lambda name, *keys: 4)
        work, did = jobs.Jobs(self.drv, None, None), []
        with mock.patch.multiple(work, right_kind=lambda kind, what: kind, room_of=lambda kind, what: 0.6, on_ground=lambda area, x, y: 1.0, objects=lambda area, kind: [], standing_there=lambda area: [], ground=lambda area: mock.Mock(nearest=lambda x, y: (x, y)),
                                 next_to=lambda area, name, x, y, room: did.append((name, x, y)) or (9, 9), put_down=lambda area, kind, what, spots, wishes, exact, at: did.append((at, exact)) or what):
            for thing in ({"what": "Candle", "next_to": "12.1, 5.2, 0.8 m up"}, {"what": "Statue", "next_to": "12.1, 5.2"}, {"what": "Barrel", "next_to": "CHAIR at 30, 21", "x": 1, "y": 2}, {"what": "Gem", "next_to": "3, 4, 1.2 m up", "z": 2}):
                work.place_one("a", {"kind": "placeable"} | thing)
            with self.assertRaisesRegex(ValueError, "is outside a, which is 40 x 40 m"):
                work.place_one("a", {"kind": "placeable", "what": "Barrel", "next_to": "90, 5"})
            with mock.patch.object(work, "ground", lambda area: mock.Mock(nearest=lambda x, y: (x, y), row=lambda many, x, y, told: [(x - 1, y)])):  # a little outside: the closest free spot inside
                self.assertIn("at (37.5, 5) m", work.place_one("a", {"kind": "placeable", "what": "Barrel", "next_to": "55, 5"})[0])
            self.assertIn("(55, 5) m is outside a, which is 40 x 40 m, so Barrel is at (37.5, 5) m", work.notes[-1])
            did.pop()
        self.assertEqual(did, [((12.1, 5.2), {"z": 0.8}), ((12.1, 5.2), {}), ("CHAIR at 30, 21", 1, 2), ((9, 9), {}), ((3, 4), {"z": 2})])

    def test_what_hangs_in_a_tree_comes_down(self):
        self.assertEqual(jobs.newest([("A", 1, 1), ("A", 1, 1)], [("A", 1, 1, 0), ("A", 9, 9, 0), ("A", 5.2, 5, 6.5), ("A", 1, 1, 0)], (5, 5)), ("A", 5.2, 5, 6.5))
        self.assertIsNone(jobs.newest([("A", 1, 1)], [("A", 1, 1, 0), ("B", 5, 5, 0)], (5, 5), "A"))
        self.assertEqual([jobs.landed([], now, (5, 5)) for now in ([("A", 5.5, 5)], [("A", 8, 5)], [])], ["OK", "OK, but it stands at (8.0, 5.0), 3.0 m away, because something is in the way", None])
        work, did = jobs.Jobs(self.drv, None, None), []
        ground = mock.Mock(up=lambda x, y, free=False: None if free and x == 3 else 5.0 if x > 7 else 0.0)  # at 3 lies a rock, and beyond 7 is a hill
        self.drv.check = mock.Mock(files=lambda: {"a.git": b"", "a.are": b""})
        with mock.patch.multiple(work, tileset=lambda area: None, haks=lambda: (), find_object=lambda area, what: ([what], None), locate=lambda *told: did.append(told[2:])), mock.patch.object(
                jobs.walk, "Walk", lambda *_: ground), mock.patch.object(self.drv, "show_area", lambda area: None, create=True):
            for kind, spot, up, at, moved in (("placeable", (5, 5), 0, (5.1, 5, 6.5), True), ("placeable", (5, 5), 0, (5.1, 5, 0.2), False), ("placeable", (5, 5), 1, (5, 5, 1.1), False), ("placeable", (8, 8), 0, (8, 8, 5.1), False),
                                              ("placeable", (3, 3), 0, (3, 3, 4), False), ("creature", (5, 5), 0, (5, 5, 6.5), False), ("creature", (5, 5), 0, (6, 5, 0), True)):
                with mock.patch.object(jobs, "objects_in", lambda data: [{"kind": kind, "tag": "FIRE", "x": at[0], "y": at[1], "z": at[2]}]):
                    self.assertEqual(work.put_right("a", kind, spot, up, []), moved, (kind, at))
        self.assertEqual(did, [(["FIRE at 5.1, 5"], None, {"x": 5, "y": 5, "z": 0}, (5.1, 5)), (["FIRE at 6, 5"], None, {"x": 5, "y": 5, "z": 0}, (6, 5))])

    def test_blueprints_go_by_the_name_people_see(self):
        named = lambda text: gff.CExoLocString(0xFFFFFFFF, {GenderedLanguage.from_id(0): text})
        files = {"tiefling.utc": as_gff(struct(FirstName=named("Zariel")), b"UTC "), "old_box.utp": as_gff(struct(LocName=named("Box")), b"UTP "), "old_box.uti": as_gff(struct(LocalizedName=named("Box Key")), b"UTI ")}
        rows = {"creature": [("tiefling", "Zariel"), ("nw_goblin", "Goblin")], "placeable": [("old_box", "Box")], "item": [("old_box", "Box Key"), ("nw_torch", "Torch")]}
        work = jobs.Jobs(self.drv, None, None)
        work.blueprints = lambda kind: [{"resref": code, "path": ["All", name], "tab": "Custom" if code[:3] != "nw_" else "Standard"} for code, name in rows.get(kind, ())]
        with mock.patch.object(self.drv.check, "files", lambda: files):
            self.assertEqual([work.called(*asked) for asked in (("", "Zariel"), ("creature", "TIEFLING"), ("item", "old_box"), ("", "box key"), ("", "Box"))],
                             [("creature", "tiefling"), ("creature", "tiefling"), ("item", "old_box"), ("item", "old_box"), ("placeable", "old_box")])
            self.assertEqual(work.called("", "Torch", copy=True), ("item", "nw_torch"))
            for asked, words in ((("", "old_box"), "2 blueprints are called 'old_box': item old_box, placeable old_box"), (("", "Goblin"), "'Goblin' is a standard creature of the game, which stays as it is"),
                                 (("creature", "Bob"), r"no creature blueprint 'Bob'.*There are: tiefling \(Zariel\)")):
                with self.assertRaisesRegex(ValueError, words):
                    work.called(*asked)

    def test_copies_of_every_kind_follow(self):
        sword = lambda **own: gff.Struct(0, **{**dict(TemplateResRef=gff.ResRef("frost"), Tag=gff.CExoString("FROST"), BaseItem=gff.Int(1), Cost=gff.Dword(5), StackSize=gff.Word(1)), **own})
        guard = lambda *items: gff.Struct(4, TemplateResRef=gff.ResRef("guard"), Tag=gff.CExoString("GUARD"), Equip_ItemList=gff.List(list(items)))
        shop = gff.Struct(11, ResRef=gff.ResRef("shop"), Tag=gff.CExoString("SHOP"), StoreList=gff.List([gff.Struct(0, ItemList=gff.List([sword(StackSize=gff.Word(3))]))]))
        area = {"a.git": as_gff(struct(**{"Creature List": gff.List([guard(sword())]), "StoreList": gff.List([shop]), "List": gff.List([sword()])}), b"GIT ")}
        self.assertEqual([kind for kind, _ in jobs.copies_in(module_check.load_gff(area["a.git"])[0])], ["creature", "item", "merchant", "item", "item"])
        work, did = jobs.Jobs(self.drv, None, None), []
        asked = [("", "Finished updating instances", ["OK"]), ("", "Do you wish to update all items, even those inside a container (creature, placeable, store)?", ["Yes", "No", "Cancel"]),
                 ("", "Do you wish to update all instances in all areas", ["Yes", "No", "Cancel"])]
        work.do, work.saved, work.waiting = lambda name, **data: did.append(data["text"]) or asked.pop(), lambda: did.append("saved"), lambda: None
        work.choose_blueprint = lambda kind, code, then=None: did.append((kind, code))
        work.any_area = lambda: did.append("an area")
        old = module_check.load_gff(as_gff(struct(TemplateResRef=gff.ResRef("frost"), Tag=gff.CExoString("FROST"), BaseItem=gff.Int(1), Cost=gff.Dword(5), StackSize=gff.Word(9)), b"UTI "))[0]
        with mock.patch.object(self.drv, "question", lambda: asked[-1] if asked else None), mock.patch.object(self.drv.check, "files", lambda: area):
            self.assertEqual(work.renew({"frost": old}, "item"), ["3 placed copies of frost changed, too"])
            self.assertEqual(did, ["an area", ("item", "frost"), "Yes", "Yes", "OK", "saved"])
            self.assertEqual(work.renew({"frost": old}, "placeable"), [])

    def test_one_line_about_several_becomes_several(self):
        rows, *_ = self.armory()
        beings = [{"resref": code, "path": [kind, name], "tab": "Standard"} for code, kind, name in (("nw_wolf", "Animals", "Wolf"), ("nw_dog", "Animals", "Dog"), ("nw_bandit", "NPCs", "Bandit"), ("nw_lion", "Animals", "Lion"))]
        somebody = lambda words: people.is_somebody(words, rows, beings, {})
        own = lambda words, before, joint: somebody(words) and somebody(before)
        self.enterContext(mock.patch.object(people, "class_names", lambda haks=(): {"fighter": "Fighter"}))
        for line, parts in (("a guard and a wolf next to the well", ["a guard", "a wolf next to the well"]), ("an old guard with a spear and two wolves", ["an old guard with a spear", "two wolves"]), ("a king with two guards", ["a king", "two guards"]),
                            ("a guard, a farmer and a dog", ["a guard", "a farmer", "a dog"]), ("an old man, a farmer", None), ("Marta, a baker and a widow", None), ("a wizard with a lion on his robe", None), ("a man with a wolf cloak and a scar", None),
                            ("Tom: a guard and a drunk", None), ("two dwarf guards with red beards and red cloaks", None), ("an elf with a dwarf's beard", None)):
            self.assertEqual(whereto.apart([line], own), parts or [line])
        with mock.patch.object(aurora_mcp, "module_haks", lambda: []):
            thing = lambda *said: aurora_mcp.another_thing(rows, {}, *said)
            for line, parts in (("a chest and a table", ["a chest", "a table"]), ("a table with two candles and a book on it", None), ("a red longsword and a black battleaxe", ["a red longsword", "a black battleaxe"]),
                                ("a longsword with a green glow and a battleaxe with a red glow", ["a longsword with a green glow", "a battleaxe with a red glow"]), ("a chest, a table and a lantern", ["a chest", "a table", "a lantern"]),
                                ("two red longswords and three barrels next to the chest", ["two red longswords", "three barrels next to the chest"]), ("a statue of a knight and a chest", None), ("an altar with a skull and a candle", None), ("a gravestone that says 'Bob and a chest'", None), ("a black and a white chest", None),
                                ("a bed, a chair and two stools around it", ["a bed", "a chair", "two stools around it"])):
                self.assertEqual(whereto.apart([line], thing), parts or [line])
        with mock.patch.object(aurora_mcp, "placed_so", lambda text, area, x, y, next_to, lost, before, front: (text.replace(" at 5, 6", ""), Where("inn", 5, 6) if " at " in text else Where(front) if front else None)):
            self.assertEqual(aurora_mcp.places_of(["a chest and a table at 5, 6", "a bed"], own=lambda *_: True)[:2], (["a chest", "a table", "a bed"], [Where("inn", 5, 6)] * 2 + [Where("inn")]))  # they stand together
            self.assertEqual(aurora_mcp.places_of(["a table and four chairs around it"], name="Oak Table")[0], ["Oak Table: a table", "four chairs around it"])

    def test_areas_are_found_however_they_are_written(self):
        shown = {"goblinmeadow": "Goblin Meadow", "inn": "The Old Inn", "inn2": "Old Inn", "mill": "Mill"}
        for said, code in (("goblinmeadow.are", "goblinmeadow"), ("goblin_meadow", "goblinmeadow"), ("the Goblin-Meadow", "goblinmeadow"), ("the old inn", "inn"), ("old inn", "inn2"), ("the_mill", "mill"), ("old_inn", None),
                           ("meadow", None), ("", None)):
            self.assertEqual(whereto.area_called(said, shown), code, said)

    def test_one_of_several_has_a_name_of_its_own(self):
        for many, one in {"guards": "guard", "thieves": "thief", "benches": "bench", "Oak Chairs": "Oak Chair", "Battleaxes": "Battleaxe", "boxes": "box", "zombies": "zombie", "spies": "spy", "knives": "knife", "dwarves": "dwarf",
                          "staves": "staff", "graves": "grave", "gloves": "glove", "Shelves": "Shelf", "priestesses": "priestess", "watchmen": "watchman", "elves": "elf", "torches": "torch", "crosses": "cross", "boss": "boss",
                          "seamstress": "seamstress", "housewives": "housewife", "caves": "cave", "vases": "vase"}.items():
            self.assertEqual(workshop.singular(many), one)
        self.assertEqual((workshop.each_of("Oak Chairs", 4), workshop.each_of("Oak Chairs", 1), workshop.each_of("", 3)), ("Oak Chair", "Oak Chairs", ""))

    def test_an_object_is_moved_by_its_settings(self):
        chest = gff.Struct(9, Tag=gff.CExoString("CHEST"), LocName=gff.CExoLocString(0xFFFFFFFF, {GenderedLanguage.from_id(0): "Chest"}), X=gff.Float(5), Y=gff.Float(5), Z=gff.Float(0.75))
        self.drv.check = mock.Mock(files=lambda: {"a.git": as_gff(struct(**{"Placeable List": gff.List([chest])}), b"GIT ")}, fields=lambda *_: "A")
        work, did = jobs.Jobs(self.drv, None, None), []
        work.dyes = {}
        with mock.patch.multiple(work, area=lambda name: name, find_object=lambda area, tag: (["Chest"], None), locate=lambda *told: did.append(told[4:]), saved=lambda: did.append("saved"),
                                 edit=lambda path, values, **more: did.append(values) or ["Locked True"], as_wanted=lambda *_: None, haks=lambda: (), meant=lambda area, name, *at: (20, 5, 0, (-0.5, -0.5, 0.5, 0.5)),
                                 on_ground=lambda area, x, y: 1.0 if x > 6 else 0.5, ground=lambda area: self.field((5, 5, 0, (-0.5, -0.5, 0.5, 0.5)))), mock.patch.object(self.drv, "show_area", lambda area: None, create=True):
            self.assertEqual(work.properties("a > chest", {"X": 7, "facing": "north"}), ["x 7", "facing north"])
            self.assertEqual(did, [({"z": 0.25, "x": 7, "facing": "north"}, (5.0, 5.0)), "saved"])  # it stood a bit over the ground, and does so there
            did.clear()
            self.assertEqual(work.properties("a > CHEST", {"Next To": "Well", "Locked": True}), ["x 20", "y 6.5", "Locked True"])
            self.assertEqual(did, [({"z": 0.25, "x": 20, "y": 6.5}, (5.0, 5.0)), {"Locked": True}])
            did.clear()
            work.properties("a > CHEST", {"Next To": "7.5, 3, 0.8 m up"})  # exactly there, on the table
            work.properties("a > CHEST", {"Next To": "7.5, 3"})  # and on the ground, wherever it was before
            self.assertEqual([one[0] for one in did if one != "saved"], [{"x": 7.5, "y": 3, "z": 0.8}, {"x": 7.5, "y": 3, "z": 0}])
            did.clear()
            self.drv.areas, work.shown = lambda: ["a"], lambda area: "The Mill"
            self.assertEqual(work.properties("Chest", {"Y": 3}), ["y 3"])  # there is only one
            with self.assertRaisesRegex(ValueError, "No areas have something called 'Bob'"):
                work.properties("Bob", {"Y": 3})

    def test_creatures_stand_only_where_one_can_walk(self):
        # The west half of the tile is grass (3), the east half can't be walked on (7).
        mesh = b"""beginwalkmeshgeom t
  position 0.0 0.0 0.0
  orientation 1.0 0.0 0.0 0.0
  verts 6
    -5 -5 0
    0 -5 0
    0 5 0
    -5 5 0
    5 -5 0
    5 5 0
  faces 4
    0 1 2 1 0 0 0 3
    0 2 3 1 0 0 0 3
    1 4 5 1 0 0 0 7
    1 5 2 1 0 0 0 7
"""
        kinds = b"2DA V2.0\n\n  Label Walk\n3 Grass 1\n7 Nonwalk 0\n"
        files = {"t.wok": mesh, "surfacemat.2da": kinds}
        for cached in (walk.solid, walk.floor):
            cached.cache_clear()
            self.addCleanup(cached.cache_clear)
        def found(name, haks=()):
            if name not in files:
                raise ValueError(name)
            return files[name], "here"
        with mock.patch.object(walk, "found_file", found):
            self.assertEqual([walk.stands("t", (), x, 0) for x in (-3, 3, -0.3)], [True, False, False])  # the last one has no room
            self.assertEqual([walk.stands("t", (), 0, y, turns=1) for y in (-3, 3)], [True, False])  # a quarter turn counterclockwise
            self.assertIsNone(walk.stands("unknown", (), 0, 0))
            ground = field(2, 1, Tileset(b"[GENERAL]\nName=X\n[TILE0]\nModel=t\n"))
            data = as_gff(struct(Width=gff.Int(2), Height=gff.Int(1), Tile_List=gff.List([gff.Struct(1, Tile_ID=gff.Int(0), Tile_Orientation=gff.Int(0))
                                                                                         for _ in range(2)])), b"ARE ")
            area = walk.Walk(data, ground.set)
            self.assertEqual(area.nearest(3, 5), (3, 5))
            x, y = area.nearest(8, 5)
            self.assertTrue(area.stands(x, y) and abs(x - 8) < 4)

    def test_a_refused_save_is_noticed_at_once(self):
        said = [("Error", "This area contains 1 creature(s) located in invalid locations. Area was NOT saved!!", ["OK"])]
        pressed = []
        self.desk.question = lambda: said[0] if said else None
        self.desk.stuck_objects = lambda wait: ["goblin"]
        self.desk.press_button = lambda text, number=1: (pressed.append(text), said.clear())
        self.drv.guarded = lambda name, data, points: self.drv.perform(name, data, points)
        began = time.time()
        passed, why = self.drv.save()
        self.assertFalse(passed)
        self.assertLess(time.time() - began, 5)
        self.assertEqual((pressed, self.drv.stuck), (["OK"], ["goblin"]))
        self.assertRegex(why, "NOT SAVED: a creature stands.*It is: goblin")
        said.append(("Confirm", "Overwrite the file?", ["Yes", "No"]))  # a real question is left for the agent
        self.assertRegex(self.drv.save()[1], "WAITING FOR AN ANSWER")
        self.assertEqual(pressed, ["OK"])

    def test_floor_is_cleared_with_the_counted_clicks(self):
        hills, clicks = Tileset(hill_set()), []
        grass = sorted({n for n, _ in hills.shapes[land.shape([("grass", 0)] * 4, [""] * 4)]})
        for extra in (900, 901):
            hills.tiles[extra], hills.edges[extra], hills.models[extra] = hills.tiles[0], hills.edges[0], f"m{extra}"
        del hills.__dict__["shapes"]
        now = {(0, 0): (900, 1), (1, 0): (0, 2), (2, 0): (901, 3)}
        order = [(n, t) for n in (*grass, 900, 901) for t in range(4)]
        def click(spot, button, count, held, times):
            self.assertEqual((button, held), ("right", "shift"))
            tile = int(spot[0] // 10), 0
            clicks.append((tile, times))
            now[tile] = order[(order.index(now[tile]) + times) % len(order)]
        self.drv.view, self.drv.view_mark = mock.Mock(pixel=lambda x, y, z: (x, y)), {"points": []}
        self.desk.click = click
        work = jobs.Jobs(self.drv, None, None)
        with mock.patch.multiple(work, land=lambda area: field(3, 1, hills, now), view=lambda area: None, do=lambda *a, **k: None, saved=lambda: None):
            self.assertEqual(work.sweep("a", {(0, 0): {0}, (1, 0): {0}, (2, 0): {0}}), [])
        self.assertEqual(clicks, [((0, 0), 7), ((2, 0), 1)])

    def test_blueprints_say_what_is_wrong_before_anything_opens(self):
        work = jobs.Jobs(self.drv, None, None)
        sword = {"resref": "nw_wswls001", "path": ["Weapons", "Longsword"], "tab": "Standard"}
        with mock.patch.object(work, "blueprints", lambda kind: [sword]), self.assertRaisesRegex(ValueError, "Your own copy of it: edit_blueprint"):
            work.blueprint("item", "nw_wswls001", {})
        with self.assertRaisesRegex(ValueError, "Only items"):
            work.blueprint("creature", "x", {}, effects=[{"effect": "Keen"}])
        with self.assertRaisesRegex(ValueError, "16 letters"):
            work.blueprint("item", "a name with spaces", {}, copy_of="nw_wswls001")

    def test_frames_go_away_with_their_windows(self):
        import pointer
        ring = pointer.Ring.__new__(pointer.Ring)
        here, gone, on = [{"hwnd": 1, "class": "TfrmFrame"}, {"hwnd": 2, "class": "TdlgItemEdit"}, {"hwnd": 3, "class": "#32768"}], [], [True]
        ring.windows, ring.lit, ring.frames = lambda: here, lambda: on[0], {}
        ring._frame, ring._put = lambda: 77, lambda window: None
        with mock.patch.object(pointer.win32gui, "DestroyWindow", gone.append):
            ring.follow()
            self.assertEqual(set(ring.frames), {1, 2})  # a menu gets none
            here.pop(1)
            ring.follow()
            self.assertEqual((set(ring.frames), gone), ({1}, [77]))
            on[0] = False  # the user pressed the stop key
            ring.follow()
            self.assertEqual(ring.frames, {})

    def test_fast_mode_is_for_one_request(self):
        self.addCleanup(aurora_mcp.set_pace, False)
        self.assertEqual(self.call("press_key", keys="a")[2], 1)
        self.assertIn("this request only", self.call("fast_mode", on=True)[1])
        self.assertTrue(self.desk.fast)
        self.assertEqual(self.call("press_key", keys="a")[2], 0)  # no picture, unless asked for
        self.assertEqual(self.call("look")[2], 1)
        aurora_mcp.fast_until = time.time() - 1  # forgotten for a while
        self.assertEqual(self.call("press_key", keys="a")[2], 1)
        self.assertFalse(self.desk.fast)
        self.call("fast_mode", on=True)
        self.call("fast_mode", on=False)
        self.assertFalse(self.desk.fast)

    def test_camera_is_walked_to_the_middle_if_a_reset_misses_it(self):
        at, did = [0, 0], []
        def act(name, data):
            did.append(data["move"])
            step = {"right": (0, 1), "left": (0, -1), "up": (1, 1), "down": (1, -1)}.get(data["move"])
            if step:
                at[step[0]] += step[1] * data["amount"] * (1.25 if data.get("fine") else 3.75)
        desk = mock.Mock(camera_above=lambda: tuple(int(v) for v in at))
        self.assertEqual(aurora_mcp.over_middle(desk, mock.Mock(act=act), [8, 6]), (40, 30))
        at[:] = 40, 30
        did.clear()
        self.assertIsNone(aurora_mcp.over_middle(desk, mock.Mock(act=act), [8, 6]))
        self.assertEqual(did, [])

    def test_camera_goes_as_far_away_as_the_area_needs(self):
        did, flat = [], mock.Mock(corner={(0, 0): ("Grass", 0)}, set=mock.Mock(step=5))
        desk, drv = mock.Mock(view_box=lambda: (0, 0, 1000, 800)), mock.Mock(act=lambda name, data: did.append((data["move"], data["amount"])))
        for size in ((2, 2), (8, 6), (32, 32)):
            aurora_mcp.far_enough(desk, drv, size, flat, None)
        (near, few), (middle, some), (far, many) = did[0], did[1], did[-1]
        self.assertEqual((near, far), ("zoom_in", "zoom_out"))
        # after so many steps of 5 percent, half the height of the picture shows half the area and a little more
        self.assertAlmostEqual(aurora_mcp.CAMERA_FAR / 0.95 ** many * 0.4142, 160, delta=13)

    def test_many_questions_are_answered_before_the_next_picture(self):
        import toolset_window
        asked = []
        with mock.patch.object(toolset_window, "WindowText", lambda *given: asked.append(given[1]) or 1):
            with toolset_window.attention(5):
                self.assertFalse(toolset_window.HELD.acquire(blocking=False))
                with toolset_window.attention(5):  # it listens already
                    time.sleep(0.02)
            calls = len(asked)
            time.sleep(0.02)
            self.assertEqual((len(asked), set(asked)), (calls, {0}))  # only an empty message, and none once it is over
            with self.assertRaises(ZeroDivisionError), toolset_window.attention(5):
                1 / 0
            with toolset_window.attention(None):  # no window, no questions
                self.assertTrue(toolset_window.HELD.acquire(blocking=False))
                toolset_window.HELD.release()
        with mock.patch.object(toolset_window, "WindowText", lambda *given: 0), toolset_window.attention(5):  # the toolset hangs: the helpers give up
            pass

    def test_a_hurry_ends_by_itself(self):
        import background
        code = shield.show_fewer(0x5000)
        self.assertEqual(code.hex(), "a12003fe7f" "a8037410" "2b0500500000" "7908" "b801000000c20400" "ff2504500000")
        after = {7: 9, 15: 17}  # where the two jumps stand, and where the code goes on behind them
        self.assertEqual({at + size + code[at + 1] for (at, size) in ((7, 2), (15, 2))}, {25}, after)  # both land on the real call
        self.assertEqual(code[25:27], b"\xff\x25")
        self.assertGreater(shield.Pace.ticks(10) - shield.Pace.ticks() & 0xFFFFFFFF, 100)
        desk, told = background.BackgroundWindow.__new__(background.BackgroundWindow), []
        desk.pid, desk.fast = 7, False
        with mock.patch.object(background, "Pace", lambda pid: mock.Mock(hurry=told.append)):
            desk.hurry()
            self.assertEqual(told, [])  # only in fast mode
            desk.fast = True
            desk.hurry(), desk.hurry()
            self.assertEqual(told, [3])  # not anew for every click
            desk.calm()
            desk.hurry()
            self.assertEqual(told, [3, 0, 3])
        desk = background.BackgroundWindow.__new__(background.BackgroundWindow)
        desk.pid, desk.fast = 7, True
        with mock.patch.object(background, "Pace", mock.Mock(side_effect=RuntimeError("another toolset"))) as tried:
            desk.hurry(), desk.hurry(), desk.calm()
            self.assertEqual(tried.call_count, 1)  # it works without it

    def test_waiting_ends_with_the_answer(self):
        import toolset_window
        desk = toolset_window.ToolsetWindow.__new__(toolset_window.ToolsetWindow)
        desk.panic, desk.fast, answers = PanicKey(), True, iter(["", None, "here"])
        self.assertEqual(desk.until(lambda: next(answers)), "here")
        self.assertEqual(desk.until(lambda: 0, 0.02), 0)

    def test_a_window_that_has_just_closed_is_not_another_programs(self):
        from unittest import mock
        import background, toolset_window
        with mock.patch.object(toolset_window, "win32process") as system, mock.patch.object(toolset_window, "OURS", {7}), \
                mock.patch.object(background, "WindowText", lambda *_: 0), mock.patch.object(toolset_window, "win32gui") as gui:
            gui.error, gui.IsWindow.return_value = background.win32gui.error, False
            gui.PostMessage.side_effect = gui.error(1400, "PostMessage", "Invalid window handle.")
            system.GetWindowThreadProcessId.return_value = 0, 1857115360  # what Windows says of one that is gone
            with mock.patch.object(background, "win32gui", gui):
                for step in (lambda: background.ask(5, 0), lambda: background.post(5, 0, 0, 0)):
                    with self.assertRaisesRegex(toolset_window.Gone, "just closed"):
                        step()
            gui.IsWindow.return_value, answers = True, [0, 0, 0, 1, 1]  # it is busy for a while: asked again as soon as it answers something harmless
            system.GetWindowThreadProcessId.return_value = 3, 7
            with mock.patch.object(background, "win32gui", gui), mock.patch.object(background, "WindowText", lambda hwnd, message, *_: asked.append(message) or answers.pop(0)):
                asked = []
                background.ask(5, 0x1100, patience=5)
                self.assertEqual(asked, [0x1100, 0, 0, 0, 0x1100])
                answers[:] = [0] * 9
                with self.assertRaisesRegex(toolset_window.Busy, "isn't answering"):
                    background.ask(5, 0x1100, patience=0)
            system.GetWindowThreadProcessId.return_value = 3, 8  # there, and somebody else's
            with self.assertRaisesRegex(RuntimeError, "another program"):
                background.post(5, 0, 0, 0)
        desk = toolset_window.ToolsetWindow.__new__(toolset_window.ToolsetWindow)
        desk.panic, desk.fast, tries = PanicKey(), True, []

        def closing():
            tries.append(1)
            if len(tries) < 3:
                raise toolset_window.Gone("closed")
            return "the next one"
        self.assertEqual(desk.until(closing), "the next one")

    def test_a_row_is_only_clicked_where_it_can_be_seen(self):
        """Half a second after a click a tree of Windows moves back to the row that was clicked, whatever is in view by then"""
        from unittest import mock
        import background
        desk, tops, shown, sent = background.BackgroundWindow.__new__(background.BackgroundWindow), [784, 784, 640], [], []
        desk.pid, desk.panic, desk.fast, desk.rest = 1, PanicKey(), True, lambda seconds: None
        desk.lists, desk.follow = lambda: [(9, "TTreeView", "")], lambda hwnd, path: [(path, 3)]
        memory = mock.MagicMock()
        memory.return_value.__enter__.return_value.read = lambda size: background.struct.pack("<iiii", 41, tops[0], 104, tops.pop(0) + 16)
        with mock.patch.object(background, "Scratch", memory), mock.patch.object(background, "win32gui") as gui, \
                mock.patch.object(background, "ask", lambda hwnd, message, *_: shown.append(message) or 1):
            gui.GetClientRect.return_value, gui.ClientToScreen.side_effect = (0, 0, 199, 659), lambda hwnd, spot: spot
            self.assertEqual(desk.row_spot(["Groups", "Windmill 2x2"]), (47, 648))
            self.assertEqual(shown.count(0x1114), 3)  # brought into view until it was
            desk.control_at, desk.point_at, desk.pointer = lambda point: (9, point), lambda *_, **__: None, mock.Mock()
            desk._with_keys = lambda keys, action, hwnd: action()
            gui.GetClassName.return_value = "TTreeView"
            with mock.patch.object(background, "post", lambda hwnd, message, *rest: sent.append((message, rest[0]))):
                desk.click((47, 648))
            self.assertEqual(sent, [(0x200, 0), (0x201, 1), (0x202, 0), (0x113, 43)])  # and then its clock is told that the time is over

    def test_each_script_has_a_tab_of_its_own(self):
        """Another one that is still open, such as one with a mistake in it, is never written over"""
        from unittest import mock
        did, there = [], [["wrong *", "first"], 0]
        desk = mock.Mock(form=lambda: {"class": "TdlgScriptEditor"}, until=lambda ready, seconds=5: ready(),
                         tabs=lambda: [(1, ["Compiler", "Help"], 0), (2, there[0], there[1]), (3, ["Functions", "Variables"], 0)])

        def do(name, **data):
            did.append((name, *data.values()))
            if data.get("text") in ("Create a new file", "Open"):
                there[:] = [*there[0], "old" if data["text"] == "Open" else "untitled000"], len(there[0])
        work, driver = mock.Mock(do=do), mock.Mock(check=mock.Mock(files=lambda: {"old.nss": b""}))
        with mock.patch.object(aurora_mcp, "background", lambda: desk), mock.patch.object(aurora_mcp, "jobs", lambda: work), mock.patch.object(aurora_mcp, "now", lambda: driver):
            aurora_mcp.open_script("wrong")
            self.assertEqual(did, [])  # it is in front already
            aurora_mcp.open_script("first")
            self.assertEqual(did.pop(), ("tab", "first"))
            with self.assertRaisesRegex(Exception, "tab in front is wrong, not other"):
                aurora_mcp.compile_script("other")
            aurora_mcp.open_script("new")
            self.assertEqual((did.pop(), there[1]), (("button", "Create a new file"), 2))
            aurora_mcp.open_script("old")
            self.assertEqual(did, [("button", "Open an existing file"), ("field", "Resource Name", "old"), ("button", "Open")])
            work.expect.assert_called_with("TdlgResOpen")
        driver.act.assert_not_called()

    def test_the_toolset_gets_a_clipboard_of_its_own(self):
        """The user's clipboard is never touched: for a moment the toolset is told that our text is on it"""
        clock, spot, real = shield.struct.pack("<I", shield.CLOCK), 0x5000, 0x6008
        for call, size in shield.PASTE.items():
            code = shield.lend_text(spot, call, real)
            self.assertEqual((code[:7], code[7:11], code[11:12]), (b"\xa1" + clock + b"\x2b\x05", b"\x00\x50\x00\x00", b"\x79"), call)
            self.assertEqual(code[13 + code[12]:], b"\xff\x25\x08\x60\x00\x00", call)  # once the time is over, the jump lands on the real call
            self.assertEqual(code[13 + code[12] - 3:13 + code[12]], b"\xc2" + bytes([size, 0]), call)  # each takes its own arguments off the stack
        text = shield.lend_text(spot, "GetClipboardData", real)[13:-6]
        self.assertEqual(text.hex(), "31c0" "837c24040d" "7508" "a104500000" "ff40fc" "c20400")  # plain text only, counted before it is handed over
        cells, order = {}, []

        class Memory:
            def __init__(self, pid): self.slots = {call: 0x9000 + 4 * n for n, call in enumerate(shield.PASTE)}
            def close(self): pass
            def slot(self, call): return self.slots[call]
            def library(self, name): return 0x100000 if name == "comctl32.dll" else None
            def spare_room(self, base, size): return 0x7000
            def read(self, at, size): return bytes(cells.get(at + n, 0) for n in range(size))
            def patch(self, at, code): order.append(at), cells.update({at + n: byte for n, byte in enumerate(code)})
        for n in range(4):
            cells.update({0x9000 + 4 * n + k: byte for k, byte in enumerate(shield.struct.pack("<I", 0x770000 + n))})
        with mock.patch.object(shield, "Memory", Memory):
            board = shield.Pasteboard(7)
            where = [shield.struct.unpack("<I", Memory(7).read(0x9000 + 4 * n, 4))[0] for n in range(4)]
            self.assertEqual((board.spot, sorted(order[-4:]), min(where) >= 0x7018, max(where) < 0x7000 + 176 - 36), (0x7000, [0x9000, 0x9004, 0x9008, 0x900c], True, True))  # the ways to them come last
            self.assertEqual(shield.struct.unpack("<4I", Memory(7).read(0x7008, 16)), (0x770000, 0x770001, 0x770002, 0x770003))
            order.clear()
            self.assertEqual((shield.Pasteboard(7).spot, order), (0x7000, []))  # another session finds what is there
            board.lend(0x123456, 5)
            until, text = shield.struct.unpack("<II", Memory(7).read(0x7000, 8))
            self.assertEqual(text, 0x123456)
            self.assertGreater(until - shield.Pace.ticks() & 0xFFFFFFFF, 50)

    def test_scripts_are_pasted_in_fast_mode(self):
        import background
        desk, did, taken = background.BackgroundWindow.__new__(background.BackgroundWindow), [], [b"\1\0\0\0"]
        desk.pid, desk.panic, desk.fast, desk.code_box, desk.click, desk.target = 7, PanicKey(), True, lambda: 5, mock.Mock(), lambda: 5
        desk.hotkey, desk.caught_up = lambda *keys: did.append("+".join(keys)), lambda *_: True
        desk._letters, desk._with_keys = lambda box, line, *_: did.append(line), lambda keys, action, *_: None
        memory = mock.MagicMock()
        inside = memory.return_value.__enter__.return_value
        inside.at, inside.read = 0x4000, lambda size, offset=0: taken[0]
        board = mock.Mock(lend=lambda at, seconds: did.append(at))
        with mock.patch.object(background, "Scratch", memory), mock.patch.object(background, "Pasteboard", lambda pid: board), mock.patch.object(background, "win32gui") as gui:
            gui.GetWindowRect.return_value = (0, 0, 10, 10)
            self.assertEqual(desk.replace_editor_text("a\nb é"), "a\nb é")
            self.assertEqual(did, ["ctrl+a", "delete", 0x4010, "ctrl+v", 0])  # the clipboard is given back at once
            inside.write.assert_called_with("a\r\nb é".encode("utf-16le") + b"\0\0", 16)
            self.assertTrue(desk.pasted)
            did.clear()
            desk.fast = False
            desk.replace_editor_text("a\nb")
            self.assertEqual((did, desk.pasted), (["ctrl+a", "delete", "b", "a"], False))  # at the normal pace one can watch it being written
            did.clear()
            desk.fast, taken[0] = True, bytes(4)
            with mock.patch.object(desk, "until", lambda ready, seconds: ready()):
                desk.replace_editor_text("a\nb")
            self.assertEqual((did, desk.pasted), (["ctrl+a", "delete", 0x4010, "ctrl+v", 0, "b", "a"], False))  # nobody took it: typed
        desk.board, did[:] = None, []
        with mock.patch.object(background, "Pasteboard", mock.Mock(side_effect=RuntimeError("no room for it"))) as tried, mock.patch.object(background, "win32gui") as gui:
            gui.GetWindowRect.return_value = (0, 0, 10, 10)
            desk.replace_editor_text("a"), desk.replace_editor_text("a")
            self.assertEqual((did, tried.call_count), (["ctrl+a", "delete", "a"] * 2, 1))

    def test_a_script_that_lost_a_part_is_typed(self):
        desk = mock.Mock(form=lambda: {"class": "TdlgScriptEditor", "title": "Script Editor"}, tabs=lambda: [], pid=7, compiled=(), fast=True, pasted=True, board=True)
        driver, wrote = mock.Mock(question=lambda: None, codes={"one": CODE}, check=mock.Mock(stale={})), []
        driver.module, folder = self.dir / "t.mod", self.dir / "temp0"
        folder.mkdir()
        (folder / "One.nss").write_bytes(CODE.encode()[:-9])

        def write(script, code):
            wrote.append(code)
            (folder / "One.nss").write_bytes(code.encode())
        with mock.patch.multiple(aurora_mcp, background=lambda: desk, now=lambda: driver, write_script=write, shown=lambda text, *_: [text]), \
                mock.patch.object(aurora_mcp.compiler, "result", lambda *_: ("0 Errors. Script 'one' compiled successfully", [], ("x",))), mock.patch.object(aurora_mcp.handover, "folder_of", lambda *_: folder):
            self.assertTrue(aurora_mcp.compile_script("one")[0].startswith("COMPILED"))
            self.assertEqual((wrote, desk.board), ([CODE], False))
            self.assertTrue(aurora_mcp.compile_script("one")[0].startswith("COMPILED"))
            self.assertEqual(len(wrote), 1)

    def test_names_that_begin_alike_stay_apart(self):
        """The toolset's boxes for file names complete "goblin" to "goblin_death", when that was used before"""
        from unittest import mock
        import background, forms, toolset_window
        desk, typed, box = background.BackgroundWindow.__new__(background.BackgroundWindow), [""], [""]
        desk.panic, desk.fast, desk.rest, desk.click, desk.hotkey = PanicKey(), True, lambda seconds: None, mock.Mock(), mock.Mock()

        def post(hwnd, message, key, data):
            if message == 0x102:
                typed[0] += chr(key)
                box[0] = "goblin_death" if "goblin_death".startswith(typed[0]) else typed[0]
            elif key == 0x2E:
                box[0] = typed[0]
        with mock.patch.object(forms, "win32gui") as gui, mock.patch.object(background, "ask"), mock.patch.object(forms, "post", post), \
                mock.patch.object(toolset_window, "control_text", lambda hwnd, size=0: box[0]):
            gui.GetClientRect.return_value = (0, 0, 90, 20)
            for name in ("goblin", "goblin_death", "goblin_dance"):
                typed[0] = ""
                self.assertEqual(desk._fill(5, name), name)

    def test_settings_go_by_what_people_call_them(self):
        work, did = jobs.Jobs(self.drv, None, None), []
        self.desk.form, self.desk.tabs = lambda: {"class": "TdlgItemEdit", "hwnd": 1}, lambda: []
        self.desk.fields, self.desk.field_hits = lambda values=True: [{"kind": "text", "label": "Item Name"}, {"kind": "text", "label": "Identified Description"}], lambda name: [1] * (name in ("Item Name", "Identified Description"))
        work.opened = work.waiting = lambda: None
        work.do = lambda name, **data: did.append((data.get("id") or data.get("text"), data.get("value")))
        work.fill({"Name": "Frostbite", "Description": "Cold."})
        self.assertEqual(did[:2], [("Item Name", "Frostbite"), ("Identified Description", "Cold.")])

    def test_save_and_script_checks(self):
        self.call("write_script", name="hello", code=CODE)
        self.desk.on_save = lambda: write_mod(self.mod, {"hello.nss": CODE.encode()})
        self.assertIn("hello.nss", self.call("save_module")[1])
        self.assertTrue(self.call("verify_script", name="hello")[1].startswith("FAILED"))
        self.desk.on_save = lambda: write_mod(self.mod, {"hello.nss": CODE.encode(), "hello.ncs": NCS})
        self.call("save_module")
        self.assertTrue(self.call("verify_script", name="hello")[1].startswith("PASSED"))
        new = CODE.replace("hi", "yo")
        self.call("write_script", name="hello", code=new)
        self.desk.on_save = lambda: write_mod(self.mod, {"hello.nss": new.encode(), "hello.ncs": NCS})
        self.call("save_module")
        self.assertIn("stale", self.call("verify_script", name="hello")[1])
        self.desk.on_save = lambda: write_mod(self.mod, {"hello.nss": new.encode(), "hello.ncs": NCS + b"new"})
        self.call("save_module")
        self.assertTrue(self.call("verify_script", name="hello")[1].startswith("PASSED"))
        for compiled, result in ((True, "PASSED"), (False, "FAILED")):  # only a comment is new, so the compiler makes the same again. It is stale only if it was never compiled
            new += "// said\n"
            self.call("write_script", name="hello", code=new)
            if compiled:
                self.drv.check.fresh.add("hello")  # as compile_script does
            self.call("save_module")
            self.assertTrue(self.call("verify_script", name="hello")[1].startswith(result))

    def test_scripts_are_read_and_changed_in_parts(self):
        long = "// the hak's own\nvoid main()\n{\n" + "".join(f"    int n{n} = {n};\n" for n in range(2000)) + "}\n"
        pack(HOME / "hak" / "core.hak", b"HAK ", {"ttest.set": SET, "nw_long.nss": long.replace("\n", "\r\n").encode()})
        text = self.call("read_script", name="nw_long")[1]
        self.assertIn("from the hak core", text)
        self.assertIn("CUT after line", text)
        self.assertIn(" 2003      int n1999 = 1999;", self.call("read_script", name="nw_long.nss", first_line=1990)[1])
        self.assertIn("1 lines contain", self.call("read_script", name="nw_long", contains="N1500 =")[1])
        old = "    int n7 = 7;\n"
        self.assertIn("not in the script", self.call("change_script", name="nw_long", changes=[{"old": "n7 = 8", "new": ""}])[1])
        self.assertIn("2 times", self.call("change_script", name="nw_long", changes=[{"old": "int n1999", "new": "x"}, {"old": "= 7;", "new": "= 1;"},
                                                                                     {"old": "{\n", "new": "{\n    int n1;\n    int n1;\n"},
                                                                                     {"old": "    int n1;\n", "new": ""}])[1])
        self.assertEqual(self.drv.codes, {})
        error, text, _ = self.call("change_script", name="nw_long", changes=[{"old": old, "new": "    int n7 = 70;\n"}], save_as="my_long")
        self.assertFalse(error)
        self.assertIn("taken from the hak core", text)
        self.assertEqual(self.drv.codes["my_long"], long.replace(old, "    int n7 = 70;\n"))
        # Other spaces around the lines still match, if only one place does.
        self.call("change_script", name="nw_long", changes=[{"old": "\tint n7 = 7; \n  int n8 = 8;\n", "new": "    int n78;\n"}], save_as="other")
        self.assertEqual(self.drv.codes["other"], long.replace(old + "    int n8 = 8;\n", "    int n78;\n"))
        # The next change builds on the first, unless someone saved another version by hand in between.
        self.call("change_script", name="my_long", changes=[{"old": "n8 = 8;", "new": "n8 = 80;"}])
        self.assertIn("n7 = 70;", self.drv.codes["my_long"])
        write_mod(self.mod, {"my_long.nss": b"void main() { int nByHand; }"})
        self.assertIn("nByHand", self.call("read_script", name="my_long")[1])
        import terrain
        from unittest import mock
        with mock.patch.object(terrain.resman, "create", dict):  # so that it doesn't need the game
            self.assertIn("no script", self.call("read_script", name="nothing_here")[1])

    def test_changed_name_of_a_copied_item_is_plain(self):
        english = GenderedLanguage.from_id(0)
        for number in (166, 0xFFFFFFFF):
            self.assertEqual(module_check.plain(gff.CExoLocString(gff.Dword(number), {english: "Pondsteel"})), "Pondsteel")
        self.assertIn("166", module_check.plain(gff.CExoLocString(gff.Dword(166), {})))

    def test_save_that_does_nothing_is_reported(self):
        self.assertFalse(self.drv.save(timeout=0)[0])

    def test_garbled_code_is_caught(self):
        self.desk.garble = True
        self.assertTrue(self.call("write_script", name="x", code=CODE)[0])

    def test_module_settings_and_npcs(self):
        self.assertTrue(self.call("verify_field", resource="module.ifo", path="Mod_OnModLoad", expected="my_load")[1]
                        .startswith("PASSED"))
        self.assertTrue(self.call("verify_field", resource="module.ifo", path="Mod_DawnHour", expected="7")[1]
                        .startswith("FAILED"))
        self.assertIn("GUARD", self.call("read_fields", resource="area1.git", path="Creature List/0/Tag")[1])
        self.assertTrue(self.call("verify_object", area="area1", match="guard", x=5, y=6)[1].startswith("PASSED"))

    def write_areas(self, back="D_A", chest_death="x0_o2_anylow"):
        text, res = gff.CExoString, gff.ResRef
        def door(tag, to): return gff.Struct(8, Tag=text(tag), LinkedTo=text(to), LinkedToFlags=gff.Byte(1))
        orc = gff.Struct(4, Tag=text("ORC"), TemplateResRef=res("orc"), ChallengeRating=gff.Float(3),
                         ClassList=gff.List([gff.Struct(2, Class=gff.Int(4), ClassLevel=gff.Short(2)),
                                             gff.Struct(2, Class=gff.Int(0), ClassLevel=gff.Short(1))]),
                         Equip_ItemList=gff.List([gff.Struct(16, TemplateResRef=res("nw_waxgr001"))]))
        chest = gff.Struct(9, Tag=text("CHEST"), HasInventory=gff.Byte(1), Useable=gff.Byte(1), Static=gff.Byte(0),
                           OnOpen=res("x0_o2_anylow"), OnDeath=res(chest_death))
        one = struct(**{"Door List": gff.List([door("D_A", "D_B")]), "Creature List": gff.List([orc]),
                        "Placeable List": gff.List([chest])})
        two = struct(**{"Door List": gff.List([door("D_B", back)])})
        write_mod(self.mod, {"one.git": as_gff(one, b"GIT "), "two.git": as_gff(two, b"GIT ")})

    def test_transitions(self):
        self.write_areas()
        self.assertTrue(self.call("verify_transitions")[1].startswith("PASSED"))
        self.write_areas(back="D_GONE")
        text = self.call("verify_transitions")[1]
        self.assertIn("one way", text)
        self.assertIn("isn't in any saved area", text)

    def test_arrival_inside_a_transition_is_noticed(self):
        import gameplay
        box = [{"PointX": x, "PointY": y} for x, y in ((0, 0), (8, 0), (8, 4), (0, 4))]
        real = gameplay.areas
        for y, wrong in ((12, True), (15, False)):
            gameplay.areas = lambda files: {
                "one": {"TriggerList": [{"Tag": "T1", "Type": 1, "LinkedTo": "WP2", "LinkedToFlags": 2, "XPosition": 50, "YPosition": 50, "Geometry": box}],
                        "WaypointList": [{"Tag": "WP1", "XPosition": 1, "YPosition": 1}]},
                "two": {"TriggerList": [{"Tag": "T2", "Type": 1, "LinkedTo": "WP1", "LinkedToFlags": 2, "XPosition": 10, "YPosition": 10, "Geometry": box}],
                        "WaypointList": [{"Tag": "WP2", "XPosition": 14, "YPosition": y}]}}
            try:
                problems = gameplay.transitions({})[1]
            finally:
                gameplay.areas = real
            self.assertEqual(len(problems), int(wrong), problems)

    def test_the_original_game_can_be_searched(self):
        import reference
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(reference, "HOME", Path(folder)):
            with self.assertRaisesRegex(ValueError, "submodule update.*NWNEEGameData"):
                reference.search("GetLastKiller")
            self.assertIsNone(reference.script("notice"))
            for name, text in {"NWNEEGameData/nwscript/game/nw_flee.nss": "void main()\r\n{\r\n    ActionMoveAwayFromObject(oPC);\r\n}",
                               "NWNEEGameData/nwscript/module/One/notice.nss": "// one", "NWNEEGameData/nwscript/module/Two/notice.nss": "// two",
                               "NWNEEGameData/2da/game/armor.2da": "2DA V2.0\n\n   ACBONUS COST\n0  0  1\n1  1  5\n",
                               "nwscript_utility_scripts/maths/utl_i_maths.nss": "// maths"}.items():
                path = Path(folder) / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(text.encode())
            self.assertEqual(reference.search("actionmoveaway"), ["nw_flee:3  ActionMoveAwayFromObject(oPC);"])
            self.assertEqual(reference.search("1  5", "tables"), ["game/armor.2da  ACBONUS COST", "    1 1 5"])
            self.assertIn("ACBONUS", reference.search("armor.2da", "tables")[0])
            self.assertIn("MIT", reference.script("utl_i_maths")[1])
            self.assertEqual(reference.script("Two/notice")[0], "// two")
            with self.assertRaisesRegex(ValueError, "One/notice, Two/notice"):
                reference.script("notice")
            self.assertIsNone(reference.script("../../secret"))

    def materials(self):
        """The materials without the game: gray noise instead of its pictures"""
        noise = Image.effect_noise((64, 64), 40).convert("RGB")
        swatch = mock.Mock(meters=1.0, kind="stone")
        for each in (paintbox.stuff, paintbox.opened):
            each.cache_clear()
            self.addCleanup(each.cache_clear)
        return (mock.patch.object(paintbox.swatchbook, "opened", lambda name, haks: noise), mock.patch.object(paintbox.swatchbook, "swatches", lambda: mock.MagicMock(
            __getitem__=lambda _, name: swatch, get=lambda name: swatch)), mock.patch.object(modelbox, "original_blueprint", lambda file: template("UTP ", LocName="x",
            Appearance=gff.Dword(3), Static=gff.Byte(1), Useable=gff.Byte(0), HasInventory=gff.Byte(0), PortraitId=gff.Word(5), AnimationState=gff.Byte(0), Plot=gff.Byte(0), OnUsed=gff.ResRef(""))),
            mock.patch.object(modelbox, "taken", lambda hak, haks: {"crate.mdl"}))

    def test_a_sentence_is_understood(self):
        pictures, swatches, *_ = self.materials()
        with pictures, swatches:
            wish = maker.understood("hey I want a box placeable and its gonna be black metal with a X lattice on the texture, and properly made")
            self.assertEqual((wish.shape, wish.main, wish.patterns, wish.unused), ("box", "black metal", ("lattice", "frame"), ""))
            for sentence, shape, main, trim in (("an old oak chest bound in brass", "chest", "old oak", "brass"), ("a table of white marble with golden legs", "table", "white marble", "gold"),
                                                ("a stone wall", "wall", "stone", ""), ("a mossy stone", "boulder", "mossy stone", ""), ("a red chest", "chest", "red wood", ""),
                                                ("Two thrones, black marble, with gold trim", "throne", "black marble", "gold")):
                wish = maker.understood(sentence)
                self.assertEqual((wish.shape, wish.main, wish.trim), (shape, main, trim), sentence)
            wish = maker.understood("a stone altar with glowing blue runes, 2 m wide, that people can walk through")
            self.assertEqual((wish.patterns, wish.light, wish.lit, wish.size[0], wish.solid), (("runes",), "glowing blue light", ("runes",), 2.0, None if wish.solid is None else False))
            for sentence, colors in (("a green and white striped market stall", ("", "green cloth", "white cloth")), ("a banner with blue and gold stripes", ("blue cloth", "gold", "")),
                                     ("a black and white checkered table", ("black wood", "white wood", "")), ("a red striped market stall", ("", "red cloth", ""))):
                wish = maker.understood(sentence)  # the colors of the stripes go where the stripes are
                self.assertEqual((wish.main, wish.trim, wish.other), colors, sentence)
            self.assertEqual(maker.understood("a rusty cage, 3 m high").size[2], 3.0)
            self.assertEqual(maker.understood("a barrel with loot").use, "container")
            self.assertIn("wobbly", maker.understood("a wobbly table").unused)
            # its fire has a color, and burning coals are no trim
            self.assertEqual([maker.understood(s).light for s in ("a torch with blue flames", "a campfire with green fire", "an iron brazier with burning coals")],
                             ["glowing blue light", "glowing green light", ""])
            self.assertEqual(maker.understood("an iron brazier with burning coals").trim, "")
            with self.assertRaisesRegex(ValueError, "chest, .*barrel"):
                maker.understood("a spaceship")

    def test_what_is_written_on_a_thing(self):
        pictures, swatches, *_ = self.materials()
        with pictures, swatches:
            for sentence, says, shape in (('a gravestone that says "Here lies Bob, who fed the dragon"', "Here lies Bob, who fed the dragon", "gravestone"),
                                          ("a crate that says 'FRAGILE'", "FRAGILE", "crate"), ("a sign reading Beware of the Dog", "Beware of the Dog", "sign"),
                                          ("a signpost pointing to Millbrook, Old Mine and Harbor", "Millbrook, Old Mine and Harbor", "signpost"),
                                          ('a banner with the words "Widow\'s Watch" on it', "Widow's Watch", "banner"), ("a chest that people read about", "", "chest")):
                wish = maker.understood(sentence)
                self.assertEqual((wish.says, wish.shape), (says, shape), sentence)
            wish = maker.understood('a blue banner with golden letters "Castle Guard"')
            self.assertEqual((wish.trim, wish.patterns, wish.says), ("gold", ("text",), "Castle Guard"))
            wish = maker.understood('an obelisk with glowing red letters "Remember"')
            self.assertEqual((wish.light, wish.lit), ("glowing red light", ("text",)))
            stone, dark = paintbox.stuff("stone"), paintbox.stuff("black metal")
            plain = paintbox.painted(1, 0.5, 200, stone)[0]
            for more in ({}, {"around": True}, {"trim": paintbox.stuff("gold")}):  # it changes the picture where the letters are, and nowhere at the rim
                said = paintbox.painted(1, 0.5, 200, stone, ("text",), text="Old Mine", **more)[0]
                self.assertEqual(said.size, plain.size)
                self.assertNotEqual(said.tobytes(), plain.tobytes())
            tall = paintbox.Relief(0.3, 2, 100)
            tall.text = "Remember"
            paintbox.lettered(tall, 0.2, False)
            left, top, right, low = tall.letters.getbbox()
            self.assertGreater(low - top, 3 * (right - left))  # it runs upwards on what is narrow
            self.assertIsNotNone(dark)

    def test_things_get_names_of_their_own(self):
        self.assertEqual(naming.lines_of("Old Chest: a mossy chest\n- a sign called \"The Goose\"; 2. a table named Long Board\n\na sign that says: Beware"),
                         [("Old Chest", "a mossy chest"), ("The Goose", "a sign"), ("Long Board", "a table"), ("", "a sign that says: Beware")])
        self.assertEqual([naming.code_of(t) for t in ("Black Metal Box", "The Crooked Goose", "Chest", "Extraordinarily", "3 Kings")], ["metal_box", "crooked_goose", "chest", "extraordinari", "my_3_kings"])
        there = {"metal_box": ("Black Metal Box", "a box of black metal")}
        named = lambda title, sentence, given=False, names=(): naming.named(title, sentence, given, there, set(names))
        self.assertEqual(named("Black Metal Box", "A box of black metal"), ("metal_box", "Black Metal Box"))  # the same sentence: the same thing
        self.assertEqual(named("Black Metal Box", "a box of black metal with runes"), ("metal_box_2", "Black Metal Box 2"))  # another one beside it
        self.assertEqual(named("Black Metal Box", "a box of black metal with runes", True), ("metal_box", "Black Metal Box"))  # its name was given: it changes
        self.assertEqual(named("Crate", "a crate", names=["crate.mdl"]), ("crate2", "Crate"))  # the game has a crate

    def test_sentences_become_things(self):
        table = "2DA V2.0\n\n Label StrRef ModelName LightColor LightOffsetX LightOffsetY LightOffsetZ SoundAppType Static\n0 Chest 5645 PLC_A01 **** **** **** **** 1 1\n"
        sounds = "2DA V2.0\n\n Label Opened Closed Destroyed Used Locked ArmorType\n0 chest_large a b c **** d wood\n1 lever a b c d **** wood\n"
        lights = "2DA V2.0\n\n RED GREEN BLUE LABEL\n" + "".join(f"{n} {r} {g} {b} {name}\n" for n, (r, g, b, name) in enumerate((
            (0, 0, 0, "Black"), (1, 1, 1, "DimWhite"), (1, 0, 0, "DarkRed"), (0, 0, 1, "DarkBlue"), (2, 0, 0, "Red"), (0, 0, 2, "Blue"), (2, 2, 1, "PaleYellow"))))
        tables = {"placeables": hakbox.Table(table.encode()), "placeableobjsnds": hakbox.Table(sounds.encode()), "lightcolor": hakbox.Table(lights.encode())}
        folder = HOME / "things"
        with contextlib.ExitStack() as patched:
            for one in (*self.materials(), mock.patch.object(shapebox.finished, "__defaults__", (96, 512))):  # small pictures: quicker
                patched.enter_context(one)
            files, made = workshop.built("Loot Box: a box of black metal with an X lattice\na crate that says 'FRAGILE'\na stone altar with glowing blue runes\nan oak chest",
                                         hak="zz_things", tables=tables.__getitem__, folder=folder)
            self.assertEqual([(m.code, m.title, m.use) for m in made], [("loot_box", "Loot Box", "static"), ("crate2", "Crate", "static"), ("stone_altar", "Stone Altar", "static"),
                                                                       ("oak_chest", "Oak Chest", "container")])
            rows = hakbox.Table(files["placeables.2da"])
            self.assertEqual([r[rows.column("ModelName")] for r in rows.rows[-4:]], ["loot_box", "crate2", "stone_altar", "oak_chest"])  # all in one table
            light = dict(zip(rows.columns, rows.rows[-2]))
            self.assertIn(light["LightColor"], ("3", "5"))  # the runes are blue, and so is their light
            self.assertLess(0.2, float(light["LightOffsetZ"]))
            self.assertIsNone(rows.rows[-1][rows.column("LightColor")])
            self.assertEqual(gff.read(io.BytesIO(files["crate2.utp"]))[0]["Comment"], "a crate that says 'FRAGILE'")
            self.assertIn(b"newanim open oak_chest", files["oak_chest.mdl"])
            self.assertTrue((folder / "oak_chest.glb").is_file())
            self.assertIn("a container", workshop.told_of(made[3]))
            self.assertNotIn("Repaired", workshop.told_of(made[0]))
            self.assertEqual(len(mender.mended(glb.read(folder / "loot_box.glb"))[1]), 0)  # nothing to repair
            with mock.patch.object(workshop, "person", lambda: ()):
                self.assertGreater(workshop.picture_of(made).width, 900)
                self.assertEqual(workshop.picture_of(made[:1]).size, (990, 346))
            with self.assertRaisesRegex(ValueError, "Line 2, 'a spaceship'"):
                workshop.built("a crate\na spaceship", hak="zz_things", tables=tables.__getitem__, folder=folder)
            _, made = workshop.built("a shrine", "Shrine", hak="zz_things", tables=tables.__getitem__, folder=folder, parts=[
                {"what": "stone platform", "size": [2, 2, 0.3]}, {"what": "stone pillar", "size": [0.25, 0.25, 2], "on": 1, "at": [-0.8, -0.8], "repeat": 2, "step": [1.6, 0, 0], "mirror": "y"},
                {"what": "iron rod", "from": [-0.8, -0.8, 2], "to": [0.8, -0.8, 2], "thick": 0.1}, {"profile": [[0.1, 0], [0.2, 0.3], [0.1, 0.4]], "material": "clay", "on": 1}])
            self.assertAlmostEqual(made[0].size[2], 2.3, 1)
            self.assertEqual([many for *_, many in made[0].told], [1, 4, 1, 1])
        for sentence, many, rest in (("two oak barrels", 2, "oak barrels"), ("make 12 chairs of dark wood", 12, "chairs of dark wood"), ("a three legged stool", 1, None), ("three-legged stool", 1, None), ("2 m wide box", 1, None),
                                     ("three candles on a table", 1, None), ("a pair of stone statues", 2, "stone statues"), ("a pair of boots", 1, None), ("some hay", 1, None), ("some crates with iron bands", 3, "crates with iron bands"),
                                     ("two handed greatsword", 1, None), ("a black box", 1, None), ("4 poster bed", 1, None), ("a dozen barrels", 12, "barrels")):
            self.assertEqual(workshop.how_many(sentence), (many, rest or sentence))

    def test_the_guide_names_every_shape_pattern_and_material(self):
        text = (Path(aurora_mcp.__file__).parent / "guides" / "things.md").read_text("utf-8").lower()
        self.assertEqual([name for name in recipes.SHAPES if not re.search(rf"(?<!\w){name}(?!\w)", text)], [])
        self.assertEqual([name for name, *_ in paintbox.PATTERNS if name != "text" and name not in text], [])
        named = [words for words, *_ in paintbox.STUFF if not words.search(text)]
        self.assertLess(len(named), 10, [w.pattern for w in named])  # the rest are other words for the same

    def test_it_goes_only_where_it_may(self):
        game, far = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
        (far / "sub").mkdir()
        (far / "x.glb").write_bytes(b"far away")
        with mock.patch.object(allowed.environ, "get_install_directory", lambda: game):
            project = Path(allowed.__file__).resolve().parent.parent
            for path in (project / "submodules" / "any" / "file.py", project / "upscaler", "hut.glb", "workspace/hut.glb", HOME / "hak" / "a.hak", HOME / "modules"):
                self.assertTrue(allowed.may(path) and allowed.may(path, write=True), path)
            self.assertTrue(allowed.may(game / "data" / "x.key"))
            self.assertFalse(allowed.may(game / "data" / "x.key", write=True))  # the game is only read
            for path in (far / "x.glb", far, "C:/Windows/win.ini", "../../x.glb", str(project / ".." / "other"), "\\\\server\\share\\x.glb", "~/x.glb", str(HOME) + "2/x"):
                self.assertFalse(allowed.may(path), path)
            self.assertEqual(allowed.place("hut.glb"), allowed.WORKSPACE / "hut.glb")
            if os.name == "nt":  # a link inside leads to the place itself
                import _winapi
                link = HOME / "hak" / "link"
                try:
                    _winapi.CreateJunction(str(far), str(link))
                except OSError as err:  # Wine can't make one
                    self.assertEqual(err.winerror, 50)
                else:
                    self.addCleanup(os.rmdir, link)
                    self.assertFalse(allowed.may(link / "x.glb"))
            with self.assertRaisesRegex(allowed.NotAllowed, "add this line"):
                allowed.opened(far / "x.glb")
            with self.assertRaises(allowed.NotAllowed):
                glb.read(far / "x.glb")
            with self.assertRaises(allowed.NotAllowed):
                content.install(str(far))
            with self.assertRaises(allowed.NotAllowed):
                aurora_mcp.module_path(str(far / "x"))
            for text, read, write in ((f"read {far}", True, False), (f'WRITE "{far}"', True, True), (f"# read {far}", False, False), ("read all", False, False), (f"please {far}", False, False)):
                for coding in ("utf-8", "utf-8-sig", "utf-16"):  # Notepad knows them all
                    allowed.FILE.write_text(f"{allowed.HEAD}{text}\n", coding)
                    self.assertEqual((allowed.may(far / "sub" / "x"), allowed.may(far / "x", write=True)), (read, write), text)
            allowed.FILE.unlink()
        self.assertEqual(allowed.named_in({"a": ["C:/x.glb", {"b": '"D:\\\\y z.wav"'}], "c": "a box", "d": 3, "e": "// a comment", "e2": "//SetLocalInt(oPC, 1);", "e3": "//server/share/x.glb", "f": "C:/x.glb\nand more text", "g": "~/z"}),
                         ["C:/x.glb", "D:\\\\y z.wav", "//server/share/x.glb", "~/z"])

    def test_only_the_user_gives_permission(self):
        from mcp_types import ElicitResult
        far = Path(tempfile.mkdtemp()) / "x.glb"
        far.write_bytes(b"far away")

        async def ask(answers, **more):
            asked = []

            async def user(_, params):
                asked.append(params.message)
                said = answers.pop(0)
                return ElicitResult(action=said) if said in ("decline", "cancel") else ElicitResult(action="accept", content={"answer": said})
            async with Client(aurora_mcp.mcp, elicitation_callback=user if answers is not None else None) as client:
                if not more:
                    for tool in (await client.list_tools()).tools:
                        self.assertNotIn("permission", json.dumps(tool.input_schema), tool.name)
                done = await client.call_tool("repair_model", {"model": str(far), **more})
                return len(asked), done.content[0].text
        run = lambda answers, **more: asyncio.run(ask(answers, **more))
        self.addCleanup(allowed.once.clear)
        times, text = run(None)
        self.assertEqual(times, 0)
        self.assertRegex(text, "outside of what the agent may open")
        self.assertIn("outside of what", run(None, permission={"answer": "Always this folder"})[1])  # a model can't give it to itself
        for said, times, words in ((["decline"], 1, "did not allow"), (["No"], 1, "did not allow"), (["cancel"], 1, "add this line"), (["Only now"], 1, "is no .glb"), ([], 0, "is no .glb")):
            got = run(said)
            self.assertEqual(got[0], times)
            self.assertIn(words, got[1])
        self.assertFalse(allowed.FILE.exists())  # only now is written nowhere
        allowed.once.clear()
        self.assertIn("is no .glb", run(["Always this folder"])[1])
        self.assertIn(f"read {allowed.folder_of(far)}", allowed.FILE.read_text("utf-8"))  # its full name, also where the temp folder has a short one: RUNNER~1
        self.assertEqual(run([])[0], 0)  # not asked again
        allowed.FILE.unlink()

    def test_a_dialog_in_the_way_is_named(self):
        import background
        desk = background.BackgroundWindow.__new__(background.BackgroundWindow)
        desk.panic, desk.lists, desk.main = mock.Mock(), lambda: [], lambda: 1
        with mock.patch.object(background, "win32gui") as gui:
            gui.IsWindowEnabled.return_value = False
            for kind, words in (("TdlgImportExport", "'Export Resources' is in front"), ("TfrmFrame", "read_lists")):
                desk.form = lambda: {"class": kind, "title": "Export Resources"}
                with self.assertRaisesRegex(ValueError, words):
                    desk.row_spot(["Areas", "Mill"])
            desk.form = lambda: {"class": "TdlgImportExport", "title": "Export Resources"}
            with self.assertRaisesRegex(RuntimeError, "'Export Resources' is in front"):
                desk.choose_menu("save")

    def test_messages_only_go_to_the_toolset(self):
        import background
        import toolset_window
        import win32gui
        other = win32gui.GetDesktopWindow()  # it belongs to Windows
        with mock.patch.object(toolset_window, "OURS", {os.getpid()}), mock.patch.object(toolset_window.win32gui, "PostMessage") as sent:
            for send in (lambda: toolset_window.post(other, 0x10, 0, 0), lambda: background.ask(other, 0xD), lambda: toolset_window.control_text(other)):
                with self.assertRaisesRegex(RuntimeError, "another program"):
                    send()
            sent.assert_not_called()
        for name in ("background", "forms", "tables", "file_window", "delphi", "jobs", "driver", "pointer"):  # there is no other way
            text = (Path(aurora_mcp.__file__).parent / f"{name}.py").read_text("utf-8")
            self.assertNotRegex(text, r"win32gui\.(PostMessage|SendMessage)\(|user32\.PostMessageW\(wintypes\.HWND\((?!ours\()", name)

    def color_charts(self):
        """The game's color charts without the game: 16 hues in each row, darker from row to row, and metal that mirrors"""
        import colorsys
        page = Image.new("RGBA", (256, 176))
        for n in range(176):
            bright = [c * 255 for c in colorsys.hsv_to_rgb(n % 16 / 16, 0.85, 1 - n // 16 / 13)]
            for x in range(256):
                page.putpixel((x, n), (*(round(c * (0.4 + 0.6 * x / 255)) for c in bright), 255))
        colors.seen.cache_clear()
        self.addCleanup(colors.seen.cache_clear)
        return mock.patch.object(colors, "page", lambda chart, haks=(): page)

    def test_colors_have_names(self):
        with self.color_charts():
            for layer, wish, number in (("Skin", "red", 102), ("Skin", "Dark Red", 103), ("Hair", "blond", 9), ("Hair", "black hair", 23), ("Cloth 1", "a dark green", 107), ("Metal 1", "gold", 9),
                                        ("Metal 2", "polished steel", 0), ("Metal 1", "rusty", 51), ("Skin", 41, 41), ("Skin", "no. 41", 41), ("Tattoo 1", "175", 175), ("Leather 2", "grey", 21)):
                self.assertEqual(colors.number(layer, wish), number, (layer, wish))
            self.assertEqual(colors.number("Metal 2", "purplish red"), colors.number("Metal 1", "purplish red"))
            for wish, order in (("purplish red", "rbg"), ("#1040a0", "bgr"), ("light lime", "grb"), ("reddish orange", "rgb"), ("deep magenta", "rbg")):  # what has no number of its own: the closest
                seen = dict(zip("rgb", colors.seen("Cloth 1")[colors.number("Cloth 1", wish)]))
                self.assertEqual("".join(sorted(seen, key=seen.get, reverse=True)), order, (wish, seen))
            dark, light = (colors.lab(colors.seen("Cloth 1")[colors.number("Cloth 1", w)])[0] for w in ("dark teal", "bright teal"))
            self.assertLess(dark, light)
            for wish in ("176", "sparkly", "", "sword"):
                with self.assertRaises(ValueError, msg=wish):
                    colors.number("Skin", wish)
            self.assertEqual(colors.numbers({"Color": "black", "Metal 2": "gold", "Cloth": "red", "Name": "x"}),
                             ({"Leather 1": 23, "Leather 2": 23, "Cloth 1": 37, "Cloth 2": 37, "Metal 1": 3, "Metal 2": 9}, ["Name"]))
            self.assertEqual(colors.numbers({"Metal 2": "gold", "Color": "black"})[0]["Metal 2"], 9)  # in any order
            self.assertEqual(colors.told({"Metal 1": 9, "Skin": 102}), ["Metal 1: 9 (gold)", "Skin 102 (red)"])
            self.assertEqual(colors.told({"Leather 1": 23, "Cloth 1": 23, "Cloth 2": 23, "Metal 1": 3}), ["Leather 1, Cloth 1 and 2: 23 (black)", "Metal 1: 3 (black)"])
            self.assertEqual([colors.layers_of(n) for n in ("skin", "Hair color", "Metal1Color", "Tattoo", "Leather 2", "Head", "Tag", "Color")],
                             [["Skin"], ["Hair"], ["Metal 1"], ["Tattoo 1", "Tattoo 2"], ["Leather 2"], [], [], list(colors.WORN)])
            self.assertEqual(colors.chart("skin", mark=(102,)).size, (934, 666))
            self.assertEqual(self.call("color_chart", what="leather")[2], 1)
        self.assertEqual((colors.mirrored((10, 20, 30, 255)), colors.mirrored((10, 20, 30, 0))), ((10, 20, 30), colors.AROUND))
        for known in (colors.SKIN, colors.HAIR, colors.METAL, colors.CLOTH):
            self.assertTrue(all(0 <= n <= colors.MOST for n in known.values()))

    ITEMS = [{"path": path.split(" > "), "resref": resref, "tab": tab} for path, resref, tab in (
        ("Armor > Heavy > Full Plate", "nw_aarcl007", "Standard"), ("Armor > Light > Leather Armor", "nw_aarcl001", "Standard"), ("Armor > Clothing > Conjurer's Robe", "nw_cloth012", "Standard"),
        ("Armor > Helmets > Pot Helmet", "nw_arhe001", "Standard"), ("Armor > Medium > Black Mail", "x3_mail", "Standard"), ("Weapons > Axes > Battleaxe", "nw_waxbt001", "Standard"),
        ("Weapons > Bladed > Greatsword", "nw_wswgs001", "Standard"), ("Armor > Shields > Large Shield", "nw_ashlw001", "Standard"), ("Miscellaneous > Other > Torch", "nw_it_torch001", "Standard"),
        ("Jewelry > Rings > Gold Ring", "nw_it_mring023", "Standard"), ("Special > Custom 1 > Black Full Plate with Gold Trim", "black_full_plate", "Custom"))]

    def test_clothes_go_by_their_words(self):
        for phrase, slot, item, dyes, title in (
                ("white full plate with gold trim", None, "nw_aarcl007", {"Color": "white", "Metal 2": "gold"}, "White Full Plate with Gold Trim"),
                ("black full plate with gold trim", None, "black_full_plate", {}, "Black Full Plate with Gold Trim"),  # the module has one already
                ("dark red leather armor, black trim", None, "nw_aarcl001", {"Color": "dark red", "Metal 2": "black", "Cloth 2": "black", "Leather 2": "black"}, "Dark Red Leather Armor, Black Trim"),
                ("a purple robe with silver trim", None, "nw_cloth012", {"Color": "purple", "Metal 2": "silver", "Cloth 2": "silver", "Leather 2": "silver"}, "Purple Robe with Silver Trim"),
                ("golden helm", None, "nw_arhe001", {"Metal": "golden"}, "Golden Helm"), ("Battleaxe", None, "nw_waxbt001", {}, "Battleaxe"), ("Black Mail", None, "x3_mail", {}, "Black Mail"),
                ("battleaxe with a gold blade", None, "nw_waxbt001", {"Top": "gold"}, "Battleaxe with a Gold Blade"), ("left hand: Torch", "left hand", "nw_it_torch001", {}, "Torch"),
                ("armor: dark red", "chest", None, {"Color": "dark red"}, "Dark Red {}"), ("black armor", "chest", None, {"Color": "black"}, "Black {}"),
                ("armor: gold trim", "chest", None, {"Metal 2": "gold"}, "{} with Gold Trim"), ("no helmet", "head", None, {}, ""), ("off hand: none", "left hand", None, {}, "")):
            wish = wardrobe.understood(phrase, self.ITEMS)
            self.assertEqual((wish.slot, wish.row and wish.row["resref"], wish.dyes, wish.title), (slot, item, dyes, title), phrase)
        for phrase, words in (("flaming sword of doom", "which item"), ("sparkly full plate", "which item"), ("", "which item"), ("full plate with sparkly trim", "is no color")):
            with self.assertRaisesRegex(ValueError, words, msg=phrase):
                wardrobe.understood(phrase, self.ITEMS)
        for now, title, after in (("Black Full Plate with Gold Trim", "{} with Blue Trim", "Black Full Plate with Blue Trim"), ("Black Full Plate with Gold Trim", "Green {}", "Green Full Plate"),
                                  ("Full Plate with Red Cloth", "{} with Gold Trim", "Full Plate with Red Cloth and Gold Trim"), ("Black Mail", "Red {}", "Red Black Mail")):
            self.assertEqual(wardrobe.renamed(now, title, self.ITEMS), after)
        for now, title, after in (("Red Doom Armor with Gold Trim", "Dark Blue {}", "Dark Blue Doom Armor"), ("Red Doom Armor with Gold Trim", "{} with Blue Trim", "Red Doom Armor with Blue Trim"),
                                  ("Coat with Many Pockets", "Green {}", "Green Coat with Many Pockets")):
            self.assertEqual(wardrobe.renamed(now, title, self.ITEMS), after)  # names of their own don't grow with every color
        self.assertEqual([wardrobe.code_of(t, taken) for t, taken in (("Black Full Plate with Gold Trim", ()), ("Black Full Plate with Gold Trim", ("black_full_plate",)), ("9 Lives", ()))],
                         ["black_full_plate", "black_full_plat2", "i9_lives"])
        self.assertEqual({slot: gameplay.SLOTS[bit] for slot, (_, bit) in wardrobe.SLOTS.items()}, {slot: slot for slot in wardrobe.SLOTS})

    def item_tables(self):
        base = "2DA V2.0\n\n label ItemClass ModelType EquipableSlots WeaponWield WeaponSize\n0 battleaxe WAxBt 2 0x1C030 **** 3\n1 greatsword WSwGs 2 0x1C010 **** 4\n2 armor AArCl 3 0x00002 **** ****\n" \
               "3 largeshield AShLw 0 0x00020 7 ****\n4 helmet helm 1 0x00001 **** ****\n5 ring it_ring 0 0x00180 **** ****\n6 torch it_torch 0 0x00020 1 2\n7 longbow WBwLn 2 0x00010 5 4\n"
        look = "2DA V2.0\n\n LABEL STRING_REF NAME MODELTYPE SIZECATEGORY\n0 Dwarf **** a P 3\n1 Elf **** a P 3\n2 Gnome **** a P 2\n3 Halfling **** a P 2\n4 Half_Elf **** a P 3\n5 Half_Orc **** a P 3\n6 Human **** a P 3\n7 Goblin **** a F 2\n" \
               "8 Bandit **** a F 3\n"
        chest = "2DA V2.0\n\n COSTMODIFIER ACBONUS\n0 0 0.00\n1 0 2.00\n2 0 8.00\n"
        tables = {name: hakbox.Table(text.encode()) for name, text in (("baseitems", base), ("appearance", look), ("parts_chest", chest))}
        wardrobe.base_items.cache_clear()
        self.addCleanup(wardrobe.base_items.cache_clear)
        return mock.patch.object(hakbox, "read_table", lambda name, haks=(): (tables[name], "test"))

    def test_hands_bodies_and_dyes(self):
        with self.item_tables(), self.color_charts():
            hands = lambda base: [wardrobe.both_hands({"BaseItem": base}, size) for size in (2, 3, 4)]
            self.assertEqual([hands(n) for n in (0, 1, 3, 6, 7)], [[True, False, False], [True, True, False], [False] * 3, [False] * 3, [True] * 3])
            self.assertEqual(wardrobe.kind_of({"BaseItem": 5}), ("ring", 0, ["left ring", "right ring"]))
            self.assertEqual([wardrobe.body(c, v) for c, v in (({"Appearance_Type": 6}, {}), ({"Appearance_Type": 7}, {}), ({"Appearance_Type": 7}, {"appearance": "halfling"}))],
                             [("Human", True, 3), ("Goblin", False, 2), ("Halfling", True, 2)])
            plate, leather = {"BaseItem": 2, "ArmorPart_Torso": 2}, {"BaseItem": 2, "ArmorPart_Torso": 1}
            self.assertEqual(colors.numbers(wardrobe.spread({"Color": "red"}, plate))[0], {"Leather 1": 37, "Leather 2": 103, "Cloth 1": 37, "Cloth 2": 103, "Metal 1": 88, "Metal 2": 90})
            self.assertEqual(wardrobe.spread({"Color": "red", "Cloth": "white"}, leather), {"Leather 1": "red", "Leather 2": "dark red", "Cloth": "white"})  # its studs stay as they are
            self.assertEqual(wardrobe.spread({"Color": "black"}, plate)["Metal 2"], "black")
            self.assertEqual(wardrobe.spread({"Metal 1": 3}, plate), {"Metal 1": 3})

    def outfitter(self):
        """Jobs that write down their steps instead of doing them"""
        work, did = jobs.Jobs(self.drv, None, None), []
        items = {"nw_aarcl007": {"BaseItem": 2, "ArmorPart_Torso": 2}, "nw_waxbt001": {"BaseItem": 0}, "nw_wswgs001": {"BaseItem": 1}, "nw_ashlw001": {"BaseItem": 3}, "nw_arhe001": {"BaseItem": 4},
                 "nw_it_mring023": {"BaseItem": 5}, "nw_it_torch001": {"BaseItem": 6}, "black_full_plate": {"BaseItem": 2, "ArmorPart_Torso": 2}}
        work.do = lambda name, **data: did.append((name, *data.values()))
        work.blueprints, work.haks = lambda kind: self.ITEMS, lambda: ()
        work.dyed = lambda row, item, dyes, title: did.append(("dyed", row["resref"], dyes, title)) or {**row, "resref": "new"}
        for one in (self.item_tables(), self.color_charts(), mock.patch.object(wardrobe, "blueprint", lambda resref, files, haks=(): items[resref])):
            one.start()
            self.addCleanup(one.stop)
        return work, did

    @staticmethod
    def person(look=6, race=6, **worn):
        class Worn(dict):
            struct_id = 0
        gear = []
        for slot, resref in worn.items():
            gear.append(Worn(EquippedRes=resref))
            gear[-1].struct_id = wardrobe.SLOTS[slot.replace("_", " ")][1]
        return {"Appearance_Type": look, "Race": race, "Equip_ItemList": gear}

    def test_a_creature_is_dressed(self):
        work, did = self.outfitter()
        puts, worn = work.outfit(["black full plate", "Battleaxe", "left hand: Torch", "no helmet"], self.person(chest="nw_x", head="nw_y"))
        self.assertEqual({slot: row and row["resref"] for slot, row in puts.items()}, {"chest": "new", "right hand": "nw_waxbt001", "left hand": "nw_it_torch001", "head": None})
        self.assertEqual(did, [("dyed", "nw_aarcl007", {"Color": "black"}, "Black Full Plate")])
        puts, _ = work.outfit(["armor: blue trim"], self.person(chest="black_full_plate"))
        self.assertEqual(did[-1], ("dyed", "black_full_plate", {"Metal 2": "blue", "Cloth 2": "blue", "Leather 2": "blue"}, "Black Full Plate with Blue Trim"))
        self.assertEqual(list(work.outfit(["ring: Gold Ring", "Gold Ring"], self.person())[0]), ["left ring", "right ring"])
        puts, _ = work.outfit(["Greatsword"], self.person(left_hand="nw_ashlw001"))  # both hands: the shield goes
        self.assertEqual((puts["left hand"], puts["right hand"]["resref"]), (None, "nw_wswgs001"))
        self.assertIn("needs both", work.notes[-1])
        did.clear()
        for wears, creature, words in ((["Greatsword", "left hand: Large Shield"], self.person(), "both hands"), (["Battleaxe", "left hand: Large Shield", "black full plate"], self.person(look=3), "both hands"),
                                       (["armor: red"], self.person(), "wears nothing there"), (["head: Battleaxe"], self.person(), "can't be worn there")):
            with self.assertRaisesRegex(ValueError, words):
                work.outfit(wears, creature)
        self.assertEqual(did, [])  # nothing was made for nothing
        shown = iter([{"class": "TdlgWarning"}, {"class": "TdlgInventory"}, {"class": "TdlgCreatureEdit"}])
        with mock.patch.object(self.desk, "form", lambda: next(shown), create=True), mock.patch.object(self.drv, "question", lambda: None):
            work.dress({"chest": self.ITEMS[0], "head": None, "left ring": self.ITEMS[9]}, {"chest": "a", "head": "b"})
        self.assertEqual(did, [("button", "Inventory ..."), ("tab", "Standard Equipment"), ("wear", "imArmor"), ("wear", "imHelmet"), ("tab", "Standard Items"),
                               ("wear", "imArmor", self.ITEMS[0]["path"], None), ("tab", "Standard Items"), ("wear", "imRing2", self.ITEMS[9]["path"], None), ("button", "OK")])  # first everything off
        with self.assertRaisesRegex(RuntimeError, "chest has nw_x.*Metal 1 is 5, not 3"):
            work.as_wanted({**self.person(chest="nw_x"), "Metal1Color": 5}, {"chest": self.ITEMS[0]}, {"Metal 1": 3})
        work.as_wanted({**self.person(chest="nw_aarcl007"), "Color_Skin": 102}, {"chest": self.ITEMS[0], "head": None}, {"Skin": 102})

    def test_looks_without_colors_get_parts(self):
        work, _ = self.outfitter()
        self.assertEqual(work.of_parts({"Skin": "red"}, [], self.person(look=8)), {"Appearance": "Human", "Skin": "red"})
        self.assertIn("Bandit is one whole model", work.notes[-1])
        self.assertEqual(work.of_parts({}, ["full plate"], self.person(look=8, race=1)), {"Appearance": "Elf"})
        for values, wears, creature in (({"Skin": "red"}, [], self.person()), ({"Tag": "X"}, ["Battleaxe", "no helmet"], self.person(look=8)), ({"Skin": "red", "Appearance": "Elf"}, [], self.person(look=7, race=12))):
            self.assertEqual(work.of_parts(values, wears, creature), values)
        with self.assertRaisesRegex(ValueError, "Goblin is one whole model.*make_monster"):
            work.of_parts({"Hair": "red"}, [], self.person(look=7, race=12))
        self.assertEqual(work.of_parts({}, ["full plate"], self.person(look=7, race=12)), {})
        self.assertIn("does not show", work.notes[-1])

    def armory(self):
        """A small game of its own with an axe, a longsword, a tower shield, a staff and arrows, in which the smithy can work"""
        page = Image.new("RGBA", (256, 256), (0, 0, 0, 255))
        paints = {"steel": (150, 152, 160, 90), "gold": (205, 160, 50, 200), "wood": (124, 84, 44, 255), "wrap": (96, 60, 36, 255), "red": (190, 20, 24, 200), "dark": (60, 60, 66, 120), "white": (225, 225, 220, 255)}
        for field, (a, b, c, d) in smithy.FIELDS.items():
            page.paste(paints.get(field, (128, 128, 128, 255)), (a, b, c, d))
        for x in range(0, 256, 5):  # scratches
            page.putpixel((x, x), (20, 20, 20, 255))

        def model(name, *boxes, picture="W_metal_tex"):
            whole = modeltext.Model(name)
            whole.nodes.append(modeltext.Node("dummy", name, None))
            node = modeltext.Node("trimesh", f"g_{name}", name)
            node.values |= {"position": [0, 0.1, 0], "bitmap": [picture], "render": [1], "selfillumcolor": [0, 0, 0]}
            spots, laid, faces = [], [], []
            for field, low, high in boxes:
                (x0, y0, x1, y1), first = smithy.FIELDS.get(field, (0, 0, 256, 256)), len(spots)
                spots += [[(low, high)[n >> i & 1][i] for i in range(3)] for n in range(8)]
                laid += [[((x0 + 4) if n & 4 else (x1 - 4)) / 256, 1 - ((y1 - 4) if n & 2 else (y0 + 4)) / 256, 0] for n in range(8)]
                for a, b, c, d in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
                    faces += [[first + a, first + b, first + c, 1, first + a, first + b, first + c, 0], [first + a, first + c, first + d, 1, first + a, first + c, first + d, 0]]
            node.tables = {"verts": spots, "tverts": laid, "faces": faces}
            whole.nodes.append(node)
            return modeltext.write(whole)

        def cloud(name, *drops):
            whole = modeltext.Model(name)
            whole.nodes.append(modeltext.Node("dummy", name, None))
            for n, mass in enumerate(drops):
                node = modeltext.Node("emitter", f"e{n}", name)
                node.values |= {"position": [0, 0.4, 0], "colorstart": [0.25, 0.92, 0], "colorend": [0.06, 0.55, 0], "mass": [mass], "sizestart": [0.1], "sizeend": [0.4], "texture": ["fxpa_flare"]}
                whole.nodes.append(node)
            return modeltext.write(whole)
        icon = Image.new("RGBA", (32, 64))
        ImageDraw.Draw(icon).rectangle((12, 4, 20, 40), fill=(150, 150, 158, 255))
        ImageDraw.Draw(icon).rectangle((14, 40, 18, 60), fill=(120, 78, 40, 255))
        ImageDraw.Draw(icon).rectangle((12, 30, 20, 34), fill=(210, 170, 40, 255))
        head = lambda gold: (("steel", (-0.01, 0, -0.15), (0.01, 0.2, 0.15)), ("gold" if gold else "steel", (-0.02, 0.05, -0.02), (0.02, 0.1, 0.02)))
        game = {"w_metal_tex.tga": modelbox.tga(page), "waxbt_t_011.mdl": model("WAxBt_t_011", *head(False)), "waxbt_t_012.mdl": model("WAxBt_t_012", *head(True)),
                "waxbt_t_031.mdl": model("WAxBt_t_031", ("steel", (-0.01, 0, -0.3), (0.01, 0.2, 0.3)), ("red", (-0.02, 0.05, -0.02), (0.02, 0.1, 0.02))),
                "waxbt_m_011.mdl": model("WAxBt_m_011", ("wood", (-0.01, -0.4, -0.01), (0.01, 0, 0.01))), "waxbt_b_011.mdl": model("WAxBt_b_011", ("steel", (-0.02, -0.5, -0.02), (0.02, -0.4, 0.02))),
                "ashto_011.mdl": model("AShTo_011", ("", (-0.3, -0.5, 0), (0.3, 0.5, 0.04)), picture="shield_pic"), "shield_pic.tga": modelbox.tga(Image.effect_noise((64, 64), 30).convert("RGBA")),
                "wmgst_t_011.mdl": model("WMgSt_t_011", ("steel", (-0.02, 0, -0.02), (0.02, 0.2, 0.02))), "wmgst_m_011.mdl": model("WMgSt_m_011", ("white", (-0.02, -1, -0.02), (0.02, 0, 0.02))),
                "wmgst_b_011.mdl": model("WMgSt_b_011", ("steel", (-0.02, -1.2, -0.02), (0.02, -1, 0.02))),
                "waxbt_fxacid.mdl": cloud("WAxBt_fxacid", 0, 1.5, 0), "waxbt_fxsonic.mdl": cloud("WAxBt_fxsonic", 0), "waxbt_fxfire.mdl": cloud("WAxBt_fxfire", 0), "wmgst_fxacid.mdl": cloud("WMgSt_fxacid", 0)}
        for stem, numbers in (("waxbt_t", (11, 12, 31)), ("waxbt_m", (11,)), ("waxbt_b", (11,)), ("wmgst_t", (11,)), ("wmgst_m", (11,)), ("wmgst_b", (11,)), ("ashto", (11,)), ("wamar_t", (11,)), ("wamar_m", (11,)), ("wamar_b", (11,))):
            game |= {f"i{stem}_{n:03}.tga": modelbox.tga(icon) for n in numbers}
        for file, base, more in (("nw_waxbt001", 0, {}), ("nw_ashto001", 1, {}), ("nw_wmgst001", 45, {"PropertiesList": gff.List([smithy.glows(3), gff.Struct(0, PropertyName=gff.Word(15), Subtype=gff.Word(1))])}),
                                 ("nw_wamar001", 3, {}), ("nw_wswls001", 4, {}), ("nw_wdbqs001", 2, {})):
            game[f"{file}.uti"] = as_gff(struct(**{"BaseItem": gff.Int(base), "TemplateResRef": gff.ResRef(file), "Tag": gff.CExoString(file), "Comment": gff.CExoString(""), "ModelPart1": gff.Byte(11),
                                                   "LocalizedName": gff.CExoLocString(0xFFFFFFFF, {}), "ModelPart2": gff.Byte(11), "ModelPart3": gff.Byte(11), "PropertiesList": gff.List([]), **more}), b"UTI ")
        kinds = {0: "battleaxe WAxBt 2 0x1C030 **** 3", 1: "towershield AShTo 0 0x00020 7 ****", 2: "quarterstaff WDbQs 2 0x1C010 **** 4", 3: "arrow WAmAr 2 0x00800 **** 1", 4: "longsword WSwLs 2 0x1C030 **** 3",
                 5: "largebox It_box 0 0 **** ****", 45: "magicstaff WMgSt 2 0x1C010 **** 4"}
        texts = {"baseitems": "2DA V2.0\n\n label ItemClass ModelType EquipableSlots WeaponWield WeaponSize Name\n" + "".join(f"{n} {kinds.get(n, '**** **** 0 0 **** ****')} 1\n" for n in range(46)),
                 "iprp_visualfx": "2DA V2.0\n\n Label Name ModelSuffix\n0 Acid 1 acid\n1 Cold 1 frost\n2 Electrical 1 elect\n3 Fire 1 fire\n4 Sonic 1 sonic\n5 Holy 1 holy\n6 Evil 1 neg\n"}
        tables = {name: hakbox.Table(text.encode()) for name, text in texts.items()}
        cached = [each for module in (smithy, wardrobe, modelbox) for each in vars(module).values() if hasattr(each, "cache_clear")]
        for one in (*self.materials(), self.color_charts(), mock.patch.object(terrain, "game_files", lambda: game), mock.patch.object(tilebook, "game_files", lambda: game),
                    mock.patch.object(hakbox, "read_table", lambda name, haks=(): (tables[name], "test")), mock.patch.object(modelbox, "taken", lambda hak, haks: set(game)),
                    mock.patch.object(palette, "text_of", lambda number: "")):
            one.start()
            self.addCleanup(one.stop)
        for each in cached:
            each.cache_clear()
            self.addCleanup(each.cache_clear)
        names = {"nw_waxbt001": "Battleaxe", "nw_ashto001": "Tower Shield", "nw_wmgst001": "Staff of Command", "nw_wamar001": "Arrow", "nw_wswls001": "Longsword", "nw_wdbqs001": "Quarterstaff"}
        return [{"path": ["Weapons", name], "resref": file, "tab": "Standard"} for file, name in names.items()], tables, game

    def test_weapons_go_by_their_words(self):
        rows, *_ = self.armory()
        shade = lambda color: color and colors.called(smithy.full(color))
        glow = lambda wish: {k: shade(v) for k, v in wish.shining.items()} or (wish.glow if wish.glow is None or isinstance(wish.glow, int) else (wish.glow[0], shade(wish.glow[1])))
        for sentence, item, looks, light, title in (
                ("a black battleaxe with gold trim and a purplish red glow", "nw_waxbt001", {"main": "black", "trim": "gold"}, ("glow", "red"), "Black Battleaxe"),
                ("a glowing red axe", "nw_waxbt001", {"main": "red"}, ("glow", "red"), "Glowing Red Axe"), ("a purplish red glowing axe", "nw_waxbt001", {}, ("glow", "red"), "Purplish Red Glowing Axe"),
                ("a longsword with an ice blue glow", "nw_wswls001", {}, ("glow", "blue"), "Ice Blue Glowing Longsword"), ("a longsword with a golden glow", "nw_wswls001", {}, ("glow", "yellow"), "Golden Glowing Longsword"),
                ("a steel longsword that glows green", "nw_wswls001", {"main": "steel"}, ("glow", "light green"), "Steel Longsword"),
                ("a flaming longsword", "nw_wswls001", {}, ("flames", None), "Flaming Longsword"), ("a holy sword", "nw_wswls001", {}, 5, "Holy Sword"),
                ("a tower shield in dark red with gold trim", "nw_ashto001", {"main": "dark red", "trim": "gold"}, None, "Dark Red Tower Shield"),
                ("an axe with a red blade and a black grip", "nw_waxbt001", {"blade": "red", "grip": "black"}, None, "Red Axe"),
                ("Doomcleaver: a rusty old axe with a ruby", "nw_waxbt001", {"main": "rusty old steel", "gem": "ruby"}, None, "Doomcleaver"),
                ("a wizard's staff of black oak with a glowing purple crystal", "nw_wmgst001", {"main": "black oak", "gem": "purple"}, {"gem": "purple"}, "Wizard's Staff"),
                ("a longsword with glowing blue runes", "nw_wswls001", {"runes": "blue"}, {"runes": "blue"}, "Runed Longsword"), ("a longsword with gold trim", "nw_wswls001", {"trim": "gold"}, None, "Gold Trimmed Longsword"),
                ("a black axe with ancient runes of gold", "nw_waxbt001", {"main": "black", "runes": "gold"}, None, "Black Axe"),
                ("arrows with red feathers", "nw_wamar001", {"trim": "red"}, None, "Red Trimmed Arrows")):
            wish = smithy.understood(sentence, rows)
            self.assertIsNotNone(wish, sentence)
            self.assertEqual((wish.row["resref"], wish.looks, glow(wish), wish.unused), (item, looks, light, []), sentence)
            self.assertEqual(wish.title, title)
        both = smithy.understood("a battleaxe with a green glow and glowing red runes", rows)
        self.assertEqual((shade(both.glow[1]), shade(both.shining["runes"])), ("light green", "red"))
        self.assertEqual(smithy.understood("a cursed longsword with a red dragon", rows).unused, ["red dragon"])  # it says what it left out
        for sentence in ("a sword rack", "a statue of a knight holding a sword", "a sword in a stone", "a chest", "an anvil with an axe", "a longsword on the wall", "a barrel of arrows", ""):
            self.assertIsNone(smithy.understood(sentence, rows), sentence)
        self.assertEqual([smithy.code_of(t) for t in ("Battleaxe", "Black Battleaxe", "Doomcleaver")], ["my_battleaxe", "black_battlea", "doomcleaver"])  # "battleaxe" stays the game's
        self.assertEqual(smithy.asked({"Glow": "green", "Tag": "X", "blade": "black"}), {"Glow": "green", "blade": "black"})
        self.assertEqual(smithy.in_words({"Glow": "ice blue", "Trim": "gold", "Gem": "none"}), "with an ice blue glow and a gold trim and no gem")
        self.assertEqual([smithy.asked(wish) for wish in ({"Color": "gold"}, {"Color": "gold", "Glow": "green"}, {"Metal": 3, "Glow": "green"})], [{}, {"Color": "gold", "Glow": "green"}, {"Glow": "green"}])  # a color alone is the toolset's work
        self.assertEqual(smithy.in_words({"Color": "gold", "Glow": "green"}, "longsword"), "gold longsword with a green glow")
        wish = smithy.understood(smithy.in_words({"Color": "gold", "Glow": "green"}, "longsword"), rows)
        self.assertEqual((wish.row["resref"], wish.looks, shade(wish.glow[1])), ("nw_wswls001", {"main": "gold"}, "light green"))

    def test_the_parts_of_a_weapon_get_the_nearest_of_their_metals(self):
        self.armory()
        sword, work = {"BaseItem": 4, "ModelPart1": 11, "ModelPart2": 21, "ModelPart3": 31}, jobs.Jobs(self.drv, None, None)
        metals = {1: (129, 138, 150), 2: (180, 168, 107), 4: (52, 50, 54)}
        with mock.patch.object(wardrobe, "variants", lambda stem, part, shape, haks: metals if part == "top" else {1: metals[1], 2: metals[2]}), mock.patch.object(work, "haks", lambda: ()):
            self.assertEqual([wardrobe.weapon_fields(sword, {"Color": color}) for color in ("silver", "gold")], [{f"cbWeapon{part}Color": n for part in wardrobe.PLACE} for n in (1, 2)])
            self.assertEqual(wardrobe.weapon_fields(sword, {"Top": "black"}), {"cbWeaponTopColor": 4})
            with self.assertRaisesRegex(ValueError, "no longsword of this shape with a green top"):
                wardrobe.weapon_fields(sword, {"Top": "green"})
            fields, said, like = work.colored(sword, {"Color": "gold"})
            self.assertEqual((fields, said), ({"ModelPart1": 12, "ModelPart2": 22, "ModelPart3": 32}, "top gold, middle gold, bottom gold"))
            self.assertEqual([like({**sword, **more}) for more in ({}, fields)], [False, True])
            self.assertEqual(work.colored(sword, {"top": "gold"})[:2], ({"ModelPart3": 32}, "top gold"))
            self.assertEqual(work.colored(sword, {"cbWeaponTop": 5, "cbWeaponTopColor": 4})[:2], ({"ModelPart3": 54}, "top 54"))

    def test_a_weapon_gets_a_look_and_a_glow_of_its_own(self):
        rows, tables, game = self.armory()
        own, sentence = {}, "a black battleaxe with gold trim and a purplish red glow"
        now = lambda: rows + [{"path": ["Special", title], "resref": code, "tab": "Custom"} for code, (title, _) in smithy.those_of(own).items()]

        def forge(text, name=""):
            wish, said = smithy.wish_of(name, text, now(), own)
            self.assertIsNotNone(wish, text)
            files, blueprints, made = smithy.built([(name, said, wish)], "zz_arms", tables.__getitem__, own)
            own.update(blueprints)
            return files, load_gff(own[f"{made[0].code}.uti"])[0], made[0]
        load_gff = module_check.load_gff
        with mock.patch.object(smithy, "item_rows", lambda *_: now()):
            files, item, made = forge(sentence)
            self.assertEqual((made.code, made.fresh, made.said), ("black_battlea", True, []))
            self.assertEqual({k: int(item[k]) for k in ("ModelPart1", "ModelPart2", "ModelPart3")}, {"ModelPart1": 15, "ModelPart2": 11, "ModelPart3": 15})  # the wood stays the game's
            self.assertEqual([(int(p["PropertyName"]), int(p["Subtype"])) for p in item["PropertiesList"]], [(83, 7)])
            self.assertIn(sentence, str(item["Comment"]))
            self.assertNotIn("black_battlea.uti", files)  # it goes into the module, where it can be edited
            top = modeltext.read(files["waxbt_t_015.mdl"])
            self.assertEqual({str(n.values["bitmap"][0]) for n in smithy.painted_nodes(top)}, {"black_battlea_1"})
            lit = [n for n in smithy.painted_nodes(top) if max(n.numbers("selfillumcolor")) > 0.2]
            self.assertEqual((len(lit), len(lit[0].tables["faces"])), (1, 12))  # the blade shines, its golden middle does not
            self.assertGreater(lit[0].numbers("selfillumcolor")[0], 2 * lit[0].numbers("selfillumcolor")[1])
            page = tilemix.read_picture(files["black_battlea_1.dds"], "x.dds").convert("RGB")
            dot = lambda field: page.getpixel(tuple(2 * (a + b) // 2 for a, b in zip(smithy.FIELDS[field][:2], smithy.FIELDS[field][2:])))
            self.assertLess(max(dot("steel")), 90)
            self.assertGreater(dot("gold")[0], 1.4 * dot("gold")[2])
            self.assertIn(b"envmaptexture", files["black_battlea_1.txi"])  # or the game takes what mirrors for holes
            row = hakbox.Table(files["iprp_visualfx.2da"]).rows[7]
            self.assertRegex(row[2], r"^g[0-9a-f]{3}$")
            glow = modeltext.read(files[f"waxbt_fx{row[2]}.mdl"])
            lights = [n for n in glow.nodes if n.kind == "emitter"]
            self.assertEqual(len(lights), 2)  # without the drops of acid
            self.assertGreater(lights[0].numbers("colorend")[0], 3 * lights[0].numbers("colorend")[1])
            self.assertIn(f"wmgst_fx{row[2]}.mdl", files)  # a glow is there for every kind of weapon
            self.assertGreater(made.picture.width, 300)
            self.assertIn("glow in ", smithy.told_of(made))
            # the same again is the same item, and somebody can be given it
            self.assertEqual(smithy.made_before(f"A {sentence[2:]}.", own), "black_battlea")
            need = smithy.needed(f"left hand: {sentence}", now(), own)
            self.assertEqual((need.slot, need.code), ("left hand: ", "black_battlea"))
            self.assertIsNone(smithy.needed("Battleaxe", now(), own))  # the game's own
            self.assertIsNone(smithy.needed("no helmet", now(), own))
            self.assertEqual(smithy.needed("a green glowing axe", now(), own).wish.glow[0], "glow")
            # what somebody did to it in the editor stays when its look changes
            item["PropertiesList"].append(gff.Struct(0, PropertyName=gff.Word(6), Subtype=gff.Word(0), CostValue=gff.Word(3)))
            item["Cost"] = gff.Dword(500)
            own["black_battlea.uti"] = as_gff(item, b"UTI ")
            files, item, made = forge("with a green glow", "Black Battleaxe")
            self.assertEqual((made.code, made.fresh, int(item["Cost"])), ("black_battlea", False, 500))
            self.assertEqual([int(p["PropertyName"]) for p in item["PropertiesList"]], [6, 83])
            self.assertIn(f"{sentence} | with a green glow", str(item["Comment"]))
            _, item, made = forge("no glow", "black_battlea")  # its file name does, too
            self.assertEqual(([int(p["PropertyName"]) for p in item["PropertiesList"]], made.title, made.wish.looks), ([6], "Black Battleaxe", {"main": "black", "trim": "gold"}))
            _, item, made = forge("red instead of black", "Black Battleaxe")
            self.assertEqual((made.wish.looks, made.code, made.title), ({"main": "red", "trim": "gold"}, "black_battlea", "Red Battleaxe"))  # nobody named it: its name follows its look
            self.assertIn("Changed 'Red Battleaxe' (was 'Black Battleaxe'), blueprint black_battlea", smithy.told_of(made))
            self.assertEqual(str(next(iter(item["LocalizedName"].entries.values()))), "Red Battleaxe")
            _, _, made = forge("without the trim but with a ruby", "Black Battleaxe")  # and its first name still means it
            self.assertEqual((made.wish.looks, made.code, made.title), ({"main": "red", "gem": "ruby"}, "black_battlea", "Red Battleaxe"))
            made = forge("a purplish red glowing battleaxe")[2]
            self.assertEqual((made.title, forge("with an ice blue glow", made.title)[2].title), ("Purplish Red Glowing Battleaxe", "Ice Blue Glowing Battleaxe"))
            self.assertEqual(forge("green instead", "Ice Blue Glowing Battleaxe")[2].title, "Green Battleaxe")
            self.assertEqual(forge("no glow", "Ice Blue Glowing Battleaxe")[2].code, made.code)  # any name it had
            made = forge("Doomcleaver: a green battleaxe")[2]
            self.assertEqual((made.title, forge("red instead of green", "doomcleaver")[2].title), ("Doomcleaver", "Doomcleaver"))  # somebody named this one
            mixed = [*rows, {"path": ["Special", "Old Chopper"], "resref": "battleaxe", "tab": "Custom"}]
            for words in ("a red battleaxe", "a red axe"):
                self.assertEqual(smithy.understood(words, mixed).row["path"][-1], "Battleaxe")  # a file of that name doesn't count
            # an axe made by hand keeps its shape, its name and what it can do
            own["old_axe.uti"] = as_gff(struct(BaseItem=gff.Int(0), LocalizedName=gff.CExoLocString(0xFFFFFFFF, {GenderedLanguage(0, 0): "Widowmaker"}), Comment=gff.CExoString("mine"), Tag=gff.CExoString("WIDOW"),
                                               ModelPart1=gff.Byte(11), ModelPart2=gff.Byte(11), ModelPart3=gff.Byte(31), PropertiesList=gff.List([gff.Struct(0, PropertyName=gff.Word(6))])), b"UTI ")
            rows.append({"path": ["Special", "Widowmaker"], "resref": "old_axe", "tab": "Custom"})
            files, item, made = forge("with a blue glow", "Widowmaker")
            self.assertEqual((made.code, made.title, str(item["Tag"]), int(item["ModelPart3"]), len(item["PropertiesList"])), ("old_axe", "Widowmaker", "WIDOW", 35, 2))
            self.assertTrue(str(item["Comment"]).startswith("mine\n"))
            self.assertIsNone(smithy.wish_of("Nobody", "with a blue glow", now(), own)[0])

    def test_gems_shields_staves_and_arrows(self):
        rows, tables, game = self.armory()
        forge = lambda text: (lambda built: (built[0], module_check.load_gff(next(iter(built[1].values())))[0], built[2][0]))(
            smithy.built([("", text, smithy.understood(text, rows))], "zz_arms", tables.__getitem__, {}))
        with mock.patch.object(smithy, "item_rows", lambda *_: rows):
            files, item, _ = forge("a battleaxe with a glowing ruby")  # one shape of the game has a gem
            self.assertEqual(int(item["ModelPart3"]), 35)
            self.assertIn("emitter", {n.kind for n in modeltext.read(files["waxbt_t_035.mdl"]).nodes})  # the light sits on the gem
            lights = [n for n in modeltext.read(game["waxbt_fxacid.mdl"]).nodes if n.kind == "emitter"][:1]
            smithy.tinted(lights, (160, 16, 255))  # and what shone already gets the new color
            self.assertEqual((lights[0].values["colorstart"], lights[0].values["colorend"]), ([0.577, 0.058, 0.92], [0.345, 0.035, 0.55]))
            self.assertEqual(len(item["PropertiesList"]), 0)  # and not around the blade
            files, item, _ = forge("a wizard's staff of black oak with a glowing purple crystal")  # here one is set onto it
            top = modeltext.read(files["wmgst_t_015.mdl"])
            self.assertTrue(any(n.name.endswith("_gem") for n in top.nodes))
            self.assertEqual(len(item["PropertiesList"]), 0)  # the magic of the game's staff is gone: nobody asked for it
            self.assertIn("wmgst_m_015.mdl", files)
            files, item, _ = forge("a wizard's staff with a red glow")  # it shines with its stone, not with its mount
            stone = next(n for n in modeltext.read(files["wmgst_t_015.mdl"]).nodes if n.name.endswith("_gem"))
            self.assertGreater(stone.values["selfillumcolor"][0], 5 * stone.values["selfillumcolor"][2])
            self.assertEqual([smithy.swallows(color, light) for color, light in (((124, 84, 44), (160, 16, 255)), ((160, 162, 170), (160, 16, 255)), ((124, 84, 44), (255, 250, 245)), (None, (255, 0, 0)))], [True, False, False, False])
            files, item, _ = forge("a dark red tower shield")
            self.assertEqual((int(item["ModelPart1"]), "iashto_015.tga" in files), (15, True))
            files, item, made = forge("arrows with red feathers")  # they have no model, only icons
            self.assertEqual((sorted(n for n in files if "wamar" in n), int(item["ModelPart1"])), (["iwamar_b_015.tga"], 15))
            files, item, made = forge("a battleaxe with glowing blue runes")
            top = modeltext.read(files["waxbt_t_015.mdl"])
            runes = next(n for n in top.nodes if n.name.endswith("_runes"))
            self.assertEqual((runes.values["bitmap"], runes.values["selfillumcolor"], len(item["PropertiesList"])), (["runed_battlea_r"], [1, 1, 1], 0))
            self.assertEqual({row[0] > 0 for row in runes.tables["verts"]}, {True, False})  # on both sides
            self.assertTrue(all(0.01 < abs(row[0]) < 0.0125 and abs(row[2]) < 0.15 for row in runes.tables["verts"]), "they lie on the blade")
            page = tilemix.read_picture(files["runed_battlea_r.dds"], "x.dds")
            self.assertEqual(page.getchannel("A").getextrema(), (0, 255))
            red, _, blue = ImageStat.Stat(page.convert("RGB"), page.getchannel("A").point(lambda v: 255 if v > 200 else 0)).mean
            self.assertGreater(blue, 1.5 * red)
            self.assertIn("glowing runes blue", smithy.told_of(made))
            ring = smithy.rune_spots({(i, k): 0.1 for i in range(-60, 60) for k in range(-50, 50) if abs(i) + abs(k) > 12}, True)
            self.assertEqual((len(ring), len({round(y, 2) for y, *_ in ring})), (8, 5))  # around the middle of a shield
            self.assertEqual(smithy.rune_spots({(i, 0): 0.0 for i in range(20)}), [])  # no room
            row = smithy.rune_spots({(i, k): 0.0 for i in range(200) for k in range(-7, 8)})
            self.assertTrue(len(row) >= 5 and all(z == 0 for _, z, _ in row))
            wide = smithy.understood("a huge battleaxe", rows)
            self.assertEqual((wide.shape, smithy.shaped("waxbt", {"ModelPart3": 11, "ModelPart2": 11, "ModelPart1": 11}, "wide")["ModelPart3"]), ("wide", 31))
            self.assertEqual(int(forge("a flaming battleaxe")[1]["PropertiesList"][0]["Subtype"]), 3)  # the game's own flames, and no file for them
            self.assertEqual(forge("a flaming battleaxe")[0], {})
            with self.assertRaisesRegex(ValueError, "no column 'ModelSuffix'"):
                smithy.effect(("glow", (255, 0, 0)), hakbox.Table(b"2DA V2.0\n\n Label Name\n0 a 1\n"))

    def test_weapons_are_made_where_they_are_needed(self):
        rows, tables, _ = self.armory()
        brought = []
        with mock.patch.object(aurora_mcp, "session", None), mock.patch.object(palette, "rows", lambda *_: rows), mock.patch.object(aurora_mcp, "table_for", lambda hak, name: tables[name]), \
                mock.patch.object(aurora_mcp, "brought_in", lambda hak, files, blueprints=None: brought.append((sorted(files), sorted(blueprints or ()))) or "Brought in."):
            phrases, said, pictures = aurora_mcp.armed(["black full plate", "a black battleaxe with a purplish red glow", "left hand: Tower Shield"])
            self.assertEqual((phrases, len(pictures), len(brought)), (["black full plate", "black_battlea", "left hand: Tower Shield"], 1, 1))
            self.assertIn("Brought in.", said)
            self.assertEqual(aurora_mcp.armed(None), ([], [], []))
            self.assertEqual(aurora_mcp.armed(["Battleaxe"])[0], ["Battleaxe"])
            later = {}
            self.assertEqual((aurora_mcp.armed(["a green battleaxe"], later=later)[0], sorted(later), brought.pop()[1]), (["green_battlea"], ["green_battlea"], []))  # its blueprint comes in with others
            self.assertEqual(smithy.needed("Doom: battleaxe", rows).wish.title, "Doom")  # a name of its own is enough
            self.assertEqual(len(brought), 1)  # nothing was made for that
            with self.assertRaisesRegex(aurora_mcp.ToolError, "No weapon or shield is understood in 'with a green glow'"):
                aurora_mcp.forge([("Nobody", "with a green glow")])
            text = self.call("make_thing", what="Doomcleaver: a black battleaxe with gold trim\na red longsword")[1]
            self.assertIn("Made 'Doomcleaver', blueprint doomcleaver, from Battleaxe: black, trim gold.", text)
            self.assertIn("wears=['doomcleaver']", text)
            self.assertEqual(brought[-1][1], ["doomcleaver.uti", "red_longsword.uti"])
            self.assertIn("Made 'Red Longsword'", self.call("make_thing", what="Red Longswords: two red longswords")[1])  # each of them is one
            text = self.call("make_thing", what="a gold longsword and a black battleaxe", name="Sunblade")[1]
            self.assertIn("Made 'Sunblade', blueprint sunblade, from Longsword: gold", text)
            self.assertIn("Made 'Black Battleaxe'", text)
            for sentence, title in (("three black battleaxes with gold trim", "Black Battleaxe"), ("two oak tower shields with silver runes", "Oak Tower Shield")):
                self.assertEqual(smithy.wish_of("", sentence, rows)[0].title, title)

    def test_a_changed_weapon_reaches_who_carries_it(self):
        rows, tables, _ = self.armory()
        made, renewed = {}, []
        work = mock.Mock(renew=lambda old, kind: renewed.append(({code: str(fields["LocalizedName"]) for code, fields in old.items()}, kind)) or ["1 placed copy changed, too"])
        now = lambda *_: rows + [{"path": ["Special", title], "resref": code, "tab": "Custom"} for code, (title, _) in smithy.those_of(made).items()]
        with mock.patch.object(aurora_mcp, "session", None), mock.patch.object(palette, "rows", now), mock.patch.object(aurora_mcp, "table_for", lambda hak, name: tables[name]), mock.patch.object(aurora_mcp, "jobs", lambda: work), \
                mock.patch.object(aurora_mcp, "own_files", lambda: dict(made)), mock.patch.object(aurora_mcp, "brought_in", lambda hak, files, blueprints=None: made.update(blueprints or {}) or "Brought in."):
            self.assertNotIn("changed, too", self.call("make_thing", what="Doomcleaver: a black battleaxe with gold trim")[1])
            self.assertIn("1 placed copy changed, too", self.call("make_thing", what="with a green glow", name="Doomcleaver")[1])
            aurora_mcp.forge([("Doomcleaver", "red instead of black")])
        self.assertEqual([(list(old), kind) for old, kind in renewed], [(["doomcleaver"], "item")] * 2)

    def test_a_hak_goes_on_top_without_the_toolset(self):
        path = Path(tempfile.mkdtemp()) / "m.mod"
        write_mod(path, {"notes.txt": b"x" * 5000})
        before = module_check.read_module(path)
        self.assertEqual(content.put_on_top(path, "my_things"), ["my_things", "top", "core"])
        after = module_check.read_module(path)
        self.assertEqual({n: d for n, d in after.items() if n != "module.ifo"}, {n: d for n, d in before.items() if n != "module.ifo"})
        info, was = (module_check.load_gff(files["module.ifo"])[0] for files in (after, before))
        self.assertEqual([str(h["Mod_Hak"]) for h in info["Mod_HakList"]], ["my_things", "top", "core"])
        self.assertEqual({k: v for k, v in info.items() if k != "Mod_HakList"}, {k: v for k, v in was.items() if k != "Mod_HakList"})
        self.assertEqual(content.put_on_top(path, "core"), ["core", "my_things", "top"])  # it isn't there twice
        whole = path.read_bytes()
        with mock.patch.object(content, "read_module", side_effect=[module_check.read_module(path), {}]), self.assertRaisesRegex(RuntimeError, "Nothing was changed"):
            content.put_on_top(path, "x")
        self.assertEqual((path.read_bytes(), list(path.parent.glob("*.partial"))), (whole, []))

    def test_blueprints_come_in_through_the_import(self):
        work, did = jobs.Jobs(self.drv, None, None), []
        item = as_gff(struct(PropertiesList=gff.List([gff.Struct(0, PropertyName=gff.Word(83))])), b"UTI ")
        pages = [{"title": "Import Resources"}, {"title": "Import Resources"}, {"title": "Loading 5%"}, {"title": "NWN"}]
        buttons = [[{"kind": "text", "value": "comments"}, {"name": "OK"}], [{"name": "Select All"}, {"name": "OK"}]]  # only the second page asks what to replace
        work.do = lambda name, **data: did.append((name, *data.values())) or (name == "button" and data["text"] == "OK" and pages.pop(0))
        work.saved = lambda: did.append("saved")
        folder = Path(tempfile.mkdtemp())
        with mock.patch.object(self.desk, "file_window", lambda: 1, create=True), mock.patch.object(self.desk, "form", lambda: pages[0] if len(pages) > 2 else pages.pop(0), create=True), \
                mock.patch.object(self.desk, "fields", lambda *_: buttons[4 - len(pages)] if len(pages) > 2 else [], create=True), mock.patch.object(self.drv, "act", lambda name, data: did.append((name, data["name"]))), \
                mock.patch.object(self.drv, "rest", lambda seconds: None), mock.patch.object(self.desk, "settle", lambda seconds: None, create=True), \
                mock.patch.object(self.drv, "question", lambda: None), mock.patch.object(self.drv.check, "files", lambda: {"axe.uti": item}):
            work.imported({"axe.uti": item}, folder)
            self.assertEqual(did, [("menu", "fileimport"), ("file", "blueprints.erf"), ("button", "OK"), ("button", "Select All"), ("button", "OK"), "saved"])
            pages[:] = [{"title": "NWN"}]
            with self.assertRaisesRegex(RuntimeError, "Not in the saved module as wanted: sword.uti"):
                work.imported({"sword.uti": item}, folder)
            with mock.patch.object(self.drv.check, "files", lambda: {"greet.nss": b"/// @add"}):  # a script has no fields to compare
                pages[:] = [{"title": "NWN"}]
                work.imported({"greet.nss": b"/// @add"}, folder)
                pages[:] = [{"title": "NWN"}]
                with self.assertRaisesRegex(RuntimeError, "as wanted: other.nss"):
                    work.imported({"other.nss": b"/// @add"}, folder)

    def class_tables(self):
        text = {
            "classes": "2DA V2.0\n\n Label Name HitDie AttackBonusTable FeatsTable SkillsTable SkillPointBase SpellGainTable PlayerClass Str Dex Con Wis Int Cha AlignRestrict AlignRstrctType InvertRestrict "
                       "PreReqTable MaxLevel Arcane SpellcastingAbil\n"
                       "0 Fighter 1 10 A1 FF SF 2 **** 1 16 13 16 10 10 9 0x00 0x1 0 **** 0 **** ****\n1 Rogue 1 6 A2 FR SR 8 **** 1 12 16 14 8 14 12 0x00 0x0 0 **** 0 **** ****\n"
                       "2 Wizard 1 4 A2 FW SF 2 GW 1 10 14 14 12 16 10 0x00 0x0 0 **** 0 1 INT\n3 Paladin 1 10 A1 FF SF 2 **** 1 15 9 14 13 10 15 0x15 0x3 0 **** 0 **** ****\n"
                       "4 Druid 1 8 A2 FF SF 4 **** 1 14 13 13 16 10 10 0x01 0x3 1 **** 0 **** ****\n5 Blackguard 1 10 A1 FF SF 2 **** 1 12 16 14 8 14 12 0x09 0x2 0 PB 40 **** ****\n"
                       "6 Arcane_Archer 1 8 A1 FF SF 4 **** 1 12 16 14 8 14 12 0x00 0x0 0 PA 40 **** ****\n7 Assassin 1 6 A2 FF SF 4 **** 1 12 16 14 8 14 12 0x09 0x2 0 PS 5 **** ****\n",
            "a1": "2DA V2.0\n\n BAB\n" + "".join(f"{n} {n + 1}\n" for n in range(60)), "a2": "2DA V2.0\n\n BAB\n" + "".join(f"{n} {(n + 1) * 3 // 4}\n" for n in range(60)),
            "gw": "2DA V2.0\n\n Level SpellLevel0 SpellLevel1 SpellLevel2 SpellLevel3\n" + "".join(f"{n} {n + 1} 3 1 {'1' if n > 1 else '****'} {'1' if n > 3 else '****'}\n" for n in range(60)),
            "ff": "2DA V2.0\n\n FeatLabel FeatIndex List GrantedOnLevel\n0 Armor 0 3 1\n", "fr": "2DA V2.0\n\n FeatLabel FeatIndex List GrantedOnLevel\n0 Sneak 1 3 1\n1 Dodge 2 1 -1\n",
            "fw": "2DA V2.0\n\n FeatLabel FeatIndex List GrantedOnLevel\n0 Scribe 3 3 1\n1 Later 4 3 5\n",
            "sf": "2DA V2.0\n\n SkillLabel SkillIndex ClassSkill\n0 Hide 0 0\n1 Ride 1 1\n", "sr": "2DA V2.0\n\n SkillLabel SkillIndex ClassSkill\n0 Hide 0 1\n1 Ride 1 0\n",
            "pb": "2DA V2.0\n\n LABEL ReqType ReqParam1 ReqParam2\n0 Hide SKILL 0 5\n1 Cleave FEAT 5 ****\n2 Base BAB 6 ****\n3 Var VAR X1_Allow 0\n",
            "pa": "2DA V2.0\n\n LABEL ReqType ReqParam1 ReqParam2\n0 Bow FEATOR 6 ****\n1 Bow2 FEATOR 7 ****\n2 Elf RACE 1 ****\n3 Base BAB 6 ****\n4 Arc ARCSPELL 1 ****\n",
            "ps": "2DA V2.0\n\n LABEL ReqType ReqParam1 ReqParam2\n0 Hide SKILL 0 8\n",
            "skills": "2DA V2.0\n\n Label Name\n0 Hide 1\n1 Ride 1\n", "racialtypes": "2DA V2.0\n\n Label Name IntAdjust\n0 Dwarf 1 0\n1 Elf 1 0\n2 Gnome 1 0\n3 Halfling 1 0\n4 HalfElf 1 0\n5 HalfOrc 1 -2\n6 Human 1 0\n",
            "feat": "2DA V2.0\n\n LABEL FEAT\n" + "".join(f"{n} {name} 1\n" for n, name in enumerate(("Armor", "Sneak", "Dodge", "Scribe", "Later", "Cleave", "Focus_Bow", "Focus_Short")))}
        tables = {name: hakbox.Table(body.encode()) for name, body in text.items()}
        for one in (mock.patch.object(hakbox, "read_table", lambda name, haks=(): (tables[name], "test")), mock.patch.object(levels, "text_of", lambda number: "")):
            one.start()
            self.addCleanup(one.stop)

    def test_classes_go_by_their_words(self):
        self.class_tables()
        for text, found in (("Fighter 6, Blackguard 4", [("fighter", 6), ("blackguard", 4)]), ("level 6 fighter / 4 blackguard", [("fighter", 6), ("blackguard", 4)]), ("a 10th level wizard", [("wizard", 10)]),
                            ("rogue", [("rogue", None)]), ("8", [("", 8)]), ("wizard12 and Arcane Archer (3)", [("wizard", 12), ("arcane archer", 3)])):
            self.assertEqual(levels.said(text), found)
        one = {"ClassList": [{"Class": 0, "ClassLevel": 2}], "Race": 6, "FeatList": [{"Feat": 0}], "SkillList": [{"Rank": 0}] * 2, "LawfulChaotic": 100, "GoodEvil": 50, "Int": 10}
        plan = lambda wish, creature=one, **values: levels.plan(wish, creature, values=values)
        up = plan("Fighter 6, Blackguard 4")
        self.assertEqual(([(name, level) for name, _, level in up.levels], up.fresh, up.skills, up.feats, up.alignment, up.scores, up.points),
                         ([("Fighter", 6), ("Blackguard", 4)], False, {"Hide": 5}, ["Cleave"], "Lawful Evil", {}, None))
        alone = plan("blackguard 4")  # nobody said what came before
        self.assertEqual(alone.levels, up.levels)
        self.assertIn("Blackguard needs a base attack bonus of 6, so it got 6 levels of Fighter first", alone.notes)
        self.assertEqual(plan("5").levels, [("Fighter", 0, 5)])
        new = plan("Wizard 5", {**one, "Race": 5})
        self.assertEqual((new.fresh, new.feats, new.points, new.scores["Intelligence"], new.scores["Strength"]), (True, ["Scribe"], 4, 16, 10))
        self.assertEqual(plan("Fighter 2, Wizard 5", {**one, "Race": 5}).scores, {"Intelligence": 15})  # 10 + spells of level 3, and 2 more for a half-orc
        self.assertEqual(plan("Fighter 2, Wizard 5", Intelligence=11).scores, {})  # what the user says counts
        self.assertEqual([(name, level) for name, _, level in plan("Assassin 2").levels], [("Rogue", 5), ("Assassin", 2)])  # hiding is what a rogue learns
        self.assertEqual([(name, level) for name, _, level in plan("Arcane Archer 1", Race="Elf").levels], [("Fighter", 6), ("Wizard", 1), ("Arcane Archer", 1)])
        self.assertEqual(plan("Arcane Archer 1", Race="Elf").feats, ["Focus_Bow"])
        self.assertEqual(plan("Arcane Archer 1", Race="Elf", focus_short=True).feats, [])  # another one of them was named
        self.assertEqual(plan("Paladin 3", alignment="lawful good").alignment, "Lawful Good")
        self.assertEqual(plan("Druid 3").alignment, "")  # lawful neutral will do
        for wish, values, words in (("Fighter 4, Blackguard 2", {}, r"bonus of 6 \(it has 4\) first. For example: Fighter 6, Blackguard 2"), ("Arcane Archer 2", {}, "Only Elf can be"),
                                    ("Assassin 9", {}, "ends at level 5"), ("Paladin 3", {"alignment": "Chaotic Evil"}, "can't be Chaotic Evil, only Lawful Good"), ("ninja 3", {}, "no class 'ninja'"),
                                    ("Fighter 61", {}, "at most 60"), ("", {}, "Which classes")):
            with self.assertRaisesRegex(ValueError, words, msg=wish):
                plan(wish, **values)
        self.assertEqual(levels.cells(["Hide", "Tag"]), {})  # without the game's texts none is known
        with mock.patch.object(levels, "text_of", lambda number: "Hide"):
            self.assertEqual(levels.cells(["hide", "Tag"]), {"hide": ("Skills", "Rank")})

    def test_levels_go_through_the_wizard(self):
        work, did = self.outfitter()
        window = {"class": "TdlgCreatureEdit"}
        boxes = [{"label": "Class1", "part": "eClass1", "value": "Rogue"}, {"label": "Class2", "part": "eClass2", "value": "Assassin"}, {"label": "Class3", "part": "eClass3", "value": " "}]
        asked = []
        tabs = [(1, ["Basic", "Skills", "Feats", "Classes"], 0)]
        plan = levels.Climb([("Fighter", 4, 6), ("Blackguard", 31, 4)], True, {"Hide": 5}, ["Cleave"], "Neutral Evil", {"Strength": 16}, 10, [])
        with mock.patch.object(self.desk, "form", lambda: window, create=True), mock.patch.object(self.desk, "tabs", lambda: tabs, create=True), \
                mock.patch.object(self.drv, "question", lambda: asked and asked.pop() or None), mock.patch.object(self.desk, "fields", lambda *_: boxes, create=True):
            work.climb(plan)
            self.assertEqual(did, [("tab", "Feats"), ("cell", "Cleave", "Assigned", "true"), ("tab", "Skills"), ("cell", "Hide", "Rank", "5"), ("tab", "Statistics"), ("field", "Strength", "16"),
                                   ("field", "Base Hit Points", "10"), ("tab", "Classes"), ("field", "Alignment", "Neutral Evil"), ("field", "Class2 Level", "1"), ("field", "Class2", " "),
                                   ("field", "Class1", "Fighter"), ("field", "Class1 Level", "1"), ("button", "Levelup Wizard"), ("choose", ["Fighter"]), ("button", "Add Class"), ("field", "eClass3Level", "6"),
                                   ("choose", ["Blackguard"]), ("button", "Add Class"), ("field", "eClass4Level", "4"), ("button", "OK")])
            asked[:] = [("Error", "Must have at least 5 ranks\r\nin 'Hide' skill", ["OK"])] * 2
            with self.assertRaisesRegex(ValueError, "refused: Must have at least 5 ranks in 'Hide' skill Nothing was changed"):
                work.climb(plan)
            self.assertEqual(did[-2:], [("button", "OK"), ("button", "Cancel")])

    def society(self):
        """A small world in which people can be made from sentences: some items and creatures, the classes, races, pictures and voices they need"""
        self.class_tables()
        base = "2DA V2.0\n\n label Name ItemClass ModelType EquipableSlots WeaponWield WeaponSize ReqFeat0 ReqFeat1 ReqFeat2 ReqFeat3 ReqFeat4\n"
        kinds = {0: "battleaxe WAxBt 2 0x1C030 **** 3 1", 1: "greatsword WSwGs 2 0x1C010 **** 4 1", 2: "armor AArCl 3 0x00002 **** **** ****", 3: "largeshield AShLw 0 0x00020 7 **** 2", 4: "helmet helm 1 0x00001 **** **** ****",
                 7: "longbow WBwLn 2 0x00010 5 4 1", 8: "dagger WSwDg 2 0x1C030 **** 1 ****", 9: "arrow WAmAr 2 0x00800 **** 1 ****", 10: "cloak cloak 1 0x00040 **** **** ****", 11: "gem it_gem 0 0x00000 **** **** ****",
                 12: "quarterstaff WDbQs 2 0x1C010 **** 4 ****"}
        more = {"baseitems": base + "".join(f"{n} {kinds.get(n, 'x x 0 0 **** **** ****').split()[0]} 1 {' '.join(kinds.get(n, 'x x 0 0 **** **** ****').split()[1:])} **** **** **** ****\n" for n in range(13)),
                "parts_chest": "2DA V2.0\n\n COSTMODIFIER ACBONUS\n0 0 0.00\n1 0 2.00\n2 0 8.00\n",
                "appearance": "2DA V2.0\n\n LABEL STRING_REF NAME MODELTYPE SIZECATEGORY\n0 Dwarf **** a P 3\n1 Elf **** a P 3\n2 Gnome **** a P 2\n3 Halfling **** a P 2\n4 Half_Elf **** a P 3\n5 Half_Orc **** a P 3\n6 Human **** a P 3\n"
                              "7 Goblin **** a F 2\n",
                "phenotype": "2DA V2.0\n\n Label Name\n0 Normal ****\n1 **** ****\n2 Large ****\n", "wingmodel": "2DA V2.0\n\n LABEL MODEL\n0 (None) ****\n1 Demon c_wingsdm\n", "tailmodel": "2DA V2.0\n\n LABEL MODEL\n0 (None) ****\n1 Devil c_tail\n",
                "portraits": "2DA V2.0\n\n BaseResRef Sex\n0 **** 4\n1 hu_m_01_ 0\n2 hu_m_09_ 0\n3 hu_f_20_ 1\n4 dw_m_02_ 0\n", "soundset": "2DA V2.0\n\n LABEL RESREF STRREF GENDER TYPE\n0 none **** **** 0 0\n1 a a 1001 0 3\n2 b b 1002 1 3\n3 c c 1003 0 3\n",
                "spells": "2DA V2.0\n\n Label Name Wiz_Sorc\n0 Cone_of_Acid 5 ****\n"}
        words = {1001: "Human, Male, Guard, Gruff", 1002: "Human, Female, Pleasant", 1003: "Dwarf, Male, Veteran"}
        tables, before = {name: hakbox.Table(text.encode()) for name, text in more.items()}, hakbox.read_table
        classes = before("classes")[0]  # and some that need no training
        classes.rows += [[name, "1", "4", "A2", "FF", "SF", "2", None, player, *["10"] * 6, "0x00", "0x0", "0", None, "0", None, None] for name, player in (("Commoner", "0"), ("Ranger", "1"), ("Cleric", "1"))]
        rows = [("Weapons > Axes > Battleaxe", "nw_waxbt001"), ("Weapons > Bladed > Greatsword", "nw_wswgs001"), ("Weapons > Bladed > Dagger", "nw_wswdg001"), ("Weapons > Double > Quarterstaff", "nw_wdbqs001"), ("Weapons > Ranged > Longbow", "nw_wbwln001"),
                ("Weapons > Ammunition > Arrow", "nw_wamar001"), ("Armor > Shields > Large Shield", "nw_ashlw001"), ("Armor > Helmets > Pot Helmet", "nw_arhe001"), ("Armor > Heavy > Full Plate", "nw_aarcl007"), ("Armor > Medium > Chainmail", "nw_aarcl004"),
                ("Armor > Light > Leather Armor", "nw_aarcl001"), ("Armor > Clothing > Conjurer's Robe", "nw_cloth012"), ("Armor > Clothing > Commoner's Outfit", "nw_cloth022"), ("Armor > Clothing > Commoner's Tunic", "nw_cloth001"),
                ("Armor > Clothing > Wizard's Robe", "nw_cloth005"), ("Armor > Helmets > Golden Circlet", "nw_armhe010"), ("Miscellaneous > Gems > Ruby", "nw_it_gem006")]
        numbers = {"wax": 0, "wsg": 1, "aar": 2, "clo": 2, "ash": 3, "arh": 4, "arm": 4, "wbw": 7, "wam": 9, "it_": 11, "wdb": 12}
        base_of = lambda resref: 8 if "wswdg" in resref else 1 if "wswgs" in resref else numbers[resref.removeprefix("nw_")[:3]]
        self.goods = {resref: as_gff(struct(BaseItem=gff.Int(base_of(resref)), **({"ArmorPart_Torso": gff.Byte({"nw_aarcl007": 2, "nw_aarcl004": 1, "nw_aarcl001": 1}.get(resref, 0))} if base_of(resref) == 2 else {}), PropertiesList=gff.List([]),
                                            LocalizedName=creatures.text(path.split(" > ")[-1]), TemplateResRef=gff.ResRef(resref), Tag=gff.CExoString(resref), ModelPart1=gff.Byte(11)), b"UTI ") for path, resref in rows}
        man = lambda name, look, race, **own: as_gff(struct(**{**dict(FirstName=creatures.text(name), LastName=creatures.text(""), Appearance_Type=gff.Word(look), Race=gff.Byte(race), Gender=gff.Byte(0), Tag=gff.CExoString(name), Comment=gff.CExoString(""),
                Subrace=gff.CExoString(""), LawfulChaotic=gff.Byte(50), GoodEvil=gff.Byte(50), Str=gff.Byte(10), Dex=gff.Byte(10), Con=gff.Byte(10), Int=gff.Byte(10), Wis=gff.Byte(10), Cha=gff.Byte(10), FactionID=gff.Word(1),
                ClassList=gff.List([gff.Struct(2, Class=gff.Int(0), ClassLevel=gff.Short(1))]), FeatList=gff.List([gff.Struct(1, Feat=gff.Word(0))]), SkillList=gff.List([gff.Struct(0, Rank=gff.Byte(0))] * 2),
                Equip_ItemList=gff.List([]), PaletteID=gff.Byte(3), SpecAbilityList=gff.List([])), **own}), b"UTC ")
        everybody = {"nw_commale.utc": man("Commoner", 6, 6), "nw_comfemale.utc": man("Commoner", 6, 6, Gender=gff.Byte(1)), "nw_goblina.utc": man("Goblin", 7, 5)}
        game = {**{f"{name}.uti": data for name, data in self.goods.items()}, **everybody, "nw_maarcl055.uti": as_gff(struct(BaseItem=gff.Int(10), ModelPart1=gff.Byte(3), PropertiesList=gff.List([gff.Struct(0, PropertyName=gff.Word(1))]),
                LocalizedName=creatures.text("Cloak of Protection"), TemplateResRef=gff.ResRef("nw_maarcl055"), Tag=gff.CExoString("x"), **{f"{layer.replace(' ', '')}Color": gff.Byte(0) for layer in colors.WORN}), b"UTI ")}
        text_of = lambda number: words.get(number, "")
        found = lambda name, haks=(): (game[name.lower()], "test") if name.lower() in game else self.fail_with(name)
        cached = [each for module in (smithy, wardrobe, modelbox, people, faces, levels, cloaks, creatures) for each in vars(module).values() if hasattr(each, "cache_clear")]
        for one in (self.color_charts(), mock.patch.object(hakbox, "read_table", lambda name, haks=(): (tables[name.lower()], "test") if name.lower() in tables else before(name.lower(), haks)),
                    mock.patch.object(terrain, "game_files", lambda: game), mock.patch.object(tilebook, "game_files", lambda: game), *(mock.patch.object(module, "found_file", found) for module in (creatures, people, wardrobe, cloaks)),
                    *(mock.patch.object(module, "text_of", text_of) for module in (faces, palette)), mock.patch.object(people, "heads_there", lambda body, haks=(): frozenset(range(1, 200)))):
            one.start()
            self.addCleanup(one.stop)
        for each in cached:
            each.cache_clear()
            self.addCleanup(each.cache_clear)
        self.game = game
        self.rows = [{"path": path.split(" > "), "resref": resref, "tab": "Standard"} for path, resref in rows]
        self.beings = [{"path": ["NPCs", "Commoners", "Commoner"], "resref": "nw_commale", "tab": "Standard"}, {"path": ["Monsters", "Humanoids", "Goblin"], "resref": "nw_goblina", "tab": "Standard"}]
        return lambda sentence, files=None, **more: people.understood(sentence, self.rows, self.beings, files or {}, **more)

    @staticmethod
    def fail_with(name):
        raise ValueError(f"There is no {name}")

    def test_people_go_by_their_sentence(self):
        who = self.society()
        one = who("make a red skinned human subrace tiefling blackguard in black armor with a purplish red glowing battleaxe")
        self.assertEqual((one.title, one.base, one.wears, one.unused, one.ready), ("Tiefling Blackguard", "nw_commale", ["black Full Plate", "purplish red glowing battleaxe"], [], False))
        self.assertLessEqual({"Race": "Human", "Subrace": "Tiefling", "Skin": "red", "Tail": "Devil", "Gender": "Male", "Classes": "Fighter 6, Blackguard 4"}.items(), one.values.items())
        self.assertTrue(one.values["Comment"].endswith("purplish red glowing battleaxe"))
        marta = who("Old Marta: a fat innkeeper, gray hair, in a brown dress")
        self.assertEqual(who("Old Marta: an innkeeper").values["Hair"], "gray")  # her name tells her age
        for said, name in (("Tom the miller, fat, gray beard, brown clothes", "Tom the Miller"), ("Make Tom, a fat miller with a gray beard", "Tom"), ("Captain Vesper, an elven ranger", "Captain Vesper"),
                           ("Guard, a tall one", None), ("Two Wolves, the big ones", None), ("The miller, the fat one", None), ("Old Miller, a fat one", None)):
            self.assertEqual((people.name_first(said) or [None])[0], name, said)
        tom = who("Tom the miller, fat, gray beard, brown clothes")
        self.assertLessEqual({"First Name": "Tom the Miller", "Phenotype": "Large", "Hair": "gray", "Classes": "Commoner 1"}.items(), tom.values.items())
        self.assertNotIn("tom", tom.unused)
        self.assertEqual((marta.code, marta.base, marta.wears), ("old_marta", "nw_comfemale", ["brown Conjurer's Robe"]))
        self.assertLessEqual({"First Name": "Old Marta", "Phenotype": "Large", "Hair": "gray", "Gender": "Female", "Classes": "Commoner 1", "Faction": "Commoner"}.items(), marta.values.items())
        guards = who("two dwarf guards with red beards, level 5, in chainmail and red cloaks with gold trim")
        self.assertEqual((guards.title, guards.many, guards.values["Classes"], guards.values["Faction"], guards.wears[:2]), ("Dwarf Guard", 2, "Fighter 5", "Defender", ["chainmail", "red cloak with gold trim"]))
        listed = who("Name: Grim, Race: Dwarf, Class: Fighter 5, Hair: long, black, Armor: black full plate, Weapon: greatsword, Cloak: none")
        self.assertEqual((listed.title, listed.values["Race"], listed.values["Hair"], listed.wears), ("Grim", "Dwarf", "black", ["black full plate", "greatsword"]))
        goblin = who("a goblin with a red glowing dagger")
        self.assertEqual((goblin.base, goblin.wears, goblin.values.get("Race")), ("nw_goblina", ["red glowing dagger"], None))
        both = who("a warrior with a greatsword and a large shield")
        self.assertEqual((both.wears, both.told), (["chainmail", "greatsword"], ["no large shield: the greatsword takes both hands"]))
        self.assertEqual(who("an archer")[5:7], (1, []))
        self.assertEqual(who("an archer").wears, ["leather armor", "longbow", "Arrow"])
        self.assertEqual(who("a halfling with a ruby and a beard").unused, ["ruby"])  # nobody can wear a gem
        self.assertEqual(who("a black half-dragon fighter").values["Template"], "Half-Dragon, Black")
        self.assertEqual(who('a knight with a dagger called "Doom"').wears[-1], "Doom: dagger")
        self.assertEqual([(one.title, one.code, one.many) for one in (who("two dwarf guards with red beards", {}, given=name) for name in ("Dwarf Guards", "James"))], [("Dwarf Guard", "dwarf_guard", 2), ("James", "james", 2)])

    def test_who_has_no_trade_is_called_what_was_said(self):
        who = self.society()
        for sentence, title, many in (("a bride in a white dress", "Bride", 1), ("a groom", "Groom", 1), ("six wedding guests", "Wedding Guest", 6), ("a ghost", "Ghost", 1), ("the spirit of a drowned sailor", "Ghost Sailor", 1), ("a ghostly woman", "Ghost Woman", 1),
                                      ("three ghosts of pupils", "Ghost Pupil", 3), ("a lighthouse keeper", "Lighthouse Keeper", 1), ("a mermaid", "Mermaid", 1), ("a lazy usher", "Lazy Usher", 1), ("a wise old dockmaster in dark robes", "Old Wise Dockmaster", 1), ("a wise old advisor in dark robes", "Advisor", 1), ("a wise old man", "Old Wise Man", 1), ("a stranger", "Stranger", 1), ("the ghost of the miller: a pale man", "Ghost of the Miller", 1)):
            one = who(sentence)
            self.assertEqual((one.title, one.many), (title, many), sentence)
        self.assertEqual((who("a bride").values["Gender"], who("a groom").values["Gender"], who("a ghost").values["Skin"]), ("Female", "Male", "pale blue"))
        self.assertIn("'mermaid' is only its name", who("a mermaid").told[-1])  # so nobody believes that she has a tail
        for words in ("a bride", "a ghost", "wedding guests", "a lighthouse keeper"):
            self.assertTrue(people.is_somebody(words, self.rows, self.beings, {}), words)

    def test_a_king_gets_his_crown(self):
        who = self.society()
        for sentence in ("a tall king with a golden crown", "a king with a crown on his head", "a king who wears a crown"):
            king = who(sentence)
            self.assertIn("golden circlet", king.wears, sentence)
            self.assertNotIn("crown", " ".join(king.unused), sentence)

    def test_a_name_after_a_title(self):
        who = self.society()
        for sentence, title, unused in (("King Harald III in chainmail", "King Harald III", []), ("Guard Captain Rolf with a dagger", "Captain Rolf", []), ("a Guard in chainmail", "Guard", []), ("Sir Edmund of Thorn in full plate", "Sir Edmund of Thorn", [])):
            one = who(sentence)
            self.assertEqual((one.title, one.unused), (title, unused), sentence)
        for words, is_one in (("King Aldric", True), ("Jester Pip with a dagger", True), ("king aldric", False), ("Stone Statue", False), ("Wolf Cloak", False)):
            self.assertEqual(people.is_somebody(words, self.rows, self.beings, {}), is_one, words)

    def test_people_are_changed_by_their_name(self):
        who = self.society()
        files = {"old_marta.utc": as_gff(struct(FirstName=creatures.text("Old Marta"), LastName=creatures.text(""), Appearance_Type=gff.Word(6), Race=gff.Byte(6), Gender=gff.Byte(1), Comment=gff.CExoString("make_person: an old cook"), Equip_ItemList=gff.List([])), b"UTC ")}
        more = who("long red hair and a blue dress", files, given="Old Marta")
        self.assertEqual((more.code, more.base, more.wears, more.values["Hair"], more.values["Comment"]), ("old_marta", "", ["blue Conjurer's Robe"], "red", "make_person: an old cook | long red hair and a blue dress"))
        self.assertFalse(more.values.keys() & {"First Name", "Classes", "Portrait", "Faction", "Race", "Gender"})  # nobody spoke of these
        cloak = who("cloak: dark blue", files, given="old marta")
        self.assertEqual((cloak.wears, cloak.values.keys(), cloak.unused), (["dark blue cloak"], {"Comment"}, []))
        self.assertEqual(who("no cloak, no weapon", files, given="Old Marta").wears, ["no cloak", "no weapon"])
        self.assertEqual(who("Old Marta: level 5", files).values["Classes"], "5")
        for again in ("Old Marta", "old_marta", "an old cook"):
            self.assertEqual(who(again, files)[:4] + (who(again, files).ready,), ("old_marta", "Old Marta", "", {}, True), again)
        self.assertEqual(who("another old cook", files).title, "Cook")
        self.assertEqual(who("called Martha, with gray hair", files, given="Old Marta").values["First Name"], "Martha")
        self.assertEqual(people.lines_of("Name: Grim\nRace: Dwarf\n- Armor: black"), ["Name: Grim, Race: Dwarf, Armor: black"])
        self.assertEqual(people.lines_of("Grim: a smith\n2. Marta: a cook; a guard"), ["Grim: a smith", "Marta: a cook", "a guard"])

    def test_creatures_are_written(self):
        who = self.society()
        one, there = who("Vex: a fat human fighter woman with red skin and blue hair, demon wings, chaotic evil, hostile"), {}
        items = lambda name: module_check.load_gff(self.goods[name])[0]
        climb = levels.plan("Fighter 3", module_check.load_gff(self.game["nw_comfemale.utc"])[0], (), {"Alignment": "Chaotic Evil"})
        fields, kind = module_check.load_gff(self.game["nw_comfemale.utc"])
        values = {k: v for k, v in one.values.items() if k not in ("Classes", "Alignment")} | {"Portrait": "hu_f_20_", "Sound Set": "Human, Female, Pleasant", "Tail": "Devil"}
        data, left = creatures.written(fields, kind, "vex", values, climb, {"chest": "nw_aarcl007", "right hand": "nw_waxbt001", "head": None}, items, there)
        made = module_check.load_gff(data)[0]
        self.assertEqual(left, {})
        self.assertEqual([int(made[k]) for k in ("Appearance_Type", "Race", "Gender", "Phenotype", "Wings_New", "Tail_New", "FactionID", "PortraitId", "SoundSetFile", "LawfulChaotic", "GoodEvil")], [6, 6, 1, 2, 1, 1, 1, 3, 2, 0, 0])
        self.assertEqual((str(made["Tag"]), str(made["TemplateResRef"]), people.called(made)), ("VEX", "vex", "Vex"))
        self.assertEqual((int(made["Color_Skin"]), int(made["Appearance_Head"])), (colors.number("Skin", "red"), one.values["Head"]))
        self.assertEqual({i.struct_id: str(i["EquippedRes"]) for i in made["Equip_ItemList"]}, {2: "nw_aarcl007", 16: "nw_waxbt001"})
        self.assertLessEqual({2, 1}, {int(f["Feat"]) for f in made["FeatList"]})  # for its heavy armor and its axe
        self.assertEqual([(int(c["Class"]), int(c["ClassLevel"])) for c in made["ClassList"]], [(0, 1)])  # the Levelup Wizard goes on from there
        _, left = creatures.written(module_check.load_gff(self.game["nw_commale.utc"])[0], kind, "lord", {"Template": "Vampire", "Alignment": "Neutral Evil"}, None, {}, items, there)
        self.assertEqual(left, {"Template": "Vampire", "Alignment": "Neutral Evil"})
        for values, words in (({"Faction": "Pirates"}, "no faction 'Pirates'"), ({"Race": "Ent"}, "no race 'Ent'"), ({"Portrait": "xy"}, "no portrait 'xy'"), ({"Sound Set": "Human, Male, Cook"}, "no voice .*Similar: Human, Male, Guard, Gruff"),
                              ({"Alignment": "odd"}, "no alignment 'odd'"), ({"Appearance": "Kraken"}, "no 'kraken'")):
            with self.assertRaisesRegex(ValueError, words):
                creatures.written(module_check.load_gff(self.game["nw_commale.utc"])[0], kind, "x", values, None, {}, items, there)

    def test_cloaks_of_every_color(self):
        self.society()
        look = lambda words: (one := cloaks.understood(words)) and (one.look, one.main, one.trim, one.title)
        self.assertEqual(look("a black hooded cloak with silver trim"), (5, "black", "silver", "Black Hooded Cloak with Silver Trim"))
        self.assertEqual(look("cloak: green with gold trim"), (6, "green", "gold", "Green Cloak with Gold Trim"))
        self.assertEqual(look("cloak of stars")[0], 15)
        self.assertEqual([look(w) for w in ("cloak of protection", "full plate")], [None] * 2)
        again = cloaks.changed("Red Cloak", cloaks.understood("cloak: dark blue with gold trim"), 1)  # the plain cut has no trim, another one has
        self.assertEqual((again.title, again.look, cloaks.changed(again.title, cloaks.understood("cloak: dark blue with gold trim"), 6)), ("Dark Blue Cloak with Gold Trim", 6, again))
        kept = cloaks.changed("Red Cloak", cloaks.understood("cloak: green"), 3)  # somebody chose another cut by hand
        self.assertEqual((kept.title, kept.look, kept.dyes["Cloth 1"], kept.dyes["Leather 1"]), ("Green Cloak", 3, "green", "green"))
        new = lambda name, words: cloaks.changed(name, cloaks.understood(words)).title
        self.assertEqual([new("Black Hooded Cloak with Silver Trim", w) for w in ("cloak: dark blue", "gold trim cloak")], ["Dark Blue Hooded Cloak with Silver Trim", "Black Hooded Cloak with Gold Trim"])
        self.assertEqual(new("Cloak of Stars", "cloak: purple"), "Purple Cloak of Stars")
        made = module_check.load_gff(cloaks.item(cloaks.understood("dark red hooded cloak"), "dark_red_cloak"))[0]
        self.assertEqual((int(made["ModelPart1"]), len(made["PropertiesList"]), int(made["Cloth2Color"]), str(made["TemplateResRef"])), (5, 0, colors.number("Cloth 2", "dark red"), "dark_red_cloak"))

    def test_people_are_brought_in_and_finished(self):
        who = self.society()
        files, steps, trouble = dict(self.game), [], []
        work = jobs.Jobs(self.drv, None, None)
        put = lambda more=None: steps.append(("in", sorted(files_of := {**{f"{c}.uti": d for c, d in work.made.items()}, **(more or {})}))) or files.update(files_of) or work.made.clear()
        fill = lambda left, climb=None, look=False: steps.append(("fill", sorted(left), climb and [(name, n) for name, _, n in climb.levels])) or trouble and self.fail_with("way") or ["ok"]
        for name, new in (("haks", lambda: ()), ("files", lambda: {n: d for n, d in files.items() if n not in self.game} | {f"{c}.uti": d for c, d in work.made.items()}), ("bring_in", put), ("fill", fill), ("any_area", lambda: None),
                          ("saved", lambda: steps.append("saved")), ("as_wanted", lambda *_: None), ("choose_blueprint", lambda kind, code, then=None: steps.append((then, code)))):
            setattr(work, name, new)
        work.blueprints = lambda kind: self.rows + [{"path": ["Special", people.called({"FirstName": module_check.load_gff(d)[0]["LocalizedName"]})], "resref": n[:-4], "tab": "Custom"} for n, d in work.files().items() if n.endswith(".uti")]
        guard = who("a guard in black full plate, a battleaxe and a red cloak")
        with mock.patch.object(self.drv.check, "files", lambda: files):
            work.people([(guard.code, guard.values, guard.base, guard.wears)])
            self.assertEqual(steps, [("in", ["black_full_plate.uti", "guard.utc", "red_cloak.uti"]), ("Edit", "guard"), ("fill", [], [("Fighter", 3)]), "saved"])
            made = module_check.load_gff(files["guard.utc"])[0]
            self.assertEqual({i.struct_id: str(i["EquippedRes"]) for i in made["Equip_ItemList"]}, {2: "black_full_plate", 16: "nw_waxbt001", 64: "red_cloak"})
            with self.assertRaisesRegex(ValueError, "guard is there already"):
                work.people([("guard", guard.values, guard.base, [])])
            steps.clear()
            work.people([("guard", {"Hair": "red"}, "", ["cloak: blue"])])  # its cloak is a new one, for others may wear the red one
            self.assertEqual(steps[0], ("in", ["blue_cloak.uti", "guard.utc"]))
            trouble.append(True)
            was = files["guard.utc"]
            with self.assertRaisesRegex(ValueError, "There is no way. Still as before: guard. Not finished, but in the palette: cook. make_person"):
                cook = who("a cook")
                work.people([("guard", {"Hair": "blue"}, "", []), (cook.code, cook.values, cook.base, cook.wears)])
            self.assertEqual(files["guard.utc"], was)
            trouble.clear()
            steps.clear()
            self.assertEqual(work.people([("guard", {"Hair": "red", "Comment": "again"}, "", ["cloak: blue"])]), [(None, None)])  # it is like that already
            self.assertEqual(steps, [("in", []), "saved"])

    def test_a_job_looks_after_each_step_whether_the_toolset_says_something(self):
        work, did = jobs.Jobs(self.drv, None, None), []
        with mock.patch.object(self.drv, "question", lambda: did.append("looked")), mock.patch.object(self.drv, "rest", lambda seconds: None), \
                mock.patch.object(self.drv, "act", lambda name, data: did.append((name, *data.values()))):
            work.do("tab", tab="Classes")
            self.assertEqual(did, [("tab", "Classes"), "looked"])  # a fault of its own is closed there: see test_pitfalls.py
        with mock.patch.object(self.drv, "question", lambda: ("Confirm", "Remove Millbrook?", ["Yes", "No"])), self.assertRaisesRegex(RuntimeError, "Not finished.*Remove Millbrook"):
            work.waiting()

    def field(self, *things):
        """40 x 20 m of flat ground with (x, y, turn, its ground) on it"""
        area = walk.Walk.__new__(walk.Walk)
        area.width, area.height, area.things, area.people, area.stands = 4, 2, list(things), [], lambda x, y: True
        return area

    def test_people_stand_beside_each_other(self):
        work, person = jobs.Jobs(self.drv, None, None), (-0.5, -0.5, 0.5, 0.5)
        stands = lambda many, x=None, y=None, next_to="", room=0.6: [spot[:2] for spot in work.spots_for([(Where("a", x, y, next_to), many, room, True)])[0]]
        work.ground = lambda area: self.field()
        self.assertEqual(stands(5, 10, 5), [(10, 5), (11.6, 5), (13.2, 5), (14.8, 5), (10, 6.6)])
        self.assertEqual(stands(2, 38, 18), [(38, 18), (36.4, 18)])  # away from the border
        self.assertEqual(stands(1), [(20, 10)])
        self.assertEqual(stands(2, 30, 10, room=0.8), [(30, 10), (28, 10)])  # larger things need more room
        work.ground = lambda area: self.field((11.5, 5, 0, person), (20, 10, 0, person))
        self.assertEqual(stands(3, 10, 5), [(10, 5), (13.2, 5), (14.8, 5)])  # somebody is there already
        self.assertTrue(1.5 < walk.math.dist(stands(1)[0], (20, 10)) < 3.5)  # beside, with air around
        self.assertEqual(stands(1, 20, 10), [(20, 10)])  # told so
        (somebody := self.field((20, 10, 0, person))).people.append((20, 10))
        work.ground = lambda area: somebody
        self.assertEqual(stands(1, 20, 10), [(21.6, 10)])  # but nobody stands in somebody else
        work.ground = lambda area: self.field((11.5, 5, 0, person), (20, 10, 0, person))
        rock = self.field()
        rock.stands = lambda x, y: x < 8 or x > 34 and y < 4  # a wall is in the middle, and the smaller room is no better
        work.ground = lambda area: rock
        self.assertTrue(all(x < 8 for x, _ in stands(6)) and len(set(stands(6))) == 6, stands(6))
        work.ground = lambda area: self.field((11.5, 5, 0, person), (20, 10, 0, person))
        work.all_in = lambda area: [("Guard", (11.5, 5, 0, person)), ("Guard", (20, 10, 0, person)), ("Well", (30, 15, 0, person))]
        table, chairs = (Where("a", 5, 15), 1, 0.6, False), (Where("a", next_to=(0, "table"), around=True), 2, 0.4, False)
        spots = work.spots_for([table, chairs, (Where("a", 5, 15), 1, 0.6, True), (None, 1, 0.6, True), (Where("a", next_to=(3, "well")), 1, 0.6, True), (Where("a", next_to="door", facing="south"), 1, 0.6, True)])
        self.assertEqual([spot[2] for row in spots for spot in row], [None, (5, 15), (5, 15), None, None])  # the chairs look at the table
        spots = [[spot[:2] for spot in row] for row in spots]
        self.assertEqual(spots[0], [(5, 15)])
        self.assertTrue(all(0.9 < walk.math.dist(spot, (5, 15)) < 2.5 for spot in spots[1]) and len(set(spots[1])) == 2, spots)
        self.assertEqual([len(s) for s in spots], [1, 2, 1, 0, 1, 0])
        self.assertTrue(min(walk.math.dist(spots[2][0], other) for other in spots[0] + spots[1]) > 0.9)  # the same spot again: beside it
        self.assertAlmostEqual(walk.math.dist(spots[4][0], (30, 15)), 1.5)  # what the line before did not place is there already
        self.assertIn("Not placed: Nothing in a is called 'door'", work.notes[0])
        work.notes = []
        x, y = stands(1, next_to="guard")[0]
        self.assertAlmostEqual(walk.math.dist((x, y), (20, 10)), 1.5)  # the newest of them
        self.assertIn("2 are called 'guard'. The one at (20, 10) m was taken", work.notes[0])

    def test_what_stands_there_is_not_built_over(self):
        text = b"""node dummy box_pwk
  position 5 5 0
endnode
node trimesh box_wg
  position 1 0 0
  orientation 0 0 1 1.570796
  verts 4
    -2 -0.5 0
    2 -0.5 0
    2 0.5 0
    -2 0.5 0
  faces 2
    0 1 2  1  0 0 0  7
    0 2 3  1  0 0 0  7
endnode
"""
        tables = {"placeables.2da": b"2DA V2.0\n\n   Label ModelName\n0  Box   BOX\n1  Rug   RUG\n", "appearance.2da": b"2DA V2.0\n\n   LABEL CREPERSPACE\n0  Man   0.5\n1  Giant 2\n"}
        walk.footprint.cache_clear()
        self.addCleanup(walk.footprint.cache_clear)
        def found(name, haks=()):
            if name not in (files := {"box.pwk": text, **tables}):
                raise ValueError(name)
            return files[name], "here"
        with mock.patch.object(walk, "found_file", found), mock.patch.object(walk.hakbox, "found_file", found):
            self.assertEqual([round(v, 3) for v in walk.footprint("box")], [0.5, -2, 1.5, 2])  # turned by a quarter, and one meter aside
            grounds = [walk.ground_of(kind, entry) for kind, entry in (("placeable", {"Appearance": 1}), ("creature", {"Appearance_Type": 1}), ("creature", {"Appearance_Type": 77}), ("door", {}), ("waypoint", {}))]
            self.assertEqual(grounds, [None, (-2, -2, 2, 2), (-0.5, -0.5, 0.5, 0.5), (-1, -1, 1, 1), None])
            git = as_gff(struct(**{"Placeable List": gff.List([gff.Struct(9, Appearance=gff.Dword(n), X=gff.Float(5), Y=gff.Float(5), Bearing=gff.Float(0)) for n in (0, 1)]),
                                   "Creature List": gff.List([gff.Struct(4, Appearance_Type=gff.Word(0), XPosition=gff.Float(9), YPosition=gff.Float(5))])}), b"GIT ")
            are = as_gff(struct(Width=gff.Int(2), Height=gff.Int(1), Tile_List=gff.List([gff.Struct(1, Tile_ID=gff.Int(0), Tile_Orientation=gff.Int(0))] * 2)), b"ARE ")
            area = walk.Walk(are, Tileset(b"[GENERAL]\nName=X\n"), (), git)
            self.assertEqual([(x, y, turn) for x, y, turn, _ in area.things], [(9, 5, 0), (5, 5, 0)])
            self.assertEqual([area.free(*spot) for spot in ((5, 5), (6, 5), (6, 7.3), (6, 7.7), (9.9, 5), (10.2, 5), (0.5, 5))], [False, False, False, True, False, True, False])
        self.assertAlmostEqual(walk.away((0, 0, walk.math.pi / 2, (-2, -0.5, 2, 0.5)), 1.5, 0), 1)  # it lies along y now
        self.assertEqual(walk.away((0, 0, 0, (-2, -2, 2, 2)), 1, 1), 0)
        chest = (5, 5, 0, (-0.5, -0.5, 0.5, 0.5))
        self.assertEqual(self.field(chest).beside(chest), [(6.5, 5)])  # towards the middle
        guard = (6.5, 5, 0, (-0.5, -0.5, 0.5, 0.5))
        (x, y), = self.field(chest, guard).beside(chest)
        self.assertTrue(1.1 < walk.math.dist((x, y), (6.5, 5)) and walk.math.dist((x, y), (5, 5)) < 2.3, (x, y))
        crowd = [(a, b, 0, (-1, -1, 1, 1)) for a in range(0, 41, 2) for b in range(0, 21, 2)]
        self.assertEqual(self.field(chest, *crowd).beside(chest), [(6.5, 5)])  # nowhere is any room
        self.assertEqual(self.field(chest).beside(chest, room=1.1), [(7, 5)])  # something big
        nine = self.field(chest).beside(chest, many=9)
        self.assertTrue(len(nine) == 9 and min(walk.math.dist(a, b) for a in nine for b in nine if a != b) > 1.3 and max(walk.math.dist(spot, (5, 5)) for spot in nine) < 5, nine)
        self.assertTrue(walk.math.dist(nine[0], nine[1]) < 2)  # close together
        self.assertEqual(set(self.field(chest).beside(chest, 0.4, 4, close=False)), {(6.5, 5), (5, 6.5), (5, 3.5), (3.5, 5)})  # chairs around it
        work = jobs.Jobs(self.drv, None, None)
        work.ground = lambda area: self.field(chest, guard)
        self.assertEqual(work.next_to("a", whereto.THERE, 6.5, 5), (8, 5))  # beside the guard, who is there
        self.assertEqual(work.next_to("a", whereto.THERE, 30, 10), (28.5, 10))  # nobody is: beside that spot

    def test_a_priest_may_have_the_spells_he_was_given(self):
        """The toolset asks about them at each OK, also if no level was added now: a whole wedding stood still at that question"""
        too_high = ("Warning", "This creature has spells assigned to it that are too high for its current Cleric level. Do you wish to proceed?", ["Yes", "No"])
        for window, asks, ends in (("TdlgCreatureEdit", [too_high, too_high], ["OK", "Yes", "Yes"]), ("TdlgCreatureEdit", [("", "Delete all?", ["Yes", "No"])], None), ("TdlgPlaceableEdit", [too_high], None)):
            work, did, waits = jobs.Jobs(self.drv, None, None), [], []

            def do(name, **data):
                did.append(data["text"])
                waits[:] = asks if data["text"] == "OK" else waits[1:]
            work.do = do
            work.desk = types.SimpleNamespace(form=lambda: {"class": window}, until=lambda *a: True, tabs=lambda: [], fields=lambda *a: [])
            with mock.patch.object(self.drv, "question", lambda: waits[0] if waits else None):
                if ends:
                    work.fill({})
                    self.assertEqual(did, ends)
                else:
                    with self.assertRaisesRegex(RuntimeError, "Not finished"):
                        work.fill({})

    def test_no_doorway_is_left(self):
        work = jobs.Jobs(self.drv, None, None)
        files = {"a.are": b"", "a.git": as_gff(struct(**{"Door List": gff.List([gff.Struct(8, Tag=gff.CExoString("GATE"))])}), b"GIT ")}
        with mock.patch.object(self.drv.check, "files", lambda: files), mock.patch.object(self.drv.check, "fields", lambda name, key: module_check.load_gff(files[name])[0].get(key, [])):
            with self.assertRaisesRegex(ValueError, r"no door or trigger with the tag DOOR_1 .*There are: GATE\. Nothing was linked\. new_area\(inside_of=...\)"):
                work.passage("a", "DOOR_1")
            for slots, why in (([dict(x=5, y=5, door="GATE")], "Each of the 1 doorways has its door already"), ([], "has no doorway"), ([dict(x=5, y=5, door="")], r"Free ones: \[\(5, 5\)\]")):
                with mock.patch.multiple(jobs, door_slots=lambda *a: slots, doors_near=lambda *a: slots), mock.patch.object(work, "tileset", lambda area: None), self.assertRaisesRegex(ValueError, why):
                    work.free_slot("a", 90, 90)

    def test_placed_copies_follow_their_blueprint(self):
        work, did = jobs.Jobs(self.drv, None, None), []
        one = lambda **own: gff.Struct(4, **{**dict(TemplateResRef=gff.ResRef("guard"), Tag=gff.CExoString("GUARD"), Color_Hair=gff.Byte(1), Equip_ItemList=gff.List([gff.Struct(2, EquippedRes=gff.ResRef("plate"))]), XPosition=gff.Float(1)), **own})
        area = lambda *there: {"a.git": as_gff(struct(**{"Creature List": gff.List(list(there))}), b"GIT ")}
        old = dict(TemplateResRef="guard", Tag="GUARD", Color_Hair=1, Comment="x", Equip_ItemList=[one()["Equip_ItemList"][0]])
        asked = [("", "Finished updating instances", ["OK"]), ("", "Do you wish to see a list of instances", ["Yes", "No"]), ("", "Update all instances in all areas?", ["Yes", "No", "Cancel"])]
        work.do, work.saved, work.waiting = lambda name, **data: did.append(data["text"]) or asked.pop(), lambda: did.append("saved"), lambda: None
        work.choose_blueprint, work.any_area = lambda kind, code, then=None: did.append((then, code)), lambda: None
        with mock.patch.object(self.drv, "question", lambda: asked[-1] if asked else None):
            with mock.patch.object(self.drv.check, "files", lambda: area(one(), one(XPosition=gff.Float(9)))):
                self.assertEqual(work.renew({"guard": old}), ["2 placed copies of guard changed, too"])
            self.assertEqual(did, [("Update Instances", "guard"), "Yes", "No", "OK", "saved"])
            did.clear()
            files = {**area(one(), one(Tag=gff.CExoString("GUARD_2"), ScriptHeartbeat=gff.ResRef("au_life"), Color_Hair=gff.Byte(7), XPosition=gff.Float(9))), "guard.utc": as_gff(struct(TemplateResRef=gff.ResRef("guard"), Tag=gff.CExoString("GUARD"),
                     Color_Hair=gff.Byte(5), ScriptHeartbeat=gff.ResRef("nw_c2_default1"), Conversation=gff.ResRef("new_talk")), b"UTC ")}
            came = []
            work.plan, work.brought = lambda: plans.Plan(files, (), None), came.append
            with mock.patch.object(self.drv.check, "files", lambda: files):  # who sits or serves keeps that, and gets the rest: the new words, too
                self.assertEqual(work.renew({"guard": {**old, "ScriptHeartbeat": "nw_c2_default1"}}), ["2 placed copies of guard changed, too", "But GUARD_2 of its own keeps Color_Hair: set_properties changes that"])
            there = module_check.load_gff(came[0].drv.check.kept["a.git"])[0]["Creature List"]
            self.assertEqual([(str(one["Tag"]), int(one["Color_Hair"]), str(one["Conversation"]), str(one.get("ScriptHeartbeat")), float(one["XPosition"])) for one in there],
                             [("GUARD", 5, "new_talk", "None", 1.0), ("GUARD_2", 7, "new_talk", "au_life", 9.0)])
            with mock.patch.object(self.drv.check, "files", lambda: area()):
                self.assertEqual(work.renew({"guard": old}), [])
        self.assertEqual(did, [])

    def test_a_person_from_one_sentence(self):
        self.society()
        files, calls, stand = {"inn.git": as_gff(struct(), b"GIT ")}, [], []
        figure = Image.new("RGB", (100, 200))

        class Work(jobs.Jobs):
            def people(work, wanted, look=True, more=None):
                calls.append(("people", [(code, base, wears) for code, _, base, wears in wanted], sorted(work.made)))
                files.update(more or {})
                for code, values, base, _ in wanted:
                    fields, kind = module_check.load_gff(files.get(f"{code}.utc") or self.game[f"{base}.utc"])
                    files[f"{code}.utc"] = creatures.written(fields, kind, code, {k: v for k, v in values.items() if k in ("First Name", "Tag", "Comment", "Hair", "Conversation")}, None, {}, None, files)[0]
                return [([], figure) for _ in wanted]
            room_of = lambda work, kind, what: 0.6

            def spots_for(work, wishes):
                out = []
                for n, (where, many, *_) in enumerate(wishes):
                    at = (where.x or 5) + 1.6 * (where.next_to == whereto.THERE) + sum(len(s) for s, w in zip(out, wishes) if w[0] == where) if where and not isinstance(where.next_to, tuple) else out[where.next_to[0]][-1][0] + 1 if where else 0
                    out.append([(at + k, 0, None) for k in range(many)])
                return out
            shown, area, all_in = lambda work, area: "The Old Inn", lambda work, name: name, lambda work, area: [("Oven", (0, 0, 0, (0, 0, 1, 1)))]

            def place(work, area, things):
                work.somebody = [t for t in things if t["what"] not in ("marta", "guard", "dwarf", "goblin", "cook", "king", "knight")]  # whom the palette doesn't have
                things = [t for t in things if t not in work.somebody]
                if not things:
                    return []
                calls.append(("place", area, [(t["what"], t["x"], *([t["tag"]] if t.get("tag") else ())) for t in things]))
                stand.extend(gff.Struct(4, TemplateResRef=gff.ResRef(t["what"]), XPosition=gff.Float(t["x"]), YPosition=gff.Float(t["y"])) for t in things)
                files["inn.git"], work.last_at = as_gff(struct(**{"Creature List": gff.List(stand)}), b"GIT "), (things[-1]["x"], things[-1]["y"])
                return [f"OK: creature {t['what']} at ({t['x']:g}, {t['y']:g}) m" for t in things]
            renew = lambda work, before: calls.append(("renew", sorted(before))) or ["1 placed copy of marta changed, too"]
        with mock.patch.object(aurora_mcp, "session", mock.Mock(front_area=lambda: "inn")), mock.patch.object(self.drv, "areas", lambda: ["inn"]), mock.patch.object(aurora_mcp, "LAST", []), \
                mock.patch.object(palette, "rows", lambda kind, *_: self.rows if kind == "item" else self.beings), mock.patch.object(aurora_mcp, "own_files", lambda: dict(files)), \
                mock.patch.object(aurora_mcp, "module_haks", lambda: []), mock.patch.object(aurora_mcp, "jobs", lambda: Work(self.drv, None, None)), mock.patch.object(aurora_mcp, "now", lambda: None), \
                mock.patch.object(aurora_mcp, "armed", lambda wears, hak, later: (list(wears), ["Made 'Red Axe'."] if wears else [], [])):
            failed, text, pictures = self.call("make_person", who="Marta: a cook in green\ntwo guards in chainmail with battleaxes", area="inn", x=1, y=0)
            self.assertFalse(failed, text)
            self.assertEqual(calls[0][1], [("marta", "nw_comfemale", ["green Conjurer's Robe"]), ("guard", "nw_commale", ["chainmail", "battleaxe"])])
            self.assertEqual(calls[1], ("place", "inn", [("marta", 1), ("guard", 2), ("guard", 3)]))
            for words in ("Made 'Marta', blueprint marta: Human woman, Fighter 1", "Made 'Guard', blueprint guard", "Placed in inn and saved, nothing more to do: OK: creature marta at (1, 0) m; OK: 2 x creature guard at (2, 0), (3, 0) m.",
                          "Made 'Red Axe'."):
                self.assertIn(words, text)
            self.assertEqual(pictures, 1)  # all of them beside each other
            calls.clear()
            _, text, _ = self.call("make_person", who="red hair", name="Marta")
            self.assertEqual((calls[0][1], calls[1]), ([("marta", "", [])], ("renew", ["marta"])))
            self.assertIn("Changed 'Marta'", text)
            self.assertIn("1 placed copy of marta changed, too", text)
            calls.clear()
            _, text, _ = self.call("make_person", who="Marta next to the oven")
            self.assertEqual(calls, [("place", "inn", [("marta", 5)])])
            self.assertIn("There already: 'Marta'", text)
            calls.clear()
            _, text, _ = self.call("make_person", who="Marta: a cook in green", area="inn", x=1, y=0)  # the same once more, or a change with its place: no second one on top of her
            self.assertEqual([name for name, *_ in calls], ["people", "renew"])
            self.assertIn("Marta: 2 in inn already, at (1, 0), (5, 0) m.", text)
            calls.clear()
            _, text, _ = self.call("make_person", who="a dwarf next to her\na goblin at 20, 30 in the old inn")
            self.assertEqual(calls[1:], [("place", "inn", [("dwarf", 6.6), ("goblin", 20)])])
            calls.clear()
            for words, said in (({"who": " "}, "Who shall it be"), ({"who": "a cook", "x": 3}, "Give both x and y"), ({"who": "Marta: a hat\nZoe: a cook\nZoe: a monk"}, "Two lines are about 'Zoe'")):
                failed, text, _ = self.call("make_person", **words)
                self.assertEqual((failed, said in text), (True, True), text)
            with mock.patch.object(aurora_mcp, "session", None):
                self.assertIn("In which area?", self.call("make_person", who="a cook", next_to="Oven")[1])
            self.assertEqual(calls, [])
            # what somebody says becomes the conversation of that one
            _, text, _ = self.call("make_person", who="a cook who says 'A coin, a bed or a chair?' next to the oven")
            self.assertEqual((calls and calls[0][1][0][0], calls[1:]), ("cook", [("place", "inn", [("cook", 5)])]), text)
            self.assertIn("Spoken to, in the conversation cook, it says 'A coin, a bed or a chair?'", text)
            self.assertEqual((dialogs.lines_in(files["cook.dlg"])[0]["text"], str(module_check.load_gff(files["cook.utc"])[0]["Conversation"])), ("A coin, a bed or a chair?", "cook"))
            calls.clear()
            _, text, _ = self.call("make_person", who="says 'Bless you' and 'Go in peace'", name="Cook")
            self.assertEqual([one["text"] for one in dialogs.every(dialogs.lines_in(files["cook.dlg"]))], ["Bless you.", "", "Go in peace."])  # the file was only his
            self.assertEqual([name for name, *_ in calls], ["people", "renew"])
            calls.clear()
            # place makes whom the palette doesn't have, one blueprint for two of the same
            _, text, _ = self.call("place", area="inn", things=[{"what": "marta", "x": 30, "y": 0, "kind": "creature"}, {"what": "King", "x": 40, "y": 0, "tag": "THE_KING"}, {"what": "a knight in chainmail", "x": 50, "y": 1},
                                                                {"what": "a knight in chainmail", "x": 60, "y": 1, "set": {}}])
            self.assertEqual([one if one[0] == "place" else one[1] for one in calls],
                             [("place", "inn", [("marta", 30)]), [("king", "nw_commale", mock.ANY), ("knight", "nw_commale", ["chainmail", "large shield"])], ("place", "inn", [("king", 40, "THE_KING"), ("knight", 50), ("knight", 60)])], text)

    def test_the_place_is_taken_out_of_the_sentence(self):
        areas, names = {"meadow1": "Goblin Meadow", "inn": "The Old Inn"}, lambda area: {"meadow1": ["WELL", "Old Marta", "Campfire_01"], "inn": ["Oven"]}[area]
        for text, rest, place in (("a red box next to the well", "a red box", {"next_to": "well"}), ("a man in black armor and put him at 30, 30 in the goblin meadow", "a man in black armor", {"area": "meadow1", "x": 30, "y": 30}),
                                  ("a cook standing by the oven in the old inn", "a cook", {"area": "inn", "next_to": "oven"}), ("a guard with a scar near his eye", "a guard with a scar near his eye", {}),
                                  ('a sign that says "next to the well"', 'a sign that says "next to the well"', {}), ("a wolf next to him, asleep", "a wolf, asleep", {"area": "meadow1", "x": 5, "y": 6, "next_to": whereto.THERE}),
                                  ("an altar 2 m wide at (20.5, 30) m", "an altar 2 m wide", {"x": 20.5, "y": 30}), ("a guard near campfire 1 with a spear", "a guard, with a spear", {"next_to": "campfire 1"}),
                                  ("a wizard at level 12", "a wizard at level 12", {}), ("a chest beside the house", "a chest beside the house", {})):  # there is no house
            self.assertEqual(whereto.taken_out(text, areas, names, "meadow1", ("meadow1", 5, 6)), (rest, place), text)
        self.assertEqual(whereto.taken_out("a wolf next to him"), ("a wolf next to him", {}))
        lines = ["Old Well: a mossy stone well with a bucket", "a round table of oak"]  # what is made in the same call
        for text, rest, place in (("two chairs next to the table", "two chairs", {"next_to": (1, "table")}), ("a barrel beside the well", "a barrel", {"next_to": (0, "well")}), ("a mug beside it", "a mug", {"next_to": (1, "it")}),
                                  ("a guard next to the campfires", "a guard", {"next_to": "campfires"}), ("a desk with a candle next to it", "a desk with a candle next to it", {})):
            self.assertEqual(whereto.taken_out(text, areas, lambda area: ["Stone Well", "Campfires"], "meadow1", ("meadow1", 5, 6), None, lines), (rest, place), text)
        person = (-0.5, -0.5, 0.5, 0.5)
        work = mock.Mock(shown=lambda code: areas[code], area=lambda name: name, all_in=lambda area: [("WELL", (9, 9, 0, person)), ("Stone Well", (9, 9, 0, person))], ground=lambda area: self.field((9, 9, 0, person)))
        work.drv.areas = lambda: list(areas)
        with mock.patch.object(aurora_mcp, "jobs", lambda: work), mock.patch.object(aurora_mcp, "session", mock.Mock(front_area=lambda: "")), mock.patch.object(aurora_mcp, "LAST", [("inn", 9, 9)]):
            there, table, place_of = whereto.THERE, ["a table"], lambda place: place and Where(*place)
            for told, lines, place in ((dict(sentence="a guard next to him", area="inn", x=9, y=9), (), ("inn", 9, 9, there)), (dict(sentence="a guard next to him", area="inn", x=20, y=9), (), ("inn", 20, 9, "")),
                                       (dict(sentence="a guard next to the well", area="inn", next_to="Oven"), (), ("inn", None, None, "Oven")), (dict(sentence="a guard next to it", area="inn", x=9, y=9), table, ("inn", None, None, (0, "it"))),
                                       (dict(sentence="a guard next to it"), table, None), (dict(sentence="a guard next to him"), (), ("inn", 9, 9, there)), (dict(sentence="a guard", area="inn"), (), ("inn", None, None, "")), (dict(sentence="a guard"), (), None)):
                self.assertEqual(aurora_mcp.placed_so(**told, lines=lines), ("a guard", place_of(place)), told)
            lines, wheres, lost = aurora_mcp.places_of(["a table at 5, 5 in the old inn", "two chairs next to the table", "a mug next to the fountain"])
            self.assertEqual((lines, wheres), (["a table", "two chairs", "a mug"], [Where("inn", 5, 5), Where("inn", next_to=(0, "table")), ()]))
            self.assertEqual(aurora_mcp.places_of(["a table and four chairs around it, at 5, 5 in the old inn"])[:2], (["a table", "four chairs"], [Where("inn", 5, 5), Where("inn", next_to=(0, "it"), around=True)]))
            self.assertEqual(lost, ["Not placed: nothing in inn is called 'fountain'. There are: Stone Well."])
        for line, parts in (("a king with two guards next to him", ["a king", "two guards next to him"]), ("Zariel: a tiefling with a red axe and two guards next to her", ["Zariel: a tiefling with a red axe", "two guards next to her"]),
                            ("a man with a cloak around him", None), ("a table with a candle on it", None), ("an oak table and four chairs around it at 40, 30", ["an oak table at 40, 30", "four chairs around it"])):
            self.assertEqual(whereto.apart([line]), parts or [line])
        for text, rest, place in (("a statue facing south at 10, 10", "a statue", {"facing": "south", "x": 10, "y": 10}), ("a guard facing the well with a spear", "a guard, with a spear", {"facing": "well"}),
                                  ("a man turned to the north-west", "a man", {"facing": "northwest"}), ("a wolf looking for trouble", "a wolf looking for trouble", {}), ("a guard looking at him", "a guard", {"facing": (5, 6)}),
                                  ("three goblins with clubs around the campfires", "three goblins with clubs", {"next_to": "campfires", "around": True})):
            self.assertEqual(whereto.taken_out(text, areas, lambda area: ["Stone Well", "Campfires"], "meadow1", ("meadow1", 5, 6)), (rest, place), text)
        for said, name, same in (("well", "Stone Well", True), ("the guards", "Guard", False), ("guards", "Dwarf Guard", True), ("eye", "Eyebright", False), ("old marta", "Old Marta Baker", True), ("campfire 1", "Campfire_01", True)):
            self.assertEqual(whereto.fits(said, name), same, said)
        lost = []
        self.assertEqual(whereto.taken_out("a cook next to Marta with a hat", areas, names, "inn", None, lost), ("a cook, with a hat", {}))
        self.assertEqual(lost, ["Marta"])

    def test_patch_notes_are_a_whole_chain(self):
        sys.path.insert(0, str(Path(aurora_mcp.__file__).parent.parent / "patchnotes"))
        import notes
        self.assertEqual(notes.chain(), [])
        code, note = "aurora_mcp/jobs.py", "patchnotes/0012-look-up-the-original-game.md"
        self.assertEqual(notes.unexplained([code, "docs/USING.md"], "Faster"), [code])
        self.assertEqual(notes.unexplained([code, note], "Faster"), [])
        self.assertEqual(notes.unexplained([code], "Faster\n\nPatch-Notes: skip only a comment"), [])
        self.assertEqual(notes.unexplained(["aurora_mcp/test_harness.py", "README.md", "nwntilemaker/tools/test/a.test.js"], "Tests"), [])
        self.assertEqual(notes.unexplained(["submodules/baku"], "Newer"), ["submodules/baku"])
        # code that is committed after the newest note is in no note, however it is published
        shapes, before = "aurora_mcp/shapebox.py", [("The note", [note, "patchnotes/README.md"]), ("Older", ["aurora_mcp/glb.py"])]
        self.assertEqual(notes.late(before, note), [])
        self.assertEqual(notes.late([("Docs", ["docs/USING.md"]), ("A test\n\nPatch-Notes: skip a test", [code]), *before], note), [])
        self.assertEqual(notes.late([("Finer", [shapes]), ("Faster", [code, shapes]), *before], note), [shapes, code])
        self.assertEqual(notes.late([("An old note corrected", [shapes, "patchnotes/0002-in-the-background.md"]), *before], note), [shapes])

    def test_a_branch_that_was_replaced_is_compared_with_the_main_one(self):
        sys.path.insert(0, str(Path(aurora_mcp.__file__).parent.parent / "patchnotes"))
        import notes
        here = {"origin/main": "bd342d2"}

        def git(*args):
            name = args[-1].removesuffix("^{commit}")
            if name not in here:
                raise subprocess.CalledProcessError(1, "git")
            return here[name] + "\n"
        with mock.patch.object(notes, "git", git), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(notes.since("7eddcbb"), "bd342d2")  # GitHub names the commit before, which is gone after a push by force
            here["7eddcbb"] = "7eddcbb"
            self.assertEqual(notes.since("7eddcbb"), "7eddcbb")
            here.clear()
            self.assertEqual([notes.since(base) for base in ("7eddcbb", "0" * 40, "")], [None] * 3)

    def test_the_cards_of_the_readme_are_all_there(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "docs"))
        import make_cards
        self.assertEqual(make_cards.wrong(), [])

    def test_the_flow_charts_are_drawn_as_they_are_described(self):
        root = Path(__file__).resolve().parent.parent
        sys.path.insert(0, str(root / "docs"))
        import make_charts
        self.assertEqual(make_charts.wrong(), [])
        for name, (texts, about, forms) in make_charts.CHARTS.items():
            for form, ((wide, high), boxes, ways) in forms.items():
                with self.subTest(chart=name, form=form):
                    self.assertEqual(set(boxes), set(texts))
                    sides = {key: (x - w / 2, y - h / 2, x + w / 2, y + h / 2) for key, (x, y, w, h) in boxes.items()}
                    for key, (left, top, right, low) in sides.items():
                        self.assertTrue(0 < left and 0 < top and right < wide and low < high - 3, key)
                        self.assertFalse([other for other, (l, t, r, b) in sides.items() if other != key and l < right and left < r and t < low and top < b], key)
                    for start, end, _, _ in ways:  # each way ends at a box that is there
                        make_charts.way(boxes, start, end)
        for page in (root / "README.md", *(root / "docs").glob("*.md")):
            self.assertNotIn("```mermaid", page.read_text("utf-8"), f"{page.name}: GitHub lays its buttons over such a chart. Draw it with docs/make_charts.py")

    def test_docs_make_a_whole_wiki(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "docs"))
        import make_wiki
        pages, broken = make_wiki.build()
        self.assertEqual(broken, [])
        for topic in aurora_mcp.GUIDES:
            self.assertIn(f"({make_wiki.look.guide_page(topic)})", pages["Home"])
            self.assertIn(f"Guide-{topic}", make_wiki.look.looks(), "docs/wiki_look.py has no line for this guide")
        self.assertIn("### list_door_slots", pages["Tools"])
        self.assertIn("(How-it-works)", pages["Working-on-it"])
        if make_wiki.repository():
            self.assertNotRegex(pages["Full-tour"] + pages["Setup"], r"\]\((\.\./)?(submodules|nwntilemaker)")
        self.assertIn("(Update-0001)", pages["Patch-notes"])
        self.assertIn("(Patch-notes)", pages["_Sidebar"])
        self.assertIn('src="images/banner.jpg"', pages["Full-tour"])
        self.assertNotIn("docs/images", pages["Full-tour"])
        self.assertNotIn(".md", "".join(re.findall(r'href="([^"]*)"', pages["Full-tour"])))  # also the links around pictures lead to pages
        for name, text in pages.items():  # every picture is there, and every link leads to a page and a part of it
            for picture in re.findall(r'src="images/([^"]+)"', text):
                self.assertTrue(picture in make_wiki.DRAWN or (make_wiki.IMAGES / picture).is_file(), f"{name}: {picture}")
            plain = re.sub(r"```.*?```", "", text, flags=re.S)
            for page, part in re.findall(r"\]\(([\w-]*)(?:#([^)]*))?\)", plain) + re.findall(r'href="([\w-]*)(?:#([^"]*))?"', plain):
                if page and not make_wiki.repository() and (make_wiki.ROOT / page).exists():
                    continue  # no git here, so its address on GitHub is unknown
                self.assertIn(page or name, pages, name)
                if part:
                    self.assertIn(part, [anchor for _, _, anchor in make_wiki.look.headings(pages[page or name])], name)
            self.assertNotIn("[[", re.sub(r"```.*?```|`[^`\n]*`", "", text, flags=re.S), f"{name}: GitHub would make a link of it")
        for svg in make_wiki.DRAWN.values():
            ElementTree.fromstring(svg)

    def test_loot(self):
        self.write_areas()
        self.assertTrue(self.call("verify_loot", area="one")[1].startswith("PASSED"))
        self.write_areas(chest_death="")
        self.assertIn("bashed", self.call("verify_loot", area="one")[1])

    def test_creature_level_and_gear(self):
        self.write_areas()
        def check(**want): return self.call("verify_creature", area="one", match="orc", **want)[1]
        self.assertTrue(check(level=3, min_cr=2, max_cr=4, equipped={"right hand": "nw_waxgr001"}).startswith("PASSED"))
        self.assertIn("level is 3", check(level=5))
        self.assertIn("left hand holds nothing", check(equipped={"left hand": "nw_ashsw001"}))
        self.assertIn("right hand: nw_waxgr001", self.call("inspect_monsters", area="one")[1])

    def test_custom_content(self):
        pack_zip = self.dir / "cep.zip"
        with zipfile.ZipFile(pack_zip, "w") as z:
            z.writestr("../../evil/top.hak", b"new")
            z.writestr("hak/core.hak", b"would overwrite")
            z.writestr("tlk/ceptext.tlk", b"t")
            z.writestr("dialog.tlk", b"no")
            z.writestr("readme.txt", b"r")
        before = (HOME / "hak" / "core.hak").read_bytes()
        report = json.loads(self.call("install_custom_content", source=str(pack_zip))[1])
        self.assertEqual(report["copied"], ["top.hak", "ceptext.tlk"])
        self.assertEqual(report["already_there_left_alone"], ["core.hak"])
        self.assertEqual((HOME / "hak" / "core.hak").read_bytes(), before)
        self.assertFalse((HOME / "tlk" / "dialog.tlk").exists())
        ok = self.call("verify_custom_content", haks=["top", "core.hak"], tlk="ceptext")[1]
        self.assertTrue(ok.startswith("PASSED"), ok)
        self.assertTrue(self.call("verify_custom_content", haks=["core", "top"])[1].startswith("FAILED"))
        (HOME / "hak" / "top.hak").unlink()
        self.assertIn("aren't in the hak folder", content.verify(self.drv.check, ["top", "core"])[1])

    def test_corner_stop_holds_until_resume(self):
        self.desk.corner = True
        self.assertIn("stopped you", self.call("click", x=300, y=200)[1])
        self.desk.corner = False
        self.assertTrue(self.call("press_key", keys="f7")[0])
        self.assertEqual(self.desk.did, [])
        self.call("resume")
        self.assertFalse(self.call("press_key", keys="f7")[0])

    def test_panic_key_stops_everything_until_resume(self):
        self.calibrate()
        real = self.desk.click

        def click(*args):  # pressed halfway through a batch
            real(*args)
            if len(self.desk.did) == 2:
                self.desk.panic.stop_now()
        self.desk.click = click
        text = self.call("click_world", spots=[{"x": x, "y": 1} for x in (0, 1, 2)], mode="corner")[1]
        self.assertIn("panic key", text)
        self.assertEqual(len(self.desk.did), 2)
        for name, args in (("press_key", {"keys": "f7"}), ("save_module", {}), ("wait", {"seconds": 1}),
                           ("do_steps", {"steps": [{"action": "key", "keys": "f7"}]})):
            self.assertIn("stopped you", self.call(name, **args)[1], name)
        self.assertEqual(len(self.desk.did), 2)
        self.call("resume")
        self.assertFalse(self.call("press_key", keys="f7")[0])

    def test_panic_key_cuts_a_wait_short(self):
        threading.Timer(0.2, self.desk.panic.stop_now).start()
        began = time.time()
        self.assertTrue(self.call("wait", seconds=20)[0])
        self.assertLess(time.time() - began, 5)

    def test_steps_stop_at_first_failure(self):
        _, text, _ = self.call("do_steps", steps=[{"action": "click", "x": 300, "y": 200},
                                                  {"action": "click", "x": 1, "y": 1}, {"action": "type", "text": "no"}])
        self.assertIn("STOPPED at step 2", text)
        self.assertNotIn(("type", "no"), self.desk.did)

    def test_user_can_talk_while_it_works(self):
        import inbox
        from unittest import mock
        box = aurora_mcp.DATA / "inbox"
        steps = [{"action": "click", "x": 300, "y": 200}, {"action": "type", "text": "no"}]
        inbox.leave("make the pond larger", box)
        _, text, _ = self.call("do_steps", steps=steps)
        self.assertIn("PAUSED after step 1 of 2", text)
        self.assertIn("make the pond larger", text)
        self.assertNotIn(("type", "no"), self.desk.did)
        _, text, _ = self.call("do_steps", steps=steps)  # told once, and it goes on
        self.assertNotIn("pond", text)
        self.assertIn(("type", "no"), self.desk.did)
        inbox.leave("first", box); inbox.leave("second", box)
        failed, text, _ = self.call("click", x=5000, y=5000)
        self.assertTrue(failed and text.index("first") < text.index("second"))
        inbox.leave("from yesterday", box)
        with mock.patch.object(inbox, "TOO_OLD", -1):
            self.assertEqual(inbox.take(box), [])
        self.assertFalse(inbox.waiting(box))

    def test_open_module_stays_open(self):
        from unittest import mock
        import background
        with mock.patch.object(background.BackgroundWindow, "_find_pid", return_value=1):
            self.desk.shows_module = lambda stem: stem == "t_agent"
            for name in ("t", "t_agent.mod"):
                failed, text, pictures = self.call("open_module", module=name)
                self.assertFalse(failed)
                self.assertIn("still open", text)
            self.assertIs(aurora_mcp.session, self.drv)
            self.assertTrue(self.call("open_module", module="other")[0])

    def test_skill_replays_after_restart_and_window_move(self):
        self.call("do_steps", steps=[{"action": "click", "x": 300, "y": 200}, {"action": "type", "text": "Old Inn"}])
        self.assertFalse(self.call("save_skill", name="name_it", description="d", first_action=1, last_action=2,
                                   params={"name": "Old Inn"})[0])
        self.desk.win = dict(self.desk.win, rect=(110, 120, 3110, 1920))
        aurora_mcp.session = Driver(self.desk, self.mod, self.dir / "data")
        self.desk.did.clear()
        self.assertFalse(self.call("run_skill", name="name_it", args={"name": "New Inn"})[0])
        self.assertEqual(self.desk.did, [("click", (610, 420), None), ("type", "New Inn")])

    def test_original_is_untouched(self):
        original = self.dir / "mine.mod"
        original.write_bytes(self.mod.read_bytes())
        copy = working_copy(original, self.dir / "b")
        copy.write_bytes(b"x")
        self.assertEqual(working_copy(original, self.dir / "b"), copy)
        self.assertEqual((copy.name, original.read_bytes()), ("mine_agent.mod", self.mod.read_bytes()))

    def test_video_is_small_and_previews_clean_up(self):
        folder, shades = self.dir / "previews", iter(range(0, 240, 20))
        folder.mkdir()
        (folder / "mine.jpg").write_bytes(b"keep me")
        for number in range(25):
            (folder / f"20200101_0000{number:02}_old.webp").write_bytes(b"x")
        video = preview.Recorder(lambda: (Image.new("RGB", (1600, 960), (next(shades, 240),) * 3), (50, 50)), rate=20)
        time.sleep(0.6)
        path, _ = video.finish(folder, "a test!")
        with Image.open(path) as film:
            self.assertEqual((film.format, film.size), ("AVIF", (1024, 614)))
            self.assertGreater(film.n_frames, 3)
        self.assertEqual(len(list(folder.iterdir())), preview.MOST_FILES + 1)
        self.assertTrue(path.exists() and (folder / "20200101_000024_old.webp").exists())
        os.utime(path, (0, time.time() - 25 * 3600))  # the newest by name, but made over a day ago
        self.assertEqual(preview.tidy(folder), 1)
        self.assertFalse(path.exists())
        preview.tidy(folder, 0)
        self.assertEqual([p.name for p in folder.iterdir()], ["mine.jpg"])
        (folder / "mine.jpg").rename(folder / "20200101_000000_last.jpg")
        preview.tidy(folder, 0)
        self.assertFalse(folder.exists())

    def test_original_is_replaced_only_after_the_user_tested(self):
        theirs, notes = self.dir / "t.mod", self.dir / "optout"
        notes.mkdir()
        write_mod(theirs, {"old.nss": b"old"})
        before, work = theirs.read_bytes(), self.mod.read_bytes()
        kept, aurora_mcp.OPT_OUT = aurora_mcp.OPT_OUT, notes
        self.addCleanup(setattr, aurora_mcp, "OPT_OUT", kept)

        def update(**said):
            return self.call("update_original", module=str(theirs), **said)[1]
        self.assertIn("NOTHING WAS CHANGED", update(user_said="yes"))  # nobody was asked yet
        self.assertIn("isn't known", update())
        write_mod(self.mod, {"more.nss": b"more"})  # saved again: not what the user tested
        self.assertIn("NOTHING WAS CHANGED", update(user_said="yes"))
        self.assertEqual(theirs.read_bytes(), before)
        self.assertNotEqual(self.mod.read_bytes(), work)
        self.assertIn("REPLACED", update(user_said="yes, tested"))
        self.assertEqual(theirs.read_bytes(), self.mod.read_bytes())
        saved = list((self.dir / "data" / "backups").glob("t_2*.mod"))
        self.assertEqual([p.read_bytes() for p in saved], [before])
        self.assertIn("NOTHING WAS CHANGED", update(user_said="yes"))  # one yes counts once

        (notes / "dont_ask.txt").write_text("")
        write_mod(self.mod, {"third.nss": b"third"})
        self.assertIn("REPLACED", update())
        self.assertEqual(theirs.read_bytes(), self.mod.read_bytes())
        write_mod(theirs, {"by_the_user.nss": b"their own work"})  # never lost without a question
        self.assertIn("would be lost", update())
        self.assertNotEqual(theirs.read_bytes(), self.mod.read_bytes())
        self.mod.write_bytes(b"damaged")
        self.assertTrue(self.call("update_original", module=str(theirs))[0])

    def test_buildings_are_turned_before_they_are_placed(self):
        self.calibrate()
        did = []
        self.desk.click = lambda p, button, count, held: did.append((p, button))
        self.assertFalse(self.call("click_world", spots=[{"x": 0, "y": 0}], mode="tile", turns=3)[0])
        self.assertEqual(did, [((1000, 1400), "right")] * 3 + [((1000, 1400), "left")])
        self.assertTrue(self.call("click_world", spots=[{"x": 1, "y": 1}], mode="corner", turns=1)[0])
        self.assertTrue(self.call("click_world", spots=[{"x": 0, "y": 0}, {"x": 1, "y": 1}], mode="tile", turns=1)[0])
        self.assertEqual(len(did), 4)
        self.desk.popup = lambda: (1, [])  # a menu came up, so nothing was on the brush
        self.assertIn("Nothing was placed", self.call("click_world", spots=[{"x": 0, "y": 0}], mode="tile", turns=1)[1])
        self.assertEqual(did[4:], [((1000, 1400), "right")])

    def test_turned_buildings_are_read_back(self):
        tiles = "[GROUP0]\nName=Inn\nRows=1\nColumns=2\nTile0=8\nTile1=9\n[GROUP1]\nName=Well\nRows=1\nColumns=1\nTile0=8\n"
        tileset = Tileset(b"[GENERAL]\nName=x\n" + tiles.encode())
        # southwest, southeast, northwest, northeast
        for places, found in (([(8, 0), (9, 0), (1, 0), (1, 0)], [("Inn", [0, 0], 0)]),
                              ([(8, 1), (1, 0), (9, 1), (1, 0)], [("Inn", [0, 0], 1)]),
                              ([(9, 2), (8, 2), (1, 0), (1, 0)], [("Inn", [1, 0], 2)]),
                              ([(9, 3), (1, 0), (8, 3), (1, 0)], [("Inn", [0, 1], 3)]),
                              ([(8, 0), (9, 1), (1, 0), (1, 0)], [("Well", [0, 0], 0)])):
            write_mod(self.mod, tiles=places)
            built = terrain.buildings(self.drv.check.files()["area1.are"], tileset)
            self.assertEqual([(b["name"], b["tile"], b["turns"]) for b in built], found)

    def test_unsaved_work_is_saved_by_itself(self):
        self.desk.takes_mouse, self.desk.popup, self.desk.output = False, lambda: (None, []), lambda: ""
        window = {"class": "TfrmFrame", "title": "Aurora - t_agent.mod*"}
        self.desk.form = lambda: window
        saves = []
        self.desk.on_save = lambda: (saves.append(1), write_mod(self.mod, {f"n{len(saves)}.nss": b"x"}))
        self.assertNotIn("Saved in between", self.call("wait", seconds=0)[1])  # saved a moment ago
        for change in ({"title": "Aurora - t_agent.mod"}, {"class": "TdlgDoorEdit"}, {}):
            self.drv.last_save, kept = 0, dict(window)
            window.update(change)
            text = self.call("wait", seconds=0)[1]
            self.assertEqual("Saved in between" in text, not change)
            window.update(kept)
        self.drv.last_save, self.drv.last_act = 0, "choose"  # something may be on the brush
        self.assertFalse(self.drv.save_often())
        self.assertEqual(len(saves), 1)
        window["title"], began, self.desk.on_save = "Aurora - t_agent.mod", time.time(), lambda: None
        self.assertIn("Nothing to save", self.call("save_module")[1])  # at once, not after a minute of waiting
        self.assertLess(time.time() - began, 12)
        self.assertEqual(len(saves), 1)

    def test_save_never_picks_another_file(self):
        self.desk.takes_mouse = False
        self.desk.form = lambda: {"class": "TdlgModuleSelect", "title": "Save As"}
        pressed, self.desk.press_button, self.desk.question = [], lambda text, *_: pressed.append(text), lambda: None
        began = time.time()
        passed, why = self.drv.save()
        self.assertFalse(passed)
        self.assertIn("lost track of its file", why)
        self.assertEqual(pressed, ["Cancel"])
        self.assertLess(time.time() - began, 5)

    def test_ready_only_when_the_file_is_in_the_title(self):
        titled, lists = [False], [[(1, "TTreeView", None)]]
        menus = []

        class Desk:
            panic = PanicKey()
            def settle(self): pass
            def question(self): return None
            def shows_module(self, name): return titled[0]
            def lists(self): return lists[0]
            def branch(self, hwnd, path): return [["Areas", "One"]] if path else [["Areas"], ["Scripts"]]
            def choose_menu(self, name, anyway=False): menus.append((name, anyway))
        self.assertFalse(jobs.ready(Desk(), 1, "t_agent", 0.4))  # its areas are listed, but it isn't done
        titled[0] = True
        self.assertTrue(jobs.ready(Desk(), 1, "t_agent", 2))
        self.assertFalse(jobs.ready(Desk(), 2, "t_agent", 0.4))
        self.assertEqual(menus, [])

    def test_whole_jobs_find_what_is_meant(self):
        rows = [["Features", "Well"], ["Groups", "Inn 1"], ["Groups", "Inn 2"], ["Groups", "Dwelling"]]
        self.assertEqual(jobs.best(rows, ["well"]), [rows[0]])  # not the dwelling
        self.assertEqual(len(jobs.best(rows, ["inn"])), 2)
        self.assertEqual(jobs.best(rows, ["Features", "inn"]), [])
        self.assertEqual(jobs.best([["Garden01"], ["Garden10"]], ["Garden 1"]), [["Garden01"]])
        old = [("A", 1, 1), ("B", 5, 5)]
        self.assertIsNone(jobs.landed(old, old, (1, 1)))  # what stood there before is no proof
        self.assertEqual(jobs.landed(old, [*old, ("A", 1, 1)], (1, 1)), "OK")
        self.assertIn("(12.3, 35.0), 2.3 m away", jobs.landed(old, [*old, ("C", 12.3, 35)], (10, 35)))
        self.assertIsNone(jobs.landed(old, [*old, ("C", 1, 1)], (1, 1), tag="D"))
        self.assertIsNone(jobs.beside((10, 10, 20, 20), (5, 5), (100, 100)))  # it is outside already
        x, y = jobs.beside((10, 10, 20, 20), (15, 15), (100, 100))
        self.assertFalse(10 <= x <= 20 and 10 <= y <= 20)

    def test_next_to_finds_the_building(self):
        job, area = jobs.Jobs.__new__(jobs.Jobs), "area1"
        job.drv, job.tileset = self.drv, lambda area: Tileset(SET)
        stands = [{"name": "Well", "covers": [(0, 0)]}]
        job.standing = lambda _: stands
        self.assertEqual(job.next_to(area, "well"), (11, 5))  # beside its tile, towards the middle
        x, y = job.next_to(area, "guard")  # an object, by its tag
        self.assertTrue(1.4 < jobs.math.dist((x, y), (5, 6)) < 3)
        with self.assertRaisesRegex(ValueError, "build it first. There are: GUARD, Well"):
            job.next_to(area, "Inn")
        stands.append({"name": "Well", "covers": [(1, 1)]})
        with self.assertRaisesRegex(ValueError, "2 that fit"):
            job.next_to(area, "Well")
        self.assertEqual(job.next_to(area, "Well", 16, 16)[0] < 10 or job.next_to(area, "Well", 16, 16)[1] < 10, True)
        self.assertEqual([job.next_to(area, f"Well at {spot}") for spot in ("4, 5", "15, 15")], [job.next_to(area, "Well", 5, 5), job.next_to(area, "Well", 15, 15)])  # the one that is there

    def test_kind_is_corrected_when_only_one_other_fits(self):
        have = {"placeable": ["Barrel", "Crate"], "item": ["Torch", "Skull"], "creature": ["Skull"], "sound": ["Skull"]}
        job = jobs.Jobs.__new__(jobs.Jobs)
        job.blueprints = lambda kind: [{"path": ["All", n], "resref": f"{kind}_{n}".lower(), "tab": "Standard"} for n in have.get(kind, [])]
        self.assertEqual(job.right_kind("item", "barrel"), "placeable")
        self.assertEqual(job.right_kind("item", "Torch"), "item")
        self.assertEqual(job.right_kind("placeable", "Skull"), "placeable")  # three kinds have one: don't guess
        self.assertEqual(job.right_kind("item", "Nothing"), "item")

    def test_palette_names_come_from_the_files(self):
        chest = struct(NAME=gff.CExoString("Old Chest"), RESREF=gff.ResRef("plc_old"), CR=gff.Float(2))
        root = as_gff(struct(MAIN=gff.List([struct(NAME=gff.CExoString("Chests"), LIST=gff.List([chest]))])), b"ITP ")
        rows = palette.rows("placeable", {"placeablepalstd.itp": root, "placeablepalcus.itp": root})
        self.assertEqual([(r["path"], r["resref"], r["tab"], r["cr"]) for r in rows],
                         [(["Chests", "Old Chest"], "plc_old", tab, 2.0) for tab in ("Standard", "Custom")])

    def test_clicks_stay_in_the_area_they_were_meant_for(self):
        front, asked = ["area1"], []
        self.desk.area_tabs = lambda areas: (["area1", "area2"], front[0])
        self.desk.choose_tab = lambda name, then=None: (asked.append(name), front.__setitem__(0, name))
        self.calibrate()
        front[0] = "area2"
        self.assertIn("another area is in front", self.call("click_world", spots=[{"x": 0, "y": 0}], mode="tile")[1])
        self.assertEqual(self.desk.did, [])
        self.drv.show_area("area1")
        self.assertEqual(asked, ["area1"])
        self.assertFalse(self.call("click_world", spots=[{"x": 0, "y": 0}], mode="tile")[0])

    def test_shield_code(self):
        self.assertEqual(shield.answer(8).hex(), "b801000000c20800")
        self.assertEqual(shield.tell_window(0x11223344).hex(), "a14c332211c20800")
        self.assertEqual(len(shield.tell_position(0)), 29)
        code = shield.tell_keys(0x1040, 0x1000, 0x2000)
        self.assertEqual(code[31:36], shield.START)  # where both jumps land
        self.assertEqual((code[11], code[20]), (31 - 12, 31 - 21))
        self.assertEqual(0x1040 + len(code) + int.from_bytes(code[-4:], "little"), 0x2005)

    def test_compiler_answers_are_read_and_explained(self):
        def when(ago): return time.strftime("%m/%d/%Y %I:%M:%S %p", time.localtime(time.time() - ago)).encode()
        old, new = when(40) + b": Error. 'bad' did not compile.\0", when(1) + b": Error. 'bad' did not compile.\0"
        stale = b"bad.nss(9): ERROR: MISMATCHED TYPES\0"
        fresh = b"bad.nss(3): ERROR: PARSING VARIABLE LIST [X(0,0):Y(3,4)]\0"
        _, _, before = compiler.pick([(0x5000, old + stale)], "bad", 60)
        block = old + stale + new + fresh + fresh[:30] + b"\0"
        summary, details, _ = compiler.pick([(0x5000, block)], "bad", 15, before)
        self.assertEqual((summary, details), ("Error. 'bad' did not compile.", [fresh[:-1].decode()]))
        self.assertIsNone(compiler.pick([(0x5000, block)], "other", 15))
        self.assertEqual(compiler.pick([(0, b"x" * 300 + new), (0x5000, b"'bad' stands in a script, too")], "BAD", 15)[0], summary)
        near = compiler.pick([(0, new + b"%bad.nss: ERROR: NO MAIN\0")], "bad", 15)
        self.assertEqual((near[1], near[2]), (["bad.nss: ERROR: NO MAIN"], {(len(new) + 1, "bad.nss: ERROR: NO MAIN")}))
        told = compiler.explain(details[0], "bad", "void main() {\nint a = 1\nint b = 2;\n}")
        self.assertIn("line ABOVE", told)
        self.assertIn("> 3: int b = 2;", told)
        self.assertIn("included file", compiler.explain(details[0], "mine", "x"))

    def test_questions_stop_the_work_until_answered(self):
        asked = ("Confirm", "Overwrite the existing file?", ["Yes", "No"])
        self.assertIn("on purpose", popups.describe(asked))
        self.assertIn("ask them", popups.advice("Something new"))
        window = self.desk
        window.question = lambda: asked
        work = self.drv
        with self.assertRaisesRegex(RuntimeError, "Nothing was done.*Overwrite"):
            work.act("type", {"text": "x"})
        work.act("key", {"keys": "enter"})
        self.assertEqual(window.did, [("key", "enter")])

    def test_stored_dialogs_give_every_box_a_label(self):
        from labels import Stored, label_boxes, merged
        def word(text): return bytes([len(text)]) + text.encode()
        def part(kind, name, kids=(), **props):
            body = b"".join(word(k) + (b"\x03" + v.to_bytes(2, "little") if isinstance(v, int) else b"\x06" + word(v))
                            for k, v in props.items())
            return word(kind) + word(name) + body + b"\0" + b"".join(kids) + b"\0"
        frame = Stored(b"TPF0" + part("TfraBasic", "fraBasic", [
            part("TLabel", "lTag", Caption="&Tag:", Left=8, Top=40), part("TEdit", "eTag", Left=90, Top=38),
            part("TLabel", "Label7", Caption="Hardness", Left=8, Top=70), part("TEdit", "eHard", Left=90, Top=68, Height=17)])).read()
        form = Stored(b"TPF0" + part("TdlgDoor", "dlgDoor", [
            part("TfraBasic", "fraBasic1", [part("TEdit", "eTag", Width=188)]),
            part("TLabel", "Label1", Caption="+", Left=60, Top=200), part("TEdit", "eSecretDoorDC", Left=90, Top=198)])).read()
        found = label_boxes(merged(form, {"tfrabasic": frame}), {})
        self.assertEqual({n: found[n] for n in ("eTag", "eHard", "eSecretDoorDC")},
                         {"eTag": {"Tag"}, "eHard": {"Hardness"}, "eSecretDoorDC": {"Secret Door DC"}})

    def test_a_tileset_goes_to_the_game_without_replacing_something_else(self):
        import tilesets
        with tempfile.TemporaryDirectory() as folder:
            game, export = Path(folder) / "game", Path(folder) / "export"
            export.mkdir()

            def hak(path, name, text):
                with path.open("wb") as file, erf.Writer(file) as out:
                    out.add_file_data(f"{name}.set", text)
            hak(export / "desert.hak", "ztf11", b"one")
            with mock.patch.object(tilesets, "EXPORT", export), mock.patch.object(content, "destination", lambda name: game):
                self.assertEqual(tilesets.install("desert"), ("desert", "ztf11", True))
                self.assertEqual(tilesets.install("Desert.hak"), ("desert", "ztf11", False))
                hak(export / "desert.hak", "ztf11", b"newer")
                self.assertEqual(tilesets.install("desert"), ("desert", "ztf11", True))
                self.assertEqual((game / "desert.hak").read_bytes(), (export / "desert.hak").read_bytes())
                hak(game / "desert.hak", "other", b"not ours")
                kept = (game / "desert.hak").read_bytes()
                with self.assertRaisesRegex(ValueError, "left alone"):
                    tilesets.install("desert")
                self.assertEqual((game / "desert.hak").read_bytes(), kept)
                for name in ("nothing", "../desert"):
                    with self.assertRaisesRegex(ValueError, "Finished: desert"):
                        tilesets.install(name)

    def test_models_are_written_as_the_game_reads_them(self):
        sys.path.insert(0, str(Path(aurora_mcp.__file__).parent.parent / "nwntilemaker" / "tools" / "blender"))
        import nwn_mdl
        square = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
        node = nwn_mdl.mesh("t_floor", "t", "t_tex", [*square, (2, 2, 2)], [(0, 1, 2, 3), (0, 0, 1)], [(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)])
        text = nwn_mdl.model("t", [node, nwn_mdl.dummy("t_D01", "t", (5, 0, 0), 270)]).decode("ascii")
        self.assertIn("  faces 2\r\n    1 3 0 0  1 3 0 0\r\n    1 2 3 0  1 2 3 0\r\n", text)  # the flat triangle is left out
        self.assertIn("orientation   0.00000   0.00000   1.00000  -1.57080", text)
        self.assertLess(text.index("t_D01"), text.index("t_floor"))
        round_one = nwn_mdl.mesh("r", "t", "x", [*square[:3], *square[:1], *square[2:]], [(0, 1, 2), (3, 4, 5)], [(0, 0)] * 6, smooth=[True, True])
        self.assertIn("  verts 4", round_one)  # shared corners, so that it is shaded round
        rows = nwn_mdl.aabb_tree([(x, y, 0) for y in range(4) for x in range(4)], [(i, i + 1, i + 4) for i in (0, 1, 2, 4, 5, 6, 8, 9, 10)])
        self.assertEqual(sorted(row[2] for row in rows if row[2] >= 0), list(range(9)))
        self.assertEqual((len(rows), rows[0][:2]), (17, ([0, 0, 0], [3, 3, 0])))

    def test_a_door_with_its_first_tag_is_not_linked(self):
        door = gff.Struct(8, Tag=gff.CExoString("CaveExit"), TemplateResRef=gff.ResRef("some_door"))
        blueprint = io.BytesIO()
        gff.write(blueprint, gff.Struct(0xFFFFFFFF, Tag=gff.CExoString("CaveExit")), FileMagic(b"UTD "))
        work = jobs.Jobs(self.drv, None, None)
        with mock.patch.object(self.drv.check, "fields", lambda file, rows: [door] if rows == "Door List" else []), \
                mock.patch.object(self.drv.check, "files", lambda: {"some_door.utd": blueprint.getvalue()}):
            with self.assertRaisesRegex(ValueError, "Nothing was linked"):
                work.passage("area1", "CaveExit")
            door["Tag"] = gff.CExoString("D_CAVE")
            self.assertEqual(work.passage("area1", "D_CAVE"), "door")

    def test_door_slots_turn_with_their_tile(self):
        from module_check import load_gff
        from terrain import door_slots
        tiles = Tileset(SET + b"\n[TILE1DOOR0]\nType=0\nX=2\nY=-5\nZ=0\nOrientation=180\n")
        files = self.drv.check.files()
        root = load_gff(files["area1.are"])[0]
        self.assertEqual(len(door_slots(files["area1.are"], tiles)), 4)
        for slot in door_slots(files["area1.are"], tiles):
            col, row = slot["tile"]
            turn = int(root["Tile_List"][row * 2 + col]["Tile_Orientation"])
            x, y = [(2, -5), (5, 2), (-2, 5), (-5, -2)][turn]
            self.assertEqual((slot["x"], slot["y"], slot["facing"]), (col * 10 + 5 + x, row * 10 + 5 + y, (180 + 90 * turn) % 360))

    def test_interior_block_is_found_without_its_outline(self):
        from background import GridCut, block_in
        def view(box):
            image = Image.new("RGB", (700, 500), (192, 192, 192))
            image.paste((0, 0, 0), box)
            image.paste((120, 80, 40), (box[0] + 60, box[1] + 60, box[0] + 90, box[1] + 90))
            return image
        self.assertEqual(block_in(view((200, 100, 440, 260)), (6, 4)), (200, 100, 440, 260))
        for box, tiles in (((200, 100, 440, 260), (4, 4)),  # wrong proportions
                           ((500, 100, 740, 260), (6, 4))):  # runs out of the view
            with self.assertRaises(GridCut):
                block_in(view(box), tiles)

    def test_only_our_temp_folders_go(self):
        modules = self.dir / "modules"
        (modules / "temp0").mkdir(parents=True)
        (modules / "temp0" / "users.are").write_bytes(b"x")
        rest = Leftovers(modules, self.dir / "notes.json")
        rest.before = set(rest.folders())
        for name in ("temp1", "temp2"):
            (modules / name).mkdir()
            (modules / name / "a.are").write_bytes(b"x")
            time.sleep(0.02)
        os.system(f'attrib +r "{modules / "temp1"}"')  # as OneDrive does
        self.assertIsNone(rest.put_by(self.dir / "kept"))  # not ours, as far as we know
        rest.note()
        self.assertEqual((rest.put_by(self.dir / "kept") / "a.are").read_bytes(), b"x")
        self.assertEqual(rest.clean(keep_last=True), ["temp1"])
        self.assertEqual(rest.clean(), ["temp2"])
        self.assertTrue((modules / "temp0" / "users.are").exists())
        (modules / "temp1").mkdir()  # the user's own toolset takes a free name later
        self.assertEqual(rest.clean(), [])
        self.assertTrue((modules / "temp1").exists())
        module = modules / "m.mod"
        module.write_bytes(b"x")
        for name, later in (("temp3", 60), ("temp4", -60)):  # changed after, and before, the module was saved
            rest.before, rest.module = set(rest.folders()), str(module)
            (modules / name).mkdir()
            (modules / name / "a.are").write_bytes(b"x")
            os.utime(modules / name / "a.are", (0, time.time() + later))
            rest.note()
            self.assertEqual(rest.clean(keep_last=True), [] if later > 0 else ["temp4"])
            rest.clean()

    def test_file_window(self):
        from unittest import mock
        from file_window import FileWindow, problem
        self.assertIn("16", problem("aurora_demo_export", True))
        self.assertIsNone(problem("demo_export", True))
        self.assertIsNone(problem("a much longer module name", True, module=True))
        self.assertIn("folder", problem("C:/x/y", True))
        place = self.dir / "chosen"
        place.mkdir()
        desk = FileWindow()
        desk.panic = mock.Mock()
        found = {"hwnd": 0, "box": 0, "saves": True, "folder": str(self.dir), "name": "", "kinds": "(*.erf)"}
        desk.file_window = lambda: found
        self.assertIn(str(self.dir), desk.about_file_window())  # says where it would go
        desk.form = lambda: {"hwnd": 1, "class": "TfrmFrame", "title": ""}
        desk.question = lambda: None
        desk._press = lambda *_: (place / "house.erf").write_bytes(b"new")
        with mock.patch("background.ask"):
            self.assertIn(str(place / "house.erf"), desk.choose_file("house", str(place)))
            for name, folder in (("house", str(place)), ("house", "relative"), ("house", str(place / "none"))):
                with self.assertRaises(ValueError):  # exists already, not a whole path, no such folder
                    desk.choose_file(name, folder)
            desk._press = lambda *_: None
            desk.form = lambda: {"hwnd": 1, "class": "TdlgImportExport", "title": "Export Resources"}
            self.assertIn("nothing is written yet", desk.choose_file("later", str(place)))
        desk.file_window = lambda: None
        self.assertEqual(desk.about_file_window(), "")
        (place / "later.erf").write_bytes(b"new")
        self.assertIn(str(place / "later.erf"), desk.about_file_window())
        self.assertEqual(desk.about_file_window(), "")  # said once

    def test_tables(self):
        import struct
        from unittest import mock
        from delphi import Inside
        from tables import Tables
        space = bytearray(0x9000)

        class Memory:
            def read(self, at, size):
                if not 0x20000 <= at <= 0x20000 + len(space) - size:
                    raise RuntimeError("outside")
                return bytes(space[at - 0x20000:at - 0x20000 + size])
        inside = Inside(Memory())
        for number, letter in enumerate("Hide\0"):
            struct.pack_into("<H", space, 0x100 + 2 * number, ord(letter))
        struct.pack_into("<I", space, 0x184, 0x20100)
        self.assertEqual(inside.caption(0x20000), "Hide")
        struct.pack_into("<I", space, 0x7C, 0x503020)
        self.assertEqual(inside.color(0x20000), "#203050")
        self.assertEqual((inside.kind(5), inside.name(0), inside.text(12)), ("", "", ""))  # nonsense gives nothing

        rows = {1: ["Hide", "0"], 2: ["Animate Dead", "Spells"], 3: ["Animate Dead", "Monster Abilities"]}
        desk = Tables()
        desk.panic, desk.hotkey = mock.Mock(), mock.Mock()
        desk.table = lambda name: (1, "TStringGrid", "sg")
        desk.table_rows = lambda hwnd, only=None: (["Name", "Rank"], rows)
        desk.cell_spot = lambda hwnd, row, column: (row, column)
        desk.click = mock.Mock()
        desk._letters = lambda hwnd, text: rows[1].__setitem__(1, text)
        self.assertEqual(desk.choose_cell("hide", "rank", "8"), "8")
        desk.choose_cell("Animate Dead | Spells")
        desk.click.assert_called_with((2, 0), "left", 1)
        for wrong in (("Animate Dead",), ("Nothing",), ("Hide", "Level")):
            with self.assertRaises(ValueError):
                desk.choose_cell(*wrong)

    def test_a_box_that_drops_a_zero_gets_it_shorter(self):
        import background
        desk, box = background.BackgroundWindow.__new__(background.BackgroundWindow), ["90.00"]
        desk.fields = lambda window=None: [{"id": 9, "kind": "text", "value": box[0]}]

        def fill(hwnd, text):  # as the box for the angle does it
            box[0] = text if float(text) or text == "0" else box[0]
            return box[0]
        desk._fill = fill
        self.assertEqual([desk.set_field(9, value) for value in ("45.50", "0.00", "7", "-0.00")], ["45.50", "0", "7", "0"])

    def test_menus_that_grow_charts_and_wizards(self):
        from contextlib import nullcontext
        from unittest import mock
        import background
        desk = background.BackgroundWindow.__new__(background.BackgroundWindow)
        desk.panic, desk.main, desk.click = mock.Mock(), lambda: 1, mock.Mock()
        menus = [{"save": 3}, {"save": 3, "creaturewizard": 7}]
        desk.menu_items = lambda fresh=False: menus[fresh]
        with mock.patch.object(background, "win32gui") as gui, mock.patch("toolset_window.win32gui", gui), mock.patch.object(background, "PointerGuard"):
            desk.choose_menu("Creature Wizard")
            gui.PostMessage.assert_called_with(1, 0x111, 7, 0)
            with self.assertRaisesRegex(ValueError, "while an area is open"):
                desk.choose_menu("Nothing")
            menus[1].update({"fileopen": 8, "filesaveas": 9, "modulecontents": 10})
            sent = gui.PostMessage.call_count
            for wrong, why in (("File Open", "another module"), ("save as", "another module"), ("Module Contents", "hide a panel")):
                with self.assertRaisesRegex(ValueError, why):
                    desk.choose_menu(wrong)
            self.assertEqual(gui.PostMessage.call_count, sent)

            gui.GetClassName.side_effect = lambda h: h
            gui.IsWindowEnabled.return_value = gui.IsWindowVisible.return_value = True
            gui.GetWindowText.return_value = "Yes"
            desk._children = lambda h: ["TButton"] + ["TCheckBox"] * 2
            for kind in ("TfrmCreatureWizard", "TColorPicker", "TdlgTileProperties"):  # none of them is a question
                desk.windows = lambda: [{"hwnd": 5, "class": kind, "title": "x"}]
                self.assertIsNone(desk.question())

        desk.form = lambda: {"class": "TColorPicker", "hwnd": 5}
        desk.fields = lambda: [{"part": "TexLayerList", "id": 9}]
        desk.set_field, desk._children = mock.Mock(), lambda h: []
        chart = mock.Mock(drawn=lambda h: [("TImage", "a", (0, 0, 9, 9)), ("TImage", "b", (100, 200, 420, 420))])
        desk.inside = lambda: nullcontext(chart)
        desk.pick_color("Hair", 100)  # row 6, column 4
        desk.set_field.assert_called_with(9, "Hair")
        desk.click.assert_called_with((190, 330))
        with self.assertRaises(ValueError):
            desk.pick_color("Hair", 176)

    def test_conversation_rows_tabs_and_parameters(self):
        from contextlib import nullcontext
        from unittest import mock
        import background, forms, tables, toolset_window
        desk = background.BackgroundWindow.__new__(background.BackgroundWindow)
        desk.pid, desk.panic, desk.click = 1, mock.Mock(), mock.Mock()

        tree = {0: [("Root", 1)], 1: [("[OWNER] - Hello", 2)], 2: [("Farewell.[END DIALOGUE]", 3), ("Farewell. Now", 4)]}
        desk.children_of = lambda hwnd, item, memory: tree.get(item, [])
        with mock.patch.object(background, "Scratch"):
            rows = desk.follow(9, ["root", "[OWNER] - Hello", "Farewell."])  # a last reply is shown with a suffix
        self.assertEqual([row for _, row in rows], [3])

        # Five tabs of 100 pixels in a row of 250: the arrows at 210 scroll it one tab at a time.
        first, opened = [0], [0]
        class Memory:
            at = 0
            def __init__(self, pid): pass
            def __enter__(self): return self
            def __exit__(self, *error): pass
            def read(self, size): return forms.struct.pack("<iiii", (self.tab - first[0]) * 100, 0, (self.tab - first[0]) * 100 + 100, 20)
        def ask(hwnd, message, *args):
            if message == 0x130A:
                Memory.tab = args[0]
            elif message == 0x114:
                first[0] = args[0] >> 16
            elif message == 0x130B:
                return opened[0]
        def click(spot): opened[0] = first[0] + spot[0] // 100
        desk.tabs, desk.click, desk._children = lambda: [(7, ["One", "Two", "Three", "Four", "Current File"], 0)], click, lambda h: [8]
        with mock.patch.object(background, "Scratch", Memory), mock.patch.object(background, "ask", ask), \
                mock.patch.object(forms, "win32gui") as gui, mock.patch.object(forms.time, "sleep"):
            gui.GetClassName.return_value, gui.GetParent.return_value = "msctls_updown32", 7
            gui.GetWindowRect.return_value = (210, 0, 250, 20)
            gui.ScreenToClient.side_effect = gui.ClientToScreen.side_effect = lambda hwnd, spot: spot
            desk.choose_tab("current file")
            self.assertEqual(opened, [4])
            desk.click = lambda spot: None  # something is in the way
            with self.assertRaisesRegex(RuntimeError, "didn't open"):
                desk.choose_tab("One")

        table, at = [["old", "1"], ["older", "2"]], [0, 0]
        def spot(grid, row, column): return row - 1, column
        def letters(box, text): table[at[0]][at[1]] = text.strip("\b")
        def press(name):
            if "Remove" in name:
                table.pop(at[0])
            if "Add" in name or not table:
                table.append(["", ""])
        desk.form, desk._children, desk.cell_spot = lambda: {"hwnd": 5}, lambda h: ["TValueListEditor", "TInplaceEditList"], spot
        desk.click, desk._letters, desk.press_button = lambda where: at.__setitem__(slice(None), where), letters, press
        inside = mock.Mock(name="toolset", grid=lambda h: {"rows": len(table) + 1})
        inside.name = lambda thing: "vlConditionParameters"
        desk.inside = lambda: nullcontext(inside)
        with mock.patch.object(tables, "win32gui") as gui, mock.patch.object(background, "ask"), \
                mock.patch.object(toolset_window, "control_text", lambda box: table[at[0]][at[1]]):
            gui.GetClassName.side_effect = lambda h: h
            self.assertEqual(desk.set_parameters({"sVar": "MET", "nValue": 1}), {"sVar": "MET", "nValue": "1"})
            self.assertEqual(table, [["sVar", "MET"], ["nValue", "1"]])
            self.assertEqual(desk.set_parameters({}), {})
            with self.assertRaises(ValueError):
                desk.set_parameters({"a=b": "1"})


if __name__ == "__main__":
    unittest.main()
