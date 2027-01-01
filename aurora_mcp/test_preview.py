"""Tests of the preview page: what is written for it, its two servers, plans of areas, and the tools that show before they make. Without the game, a toolset or a window"""
import base64
import contextlib
import functools
import http.client
import io
import itertools
import json
import math
import os
import re
import shutil
import socket
import struct as raw_bytes
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
from pathlib import Path
from unittest import mock

import gamemodels
import test_harness as base  # first: it keeps the tests away from the user's own files
from nwn import gff
from PIL import Image

import aurora_mcp
import browser
import changes
import digests
import doll
import flags
import following
import hakbox
import jobs
import land
import modelbox
import modeltext
import pageserver
import palette
import people
import plans
import scenes
import settings
import shelf
import stage
import terrain
import tryout
import walk
import wardrobe
import whereto

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import pretend_hex

HERE = Path(__file__).resolve().parents[1] / "previewer"
FLOOR = """beginwalkmeshgeom t
  position 0 0 0
  orientation 0 0 0 0
  verts 6
    -5 -5 0
    0 -5 0
    0 5 0
    -5 5 0
    5 -5 {up}
    5 5 {up}
  faces 4
    0 1 2 1 0 0 0 3
    0 2 3 1 0 0 0 3
    1 4 5 1 0 0 0 {kind}
    1 5 2 1 0 0 0 {kind}
"""
KINDS = b"2DA V2.0\n\n  Label Walk\n3 Grass 1\n7 Nonwalk 0\n"


def picture(alpha=None, color=(120, 90, 60)):
    """32 x 32 dots. alpha: a list for the columns, or None"""
    page = Image.new("RGBA", (32, 32), (*color, 255))
    if alpha:
        page.putalpha(Image.frombytes("L", (len(alpha), 1), bytes(alpha)).resize((32, 32), Image.Resampling.NEAREST))
    return modelbox.tga(page)


def box(name, low, high, bitmap="wall", parent=None, group=1, **values):
    """A node with six sides"""
    node = modeltext.Node("trimesh", name, parent)
    node.values |= {"bitmap": [bitmap], "render": [1], **{key: value if isinstance(value, list) else [value] for key, value in values.items()}}
    spots = [[(low, high)[n >> i & 1][i] for i in range(3)] for n in range(8)]
    faces = []
    for side, (a, b, c, d) in enumerate(((0, 4, 6, 2), (1, 3, 7, 5), (0, 1, 5, 4), (2, 6, 7, 3), (0, 2, 3, 1), (4, 5, 7, 6))):
        faces += [[a, b, c, group << side if group else 0, a, b, c, 0], [a, c, d, group << side if group else 0, a, c, d, 0]]
    node.tables = {"verts": spots, "tverts": [[n & 1, n >> 1 & 1, 0] for n in range(8)], "faces": faces}
    return node


def dummy(name, parent=None, at=(0, 0, 0), kind="dummy", **values):
    node = modeltext.Node(kind, name, parent)
    node.values |= {"position": list(at), **{key: value if isinstance(value, list) else [value] for key, value in values.items()}}
    return node


def compiled(name, *parts):
    """A tile as the game's own are written. parts: (name, picture, whether it says that it is drawn, its place, [parts that it draws, too])"""
    known, raw, nodes = {}, bytearray(), bytearray(232)
    word = lambda at, form, *values: raw_bytes.pack_into("<" + form, nodes, at, *values)

    def node(name, flags, size):
        at = len(nodes)
        nodes.extend(bytes(size))
        nodes[at + 32:at + 32 + len(name)] = name.encode()
        word(at + 108, "I", flags)
        return at

    root = node(name, 1, 112)
    for label, shown, drawn, place, others in parts:
        at = node(label, 33, 112 + 512)
        spots = [tuple((n >> i & 1) * 1.0 for i in range(3)) for n in range(8)]
        corners = [(a, b, c) for side in ((0, 4, 6, 2), (1, 3, 7, 5), (0, 1, 5, 4), (2, 6, 7, 3), (0, 2, 3, 1), (4, 5, 7, 6)) for a, b, c in (side[:3], (side[0], *side[2:]))]
        known[label] = place, spots, corners, at + 112, drawn, others, shown
        mesh = at + 112
        word(at + 84, "3I", len(nodes), 1, 1)
        word(at + 96, "3I", len(nodes) + 12, 4, 4)
        nodes.extend(raw_bytes.pack("<iHHHbx4f", 8, 1, 0, 1, 3, 0.0, *place))
        word(mesh + 8, "3I", len(nodes), 12, 12)
        for face in corners:
            nodes.extend(raw_bytes.pack("<4fI6H", 0, 0, 1, 0, 0, 0, 0, 0, *face))
        word(mesh + 108, "I", drawn)
        nodes[mesh + 120:mesh + 120 + len(shown)] = shown.encode()
    children = len(nodes)
    for place, spots, corners, mesh, *_ in known.values():
        nodes.extend(raw_bytes.pack("<I", mesh - 112))
    word(root + 72, "3I", children, len(known), len(known))
    for place, spots, corners, mesh, drawn, others, _ in known.values():
        spots, corners = list(spots), list(corners)
        for other in others:  # their corners as seen from this part
            there, more, faces = known[other][:3]
            corners += [tuple(c + len(spots) for c in face) for face in faces]
            spots += [tuple(p + a - b for p, a, b in zip(spot, there, place)) for spot in more]
        word(mesh + 404, "3I", len(nodes), 1, 1)
        word(mesh + 416, "3I", len(nodes) + 4, 1, 1)
        nodes.extend(raw_bytes.pack("<2I", 3 * len(corners), len(raw)))
        nodes[mesh + 436] = 3
        raw.extend(b"".join(raw_bytes.pack("<3H", *face) for face in corners))
        word(mesh + 448, "2H", len(spots), 1)
        for at, rows in ((444, spots), (452, [spot[:2] for spot in spots]), (468, ())):
            word(mesh + at, "I", len(raw) if rows else 0xFFFFFFFF)
            raw.extend(b"".join(raw_bytes.pack(f"<{len(row)}f", *row) for row in rows))
    nodes[8:8 + len(name)] = name.encode()
    word(72, "2I", root, 1 + len(known))
    nodes[114] = 2
    word(164, "f", 1.0)
    return raw_bytes.pack("<3I", 0, len(nodes), len(raw)) + bytes(nodes) + bytes(raw)


def model(name, *nodes, moves=(), over="null", scale=1.0):
    whole = modeltext.Model(name, "other", over, scale)
    whole.nodes = [dummy(name)]
    for node in nodes:
        node.parent = node.parent or name
        whole.nodes.append(node)
    whole.moves = list(moves)
    return modeltext.write(whole)


def told(data):
    """What a .glb says about itself, and its numbers by the number of the accessor"""
    kind, version, size, long = raw_bytes.unpack("<4sIII", data[:16])
    assert (kind, version, size) == (b"glTF", 2, len(data))
    what, rest = json.loads(data[20:20 + long]), data[28 + long:]

    def numbers(at):
        about = what["accessors"][at]
        view, form = what["bufferViews"][about["bufferView"]], {5126: "f", 5125: "I", 5123: "H"}[about["componentType"]]
        wide = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[about["type"]]
        flat = raw_bytes.unpack_from(f"<{about['count'] * wide}{form}", rest, view["byteOffset"])
        return [flat[i:i + wide] for i in range(0, len(flat), wide)]
    return what, numbers


def hills():
    """The tileset of the other tests, as it would be in the game"""
    made = terrain.Tileset(base.hill_set())
    made.file, made.title, made.haks = "thill", "Hills", ()
    made.usual["default"] = "Grass"
    made.entries = [{"path": ["Features", made.groups[n]["name"]], "group": n} for n in range(len(made.groups))]
    return made


def snapping():
    """A trunk whose lid snaps open and shut again within two pictures while it only stands there, and opens well"""
    def lid(name, turns):
        turned = modeltext.Node("dummy", "lid", "trunk")
        turned.tables = {"orientationkey": [[n / 30, 1, 0, 0, turns(n)] for n in range(31)]}
        return modeltext.Move(name, 1.0, 0.25, "trunk", [], [modeltext.Node("dummy", "trunk", None), turned])
    moves = [lid("default", lambda n: 1.2 if n == 15 else 0.1 * n / 30), lid("open", lambda n: 1.2 * n / 30)]
    return {"placeables.2da": b"2DA V2.0\n\n ModelName\n0 trunk\n", "trunk.mdl": model("trunk", box("all", (-1, -1, 0), (1, 1, 1)), box("lid", (-1, 0, 0), (1, 2, 0.2)), moves=moves)}


class Tried(unittest.TestCase):
    """A small game of its own, which lies in self.game"""
    call, setUp_, tearDown_ = base.Tests.call, base.Tests.setUp, getattr(base.Tests, "tearDown", lambda self: None)

    def setUp(self):
        self.setUp_()
        self.folder, self.game = self.dir / "stage", {"wall.tga": picture(), "ttr01__ref01.tga": picture(color=(200, 200, 220)), "surfacemat.2da": KINDS}
        for name in (modulus for modulus in ("stage", "walk", "plans", "tilebook", "hakbox", "jobs") if hasattr(sys.modules[modulus], "found_file")):
            self.enterContext(mock.patch.object(sys.modules[name], "found_file", self.found))
        for cached in (walk.solid, walk.floor, walk.sheet, walk.footprint):
            cached.cache_clear()
            self.addCleanup(cached.cache_clear)
        self.enterContext(mock.patch.object(scenes.Stage, "person", lambda on: "models/somebody.glb"))

    def tearDown(self):
        self.tearDown_()

    def found(self, name, haks=()):
        if name.lower() not in self.game:
            raise ValueError(f"There is no {name}")
        return self.game[name.lower()], "a small game"

    def pictures(self, **files):
        return stage.Pictures(self.folder / "pictures", {name.replace("__", "."): data for name, data in files.items()})

    def stage(self, files=None, own=None):
        return scenes.Stage(self.folder, (), files or {}, own or {})

    def scene(self, code):
        return json.loads((self.folder / "scenes" / f"{code}.json").read_text("utf-8"))


class Told(Tried):
    """What libraries know about somebody that one doesn't see, and words that only they shall read"""
    def test_the_card_says_it(self):
        self.enterContext(mock.patch.object(scenes, "TELLS", [lambda fields: [("Greets dwarves", fields["says"])] if "says" in fields else []]))
        on, box = self.stage(), ((0, 0, 0), (1, 1, 2))
        guard, cook = (scenes.Piece({"model": "models/x.glb", "name": name}, *box, [["Height", "1.80 m"]], tells=scenes.told_of(fields)) for name, fields in (("Guard", {"says": "Hail!"}), ("Cook", {})))
        self.assertEqual(self.scene(on.together("one", "One", [guard]))["facts"], [["Height", "1.80 m"], ["Greets dwarves", "Hail!"]])
        self.assertEqual(digests.on_page(self.scene(on.together("three", "One", [guard]))), ["One: 1 other thing", "  told of Guard: Greets dwarves: Hail!"])
        self.assertEqual(self.scene(on.together("two", "Two", [guard, cook]))["facts"], [["Guard", "1.80 m"], ["Cook", "1.80 m"], ["Guard", "Greets dwarves: Hail!"]])

    def test_hidden_words_come_back_where_nobody_lives(self):
        """A library hides its words from all other readers. Without an area for them they are told as every other word is"""
        mark = chr(0xF0041)
        life = shelf.Life(*[lambda *_: ([], {}, [])] * 4, first=lambda who: who.replace("greets dwarves", mark), plain=lambda line: line.replace(mark, "greets dwarves"))
        self.enterContext(mock.patch.object(shelf, "LIVES", [life]))
        lines, _ = aurora_mcp.lines_about("a guard, greets dwarves\na cook")
        self.assertEqual(lines, [f"a guard, {mark}", "a cook"])
        self.assertEqual(aurora_mcp.who_lives(lines, "", "", {})[0], ["a guard, greets dwarves", "a cook"])
        self.enterContext(mock.patch.object(shelf, "LIVES", []))
        self.assertEqual(aurora_mcp.who_lives(["a guard, greets dwarves"], "", "", {})[0], ["a guard, greets dwarves"])


class Models(Tried):
    def test_a_model_that_was_changed_in_override_is_drawn_anew(self):
        """A model is made ready once and kept by its name. Haks were asked for their date, the single files of the user were not"""
        override = self.dir / "override"
        override.mkdir()
        self.enterContext(mock.patch.object(terrain, "loose_folders", lambda: [override, self.dir / "nowhere"]))
        self.enterContext(mock.patch.dict(terrain.loose, {"seen": -9.0, "sign": ()}))
        files, (small, large) = override / "crate.mdl", (model("crate", box("wood", (0, 0, 0), (wide, wide, 1))) for wide in (1, 3))

        def drawn(data):
            files.write_bytes(data)
            os.utime(files, (1_000_000_000 + len(seen), 1_000_000_000 + len(seen)))
            self.game["crate.mdl"], terrain.loose["seen"] = data, time.monotonic() - 3  # more than two seconds later
            seen.append(self.stage().model("crate"))
            return seen[-1]

        seen, listed = [], mock.Mock()
        self.enterContext(mock.patch.object(terrain, "game_files", listed))
        first = drawn(small)
        self.assertEqual(self.stage().model("crate"), first)  # nothing has changed: the kept one
        again = listed.cache_clear.call_count
        second = drawn(large)
        self.assertNotEqual(first[0], second[0])
        self.assertGreater(second[1]["size"][1][0], first[1]["size"][1][0] * 2)
        self.assertGreater(listed.cache_clear.call_count, again)  # and a new file is found, not only a changed one
        files.unlink()
        terrain.loose["seen"] = time.monotonic() - 3
        gone = terrain.loose_sign()
        self.assertEqual([one[1] for one in gone], [0])

    def test_a_picture_is_laid_on_as_the_game_does(self):
        half = [0, 255] * 8
        self.game |= {"holes.tga": picture(half), "glass.tga": picture([90, 140] * 8), "metal.tga": picture([90, 140] * 8), "fire.tga": picture([90, 140] * 8), "fire.txi": b"blending additive\r\n",
                      "ice.tga": picture([90, 140] * 8), "ice.txi": b"envmaptexture sky\r\n", "sky.tga": picture(color=(10, 20, 250)), "sea.tga": picture(), "sea.txi": b"proceduretype arturo\n",
                      "new.mtr": b"// x\ntexture0 wall\n"}
        on = self.pictures()
        self.assertEqual([on.look(name, hint).kind for name, hint in (("wall", False), ("holes", False), ("glass", False), ("glass", True), ("fire", True), ("new", False))],
                         ["plain", "holes", "clear", "clear", "add", "plain"])
        self.assertEqual((on.look("new").file, on.look("WALL").file), (on.look("wall").file,) * 2)
        self.assertTrue(on.look("holes").file.endswith(".png") and on.look("wall").file.endswith(".jpg"))
        shiny, ice = on.look("metal", mirrors="ttr01__ref01"), on.look("ice")
        self.assertEqual([(look.kind, look.around, look.mirror[-6:]) for look in (shiny, ice)], [("shiny", on.look("ttr01__ref01").file, "_m.jpg"), ("shiny", on.look("sky").file, "_m.jpg")])
        with Image.open(self.folder / "pictures" / shiny.mirror) as page:  # what lets less through mirrors less
            self.assertGreater(page.getpixel((0, 0))[0] if isinstance(page.getpixel((0, 0)), tuple) else page.getpixel((0, 0)), 150)
        self.assertTrue(on.look("sea").flows)
        self.assertEqual([on.look(name) for name in ("nowhere", "null", "")], [None] * 3)
        with mock.patch.object(stage, "read_picture", side_effect=AssertionError("it lies there already")):
            self.assertEqual(self.pictures().look("ice"), ice)

    def test_a_model_keeps_everything_it_has(self):
        turn = modeltext.Node("dummy", "arm", "body")
        turn.tables = {"orientationkey": [[0, 0, 0, 1, 0], [1, 0, 0, 1, math.pi / 2]], "positionkey": [[0, 1, 0, 0], [1, 2, 0, 0]]}
        lamp = dummy("lamp", "body", (0, 0, 2), "light", color=[1, 0.5, 0.25], radius=14, ambientonly=0)
        fire = dummy("fire", "arm", (0, 1, 0), "emitter", texture="glow", birthrate=20, colorstart=[1, 0.8, 0], update="Fountain")
        self.game |= {"glow.tga": picture([90, 140] * 8), "thing.mdl": model("thing", box("body", (-1, -1, 0), (1, 1, 2)), dummy("arm", "body", (1, 0, 1)), box("hand", (0, 0, 0), (1, 1, 1), "nowhere", "arm"),
                                                                                 lamp, fire, moves=[modeltext.Move("wave", 1.0, 0.25, "thing", [(0.5, "hit")], [modeltext.Node("dummy", "thing", None), turn])])}
        on = self.pictures()
        whole = on.model("Thing")
        moves = stage.moves_of(whole, on)
        self.assertEqual([(name, seconds) for name, seconds, *_ in moves], [("wave", 1.0)])
        what, numbers = told(stage.exported(whole, on, moves))
        nodes = {node["name"]: node for node in what["nodes"]}
        self.assertEqual(nodes["arm"]["translation"], [1, 0, 1])
        self.assertEqual([what["nodes"][n]["name"] for n in nodes["arm"]["children"]], ["hand", "fire"])
        self.assertEqual((nodes["lamp"]["extras"]["light"]["color"], nodes["lamp"]["extras"]["light"]["radius"]), ([1, 0.5, 0.25], 14))
        self.assertEqual((nodes["fire"]["extras"]["flame"]["file"], nodes["fire"]["extras"]["flame"]["birthrate"]), (on.look("glow", True).file, 20))
        self.assertEqual([image["uri"] for image in what["images"]], [f"../pictures/{on.look('wall').file}"])
        self.assertEqual([m["extras"].get("missing") for m in what["materials"]], [None, "nowhere"])
        first = what["meshes"][nodes["body"]["mesh"]]["primitives"][0]
        self.assertEqual((what["accessors"][first["attributes"]["POSITION"]]["min"], what["accessors"][first["attributes"]["POSITION"]]["max"]), ([-1, -1, 0], [1, 1, 2]))
        self.assertEqual(len(numbers(first["indices"])), 36)
        wave = what["animations"][0]
        self.assertEqual((wave["name"], wave["extras"]["seconds"], wave["extras"]["events"]), ("wave", 1.0, [[0.5, "hit"]]))
        paths = {what["nodes"][c["target"]["node"]]["name"] + " " + c["target"]["path"]: numbers(wave["samplers"][c["sampler"]]["output"]) for c in wave["channels"]}
        self.assertEqual(paths["arm translation"], [(1, 0, 0), (2, 0, 0)])
        self.assertAlmostEqual(paths["arm rotation"][1][2], math.sin(math.pi / 4), 4)

    def test_the_pictures_of_flames_and_mirrors_stay_with_their_model(self):
        for part in ({"flame": {"birthrate": 20, "file": "p1.jpg"}}, {"kind": "shiny", "mirror": "p1.jpg", "around": "p2.jpg"}, {"kind": "clear", "around": ""}):
            words, path = json.dumps({"nodes": [{"name": "glow", "extras": part}], "images": [{"uri": "../pictures/p3.jpg"}]}).encode(), self.dir / "one.glb"
            path.write_bytes(raw_bytes.pack("<4sIII4s", b"glTF", 2, 20 + len(words), len(words), b"JSON") + words)
            self.assertEqual(stage.named_in(path), {"p3.jpg"} | {value for value in (part.get("flame") or part).values() if str(value).startswith("p")})
        self.game["fire.mdl"] = model("fire", dummy("glow", None, (0, 0, 0), "emitter", texture="wall"))
        file, _ = self.stage().model("fire")
        (picture,) = stage.named_in(self.folder / file)
        (self.folder / "scenes").mkdir(exist_ok=True)
        (self.folder / "scenes" / "new-1.json").write_text(json.dumps({"things": [{"model": file}]}))
        long_ago = time.time() - 7200
        for path in self.folder.rglob("*.*"):
            os.utime(path, (long_ago, long_ago))
        browser.tidy(self.folder)
        self.assertTrue((self.folder / "pictures" / picture).exists())
        (self.folder / "pictures" / picture).unlink()  # an older version took it
        self.stage().model("fire")
        self.assertTrue((self.folder / "pictures" / picture).exists())

    def test_a_model_that_lost_a_picture_is_made_anew(self):
        self.game |= {"thing.mdl": model("thing", box("body", (-1, -1, 0), (1, 1, 2)))}
        file, told_ = self.stage().model("thing")
        path = self.folder / file
        lost = self.folder / "pictures" / next(iter(stage.named_in(path)))
        with mock.patch.object(stage, "exported", side_effect=AssertionError("it is there already")):
            self.assertEqual(self.stage().model("thing"), (file, told_))
        lost.unlink()
        self.assertEqual(self.stage().model("thing"), (file, told_))
        self.assertTrue(lost.exists())
        path.write_bytes(path.read_bytes()[:30])  # the computer went off just then
        self.stage().model("thing")
        self.assertEqual(stage.named_in(path), {lost.name})
        old = time.time() - 20000
        os.utime(path, (old, old))
        self.stage().model("thing")
        self.assertLess(time.time() - path.stat().st_mtime, 60)  # it is needed again, so it is not tidied away

    def test_edges_are_hard_or_round_as_the_model_says(self):
        hard, soft = box("a", (0, 0, 0), (1, 1, 1)), box("b", (0, 0, 0), (1, 1, 1))
        for face in soft.tables["faces"]:
            face[3] = 1
        self.assertEqual([len(stage.corners_of(node)[0]) for node in (hard, soft)], [24, 8])
        self.assertTrue(all(abs(max(map(abs, normal)) - 1) < 1e-6 for normal in stage.corners_of(hard)[1]))
        self.assertTrue(all(max(map(abs, normal)) < 0.9 for normal in stage.corners_of(soft)[1]))

    def test_a_tile_becomes_one_piece_for_each_picture(self):
        self.game["roof.tga"] = picture(color=(200, 0, 0))
        self.game["tile.mdl"] = model("tile", box("a", (-5, -5, 0), (5, 5, 1)), box("b", (0, 0, 0), (1, 1, 1), position=[3, 0, 1]), box("c", (0, 0, 2), (1, 1, 3), "roof"), box("d", (0, 0, 0), (9, 9, 9), "null", render=0))
        what, _ = told(stage.exported(self.pictures().model("tile"), self.pictures(), still=True))
        self.assertEqual([len(mesh["primitives"]) for mesh in what["meshes"]], [2])
        spots = [what["accessors"][piece["attributes"]["POSITION"]] for piece in what["meshes"][0]["primitives"]]
        self.assertEqual((spots[0]["max"], spots[0]["count"]), ([5, 5, 2], 48))  # the one without a picture is not there

    def test_a_compiled_tile_joins_what_has_the_same_picture(self):
        """One part draws the others, and these say "render 0". What says so and is drawn by nobody only casts a shadow"""
        file = compiled("tile", ("a", "wall", 1, (0, 0, 0), ["b", "c"]), ("b", "wall", 0, (3, 0, 1), []), ("shade", "wall", 0, (9, 9, 9), []),
                        ("c", "wall", 0, (0, 4, 0), []), ("roof", "roof", 1, (0, 0, 5), []), ("none", "null", 0, (0, 0, 12), []))
        whole = modeltext.read(file)
        for form in (whole, modeltext.read(modeltext.write(whole))):  # as text each part draws itself, or a tile built from it has holes
            self.assertEqual([node.name for node in form.nodes if stage.is_seen(node)], ["a", "b", "c", "roof"])
            self.assertEqual(stage.sized(form), ((0, 0, 0), (4, 5, 6)))
        for data in (file, modeltext.write(whole)):
            found = gamemodels.meshes(data)
            self.assertEqual(([name for name, _ in found].count("wall"), len(found)), (36, 48))
            self.assertEqual(max(max(spot) for _, corners in found for spot, _ in corners), 6)
        self.game["tile.mdl"] = file
        self.assertEqual(told(stage.exported(self.pictures().model("tile"), self.pictures(), still=True))[0]["accessors"][0]["max"], [4, 5, 2])

    def test_what_says_that_it_is_not_drawn_is_not_drawn(self):
        file = model("tile", box("a", (-5, -5, 0), (5, 5, 1)), box("shade", (0, 0, 0), (9, 9, 9), render=0), box("e", (0, 0, 0), (12, 12, 12), "null", render=0))
        self.assertEqual([node.name for node in modeltext.read(file).nodes if stage.is_seen(node)], ["a"])
        self.assertEqual((stage.sized(modeltext.read(file))[1], len(gamemodels.meshes(file))), ((5, 5, 1), 12))

    def test_a_skin_is_where_it_belongs_even_if_it_is_called_like_its_model(self):
        """A sling of the game and the skin in it have the same name. The preview took the place of the one for that of the other and drew it a meter away: alone one saw an empty picture"""
        skin = box("SLING", (0, 0, 0), (1, 1, 1))
        skin.kind, skin.values["position"], skin.tables["weights"] = "skin", [3, 0, 8], [["bone", 1.0]] * len(skin.tables["verts"])
        sling = modeltext.read(model("sling", dummy("bone", None, (0, 0, 0.5)), skin))
        held = modeltext.read(model("body", dummy("rhand", None, (2, 0, 0))))
        stage.joined(held, sling, "rhand")
        for whole in (sling, held):
            what, numbers = told(stage.exported(whole, self.pictures()))
            [bind] = numbers(what["skins"][0]["inverseBindMatrices"])
            self.assertEqual([round(v, 3) for v in bind[12:15]], [3, 0, 7.5])  # from its bone, wherever that is held

    def test_what_is_joined_moves_with_its_joint(self):
        body = modeltext.read(model("body", dummy("torso", None, (0, 0, 1)), dummy("rhand", "torso", (0.5, 0, 0.5))))
        sword = modeltext.read(model("sword", box("blade", (0, 0, 0), (0.1, 0.1, 1))))
        names = stage.joined(body, sword, "rhand", {"metal1": 3})
        blade = next(node for node in body.nodes if node.name == names["blade"])
        self.assertEqual((blade.parent, blade.dyes), ("rhand", {"metal1": 3}))
        self.assertEqual([round(v, 3) for v in stage.whole_places(body)[blade.name.lower()][0]], [0.5, 0, 1.5])
        low, high = stage.sized(body)
        self.assertEqual([round(v, 2) for v in (*low, *high)], [0.5, 0, 1.5, 0.6, 0.1, 2.5])

    def test_movements_come_from_the_model_it_borrows_from(self):
        step = modeltext.Node("dummy", "leg", "big")
        step.tables = {"positionkey": [[0, 0, 0, 1], [1, 0, 0, 2]]}
        walk_, stand = (modeltext.Move(name, 1.0, 0.25, "big", [], [modeltext.Node("dummy", "big", None), step]) for name in ("walk", "stand"))
        self.game["big.mdl"] = model("big", dummy("leg"), moves=[walk_, stand])
        small = modeltext.read(model("small", dummy("leg"), over="big", scale=0.5))
        moves = {name: changes for name, _, _, changes in stage.moves_of(small, self.pictures(), {"walk", "run"})}
        self.assertEqual([row[1:] for row in moves["walk"]["leg"]["place"]], [(0, 0, 0.5), (0, 0, 1)])
        self.assertEqual(list(moves), ["walk"])


