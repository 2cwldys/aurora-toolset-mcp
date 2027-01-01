"""Tests of the library doors: what a sentence says about a door, which door is meant, that each kind fits its doorway and gives way when it opens, and whole wishes in the small made-up game. There the
picture of a door is only one color, so it takes no time"""
import json
import math
import re
import sys
import unittest
import zlib
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import aurora_mcp  # noqa: E402
import demands  # noqa: E402
import disguises  # noqa: E402
import doorbox  # noqa: E402
import doorheard  # noqa: E402
import doorways  # noqa: E402
import doorwords  # noqa: E402
import gamepictures  # noqa: E402
import glb  # noqa: E402
import hakbox  # noqa: E402
import leaves  # noqa: E402
import making  # noqa: E402
import modeltext  # noqa: E402
import moves  # noqa: E402
import paintbox  # noqa: E402
import paper  # noqa: E402
import shapebox  # noqa: E402
import shelving  # noqa: E402
import test_levels  # noqa: E402
import test_smallgame  # noqa: E402
import ways  # noqa: E402
import trips  # noqa: E402
from module_check import load_gff, variables_of  # noqa: E402
from PIL import Image  # noqa: E402

LARGE = doorbox.Fit(3.0, 3.6, 2.2, 0.3, 0.1)  # an arch that doesn't stand in the middle


def one_color(name):
    """In place of a picture of the game, which GitHub hasn't got: its mean color, as our list of all pictures has it"""
    return Image.new("RGB", (64, 64), tuple(map(round, gamepictures.swatches()[name].color))) if name in gamepictures.swatches() else paintbox.gamepictures.read_picture(name.read_bytes(), name.name)


def setUpModule():
    unittest.enterModuleContext(mock.patch.object(paintbox, "opened", one_color))
    paintbox.made_of.cache_clear()
    unittest.addModuleCleanup(paintbox.made_of.cache_clear)


def by_mark(builder, name, *_, **__):
    """In place of the painter: the same faces, all in one color that is a mark of what they are made of"""
    mark = zlib.crc32(repr(sorted({repr((field.look.stuff.name if hasattr(field.look.stuff, "name") else field.look.stuff.kind, field.look.patterns)) for _, field, _ in builder.faces})).encode())
    material, objects = glb.Material(name, (1, 1, 1, 1), Image.new("RGBA", (16, 16), (mark & 255, mark >> 8 & 255, mark >> 16 & 255, 255)), False), {}
    for object_, _, rows in builder.faces:
        part = objects.setdefault(object_, glb.Part(material, [], [], [], [], object_))
        first = len(part.spots)
        part.spots += [tuple(p) for p, _, _ in rows]
        part.normals += [tuple(n) for _, n, _ in rows]
        part.laid += [(0.5, 0.5)] * len(rows)
        part.faces.append(tuple(range(first, first + len(rows))))
    return [*objects.values()]


def world():
    """The small game with a kind of item for keys, with traps, and with sounds for doors"""
    small = test_smallgame.with_lids()
    kinds = small.files["baseitems.2da"].decode().split("\r\n")[2:-1]
    row = kinds[1].split()[1:]
    keys = test_smallgame.table(kinds[0], *(line.split(maxsplit=1)[1] for line in kinds[1:]), *(" ".join([f"none{n}", *row[1:]]) for n in range(len(kinds) - 1, 65)), " ".join(["key", *row[1:]]))
    return small.with_files({"baseitems.2da": keys, **{name: data for name, data in test_levels.GAME.items() if name != "classes.2da"},
                             "placeableobjsnds.2da": test_smallgame.table("Label Opened", "none ****", "medium_wood a", "medium_metal b", "medium_stone c")})._replace(instead=((shapebox, "finished", by_mark),))


def read(text):
    return doorwords.read(text)


