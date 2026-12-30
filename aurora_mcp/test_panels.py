"""Tests of what a window shows in which a person works on a module themselves (panels.py, asking.py), of undo, and of the calls that such a window makes. None of them needs the game"""
import functools
import hashlib
import json
import os
import re
import sys
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
import footprint  # noqa: E402
from nwn import gff  # noqa: E402
from nwn.types import FileMagic  # noqa: E402

import asking  # noqa: E402
import aurora_mcp  # noqa: E402
import browser  # noqa: E402
import byfiles  # noqa: E402
import checkup  # noqa: E402
import colortext  # noqa: E402
import creatures  # noqa: E402
import hakbox  # noqa: E402
import leadsto  # noqa: E402
import modfile  # noqa: E402
import module_check  # noqa: E402
import outlines  # noqa: E402
import ownsets  # noqa: E402
import panels  # noqa: E402
import paper  # noqa: E402
import test_castables  # noqa: E402
import test_sheets  # noqa: E402
import test_smallgame  # noqa: E402
import toolset  # noqa: E402
import turns  # noqa: E402
import ways  # noqa: E402
import whatswrong  # noqa: E402
import whole
import worlds  # noqa: E402
from module_check import load_gff, packed, read_module, variables_of  # noqa: E402

OPEN, CLOSE = aurora_mcp.open_module, aurora_mcp.close_toolset  # as they are for a user: a module on paper has a short way instead
MADE = (  # by the tools themselves
    ("new_area", {"name": "Hall", "tileset": "tkeep", "width": 6, "height": 6, "rooms": "an empty hall"}), ("place", {"area": "Hall", "things": [{"kind": "building", "what": "Exit 1", "x": 0, "y": 5}]}),
    ("place", {"area": "Hall", "things": [*({"what": "Chest", "x": x, "y": 25, "tag": "CHEST"} for x in (25, 35)), {"kind": "door", "what": "nw_door_normal", "x": 5, "y": 51, "tag": "GATE"},
                                          {"kind": "sound", "what": "Crow Caws", "x": 30, "y": 30}]}),
    ("make_person", {"who": "Ada: a commoner", "area": "Hall"}), ("make_script", {"name": "greet", "code": "void main()\n{\n    SpeakString(\"Hello\");\n}\n"}),
    ("write_conversation", {"name": "talk", "lines": [{"text": "Hello", "replies": [{"text": "Bye", "replies": []}]}], "speaker": "ADA"}),
    ("set_properties", {"what": "journal > RATS", "values": {"Name": "Rats in the cellar", "10": "Kill the rats.", "20 end": "They are dead."}}))
WAY = {"XOrientation": gff.Float(0), "YOrientation": gff.Float(1)}
SQUARE = gff.List([gff.Struct(3, X=gff.Float(x), Y=gff.Float(y), Z=gff.Float(0)) for x, y in ((0, 0), (0, 4), (4, 4), (4, 0))])
MORE = {  # what the made-up game has no blueprint for: {list: (number of its struct, fields)}
    "WaypointList": (5, dict(Tag=gff.CExoString("WP_WELL"), LocalizedName=whole.words("At the well"), TemplateResRef=gff.ResRef("nw_waypoint001"), Appearance=gff.Byte(1), HasMapNote=gff.Byte(0), **WAY)),
    "StoreList": (11, dict(Tag=gff.CExoString("SMITHY"), LocName=whole.words("The smithy"), ResRef=gff.ResRef("smithy"), MarkUp=gff.Int(120), MarkDown=gff.Int(60), StoreGold=gff.Int(-1), StoreList=gff.List([]), **WAY)),
    "TriggerList": (1, dict(Tag=gff.CExoString("ARCH"), LocalizedName=whole.words("Under the arch"), TemplateResRef=gff.ResRef("arch"), Type=gff.Int(0), Geometry=SQUARE)),
    "Encounter List": (7, dict(Tag=gff.CExoString("RATS"), LocalizedName=whole.words("Rats"), TemplateResRef=gff.ResRef("rats"), Active=gff.Byte(1), Difficulty=gff.Int(1), DifficultyIndex=gff.Int(1), RecCreatures=gff.Int(2), MaxCreatures=gff.Int(4), Geometry=SQUARE,
                                 SpawnPointList=gff.List([gff.Struct(5, X=gff.Float(31), Y=gff.Float(21), Z=gff.Float(0), Orientation=gff.Float(0))])))}


def game():
    """The made-up game, in which an item can have powers, and somebody can cast something and become a vampire"""
    small = test_sheets.with_powers(test_smallgame.world())
    small = small.with_files({name: data for name, data in test_sheets.GAME.items() if name.startswith(("crtemplates.", "tmlt_", "nw_hide_", "nw_claw."))})._replace(texts={**small.texts, **{n: words for n, words in test_sheets.TEXTS.items() if n < 3010}})
    return test_castables.with_magic(small)


def called(tool, /, along=None, **given):
    """What a call gives. along: what the program that calls says beside it"""
    said = aurora_mcp.mcp._tool_manager.get_tool(tool).fn(**given, **({"call": along} if along else {}))
    return said if isinstance(said, str) else "\n".join(one for one in said if isinstance(one, str))


def by_hand(words):
    """A call that says what the user has just done themselves"""
    return SimpleNamespace(request_context=SimpleNamespace(meta={"hand": words}), session=SimpleNamespace(client_params=SimpleNamespace(client_info=SimpleNamespace(name="a-window"))))


@functools.cache
def yard():
    """The bytes of a module with a bit of everything"""
    with paper.opened(test_smallgame.world()) as small:
        for tool, given in MADE:
            called(tool, **given)
        files = dict(small.check.kept)
        root, notes = (load_gff(files[f"hall.{ending}"])[0] for ending in ("git", "gic"))
        for name, (number, fields) in MORE.items():
            root[name] = gff.List([gff.Struct(number, XPosition=gff.Float(30), YPosition=gff.Float(20), ZPosition=gff.Float(0), **fields)])
            notes[name] = gff.List([gff.Struct(number, Comment=gff.CExoString(""))])
        for chest in root["Placeable List"]:
            chest |= {"LocName": whole.words("Chest"), "HasInventory": gff.Byte(1)}
        root["Placeable List"][1]["Tag"] = gff.CExoString("")  # not everything has a tag
        files |= {"hall.git": packed(root, FileMagic(b"GIT ")), "hall.gic": packed(notes, FileMagic(b"GIC "))}
        modfile.write(small.home / "yard.mod", files)
        return (small.home / "yard.mod").read_bytes()


def reads(give, *key):
    """What one of the resources gives"""
    return json.loads(give(*key))


class Window(unittest.TestCase):
    """A module that is open as our own toolset opens it: for files alone, and what comes from its window was done by the user's own hand"""
    def setUp(self):
        self.home = self.enterContext(paper.opened(test_smallgame.world())).home
        self.enterContext(mock.patch.object(toolset.Aurora, "lacking", return_value="nwtoolset.exe isn't at X."))
        self.enterContext(mock.patch.dict("os.environ", {"AURORA_TRIAL": "", "AURORA_HAND": "1"}))
        aurora_mcp.session = None
        (self.home / "modules" / "yard.mod").write_bytes(yard())
        OPEN("yard")
        self.file = aurora_mcp.session.module  # the copy in which is worked

    def sum(self):
        return hashlib.sha256(self.file.read_bytes()).hexdigest()

    def fields(self, key):
        """-> (all about it, {label: its field} of all tabs)"""
        about = reads(aurora_mcp.its_settings, key)
        self.assertNotIn("trouble", about, key)
        return about, {field["label"]: field for tab in about["tabs"] for field in tab["fields"]}

    def change(self, key, values, words="", along=None):
        """What the window does when somebody changes a field"""
        about = self.fields(key)[0]
        return called(about["tool"], along or by_hand(words or f"{about['title']}: {values}"), **about["given"], values=values)

    def chests(self):
        return load_gff(read_module(self.file)["hall.git"])[0]["Placeable List"]


class First(Window):
    """What the window shows before a module is open"""
    def test_the_modules_are_listed_and_a_copy_is_no_module_of_its_own(self):
        (self.home / "modules" / "other.mod").write_bytes(yard())
        with mock.patch.object(find_game, "is_game", lambda folder: True):
            said = reads(aurora_mcp.its_modules)
        self.assertEqual(said["folder"], str(self.home / "modules"))
        self.assertLessEqual({("yard", True), ("other", False)}, {(one["name"], "copy" in one) for one in said["modules"]})
        self.assertNotIn("yard_agent", {one["name"] for one in said["modules"]})
        self.assertEqual(said["update"], footprint.update())  # "about" stands below them

    def test_without_the_game_it_says_where_to_write_its_folder(self):
        with mock.patch.dict("os.environ", {"NWN_ROOT": str(self.home / "nowhere")}):
            said = reads(aurora_mcp.its_modules)
        self.assertRegex(said["lost"], r"^Neverwinter Nights: Enhanced Edition isn't where .*settings\.txt, and start this window again:$")
        with mock.patch.object(find_game, "SETTINGS", self.home / "settings.txt"):  # and it finds what was written like that
            (self.home / "settings.txt").write_text(said["line"], "utf-8")
            self.assertEqual([str(one) for one in find_game.told("game folder")], ["D:\\Games\\Neverwinter Nights"])