class Figures(Tried):
    """People that are put together from parts"""
    def setUp(self):
        super().setUp()
        joints = [dummy("rootdummy", None, (0, 0, 1)), *(dummy(name, "rootdummy", at) for name, at in (("torso_g", (0, 0, 0.2)), ("rhand", (0.5, 0, 0)), ("lhand", (-0.5, 0, 0)), ("lforearm", (-0.4, 0, 0)), ("tail", (0, -0.1, 0))))]
        joints += [dummy("head_g", "torso_g", (0, 0, 0.5)), dummy("wings", "torso_g", (0, -0.2, 0.3))]
        still = modeltext.Move("pause1", 2.0, 0.25, "pmh0", [], [modeltext.Node("dummy", "pmh0", None)])
        self.game |= {"pmh0.mdl": model("pmh0", *joints, moves=[still, modeltext.Move("walk", 1.0, 0.25, "pmh0", [], [modeltext.Node("dummy", "pmh0", None)])]), "c_ogre.mdl": model("c_ogre", box("all", (-1, -1, 0), (1, 1, 3)), dummy("rhand"), moves=[still])}
        for part in ("chest001", "chest007", "head001", "head012", "robe003"):
            self.game[f"pmh0_{part}.mdl"] = model(f"pmh0_{part}", box(f"{part}_mesh", (-0.2, -0.1, 0), (0.2, 0.1, 0.4)))
        for name in ("helm_004", "wswls_b_011", "wswls_m_011", "wswls_t_021", "wswls_fxhol", "c_wing", "ashto_011"):
            self.game[f"{name}.mdl"] = model(name, box(f"{name}_mesh", (0, 0, 0), (0.1, 0.1, 0.5)))
        table = lambda columns, *rows: f"2DA V2.0\n\n{' '.join(columns)}\n".encode() + "".join(f"{n} {' '.join(row)}\n" for n, row in enumerate(rows)).encode()
        self.tables = {"appearance": table(("LABEL", "RACE", "MODELTYPE", "ENVMAP", "WING_TAIL_SCALE", "HELMET_SCALE_M"), ("Human", "H", "P", "default", "1", "1"), ("Ogre", "c_ogre", "S", "****", "****", "****")),
                       "phenotype": table(("Label", "DefaultPhenoType"), ("Normal", "****")), "wingmodel": table(("LABEL", "MODEL"), ("None", "****"), ("Demon", "c_wing")), "tailmodel": table(("LABEL", "MODEL"), ("None", "****")),
                       "parts_robe": table(("COSTMODIFIER", "HIDECHEST"), *[("0", "0")] * 3, ("0", "1")), "cloakmodel": table(("LABEL", "MODEL"), ("None", "****")), "iprp_visualfx": table(("Name", "ModelSuffix"), *[("1", "x")] * 5, ("1", "hol"))}
        self.tables = {name: hakbox.Table(data) for name, data in self.tables.items()}
        items = {0: {"label": "Longsword", "ItemClass": "WSwLs", "ModelType": 2, "WeaponWield": "****", "WeaponSize": "3"}, 1: {"label": "Tower Shield", "ItemClass": "AShTo", "ModelType": 0, "WeaponWield": "7", "WeaponSize": "4"},
                 16: {"label": "Armor", "ItemClass": "****", "ModelType": 3}, 17: {"label": "Helmet", "ItemClass": "Helm", "ModelType": 1}}
        self.enterContext(mock.patch.object(wardrobe, "base_items", lambda haks=(): items))
        self.on = types.SimpleNamespace(pictures=self.pictures(), haks=(), item=lambda code: None,
                                        row=lambda name, n: {c.upper(): cell for c, cell in zip(self.tables[name].columns, self.tables[name].rows[n])} if 0 <= n < len(self.tables[name].rows) else {})

    def wearing(self, slot, **fields):
        return gff.Struct(slot, **fields)

    def shape(self, **fields):
        made = doll.creature({"Appearance_Type": 0, "Appearance_Head": 1, "BodyPart_Torso": 1} | fields, self.on)
        return made, {node.name.split("#")[0]: node for node in made.model.nodes if stage.is_seen(node)}

    def test_a_body_wears_what_its_file_says(self):
        made, seen = self.shape(Color_Skin=5)
        self.assertEqual((set(seen), made.start, made.mirrors), ({"chest001_mesh", "head001_mesh"}, "pause1", "default"))
        self.assertEqual((seen["head001_mesh"].parent, seen["head001_mesh"].dyes["skin"]), ("head_g", 5))
        plate = self.wearing(doll.CHEST, BaseItem=gff.Int(16), ArmorPart_Torso=gff.Byte(7), Metal1Color=gff.Byte(3))
        made, seen = self.shape(Equip_ItemList=[plate], Appearance_Head=12)
        self.assertEqual((set(seen), seen["chest007_mesh"].dyes["metal1"]), ({"chest007_mesh", "head012_mesh"}, 3))
        self.assertTrue(any("pmh0_pelvis001" in note for note in made.notes))
        item = {name: value for name, value in plate.items()}
        self.on.item = {"red_plate": item}.get
        for own, metal in ({}, 3), ({"Metal1Color": gff.Byte(9)}, 9):  # one of a crowd names the item of all and wears it in a color of their own
            made, seen = self.shape(Equip_ItemList=[self.wearing(doll.CHEST, EquippedRes=gff.ResRef("red_plate"), **own)])
            self.assertEqual((seen["chest007_mesh"].dyes["metal1"], int(item["Metal1Color"])), (metal, 3))
        robe = self.wearing(doll.CHEST, BaseItem=gff.Int(16), ArmorPart_Torso=gff.Byte(7), ArmorPart_Robe=gff.Byte(3))
        self.assertEqual(set(self.shape(Equip_ItemList=[robe])[1]), {"robe003_mesh", "head001_mesh"})  # the robe hides the chest
        helmet = self.wearing(doll.HEAD, BaseItem=gff.Int(17), ModelPart1=gff.Byte(4))
        self.assertEqual(set(self.shape(Equip_ItemList=[helmet])[1]), {"chest001_mesh", "helm_004_mesh"})  # and a helmet the head

    def test_it_holds_its_weapon_and_has_its_wings(self):
        glows = gff.List([gff.Struct(0, PropertyName=gff.Word(83), Subtype=gff.Word(5))])
        sword = self.wearing(doll.RIGHT, BaseItem=gff.Int(0), ModelPart1=gff.Byte(11), ModelPart2=gff.Byte(11), ModelPart3=gff.Byte(21), PropertiesList=glows)
        shield = self.wearing(doll.LEFT, BaseItem=gff.Int(1), ModelPart1=gff.Byte(11))
        made, seen = self.shape(Equip_ItemList=[sword, shield], Wings_New=1)
        self.assertEqual({name: seen[name].parent for name in seen if name[:2] in ("ws", "as", "c_")},
                         {"wswls_b_011_mesh": "rhand", "wswls_m_011_mesh": "rhand", "wswls_t_021_mesh": "rhand", "wswls_fxhol_mesh": "rhand", "ashto_011_mesh": "lforearm", "c_wing_mesh": "wings"})
        self.assertEqual(doll.fighting({doll.RIGHT: sword, doll.LEFT: shield})[0], "1hreadyr")
        self.assertEqual(doll.fighting({doll.RIGHT: sword, doll.LEFT: sword})[0], "2wreadyr")
        self.assertEqual(doll.fighting({})[0], "nwreadyr")

    def test_a_monster_is_one_model_and_a_wrong_look_is_told(self):
        made = doll.creature({"Appearance_Type": 1}, self.on)
        self.assertEqual((made.look, made.start, made.mirrors, len([n for n in made.model.nodes if stage.is_seen(n)])), ("Ogre", "pause1", "", 1))
        with self.assertRaisesRegex(ValueError, "no look 7"):
            doll.creature({"Appearance_Type": 7}, self.on)

    def test_a_thing_lies_in_the_inventory_as_the_game_puts_it_together(self):
        """All boots had the same picture, and an amulet was as wide as it is tall: only one file was looked for, and nobody asked how many squares it takes"""
        page = lambda color, *box, size=(64, 128): modelbox.tga((made := Image.new("RGBA", size), made.paste(color, box))[0])
        self.game |= {"iit_boots_b_003.tga": page((200, 0, 0, 255), 0, 40, 64, 64), "iit_boots_m_004.tga": page((0, 200, 0, 255), 0, 20, 64, 44), "iit_boots_t_005.tga": page((0, 0, 200, 255), 0, 0, 64, 24),
                      "iit_boots.tga": page((9, 9, 9, 255), 0, 0, 64, 64), "iit_neck_007.tga": page((200, 200, 0, 255), 0, 0, 32, 64, size=(64, 64)), "iit_bag.tga": page((90, 60, 0, 255), 0, 0, 64, 64, size=(64, 64)),
                      "icloak_m_254.tga": page((120, 0, 0, 255), 0, 0, 64, 96)}
        items = {n: {"label": label, "ItemClass": kind, "ModelType": made, "InvSlotWidth": wide, "InvSlotHeight": high, "DefaultIcon": "iIT_Bag"} for n, (label, kind, made, wide, high) in enumerate(
            (("boots", "it_boots", "2", "2", "2"), ("amulet", "it_neck", "0", "1", "2"), ("largebox", "it_box", "0", "2", "2"), ("cloak", "cloak", "1", "2", "3")))}
        self.enterContext(mock.patch.object(wardrobe, "base_items", lambda haks=(): items))
        thing = lambda kind, **parts: {"BaseItem": gff.Int(kind)} | {name: gff.Byte(n) for name, n in parts.items()}
        boots, amulet, bag = (doll.lying(one, self.on) for one in (thing(0, ModelPart1=3, ModelPart2=4, ModelPart3=5), thing(1, ModelPart1=7), thing(2, ModelPart1=9)))
        self.assertEqual((boots.size, [boots.getpixel((30, y))[:3] for y in (10, 22, 42, 60)]), ((64, 64), [(0, 0, 200), (0, 0, 200), (0, 200, 0), (200, 0, 0)]))  # the top lies over the rest
        self.assertEqual((amulet.size, bag.getpixel((5, 5))[:3]), ((32, 64), (90, 60, 0)))  # what has no picture of its own shows that of its kind
        self.assertIsNone(doll.lying({"BaseItem": gff.Int(77)}, self.on))
        with mock.patch.object(self.on, "row", lambda table, row: {"ICON": "254"} if (table, row) == ("cloakmodel", 17) else {}, create=True):  # every cloak of an own shape was the same dark one in all lists
            self.assertEqual(doll.lying(thing(3, ModelPart1=17), self.on).getpixel((30, 30))[:3], (120, 0, 0))
        card = self.stage().carried(thing(1, ModelPart1=7), "Amulet").thing
        self.assertEqual((card["wide"], card["high"], (self.folder / "pictures" / card["card"]).is_file()), (0.2, 0.4, True))


class Scenes(Tried):
    def test_who_was_seen_in_one_step_is_not_put_together_again_in_the_next(self):
        """Each step of a wish has a Stage of its own, and people take most of its time"""
        made, file = [], "models/ann.glb"

        def kept(on, model, moves=(), mirrors=""):
            (on.folder / file).write_bytes(b"glb")
            return file, ((0, 0, 0), (1, 1, 2))
        ann, coat = {"Appearance_Type": 6, "Equip_ItemList": [gff.Struct(2, EquippedRes=gff.ResRef("coat"))]}, lambda color: {"coat.uti": bytes([color])}
        self.enterContext(mock.patch.object(scenes, "DOLLS", {}))
        with mock.patch.object(doll, "creature", lambda *_: made.append(1) or doll.Doll(None, [("pause1",)], "pause1", "Human", "", [])), mock.patch.object(scenes.Stage, "kept", kept), mock.patch.object(scenes.Stage, "whole", lambda *_: True):
            seen = lambda own=None, files=None, **more: (self.stage(files, own).creature(ann | more).thing["model"], len(made))[1]
            self.assertEqual([seen(coat(1)), seen(coat(1)), seen(coat(1) | {"yard.git": b"other"})], [1, 1, 1])
            self.assertEqual([seen(coat(2)), seen(coat(1), {"pmh0_head001.mdl": b"new"}), seen(coat(1), Gender=1), seen(coat(1))], [2, 3, 4, 4])  # another coat, head, or somebody else
            (self.folder / file).unlink()  # tidied away
            self.assertEqual(seen(coat(1)), 5)

    def test_things_stand_side_by_side(self):
        on = self.stage()
        make = lambda name, wide, high: scenes.Piece({"model": f"models/{name}.glb", "name": name}, (-wide / 2, -0.5, 0), (wide / 2, 0.5, high), [["Size", str(wide)]], [f"{name} is new"])
        scene = self.scene(on.together("Two Things", "Two things", [make("box", 1, 1), make("chest", 2, 1.5)], "a box and a chest", number=4))
        (left, _, _), (right, _, _) = (thing["at"] for thing in scene["things"])
        self.assertGreater(right - left, 1.5)  # they don't touch
        self.assertAlmostEqual(left - 0.5, -(right + 1), 2)  # and their middle is the middle
        self.assertEqual((scene["state"], scene["number"], [tag[3] for tag in scene["tags"]], scene["facts"], scene["notes"]),
                         ("preview", 4, ["box", "chest"], [["box", "1"], ["chest", "2"]], ["box is new", "chest is new"]))
        alone = self.scene(on.together("box", "Box", [make("box", 1, 1)]))
        self.assertEqual((alone["facts"], "tags" in alone, alone["things"][0]["at"]), ([["Size", "1"]], False, [0, 0, 0]))

    def test_the_portrait_of_somebody_is_shown_with_them(self):
        self.game |= {"portraits.2da": b"2DA V2.0\n\n BaseResRef Sex\n0 **** 4\n1 hu_m_01_ 0\n", "po_hu_m_01_h.tga": picture(), "po_own_1234_m.tga": picture(color=(20, 90, 200))}
        on = self.stage()
        king, maid, dog = (on.portrait({"PortraitId": number, "Portrait": name}) for number, name in ((1, ""), (0xFFFF, "po_own_1234_"), (0, "")))  # by its row, by its name, and none
        self.assertTrue(all((self.folder / one).is_file() for one in (king, maid)) and king != maid and not dog)
        self.assertEqual([on.portrait({"PortraitId": number, "Portrait": name}) for number, name in ((9, ""), (0xFFFF, "po_nobody_"), (0xFFFF, ""))], ["", "", ""])
        some = [scenes.Piece({"model": f"models/{name}.glb", "name": name}, (-0.3, -0.3, 0), (0.3, 0.3, 1.8), [["Height", "1.80 m"]], portrait=face) for name, face in (("King", king), ("Dog", ""))]
        self.assertEqual(self.scene(on.together("both", "Both", some))["facts"], [["King", "1.80 m", "", king], ["Dog", "1.80 m"]])
        self.assertEqual(self.scene(on.together("king", "King", some[:1]))["facts"], [["", "", "", king], ["Height", "1.80 m"]])

    def test_the_sun_stands_where_the_game_has_it(self):
        outside, inside = types.SimpleNamespace(interior=False), types.SimpleNamespace(interior=True)
        lights, fixed = scenes.lights_of(None, outside)
        self.assertEqual((fixed, lights["day"]["from"], lights["day"]["shade"], lights["day"]["around"]), (False, [4000, 7000, -4500], 0.5, "#323264"))
        are = {"SunAmbientColor": 0x102030, "SunDiffuseColor": 0x0000FF, "MoonAmbientColor": 0, "MoonDiffuseColor": 0x00FF00, "DayNightCycle": 1, "SunShadows": 1, "MoonShadows": 0, "ShadowOpacity": 70}
        lights, fixed = scenes.lights_of(are, outside)
        self.assertEqual([(lights[name]["around"], lights[name]["sun"], lights[name]["shade"]) for name in ("day", "night")], [("#302010", "#ff0000", 0.7), ("#000000", "#00ff00", 0)])
        self.assertFalse(fixed)
        lights, fixed = scenes.lights_of(are | {"DayNightCycle": 0, "IsNight": 1}, inside)
        self.assertEqual((fixed, lights["day"]["sun"], lights["day"]["shade"]), (True, "#00ff00", 0))
        self.assertEqual(scenes.lights_of(None, inside)[0]["day"]["shade"], 0)

    def test_a_player_sees_no_farther_than_the_area_lets_them(self):
        """All is fog where the clip distance ends, and nothing is drawn behind it. Whoever looks at a whole area from far away sees no fog: the page takes care of that"""
        are = {"FogClipDist": 60.0, "SunFogAmount": 10, "SunFogColor": 0x102030, "MoonFogAmount": 100, "MoonFogColor": 0, "DayNightCycle": 1}
        lights, _ = scenes.lights_of(are, types.SimpleNamespace(interior=False))
        self.assertEqual(lights["day"]["fog"], {"color": "#302010", "from": 45, "to": 60, "sky": False})
        self.assertEqual((lights["night"]["fog"]["color"], lights["night"]["fog"]["from"]), ("#000000", 0))  # so thick that it begins at the eye
        self.assertEqual(scenes.haze(are | {"SkyBox": 1}, "Sun"), {"color": "#302010", "from": 135, "to": 150, "sky": True})
        self.assertEqual(scenes.haze({}, "Moon")["to"], 45)  # what an area has that says nothing
        self.assertNotIn("fog", scenes.lights_of(None, types.SimpleNamespace(interior=True))[0]["day"])

    def test_an_area_has_its_tiles_lamps_and_things(self):
        self.game |= {"a.mdl": model("a", box("ground", (-5, -5, -1), (5, 5, 0)), dummy("aml1", None, (3, 1, 2), "light", radius=14, color=[0, 0, 0]), dummy("asl1", None, (0, 4, 1))),
                      "b.mdl": model("b", box("ground", (-5, -5, -1), (5, 5, 0))), "fx_flame01.mdl": model("fx_flame01", dummy("fire", None, (0, 0, 0), "emitter", texture="wall")), "barrel.mdl": model("barrel", box("all", (-1, -1, 0), (1, 1, 2)))}
        files = {"lightcolor.2da": b"2DA V2.0\n\n RED GREEN BLUE\n0 0 0 0\n1 1.5 1 0.5\n", "placeables.2da": b"2DA V2.0\n\n ModelName LightColor LightOffsetX LightOffsetY LightOffsetZ\n0 barrel **** 0 0 0\n1 barrel 1 0 0 2\n"}
        tiles = gff.List([gff.Struct(1, Tile_ID=gff.Int(n), Tile_Orientation=gff.Int(turn), Tile_Height=gff.Int(up), Tile_MainLight1=gff.Byte(1), Tile_SrcLight1=gff.Byte(1)) for n, turn, up in ((0, 0, 0), (0, 1, 1), (1, 0, 0), (9, 0, 0))])
        are = {"Width": 2, "Height": 2, "Tile_List": tiles, "DayNightCycle": 1}
        thing = gff.Struct(9, Appearance=gff.Dword(1), X=gff.Float(12), Y=gff.Float(3), Z=gff.Float(5), Bearing=gff.Float(math.pi / 2), Tag=gff.CExoString("KEG"), VisTransformList=scenes.sized(times=1.5))
        broken = gff.Struct(9, Appearance=gff.Dword(8), X=gff.Float(1), Y=gff.Float(1), Z=gff.Float(0), Tag=gff.CExoString("GHOST"))
        tileset = terrain.Tileset(base.SET)
        tileset.file, tileset.title = "ttest", "Test"
        scene = self.scene(self.stage(files).area("yard", "Yard", are, {"Placeable List": [thing, broken]}, tileset))
        self.assertEqual(sorted(spot for tile in scene["tiles"] for spot in tile["spots"]), [[5, 5, 0, 0], [5, 15, 0, 0], [15, 5, tileset.step, 1]])
        self.assertEqual([lamp[:3] for lamp in scene["lamps"]], [[8, 6, 2], [14, 8, 2 + tileset.step], [12, 3, 7]])  # the second tile is turned by a quarter, the last lamp is the keg's
        self.assertEqual((scene["lamps"][0][3:], [t["start"] for t in scene["things"] if "fx" not in t.get("name", "")][:1]), ([1.5, 1, 0.5, 14], ["1"]))
        keg = scene["things"][-1]
        self.assertEqual((keg["at"], keg["turn"], keg["scale"], keg["name"], keg.keys() & {"lamp", "tilt", "off"}), ([12, 3, 5], 90, [1.5] * 3, "KEG", set()))
        self.assertEqual(scene["notes"], ["GHOST: placeables.2da has no look 8"])
        self.assertEqual(scene["facts"], [["Size", "2 × 2 tiles"], ["Tileset", "Test"]])
        self.assertNotIn("eye", scene)
        on = self.stage(files)
        on.creature = lambda fields, moves=(): scenes.Piece({"model": "models/somebody.glb"}, (0, 0, 0), (1, 1, 2), [], [])
        seen = self.scene(on.area("yard", "Yard", are, {}, tileset, (4, 5, 0, 90), 24))
        self.assertEqual((seen["eye"], seen["shot"]), ([4, 5, 0, 90, 24, 13], [960, 600]))  # from behind somebody who stands there
        self.assertEqual([(thing["at"], thing["turn"]) for thing in seen["things"] if thing["model"] == "models/somebody.glb"], [([4, 5, 0], 90)])
        middle = {"at": [4, 5, 0], "points": [[4, 5, 1]]}
        seen = self.scene(on.area("yard", "Yard", are, {}, tileset, (4, 5, 0, 90), 24, heart=middle))
        self.assertEqual((seen["heart"], [thing for thing in seen["things"] if thing["model"] == "models/somebody.glb"]), (middle, []))  # the page looks for the best spot, and nobody else stands there
        for stands, many in ((None, 2), ((4, 5, 0, 90), 3)):  # rock with nothing in it is left out when one looks from above, but hides what is behind it from a player
            on = self.stage(files)
            on.creature = lambda fields, moves=(): scenes.Piece({"model": "models/somebody.glb"}, (0, 0, 0), (1, 1, 2), [], [])
            on.model = lambda name, still=False, made=on.model: (lambda file, about: (file, about | {"void": name.lower() == "b"}))(*made(name, still))
            self.assertEqual(sum(len(tile["spots"]) for tile in self.scene(on.area("yard", "Yard", are, {}, tileset, stands))["tiles"]), many)

    def test_who_is_not_there_yet_is_shown_pale(self):
        """The page showed the place of an ambush, and nobody saw before the yes who will come out of the dark. Whoever stands there and looks sees none of them, for they aren't there"""
        self.game |= {"a.mdl": model("a", box("ground", (-5, -5, -1), (5, 5, 0))), "goblin.utc": base.template("UTC ", FirstName="Goblin", Appearance_Type=gff.Word(1)), "king.utc": base.template("UTC ", FirstName="Old King", Appearance_Type=gff.Word(1))}
        coming = [("goblin", 2, 3, 0, 90, "Ambush 1, at once"), ("goblin", 4, 3, 0, 90, "Ambush 1, at once"), ("king", 3, 4, 0.5, -30, "Ambush 1, 20 seconds later"), ("goblin", 15, 5, 0, 0, "Ambush 1, at once"), ("kraken", 15, 6, 0, 0, "Ambush 1, at once")]
        self.enterContext(mock.patch.object(scenes, "COMES", [lambda git: coming if git.get("TriggerList") else []]))
        on, tileset = self.stage(), terrain.Tileset(base.SET)
        on.creature = lambda fields, name="", moves=None, start="": scenes.Piece({"model": f"models/{name}.glb", "name": name, "turn": 180, "looks": 180}, (0, 0, 0), (1, 1, 2), [], [])
        tileset.file, tileset.title = "ttest", "Test"
        are = {"Width": 2, "Height": 1, "Tile_List": gff.List([gff.Struct(1, Tile_ID=gff.Int(0), Tile_Orientation=gff.Int(0), Tile_Height=gff.Int(0)) for _ in range(2)])}
        drawn = lambda git, *given, **more: self.scene(on.area("yard", "Yard", are, git, tileset, *given, **more))
        scene = drawn({"TriggerList": [gff.Struct(1)]})
        later = [thing for thing in scene["things"] if thing.get("comes")]
        self.assertEqual([(thing["is"], thing["at"], thing["turn"], thing["looks"]) for thing in later], [(["coming", "goblin", ""], [2, 3, 0], 90, 90), (["coming", "goblin", ""], [4, 3, 0], 90, 90), (["coming", "king", ""], [3, 4, 0.5], -30, 330),
                                                                                                          (["coming", "goblin", ""], [15, 5, 0], 0, 0)])
        self.assertEqual(scene["tags"], [[3, 3, 0, "Ambush 1, at once: 2 × Goblin"], [3, 4, 0.5, "Ambush 1, 20 seconds later: Old King"], [15, 5.5, 0, "Ambush 1, at once: Goblin, kraken"]])  # those far apart have words of their own
        self.assertEqual(scene["facts"][2:], [["Pale: not there yet", "Ambush 1, at once: 3 × Goblin, kraken"], ["", "Ambush 1, 20 seconds later: Old King"]])
        self.assertEqual(scene["notes"], ["kraken, who would come: no creature has that name"])
        self.assertEqual(digests.on_page(scene), ["Yard: 4 who will come", "  Goblin, Ambush 1, at once: at 2.0 3.0, looks to 90°", "  Goblin, Ambush 1, at once: at 4.0 3.0, looks to 90°", "  Old King, Ambush 1, 20 seconds later: at 3.0 4.0, looks to 330°",
                                                  "  Goblin, Ambush 1, at once: at 15.0 5.0, looks to 0°", "  told there: kraken, who would come: no creature has that name"])
        for other in (drawn({}), drawn({"TriggerList": [gff.Struct(1)]}, coming=False), drawn({"TriggerList": [gff.Struct(1)]}, (4, 5, 0, 90), 24)):
            self.assertEqual(([thing for thing in other.get("things", ()) if thing.get("comes")], "tags" in other, len(other["facts"])), ([], False, 2))
        coming[:] = [("goblin", n % 5, 5, 0, 0, "Ambush 1, at once") for n in range(scenes.CROWD + 6)] + [("king", 18, 5, 0, 0, "Ambush 1, 20 seconds later")]
        scene = drawn({"TriggerList": [gff.Struct(1)]})  # one of the game's own areas would bring 288
        self.assertEqual((sum("comes" in thing for thing in scene["things"]), [words for *_, words in scene["tags"]]), (scenes.CROWD, [f"Ambush 1, at once: {scenes.CROWD + 6} × Goblin"]))
        self.assertEqual([words for _, words in scene["facts"][3:]], ["Ambush 1, 20 seconds later: Old King", "7 of them are not drawn"])

    def test_an_area_has_the_sky_that_a_player_sees(self):
        """The page drew none, so nobody saw before the yes what hangs over an area, or that it is black behind the last tile"""
        self.game |= {"a.mdl": model("a", box("ground", (-5, -5, -1), (5, 5, 0))), **{f"sky_{time}.mdl": model(f"sky_{time}", box("dome", (-9, -9, 0), (9, 9, 9))) for time in ("day", "dusk", "night")}}
        files = {"lightcolor.2da": b"2DA V2.0\n\n RED GREEN BLUE\n0 0 0 0\n", "skyboxes.2da": b"2DA V2.0\n\n LABEL STRING_REF CYCLICAL DAWN DAY DUSK NIGHT\n0 None **** 0 **** **** **** ****\n1 Own **** 1 SKY_day SKY_day SKY_dusk SKY_night\n2 Lost **** 1 gone gone gone sky_night\n"}
        on, day = self.stage(files), {"SkyBox": 1, "DayNightCycle": 1}
        self.assertEqual(on.skies(day), {"day": "sky_day", "dusk": "sky_dusk", "night": "sky_night"})
        self.assertEqual([on.skies(day | {"DayNightCycle": 0, "IsNight": night}) for night in (0, 1)], [dict.fromkeys(("day", "dusk", "night"), name) for name in ("sky_day", "sky_night")])  # there the hour never changes
        self.assertEqual([on.skies({"SkyBox": n, "DayNightCycle": 1}) for n in (0, 9)] + [on.skies({}), self.stage({}).skies(day)], [{}] * 4)
        self.assertEqual([*on.domes({"SkyBox": 2, "DayNightCycle": 1})], ["night"])  # what is missing is no sky, as in the game
        tileset = terrain.Tileset(base.SET)
        tileset.file, tileset.title = "ttest", "Test"
        are = {"Width": 1, "Height": 1, "Tile_List": gff.List([gff.Struct(1, Tile_ID=gff.Int(0), Tile_Orientation=gff.Int(0), Tile_Height=gff.Int(0))])}
        light = self.scene(on.area("yard", "Yard", are | day, {}, tileset))["light"]
        self.assertEqual(len({light[time]["dome"] for time in ("day", "dusk", "night")}), 3)
        self.assertTrue(all((self.folder / one["dome"]).is_file() for one in light.values()), light)
        self.assertFalse(any("dome" in one for one in self.scene(on.area("yard", "Yard", are, {}, tileset))["light"].values()))

    def test_a_thing_can_be_larger_tilted_and_moved(self):
        entry = gff.Struct(9, VisTransformList=scenes.sized())
        self.assertEqual((scenes.adjusted(entry), scenes.adjusted({})), ({}, {}))
        look = entry["VisTransformList"][0]
        look["ScaleZ"]["ValueTo"], look["RotateX"]["ValueTo"], look["TranslateY"]["ValueTo"] = gff.Float(2), gff.Float(-30), gff.Float(0.5)
        self.assertEqual(scenes.adjusted(entry), {"scale": [1, 1, 2], "tilt": [-30, 0, 0], "off": [0, 0.5, 0]})

    def test_an_own_model_without_its_picture_is_told(self):
        table = b"2DA V2.0\n\n ModelName\n0 altar\n"
        mine = {"placeables.2da": table, "altar.mdl": model("altar", box("all", (-1, -1, 0), (1, 1, 1), "lost_picture"))}
        self.assertEqual(self.stage(mine).placeable({"Appearance": 0}, "Altar").notes, ["The picture lost_picture is nowhere, so what should have it is white"])
        self.game |= mine
        self.assertEqual(self.stage().placeable({"Appearance": 0}, "Altar").notes, [])  # the game's own are as they are

    def test_a_movement_of_ones_own_says_what_is_wrong_with_it(self):
        """The lid snaps open and shut again within two pictures. Of the game's own nobody hears, for nobody can mend them"""
        mine = snapping()
        odd = lambda on: [move["extras"].get("odd") for move in told((on.folder / on.placeable({"Appearance": 0}, "Trunk").thing["model"]).read_bytes())[0]["animations"]]
        ((time_, said),), good = odd(self.stage(mine))
        self.assertIsNone(good)
        self.assertAlmostEqual(time_, 14 / 30, places=1)
        self.assertRegex(said, r"^lid snaps \d+ degrees and back at 0\.4\d s")
        self.game |= mine
        self.assertEqual(odd(self.stage()), [None, None])


