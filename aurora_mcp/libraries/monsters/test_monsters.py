"""Tests of the library monsters: a new body on the bones of a creature of the game"""
import io
import math
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

from nwn import gff
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import aurora_mcp  # noqa: E402
import glb  # noqa: E402
import hakbox  # noqa: E402
import modelbox  # noqa: E402
import monsters  # noqa: E402
import moves  # noqa: E402
import palette  # noqa: E402
import paper  # noqa: E402
import shelf  # noqa: E402
import skeletons  # noqa: E402
import test_smallgame  # noqa: E402
from hakfile import Hak  # noqa: E402
from module_check import load_gff, packed  # noqa: E402
from test_guests import hall  # noqa: E402
from test_harness import HOME, glb_of, template  # noqa: E402


class Monsters(base.WithToolset):
    def test_the_nearest_creature_lends_its_bones(self):
        """Nobody has to know what the game calls it. A creature that is named wins, for then nothing is chosen"""
        rows = ["Bear_Black", "Dog_Dire_Wolf", "Dog_Wolf", "Goblin_Chief_A", "Goblin_A", "Spider_Giant", "Giant_Fire", "Golem_Stone", "Golem_Iron", "Snake_Cobra", "Troll_Chieftain", "Troll"]
        table = hakbox.Table(("2DA V2.0\n\n LABEL RACE MODELTYPE\n" + "".join(f"{n} {label} c_{n} S\n" for n, label in enumerate(rows))).encode())
        self.enterContext(mock.patch.object(skeletons, "game", lambda: {f"c_{n}.mdl": b"" for n in range(len(rows))}))
        for name, about, label in (("Frost Wolf", "", "Dog_Wolf"), ("Old Dire Wolf", "", "Dog_Dire_Wolf"), ("Goblin King", "", "Goblin_A"), ("Fire Giant", "", "Giant_Fire"), ("Giant Spiders", "", "Spider_Giant"), ("Iron Golem with horns", "", "Golem_Iron"),
                                   ("Sea Serpent", "", "Snake_Cobra"), ("Grumbak", "A troll that lost an arm.", "Troll"), ("Black Statue", "", "Golem_Stone")):
            row, said = monsters.alike(name, about, table)
            self.assertEqual(rows[int(row)], label, name)
            self.assertIn(f"{label} is the creature", said)
        with self.assertRaisesRegex(ValueError, "nothing was made. Say which one it is built like: moves_like="):  # black alone makes no bear
            monsters.alike("Black Terror", "It is evil.", table)

    def walker(self):
        """A trunk on two feet, and what makes its walk: far: how far a foot goes back under it, half of it before and half behind; up: how high all of it is"""
        root = moves.Bone("c", None, (0, 0, 0), (0, 0, 0, 1))
        trunk = moves.Bone("trunk", root, (0, 0, 1), (0, 0, 0, 1))
        feet = [moves.Bone(name, trunk, (x, 0, -1), (0, 0, 0, 1)) for name, x in (("lfoot", -0.2), ("rfoot", 0.2))]
        for bone, (x, y, z), (wide, deep, high) in ((trunk, (0, 0, 1), (0.2, 0.2, 0.8)), (feet[0], (-0.2, 0, 0), (0.05, 0.1, 0.1)), (feet[1], (0.2, 0, 0), (0.05, 0.1, 0.1))):
            bone.spots = [(x + a * wide, y + b * deep, z + c * high) for a in (-1, 1) for b in (-1, 1) for c in (0, 1)]

        def walk(far=0.5, up=0.0, name="cwalk", **more):
            left = [(0, (-0.2, far / 2, -1)), (0.5, (-0.2, -far / 2, -1)), (0.75, (-0.2, 0, -0.8)), (1, (-0.2, far / 2, -1))]
            right = [(0, (0.2, -far / 2, -1)), (0.25, (0.2, 0, -0.8)), (0.5, (0.2, far / 2, -1)), (1, (0.2, -far / 2, -1))]
            return moves.Move(name, 1.0, places={"trunk": [(0, (0, 0, 1 + up))], "lfoot": left, "rfoot": right}, **more)
        return [root, trunk, *feet], walk

    def test_a_movement_that_looks_wrong_is_told(self):
        """Each with exactly one fault, and beside it one that is still fine"""
        bones, walk = self.walker()
        told = lambda move, donor=None: moves.judged(bones, move, donor or walk(), 1.8)[0]
        nods = lambda *keys: walk(turns={"trunk": [(when, (0, math.sin(math.radians(much / 2)), 0, math.cos(math.radians(much / 2)))) for when, much in keys]})
        self.assertEqual(told(walk()), [])
        self.assertEqual((told(walk(up=-0.05)), told(walk(up=0.05))), ([], []))
        self.assertRegex(" ".join(told(walk(up=-0.2))), r"^CHECK cwalk: at \d\.\d\d s it is 0\.20 m deeper in the ground than the donor\.")
        self.assertRegex(" ".join(told(walk(up=0.4))), r"^CHECK cwalk: its feet are never on the ground, 0\.40 m too high\.")
        self.assertRegex(" ".join(told(nods((0, 0), (0.5, 0), (0.52, 60), (1, 0)))), r"^CHECK cwalk: trunk jerks at 0\.50 s \(3000 degrees a second\)")
        self.assertEqual(told(nods((0, 0), (0.5, 0), (0.52, 20), (1, 0))), [])
        self.assertEqual(told(nods((0, 0), (0.5, 0), (0.52, 60), (1, 0)), nods((0, 0), (0.5, 0), (0.52, 55), (1, 0))), [])  # its donor is as quick
        turned = nods((0, 0), (0.5, 10), (0.52, 10), (1, 0))
        turned.turns["trunk"][2] = 0.52, tuple(-v for v in turned.turns["trunk"][2][1])
        self.assertEqual(told(turned), [])  # the same turn, written the other way

    def test_a_walk_with_shorter_steps_gets_a_shorter_way(self):
        """Or it slides over the ground"""
        bones, walk = self.walker()
        for far, part in ((0.5, None), (0.49, None), (0.25, 0.5), (0.8, 1.6)):
            found = moves.judged(bones, walk(far), walk(), 1.8)[1]
            self.assertEqual(found and round(found, 3), part, far)
        self.assertIsNone(moves.judged(bones, walk(0.25, name="ca1slashl"), walk(name="ca1slashl"), 1.8)[1])  # a blow goes nowhere

    def test_a_walk_that_goes_backwards_is_told(self):
        """Its feet pushed forward, and nothing was said"""
        bones, walk = self.walker()
        for name in ("cwalk", "crun"):
            checks, part = moves.judged(bones, walk(-0.5, name=name), walk(name=name), 1.8)
            self.assertRegex(" ".join(checks), f"^CHECK {name}: its feet push forward while they stand on the ground, so it seems to walk backwards")
            self.assertIsNone(part)  # its way stays that of the donor
        self.assertEqual(moves.judged(bones, walk(-0.5, name="ca1slashl"), walk(name="ca1slashl"), 1.8), ([], None))
        self.assertEqual(moves.judged(bones, walk(-0.5), walk(-0.2), 1.8), ([], None))  # its donor flies: there are no feet to judge

    def test_a_walk_without_steps_keeps_the_way_of_its_donor(self):
        """WALKDIST became 0.000, for its trunk nodded and that moved its feet by less than a hair. The whole way, with the donor's own body"""
        bones, walk = self.walker()
        bones[0].name, nodes = "c_test", []
        for bone in bones[1:]:
            part = glb.Part(glb.Material("m", (1, 1, 1, 1), None, False), [bone.inside(p) for p in bone.spots], [(0, 0, 1)] * 8, [(0, 0)] * 8, [(0, 1, 2), (3, 2, 1), (4, 5, 6), (7, 6, 5)])
            nodes.append(f"node trimesh {bone.name}\n  parent {bone.above.name}\n  position {' '.join(map(str, bone.here))}\n  orientation 0 0 0 0\n"
                         + modelbox.mesh(part, "g", "x", "m").split("position 0 0 0\n  orientation 0 0 0 0\n", 1)[1])
        model = "\n".join(("newmodel c_test", "setsupermodel c_test NULL", "setanimationscale 1", "beginmodelgeom c_test", "node dummy c_test\n  parent NULL\nendnode", *nodes,
                           "endmodelgeom c_test", moves.as_text(walk(), bones, "c_test", 1), "donemodel c_test")).encode()
        there = {"c_test.mdl": model, "nw_test.utc": template("UTC ", FirstName="x", LastName="y", Appearance_Type=gff.Word(1), PortraitId=gff.Word(0))}
        tables = {"appearance": hakbox.Table(b"2DA V2.0\n\n LABEL STRING_REF NAME RACE ENVMAP MODELTYPE HEIGHT PORTRAIT RACIALTYPE WALKDIST\n0 Human 1 x P **** P 2 **** 6 1.6\n"
                                             b"1 Test_Walker 5 x c_test default S 2.0 po_x_ 7 1.5\n"),
                  "portraits": hakbox.Table(b"2DA V2.0\n\n BaseResRef Sex Race InanimateType Plot LowGore\n0 x_ 4 7 **** 0 ****\n")}
        for cache in (skeletons.blueprints, moves.whole):
            cache.cache_clear()
            self.addCleanup(cache.cache_clear)
        for module in (skeletons, monsters, modelbox, moves):
            self.enterContext(mock.patch.object(module, "game", lambda: there))
        self.enterContext(mock.patch.object(modelbox, "original_blueprint", lambda file: there[file]))

        def made(size, *nod):
            wanted = {"walk": {"alone": True, "bones": {"trunk": [[0, 0, 0, 0], [0.7, *nod], [1, 0, 0, 0]]}}} if nod else None
            files, said, *_ = monsters.monster("stray", "Stray", None, "test walker", size, tables=tables.get, wanted=wanted)
            table = hakbox.Table(files["appearance.2da"])
            return dict(zip(table.columns, table.rows[2]))["WALKDIST"], [line for line in said if line.startswith(("CHECK", "WALKDIST"))]
        self.assertEqual(made(1), ("1.5", []))
        for size, nod, way in ((1, (1, 1, 0), "1.5"), (2, (1, 1, 0), "3.000"), (1, (2, 0, 0), "1.5"), (1, (0, 0, -8), "1.5")):
            found, said = made(size, *nod)
            self.assertEqual((found, len(said)), (way, 1), nod)
            self.assertRegex(said[0], r"^CHECK cwalk: its feet hardly push back, 0\.0\d m in one round and the donor's 0\.50 m, so it slides over the ground")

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
        skeletons.blueprints.cache_clear()
        self.addCleanup(skeletons.blueprints.cache_clear)
        with mock.patch.object(skeletons, "game", lambda: there), mock.patch.object(monsters, "game", lambda: there), mock.patch.object(modelbox, "game", lambda: there), mock.patch.object(glb, "read", named), \
                mock.patch.object(modelbox, "original_blueprint", lambda file: there[file]):
            files, said, parts, face, film = monsters.monster("my_beast", "My Beast", path, "test beast", 2, tables=tables.get)
            text = files["my_beast.mdl"].decode()
            self.assertIn("setsupermodel my_beast c_older\n", text)
            self.assertIn("setanimationscale 1.0000\n", text)  # 0.5 of the creature, twice as large
            self.assertRegex(text, r"node dummy arm\n  parent trunk\n  position 0.40000 0.00000 1.60000\n  orientation 0.0+ 1.0+ 0.0+ 1.5707")
            self.assertEqual([tuple(round(v, 2) for v in p) for p in glb.box(parts)], [(-2.4, -0.5, 2), (0.5, 0.5, 4.3)])
            files_bones = {"x.mdl": files["my_beast.mdl"]}
            with mock.patch.object(skeletons, "game", lambda: files_bones):
                bones, _, _ = skeletons.skeleton("x")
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
                                 (own.replace("  node dummy arm\n    parent trunk", "  node dummy arm\n    parent head", 1), "other bones"),
                                 (own.replace("node dummy arm\n  parent trunk", "node dummy arm\n  parent head", 1), "the bone arm is not where it belongs"),
                                 (own.replace("newanim ca1slashl my_beast\n  length 1.0000", "newanim ca1slashl my_beast\n  length 1.2000"), "ca1slashl has another length"),
                                 (re.sub(r"(newanim ca1slashl.*?\n      )0\.5000( 0)", r"\g<1>1.5000\2", own, count=1, flags=re.S), "ca1slashl: the times of arm are out of order"),
                                 (re.sub(r"newanim ca1slashl.*?doneanim ca1slashl my_beast\n", "", own, flags=re.S).replace("my_beast c_older", "my_beast c_none"), "would be missing: ca1slashl")):
                    self.assertNotEqual(bad, own, why)
                    with self.assertRaisesRegex(ValueError, why):
                        moves.compatible(bad, "my_beast", skeletons.skeleton("c_test")[0], "c_test", 2)
                with self.assertRaisesRegex(ValueError, "The game times ca1slashl itself"):
                    monsters.monster("my_beast", "x", path, 1, tables=tables.get, wanted={"attack": {"seconds": 3}})
            again = monsters.monster("my_beast", "My Beast", path, 1, tables=tables.get)[0]  # made again: the same row
            self.assertEqual(len(hakbox.Table(again["appearance.2da"]).rows), 3)
            written, parts, points = skeletons.for_blender(1, tables["appearance"], HOME / "for_blender")
            self.assertEqual([p.name for p in read(written)], ["base_trunk", "base_arm"])
            self.assertEqual([round(v, 2) for v in points["arm"]], [-0.2, 0, 1.8])
            with self.assertRaisesRegex(ValueError, "Similar: Test_Beast"):
                skeletons.found(tables["appearance"], "beast")

    def test_a_creature_is_found_as_people_call_it(self):
        """The guide says "Wolf", and in the game's table that is Dog_Wolf. The answer was: no creature 'Wolf'. Examples: Ogre, Troll, Wolf"""
        rows = ["Golem_Stone", "Dog_Dire_Wolf", "Dog_Wolf", "Goblin_Chief_A", "Goblin_A", "Goblin_B", "Shark_Goblin", "Spider_Giant", "Giant_Fire", "Drow_Warrior_1", "Will_O_Wisp"]
        table = hakbox.Table(("2DA V2.0\n\n LABEL RACE MODELTYPE\n" + "".join(f"{n} {label} c_{n} S\n" for n, label in enumerate(rows))).encode())
        self.enterContext(mock.patch.object(skeletons, "game", lambda: {f"c_{n}.mdl": b"" for n in range(len(rows))}))
        for said, label in (("Wolf", "Dog_Wolf"), ("dire wolf", "Dog_Dire_Wolf"), ("Stone Golem", "Golem_Stone"), ("Goblin", "Goblin_A"), ("goblin chief", "Goblin_Chief_A"), ("Giant Spider", "Spider_Giant"), ("Drow Warrior", "Drow_Warrior_1"),
                            ("will-o-wisp", "Will_O_Wisp"), ("Goblin_B", "Goblin_B"), ("c_2", "Dog_Wolf"), ("2", "Dog_Wolf")):
            self.assertEqual(rows[skeletons.found(table, said)], label, said)
        with self.assertRaisesRegex(ValueError, "No creature 'Giant' that is one whole model. Similar: Spider_Giant, Giant_Fire"):  # it might be either
            skeletons.found(table, "Giant")

    def test_its_example_is_one_that_the_palette_shows(self):
        """A wolf's abilities came from the one that a ranger calls, and with them a folder of the palette that doesn't exist. So the new wolf was in no palette, and nobody could place it"""
        beast = lambda body, folder: template("UTC ", Appearance_Type=gff.Word(body), PaletteID=gff.Byte(folder))
        there = {"nw_ac_wolf01.utc": beast(1, 254), "nw_wolf.utc": beast(1, 7), "nw_wolfwint.utc": beast(1, 7), "x2_s_horror.utc": beast(2, 253), "x0_bat.utc": beast(3, 6)}
        shelves = lambda *numbers: base.as_gff(base.struct(MAIN=gff.List([gff.Struct(0, NAME=gff.CExoString(f"Folder {n}"), ID=gff.Byte(n), LIST=gff.List([])) for n in numbers])), b"ITP ")
        self.addCleanup(skeletons.blueprints.cache_clear)
        for numbers, wanted in (((6, 7), {1: "nw_wolf", 3: "x0_bat"}), ((), {1: "nw_ac_wolf01", 2: "x2_s_horror", 3: "x0_bat"})):  # a made-up game may have no folders
            skeletons.blueprints.cache_clear()
            with mock.patch.object(skeletons, "game", lambda: there), mock.patch.object(palette, "found_file", lambda name, haks=(): (shelves(*numbers), "")):
                self.assertEqual(skeletons.blueprints(), wanted)

    def test_its_blueprint_comes_into_the_module(self):
        """There it stands among the user's own and can be changed, as after a yes. In the hak are its body, its pictures and its rows"""
        made = {"my_beast.mdl": b"m", "appearance.2da": b"a", "my_beast.utc": b"c"}
        with mock.patch.object(monsters, "monster", lambda *_: (dict(made), ["Like a wolf."], "parts", "face", None)), mock.patch.object(aurora_mcp, "into_hak", return_value=["In."]) as into:
            self.assertEqual(shelf.called("make_monster").do(hak="zz_beasts", code="my_beast", name="My Beast", moves_like="Wolf"), ["In."])
        self.assertEqual(into.call_args.args, ("zz_beasts", {"my_beast.mdl": b"m", "appearance.2da": b"a"}, ["Like a wolf."], "parts", "face", {"my_beast.utc": b"c"}))

    def test_made_once_more_it_stays_the_same_monster(self):
        """Its level, its talk and what it does were gone as soon as it was made larger, and so was the portrait that somebody had painted for it: both have the same file names"""
        wolf = {"hak": "zz_beasts", "code": "my_wolf", "moves_like": "Wolf"}
        now = lambda module: load_gff(module.files()["my_wolf.utc"])
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            hall(module)
            module.call("make_monster", **wolf, name="Gray Wolf")
            module.yes()
            module.call("place", area="Hall", things=[{"kind": "creature", "what": "Gray Wolf", "x": 15, "y": 25}])
            module.yes()
            fields, kind = now(module)
            fields.update(Tag=gff.CExoString("PACK_LEADER"), MaxHitPoints=gff.Short(99), Conversation=gff.ResRef("wolf_talk"), PortraitId=gff.Word(77), LastName=gff.CExoLocString(gff.Dword(7), {}))
            module.take({"my_wolf.utc": packed(fields, kind)})
            said = str(module.call("make_monster", **wolf, name="Old Wolf", size=1.5)[0])
            self.assertIn("Blueprint my_wolf: all but its look and its name stays as it was, also abilities, attacks and hit points. Change them with edit_blueprint.", said)
            module.yes()
            after = now(module)[0]
            self.assertEqual({field for field in {*fields, *after} if fields.get(field) != after.get(field)}, {"FirstName"})
            stands, = load_gff(module.files()["hall.git"])[0]["Creature List"]  # and so is the one in the hall
            self.assertEqual([next(iter(one["FirstName"].entries.values())) for one in (after, stands)], ["Old Wolf"] * 2)
            for color, stays in (((0x17, 0x19, 0x1F), False), ((90, 20, 20), True)):  # one of ours, as each version drew it, shows the new body, and what somebody gave it stays
                page = modelbox.tga(Image.new("RGB", (256, 512), color))
                hakbox.write("zz_beasts", {f"po_my_wolf_{letter}.tga": page for letter in "hlmst"})
                said = str(module.call("make_monster", **wolf, name="Old Wolf", size=2)[0])
                module.yes()
                files = Hak(hakbox.hak_path("zz_beasts"))
                self.assertEqual(([files[f"po_my_wolf_{letter}.tga"] == page for letter in "hlmst"], "Its portrait stays: somebody gave it one of its own." in said), ([stays] * 5, stays))
            module.take(paper.prints("creature", {"my_wolf": "Miller"}))  # somebody else of that name is not the one who is made once more
            self.assertIn("Blueprint my_wolf: abilities, attacks and hit points are those of ", str(module.call("make_monster", **wolf, name="Old Wolf")[0]))


if __name__ == "__main__":
    unittest.main()
