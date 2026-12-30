"""Tests of "nothing new without a look": what is only shown changes nothing, one wish of many calls has one preview, and it is made after one yes. The toolset and the game are made up"""
import inspect
import io
import json
import os
import re
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import test_harness as base  # first: it keeps the tests away from the user's own files

import aurora_mcp
import browser
import gamesounds
import glb
import hakbox
import modeltext
import module_check
import paper
import plans
import rehearsal
import settings
import shelf
import test_smallgame
from nwn import GenderedLanguage, gff
from test_harness import as_gff, struct
from test_preview import hills

shelf.load()
ALWAYS = aurora_mcp.looks_first
said = lambda text: gff.CExoLocString(0xFFFFFFFF, {GenderedLanguage.from_id(0): text})
blueprint = lambda code, name, kind, **more: as_gff(struct(TemplateResRef=gff.ResRef(code), Tag=gff.CExoString(code.upper()), **({"LocName": said(name)} if kind == b"UTP " else {"FirstName": said(name)} if kind == b"UTC "
                                                                                                                                 else {"LocalizedName": said(name)}), **more), kind)
area = lambda *things, **fields: {"yard.are": as_gff(struct(Name=said("The Yard"), **fields), b"ARE "),
                                  "yard.git": as_gff(struct(**{"Placeable List": gff.List([gff.Struct(9, TemplateResRef=gff.ResRef(code), X=gff.Float(x), Y=gff.Float(2)) for x, code in enumerate(things)])}), b"GIT ")}


def golden(lines, name, hak, *_, **__):
    """A thing whose blueprint and model go into a hak"""
    code = aurora_mcp.meant.file_name(name)
    return aurora_mcp.Crafted({f"{code}.utp": blueprint(code, name, b"UTP "), f"{code}.mdl": b"a model"}, {}, [shelf.Thing(0, code, name, True, f"Made {name!r}, blueprint {code}.", kind="placeable")],
                              {0: aurora_mcp.Put("placeable", code, name, 1, 0.3, True)}, [])


class News(unittest.TestCase):
    """What of a step is worth a look, without a server"""
    def test_what_one_sees_counts_and_nothing_else(self):
        before = area("barrel")
        self.assertFalse(rehearsal.news(before, before))
        self.assertEqual(rehearsal.news(before, area("barrel", "crate", "crate")), (("yard",), (), 2, False, False))
        self.assertFalse(rehearsal.news(before, area("barrel", "crate", "crate")))  # a few known things need no look
        self.assertTrue(rehearsal.news(before, area("barrel", *["crate"] * 4)))
        self.assertTrue(rehearsal.news(before, area("barrel", SunFogColor=gff.Dword(5))).ground)
        self.assertFalse(rehearsal.news(before, area("barrel", Comments=gff.CExoString("a note"))).ground)
        self.assertFalse(rehearsal.news(before, area("barrel", LoadScreenID=gff.Word(334), Comments=gff.CExoString("a note"))))  # nobody sees that in the area
        self.assertTrue(rehearsal.news(before, area("barrel", LoadScreenID=gff.Word(334), SunFogColor=gff.Dword(5))))
        new = rehearsal.news(before, {**before, "hall.are": b"", **{"hall" + name[4:]: data for name, data in area("table").items()}}, "yard")
        self.assertEqual((new.areas, new.ground, new.unknown, new.placed), (("hall",), True, True, 1))

    def test_a_blueprint_is_news_if_it_looks_new(self):
        king = blueprint("king", "King", b"UTC ", Color_Skin=gff.Byte(3), CurrentHitPoints=gff.Short(8))
        there = {"king.utc": king}
        self.assertEqual(rehearsal.news(there, {"king.utc": blueprint("king", "King", b"UTC ", Color_Skin=gff.Byte(3), CurrentHitPoints=gff.Short(99))})[1:], ((), 0, False, False))  # tougher, but he looks the same
        for look in ({"Color_Skin": gff.Byte(9)}, {"Color_Skin": gff.Byte(3), "PortraitId": gff.Word(1318)}):
            self.assertEqual(rehearsal.news(there, {"king.utc": blueprint("king", "King", b"UTC ", **look)})[1:], (("king.utc",), 0, False, False))
        copy = {**there, "duke.utc": blueprint("duke", "Duke", b"UTC ", Color_Skin=gff.Byte(3))}
        self.assertEqual(rehearsal.news(there, copy)[1:], (("duke.utc",), 0, False, True))
        self.assertEqual(rehearsal.news(there, copy, like="king.utc").looks, ())  # a copy that looks like the first

    def test_steps_are_named_and_taken_out_again(self):
        one = rehearsal.Rehearsal(3, None)
        one.steps = [["new_area", {"name": "Castle Hall"}], ["make_person", {"who": "a king\nin red", "name": "Aldric", "area": "Castle Hall"}], ["place", {"area": "Castle Hall", "things": [{"what": "Barrel"}, {"what": "Chair"}]}],
                     ["make_person", {"who": "two guards", "area": "Castle Hall"}]]
        self.assertEqual(one.told(), "1. new area Castle Hall; 2. person Aldric, a king, in red (Castle Hall); 3. place Barrel, Chair (Castle Hall); 4. person two guards (Castle Hall)")
        self.assertEqual(one.told(last=True), "person two guards (Castle Hall)")
        self.assertEqual([rehearsal.in_short("portrait", {"of": who}) for who in ("Marta", "everybody in the hall")], ["portrait Marta", "portrait everybody in the hall"])
        left = lambda which: [n for n, step in enumerate(one.steps, 1) if step in one.without(which)]
        for which, stay in (("2", [1, 3, 4]), ("2 and 4", [1, 3]), ("2-4", [1]), ("1 to 3", [4]), ("the guards", [1, 2, 3]), ("all", []), (3, [1, 2, 4])):
            self.assertEqual(left(which), stay, which)
        for which in ("7", "the dragon", ""):
            with self.assertRaisesRegex(ValueError, "No step of preview 3 is meant"):
                one.without(which)
        self.assertEqual((one.has_area("castle hall"), one.has_area("Yard")), (1, 0))

    def test_the_same_step_done_another_way(self):
        step = ["make_person", {"who": "a king", "name": "Aldric", "area": "Hall"}]
        for tool, given, same in (("make_person", {"who": "an old king", "name": "Aldric"}, True), ("make_person", {"who": "a maid", "name": "Berta", "area": "Hall"}, False), ("place", {"area": "Hall"}, False),
                                  ("make_person", {"who": "a king", "area": "Hall"}, True)):
            self.assertEqual(rehearsal.same(step, tool, given), same, given)

    def test_the_third_floor_is_no_other_way_to_make_the_second(self):
        """A file name has room for sixteen letters, and "Wizard's Tower, Level 2" and "Level 3" begin with the same ones: a tower of three floors stayed one of two"""
        name = "Wizard's Tower, Level 2"
        one = rehearsal.Rehearsal(1, "village")
        one.steps.append(["new_area", {"name": name}])
        for other, same in ((name, True), ("wizards tower level 2", True), ("wizardstowerleve", True), ("Wizard's Tower, Level 3", False), ("Wizard's Tower", False)):
            self.assertEqual((bool(one.has_area(other)), rehearsal.same(one.steps[0], "new_area", {"name": other})), (same, same), other)

    def test_no_answer_says_that_something_was_made(self):
        for text, shown in (("Made 'Aldric', blueprint aldric: Human", "Shown: 'Aldric', blueprint aldric: Human"), ("OK, made and saved: hall (Hall)", "Shown: hall (Hall)"), ("Placed in hall and saved, nothing more to do", "In hall"),
                            ("Linked and saved", "Set"), ("OK: the conversation x is saved, with all 2 lines", "OK: the conversation x is ready, with all 2 lines")):
            self.assertEqual(rehearsal.as_shown(text), shown)

    def test_a_new_blueprint_stands_in_its_palette(self):
        old = as_gff(struct(MAIN=gff.List([gff.Struct(0, NAME=gff.CExoString("Old Barrel"), RESREF=gff.ResRef("old"))])), b"ITP ")
        own = {"placeablepalcus.itp": old, "old.utp": blueprint("old", "Old Barrel", b"UTP ")}
        files = rehearsal.Shown(own, own)
        self.assertIs(files.files()["placeablepalcus.itp"], old)
        files.kept |= {"red.utp": blueprint("red", "Red Barrel", b"UTP "), "axe.uti": blueprint("axe", "Black Axe", b"UTI ")}
        names = lambda kind: [(row["path"], row["resref"]) for row in aurora_mcp.palette.rows(kind, files.files()) if row["tab"] == "Custom"]
        self.assertEqual(names("placeable"), [(["Old Barrel"], "old"), (["New", "Red Barrel"], "red")])
        self.assertEqual(names("item"), [(["New", "Black Axe"], "axe")])
        files.kept["red.utp"] = blueprint("red", "Blue Barrel", b"UTP ")  # it got another name
        self.assertEqual(names("placeable")[1:], [(["New", "Blue Barrel"], "red")])
        self.assertIs(own["placeablepalcus.itp"], old)
        hak = {"goblet.utp": blueprint("goblet", "Goblet of Aldric", b"UTP "), "goblet.mdl": b"a model", "old.utp": blueprint("old", "Old Barrel", b"UTP "), "kettle.utp": blueprint("kettle", "Witch's Kettle", b"UTP ")}
        files = rehearsal.Shown({"placeablepalcus.itp": old}, {"placeablepalcus.itp": old}, hak)  # the hak's old barrel is listed already, its goblet is new
        self.assertEqual(names("placeable"), [(["Old Barrel"], "old"), (["New", "Goblet of Aldric"], "goblet"), (["New", "Witch's Kettle"], "kettle")])  # not Witch'S Kettle
        self.assertNotIn("goblet.utp", files.kept)  # it lies in the hak, not in the module