class Planned(Tried):
    """With a plan of a module, a tileset, a barrel and a goblin"""
    def setUp(self):
        super().setUp()
        self.set = hills()
        self.game["barrel.utp"] = base.template("UTP ", LocName="Barrel", Appearance=gff.Dword(0))
        self.game["goblin.utc"] = base.template("UTC ", FirstName="Goblin", Appearance_Type=gff.Word(1))
        self.rows = {"placeable": [("barrel", "Barrel")], "creature": [("goblin", "Goblin")]}
        self.enterContext(mock.patch.object(palette, "rows", lambda kind, *_: [{"resref": code, "path": ["All", name], "tab": "Standard"} for code, name in self.rows.get(kind, ())]))
        self.plan = plans.Plan({}, (), lambda name: self.set)

    def placed(self, area, word):
        return jobs.load_gff(self.plan.drv.check.files()[f"{area}.git"])[0].get(word, [])


class Plans(Planned):
    """Areas that only exist as a plan"""
    def test_a_new_area_is_planned_by_the_rules_of_the_toolset(self):
        area = self.plan.new_area("Old Mill", self.set, 6, 5)
        self.assertEqual((area, self.plan.shown(area)), ("oldmill", "Old Mill"))
        self.assertEqual(self.plan.shape(area, [{"do": "path", "what": "Road", "tiles": [[0, 1], [5, 1]]}, {"do": "raise", "box": [4, 4, 5, 4]}])[0], "OK, as planned.")
        ground = land.Land(self.plan.drv.check.files()["oldmill.are"], self.set)
        self.assertEqual({edge for edge in ground.edge.values() if edge}, {"road"})
        said, good = self.plan.place(area, [{"what": "Hut", "x": 1, "y": 4}, {"what": "Hut", "x": 3, "y": 3}, {"kind": "placeable", "what": "Barrel", "x": 33, "y": 41, "facing": "east", "scale": 2},
                                            {"kind": "creature", "what": "Goblin", "x": 400, "y": 5}, {"kind": "creature", "what": "Goblin", "x": 20, "y": 5}])
        self.assertEqual(([thing["what"] for thing in good], said[0]), (["Hut", "Barrel", "Goblin"], "Hut at tile (1, 4)"))
        self.assertEqual([note[:32] for note in self.plan.notes if "NOT POSSIBLE" in note], ["NOT POSSIBLE, thing 2, Hut: Hut ", "NOT POSSIBLE, thing 4, Goblin: ("])
        barrel, = self.placed(area, "Placeable List")
        self.assertEqual([round(float(barrel[key]), 2) for key in ("X", "Y", "Bearing")], [33, 41, 1.57])
        self.assertEqual(scenes.adjusted(barrel), {"scale": [2, 2, 2]})
        self.assertEqual({len(name) > 16 for name in barrel["VisTransformList"][0]}, {False})  # a longer name would be cut off
        self.assertEqual(str(barrel["TemplateResRef"]), "barrel")
        self.assertEqual(len(self.placed(area, "Creature List")), 1)
        with self.assertRaisesRegex(ValueError, "There is an area oldmill already"):
            self.plan.new_area("Old Mill", self.set, 4, 4)
        with self.assertRaisesRegex(ValueError, "2 to 32 tiles"):
            self.plan.new_area("Huge", self.set, 40, 4)
        floors = [self.plan.new_area(f"The Wizard's Tower, {floor}", self.set, 4, 4) for floor in ("Level 2", "Level 3", "Cellar", "Attic")]
        self.assertEqual((floors, self.plan.shown(floors[1])), (["thewizardstowerl", "thewizardstower3", "thewizardstowerc", "thewizardstowera"], "The Wizard's Tower, Level 3"))
        self.assertEqual([self.plan.new_area(f"The Old Wizard's Tower, {floor}", self.set, 4, 4) for floor in ("Cellar", "Attic")], ["theoldwizardstow", "theoldwizardsto2"])
        for name, file in (("the wizards tower level 3", "thewizardstower3"), ("The Old Wizard's Tower, Attic", "theoldwizardsto2"), ("thewizardstower3", "thewizardstower3")):
            with self.assertRaisesRegex(ValueError, f"There is an area {file} already"):
                self.plan.new_area(name, self.set, 4, 4)

    def test_what_leans_lies_on_the_ground(self):
        self.game |= {"placeables.2da": b"2DA V2.0\n\n ModelName\n0 post\n", "post.mdl": model("post", box("all", (-0.5, -0.3, 0), (0.5, 0.3, 2)))}
        lean = lambda kind, tilt, **more: tuple(self.plan.leaning(kind, {"Appearance": 0}, tilt, **more).values())
        self.assertEqual([lean("placeable", tilt) for tilt in ([90, 0], [-90], "0 -90", 0, [45, 0])], [(90, 0, 0.3), (-90, 0, 0.3), (0, -90, 0.5), (0, 0, 0), (45, 0, 0.21)])
        self.assertEqual((lean("placeable", [90, 0], times=2), lean("creature", [90, 10])), ((90, 0, 0.6), (-90, -10, 0)))  # people look to the north at first
        area = self.plan.new_area("Yard", self.set, 2, 2)
        self.plan.place(area, [{"kind": "placeable", "what": "Barrel", "x": 5, "y": 5, "tilt": [90, 0], "scale": 2}])
        self.assertEqual(scenes.adjusted(self.placed(area, "Placeable List")[0]), {"scale": [2] * 3, "tilt": [0, 90, 0], "off": [0, 0, 0.6]})

    def test_a_plan_can_be_followed_again(self):
        steps = [["new_area", {"name": "Yard", "tileset": "thill", "width": 4, "height": 4}], ["shape_terrain", {"area": "Yard", "steps": [{"do": "path", "what": "Road", "tiles": [[0, 1], [3, 1]]}]}],
                 ["place", {"area": "Yard", "things": [{"kind": "placeable", "what": "Barrel", "x": 5, "y": 5}]}]]
        files = []
        for _ in range(2):
            plan = plans.Plan({}, (), lambda name: self.set)
            plan.follow(steps)
            files.append(plan.drv.check.files())
        self.assertEqual(files[0], files[1])
        self.assertEqual(sorted(files[0]), ["yard.are", "yard.git"])

    def test_a_door_that_belongs_to_a_house_comes_with_it(self):
        self.game |= {"doortypes.2da": b"2DA V2.0\n\n TemplateResRef\n0 ****\n1 mill_door\n", "mill_door.utd": base.template("UTD ", LocName="Mill Door")}
        slots = [{"tile": (1, 1), "type": 1, "x": 12.5, "y": 11, "z": 0, "facing": 180}, {"tile": (1, 1), "type": 0, "x": 18, "y": 11, "z": 0, "facing": 0}, {"tile": (3, 3), "type": 1, "x": 35, "y": 35, "z": 0, "facing": 0}]
        area = self.plan.new_area("The Mill", self.set, 4, 4)
        with mock.patch.object(plans, "door_slots", lambda *_: slots):
            self.plan.place(area, [{"what": "Hut", "x": 1, "y": 1}])
        door, = self.placed(area, "Door List")
        self.assertEqual((float(door["X"]), round(float(door["Bearing"]), 2), int(door["Appearance"]), str(door["LocName"].entries[next(iter(door["LocName"].entries))])), (12.5, -3.14, 1, "Mill Door"))  # half a turn: 241 of 259 such doors in two campaigns of the game have the minus

    def test_the_ground_of_a_turned_tile_is_as_high_as_it_looks(self):
        self.game["t.wok"] = FLOOR.format(up=2, kind=7).encode()  # its west is flat, its east goes up to 2 m and nobody walks there
        tile = lambda turn, up: gff.Struct(1, Tile_ID=gff.Int(0), Tile_Orientation=gff.Int(turn), Tile_Height=gff.Int(up))
        area = base.as_gff(base.struct(Width=gff.Int(2), Height=gff.Int(1), Tile_List=gff.List([tile(0, 0), tile(1, 1)])), b"ARE ")
        ground = walk.Walk(area, types.SimpleNamespace(models={0: "t"}, step=5.0))
        self.assertEqual([round(ground.up(x, y), 2) for x, y in ((2, 5), (7.5, 5), (10 - 1e-6, 1), (15, 2.5), (15, 7.5))], [0, 1, 2, 5, 6])  # the second one lies turned by a quarter, a level up
        self.assertEqual([ground.up(x, y, free=True) for x, y in ((2, 5), (7.5, 5), (15, 7.5))], [0, None, None])
        self.assertEqual([ground.up(x, y) for x, y in ((25, 5), (-1, 5), (5, 11))], [None] * 3)

    def test_the_page_knows_how_high_the_ground_lies(self):
        """In Medieval Rural 2 the meadow lies five meters above the foot of its tiles. The page took that foot for the ground, and whoever looked around there stood in the earth"""
        flat = lambda up: FLOOR.format(up=up, kind=1).replace("-5 -5 0", f"-5 -5 {up}").replace("0 -5 0", f"0 -5 {up}").replace("0 5 0", f"0 5 {up}").replace("-5 5 0", f"-5 5 {up}")
        self.game |= {"high.wok": flat(5).encode(), "low.wok": flat(0).encode(), "deep.wok": FLOOR.format(up=0, kind=7).encode(), "rock.wok": FLOOR.replace("1 0 0 0 3", "0 0 0 0 7").format(up=0, kind=7).encode()}
        self.game |= {f"{name}.mdl": model(name, box("ground", (-5, -5, -1), (5, 5, 0))) for name in ("high", "low", "rock")}
        walk.forget()
        self.addCleanup(walk.forget)
        self.assertEqual([walk.floor_of(name) for name in ("high", "low", "rock", "lost")], [5, 0, None, None])
        tileset = types.SimpleNamespace(models={0: "high", 1: "low", 2: "rock"}, interior=False)
        floors = lambda *tiles: {len(rows["spots"]): rows.get("floor", 0) for rows in self.stage().ground([(x, 0, tile, 0, 0) for x, tile in enumerate(tiles)], tileset, solid=True)[0]}
        self.assertEqual(floors(0, 0, 0, 1, 2, 2), {3: 5, 1: 0, 2: 5})  # where nobody walks it is as high as in most places
        self.assertEqual(floors(1, 1, 2), {2: 0, 1: 0})
        tileset.interior = True
        self.assertEqual(floors(0, 0), {2: 0})

    def test_an_empty_walk_map_is_ground_that_nobody_walks_on(self):
        """The basin of the sewers has one. It counted as "not known", so people stood down in the water, where nobody could reach them"""
        for known in (walk.floor, terrain.is_wet):
            known.cache_clear()
            self.addCleanup(known.cache_clear)
        self.game |= {"deep.wok": b"beginwalkmeshgeom deep\r\n  verts 0\r\n  faces 0\r\nendwalkmeshgeom deep\r\n", "none.wok": b"", "deep.mdl": b"newmodel deep\n  bitmap Tds01_Water01\n", "dry.mdl": b"newmodel dry\n  bitmap tds01_floor\n"}
        with mock.patch.object(terrain, "game_file", lambda name: self.game[name]):
            self.assertEqual((walk.floor("deep"), walk.floor("none"), walk.floor("lost")), ([], None, None))
            sewers = types.SimpleNamespace(terrains=["Wall", "Floor", "Pit"], tiles={0: [("pit", 0)] * 4, 1: [("floor", 0)] * 4, 2: [("pit", 0), ("floor", 0), ("floor", 0), ("floor", 0)]}, models={0: "deep", 1: "dry", 2: "dry"})
            self.assertEqual(terrain.wet(sewers), {"pit"})  # whatever it is called, one sees water in it
            self.assertEqual(terrain.wet(types.SimpleNamespace(terrains=["Water", "Pit"], tiles={0: [("pit", 0)] * 4}, models={0: "dry"})), {"water"})  # and a dry pit is none

    def test_things_stand_on_the_ground(self):
        self.game |= {f"m{n}.wok": FLOOR.format(up=2, kind=3).encode() for n in range(80)}
        area = self.plan.new_area("Slope", self.set, 2, 2)
        self.plan.lay(area, land.Land(self.plan.drv.check.files()["slope.are"], self.set), None)
        self.plan.place(area, [{"kind": "placeable", "what": "Barrel", "x": 9, "y": 5}, {"kind": "placeable", "what": "Barrel", "x": 2, "y": 5, "z": 1}])
        turned = [int(tile["Tile_Orientation"]) for tile in jobs.load_gff(self.plan.drv.check.files()["slope.are"])[0]["Tile_List"]]
        ground = walk.Walk(self.plan.drv.check.files()["slope.are"], self.set)
        first, second = self.placed(area, "Placeable List")
        self.assertEqual([round(float(first["Z"]), 2), round(float(second["Z"]), 2)], [round(ground.up(9, 5), 2), round(ground.up(2, 5) + 1, 2)])
        self.assertEqual(turned[0] % 4, turned[0])

