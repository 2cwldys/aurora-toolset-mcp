"""Tests of the library tilesets: buildings in cliffs, tilesets that are changed, new ones from the tile maker, and the way of a finished one into the game"""
import io
import json
import math
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from mcp.server.mcpserver.exceptions import ToolError
from nwn import erf
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import content  # noqa: E402
import gamemodels  # noqa: E402
import gamepictures  # noqa: E402
import glb  # noqa: E402
import hakbox  # noqa: E402
import hardplaces  # noqa: E402
import modelbook  # noqa: E402
import modelbox  # noqa: E402
import modeltext  # noqa: E402
import paper  # noqa: E402
import rehearsal  # noqa: E402
import rulebook  # noqa: E402
import shelf  # noqa: E402
import test_smallgame  # noqa: E402
import tilebook  # noqa: E402
import tilemix  # noqa: E402
import tilesets  # noqa: E402
import walk  # noqa: E402
from module_check import load_gff  # noqa: E402
from terrain import Tileset  # noqa: E402
from test_harness import HOME, SET, glb_of, hill_set, pack  # noqa: E402


class Tilesets(base.WithToolset):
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
        for wrong, why in ((dict(place="only grass"), "another kind of place"), (dict(place="volcano"), "volcano"), (dict(at=(4, 0, 0)), "over the edge"), (dict(wide=9), "wide is 1 to 4"),
                           (dict(model="plc_hutt"), "The game has no model 'plc_hutt'")):  # not that every object in the file is only a help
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
        (picture, corners), *_ = gamemodels.meshes(files["xthill_n001.mdl"])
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
        paint = lambda color: gamepictures.dds(Image.new("RGBA", (128, 128), (*color, 255)))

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
        now = gamemodels.measured(gamemodels.meshes(text.encode()))
        self.assertAlmostEqual(now["abc01_plaster1"]["scale"], 4, 2)  # 16 m for 4 repeats, as on the house that is there; ours had 2
        self.assertAlmostEqual(now["mine_c"]["scale"], 2, 2)
        text, worn = tilemix.dress(new, files, hills, {"mine_a": "abc01_roof2", "mine_b": None})
        self.assertEqual(worn, {"mine_a": ("abc01_roof2", "as asked")})
        front = Image.new("RGB", (128, 128), (200, 180, 140))  # one that somebody painted: its left is a dark timber, its right a light wall
        front.paste((60, 40, 20), (0, 0, 40, 128))
        front.paste((90, 50, 30), (0, 0, 128, 50))
        out = io.BytesIO()
        front.save(out, "TGA")
        once = new.replace("4 0 0\n    4 4 0\n    0 4 0", "1 0 0\n    1 1 0\n    0 1 0")
        self.assertEqual(tilemix.dress(once, {**files, "mine_b.tga": out.getvalue()}, hills)[1], {})  # a house after a picture keeps its look, the roof with it
        self.assertTrue(tilemix.dress(once, files, hills)[1])
        for wish, why in (({"mine_z": "abc01_roof2"}, "has no picture mine_z"), ({"mine_a": "abc01_roof9"}, "no picture abc01_roof9")):
            with self.assertRaisesRegex(ValueError, why):
                tilemix.dress(new, files, hills, wish)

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
        with mock.patch.object(tilesets, "run", run), mock.patch.object(tilesets, "node_there", lambda: "node.exe"), mock.patch.object(modelbox, "game", lambda: {"tcn01_wood04.dds": gamepictures.dds(grain)}), \
                mock.patch.object(modelbox, "repeats", lambda name: 2.0):
            design = {"name": "X", "interior": False}
            _, _, said, own = tilesets.make(design, {"art/tower.glb": str(path), "art/floor.png": str(HOME / "floor.png")})
            self.assertEqual(seen["design"], design)
            self.assertEqual(self.outward(seen["art/tower.glb"]), 1)
            self.assertEqual(seen["art/tower.glb"][0].material.picture.getpixel((5, 5)), Image.open(io.BytesIO(modelbox.tga(gamepictures.read_picture(gamepictures.dds(grain), ".dds")))).convert("RGBA").getpixel((5, 5)))
            self.assertIn("art/tower.glb: Repaired: 12 triangles", said)
            self.assertFalse(Path(seen["files"]["art/tower.glb"]).exists())  # it was only for the tile maker
            _, _, said, _ = tilesets.make(design, {"art/tower.glb": str(path)}, repair=False)
            self.assertEqual((self.outward(seen["art/tower.glb"]), said), (0, "ok"))
            self.assertIsNotNone(seen["art/tower.glb"][0].material.picture)  # the game's picture comes along anyway
        self.assertTrue(tilesets.indoors({}))
        self.assertFalse(tilesets.indoors({"interior": False, "prefix": "ztf01"}))
        self.assertFalse(tilesets.indoors({"prefix": "ztf10"}))
        self.assertTrue(path.is_file())

    def test_a_new_tileset_is_told_beside_one_of_the_game(self):
        """The nearest by its words, inside for inside. Walls of twice the height are asked about and stay as they are"""
        game = {code: types.SimpleNamespace(title=code, interior=rooms) for code, rooms in (("tde01", True), ("tin01", True), ("ttr01", False), ("ttd01", False))}
        walls = lambda found: {"triangles": 200, "height": 3 * found.interior, "thick": 1.2}
        with tempfile.TemporaryDirectory(dir=HOME) as folder, mock.patch.object(tilebook, "load", game.__getitem__), mock.patch.object(modelbook, "walls", walls):
            self.assertEqual(tilesets.compared(Path(folder)), "")
            for design, code, asked in (({"name": "Old Dungeons", "interior": True, "geometry": {"wallHeight": 6}}, "tde01", True), ({"name": "The Halls", "geometry": {"wallHeight": 3.5}}, "tin01", False),
                                        ({"name": "Red Desert", "interior": False}, "ttd01", False), ({"name": "Dungeon", "interior": False}, "ttr01", False)):
                (Path(folder) / "tileset.json").write_text(json.dumps(design), "utf-8")
                said = tilesets.compared(Path(folder))
                self.assertIn(f"({code}): a usual tile has 200 triangles", said)
                self.assertEqual(("wanted?" in said, "3 m high and 1.2 m thick" in said), (asked, design.get("interior", True)), said)

    def test_the_games_pictures_are_read_and_repainted(self):
        grass = Image.new("RGBA", (16, 8), (100, 100, 100, 255))
        pack(HOME / "hak" / "core.hak", b"HAK ", {"ttest.set": SET, "meadow.dds": gamepictures.dds(grass)})
        made = tilemix.repainted({"meadow": [2, 1, 0.5]}, ["core"])
        self.assertEqual(list(made), ["meadow.dds"])
        for got, want in zip(gamepictures.read_picture(made["meadow.dds"], "meadow.dds").getpixel((5, 5)), (200, 100, 50, 255)):
            self.assertAlmostEqual(got, want, delta=8)
        with self.assertRaisesRegex(ValueError, "no picture nothing"):
            tilemix.repainted({"nothing": [1, 1, 1]}, ["core"])

    def test_a_tileset_goes_to_the_game_without_replacing_something_else(self):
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