class Words(unittest.TestCase):
    def test_how_it_looks(self):
        for text, kind, way, many, main, trim in (
                ("a heavy oak door with iron bands", "planks", "turn", 0, "oak", "iron"), ("a round green door with a brass knob", "round", "turn", 0, "green wood", "brass"), ("a red velvet curtain", "curtain", "part", 0, "red velvet", ""),
                ("a black iron portcullis", "portcullis", "up", 0, "black iron", ""), ("a stone slab that sinks into the floor", "slab", "down", 0, "stone", ""), ("an iron door with rivets", "iron", "turn", 0, "iron", ""),
                ("a prison door", "bars", "turn", 0, "", ""), ("heavy oak doors", "planks", "turn", 2, "oak", ""), ("a double door of walnut with gold trim", "planks", "turn", 2, "walnut", "gold"), ("a shimmering blue veil of light", "veil", "fade", 0, "glowing blue light", ""),
                ("a giant spider web", "web", "fade", 0, "", ""), ("a thicket of thorny roots", "roots", "part", 0, "", ""), ("a rolling stone", "rolling", "roll", 0, "", ""), ("a secret door that looks like a bookcase", "hidden", "turn", 0, "", "")):
            plan = read(text).plan
            self.assertEqual((plan.kind, plan.way, plan.leaves), (kind, way, many), text)
            self.assertTrue(main in plan.main if main else True, (text, plan))
            self.assertTrue(trim in plan.trim if trim else True, (text, plan))
        self.assertEqual(read("a secret door that looks like a bookcase").plan.thing, "bookcase")
        for text, more in (("a walnut door with gold trim and stained glass", ("stained glass",)), ("a white door with blue glass", ("blue glass",)), ("an oak door with glass panes", ("glass",))):
            plan = read(text).plan
            self.assertEqual((plan.kind, plan.more), ("panels", more), text)
        self.assertIn("knocker", read("an oak door with a brass knocker").plan.more)
        self.assertEqual(read("an oak door with a sign that says 'The Rusty Anchor'").plan.says, "The Rusty Anchor")
        self.assertIn("runes", read("a stone slab with glowing blue runes").plan.patterns)

    def test_which_one_is_meant_and_that_it_keeps_its_look(self):
        for text, which in (("the door to the cellar is locked", ("to", "the cellar")), ("the front door is locked", ("side", "front")), ("the cellar door is locked", ("called", "cellar")), ("the door of the mill is locked", ("of", "the mill")),
                            ("the north gate is locked", ("side", "north")), ("the door between the hall and the crypt is locked", ("between", "the hall and the crypt")), ("the door at 24, 15.7 is locked", ("spot", "24, 15.7")),
                            ("lock the door to the vault", ("to", "the vault"))):
            wish = read(text)
            self.assertEqual((wish.which, wish.plan, wish.lock.locked), ((which,), None, True), text)
        self.assertTrue(read("all doors are locked").every)
        wish = read("make the door to the cellar an iron door")
        self.assertEqual((wish.which, wish.plan.kind), ((("to", "the cellar"),), "iron"))
        self.assertEqual(read("the wooden doors become iron doors").is_, "wooden")

    def test_the_lock_and_who_has_its_key(self):
        for text, key, who in (("the door is locked, and the innkeeper has the key", "key", "the innkeeper"), ("the guard has the brass key", "brass key", "the guard"), ("the door to the cellar has a brass key", "brass key", ""),
                               ("the door is locked, its key lies in the desk", "key", "the desk"), ("the key to the crypt door is in the desk", "key", "the desk"), ("give Tom the innkeeper the brass key to the cellar door", "brass key", "Tom the innkeeper"),
                               ("lock the door and give the guard the key", "key", "the guard"), ("an iron door, and the captain of the guard has its key", "key", "the captain of the guard"), ("the door needs the rusty key", "rusty key", "")):
            lock = read(text).lock
            self.assertEqual((lock.locked, lock.key, lock.who), (True, key, who), text)
        self.assertEqual(read("the door is locked, DC 30").lock.dc, 30)
        self.assertGreater(read("the door has a very hard lock").lock.dc, read("the door has a rusty lock").lock.dc)
        self.assertTrue(read("the door is locked, only the brass key opens it").lock.sure)
        self.assertIs(read("the door is unlocked").lock.locked, False)
        self.assertIsNone(read("a door with a barred window").lock.locked)

    def test_traps_and_what_it_says(self):
        self.assertEqual(read("the door is trapped with fire").trap, doorwords.Trap("fire", 0))
        self.assertEqual(read("the door has a deadly gas trap").trap, doorwords.Trap("gas", 14))
        self.assertEqual(read("the door is trapped for level 7").trap.level, 7)
        self.assertTrue(read("the door has no trap").disarmed)
        wish = read("the door says 'Go away!' when it is locked")
        self.assertEqual((wish.text, wish.lock.locked, wish.plan), ("Go away!", True, None))
        self.assertTrue(read("nobody can break the front door").firm)
        self.assertTrue(read("the front door stands open").open)

    def test_two_traps_are_one_trap_for_a_door(self):
        """ "With two traps" was left over, and the door had none"""
        for text in ("a locked iron door with two traps", "a locked iron door with several traps"):
            self.assertTrue(read(text).trap, text)
            self.assertFalse(read(text).lost if hasattr(read(text), "lost") else (), text)

    def test_the_wall_around_a_round_door_is_a_look_and_no_place(self):
        for text, which, around, wall in (("a round green door in a wall of white plaster, locked", (), "", "white plaster"), ("a rolling stone in a plaster wall", (), "", "plaster"), ("an oak door with a stone frame", (), "stone", ""),
                                          ("the door in the north wall is a round door with a stone frame", (("in", "the north wall"),), "stone", ""), ("an iron door in a brick wall", (), "brick", ""),
                                          ("a round door with an oak frame in a brick wall", (), "oak", "brick")):
            self.assertEqual((read(text).which, *read(text).plan[-3::2]), (which, around, wall), text)
        self.assertEqual(read("the door in a corner is locked").which, (("in", "a corner"),))

    def test_what_is_behind_it(self):
        for text, behind in (("the front door is an oak door that leads to a wine cellar with barrels and a rat", "a wine cellar with barrels and a rat"), ("the front door leads down to a cave, and it is locked", "a cave"),
                             ("the front door is locked, behind it is a small shop, and the innkeeper has the key", "a small shop"), ("the door that leads to the cellar is locked", "")):
            self.assertEqual(read(text).behind, behind, text)
        self.assertEqual(read("the front door is locked, behind it is a small shop, and the innkeeper has the key").lock.who, "the innkeeper")
        self.assertEqual(making.titled_place("a wine cellar with barrels"), "Wine Cellar")

    def test_what_was_not_understood_is_told(self):
        self.assertIn("banana", read("an oak door with a banana").unused)
        self.assertEqual(read("a heavy oak door with iron bands").unused, "")

    def test_how_many_doors(self):
        for text, many, leaves_ in (("two locked iron doors", 2, 0), ("the three iron doors are locked", 3, None), ("all three doors are locked", 3, None), ("heavy oak doors", 1, 2), ("a pair of iron doors", 1, 2), ("an iron door with two leaves", 1, 2),
                                    ("two double iron doors", 2, 2), ("the door between the two halls is locked", 1, None), ("a locked door with two traps", 1, None)):
            wish = read(text)
            self.assertEqual((wish.many, wish.plan and wish.plan.leaves, wish.unused), (many, leaves_, ""), text)

    def test_the_doors_of_several_rooms_are_all_meant(self):
        for text, every in (("the doors of the guest rooms are locked", True), ("the doors to the cells are iron doors", True), ("the doors to the great hall are locked", False), ("the door to the guest room is locked", False), ("two doors to the cells are locked", False),
                            ("barred doors", "inside"), ("with locked and barred doors", "inside"), ("the doors are locked", "inside"), ("heavy oak doors, locked", False), ("two barred doors", False), ("the barred door", False)):
            self.assertEqual(read(text).every, every, text)
        self.assertEqual(read("barred doors").plan.leaves, 0)

    def test_several_doors_in_one_sentence(self):
        self.assertEqual(doorwords.apart("the front door is a red curtain, and the door to the cellar is locked"), ["the front door is a red curtain", "the door to the cellar is locked"])
        self.assertEqual(len(doorwords.apart("The front door is round. The cellar door is locked. The innkeeper has its key.")), 2)
        self.assertEqual(len(doorwords.apart("the front door says 'the back door is open', and it is locked")), 1)