class Stage(base.WithToolset):
    """A module with a yard, a barrel and a chair, where what is new is shown first. The tests of a library use it, too: class Lanterns(test_rehearsal.Stage)"""
    def setUp(self):
        super().setUp()
        rows = [gff.Struct(0, NAME=gff.CExoString(name), RESREF=gff.ResRef(name.lower())) for name in ("Barrel", "Chair")]
        base.write_mod(self.mod)
        yard = aurora_mcp.load_gff(self.drv.check.files()["area1.are"])[0]
        yard["Name"] = said("Old Yard")
        base.write_mod(self.mod, {"area1.are": as_gff(yard, b"ARE "), "placeablepalcus.itp": as_gff(struct(MAIN=gff.List(rows)), b"ITP "), "barrel.utp": blueprint("barrel", "Barrel", b"UTP "), "chair.utp": blueprint("chair", "Chair", b"UTP ")})
        self.pages = []
        self.page = mock.Mock(show=lambda scene, how="browser", picture=True: self.pages.append(scene) or (None, "It is open."), url="http://here", answered=set())
        self.recipes, found, count = browser.Recipes(self.dir / "stage" / "shown.json"), hills(), iter(range(1, 99))
        self.on = on = mock.Mock(area=mock.Mock(side_effect=lambda code, *_, **more: f"{code}-{next(count)}"), together=lambda code, *_, **more: f"{code}-{next(count)}", written=lambda name, scene: f"{name}-{next(count)}", person=lambda: None, fields=lambda file: {})
        self.enterContext(mock.patch.multiple(aurora_mcp, looks_first=ALWAYS, page=self.page, recipes=self.recipes, stage_for=lambda *_, **__: on, tileset_by=lambda name: found, fast_until=0.0, made_here=[],
                                              tileset_named=lambda name: found if name == "thill" else aurora_mcp.tilebook.load(name, ("core",)), follow_along=lambda given: None, on_the_page=[], background=lambda: True))
        self.enterContext(mock.patch.object(aurora_mcp.tryout, "pieces", lambda *_, **__: []))
        self.enterContext(mock.patch.object(settings, "FILE", self.dir / "settings.txt"))
        self.enterContext(mock.patch.dict(os.environ))
        os.environ.pop("AURORA_PREVIEW", None)
        self.before = self.mod.read_bytes()

    def fine(self, name, /, **given):
        error, text, _ = self.call(name, **given)
        self.assertFalse(error, text)
        return text

    def untouched(self):
        self.assertEqual((self.mod.read_bytes(), self.desk.did, aurora_mcp.dry, aurora_mcp.terrain.over, aurora_mcp.recipes.now), (self.before, [], None, {}, 0))
        self.assertIs(aurora_mcp.session, self.drv)

    def camp(self):
        """A wish of three steps: a new area, five barrels and two chairs"""
        self.fine("new_area", name="Goblin Camp", tileset="thill", width=4, height=4)
        self.fine("place", area="Goblin Camp", things=[{"what": "Barrel", "x": 5 + 3 * n, "y": 15} for n in range(5)])
        return self.fine("place", area="Goblin Camp", things=[{"what": "Chair", "x": 5 + 3 * n, "y": 25} for n in range(2)])

    def made(self, fails=()):
        """make_it, one by one, with everything written down that it would do. fails: the numbers of the calls that go wrong"""
        done = []

        def made_so(name, values, where=()):
            done.append(name if name != "place" else values["things"][0]["what"])
            if len(done) in fails:
                raise ValueError("The toolset is busy")
            return [f"{done[-1]} done"]
        return done, mock.patch.multiple(aurora_mcp, made_so=made_so, own_files=lambda: {}, at_once=lambda *_: (0, []))