class Pages(Tried):
    """The page's two servers obey the same rules, and the agent gets its picture"""
    def servers(self):
        return [[sys.executable, str(HERE.parent / "aurora_mcp" / "pageserver.py")], *([[node, str(HERE / "server.mjs")]] if (node := shutil.which("node")) else [])]

    @contextlib.contextmanager
    def running(self, command, *given, **env):
        (self.folder / "scenes").mkdir(parents=True, exist_ok=True)
        (self.folder / "scenes" / "one-1.json").write_text('{"id": "one-1"}')
        (self.folder / "scenes" / "bad.exe").write_text("no")
        (self.folder / "secret.json").write_text('{"mine": 1}')
        server = subprocess.Popen([*command, str(self.folder), *given], stdin=subprocess.PIPE, stdout=subprocess.PIPE, creationflags=browser.NO_WINDOW, env={**os.environ, "PREVIEW_FRAME": "", **env})
        lines = iter(server.stdout.readline, b"")
        try:
            url = json.loads(next(lines))["ready"]
            yield server, url, lines
        finally:
            with contextlib.suppress(OSError):
                server.stdin.close()
            server.wait(120)
            server.stdout.close()

    def ask(self, port, path, method="GET", body=None, **headers):
        """A computer of GitHub stood still for a whole minute while a page was asked for (2026-12-27). So what only reads is asked once more, as somebody would who presses F5. A server that hangs fails that, too"""
        try:
            return self.once(port, path, method, body, **headers)
        except TimeoutError:
            if method != "GET":
                raise
            print(f"{path[-40:]}: no answer for a minute, asked once more", file=sys.stderr)
            return self.once(port, path, method, body, **headers)

    def test_a_page_is_asked_for_twice_and_no_more(self):
        for answers, method, many, good in (((TimeoutError, "page"), "GET", 2, True), ((TimeoutError, TimeoutError), "GET", 2, False), ((TimeoutError, "page"), "POST", 1, False)):
            with self.subTest(method, many=many), mock.patch.object(self, "once", side_effect=answers) as once, contextlib.redirect_stderr(io.StringIO()):
                if good:
                    self.assertEqual(self.ask(1, "/x"), "page")
                else:
                    self.assertRaises(TimeoutError, self.ask, 1, "/x", method)
                self.assertEqual(once.call_count, many)

    def once(self, port, path, method="GET", body=None, **headers):
        """As it is written, for a browser tidies up what is not nice"""
        line = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
        try:
            line.putrequest(method, path, skip_host="Host" in headers)
            for name, value in headers.items():
                line.putheader(name, value)
            if body is not None:
                line.putheader("Content-Length", str(len(body)))
            line.endheaders(body)
            got = line.getresponse()
            return got.status, got.read(), got
        finally:
            line.close()

    def test_a_picture_is_there_as_a_whole_or_not_at_all(self):
        """Two pages drew the same one, and whoever read it while the second one was written got an empty file"""
        looks = b"\xff\xd8" + b"x" * 3_000_000
        for command in self.servers():
            with self.subTest(command[-1][-12:]), self.running(command) as (server, url, lines):
                port, secret = int(url.split(":")[2].split("/")[0]), url.rstrip("/").rsplit("/", 1)[1]
                draw = lambda: self.assertEqual(self.ask(port, f"/{secret}/picture/one-1", "POST", looks, Origin=f"http://127.0.0.1:{port}")[0], 200)
                draw()
                shot, read = self.folder / "shots" / "one-1.jpg", []
                pages = [threading.Thread(target=lambda: [draw() for _ in range(12)]) for _ in range(2)]
                for page in pages:
                    page.start()
                while any(page.is_alive() for page in pages):
                    with contextlib.suppress(PermissionError):  # Windows, in the moment in which one takes the place of the other
                        read.append(len(shot.read_bytes()))
                self.assertEqual(({*read}, [one.name for one in shot.parent.iterdir()]), ({len(looks)}, ["one-1.jpg"]))

    def test_a_picture_waits_for_somebody_who_reads_it_again_and_again(self):
        """After a hundred tries it was written over the old one, and whoever read it just then got an empty file"""
        path, tries, put = self.folder / "one-1.jpg", [], os.replace
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"old")

        def busy(new, old):
            tries.append(path.read_bytes())
            if len(tries) < 300:
                raise PermissionError(13, "somebody reads it")
            put(new, old)
        now = [0.0]  # a clock that only its own naps move on: a busy computer had time for 83 tries in the same five seconds
        with mock.patch.object(pageserver.os, "replace", busy), mock.patch.object(pageserver, "time", types.SimpleNamespace(monotonic=lambda: now[0], sleep=lambda long: now.append(now.pop() + long))):
            pageserver.whole(path, b"new")
        self.assertEqual((path.read_bytes(), {*tries}, len(tries), [one.name for one in self.folder.glob("*.part")]), (b"new", {b"old"}, 300, []))

    def test_the_first_page_that_draws_a_scene_counts(self):
        """The agent read its picture while a second page wrote the same one, and got nothing"""
        for command in self.servers():
            with self.subTest(command[-1][-12:]), self.running(command) as (server, url, lines):
                port, secret = int(url.split(":")[2].split("/")[0]), url.rstrip("/").rsplit("/", 1)[1]
                draw = lambda scene, looks: self.assertEqual(self.ask(port, f"/{secret}/picture/{scene}", "POST", looks, Origin=f"http://127.0.0.1:{port}")[0], 200)
                shown = lambda: (server.stdin.write(b'{"show": "one-1"}\n'), server.stdin.flush(), next(one for one in iter(news.readline, b"") if b'"one-1"' in one))
                line = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
                self.addCleanup(line.close)
                line.request("GET", f"/{secret}/news")
                news = line.getresponse()
                for scene, looks, stays in (("", b"", None), ("one-1", b"first", b"first"), ("one-1", b"second", b"first"), ("two-1", b"other", b"first"), ("", b"", b"first"), ("one-1", b"third", b"third")):
                    draw(scene, looks) if scene else shown()
                    if stays:
                        self.assertEqual((self.folder / "shots" / "one-1.jpg").read_bytes(), stays, (scene, looks))
                heard = [one["scene"] for one in map(json.loads, itertools.islice(lines, 4)) if one.get("picture")]
                self.assertEqual(heard, ["one-1", "two-1", "one-1"])

    def test_only_who_knows_the_address_sees_anything(self):
        for command in self.servers():
            with self.subTest(command[-1][-12:]), self.running(command) as (server, url, lines):
                port, secret = int(url.split(":")[2].split("/")[0]), url.rstrip("/").rsplit("/", 1)[1]
                self.assertGreater(len(secret), 20)
                code, page, got = self.ask(port, f"/{secret}/")
                self.assertEqual((code, b"{nonce}" in page, got.getheader("X-Frame-Options")), (200, False, "DENY"))
                self.assertRegex(got.getheader("Content-Security-Policy"), r"default-src 'none'; script-src 'self' 'nonce-")
                self.assertEqual(self.ask(port, f"/{secret}/scenes/one-1.json")[:2], (200, b'{"id": "one-1"}'))
                self.assertEqual(self.ask(port, f"/{secret}/page/page.js")[0], 200)
                wrong = ["/", "/wrong/", f"/{secret}x/", f"/{secret}/scenes/nothing.json", f"/{secret}/scenes/bad.exe", f"/{secret}/scenes/../secret.json", f"/{secret}/scenes/%2e%2e/secret.json", f"/{secret}/scenes/..%2fsecret.json",
                         f"/{secret}/scenes/..%5csecret.json", f"/{secret}/other/x.json", f"/{secret}/shots/one-1.jpg", f"/{secret}/three/../server.mjs"]
                self.assertEqual({path: self.ask(port, path)[0] for path in wrong}, {path: 404 for path in wrong})
                self.assertEqual(self.ask(port, f"/{secret}/", Host="evil.example")[0], 404)  # another page that points its name here

    def front(self, url):
        port, secret = int(url.split(":")[2].split("/")[0]), url.rstrip("/").rsplit("/", 1)[1]
        code, page, got = self.ask(port, f"/{secret}/")
        self.assertEqual(code, 200)
        return page, got.getheader("X-Frame-Options"), re.search(r"frame-ancestors (.*)$", got.getheader("Content-Security-Policy"))[1]

    def test_only_a_window_that_is_named_shows_it_in_a_frame(self):
        for command in self.servers():
            for frame, kept, who in (("", "DENY", "'none'"), ("http://127.0.0.1:8123", None, "http://127.0.0.1:8123"), ("http://localhost", None, "http://localhost"),
                                     ("https://evil.example", "DENY", "'none'"), ("http://127.0.0.1:8123 *", "DENY", "'none'"), ("*", "DENY", "'none'"), ("http://127.0.0.1:1; script-src *", "DENY", "'none'")):
                with self.subTest(command[-1][-12:], frame=frame), self.running(command, PREVIEW_FRAME=frame) as (server, url, lines):
                    self.assertEqual(self.front(url)[1:], (kept, who))
            with self.subTest("one that was opened later", command=command[-1][-12:]), self.running(command) as (server, url, lines):
                for frame, who in (("https://evil.example", "'none'"), ("http://127.0.0.1:8123", "http://127.0.0.1:8123"), ("http://127.0.0.1:1; script-src *", "http://127.0.0.1:8123")):
                    server.stdin.write(json.dumps({"frame": frame}).encode() + b"\n")
                    server.stdin.flush()
                    until = time.monotonic() + (10 if frame.endswith("8123") else 0.3)
                    while self.front(url)[2] != who and time.monotonic() < until:
                        time.sleep(0.02)
                    self.assertEqual(self.front(url)[1:], ("DENY" if who == "'none'" else None, who))

    def test_what_is_said_becomes_text_and_is_kept_nowhere(self):
        """Both servers hand a recording to aurora_mcp/dictation.py. The words go back to the page, and nobody else hears of them: the agent only gets what the user sends"""
        voice = b"\x1aE\xdf\xa3 a recording"
        self.folder.mkdir(parents=True, exist_ok=True)
        there = pretend_hex.command(self.folder / "answers.json", says="Build a small inn. Grüße!")
        for command in self.servers():
            with self.subTest(command[-1][-12:]), self.running(command, AURORA_HEX=there, AURORA_VOICE_INPUT="ask", AURORA_PYTHON=sys.executable) as (server, url, lines):
                port, secret = int(url.split(":")[2].split("/")[0]), url.rstrip("/").rsplit("/", 1)[1]
                own = {"Origin": f"http://127.0.0.1:{port}", "Content-Type": "audio/webm;codecs=opus"}
                asks = lambda path, method="GET", body=None: json.loads(self.ask(port, f"/{secret}/speak{path}", method, body, **own if body is not None else {})[1])
                first = asks("?anew")
                self.assertEqual({key: first.get(key) for key in ("here", "choice", "offer")}, {"here": True, "choice": "ask", "offer": ""}, first)
                self.assertEqual(asks("", "POST", voice), {"text": "Build a small inn. Grüße!"})
                self.assertEqual(pretend_hex.asked(self.folder / "answers.json")[-1], ["transcribe", len(voice), voice[:4].hex()])
                self.assertIn("no recording", asks("", "POST", b"")["trouble"])
                self.assertIn(self.ask(port, f"/{secret}/speak", "POST", voice, **{"Content-Type": "audio/webm", "Origin": "http://evil.example"})[0], (403, 404))  # no other page can have something written down
                asks("/off", "POST", b"")
                self.assertEqual({key: value for key, value in json.loads(next(lines)).items() if value}, {"ask": "offer voice input", "answer": "off"})  # the first word that the agent's server hears

    def test_the_page_may_lie_in_another_folder(self):
        other = self.dir / "other_page"
        other.mkdir()
        (other / "index.html").write_text('<p data-nonce="{nonce}">another</p>')
        (other / "own.js").write_text("own")
        for command in self.servers():
            with self.subTest(command[-1][-12:]), self.running(command, str(other)) as (server, url, lines):
                self.assertRegex(self.front(url)[0], rb'^<p data-nonce="[^"{]+">another</p>$')
                port, secret = int(url.split(":")[2].split("/")[0]), url.rstrip("/").rsplit("/", 1)[1]
                self.assertEqual([self.ask(port, f"/{secret}/{path}")[0] for path in ("page/own.js", "page/page.js", "page/..%2fsecret.json", "three/three.module.js")], [200, 404, 404, 200])

    def test_what_comes_from_a_page_is_read_in_one_place(self):
        """A window with its own server builds on this"""
        answers, handler = [], pageserver.Handler.__new__(pageserver.Handler)
        handler.server = types.SimpleNamespace(server_address=("127.0.0.1", 81), word="word")
        handler.answer = lambda code, data=b"": answers.append(code)
        for path, origin, size, got in (("/word/x", "http://127.0.0.1:81", "4", b"four"), ("/wrong/x", "http://127.0.0.1:81", "4", None), ("/word/x", "http://evil.example", "4", None),
                                        ("/word/x", "http://127.0.0.1:81", str(pageserver.MOST + 1), None), ("/word/x", "http://127.0.0.1:81", "-4", None)):
            handler.path, handler.headers, handler.rfile, handler.connection = path, {"Host": "127.0.0.1:81", "Origin": origin, "Content-Length": size}, io.BytesIO(b"four and more"), mock.Mock()
            self.assertEqual(handler.body(), got)
        self.assertEqual(answers, [403] * 4)

    def test_nobody_is_sent_away_while_it_is_busy(self):
        """A page with many pictures asks for some at once, and while the computer had no time for the server the sixth was refused: "Failed to fetch\""""
        page = pageserver.Page(self.folder)
        self.addCleanup(page.server_close)
        for _ in range(20):  # nobody opens the door for them yet
            one = socket.create_connection(page.server_address, timeout=30)
            self.addCleanup(one.close)

    def test_no_second_program_takes_the_port(self):
        """Two that listen at one port on Windows share what comes in, and the other one isn't ours"""
        page = pageserver.Page(self.folder)
        self.addCleanup(page.server_close)
        port = page.server_address[1]
        with self.assertRaises(OSError):
            pageserver.Page(self.folder, port)
        with socket.socket() as other:
            if os.name == "nt":  # there anybody may ask for it. On Linux the first one keeps it anyway while it listens
                other.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            with self.assertRaises(OSError):
                other.bind(("127.0.0.1", port))

    def test_a_window_that_waits_for_the_address_gets_it(self):
        there = self.dir / "address.txt"
        with mock.patch.object(browser.webbrowser, "open", side_effect=AssertionError("it opened a browser")), mock.patch.dict(os.environ, {"AURORA_OPENS": str(there)}):
            self.assertTrue(browser.opened("http://127.0.0.1:1/a/"))
            self.assertTrue(browser.opened("http://127.0.0.1:1/b/"))
            self.assertEqual(browser.in_the_way(), "")  # also beside a program that fills the screen: nothing opens there
            self.assertEqual((there.read_text(), [path.name for path in self.dir.glob("address*")]), ("http://127.0.0.1:1/b/", ["address.txt"]))
            os.environ["AURORA_OPENS"] = str(self.dir / "nowhere" / "address.txt")
            self.assertFalse(browser.opened("http://127.0.0.1:1/b/"))

    def test_in_a_frame_the_window_has_title_and_line(self):
        page = HERE / "page"
        self.assertRegex((page / "index.html").read_text("utf-8"), r"""<script nonce="\{nonce\}">if \(window\.top !== window && location\.hash !== '#whole'\) document\.documentElement\.classList\.add\('framed'\);""")
        self.assertIn(".framed :is(#say, #title, #said) { display: none; }", (page / "look.css").read_text("utf-8"))
        script = (page / "page.js").read_text("utf-8")  # what covers a third of the picture there waits behind a button, and nowhere else
        self.assertEqual(re.findall(r"^if \((.*?)\) fold\(true\);$", script, re.M), ["document.documentElement.classList.contains('framed')"])
        self.assertIn('id="fold" aria-expanded="true" hidden', (page / "index.html").read_text("utf-8"))
        self.assertIn("#about.folded section { display: none; }", (page / "look.css").read_text("utf-8"))
        self.assertRegex((page / "look.css").read_text("utf-8"), r"@media \(width < 1560px\) \{ #read \{ top: 168px; \} \}")  # what is read begins below a long title there, and not on it

    def test_it_takes_only_what_its_own_page_sends(self):
        for command in self.servers():
            with self.subTest(command[-1][-12:]), self.running(command) as (server, url, lines):
                port, secret = int(url.split(":")[2].split("/")[0]), url.rstrip("/").rsplit("/", 1)[1]
                own = {"Origin": f"http://127.0.0.1:{port}"}
                self.assertEqual(self.ask(port, f"/{secret}/said/one-1", "POST", b'{"words": "larger", "yes": true}', **own)[0], 200)
                self.assertEqual(json.loads(next(lines)), {"said": "larger", "yes": True, "scene": "one-1"})
                self.assertEqual(self.ask(port, f"/{secret}/flags/one-1", "POST", b'[{"n": 1, "at": [1, 2, 0]}]', **own)[0], 200)
                self.assertEqual(json.loads(next(lines)), {"flags": [{"n": 1, "at": [1, 2, 0]}], "scene": "one-1"})
                self.assertGreaterEqual(self.ask(port, f"/{secret}/flags/one-1", "POST", b"no list", **own)[0], 400)
                if "pageserver" not in command[-1]:
                    self.assertIn("trouble", json.loads(next(lines)))
                self.assertEqual(self.ask(port, f"/{secret}/flags/", "POST", b"[]", **own)[0], 404)
                self.assertEqual(self.ask(port, f"/{secret}/picture/one-1", "POST", b"a picture", **own)[0], 200)
                heard = json.loads(next(lines))
                self.assertEqual(heard["scene"], "one-1")
                self.assertTrue(os.path.samefile(heard["picture"], self.folder / "shots" / "one-1.jpg"))
                self.assertEqual((self.folder / "shots" / "one-1.jpg").read_bytes(), b"a picture")
                for origin in ({}, {"Origin": "http://evil.example"}, {"Origin": "null"}):
                    self.assertEqual(self.ask(port, f"/{secret}/said/one-1", "POST", b"{}", **origin)[0], 403)
                self.assertEqual(self.ask(port, f"/{secret}/picture/..%2fx", "POST", b"no", **own)[0], 404)
                self.assertEqual(self.ask(port, f"/{secret}/scenes/one-1", "POST", b"no", **own)[0], 404)
                self.assertEqual(sorted(path.name for path in self.folder.rglob("*") if path.is_file()), ["bad.exe", "one-1.jpg", "one-1.json", "secret.json"])

    def test_a_question_waits_on_each_page_until_it_is_answered(self):
        """Also on one that opens later, such as the phone: whoever stopped everything has to find the buttons"""
        question = {"id": "stop", "title": "Stopped", "text": "How shall it go on?", "answers": [["on", "Go on"]], "words": "or write it"}
        for command in self.servers():
            with self.subTest(command[-1][-12:]), self.running(command) as (server, url, lines), contextlib.ExitStack() as pages:
                port, secret = int(url.split(":")[2].split("/")[0]), url.rstrip("/").rsplit("/", 1)[1]
                own = {"Origin": f"http://127.0.0.1:{port}"}

                def tells(what):
                    server.stdin.write(json.dumps(what).encode() + b"\n")
                    server.stdin.flush()

                def opens():
                    line = pages.enter_context(contextlib.closing(http.client.HTTPConnection("127.0.0.1", port, timeout=60)))
                    line.request("GET", f"/{secret}/news")
                    news = line.getresponse()

                    def hears():
                        while not (text := news.readline()).startswith(b"data: "):
                            self.assertTrue(text, "the page was closed")
                        return json.loads(text[6:])
                    self.assertIn("pages", json.loads(next(lines)))
                    return hears
                tells({"show": "one-1"})
                first = opens()
                self.assertEqual(first(), {"show": "one-1"})
                tells({"ask": question})
                self.assertEqual(first(), {"ask": question})
                later = opens()
                self.assertEqual([later(), later()], [{"show": "one-1"}, {"ask": question}])
                tells({"picked": "one-1", "key": "a", "ask": "page 7"})  # the list says so who has asked for something. A page that was opened after that had no card, and nobody could answer
                self.assertEqual(first(), {"picked": "one-1", "key": "a", "ask": "page 7"})
                late = opens()
                self.assertEqual([late(), late()], [{"show": "one-1"}, {"ask": question}])
                later()
                self.assertEqual(self.ask(port, f"/{secret}/said/one-1", "POST", json.dumps({"ask": "stop", "answer": "x" * 99, "words": "slowly"}).encode(), **own)[0], 200)
                self.assertEqual(json.loads(next(lines)), {"said": "slowly", "yes": False, "scene": "one-1", "ask": "stop", "answer": "x" * 40})
                self.assertEqual(self.ask(port, f"/{secret}/said/one-1", "POST", b'{"ask": "stop", "answer": "on"}', Origin="http://evil.example")[0], 403)  # another page presses nothing here
                tells({"ask": None})
                self.assertEqual([first(), later()], [{"ask": None}] * 2)
                last = opens()
                tells({"show": "two"})
                self.assertEqual([last(), last()], [{"show": "one-1"}, {"show": "two"}])
                on, off = ([{"name": "lamp help", "title": "Lamp help", "on": state, "about": "Lamps come along."}] for state in (True, False))
                tells({"switches": off})  # what the user can turn on is always in sight, also on a page that opens later, and as it stands by then
                tells({"switches": on})
                self.assertEqual([last(), last(), opens()()], [{"switches": off}, {"switches": on}, {"show": "two"}])
                newest = opens()
                self.assertEqual([newest(), newest()], [{"show": "two"}, {"switches": on}])

    def test_a_page_that_nobody_sees_is_told_all_and_counts_for_nothing(self):
        for command in self.servers():
            with self.subTest(command[-1][-12:]), self.running(command) as (server, url, lines):
                port, secret = int(url.split(":")[2].split("/")[0]), url.rstrip("/").rsplit("/", 1)[1]
                heard = []
                for how, pages in (("?unseen", 0), ("", 1)):
                    line = self.enterContext(contextlib.closing(http.client.HTTPConnection("127.0.0.1", port, timeout=60)))
                    line.request("GET", f"/{secret}/news{how}")
                    heard.append(line.getresponse())
                    self.assertEqual(json.loads(next(lines)), {"pages": pages}, how)
                    if how:
                        self.assertEqual(json.loads(next(lines)), {"came": True})  # so it is only slow, if its picture takes long
                server.stdin.write(b'{"show": "one-1"}\n')
                server.stdin.flush()
                self.assertEqual([json.loads(news.readline()[6:]) for news in heard], [{"show": "one-1"}] * 2)

    def test_nothing_too_large_is_kept(self):
        for command in self.servers():
            with self.subTest(command[-1][-12:]), self.running(command) as (server, url, lines):
                port, secret = int(url.split(":")[2].split("/")[0]), url.rstrip("/").rsplit("/", 1)[1]
                with contextlib.suppress(OSError, http.client.HTTPException):
                    self.assertGreaterEqual(self.ask(port, f"/{secret}/picture/one-1", "POST", b"x" * (7 * 2**20), Origin=f"http://127.0.0.1:{port}")[0], 400)
                self.assertFalse((self.folder / "shots" / "one-1.jpg").exists())

    def test_an_open_page_hears_what_to_show(self):
        for command in self.servers():
            with self.subTest(command[-1][-12:]), self.running(command) as (server, url, lines):
                server.stdin.write(b'{"show": "one-1"}\n')
                server.stdin.flush()
                port, secret = int(url.split(":")[2].split("/")[0]), url.rstrip("/").rsplit("/", 1)[1]
                line = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
                time.sleep(0.2)
                line.request("GET", f"/{secret}/news")
                news = line.getresponse()
                self.assertEqual(news.readline(), b'data: {"show": "one-1"}\n' if "pageserver" in command[-1] else b'data: {"show":"one-1"}\n')
                self.assertEqual(json.loads(next(lines)), {"pages": 1})
                news.readline()
                server.stdin.write(b'not json\n{"show": "two"}\n')
                server.stdin.flush()
                self.assertIn(b"two", news.readline())
                self.assertIn("not understood", json.loads(next(lines))["trouble"])
                server.stdin.close()  # whoever started it is gone
                self.assertEqual(server.wait(120), 0)
                line.close()

    UNSEEN = staticmethod(lambda code=None, **more: mock.Mock(**{"poll.return_value": code}, **more))  # stands for a browser without a window that runs, or that has ended with a code

    def reader(self, url, draws=True, says=None, waits=0, begins=0, runs=lambda: True):
        """Acts as an open page: draws what it shall show. begins: so many seconds later, as on a crowded computer. runs(): whether its browser is still there"""
        port, secret, how = int(url.split(":")[2].split("/")[0]), *url.split("/")[3:]

        def read():
            time.sleep(begins)
            line = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
            with contextlib.suppress(OSError, http.client.HTTPException, AttributeError, ValueError):
                line.request("GET", f"/{secret}/news{how}")
                news = line.getresponse()
                while (text := news.readline()) and runs():
                    if text.startswith(b"data: ") and (scene := (what := json.loads(text[6:])).get("show")) and not (how and what.get("seen")):
                        if how:
                            self.ask(port, f"/{secret}/came/{scene}", "POST", b"", Origin=f"http://127.0.0.1:{port}")
                        time.sleep(waits)
                        place, body = ("picture", b"drawn " + scene.encode()) if draws else ("trouble", b"no light")
                        self.ask(port, f"/{secret}/{place}/{scene}", "POST", body, Origin=f"http://127.0.0.1:{port}")
                        if says:
                            self.ask(port, f"/{secret}/said/{scene}", "POST", json.dumps(says).encode(), Origin=f"http://127.0.0.1:{port}")
            line.close()
        threading.Thread(target=read, daemon=True).start()

    def browser(self, **more):
        self.heard = []
        made = browser.Browser(self.folder, lambda *said: self.heard.append(said), **more)
        self.addCleanup(made.close)
        self.enterContext(mock.patch.object(browser, "server", lambda folder: [sys.executable, str(HERE.parent / "aurora_mcp" / "pageserver.py"), str(folder)]))
        return made

    def test_the_browser_opens_once_and_the_agent_gets_the_picture(self):
        opened = []
        page = self.browser(opens=lambda url: opened.append(url) or self.reader(url) or True)
        with mock.patch.object(browser, "in_the_way", lambda: ""):
            shot, said = page.show("a-1")
            self.assertEqual((shot.read_bytes(), said), (b"drawn a-1", ""))
            self.assertEqual(page.show("a-2")[0].read_bytes(), b"drawn a-2")
        self.assertEqual(opened, [page.url])
        server = page.server
        page.close()
        self.assertIsNotNone(server.poll())

    def test_it_does_not_open_over_a_game(self):
        page = self.browser(opens=lambda url: self.fail("it opened a window"))
        hidden = mock.Mock(side_effect=lambda url, folder, gently: self.reader(url) or self.UNSEEN())
        with mock.patch.object(browser, "in_the_way", lambda: "a game is running"), mock.patch.object(browser, "hidden", hidden):
            shot, said = page.show("a-1")
        self.assertEqual(shot.read_bytes(), b"drawn a-1")
        self.assertIn(f"did not open by itself: a game is running. Tell the user its address: {page.url}", said)
        self.assertTrue(hidden.call_args.kwargs["gently"])

    def test_an_unseen_browser_that_never_came_is_started_again(self):
        page, came = self.browser(opens=lambda url: self.fail("it opened a window")), []
        hidden = lambda url, folder, gently: came.append(url) or (self.reader(url) if len(came) == 2 else None) or self.UNSEEN()
        shown = page.shown  # one second for the one that never comes, and time enough for the one that does, also while this computer is busy
        with mock.patch.object(browser, "hidden", hidden), mock.patch.object(page, "shown", lambda scene, seconds, *more: shown(scene, seconds if came else 1, *more)):
            self.assertEqual(page.show("a-1", 20, how="off")[0].read_bytes(), b"drawn a-1")
        self.assertEqual(len(came), 2)

    def test_the_next_one_starts_once_the_one_before_it_is_gone(self):
        """That still had their folder for a moment. The next one ended at once for it, and its picture was waited for in vain: three of twenty"""
        page, did = self.browser(opens=lambda url: self.fail("it opened a window")), []
        hidden = lambda url, folder, gently: did.append("starts") or self.reader(url) or self.UNSEEN(kill=lambda: did.append("ends"), wait=lambda seconds: did.append("is gone"))
        with mock.patch.object(browser, "hidden", hidden):
            for name in ("a-1", "a-2"):
                self.assertEqual(page.show(name, 20, how="off")[0].read_bytes(), b"drawn " + name.encode())
        self.assertEqual(did, ["starts", "ends", "is gone"] * 2)

    def staying(self, page, **more):
        """Browsers without a window that may wait for the next picture -> [what became of them]. more: how each of them reads, by its number, else it draws"""
        did = []

        def hidden(url, folder, gently):
            n = len([one for one in did if one[1] == "starts"])
            one = self.UNSEEN(kill=lambda: (did.append((n, "ends")), setattr(one.poll, "return_value", 1)), stays=not gently)
            did.append((n, "starts"))
            self.reader(url, runs=lambda: one.poll() is None, **more.get(f"n{n}", {}))  # one that has ended hears nothing any more
            return one
        self.enterContext(mock.patch.object(browser, "hidden", hidden))
        self.enterContext(mock.patch.object(browser, "roomy", lambda: True))
        return did

    def seen_to(self, what, seconds=20):
        until = time.time() + seconds
        while not what() and time.time() < until:
            time.sleep(0.02)
        self.assertTrue(what())

    def test_the_browser_that_nobody_sees_stays_for_the_next_picture(self):
        """Each picture of a preview took three seconds, and all but a tenth of a second of that was a new browser that started"""
        page = self.browser(opens=lambda url: self.fail("it opened a window"))
        did, told = self.staying(page), []
        tell = page.tell
        page.tell = lambda **what: told.append(what) or tell(**what)
        for name, how in (("a-1", "off"), ("a-2", "address"), ("a-3", "off")):
            self.assertEqual(page.show(name, 20, how=how)[0].read_bytes(), b"drawn " + name.encode())
        self.assertEqual((did, page.is_open), ([(0, "starts")], False))
        self.assertEqual((page.show("a-4", 20, how="address", picture=False)[0], page.show("a-5", 20, how="")[0]), (None, None))  # nobody needs those, so nobody draws them
        self.assertEqual(told[-2:], [{"show": "a-4", "seen": True}, {"show": "a-5", "seen": True}])
        self.assertEqual(page.show("a-6", 20, how="off")[0].read_bytes(), b"drawn a-6")
        self.assertEqual(sorted(one.name for one in (self.folder / "shots").iterdir()), ["a-1.jpg", "a-2.jpg", "a-3.jpg", "a-6.jpg"])
        page.close()
        self.assertEqual(did, [(0, "starts"), (0, "ends")])

    def test_the_browser_that_waits_ends_when_it_is_not_wanted(self):
        """After a while, once somebody has the page open, and when other programs need the memory. Beside a game it stays, for to start one costs that game more. The next picture is there in any case"""
        page, way = self.browser(opens=lambda url: self.fail("it opened a window")), []
        did = self.staying(page)
        with mock.patch.object(browser, "LOOKS", 0.05), mock.patch.object(browser, "in_the_way", lambda: "".join(way)):
            draws = lambda name, how="off": self.assertEqual(page.show(name, 20, how=how)[0].read_bytes(), b"drawn " + name.encode())
            draws("a-1")
            with mock.patch.object(browser, "IDLE", 0):
                self.seen_to(lambda: did[-1] == (0, "ends"))
            draws("a-2")
            way.append("a game is running")
            time.sleep(0.5)
            draws("a-3")
            self.assertEqual(did[-1], (1, "starts"))
            draws("a-3-1", "browser")  # with little of the graphics card, so neither that one is taken nor this one stays
            self.assertEqual(did[-3:], [(1, "ends"), (2, "starts"), (2, "ends")])
            way.clear()
            draws("a-4")
            self.assertEqual(did[-1], (3, "starts"))
            with mock.patch.object(browser, "roomy", lambda: False):  # other programs need the memory
                self.seen_to(lambda: did[-1] == (3, "ends"))
            draws("a-5")
            self.reader(page.url)
            self.seen_to(lambda: did[-1] == (4, "ends"))
            draws("a-6")
            self.assertEqual((did[-1], page.pages), ((4, "ends"), 1))

    def test_one_that_waited_and_hears_nothing_any_more_is_replaced(self):
        page = self.browser(opens=lambda url: self.fail("it opened a window"))
        did, waiting = self.staying(page, n1={"begins": 0.3}), lambda: page.waiting  # the second one takes its time, as on a crowded computer
        self.assertEqual(page.show("a-1", 20, how="off")[0].read_bytes(), b"drawn a-1")
        waiting().poll.return_value = 1  # it has ended by itself
        self.assertEqual(page.show("a-2", 20, how="off")[0].read_bytes(), b"drawn a-2")
        self.assertEqual([one for _, one in did], ["starts", "ends", "starts"])
        tell = page.tell
        page.tell = lambda **what: tell(**what, **({"seen": True} if what == {"show": "a-3"} else {}))  # it doesn't draw, and says nothing
        with mock.patch.object(browser, "HEARS", 0.5), mock.patch.object(browser, "COMING", 60):
            begun = time.time()
            self.assertEqual(page.show("a-3", 60, how="off")[0].read_bytes(), b"drawn a-3")
        self.assertLess(time.time() - begun, 40)
        self.assertEqual(did[-2:], [(1, "ends"), (2, "starts")])
        page.start = lambda: self.fail("still there")
        page.close()

    def test_what_came_for_the_picture_before_counts_for_nothing(self):
        """Said late, on a crowded computer, it made a browser that hears nothing any more look like a slow one: a minute was waited for its picture, and nobody began another"""
        page = browser.Browser(self.folder, print)
        page.scene = "a-3"
        for said, came in (({"came": True, "scene": "a-2"}, False), ({"came": True, "scene": "a-3"}, True), ({"came": True, "scene": "a-2"}, True)):
            page.hears(said, None)
            self.assertIs(page.came, came, said)
        page.came = False
        page.hears({"came": True}, None)  # it has just opened the page
        self.assertTrue(page.came)

    def test_only_some_browsers_wait_so_that_others_can_draw(self):
        """Each has a folder of its own, and there are only so many of them"""
        self.assertGreaterEqual(browser.FOLDERS - browser.STAYING, 4)
        started, job = [], object()
        for one, tied, gently, stays in ((0, job, False, True), (browser.STAYING - 1, job, False, True), (browser.STAYING, job, False, False), (0, None, False, False), (0, job, True, False)):  # nobody would end one that isn't tied to its server
            with mock.patch.object(browser, "on_windows", lambda: "edge"), mock.patch.object(browser, "free", lambda folder, one=one: browser.folders(folder)[one]), mock.patch.object(browser, "tied", lambda program, tied=tied: tied), \
                    mock.patch.object(browser.subprocess, "Popen", lambda call, **more: started.append(call) or mock.Mock(spec=["pid"])):
                self.assertIs(browser.hidden("http://x", self.folder, gently=gently).stays, stays)
        self.assertEqual(len(started), 5)
        if os.name == "nt":
            with mock.patch.object(browser, "ROOM", 1):
                self.assertTrue(browser.roomy())
            with mock.patch.object(browser, "ROOM", 2**60):
                self.assertFalse(browser.roomy())

    def test_nobody_waits_for_a_browser_that_has_ended(self):
        page, came, begun = self.browser(opens=lambda url: self.fail("it opened a window")), [], time.time()
        hidden = lambda url, folder, gently: came.append(url) or (self.reader(url) if len(came) == 2 else None) or self.UNSEEN(21 if len(came) == 1 else None)
        with mock.patch.object(browser, "hidden", hidden):
            self.assertEqual(page.show("a-1", 60, how="address")[0].read_bytes(), b"drawn a-1")
        self.assertEqual(len(came), 2)
        self.assertLess(time.time() - begun, 40)

    def test_a_browser_that_runs_and_never_comes_makes_room_for_another(self):
        """It was waited for until the time was over, and the picture was missing. One that came and draws slowly keeps its time"""
        page, came, ended = self.browser(opens=lambda url: self.fail("it opened a window")), [], []

        def hidden(url, folder, gently):
            came.append(url)
            if len(came) > 1:
                self.reader(url)
            return self.UNSEEN(kill=lambda n=len(came): ended.append(n))
        with mock.patch.object(browser, "hidden", hidden), mock.patch.object(browser, "COMING", 2):
            self.assertEqual(page.show("a-1", 60, how="off")[0].read_bytes(), b"drawn a-1")
            self.assertEqual((len(came), ended), (2, [1, 2]))
        with mock.patch.object(browser, "hidden", lambda url, folder, gently: came.append(url) or self.reader(url, waits=4) or self.UNSEEN()), mock.patch.object(browser, "COMING", 2):
            self.assertEqual(page.show("a-2", 60, how="off")[0].read_bytes(), b"drawn a-2")
        self.assertEqual(len(came), 3)

    def test_a_page_that_is_closed_meanwhile_is_not_waited_for(self):
        """It was still open when the picture was asked for, so nobody else drew it"""
        page, came = self.browser(opens=lambda url: self.fail("it opened a window")), []
        page.start()
        line, begun = http.client.HTTPConnection(page.url.split("/")[2], timeout=60), time.time()
        line.request("GET", f"/{page.url.split('/')[3]}/news")
        news = line.getresponse()
        while not page.pages and time.time() < begun + 20:
            time.sleep(0.02)
        self.assertEqual(page.pages, 1)
        threading.Timer(0.5, lambda: (news.close(), line.close())).start()
        with mock.patch.object(browser, "hidden", lambda url, folder, gently: came.append(url) or self.reader(url) or self.UNSEEN()):
            self.assertEqual(page.show("a-1", 60)[0].read_bytes(), b"drawn a-1")
        self.assertEqual((came, page.pages), ([f"{page.url}?unseen"], 0))
        self.assertLess(time.time() - begun, 40)

    @unittest.skipUnless(os.name == "nt", "only Windows keeps a file that somebody has open")
    def test_two_browsers_never_have_the_same_folder(self):
        """Two agents of one user draw at the same moment"""
        own = self.folder / "hidden"
        own.mkdir(parents=True)
        self.assertEqual(browser.free(self.folder), own)
        with open(own / "lockfile", "wb"):  # so Chrome and Edge do it while they run
            self.assertEqual(browser.free(self.folder).name, "hidden_2")
        self.assertEqual(browser.free(self.folder), own)

    def test_a_browser_that_nobody_sees_is_no_open_page(self):
        """Its line stays for some seconds after it was ended. While that counted as an open page no new browser was started, so each third picture was waited for in vain"""
        page, came, counted = self.browser(opens=lambda url: self.fail("it opened a window")), [], []
        hears = page.hears
        page.hears = lambda what, ready: counted.append(what.get("pages", 0)) or hears(what, ready)
        with mock.patch.object(browser, "hidden", lambda url, folder, gently: came.append(url) or self.reader(url) or self.UNSEEN()):
            for name in ("a-1", "a-2", "a-3"):
                self.assertEqual(page.show(name, 20, how="off")[0].read_bytes(), b"drawn " + name.encode())
        self.assertEqual((came, set(counted), page.is_open), ([f"{page.url}?unseen"] * 3, {0}, False))

    def test_it_can_stay_closed(self):
        page = self.browser(opens=lambda url: self.fail("it opened a window"))
        with mock.patch.object(browser, "hidden", lambda url, folder, gently: self.reader(url) or self.UNSEEN()):
            self.assertEqual(page.show("a-1", how="off")[1], "")
        page.close()
        with mock.patch.object(browser, "hidden", lambda *_, **__: None):
            self.assertEqual(page.show("a-1", how="off"), (None, ""))
            self.assertEqual(page.show("a-1", how=""), (None, ""))
            self.assertIn(page.url, page.show("a-1", how="address")[1])

    def test_what_the_page_can_not_draw_and_what_the_user_says_is_told(self):
        page = self.browser(opens=lambda url: self.reader(url, draws=False, says={"words": "make it blue", "yes": False}) or True)
        with mock.patch.object(browser, "in_the_way", lambda: ""):
            self.assertEqual(page.show("a-1"), (None, "The page can't show it: no light"))
        self.assertEqual(page.answer(5), ("make it blue", False))
        self.assertEqual(self.heard, [("make it blue", False, "a-1")])
        self.assertIsNone(page.answer(0.1))
        (self.folder / "scenes").mkdir(exist_ok=True)
        (self.folder / "scenes" / "a-1.json").write_text('{"id": "a-1", "state": "preview"}')
        page.made("a-1", "the working copy mill_agent.mod")
        self.assertEqual([self.scene("a-1")[key] for key in ("state", "where")], ["made", "the working copy mill_agent.mod"])
        page.made("gone-1")  # it was tidied away, and nobody minds

    def test_a_pressed_button_is_no_word_for_the_talk(self):
        """It reaches whoever asked. As words it would be taken for a wish, and the next step would wait for it"""
        page, pressed = self.browser(opens=lambda url: self.reader(url, says={"ask": "stop", "answer": "back", "words": "too dark"}) or True), []
        came = threading.Event()
        page.clicked = lambda *what: (pressed.append(what), came.set())
        self.assertEqual(page.ask({"id": "stop"}), "")  # nobody has a page, and none is wanted
        self.assertFalse(page.runs)
        with mock.patch.object(browser, "in_the_way", lambda: ""):
            page.show("a-1")
        self.assertTrue(came.wait(60))
        self.assertEqual((pressed, self.heard), ([("stop", "back", "too dark")], []))
        self.assertIsNone(page.answer(0.1))
        waits = time.monotonic()
        self.assertIsNone(page.answer(120, ends=lambda: True))  # it was said in another way meanwhile
        self.assertLess(time.monotonic() - waits, 60)

    def told_by_the_page(self, *lines, heard=None):
        """A page that says these lines, one after another -> (it, what it was told to show)"""
        page, told = browser.Browser(self.folder, heard or (lambda *said: None)), []
        page.tell, page.server = lambda **what: told.append(what), types.SimpleNamespace(poll=lambda: None)
        page.listen(types.SimpleNamespace(stdout=[json.dumps(line).encode() for line in lines]), threading.Event())
        return page, told

    def test_after_a_click_that_goes_wrong_the_next_one_is_heard(self):
        """A line of only "?" ended whoever listened. The page still said "Your agent hears it", and no button of it did anything, not even Go on"""
        said = []

        def heard(words, yes, scene):
            said.append(words)
            if words in ("?", "yes"):
                raise {"?": IndexError("list index out of range"), "yes": PermissionError(13, "Permission denied")}[words]
        with mock.patch.object(sys, "stderr", io.StringIO()) as log:
            page, told = self.told_by_the_page({"pages": 1}, {"said": "?", "yes": False, "scene": "a-1"}, {"said": "yes", "yes": True, "scene": "a-1"}, {"said": "smaller", "yes": False, "scene": "a-1"}, heard=heard)
        self.assertEqual(said, ["?", "yes", "smaller"])
        notices = [what["notice"] for what in told if "notice" in what]
        self.assertEqual((len(notices), "Tell your agent in the chat" in notices[0], "Press it once more" in notices[1]), (2, True, True))
        self.assertIn("IndexError", log.getvalue())
        self.assertEqual(page.answer(0.1), ("smaller", False))

    def test_a_picture_is_seen_once_it_is_drawn_and_not_before(self):
        """The time ran from the moment the drawing began. While a large picture loads, the one before it is still there, with its button"""
        page, _ = self.told_by_the_page({"pages": 1})
        page.scene, page.since = "a-1", 5.0
        page.follow("a-2")
        self.assertEqual((page.scene, page.since), ("a-2", float("inf")))
        page.hears({"picture": str(self.folder / "x.jpg"), "scene": "a-1"}, threading.Event())  # it was still drawing that one
        self.assertEqual(page.since, float("inf"))
        page.hears({"picture": str(self.folder / "x.jpg"), "scene": "a-2"}, threading.Event())
        self.assertLess(page.since, time.monotonic() + 1)
        seen = page.since
        page.follow("a-2")  # the same once more
        page.hears({"picture": str(self.folder / "x.jpg"), "scene": "a-2"}, threading.Event())
        self.assertEqual(page.since, seen)
        page.follow("a-3")
        page.hears({"trouble": "no light", "scene": "a-3"}, threading.Event())  # what can't be drawn is never seen, and its button counts all the same
        self.assertLess(page.since, time.monotonic() + 1)

    def test_an_open_page_follows_but_a_question_stays(self):
        page = self.browser(opens=lambda url: self.reader(url) or True)
        (self.folder / "scenes").mkdir(parents=True, exist_ok=True)
        page.follow("a-0")  # nobody looks
        self.assertFalse(page.runs or page.is_open)
        with mock.patch.object(browser, "in_the_way", lambda: ""):
            page.show("a-1")
        told = []
        with mock.patch.object(page, "tell", lambda **what: told.append(what)):
            page.follow("a-2")
            self.assertEqual((told.pop(), page.scene), ({"show": "a-2", "live": True}, "a-2"))
            stage.keep(self.folder / "scenes" / "a-2.json", '{"id": "a-2", "state": "preview"}')
            page.follow("a-3")
            self.assertEqual((told.pop(), page.scene, page.news), ({"news": "a-3"}, "a-2", "a-3"))
            page.says("no light")
            self.assertEqual(told.pop(), {"notice": "no light"})
        page.tell(show="a-3")  # the user goes there with the button
        for _ in range(200):
            if page.scene == "a-3":
                break
            time.sleep(0.01)
        self.assertEqual((page.scene, page.news), ("a-3", ""))
        page.answered.add("a-2")
        page.scene = "a-2"
        with mock.patch.object(page, "tell", lambda **what: told.append(what)):
            page.follow("a-4")
        self.assertEqual(told, [{"show": "a-4", "live": True}])
        page.pages = 0
        self.assertTrue(page.runs and page.is_open)  # it is just opening, and begins with the newest
        page.opened -= browser.OPENING
        self.assertEqual((page.runs, page.is_open), (True, False))

    def test_a_file_is_never_read_half_written(self):
        path = self.dir / "one.json"
        stage.keep(path, "a" * 9)
        stage.keep(path, b"b" * 9, same=False)
        self.assertEqual(path.read_text(), "b" * 9)
        with mock.patch.object(Path, "replace", side_effect=PermissionError("somebody reads it")), mock.patch.object(stage.time, "sleep"):
            stage.keep(path, "c")  # the name says what is in it, so the one that is there is as good
            with self.assertRaises(PermissionError):
                stage.keep(path, "c", same=False)
            with self.assertRaises(PermissionError):
                stage.keep(self.dir / "two.json", "c")
        self.assertEqual([file.name for file in self.dir.glob("*.json*")], ["one.json"])

    def test_a_file_that_windows_refuses_for_a_moment_is_read_a_moment_later(self):
        path, refused = self.dir / "one.json", PermissionError(13, "Permission denied")
        self.assertEqual(stage.kept(path), "")
        path.write_text("{}")
        with mock.patch.object(Path, "read_text", side_effect=[refused, refused, "{}"]), mock.patch.object(stage.time, "sleep"):
            self.assertEqual(stage.kept(path), "{}")
        with mock.patch.object(Path, "read_text", side_effect=refused), mock.patch.object(stage.time, "sleep"), self.assertRaises(PermissionError):
            stage.kept(path)

    def test_old_scenes_go_with_all_that_only_they_need(self):
        for name in ("scenes", "models", "pictures", "shots", "things"):
            (self.folder / name).mkdir(parents=True)
        words = lambda picture: (json.dumps({"images": [{"uri": f"../pictures/{picture}"}]}) + "   ").encode()
        for scene, glb, image in (("new-1", "m1", "p1.jpg"), ("old-1", "m2", "p2.jpg")):
            text = words(image)
            (self.folder / "models" / f"{glb}.glb").write_bytes(raw_bytes.pack("<4sIII4s", b"glTF", 2, 20 + len(text), len(text), b"JSON") + text)
            (self.folder / "models" / f"{glb}.json").write_text("{}")
            (self.folder / "pictures" / image).write_bytes(b"x")
            (self.folder / "shots" / f"{scene}.jpg").write_bytes(b"x")
            (self.folder / "pictures" / f"face_{image}").write_bytes(b"x")
            (self.folder / "scenes" / f"{scene}.json").write_text(json.dumps({"things": [{"model": f"models/{glb}.glb"}], "facts": [["", "", "", f"pictures/face_{image}"]]}))
        (self.folder / "things" / "just_made.glb").write_bytes(b"x")
        long_ago = time.time() - 20 * 86400
        for path in self.folder.rglob("*"):
            if path.is_file() and path.name not in ("new-1.json", "just_made.glb"):
                os.utime(path, (long_ago, long_ago))
        fresh = self.folder / "models" / "m3.glb"  # its scene is only just being written, and it shares a picture with an old model
        fresh.write_bytes((self.folder / "models" / "m2.glb").read_bytes())
        browser.tidy(self.folder)
        self.assertEqual(sorted(path.name for path in self.folder.rglob("*") if path.is_file()), ["face_p1.jpg", "just_made.glb", "m1.glb", "m1.json", "m3.glb", "named.json", "new-1.jpg", "new-1.json", "p1.jpg", "p2.jpg"])
        fresh.unlink()
        browser.tidy(self.folder, most=-1)
        self.assertEqual(sorted(path.name for path in self.folder.rglob("*") if path.is_file()), ["just_made.glb", "named.json"])

    def test_what_is_known_of_a_picture_stays_as_long_as_the_picture(self):
        """It went after an hour, and the first preview of the next agent made each picture of an area anew: twenty seconds"""
        for name in ("scenes", "models"):
            (self.folder / name).mkdir(parents=True)
        files = {}
        for name, alpha in (("wall", 255), ("lost", 255), ("shield", 90)):
            Image.new("RGBA", (16, 16), (90, 20 + len(files), 9, alpha)).save(there := io.BytesIO(), "TGA")
            files[f"{name}.tga"] = there.getvalue()
        made, usual = [], stage.Pictures._written
        with mock.patch.object(stage.Pictures, "_written", lambda pictures, code, name, *given: made.append(name) or usual(pictures, code, name, *given)):
            looks = lambda *names: [stage.Pictures(self.folder / "pictures", files).look(name, mirrors="wall" if name == "shield" else "") for name in names]
            wall, shield, lost = looks("wall", "shield", "lost")
            (self.folder / "scenes" / "a-1.json").write_text(json.dumps({"things": [{"picture": f"pictures/{one}"} for one in (wall.file, shield.file, shield.mirror)]}))
            for path in (self.folder / "pictures").iterdir():
                os.utime(path, (time.time() - 7200,) * 2)
            browser.tidy(self.folder)
            self.assertEqual({path.stem.removesuffix("_m") for path in (self.folder / "pictures").iterdir()}, {Path(wall.file).stem, Path(shield.file).stem})
            made.clear()
            self.assertEqual(looks("wall", "shield"), [wall, shield])
            self.assertEqual(made, [])
            looks("lost")
            self.assertEqual(made, ["lost"])

    def test_tidying_opens_only_what_is_new(self):
        """It read each scene and each model that there was, before the first picture of each day: a second or two, and ten on a busy computer"""
        for name in ("scenes", "models", "pictures", "shots"):
            (self.folder / name).mkdir(parents=True)
        long_ago = time.time() - 7200

        def there(name, data, when=long_ago):
            (self.folder / name).write_bytes(data)
            os.utime(self.folder / name, (when, when))

        def model(name, *pictures):
            text = json.dumps({"images": [{"uri": f"../pictures/{one}"} for one in pictures]}).encode()
            there(f"models/{name}.glb", raw_bytes.pack("<4sIII4s", b"glTF", 2, 20 + len(text), len(text), b"JSON") + text)
        for n in range(6):
            model(f"m{n}", f"p{n}.jpg", "all.jpg")
            there(f"scenes/a-{n}.json", json.dumps({"things": [{"model": f"models/m{n}.glb"}], "facts": [["", "", "", f"pictures/face{n}.jpg"]]}).encode())
        tagged = lambda shot: json.dumps({"things": [], "flags": [{"shot": shot}]}).encode()
        there("scenes/b-1.json", tagged("b-1-1"))
        for name in ("all.jpg", *(f"{kind}{n}.jpg" for kind in ("p", "face", "lost") for n in range(6))):
            there(f"pictures/{name}", b"x" * 1000)
        for name in ("a-1", "b-1-1", "b-1-2", "lost"):
            there(f"shots/{name}.jpg", b"x")
        opened, read_bytes, named_in = [], Path.read_bytes, stage.named_in

        def tidies(**more):
            opened.clear()
            with mock.patch.object(Path, "read_bytes", lambda path: opened.append(path.name) or read_bytes(path)), mock.patch.object(stage, "named_in", lambda path: opened.append(path.name) or named_in(path)):
                browser.tidy(self.folder, **more)
            return sorted(opened), sorted(path.name for name in ("models", "pictures", "scenes", "shots") for path in (self.folder / name).iterdir())
        every, left = tidies()
        self.assertEqual(every, sorted([*(f"a-{n}.json" for n in range(6)), "b-1.json", *(f"m{n}.glb" for n in range(6))]))
        self.assertEqual(left, sorted([*(f"m{n}.glb" for n in range(6)), *(f"{kind}{n}.jpg" for kind in ("p", "face") for n in range(6)), "all.jpg", *(f"a-{n}.json" for n in range(6)), "b-1.json", "a-1.jpg", "b-1-1.jpg"]))
        self.assertEqual(tidies(), (["b-1.json"], left))  # its tags may be others, though neither its time nor its size is
        there("shots/b-1-2.jpg", b"x")
        there("scenes/b-1.json", tagged("b-1-2"))
        self.assertEqual(tidies(), (["b-1.json"], sorted({*left, "b-1-2.jpg"} - {"b-1-1.jpg"})))
        there("scenes/a-0.json", b'{"things": [{"model": "models/m1.glb"}]}')  # another picture under the same name
        self.assertEqual(tidies(), (["a-0.json", "b-1.json"], sorted({*left, "b-1-2.jpg"} - {"b-1-1.jpg", "m0.glb", "p0.jpg", "face0.jpg"})))
        there("models/m1.glb", b"glTF, cut off")
        opened_now, left = tidies()
        self.assertEqual((opened_now, "p1.jpg" in left, "all.jpg" in left), (["b-1.json", "m1.glb"], False, True))
        (self.folder / "named.json").write_text("[1]")
        self.assertEqual(tidies()[1], left)  # a list that is broken is made anew
        for n in range(1, 6):
            os.utime(self.folder / "scenes" / f"a-{n}.json", (long_ago - n, long_ago - n))
        size = sum((self.folder / name).stat().st_size for name in ("models/m1.glb", "models/m2.glb", "pictures/p2.jpg", "pictures/all.jpg", "pictures/face1.jpg", "pictures/face2.jpg"))
        self.assertEqual([name for name in tidies(most=size - 1)[1] if name.startswith("a-")], ["a-0.json", "a-1.jpg", "a-1.json", "a-2.json"])  # the oldest go first beyond a limit

    def test_node_is_taken_if_it_is_new_enough(self):
        answers = mock.Mock(stdout="v20.1.0\n")
        with mock.patch.object(browser.shutil, "which", lambda name: "node.exe"), mock.patch.object(browser.subprocess, "run", lambda *_, **__: answers):
            self.assertTrue(browser.server(self.folder)[1].endswith("server.mjs"))
            answers.stdout = "v12.0.0"
            self.assertTrue(browser.server(self.folder)[1].endswith("pageserver.py"))
        with mock.patch.object(browser.shutil, "which", lambda name: None):
            self.assertEqual(browser.server(self.folder)[0], sys.executable)

    def test_no_method_of_the_page_hides_another(self):
        """JavaScript takes the last of two with one name and says nothing. A second clear() of the stage broke every preview"""
        for path in (HERE / "page").glob("*.js"):
            for text in re.split(r"(?m)^(?:export )?class ", path.read_text("utf-8"))[1:]:
                names = re.findall(r"(?m)^  ((?:static |async |get |set )*\w+)\([^\n]*\{\r?$", text)
                self.assertTrue(names, path.name)
                self.assertEqual([name for name in {*names} if names.count(name) > 1], [], path.name)

    @unittest.skipUnless(shutil.which("node"), "Node.js is not here")
    def test_who_looks_from_far_outside_sees_no_fog(self):
        """The finished hall was black: its fog was there, and the camera still stood outside, where the whole house fits into the picture"""
        text = (HERE / "page" / "world.js").read_text("utf-8")
        own = "".join(re.search(rf"(?ms)^  {name}\(\) \{{.*?^  \}}\r?\n", text)[0] for name in ("within", "misty"))
        asks = f"""const out = [];
            const one = new (class {{ {own} }})();
            Object.assign(one, {{ mist: {{ to: 45 }}, controls: {{ target: 0 }}, light: 'day', misted: true, lit(name) {{ this.misted = this.within(); out.push(this.misted); }} }});
            for (const far of [10, 20, 90, 95, 12]) {{ one.camera = {{ position: {{ distanceTo: () => far }} }}; one.misty(); }}
            one.mist = null; one.misty(); one.misty();
            console.log(JSON.stringify(out));"""
        got = subprocess.run([shutil.which("node"), "-e", asks], capture_output=True, text=True, creationflags=browser.NO_WINDOW)
        self.assertEqual((got.stderr, json.loads(got.stdout or "null")), ("", [False, True, False]))  # it goes, comes back, and an area without fog has none

    @unittest.skipUnless(shutil.which("node"), "Node.js is not here")
    def test_a_floor_right_before_the_eye_is_no_wall(self):
        """Of many equal tiles there is one model, and each copy has a turn of its own. Without it every floor stood upright, so free floor was a wall, and the top of a wall was none.
        Free floor right before the eye still counts, but less: whoever looks down on it sees little of the room"""
        text = (HERE / "page" / "world.js").read_text("utf-8")
        method = re.search(r"(?ms)^  blocked\(.*?^  \}\r?\n", text)[0]
        looks = re.search(r"(?ms)^const TURN = .*?^\}\r?\n", text)[0].replace("export ", "") + re.search(r"(?m)^const FLOOR = .*$", text)[0]
        asks = f"""import * as THREE from {json.dumps((HERE / "three" / "three.module.js").as_uri())};
            {looks}
            const lies = new THREE.Matrix4().makeRotationX(-Math.PI / 2); // as the game's tiles lie in their model: z is up there
            const tiles = (wide, high, ...places) => {{ const many = new THREE.InstancedMesh(new THREE.PlaneGeometry(wide, high), new THREE.MeshBasicMaterial({{ side: THREE.DoubleSide }}), places.length); places.forEach((place, n) => many.setMatrixAt(n, place)); return many; }};
            const seen = (near, ...what) => {{
              const ground = new THREE.Group().add(...what), camera = new THREE.PerspectiveCamera(50, 1.5, 0.1, 500);
              ground.updateMatrixWorld(true);
              const one = Object.assign(new (class {{ {method} }})(), {{ ground, camera, ray: new THREE.Raycaster() }});
              return Math.round(100 * one.blocked(new THREE.Vector3(0, 5, 5), new THREE.Vector3(0, 0, 0), near));
            }};
            const flat = new THREE.Mesh(new THREE.PlaneGeometry(400, 400).applyMatrix4(lies), new THREE.MeshBasicMaterial({{ side: THREE.DoubleSide }}));
            const floor = tiles(400, 400, lies), above = tiles(400, 400, new THREE.Matrix4().makeTranslation(0, 1.8, 0).multiply(lies)), wall = tiles(400, 400, new THREE.Matrix4().makeTranslation(0, 0, 2));
            const [near, plain, most] = [seen(9, floor), seen(9, flat), seen(9, wall)];
            console.log(JSON.stringify([near === plain, near > 5 && near < most, seen(0, floor), seen(0, above), most > 30]));"""
        got = subprocess.run([shutil.which("node"), "--input-type=module", "-e", asks], capture_output=True, text=True, encoding="utf-8", creationflags=browser.NO_WINDOW)
        self.assertEqual((got.stderr, json.loads(got.stdout or "null")), ("", [True, True, 0, 100, True]))

    @unittest.skipUnless(shutil.which("node"), "Node.js is not here")
    def test_the_page_shows_the_sky_of_the_hour_and_lets_one_look_up(self):
        """The camera never went below the horizon, so of a sky one saw only what stands right above the land"""
        texts = [(HERE / "page" / name).read_text("utf-8") for name in ("heaven.js", "world.js")]
        at, upward = (re.search(rf"(?ms)^  {name}\([a-z]*\) \{{.*?^  \}}\r?\n", text)[0] for name, text in zip(("at", "upward"), texts))
        numbers = "".join(re.search(rf"(?m)^const {name} = .*?;", texts[1])[0] for name in ("EYES", "LEVEL"))
        asks = f"""{numbers} const domes = new Map([['a', {{}}], ['b', {{}}]]), seen = [], down = [];
            const sky = Object.assign(new (class {{ {at} }})(), {{ domes, lights: {{ day: {{ dome: 'a' }}, night: {{ dome: 'b' }}, torch: {{}} }} }});
            for (const light of ['day', 'night', 'torch', 'none']) {{ sky.at(light); seen.push([...domes.values()].map((dome) => dome.visible)); }}
            const one = Object.assign(new (class {{ {upward} }})(), {{ controls: {{}} }});
            for (const [far, about] of [[5, {{ eye: [] }}], [30, {{ eye: [] }}], [5, {{}}], [5, null]]) {{ Object.assign(one, {{ about, camera: {{ position: {{ distanceTo: () => far }} }} }}); one.upward(); down.push(Math.round(one.controls.maxPolarAngle * 57.296)); }}
            console.log(JSON.stringify([seen, down]));"""
        got = subprocess.run([shutil.which("node"), "-e", asks], capture_output=True, text=True, creationflags=browser.NO_WINDOW)
        self.assertEqual((got.stderr, json.loads(got.stdout or "null")), ("", [[[True, False], [False, True], [False, False], [False, False]], [104, 93, 93, 93]]))  # who stands near somebody sees 14 degrees up to where the camera points, and never from below the ground

    @unittest.skipUnless(shutil.which("node"), "Node.js is not here")
    def test_the_scripts_of_the_page_can_be_read(self):
        for path in [HERE / "server.mjs", *(HERE / "page").glob("*.js")]:
            got = subprocess.run([shutil.which("node"), "--check", str(path)], capture_output=True, text=True, creationflags=browser.NO_WINDOW)
            self.assertEqual((path.name, got.returncode, got.stderr), (path.name, 0, ""))
        asks = f"import('{(HERE / 'page' / 'names.js').as_uri()}').then((m) => console.log(JSON.stringify([m.called('pause1'), m.called('odd1'), m.sorted(['odd1', 'walk', 'pause1'])])))"
        got = subprocess.run([shutil.which("node"), "-e", asks], capture_output=True, text=True, creationflags=browser.NO_WINDOW)
        self.assertEqual(json.loads(got.stdout), ["Stands", "odd1", {"known": ["pause1", "walk"], "others": ["odd1"]}])

    @unittest.skipUnless(shutil.which("node"), "Node.js is not here")
    def test_what_is_read_begins_below_the_words_at_the_top(self):
        """The words of a wish took two lines, and the second one lay under the first tune"""
        text = (HERE / "page" / "page.js").read_text("utf-8").replace("\r\n", "\n")
        own, about = (re.search(rf"(?ms)^function {name}\(\) \{{.*?^\}}\n", text)[0] for name in ("under", "about"))
        self.assertEqual(about.rstrip().splitlines()[-2].strip(), "under();")  # last: the badge above the title takes a line, too
        asks = f"""const out = []; let head;
            const box = (left, top, width) => ({{ style: {{ top: '' }}, getBoundingClientRect() {{ return {{ left, width, top: parseFloat(this.style.top) || top }}; }} }});
            const lists = {{ read: box(210, 168, 860), sounds: box(0, 0, 0) }};
            const $ = (name) => lists[name], document = {{ querySelector: () => ({{ getBoundingClientRect: () => head }}) }};
            {own}
            for (head of [{{ right: 594, bottom: 189 }}, {{ right: 594, bottom: 150 }}, {{ right: 190, bottom: 400 }}, {{ right: 594, bottom: 189.4 }}]) {{ under(); out.push(lists.read.style.top); }}
            console.log(JSON.stringify([out, lists.sounds.style.top]));"""
        got = subprocess.run([shutil.which("node"), "-e", asks], capture_output=True, text=True, creationflags=browser.NO_WINDOW)
        self.assertEqual((got.stderr, json.loads(got.stdout or "null")), ("", [["201px", "", "", "202px"], ""]))  # it moves only if it has to, and not for words beside it

    @unittest.skipUnless(shutil.which("node"), "Node.js is not here")
    def test_a_line_goes_along_in_the_notes_that_are_played(self):
        asks = f"""globalThis.document = {{ createElement: (kind) => ({{ kind, kids: [], dataset: {{}}, style: {{ setProperty(name, value) {{ this[name] = value; }} }}, append(...more) {{ this.kids.push(...more); }},
                replaceChildren(...more) {{ this.kids = more; }}, setAttribute() {{}}, addEventListener(name, run) {{ this[name] = run; }} }}) }};
            import('{(HERE / 'page' / 'reading.js').as_uri()}').then(({{ read }}) => {{
                const parts = [{{ by: 'By night', text: 'a waltz', picture: 'notes.png', hear: 'a.mp3' }}, {{ by: 'A map', picture: 'map.png' }}, {{ text: 'Welcome!', hear: 'b.mp3' }}], heard = [];
                const shown = (hear) => {{ const place = document.createElement('article'); read(place, parts, () => false, () => {{}}, false, hear); return place.kids; }};
                const kinds = (rows) => rows.map((row) => row.kids.map((one) => one.className ?? one.kind));
                const rows = shown((button, file, {{ moved }}) => {{ heard.push(file); moved(0.4); }});
                for (const row of rows) row.kids.find((one) => one.className === 'hear')?.click({{ preventDefault() {{}} }});
                console.log(JSON.stringify([kinds(rows), heard, rows[0].kids[2].style['--far'], rows[0].kids[2].kids[0].src, kinds(shown(null))]));
            }});"""
        got = subprocess.run([shutil.which("node"), "-e", asks], capture_output=True, text=True, creationflags=browser.NO_WINDOW)
        self.assertEqual((got.stderr, json.loads(got.stdout or "null")), ("", [[["hear", "strong", "sheet", "p"], ["strong", "img"], ["hear", "p"]], ["a.mp3", "b.mp3"], 0.4, "notes.png",
                                                                               [["strong", "img", "p"], ["strong", "img"], ["p"]]]))  # on the phone nothing plays: there it is only a picture

    @unittest.skipUnless(shutil.which("node"), "Node.js is not here")
    def test_one_looks_into_a_room_at_what_it_is_about(self):
        """From above a hall was as small as a stamp, and nobody saw who sits on the throne"""
        tiles = [[x, y] for x in (1, 2, 3) for y in (4, 5, 6)]
        things = [{"is": ["creature", "king", ""], "name": "King Aldric", "at": [25, 45, 0], "looks": 0}, {"is": ["placeable", "seat", ""], "name": "Throne", "at": [25, 45, 0]},
                  *({"is": ["creature", "maid", ""], "name": f"Maid {n}", "at": [32 + n, 66, 0], "looks": 180} for n in (1, 2)),
                  {"is": ["placeable", "keg", ""], "name": "Keg", "at": [12, 66, 0]}, {"is": ["creature", "cook", ""], "name": "Cook", "at": [55, 5, 0], "looks": 0}, {"at": [25, 60, 0]}]
        asks = f"""import('{(HERE / 'page' / 'inside.js').as_uri()}').then(({{ eyes, standing }}) => {{
            const there = standing({json.dumps(things)}, [[0.4, 1.8], [0.8, 3], [0.4, 1.8], [0.4, 1.8], [0.5, 1]], {json.dumps(tiles)});
            const floor = {json.dumps(tiles)}.map((one) => [...one, 0]);
            const [{{ eye: [x, y] }}] = eyes(there, floor);
            const candle = [x * 0.4 + 25 * 0.6, y * 0.4 + 45 * 0.6, 0, 0.1, null, 0.4, 1.9]; // right before the best view of the king
            const later = standing([{{ is: ['coming', 'orc', ''], name: 'Orc', at: [25, 45, 0], looks: 90 }}, {{ is: ['creature', 'elf', ''], name: 'Elf', at: [15, 45, 0], looks: 90 }}], [[0.4, 2], [0.4, 1.8]], {json.dumps(tiles)});
            console.log(JSON.stringify([there.length, eyes(there, floor)[0], eyes(standing(undefined, [], {json.dumps(tiles)}), floor).length > 0, eyes([...there, [24, 49, 0, 0.1, null, 0.3, 1.9], [26, 49, 0, 0.1, null, 0.3, 1.9]], floor)[0], eyes([...there, candle], floor)[0], candle,
                later.map((one) => one[3] / later[1][3]), later[0][4]])); }})"""
        got = subprocess.run([shutil.which("node"), "-e", asks], capture_output=True, text=True, creationflags=browser.NO_WINDOW)
        self.assertEqual(got.stderr, "")
        many, best, bare, lit, past, candle, worth, looks = json.loads(got.stdout)
        self.assertEqual((worth, looks), ([0.5, 1], 90))  # who comes later is seen from the front, too, but whoever stands there counts more
        self.assertEqual((many, bare), (5, True))  # not the cook of another room, and no flame. A room without anything has a view, too
        x, y, up = best["eye"]
        self.assertTrue(10 < x < 40 and 40 < y < 70 and up < 3, best)
        self.assertGreater(y, 48, best)  # before his face
        self.assertLess(math.dist(best["to"][:2], (25, 45)), 8, best)
        x, y, _ = lit["eye"]
        self.assertGreater(y - 45, 1.5 * abs(x - 25), lit)  # two candlesticks before the throne: still his face, and not his side
        aside = lambda eye: abs((candle[0] - eye[0]) * (45 - eye[1]) - (candle[1] - eye[1]) * (25 - eye[0])) / math.dist(eye[:2], (25, 45))  # how far from the candlestick one looks at him
        self.assertLess(aside(best["eye"]), 0.01)
        self.assertGreater(aside(past["eye"]), 0.4, past)  # one looks past it
        self.assertGreater(past["eye"][1] - 45, 1.5 * abs(past["eye"][0] - 25), past)

    @unittest.skipUnless(shutil.which("node"), "Node.js is not here")
    def test_a_night_can_be_read_from_above(self):
        """A village at "rainy, night" has no light from all sides, so whoever looked at it from above saw a black plate"""
        asks = f"""import('{(HERE / 'page' / 'inside.js').as_uri()}').then(({{ moonlit }}) => console.log(JSON.stringify(
            [[[0, 0, 0], [0.5, 0.5, 0.5]], [[0.2, 0.2, 0.4], [1, 1, 1]], [[0.8, 0.8, 0.8], [0, 0, 0]]].map((one) => moonlit(...one)))))"""
        got = subprocess.run([shutil.which("node"), "-e", asks], capture_output=True, text=True, creationflags=browser.NO_WINDOW)
        self.assertEqual(got.stderr, "")
        night, day, bright = json.loads(got.stdout)
        self.assertTrue(night[2] > night[1] > night[0] > 0.2, night)  # blue
        self.assertEqual((day, bright), ([0.2, 0.2, 0.4], [0.8, 0.8, 0.8]))  # nothing is lent to a day, nor to who has enough
        self.assertIn("!this.misted && !base.torch) this.around.color.setRGB(...moonlit(", (HERE / "page" / "world.js").read_text("utf-8"))  # who walks in it has it as dark as it is, and with a torch, too

    @unittest.skipUnless(shutil.which("node"), "Node.js is not here")
    def test_the_light_on_a_way_walks_as_people_do_in_the_game(self):
        """There and back, 1.75 meters a second, with a second of rest at each station"""
        text = (HERE / "page" / "routes.js").read_text("utf-8")
        own = "".join(re.search(rf"(?ms)^  {name}\([a-z, ]*\) \{{.*?^  \}}\r?\n", text)[0] for name in ("walker", "update"))
        numbers = re.search(r"(?m)^const \[PACE, WAITS\] = .*?;", text)[0]
        asks = f"""class Spot {{ constructor(x, y, z) {{ Object.assign(this, {{ x, y, z }}); }} clone() {{ return new Spot(this.x, this.y, this.z); }} distanceTo(other) {{ return Math.hypot(this.x - other.x, this.z - other.z); }}
                lerp(other, part) {{ this.x += (other.x - this.x) * part; return this; }} }}
            const [THREE, PALE, spot] = [{{ SphereGeometry: class {{}} }}, '', ([x, y, z]) => new Spot(x, z, -y)]; {numbers}
            const one = new (class {{ {own} put() {{ const mark = {{ position: {{ set: (x) => {{ mark.x = x; }} }} }}; return mark; }} }})();
            one.walkers = [one.walker([[[0, 0, 0], [7, 0, 0]], [[7, 0, 0], [10.5, 0, 0]]], '')];
            console.log(JSON.stringify([0, 0.5, 2, 2, 1, 1, 1, 1, 1, 1, 1, 2, 2, 1].map((step) => {{ one.update(step); return Math.round(one.walkers[0].marks[0].x * 100) / 100; }})));"""
        got = subprocess.run([shutil.which("node"), "-e", asks], capture_output=True, text=True, creationflags=browser.NO_WINDOW)
        self.assertEqual((got.stderr, json.loads(got.stdout or "null")), ("", [0, 0, 3.5, 7, 7, 8.75, 10.5, 10.5, 8.75, 7, 7, 3.5, 0, 0]))

    def test_the_first_picture_is_of_the_room_with_the_people(self):
        rooms = [[1, "kitchen", [[4, 0], [4, 1]]], [2, "", [[1, 4], [1, 5], [2, 4]]], [3, "hall", [[7, 7]]]]
        self.assertEqual([scenes.main_room(rooms, people) for people in ([(45, 5)], [(45, 5), (12, 41), (25, 45)], [])], [1, 2, 2])

    def test_people_are_shown_and_not_their_clothes(self):
        """Six people with new clothes: the page showed five gowns on the same bearded man, and one of the six"""
        wearing = lambda name, *what: {"FirstName": name, "Equip_ItemList": [{"EquippedRes": one} for one in what]}
        files = {"gown.uti": {}, "hat.uti": {}, "robe.uti": {}, "keg.utp": {}, "queen.utc": wearing("Queen Ysolde", "gown"), "king.utc": wearing("King Aldric", "Robe"), "old.utc": wearing("Old Tom", "hat")}
        look = lambda some, *wearers, said="": tryout.worth_a_look(some, files.get, wearers, said)
        with mock.patch.object(tryout, "palette_name", lambda fields: fields["FirstName"]):
            self.assertEqual(look(["gown.uti", "hat.uti", "keg.utp", "king.utc", "queen.utc", "robe.uti"], said="Queen Ysolde: in a gown\nKing Aldric: in a robe"), (["queen.utc", "king.utc"], ["hat.uti", "keg.utp"]))
            self.assertEqual(look(["hat.uti"], "old.utc", "king.utc"), (["old.utc"], []))  # made two steps ago, in the same wish
            self.assertEqual(look(["gown.uti"]), ([], ["gown.uti"]))
            self.assertEqual([len(some) for some in look([f"{n}.utc" for n in range(20)] + ["keg.utp"] if files.update({f"{n}.utc": wearing(str(n)) for n in range(20)}) is None else ())], [tryout.MOST, 0])
        self.assertEqual(tryout.titled(["Ann", "Bob", " ", "Keg"], 2), ("2 people, Keg", "Ann, Bob, Keg"))
        self.assertEqual(tryout.titled(["Ann", "Ann"], 1), ("Ann", "Ann"))