class Shown(Window):
    def test_the_module_comes_as_a_tree(self):
        """Also where nothing was ever drawn yet: what is remembered about the files needs its folder"""
        self.assertFalse((aurora_mcp.DATA / "stage").exists())
        tree = reads(aurora_mcp.its_tree)
        self.assertEqual((tree["name"], tree["copy"], [area["title"] for area in tree["areas"]], tree["undo"], tree["elsewhere"]), ("yard", True, ["Hall"], None, False))
        self.assertLessEqual({("creature", 0, "Ada"), ("placeable", 0, "Chest"), ("placeable", 1, "Chest"), ("waypoint", 0, "At the well"), ("store", 0, "The smithy"), ("trigger", 0, "Under the arch"),
                              ("encounter", 0, "Rats")}, {(kind, n, name) for kind, n, name, *_ in tree["areas"][0]["things"]})
        self.assertIn("greet.nss", [one[0] for one in tree["scripts"]])
        self.assertEqual(([one[0] for one in tree["talks"]], [one[0] for one in tree["quests"]], tree["factions"][:3]), (["talk.dlg"], ["RATS"], ["PC", "Hostile", "Commoner"]))
        self.assertIn(["ada.utc", "Ada", "ADA"], tree["blueprints"]["creature"])

    def test_what_is_shown_can_be_given_back_as_it_is(self):
        """A field that the window shows and the tool refuses is a trap: nobody could set it to that value again"""
        tree = reads(aurora_mcp.its_tree)
        things = {kind: n for kind, n, *_ in tree["areas"][0]["things"]}
        self.assertEqual(len(things), 8, things)
        for key in ("module", "area:hall", *(f"thing:hall/{kind}/{n}" for kind, n in things.items()), "blueprint:ada.utc", "faction:2", "quest:RATS"):
            with self.subTest(key):
                about, fields = self.fields(key)
                given = {label: field["now"] for label, field in fields.items() if field["kind"] not in ("said", "things", "variables", "several", "entries", "each", "worn", "powers") and label not in ("Size", "Mood")
                         and not (field["kind"] == "one" and not field["now"]) and not (field["kind"] == "list" and field["now"] in ("", None))}
                self.assertGreater(len(given), 3)
                self.change(key, given)
                self.assertEqual({label: field["now"] for label, field in self.fields(key)[1].items()}, {label: field["now"] for label, field in fields.items()})

    def test_what_several_things_have_in_common(self):
        about, fields = self.fields("things:hall/placeable/0.1")
        self.assertEqual((about["title"], about["tool"], about["given"]), ("2 placeables", "do_steps", {"each": ["hall > placeable/0", "hall > placeable/1"]}))
        self.assertEqual(([fields["Tag"][name] for name in ("now", "mixed")], fields["Name"]["now"], "mixed" in fields["Name"]), (["", True], "Chest", False))
        self.assertFalse({"X", "Facing", "Category", "Add Items"} & {*fields}, "each has a place and things of its own")
        self.change("thing:hall/placeable/0", {"Locked": True})
        self.assertEqual([self.fields("things:hall/placeable/0.1")[1]["Locked"][name] for name in ("now", "mixed")], [False, True])
        self.assertIn("Static", fields)  # a whole wood costs the players' computers less as part of the scenery
        about, fields = self.fields("things:hall/placeable/0.1+creature/0")
        self.assertEqual(about["title"], "2 placeables and 1 creature")
        self.assertIn("OnDeath", fields)
        self.assertNotIn("Locked", fields)
        self.assertIn("isn't in the module any more", reads(aurora_mcp.its_settings, "things:hall/placeable/0.9")["trouble"])

    def test_several_areas_and_several_blueprints_get_the_same_setting(self):
        self.change("area:hall", {"Copy To": "The Cellar"})
        code = next(area["code"] for area in reads(aurora_mcp.its_tree)["areas"] if area["code"] != "hall")
        about, fields = self.fields(f"areas:hall+{code}")
        self.assertEqual((about["title"], about["kind"], about["given"]), ("2 areas", "several", {"each": ["hall", code]}))
        self.assertEqual([fields["Name"][name] for name in ("now", "mixed")], ["", True])
        self.assertFalse({"Size", "Turn"} & {*fields}, "each area has a size of its own")
        steps = lambda about, values: [{**one, "values": values} if isinstance(one, dict) else {"tool": "set_properties", "what": one, "values": values} for one in about["given"]["each"]]
        called("do_steps", by_hand("2 areas"), steps=steps(about, {"No Rest": True, "Mood": "stormy night"}))
        for one in ("hall", code):
            self.assertIs(self.fields(f"area:{one}")[1]["No Rest"]["now"], True)
        self.assertEqual(self.fields(f"areas:hall+{code}")[1]["No Rest"].get("mixed"), None)
        called("edit_blueprint", by_hand("Bea"), name="Bea", kind="creature", copy_of="ada")
        about, fields = self.fields("blueprints:ada.utc+bea.utc")
        self.assertEqual(about["given"]["each"], [{"tool": "edit_blueprint", "name": "ada", "kind": "creature"}, {"tool": "edit_blueprint", "name": "bea", "kind": "creature"}])
        self.assertNotIn("Category", fields)
        called("do_steps", by_hand("2 blueprints"), steps=steps(about, {"Tag": "GUEST"}))
        self.assertEqual([self.fields(f"blueprint:{one}.utc")[1]["Tag"]["now"] for one in ("ada", "bea")], ["GUEST", "GUEST"])
        for gone in ("areas:hall+nowhere", "blueprints:ada.utc+nobody.utc"):
            self.assertIn("isn't in the module any more", reads(aurora_mcp.its_settings, gone)["trouble"])

    def test_what_players_read_can_have_colors(self):
        """The window has buttons for that above a text, and only where a player sees it: a color in a tag would be a fault"""
        for key, those in (("module", {"Name", "Description"}), ("area:hall", {"Name"}), ("thing:hall/placeable/0", {"Name", "Description"}), ("thing:hall/creature/0", {"First Name", "Last Name", "Description"}), ("quest:RATS", {"Name"})):
            self.assertEqual({label for label, field in self.fields(key)[1].items() if field.get("colors")}, those, key)
        rows = {name: (shade, kind) for name, shade, kind in reads(aurora_mcp.its_choices, "text colors")["rows"]}
        self.assertEqual((len(rows), rows["gold"], rows["emote"], rows["grey"][1]), (len(colortext.KNOWN), ("#f0c458", "color"), ("#d4bcfe", "style"), "also"))
        for name in ("The <gold>iron</gold> chest", "The <red>iron</red> chest", "The iron chest"):
            self.change("thing:hall/placeable/0", {"Name": name})
            self.assertEqual(self.fields("thing:hall/placeable/0")[1]["Name"]["now"], name)
            self.assertIn("The iron chest", [title for _, _, title, *_ in reads(aurora_mcp.its_tree)["areas"][0]["things"]])

    def test_a_table_that_is_missing_costs_only_its_own_setting(self):
        fields = self.fields("thing:hall/placeable/0")[1]
        self.assertNotIn("Trap Type", fields)  # the made-up game has no traps
        self.assertLessEqual({"Name", "Tag", "Locked", "Open Lock DC", "Is Trapped", "X", "Facing"}, fields.keys())

    def test_an_item_shows_what_it_is_made_of(self):
        """A sword has three parts, armor those of the body, a potion one picture. Settings of the others would be refused"""
        called("make_thing", what="a black leather armor", name="Old Leather")
        called("make_thing", what="a longsword", name="Old Sword")
        kinds = {title: file for file, title, _ in reads(aurora_mcp.its_tree)["blueprints"]["item"]}
        shown = {title: {field["label"] for tab in reads(aurora_mcp.its_settings, f"blueprint:{file}")["tabs"] if tab["name"] == "Appearance" for field in tab["fields"]} for title, file in kinds.items()}
        self.assertEqual({title: ("Top" in those, "Torso" in those, "Cloth 1" in those, "Appearance" in those) for title, those in shown.items() if title.startswith("Old")},
                         {"Old Leather": (False, True, True, False), "Old Sword": (True, False, False, False)})

    def test_a_long_list_comes_once_and_its_names_are_plain(self):
        long = {label: field for label, field in self.fields("area:hall")[1].items() if "from" in field and field["kind"] == "list"}
        self.assertTrue(long and not any("rows" in field for field in long.values()), long)
        for label, field in long.items():
            rows = reads(aurora_mcp.its_choices, field["from"])["rows"]
            self.assertTrue(len(rows) > asking.FEW or field.get("pictured") or label == "Tileset", label)  # a short one is by itself only if its pictures are to be seen, or if it takes long to find out
            self.assertEqual([row for row in rows if row[1] != row[1].strip()], [], label)
        self.assertEqual(reads(aurora_mcp.its_choices, self.fields("thing:hall/creature/0")[1]["Portrait"]["from"])["rows"][0][:2], [0, "None"])
        self.assertEqual([[row[0] for row in self.fields(key)[1][label]["rows"]][:2] for key, label in (("thing:hall/creature/0", "Faction"), ("thing:hall/placeable/0", "Belongs To Faction"))],
                         [["Hostile", "Commoner"], ["PC", "Hostile"]])  # a chest may be the players', somebody who is made may not
        self.assertIn("There is no list of nothing", reads(aurora_mcp.its_choices, "of nothing")["trouble"])
        classes = reads(aurora_mcp.its_choices, "classes")["rows"]
        self.assertIn(["Fighter", "Fighter", "Also for players"], classes)
        self.assertEqual(classes[-1], ["Commoner", "Commoner", "Only for creatures"])
        self.assertEqual(len(reads(aurora_mcp.its_choices, "colors of Hair")["colors"]), 176)

    def test_what_is_gone_says_so(self):
        for key in ("thing:hall/placeable/9", "area:nowhere", "blueprint:none.utc", "quest:NONE", "faction:77", "nothing"):
            with self.subTest(key):
                self.assertRegex(reads(aurora_mcp.its_settings, key)["trouble"], "isn't in the (module|journal) any more")
        CLOSE(True)
        self.assertEqual(reads(aurora_mcp.its_tree), {"trouble": "No module is open."})

    def test_a_place_is_drawn_and_each_thing_in_it_is_known(self):
        look = reads(aurora_mcp.its_look, "area:hall")
        self.assertTrue((Path(look["folder"]) / "scenes" / f"{look['scene']}.json").is_file())
        self.assertLessEqual({("creature", 0), ("placeable", 0), ("placeable", 1), ("door", 0)}, {(kind, n) for _, kind, n in look["things"]})
        self.assertEqual({mark["kind"] for mark in look["marks"]}, {"waypoint", "store", "trigger", "encounter", "sound"})
        self.assertEqual(reads(aurora_mcp.its_look, "area:hall")["scene"], look["scene"])  # nothing new, so the window has nothing to draw
        self.assertIn("parts", reads(aurora_mcp.its_page, "talk:talk.dlg"))

    def test_a_row_of_a_table_is_seen_before_somebody_chooses_it(self):
        """A portrait, a loading screen and what a creature, a placeable or a door looks like, while they are only names in a list"""
        def seen(key):
            look = reads(aurora_mcp.its_look, f"row:{key}")
            thing, = json.loads((Path(look["folder"]) / "scenes" / f"{look['scene']}.json").read_text("utf-8"))["things"]
            self.assertTrue((Path(look["folder"]) / (thing["model"] if "model" in thing else f"pictures/{thing['card']}")).is_file(), thing)
            return thing

        self.assertEqual(seen("loadscreens/3")["size"], [800, 256])  # as the game shows it, not folded as in its file
        self.assertEqual(seen("portraits/5")["name"], "po_wolf_l.tga")
        for key in ("placeables/3", "appearance/0", "genericdoors/0"):
            with self.subTest(key):
                self.assertIn("model", seen(key))
        for key in ("portraits/0", "portraits/1", "loadscreens/0", "tailmodel/0", "placeables/99999", "feat/1", "portraits", "portraits/x"):
            with self.subTest(key):
                self.assertRegex(reads(aurora_mcp.its_look, f"row:{key}")["trouble"], "There is no|There is nothing to see|has no")
        fields = {one["label"]: one for tab in reads(aurora_mcp.its_settings, "thing:hall/creature/0")["tabs"] for one in tab["fields"]}
        self.assertEqual({label: one["pictured"] for label, one in fields.items() if "pictured" in one}, {"Portrait": "portraits", "Appearance": "appearance", "Wings": "wingmodel", "Tail": "tailmodel"})

    def test_a_script_that_is_missing_can_be_taken_out_by_hand(self):
        """The check says so, and the list from which one chooses has nothing, too"""
        lost = lambda: [one for one in reads(aurora_mcp.its_faults, "own")["found"] if one["words"] == "The script gone_away is nowhere to be found, and is asked for in Hall, by Chest"]
        self.assertEqual(lost(), [])
        self.change("thing:hall/placeable/0", {"OnOpen": "gone_away"})
        self.assertEqual([(one["key"], one["tip"]) for one in lost()], [("thing:hall/placeable/0", "a click leads to what asks for it: choose another one there, or (none)")])
        field = self.fields("thing:hall/placeable/0")[1]["OnOpen"]
        self.assertEqual(reads(aurora_mcp.its_choices, field["from"])["rows"][0], ["", "(none)"])
        self.change("thing:hall/placeable/0", {"OnOpen": ""})
        self.assertEqual((lost(), self.fields("thing:hall/placeable/0")[1]["OnOpen"]["now"]), ([], ""))


class Readied(Window):
    """What the next change needs is got ready while nobody does anything. It changes nothing but how long that takes"""
    BARREL = {"area": "hall", "things": [{"kind": "placeable", "what": "Chest", "x": 45, "y": 45}]}

    def setUp(self):
        super().setUp()
        for name, now in (("game", ""), ("quiet", True)):  # whoever runs these tests may be playing meanwhile, or have other work at it
            self.enterContext(mock.patch.object(turns, name, return_value=now))

    def through(self, key):
        """-> (how many calls it took, the models that were named)"""
        at, calls, models = 0, 0, []
        while at is not None:
            got = reads(aurora_mcp.its_first_steps, f"{key}/{at}")
            self.assertTrue(got["next"] is None or got["next"] > at, got)
            at, calls, models = got["next"], calls + 1, models + got["models"]
        return calls, models

    def test_the_first_change_reads_no_table_any_more_and_gives_the_same_files(self):
        before = self.sum()
        hakbox.at_hand.clear()
        hakbox.apart.cache_clear()
        called("place", by_hand("Chest"), **self.BARREL)
        cold, needed = read_module(self.file), hakbox.apart.cache_info().misses
        called("open_module", module="yard", back_to="undo")
        self.assertEqual(self.sum(), before)
        hakbox.at_hand.clear()
        hakbox.apart.cache_clear()
        aurora_mcp.walk.forget()
        self.through("area:hall")
        self.assertEqual(self.sum(), before)
        known = hakbox.apart.cache_info().misses
        called("place", by_hand("Chest"), **self.BARREL)
        self.assertGreater(needed, 0)
        self.assertEqual(hakbox.apart.cache_info().misses, known, "a table that the first change needs is not in panels.TABLES")
        self.assertEqual(read_module(self.file), cold)

    def test_whoever_comes_with_an_encounter_is_drawn_before_it_is_there(self):
        fields = {"CreatureList": [{"ResRef": "nw_goblina"}, {"ResRef": "nw_goblina"}, {"ResRef": "nobody_has_it"}]}
        goblin = next(name for name in panels.hakbox.base() if name.endswith(".utc"))
        fields["CreatureList"][0]["ResRef"] = fields["CreatureList"][1]["ResRef"] = goblin[:-4]
        real = panels.scenes.Stage.fields
        with mock.patch.object(panels.scenes.Stage, "fields", lambda on, file: fields if file == "gang.ute" else real(on, file)):
            _, models = self.through("encounter:gang")
        self.assertEqual(len(models), 1)  # each of them once
        self.assertTrue((aurora_mcp.DATA / "stage" / models[0]).is_file())

    def test_everybody_goes_first(self):
        first = lambda: reads(aurora_mcp.its_first_steps, "area:hall/0")
        with mock.patch.object(panels, "ready", side_effect=AssertionError("it was not quiet")):
            with aurora_mcp.lock:
                self.assertEqual(first(), {"wait": True})
            with mock.patch.object(turns, "game", return_value="nwmain.exe"):
                self.assertEqual(first(), {"wait": True})
            with mock.patch.object(turns, "quiet", return_value=False):
                self.assertEqual(first(), {"wait": True})
        self.assertIn("next", first())

    def test_a_piece_that_fails_is_told_where_somebody_needs_it(self):
        with mock.patch.object(panels.hakbox, "read_table", side_effect=ValueError("no such table")):
            self.assertGreater(reads(aurora_mcp.its_first_steps, "area:hall/0")["next"] or 99, 0)
        self.assertIn("trouble", reads(aurora_mcp.its_first_steps, "area:no_such_place/0"))


