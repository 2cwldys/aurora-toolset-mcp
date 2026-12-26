"""Tests of the library sculpting: sentences that become steps, how a model gets its paint, and the way into the module. Where Blender is installed the steps are also done in it"""
import colorsys
import contextlib
import json
import math
import re
import shutil
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image, ImageStat

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import allowed  # noqa: E402
import begun  # noqa: E402
import blender  # noqa: E402
import dress  # noqa: E402
import glb  # noqa: E402
import modelbook  # noqa: E402
import paintbox  # noqa: E402
import steps  # noqa: E402
import studio  # noqa: E402
import wish  # noqa: E402
from shelf import bench  # noqa: E402

SIX = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))


def block(name, material, low, high):
    """A box as it comes back from Blender"""
    spots = [(x, y, z) for z in (low[2], high[2]) for x, y in ((low[0], low[1]), (high[0], low[1]), (high[0], high[1]), (low[0], high[1]))]
    faces = [t for a, b, c, d in SIX for t in ((a, b, c), (a, c, d))]
    corners = [spots[i] for face in faces for i in face]
    ways = [way for face in faces for way in [glb.unit(studio.across(*(spots[i] for i in face)))] * 3]
    return glb.Part(material, corners, ways, [(0.0, 0.0)] * len(corners), [(n, n + 1, n + 2) for n in range(0, len(corners), 3)], name)


# the first ten that a small model made by itself: (the wish, the pieces of the original, its steps, faults that were seen). Not one of them was good enough for a module, and two had all their points
FIRST_TEN = (
    ("a tall bookshelf of dark walnut with brass corners", "body posts boards", ["paint everything dark walnut", "add four brass corner pieces to the body", "add three shelves inside the body, oak", "add a lattice pattern on the back of the body, stained glass"]),
    ("a bronze statue of a warrior who holds a shield and a spear", "torso|platform|head|left hand|right hand|left forearm|blade", ["paint everything bronze", "make everything 0.50 times larger", "add a ring around the top of everything, bronze",
     "add a shield in the left hand, bronze", "add a spear in the right hand, bronze", "add a crystal hanging from the tip of the spear, glowing blue light"]),
    ("an old mossy stone well with a wooden roof and a bucket", "body posts panel post board", ["paint everything mossy stone", "add a ring around the top of the body, weathered wood", "add a conical roof on top of everything, wooden planks"]),
    ("a black marble throne with gold trim and a skull on each armrest", "body board", []), ("a broken wooden cart that lost a wheel", "body wheel panels", []), ("a weapon rack of dark wood that holds three swords", "body posts", []),
    ("a round iron chandelier with eight candles", "body board", []),
    ("a small stone shrine with a glowing blue crystal on top", "body", ["paint everything stone", "add four pillars at the corners, 0.2 m square, 2.5 m high, granite", "add a flat roof on top of the pillars, 1.6 m wide, 1.3 m deep, slate",
     "add a pedestal in the center of the roof, 0.4 m wide, 0.8 m high, marble", "add a glowing blue crystal on top of the pedestal, 0.2 m tall"]),
    ("a red and white tent with a domed roof", "body", ["paint everything white canvas", "make everything 15.00 times larger", "add a conical roof on top of everything, red canvas", "add a smaller cone inside the roof, white canvas"]),
    ("a war machine: a wagon with iron plates and a big ballista on top", "body block posts panels", ["paint everything oak", "add a large ballista mechanism on top of everything, steel", "add wheels to the body, 0.6 m diameter, iron",
     "add a cylinder under the wheel, 0.6 m diameter, 0.1 m high, iron", "move the wheel on top of the cylinder"]))


def understood(lines, names):
    """The steps of these sentences, for a thing with such pieces. Its things are made up, for GitHub has no game"""
    out, things = [], {"piece", "shelf", "shield", "spear", "pedestal", "mechanism", "ballista", "skull"}
    with mock.patch.object(steps, "THINGS", [lambda noun: ("made_up", (0.3, 0.3, 0.3)) if noun in things else None]):
        return read_on(lines, names, out)


def read_on(lines, names, out):
    for line in lines:
        step, _ = steps.understood(line, names)
        out.append(step)
        names = steps.named_after(step, names)
    return out


class Wishes(unittest.TestCase):
    """The user's own words become the steps"""
    def test_the_first_ten_of_a_small_model_fail_the_strict_check(self):
        for asked, own, lines in FIRST_TEN:
            own = own.split("|") if "|" in own else own.split()
            with self.subTest(asked):
                self.assertTrue(wish.unfit(asked, understood(lines, own), own))

    def test_nothing_is_wrong_with_what_the_wish_says(self):
        self.assertEqual([], wish.unfit("a black marble throne with gold trim and a skull on each armrest", understood(["add a skull on each armrest"], ["body"]) + [{"do": "paint", "piece": "all", "look": "gold", "only": ["own1"]}], ["body"]))
        self.assertEqual([], wish.unfit("a tent with a domed roof", [], ["body"], ["a domed roof"]))

    def test_a_wish_is_told_from_a_name(self):
        for text, title in (("a black marble throne with gold trim", "Black Marble Throne"), ("a tall bookshelf of dark walnut with brass corners", "Tall Dark Walnut Bookshelf"), ("a red and white tent with a domed roof", "Red-White Tent"),
                            ("a war machine: a wagon with iron plates", "War Machine Wagon"), ("a golden altar with a skull", "Gold Altar"), ("a wooden bench of dark oak with a skull", "Dark Oak Bench"), ("a bronze statue of a warrior who holds a spear", "Bronze Statue of a Warrior")):
            with self.subTest(text):
                self.assertTrue(wish.is_wish(text))
                self.assertEqual(title, wish.title_of(text))
        for text in ("Black Iron Chest", "the oak table", "Statue of a Wolf"):
            self.assertFalse(wish.is_wish(text), text)

    def test_the_place_is_no_part_of_the_thing(self):
        """A small model hands over "a crypt with a stone coffin with a candle on it", and the game has no crypt to begin with: seven of ten fresh wishes ended there"""
        with mock.patch.object(begun, "nearest", lambda title, lines=(): ["it"] if "Coffin" in title or "Bust" in title else []):
            self.assertEqual("stone coffin with a candle on it", wish.plain(wish.thing_of("a crypt with a stone coffin with a candle on it")))
            self.assertEqual("stone coffin", wish.plain(wish.thing_of("a castle with an old crypt with a stone coffin")))
            for same in ("a stone coffin with a candle on it", "a house with a red roof", "a bust with a stone coffin"):
                self.assertEqual(same, wish.thing_of(same))

    def test_a_place_is_told_without_a_list_of_places(self):
        """An office, a salon and an alchemist's lab are no things of the game, and nobody can list all such words: the desk was never begun, and blocks were built instead"""
        real = lambda title, lines=(): [types.SimpleNamespace(code="it", kind="placeable")] if re.search("Desk|Armchair|Tomb|Table", title) else []
        with mock.patch.object(begun, "nearest", real), mock.patch.object(begun, "made_new", lambda title, asked="": ([], "")), mock.patch.object(begun, "palette_has", lambda noun: noun == "statue"):
            for wished, place, thing in (("a sheriff's office with a big oak desk with a book on it", "Sheriff's Office", "big oak desk with a book on it"), ("a duchess's salon with a red armchair", "Duchess's Salon", "red armchair"),
                                         ("a big oak desk with a book on it", "", "big oak desk with a book on it"), ("a statue with a stone table", "", "statue with a stone table"), ("an office with a red gloop", "", "office with a red gloop")):
                with self.subTest(wished):
                    self.assertEqual((place, thing), (wish.place_of(wished), wish.plain(wish.thing_of(wished))))

    def test_the_points_begin_with_the_wish(self):
        """These had all their points, or two of three: a death knight as a tomb, sand as coins, a shelf without the potions. What the tool leaves out is lost, and what it was begun with gives none"""
        for asked, lines, own, left, such, lost in (
                ("pile of gold coins with a crown on top", ["add a ring called crown on top of everything, gold"], ["body"], [], False, ["Pile of Gold Coins"]),
                ("knight's tomb with a sword on the lid", ["add a box called sword on top of everything, steel"], ["body"], [], False, ["Knight's Tomb"]),
                ("crooked wooden shelf with three green potions", ["paint everything oak", "tilt everything 7 degrees to the left"], ["body", "wood"], ["three green potions"], True, ["green potions", "3 of them", "green potions: green"]),
                ("wooden signpost with a lantern that hangs from it", [], ["body", "wood"], ["a lantern that hangs from it"], True, ["lantern that hangs", "lantern that hangs: from it"]),
                ("wooden rack with six bottles", ["add 5 cylinders called bottle on top of everything, green glass"], ["body", "wood"], [], True, ["6 of them"]),
                ("black iron chest with a silver crown on top", ["paint everything black iron", "add a ring called crown on top of everything, gold"], ["body"], [], True, ["silver crown: silver"]),
                ("black iron chest with a silver crown on top", ["paint everything black iron", "add a ring called crown on top of everything, silver"], ["body"], [], True, [])):
            with self.subTest(asked):
                points = wish.points(asked, understood(lines, own), own, left, such)
                self.assertEqual(lost, [what for what, there in points if not there])

    def test_only_a_thing_of_the_same_role_is_an_original(self):
        """"Knight's tomb" was begun with a death knight, "wine rack" with a rack of weapons and "gold coins" with sand"""
        like = lambda name, code="made_up", kind="placeable": modelbook.Like(name, code, kind, ("m",))
        for name, title, fits in (("Tomb", "Knight's Tomb", True), ("Death Knight", "Knight's Tomb", False), ("Weapon Rack", "Wine Rack", False), ("Pile of Sand", "Gold Coins", False), ("Chest", "Black Iron Chest", True), ("Crate", "Black Iron Chest", False), ("Bed, Large", "Narrow Bed", True)):
            with self.subTest(f"{name} for {title}"):
                self.assertEqual(fits, begun.such(like(name), title))

    def test_a_blueprint_is_read_whole_and_a_color_is_no_name(self):
        self.assertEqual("add a x2_easy_crate2 called crate", steps.words_of("add a x2_easy_crate2 called crate"))
        self.assertEqual("the tower base", steps.words_of("the tower_base"))
        with mock.patch.object(steps, "THINGS", [lambda noun: ("made_up", (0.1, 0.1, 0.3)) if noun == "potion" else None]):
            made = steps.understood("add 3 green potions on top of the body", ["body"])[0]
        self.assertEqual(("green", 3, "potion"), (made["look"], made["many"], made["name"]))

    def test_rims_flames_crowns_and_flat_swords(self):
        for line, wanted in (("add a crown on top of the body", {"shape": "crown", "rel": "top"}), ("add a flame on top of the body, glowing blue light", {"shape": "flame", "look": "glowing blue light"}), ("add a cushion on top of the body", {"shape": "cushion"}),
                             ("add a ball on the rim of the body", {"shape": "ball", "rel": "rim"}), ("break a hole into everything", {"do": "break", "piece": "all"})):
            with self.subTest(line):
                made = steps.understood(line, ["body"])[0]
                self.assertEqual(wanted, {key: made.get(key) for key in wanted})

    def test_words_are_parted_where_the_wish_parts_them(self):
        self.assertEqual(("cart", [("lost", "a wheel")]), wish.parted("cart that lost a wheel"))
        self.assertEqual(("table", [("with", "a candle"), ("with", "an open book on it")]), wish.parted("table with a candle and an open book on it"))
        self.assertEqual(("banner", [("with", "red and white stripes")]), wish.parted("banner with red and white stripes"))

    @unittest.skipUnless(modelbook.closest("chest"), "the game is not there")
    def test_a_wish_becomes_steps_and_what_has_no_place_is_named(self):
        with mock.patch.object(bench, "own_files", lambda: {}), mock.patch.object(bench, "module_haks", lambda: ()):
            for asked, lines, left in (("a black marble throne with gold trim and a skull on each armrest", ["paint the trim gold", "add a skull on each armrest"], []),
                                       ("a broken wooden cart that lost a wheel", ["take off the left wheel"], []), ("a weapon rack of dark wood that holds three swords", ["take off the weapons", "add 3 swords on the front of everything"], []),
                                       ("an oak door with an iron lattice and three legs", ["add a iron lattice on the front of everything"], ["three legs"]), ("a red and white tent with a domed roof", ["paint everything red cloth with white stripes"], ["a domed roof"]),
                                       ("a stone pillar with gold bands", ["put gold bands around everything"], []), ("an old barrel with rusty iron bands", [], ["rusty iron bands"]), ("an altar with a silver cup on top", ["add a silver cup on top of everything"], []),
                                       ("a forge with a brick chimney", ["split the top 45% of the body called chimney", "paint the chimney brick"], []), ("a fountain in which a bronze dragon sits", ["add a bronze dragon statue called dragon on top of everything"], []),
                                       ("a fountain with a dragon on top", ["add a grey stone dragon statue called dragon on top of everything"], []), ("a bed with a red blanket", ["paint the cloth red"], [])):
                with self.subTest(asked):
                    plan = wish.read(asked)
                    self.assertEqual((lines, left), (plan.steps, [what for what, _ in plan.left]))
            two = wish.read("an oak table with a candle and an open book on it").steps
            self.assertRegex(two[0], r"candle on top of everything, 0\.\d+ m to the left")
            self.assertRegex(two[1], r"book on top of everything, 0\.\d+ m to the right")

    @unittest.skipUnless(modelbook.closest("chest"), "the game is not there")
    def test_books_and_blankets_are_told_from_the_wood(self):
        kinds = lambda code: {one.kind for one in dress.told_apart(modelbook.parts(begun.like_of(code).models, ()))[1].values()}
        self.assertLessEqual({"books", "wood"}, kinds("plc_bookshelf"))
        self.assertIn("books", dress.NEVER)
        self.assertLessEqual({"cloth", "wood"}, kinds("plc_bed"))

    def test_one_flat_side_is_of_one_material(self):
        """The top of a silver pedestal was brass on one side of its diagonal and silver on the other"""
        square = glb.Part(types.SimpleNamespace(name="plc_rck"), [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], [(0, 0, 1)] * 4, [(0.6, 0.4), (0.9, 0.4), (0.9, 0.6), (0.6, 0.6)], [(0, 1, 2), (0, 2, 3)], "top")
        self.assertEqual(1, len({*dress.regions(square)}))


