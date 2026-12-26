"""Bodies of their own for whole peoples: which words mean one, how it is made from a naked body, who gets it, and what a crown and new robes do with it. With a pretend game."""
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and this library
import beastheads
import growths
import hakbox
import limbs
import modelbox
import modeltext
import races
from heads import Wish
from PIL import Image

PHENOTYPES = "2DA V2.0\n\n Label Name DefaultPhenoType\n0 Normal 1 0\n1 **** **** ****\n2 Large 2 0\n3 Riding 3 0\n"


def joint(name, parent, at=(0, 0, 0)):
    node = modeltext.Node("dummy", name, parent)
    node.values["position"] = list(at)
    return node


def box(name, picture, high=0.1):
    node, spots = modeltext.Node("trimesh", f"{name}g", name), [(x, y, z) for x in (-0.05, 0.05) for y in (-0.05, 0.05) for z in (0, high)]
    node.values |= {"bitmap": [picture], "render": [1]}
    node.tables |= {"verts": [list(p) for p in spots], "tverts": [[u, v, 0] for u in (0, 1) for v in (0, 1)],
                    "faces": [[p, q, r, 1, 0, 1, 3, 1] for p, q, r in ((0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3))]}
    return node


def model(name, *nodes):
    made = modeltext.Model(name)
    made.nodes += [modeltext.Node("dummy", name, None), *nodes]
    return modeltext.write(made)


def game():
    gray, skin = Image.new("L", (64, 64), 120), Image.new("L", (64, 64), races.SKIN)
    skin.paste(modelbox.DYES.index("cloth1"), (0, 0, 64, 8))
    out = {}
    for like in ("pmh0", "pfh0"):
        out[f"{like}.mdl"] = model(like, joint("rootdummy", like, (0, 0, 1)), joint("pelvis_g", "rootdummy"), joint("torso_g", "rootdummy", (0, 0, 0.1)), joint("rfoot_g", "pelvis_g", (0.1, 0, -0.86)), joint("tail", "pelvis_g", (0, -0.1, 0)))
        for part in (*races.KEPT, *races.OWN_SHAPE):
            name = f"{like}_{part}001"
            out |= {f"{name}.mdl": model(name, box(name, name)), f"{name}.plt": modelbox.plt(gray, skin)}
        out |= {f"{like}_robe003.mdl": model(f"{like}_robe003", box(f"{like}_robe003", "pmh0_robe003")), f"{like}_cloak_002.mdl": model(f"{like}_cloak_002", box(f"{like}_cloak_002", "cloak_002"))}
    return out


class Words(unittest.TestCase):
    def test_a_race_that_is_called_so_gets_the_body(self):
        text, meant = races.heard("Lizardfolk", "a race of lizardfolk: green scales, a long tail, a snout, clawed feet, +2 strength")
        self.assertEqual((meant.kind, meant.title), ("lizard", "the body of a lizard"))
        self.assertIn("green skin", text)
        self.assertIn("+2 strength", text)
        self.assertNotRegex(text, r"tail|snout|claw|scale|feet")

    def test_others_get_it_when_they_ask(self):
        for name, said, wanted in (("Ssar", "a race with the body of a lizard, +2 dexterity", True), ("Ssar", "a race like lizardfolk", True), ("Mire Kin", "with snouts, claws and scales", True),
                                   ("Frost Dwarves", "+2 constitution, bluish skin", False), ("Dragonborn", "a race with scales and a tail, like humans", False)):
            self.assertEqual(bool(races.heard(name, said)[1]), wanted, name + said)

    def test_somebody(self):
        with mock.patch.object(races, "owners", lambda haks: {"lizardfolk": "lizard"}):
            line, body = races.somebody("a lizardfolk ranger with blue scales and horns and red eyes, without a tail, with a longbow")
            self.assertEqual(body, Wish("lizard", "red", "horns", 0.0))
            self.assertRegex(line, r"^a lizardfolk ranger with blue skin, with a longbow, dark brown hair$")
            self.assertEqual(races.somebody("an elf ranger with horns"), ("an elf ranger with horns", None))
        self.assertEqual(races.somebody("a guard with the body of a lizard"), ("a guard, green skin, dark brown hair", Wish("lizard")))
        self.assertIsNone(races.somebody("a hunter who carries the body of a lizard")[1])

    def test_each_kind_names_what_there_is(self):
        import bodyforms
        for kind in races.KINDS.values():
            self.assertTrue({*kind.heads} <= {*beastheads.HEADS})
            self.assertIn(kind.feet, races.FEET)
            self.assertIn(kind.hands, races.HANDS)
            self.assertIn(kind.tail, {*bodyforms.TAILS, ""})
            self.assertRegex(kind.title, r"^the body of ")
            re.compile(f"{kind.words}|{kind.signs}")