class Wishes(Stage):
    """The tools as a client calls them"""
    def test_a_plan_is_called_as_it_was_asked_for(self):
        """name= is what new_area takes. preview made "New Area" of it, and didn't say that it hadn't used the name"""
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            module.call("preview", name="Ridge Ford", tileset="tkeep", size=[4, 4])
            module.call("make_it", number=1, user_said="yes, make it")
            self.assertEqual([name for name in module.files() if name.endswith(".are")], ["ridgeford.are"])
            told = module.call("preview", area="Ridge Ford", name="Old Ford", things=[{"kind": "placeable", "what": "plc_chest1", "x": 15, "y": 15}])[0]
            self.assertIn("The area is called 'Ridge Ford', so name='Old Ford' was not used", told)

    def test_a_look_at_what_is_only_planned_says_so(self):
        """The page said "as it was last saved" to an area that nobody had made yet, and the question under it was gone"""
        self.camp()
        looks = lambda: [(more["state"], more.get("number"), more.get("where")) for _, more in self.on.area.call_args_list[-1:]]
        self.fine("preview", area="Goblin Camp > 20, 20")
        self.assertEqual(looks(), [("preview", 1, None)])
        self.fine("preview", area="Old Yard > 5, 5")  # the wish doesn't touch this one
        self.assertEqual(looks(), [("saved", None, self.mod.name)])
        self.untouched()

    def test_one_wish_has_one_preview_and_changes_nothing(self):
        text = self.fine("new_area", name="Goblin Camp", tileset="thill", width=4, height=4)
        self.assertIn("SHOWN ONLY. NOTHING WAS MADE YET. Preview 1: 1. new area Goblin Camp.\nShown: goblincamp (Goblin Camp), Hills, 4 x 4 tiles", text)
        self.assertIn('After their yes: make_it(1, user_said="their own words")', text)
        self.untouched()
        text = self.fine("place", area="Goblin Camp", things=[{"what": "Barrel", "x": 5, "y": 15}])  # a single thing, but it is about what is only shown so far
        self.assertIn("NOTHING WAS MADE YET. Preview 1, step 2: place Barrel (Goblin Camp).\nOK: placeable Barrel at (5, 15) m", text)
        self.assertNotIn("Placed", text)
        self.untouched()
        one = self.recipes.get()
        self.assertEqual((one["number"], [tool for tool, _ in one["steps"]], len(self.recipes.all())), (1, ["new_area", "place"], 1))
        self.assertEqual(self.pages, ["goblincamp-1", "goblincamp-2"])
        self.assertEqual(self.recipes.get(scene="goblincamp-2")["number"], 1)

    def test_tools_that_look_see_it_as_if_it_was_there(self):
        self.camp()
        for name, given, words in (("inspect_module", {}, "goblincamp"), ("inspect_module", {"name": "goblincamp.git"}, "BARREL"), ("inspect_module", {"name": "Goblin Camp"}, "Things: 5 Barrel, 2 Chair"), ("verify_object", {"area": "Goblin Camp", "match": "chair"}, "PASSED"),
                                   ("find_blueprints", {"kind": "placeable", "contains": "barrel"}, "Barrel"), ("read_fields", {"resource": "goblincamp.are", "path": "Tileset"}, "thill")):
            text = self.fine(name, **given)
            self.assertTrue(text.startswith("(As preview 1 shows it. Nothing of that is made yet.)\n"), text)
            self.assertIn(words, text)
        # a plan of the ground changes nothing either. It was asked of the module as it is, "No area is called Goblin Camp"
        road = {"area": "Goblin Camp", "steps": [{"do": "path", "what": "Road", "tiles": [[0, 1], [3, 1]]}]}
        self.assertRegex(self.fine("shape_terrain", plan_only=True, **road), r"^\(As preview 1 shows it\. Nothing of that is made yet\.\)\nThis is possible, with \d+ clicks\. Nothing was changed yet\.")
        self.assertEqual(len(self.recipes.get()["steps"]), 3)
        self.untouched()
        aurora_mcp.wish = None
        self.assertNotIn("goblincamp", self.fine("inspect_module"))

    def test_a_thing_for_the_hak_can_be_placed_while_it_is_only_shown(self):
        """"A golden goblet next to the king": it lies in a hak that isn't written yet, and the king's goblet was called unknown"""
        self.enterContext(mock.patch.object(aurora_mcp, "crafted", golden))
        self.fine("new_area", name="Goblin Camp", tileset="thill", width=4, height=4)
        for step, name in enumerate(("Goblet of Aldric", "Old Barrel"), 2):  # a barrel is in the palette, and it isn't meant
            text = self.fine("make_thing", what="something of gold", name=name, area="Goblin Camp", x=5, y=5 * step)
            self.assertIn(f"NOTHING WAS MADE YET. Preview 1, step {step}", text)
            self.assertRegex(text, rf"(?i)OK: placeable {name} at \(5, {5 * step}\) m")
            self.assertNotIn("took", text)
        things = aurora_mcp.load_gff(aurora_mcp.wish.changes["goblincamp.git"])[0]["Placeable List"]
        self.assertEqual([str(one["TemplateResRef"]) for one in things], ["goblet_of_aldric", "old_barrel"])
        self.assertEqual(sorted(name for name in aurora_mcp.wish.files if name.endswith(".utp")), ["goblet_of_aldric.utp", "old_barrel.utp"])
        self.assertEqual([name for name in aurora_mcp.wish.changes if name.endswith(".utp")], [])
        self.untouched()

    def test_a_few_known_things_need_no_look_but_many_do(self):
        placed = []
        with mock.patch.object(aurora_mcp.Jobs, "place", lambda work, area, things: placed.append((type(work).__name__, len(things))) or ["OK"]):
            self.fine("place", area="area1", things=[{"what": "Barrel", "x": 5, "y": 15}])
        self.assertEqual(placed, [("Staged", 1), ("Jobs", 1)])  # tried first, then done
        self.assertEqual((aurora_mcp.wish, self.recipes.all()), (None, []))
        self.assertIn("SHOWN ONLY", self.fine("place", area="area1", things=[{"what": "Barrel", "x": 5 + n, "y": 15} for n in range(5)]))
        self.untouched()

    def test_a_script_is_saved_of_what_is_only_shown(self):
        """"Put chairs in the yard, save that as chairs, and make them at the gate": no yes comes in between"""
        self.enterContext(mock.patch.object(aurora_mcp.allowed, "WORKSPACE", self.dir / "workspace"))
        self.enterContext(mock.patch.object(aurora_mcp, "DATA", self.dir))
        self.camp()
        text = self.fine("save_skill", name="chairs", description="some chairs")
        self.assertRegex(text, r"NOTHING IS SAVED YET(?s:.*)3\. .*Chair.*\(only shown so far\)")
        text = self.fine("save_skill", name="chairs", description="some chairs", calls=[1, 3], params={"camp": "Goblin Camp"})
        self.assertRegex(text, r"Saved as workspace/scripts/chairs.json, 2 steps(?s:.*)only shown so far, in preview 1: nothing of that is in the module")
        text = self.fine("run_skill", name="chairs", args={"camp": "Orc Camp"})
        self.assertIn("Preview 1, step 4", text)  # it joins the wish
        self.assertIn("orccamp", self.fine("inspect_module"))
        self.untouched()
        aurora_mcp.wish = None
        self.assertIn("Nothing that a script can repeat", self.call("save_skill", name="chairs", description="d")[1])  # what was forgotten is gone from here, too

    def test_what_can_not_work_is_told_and_joins_nothing(self):
        self.camp()
        error, text, _ = self.call("place", area="Goblin Camp", things=[{"what": "Unicorn", "x": 5, "y": 5}])
        self.assertTrue(error)
        self.assertIn("Unicorn", text)
        self.assertEqual(len(self.recipes.get(1)["steps"]), 3)
        self.untouched()

    def test_steps_can_be_taken_out_or_wanted_otherwise(self):
        self.camp()
        text = self.fine("preview", number=1, drop="2")
        self.assertIn("Preview 1: 1. new area Goblin Camp; 2. place Chair, Chair (Goblin Camp).", text)
        self.assertNotIn("BARREL", self.fine("inspect_module", name="goblincamp.git"))
        text = self.fine("new_area", name="Goblin Camp", tileset="thill", width=6, height=6)  # the same area, but larger: the chairs come along
        self.assertIn("Preview 1: 1. new area Goblin Camp; 2. place Chair, Chair (Goblin Camp).", text)
        self.assertIn("6 x 6 tiles", text)
        self.assertEqual(self.recipes.get(1)["steps"][0][1]["width"], 6)
        self.assertIn("Preview 1 is gone. Nothing of it was made.", self.fine("preview", number=1, drop="all"))
        self.assertIsNone(aurora_mcp.wish)
        self.assertIn("isn't open any more", self.call("preview", number=1, drop="1")[1])
        self.untouched()

    def test_a_talk_joins_only_the_wish_it_is_about(self):
        self.camp()
        did = []
        with mock.patch.object(aurora_mcp.Jobs, "conversation", lambda work, name, lines, speaker: did.append(type(work).__name__) or work.drv.check.kept.update({f"{name}.dlg": b"1"}) or ["OK"] if hasattr(work.drv.check, "kept")
                               else did.append("in earnest") or ["OK"]):
            self.assertEqual(self.fine("write_conversation", name="guard_talk", speaker="GUARD", lines=[{"text": "Halt!"}]), "OK")  # the guard of area1 has nothing to do with it
            self.assertEqual(did, ["Staged", "in earnest"])
            aurora_mcp.wish.changes["goblincamp.are"] = as_gff(struct(Name=said("Goblin Camp"), Tileset=gff.ResRef("thill")), b"ARE ")
            text = self.fine("write_conversation", name="camp_talk", speaker="the goblin in Goblin Camp", lines=[{"text": "Halt!"}])
        self.assertIn("Preview 1, step 4: write conversation camp_talk", text)
        self.assertEqual(len(self.recipes.get(1)["steps"]), 4)

    def test_a_talk_for_nobody_says_who_is_there(self):
        """It went to the toolset instead, which said that the module had no area. A small model believed that, and began to look for the hall it had just shown"""
        self.camp()
        error, text, _ = self.call("write_conversation", name="talk", speaker="King Alaric", lines=[{"text": "Kneel!"}])
        self.assertTrue(error)
        self.assertRegex(text, r"Nobody is called 'King Alaric', neither in the module nor in what is only shown so far\. There are: .*Nothing was made\.")
        self.assertEqual(len(aurora_mcp.wish.steps), 3)
        self.untouched()

    def test_what_only_the_toolset_can_do_waits_for_the_yes(self):
        self.camp()
        def later(work, *_, **__):
            work.do("button", name="OK")
        with mock.patch.object(aurora_mcp.Jobs, "place", later):
            text = self.fine("place", area="Goblin Camp", things=[{"what": "Barrel", "x": 5, "y": 5}])
        self.assertIn("step 4: place Barrel (Goblin Camp) (nothing to see, it is done after the yes)", text)
        self.assertEqual(aurora_mcp.wish.unseen, {4})
        self.untouched()

    def test_a_lock_needs_no_look(self):
        """"Lock the chest": who sees things first was told that a placeable changes nothing about its look, and could lock no chest, change no door and copy no merchant"""
        did = []
        self.enterContext(mock.patch.object(aurora_mcp, "crafted", golden))
        self.enterContext(mock.patch.object(aurora_mcp.Jobs, "blueprint", lambda work, kind, name, values, *_, **__: did.append((type(work).__name__, kind, name, values)) or ["Locked True"]))
        self.assertIn("Saved barrel: Locked True", self.fine("edit_blueprint", name="Barrel", values={"Locked": True}))
        self.assertEqual((did, aurora_mcp.wish), ([("Jobs", "placeable", "barrel", {"Locked": True})], None))
        self.fine("make_thing", what="something of gold", name="Goblet of Aldric")
        self.assertIn("step 2: edit blueprint goblet of aldric (nothing to see, it is done after the yes)", self.fine("edit_blueprint", name="goblet of aldric", values={"Locked": True}))
        self.assertEqual((aurora_mcp.wish.unseen, aurora_mcp.wish.by_hand, len(did)), ({2}, {2}, 1))
        self.assertIn("Saved barrel", self.fine("edit_blueprint", name="Barrel", values={"Locked": False}))  # the wish isn't about this one
        self.assertEqual((len(aurora_mcp.wish.steps), len(did)), (2, 2))
        self.assertIn("changes nothing about its look", self.call("preview", tool="edit_blueprint", values={"name": "Barrel", "values": {"Locked": True}})[1])  # whoever asks for a picture of it is told so

    def test_a_fault_of_the_tool_itself_is_told(self):
        """A name that nobody had defined was "nothing to see" for months to come: whoever works on these tools has to hear of it"""
        self.camp()
        five = {"area": "Goblin Camp", "things": [{"what": "Barrel", "x": 5, "y": 5}]}
        with mock.patch.object(aurora_mcp.Jobs, "place", lambda *_, **__: undefined):  # noqa: F821
            text = self.fine("place", **five)
            with mock.patch.object(rehearsal, "strict", True):
                self.assertIn("name 'undefined' is not defined", self.call("place", area="Goblin Camp", things=[{"what": "Barrel", "x": 6, "y": 6}])[1])
        self.assertIn("It can't be shown because of a fault in this tool itself, NameError: name 'undefined' is not defined", text)
        self.assertEqual((aurora_mcp.wish.unseen, len(aurora_mcp.wish.steps)), ({4}, 4))
        self.untouched()

    def test_the_very_same_step_counts_once(self):
        """A small model made its four sailors once more to be sure, and eight of them sat there"""
        self.camp()
        five = {"area": "Goblin Camp", "things": [{"what": "Barrel", "x": 5, "y": 5}]}
        self.fine("place", **five)
        self.assertIn("That is step 4 of preview 1 already, so nothing was added", self.call("place", **five)[1])
        self.assertIn("step 5: place Barrel", self.fine("place", area="Goblin Camp", things=[{"what": "Barrel", "x": 6, "y": 5}]))
        self.untouched()

    def test_later_steps_know_where_players_begin(self):
        """Traps lay across another way than the one that was shown, for only the first step knew the way in"""
        self.camp()
        began = ("goblincamp", 7.0, 8.0, 0.0, 1.0, 0.0)
        aurora_mcp.wish.starts["goblincamp"] = began
        with aurora_mcp.on_stage(aurora_mcp.wish) as stage:
            self.assertEqual(stage.plan.entry("goblincamp"), began)

    def test_a_room_keeps_the_number_that_the_user_was_told(self):
        """The kitchen was room 2 in the answer about the new area, and room 3 for everybody who was to stand in it: each step forgot what the one before had called them"""
        real, two = plans.Plan.new_area, {1: {(1, 1)}, 2: {(0, 0)}}

        def told(plan, *given, **more):
            area = real(plan, *given, **more)
            plan.drv.rooms[area] = two
            return area
        with mock.patch.object(plans.Plan, "new_area", told):
            self.camp()
        self.assertEqual((aurora_mcp.wish.rooms, aurora_mcp.wish.twin().rooms), ({"goblincamp": two},) * 2)
        with aurora_mcp.on_stage(aurora_mcp.wish) as stage:
            self.assertEqual(stage.plan.drv.rooms["goblincamp"], two)
        _, meanwhile = self.importing()
        with meanwhile:
            self.fine("make_it", user_said="yes")
        self.assertEqual(aurora_mcp.session.rooms["goblincamp"], two)  # also after the yes, and in the next wish
        with aurora_mcp.on_stage(rehearsal.Rehearsal(9, self.mod)) as stage:
            self.assertEqual(stage.rooms["goblincamp"], two)

    def test_all_steps_are_made_after_one_yes_and_only_once(self):
        self.camp()
        done, meanwhile = self.made()
        error, text, _ = self.call("make_it")
        self.assertEqual((error, "NOTHING WAS MADE YET. Preview 1 shows 'Goblin Camp', and the user has not said yes to it" in text), (True, True), text)
        with meanwhile:
            text = self.fine("make_it", user_said="yes, great")
        self.assertEqual(done, ["new_area", "Barrel", "Chair"])
        self.assertTrue(text.startswith("new_area done\nBarrel done\nChair done\nIt is in "), text)
        self.assertIsNone(aurora_mcp.wish)
        self.assertIn("Preview 1 is made already, all of it", self.call("make_it", number=1, user_said="yes")[1])
        self.assertNotIn("As preview", self.fine("inspect_module"))

    def test_it_goes_on_where_it_stopped(self):
        self.camp()
        done, meanwhile = self.made(fails=(2, 3))
        with meanwhile:
            error, text, _ = self.call("make_it", user_said="yes")
            self.assertTrue(error)
            for words in ("STOPPED at step 2 of 3, place Barrel, Barrel, Barrel, Barrel, Barrel (Goblin Camp): the toolset is busy", "Step 1 is made already, in ", "make_it(1) goes on with step 2, and leaves it out if it fails again"):
                self.assertIn(words, text)
            self.assertEqual((self.recipes.get(1)["done"], aurora_mcp.wish), (1, None))
            text = self.fine("make_it", number=1)  # their yes still counts, and nothing is made twice
        self.assertEqual(done, ["new_area", "Barrel", "Barrel", "Chair"])
        self.assertIn("LEFT OUT: step 2, place Barrel, Barrel, Barrel, Barrel, Barrel (Goblin Camp). the toolset is busy\nChair done", text)
        self.assertIn("made already", self.call("make_it", number=1)[1])

    def test_a_library_knows_what_was_there_before_a_wish(self):
        """Also when it goes on after a stop: what the first steps made is in the module by then, and came with the wish all the same"""
        self.camp()
        with aurora_mcp.on_stage(aurora_mcp.wish):
            steps, before = aurora_mcp.shelf.bench.this_wish()
        self.assertEqual(([tool for tool, _ in steps], "goblincamp.git" in before, "area1.git" in before), (["new_area", "place", "place"], False, True))
        there, heard = {"area1.git": as_gff(struct(), b"GIT ")}, []

        def made_so(name, values, where=()):
            heard.append((len(aurora_mcp.this_wish()[0]), sorted(aurora_mcp.this_wish()[1])))
            if len(heard) == 3:
                raise ValueError("The toolset is busy")
            there[f"new{len(heard)}.git"] = there["area1.git"]
            return ["done"]
        with mock.patch.multiple(aurora_mcp, made_so=made_so, own_files=lambda: there, at_once=lambda *_: (0, [])):
            self.assertIn("STOPPED at step 3 of 3", self.call("make_it", user_said="yes")[1])
            self.assertEqual(aurora_mcp.this_wish(), ([], there))  # nothing is made now
            self.fine("make_it", number=1)
        self.assertEqual((heard, sorted(there), aurora_mcp.at_first), ([(3, ["area1.git"])] * 4, ["area1.git", "new1.git", "new2.git", "new4.git"], {}))

    def test_a_step_that_is_done_once_more_tells_what_is_new(self):
        """Its first words are those from before, and the answer ended after them: of four rooms one heard only who was changed in the first"""
        self.assertEqual(aurora_mcp.newly_said(["For level 5:", "- Chest: good", "- 3 x Goblin: level 2"], ["For level 5:", "- Chest: good"]), "- 3 x Goblin: level 2")
        self.assertEqual(aurora_mcp.newly_said(["For level 5:"], ["For level 5:"]), "as before")
        self.assertEqual(aurora_mcp.newly_said(["a" * 2000], [])[-6:], "aa ...")

    def test_an_area_that_fails_twice_ends_it(self):
        """The rest needs the area, so it was never left out. "Goes on with step 1" was tried 55 times, and each time the toolset showed the same window to the user"""
        self.camp()
        done, meanwhile = self.made(fails=(1, 2, 3))
        with meanwhile:
            first = self.call("make_it", user_said="yes")
            self.assertEqual((first[0], "STOPPED at step 1 of 3" in first[1], "If it fails again, don't call it a third time" in first[1], "leaves it out" in first[1]), (True, True, True, False), first[1])
            second = self.call("make_it", number=1, user_said="yes")
            self.assertIn("That went wrong twice, and the rest needs this area. Don't call make_it(1) again: tell the user in one sentence", second[1])
            self.assertNotIn("goes on with step", second[1])
            for _ in range(3):
                error, text, _ = self.call("make_it", number=1, user_said="yes")
                self.assertTrue(error and "Not tried again, for nothing has changed since then. STOPPED at step 1 of 3" in text, text)
            self.assertEqual(done, ["new_area", "new_area"])  # the toolset was left alone
            with mock.patch.object(aurora_mcp, "own_files", lambda: {"hall.are": b"new"}):  # now something is different
                self.call("make_it", number=1, user_said="yes")
            self.assertEqual(len(done), 3)
            self.fine("make_it", number=1, user_said="try it again, please")  # and the user wants it
        self.assertEqual(done[3:], ["new_area", "Barrel", "Chair"])

    def test_a_step_that_failed_can_be_done_another_way(self):
        self.camp()
        done, meanwhile = self.made(fails=(2,))
        with meanwhile:
            self.assertTrue(self.call("make_it", user_said="yes")[0])
        with mock.patch.object(aurora_mcp.Jobs, "place", lambda work, area, things: done.append(type(work).__name__) or ["OK"]), mock.patch.object(aurora_mcp, "area_file", lambda name: name):
            text = self.fine("place", area="Goblin Camp", things=[{"what": "Barrel", "x": 5 + 4 * n, "y": 15} for n in range(5)])
        self.assertEqual((done[-1], text.split()), ("Jobs", "OK This was step 2 of preview 1. Now make_it(1) makes the rest: 1 more.".split()))
        with meanwhile:
            self.fine("make_it", number=1)
        self.assertEqual(done, ["new_area", "Barrel", "Jobs", "Chair"])

    def test_the_user_can_speak_in_between(self):
        self.camp()
        done, meanwhile = self.made()
        with meanwhile, mock.patch.object(aurora_mcp, "somebody_waits", lambda: len(done) == 2):
            error, text, _ = self.call("make_it", user_said="yes")
        self.assertEqual((error, done), (True, ["new_area", "Barrel"]))
        self.assertIn("STOPPED at step 3 of 3, place Chair, Chair (Goblin Camp): the user has something to say", text)
        self.assertEqual((self.recipes.get(1)["done"], self.recipes.get(1)["tried"]), (2, 0))  # it did not fail

    def importing(self, fails=""):
        """A toolset that takes whole files into the module -> (what it did, the patch for it). fails: "at once" or "halfway" """
        did, mod, real = [], self.mod, aurora_mcp.jobs

        class Toolset:
            def __init__(self):
                self.notes = []

            def plan(self):
                made = plans.Plan(aurora_mcp.own_files(), (), aurora_mcp.tileset_named)
                made.drv.rooms = aurora_mcp.session.rooms  # as in Jobs.plan
                return made

            def any_area(self):
                pass

            def brought(self, plan, show="", signed=False):
                before, after = aurora_mcp.own_files(), plan.drv.check.files()
                new = {name: data for name, data in after.items() if before.get(name) != data}
                did.append((sorted(new), show, signed))
                if fails != "at once":
                    base.write_mod(mod, {**before, **new})
                if fails:
                    raise RuntimeError("The toolset is busy")
                return ["1 door leads nowhere yet"]

            def trained(self, later, ready, files, look=True, go_on=False):
                did.append(([(code, climb.levels) for code, _, climb, *_ in later], {name: [int(one["ClassLevel"]) for one in aurora_mcp.load_gff(data)[0]["ClassList"]] for name, data in ready.items()}, look, go_on))
                for code, _, climb, *_ in later:  # its window writes each class anew, without what was in it
                    fields, kind = aurora_mcp.load_gff(aurora_mcp.own_files()[f"{code}.utc"])
                    fields["ClassList"] = gff.List([gff.Struct(2, Class=gff.Int(number), ClassLevel=gff.Short(level)) for _, number, level in climb.levels])
                    self.imported({f"{code}.utc": aurora_mcp.packed(fields, kind)})

            def haks(self):
                return []

            def imported(self, files, folder=None):
                base.write_mod(mod, {**aurora_mcp.own_files(), **files})

            def anew(self, before, signed=False):
                did.append(({code: [int(one["ClassLevel"]) for one in fields["ClassList"]] for code, fields in before.items()}, signed))
        return did, mock.patch.object(aurora_mcp, "jobs", lambda: real() if isinstance(aurora_mcp.session, rehearsal.OnStage) else Toolset())

    def test_after_the_yes_all_comes_in_at_once(self):
        self.camp()
        stage, (did, meanwhile) = {name: data for name, data in aurora_mcp.wish.changes.items() if name.startswith("goblincamp")}, self.importing()
        with meanwhile:
            text = self.fine("make_it", user_said="yes")
        self.assertEqual(did, [(["goblincamp.are", "goblincamp.git"], "goblincamp", True)])
        self.assertEqual({name: aurora_mcp.own_files()[name] for name in stage}, stage)  # what was shown is what is made
        self.assertTrue(text.startswith("Made as shown: 1. new area Goblin Camp; 2. place Barrel, Barrel, Barrel, Barrel, Barrel (Goblin Camp); 3. place Chair, Chair (Goblin Camp).\n1 door leads nowhere yet\nIt is in "), text)
        self.assertEqual([(name, made["code"]) for name, _, made in aurora_mcp.made_here], [("new_area", "goblincamp"), ("place", "barrel"), ("place", "chair")])
        self.assertIn("Preview 1 is made already, all of it", self.call("make_it", number=1, user_said="yes")[1])

    def chapter(self, **more):
        """Another module in the store, with a mill, its miller and what a script of it does"""
        self.enterContext(mock.patch.object(aurora_mcp.allowed, "WORKSPACE", self.dir / "workspace"))
        self.enterContext(mock.patch.object(aurora_mcp, "DATA", self.dir))
        there = lambda: {"thill.set": base.hill_set()}
        self.enterContext(mock.patch.multiple(aurora_mcp.rulebook, base=there, shipped=there))
        files = plans.Plan({}, (), aurora_mcp.tileset_named)
        files.new_area("Old Mill", "thill", 4, 4)
        files = files.drv.check.files()
        fields, kind = aurora_mcp.load_gff(files["oldmill.git"])
        fields["Creature List"] = gff.List([gff.Struct(4, Tag=gff.CExoString("MILLER"), TemplateResRef=gff.ResRef("chair"), XPosition=gff.Float(5), YPosition=gff.Float(5), Conversation=gff.ResRef("mill_talk"))])
        path = self.dir / "workspace" / "Chapter9.mod"
        path.parent.mkdir(exist_ok=True)
        base.write_mod(path, {**files, "oldmill.git": as_gff(fields, b"GIT "), "chair.utc": blueprint("chair", "Miller", b"UTC "), "mill_talk.dlg": as_gff(struct(EntryList=gff.List([])), b"DLG "),
                              "chair.utp": blueprint("chair", "Mill Chair", b"UTP "), **more})
        self.assertIn("In the store: Chapter9", self.fine("store", do="add", what="Chapter9"))

    def test_an_area_of_another_module_is_shown_first_and_a_wish_goes_on_with_it(self):
        self.chapter()
        self.assertIn("Old Mill", self.fine("store", do="look", what="Old Mill"))  # only looking is no wish
        self.assertIsNone(aurora_mcp.wish)
        text = self.fine("store", do="take", what="Chapter9 > Old Mill")
        self.assertIn("SHOWN ONLY. NOTHING WAS MADE YET. Preview 1: 1. take Chapter9 > Old Mill.\nTell the user: Chapter9 says nothing of itself", text)
        self.assertIn("all that speaks of them follows: chair -> chai2", text)  # the yard's own chair stays what it is
        self.untouched()
        text = self.fine("place", area="Old Mill", things=[{"what": "Barrel", "x": 5, "y": 15}])
        self.assertIn("Preview 1, step 2: place Barrel (Old Mill)", text)
        self.assertIn("oldmill", self.fine("inspect_module"))
        self.untouched()
        stage, (did, meanwhile) = {name: data for name, data in aurora_mcp.wish.changes.items() if not name.endswith(".itp")}, self.importing()
        with meanwhile:
            text = self.fine("make_it", user_said="yes")
        self.assertEqual(did, [(["chai2.utc", "chai2.utp", "mill_talk.dlg", "oldmill.are", "oldmill.git"], "oldmill", True)])
        self.assertEqual({name: aurora_mcp.own_files()[name] for name in stage}, stage)
        self.assertEqual(aurora_mcp.footprint.origin(aurora_mcp.own_files()["chai2.utc"]), ("Chapter9", "chair"))
        self.assertNotIn(aurora_mcp.footprint.SIGN, aurora_mcp.own_files()["oldmill.are"])
        self.assertIn("there already", self.call("store", do="take", what="Chapter9 > chair")[1])

    def test_a_script_of_another_module_that_needs_the_toolset_is_made_after_the_yes(self):
        self.chapter(**{"mill_run.nss": b"void main() {}", "miller.utc": blueprint("miller", "Miller", b"UTC ", ScriptSpawn=gff.ResRef("mill_run"))})
        text = self.fine("store", do="take", what="Chapter9 > miller.utc")
        self.assertIn("SHOWN ONLY", text)
        self.assertEqual(aurora_mcp.wish.by_hand, {1})
        did, meanwhile = self.importing()
        compiled = []
        with meanwhile, mock.patch.object(aurora_mcp, "scripts_made", lambda scripts: compiled.append(scripts) or []):
            self.fine("make_it", user_said="yes")
        self.assertEqual((did[0][0], [*compiled[0]]), (["mill_run.nss", "miller.utc"], ["mill_run"]))
        self.assertIn("void main() {}", compiled[0]["mill_run"])

    def test_an_erf_comes_in_the_same_way(self):
        self.chapter()
        (self.dir / "erf").mkdir()
        with mock.patch.object(aurora_mcp.content, "destination", lambda name: self.dir / "erf"):
            aurora_mcp.parcel.write("mill", ["Old Mill"], aurora_mcp.parcel.read_module(self.dir / "workspace" / "Chapter9.mod"))
            text = self.fine("install_custom_content", source="mill.erf", into_module=True)
        self.assertIn("NOTHING WAS MADE YET. Preview 1: 1. take mill.erf.", text)
        self.untouched()

    def test_what_changed_meanwhile_stays(self):
        self.fine("place", area="area1", things=[{"what": "Barrel", "x": 5 + 3 * n, "y": 15} for n in range(5)])
        files = aurora_mcp.own_files()
        fields, kind = aurora_mcp.load_gff(files["area1.git"])
        fields["Placeable List"] = gff.List([*fields.get("Placeable List", []), gff.Struct(9, TemplateResRef=gff.ResRef("chair"), Tag=gff.CExoString("MINE"), X=gff.Float(3), Y=gff.Float(3), Z=gff.Float(0), Bearing=gff.Float(0))])
        base.write_mod(self.mod, {**files, "area1.git": as_gff(fields, b"GIT ")})  # the user put a chair there by hand while they looked at it
        did, meanwhile = self.importing()
        with meanwhile:
            text = self.fine("make_it", user_said="yes")
        self.assertEqual((text.count("OK: placeable Barrel at"), "SHOWN" in text), (5, False), text)  # it was planned once more, so it is told once more
        codes = [str(one["TemplateResRef"]) for one in aurora_mcp.load_gff(aurora_mcp.own_files()["area1.git"])[0]["Placeable List"]]
        self.assertEqual((len(did), codes.count("barrel"), codes.count("chair")), (1, 5, 1))

    def test_a_step_for_a_hak_is_done_by_itself_and_the_rest_at_once(self):
        self.camp()
        wish = aurora_mcp.wish
        self.assertEqual((wish.by_hand, len(wish.words), [made.get("code") for *_, made in wish.calls]), (set(), 3, ["goblincamp", "barrel", "chair"]))
        did, meanwhile = self.importing()
        real, steps = aurora_mcp.joined, []

        def joined(one, name, given, sure=False):
            out = real(one, name, given, sure)
            if given.get("things", [{}])[0].get("what") == "Barrel":
                one.by_hand.add(len(one.steps))
            return out
        wish.by_hand = {2}
        with meanwhile, mock.patch.multiple(aurora_mcp, joined=joined, made_so=lambda name, values, where=(): steps.append(name) or [f"{name} by itself"]):
            text = self.fine("make_it", user_said="yes")
        self.assertEqual(([files for files, *_ in did], steps), ([["goblincamp.are", "goblincamp.git"], ["goblincamp.git"]], ["place"]))
        self.assertLess(text.index("Made and saved"), text.index("place by itself"))
        self.assertLess(text.index("place by itself"), text.index("OK: placeable Chair"))

    def test_what_goes_into_a_hak_is_written_once_for_all_steps(self):
        """A crown is a new head. A king with one and a lady in a new gown had the toolset opened anew twice, with a window for each of the 24 people who came with them"""
        self.enterContext(mock.patch.object(aurora_mcp, "crafted", golden))
        for hak, times in (("my_things", 1), ("others", 2)):  # what goes into another hak comes in by an import of its own
            self.fine("new_area", name=f"Camp {hak}", tileset="thill", width=4, height=4)
            self.fine("make_thing", what="a goblet", name=f"Goblet {hak}", area=f"Camp {hak}", x=5, y=5)
            self.fine("make_thing", what="a box", name=f"Box {hak}", area=f"Camp {hak}", x=5, y=15, hak=hak)
            self.assertEqual((len(aurora_mcp.wish.into), bool(aurora_mcp.wish.by_hand)), (times, times > 1))
            wrote, (did, meanwhile) = [], self.importing()
            real = aurora_mcp.brought_in
            with meanwhile, mock.patch.object(aurora_mcp, "brought_in", lambda hak, files, *given, **more: wrote.append((hak, sorted(files))) or "In the hak." if aurora_mcp.dry is None else real(hak, files, *given, **more)), \
                    mock.patch.object(aurora_mcp, "made_so", lambda name, values, where=(): [name]):
                text = self.fine("make_it", user_said="yes")
            self.assertEqual((len(did), wrote), (times, [("my_things", ["box_my_things.mdl", "box_my_things.utp", "goblet_my_things.mdl", "goblet_my_things.utp"])] if times == 1 else
                              [("my_things", ["goblet_others.mdl", "goblet_others.utp"]), ("others", ["box_others.mdl", "box_others.utp"])]), text)

    def test_who_stands_there_changes_with_the_blueprint(self):
        """"Give the king a red cloak": it was said to be made as shown, and the king on his throne had none"""
        fields, kind = aurora_mcp.load_gff(aurora_mcp.own_files()["area1.git"])
        one = lambda code, **more: gff.Struct(4, TemplateResRef=gff.ResRef(code), Tag=gff.CExoString(code.upper()), XPosition=gff.Float(5), YPosition=gff.Float(5), Color_Hair=gff.Byte(3), **more)
        fields["Creature List"] = gff.List([one("king")])
        fields["Placeable List"] = gff.List([gff.Struct(9, TemplateResRef=gff.ResRef("barrel"), X=gff.Float(3), Y=gff.Float(3), Z=gff.Float(0), Bearing=gff.Float(0))])
        base.write_mod(self.mod, {**aurora_mcp.own_files(), "area1.git": as_gff(fields, b"GIT "), "king.utc": blueprint("king", "King", b"UTC ", Color_Hair=gff.Byte(3))})
        for file, alone, told in (("king.utc", False, ["Look (king).", "1 placed copy of king changed, too"]), ("barrel.utp", True, ["Look (barrel)."])):  # a barrel's copies are for the toolset's Update Instances
            def look(name, values, plan):
                new, _ = aurora_mcp.load_gff(plan.drv.check.files()[file])
                new["Color_Hair"] = gff.Byte(7)
                return file[:-4], file, {}, new, "Look"
            wish = rehearsal.Rehearsal(1, self.mod)
            with mock.patch.object(aurora_mcp, "changed_look", look), aurora_mcp.on_stage(wish) as stage:
                said_ = aurora_mcp.acted("edit_blueprint", {"name": file[:-4]})
            hair = [int(entry["Color_Hair"]) for entry in aurora_mcp.load_gff(stage.check.kept["area1.git"])[0]["Creature List"]]
            self.assertEqual((said_, stage.alone, hair), (told, alone, [3 if alone else 7]))

    def test_an_import_that_fails(self):
        self.camp()
        did, meanwhile = self.importing(fails="at once")  # nothing came of it: one by one then
        steps = []
        with meanwhile, mock.patch.object(aurora_mcp, "made_so", lambda name, values, where=(): steps.append(name) or [name]):
            self.fine("make_it", user_said="yes")
        self.assertEqual((len(did), steps), (1, ["new_area", "place", "place"]))
        self.fine("new_area", name="Second Camp", tileset="thill", width=4, height=4)
        self.fine("place", area="Second Camp", things=[{"what": "Barrel", "x": 5, "y": 15}])
        did, meanwhile = self.importing(fails="halfway")
        with meanwhile:
            error, text, _ = self.call("make_it", user_said="yes")
        self.assertTrue(error)
        self.assertIn("The toolset stopped while all of preview 2 came into the module: the toolset is busy\nAll its files are there, in ", text)
        self.assertIn("don't make it again", self.call("make_it", number=2)[1])  # and nothing is made twice
        self.assertIn("don't make it again", self.call("make_it", number=2, area="Second Camp")[1])  # a local model tried that, and was told that step 1 stopped

    def test_an_import_that_stops_says_what_is_missing(self):
        self.camp()
        did, meanwhile = self.importing(fails="halfway")
        real = base.write_mod
        with meanwhile, mock.patch.object(base, "write_mod", lambda mod, files: real(mod, {name: data for name, data in files.items() if name != "goblincamp.git"})):
            text = self.call("make_it", user_said="yes")[1]
        self.assertIn("but these files are missing or as before: goblincamp.git. Do only that", text)
        self.assertEqual(self.call("make_it")[1].split("the toolset is busy")[1][:60], text.split("the toolset is busy")[1][:60])  # asked again, it says the same and not that all is made

    def test_a_talk_comes_in_with_the_rest_of_the_wish(self):
        """Each conversation came in by an import of its own, for a mistake in the stage itself was taken for something that only the toolset can do"""
        self.camp()
        text = self.fine("write_conversation", name="camp_talk", speaker="the goblin in Goblin Camp", lines=[{"text": "Halt!"}])
        self.assertIn("NOTHING WAS MADE YET", text)
        self.assertEqual((aurora_mcp.wish.by_hand, aurora_mcp.wish.unseen), (set(), set()), text)

    def test_the_stage_takes_what_the_jobs_take(self):
        for name, own in vars(rehearsal.Staged).items():
            if inspect.isfunction(own) and inspect.isfunction(real := getattr(aurora_mcp.Jobs, name, None)) and name != "__init__":
                has = inspect.signature(own).parameters
                if not any(one.kind in (one.VAR_POSITIONAL, one.VAR_KEYWORD) for one in has.values()):
                    self.assertEqual(set(inspect.signature(real).parameters) - set(has), set(), name)

    def test_levels_are_left_to_the_toolset(self):
        self.camp()
        wish, one = aurora_mcp.wish, lambda level: gff.List([gff.Struct(2, Class=gff.Int(4), ClassLevel=gff.Short(level))])
        wish.changes["guard.utc"] = blueprint("guard", "Guard", b"UTC ", ClassList=one(5))
        wish.undone = {"guard": plans.Undone(one(1), {}, SimpleNamespace(levels=[("Fighter", 4, 5)]), {}, {}), "maid": plans.Undone(one(1), {}, None, {}, {})}
        did, meanwhile = self.importing()
        with meanwhile:
            self.fine("make_it", user_said="yes")
        self.assertEqual(did[0][0], ["goblincamp.are", "goblincamp.git", "guard.utc"])
        self.assertEqual(did[1:], [([("guard", [("Fighter", 4, 5)])], {"guard.utc": [1]}, False, True),  # it comes in as it was, and climbs there. For the maid no window opens
                                   ({"guard": [5]}, True)])  # and who stands there already gets what came of it

    def test_hit_points_of_a_preview_are_not_counted_twice(self):
        """The preview counts them with the levels. The toolset begins at the level before, and adds each level's to what is there"""
        self.camp()
        wish, one = aurora_mcp.wish, lambda level: gff.List([gff.Struct(2, Class=gff.Int(4), ClassLevel=gff.Short(level))])
        points = lambda many: {"HitPoints": gff.Short(many), "CurrentHitPoints": gff.Short(many), "MaxHitPoints": gff.Short(many + 5), "ChallengeRating": gff.Float(many / 10)}
        wish.changes["guard.utc"] = blueprint("guard", "Guard", b"UTC ", ClassList=one(5), **points(30))
        wish.undone = {"guard": plans.Undone(one(1), {}, SimpleNamespace(levels=[("Fighter", 4, 5)]), {}, {}, was=points(10))}
        came = []
        _, meanwhile = self.importing()
        with meanwhile:
            toolset = aurora_mcp.jobs()
            toolset.brought = lambda plan, brought=toolset.brought, **more: came.append(module_check.load_gff(plan.drv.check.kept["guard.utc"])[0]) or brought(plan, **more)
            with mock.patch.object(aurora_mcp, "jobs", lambda: toolset):
                self.fine("make_it", user_said="yes")
        self.assertEqual([(int(its["ClassList"][0]["ClassLevel"]), int(its["HitPoints"]), int(its["MaxHitPoints"]), round(float(its["ChallengeRating"]))) for its in came], [(1, 10, 15, 1)])

    def test_what_a_library_gives_comes_after_the_levels(self):
        """Somebody lost the user's own spell: the window for the levels writes each class anew, and what was put in there before is gone"""
        self.camp()
        wish, one = aurora_mcp.wish, lambda level: gff.List([gff.Struct(2, Class=gff.Int(4), ClassLevel=gff.Short(level))])

        def give(fields, spell, files, haks, title):
            if spell:
                fields["ClassList"][0]["KnownList1"] = gff.List([gff.Struct(3, Spell=gff.Word(spell))])
            return [f"{title} knows spell {spell}."] if spell else []
        wish.changes["guard.utc"] = blueprint("guard", "Guard", b"UTC ", ClassList=one(5))
        wish.undone = {"guard": plans.Undone(one(1), {}, SimpleNamespace(levels=[("Fighter", 4, 5)]), {}, {})}
        wish.gifts, wish.words = [("guard", (7,), "Guard"), ("guard", (840,), "Guard"), ("maid", (9,), "Maid")], [["Guard knows spell 7."], [], []]
        _, meanwhile = self.importing()
        with meanwhile, mock.patch.object(shelf, "GIVERS", [shelf.Giver(None, give, None)]):
            text = self.fine("make_it", user_said="yes")
        guard = aurora_mcp.load_gff(aurora_mcp.own_files()["guard.utc"])[0]["ClassList"][0]
        self.assertEqual((int(guard["ClassLevel"]), [int(spell["Spell"]) for spell in guard["KnownList1"]]), (5, [840]))
        self.assertEqual(re.findall(r"\w+ knows spell \d+", text), ["Guard knows spell 840"])  # the preview told of the other one already

    def test_players_begin_where_it_was_planned(self):
        """Only while an area is planned one knows its way in. After the yes nobody did any more, and players began in the middle of the hall"""
        planned = lambda plan, area: (area, 7.0, 8.0, 0.0, 1.0, 0.0) if type(plan.drv).__name__ == "OnStage" and plan.shaped is None else real(plan, area)
        real, seen = plans.Plan.entry, []
        with mock.patch.object(plans.Plan, "entry", planned):
            self.camp()
        self.assertEqual(aurora_mcp.wish.starts, {"goblincamp": ("goblincamp", 7.0, 8.0, 0.0, 1.0, 0.0)})
        self.assertEqual(aurora_mcp.wish.twin().starts, aurora_mcp.wish.starts)
        _, meanwhile = self.importing()
        with meanwhile:
            toolset = aurora_mcp.jobs()
            toolset.brought = lambda plan, brought=toolset.brought, **more: seen.append(plan.entry("goblincamp")) or brought(plan, **more)
            with mock.patch.object(aurora_mcp, "jobs", lambda: toolset):
                self.fine("make_it", user_said="yes")
        self.assertEqual(seen, [("goblincamp", 7.0, 8.0, 0.0, 1.0, 0.0)])

    def test_a_yes_counts_for_repairs_and_not_for_the_next_wish(self):
        self.camp()
        _, meanwhile = self.made()
        with meanwhile:
            self.fine("make_it", user_said="yes")
        five = lambda what: {"area": "area1", "things": [{"what": what, "x": 5 + n, "y": 15} for n in range(5)]}
        with mock.patch.object(aurora_mcp.Jobs, "place", lambda work, area, things: [f"{type(work).__name__}"]):
            self.assertEqual(self.fine("place", **five("Barrel")), "Jobs")  # known things, to put it right
        self.assertIn("SHOWN ONLY. NOTHING WAS MADE YET. Preview 2: 1. new area Another Camp", self.fine("new_area", name="Another Camp", tileset="thill", width=4, height=4))
        aurora_mcp.wish = None
        with mock.patch.object(aurora_mcp, "crafted", golden):  # its files lie in a hak, and in the module only one thing more stands
            self.assertIn("SHOWN ONLY. NOTHING WAS MADE YET. Preview 3: 1. thing Goblet", self.fine("make_thing", what="something of gold", name="Goblet", area="area1", x=5, y=15))
        aurora_mcp.wish = None
        self.fine("resume")  # a new message of the user
        self.assertIn("SHOWN ONLY", self.fine("place", **five("Barrel")))

    def test_who_wants_no_preview_gets_none(self):
        did = lambda *_: mock.patch.object(aurora_mcp.Jobs, "place", lambda work, area, things: [type(work).__name__])
        five = {"area": "area1", "things": [{"what": "Barrel", "x": 5 + n, "y": 15} for n in range(5)]}
        with did(), mock.patch.object(aurora_mcp, "fast_until", time.time() + 60):
            self.assertEqual(self.fine("place", **five), "Staged")  # played on paper and brought in at once, but nobody is asked
        settings.FILE.write_text("preview: off\n", "utf-8")
        with did():
            self.assertEqual(self.fine("place", **five), "Jobs")
        self.assertEqual((self.pages, self.recipes.all()), ([], []))

    def test_fast_mode_names_what_still_waits(self):
        self.camp()
        self.enterContext(mock.patch.object(aurora_mcp, "set_pace", lambda on: None))
        self.assertIn("Preview 1 is only shown so far: make_it(1) makes it, before anything else.", self.fine("fast_mode", on=True))
        aurora_mcp.wish = None
        self.assertNotIn("only shown", self.fine("fast_mode", on=True))

    def test_a_saved_module_says_what_is_not_in_it(self):
        self.camp()
        with mock.patch.object(aurora_mcp.Driver, "save", lambda drv: (True, "Saved.")):
            text = self.fine("save_module")
        self.assertIn("Preview 1 is only shown so far, nothing of it is in the module", text)

    def test_what_stands_nowhere_is_shown_by_its_library(self):
        def spell(what, name="", hak="my_things"):
            aurora_mcp.dry["spells.2da"] = what.encode()  # neither a blueprint nor an area
            return "Made the spell Ice Burst: row 840"
        own = SimpleNamespace(do=spell, sees=lambda what, name="", hak="my_things": (f"light of {what}", "Ice Burst", ["..."]), in_hak=False, tags=False, looks=None, instead=False, goes_by=None)
        with mock.patch.object(aurora_mcp, "library_tool", lambda name: own if name == "make_rule" else None):
            text = self.fine("make_rule", what="blue fire")
        self.assertIn("Preview 1: 1. rule blue fire.\nShown: the spell Ice Burst: row 840", text)
        self.assertEqual((self.pages, self.recipes.get()["title"]), (["light of blue fire"], "Ice Burst"))
        self.untouched()

    def test_of_what_an_area_has_only_one_the_last_counts(self):
        """Each other way to paint its loading screen was one more step of the wish, and all of them would have been made"""
        def screen(area, how=""):
            aurora_mcp.dry[f"{area}.tga"] = how.encode()
            return f"{area}: painted {how}"
        own = SimpleNamespace(do=screen, sees=lambda area, how="": (f"{area} {how}", "Loading screen", []), in_hak=False, tags=False, looks=lambda given: False, adds=False, instead=True, whole=True, onward=None, goes_by=None)
        self.camp()
        with mock.patch.object(aurora_mcp, "library_tool", lambda name: own if name == "screen" else None), mock.patch.object(aurora_mcp, "called_so", lambda name, values: values):
            do = lambda **given: aurora_mcp.shown_first("screen", given, lambda: "in earnest")
            for how in ("by day", "by night"):
                do(area="area1", how=how)
            do(area="Goblin Camp", how="sepia")
            do(area="Old Yard", how="closer")
            self.assertEqual([given for name, given in aurora_mcp.wish.steps if name == "screen"], [{"area": "Goblin Camp", "how": "sepia"}, {"area": "Old Yard", "how": "closer"}])
            self.assertEqual(self.pages[-1], "Old Yard closer")
            own.onward = lambda had, given: {**given, "how": f"{had['how']}, {given['how']}"} if given["how"].startswith("with") else given
            do(area="Old Yard", how="with a moon")  # says nothing without the one before, and that one goes
            do(area="Goblin Camp", how="in red")
        self.assertEqual([given["how"] for name, given in aurora_mcp.wish.steps if name == "screen"], ["closer, with a moon", "in red"])

    def test_a_page_of_its_own_comes_also_if_something_there_changes(self):
        """A voice is heard on a page of its own. Since who stands there gets it, too, the hall was shown once more in its place"""
        def voice(who):
            drv = aurora_mcp.now()
            drv.check.kept["area1.git"] = drv.check.kept["area1.git"].replace(b"goblin", b"gobbin", 1) if b"goblin" in drv.check.kept["area1.git"] else drv.check.kept["area1.git"] + b" "
            return f"{who}: voice 1"
        own = SimpleNamespace(do=voice, sees=lambda who: (f"voices of {who}", "Voices", []), in_hak=False, tags=False, looks=lambda given: False, adds=False, instead=False, whole=True, goes_by=None)
        self.camp()
        shown = len(self.pages)
        with mock.patch.object(aurora_mcp, "library_tool", lambda name: own if name == "voice" else None), mock.patch.object(aurora_mcp, "called_so", lambda name, values: values):
            aurora_mcp.shown_first("voice", {"who": "Grik"}, lambda: "in earnest")
        self.assertEqual(self.pages[shown:], ["voices of Grik"])

    def test_the_same_words_are_new_once_they_go_by_something_else(self):
        """The user turned on natural voices while the plain one was on the page. Their agent called for the voice again, and heard that it is shown already"""
        speaks = ["a plain voice"]

        def voice(who):
            aurora_mcp.dry[f"{who}.wav"] = speaks[0].encode()
            return f"{who} has {speaks[0]}"
        own = SimpleNamespace(do=voice, sees=lambda who: (f"{who} has {speaks[0]}", "Voices", []), in_hak=False, tags=False, looks=lambda given: False, adds=False, instead=False, whole=True,
                              goes_by=lambda given: speaks[0])
        self.camp()
        with mock.patch.object(aurora_mcp, "library_tool", lambda name: own if name == "voice" else None), mock.patch.object(aurora_mcp, "called_so", lambda name, values: values):
            do = lambda: aurora_mcp.shown_first("voice", {"who": "Grik"}, lambda: "in earnest")
            do()
            with self.assertRaisesRegex(aurora_mcp.ToolError, r"That is step \d of preview 1 already, so nothing was added"):
                do()
            speaks[0], steps = "a natural voice", len(aurora_mcp.wish.steps)
            do()
        self.assertEqual((self.pages[-1], len(aurora_mcp.wish.steps)), ("Grik has a natural voice", steps))  # it takes the place of the one before

    def test_what_goes_through_the_work_of_the_user_is_always_shown(self):
        """A tool of a library with looks: one that only measures sees the stage, one that changes a single variable is shown all the same"""
        def grade(area, what="", more=1):
            kept = aurora_mcp.now().check.kept if hasattr(aurora_mcp.now().check, "kept") else None
            if what == "how hard":
                return f"{len(aurora_mcp.load_gff(aurora_mcp.own_files()[f'{area}.git'])[0]['Placeable List'])} things"
            if kept is None:
                return "done in earnest"
            if what != "nothing":
                root, kind = aurora_mcp.load_gff(kept[f"{area}.git"])
                module_check.with_variables(root, {"LEVEL": more})
                kept[f"{area}.git"] = module_check.packed(root, kind)
                failed = aurora_mcp.scripts_made({"loot": "void main()\n{\n}"})
                self.assertEqual((failed, kept["loot.nss"]), ([], b"void main()\r\n{\r\n}"))
            return "Tell the user: made by hand, and changed: the altar.\nLevel 5" if what != "nothing" else "Nothing had to change."
        own = SimpleNamespace(do=grade, sees=None, in_hak=False, tags=False, looks=lambda given: given["what"] == "how hard", whole=True, instead=False, goes_by=None)
        with mock.patch.object(aurora_mcp, "library_tool", lambda name: own if name == "measure" else None), mock.patch.object(aurora_mcp, "called_so", lambda name, values: values):
            do = lambda what, area="area1", **more: aurora_mcp.shown_first("measure", {"area": area, "what": what, **more}, lambda: "in earnest")
            self.assertIsNone(do("how hard"))  # nothing is shown yet, so it looks at the module
            self.assertEqual(do("nothing"), "Nothing had to change.")
            self.assertIsNone(aurora_mcp.wish)
            text = do("fit")[0]
            self.assertIn("NOTHING WAS MADE YET. Preview 1: 1. measure fit (area1).\nTell the user: made by hand, and changed: the altar.", text)
            self.assertEqual(self.on.area.call_args.kwargs["said"], "made by hand, and changed: the altar.")  # who says yes on the page has read it
            self.untouched()
            aurora_mcp.wish = None
            self.camp()
            self.assertIn("As preview", aurora_mcp.shown_first("measure", {"area": "Goblin Camp", "what": "how hard"}, lambda: grade("goblincamp", "how hard")))
            self.assertIn("Preview 2, step 4: measure fit (Goblin Camp)", do("fit", "Goblin Camp")[0])
            _, meanwhile = self.made()
            with meanwhile:
                self.fine("make_it", user_said="yes")
            self.assertIn("NOTHING WAS MADE YET", do("fit")[0])  # that yes was for the camp

    def test_a_tool_that_makes_something_can_answer_questions_too(self):
        """make_rule makes a spell, and tells what is changed so far. Only the question finds what is just shown, and all else is as if it had said nothing about looking"""
        own = SimpleNamespace(looks=lambda given: True if given["what"].endswith("?") else None)
        both = lambda what: (aurora_mcp.only_looks("make_rule", {"what": what}, own), aurora_mcp.first_in_any_case("make_rule", {"what": what}, own))
        self.assertEqual((both("what have I changed?"), both("arrows stack to 500")), ((True, False), (False, False)))
        own.looks = lambda given: given["what"].endswith("?")  # one that goes through what the user has made
        self.assertEqual(both("make it harder"), (False, True))

    def test_its_own_hak_needs_no_second_call(self):
        self.camp()
        aurora_mcp.wish.files = {"x.mdl": b"1"}
        self.assertIn("Nothing to do: make_it(1) brings that hak into the module by itself", self.fine("add_haks", haks=["my_things"]))
        aurora_mcp.wish.files = {}
        self.assertTrue(self.call("add_haks", haks=["my_things"])[0])

    def test_old_steps_are_named_if_the_user_may_have_said_no(self):
        self.camp()
        aurora_mcp.wish.when -= 600
        text = self.fine("place", area="Goblin Camp", things=[{"what": "Barrel", "x": 5, "y": 5}])
        self.assertIn('Did the user say no to step 1 to 3 meanwhile (new area Goblin Camp, ...)? preview(number=1, drop="1-3") takes that out.', text)

    def test_another_module_has_wishes_of_its_own(self):
        self.camp()
        other = self.dir / "u_agent.mod"
        base.write_mod(other)
        self.drv.module = other
        self.assertIsNone(aurora_mcp.open_wish())
        aurora_mcp.session = None
        self.assertIsNone(aurora_mcp.open_wish())
        error, text, _ = self.call("new_area", name="Hall")
        self.assertTrue(error)
        self.assertIn("open_module", text)  # nothing can be shown of a module that isn't there