class OnPaper(unittest.TestCase):
    """In a small made-up game, so also where no game is"""
    HOUSE = dict(hak="my_things", name="Boat House", place="Water beside Floor", model="plc_bookshelf", turn=180)

    def test_a_building_is_shown_before_it_is_made(self):
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            said, *_ = module.call("build_into", base="tkeep", **self.HOUSE)
            self.assertIn("SHOWN ONLY. NOTHING WAS MADE YET", said)
            self.assertNotIn("No picture", said)
            self.assertEqual(([one["title"] for one in module.on_page()], module.haks()), (["Keep"], {}))
            module.yes()
            self.assertEqual([one["path"][-1] for one in tilebook.read("tkeep", files=module.haks()["my_things"]).entries], ["Exit 1", "Stairs Down 1", "Storage Room 1", "Boat House"])

    def test_a_building_that_is_taken_out_leaves_a_picture_of_the_rest(self):
        """It is drawn by doing the step once more, and where it is done already nothing of that name is left to take out"""
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            said, *_ = module.call("change_tileset", base="tkeep", hak="my_things", hide=["Storage Room 1"])
            self.assertIn("Features > Storage Room 1 is no longer in the palette", said)
            self.assertNotIn("No picture", said)
            self.assertEqual([one["title"] for one in module.on_page()], ["Keep"])

    def test_a_new_tileset_and_what_is_built_in_it_are_one_wish(self):
        """The toolset builds the module again for each hak that it gets, which takes a minute or more. So the module gets this one when all is in it, and all of it can be seen before"""
        wishes = (("change_tileset", dict(base="tkeep", hak="my_things", code="bkeep", title="Blue Keep", pictures={"keep_floor": [0.7, 0.85, 1.3]})), ("build_into", dict(base="Blue Keep", **self.HOUSE)),
                  ("change_tileset", dict(base="bkeep", hak="my_things", hide=["Storage Room 1"])), ("new_area", dict(name="Landing", tileset="bkeep", width=4, height=4, rooms="an empty hall")))
        for looks_first in (False, True):
            with self.subTest(looks_first=looks_first), paper.opened(test_smallgame.world(), looks_first=looks_first) as module:
                for tool, wish in wishes:
                    if tool == "new_area" and not looks_first:
                        self.assertEqual(module.call("add_haks", haks=["my_things"], on_top=True), ["Added and saved: my_things"])
                    said, *_ = module.call(tool, **wish)
                    self.assertNotIn("No picture", said)
                    self.assertIn("SHOWN ONLY" if looks_first else "Made and saved" if tool == "new_area" else "The module doesn't use it yet", said)
                if looks_first:
                    self.assertEqual([one["title"] for one in module.on_page()], ["Blue Keep", "Landing"])
                    self.assertIn("Made as shown: 1. change tileset Blue Keep; 2. build into Boat House; 3. change tileset bkeep; 4. new area Landing.", module.yes()[0])
                self.assertEqual([one["path"][-1] for one in tilebook.read("bkeep", files=module.haks()["my_things"]).entries], ["Exit 1", "Stairs Down 1", "Boat House"])
                self.assertEqual(str(load_gff(module.files()["landing.are"])[0]["Tileset"]), "bkeep")
                with self.assertRaisesRegex(ToolError, "There is a tileset bkeep already"):
                    module.call(*wishes[0][:1], **wishes[0][1])

    def test_a_look_that_breaks_costs_only_the_picture(self):
        """What a library makes can still be made, though a fault keeps it from drawing that. The tests see the fault"""
        library, broken = shelf.SHELF["tilesets"], mock.Mock(side_effect=TypeError("two values for one name"))
        with mock.patch.object(library, "tools", [one._replace(sees=broken) if one.sees else one for one in library.tools]), paper.opened(test_smallgame.world(), looks_first=True) as module:
            with mock.patch.object(rehearsal, "strict", False):
                self.assertIn("No picture: two values for one name", module.call("build_into", base="tkeep", **self.HOUSE)[0])
            module.yes()
            self.assertIn("tkeep.set", module.haks()["my_things"])
            with self.assertRaisesRegex(ToolError, "TypeError: two values"):
                module.call("build_into", base="tkeep", **{**self.HOUSE, "name": "Second"})


if __name__ == "__main__":
    unittest.main()