class Played:
    """A Blender that only knows boxes, each on top of another or on the ground. What it can't do it refuses as the real one"""
    def __init__(self):
        self.pieces, self.calls = {}, []

    @contextlib.contextmanager
    def at_work(self, who):
        yield self

    def python(self, code):
        verb, given = re.search(r"json\.dumps\((\w+)\(\*json\.loads\((\".*\")\)\)\)", code).groups()
        self.calls.append(verb)
        return f"says\n@@{json.dumps(getattr(self, verb)(*json.loads(json.loads(given))))}@@\nchanges: none"

    def emptied(self):
        self.pieces = {}

    def begun(self):
        """What was brought in stays as it is"""

    def whole(self):
        some = [*self.pieces.values()]
        return tuple(min(low[i] for low, *_ in some) for i in range(3)), tuple(max(high[i] for _, high, _ in some) for i in range(3)), some[0][2]

    def work(self, todo):
        for n, one in enumerate(todo):
            if one["do"] == "add":
                on = self.whole() if one.get("to") == "all" else self.pieces.get(one.get("to")) if one.get("rel") == "top" else None
                w, d, h = (v or (0.9 * (on[1][i] - on[0][i]) if on and i < 2 else (one.get("usual") or (0.5, 0.5, 0.5))[i]) for i, v in enumerate(one["size"]))
                x, y, z = one.get("at") or (0, 0, (on[0][2] - h if one.get("rel") == "under" else on[1][2]) if on else 0)
                self.pieces[one["name"]] = (x - w / 2, y - d / 2, z), (x + w / 2, y + d / 2, z + h), one["look"]
            elif one["do"] == "paint" and one["piece"] in (*self.pieces, "all"):
                self.pieces |= {name: (low, high, one["look"]) for name, (low, high, _) in self.pieces.items() if one["piece"] in (name, "all")}
            elif one["do"] == "size" and one["piece"] == "all" and one.get("share"):
                self.pieces = {name: (*(tuple(v * one["share"] for v in spot) for spot in (low, high)), look) for name, (low, high, look) in self.pieces.items()}
            else:
                return {"wrong": f"{one['do']} isn't played", "step": n}
        ground = min(low[2] for low, *_ in self.pieces.values())
        tops = {round(high[2], 4) for _, high, _ in self.pieces.values()}
        return {"pieces": [{"name": name, "low": low, "high": high, "faces": 12, "open": 0} for name, (low, high, _) in self.pieces.items()],
                "loose": [name for name, (low, *_) in self.pieces.items() if low[2] > ground and round(low[2], 4) not in tops]}

    def call(self, tool, **given):
        self.calls.append(given["action"])
        if given["action"] == "import":
            for part in glb.read(given["path"]):
                (low, high), before = glb.box([part]), self.pieces.get(part.name)  # each picture of a piece is a part of its own
                self.pieces[part.name] = tuple(map(min, low, before[0])) if before else tuple(low), tuple(map(max, high, before[1])) if before else tuple(high), part.material.name
            return "Imported", []
        looks = {look: glb.Material(look, (0.5, 0.5, 0.5, 1), None, False) for *_, look in self.pieces.values()}
        glb.write(given["path"], [block(name, looks[look], low, high) for name, (low, high, look) in self.pieces.items()])
        return "Exported", []


def why_not():
    """Why nothing can be done in the real Blender here and now, or "" """
    try:
        blender.there()
    except ValueError as err:
        return str(err)
    return blender.not_now()


def world():
    """For kept results: the small game, and a played Blender. Without pictures: sizes and counts tell enough there"""
    import test_smallgame
    no_picture = lambda *a, **k: None
    return test_smallgame.with_lids()._replace(instead=((blender, "at_work", Played().at_work), (studio, "picture_of", no_picture), (studio.workshop, "picture_of", no_picture)))


def step(line, *names):
    """A step without what is empty, and the words that weren't understood"""
    made, unused = steps.understood(line, list(names))
    return {k: v for k, v in made.items() if v not in (None, {}, False) and k not in ("usual", "flat")}, unused


class Sentences(base.WithToolset):
    def has(self, line, names=(), unused=(), **wanted):
        made, left = step(line, *names)
        self.assertEqual({k: made.get(k) for k in wanted}, wanted, line)
        self.assertEqual(left, list(unused), line)

    def test_a_piece_has_a_shape_a_size_a_place_and_a_material(self):
        self.has("add a box called body, 1 x 0.6 x 0.5 m, black iron", do="add", shape="box", size=[1.0, 0.6, 0.5], name="body", look="black iron", rel=None)
        self.has("Add a cylinder (radius 0.3 m, height 1 m) at 0, 0.5, 0 of grey stone", do="add", shape="cylinder", size=[0.6, 0.6, 1.0], at=[0.0, 0.5, 0.0], look="grey stone")
        self.has("add an x lattice on top of the lid, rusty iron, 4 cm high", ["body", "lid"], shape="lattice", size=[None, None, 0.04], rel="top", to="lid", look="rusty iron")
        self.has("add four legs under the corners of the body, 0.1 x 0.1 x 0.2 m, dark oak", ["body"], shape="box", rel="corners", where="under", to="body", name="leg", many=None)
        self.has("put a brass ring around the body, 5 cm high", ["body"], do="add", shape="ring", rel="around", to="body", look="brass")
        self.has("add a horn on the left side of the lid, 0.5 m long, bone", ["lid"], shape="horn", rel="left", to="lid", look="bone")
        self.has("add a ball 0.2 m in front of the body", ["body"], shape="ball", size=[0.3, 0.3, 0.3], rel="front", low=True, moved=[0.0, -0.2, 0.0])
        self.has("add a rod from 0,0,0 to 0.2,0,0.5 to 0.5,0,0.6, 4 cm thick, brass", shape="path", many=None, options={"spots": [(0, 0, 0), (0.2, 0, 0.5), (0.5, 0, 0.6)], "thick": 0.04}, name="rod")
        self.has("add a box, 1 x 1 x 1 m, oak, wobbly", unused=["wobbly"], shape="box")

    def test_what_has_no_size_or_no_place_of_its_own_gets_one_that_fits(self):
        self.has("add four small feet at the bottom corners", ["body"], do="add", rel="corners", where="under", to="all", free=[0, 1, 2])  # "small" is no "all"
        self.has("add four feet at the bottom corners of the body, 0.1 m high", ["body"], free=[0, 1], size=[0.5, 0.5, 0.1])
        self.has("add a lid on top of the body, oak", ["body"], shape="box", size=[None, None, None], cover=1.02)
        self.has("add a round plate as lid on top of the body", ["body"], shape="cylinder")
        self.has("add a rim around the top edge of the body", ["body"], shape="lattice", rel="top", to="body")
        for line, wanted in (("add an X lattice on the lid, steel", ("add an X lattice on top of everything, steel", "lid")), ("cut a hole through the wooden door", ("cut a hole into the front of everything", "door")),
                             ("add a ring around the lid", ("add a ring around everything", "lid")), ("add a lid on top of the body", ("add a lid on top of the body", ""))):
            self.assertEqual(studio.begun.without(line, ["body"]), wanted)
        self.assertEqual(studio.begun.without("add a ball on the lid", ["body", "lid"])[1], "")

    def test_several_stand_in_a_row_or_a_circle(self):
        self.has("add six studs in a row across the front of the body, gold", ["body"], many=6, row={"over": "body"}, rel="front")
        self.has("add 8 spikes in a circle around the lid, 0.05 m wide 0.2 m high, steel", ["lid"], many=8, row={"circle": True, "to": "lid"}, size=[0.05, 0.05, 0.2])
        self.has("repeat the legs 3 times to the right, 0.2 m apart", ["legs"], do="repeat", many=3, gap=0.2, side="right")

    def test_a_piece_is_cut_bent_and_painted(self):
        self.has("cut a hole 0.2 m across through the front of the body", ["body"], do="cut", shape="cylinder", size=[0.2, 0.2, 0], through=True, rel="front", to="body")
        self.has("cut an arched doorway 0.3 m wide and 0.4 m high into the front of the body", ["body"], do="cut", shape="doorway", size=[0.3, 0.4, 0], low=True)
        self.has("cut the ball out of the body", ["body", "ball"], do="cut", **{"with": "ball", "to": "body"})
        self.has("cut off the top 0.1 m of the body", ["body"], do="trim", side="top", much=0.1, piece="body")
        self.has("bend the lid 40 degrees upwards", ["lid"], do="bend", side="top", degrees=40.0, piece="lid")
        self.has("taper the top of the body to 60%", ["body"], do="taper", side="top", share=0.6)
        self.has("hollow out the body, walls 4 cm, open on top", ["body"], do="hollow", open="top", wall=0.04)
        self.has("round the edges of the lid by 2 cm", ["lid"], do="round", much=0.02)
        self.has("make the body rough", ["body"], do="rough", piece="body")
        self.has("cut a helical groove along the surface of the body", ["body"], do="twist", piece="body")
        self.has("cut an X-shaped hole 0.2 m wide through the top of the body", ["body"], do="cut", shape="lattice", options={"many": 1, "frame": False}, rel="top")
        self.has("cut an arch-shaped hole in the front of the body", ["body"], do="cut", shape="doorway", rel="front", low=True)
        self.has("add a sphere called crystal, 0.4 m diameter, yellow glass, at the top of the bend", ["post"], shape="ball", rel="tip", to="post", name="crystal")
        with self.assertRaisesRegex(ValueError, "add an x lattice on top of the body"):
            step("cut a diagonal line from front-left to back-right on top of the body", "body")
        self.has("make the body rough by 2 cm", ["body"], do="rough", much=0.02)
        self.has("tilt the body slightly to the right", ["body"], do="turn", piece="body", turn=[0, 8, 0])
        for line, many in (("add cracks to the body, stone", 3), ("make the body cracked", 3), ("cut a crack into the front of the body", 1), ("add two deep cracks to the body", 2)):  # it read "body" as the box to add
            self.has(line, ["body"], do="crack", piece="body", many=many)
        self.has("add some deep scratches on the body", ["body"], do="rough", piece="body")
        self.has("make the body round", ["body"], do="circle", piece="body")
        self.has("make the body rounder", ["body"], do="round", piece="body")
        for line, over in (("add moss to the body", "mossy"), ("add some rust on the body", "rusty"), ("make the body snowy", "snowy")):
            self.has(line, ["body"], do="paint", piece="body", over=over)
        with self.assertRaisesRegex(ValueError, "no shape is named"):
            step("add details to the body", "body")
        self.has("add a handle to the body, steel", ["body"], do="add", name="handle", to="body")
        self.has("make the lid 0.8 m wide", ["lid"], do="size", size=[0.8, None, None])
        self.has("make the lid black iron", ["lid"], do="paint", look="black iron")
        self.has("put the lid on top of the body", ["body", "lid"], do="move", piece="lid", rel="top", to="body")
        self.has("tilt the lid 30 degrees to the back at its back edge", ["lid"], do="turn", turn=[-30.0, 0.0, 0.0], edge="back")
        self.has("the lid opens at the back", ["lid"], do="hinge", piece="lid", side="back")
        self.has("make the top 0.2 m of the body its own piece called crown", ["body"], do="split", name="crown", much=0.2)

    def test_what_is_no_step_is_said_with_what_would_be_one(self):
        for line, said in (("add a thingy", "no shape is named in it.*Shapes are: box"), ("move the body", "say where to"), ("paint the body", "no material is known"), ("add a box 90 m wide", "0.002 to 40 m"),
                           ("remove everything", "say which piece"), ("turn the body", "say how far")):
            with self.assertRaisesRegex(ValueError, said, msg=line):
                step(line, "body")

    def test_every_shape_and_verb_has_its_other_half_in_blender(self):
        """chisel.py runs in Blender only, so nothing else would notice a missing one"""
        import ast
        tables = {n.targets[0].id: n.value for n in ast.parse(studio.CHISEL.read_text("utf-8")).body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
        keys = lambda name: {key.value for key in tables[name].keys}
        self.assertLessEqual({form.shape for form in steps.FORMS} | {"path", "outline", "profile"}, keys("SHAPES"))
        self.assertEqual({*steps.READS} - {"hinge", "spin", "undo", "grow"}, keys("VERBS"))
        self.assertLessEqual({verb for _, verb in steps.DOES}, {*steps.READS})

    def test_nothing_in_it_is_refused_by_the_guard_in_front_of_blender(self):
        """The bridge lets no script open files, start programs or look at what is private: whoever adds a shape sees it here, and not only where Blender is"""
        import ast
        tree = ast.parse(studio.CHISEL.read_text("utf-8"))
        self.assertEqual([n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute) and (n.attr.startswith("_") or n.attr in ("os", "sys", "io", "handlers", "timers", "modules"))], [])
        self.assertEqual([n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id in ("open", "exec", "eval", "compile", "globals", "locals", "vars", "input", "__import__")], [])
        named = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertLessEqual(named, {"heapq", "json", "math", "random", "bmesh", "bpy", "mathutils", "mathutils.bvhtree", "mathutils.kdtree"})