def after(calls, looks_first, world=None):
    """What these calls leave on paper: each done at once, or all of them only shown first and made after one yes -> ({file: bytes} of the hak, {file: bytes} of the module)"""
    with paper.opened(world, looks_first=looks_first) as module:
        for tool, values in calls:
            module.call(tool, **values)
        module.yes()
        return module.haks()["my_things"], module.files()


class Levels(unittest.TestCase):
    """What a level brings is there before the toolset has given it"""
    def test_a_higher_level_brings_its_hit_points_and_is_harder(self):
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            says = lambda tool, **given: "\n".join(str(part) for part in module.call(tool, **given))
            person = lambda code: module_check.load_gff(aurora_mcp.wish.changes[f"{code}.utc"])[0]
            says("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty chamber")
            says("make_person", who="Bron, a fighter of level 2", area="Hall", x=20, y=20)
            low = person("bron")
            says("edit_blueprint", name="Bron", values={"Classes": "8"})
            high = person("bron")
            self.assertEqual([int(its["ClassList"][0]["ClassLevel"]) for its in (low, high)], [2, 8])
            self.assertGreater(int(high["MaxHitPoints"]), 3 * int(low["MaxHitPoints"]))
            self.assertGreater(float(high["ChallengeRating"]), 2 * float(low["ChallengeRating"]))
            self.assertIn("matching: ", says("verify_creature", area="Hall", match="bron", level=8))
            # somebody who stands there, and not the blueprint
            says("make_person", who="Tom, a fighter of level 2", area="Hall", x=15, y=15)
            self.assertIn("after the yes", says("set_properties", what="Hall > Tom", values={"Classes": "8"}))
            stands = next(one for one in module_check.load_gff(aurora_mcp.wish.changes["hall.git"])[0]["Creature List"] if str(one["TemplateResRef"]) == "tom")
            self.assertEqual((int(stands["ClassList"][0]["ClassLevel"]), int(stands["MaxHitPoints"])), (8, int(high["MaxHitPoints"])))
            self.assertEqual(aurora_mcp.wish.by_hand, {5})  # the toolset's window gives it after the yes. It counted as done, and the level was lost