class Leaves(unittest.TestCase):
    """Every kind in a usual doorway, and in a large arch that doesn't stand in the middle"""
    @classmethod
    def setUpClass(cls):
        cls.enterClassContext(mock.patch.object(shapebox, "finished", by_mark))

    def each(self):
        for kind, about in leaves.KINDS.items():
            for size in (doorbox.Fit(), LARGE):
                for way in about.ways:
                    yield kind, about, size, way, leaves.Plan(kind, way, 2 if size is LARGE and not about.whole else 1, about.main, about.trim, thing="bookcase" if kind == "hidden" else "")

    def test_each_fits_its_doorway_and_gives_way(self):
        for kind, about, size, way, plan in self.each():
            with self.subTest(kind=kind, way=way, wide=size.wide):
                parts, wings = leaves.built(plan, size, "zz_door", 3)
                spots = [p for part in parts for p in part.spots]
                self.assertLess(max(abs(p[0]) for p in spots), size.wide / 2 + 0.3)
                self.assertLess(max(p[2] for p in spots), size.high + 0.25)
                self.assertGreater(max(p[2] for p in spots), 0.6 * size.high)
                self.assertGreater(max(p[0] for p in spots) - min(p[0] for p in spots), 0.8 * size.wide)
                self.assertTrue(wings)
                gone = [wing for wing in wings if not wing.seen]
                bones = doorbox.boned("zz_door", wings)
                for part in parts:
                    part.links = [{(wing.name if (wing := doorbox.wing_of(part.name, wings)) else "zz_door_all"): 1.0}] * len(part.spots)
                opened = moves.posed([part for part in parts if not doorbox.wing_of(part.name, gone)], bones, doorbox.states(wings, bones, size.high)["opened1"][0], 0.0)
                inside = [p for part in opened for p in part.spots if abs(p[0]) < 0.25 * size.wide and abs(p[1]) < 0.3 and 0.35 < p[2] < 1.5]
                self.assertFalse(inside, "somebody would walk into it")

    def test_a_secret_door_is_one_from_wherever_somebody_comes(self):
        parts, _ = leaves.built(leaves.Plan("hidden", "turn", thing="bookcase"), doorbox.Fit(), "secret")
        far = [y for part in parts for _, y, _ in part.spots if abs(y) > 0.1]
        self.assertAlmostEqual(max(far), -min(far), 2)
        self.assertAlmostEqual(sum(y > 0 for y in far) / len(far), 0.5, 1)

    def test_what_hides_a_door_is_as_large_as_its_doorway(self):
        """A fireplace and a painting are no things of their own, and both sides of the door show them"""
        for words, thing in (("a secret door that looks like a fireplace", "fireplace"), ("a hidden door behind the chimney", "fireplace"), ("a secret door behind a portrait", "painting"), ("a secret door that looks like a bookshelf", "bookcase"), ("a secret door", "bookcase")):
            self.assertEqual(doorwords.read(f"the front door is {words}").plan.thing, thing, words)
        for thing in disguises.OWN:
            size = doorbox.Fit()
            spots = [spot for part in leaves.built(leaves.Plan("hidden", "turn", thing=thing), size, "secret")[0] for spot in part.spots]
            for axis, most in ((0, size.wide), (2, size.high)):
                self.assertAlmostEqual(max(p[axis] for p in spots) - min(p[axis] for p in spots), most, delta=0.12 * most, msg=(thing, axis))
            self.assertLess(min(p[1] for p in spots) * max(p[1] for p in spots), -0.004, thing)

    def test_what_a_wall_is_of_says_how_it_is_laid(self):
        look = shapebox.Look(paintbox.stuff("oak"))
        for words, laid in (("stone", ("blocks",)), ("old red bricks", ("bricks",)), ("dark oak", ("planks",)), ("white plaster", ()), ("rough rock", ())):
            self.assertEqual(leaves.masonry(shapebox.Builder(look, look, 1), words).patterns, laid, words)

    def test_a_sign_hangs_over_a_round_door_if_there_is_room(self):
        plan = leaves.Plan("round", "turn", 1, "green wood", "brass", says="Greenhill Inn")
        for size, over in ((doorbox.Fit(), True), (doorbox.Fit(2.0, 2.05, 2.05), False)):
            with mock.patch.object(leaves, "sign", side_effect=lambda b, *a: names.append((b.name, a[3]))):
                names = []
                leaves.shaped.__wrapped__(plan, size, "zz_sign", 1)
            (name, low), = names
            self.assertEqual((name, low > min(size.wide, size.high) - 0.2), ("wall" if over else "leaf", over), size)

    def test_the_wall_goes_on_around_a_door(self):
        """A round door stood in a white sheet, on a house of dark stone"""
        for name, color, words in (("tcn01_stone05", None, "game:tcn01_stone05 at 0.10 over 4.00"), ("tcn01_stone05", (20, 30, 40), "plaster #141e28"), ("tcn01_wood05", (20, 30, 40), "wood #141e28"), ("my_own_wall", (20, 30, 40), "plaster #141e28")):
            page = Image.new("RGB", (8, 8), color or tuple(map(round, gamepictures.swatches()[name].color)))
            work = mock.Mock(**{"drv.check.files.return_value": {"keep.are": b""}, "tileset.return_value": mock.Mock(models={7: "keep_7"})})
            with (mock.patch.object(doorways.tilesense, "tiles_of", return_value=([(0, 0, 7, 1, 0.0)], 1, 1)), mock.patch.object(gamepictures, "opened", return_value=page),
                  mock.patch.object(doorways, "beside", return_value=[("black", (0, 0), 1, 0)] * 9 + [("a_door01", (0, 0), 1, 0)] * 9 + [(name, (0.2, 0.1 + high / 4), high, 0.25) for high in (0.6, 0.9, 1.2, 1.5, 1.8)]) as beside):
                self.assertEqual(doorways.wall_beside(work, "keep", doorways.Spot(5, 0, 0, 0, 0, None), 2), words)
            self.assertEqual(beside.call_args[0][:6], ("keep_7", -5, 0, 0, 270, 2))  # the tile is turned, and its doorway with it
        for more, words in ((6, "game:tdc01_wallstn"), (0, "plaster #5e4738")):  # the front of a temple: no second one around the door, but what else there is
            with (mock.patch.object(doorways.tilesense, "tiles_of", return_value=([(0, 0, 7, 0, 0.0)], 1, 1)), mock.patch.object(gamepictures, "opened", return_value=Image.new("RGB", (8, 8), "#5e4738")),
                  mock.patch.object(doorways, "beside", return_value=[("tdc01_statue02", (0, 0), 1, 0)] * 20 + [("tdc01_wallstn", (0, 0), 1, 0)] * more)):
                self.assertEqual(doorways.wall_beside(work, "keep", doorways.Spot(5, 0, 0, 0, 0, None), 2), words)
        self.assertEqual(doorways.laid_there([((0, 0.5), 1, 0.25), ((0, 0.5), 2, -0.3), ((0, 0.1), 2, 0.7)], 1), "")  # laid in all ways

    def test_the_foot_of_a_wall_stays_at_its_foot(self):
        """The dark foot of a plaster wall hung over the door like a beam"""
        page = Image.new("RGB", (8, 8), "white")
        page.paste("black", (0, 6, 8, 8))
        with mock.patch.object(leaves.paintbox, "opened", return_value=page):
            for words, dark in (("game:my_wall at 0.00 over 2.0", (175, 375)), ("game:my_wall at 0.50 over 2.0", (75, 275))):
                look = leaves.paintbox.laid(leaves.paintbox.made_of(words), (200, 400), 100, "v", 3).convert("L")  # 2 x 4 m: twice the picture
                self.assertEqual([y for y in (75, 175, 275, 375) if look.getpixel((50, y)) < 90], list(dark))

    def test_a_door_is_shaped_once_for_all_that_shows_it(self):
        plan = leaves.Plan("planks", "turn", 1, "oak", "iron")
        with mock.patch.object(leaves.shapebox, "finished", side_effect=by_mark) as finished:
            one, _ = leaves.built(plan, doorbox.Fit(), "zz_once", 5)
            two, _ = leaves.built(plan, doorbox.Fit(), "zz_once", 5)
        self.assertEqual(finished.call_count, 1)
        self.assertIsNot(one[0], two[0])  # whoever makes a door of it writes into it