class Sculptures(base.WithToolset):
    def setUp(self):
        super().setUp()
        self.addCleanup(shutil.rmtree, allowed.WORKSPACE / "data", True)
        self.blender = Played()
        self.game()  # one without chests, so that a body is a body also where the real game is
        for one in (*self.materials(), mock.patch.object(bench, "data", allowed.WORKSPACE / "data"), mock.patch.object(blender, "at_work", self.blender.at_work)):
            one.__enter__()
            self.addCleanup(one.__exit__, None, None, None)

    def test_it_goes_on_with_what_is_there_and_keeps_only_what_was_done(self):
        said, seen = studio.sculpted("Black Chest", ["add a box called body, 1 x 0.6 x 0.5 m, black iron", "add a lid on top of the body, 1 x 0.6 x 0.1 m"])
        self.assertIn("1.00 x 0.60 x 0.60 m", said)
        self.assertIn("lid is of black iron, for no material was named", said)
        self.assertIn('make_thing("sculpted Black Chest"', said)
        self.assertNotIn("LOOK", said)
        self.assertGreater(seen.width, 600)
        said, _ = studio.sculpted("black chest", ["paint the lid red", "bend the lid 20 degrees to the left", "add a ball on top of the lid"])
        self.assertIn("NOT DONE: 'bend the lid 20 degrees to the left': bend isn't played. The 1 after it weren't tried", said)
        self.assertEqual(studio.kept("Black Chest")["steps"][2:], ["paint the lid red"])
        self.assertIn("red metal", said)  # a color alone is on the same kind of stuff
        said, _ = studio.sculpted("Black Chest", "add a thingy on top of the lid")
        self.assertIn("no shape is named in it", said)
        said, _ = studio.sculpted("Black Chest", "undo")
        self.assertIn("Undone: paint the lid red.", said)
        self.assertEqual(len(studio.kept("Black Chest")["steps"]), 2)
        many = self.blender.calls.count("work")
        studio.sculpted("Black Chest", "")
        self.assertEqual(self.blender.calls.count("work"), many)  # what was made once is there
        said, _ = studio.sculpted("Black Chest", "add a ball at 0, 0, 3", begin="from scratch")
        self.assertIn("It hangs 3.00 m above the ground", said)
        self.assertEqual(studio.all_kept(), ["Black Chest"])

    def test_a_wish_with_its_place_is_brought_there_at_once(self):
        """Four of twenty were sculpted and never stood anywhere: the small model stopped after the picture"""
        came = []
        said, _ = studio.sculpted("a garden with a marble statue", [], bring=lambda what, area: came.append((what, area)) or "It stands there.")
        self.assertEqual([("sculpted Marble Statue", "Garden")], came)
        self.assertIn("IT IS BROUGHT INTO Garden, nothing more to do for it: It stands there.", said)
        self.assertNotIn("IT IS NOT IN THE MODULE YET", said)
        said, _ = studio.sculpted("a cellar with a marble statue", [], begin="", bring=mock.Mock(side_effect=ValueError("no module is open")))
        self.assertIn("It could not be brought into Cellar: no module is open", said)
        self.assertIn('make_thing("sculpted Marble Statue", area=', said)
        said, _ = studio.sculpted("a crypt with a marble statue", [], bring=lambda *_: "Made 'Marble Statue'\nNot placed: There is no floor in crypt yet. Then the same call once more")
        self.assertIn("IT STANDS NOWHERE YET: There is no floor in crypt yet. Then the same call once more", said)
        self.assertNotIn("IT IS BROUGHT", said)

    def test_what_the_game_has_nothing_like_is_built_from_plain_shapes(self):
        """A wine rack was a rack of weapons that still showed its sword, and a wish without an original ended in a question"""
        steps_, put = begun.made_new("Dark Oak Wine Rack")
        self.assertEqual((7, "on the third board"), (len(steps_), put))
        self.assertTrue(all("dark oak" in line for line in steps_))
        self.assertEqual(([], ""), begun.made_new("Weapon Rack"))
        self.assertEqual("marble", begun.made_new("Marble Bust of an Old King")[0][0].split(", ")[-1])
        said, _ = studio.sculpted("an oak shelf", [])
        self.assertIn("The game has nothing that is a oak shelf, so it was built from plain shapes".replace("a oak", "an oak"), said.replace("a oak", "an oak"))

    def test_a_name_that_was_forgotten_or_given_twice_is_no_obstacle(self):
        """As the 9B called it"""
        lines = ["add a box called body, 1 x 0.6 x 0.6 m, black iron", "add a lid called lid on top of the body, 1 x 0.5 x 0.1 m, black iron"]
        for name in ("", "Black Iron Chest"):
            said, _ = studio.sculpted(name, lines, begin="Black Iron Chest")
            self.assertIn("Black Iron Chest: 1.00 x 0.60 x 0.70 m", said)
            self.assertEqual(studio.kept("Black Iron Chest")["begin"], "")  # there is no game here that has one
        with self.assertRaisesRegex(ValueError, "how the thing is called"):
            studio.sculpted("", lines)

    def test_it_begins_with_the_nearest_thing_of_the_game(self):
        """Few words are enough: the game gives size and pieces, the wish decides what is different"""
        chest, statue, bust = modelbook.Like("Chest", "plain_chest", "placeable", ("box1",)), modelbook.Like("Statue", "plain_man", "placeable", ("man1",)), modelbook.Like("Statue, Hero", "hero", "placeable", ("man2",))
        rows = {"box1": ["body", "lid"], "man1": ["body"], "man2": ["torso", "head"]}
        whole = lambda models, haks=(): {"size": [1.0, 0.6, 0.6], "low": 0, "triangles": 24, "moves": [], "pieces": [[name, 1, [0, 0, n / 2], [1, 0.6, n / 2 + 0.3], [1, 0.6, 0.3], "brown"] for n, name in enumerate(rows[models[0]])]}
        near = lambda wish, *_, **__: [chest] if "chest" in wish.lower() else [statue, bust] if "statue" in wish.lower() else []
        with mock.patch.object(modelbook, "closest", near), mock.patch.object(modelbook, "whole", whole), mock.patch.object(modelbook, "usual", lambda *_: ((0.9, 1.4), (0.5, 1.0))):
            code, lines, said = begun.begun_with("Black Iron Chest", ["add an x lattice on top of the lid, rusty iron"])
            self.assertEqual((code, lines), ("plain_chest", ["paint everything black iron", "add an x lattice on top of the lid, rusty iron", "the lid opens at the back"]))
            self.assertIn("Begun with Chest of the game", said[0])
            self.assertEqual(begun.begun_with("Broken Statue", ["cut off the head"])[0], "hero")  # the one with a head that can come off
            self.assertEqual(begun.begun_with("Broken Statue", [])[0], "plain_man")
            self.assertEqual(begun.begun_with("Teapot", ["add a spout"])[0], "")
            cart = modelbook.Like("Wagon", "plain_cart", "placeable", ("cart1",))
            shafts = {"size": [1.7, 3, 2.4], "low": 0, "triangles": 90, "moves": [], "pieces": [["body", 1, [0, 0, 0], [1.7, 2, 1.2], [1.7, 2, 1.2], "brown"], ["posts", 2, [0, 0, 0.5], [1.7, 0.2, 2.4], [0.1, 0.2, 1.9], "brown"]]}
            with mock.patch.object(modelbook, "closest", lambda *_, **__: [cart]), mock.patch.object(modelbook, "whole", lambda *_: shafts):
                self.assertIn('Its two shafts (posts) stand upright, 1.9 m high, as in the original. To lay them down: "tilt the posts 80 degrees to the front"', begun.begun_with("Old Wagon", [])[2][1])
                self.assertEqual(len(begun.begun_with("Old Wagon", ["tilt the posts 80 degrees to the front"])[2]), 1)  # it is done already
                self.assertEqual([], begun.begun_with("Old Throne", [], cart)[2])  # its posts belong upright
            with mock.patch.object(begun, "begun_with", return_value=("", ["add a box called side, 1 x 1 x 1 m, oak"], [])) as start, mock.patch.object(begun, "nearest", lambda *_: [chest]):
                said, _ = studio.sculpted("", ["add a box called side, 1 x 1 x 1 m, oak"], begin="Black Iron Box")
                self.assertEqual(start.call_args.args[0], "Black Iron Box")  # it is a name and nothing to begin with
            self.assertRegex(said, r'without a question to the user\..*make_thing\("sculpted Black Iron Box", area=')
            for is_open in (True, False):
                with mock.patch.object(bench, "open_now", lambda: is_open or None):
                    self.assertEqual('open_module("my_module", create=true)' in studio.onward("x"), not is_open)
            said, _ = studio.sculpted("Oak Chest", ["add a box called body, 3 x 1 x 1 m, oak"], begin="from scratch")
            self.assertIn("For its proportions, of the game: Chest (plain_chest)", said)
            self.assertIn("LOOK: Its longest side is 3.00 m, and that of a chest in the game 0.9 to 1.4 m. If that isn't meant", said)
            self.assertNotIn("longest side", studio.sculpted("Small Chest", ["add a box called body, 1.6 x 1 x 1 m, oak"], begin="from scratch")[0])
            self.assertIn("LOOK: It has no lid, so what belongs there is put to all of it. \"add a lid on top of the body\"", studio.sculpted("Pine Chest", ["add a box called body, 1 x 1 x 1 m, oak", "add an x lattice on top of the lid, steel"], begin="from scratch")[0])
            self.assertIn("Begun anew: a Oak Chest of before", studio.sculpted("Oak Chest", ["add a box called body, 1.2 x 1 x 1 m, oak"])[0].replace("an Oak", "a Oak"))
            self.assertEqual(len(studio.kept("Oak Chest")["steps"]), 1)  # and no body in the body
            self.assertIn("This goes on with the Oak Chest of before (1 steps)", studio.sculpted("an oak chest", "paint the body red")[0])
        self.assertEqual(steps.understood("cut off the head", ["torso", "head"])[0], {"do": "remove", "piece": "head"})
        with self.assertRaisesRegex(ValueError, "from which side"):
            steps.understood("cut off the head", ["body"])

    def game(self, **models):
        """A small game: {blueprint: (name, model, {piece: (low, high)})}. What is near a wish has its name in it. Without any only the statue is there"""
        models = models or {"plain_man": ("Statue", "man1", {"body": ((-.4, -.4, 0), (.4, .4, 2.5))})}
        models["c_wolf"] = "Dog Wolf", "c_wolf", {"body": ((-.3, -.9, 0), (.3, .9, 1.1))}
        likes = {code: modelbook.Like(name, code, "model" if code[:2] == "c_" else "placeable", (model,)) for code, (name, model, _) in models.items()}
        rows = {model: [[piece, 1, [*low], [*high], [b - a for a, b in zip(low, high)], "brown"] for piece, (low, high) in some.items()] for _, model, some in models.values()}

        def whole(some, haks=()):
            row = rows[some[0]]
            low, high = [min(p[2][i] for p in row) for i in range(3)], [max(p[3][i] for p in row) for i in range(3)]
            return {"size": [b - a for a, b in zip(low, high)], "low": low[2], "triangles": 12 * len(row), "moves": [], "pieces": row}
        wood = glb.Material("wood", (0.5, 0.3, 0.1, 1), None, False)
        for one in (mock.patch.object(modelbook, "closest", lambda wish, *_, **__: [like for like in likes.values() if like.kind != "model" and modelbook.head_of(wish).split()[-1] in like.name.lower()]), mock.patch.object(modelbook, "whole", whole),
                    mock.patch.object(modelbook, "usual", lambda *_: None), mock.patch.object(modelbook, "parts", lambda some, *_: [block(p[0], wood, p[2], p[3]) for p in rows.get(some[0], ())]),
                    mock.patch.object(begun, "like_of", lambda text: likes.get(text)), mock.patch.object(begun, "beasts", lambda wish: [likes["c_wolf"]] if "wolf" in wish else [])):
            one.__enter__()
            self.addCleanup(one.__exit__, None, None, None)

    def test_who_builds_a_body_gets_the_one_of_the_game(self):
        """A small model builds from the ground up whatever it is told, and then a chest is a box with a slab on it"""
        self.game(plain_chest=("Chest", "box1", {"body": ((-.6, -.4, 0), (.6, .4, .5)), "lid": ((-.6, -.4, .5), (.6, .4, .8))}), plain_pillar=("Pillar", "col1", {"body": ((-.4, -.4, 0), (.4, .4, 3))}))
        lines = ["add a box called body, 1 x 0.6 x 0.45 m, black iron", "add a box called lid on top of the body, 1 x 0.6 x 0.12 m, rusty iron", "round the edges of the lid by 2 cm", "add four legs under the corners of the body, 0.1 x 0.1 x 0.1 m",
                 "add an x lattice on top of the body, rusty iron", "the lid opens at the back"]
        code, steps_, said = begun.begun_with("Black Iron Chest", lines)
        self.assertEqual((code, steps_), ("plain_chest", ["paint everything black iron", "make everything 0.83 times larger", "paint the lid rusty iron", "add an x lattice on top of the lid, rusty iron", "the lid opens at the back"]))
        self.assertIn("it is 0.83 times as large as in the game", said[1])
        self.assertIn("Left out, for the original has its own: lid, round, leg", said[2])
        self.assertEqual(begun.begun_with("Marble Pillar", ["add a cylinder called base, 0.6 m wide and 0.3 m high, white marble", "add a cylinder called shaft on top of the base, 0.4 m wide and 2.8 m high, white marble",
                                                            "twist the shaft 180 degrees", "add a ball on top of the shaft, 0.4 m, glowing blue"])[1],
                         ["paint everything white marble", "twist everything 180 degrees", "add a ball on top of everything, 0.4 m, glowing blue"])
        self.game(plain_oven=("Oven", "oven1", {"body": ((-.7, -1, 0), (.7, 1, .9)), "post": ((-.2, .5, .9), (.2, .9, 4))}), plain_lamp=("Lamp Post", "lamp1", {"body": ((-.2, -.2, 0), (.2, .2, .5)), "post": ((-.1, -.1, .5), (.1, .1, 4))}),
                  plain_chest=("Chest", "box1", {"body": ((-.6, -.4, 0), (.6, .4, .5)), "lid": ((-.6, -.4, .5), (.6, .4, .8))}))
        _, steps_, said = begun.begun_with("Brick Oven", ["add a dome called body, 1.4 m wide and 1.2 m high, bricks", "cut an arched opening into the front of the body", "add a chimney on top of the body, 0.3 m wide and 0.8 m high"])
        self.assertEqual((steps_, said[2][:49]), (["paint everything bricks", "cut an arched opening into the front of the body"], "Left out, for the original has its own: chimney. "))  # and it isn't half as large for that chimney
        self.assertEqual(begun.begun_with("Brick Oven", ["add a cylinder called body, 1.5 m across, 2 m high, bricks", "add a chimney on top, 0.6 m across, 1.5 m high"])[1], ["paint everything bricks"])  # it was half as large
        self.assertEqual(begun.begun_with("Brick Oven", ["add a dome called body, 1.4 m wide and 1.2 m high, bricks", "add a chimney on top of the body", "tilt the chimney 5 degrees to the right", "make the chimney black iron"])[1],
                         ["paint everything bricks", "tilt the post 5 degrees to the right", "make the post black iron"])  # the whole oven was tilted
        self.assertEqual(begun.begun_with("Lamp Post", ["add a cylinder called post, 0.1 m wide and 2 m high, black iron", "bend the top of the post into an arch shape", "add a crystal hanging from the tip of the post, glowing yellow"])[1],
                         ["paint everything black iron", "make everything 0.50 times larger", "bend the top of everything into an arch shape", "add a crystal hanging from the tip of everything, glowing yellow"])
        self.assertEqual(begun.begun_with("Oak Chest", ["add a box called body, 3 x 1 x 1 m, oak"])[1][1], "make everything 2.50 times larger")  # the wish wins, however large
        self.assertEqual(begun.begun_with("Statue of a Wolf", [])[:2], ("c_wolf", ["paint everything grey stone"]))
        self.assertEqual(begun.begun_with("Black Marble Wolf Statue", [])[:2], ("c_wolf", ["paint everything black marble"]))
        self.assertEqual(begun.begun_with("Teapot", lines[:1]), ("", lines[:1], []))

    def test_a_plain_thing_is_named_as_one_for_make_thing(self):
        todo = lambda *lines: [step(line, "body", "lid")[0] for line in lines]
        self.assertEqual(begun.ready("Black Iron Chest", todo("paint everything black iron", "add an x lattice on top of the lid, rusty iron", "the lid opens at the back")), "black iron chest with an x lattice of rusty iron")
        self.assertEqual(begun.ready("Black Iron Chest", todo("add an x lattice on top of the lid, rusty iron", "add a ball on top of the lid, gold")), "")
        self.assertEqual(begun.ready("Stone Wolf", []), "")
        self.game(plain_chest=("Chest", "box1", {"body": ((-.6, -.4, 0), (.6, .4, .5))}))
        self.assertIn('make_thing("oak chest")', studio.sculpted("Oak Chest", [])[0])

    def test_only_from_scratch_begins_empty(self):
        self.game(plain_chest=("Chest", "box1", {"body": ((-.6, -.4, 0), (.6, .4, .5))}))
        body = "add a box called body, 1 x 0.6 x 0.5 m, oak"
        for name, begin, lines in (("Chest", "from scratch", [body]), ("Chest from scratch", "", [body]), ("Chest", "", ["from scratch: " + body]), ("Chest", "", ["Build it from the ground up", body])):
            said, _ = studio.sculpted(name, lines, begin)
            self.assertNotIn("Begun with", said)
            self.assertEqual([studio.kept("Chest")[key] for key in ("begin", "steps")], ["", [body]], name)
        studio.sculpted("Chest from scratch", ["paint the body red leather"])
        self.assertEqual(len(studio.kept("Chest")["steps"]), 2)  # it goes on, and doesn't begin again with each call
        for begin in ("", "Oak Chest", "nothing", "new", "plain_chest"):  # as the 9B says it: "nothing" in three of five wishes, and nobody had asked for that
            said, _ = studio.sculpted("Oak Chest", [body], begin)
            self.assertEqual("Begun with Chest of the game (plain_chest)" in said, begin != "plain_chest")
            self.assertIn("Oak Chest: 1.00 x 0.66 x 0.41 m", said)
            self.assertEqual(studio.kept("Oak Chest"), {"title": "Oak Chest", "begin": "plain_chest", "steps": ["paint everything oak", "make everything 0.83 times larger"], "near": [1.0, 0.83], **{key: studio.kept("Oak Chest")[key] for key in ("boxes", "seen")}, **({} if begin == "plain_chest" else {"itself": True})})

    def test_faults_are_named_with_the_step_that_mends_them(self):
        said, _ = studio.sculpted("Post", ["add a box called body, 1 x 1 x 1 m, oak", "add a box called crown, 1 x 1 x 1 m at 0, 0, 2"])
        self.assertIn('LOOK: crown floats: a part of it touches nothing. Move it to what holds it: "move the crown on top of the body"', said)
        self.assertIn("LOOK: It is 17.0 m large", studio.sculpted("Post", "add a box called tower, 1 x 1 x 14 m, oak")[0])
        self.assertIn('begin="Statue"', studio.sculpted("broken statue", "add a box called body, 1.2 x 0.8 x 2.5 m, stone", begin="from scratch")[0])
        self.assertIn("the same step as before", studio.sculpted("broken statue", "paint the body red") and studio.sculpted("broken statue", "paint the body red")[0])
        said, _ = studio.sculpted("Box", ["add a box called body, 1 x 1 x 1 m, oak", "add a box called shell, 0.95 x 1 x 1 m, oak on the inside of the body at 0, 0, 0", "add a box called roof on top of the body, 3 x 1 x 0.2 m, oak"], begin="from scratch")
        self.assertIn('LOOK: shell and body stand in one another, as two bodies in the same place. "remove the shell" leaves one.', said)
        self.assertNotIn("The body is", said)
        self.assertIn('LOOK: The roof is 3.00 m wide, and all the rest only 1.00 m large. If that isn\'t meant: "make the roof 1.00 m wide"', said)
        with self.assertRaisesRegex(ValueError, "no shape is named in it.*Nothing was made"):
            studio.sculpted("New", "add a thingy")

    def test_it_mends_by_itself_what_nobody_asked_for(self):
        said, _ = studio.sculpted("Cube", ["add a box called body, 1 x 1 x 1 m, oak", "add a ball, 0.3 m, steel"], begin="from scratch")
        self.assertIn("No place was named for the ball, and it would stand inside of the rest: it is on top now.", said)
        self.assertIn("ball: 0.30 x 0.30 x 0.30 m, its middle at x 0.00, y 0.00, from z 1.00", said)
        self.assertEqual(studio.kept("Cube")["steps"][1], "add a ball, 0.3 m, steel on top of everything")
        work = studio.Work({"title": "Table", "begin": "", "steps": []})
        work.read(["add a box called foot, 0.1 x 0.1 x 1 m, oak", "add a box called body on top of the foot, 1 x 1 x 0.1 m, oak", "remove the foot"])
        for up, wanted in ((1.0, (["remove the foot", "move everything 1.000 m down"], ["What it stood on is gone, so it was set down by 1.00 m."])), (0.0, (["remove the foot"], []))):
            work.found = {"pieces": [{"name": "body", "low": [-.5, -.5, up], "high": [.5, .5, up + .1], "faces": 12, "open": 0}], "loose": []}
            self.assertEqual(work.mends(["remove the foot"]), wanted)

    def test_a_statue_of_what_flies_stands_on_the_ground(self):
        """The raven of the game flies 1.3 m high. As a statue it did so, too, and the stump under it floated above the ground with it. Nobody said a word"""
        self.game(plain_raven=("Raven", "raven1", {"body": ((-1, -.2, 1.3), (1, .2, 1.8))}), plain_lamp=("Lamp", "lamp1", {"body": ((-.6, -.4, 2), (.6, .4, 5.5))}))
        under = "add a box called stump under everything, 1 x 1 x 0.5 m, oak"
        for title, steps, low, told in (("Marble Raven Statue", [under], 0.8, "The stump stands on the ground now. Before it was 0.80 m too high."), ("Marble Raven Statue", [], 1.3, "It stands on the ground now. Before it was 1.30 m too high."),
                                        ("Iron Raven", [under], 0.8, "The stump stands on the ground now. Before it was 0.80 m too high."), ("Flying Raven Statue", [], 0, ""), ("Iron Lamp", [], 0, "")):
            with self.subTest(title, steps=steps):
                work = studio.Work({"title": title, "begin": "plain_lamp" if "Lamp" in title else "plain_raven", "steps": []})
                work.read(steps)
                work.found = {"pieces": [{"name": "body", "low": [-1, -.2, low or 1.3], "high": [1, .2, 1.8], "faces": 12, "open": 0}], "loose": []}
                self.assertEqual(work.mends(steps), ([*steps, *([f"move everything {low:.3f} m down"] if told else [])], [told] if told else []))
        work.read(["move everything 0.5 m up"])  # the user wants it up there
        self.assertEqual(work.mends(["move everything 0.5 m up"]), (["move everything 0.5 m up"], []))

    def test_what_stands_under_a_bird_is_as_wide_as_its_feet_need(self):
        """The stump under a raven was wider than its spread wings: 2.5 m of wood under a bird"""
        spots = {"raven": [(-1.1, 0, .32), (1.1, 0, .32), (-.1, 0, 0), (.1, .1, 0), (0, 0, .55)], "lion": [(-.4, -1, 0), (.4, 1, 0), (0, 0, 1.2)]}
        with mock.patch.object(modelbook, "parts", lambda models, haks=(): [types.SimpleNamespace(spots=spots[models[0]])]):
            self.assertEqual([round(wish.footing([of], ()), 2) for of in spots], [0.88, 2.0])

    def test_a_slab_is_no_chest_whatever_its_steps_say(self):
        """The words of the steps were right, and on the ground lay a plate of 2 x 2 m"""
        self.game(plain_chest=("Chest", "box1", {"body": ((-.6, -.4, 0), (.6, .4, .6)), "lid": ((-.6, -.4, .6), (.6, .4, .9))}))
        right = lambda: studio.looks_like_one(None, types.SimpleNamespace(things=[{"code": "it", "own": True}]))
        for steps_, good in ((["add a box called body, 1 x 0.6 x 0.7 m, oak"], True), (["add a box called body, 2 x 2 x 0.12 m, oak"], False), (["add a box called body, 4 x 2.4 x 2.8 m, oak"], False)):
            said, _ = studio.sculpted("Oak Chest", steps_, begin="from scratch")
            studio.keep(studio.kept("Oak Chest") | {"code": "it"})
            self.assertEqual(right(), good, said)
            self.assertEqual("LOOK: Its outline has only" in said, "0.12" in steps_[0])
        studio.sculpted("Pine Chest", ["add a box called body, 1 x 0.6 x 0.5 m, pine", "add a box called lid on top of the body, 1 x 0.6 x 0.1 m, pine"])
        studio.keep(studio.kept("Pine Chest") | {"code": "it"})
        self.assertIn("original has its own: lid", studio.ours(types.SimpleNamespace(things=[{"code": "it", "own": True}]))[0])  # it is there, although no step adds it
        self.assertFalse(studio.looks_like_one(None, types.SimpleNamespace(things=[])))
        studio.sculpted("Teapot", ["add a box called body, 1 x 1 x 1 m, clay"])
        self.assertNotIn("near", studio.kept("Teapot"))

    def test_the_trials_see_what_the_words_hide(self):
        """All words were right: the chest was brown, the crystal lay at the foot of the lamp, and the oven was open below"""
        new = types.SimpleNamespace(things=[{"code": "it", "own": True}])

        def made(title, *lines):
            studio.sculpted(title, [*lines], begin="from scratch")
            studio.keep(studio.kept(title) | {"code": "it"})
            self.addCleanup((studio.folder() / f"{studio.key_of(title)}.json").unlink, True)
        made("Pine Box", "add a box called body, 1 x 1 x 1 m, oak", "add a box called crystal, 0.2 x 0.2 x 0.2 m, steel at 1, 0, 0")
        self.assertFalse(studio.is_of("black|iron")(None, new) or studio.high_up("crystal")(None, new) or studio.opens_in_front(None, new))
        made("Pine Box", "add a box called body, 1 x 1 x 1 m, black iron", "add a box called crystal on top of the body, 0.2 x 0.2 x 0.2 m, steel")
        self.assertTrue(studio.is_of("black|iron")(None, new) and studio.high_up("crystal")(None, new))
        self.assertTrue(studio.faultless(None, new) and studio.of_several(2)(None, new))
        self.assertFalse(studio.of_several(3)(None, new) or studio.shaped_by("twist")(None, new))
        made("Pine Box", "add a box called body, 1 x 1 x 1 m, black iron", "add a box called crown at 0, 0, 2, 1 x 1 x 1 m, steel")
        self.assertFalse(studio.faultless(None, new), "the crown floats")
        self.has_front = step("cut an arched opening at the bottom front of the body", "body")[0]
        self.assertEqual((self.has_front["rel"], self.has_front["low"], self.has_front["to"]), ("front", True, "body"))

    def test_the_shape_in_the_name_is_a_step(self):
        """The 9B named it "Round Brick Oven", and no step made it round"""
        self.assertEqual(begun.shaped("Round Brick Oven", ["paint everything brick", "cut an arched opening into the front of the body"])[0], ["paint everything brick", "make everything round", "cut an arched opening into the front of the body"])
        self.assertEqual(begun.shaped("Twisted Pillar", ["twist the body 90 degrees"]), (["twist the body 90 degrees"], []))
        self.assertEqual(begun.shaped("Leaning Stone Pillar", [])[0], ["tilt everything 7 degrees to the left"])
        self.assertEqual(begun.shaped("Broken Statue", ["cut off the head"])[1], [])
        self.assertEqual(begun.shaped("Broken Cart", []), (["break a hole into everything"], ["The name says so: it is broken."]))  # thin boards have no room for a crack
        self.assertEqual(begun.shaped("Broken Gravestone", [])[0], ["add cracks to everything"])

    def test_the_whole_name_means_all_of_it(self):
        work = studio.Work({"title": "Black Iron Lamp Post", "begin": "", "steps": []})
        self.assertEqual(work.read(["add a cylinder called body, 0.1 m across, 3 m high, black iron", "add a crystal hanging from the tip of the Black Iron Lamp Post, glowing yellow light"]), (2, ""))
        self.assertEqual((work.todo[1]["rel"], work.todo[1]["to"]), ("tip", "all"))

    def test_what_hangs_in_the_original_is_no_fault(self):
        """The iron bands of the game's chest touch nothing, and "move the block on top of the body" would spoil it"""
        self.game(plain_chest=("Chest", "box1", {"body": ((-.6, -.4, 0), (.6, .4, .5)), "bands": ((-.61, -.41, .2), (.61, .41, .6))}))
        self.assertNotIn("floats", studio.sculpted("Iron Chest", [])[0])
        self.assertIn("ball floats", studio.sculpted("Iron Chest", "add a ball at 0, 0, 2")[0])

    def test_what_the_original_has_is_no_fault(self):
        """A chandelier hangs in the game's own files, and "move everything 3.38 m down" would put it on the ground"""
        self.game(plain_lamp=("Lamp", "lamp1", {"body": ((-.6, -.4, 2), (.6, .4, 5.5))}))
        said = studio.sculpted("Iron Lamp", [])[0]
        self.assertNotIn("above the ground", said)
        self.assertNotIn("longest side", said)

    def test_the_same_call_is_not_done_twice(self):
        """A small model gave the same step thirteen times"""
        for why in ("", "word for word the call that failed"):
            with self.assertRaisesRegex(ValueError, why):
                studio.sculpted("Oak Thing", "wobble the frob")
        with self.assertRaisesRegex(ValueError, "nothing that is called like"):
            studio.sculpted("a frobnicator of oak with a skull on top", "")
        self.game(plain_table=("Table", "tab1", {"body": ((-.6, -.4, 0), (.6, .4, .8))}))
        said, picture = studio.sculpted("an oak table with a gold ball on it", "add a cube called base, 3 m wide, stone", "from scratch")  # what a small model says by itself, and then builds a block
        self.assertIn("begun with the game's own thing all the same", said)
        self.assertEqual("plain_table", studio.kept("Oak Table")["begin"])
        self.assertTrue(said.rstrip().endswith('area="NAME OF THE AREA").'), "the next call is the last thing it reads")
        shutil.rmtree(studio.folder())
        said, picture = studio.sculpted("an oak table with a gold ball on it", ["add a lattice on the front, steel"])
        self.assertTrue(picture)
        self.assertIn("Your steps were not needed", said)
        self.assertNotIn("lattice", str(studio.kept("Oak Table")["steps"]))
        said, picture = studio.sculpted("an oak table with a gold ball on it", [])
        self.assertIsNone(picture)
        self.assertIn("Nothing was changed", said)
        self.assertIn("no word for the ring", studio.sculpted("Oak Table", "add a ring on top of the body, steel")[0])
        self.assertIn("takes its place", studio.sculpted("an oak table with a gold cone on it", [])[0])

    def test_paint_lies_on_each_side_and_pictures_of_its_own_stay(self):
        own = glb.Material("wood", (1, 1, 1, 1), studio.Image.new("RGBA", (8, 8), "red"), False)
        old, new = block("old", own, (0, 0, 0), (1, 1, 1)), block("new", glb.Material("look0", (1, 1, 1, 1), None, False), (1, 0, 0), (3, 1, 0.5))
        old.laid = [(n % 3 // 1 * 0.5, n % 2) for n in range(len(old.laid))]
        old.look, new.look = None, "oak with studs"
        parts = studio.painted([old, new], "x")
        self.assertEqual([p.material.picture is own.picture for p in parts], [False, True])
        painted = parts[0]
        self.assertEqual((len(painted.faces), painted.name), (12, "new"))
        self.assertTrue(all(-0.001 <= v <= 1.001 for uv in painted.laid for v in uv))
        size = painted.material.picture.size
        for a, b, c in painted.faces:  # as long in the picture as on the thing, on all sides alike
            scale = [studio.math.dist([u * s for u, s in zip(painted.laid[p], size)], [u * s for u, s in zip(painted.laid[q], size)]) / studio.math.dist(painted.spots[p], painted.spots[q]) for p, q in ((a, b), (b, c))]
            self.assertAlmostEqual(scale[0], scale[1], delta=0.02 * scale[0])

    def test_what_opens_takes_along_what_lies_on_it(self):
        pieces = [{"name": n, "low": low, "high": high} for n, low, high in (("body", (-.5, -.3, 0), (.5, .3, .5)), ("lid", (-.5, -.3, .5), (.5, .3, .6)), ("knob", (-.1, -.1, .6), (.1, .1, .7)), ("door", (-.4, -.35, 0), (.4, -.3, .5)))]
        todo = [step(line, "body", "lid", "knob", "door")[0] for line in ("add a ball called knob on top of the lid", "the lid opens at the back", "the door opens at the left")]
        self.assertEqual(studio.movements(todo, pieces), {"open": {"seconds": 0.8, "parts": {"lid": [-100, 0, 0], "knob": [-100, 0, 0], "door": [0, 0, -100]}},
                                                          "hinges": {"lid": [0, .3, .5], "knob": [0, .3, .5], "door": [-.4, -.325, 0]}})
        with self.assertRaisesRegex(ValueError, "no piece 'wing'"):
            studio.movements([{"do": "hinge", "piece": "wing"}], pieces)

    def test_make_thing_takes_it_by_its_name(self):
        studio.sculpted("Black Chest", "add a box called body, 1 x 0.6 x 0.5 m, black iron")
        for words, is_it in (("sculpted Black Chest", True), ("the sculpture Black Chest", True), ("two sculpted black chests", True), ("a black chest", True), ("a black chest with gold trim", False),
                             ("a sculpted angel", False), ("a chest", False)):
            self.assertEqual(studio.claims("", words, {}), is_it, words)


class OnPaper(unittest.TestCase):
    """From the wish to the files, in the small game with a played Blender"""
    def setUp(self):
        for owner, name in ((blender, "at_work"), (studio, "picture_of"), (studio.workshop, "picture_of")):  # world() puts others there
            self.enterContext(mock.patch.object(owner, name, getattr(owner, name)))

    def test_changed_before_the_yes_it_is_shown_again(self):
        """The words "sculpted Old Oak" were the same, so its new shape was refused as step 1 of the preview, which is there already"""
        import paper
        with paper.opened(world(), looks_first=True) as module:
            say = lambda tool, **values: "\n".join(one for one in module.call(tool, **values) if isinstance(one, str))
            say("sculpt", name="Old Oak", begin="nothing", steps=["add a box called body, 1 x 0.6 x 0.5 m, black iron"])
            self.assertIn("1.00 x 0.60 x 0.50 m, sculpted in 1 steps", say("make_thing", what="sculpted Old Oak"))
            say("make_thing", what="a red wooden crate")
            say("sculpt", name="Old Oak", steps=["add a box called top, 0.4 x 0.4 x 0.3 m, black iron, on top of the body"])
            told = say("make_thing", what="sculpted Old Oak")
            self.assertIn("1.00 x 0.60 x 0.80 m, sculpted in 2 steps", told)
            self.assertIn("1. thing sculpted Old Oak; 2. thing a red wooden crate", told)
            with self.assertRaisesRegex(Exception, "That is step 1 of preview 1 already"):
                say("make_thing", what="sculpted Old Oak")
            module.yes()
            self.assertEqual([one for one in module.files() if one.startswith("old_oak")], ["old_oak.utp"])

    def test_with_another_shape_it_keeps_what_it_got(self):
        """Its blueprint lay in the hak, where the toolset can't open it. A lock and a name of its own were gone with the next shape"""
        import paper
        import whole
        from module_check import load_gff, packed
        from nwn import gff
        with paper.opened(world()) as module:
            for size in (0.5, 0.7):
                module.call("sculpt", name="Old Oak", begin="nothing", steps=[f"add a box called body, 1 x 0.6 x {size} m, black iron"])
                said = str(module.call("make_thing", what="sculpted Old Oak", use="container")[0])
                fields, kind = load_gff(module.files()["old_oak.utp"])
                if size == 0.5:
                    self.assertIn("Made 'Old Oak', blueprint old_oak, a container", said)
                    fields |= {"Locked": gff.Byte(1), "LocName": whole.words("Grandma's Chest")}
                    module.take({"old_oak.utp": packed(fields, kind)})
            self.assertIn("Changed \"Grandma's Chest\", blueprint old_oak, a container, 1.00 x 0.60 x 0.70 m", said)
            self.assertEqual((fields["Locked"], [*fields["LocName"].entries.values()]), (1, ["Grandma's Chest"]))
            self.assertEqual([one for one in module.haks()["my_things"] if one.endswith(".utp")], [])

    def test_one_called_like_a_sword_gets_files_of_its_own(self):
        """It took no notice of what its own hak holds, so the pictures of the sword could become those of the statue. Shown first it had another name than made at once"""
        import paper
        for first in (False, True):
            with self.subTest(first=first), paper.opened(world(), looks_first=first) as module:
                module.call("make_thing", what="Thorn: a black longsword with gold trim")
                module.call("sculpt", name="Thorn", begin="nothing", steps=["add a box called body, 1 x 0.6 x 0.5 m, black iron"])
                module.call("make_thing", what="sculpted Thorn")
                module.yes()
                self.assertEqual([one for one in sorted({**module.haks()["my_things"], **module.files()}) if one.endswith((".utp", ".pwk")) or one == "thorn_1.dds"], ["thorn2.pwk", "thorn2.utp", "thorn_1.dds"])


@unittest.skipIf(why_not(), why_not() or "-")
class Dressed(base.WithToolset):
    """What a thing of the game is made of. Its pictures are made up here, with the names and the places of the game's own"""
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(paintbox, "opened", lambda name, noise=Image.effect_noise((64, 64), 40).convert("RGBA"): noise))
        paintbox.made_of.cache_clear()  # it keeps what it made of the game's own
        self.addCleanup(paintbox.made_of.cache_clear)

    def chest(self):
        wood, side = Image.new("RGBA", (64, 64), (110, 80, 50, 255)), Image.new("RGBA", (100, 100), (150, 140, 140, 255))
        side.paste((70, 85, 85, 255), (49, 0, 56, 100))
        side.paste((66, 80, 80, 255), (57, 40, 63, 50))
        for x in range(0, 64, 8):  # its joints
            wood.paste((40, 28, 18, 255), (x, 0, x + 1, 64))
        flat = lambda x, y, w, h, u, v, uw, vh: ([(x, 0, y), (x + w, 0, y), (x + w, 0, y + h), (x, 0, y + h)], [(u, v), (u + uw, v), (u + uw, v + vh), (u, v + vh)])
        parts, looks = [], {"plc_woodb256": glb.Material("plc_woodb256", (1, 1, 1, 1), wood, False), "plc_rck": glb.Material("plc_rck", (1, 1, 1, 1), side, False)}
        for picture, name, (spots, laid) in (("plc_woodb256", "body", flat(0, 0, 1, 0.6, 0, 0, 1, 0.6)), ("plc_rck", "body", flat(0, 0.6, 1, 0.1, 0.5, 0, 0.05, 1)), ("plc_rck", "boards", flat(0.4, 0.4, 0.1, 0.1, 0.575, 0.52, 0.04, 0.06))):
            parts.append(glb.Part(looks[picture], spots, [(0, -1, 0)] * 4, laid, [(0, 1, 2), (0, 2, 3)], name))
        return dress.told_apart(parts)

    def test_a_chest_is_wood_with_bands_and_a_lock(self):
        """A chest of black iron was one black box: all of the original got the same material"""
        parts, kinds = self.chest()
        self.assertEqual({one.kind for one in kinds.values()}, {"wood", "band", "lock"})
        self.assertEqual({part.material.name for part in parts}, {*kinds})
        main, others = dress.main_of(kinds)
        self.assertEqual(([kinds[code].kind for code in main], {kinds[code].kind for code in others}), (["wood"], {"band", "lock"}))
        wood = next(one for one in kinds.values() if one.kind == "wood")
        self.assertAlmostEqual(wood.area, 0.6, places=2)
        self.assertAlmostEqual(wood.meters[0], 1.0, places=2)
        self.assertEqual(dress.told(kinds), "wood, bands, lock")

    def test_bands_and_lock_are_still_seen_beside_the_new_material(self):
        _, kinds = self.chest()
        by = {one.kind: one for one in kinds.values()}
        iron, mean = dress.natural("black iron"), lambda page, box=None: ImageStat.Stat(page.crop(box) if box else page).mean
        new = dress.dressed(by["wood"], iron)
        self.assertLess(max(mean(new)), 90)
        joint, board = new.convert("L").getpixel((0, 100)), new.convert("L").getpixel((new.width // 16, 100))
        self.assertLess(joint, 0.7 * board, "the joints of the boards are still there")
        self.assertGreater(dress.light(mean(dress.beside(by["band"], iron), (50, 0, 55, 100))), 1.4 * dress.light(iron.mean))
        lock = mean(dress.beside(by["lock"], iron), (58, 41, 62, 49))
        self.assertGreater(lock[0] - lock[2], 50, "of brass")
        self.assertEqual(mean(dress.beside(by["band"], dress.natural("oak")), (50, 0, 55, 100)), [70, 85, 85])

    def test_colors_are_those_of_such_things_in_the_game(self):
        """Red bricks were as red as a lipstick"""
        much = lambda words: colorsys.rgb_to_hsv(*(v / 255 for v in dress.natural(words).mean))[1]
        self.assertLess(much("red brick"), 0.6)
        self.assertGreater(much("bright red brick"), 0.7)
        for words in ("oak", "black iron", "white marble"):
            self.assertEqual(dress.natural(words).mean, paintbox.stuff(words).mean)
        self.assertEqual(dress.natural("red velvet").mean, paintbox.stuff("red velvet").mean)

    def test_a_step_paints_what_it_means(self):
        work = studio.Work({"title": "Iron Chest", "begin": "", "steps": []})
        work.start, work.kinds = self.chest()
        work.solid, work.names = False, ["body", "boards"]
        code = {one.kind: one.code for one in work.kinds.values()}
        self.assertEqual(work.read(["paint everything black iron", "paint the bands brass", "paint everything completely gold"]), (3, ""))
        self.assertEqual([(step.get("keep"), step.get("only")) for step in work.todo], [([code["band"], code["lock"]], None), (None, [code["band"]]), (None, None)])
        self.assertIn("It is made of: wood, bands, lock".lower(), work.read(["paint the cloth red silk"])[1].lower())


class InBlender(base.WithToolset):
    """What only the real one can tell"""
    def setUp(self):
        super().setUp()
        if why := why_not():  # a game may have begun since the first test
            self.skipTest(why)
        self.addCleanup(shutil.rmtree, allowed.WORKSPACE / "data", True)
        one = mock.patch.object(bench, "data", allowed.WORKSPACE / "data")
        one.__enter__()
        self.addCleanup(one.__exit__, None, None, None)
        self.addCleanup(blender.end)

    def made(self, *lines):
        work = studio.Work({"title": "x", "begin": "", "steps": []})
        self.assertEqual(work.read(lines), (len(lines), ""))
        work.carve()
        return {p["name"]: p for p in work.found["pieces"]}, work

    def test_a_crown_sits_around_a_head_and_lies_on_a_lid(self):
        pieces, _ = self.made("add a box called body, 1 x 0.6 x 0.5 m, oak", "add a crown on top of the body", "add a cylinder called head at 3, 0, 0, 0.2 m across, 0.3 m high, stone", "add a crown called other on top of the head")
        self.assertGreater(pieces["crown"]["low"][2], 0.47)
        self.assertLess(pieces["other"]["low"][2], 0.28)
        self.assertAlmostEqual(0.22, pieces["other"]["high"][0] - pieces["other"]["low"][0], delta=0.03)

    def test_something_on_the_rim_is_no_lid(self):
        pieces, _ = self.made("add a bowl called body, 1 x 1 x 0.5 m, iron", "add a ball on the rim of the body, 0.1 x 0.1 x 0.1 m, bone")
        middle = [(a + b) / 2 for a, b in zip(pieces["ball"]["low"], pieces["ball"]["high"])]
        self.assertAlmostEqual(0.48, math.hypot(middle[0], middle[1]), delta=0.06)

    def test_a_broken_crate_has_a_hole_with_walls_behind_it(self):
        pieces, _ = self.made("add a box called body, 1 x 1 x 1 m, oak", "hollow out the body, walls 2 cm", "break a hole into everything")
        self.assertGreater(pieces["body"]["faces"], 60)

    def test_each_shape_is_whole_and_as_large_as_asked(self):
        shapes = dict.fromkeys(form.shape for form in steps.FORMS)
        said = {form.shape: next(n for n in steps.NAMES if steps.form_in(steps.Text(n, []))[0] is form) for form in reversed(steps.FORMS) if any(steps.form_in(steps.Text(n, []))[0] is form for n in steps.NAMES)}
        lines = [f"add a {said.get(shape, shape)} called p{n}, 0.8 x 0.6 x 0.5 m, stone at {2 * n}, 0, 0" for n, shape in enumerate(shapes)]
        pieces, _ = self.made(*lines)
        for n, shape in enumerate(shapes):
            one = pieces[f"p{n}"]
            with self.subTest(shape=shape):
                self.assertEqual(one["open"], 0)
                self.assertGreater(one["faces"], 3)
                self.assertLess(one["faces"], 1500)
                for a, b, wanted in zip(one["low"], one["high"], (0.8, 0.6, 0.5)) if shape not in ("ring", "horn") else ():  # these stay round
                    self.assertAlmostEqual(b - a, wanted, delta=0.02)

    def test_what_is_cut_out_is_gone_and_leaves_no_hole_in_the_skin(self):
        pieces, work = self.made("add a box called body, 1 x 1 x 1 m, oak", "cut a hole 0.4 m across through the front of the body", "hollow out the body, walls 5 cm, open on top", "twist the body 40 degrees",
                                 "round the edges of the body by 1 cm")
        self.assertEqual(pieces["body"]["open"], 0)
        self.assertTrue(all(part.look == "oak" for part in work.parts))
        pieces, _ = self.made("add a box called body, 1 x 1 x 1 m, oak", "cut off the top 0.4 m of the body")
        self.assertAlmostEqual(pieces["body"]["high"][2], 0.6, places=3)
        pieces, work = self.made("add a vase, 0.5 m wide, 0.8 m high, clay", "hollow out the vase, walls 3 cm, open on top", "cut off the top 0.1 m of the vase")
        above = [p for part in work.parts for f in part.faces for p in [[sum(part.spots[i][k] for i in f) / 3 for k in range(3)]] if p[2] > 0.69]
        self.assertTrue(above and all(p[0] ** 2 + p[1] ** 2 > 0.005 for p in above), "it stays open")
        _, work = self.made("add a box called body, 1 x 1 x 1 m, oak", "cut an X-shaped hole 0.4 m wide through the top of the body")
        rims = [p for part in work.parts for p in part.spots if p[2] > 0.99 and abs(p[0]) < 0.4]
        self.assertEqual({(p[0] > 0, p[1] > 0) for p in rims if abs(p[0]) > 0.1}, {(a, b) for a in (True, False) for b in (True, False)}, "both bars are cut")
        with self.assertRaisesRegex(studio.NotDone, "wing"):
            studio.carved([{"do": "bend", "piece": "wing", "degrees": 20, "side": "left"}])

    def test_what_lies_on_a_round_thing_touches_it(self):
        _, work = self.made("add an arch, 2.4 x 0.6 x 3 m, sandstone", "add 7 spikes in a row across the top of the arch, steel", "add a dome, 1 m wide at 3, 0, 0", "add a ball on top of the dome, 0.1 m, 0.3 m to the right")
        self.assertEqual(work.found["loose"], [])
        pieces, _ = self.made("add a vase, 0.5 m wide, 0.8 m high, clay", "hollow out the vase, walls 3 cm, open on top", "add a ball on top of the vase, 0.1 m")
        self.assertGreater(pieces["ball"]["low"][2], 0.75)  # it doesn't fall in

    def test_a_twist_is_seen_on_what_is_round_and_a_lamp_hangs_from_the_tip(self):
        """The words are those of a small model"""
        _, plain = self.made("add a cylinder called body, 0.8 x 3 m high, white marble")
        pieces, work = self.made("add a cylinder called body, 0.8 x 3 m high, white marble", "twist the body along its vertical axis to create a spiral pattern")
        self.assertIn("four ribs", work.found["told"][0])
        far = [(p[0] ** 2 + p[1] ** 2) ** 0.5 for part in work.parts for p in part.spots if 1 < p[2] < 2]
        self.assertGreater(max(far) - min(far), 0.08)
        pieces, work = self.made("add a cylinder called post, 0.1 m wide, 2.5 m high, black iron", "bend the top of the post into an arch shape", "add a crystal hanging from the tip of the post, 0.2 m wide, 0.3 m high, glowing yellow light")
        self.assertEqual(work.found["loose"], [])
        post = [(p, f) for p in work.parts if p.name == "post" for f in p.faces]
        self.assertGreater(sum(sum(a * b for a, b in zip(p.spots[f[0]], studio.across(*(p.spots[i] for i in f)))) for p, f in post), 0, "it isn't inside out")
        self.assertLess(pieces["post"]["low"][1], -0.3)  # to the front
        self.assertAlmostEqual((pieces["crystal"]["low"][1] + pieces["crystal"]["high"][1]) / 2, pieces["post"]["low"][1], delta=0.12)
        _, work = self.made("add a cylinder called body, 0.8 m wide, 3 m high, oak", "bend the body into a hook", "add a ball on top of the body, 0.3 m, glowing blue")
        self.assertEqual((work.found["loose"], work.todo[-1]["look"]), ([], "glowing blue light"))

    def test_a_shaft_with_eight_sides_is_twisted_smoothly(self):
        """The pillars of the game have few corners, and twisted they looked crumpled"""
        pieces, work = self.made("add an 8-sided cylinder called shaft, 0.8 x 0.8 x 3 m, white marble", "twist the shaft 180 degrees")
        self.assertIn("four ribs", " ".join(work.found["told"]))
        self.assertEqual(pieces["shaft"]["open"], 0)
        self.assertLess(pieces["shaft"]["faces"], 2500)
        far = [(p[0] ** 2 + p[1] ** 2) ** 0.5 for part in work.parts for p in part.spots if 1 < p[2] < 2]
        self.assertGreater(max(far) - min(far), 0.08)

    def test_the_foot_of_a_pillar_stays_when_its_shaft_turns(self):
        pieces, work = self.made("add a box called pillar, 0.6 x 0.6 x 3 m, white marble", "add a box called foot under the pillar, 1 x 1 x 0.3 m, white marble", "twist the pillar 90 degrees")
        self.assertAlmostEqual(pieces["foot"]["high"][0], 0.5, places=2)
        _, work = self.made("add a profile 0.6,0 0.6,0.3 0.3,0.4 0.3,2.6 0.5,2.8 0.5,3, called pillar, white marble", "twist the pillar 90 degrees")
        self.assertIn("turns between its foot and its head", " ".join(work.found["told"]))
        spots = [p for part in work.parts for p in part.spots]
        self.assertAlmostEqual(max(p[0] for p in spots if p[2] < 0.3), 0.6, delta=0.02)
        far = [(p[0] ** 2 + p[1] ** 2) ** 0.5 for p in spots if 1 < p[2] < 2]
        self.assertGreater(max(far) - min(far), 0.04)

    def test_a_crystal_hangs_at_the_end_of_a_post_of_several_pieces(self):
        pieces, work = self.made("add a box called foot, 0.4 x 0.4 x 0.4 m, steel", "add a cylinder called post on top of the foot, 0.1 m across, 2.5 m high, steel", "add a box called head on top of the post, 0.3 x 0.3 x 0.4 m, steel",
                                 "bend the top of everything into an arch shape", "add a crystal hanging from the tip of everything, glowing yellow light")
        self.assertEqual(work.found["loose"], [])
        self.assertLess(abs((pieces["crystal"]["low"][1] + pieces["crystal"]["high"][1]) / 2 - pieces["head"]["low"][1]), 0.3)
        self.assertGreater(pieces["crystal"]["low"][2], 1)

    def test_a_lattice_follows_an_arched_lid_and_a_flat_one_leaves_it_flat(self):
        for shape, bent in (("ball", True), ("box", False)):
            one = self.made(f"add a {shape} called body, 2 x 2 x 1 m, oak", "add an x lattice on top of the body, steel")[0]["lattice"]
            self.assertEqual(one["high"][2] - one["low"][2] > 0.1, bent, shape)

    def test_an_opening_at_the_front_goes_into_the_body(self):
        """The 9B named no piece, and nothing after that step was done"""
        _, work = self.made("add a box called body, 2 x 2 x 1 m, bricks", "add a box called post on top of the body, 0.4 x 0.4 x 3 m, bricks", "cut an arched opening at the front, 0.8 m wide and 0.7 m high")
        self.assertTrue(any(p[1] > -0.9 and abs(p[0]) < 0.5 and p[2] < 0.75 for part in work.parts if part.name == "body" for p in part.spots))

    def test_the_mouth_of_an_oven_fits_its_front(self):
        """The front of the game's oven is narrower than the oven. The arch was cut wider than it, so a gap without walls and floor was left"""
        for size in ("", ", 1.5 m wide and 1 m high"):  # the 9B also gives the measures that fitted a body of its own
            with self.subTest(size=size):
                self.mouth_fits(size)

    def mouth_fits(self, size):
        _, work = self.made("add a box called body, 2 x 2 x 1.6 m, bricks", "add a box called a, 0.5 x 1 x 2 m, bricks at -0.9, -0.9, -0.1", "add a box called b, 0.5 x 1 x 2 m, bricks at 0.9, -0.9, -0.1", "cut the a out of the body",
                            "cut the b out of the body", "remove the a", "remove the b", f"cut an arched opening into the front of the body{size}")
        mouth = [p for part in work.parts for p in part.spots if -0.95 < p[1] < 0.9 and abs(p[0]) < 0.6 and 0.01 < p[2] < 1.59]
        self.assertTrue(mouth)
        self.assertLess(max(abs(p[0]) for p in mouth), 0.45)
        self.assertGreater(min(p[2] for p in mouth), 0.1)
        self.assertEqual("larger than the front" in " ".join(work.found["told"]), bool(size))
        self.assertGreater(len({round(p[2], 2) for p in mouth}), 5, "it is round above")

    def test_an_arch_goes_round_an_opening_that_is_there(self):
        """The game's oven has a square one. The arch was smaller than it, so nobody saw an arch"""
        _, work = self.made("add a box called body, 2 x 2 x 2 m, bricks", "add a box called a, 0.8 x 1 x 0.7 m, bricks at 0, -1, 0.5", "cut the a out of the body", "remove the a", "cut an arched opening into the front of the body")
        mouth = [p for part in work.parts for p in part.spots if -0.95 < p[1] < 0.9 and abs(p[0]) < 0.9 and 0.01 < p[2] < 1.99]
        self.assertAlmostEqual(min(p[2] for p in mouth), 0.5, delta=0.03)
        self.assertGreater(max(p[2] for p in mouth), 1.25)
        self.assertGreater(max(p[0] for p in mouth), 0.42)
        self.assertLess(max(p[2] for p in mouth if abs(p[0]) > 0.45), 1.15, "it is round above")

    def test_an_arch_at_a_tower_opens_to_its_side_and_stands_at_its_foot(self):
        """At the right side it still looked to the front, half a meter before the wall, and began at the height of a knee"""
        body = "add a box called body, 2.6 x 2.6 x 3.6 m, stone", "taper the top of the body to 80%"
        for side, i, way in (("front", 1, -1), ("back", 1, 1), ("left side", 0, -1), ("right side", 0, 1)):
            with self.subTest(side=side):
                pieces, work = self.made(*body, f"add an arch called door on the {side} of the body, 1.1 m wide, 2.2 m high, stone", f"add an arch called window on the {side} of the body, 0.5 m wide, 0.8 m high, stone")
                low, high = pieces["door"]["low"], pieces["door"]["high"]
                self.assertAlmostEqual(high[1 - i] - low[1 - i], 1.1, delta=0.03)
                self.assertLess(high[i] - low[i], 0.8)
                self.assertAlmostEqual(low[2], 0, delta=0.02)
                self.assertAlmostEqual(way * (low[i] + high[i]) / 2, 1.2, delta=0.2)
                self.assertGreater(pieces["window"]["low"][2], 1)
                self.assertEqual(work.found["loose"], [])

    def test_cracks_are_dark_grooves_and_add_no_piece(self):
        """Cracks were only an uneven surface, and nobody saw a crack"""
        pieces, work = self.made("add a box called body, 1 x 1 x 1 m, stone", "add cracks to the body, stone")
        self.assertEqual([*pieces], ["body"])
        self.assertEqual({part.look for part in work.parts}, {"stone", "#1a1613 stone"})
        self.assertAlmostEqual(pieces["body"]["low"][1], -0.5, delta=0.01)
        groove = [p for part in work.parts if part.look != "stone" for p in part.spots]
        self.assertGreater(max(p[2] for p in groove) - min(p[2] for p in groove), 0.25)
        self.assertIn("jagged grooves", " ".join(work.found["told"]))
        pieces, work = self.made("add a box called body, 1 x 1 x 1 m, stone", "add scratches to the body")
        self.assertIn("uneven", " ".join(work.found["told"]))

    def test_round_is_round_and_what_changes_nothing_is_said(self):
        """A "round oven" had the corners of the game's own"""
        radius = lambda work: [math.hypot(p[0], p[1]) for part in work.parts for p in part.spots if part.name == "body" and max(abs(p[0]), abs(p[1])) > 0.35]
        _, work = self.made("add a box called body, 1.4 x 1 x 1 m, bricks", "make the body round")
        self.assertGreater(min(radius(work)), 0.93 * max(radius(work)))
        self.assertGreater(dict(work.found["did"])["circle"], 0.05)
        _, work = self.made("add a cylinder called body, 1 m across, 1 m high, oak", "make the body round")
        self.assertIn("round already", " ".join(work.found["told"]))

    def test_a_figure_without_hands_holds_things_where_its_hands_are(self):
        """"In the right hand" was read as the right side of the picture, and the spear stood beside the statue"""
        if not begun.modelbox.game():
            self.skipTest("the game is not here")
        pieces, _ = self.made("add a box called figure, 0.5 x 0.3 x 1.9 m, stone", "add a box called arm, 0.1 x 0.1 x 0.7 m, stone at -0.35, 0, 0.8", "add a rod from -0.35,0,1.4 to -0.2,0,1.4, 8 cm thick, stone", "add a spear in the right hand")
        spear = pieces["spear"]
        self.assertLess(spear["high"][0], -0.2, "his right hand is on the left of the picture")
        self.assertTrue(spear["low"][2] < 0.9 < spear["high"][2])

    def test_what_is_flat_is_not_filled_a_second_time(self):
        """The black square on top of the chimney of the game's oven got a second face, and both flickered through each other"""
        if not begun.modelbox.game():
            self.skipTest("the game is not here")
        work = studio.Work({"title": "Round Oven", "begin": "plc_woodoven", "steps": []})
        work.read(["make everything round"])
        work.carve()
        spots = [tuple(sorted(tuple(round(v, 3) for v in part.spots[n]) for n in face)) for part in work.parts for face in part.faces]
        self.assertLess(len(spots) - len({*spots}), 3)
        work = studio.Work({"title": "Oak Chest", "begin": "plc_chest1", "steps": []})
        work.read(["cut a round hole 0.2 m across through the front of the body", "add two deep cracks to the lid"])  # each wall of it is a plane, and none of them may be left out
        work.carve()
        self.assertRegex(" ".join(work.found["told"]), "lid has [12] crack")

    def test_what_hangs_from_a_lantern_hangs_below_it(self):
        """The crystal stood half inside the lantern of the bent lamp post"""
        pieces, work = self.made("add a box called post, 0.1 x 0.1 x 2 m, iron", "add a box called arm, 0.1 x 0.8 x 0.1 m, iron at 0, -0.35, 1.9", "add a box called lantern, 0.3 x 0.3 x 0.4 m, iron at 0, -0.75, 1.7",
                                 "add a crystal hanging from the tip of everything, glowing yellow light")
        self.assertLess(pieces["crystal"]["high"][2], 1.75)
        self.assertLess(work.found["stuck"]["crystal"], 0.2)
        _, work = self.made("add a box called body, 1 x 1 x 1 m, oak", "add a ball called gem, 0.2 m across, gold at 0, 0, 0.4")
        self.assertIn("gem is mostly inside", " ".join(work.faults()))

    def test_one_cut_goes_through_all_pieces(self):
        pieces, _ = self.made("add a box called body, 1 x 1 x 1 m, oak", "add a box called neck on top of the body, 0.4 x 0.4 x 0.4 m, oak", "add a ball called ball on top of the neck, 0.5 m across, oak", "cut off the top 0.7 m of everything")
        self.assertEqual({p["name"]: round(p["high"][2], 1) for p in pieces.values()}, {"body": 1.0, "neck": 1.2})

    def test_what_stands_upright_tilts_on_its_foot(self):
        """The shafts of a wagon turned about their middle, and then half of them was in the ground"""
        pieces, _ = self.made("add a box called shaft, 0.1 x 0.1 x 2 m, oak at 0, 0, 0.5", "tilt the shaft 80 degrees to the front")
        self.assertAlmostEqual(pieces["shaft"]["low"][1], -2, delta=0.1)
        self.assertGreater(pieces["shaft"]["low"][2], 0.4)

    def test_additions_fit_what_they_are_put_on(self):
        wide = lambda piece: [round(b - a, 2) for a, b in zip(piece["low"], piece["high"])]
        pieces, work = self.made("add a box called body, 1 x 0.6 x 0.5 m, oak", "add four small feet at the bottom corners", "add a lid on top of the body, steel", "add an X lattice, 2 x 2 m, rusty iron on top of the lid", "add a ball on the front of the body")
        self.assertLess(max(wide(pieces["feet" if "feet" in pieces else "foot"])[2:]), 0.2)
        self.assertAlmostEqual(wide(pieces["lid"])[0], 1.02, delta=0.02)
        self.assertAlmostEqual(wide(pieces["lid"])[2], 0.12, delta=0.02)
        self.assertLess(wide(pieces["lattice"])[1], 0.62)
        self.assertIn("wider than the side it lies on", " ".join(work.found["told"]))
        _, work = self.made("add a box called body, 1 x 0.6 x 0.5 m, oak", "add a lattice, rusty iron")
        self.assertEqual(work.found["loose"], [])
        self.assertGreater(work.found["pieces"][1]["low"][2], 0.4)

    def test_feet_lift_what_stands_on_them(self):
        pieces, _ = self.made("add a box called body, 1 x 1 x 1 m, oak", "add four legs under the corners of the body, 0.1 x 0.1 x 0.2 m")
        self.assertAlmostEqual(pieces["leg"]["low"][2], 0, places=3)
        self.assertAlmostEqual(pieces["body"]["high"][2], 1.2, delta=0.01)

    def test_a_stump_touches_the_belly_and_a_larger_one_lifts_the_bird(self):
        """The tail of a raven hangs behind the stump. That reached up to the tip of the tail only, so there was air under the belly, and "the stump shall be larger" let it grow into the bird"""
        bird = ("add a box called body, 0.2 x 0.5 x 0.2 m, stone at 0, 0, 0.3", "add a box called tail, 0.2 x 0.1 x 0.4 m, stone at 0, 0.4, 0.1", "add a box called stump under everything, 0.4 x 0.4 x 0.4 m, oak")
        for more, high in (((), 0.4), (("make the stump 2 times larger",), 0.8), (("make the stump 0.5 times larger",), 0.2)):
            with self.subTest(more):
                low, top = zip(*(((p := pieces[name])["low"][2], p["high"][2]) for pieces in [self.made(*bird, *more)[0]] for name in ("body", "tail", "stump")))
                self.assertAlmostEqual(high, top[2] - low[2], delta=0.01)
                self.assertAlmostEqual(top[2], low[0], delta=0.02, msg="the body sits on the stump")
                self.assertAlmostEqual(0.2, low[0] - low[1], delta=0.01, msg="and the tail hangs behind it as before")

    def test_a_wheel_is_lost_with_its_iron_and_the_cart_leans(self):
        size = "0.1 x 1 x 1 m"
        pieces, work = self.made("add a box called body, 1.6 x 2 x 0.4 m, oak at 0, 0, 0.5", f"add a wheel called one, {size}, oak at -0.86, 0, 0", f"add a wheel called two, {size}, oak at 0.86, 0, 0")
        self.assertIn("two", pieces)
        work = studio.Work({"title": "x", "begin": "", "steps": []})
        work.read(["add a box called body, 1.6 x 2 x 0.4 m, oak at 0, 0, 0.5", "add a box called one, 0.1 x 1 x 1 m, oak at -0.86, 0, 0", "add a box called iron, 0.12 x 1.05 x 0.03 m, iron at -0.86, 0, 1.0", "add a box called two, 0.1 x 1 x 1 m, oak at 0.86, 0, 0",
                   "take off the left wheel"])
        work.carve()
        left = {p["name"]: p for p in work.found["pieces"]}
        self.assertEqual({"body", "two"}, {*left})
        self.assertAlmostEqual(0, min(p["low"][2] for p in left.values()), delta=0.01)
        self.assertGreater(left["body"]["high"][2] - left["body"]["low"][2], 0.6, "it leans")
        self.assertAlmostEqual(0, left["two"]["low"][2], delta=0.01, msg="and the other wheel stays on the ground")
        self.assertAlmostEqual(0, left["body"]["low"][2], delta=0.01, msg="where the wheel was the body lies on it")
        shafts = ["add a box called body, 1.6 x 3 x 0.4 m, oak at 0, 0, 0.5", "add a box called shaft, 0.6 x 2 x 0.06 m, oak at 0, -2.4, 0.5", "tilt the shaft 14 degrees to the front", "add a box called one, 0.1 x 1 x 1 m, oak at -0.86, 0.2, 0",
                  "add a box called two, 0.1 x 1 x 1 m, oak at 0.86, 0.2, 0", "take off the left wheel"]
        work = studio.Work({"title": "x", "begin": "", "steps": []})
        work.read(shafts)
        work.carve()
        left = {p["name"]: p["low"][2] for p in work.found["pieces"]}
        for name in ("body", "shaft", "two"):  # the shafts reach the ground first, and then the cart hung in the air behind them
            self.assertAlmostEqual(0, left[name], delta=0.012, msg=name)

    def test_armrests_corners_and_walls_are_found_on_the_shape(self):
        seat = ("add a box called body, 1 x 1 x 0.5 m, oak", "add a box called back, 1 x 0.1 x 1.6 m, oak at 0, 0.45, 0", "add a box called arm, 0.15 x 0.9 x 0.8 m, oak at -0.42, -0.05, 0", "add a box called arm2, 0.15 x 0.9 x 0.8 m, oak at 0.42, -0.05, 0")
        pieces, work = self.made(*seat, "add a ball called skull, 0.12 m across, gold on each armrest")
        self.assertAlmostEqual(0.8, pieces["skull"]["low"][2], delta=0.02)
        self.assertGreater(pieces["skull"]["high"][0] - pieces["skull"]["low"][0], 0.8, "one on each side")
        self.assertEqual([], work.found["loose"])
        with self.assertRaisesRegex(studio.NotDone, "no armrests"):
            self.made("add a cone called body, 1 m across, 1 m high, oak", "add a ball called skull, 0.12 m across, gold on each armrest")
        pieces, work = self.made("add a box called body, 1 x 0.6 x 1.8 m, oak", "add fittings in the corners of everything, brass")
        self.assertAlmostEqual(1.02, pieces["corners"]["high"][0] - pieces["corners"]["low"][0], delta=0.02)
        self.assertEqual([], work.faults())
        with self.assertRaisesRegex(studio.NotDone, "no corners"):
            self.made("add a ball called body, 1 m across, oak", "add fittings in the corners of everything, brass")
        pieces, _ = self.made("add a cylinder called body, 0.6 m across, 2 m high, stone", "put gold bands around everything")
        self.assertAlmostEqual(0.63, pieces["bands"]["high"][0] - pieces["bands"]["low"][0], delta=0.02)
        self.assertEqual(0, pieces["bands"]["open"])
        pieces, _ = self.made("add a box called body, 1 x 2 x 0.8 m, oak", "put iron plates on both sides of the body")
        self.assertLess(pieces["plates"]["high"][0] - pieces["plates"]["low"][0], 1.1)
        self.assertGreater(pieces["plates"]["high"][1] - pieces["plates"]["low"][1], 1.7)

    def test_a_roof_stands_over_a_well_and_candles_are_counted(self):
        pieces, work = self.made("add a cylinder called body, 2 m across, 1 m high, stone", "add a canopy called roof over everything, old oak", "add a bucket over the middle of the body, old oak")
        self.assertGreater(pieces["roof"]["high"][2], 1.3)
        self.assertAlmostEqual(0, pieces["roof"]["low"][2], delta=0.01)
        self.assertGreater(pieces["bucket"]["low"][2], 1.0)
        pieces, work = self.made("add a disc called body, 2 m across, 0.1 m high, iron", "add 6 candles in a circle on top of the body", "change the number of the candles to 8")
        self.assertIn("8 now instead of 6", " ".join(work.found["told"]))


if __name__ == "__main__":
    unittest.main()