class OwnSounds(unittest.TestCase):
    """What edit_blueprint with {"Sounds": ...} makes before anything of it is in the module"""
    def test_a_creature_and_a_chest_get_sounds_of_their_own_before_the_yes(self):
        """The number of its row was a plain one, which no blueprint can hold: "Field type <class 'int'> cannot be serialized to GFF". After the yes the same call went well"""
        world = test_smallgame.with_lids()
        heard = re.sub(r"(?m)^(\d+ [^\r\n]+)", r"\1 1", world.files["placeables.2da"].decode().replace("LightOffsetZ", "LightOffsetZ SoundAppType"))
        with paper.opened(world.with_files({"placeables.2da": heard.encode()}), looks_first=True) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4)
            module.call("edit_blueprint", name="Night Wolf", copy_of="nw_wolf", values={"Sounds": "attack: growl"})
            module.call("edit_blueprint", name="Night Wolf", values={"Sounds": "death: moan"})  # once more, and it is only shown so far
            module.call("edit_blueprint", name="Old Chest", kind="placeable", copy_of="plc_chest1", values={"Sounds": "open: creak"})
            module.yes()
            hak, own = module.haks()["my_things"], {name: module_check.load_gff(data)[0] for name, data in module.files().items() if name in ("night_wolf.utc", "old_chest.utp")}
            row = lambda table, number, column: (rows := hakbox.Table(hak[f"{table}.2da"])).rows[int(number)][rows.column(column)]
            self.assertEqual((row("soundset", own["night_wolf.utc"]["SoundSetFile"], "RESREF"), module_check.plain(own["night_wolf.utc"]["FirstName"])), ("night_wolf", "Night Wolf"))
            its = gamesounds.read_set(hak["night_wolf.ssf"])
            self.assertEqual([its[number][0] for number in (11, 18)], ["night_wolf_atk1", "night_wolf_ded1"])  # the second call leaves what the first one gave
            self.assertEqual((row("placeables", own["old_chest.utp"]["Appearance"], "ModelName"), module_check.plain(own["old_chest.utp"]["LocName"])), ("plc_chest1", "Old Chest"))
            self.assertEqual(row("placeableobjsnds", row("placeables", own["old_chest.utp"]["Appearance"], "SoundAppType"), "Opened"), "old_chest_o")