def flag(n, at, up=(0, 0, 1), words="", **more):
    return {"n": n, "words": words, "at": list(at), "up": list(up), "look": "", "part": [], "seen": [n], **more}


class Follows(Planned):
    """An open page shows what was just saved, and marks what is new"""
    def setUp(self):
        super().setUp()
        self.game |= {"barrel.mdl": model("barrel", box("keg", (-0.4, -0.4, 0), (0.4, 0.4, 1))), "placeables.2da": b"2DA V2.0\n\n ModelName LightColor\n0 barrel ****\n1 barrel ****\n",
                      "lightcolor.2da": b"2DA V2.0\n\n RED GREEN BLUE\n0 0 0 0\n"}
        self.enterContext(mock.patch.object(plans.tilebook, "load", lambda name, haks=(): self.set))
        self.enterContext(mock.patch.object(following, "PAUSE", 0))
        self.area = self.plan.new_area("Old Mill", self.set, 5, 5)
        self.shown, self.on_page = [], {}
        self.page = types.SimpleNamespace(folder=self.folder, runs=True, is_open=True, on_page=self.on_page, follow=self.shown.append, says=lambda words: self.shown.append(f"TROUBLE {words}"))
        self.follower, self.saves = following.Follower(self.page), 0
        self.module = self.dir / "mill_agent.mod"
        self.module.write_bytes(b"")
        self.driver = types.SimpleNamespace(module=self.module, stamp=lambda: self.saves, check=types.SimpleNamespace(files=self.plan.drv.check.files))

    def saved(self, area="", scenes_=1):
        """Saves, and waits until so many scenes are there -> the last one"""
        self.saves += 1
        self.follower.after(self.driver, area)
        for _ in range(400):
            if len(self.shown) >= scenes_ and not self.follower.wanted:
                break
            time.sleep(0.01)
        self.assertEqual(len(self.shown), scenes_, self.shown)
        return self.scene(self.shown[-1]) if self.shown else {}

    def state(self):
        return following.areas_in(self.plan.drv.check.files())[self.area]

    def keg(self, n, **values):
        """Changes the so-many-eth barrel, or takes it away"""
        git, kind = jobs.load_gff(self.plan.drv.check.files()[f"{self.area}.git"])
        if values:
            git["Placeable List"][n].update(values)
        else:
            del git["Placeable List"][n]
        self.plan.kept(f"{self.area}.git", git, kind)

    def test_what_is_new_is_shown_and_marked(self):
        self.page.is_open = False
        self.assertEqual(self.saved(scenes_=0), {})  # the preview was shown, and the page is not there yet: from now on it is known what is new
        self.page.is_open = True
        self.plan.place(self.area, [{"kind": "placeable", "what": "Barrel", "x": 12, "y": 14}, {"kind": "placeable", "what": "Barrel", "x": 17, "y": 14}])
        scene = self.saved("Old Mill")
        self.assertEqual([scene[key] for key in ("state", "where", "area", "title", "said")], ["live", "mill_agent.mod", self.area, "Old Mill", "New: 2 × Barrel"])
        self.assertEqual([scene["things"][n]["at"][:2] for n, *_ in scene["news"]["marks"]], [[12, 14], [17, 14]])
        self.keg(0, Appearance=gff.Dword(1), X=gff.Float(12))
        self.assertEqual(self.saved(scenes_=2)["news"]["words"], "Changed: Barrel")
        self.keg(1, X=gff.Float(22))
        self.keg(0)
        scene = self.saved(scenes_=3)
        self.assertEqual((scene["said"], scene["news"]["marks"][0][1]), ("Moved: Barrel. Gone: Barrel", 22))
        self.keg(0, Tag=gff.CExoString("CLEANED"), Useable=gff.Byte(1))  # what nobody sees
        self.saves += 1
        self.assertEqual(self.follower.show(str(self.module), self.plan.drv.check.files(), ()), "")
        self.assertEqual(len(list((self.folder / "scenes").glob("*.json"))), following.KEPT)
        self.follower.after(self.driver)
        self.assertEqual(len(self.shown), 3)

    def test_of_ten_steps_in_a_row_only_the_last_state_is_drawn(self):
        """It drew each of them while the next one was made, and in one program only one thread computes at once: ten steps with an open page took three times as long as without one"""
        work = []
        self.follower.at_work = lambda: bool(work)
        self.saved(scenes_=0)
        work.append(1)
        for n in range(3):
            self.plan.place(self.area, [{"kind": "placeable", "what": "Barrel", "x": 5 + 5 * n, "y": 5}])
            self.saves += 1
            self.follower.after(self.driver, "Old Mill")
            time.sleep(0.15)
        self.assertEqual((self.shown, bool(self.follower.wanted)), ([], True))
        work.clear()
        self.saves -= 1
        self.assertEqual(self.saved("Old Mill")["news"]["words"], "New: 3 × Barrel")
        work.append(1)  # a call that takes longer: who looks sees something of it
        self.keg(0)
        with mock.patch.object(following, "LATEST", 0.2):
            self.assertEqual(self.saved("Old Mill", scenes_=2)["said"], "Gone: Barrel")

    def test_the_first_steps_with_a_page_that_was_open_before_are_seen_too(self):
        """Another module is opened, and the first look at it comes after three steps in a row. What the later ones brought is new nevertheless"""
        work = [1]
        self.follower.at_work = lambda: bool(work)
        for n in range(3):
            self.plan.place(self.area, [{"kind": "placeable", "what": "Barrel", "x": 5 + 5 * n, "y": 5}])
            self.saves += 1
            self.follower.after(self.driver, "Old Mill")
        work.clear()
        self.saves -= 1
        self.assertEqual(self.saved("Old Mill")["said"], "New: 2 × Barrel")

    def test_the_area_the_step_was_in_goes_first(self):
        other = self.plan.new_area("Barn", self.set, 3, 3)
        self.saved(scenes_=0)
        for area in (self.area, other):
            self.plan.place(area, [{"kind": "placeable", "what": "Barrel", "x": 5, "y": 5}])
        self.assertEqual(self.saved("Old Mill")["area"], self.area)
        for area in (self.area, other):
            self.plan.place(area, [{"kind": "placeable", "what": "Barrel", "x": 15, "y": 15}])
        self.on_page["area"] = other
        self.assertEqual(self.saved(scenes_=2)["area"], other)
        third = self.plan.new_area("Attic", self.set, 3, 3)
        scene = self.saved(scenes_=3)
        self.assertEqual((scene["area"], scene["news"]), (third, {"words": "A new area", "marks": [], "tiles": []}))

    def test_nothing_is_done_for_a_closed_page_and_trouble_stays_there(self):
        self.page.runs = self.page.is_open = False  # there was no preview at all
        self.driver.check.files = lambda: self.fail("it was read for nobody")
        self.follower.after(self.driver)
        self.page.runs, self.page.is_open, self.driver.check.files = True, True, lambda: {f"{self.area}.are": b"broken", f"{self.area}.git": b"broken"}
        self.saved(scenes_=0)
        self.driver.check.files = lambda: {f"{self.area}.are": b"broken, too"}
        self.follower.after(types.SimpleNamespace(**vars(self.driver) | {"stamp": lambda: "another"}))
        for _ in range(200):
            if self.shown:
                break
            time.sleep(0.01)
        self.assertIn("TROUBLE The newest state can't be shown", self.shown[0])
        self.follower.after(None)

    def test_another_ground_and_light_are_told(self):
        before = self.state()
        self.assertFalse(changes.between(before, before))
        are, kind = jobs.load_gff(before[0])
        for n in (6, 7):
            are["Tile_List"][n]["Tile_Height"] = gff.Int(1)
        are["SunAmbientColor"] = gff.Dword(5)
        are["OnEnter"] = gff.ResRef("x")
        self.plan.kept(f"{self.area}.are", are, kind)
        news = changes.between(before, self.state())
        self.assertEqual((news.words, news.for_page([], 5)["tiles"]), ("Ground: 2 tiles. Light, weather or sounds changed", [[1, 1, 5], [2, 1, 5]]))
        elf, barrel = (changes.Thing(kind, "a", "A", "", (4.0, 5.0, 0.0), 0.0, "") for kind in ("creature", "placeable"))
        there = [{"is": [kind, "a", "A"], "at": at} for kind in ("creature", "placeable") for at in ([9.0, 5.0, 0.0], [4.9, 5.0, 0.0])]
        self.assertEqual([n for n, *_ in changes.News([elf, barrel]).for_page(there, 5)["marks"]], [1, -1])  # the light is around the elf on the chair, and not beside it
        for tile in are["Tile_List"]:
            tile["Tile_ID"] = gff.Int(77)
        self.plan.kept(f"{self.area}.are", are, kind)
        self.assertTrue(changes.between(before, self.state()).words.startswith("The ground is another"))
        are["Width"], are["Height"] = gff.Int(1), gff.Int(25)
        self.plan.kept(f"{self.area}.are", are, kind)
        self.assertTrue(changes.between(before, self.state()).words.startswith("The area is 1 × 25 tiles now"))

    def test_many_new_things_are_told_in_a_few_words(self):
        thing = lambda name, kind="creature": changes.Thing(kind, "x", "X", name, (0, 0, 0), 0, "")
        rows = [thing("King Aldric"), *[thing("Guard")] * 2, *[thing(f"Servant {n}") for n in range(6)], thing("Fire", "sound"), thing("Waypoint", "waypoint")]
        self.assertEqual(changes.counted(rows), "King Aldric, Servant 0, Servant 1, 2 × Guard and 6 more")
        self.assertEqual(changes.counted(rows[-2:]), "sound Fire, Waypoint")

    def test_the_finished_scene_is_looked_at_without_a_page(self):
        seen, shows, there = [], [], [("creature", "King", 12.0, 14.0, 0.0)]
        stage_ = mock.Mock(area=lambda *args, **more: seen.append((args[5:7], more)) or "scene-1", person=lambda: "models/p.glb")
        ground = lambda *_: mock.Mock(look_out=lambda x, y, way=None: (x, y, 0, 90), open_for=lambda *_: 12)
        files = {**self.plan.drv.check.files(), "module.ifo": b""}
        ifo, load = {"Mod_Entry_Area": self.plan.area("Old Mill"), "Mod_Entry_X": 5, "Mod_Entry_Y": 6}, aurora_mcp.load_gff
        with (mock.patch.multiple(aurora_mcp, tileset_named=lambda name: self.set, stage_for=lambda **_: stage_, module_haks=lambda: [], own_files=lambda: files, load_gff=lambda data: (ifo, b"IFO ") if data == b"" else load(data),
                                  page=mock.Mock(show=lambda scene, how="browser": shows.append(how) or (None, ""))),
              mock.patch.object(aurora_mcp.viewpoint, "standing", lambda git: there), mock.patch.object(aurora_mcp.walk, "Walk", ground)):
            said = [aurora_mcp.preview(area=f"Old Mill > {where}")[0] for where in ("way in", "heart: a mill with a king")]
        self.assertEqual(shows, ["off", "off"])
        self.assertTrue(all("People there: 1 King" in text for text in said), said)
        self.assertEqual([(spot, down) for (spot, down), _ in seen], [((5, 6, 0, 90), 14), ((12, 14, 0, 90), 38)])
        self.assertEqual(["heart" in more for _, more in seen], [False, True])

    def test_one_looks_up_at_the_sky_that_is_there(self):
        seen, files = [], self.plan.drv.check.files()
        stage_ = mock.Mock(area=lambda *args, **more: seen.append((args[5:7], more)) or "scene-1", skies=lambda are: {"day": "sky_1_e"}, data_of=lambda name: b"# best seen to 90 degrees\n" if name == "sky_1_e.mdl" else b"")
        ground = mock.Mock(width=8, height=8, up=lambda x, y, free=False: 0.0, look_out=lambda x, y, way=None: (x, y, 0, way), open_for=lambda x, y, way, most: most)
        with mock.patch.multiple(aurora_mcp, tileset_named=lambda name: self.set, stage_for=lambda **_: stage_, module_haks=lambda: [], own_files=lambda: files, recipes=browser.Recipes(self.dir / "shown.json"),
                                 page=mock.Mock(show=lambda scene, how="browser": (None, ""))), mock.patch.object(aurora_mcp.walk, "Walk", lambda *_: ground):
            said = [aurora_mcp.preview(area=f"Old Mill > {where}")[0] for where in ("sky", "the sky, to the west", "sky looking south")]
            stage_.skies = lambda are: {}
            with self.assertRaisesRegex(Exception, 'has no sky. shape_terrain\\(area="oldmill", steps='):
                aurora_mcp.preview(area="Old Mill > sky")
        self.assertEqual([re.search(r"looks (\w+)", text)[1] for text in said], ["east", "west", "south"])  # one that was painted knows where its moons hang, any other shows what lies open
        self.assertEqual({(down, more["behind"]) for (_, down), more in seen}, {(aurora_mcp.viewpoint.SKYWARD, aurora_mcp.viewpoint.BACK)})

    def test_a_plan_shows_what_it_adds(self):
        files, scenes_ = dict(self.plan.drv.check.files()), []
        stage_ = mock.Mock(area=lambda *args, **more: scenes_.append(args) or "scene-1", person=lambda: "models/p.glb")
        with mock.patch.multiple(aurora_mcp, tileset_named=lambda name: self.set, stage_for=lambda **_: stage_, module_haks=lambda: [], own_files=lambda: files, recipes=browser.Recipes(self.dir / "shown.json")):
            aurora_mcp.seen_area("Old Mill", "", None, None, [{"kind": "placeable", "what": "Barrel", "x": 12, "y": 14}])
            aurora_mcp.seen_area("Old Mill", "", None, None, None)
        self.assertEqual([args[-1] and args[-1].words for args in scenes_], ["New: Barrel", None])