class Shapes(unittest.TestCase):
    def test_hands_close_around_the_handle(self):
        spots = races.clawed_hand().part.spots
        x, _, z = races.GRIP
        near = min(((p[0] - x) ** 2 + (p[2] - z) ** 2) ** 0.5 for p in spots)
        self.assertGreater(near, 0.012)  # a handle has room
        turns = {round(limbs.math.degrees(limbs.math.atan2(p[2] - z, p[0] - x)) / 45) for p in spots if ((p[0] - x) ** 2 + (p[2] - z) ** 2) ** 0.5 < 0.05}
        self.assertGreaterEqual(len(turns), 7)  # and fingers around it

    def test_feet_stand_on_the_ground(self):
        self.assertAlmostEqual(min(p[2] for p in races.clawed_foot().part.spots), -0.137, delta=0.006)

    def test_all_faces_look_outside(self):
        for shaped in (races.clawed_foot(), races.clawed_hand()):
            for face in shaped.part.faces:
                self.assertEqual(races.facing(face, shaped.part), tuple(face))

    def test_heads(self):
        for name, head in beastheads.HEADS.items():
            (sheet, part), = beastheads.built(name)
            self.assertLess(len(part.faces), 2500, name)
            self.assertTrue(all(0 <= u <= 1 and 0 <= v <= 1 for u, v in part.laid), name)
            self.assertGreater(max(p[1] for p in part.spots), 0.2, name)  # it has a snout
            self.assertEqual({n for _, n in sheet.numbers.getcolors()} & {limbs.DYE["skin"], limbs.DYE["tattoo1"]}, {limbs.DYE["skin"], limbs.DYE["tattoo1"]})