class OwnLooks(unittest.TestCase):
    """What a wish makes gets numbers and names of its own, though nothing of it is in the hak before the yes"""
    def test_two_of_a_kind_stay_two_and_a_change_leaves_nothing_behind(self):
        """By the hak on the disk the number of the first one was still free: two swords of one wish had the look of the second, and a loop played the growl of another sound"""
        calls = [("new_area", dict(name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")),
                 *(("make_thing", dict(what=what)) for what in ("a black longsword with gold trim", "a dark red longsword with silver trim", "a wooden stool", "a wooden stool with a green seat")),
                 *(("make_sound", dict(what=what)) for what in ("a growl now and then", "a deep growl on and on")),
                 ("make_thing", dict(what="a green blade", name="Black Longsword")), ("make_thing", dict(what="a red iron pillar", name="Wooden Stool")), ("make_sound", dict(what="a roar now and then", name="Growl"))]
        (at_once, _), (hak, files) = (after(calls, first, test_smallgame.world()) for first in (False, True))
        self.assertEqual(sorted(hak), sorted(at_once))
        self.assertEqual([name for name, data in hak.items() if data != at_once[name]], [])
        self.assertEqual({int(module_check.load_gff(files[f"{code}.uti"])[0]["ModelPart3"]) for code in ("black_longswo", "red_longsword")}, {15, 16})
        self.assertEqual(sum(bool(re.fullmatch(r"wswls_t_\d+\.mdl", name)) for name in hak), 2)
        self.assertEqual([name for name in sorted(hak) if name.endswith((".pwk", ".wav"))], ["growl_1.wav", "growl_2.wav", "growl_22.wav", "growl_3.wav", "stool_2.pwk", "wooden_stool.pwk"])
        self.assertEqual([name for name in sorted(files) if name.endswith(".utp")], ["stool_2.utp", "wooden_stool.utp"])

    def test_the_same_words_for_another_model_show_it_again(self):
        """Who changes a model in Blender saves it under its old name. The same call was refused then, as step 1 of the preview, which is there already, and nobody saw the new shape before the yes"""
        tower = dict(hak="my_things", code="my_tower", name="Watchtower", model="tower.glb")
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            say = lambda tool, **values: "\n".join(one for one in module.call(tool, **values) if isinstance(one, str))
            self.assertIn("4.00 x 4.00 x 8.00 m", say("make_placeable", **tower))
            say("make_thing", what="a stool")
            for tool, values in (("make_placeable", tower), ("make_thing", {"what": "a stool"})):
                with self.assertRaisesRegex(Exception, "That is step . of preview 1 already, so nothing was added"):
                    say(tool, **values)
            path = module.home / "workspace" / "tower.glb"
            glb.write(path, [part.moved(lambda p: (p[0], p[1], p[2] / 2)) for part in glb.read(path)])
            told = say("make_placeable", **tower)
            self.assertIn("4.00 x 4.00 x 4.00 m", told)
            self.assertIn("1. placeable Watchtower; 2. thing a stool", told)
            say("world", says="dark oak and black iron")
            self.assertIn("what it is made of from 'dark oak and black iron'", say("make_thing", what="a stool"))
            with self.assertRaisesRegex(Exception, "That is step 1 of preview 1 already"):
                say("make_placeable", **tower)
            module.yes()
            corners = [spot for node in modeltext.read(module.haks()["my_things"]["my_tower.mdl"]).nodes for spot in node.tables.get("verts", ())]
            self.assertEqual(max(float(spot[2]) for spot in corners), 4)  # what they saw last

    def test_a_thing_that_changes_is_drawn_again(self):
        """"No, of iron": the answer said iron, and the page still had the wooden one, by itself and in its hall. Its row in the table was the same as before, and only that was looked at"""
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            seen = lambda: {scene["title"]: [thing["model"] for thing in scene["things"] if thing["name"] == "Old Stool"] for scene in module.on_page()}
            module.call("new_area", name="Old Hall", tileset="tkeep", width=4, height=4)
            module.call("make_thing", what="a wooden stool", name="Old Stool", area="Old Hall", x=15, y=15)
            wooden = seen()
            self.assertEqual([len(found) for title, found in wooden.items()], [1, 1], wooden)
            module.call("make_thing", what="an iron stool", name="Old Stool")
            iron = seen()
            self.assertEqual(iron.keys(), wooden.keys())
            self.assertEqual([title for title in iron if iron[title] == wooden[title]], [])
            module.yes()
            before = len(module.scenes)
            answer = module.call("make_thing", what="a stool of gold", name="Old Stool")  # it stands in the module by now
            self.assertIn("NOTHING WAS MADE YET", answer[0])
            self.assertEqual(len(module.scenes), before + 1)
            self.assertNotEqual(seen()["Old Stool"], iron["Old Stool"])

    def test_nobody_who_makes_something_asks_the_disk_alone(self):
        """hakbox.all_names and all_files know what the wish has made so far. Who asks the disk gives two things of one wish the same number"""
        here = Path(aurora_mcp.__file__).parent
        asks = [path.name for path in (here / "modelbox.py", *sorted((here / "libraries").rglob("*.py"))) if not path.name.startswith("test_") and re.search(r"hakbox\.(?:files_of|contents)\(", path.read_text("utf-8"))]
        # they only read: which tables the user's hak has (what is only shown so far is asked for beside it), tables and sounds for a page, the pictures of a hak that somebody named, a tileset that lies ready in one. Who takes files out of a hak again uses hakbox.rid_of
        self.assertEqual(asks, ["owntables.py", "rulelist.py", "soundlist.py", "sharper.py", "tilemix.py"])


class WithoutSomebody(unittest.TestCase):
    def test_a_talk_goes_with_the_one_who_says_it(self):
        """Marta was taken out of the wish, and her talk stayed: it would have been made, and nobody would ever have said it"""
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")
            module.call("make_person", who="Marta, a cook", area="Hall")
            self.assertIn("step 3", str(module.call("write_conversation", name="marta_talk", speaker="Marta", lines=[{"text": "Find my son!"}])))
            told = module.call("preview", number=1, drop="2")[0]
            self.assertRegex(told, r"LEFT OUT, it doesn't work any more: write conversation marta_talk \(Marta\)\. .obody is called 'Marta'")
            module.yes()
            self.assertEqual([name for name in module.files() if name.endswith((".dlg", ".utc"))], [])

    def test_nothing_is_left_without_the_area(self):
        """The first step was taken out, and all others stood in it: IndexError, and the wish hung there"""
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")
            module.call("make_person", who="Marta, a cook", area="Hall")
            told = str(module.call("preview", number=1, drop="1"))
            self.assertIn("Preview 1 is gone, for nothing of the rest can stand without what was taken out", told)
            self.assertIn("LEFT OUT", told)
            self.assertIn("preview 2", str(module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")).lower())


if __name__ == "__main__":
    unittest.main()