class Flags(Tried):
    """The numbered tags that the user puts on the page"""
    HALL = {"id": "hall-1", "name": "hall", "title": "Old Hall", "area": "hall", "inside": True, "rooms": [[1, "dining hall", [[0, 0], [1, 0]]], [2, "kitchen", [[2, 0]]]], "things": [
        {"model": "a", "name": "Throne", "at": [5, 8, 0], "is": ["placeable", "plc_throne", "SEAT"], "looks": 180}, {"model": "b", "name": "Long Table", "at": [12, 5, 0], "is": ["placeable", "plc_table", "TABLE"], "looks": 180},
        {"model": "c", "name": "Guard", "at": [25, 5, 0], "is": ["creature", "guard", "GUARD"], "looks": 90}, {"model": "flame"}],
        "flags": [flag(1, (14.2, 3.1, 0), words="a statue here"), flag(2, (5, 7.7, 0.9), (0, -1, 0), "darker", thing=0, part=["throne01"], shot="hall-1-tag2"), flag(3, (12.1, 5.2, 0.8), thing=1, seen=[1, 2, 3], shot="hall-1-tag3"),
                  flag(4, (9, 9.9, 1.5), (0, -1, 0), look="tin01_wall01"), flag(5, (24.8, 5, 1.7), thing=2, part=["head_g", "neck_g"])]}

    def setUp(self):
        super().setUp()
        self.stage = self.dir / "stage"
        (self.stage / "scenes").mkdir(parents=True)
        (self.stage / "shots").mkdir()
        self.kept(self.HALL)

    def kept(self, scene):
        (self.stage / "scenes" / f"{scene['id']}.json").write_text(json.dumps(scene), "utf-8")

    def test_only_what_belongs_there_is_kept(self):
        rows = [flag(1, (1, 2, 3), words="  darker,\n please ", thing=2, on={"mesh": 1, "face": [3, 4, 5], "share": [0.2, 0.3, 0.5]}, shot="../../x", more="no"), flag(2, ("a", 2, 3)), flag(3, (1, 2, float("inf"))), "no", {"n": "4", "at": [1, 2, 3]},
                flag(5, (1, 2, 3), thing=-1, on={"mesh": "x"}), {"n": 6, "at": [0, 0, 0]}]
        kept = flags.clean(rows)
        self.assertEqual([row["n"] for row in kept], [1, 5, 6])
        self.assertEqual((kept[0]["words"], kept[0]["shot"], kept[0]["on"]["face"], "more" in kept[0], "thing" in kept[1]), ("darker, please", "", [3, 4, 5], False, False))
        self.assertEqual(flags.clean({"no": "list"}), [])
        self.assertEqual(len(flags.clean([flag(n, (0, 0, 0)) for n in range(1, 99)])), flags.MOST)

    def test_the_page_tells_and_the_next_preview_has_them_again(self):
        page = browser.Browser(self.stage)
        page.listen(types.SimpleNamespace(stdout=[json.dumps({"flags": [flag(7, (1, 1, 0))], "scene": "hall-1"}).encode(), json.dumps({"flags": [], "scene": "gone-1"}).encode()]), None)
        self.assertEqual([row["n"] for row in json.loads((self.stage / "scenes" / "hall-1.json").read_text())["flags"]], [7])
        self.assertEqual([row["n"] for row in flags.carried_on(self.stage, "hall")], [7])
        self.assertEqual(flags.carried_on(self.stage, "other hall"), [])
        old = time.time() - 3 * 86400
        os.utime(self.stage / "scenes" / "hall-1.json", (old, old))
        self.assertEqual(flags.carried_on(self.stage, "hall"), [])

    def test_their_pictures_stay_as_long_as_they(self):
        for name in ("hall-1", "hall-1-tag2", "hall-1-tag9"):
            (self.stage / "shots" / f"{name}.jpg").write_bytes(b"x")
        long_ago = time.time() - 5000
        for path in (self.stage / "shots").iterdir():
            os.utime(path, (long_ago, long_ago))
        browser.tidy(self.stage)
        self.assertEqual(sorted(path.stem for path in (self.stage / "shots").iterdir()), ["hall-1", "hall-1-tag2"])

    def test_each_says_what_it_stands_on(self):
        told = flags.told(self.HALL)
        self.assertEqual(told[0], 'Tag 1, the user wrote "a statue here": the ground, room 1, the dining hall at 14.2, 3.1 m, tile 1, 0; 2.9 m southeast of the Long Table.')
        self.assertEqual(told[1], "Tag 2, the user wrote \"darker\": the front of Throne (placeable plc_throne, tag SEAT), 0.90 m up. It stands in room 1, the dining hall at 5.0, 8.0 m. For set_properties: 'hall > SEAT at 5, 8'.")
        self.assertIn("Tag 3: the top of Long Table (placeable plc_table, tag TABLE), 0.80 m up at 12.1, 5.2 m. It stands in room 1, the dining hall at 12.0, 5.0 m.", told[2])
        self.assertRegex(told[3], r"^Tag 4: a wall that looks south \(.*picture tin01_wall01\), 1.5 m up, room 1")
        self.assertIn("Tag 5: the head of Guard (creature guard, tag GUARD), 1.70 m up, on its top. It stands in room 2, the kitchen", told[4])
        alone = {"title": "Box", "things": [{"name": "Box", "looks": 180, "at": [0, 0, 0]}], "flags": [flag(1, (0.3, 0, 0.5), (1, 0, 0), thing=0, part=["lid_l", "box"], look="wood")]}
        self.assertEqual(flags.told(alone), ["Tag 1: the lid of Box, 0.50 m up, on its left side. The piece is called lid_l > box (picture wood)."])
        houses = {"title": "Rural", "places": [[0, 0, 20, 20, "Barn", "2 × 2 tiles"]], "flags": [flag(1, (4, 5, 3), (0, -1, 0))]}
        self.assertEqual(flags.told(houses), ["Tag 1: a wall that looks south of the Barn, 2 × 2 tiles, 3.0 m up."])

    def test_words_for_a_piece(self):
        for names, words in ((["Rbicep_g"], "the right upper arm"), (["pmh0_shol019g", "Lshoulder_g"], "the left shoulder"), (["c_gob_lhand"], "the left hand"), (["Box12", "Lwing01"], "the left wing"), (["throne"], ""), (["lhand"], "what the left hand holds")):
            self.assertEqual(flags.part_of(names), words, names)

    def test_a_tag_is_heard_in_plain_words(self):
        for text, number in (("tag 3", 3), ("my 3rd tag", 3), ("the third flag", 3), ("at tag #4", 4), ("next to my 2nd tag", 2), ("tag number 7.", 7), ("a chest at tag 3", 0), ("TAG", 0), ("a tag team of 3", 0), ("STAG 3", 0)):
            self.assertEqual(flags.alone(text), number, text)
        self.assertTrue(flags.mentioned({"things": [{"next_to": "tag 2"}]}))
        self.assertFalse(flags.mentioned({"values": {"Tag": "MILL", "HP": 3}, "x": 2}))

    def read(self, people=False, **given):
        return flags.read(given, self.stage, people)

    def test_a_tag_is_a_place_for_the_tools(self):
        self.assertEqual(self.read(area="", next_to="tag 1"), {"area": "hall", "next_to": "14.2, 3.1"})  # exactly there
        self.assertEqual(self.read(area="hall", next_to="my 2nd tag")["next_to"], "SEAT at 5, 8")  # beside the throne
        self.assertEqual(self.read(area="hall", next_to="tag 3")["next_to"], "12.1, 5.2, 0.8 m up")  # on the table
        self.assertEqual(self.read(True, area="hall", next_to="tag 3")["next_to"], "TABLE at 12, 5")  # but nobody is set on it
        self.assertEqual(self.read(area="hall", things=[{"what": "Bookshelf", "kind": "placeable", "next_to": "tag 4"}, {"what": "Guard", "kind": "creature", "next_to": "tag 3", "facing": "tag 2"}, {"what": "Hut", "x": 1, "y": 2}])["things"], [
            {"what": "Bookshelf", "kind": "placeable", "next_to": "9, 9.3", "facing": "south"}, {"what": "Guard", "kind": "creature", "next_to": "TABLE at 12, 5", "facing": "SEAT at 5, 8"}, {"what": "Hut", "x": 1, "y": 2}])
        self.assertEqual(self.read(area="hall", what="a gong", where="at tag 1")["where"], "14.2, 3.1")
        self.assertEqual(self.read(area="", what="two statues beside my 1st tag", where=""), {"area": "hall", "what": "two statues", "where": "14.2, 3.1"})
        self.assertEqual(self.read(what="tag 2", values={"Scale": 1.5}), {"what": "hall > SEAT at 5, 8", "values": {"Scale": 1.5}})
        self.assertEqual(self.read(what="hall > GUARD", values={"Next To": "tag 1", "Facing": "my 2nd tag", "Name": "Tag 1"})["values"], {"Next To": "14.2, 3.1", "Facing": "SEAT at 5, 8", "Name": "Tag 1"})
        moved = lambda what: self.read(what=what, values={"Next To": "tag 3"})["values"]["Next To"]
        self.assertEqual((moved("hall > CANDLE"), moved("hall > GUARD at 25, 5"), moved("hall > guard")), ("12.1, 5.2, 0.8 m up", "TABLE at 12, 5", "TABLE at 12, 5"))
        self.assertEqual(self.read(what="module", values={"Start": "Old Hall at tag 1, facing north"})["values"], {"Start": "Old Hall at 14.2, 3.1, facing north"})
        self.assertEqual(flags.read({"area": "hall", "next_to": "tag 3"}, self.stage, ground=lambda area, x, y: 0.4)["next_to"], "12.1, 5.2, 0.4 m up")  # from the ground there
        self.assertEqual(self.read(area="Old Hall", next_to="tag 1")["area"], "hall")

    def test_a_tag_on_a_rug_is_that_spot(self):
        rug = {"model": "r", "name": "Red Rug", "at": [18, 5, 0], "is": ["placeable", "plc_rug", "RUG"], "looks": 180}
        self.kept(self.HALL | {"things": [*self.HALL["things"], rug], "flags": [flag(1, (17.2, 4.1, 0.04), thing=4)]})
        self.assertEqual([self.read(people, area="hall", next_to="tag 1")["next_to"] for people in (False, True)], ["17.2, 4.1"] * 2)  # not beside the rug
        self.assertEqual(self.read(area="", what="a guard at tag 1")["what"], "a guard at 17.2, 4.1")
        self.assertEqual(self.read(what="tag 1", values={"Facing": "east"})["what"], "hall > RUG at 18, 5")

    def test_a_tag_on_who_is_not_there_yet_is_that_spot(self):
        """No tool finds somebody who only comes later, but the ground where they will be is there"""
        troll = {"model": "t", "name": "Troll", "at": [18, 5, 0], "is": ["coming", "nw_troll", ""], "looks": 180, "comes": "Ambush 1, when all before them are dead"}
        self.kept(self.HALL | {"things": [*self.HALL["things"], troll], "flags": [flag(1, (18.2, 5.1, 1.9), thing=4, words="stronger"), flag(2, (17.5, 5, 0))]})
        self.assertEqual([self.read(people, area="hall", next_to="tag 1")["next_to"] for people in (False, True)], ["18, 5"] * 2)
        said, ground = flags.told(flags.found(self.stage)[0])
        self.assertRegex(said, r'^Tag 1, the user wrote "stronger": .*Troll \(nw_troll\), who isn\'t there yet: Ambush 1, when all before them are dead, 1\.90 m up\. Shown in room \d.* at 18\.0, 5\.0 m\. No tool finds anybody there: change what brings them\.$')
        self.assertNotIn("Troll", ground)

    def test_a_building_goes_by_tiles(self):
        self.assertEqual(self.read(area="hall", things=[{"what": "Hut", "next_to": "tag 5", "turns": 1}])["things"], [{"what": "Hut", "turns": 1, "x": 2, "y": 0}])  # a building stands on whole tiles

    def test_a_preview_begins_at_a_tag(self):
        shown = {"what": "", "area": "", "steps": None, "things": None, "tool": "", "values": None}
        self.assertEqual(self.read(**shown | {"area": "tag 1"})["area"], "hall > 14.2, 3.1")
        self.assertEqual(self.read(**shown | {"area": "Old Hall > my 4th tag"})["area"], "hall > 9, 9.3, south")
        self.assertEqual(self.read(**shown | {"tool": "furnish", "values": {"what": "two statues beside tag 1"}})["values"], {"what": "two statues", "area": "hall", "where": "14.2, 3.1"})
        self.assertEqual(self.read(**shown | {"tool": "edit_blueprint", "values": {"name": "Box", "values": {"Description": "My 3rd flag"}}})["values"], {"name": "Box", "values": {"Description": "My 3rd flag"}})
        with self.assertRaisesRegex(ValueError, "the front of Throne.*Say what it is instead"):
            self.read(**shown | {"what": "tag 2"})

    def test_what_is_only_planned_is_no_place_for_the_tools_that_make(self):
        self.kept(self.HALL | {"state": "preview", "number": 4})
        there = lambda area, x, y: None  # no such area in the module
        with self.assertRaisesRegex(ValueError, r"Tag 1 is in Old Hall, which is only a preview so far. preview\(number=4, things="):
            flags.read({"area": "", "next_to": "tag 1"}, self.stage, ground=there)
        shown = {"area": "", "steps": None, "things": [{"what": "Statue", "kind": "placeable", "next_to": "tag 1"}], "number": 4}
        self.assertEqual(flags.read(shown, self.stage, ground=there)["things"][0]["next_to"], "14.2, 3.1")

    def test_a_tag_stays_on_its_thing_in_the_next_picture(self):
        throne, table, guard, flame = self.HALL["things"]
        carried = flags.carried_on(self.stage, "hall", [flame, guard | {"at": [22, 5, 0]}, table, {**table, "at": [40, 5, 0]}])
        self.assertEqual([(row["n"], row.get("thing"), row["at"]) for row in carried], [(1, None, [14.2, 3.1, 0]), (2, None, [5, 7.7, 0.9]), (3, 2, [12.1, 5.2, 0.8]), (4, None, [9, 9.9, 1.5]), (5, 1, [21.8, 5, 1.7])])
        self.kept(self.HALL | {"id": "hall-2", "things": [flame], "flags": flags.carried_on(self.stage, "hall", [flame])})  # the throne it was on is gone
        os.utime(flags.file_of(self.stage, "hall-2"), (time.time() + 5,) * 2)
        self.assertEqual([(one.number, one.part, one.thing) for one in flags.found(self.stage)[1]], [(n, [], None) for n in range(1, 6)])
        self.assertTrue(flags.told(flags.found(self.stage)[0]))
        flags.file_of(self.stage, "hall-2").unlink()
        self.kept(self.HALL | {"area": "hall001"})  # the toolset gave it another file name
        self.assertEqual(len(flags.carried_on(self.stage, "hall001", self.HALL["things"])), 5)

    def test_a_tag_within_a_sentence(self):
        for said, meant in (("a guard next to my 2nd tag, facing tag 1", "a guard next to SEAT at 5, 8, facing 14.2, 3.1"), ("a candle on tag 3", "a candle at 12.1, 5.2, 0.8 m up"), ("a banner at tag 4", "a banner at 9, 9.3, facing south"),
                            ('a sign at tag 1 with "Look at my 3rd flag" on it', 'a sign at 14.2, 3.1 with "Look at my 3rd flag" on it')):
            self.assertEqual(self.read(what=said, area=""), {"what": meant, "area": "hall"})
        with self.assertRaisesRegex(ValueError, 'Tag 2, the user wrote "darker": the front of Throne.*Say what it is instead'):
            self.read(what="make tag 2 darker", area="")

    def test_what_a_tag_can_not_be(self):
        with self.assertRaisesRegex(ValueError, "There is no tag 9. There are: 1, 2, 3, 4, 5"):
            self.read(next_to="tag 9")
        with self.assertRaisesRegex(ValueError, "Tag 1 is in hall, not in mill"):
            self.read(area="mill", next_to="tag 1")
        with self.assertRaisesRegex(ValueError, "Tag 1.*no object whose settings"):
            self.read(what="tag 1", values={"Scale": 2})
        self.kept({"id": "box-2", "title": "Box", "flags": [flag(1, (0, 0, 1), (1, 0, 0))]})
        os.utime(self.stage / "scenes" / "hall-1.json", (time.time() - 60,) * 2)
        with self.assertRaisesRegex(ValueError, "Tag 1 is no place in an area"):  # the latest one with this number
            self.read(next_to="tag 1")
        self.assertEqual(self.read(next_to="tag 2", area="")["area"], "hall")
        for path in (self.stage / "scenes").iterdir():
            path.unlink()
        with self.assertRaisesRegex(ValueError, "The user has set none: on the preview page they press Tag"):
            self.read(next_to="tag 1")

    def test_places_as_the_tools_take_them(self):
        for text, parts in (("Well", ("Well", None, None, 0)), ("CHAIR at 30, 41", ("CHAIR", 30, 41, 0)), ("30.5, 41.2", ("", 30.5, 41.2, 0)), ("30.5, 41.2, 0.8 m up", ("", 30.5, 41.2, 0.8)), ("Room 3, 4", ("Room 3, 4", None, None, 0))):
            self.assertEqual(whereto.handle(text), parts)
        names = lambda area: ["CHAIR", "Old Well"]
        for text, rest, place in (("a guard next to the CHAIR at 30, 41", "a guard", {"next_to": "CHAIR", "x": 30, "y": 41}), ("a candle at 30.5, 41, 0.8 m up", "a candle", {"x": 30.5, "y": 41, "up": 0.8}),
                                  ("a guard at 3, 4, facing the well at 9, 9", "a guard", {"x": 3, "y": 4, "facing": (9, 9)}), ("a guard at 3, 4, facing 14.2, 3.1", "a guard", {"x": 3, "y": 4, "facing": (14.2, 3.1)}),
                                  ("four stools around CHAIR at 3.5, 4", "four stools", {"next_to": "CHAIR", "x": 3.5, "y": 4, "around": True}), ("a man with a stick by his side at 30, 40", "a man with a stick by his side", {"x": 30, "y": 40})):
            self.assertEqual(whereto.taken_out(text, {"hall": "Hall"}, names, "hall"), (rest, place), text)

    def test_the_agent_looks_at_them(self):
        for name, color in (("hall-1-tag2", "red"), ("hall-1-tag3", "blue")):
            Image.new("RGB", (96, 60), color).save(self.stage / "shots" / f"{name}.jpg")
        with mock.patch.object(aurora_mcp, "DATA", self.dir):
            error, text, pictures = self.call("look_at_tags", number=2)
            self.assertEqual((error, pictures, text.count("Tag ")), (False, 1, 1), text)
            self.assertIn('"tag 2" works as a place', text)
            error, text, pictures = self.call("look_at_tags")
            self.assertEqual((error, pictures, text.count("\nTag ")), (False, 1, 5), text)
            self.assertEqual(self.call("look_at_tags", number=9)[:2], (True, "Error executing tool look_at_tags: There is no tag 9. There are: 1, 2, 3, 4, 5."))
        rows = flags.of(self.HALL)
        self.assertEqual([path.stem for path in flags.shots(self.stage, rows)], ["hall-1-tag3"])  # it shows 1, 2 and 3, and the others have none
        self.assertEqual([path.stem for path in flags.shots(self.stage, rows, 2)], ["hall-1-tag2"])
        self.assertEqual(flags.shots(self.stage, rows, 5), [])

    def test_tools_get_the_real_place(self):
        got = []
        with mock.patch.object(aurora_mcp, "DATA", self.dir), mock.patch.object(aurora_mcp, "jobs", lambda: types.SimpleNamespace(with_looks=lambda area, things: (things, []), place=lambda area, things: got.append((area, things)) or ["OK"], somebody=[], on_ground=lambda *_: 0)), \
                mock.patch.object(aurora_mcp, "area_names", lambda: {"hall": "Old Hall"}):
            self.assertFalse(self.call("place", area="hall", things=[{"kind": "placeable", "what": "Statue", "next_to": "my 1st tag"}])[0])
            error, text, _ = self.call("place", area="hall", things=[{"kind": "placeable", "what": "Statue", "next_to": "tag 9"}])
        self.assertEqual(got, [("hall", [{"kind": "placeable", "what": "Statue", "next_to": "14.2, 3.1"}])])
        self.assertEqual((error, "There is no tag 9" in text), (True, True))