class Whole(unittest.TestCase):
    """Doors in an area, as a user has them"""
    def setUp(self):
        self.M = self.enterContext(paper.opened(world(), looks_first=True))

    def ask(self, tool, **values):
        return "\n".join(map(str, self.M.call(tool, **values)))

    def keep(self, rooms="a kitchen and a crypt", more=()):
        self.ask("new_area", name="Old Keep", tileset="tkeep", width=6, height=6, rooms=rooms)
        self.ask("make_it", number=1, user_said="yes")

    def door(self):
        return load_gff(self.M.files()["oldkeep.git"])[0]["Door List"][0]

    def scene(self, start):
        return json.loads(max((aurora_mcp.page.folder / "scenes").glob(f"{start}-*.json"), key=lambda path: path.stat().st_mtime_ns).read_text("utf-8"))

    def test_a_door_is_shown_then_hung_and_somebody_has_its_key(self):
        self.keep()
        self.ask("make_person", who="a fat innkeeper", area="Old Keep")
        text = self.ask("make_door", what="the front door becomes a round green door with a brass knob, locked, DC 25, and the innkeeper has the brass key", area="Old Keep")
        self.assertIn("SHOWN ONLY", text)
        self.assertIn("a round door in a wall, green wood and brass, with knob", text)
        self.assertIn("Locked, difficulty 25", text)
        self.assertIn("opens it, and Innkeeper has it", text)
        scene = self.scene("oldkeep")
        self.assertEqual((scene["title"], scene["facts"][0][0]), ("Round Green Door in Old Keep", "How it opens"))
        self.assertEqual(int(self.door().get("GenericType_New", 0)), 0)  # nothing was made yet
        self.ask("make_it", number=2, user_said="yes")
        door, files = self.door(), self.M.files()
        self.assertEqual((int(door["Appearance"]), int(door["GenericType_New"]), int(door["Locked"]), int(door["OpenLockDC"]), str(door["KeyName"])), (0, 1, 1, 25, "key_brass"))
        self.assertIn('new_area(name="...", inside_of="Old Keep > ', text)  # it leads nowhere yet, and somebody can open it now
        self.assertFalse(variables_of(door))  # it is no longer barred because it leads nowhere
        self.assertEqual(int(load_gff(files["key_brass.uti"])[0]["BaseItem"]), doorways.KEY)
        keeper = next(one for one in load_gff(files["oldkeep.git"])[0]["Creature List"] if "innkeeper" in str(one["TemplateResRef"]))
        self.assertIn("key_brass", [str(it.get("InventoryRes") or it.get("TemplateResRef")) for it in keeper["ItemList"]])
        self.assertIn(f"{door['TemplateResRef']}.mdl", hakbox.all_names("my_things"))

    def test_only_what_was_said_changes(self):
        self.keep()
        self.ask("make_door", what="the front door is an oak door", area="Old Keep")
        self.ask("make_it", number=2, user_said="yes")
        before = self.door()
        self.ask("make_door", what="the front door is trapped with spikes, it says 'Go away!' when it is locked, and nobody can break it", area="Old Keep")
        now = self.door()
        self.assertEqual((int(now["GenericType_New"]), str(now["Tag"]), str(now["LocName"])), (int(before["GenericType_New"]), str(before["Tag"]), str(before["LocName"])))
        self.assertEqual((int(now["TrapFlag"]), int(now["Plot"]), str(now["OnFailToOpen"]), variables_of(now)["AU_TEXT"]), (1, 1, "au_barred", "Go away!"))
        self.assertIn("au_barred.ncs", self.M.files())
        self.ask("make_door", what="the front door has no trap and is unlocked", area="Old Keep")
        now = self.door()
        self.assertEqual((int(now["TrapFlag"]), int(now["Locked"])), (0, 0))

    def test_words_for_a_new_area(self):
        """The planner of rooms leaves the sentence whole, and the library hangs the door"""
        text = self.ask("new_area", name="Old Keep", tileset="tkeep", width=6, height=6, rooms="a kitchen and a crypt. The front door is a round green door with a brass knob, locked")
        self.assertIn("Library doors took 'The front door is a round green door with a brass knob, locked', with make_door", text)
        self.assertNotIn("LEFT OVER", text)
        self.ask("make_it", number=1, user_said="yes")
        self.assertEqual((int(self.door()["GenericType_New"]), int(self.door()["Locked"])), (1, 1))

    def test_without_an_area_only_its_look_is_made(self):
        text = self.ask("make_door", what="Old Gate: an oak door with iron bands, locked")
        self.assertIn("'Old Gate'", text)
        self.assertIn("It hangs nowhere yet", text)
        self.assertIn("Not set yet, for that belongs to a door that hangs: lock", text)
        self.ask("make_it", number=1, user_said="yes")
        self.assertIn("'Old Gate', blueprint old_gate: a door of bars", self.ask("make_door", what="Old Gate: a door of iron bars"))
        self.ask("make_it", number=2, user_said="yes")
        self.assertEqual(len([row for row in making.bench.table_for("my_things", "genericdoors").rows if "Old Gate" in str(row[0])]), 1)
        with self.assertRaisesRegex(aurora_mcp.ToolError, "In which area"):
            self.ask("make_door", what="the front door is locked")

    def test_who_names_no_door_of_the_area_hears_which_there_are(self):
        self.keep()
        with self.assertRaisesRegex(aurora_mcp.ToolError, r"known as to 'the moon'. There are: Door at \([\d.]+, [\d.]+\) of the exit"):
            self.ask("make_door", what="the door to the moon is locked", area="Old Keep")
        self.assertIn("NOBODY HAS IT: 'the dragon' is not there", self.ask("make_door", what="the front door is locked, and the dragon has the key", area="Old Keep"))

    def test_free_doorways_and_doors_between_rooms(self):
        """The small game has no doorway inside, so one is put between two rooms here"""
        self.keep()
        work = making.bench.jobs()
        rooms = work.rooms_in("oldkeep")
        (a, b), (one, other) = next(((n, m), (p, q)) for n, (tiles, _) in rooms.items() for p in tiles for m, (others, _) in rooms.items() if m != n for q in others if math.dist(p, q) == 2)
        middle = ((one[0] + other[0]) / 2 + 0.5) * 10, ((one[1] + other[1]) / 2 + 0.5) * 10
        slot = {"x": middle[0], "y": middle[1], "z": 0.0, "facing": 0 if one[0] == other[0] else 90, "type": 0, "tile": other, "door": None}
        real = doorways.door_slots
        with mock.patch.object(doorways, "door_slots", lambda *given: [*real(*given), slot]), mock.patch.object(doorways, "sides", lambda spot: {one, other} if (spot.x, spot.y) == middle else set()):
            every = doorways.spots(work, "oldkeep")
            self.assertEqual(len(every), 2)
            self.assertEqual(len(every[-1].rooms), 2)
            self.assertIn("a doorway without a door", doorways.told(work, every[-1]))
            wish = read(f"the door between room {a} and room {b} is a red curtain")
            self.assertEqual([(spot.x, spot.y) for spot in doorways.which(work, "oldkeep", wish)[0]], [middle])
            text = self.ask("make_door", what=f"the door at {middle[0]:g}, {middle[1]:g} is a red curtain", area="Old Keep")
            self.ask("make_it", number=2, user_said="yes")
        self.assertIn("a curtain, red cloth", text)
        self.assertEqual(len(load_gff(self.M.files()["oldkeep.git"])[0]["Door List"]), 2)

    def test_two_doors_are_two(self):
        """ "Two locked iron doors" was one doorway with two leaves, and the wish counted as met"""
        self.keep()
        work = making.bench.jobs()
        rooms = work.rooms_in("oldkeep")
        at = [[(sum(v) / len(tiles) + 0.5) * 10 for v in zip(*tiles)] for tiles, _ in rooms.values() if len(tiles) > 1][:2]
        self.assertEqual(len(at), 2)
        slots = [{"x": x, "y": y, "z": 0.0, "facing": 0, "type": 0, "tile": (int(x // 10), int(y // 10)), "door": None} for x, y in at]
        real, sides = doorways.door_slots, doorways.sides
        with mock.patch.object(doorways, "door_slots", lambda *given: [*real(*given), *slots]), mock.patch.object(doorways, "sides", lambda spot: set() if [spot.x, spot.y] in at else sides(spot)):
            which = lambda words: doorways.which(work, "oldkeep", read(words))
            for words in ("two locked iron doors", "two oak doors with iron bands"):
                self.assertEqual(len({(spot.x, spot.y) for spot in which(words)[0]}), 2, words)
            some, said = which("five iron doors")
            self.assertEqual(len(some), 3)
            self.assertIn("ONLY 3 OF 5", said[-1])
            self.assertEqual(len(which("an iron door")[0]), 1)
            hung = [one for one in doorways.spots(work, "oldkeep") if one.door]
            self.assertEqual(len(which("the doors are locked")[0]), len([one for one in hung if not one.leads]) or len(hung))
            self.assertEqual(len(which("all doors are locked")[0]), len(hung))
            text = self.ask("make_door", what="two iron doors, locked", area="Old Keep")
            self.ask("make_it", number=2, user_said="yes")
        self.assertEqual(text.count("Locked, difficulty"), 2, text)
        self.assertEqual(sum(int(door["Locked"]) for door in load_gff(self.M.files()["oldkeep.git"])[0]["Door List"]), 2)
        self.assertEqual([one.state for one in demands.checked([one for many in ("two", "three") for one in demands.heard(f"a keep with {many} locked iron doors") if one.how.startswith("make_door")], self.M.files(), ("oldkeep",))], [demands.THERE, demands.MISSING])

    def test_a_door_is_told_by_the_name_that_the_room_has(self):
        """The piece of a storeroom is called "Kitchen Room", and its door was one between "room 3 (kitchen room)" and the tavern"""
        self.keep()
        work = making.bench.jobs()
        rooms = work.rooms_in("oldkeep")
        rooms.names = {n: "guest room" for n in [*rooms][:-1]} | {[*rooms][-1]: "storeroom"}
        with mock.patch.object(type(work), "rooms_in", lambda *_: rooms), mock.patch.object(doorways, "sides", lambda spot: {min(tiles) for tiles, _ in rooms.values()}):
            told = doorways.spots(work, "oldkeep")[0].rooms
        self.assertIn("the storeroom", told)
        self.assertTrue(len(rooms) < 3 or any(re.fullmatch(r"room \d+ \(guest room\)", one) for one in told), told)

    def test_of_several_doors_the_first_one_on_foot_is_meant(self):
        """In a straight line another one may be nearer. While a place is only shown and isn't the first of its module, nobody knows yet where players come in: then it counts from its way out"""
        self.keep()
        work = making.bench.jobs()
        rooms = work.rooms_in("oldkeep")
        middle = lambda tiles: [(sum(v) / len(tiles) + 0.5) * 10 for v in zip(*tiles)]
        those = [doorways.Spot(*middle(tiles), 0.0, 0.0, 0, None) for _, (tiles, kind) in sorted(rooms.items(), reverse=True) if len(tiles) > 1]
        self.assertGreater(len(those), 1)
        self.assertEqual(doorways.front(work, "oldkeep", those), those[-1:])
        with mock.patch.object(type(work), "ways", lambda work, area: ways.Ways(work.ground(area), [])):
            self.assertTrue(work.ways("oldkeep").guessed)
            self.assertEqual(doorways.front(work, "oldkeep", those), those[-1:])

    def test_the_door_that_shall_be_locked_is_the_deepest_one(self):
        """ "A locked iron door" was the one by which players come in, and nobody came in any more"""
        self.keep()
        work = making.bench.jobs()
        rooms = work.rooms_in("oldkeep")
        middle = lambda tiles: [(sum(v) / len(tiles) + 0.5) * 10 for v in zip(*tiles)]
        those = [doorways.Spot(*middle(tiles), 0.0, 0.0, 0, None) for _, (tiles, _) in sorted(rooms.items()) if len(tiles) > 1]
        self.assertNotEqual(doorways.deepest(work, "oldkeep", those), doorways.front(work, "oldkeep", those))

    def test_a_secret_door_hangs_in_the_wall_of_the_room_before_it(self):
        """A bookcase at the far end of a corridor hid nothing: in the library itself was a door like any other. Here: a library, a corridor of two tiles, and a vault"""
        rooms = {1: ({(0, 0), (1, 0)}, "floor"), 2: ({(4, 0), (5, 0)}, "floor")}
        work = mock.Mock(rooms_in=lambda area: rooms, tileset=lambda area: mock.Mock(interior=True))
        spot = lambda x, **more: doorways.Spot(x, 5.0, 0.0, 90.0, 0, {"Locked": 0}, **more)
        near, far, out = spot(20.0), spot(40.0), spot(0.0, leads="Village")
        with mock.patch.object(doorways, "spots", lambda *given: [out, near, far]), mock.patch.object(doorways, "sides", lambda one: {(int(one.x // 10) - 1, 0), (int(one.x // 10), 0)}):
            self.assertEqual(doorways.from_before(work, "keep", [far]), [near])
            self.assertEqual(doorways.from_before(work, "keep", [near]), [far])  # from the other side it is the same
            self.assertEqual(doorways.from_before(work, "keep", [out]), [out])
            near.door["Locked"] = 1
            self.assertEqual(doorways.from_before(work, "keep", [far]), [far])  # that one is a door of its own already

    def test_a_door_is_no_thing_that_stands_somewhere(self):
        with self.assertRaisesRegex(aurora_mcp.ToolError, r'make_door\(what="an oak door with iron bands"'):
            self.ask("make_thing", what="an oak door with iron bands")
        self.assertFalse(making.claims("", "a cabinet with a red door", {}))


class Heard(unittest.TestCase):
    def test_what_a_wish_says_of_doors(self):
        for wish, words in (("a tavern with an oak door with iron bands and a brass knocker, locked, and the innkeeper has the key. A bard plays.", ["an oak door with iron bands and a brass knocker, locked, and the innkeeper has the key"]),
                            ("two guards stand at the door, and a cat sleeps", []), ("a hall with three doors and a long table", []), ("a doorman in blue at the gate", []), ("a prison with barred doors and a jailer who has the key", ["barred doors"]),
                            ("a crypt behind a stone slab door with glowing runes, and four skeletons", ["a stone slab door with glowing runes"]), ("the front door of the inn is locked, a fat innkeeper stands behind the bar", ["the front door of the inn is locked"]),
                            ("make the door to the cellar an iron door, and let Tom the guard carry its key", ["the door to the cellar an iron door, and let Tom the guard carry its key"])):
            self.assertEqual([one.words for one in demands.heard(wish) if one.how.startswith("make_door")], words, wish)

    def test_what_lies_behind_it_and_how_many_traps(self):
        """The door was hung where one comes in, and of its two traps one was never made: a door holds only one"""
        how = lambda wish: [one.how for one in demands.heard(wish) if one.how.startswith("make_door")]
        for wish in ("The treasury lies behind a locked iron door with two traps.", "Behind a locked iron door with two traps lies the treasury."):
            self.assertEqual(how(wish), ['make_door(what="a locked iron door with a trap to the treasury", area="AREA"), then grade(area="AREA", what="a trap on the way to the treasury, for level 3")'], wish)
        self.assertEqual(how("A crypt for level 7. The hoard is behind a locked iron door with three fire traps."), ['make_door(what="a locked iron door with a fire trap to the hoard", area="AREA"), then grade(area="AREA", what="2 fire traps on the way to the hoard, for level 7")'])
        self.assertEqual(how("A hall with two locked iron doors with three traps."), ['make_door(what="two locked iron doors with a trap", area="AREA"), then grade(area="AREA", what="a trap on the way to the last room, for level 3")'])  # each has one
        self.assertEqual(how("A hall with a locked iron door."), ['make_door(what="a locked iron door", area="AREA")'])

    def test_who_stands_at_a_gate_is_no_part_of_it(self):
        """"A palace gate with two guards" was a door with guards for a pattern, and nobody made them"""
        for wish, gate, other in (("A prison gate with an orc.", "A prison gate", "an orc"), ("An iron gate with two torches.", "An iron gate", "two torches")):
            ways = {one.words: one.how for one in demands.heard(wish)}
            self.assertEqual(ways[gate], f'make_door(what="{gate}", area="AREA")', wish)
            self.assertIn(other, ways)
        self.assertEqual({one.words: one.how for one in demands.heard("A palace gate with two guards.")}["A palace gate"], 'new_area(name="Palace Gate", rooms="a palace gate")')  # it has a wall on both sides
        self.assertIn("An iron door with two bolts", [one.words for one in demands.heard("An iron door with two bolts.")])

    def test_a_secret_door_has_its_room_behind_it(self):
        """"A secret door behind the bookcase leads to a hidden vault" was a bookcase, a door like any other and a cellar"""
        secret = "is a secret door that looks like a"
        for wish, rooms, door in (
                ("A library. A secret door behind the bookcase leads to a hidden vault.", "a library, a hidden vault behind it", f"the door to the hidden vault {secret} bookcase"),
                ("A tavern with a hidden door behind the fireplace that leads to a smugglers' den.", "a tavern, a hidden smugglers' den behind it", f"the door to the hidden smugglers' den {secret} fireplace"),
                ("The old library. A hidden room behind the bookcase.", "an old library, a hidden room behind it", f"the door to the hidden room {secret} bookcase"),
                ("Two halls. A secret passage leads to a hidden vault.", "two halls, a hidden vault behind it", f"the door to the hidden vault {secret} bookcase"),
                ("A temple. The tapestry hides a passage to a secret chapel.", "a temple, a secret chapel behind it", "the door to the secret chapel is a secret red curtain"),
                ("A mansion with a study. A painting hides a secret door to a treasury.", "a mansion, a study, a hidden treasury behind it", f"the door to the hidden treasury {secret} painting")):
            hows = [one.how for one in demands.heard(wish)]
            self.assertIn(f'rooms="{rooms}"', hows[0], wish)
            self.assertIn(f'make_door(what="{door}", area="AREA")', hows, wish)
            self.assertFalse([how for how in hows if "stairs down" in how], wish)
        self.assertNotIn("behind it", " ".join(one.how for one in demands.heard("A cave. A secret passage leads to a hidden vault.")))  # it has no doorways

    def test_what_is_said_of_the_secret_room_is_in_it(self):
        for wish, words, how in (("An old manor. Behind the fireplace is a secret room with a chest.", "a chest", 'where="the secret room"'), ("A temple. The tapestry hides a passage to a secret chapel, where a priest prays.", "a priest", 'who="a priest prays in the secret chapel"'),
                                 ("A house. A secret passage leads to a hidden vault. Two guards watch it.", "Two guards", 'who="Two guards keep watch in the hidden vault"'),
                                 ("A house. A secret passage leads to a hidden vault. An old knight guards it. In the kitchen a cook stirs a pot.", "An old knight", 'who="An old knight keeps watch in the hidden vault"'),
                                 ("A house. A secret passage leads to a hidden vault. Two guards watch it. In the kitchen a cook stirs a pot.", "a cook", "in the kitchen"),
                                 ("A house. A hidden door leads to a treasury, and a ghost haunts it.", "a ghost", "in the hidden treasury")):
            self.assertIn(how, {one.words: one.how for one in demands.heard(wish)}[words], wish)

    def test_whether_it_hangs_there(self):
        with paper.opened(world()) as module:
            module.call("new_area", name="Old Keep", tileset="tkeep", width=6, height=6, rooms="a kitchen and a crypt")
            state = lambda words: demands.checked([one for one in demands.heard(f"a keep with {words}") if one.how.startswith("make_door")], module.files(), ("oldkeep",))[0]
            self.assertEqual(state("a round green door").state, demands.MISSING)
            module.call("make_door", what="the front door is a round green door", area="Old Keep")
            self.assertEqual(state("a round green door").state, demands.THERE)
            self.assertEqual(state("a round green door, trapped with fire").why, "it has no trap")


class Library(unittest.TestCase):
    def test_nothing_is_missing(self):
        self.assertEqual(shelving.check("doors"), [])

    def test_fast_mode_makes_no_trip_too_many(self):
        """Counted with the kept results of this library, once docs/SPEED.md has them: trips.py write"""
        self.assertEqual(trips.too_many("doors"), [])


if __name__ == "__main__":
    unittest.main()