class Changed(Window):
    def test_only_what_was_chosen_changes(self):
        """Two chests of one kind, and one of them has no tag: they are told apart by their number in the list"""
        for n in (0, 1):
            self.change(f"thing:hall/placeable/{n}", {"Name": f"Chest {n}", "Locked": True, "Open Lock DC": 20 + n})
        self.assertEqual([(creatures.called(one), str(one["Tag"]), int(one["Locked"]), int(one["OpenLockDC"])) for one in self.chests()], [("Chest 0", "CHEST", 1, 20), ("Chest 1", "", 1, 21)])
        with self.assertRaisesRegex(aurora_mcp.ToolError, "placeable/7"):
            called("set_properties", what="hall > placeable/7", values={"Name": "Nobody"})
        self.change("thing:hall/placeable/1", {"X": 25, "Y": 25})  # now both stand on one spot, as a candle does on a table
        self.change("thing:hall/placeable/1", {"Tag": "CANDLE"})
        self.assertEqual([str(one["Tag"]) for one in self.chests()], ["CHEST", "CANDLE"])

    def test_a_number_is_the_shape_of_a_hand_and_words_are_what_it_holds(self):
        """It also comes into the module in one go: what is seen of a person is written on paper, with nothing left for a window"""
        its = lambda: load_gff(read_module(self.file)["hall.git"])[0]["Creature List"][0]
        wears = its()["Equip_ItemList"]
        self.change("thing:hall/creature/0", {"Left Hand": 3, "Skin": 5})
        self.assertEqual(([int(its()[name]) for name in ("BodyPart_LHand", "BodyPart_RHand", "Color_Skin")], its()["Equip_ItemList"]), ([3, 1, 5], wears))

    def test_what_nobody_can_see_of_a_person_is_written_too(self):
        """A feat, their strength, their side: it said "Set and saved", and all of it was as before"""
        its = lambda: load_gff(read_module(self.file)["hall.git"])[0]["Creature List"][0]
        for label, value in (("Cleave", True), ("Strength", 17), ("Alignment", "Chaotic Evil"), ("Faction", "Hostile")):
            with self.subTest(label):
                before = {name: field["now"] for name, field in self.fields("thing:hall/creature/0")[1].items()}
                self.assertNotEqual(before.get(label), value)
                self.change("thing:hall/creature/0", {label: value, "Skin": 5})
                now = {name: field["now"] for name, field in self.fields("thing:hall/creature/0")[1].items()}
                self.assertEqual((value if label != "Cleave" else True, now["Skin"]), (now[label] if label != "Cleave" else 5 in [int(one["Feat"]) for one in its()["FeatList"]], 5))

    def test_whoever_gets_a_sword_can_hold_it(self):
        """The feat for it comes along, and the answer says what they hold"""
        key, needed = "thing:hall/creature/0", mock.patch.object(creatures, "feats_for", lambda item, haks=(): [5])
        about = self.fields(key)[0]
        with needed:
            self.assertIn("Set and saved: right hand: Longsword", called(about["tool"], by_hand("a sword"), **about["given"], wears=["right hand: nw_wswls001"]))
        self.assertEqual(([name for name, _ in self.fields(key)[1]["Feats"]["now"]], dict(self.fields(key)[1]["Wears"]["now"])["right hand"]), (["Armor", "Cleave"], "Longsword"))
        self.assertIn("right hand: nothing", called(about["tool"], by_hand("none"), **about["given"], wears=["no right hand"]))

    def test_one_change_is_one_step_and_undone_the_file_is_as_before(self):
        before, words = self.sum(), "Chest, Name: The old chest"
        self.change("thing:hall/placeable/0", {"Name": "The old chest"}, words)
        after = self.sum()
        self.assertNotEqual(before, after)
        self.assertEqual(reads(aurora_mcp.its_state), {"undo": words, "redo": None, "elsewhere": False, "others": []})
        self.assertEqual(OPEN("yard", back_to="undo")[0], f"Undone: {words}. All files are as they were before it. There is nothing more to undo.")
        self.assertEqual((self.sum(), reads(aurora_mcp.its_state)), (before, {"undo": None, "redo": words, "elsewhere": False, "others": []}))
        self.assertIn("Done again", OPEN("yard", back_to="redo")[0])
        self.assertEqual(self.sum(), after)
        with self.assertRaisesRegex(aurora_mcp.ToolError, r"^There is nothing to redo: .* none is left\. Nothing was changed\.$"):
            OPEN("yard", back_to="redo")

    def test_a_call_that_saves_more_than_once_is_one_step(self):
        before = self.sum()
        with mock.patch.object(aurora_mcp, "looks_first", lambda: False):
            called("do_steps", steps=[{"tool": "place", "area": "Hall", "things": [{"what": "Chest", "x": 25, "y": 35}]}, {"tool": "make_person", "who": "Bert: a commoner", "area": "Hall"},
                                      {"tool": "set_properties", "what": "module", "values": {"Name": "Another yard"}}])
        self.assertEqual(len(aurora_mcp.session.past), 1)
        OPEN("yard", back_to="undo")
        self.assertEqual(self.sum(), before)

    def test_what_was_undone_is_gone_after_another_change(self):
        for name in ("One", "Two"):
            self.change("thing:hall/placeable/0", {"Name": name}, name)
        OPEN("yard", back_to="undo")
        self.change("thing:hall/placeable/0", {"Name": "Three"}, "Three")
        self.assertEqual(reads(aurora_mcp.its_state), {"undo": "Three", "redo": None, "elsewhere": False, "others": []})
        OPEN("yard", back_to="undo")
        self.assertEqual((creatures.called(self.chests()[0]), reads(aurora_mcp.its_state)["undo"]), ("One", "One"))

    def test_only_so_many_steps_are_kept(self):
        with mock.patch.object(byfiles, "STEPS", 2):
            for name in ("One", "Two", "Three"):
                self.change("thing:hall/placeable/0", {"Name": name}, name)
        for _ in range(2):
            OPEN("yard", back_to="undo")
        self.assertEqual((creatures.called(self.chests()[0]), reads(aurora_mcp.its_state)), ("One", {"undo": None, "redo": "Two", "elsewhere": False, "others": []}))

    def test_what_another_program_has_written_is_never_written_over(self):
        """The same module may be open in an agent's server, too"""
        self.change("thing:hall/placeable/0", {"Name": "Mine"})
        files = read_module(self.file)
        files["theirs.nss"] = b"void main() {}"
        modfile.write(self.file, files)
        theirs = self.sum()
        self.assertTrue(reads(aurora_mcp.its_state)["elsewhere"])
        with self.assertRaisesRegex(aurora_mcp.ToolError, "another program has changed yard_agent.mod"):
            self.change("thing:hall/placeable/0", {"Name": "Mine again"})
        with self.assertRaisesRegex(aurora_mcp.ToolError, "another program has changed yard_agent.mod"):
            OPEN("yard", back_to="undo")
        self.assertEqual(self.sum(), theirs)
        CLOSE(False)  # what the page does when somebody says "Read it anew"
        OPEN("yard")
        self.assertEqual((self.sum(), "theirs.nss" in [row[0] for row in reads(aurora_mcp.its_tree)["scripts"]], creatures.called(self.chests()[0])), (theirs, True, "Mine"))

    def test_undo_needs_the_module_and_an_editor_that_knows_its_steps(self):
        with self.assertRaisesRegex(aurora_mcp.ToolError, "^other isn't open"):
            OPEN("other", back_to="undo")
        window = SimpleNamespace(module=self.file, editor=SimpleNamespace(title="the Aurora toolset"))
        with mock.patch.object(aurora_mcp, "session", window), self.assertRaisesRegex(aurora_mcp.ToolError, r"^the Aurora toolset keeps its own steps"):
            aurora_mcp.one_back(self.file, "undo")


class WithoutItsTileset(Window):
    """A module of somebody else opens without one of its haks. What the user changed in such an area by hand was thrown away, though nothing of it needs the tileset"""
    def test_what_needs_no_tileset_is_changed_all_the_same(self):
        ground, kind = load_gff(read_module(self.file)["hall.are"])
        ground["Tileset"] = gff.ResRef("not_here")
        aurora_mcp.handover.into_module(self.file, {"hall.are": packed(ground, kind)})
        aurora_mcp.session = None
        OPEN("yard")
        self.file = aurora_mcp.session.module
        change = lambda what, **values: called("set_properties", by_hand("x"), what=what, values=values)
        high = float(self.chests()[0]["Z"])
        change("hall > placeable/0", Variables="nSeen = 1")
        change("hall", Variables="nNight = 2")
        self.assertRegex(change("hall > placeable/0", X=12, Y=13), "LOOK: not_here.set wasn't found.*nobody knows how high the ground is")
        chest = self.chests()[0]
        self.assertEqual((variables_of(chest), float(chest["X"]), float(chest["Y"]), float(chest["Z"])), ({"nSeen": 1}, 12, 13, high))
        self.assertEqual(variables_of(load_gff(read_module(self.file)["hall.git"])[0]), {"nNight": 2})


class Chosen(unittest.TestCase):
    """What people choose from a list in the window, one after the other, and all else stays as it was"""
    def setUp(self):
        self.enterContext(paper.opened(game()))
        for tool, given in (("new_area", {"name": "Hall", "tileset": "tkeep", "width": 6, "height": 6, "rooms": "an empty hall"}), ("make_person", {"who": "Ada: a commoner", "area": "Hall"})):
            called(tool, **given)

    def now(self, label, key="blueprint:ada.utc"):
        return next(field for tab in asking.settings(key, aurora_mcp.session, ())["tabs"] for field in tab["fields"] if field["label"] == label)

    def rows(self, name):
        return [row[0] for row in asking.choices(name, aurora_mcp.session, ())["rows"]]

    def test_a_feat_comes_and_goes_by_its_name(self):
        had = [name for name, _ in self.now("Feats")["now"]]
        self.assertNotIn("Cleave", had)
        self.assertIn("Cleave", [row[0] for row in self.now("Feats")["rows"]])
        for on, those in ((True, sorted([*had, "Cleave"])), (False, had)):
            called("edit_blueprint", name="ada", kind="creature", values={"Cleave": on})
            self.assertEqual([name for name, _ in self.now("Feats")["now"]], those)

    def test_an_ability_once_more_with_each_click(self):
        self.assertEqual(self.now("Special Abilities")["rows"][0], ["Cone of Acid", "Cone of Acid"])
        for said, many in (("Cone of Acid 1", [1]), ("Cone of Acid 2", [2]), ("no Cone of Acid", [])):
            called("edit_blueprint", name="ada", kind="creature", values={"Special Abilities": said})
            self.assertEqual([row[2] for row in self.now("Special Abilities")["now"]], many)

    def test_spells_come_and_go_by_their_names_as_far_as_the_class_has_places(self):
        field = self.now("Spells")
        self.assertEqual((field["now"], self.rows(field["from"]), field["note"].split(". ")[0]), ([], [], "None of their classes casts"))  # a commoner
        called("edit_blueprint", name="ada", kind="creature", values={"Classes": "Wizard 5", "Intelligence": 12, "Spells": "Small Flame"})  # with the new levels in the same call
        field = self.now("Spells")
        self.assertEqual(field["now"], [["Small Flame", "Small Flame, level 1, 1 a day", 1]])
        self.assertEqual(self.rows(field["from"]), ["Ray of Light", "Small Flame", "Empowered Ray of Light"])
        self.assertIn("Wizard, level 5, prepares for a day: 0 of 3 of level 0, 1 of 3 of level 1, 0 of 1 of level 2. ", field["note"])
        area = next(key for key in aurora_mcp.session.check.files() if key.endswith(".git")).removesuffix(".git")
        said = called("set_properties", what=f"{area} > ADA", values={"Spells": "Small Flame 2, Empowered Ray of Light"})  # and who stands there
        self.assertIn("Spells = Small Flame 2, Empowered Ray of Light", said)
        self.assertIn("It needs the feat Dodge, which they have now", said)  # the made-up game asks for this one
        self.assertEqual([row[0] for row in self.now("Spells", f"thing:{area}/creature/0")["now"]], ["Small Flame", "Empowered Ray of Light"])
        self.assertEqual([row[2] for row in self.now("Spells")["now"]], [1])  # the one it was made from stays
        with self.assertRaisesRegex(aurora_mcp.ToolError, "Cone of Acid takes a place of level 5, and a Wizard of level 5 has places up to level 2"):
            called("edit_blueprint", name="ada", kind="creature", values={"Strength": 18, "Spells": "Cone of Acid"})
        self.assertNotEqual(self.now("Strength")["now"], 18)

    def test_somebody_is_made_into_a_vampire_and_then_a_lich(self):
        self.assertEqual(self.now("Template")["now"], "")
        self.assertEqual(self.rows("templates")[:2] + [name for name in self.rows("templates") if name.endswith(("Red", "Silver"))], ["Vampire", "Lich", "Half-Dragon, Red", "Half-Dragon, Silver"])
        strong = self.now("Strength")["now"]
        for said, those in (("Vampire", "Vampire"), ("Lich", "Vampire, Lich")):
            called("edit_blueprint", name="ada", kind="creature", values={"Template": said})
            self.assertEqual((self.now("Template")["now"], self.now("Template")["shown"]), (those, those))
        self.assertGreater(self.now("Strength")["now"], strong)

    def test_each_place_on_the_body_offers_what_fits_there(self):
        self.assertIn("nw_wswls001", self.rows("item for right hand"))
        self.assertNotIn("nw_wswls001", self.rows("item for chest"))
        chest = dict(self.now("Wears")["now"])["chest"]
        for wears, there in (("right hand: nw_wswls001", {"chest": chest, "right hand": "Longsword"}), ("no right hand", {"chest": chest})):
            called("edit_blueprint", name="ada", kind="creature", wears=[wears])
            self.assertEqual(dict(self.now("Wears")["now"]), there)
        with self.assertRaisesRegex(ValueError, "no place 'nose'"):
            self.rows("item for nose")

    def test_the_backpack_is_beside_what_they_wear(self):
        for key, tool, given in (("blueprint:ada.utc", "edit_blueprint", {"name": "ada", "kind": "creature"}), ("thing:hall/creature/0", "set_properties", {"what": "hall > creature/0"})):
            with self.subTest(key):
                its = lambda: {tab["name"]: [field for field in tab["fields"] if field["label"] == "Add Items"] for tab in asking.settings(key, aurora_mcp.session, ())["tabs"]}
                self.assertEqual(([name for name, those in its().items() if those], its()["Inventory"][0]["title"]), (["Inventory"], "Carries"))
                self.assertEqual([field["label"] for tab in asking.settings(key, aurora_mcp.session, ())["tabs"] if tab["name"] == "Inventory" for field in tab["fields"]], ["Wears", "Add Items", *(["By Chance"] if key.startswith("thing:") else [])])
                called(tool, **given, values={"Add Items": "nw_wswdg001"})
                self.assertEqual([row[:3] for row in its()["Inventory"][0]["now"]], [["nw_wswdg001", "Dagger", 1]])
                called(tool, **given, values={its()["Inventory"][0]["gone"]: "nw_wswdg001"})
                self.assertEqual(its()["Inventory"][0]["now"], [])

    def test_the_powers_of_an_item(self):
        called("edit_blueprint", name="blade", kind="item", copy_of="nw_wswls001", values={"Name": "Blade"})
        its = self.now("Properties", "blueprint:blade.uti")
        self.assertEqual((its["kind"], its["now"]), ("powers", []))
        self.assertEqual(self.rows(f"powers of {its['base']}"), ["Damage Bonus > Cold", "Damage Bonus > Fire", "Haste"])
        self.assertEqual(self.rows(f"powers of {its['base']} > Damage Bonus > Cold"), ["2 Damage", "1d6 Damage"])
        self.assertEqual(self.rows(f"powers of {its['base']} > Haste"), [])
        called("edit_blueprint", name="blade", kind="item", effects=[{"effect": "Damage Bonus > Cold", "value": "1d6 Damage"}])
        called("edit_blueprint", name="blade", kind="item", effects=[{"effect": "Haste"}])
        there = [name for name, _ in self.now("Properties", "blueprint:blade.uti")["now"]]
        self.assertEqual(there, ["Damage Bonus : Cold [1d6 Damage]", "Haste"])
        called("edit_blueprint", name="blade", kind="item", remove_effects=[there[0]])
        self.assertEqual(self.now("Properties", "blueprint:blade.uti")["now"], [["Haste", "Haste"]])
        with self.assertRaisesRegex(ValueError, "has no power Flying"):
            self.rows(f"powers of {its['base']} > Flying")