class Tools(Tried):
    """preview, make_it and prefer, as a client calls them"""
    def setUp(self):
        super().setUp()
        self.shot = self.dir / "shot.jpg"
        Image.new("RGB", (64, 48), "#446688").save(self.shot)
        self.shown = []
        self.page = mock.Mock(show=lambda scene, how="browser": self.shown.append((scene, how)) or (self.shot, ""), about=lambda scene: {})
        self.recipes = browser.Recipes(self.dir / "stage" / "shown.json")
        self.enterContext(mock.patch.multiple(aurora_mcp, page=self.page, recipes=self.recipes))
        self.enterContext(mock.patch.object(settings, "FILE", self.dir / "settings.txt"))
        self.enterContext(mock.patch.dict(os.environ))
        os.environ.pop("AURORA_PREVIEW", None)  # whoever runs the tests may have set it

    def test_a_preview_is_kept_and_made_without_sending_it_again(self):
        piece = scenes.Piece({"model": "models/x.glb", "name": "Black Box"}, (0, 0, 0), (1, 1, 1), [], [])
        with mock.patch.multiple(aurora_mcp, are_people=lambda *_: lambda line: "guard" in line, there_already=lambda *_: None, module_haks=lambda: []), mock.patch.multiple(
                aurora_mcp, seen_things=lambda lines, name, hak, **more: ([piece] * len(lines), [f"Shown: {line}" for line in lines]), seen_people=lambda lines, name, hak: ([piece], ["Shown: somebody"])):
            error, text, pictures = self.call("preview", what="a black box; a guard with a spear\na red chest")
        self.assertEqual((error, pictures, text.splitlines()), (False, 1, ["New files, if it needs any, go into my_things.hak; for another give values={\"hak\": \"NAME\"}.", "Shown: somebody", "Shown: a black box", "Shown: a red chest", "Only shown, nothing is made. Ask the user whether you shall make it like that. After their yes: make_it(1, user_said=\"their words\")."]))
        self.assertEqual(self.recipes.get(1)["steps"], [["make_person", {"who": "a guard with a spear", "name": "", "hak": "my_things"}], ["make_thing", {"what": "a black box\na red chest", "name": "", "hak": "my_things"}]])
        made, calls = [], lambda name: lambda **values: made.append((name, values)) or f"Made by {name}"
        with mock.patch.multiple(aurora_mcp, make_person=calls("make_person"), make_thing=calls("make_thing")):
            error, text, _ = self.call("make_it", area="area1", x=5, y=6, user_said="yes, great")
        self.assertEqual((error, text), (False, f"Made by make_person\nMade by make_thing\nIt is in {aurora_mcp.where_it_is()}."))
        self.assertEqual([(name, values["area"], values["x"]) for name, values in made], [("make_person", "area1", 5), ("make_thing", "area1", 5)])
        self.page.made.assert_called_once()
        self.assertFalse(aurora_mcp.calm)
        self.assertTrue(self.call("make_it", number=7)[0])

    def test_the_first_line_names_the_hak_that_was_written(self):
        self.assertEqual([aurora_mcp.goes_into([step]) for step in (["make_person", {"hak": "Mine.hak"}], ["make_person", {}], ["make_rule", {}], ["new_area", {}], ["make_item", {}])], [["mine"], ["my_things"], ["my_things"], [], []])
        make = lambda what, hak, **_: aurora_mcp.brought_in(hak, {"b.mdl": b"2"}) and "Made the box"
        with mock.patch.object(aurora_mcp, "session", None), mock.patch.object(aurora_mcp, "make_thing", make), mock.patch.object(
                aurora_mcp, "follow_along", lambda _: None), mock.patch.object(hakbox, "write", lambda hak, *_, **__: (self.dir / f"{hak}.hak", True)):
            for number in (1, 2):
                self.recipes.add(number, "s", "Box", [["make_thing", {"what": "a box", "hak": "zz_own"}]])
                self.assertEqual(self.call("make_it", number=number, user_said="yes")[1].splitlines(), ["Written into zz_own.hak.", "Made the box", "It is in zz_own.hak, and no module has it yet: say which one shall have it."])

    def test_nothing_is_written_while_it_is_only_tried(self):
        before = {path: path.stat().st_mtime_ns for path in self.dir.rglob("*") if path.is_file()}
        haks = {path.name for path in (base.HOME / "hak").iterdir()}
        with aurora_mcp.only_tried() as files:
            answer = aurora_mcp.into_hak("zz_new", {"a.mdl": b"1"}, ["Looks good"], blueprints={"a.utc": b"4"})
            aurora_mcp.brought_in("zz_new", {"b.mdl": b"2"}, {"b.uti": b"3"})
        self.assertEqual(sorted(files), ["a.mdl", "a.utc", "b.mdl", "b.uti"])
        self.assertIn("Looks good", answer if isinstance(answer, str) else answer[0])
        self.assertEqual({path.name for path in (base.HOME / "hak").iterdir()}, haks)
        self.assertEqual({path: path.stat().st_mtime_ns for path in self.dir.rglob("*") if path.is_file()}, before)
        self.assertIsNone(aurora_mcp.dry)
        with contextlib.suppress(ZeroDivisionError), aurora_mcp.only_tried():
            raise ZeroDivisionError
        self.assertIsNone(aurora_mcp.dry)  # also when something went wrong

    def test_a_plan_goes_on_by_its_number(self):
        steps = [["new_area", {"name": "Goblin Camp", "tileset": "thill", "width": 4, "height": 4}]]
        self.recipes.add(3, "scene-3", "Goblin Camp", steps)
        found = hills()
        stage_ = mock.Mock(area=lambda *args, **more: "scene-4", person=lambda: "models/p.glb")
        with mock.patch.multiple(aurora_mcp, tileset_named=lambda name: found, tileset_by=lambda name: found, stage_for=lambda **_: stage_, module_haks=lambda: [], own_files=dict), mock.patch.object(people, "is_somebody", lambda *_: False):
            error, text, _ = self.call("preview", number=3, things=[{"what": "Hut", "x": 1, "y": 1}, {"what": "Palace", "x": 2, "y": 2}])
            self.assertFalse(error, text)
            self.assertIn("Hut at tile (1, 1)", text)
            self.assertIn("NOT POSSIBLE, thing 2, Palace: Nothing is called 'Palace'", text)
            self.assertIn("preview(number=4, things=[...])", text)
            self.assertEqual(self.recipes.get(4)["steps"], [*steps, ["place", {"area": "Goblin Camp", "things": [{"what": "Hut", "x": 1, "y": 1}]}]])
            error, text, _ = self.call("preview", area="Yard", tileset="thill")
            self.assertEqual((error, "needs tileset and size" in text), (True, True))
        self.recipes.add(5, "scene-5", "A box", [["make_thing", {"what": "a box"}]])
        self.assertIn("Preview 5 is no plan", self.call("preview", number=5, things=[{"what": "Hut", "x": 1, "y": 1}])[1])

    def test_a_new_area_from_words_is_shown_first(self):
        found, scenes_ = hills(), []
        stage_ = mock.Mock(area=lambda *args, **more: scenes_.append((args, more)) or "scene-1", person=lambda: "models/p.glb")
        values = {"name": "Goblin Camp", "tileset": "thill", "width": 4, "height": 4}
        with mock.patch.multiple(aurora_mcp, tileset_named=lambda name: found, tileset_by=lambda name: found, stage_for=lambda **_: stage_, module_haks=lambda: [], own_files=dict):
            error, text, _ = self.call("preview", tool="new_area", values=values)
            self.assertFalse(error, text)
            self.assertIn("Shown: goblincamp (Goblin Camp), Hills, 4 x 4 tiles", text)
            self.assertIn("After their yes: make_it(1", text)
            self.assertEqual(scenes_[0][0][:2], ("goblincamp", "Goblin Camp"))
            self.assertIn("Field required", self.call("preview", tool="new_area", values={"tileset": "thill"})[1])
            made = []
            with mock.patch.multiple(aurora_mcp, new_area=lambda **what: made.append(what) or "Made and saved", at_once=lambda *_: (0, [])):
                self.assertIn("NOTHING WAS MADE YET", self.call("make_it", number=1)[1])
                self.assertTrue(self.call("make_it", number=1, user_said="yes")[1].startswith("Made and saved\nIt is in "))
        self.assertEqual([{key: value for key, value in what.items() if value} for what in made], [values])

    def test_what_the_user_says_on_the_page_reaches_the_agent(self):
        self.recipes.add(2, "box-1", "Black Box", [])
        aurora_mcp.on_page("a bit larger", False, "box-1")
        self.assertNotIn("yes", self.recipes.get(2))
        aurora_mcp.on_page("", True, "box-1")
        self.assertEqual(self.recipes.get(2)["yes"], "yes")
        told = ["On the preview page, about 'Black Box' (preview 2): a bit larger", "On the preview page, about 'Black Box' (preview 2): Yes, make it: make_it(2)"]
        self.assertEqual(aurora_mcp.on_the_page, told)  # another agent on this computer hears nothing of it
        said = aurora_mcp.heard()
        self.assertEqual([line for line in told if line not in said], [])
        self.assertEqual(aurora_mcp.heard(), "")
        with mock.patch.object(aurora_mcp, "PAGE_SAID", self.dir / "said"):  # an agent that also listens while it does nothing gets a folder for it
            aurora_mcp.on_page("larger", False, "box-1")
            self.assertTrue(aurora_mcp.inbox.waiting(self.dir / "said"))
            self.assertIn("(preview 2): larger", aurora_mcp.heard())
            self.assertFalse(aurora_mcp.inbox.waiting(self.dir / "said"))

    def test_the_page_gets_the_list_of_what_was_asked_for(self):
        page, told = browser.Browser(self.dir / "stage"), []
        page.tell, page.server = lambda **what: told.append(what), types.SimpleNamespace(poll=lambda: None)
        (page.folder / "scenes").mkdir(parents=True, exist_ok=True)
        for scene in ("inn-1", "inn-2"):
            (page.folder / "scenes" / f"{scene}.json").write_text('{"flags": []}', "utf-8")
        flags.changed(page.folder, "inn-1")
        flags.changed(page.folder, "inn-2")
        self.recipes.told, asked = page.asked, [{"words": "a dog", "state": "missing"}]
        self.recipes.add(2, "inn-2", "Inn", [], scenes=["inn-1", "inn-2", "gone-1"])
        self.recipes.note(2, done=1)
        self.assertEqual(told, [])  # nobody told their words, so there is nothing to draw
        self.recipes.note(2, asked=asked)
        self.recipes.note(2, asked=asked)
        times = [(page.folder / "scenes" / f"{scene}.json").stat().st_mtime for scene in ("inn-1", "inn-2")]
        self.assertLess(*times)  # the newest one stays the newest
        self.assertEqual((told, page.about("inn-1")["asked"], page.about("gone-1")), ([{"asked": "inn-2"}, {"asked": "inn-1"}], asked, {}))

    def test_tags_are_told_once_until_they_change(self):
        self.recipes.add(2, "box-1", "Black Box", [])
        folder = self.dir / "stage" / "scenes"
        folder.mkdir(parents=True, exist_ok=True)
        said = []
        with mock.patch.object(aurora_mcp, "DATA", self.dir):
            for words, tags in (("darker", [flag(1, (0, 0, 1))]), ("", [flag(1, (0, 0, 1))]), ("lighter", [flag(1, (0, 0, 1), words="here")])):
                (folder / "box-1.json").write_text(json.dumps({"id": "box-1", "title": "Black Box", "flags": tags}), "utf-8")
                aurora_mcp.on_page(words, not words, "box-1")
                said.append(aurora_mcp.heard().count("\nTag 1"))
        self.assertEqual(said, [1, 0, 1])

    def test_nothing_is_made_without_the_users_yes(self):
        made = []
        for n in (1, 2, 3):
            self.recipes.add(n, f"s-{n}", f"Box {n}", [["make_thing", {"what": f"box {n}"}]])
        aurora_mcp.on_page("", True, "s-1")  # the button of the page
        aurora_mcp.heard()
        with mock.patch.multiple(aurora_mcp, make_thing=lambda what, area="": made.append(what) or "Made", at_once=lambda *_: (0, [])):
            self.assertEqual(self.call("make_it", number=1)[0], False)
            error, text, _ = self.call("make_it")
            self.assertEqual((error, "NOTHING WAS MADE YET. Preview 3 shows 'Box 3', and the user has not said yes to it" in text), (True, True), text)
            self.assertTrue(self.call("make_it", number=2, user_said="  ")[0])
            self.assertFalse(self.call("make_it", number=2, user_said="looks good")[0])
            settings.FILE.write_text("preview: off\n", "utf-8")  # who wants no page isn't asked either
            self.assertFalse(self.call("make_it", number=3)[0])
            settings.FILE.unlink()
            self.assertIn("Preview 3 is made already, all of it.", self.call("make_it", number=3, user_said="yes")[1])  # said twice by mistake
            with mock.patch.object(aurora_mcp, "fast_until", time.time() + 60):  # fast mode asks nothing
                self.assertFalse(self.call("make_it", number=3, area="area1")[0])  # the same once more, in another place
        self.assertEqual(made, ["box 1", "box 2", "box 3", "box 3"])

    def test_the_page_says_in_which_file_it_is(self):
        folder = self.dir / "modules"
        folder.mkdir()
        (folder / "mill.mod").write_bytes(b"")
        for module, words in (("mill_agent", "the working copy mill_agent.mod. Your mill.mod is unchanged"), ("lone_agent", "the working copy lone_agent.mod"), ("inn", "inn.mod, your new module")):
            with mock.patch.object(aurora_mcp, "session", types.SimpleNamespace(module=folder / f"{module}.mod")):
                self.assertEqual(aurora_mcp.where_it_is(), words)

    def test_a_tool_that_is_only_tried_gets_the_same_checks(self):
        self.assertEqual(aurora_mcp.called_so("change_armor", {"name": "x", "pieces": {"torso": 3}}), {"name": "x", "pieces": {"torso": 3}})
        for tool, values, words in (("change_armor", {"name": "x", "shoulders": 3}, "change_armor has no shoulders. It takes: name, pieces"), ("open_module", {}, "tool is one of"), ("make_monster", {"hak": "x"}, "Field required")):
            error, text, _ = self.call("preview", tool=tool, values=values)
            self.assertEqual((error, words in text), (True, True), text)
        self.assertIn("Say what", self.call("preview")[1])

    def test_recipes_and_likings_are_kept(self):
        for n in range(1, 5):
            browser.Recipes(self.dir / "r.json", most=3).add(n, f"s{n}", f"Thing {n}", [])
        kept = browser.Recipes(self.dir / "r.json", most=3)
        self.assertEqual(([one["number"] for one in kept.all()], kept.next(), kept.get()["title"], kept.get(3)["scene"], kept.get(1), kept.get(scene="s2")["number"]), ([2, 3, 4], 5, "Thing 4", "s3", None, 2))
        self.assertEqual(settings.of("preview"), "browser")
        self.assertIn("preview: address", self.call("prefer", what="preview", choice="Address")[1])
        self.assertEqual((settings.of("preview"), "browser = the page opens" in settings.FILE.read_text("utf-8")), ("address", True))
        settings.FILE.write_text("Preview = off  # as I like it\ncolor: red\npreview\n", "utf-8")
        self.assertEqual(settings.said(), {"preview": "off"})
        settings.FILE.write_text("preview: sideways\n", "utf-8")
        self.assertEqual(settings.of("preview"), "browser")
        self.assertIn("preview is one of browser", self.call("prefer", what="preview", choice="sideways")[1])
        self.assertIn("There is no setting", self.call("prefer", what="weather", choice="sun")[1])

    def test_two_servers_never_give_the_same_number_and_lose_nothing(self):
        """Two agents at work at the same moment: each was drawing its preview 2, and the one that was written down later pushed the other one out, with all that it takes to make it"""
        path = self.dir / "r.json"
        one, other = browser.Recipes(path), browser.Recipes(path)
        one.add(1, "s1", "A hall", [], module="a.mod")
        self.assertEqual((one.next(), one.next(), other.next(), other.next()), (2, 2, 3, 3))
        other.add(3, "s3", "A mill", [], module="b.mod")
        self.assertEqual((one.next(), other.next()), (4, 5))  # what is behind the newest one is over
        path.with_suffix(".numbers").write_text("cut off", "utf-8")
        self.assertEqual((other.next(), one.next()), (4, 5))

        def works(kept, numbers):
            for number in numbers:
                kept.add(number, f"s{number}", "x", [], module="c.mod")
                kept.note(number, yes="yes")
        both = [threading.Thread(target=works, args=(kept, range(first, 40, 2))) for kept, first in ((one, 10), (other, 11))]
        for thread in both:
            thread.start()
        for thread in both:
            thread.join(120)
        self.assertEqual({row["number"]: row.get("yes") for row in one.all()}, {1: None, 3: None, **dict.fromkeys(range(10, 40), "yes")})
        self.assertEqual((one.get(module="a.mod")["title"], one.get(module="b.mod")["title"]), ("A hall", "A mill"))  # the last one of its own module
        self.assertEqual((one.call_off(lambda its: its == "b.mod"), sorted(one.call_off(lambda its: its == "c.mod"))), ([], [*range(10, 40)]))
        self.assertEqual({row.get("yes") for row in other.all()}, {None, ""})

    def test_a_list_that_can_not_be_read_is_not_taken_for_an_empty_one(self):
        """Another program held the file for a moment, while a preview was added. All previews of all servers were gone: before [1, 2, 3, 4, 5, 6], after [7]"""
        path = self.dir / "r.json"
        kept = browser.Recipes(path)
        for n in range(1, 7):
            kept.add(n, f"s{n}", "x", [])
        real, held = Path.read_text, [40]  # so many times it can't be read, one hundredth of a second after another

        def held_by_another(file, *given, **how):
            if file == path and held[0]:
                held[0] -= 1
                raise PermissionError(13, "Permission denied")
            return real(file, *given, **how)
        with mock.patch.object(Path, "read_text", held_by_another):
            kept.add(7, "s7", "x", [])
            self.assertEqual([one["number"] for one in kept.all()], [*range(1, 8)])
            held[0] = 10 ** 6
            with mock.patch.object(browser.time, "sleep"):
                for change in (lambda: kept.add(8, "s8", "x", []), lambda: kept.note(1, yes="yes"), kept.next, kept.call_off):
                    with self.assertRaisesRegex(OSError, "is held by another program. Nothing was changed"):
                        change()
            held[0] = 0
        self.assertEqual([one["number"] for one in kept.all()], [*range(1, 8)])
        path.write_text("[{\"numb", "utf-8")  # and one that was cut off long ago
        with mock.patch.object(browser.time, "sleep"):
            kept.add(9, "s9", "x", [])
        self.assertEqual(([one["number"] for one in kept.all()], path.with_suffix(".damaged").read_text("utf-8")), ([9], "[{\"numb"))

    def test_make_it_under_the_picture_before_it_does_not_count_for_the_new_one(self):
        """It took two seconds to draw the larger one. Meanwhile they pressed the button under the smaller one, and the larger one was made"""
        self.recipes.add(2, "hall-2", "A hall and a cellar", [], scenes=["hall-1", "hall-2"])
        said = []
        with mock.patch.multiple(aurora_mcp.page, scene="hall-2", since=float("inf"), says=said.append):
            aurora_mcp.on_page("", True, "hall-1")
            self.assertEqual((len(said), self.recipes.get(2).get("own")), (1, None))
            with mock.patch.object(aurora_mcp.page, "since", time.monotonic() - aurora_mcp.SEEN - 1):  # they see it, and their page sends the other name a moment late
                aurora_mcp.on_page("", True, "hall-1")
            self.assertEqual((len(said), self.recipes.get(2)["own"]), (1, True))
        aurora_mcp.heard()

    def test_fast_mode_opens_no_page(self):
        with mock.patch.multiple(aurora_mcp, seen_words=lambda *_: ("a-1", "A", ["A thing"], []), module_haks=lambda: []):
            self.call("preview", what="Barrel")
            self.desk.fast = True
            self.call("preview", what="Barrel")
        self.assertEqual(self.shown, [("a-1", "browser"), ("a-1", "")])

    def test_a_tileset_is_shown_by_some_of_every_folder(self):
        entries = [{"path": [folder, f"{folder} {n}"], "group": n} for folder, many in (("Features", 5), ("Groups", 2)) for n in range(many)]
        found = tryout.some(types.SimpleNamespace(entries=entries), 5)
        self.assertEqual([entry["path"][1] for entry in found], ["Features 0", "Groups 0", "Features 1", "Groups 1", "Features 2"])


if __name__ == "__main__":
    unittest.main()
