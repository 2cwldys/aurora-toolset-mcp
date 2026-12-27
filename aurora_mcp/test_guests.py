"""Blueprints that only wait in a hak until it is in a module (guests.py): a tower, a sword and a vest from Blender, made before that. On paper, in a small made-up game (test_smallgame.py)"""
import contextlib
import functools
import os
import re
import shutil
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import find_game  # noqa: F401  must come before nwn.environ is used
from mcp.server.mcpserver.exceptions import ToolError
from nwn import gff
from nwn.types import FileMagic

import aurora_mcp
import glb
import guests
import hakbox
import modelbox
import paper
import store
import test_smallgame
import trips
import whole
from hakfile import Hak
from module_check import load_gff, packed

FIRE = gff.Struct(0, PropertyName=gff.Word(16), Subtype=gff.Word(10), CostTable=gff.Byte(4), CostValue=gff.Word(6), Param1=gff.Byte(255), Param1Value=gff.Byte(0), ChanceAppear=gff.Byte(100))
GOODS = gff.List([gff.Struct(0, InventoryRes=gff.ResRef("my_sword"), Repos_PosX=gff.Word(0), Repos_Posy=gff.Word(0))])
TOOLS = {"my_tower": ("make_placeable", {"model": "tower.glb"}), "my_sword": ("make_item", {"model": "tower.glb", "base": "longsword"}), "my_vest": ("make_armor", {"model": "vest.glb"})}


@functools.cache
def world():
    """The small game, and beside it the model of a vest"""
    small = test_smallgame.world()
    corners = [(x, y, z + 1.3) for face in test_smallgame.box(0.5, 0.3, 0.5) for x, y, z in face]
    faces = [(n, n + 1, n + 2) for n in range(0, len(corners), 3)]
    with tempfile.TemporaryDirectory() as folder:
        glb.write(path := Path(folder) / "vest.glb", [glb.Part(glb.Material("wool", (0.3, 0.4, 0.5, 1), None, False), corners, modelbox.normals_of(corners, faces), [(x, z) for x, y, z in corners], faces, "chest")])
        return small._replace(beside={**small.beside, "workspace/vest.glb": path.read_bytes()})


def hall(module):
    module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")
    module.yes()


def make(module, code="my_tower", name="Small Tower", **more):
    tool, how = TOOLS[code]
    return str(module.call(tool, hak="my_things", code=code, name=name, **{**how, **more})[0])


def add(module):
    return str(module.call("add_haks", haks=["my_things"], on_top=True)[0])


def in_hak():
    return {name: data for name, data in Hak(hakbox.hak_path("my_things")).items() if guests.BLUEPRINT.fullmatch(name)}


def in_module():
    return {name: data for name, data in aurora_mcp.own_files().items() if guests.BLUEPRINT.fullmatch(name) and name.startswith("my_")}


def in_the_game(name):
    """What the game takes: it looks into the haks before it looks into the module"""
    return next((data[name] for hak in aurora_mcp.module_haks() if name in (data := Hak(hakbox.hak_path(hak)))), aurora_mcp.own_files().get(name))


def named(data):
    fields = load_gff(data)[0]
    return next(iter((fields.get("LocName") or fields["LocalizedName"]).entries.values()))


@contextlib.contextmanager
def nobody_opened_one():
    """Meanwhile no module is open"""
    before, aurora_mcp.session = aurora_mcp.session, None
    try:
        yield
    finally:
        aurora_mcp.session = before