class Making(unittest.TestCase):
    def setUp(self):
        there = game()
        self.enterContext(mock.patch.object(modelbox, "game", lambda: there))
        for kept in (races.body_files, modelbox.joints):
            kept.cache_clear()
            self.addCleanup(kept.cache_clear)
        self.tables = {"phenotype": hakbox.Table(PHENOTYPES.encode()), "racialtypes": hakbox.Table(b"2DA V2.0\n\n Label Name\n0 Human 34\n1 Humanoid_Reptilian 538\n")}

    def test_a_body(self):
        files = races.body_files("lizard", 9, "m")
        self.assertTrue({"pmh9.mdl", "pmh9_chest001.mdl", "pmh9_chest001.plt", "pmh9_footl001.mdl", "pmh9_handr002.mdl", "pmh9_head004.plt", "pmh9_robe003.mdl", "pmh9_cloak_002.mdl"} <= {*files})
        self.assertTrue(all(len(name.rsplit(".", 1)[0]) <= 16 for name in files))
        for name, data in files.items():
            if name.endswith(".mdl"):
                made = modeltext.read(data)
                self.assertEqual((made.name, made.nodes[0].name), (name[:-4],) * 2)
                if not re.search("robe|cloak", name):  # the toolset shows any other picture like silver
                    self.assertTrue(all(node.values["bitmap"] == [name[:-4]] for node in made.nodes if node.values.get("bitmap")), name)
        self.assertEqual(modeltext.read(files["pmh9_robe003.mdl"]).nodes[1].values["bitmap"], ["pmh0_robe003"])

    def test_only_skin_gets_scales(self):
        light, numbers = modelbox.painted("", races.body_files("lizard", 9, "m")["pmh9_chest001.plt"])
        self.assertEqual({n for _, n in numbers.getcolors()}, {races.SKIN, modelbox.DYES.index("cloth1")})
        gray = light.convert("L")
        self.assertEqual({gray.getpixel((x, 3)) for x in range(20, 100)}, {120})
        self.assertGreater(len({gray.getpixel((x, y)) for x in range(20, 100) for y in range(30, 100)}), 20)

    def bench(self, **more):
        files = {}
        return SimpleNamespace(tables=self.tables.__getitem__, files=files, find=lambda file: files.get(file), haks=(), **more)

    def test_a_race_gets_it_once(self):
        bench = self.bench()
        said = races.made(races.body_of("lizard"), "Lizardfolk", 30, bench)
        self.assertEqual(self.tables["phenotype"].rows[9], ["Own_lizard", "538", "0"])  # without a name the toolset takes the body from everybody it saves
        table = hakbox.Table(bench.files["race_bodies.2da"])
        self.assertEqual(table.rows[30], ["Lizardfolk", "lizard", "9", "4"])
        self.assertIn("boots cover its claws", said[1])
        self.assertRegex(races.size_of(bench.files.values()), r"makes the hak \d+ MB larger, of which players download about \d+ MB")
        many = len(bench.files)
        self.assertIn("The hak has it already", races.made(races.body_of("lizard"), "Swamp Kin", 31, bench)[0])
        self.assertEqual((len(bench.files), len(self.tables["phenotype"].rows)), (many, 10))
        races.made(None, "Lizardfolk", 30, bench)  # said again without it
        table = hakbox.Table(bench.files["race_bodies.2da"])
        self.assertEqual((table.rows[30][1], table.rows[31][1]), (None, "lizard"))

    def test_which_tail_goes_with_which_skin(self):
        files = races.tails_kept("lizard", [5, 6, 5], lambda file: None)
        files = races.tails_kept("cat", [7, 8], files.get)
        table = hakbox.Table(files["body_tails.2da"])
        self.assertEqual((table.columns, table.rows), (["lizard", "cat"], [["5", "7"], ["6", "8"], ["5", None]]))

    def test_somebody_gets_what_goes_with_it(self):
        tools = SimpleNamespace(table=(self.tables | {"portraits": hakbox.Table(b"2DA V2.0\n\n BaseResRef\n0 lizfolk_\n")}).__getitem__, find=lambda file: None, haks=())
        person, wishes = SimpleNamespace(title="Ssar", values={}), {}
        out, files = races.given(Wish("lizard", "", "horns"), person, wishes, None, tools)
        self.assertEqual(out, {"Phenotype": "9", "Head": "2", "Portrait": "lizfolk_", "Tattoo 1": "yellow"})
        self.assertEqual(wishes["tail"].form, "scaled")
        self.assertIn("phenotype.2da", files)
        out, _ = races.given(Wish("lizard"), person, wishes, {"Phenotype": 9}, tools)  # who has it keeps the rest
        self.assertEqual(out, {"Phenotype": "9"} | ({"Tattoo 1": "yellow"} if "Tattoo 1" in out else {}))
        wishes = {}
        races.given(Wish("lizard", much=0.0), person, wishes, None, tools)
        self.assertEqual(wishes, {})

    def test_a_crown_sits_above_the_eyes(self):
        races.ready("lizard", self.tables.__getitem__, lambda file: None)
        front, eyes, top = races.brow_of(self.tables["phenotype"], "pmh9", 1)
        self.assertLess(front, 0.12)  # not around the snout
        self.assertLess(eyes, top)
        self.assertIsNone(races.brow_of(self.tables["phenotype"], "pmh0", 1))

    def test_a_crowned_head_has_a_number_and_a_picture_of_its_own(self):
        """The toolset takes the .dds of any body from the file of the usual one: silver without it, or the face of the human with that number"""
        _, files = races.ready("lizard", self.tables.__getitem__, lambda file: None)
        files["pmh0_head200.dds"] = b"a human king"
        shelf = SimpleNamespace(files=files, contents={}, also={}, table=self.tables.__getitem__, get=files.get, has=files.__contains__)
        self.enterContext(mock.patch.object(modelbox, "dyed", lambda light, numbers, colors: light.convert("RGB")))  # the charts of colors are the game's
        number = growths.made_head(shelf, {"crown": growths.Wish()}, "pmh9", 1, {"skin": 3, "hair": 5, "tattoo1": 7, "tattoo2": 9})
        self.assertEqual((number, files["pmh0_head200.dds"]), (201, b"a human king"))
        self.assertEqual(files["pmh0_head201.dds"], files["pmh9_head201.dds"])
        self.assertNotIn("pmh0_head201.mdl", files)

    def test_new_robes_are_made_for_it_too(self):
        races.ready("lizard", self.tables.__getitem__, lambda file: None)
        files = modelbox.with_own_bodies({"pmh0_robe150.mdl": model("pmh0_robe150", box("pmh0_robe150", "pmh0_robe150")), "pmh0_chest150.mdl": b""}, self.tables.__getitem__)
        self.assertEqual(sorted(files), ["pmh0_chest150.mdl", "pmh0_robe150.mdl", "pmh9_robe150.mdl"])
        self.assertEqual(modeltext.read(files["pmh9_robe150.mdl"]).nodes[1].values["bitmap"], ["pmh0_robe150"])


if __name__ == "__main__":
    unittest.main()