class Walked(Window):
    def test_where_one_can_walk_is_told_with_what_no_way_leads_to(self):
        """The made-up hall has a floor that is reached from its door, and all of it lies inside of the area"""
        its = reads(aurora_mcp.its_choices, "ways of hall")
        self.assertGreater(len(its["there"]), 300)
        for name in ("there", "cut"):
            self.assertEqual(len(its[name]) % 3, 0)
            self.assertTrue(all(0 < one < 60 for n, one in enumerate(its[name]) if n % 3 < 2), name)
        few = ways.Ways(aurora_mcp.jobs().ground("hall"), [(25.0, 25.0)]).map(most=100)
        self.assertLessEqual((len(few["there"]) + len(few["cut"])) // 3, 144)

    def test_who_plays_gets_the_ground_with_what_stands_on_it(self):
        """The same ground, what blocks the way with its size, what can be used, and where doors lead that go into another area"""
        its = reads(aurora_mcp.its_choices, "floor of hall")
        self.assertEqual(its["there"], reads(aurora_mcp.its_choices, "ways of hall")["there"])
        ada = next(one for one in its["things"] if one[0] == "creature/0")
        self.assertEqual((ada[4:], [one[0] for one in its["things"] if one[0].startswith("door/")]), ([-0.5, -0.5, 0.5, 0.5], ["door/0", "door/1"]))
        self.assertEqual((its["uses"], its["leads"]), (["creature/0", "door/0", "door/1"], {}))  # both chests are only decoration
        self.change("thing:hall/placeable/0", {"Useable": True, "Static": False})
        self.assertIn("placeable/0", reads(aurora_mcp.its_choices, "floor of hall")["uses"])

    def test_who_plays_has_a_body_that_walks(self):
        its = reads(aurora_mcp.its_look, "player:")
        scene = json.loads((Path(its["folder"]) / "scenes" / f"{its['scene']}.json").read_text("utf-8"))
        body, = scene["things"]
        self.assertEqual(body["start"], "pause1")
        self.assertLessEqual({"pause1", "walk"}, {name for name in self.moves(Path(its["folder"]) / body["model"])})
        ada = reads(aurora_mcp.its_look, "player:ada")  # or one of the module
        self.assertNotEqual(ada["scene"], its["scene"])

    def moves(self, path):
        """The movements of a model that the page gets"""
        data = path.read_bytes()
        return [one["name"] for one in json.loads(data[20:20 + int.from_bytes(data[12:16], "little")])["animations"]]

    def test_a_door_into_another_area_says_which(self):
        files = dict(read_module(self.file))
        for name, title, tag in (("hall", "The hall", "UP"), ("cellar", "The cellar", "DOWN")):
            root, form = load_gff(files["hall.git"])
            root["Door List"][0].update(Tag=gff.CExoString(tag), LinkedTo=gff.CExoString({"UP": "DOWN", "DOWN": "UP"}[tag]), LinkedToFlags=gff.Byte(1))
            root["Door List"][1].update(LinkedTo=gff.CExoString(tag), LinkedToFlags=gff.Byte(1))  # only to the other door of the same area
            place, kind = load_gff(files["hall.are"])
            place["Name"] = creatures.text(title)
            files |= {f"{name}.git": packed(root, form), f"{name}.are": packed(place, kind)}
        self.assertEqual([leadsto.goals(files, name) for name in ("hall", "cellar")], [{"door/0": "The cellar"}, {"door/0": "The hall"}])


class Everywhere(Window):
    """A text in all of the module, and another one in its place"""
    WORDS = "The Old Mill burns"

    def setUp(self):
        super().setUp()
        self.change("area:hall", {"Name": "Old Mill"})
        self.change("module", {"Description": "It begins at the Old Mill."})
        self.change("thing:hall/placeable/0", {"Tag": "MILL", "Description": f"{self.WORDS}. The old mill, the Old Millers."})
        self.change("thing:hall/placeable/1", {"Tag": "MILL_2"})
        called("set_properties", by_hand("x"), what="journal > RATS", values={"Name": "Rats in the Old Mill"})
        called("set_properties", by_hand("x"), what="conversation > talk > 1", values={"Text": self.WORDS})
        called("make_script", by_hand("x"), name="burn", code=f'void main()\n{{\n    SpeakString("{self.WORDS}");\n    object oMill = GetObjectByTag("MILL");\n}}\n')

    def test_each_place_is_named_as_the_window_calls_it(self):
        rows = reads(aurora_mcp.its_choices, "texts with old mill")
        its = {(key, what) for key, what, *_ in rows["rows"]}
        self.assertLessEqual({("module", "description"), ("area:hall", "name"), ("thing:hall/placeable/0", "description"), ("quest:RATS", "name"), ("line:talk.dlg/1", "line"), ("script:burn.nss", "line 3")}, its)
        self.assertEqual(rows["many"], len(rows["rows"]))
        for key, *_ in rows["rows"]:
            with self.subTest(key):
                self.assertNotIn("trouble", reads(aurora_mcp.its_settings, key))
        self.assertIn("burn.nss: line 3: …SpeakString", called("look_up", question="Old Mill", where="module"))
        self.assertIn("Nothing in the module contains", called("look_up", question="zeppelin", where="module"))

    def test_another_name_goes_into_all_of_it_with_one_undo(self):
        before = read_module(self.file)
        said = called("set_properties", by_hand("Old Mill is New Mill"), what="everywhere", values={"Old Mill": "New Mill"})
        files = read_module(self.file)
        self.assertRegex(said, "'Old Mill' is 'New Mill' now in 6 places: .*hall.are.*burn.nss")
        self.assertIn("LOOK: in 1 texts it stands otherwise written", said)
        self.assertIn("The New Mill burns. The old mill, the Old Millers.", str(load_gff(files["hall.git"])[0]["Placeable List"][0]["Description"]))
        self.assertIn(b"The New Mill burns", files["burn.nss"])
        self.assertNotEqual(files["burn.ncs"], before["burn.ncs"], "what the game runs says it, too")
        called("open_module", module="yard", back_to="undo")
        self.assertEqual(read_module(self.file), before)

    def test_a_tag_is_changed_only_where_it_is_all_of_it_and_in_the_scripts(self):
        called("set_properties", by_hand("x"), what="everywhere", values={"MILL": "TOWER"})
        self.assertEqual([str(one["Tag"]) for one in self.chests()], ["TOWER", "MILL_2"])
        self.assertIn(b'GetObjectByTag("TOWER")', read_module(self.file)["burn.nss"])

    def test_what_stands_nowhere_changes_nothing(self):
        before = self.sum()
        for old in ("old mil", "x", "yard.hak"):
            with self.subTest(old), self.assertRaisesRegex(aurora_mcp.ToolError, "Nothing was changed"):
                called("set_properties", by_hand("x"), what="everywhere", values={old: "New"})
        self.assertEqual(self.sum(), before)


class Files(Window):
    """The module under another name, how it was earlier, and .erf files in and out"""
    def asked(self, name):
        said = reads(aurora_mcp.its_choices, name)
        self.assertNotIn("trouble", said)
        return said

    def test_all_of_it_under_another_name(self):
        """A second module, which nobody has to put together by hand. The first stays open, and one that is there is never written over"""
        worlds.write(worlds.World("yard", [worlds.Line("light", "always foggy")]))
        self.assertIn("All of it is in Yard by night.mod, too", called("save_module", by_hand("x"), name="Yard by night"))
        twin = self.home / "modules" / "Yard by night.mod"
        self.assertEqual(read_module(twin), read_module(self.file))
        self.assertEqual([line.text for line in worlds.read("Yard by night").lines], ["always foggy"])
        self.assertEqual(aurora_mcp.session.module, self.file)
        for name, why in (("Yard by night", "There is a module Yard by night already"), ("yard", "There is a module yard already"), ("a/b", "can't be called"), ("x_agent", "can't be called"), ("y" * 33, "32 letters at most")):
            with self.subTest(name), self.assertRaisesRegex(aurora_mcp.ToolError, why):
                called("save_module", by_hand("x"), name=name)
        self.assertEqual({one.name for one in twin.parent.iterdir() if one.suffix in (".mod", ".partial")}, {"on_paper.mod", "yard.mod", "yard_agent.mod", twin.name})
        OPEN("Yard by night")
        self.assertEqual(aurora_mcp.session.module.name, "Yard by night_agent.mod")

    def test_words_float_over_a_sign_and_the_sign_says_them(self):
        """A sign had its words, and nothing began to say them when a player clicked it"""
        sign, says = "hall/placeable/1", lambda: load_gff(read_module(self.file)["hall.git"])[0]["Placeable List"][1]
        self.assertEqual(self.fields(f"thing:{sign}")[1]["Popup Text"]["now"], "")
        self.change(f"thing:{sign}", {"Has Inventory": False})
        self.change(f"thing:{sign}", {"Popup Text": "The mill is closed."})
        name = str(says()["Conversation"])
        self.assertEqual((str(says()["OnUsed"]), int(says()["Useable"]), int(says()["Static"])), ("nw_g0_convplac", 1, 0))
        self.assertEqual(self.fields(f"thing:{sign}")[1]["Popup Text"]["now"], "The mill is closed.")
        self.change(f"thing:{sign}", {"Popup Text": "Open again!"})
        self.assertEqual((str(says()["Conversation"]), self.fields(f"thing:{sign}")[1]["Popup Text"]["now"]), (name, "Open again!"))  # its own, and no second one
        self.change(f"thing:{sign}", {"Popup Text": ""})
        self.assertEqual((str(says()["Conversation"]), str(says()["OnUsed"]), f"{name}.dlg" in read_module(self.file)), ("", "", False))
        called("write_conversation", by_hand("x"), name="ada_talks", lines=[{"text": "Hello.", "replies": [{"text": "Bye."}]}], speaker="Ada")
        with self.assertRaisesRegex(Exception, "more than one sentence"):
            self.change("thing:hall/creature/0", {"Popup Text": "Hm."})
        door = "hall/door/0"
        self.assertRegex(called("set_properties", by_hand("x"), what="hall > door/0", values={"Popup Text": "It is locked from the inside."}), "a click runs its script au_barred already")
        called("set_properties", by_hand("x"), what="hall > door/0", values={"Popup Text": "", "OnFailToOpen": "", "Locked": False})
        self.assertRegex(called("set_properties", by_hand("x"), what="hall > door/0", values={"Popup Text": "It is locked from the inside."}), "this one isn't locked")
        its = load_gff(read_module(self.file)["hall.git"])[0]["Door List"][0]
        self.assertEqual(str(its["OnFailToOpen"]), "nw_od_feedback1")
        for wrong in ("x" * 301,):
            with self.assertRaisesRegex(Exception, "too many"):
                self.change(f"thing:{sign}", {"Popup Text": wrong})

    def test_several_things_stand_in_a_row_and_one_is_fixed_in_place(self):
        """An agent could only move one after the other to numbers of its own, and anybody could move the throne by accident"""
        there = lambda: [(round(float(one["X"]), 2), round(float(one["Y"]), 2)) for one in load_gff(read_module(self.file)["hall.git"])[0]["Placeable List"]]
        was = there()
        self.assertEqual(len(was), 2)
        said = called("set_properties", by_hand("x"), what="hall > placeable/0; placeable/1", values={"Arrange": "in one row, facing one way", "Plot": True})
        now, along = there(), 0 if abs(was[0][0] - was[1][0]) >= abs(was[0][1] - was[1][1]) else 1
        self.assertEqual((now[1], now[0][along], now[0][1 - along]), (was[1], was[0][along], was[1][1 - along]), said)
        self.assertEqual([int(one["Plot"]) for one in load_gff(read_module(self.file)["hall.git"])[0]["Placeable List"]], [1, 1])
        self.assertFalse(self.fields("thing:hall/placeable/0")[1]["Fixed in Place"]["now"])
        self.change("thing:hall/placeable/0", {"Fixed in Place": True})
        self.assertTrue(self.fields("thing:hall/placeable/0")[1]["Fixed in Place"]["now"])
        self.assertEqual([len(one) for one in panels.standing(read_module(self.file)["hall.git"]) if one[0] == "placeable"], [8, 7])
        for what, values in (("placeable/0", {"X": 5}), ("placeable/0", {"Remove": True}), ("placeable/0; placeable/1", {"Facing": 90})):
            with self.subTest(what), self.assertRaisesRegex(Exception, "is fixed in place"):
                called("set_properties", by_hand("x"), what=f"hall > {what}", values=values)
        self.assertEqual(there(), now, "half a step is none")
        called("set_properties", by_hand("x"), what="hall > placeable/0", values={"Copy To": "12, 12"})
        self.assertEqual([len(one) for one in panels.standing(read_module(self.file)["hall.git"]) if one[0] == "placeable"], [8, 7, 7], "another one like it can be moved")
        called("edit_blueprint", by_hand("x"), name="our_chest", copy_of="hall > placeable/0")
        self.assertNotIn("AU_FIXED", variables_of(load_gff(read_module(self.file)["our_chest.utp"])[0]))
        called("set_properties", by_hand("x"), what="hall > placeable/0", values={"Fixed in Place": False, "X": 8})
        self.assertEqual(there()[0][0], 8)
        with self.assertRaisesRegex(Exception, "stays in its doorway"):
            called("set_properties", by_hand("x"), what="hall > door/0; placeable/1", values={"Arrange": "in one row"})
        called("set_properties", by_hand("x"), what="hall > placeable/0; placeable/2", values={"Remove": True})
        self.assertEqual(len(there()), 1)

    def test_one_call_moves_a_thing_and_fixes_it_there(self):
        """It was fixed first, and then the rest of the same call was refused. One that was fixed before moved without a word if the call said once more that it is"""
        chest, its = "hall > placeable/0", lambda: self.chests()[0]
        put = lambda what=chest, **values: called("set_properties", by_hand("x"), what=what, values=values)
        now = lambda: (round(float(its()["X"]), 2), variables_of(its()).get("AU_FIXED"))
        put(**{"Fixed in Place": True, "X": 20, "Plot": True})
        self.assertEqual((now(), int(its()["Plot"])), ((20, 1), 1))
        for values in ({"Fixed in Place": True, "X": 5}, {"fixed": "yes", "X": 5}, {"X": 5}):
            with self.subTest(values), self.assertRaisesRegex(Exception, "is fixed in place: .* Nothing was changed"):
                put(**values)
        self.assertEqual(now(), (20, 1))
        put(**{"X": 8, "Fixed in Place": False})
        self.assertEqual(now(), (8, None))
        with self.assertRaisesRegex(Exception, "Nothing was changed"):
            put(**{"Fixed in Place": True, "X": 9, "By Chance": "a thing that nobody has"})
        self.assertEqual(now(), (8, None), "half a step is none")
        put("hall > placeable/0; placeable/1", **{"Fixed in Place": True, "Facing": 90})
        self.assertEqual([variables_of(one).get("AU_FIXED") for one in self.chests()], [1, 1])

    def test_what_is_fixed_stays_and_the_others_line_up_without_it(self):
        """One fixed chair, and the whole row was refused"""
        chest = "hall > placeable/0"
        for spot in ("12, 12", "14, 17", "21, 13"):
            called("set_properties", by_hand("x"), what=chest, values={"Copy To": spot})
        called("set_properties", by_hand("x"), what=chest, values={"Fixed in Place": True})
        there = lambda: [(round(float(one["X"]), 2), round(float(one["Y"]), 2)) for one in self.chests()]
        was, all_of_them = there(), "hall > placeable/0; placeable/2; placeable/3; placeable/4"
        said = called("set_properties", by_hand("x"), what=all_of_them, values={"Arrange": "in one row"})
        self.assertEqual(there(), [was[0], was[1], (12, 13), (14, 13), (21, 13)], said)
        self.assertIn("Chest is fixed in place and stays as it stands", said)
        self.assertIn("fixed in place and stays", called("set_properties", by_hand("x"), what=all_of_them, values={"Arrange": "in one row"}))
        with self.assertRaisesRegex(Exception, "Chest is fixed in place and stays as it stands. It takes two others or more to arrange them. Nothing was changed"):
            called("set_properties", by_hand("x"), what="hall > placeable/0; placeable/2", values={"Arrange": "in one row"})
        called("set_properties", by_hand("x"), what=all_of_them, values={"Arrange": "in one row", "Fixed in Place": False})
        self.assertEqual(there()[0], (was[0][0], 13))

    def test_a_thing_that_is_named_twice_in_one_call_is_told(self):
        """An agent got "StopIteration" and nothing else"""
        put = lambda what: called("set_properties", by_hand("x"), what=f"hall > {what}", values={"Plot": True})
        before = self.sum()
        for what in ("CHEST; placeable/0", "placeable/0; CHEST", "CHEST at 25, 25; CHEST at 26, 25"):
            with self.subTest(what), self.assertRaisesRegex(Exception, f"{what.split('; ')[1]} in Hall is named twice: each of them once. Nothing was changed"):
                put(what)
        self.assertEqual(self.sum(), before)
        self.assertEqual(put("placeable/0; placeable/0").count("Plot = True"), 1)  # the very same words are one thing

    def test_a_step_that_is_refused_in_its_middle_leaves_nothing_on_the_disk(self):
        """"Nothing was changed", and the file had two of three: what was taken back was only what this program had in mind"""
        before, undo = self.sum(), aurora_mcp.session.can("undo")
        for what, values, why in (("placeable/0; creature/0; door/0", {"By Chance": "2 of: nw_wswdg001"}, "not in a door"), ("placeable/0", {"By Chance": "2 of: nw_wswdg001", "Plot": True, "Hit Points": "many"}, "Hit Points"),
                                  ("placeable/0", {"Copy To": "12, 12", "Hit Points": "many"}, "Hit Points"), ("trigger/0", {"Corners": "20, 20; 24, 20; 24, 24", "Load": "all"}, "Load")):
            with self.subTest(what), self.assertRaisesRegex(Exception, why):
                called("set_properties", by_hand("x"), what=f"hall > {what}", values=values)
            self.assertEqual((self.sum(), aurora_mcp.session.can("undo")), (before, undo), what)

    def test_a_chest_and_a_guard_hold_things_by_chance(self):
        """Aurora has a window for such a list, and the game never did anything with it"""
        chest, its = "hall/placeable/0", lambda: load_gff(read_module(self.file)["hall.git"])[0]["Placeable List"][0]
        self.assertIsNone(self.fields(f"thing:{chest}")[1]["By Chance"]["now"])
        said = called("set_properties", by_hand("x"), what="hall > placeable/0", values={"By Chance": "2 of: nw_wswdg001 x3; up to 20 gold; again after 10 minutes"})
        self.assertIn("by chance: 2 of: ", said)
        now = self.fields(f"thing:{chest}")[1]["By Chance"]
        self.assertEqual((now["now"]["items"][0][0], now["now"]["items"][0][2], now["now"]["many"], now["now"]["gold"], now["now"]["again"], now["fills"]), ("nw_wswdg001", 3, 2, 20, 10, True))
        self.assertEqual((str(its()["OnOpen"]), str(its()["OnDeath"]), {"au_bychance.nss", "au_bychance.ncs"} <= {*read_module(self.file)}), ("au_bychance", "au_bychance", True))
        with self.assertRaisesRegex(Exception, "Nothing was changed"):
            self.change(f"thing:{chest}", {"By Chance": "2 of: a thing that nobody has"})
        self.assertEqual(self.fields(f"thing:{chest}")[1]["By Chance"]["now"], now["now"])
        self.change(f"thing:{chest}", {"By Chance": "none"})
        self.assertEqual((str(its()["OnOpen"]), self.fields(f"thing:{chest}")[1]["By Chance"]["now"]), ("", None))
        called("set_properties", by_hand("x"), what="hall > creature/0", values={"By Chance": "nw_wswdg001; in 50 %"})
        self.assertEqual((self.fields("thing:hall/creature/0")[1]["By Chance"]["now"]["in"], self.fields("thing:hall/creature/0")[1]["By Chance"]["fills"]), (50, False))
        self.assertNotIn("By Chance", self.fields("thing:hall/door/0")[1])

    def test_a_script_that_is_put_at_a_filled_chest_runs_behind_the_one_that_fills_it(self):
        """It took its place, and the chest was empty from then on, without a word"""
        chest, its = "hall > placeable/0", lambda: load_gff(read_module(self.file)["hall.git"])[0]["Placeable List"][0]
        put = lambda script: called("set_properties", by_hand("x"), what=chest, values={"OnOpen": script})
        called("set_properties", by_hand("x"), what=chest, values={"By Chance": "2 of: nw_wswdg001"})
        for script, row in (("greet", ["greet"]), ("", []), ("au_bychance", []), ("greet", ["greet"])):
            said = put(script)
            self.assertEqual((module_check.scripts_of(its(), "OnOpen"), "au_bychance stays at OnOpen" in said), (["au_bychance", *row], script != "au_bychance"), said)
        called("edit_blueprint", by_hand("x"), name="Full chest", copy_of=chest)
        said = called("edit_blueprint", by_hand("x"), name="full_chest", kind="placeable", values={"OnOpen": "hello"})
        self.assertIn("au_bychance stays at OnOpen and runs hello first", said)
        self.assertEqual(module_check.scripts_of(load_gff(read_module(self.file)["full_chest.utp"])[0], "OnOpen"), ["au_bychance", "hello"])
        called("set_properties", by_hand("x"), what=chest, values={"By Chance": "none"})
        self.assertEqual(module_check.scripts_of(its(), "OnOpen"), ["greet"])

    def test_so_do_those_of_an_area_and_of_the_module(self):
        """What an area keeps stands in its other file"""
        kept = aurora_mcp.session.check.kept
        with mock.patch.object(module_check, "CHAINS", [*module_check.CHAINS, {"au_first": "AU_FIRST_NEXT"}]):
            for file, event, beside in (("module.ifo", "Mod_OnClientEntr", None), ("hall.are", "OnEnter", "hall.git")):
                (root, form), (keeps, its) = load_gff(kept[file]), load_gff(kept[beside or file])
                module_check.in_front(root, event, "au_first", keeps if beside else None)
                kept |= {file: packed(root, form), **({beside: packed(keeps, its)} if beside else {})}
            aurora_mcp.session.save()
            for what, label, file, event, beside in (("module", "OnClientEnter", "module.ifo", "Mod_OnClientEntr", None), ("hall", "OnEnter", "hall.are", "OnEnter", "hall.git")):
                for script, row in (("greet", ["au_first", "greet"]), ("", ["au_first"])):
                    self.assertIn("au_first stays at ", called("set_properties", by_hand("x"), what=what, values={label: script}))
                    files = read_module(self.file)
                    self.assertEqual(module_check.scripts_of(load_gff(files[file])[0], event, load_gff(files[beside])[0] if beside else None), row)
            self.assertNotIn("VarTable", load_gff(files["hall.are"])[0])

    def test_a_thing_that_got_a_conversation_begins_it_when_somebody_clicks_it(self):
        self.change("thing:hall/placeable/0", {"Tag": "ORACLE", "Has Inventory": False})
        said = called("write_conversation", by_hand("x"), name="oracle", lines=[{"text": "Ask.", "replies": [{"text": "Who are you?"}]}], speaker="ORACLE")
        its = load_gff(read_module(self.file)["hall.git"])[0]["Placeable List"][0]
        self.assertEqual((str(its["Conversation"]), str(its["OnUsed"]), int(its["Useable"]), int(its["Static"])), ("oracle", "nw_g0_convplac", 1, 0), said)

    def test_two_doors_lead_to_each_other_with_one_choice(self):
        """Whoever chooses a door from a list needn't know that the game goes by tags, and that two doors with the same one lead nobody anywhere"""
        for n in range(2):
            self.change(f"thing:hall/door/{n}", {"Tag": "GATE"})

        def doors():
            return [(str(one["Tag"]), str(one.get("LinkedTo", "")), int(one.get("LinkedToFlags", 0))) for one in load_gff(read_module(self.file)["hall.git"])[0]["Door List"]]
        twins = [n for n, (tag, _, _) in enumerate(doors()) if tag == "GATE"]
        self.assertEqual(len(twins), 2)
        here, there = (f"hall/door/{n}" for n in twins)
        rows = {row[0]: row for row in self.asked(f"ways from {here}")["rows"]}
        doorway = load_gff(read_module(self.file)["hall.git"])[0]["Door List"][twins[1]]
        self.assertEqual((rows[""][1], rows[there][2]), ("Nowhere", f"Hall at {', '.join(f'{doorway[axis]:.0f}' for axis in 'XY')}, leads nowhere yet"))  # its place, for two that are called alike
        self.assertNotIn(here, rows)
        self.assertNotIn("hall/trigger/0", rows)  # it leads nobody anywhere
        made = self.asked(f"join {here} with {there}")
        self.assertEqual([step["tool"] for step in made["steps"]], ["set_properties", "set_properties", "link_areas"])
        self.assertRegex(made["says"], "leads to .* in Hall and back")
        self.change(f"thing:{there}", {"Tag": "nw_door_normal"})  # as it is placed. The next one of its kind has it, too, so it gets another
        self.assertIn(there.replace("/", " > ", 1), [step.get("what") for step in self.asked(f"join {here} with {there}")["steps"]])
        self.change(f"thing:{there}", {"Tag": "GATE"})
        called("do_steps", by_hand("x"), steps=made["steps"])
        (one, to, _), (other, back, _) = (doors()[n] for n in twins)
        self.assertEqual((to, back, len({one, other})), (other, one, 2))
        self.assertEqual(self.asked(f"ways from {here}")["now"], there)
        self.assertEqual([step["tool"] for step in self.asked(f"join {here} with {there}")["steps"]], ["link_areas"])  # each has a tag of its own by now
        called("do_steps", by_hand("x"), steps=self.asked(f"join {here} with hall/waypoint/0")["steps"])
        self.assertEqual(doors()[twins[0]][1:], ("WP_WELL", 2))
        self.assertEqual(self.asked(f"ways from {here}")["now"], "hall/waypoint/0")
        called("do_steps", by_hand("x"), steps=self.asked(f"join {here} with ")["steps"])
        self.assertEqual((doors()[twins[0]][1:], self.asked(f"ways from {here}")["now"]), (("", 0), ""))
        for asked in ("ways from hall/door/99", "ways from hall/waypoint/0", f"join {here} with hall/door/99", f"join {here} with {here}"):
            with self.subTest(asked):
                self.assertIn("is no door", reads(aurora_mcp.its_choices, asked)["trouble"])

    def test_an_earlier_state_says_what_has_changed_since_and_comes_back(self):
        moment = self.asked("earlier")["rows"][0][0]
        before = read_module(self.file)
        self.assertEqual(self.asked(f"since {moment}")["lines"], [])
        self.change("area:hall", {"Name": "Great Hall"})
        self.change("thing:hall/placeable/0", {"X": 12})
        self.change("module", {"Description": "Once upon a time"})
        called("make_script", by_hand("x"), name="burn", code="void main()\n{\n}\n")
        self.assertEqual(self.asked(f"since {moment}")["lines"], ["Great Hall: called Hall before. Moved: Chest", "New, 1 script: burn", "The settings of the module"])
        self.assertIn("is back to how it was at", called("open_module", by_hand("x"), module="yard", back_to=moment))
        self.assertEqual(read_module(self.file), before)
        self.assertIn("There is no backup of 2001-01-01 10:00:00", reads(aurora_mcp.its_choices, "since 2001-01-01 10:00:00")["trouble"])

    def test_all_scripts_are_compiled_at_once(self):
        """What takes an include in is made anew, a mistake is told with its line, and what worked before goes on working"""
        write = lambda name, code: called("make_script", by_hand("x"), name=name, code=code)
        write("inc_word", 'string Word() { return "one"; }\n')
        write("says", '#include "inc_word"\nvoid main() { SpeakString(Word()); }\n')
        called("compile_script", by_hand("x"), name="*")  # what this module was begun with came from another compiler
        self.assertIn("None is other than before.", called("compile_script", by_hand("x"), name="*"))
        before = read_module(self.file)["says.ncs"]
        files = aurora_mcp.session.check.kept
        files["inc_word.nss"] = b'string Word() { return "two"; }\r\n'  # as from an .erf, or from another program
        said = called("compile_script", by_hand("x"), name="*")
        self.assertRegex(said, r"(?m)^COMPILED: (\d+) of \1 scripts are in order\.$")
        self.assertIn("Other than before: says.", said)
        after = read_module(self.file)["says.ncs"]
        self.assertNotEqual(after, before)
        files["says.nss"] = b"void main()\r\n{\r\n    SpeakString(1)\r\n}\r\n"
        said = called("compile_script", by_hand("x"), name="*")
        self.assertRegex(said, r"(?s)^NOT ALL COMPILED: .*, 1 not:\nsays\.nss\(\d\): ERROR")
        self.assertEqual(read_module(self.file)["says.ncs"], after)

    def test_what_is_picked_goes_into_an_erf_and_comes_into_another_module(self):
        rows = self.asked("parts")["rows"]
        self.assertEqual(rows[0], ["hall.are", "Hall", "area"])
        self.assertLessEqual({("greet", "script"), ("talk", "talk")}, {tuple(row[1:]) for row in rows})
        self.assertRegex(called("make_hak", by_hand("x"), hak="hall.erf", files=["hall.are"]), r"^Made .*hall\.erf with \d+ files\. ")
        self.assertEqual([name for name, _ in self.asked("packs")["rows"]], ["hall"])
        self.assertIn("1 area: Hall", self.asked("inside hall")["lines"])
        self.assertIn("There is no", reads(aurora_mcp.its_choices, "inside ../hall")["trouble"])
        before = {*read_module(self.file)}
        called("install_custom_content", by_hand("x"), source="hall.erf", into_module=True)
        self.assertEqual(sorted(name for name in {*read_module(self.file)} - before if name.endswith(".are")), [])  # it is the same as the one that is there
        self.change("area:hall", {"Name": "Great Hall"})
        called("install_custom_content", by_hand("x"), source="hall.erf", into_module=True)
        self.assertEqual({row[1] for row in self.asked("parts")["rows"] if row[2] == "area"}, {"Hall", "Great Hall"})


class LookedAt(Window):
    def test_who_looks_changes_nothing_in_the_module(self):
        """The same steps while nobody is there, and while a page is open that draws the area and lists all there is after each of them"""
        page, follower, drawn = aurora_mcp.page, aurora_mcp.follower, []

        def built(name):
            (self.home / "modules" / f"{name}.mod").write_bytes(yard())
            OPEN(name)
            for n in range(4):
                called("place", area="Hall", things=[{"kind": "placeable", "what": "Chest", "x": 21 + n, "y": 32, "tag": f"NEW_{n}"}])
            called("do_steps", steps=[{"tool": "set_properties", "what": f"Hall > NEW_{n}", "values": {"Name": f"Chest {n}", "Facing": 90 * n}} for n in range(4)])
            called("make_script", name="late", code="void main()\n{\n    SpeakString(\"Late\");\n}\n")
            return read_module(aurora_mcp.session.module)
        alone = built("quiet")
        with mock.patch.multiple(browser.Browser, runs=True, is_open=True), mock.patch.multiple(page, tell=lambda **what: None, follow=drawn.append, switch=lambda: None):
            seen = built("looked")
            until = time.monotonic() + 60
            while (follower.wanted or follower.busy or not drawn) and time.monotonic() < until:
                time.sleep(0.05)
        self.assertEqual((len(drawn) > 0, follower.trouble), (True, ""))
        self.assertEqual({name for name in {*alone, *seen} if alone.get(name) != seen.get(name)}, set())


class Sets(Window):
    """Several things that are kept once, and placed again wherever somebody wants them"""
    def kept(self):
        return called("store", by_hand("x"), do="give", what="The camp = hall > creature/0; placeable/0; placeable/1; sound/0; trigger/0; encounter/0")

    def spots(self):
        ground = load_gff(read_module(self.file)["hall.git"])[0]
        return {row: [tuple(round(side, 1) for side in ownsets.spot(one)[1][:2]) for one in ground[row]] for row in ("Creature List", "Placeable List", "SoundList", "TriggerList")}

    def test_it_stands_there_again_and_turned(self):
        before = self.sum()
        self.assertIn("Kept as the set The camp: 1 creature, 2 placeables, 1 sound, 1 trigger, 1 encounter", self.kept())
        self.assertEqual(self.sum(), before, "nothing of the module has changed")
        self.assertEqual([row[:2] for row in reads(aurora_mcp.its_choices, "sets")["rows"]], [["the_camp", "The camp"]])
        had = self.spots()
        self.assertIn("The camp at (25, 25) in hall", called("store", by_hand("x"), do="take", what="the_camp at hall 25, 25, facing 90"))
        now = self.spots()
        away = lambda one, other: (round(other[0] - one[0], 1), round(other[1] - one[1], 1))
        for row, count in (("Creature List", 1), ("Placeable List", 2), ("SoundList", 1), ("TriggerList", 1)):
            self.assertEqual((now[row][:count], len(now[row])), (had[row], 2 * count))
        old, new = away(had["Placeable List"][0], had["SoundList"][0]), away(now["Placeable List"][2], now["SoundList"][1])
        self.assertEqual(new, (-old[1], old[0]), "a quarter turn to the left")
        called("open_module", module="yard", back_to="undo")
        self.assertEqual(self.spots(), had)

    def test_another_module_gets_all_that_belongs_to_it(self):
        self.kept()
        called("open_module", module="fresh", create=True)
        called("new_area", name="Field", tileset="Keep", width=6, height=6)
        file = aurora_mcp.session.module
        self.assertIn("ada", called("store", do="take", what="The camp at Field 30, 30"))
        files = read_module(file)
        self.assertLessEqual({"ada.utc", "talk.dlg", "dark_green_dress.uti"}, {*files})
        self.assertFalse([name for name in files if name.startswith("au_se")], "the small area that it was kept in stays behind")
        self.assertEqual(len(load_gff(files["field.git"])[0]["Placeable List"]), 2)

    def test_what_cannot_be_is_said_and_changes_nothing(self):
        self.kept()
        before = self.sum()
        for do, what, why in (("give", "The camp = hall > creature/0", "There is a set The camp already"), ("give", "a/b = hall > creature/0", "can't be called"), ("give", "Gate = hall > door/0", "hangs in the doorway"),
                              ("take", "The camp at hall 1, 1", "would stand outside hall"), ("clear", "set nothing", "There is no set 'nothing'. There is: The camp")):
            with self.subTest(what), self.assertRaisesRegex(aurora_mcp.ToolError, re.escape(why)):
                called("store", by_hand("x"), do=do, what=what)
        self.assertEqual(self.sum(), before)
        self.assertIn("The camp: 1 creature", called("store", do="look", what="sets"))
        called("store", do="clear", what="set The camp")
        self.assertEqual(reads(aurora_mcp.its_choices, "sets"), {"rows": []})

    def test_the_palette_has_a_picture_of_it(self):
        self.kept()
        look = reads(aurora_mcp.its_look, "set:the_camp")
        scene = json.loads((aurora_mcp.DATA / "stage" / "scenes" / f"{look['scene']}.json").read_text("utf-8"))
        self.assertGreaterEqual(len(scene["things"]), 3)
        self.assertLess(max(abs(side) for one in scene["things"] for side in one["at"][:2]), 15, "around the middle")


class Heard(Window):
    """What one can listen to before one takes it"""
    def test_a_sound_is_heard_in_the_palette_and_where_it_lies(self):
        for key in ("blueprint:crowcaws.uts", "thing:hall/sound/0"):
            with self.subTest(key):
                said = reads(aurora_mcp.its_sounds, key)["sounds"]
                self.assertTrue(said)
                for _, files in said:
                    self.assertTrue(all((aurora_mcp.DATA / "stage" / file).read_bytes().startswith(b"RIFF") for file in files))

    def test_what_has_no_sound_gives_none_and_no_other_file_can_be_asked_for(self):
        for key in ("row:soundset/9999", "thing:hall/door/0"):  # a door opens and closes, and the small game here has no sound for it
            self.assertEqual(reads(aurora_mcp.its_sounds, key), {"sounds": []}, key)
        for key in ("row:portraits/1", "blueprint:../x.uts", "thing:hall/waypoint/0", "thing:hall/sound/99"):
            with self.subTest(key):
                self.assertIn("nothing to hear", reads(aurora_mcp.its_sounds, key)["trouble"])


class AllAround(Window):
    def test_a_whole_area_is_turned_and_one_undo_turns_it_back(self):
        before = read_module(self.file)
        door = lambda: next(one for one in load_gff(read_module(self.file)["hall.git"])[0]["Door List"] if str(one["Tag"]) == "GATE")
        self.assertEqual([round(float(door()[one])) for one in "XY"], [5, 51])
        said = self.change("area:hall", {"Turn": "left"}, "Hall turned")
        self.assertIn("What was in the north is in the west now", said)
        self.assertEqual([round(float(door()[one])) for one in "XY"], [9, 5])
        begins = load_gff(read_module(self.file)["module.ifo"])[0]
        self.assertEqual([round(float(begins[f"Mod_Entry_{one}"])) for one in ("X", "Y", "Dir_X", "Dir_Y")], [5, 45, 0, 1], "players begin on the same spot of it, and look the same way")
        called("open_module", by_hand("undo"), module="yard", back_to="undo")
        self.assertEqual({name: data for name, data in read_module(self.file).items() if name != "module.ifo"}, {name: data for name, data in before.items() if name != "module.ifo"})

    def test_where_players_begin_comes_along_when_the_area_grows_in_the_west(self):
        """What a window or a preview had planned was brought in without it, and players began on the old spot, now somewhere else in the area"""
        begins = lambda: [round(float(load_gff(read_module(self.file)["module.ifo"])[0][f"Mod_Entry_{one}"])) for one in "XY"]
        for words, wanted in (("2 more in the east", [45, 55]), ("2 more in the west, 1 in the south", [65, 65])):
            with self.subTest(words):
                self.assertNotIn("MOVED where players begin", self.change("area:hall", {"Size": words}, "larger"))
                self.assertEqual(begins(), wanted)


    def test_where_players_begin_comes_along_when_an_agent_names_the_area_by_its_title(self):
        """The step looked for the start in an area with the file name "The Hall", and there is none"""
        begins = lambda: [round(float(load_gff(read_module(self.file)["module.ifo"])[0][f"Mod_Entry_{one}"])) for one in "XY"]
        title, (x, y) = str(aurora_mcp.session.check.fields("hall.are", "Name")), begins()
        self.assertNotEqual(title, "hall")
        self.assertIn("OK", called("shape_terrain", by_hand("ground"), area=title, steps=[{"do": "size", "what": "2 more in the west"}]))
        self.assertEqual(begins(), [x + 20, y])


class Leaning(Window):
    """Its picture is turned and shifted, and it stays where it stands"""
    def now(self, key):
        return {one["label"]: (one["now"], one.get("title")) for tab, those in ((tab["name"], tab["fields"]) for tab in reads(aurora_mcp.its_settings, key)["tabs"]) if tab == "Tilt and Shift" for one in those}

    def test_a_chest_is_toppled_and_sinks_into_the_ground(self):
        key = "thing:hall/placeable/0"
        self.assertEqual(self.now(key)["Rotation Y"], (0, "Leans to its front"))
        before = load_gff(read_module(self.file)["hall.git"])[0]["Placeable List"][0]
        self.change(key, {"Rotation Y": 90})
        self.change(key, {"Translation Z": -0.3})  # the one before it stays
        self.assertEqual({label: value for label, (value, _) in self.now(key).items() if value}, {"Rotation Y": 90, "Translation Z": -0.3})
        after = load_gff(read_module(self.file)["hall.git"])[0]["Placeable List"][0]
        self.assertEqual([after[one] for one in ("X", "Y", "Z", "Bearing")], [before[one] for one in ("X", "Y", "Z", "Bearing")])
        self.change(key, {"Rotation Y": 0, "Translation Z": 0})
        self.assertFalse(any(value for value, _ in self.now(key).values()))

    def test_only_what_has_a_picture_of_its_own_leans(self):
        for key, leans in (("thing:hall/creature/0", True), ("thing:hall/door/0", True), ("thing:hall/sound/0", False), ("thing:hall/trigger/0", False), ("blueprint:ada.utc", False)):
            with self.subTest(key):
                self.assertEqual(bool(self.now(key)), leans)


class Turned(Window):
    """A blueprint of what stands there"""
    def test_placed_again_it_is_the_same(self):
        """Each kind there is, whoever wears, carries and sells something included"""
        files = read_module(self.file)
        ground, tried = load_gff(files["hall.git"])[0], set()
        ground["Placeable List"][0]["ItemList"] = gff.List([gff.Struct(0, InventoryRes=gff.ResRef("nw_wswdg001"), Repos_PosX=gff.Word(1), Repos_Posy=gff.Word(2))])
        if not ground.get("Encounter List"):
            ground["Encounter List"] = gff.List([outlines.written(gff.Struct(0, TemplateResRef=gff.ResRef("pack"), Tag=whole.text("E_PACK"), LocalizedName=whole.words("Pack"), CreatureList=gff.List([])), [(1, 1), (5, 1), (5, 5)], lambda *_: 0.0, [(2, 2, 0)])])
        for row in whole.TURNED:
            for n, entry in enumerate(ground.get(row, ())):
                with self.subTest(row, n=n):
                    find = whole.finder(files)
                    stands = whole.placed(row, entry, find)
                    made = whole.as_blueprint(row, stands, "new_one", find, "a note")
                    again = whole.placed(row, load_gff(next(iter(made.values())))[0], whole.finder({**files, **made}))
                    its = lambda one: {name: value for name, value in one.items() if name not in {*whole.OF_PLACE, "TemplateResRef", "ResRef", "Comment"}}
                    self.assertEqual((its(again), len(made)), (its(stands), 1))
                    tried.add(row)
        self.assertEqual(tried, {*whole.TURNED})

    def test_what_was_changed_in_the_area_is_in_the_blueprint(self):
        key = "thing:hall/creature/0"
        self.change(key, {"Skin": 5, "Cleave": True})
        before = load_gff(read_module(self.file)["hall.git"])[0]
        self.assertIn("Saved captain_ada: a blueprint of hall > creature/0", called("edit_blueprint", by_hand("x"), name="Captain Ada", copy_of="hall > creature/0", values={"Tag": "CAPTAIN"}))
        files = read_module(self.file)
        its = load_gff(files["captain_ada.utc"])[0]
        self.assertEqual((creatures.called(its), str(its["Tag"]), int(its["Color_Skin"]), 5 in [int(one["Feat"]) for one in its["FeatList"]]), ("Captain Ada", "CAPTAIN", 5, True))
        self.assertEqual(load_gff(files["hall.git"])[0]["Creature List"], before["Creature List"], "who stands there stays as they are")
        self.assertIn(["captain_ada.utc", "Captain Ada", "CAPTAIN"], reads(aurora_mcp.its_tree)["blueprints"]["creature"])
        with self.assertRaisesRegex(aurora_mcp.ToolError, "There is a creature captain_ada already"):
            called("edit_blueprint", name="Captain Ada", copy_of="hall > creature/0")
        called("edit_blueprint", name="arch_2", copy_of="hall > trigger/0", values={"Tag": "ARCH"})
        arch = load_gff(read_module(self.file)["arch_2.utt"])[0]
        self.assertEqual((str(arch["TemplateResRef"]), str(arch["Tag"]), {"Geometry", "XPosition", "LinkedTo"} & {*arch}), ("arch_2", "ARCH", set()), "where it lies and leads to is no part of it")

    def test_a_coat_in_a_color_of_its_own_becomes_a_blueprint_too(self):
        root, magic = load_gff(read_module(self.file)["hall.git"])
        whose = root["Creature List"][0]
        find = whole.finder(read_module(self.file))
        whose = whole.with_things(whose, find)
        whose["Equip_ItemList"][0]["Cloth1Color"] = gff.Byte(99)
        made = whole.as_blueprint("Creature List", whose, "a_new_captain_1", find)
        self.assertEqual([*made], ["a_new_captain_1.utc", "a_new_captain_1.uti"])
        self.assertEqual(int(load_gff(made["a_new_captain_1.uti"])[0]["Cloth1Color"]), 99)
        self.assertEqual([str(one["EquippedRes"]) for one in load_gff(made["a_new_captain_1.utc"])[0]["Equip_ItemList"]], ["a_new_captain_1"])


class Hand(Window):
    """What the user does in our own window is done at once: there is nobody else who would have to agree. Nobody else can say that of themselves"""
    def setUp(self):
        super().setUp()
        self.before = self.sum()
        self.enterContext(mock.patch.object(aurora_mcp.settings, "of", lambda name, of=aurora_mcp.settings.of: {"preview": "browser", "yes": "button"}.get(name) or of(name)))
        self.enterContext(mock.patch.object(aurora_mcp.held, "WAITS", 0))  # nobody is there who could press a button

    def test_it_is_done_at_once_even_where_only_a_button_counts(self):
        self.assertTrue(aurora_mcp.held.only_click())
        self.change("thing:hall/placeable/0", {"Name": "Mine"}, "Chest, Name: Mine")
        self.assertEqual(creatures.called(self.chests()[0]), "Mine")
        self.assertEqual((aurora_mcp.themselves, aurora_mcp.in_step), ("", False))  # and it counts for this one call alone

    def test_what_they_say_in_words_is_shown_first_and_each_sentence_is_a_wish_of_its_own(self):
        """An agent's next call belongs to the same wish, and a yes counts for all of it. Here the next sentence was made without being shown, or joined somebody whom they had not wanted"""
        shows = lambda **given: int(re.search(r"SHOWN ONLY\. NOTHING WAS MADE YET\. Preview (\d+)", called("make_person", **given))[1])
        with mock.patch.object(aurora_mcp, "looks_first", lambda: True), mock.patch.object(aurora_mcp.held, "only_click", lambda: False):
            first = shows(who="Mirna: a commoner")
            self.assertEqual(shows(who="an elf", name="Mirna"), first)
            other = shows(who="Bert: a commoner")
            self.assertNotEqual(other, first)
            self.assertNotIn("Mirna", called("make_it", number=other, user_said="yes", area="Hall", x=25, y=35))
            self.assertGreater(shows(who="Carl: a commoner"), other)
        self.assertEqual(aurora_mcp.its_state() and [one.words for one in aurora_mcp.session.past], ["Bert"])

    def test_what_they_change_next_is_not_taken_for_what_they_had_meant(self):
        """An agent that is refused and then writes another name has corrected itself, and after three times the server does that by itself. A person has only gone on to the next field"""
        def rows():
            return [row for row in aurora_mcp.mishaps().rows if row["tool"] == "set_properties"]
        for _ in range(aurora_mcp.slips.SURE):
            with self.assertRaises(aurora_mcp.ToolError):
                self.change("thing:hall/placeable/0", {"Hit Points": "many"})
            self.change("thing:hall/placeable/0", {"Hardness": 7})
        self.assertEqual(rows(), [])
        self.assertNotIn("was taken as", self.change("thing:hall/placeable/0", {"Hit Points": 22}))
        self.assertEqual((self.chests()[0]["HP"], self.chests()[0]["Hardness"]), (22, 7))
        with mock.patch.dict("os.environ", {"AURORA_HAND": ""}), self.assertRaises(aurora_mcp.ToolError):  # the same from an agent is kept
            self.change("thing:hall/placeable/0", {"Hit Points": "many"})
        self.assertEqual(len(rows()), 1)

    def test_in_every_other_server_nobody_hears_it(self):
        for value in ("", "0", "yes"):
            with self.subTest(value), mock.patch.dict("os.environ", {"AURORA_HAND": value}):
                self.assertEqual(aurora_mcp.by_their_hand(by_hand("a chest")), "")
                try:
                    said = self.change("thing:hall/placeable/0", {"Name": "Mine"})
                except aurora_mcp.ToolError as err:
                    said = str(err)
                self.assertNotIn("Set and saved", said)
                self.assertEqual(self.sum(), self.before)

    def test_whoever_says_nothing_of_a_hand_is_an_agent(self):
        call = by_hand("")
        for meta in (None, {}, {"hand": ""}, {"wish": "a chest"}):
            with self.subTest(meta):
                call.request_context.meta = meta
                self.assertEqual(aurora_mcp.by_their_hand(call), "")
                try:
                    said = self.change("thing:hall/placeable/0", {"Name": "Mine"}, along=call)
                except aurora_mcp.ToolError as err:
                    said = str(err)
                self.assertNotIn("Set and saved", said)
                self.assertEqual(self.sum(), self.before)


class Written(Window):
    """What is said and what is run, by a person's own hand"""
    def test_the_lines_of_a_talk_have_their_settings_and_the_steps_that_an_agent_has(self):
        self.assertEqual(reads(aurora_mcp.its_choices, "lines of talk.dlg")["rows"], [["1", "npc", "Hello", "", "", {}], ["1.1", "player", "Bye", "", "", {}]])
        about, fields = self.fields("line:talk.dlg/1.1")
        self.assertEqual((about["title"], about["tool"], about["given"]), ("Line 1.1", "set_properties", {"what": "conversation > talk > 1.1"}))
        self.assertTrue(fields["Text"]["colors"])
        self.assertNotIn("Speaker", fields)  # it is always the player
        self.assertIn("Speaker", self.fields("line:talk.dlg/1")[1])
        self.assertIn("1.1.1 is there", called("set_properties", by_hand("a line"), what=about["given"]["what"], values={"Add": "Farewell."}))
        self.assertIn("1.1.1.1 is there", called("set_properties", by_hand("a line"), what="conversation > talk > 1.1.1", values={"Add": "And you."}))
        self.assertIn("1.1.1.1 leads on to 1", called("set_properties", by_hand("a way back"), what="conversation > talk > 1.1.1.1", values={"Leads To": "1"}))
        self.assertEqual([[name for name in self.fields("line:talk.dlg/1.1.1.1.1")[1]], self.fields("line:talk.dlg/1.1.1.1.1")[0]["notes"]],
                         [["Appears When", "Its Values"], ["It only leads to line 1. What is said there is changed there, for both."]])
        self.assertIn("trouble", reads(aurora_mcp.its_settings, "line:talk.dlg/7"))
        self.assertIn("Prevent Zoom", self.fields("talk:talk.dlg")[1])

    def test_a_script_is_kept_with_its_mistakes_if_a_person_writes_it(self):
        self.assertEqual(reads(aurora_mcp.its_choices, "code of greet.nss")["faults"], [])
        code = 'void main()\n{\n    SpeakString("Hello")\n}\n'
        self.assertIn("NO SEMICOLON", called("make_script", by_hand("The script hello"), name="hello", code=code))
        self.assertEqual(reads(aurora_mcp.its_choices, "code of hello.nss"), {"code": code, "faults": ["hello.nss(4): ERROR: NO SEMICOLON AFTER EXPRESSION"]})
        self.assertEqual(read_module(self.file)["hello.nss"], code.encode())  # saved, and without a line that says an agent has written it
        self.assertEqual(aurora_mcp.background().script, "")  # and no editor is left open for the next step

    def test_a_script_is_copied_and_taken_away(self):
        self.assertIn("the script greet_two is there", called("set_properties", by_hand("greet copied"), what="script > greet", values={"Copy To": "Greet Two"}))
        self.assertLessEqual({"greet_two.nss", "greet_two.ncs"}, read_module(self.file).keys())
        self.assertIn("the script greet is gone", called("set_properties", by_hand("greet taken away"), what="script > greet", values={"Remove": True}))
        self.assertFalse({"greet.nss", "greet.ncs"} & read_module(self.file).keys())
        with self.assertRaisesRegex(Exception, "There is no script 'greet'.*There are: .*greet_two"):
            called("set_properties", what="script > greet", values={"Remove": True})

    def test_what_a_script_can_call_is_a_list_of_the_game(self):
        rows = {name: call for name, call, _ in reads(aurora_mcp.its_choices, "functions")["rows"]}
        self.assertRegex(rows["SpeakString"], r"^void SpeakString\(string ")
        self.assertTrue([call for call in rows.values() if re.fullmatch(r"int [A-Z_]+ = \d+", call)])  # and its constants


class Checked(Window):
    """What is wrong, and where a click on it goes"""
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch.object(checkup, "wrong", lambda module, game=True, wrong=checkup.wrong: wrong(module, game=False)))  # the made-up game has hardly anything that a module names

    def finds(self, who="own"):
        said = reads(aurora_mcp.its_faults, who)
        self.assertNotIn("trouble", said)
        return {(one["words"], one["key"], one["hint"]) for one in said["found"]}

    def test_our_own_check_leads_to_the_thing(self):
        doubt = "Chest is empty, and no script fills it", "thing:hall/placeable/0", True
        self.assertIn(doubt, self.finds())
        self.change("thing:hall/placeable/0", {"Has Inventory": False})
        self.assertNotIn(doubt, self.finds())
        with mock.patch.object(byfiles.Open, "freed", lambda self, before=None: []):  # who is put into a wall is moved out of it when it is saved, so here it is as another program would leave them
            self.change("thing:hall/creature/0", {"X": 0.5, "Y": 0.5})
        self.assertEqual({key for words, key, hint in self.finds() if not hint and "where nobody can walk" in words}, {"thing:hall/creature/0"})

    def test_a_close_look_at_one_area_says_where_and_how_much(self):
        said = reads(aurora_mcp.its_faults, "area hall")
        self.assertEqual((said["title"], said["there"], said["many"]), ("A close look at Hall", True, len(said["found"])))
        self.assertRegex(" ".join(said["numbers"]), r"^6 x 6 tiles, 60 x 60 m\. 1 creature, 2 placeables, 2 doors, .*Tiles with [^%]*[1-9]\d*%")
        self.assertNotIn(" 0%", " ".join(said["numbers"]))
        self.assertFalse([one for one in said["found"] if re.search(r"tile \(|[a-z]_[a-z]+\(|[Dd]o \"", one["words"])])
        with mock.patch.object(aurora_mcp.tilesense, "review", lambda *_: ([(3, "Nobody can walk from the main part of the area to the creature ADA at (35, 44) m."),
                                                                 (1, "Nobody can walk to the 120 m2 around tile (3, 4). Meant so? If not, it needs a road or ramp up, a bridge, or a gap. Do \"look\" with \"ramp\" on tile (2, 4): its slope can be one to walk up."),
                                                                 (1, "The same tile lies beside itself 5 times (grass). Another look in between: do \"look\" with \"varied\".")], "")):
            found = reads(aurora_mcp.its_faults, "area hall")["found"]
        self.assertEqual([(one["words"], one["key"], one["hint"], one["tiles"]) for one in found if one["words"][:3] in ("Nob", "The")][:3], [
            ("Nobody can walk from the main part of the area to Ada at (35, 44) m.", "thing:hall/creature/0", False, []),
            ("Nobody can walk to the 120 m2 around 35, 45 m. Meant so? If not, it needs a road or ramp up, a bridge, or a gap.", "area:hall", True, [[3, 4], [2, 4]]),
            ("The same tile lies beside itself 5 times (grass). Another look in between.", "area:hall", True, [])])
        self.assertIn("gone.are is not in the saved module", reads(aurora_mcp.its_faults, "area gone")["trouble"])

    def test_it_says_what_triage_says_and_a_click_mends_it(self):
        """The same words as an agent reads, without the calls that only an agent can make, and one step of Undo"""
        self.enterContext(mock.patch.object(byfiles.Open, "freed", lambda self, before=None: []))
        self.enterContext(mock.patch.multiple(aurora_mcp, open_module=OPEN, close_toolset=CLOSE))  # it is closed while the file is mended
        where = lambda: [round(float(load_gff(read_module(self.file)["hall.git"])[0]["Creature List"][0][side]), 2) for side in ("XPosition", "YPosition")]
        self.change("thing:hall/placeable/0", {"Name": "The old chest"})
        self.change("thing:hall/creature/0", {"X": 0.5, "Y": 0.5})
        said = reads(aurora_mcp.its_faults, "own")
        one = next(one for one in said["found"] if "where nobody can walk" in one["words"])
        self.assertEqual((one["head"], one["safe"], one["mend"], said["all"]), ("What players would run into", True, "they go to the nearest spot where somebody can stand", 1))
        told = called("triage")
        self.assertIn(f"{one['n']}. {one['words']}", told)
        self.assertNotIn(" times", told)  # each of the two chests is there once, and has a line of its own
        self.assertNotRegex(told, r"[^.] The user has it in their own")
        self.assertFalse([some for some in said["found"] if re.search(r"\w\(|[a-z]_[a-z]+", f"{some.get('mend', '')}{some.get('tip', '')}")])
        self.assertIn("MENDED: ", called("triage", by_hand(f"Mend: {one['words']}"), mend=str(one["n"])))
        self.assertNotEqual(where(), [0.5, 0.5])
        self.assertNotIn("nobody can walk", str(self.finds()))
        self.assertIn("Undone: Mend: ", OPEN("yard", back_to="undo")[0])
        self.assertEqual(where(), [0.5, 0.5])
        self.assertIn("Undone: ", OPEN("yard", back_to="undo")[0])  # and what was done before it, too

    def test_a_sentence_leads_to_what_it_names(self):
        files = aurora_mcp.session.check.files()
        for words, key in {"door 'GATE' in hall has no complete destination": "thing:hall/door/1", "hall.gic is missing": "area:hall", "outside of hall: WP_WELL": "thing:hall/waypoint/0",
                           "talk.dlg points to lines that aren't there: 7": "talk:talk.dlg", "greet.nss isn't compiled": "script:greet.nss", "greet.ncs is missing": "script:greet.nss",
                           "ada.utc has fields of another type": "blueprint:ada.utc", "module.ifo lists areas that aren't there: cellar": "module", "the palette of items lists sword": "", "in the hallway": "",
                           "haks that aren't installed: gone": "module"}.items():
            with self.subTest(words):
                self.assertEqual(whatswrong.whereabouts(words, files), key)

    def test_moonglow_looks_at_it_too_if_it_is_here(self):
        said = {"findings": [{"severity": "warning", "resource": "hall.git", "at": "Placeable List[1]", "message": "it has no tag"}, {"severity": "error", "resource": "other.2da", "at": "", "message": "row 12 has no model"}],
                "missing": [{"severity": "error", "from": "ada.utc", "path": "ScriptSpawn", "kind": "script", "target": "nw_c2_default9.ncs"}]}
        there = SimpleNamespace(installed=lambda: True, verify=lambda module: said if module == self.file else None)
        with mock.patch.object(whatswrong.second, "extra", there):
            self.assertEqual(self.finds("moonglow"), {("It has no tag", "thing:hall/placeable/1", True), ("Other.2da: row 12 has no model", "", False), ("Nw_c2_default9.ncs is missing", "blueprint:ada.utc", False)})
        there.verify = mock.Mock(side_effect=type("Problem", (Exception,), {})("its answer has no end"))
        with mock.patch.object(whatswrong.second, "extra", there):
            self.assertEqual(reads(aurora_mcp.its_faults, "moonglow"), {"trouble": "Moonglow couldn't look at it: its answer has no end"})
        gone = SimpleNamespace(installed=lambda: False, unfit=lambda: "", costs=lambda: "63 MB from github.com")
        with mock.patch.object(whatswrong.second, "extra", gone):
            self.assertEqual(reads(aurora_mcp.its_faults, "moonglow"), {"who": "moonglow", "title": "Moonglow", "there": False, "costs": "63 MB from github.com", "many": 0, "found": []})
        self.assertIn("Nobody is called somebody", reads(aurora_mcp.its_faults, "somebody")["trouble"])

    def test_the_window_can_go_on_while_somebody_looks(self):
        """Moonglow may need minutes for a large module"""
        seen = []

        def looks(who, module, files):
            other = threading.Thread(target=lambda: seen.append(reads(aurora_mcp.its_state)))
            other.start()
            other.join(60)
            return {"found": []}
        with mock.patch.object(whatswrong, "of", looks):
            reads(aurora_mcp.its_faults, "moonglow")
        self.assertEqual(len(seen), 1)