class Guests(unittest.TestCase):
    def setUp(self):
        held = lambda path: path.stem not in map(str.lower, aurora_mcp.module_haks())  # as if the game had them open: on paper nobody has
        self.enterContext(mock.patch.object(guests, "free", held))

    def close(self):
        """What close_toolset and open_module do while it doesn't run"""
        with nobody_opened_one():
            guests.let_go()

    def test_fast_and_with_no_module_open_it_answers_too(self):
        """The hak was written, and then the tool failed over its own answer: can only concatenate str"""
        with paper.opened(world()) as module:
            module.call("fast_mode", on=True)
            with mock.patch.object(aurora_mcp, "session", None):
                self.assertRegex(make(module), r"^Made .*my_things\.hak")
                self.assertRegex(make(module, "my_sword", "Tower Sword"), r"^Changed .*my_things\.hak")

    def test_it_comes_to_the_same_at_once_and_after_a_yes(self):
        found = []
        for first in (False, True):
            with paper.opened(world(), looks_first=first) as module:
                hall(module)
                said = make(module) + make(module, "my_sword", "Tower Sword")
                if first:
                    module.yes()
                else:
                    self.assertIn("add_haks(['my_things']). With on_top=True it wins over the haks the module has. Its new blueprints go into the module itself then.", said)
                    self.assertEqual(([*in_hak()], [*in_module()]), (["my_sword.uti", "my_tower.utp"], []))
                    self.assertEqual(add(module), "Added and saved: my_things. In the module itself now, where they can be changed: my_sword, my_tower")
                found.append((in_module(), {**Hak(hakbox.hak_path("my_things"))}, aurora_mcp.module_haks(), aurora_mcp.own_files()["itempalcus.itp"]))
                self.assertEqual(add(module), "The module uses them already")
        self.assertEqual(found[0], found[1])
        self.assertEqual(sorted(found[0][0]), ["my_sword.uti", "my_tower.utp"])
        self.assertFalse(set(found[0][0]) & set(found[0][1]))

    def test_all_of_them_are_one_trip(self):
        """Several models, and add_haks once at the end"""
        for area, trip in ((True, {"hak": 1, "import": 1}), (False, {"hak": 1, "opened": 1})):  # without an area nothing can be imported, and the toolset is closed for the list of haks
            with self.subTest(area=area), paper.opened(world()) as module, trips.counted() as counts:
                if area:
                    hall(module)
                make(module)
                make(module, "my_sword", "Tower Sword")
                counts.clear()
                add(module)
                self.assertEqual({way: counts[way] for way in trips.SLOW if counts[way]}, trip)
                self.assertEqual(([*in_hak()], sorted(in_module())), ([], ["my_sword.uti", "my_tower.utp"]))

    def test_a_sword_that_got_magic_later_is_sold_and_found_with_it(self):
        """The hak kept it as it was made, and the game looks there first. What a script brings in had no magic, nor what a shop or a chest had that came later"""
        chest = paper.prints("placeable", {"goods": "Goods"}, HasInventory=gff.Byte(1), ItemList=GOODS)["goods.utp"]
        shop = packed(gff.Struct(0xFFFFFFFF, ResRef=gff.ResRef("smith"), Tag=gff.CExoString("SMITH"), LocName=whole.words("Smith"), StoreList=gff.List([gff.Struct(4, ItemList=GOODS)])), FileMagic(b"UTM "))
        with paper.opened(world()) as module:
            hall(module)
            make(module, "my_sword", "Tower Sword")
            add(module)
            module.take({"goods.utp": chest, "smith.utm": shop})
            module.call("place", area="Hall", things=[{"kind": "placeable", "what": "Goods", "x": 5, "y": 25}, {"kind": "merchant", "what": "Smith", "x": 15, "y": 25}])
            module.call("edit_blueprint", name="Tower Sword", values={"Additional Cost": 500})
            fields, kind = load_gff(aurora_mcp.own_files()["my_sword.uti"])
            before = load_gff(aurora_mcp.own_files()["my_sword.uti"])[0]
            self.assertEqual(int(before["AddCost"]), 500)  # so it is among those that can be changed
            fields["PropertiesList"] = gff.List([FIRE])
            module.take({"my_sword.uti": packed(fields, kind)})  # what that window does
            aurora_mcp.jobs().renew({"my_sword": before}, "item")
            module.call("place", area="Hall", things=[{"kind": "placeable", "what": "Goods", "x": 25, "y": 25}])
            things = load_gff(aurora_mcp.own_files()["hall.git"])[0]
            swords = [thing["ItemList"][0] for thing in (*things["Placeable List"], *(page for one in things["StoreList"] for page in one["StoreList"]))] + [load_gff(in_the_game("my_sword.uti"))[0]]
            self.assertEqual([[dict(one) for one in sword["PropertiesList"]] for sword in swords], [[dict(FIRE)]] * 4)

    def test_made_while_no_module_is_open(self):
        with paper.opened(world()) as module:
            hall(module)
            with nobody_opened_one():
                self.assertIn("No module is open", aurora_mcp.brought_in("my_things", {"my_tower.mdl": b"newmodel my_tower"}, {"my_tower.utp": paper.prints("placeable", {"my_tower": "Tower"})["my_tower.utp"]}))
                self.assertIn("my_sword", make(module, "my_sword", "Tower Sword"))
            self.assertEqual(([*in_hak()], [*in_module()]), (["my_sword.uti", "my_tower.utp"], []))
            aurora_mcp.brought_in("my_things", {"more.mdl": b"newmodel more"})  # another thing for the same hak brings it into the module, and they come along
            self.assertEqual(([*in_hak()], sorted(in_module()), aurora_mcp.module_haks()), ([], ["my_sword.uti", "my_tower.utp"], ["my_things"]))

    def test_made_once_more_it_keeps_its_look_and_what_it_got_since(self):
        """A longer blade: the sword got another number, so whoever had it kept the short one, and its magic was gone. At once and after a yes it comes to the same. A coat that is not in the model is off"""
        found = []
        for first in (False, True):
            with self.subTest(first=first), paper.opened(world(), looks_first=first) as module:
                done = (lambda: str(module.yes())) if first else (lambda: add(module))
                hall(module)
                for code in TOOLS:
                    make(module, code)
                done()
                files, theirs = [*Hak(hakbox.hak_path("my_things"))], {}
                for name, data in in_module().items():
                    fields, kind = load_gff(data)
                    fields |= {"Tag": gff.CExoString("THEIRS"), **({"PropertiesList": gff.List([FIRE]), "AddCost": gff.Dword(500)} if name.endswith(".uti") else {"OnUsed": gff.ResRef("my_lock")}),
                               **({"ArmorPart_Robe": gff.Byte(5)} if name == "my_vest.uti" else {})}
                    theirs[name] = packed(fields, kind)
                module.take(theirs)
                for code in TOOLS:
                    make(module, code, "Another Name", **({} if code == "my_vest" else {"height": 2}))
                self.assertIn("1. placeable Another Name; 2. item Another Name; 3. armor Another Name" if first else "In the module itself now, where they can be changed: my_sword, my_tower, my_vest", done())
                self.close()
                before, after = ({name: load_gff(files[name])[0] for name in sorted(theirs)} for files in (theirs, in_module()))
                self.assertEqual({name: {field for field in {*before[name], *after[name]} if before[name].get(field) != after[name].get(field)} for name in before},
                                 {"my_sword.uti": {"LocalizedName"}, "my_tower.utp": {"LocName"}, "my_vest.uti": {"LocalizedName", "ArmorPart_Robe"}})
                self.assertEqual(after["my_vest.uti"]["ArmorPart_Robe"], 0)
                self.assertEqual({named(data) for data in in_module().values()}, {"Another Name"})
                self.assertEqual([*Hak(hakbox.hak_path("my_things"))], files)  # no second look, of which nobody knows any more
                found.append((after, {**Hak(hakbox.hak_path("my_things"))}))
        self.assertEqual(*found)

    def test_made_once_more_while_no_module_is_open_it_is_still_the_same_one(self):
        """Its blueprint lives in the module, and nobody asked there. So the sword got another number, and whoever had it kept the short blade. A sentence with the same name made a second sword"""
        look = lambda data: {field: value for field, value in load_gff(data)[0].items() if field in ("Appearance", "ArmorPart_Torso") or field.startswith("ModelPart")}
        blade = lambda module, what: re.search(r"blueprint (\w+)", str(module.call("make_thing", what=what, name="My Blade")[0]))[1]
        with paper.opened(world()) as module:
            hall(module)
            for code in TOOLS:
                make(module, code)
            add(module)
            code = blade(module, "a black longsword with gold trim")
            before = in_module()
            with nobody_opened_one():
                for one in TOOLS:
                    make(module, one, "Another Name", **({} if one == "my_vest" else {"height": 2}))
                self.assertEqual(blade(module, "a dark red longsword with silver trim"), code)
            now = in_hak()
            self.assertEqual({name: look(data) for name, data in now.items()}, {name: look(before[name]) for name in now})
            self.assertEqual((sorted(now), [*in_module()]), (sorted(before), [*before]))
            add(module)
            self.close()
            self.assertEqual((in_hak(), {named(data) for data in in_module().values()}), ({}, {"Another Name", "My Blade"}))

    def test_what_stands_in_an_area_goes_with_it(self):
        """A chest in the hall stayed a chest and kept its old name, though the answer said that one clicks it now. What somebody changed there stays, and so does what has something in it"""
        found, those = [], lambda module: load_gff(module.files()["hall.git"])
        for first in (False, True):
            with self.subTest(first=first), paper.opened(world(), looks_first=first) as module:
                done = (lambda: str(module.yes())) if first else (lambda: add(module))
                hall(module)
                make(module, use="container")
                done()
                module.call("place", area="Hall", things=[{"kind": "placeable", "what": "Small Tower", "x": x, "y": 25} for x in (5, 12, 19)])
                module.yes()
                root, form = those(module)
                _, second, third = root["Placeable List"]
                second |= {"LocName": whole.words("Bob's Tower"), "Tag": gff.CExoString("BOB")}
                third |= {"ItemList": GOODS, "Tag": gff.CExoString("FULL")}
                module.take({"hall.git": packed(root, form)})
                said = make(module, name="Old Tower", use="usable") + done()
                for told in ("3 placed copies of my_tower changed, too", "But BOB in hall keeps its name: set_properties changes that", "But FULL in hall keeps what is in it"):
                    self.assertIn(told, said)
                now = those(module)[0]["Placeable List"]
                self.assertEqual([(next(iter(one["LocName"].entries.values())), str(one["Tag"]), one["HasInventory"], one["Useable"]) for one in now],
                                 [("Old Tower", "MY_TOWER", 0, 1), ("Bob's Tower", "BOB", 0, 1), ("Old Tower", "FULL", 1, 1)])
                found.append(now)
                make(module, name="Old Tower", use="usable", height=2)  # what is larger or has another color is so everywhere by itself
                self.assertNotIn("placed cop", done())
                self.assertEqual(those(module)[0]["Placeable List"], now)
        self.assertEqual(*found)

    def test_what_somebody_changed_meanwhile_stays(self):
        """Made once more at once, and before the module read the hak anew somebody changed the tower in there"""
        with paper.opened(world()) as module:
            hall(module)
            make(module)
            add(module)
            self.assertTrue(make(module, height=9).endswith("The toolset still shows the old version: close_toolset, then open_module, to see the change."))  # its shape is new, and nothing in its blueprint
            self.close()
            self.assertEqual(in_hak(), {})
            self.assertIn("Then add_haks(['my_things']) for the new blueprints.", make(module, name="Tall Tower", height=12))
            module.take(paper.prints("placeable", {"my_tower": "By Hand"}))
            self.assertEqual(add(module), "The module uses them already. The module has its own, which stay (edit_blueprint changes them): my_tower")
            self.close()
            self.assertEqual((in_hak(), named(in_module()["my_tower.utp"])), ({}, "By Hand"))

    def test_two_kinds_of_things_never_share_a_code(self):
        """The pictures of both have the same names. The tower's blueprint had gone from the hak into the module, where nobody looked, and a sword took its pictures"""
        with paper.opened(world()) as module:
            hall(module)
            make(module)
            add(module)
            with self.assertRaisesRegex(ToolError, r"my_things already uses the code my_tower for something else \(my_tower\.utp\)"):
                module.call("make_item", hak="my_things", code="my_tower", name="Tower Sword", model="tower.glb", base="longsword")
            module.take(paper.prints("creature", {"my_sword": "Swordsman", "my_tower": "Tower Guard"}))  # of these nothing is in the hak
            for code in ("my_sword", "my_tower"):
                self.assertIn("Changed", make(module, code))

    def test_one_that_the_module_has_itself_stays_as_it_is(self):
        """Made while no module was open, so without knowing that one: the shape is new, and what it got meanwhile isn't lost. If it got nothing, it has the new name, too"""
        for script, named_so, said in (("my_lock", "Small Tower", "The module has its own, which stay (edit_blueprint changes them): my_tower"), ("", "Tall Tower", "In the module itself now, where they can be changed: my_tower")):
            with self.subTest(script=script), paper.opened(world()) as module:
                hall(module)
                make(module)
                add(module)
                with nobody_opened_one():
                    make(module, name="Tall Tower", height=12)
                self.assertEqual((named(in_hak()["my_tower.utp"]), named(in_module()["my_tower.utp"])), ("Tall Tower", "Small Tower"))
                if script:
                    fields, kind = load_gff(in_module()["my_tower.utp"])
                    fields["OnUsed"] = gff.ResRef(script)
                    module.take({"my_tower.utp": packed(fields, kind)})
                self.assertEqual(add(module), f"The module uses them already. {said}")
                self.close()
                self.assertEqual((in_hak(), named(in_the_game("my_tower.utp"))), ({}, named_so))

    def test_what_a_hak_had_before_stays_there(self):
        """Other modules may use that hak, too"""
        with paper.opened(world()) as module:
            hall(module)
            hakbox.write("my_things", {"my_tower.utp": paper.prints("placeable", {"my_tower": "Old Tower"})["my_tower.utp"]})
            self.assertNotIn("Its new blueprints", make(module))  # changed there, as ever
            add(module)
            self.assertEqual((named(in_hak()["my_tower.utp"]), in_module()), ("Small Tower", {}))

    def test_who_was_changed_in_the_hak_meanwhile_is_no_guest_any_more(self):
        with paper.opened(world()) as module:
            hall(module)
            make(module)
            make(module, "my_sword", "Tower Sword")
            hakbox.write("my_things", {"my_tower.utp": paper.prints("placeable", {"my_tower": "By Hand"})["my_tower.utp"]}, ["my_sword.uti"])
            add(module)
            self.assertEqual(({name: named(data) for name, data in in_hak().items()}, in_module()), ({"my_tower.utp": "By Hand"}, {}))

    def test_a_hak_that_is_open_lets_go_of_them_later(self):
        """The game may have the haks of the module open, or another program. The toolset itself doesn't keep them, as was seen in the real one. The blueprint comes into the module nevertheless, and leaves the hak later"""
        with paper.opened(world()) as module:
            hall(module)
            aurora_mcp.brought_in("my_things", {"more.mdl": b"newmodel more"})
            with nobody_opened_one():
                make(module)
            self.assertEqual(add(module), "The module uses them already. In the module itself now, where they can be changed: my_tower")
            self.assertEqual(([*in_hak()], [*in_module()]), (["my_tower.utp"], ["my_tower.utp"]))
            self.assertNotIn("my_things.hak still has", module.call("check_haks")[0])
            module.take(paper.prints("placeable", {"my_tower": "Changed since"}))
            self.assertIn("my_things.hak still has my_tower.utp as it was before. The game looks there first, until the toolset was closed once.", module.call("check_haks")[0])
            self.assertEqual(add(module), "The module uses them already")
            self.close()
            self.assertEqual(([*in_hak()], [*in_module()], sorted(path.name for path in guests.ROOM.rglob("*.*"))), ([], ["my_tower.utp"], ["my_tower.utp.home", "my_tower.utp.with"]))

    def test_what_the_game_never_takes_is_told(self):
        """Somebody put a blueprint into a hak long ago. The toolset shows and changes the one of the module, and in the game nothing became of it"""
        told = "LOOK: my_things.hak has {}, too, and the game looks there first. What stands in an area already stays as it is there. "
        with paper.opened(world(), looks_first=True) as module:
            hall(module)
            module.call("make_person", who="My Guard: a guard")
            module.yes()
            module.take(paper.prints("placeable", {"my_tower": "Tower", "my_stall": "Stall"}))
            guard, kind = load_gff(in_module()["my_guard.utc"])
            older = {**paper.prints("placeable", {"my_tower": "Old Tower"}), "my_guard.utc": packed(gff.Struct(guard.struct_id, **{**guard, "Tag": gff.CExoString("OLD_GUARD")}), kind)}
            hakbox.write("my_things", {name: (in_module() | older)[name] for name in ("my_guard.utc", "my_stall.utp", "my_tower.utp")})
            add(module)
            self.assertIn(told.format("my_guard.utc, my_tower.utp") + "To let the module's count: close_toolset, make_hak('my_things', remove=['my_guard.utc', 'my_tower.utp']), open_module. Ask first,",
                          module.call("check_haks")[0])
            self.assertEqual(guests.outdone(["my_things"], {"my_stall.utp": in_module()["my_stall.utp"], "talk.dlg": b"1"}), [])
            hakbox.write("my_things", {"talk.dlg": b"2", "my_guard_2.utc": older["my_guard.utc"]})
            self.assertRegex(*guests.outdone(["my_things"], {"talk.dlg": b"1"}), r"^LOOK: my_things\.hak has talk\.dlg, too, and the game looks there first\. To let the module's count: ")
            copied = lambda name: str(module.call("edit_blueprint", name=name, copy_of="my_guard", values={"Tag": "GUARD"})[0])
            with mock.patch.object(hakbox, "ours", lambda path: False), mock.patch.object(aurora_mcp, "agreed_until", 0):  # the hak is somebody else's, and the last yes was long ago
                module.call("make_person", who="My Cook: a cook")  # copies join this wish, so nothing of them needs a window of the toolset
                self.assertIn(told.format("my_guard_2.utc") + "That hak isn't yours to change: give the module's another name", copied("my_guard_2"))
                self.assertNotIn("LOOK", copied("my_guard_3"))
            work = types.SimpleNamespace(notes=[], called=lambda *_: ("placeable", "my_tower"), blueprint=lambda *_: ["Tag TOWER"],
                                         drv=types.SimpleNamespace(check=types.SimpleNamespace(files=dict)))
            with mock.patch.object(aurora_mcp, "jobs", lambda: work), mock.patch.object(aurora_mcp, "shown", lambda text, *_: [text]):  # changed in the windows of the toolset
                self.assertIn(told.format("my_tower.utp"), aurora_mcp.edit_blueprint("my_tower", values={"Tag": "TOWER"})[0])

    def test_they_are_in_the_hak_again_if_it_can_not_be_added(self):
        """The toolset stumbled while it built the module anew"""
        with paper.opened(world()) as module:
            hall(module)
            make(module)
            with mock.patch.object(paper.Work, "haks_by_window", mock.Mock(side_effect=RuntimeError("it stumbled"))), self.assertRaisesRegex(ToolError, "it stumbled"):
                add(module)
            self.assertEqual(([*in_hak()], [*in_module()]), (["my_tower.utp"], []))
            with mock.patch.object(paper.Work, "by_import", mock.Mock(side_effect=RuntimeError("it stumbled"))), self.assertRaisesRegex(ToolError, "it stumbled"):
                add(module)
            self.assertEqual(([*in_hak()], [*in_module()]), ([], []))  # the hak is in the module by now, and the blueprint is on its way
            self.assertIn("In the module itself now, where they can be changed: my_tower", add(module))
            self.assertEqual(([*in_hak()], [*in_module()]), ([], ["my_tower.utp"]))

    def test_they_come_with_the_first_area(self):
        """The module had the hak already, and no area yet, so nothing could be imported"""
        with paper.opened(world()) as module:
            aurora_mcp.brought_in("my_things", {"more.mdl": b"newmodel more"})
            with nobody_opened_one():
                make(module)
            self.assertEqual((add(module), [*in_module()]), ("The module uses them already", []))
            hall(module)
            self.close()
            self.assertEqual(([*in_hak()], [*in_module()]), ([], ["my_tower.utp"]))