class Handed(Window):
    """How all that was made comes into the user's own module"""
    def setUp(self):
        super().setUp()
        self.own = self.file.with_name("yard.mod")
        self.old = self.own.read_bytes()

    def put(self, **said):
        return called("update_original", by_hand("yard.mod gets all of it"), module="yard", **said)

    def test_after_a_yes_and_the_one_of_before_stays_beside_it(self):
        self.assertEqual({name: value for name, value in reads(aurora_mcp.its_ways_out).items() if name not in ("folder", "others", "game")}, {"own": "yard.mod", "copy": "yard_agent.mod", "new": 0, "changed": False, "name": "yard_agent"})
        with mock.patch.object(turns, "programs", lambda: [("nwmain.exe", "")]):  # the button "Play it in the game" says so instead of starting a second one
            self.assertEqual(reads(aurora_mcp.its_ways_out)["game"]["runs"], True)
        self.change("thing:hall/placeable/0", {"Name": "The old chest"})
        self.assertGreater(reads(aurora_mcp.its_ways_out)["new"], 0)
        self.assertIn("NOTHING WAS CHANGED YET", self.put())
        self.assertEqual(self.own.read_bytes(), self.old)
        said = self.put(user_said="Yes, put it into yard.mod")
        beside = [path for path in self.own.parent.iterdir() if path.suffix == ".BackupMod"]
        self.assertEqual(([path.read_bytes() for path in beside], read_module(self.own)), ([self.old], read_module(self.file)))
        self.assertIn(f"The version before is in {beside[0].name}, beside it", said)
        self.assertRegex(beside[0].name, r"^yard_before_\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d\.BackupMod$")
        self.assertEqual(reads(aurora_mcp.its_ways_out)["new"], 0)

    def test_never_over_one_that_somebody_has_changed_since(self):
        self.change("thing:hall/placeable/0", {"Name": "The old chest"})
        self.put()
        files = read_module(self.own)
        modfile.write(self.own, {**files, "theirs.nss": b"void main() {}"})
        theirs = self.own.read_bytes()
        self.assertTrue(reads(aurora_mcp.its_ways_out)["changed"])
        for said in ({}, {"user_said": "yes"}):
            with self.assertRaisesRegex(aurora_mcp.ToolError, "yard.mod was changed after it was opened here, so nothing is written over it. All that was made here is in yard_agent.mod"):
                self.put(**said)
        self.assertEqual((self.own.read_bytes(), [path for path in self.own.parent.iterdir() if path.suffix == ".BackupMod"]), (theirs, []))

    def test_a_module_that_was_made_here_is_the_users_own(self):
        CLOSE(True)
        OPEN("mill", create=True)
        about = reads(aurora_mcp.its_ways_out)
        self.assertEqual((about["own"], about["copy"], about["new"], about["changed"], about["name"]), ("mill.mod", "", 0, False, "mill"))


if __name__ == "__main__":
    unittest.main()