class SecondModule(unittest.TestCase):
    """What was made for one module has its blueprint there, and its shape and pictures in the hak. Another module with that hak had the one without the other, and nothing said so"""
    def made(self, module, first=False):
        hall(module)
        make(module)
        make(module, "my_sword", "Tower Sword")
        module.yes() if first else add(module)

    def test_it_is_told_what_lives_elsewhere_and_gets_it_with_one_call(self):
        told = lambda names, it, some: (f"my_things.hak also has what belongs to {names}, made for on_paper. No blueprint of {it} is in this module. To have {some} here, too: store(\"take\", \"my_things > {names}\").")
        hint = 'Small Tower was made for on_paper, and only what belongs to it is in my_things.hak. store("take", "my_things > Small Tower") brings it into this module.'
        for first in (False, True):
            with self.subTest(first=first), paper.opened(world(), looks_first=first) as module:
                self.made(module, first)
                theirs = in_module()
                self.assertEqual(add(module), "The module uses them already")  # no news where they live
                with module.another("mill") as mill:
                    hall(mill)
                    take = lambda what: (str(mill.call("store", do="take", what=what)[0]), mill.yes())[0]
                    with self.assertRaisesRegex(ToolError, r"in my_things\.hak, which this module doesn't have: add_haks\(\[\"my_things\"\], on_top=True\), then this once more\. Nothing was taken"):
                        take("my_things > Small Tower")
                    self.assertEqual(add(mill), "Added and saved: my_things\n" + told("Tower Sword, Small Tower", "them", "some of them"))
                    for tool, values in (("place", {"area": "Hall", "things": [{"kind": "placeable", "what": "Small Tower", "x": 15, "y": 25}]}), ("edit_blueprint", {"name": "my_tower", "values": {"Tag": "X"}})):
                        with self.assertRaisesRegex(ToolError, re.escape(hint)):
                            mill.call(tool, **values)
                    self.assertEqual(mill.call("find_blueprints", kind="placeable", contains="tower")[0], hint)
                    with trips.counted() as counts:
                        take("my_things > Small Tower")
                    self.assertEqual({way: counts[way] for way in trips.SLOW if counts[way]}, {"import": 1})
                    self.assertEqual(add(mill), "The module uses them already\n" + told("Tower Sword", "it", "it"))
                    take("my_things > everything")
                    self.assertEqual(([*in_hak()], sorted(in_module())), ([], ["my_sword.uti", "my_tower.utp"]))
                    for name, data in in_module().items():
                        now, was = load_gff(data)[0], load_gff(theirs[name])[0]
                        self.assertEqual({field for field in now if now[field] != was.get(field)} | was.keys() - now.keys(), {"Comment"})  # which says where it is from
                    self.assertIn("Small Tower is there already, as my_tower.", take("my_things > Small Tower"))
                    self.assertEqual(add(mill), "The module uses them already")
                self.assertEqual((in_module(), add(module)), (theirs, "The module uses them already"))

    def test_what_was_changed_since_comes_from_its_own_module(self):
        """The hak only knows the sword as it was made. Meanwhile it got a price in its module, and nobody wants it without"""
        def costs(module, price):
            fields, kind = load_gff(in_module()["my_sword.uti"])
            fields["AddCost"] = gff.Dword(price)
            module.take({"my_sword.uti": packed(fields, kind)})
        with paper.opened(world()) as module:
            self.made(module)
            costs(module, 500)
            files = module.home / "modules"
            for home, price in (("on_paper", 500), ("on_paper_agent", 700), ("", 0)):
                if home == "on_paper_agent":  # the copy that the user's own module is worked on in
                    shutil.copy2(files / "on_paper.mod", files / f"{home}.mod")
                    with module.another(home) as copy:
                        costs(copy, price)
                with self.subTest(home=home), module.another(f"mill_{price}") as mill:
                    os.utime(files / "on_paper.mod", (1, 1))
                    hall(mill)
                    add(mill)
                    take = lambda what: str(mill.call("store", do="take", what=what)[0])
                    if home:
                        told = f'Tower Sword was changed in {home} since, so it comes from there: store("add", "{home}"), then store("take", "{home} > my_sword.uti").'
                        with self.assertRaisesRegex(ToolError, re.escape(f"{told} Nothing was taken.")):
                            take("my_things > Tower Sword")
                        self.assertEqual(take("my_things > everything"), f"1 files: thing: my_tower.\n{told}")
                        mill.call("store", do="add", what=home)
                        take(f"{home} > my_sword.uti")
                    else:  # its module is gone
                        [path.unlink() for path in files.glob("on_paper*.mod")]
                        self.assertEqual(take("my_things > Tower Sword"), "1 files: item: my_sword.")
                    self.assertEqual(load_gff(in_module()["my_sword.uti"])[0]["AddCost"], price)

    def test_what_was_taken_over_is_changed_as_at_home(self):
        """"Brought from ruby_hall" stands behind the sentence that a sword was made from, and was read as a part of it: with a glow it was no longer black and gold. And the same sentence made a second stool"""
        things = {"night_blade.uti": ("make_thing", "Night Blade: a black longsword with gold trim", "Night Blade: with a green glow"), "frost_plate.uti": ("make_thing", "Frost Plate: blue plate armor with spikes", "Frost Plate: with gold trim"),
                  "red_cloak.uti": ("make_thing", "Red Cloak: a red cloak with a gold lion", "Red Cloak: with a silver lion"), "wooden_stool.utp": ("make_thing", "a wooden stool", "a wooden stool"),
                  "old_beast.uts": ("make_sound", "Old Beast: a growl now and then", "Old Beast: a growl on and on")}
        with paper.opened(world()) as module:
            def done(one, turn):
                said = [re.sub(r" placeables\.2da row.*", "", str(one.call(way[0], what=way[turn])[0]).split("\n")[0]) for way in things.values()]
                return said, {name: str(load_gff(aurora_mcp.own_files()[name])[0]["Comment"]) for name in things}
            with module.another("ruby_hall") as home:
                hall(home)
                self.assertTrue(all(said.startswith("Made ") for said in done(home, 1)[0]))
            with module.another("mill") as mill:
                hall(mill)
                add(mill)
                mill.call("store", do="add", what="ruby_hall")
                mill.call("store", do="take", what=f"ruby_hall > {', '.join(things)}")
                there = done(mill, 2)
            with module.another("ruby_hall") as home:
                here = done(home, 2)
            self.assertEqual(there[0], here[0])
            for name, comment in there[1].items():
                self.assertRegex(comment, rf"^{re.escape(here[1][name])}\r\nBrought from ruby_hall > {name[:-4]} \| [\d-]+ \| own$")

    def test_the_same_code_there_is_the_same_thing(self):
        """Who gives a tower the code of an older one changes that, too, in whichever module it stands. And a sword under that code took the tower's pictures"""
        with paper.opened(world()) as module:
            hall(module)
            make(module)
            add(module)
            sword = lambda one: one.call("make_item", hak="my_things", code="my_tower", name="Tower Sword", model="tower.glb", base="longsword")
            refused = r"my_things already uses the code my_tower for something else \(my_tower\.utp\)"
            with nobody_opened_one():
                with self.assertRaisesRegex(ToolError, refused):
                    sword(module)
                self.assertNotIn("has the same code", make(module, name="Tall Tower"))
            with module.another("mill") as mill:
                hall(mill)
                with self.assertRaisesRegex(ToolError, refused):
                    sword(mill)
            add(module)
            with module.another("mill") as mill:
                self.assertIn("\nLOOK: Tall Tower, made for on_paper, has the same code in my_things.hak, so it looks like this from now on, too. If this is another thing: once more with a code of its own.", make(mill, height=12))
                self.assertNotIn("has the same code", make(mill, "my_sword", "Tower Sword"))

    def test_only_what_is_in_the_hak_is_offered(self):
        with paper.opened(world()) as module:
            self.made(module)
            self.assertEqual({file: home for file, (_, home) in guests.elsewhere("my_things").items()}, {"my_sword.uti": "on_paper", "my_tower.utp": "on_paper"})
            self.assertEqual(guests.told_of("my_things", {}, "on_paper"), "")  # somebody threw them out of their own module, and knows it
            self.assertIn("Small Tower was made for on_paper", guests.whose(["others", "my_things"], {}, "small  TOWER", ["utp"]))
            self.assertEqual([guests.whose(["my_things"], *asked) for asked in (({}, "Small Tower", ["uti"]), (in_module(), "Small Tower", ["utp"]), ({}, "", ["utp"]), ({}, "Tower", ["utp"]))], [""] * 4)
            hakbox.write("my_things", {"my_sword.uti": in_module()["my_sword.uti"]}, [name for name in Hak(hakbox.hak_path("my_things")) if name.startswith("my_tower")])
            self.assertEqual(guests.elsewhere("my_things"), {})  # the one lies in the hak itself for everybody, and of the other nothing is left
            hakbox.hak_path("my_things").unlink()
            self.assertEqual((guests.elsewhere("my_things"), guests.told_of("my_things", {})), ({}, ""))

    def test_names_that_say_which_one(self):
        """The store takes several at once, with commas between them. And a module may be called like its hak"""
        with paper.opened(world()) as module:
            hall(module)
            make(module, name="Tower, small")
            make(module, "my_sword", "Sword 0")
            guests.at_home("my_things", {f"sword_{number}.uti": in_hak()["my_sword.uti"] for number in range(1, 9)}, {f"sword_{number}.uti": ["my_tower.mdl"] for number in range(1, 9)}, "mill")  # nine of one name
            add(module)
            self.assertEqual([*guests.called(guests.elsewhere("my_things"))], ["Sword 0", "my_tower"])
            self.assertEqual(store.lent("MY_THINGS.hak > my_tower, Sword 0")[2], ["my_tower.utp", "my_sword.uti", *(f"sword_{number}.uti" for number in range(1, 9))])
            self.assertEqual([store.lent(what) for what in ("my_things", "others > my_tower", "A Module With A Long Name > my_tower", "17")], [None] * 4)
            with self.assertRaisesRegex(ValueError, r"^my_things\.hak has nothing called 'Old Mill', 'x' that lives in another module\. It has: Sword 0, my_tower\. Nothing was taken\.$"):
                store.lent("my_things > Old Mill, my_tower, x")
            self.assertEqual((store.rights_of("my_things > my_tower").asks, store.rights_of("my_things > my_tower").told), ("", "my_things.hak is the user's own work."))
            store.add(str(hakbox.hak_path("my_things")))
            self.assertIsNone(store.lent("my_things > Old Mill"))  # one of this name is in the store, and may have it
            many = {f"thing_{number}.utp": (paper.prints("placeable", {"thing": f"Thing {number}"})["thing.utp"], f"module_{number}") for number in range(12)}
            with mock.patch.object(guests, "elsewhere", lambda *_: many):
                self.assertEqual(guests.told_of("my_things", {}), "my_things.hak also has what belongs to Thing 0, Thing 1, Thing 2, Thing 3, Thing 4, Thing 5, Thing 6, Thing 7 and 4 more, made for module_0, module_1, "
                                 'module_2 and 9 more. No blueprint of them is in this module. To have some of them here, too: store("take", "my_things > Thing 0, Thing 1, Thing 2"), or all of them with "my_things > everything".')


class Free(unittest.TestCase):
    def test_a_file_that_nobody_has_open_is_free(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "one.hak"
            path.write_bytes(b"a hak")
            self.assertTrue(guests.free(path))
            self.assertFalse(guests.free(path.with_name("none.hak")))
            self.assertEqual(path.read_bytes(), b"a hak")
            if os.name == "nt":  # elsewhere nobody can hold a file like that
                with path.open("rb"):
                    self.assertFalse(guests.free(path))
                self.assertTrue(guests.free(path))


if __name__ == "__main__":
    unittest.main()
