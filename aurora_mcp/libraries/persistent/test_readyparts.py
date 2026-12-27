"""Tests of ready parts: what is read from the scripts of a module, what a sentence says, what is set up, and what is found when it is set up wrong. The world here is made up, with scripts and names of its own: Lantern Bay, where
homes, stalls and chests are for players"""
import math
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops", "encounters", "campaigns", "doors", "gamescripts", "persistent"))]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn import gff  # noqa: E402
from nwn.types import Gender, GenderedLanguage, Language  # noqa: E402

import ownparts  # noqa: E402
import paper  # noqa: E402
import partcheck  # noqa: E402
import partsetup  # noqa: E402
import partwords  # noqa: E402
import readyparts  # noqa: E402
import shelf  # noqa: E402
import test_shops  # noqa: E402
import tilesense  # noqa: E402
from module_check import load_gff, packed, variables_of  # noqa: E402

if not shelf.SHELF:
    shelf.load()
SCRIPTS = {
    "bay_store": '''string Name(object o) { return GetLocalString(o, "Row") + "_" + IntToString(GetLocalInt(o, "House")); }
int Days(int n) { return n / 86400; }''',
    "bay_knock": '''#include "bay_store"
void main() { object who = GetClickingObject(); if (GetCampaignString("bay", Name(OBJECT_SELF)) == GetName(who)) { SetLocked(OBJECT_SELF, FALSE); ActionOpenDoor(OBJECT_SELF); } }''',
    "bay_rent": '''#include "bay_store"
void main() { object who = GetLastUsedBy(); int coins = GetLocalInt(OBJECT_SELF, "Coins"); if (GetGold(who) < coins) return; TakeGoldFromCreature(coins, who, TRUE); SetCampaignString("bay", Name(OBJECT_SELF), GetName(who));
SendMessageToPC(who, "Yours for " + IntToString(Days(GetLocalInt(OBJECT_SELF, "Lasts"))) + " days"); }''',
    "bay_fill": '''void main() { int most = GetLocalInt(OBJECT_SELF, "Room"); int n; object one = GetFirstItemInInventory(); while (GetIsObjectValid(one)) { n = n + 1; if (n > most) return;
StoreCampaignObject("bay", GetTag(OBJECT_SELF) + "_" + IntToString(n), one); one = GetNextItemInInventory(); } }''',
    "bay_dig": '''void main() { if (d100() <= GetLocalInt(OBJECT_SELF, "Luck")) CreateItemOnObject(GetLocalString(OBJECT_SELF, "Yields"), GetLastUsedBy()); }''',
    "bay_go": '''void main() { AssignCommand(GetLastUsedBy(), JumpToObject(GetWaypointByTag(GetLocalString(OBJECT_SELF, "To")))); }''',
    "bay_sky": '''void main() { SetWeather(GetArea(OBJECT_SELF), GetLocalInt(OBJECT_SELF, "Kind")); SetLocalInt(GetArea(OBJECT_SELF), "Set", 1); DestroyObject(OBJECT_SELF); }''',
    "bay_in": "void main() { SetLocalInt(OBJECT_SELF, \"Here\", 1); }", "bay_out": "void main() { DeleteLocalInt(OBJECT_SELF, \"Here\"); }"}


def called(name, german=""):
    """A name, and the German one in front of it, as in a world whose maker writes both"""
    return gff.CExoLocString(gff.Dword(0xFFFFFFFF), {GenderedLanguage(language, Gender.MALE): text for language, text in ((Language.GERMAN, german), (Language.ENGLISH, name)) if text})


def part(kind, name, tag, own=(), german="", **more):
    """A blueprint of Lantern Bay. own: its variables"""
    kinds = {int: 1, str: 3}
    table = gff.List([gff.Struct(0, Name=gff.CExoString(key), Type=gff.Dword(kinds[type(value)]), Value=gff.Int(value) if isinstance(value, int) else gff.CExoString(value)) for key, value in dict(own).items()])
    return packed(gff.Struct(0xFFFFFFFF, LocName=called(name, german), Description=called(""), Tag=gff.CExoString(tag), VarTable=table, Conversation=gff.ResRef(""),
                             **{key: gff.ResRef(value) if isinstance(value, str) else gff.Byte(value) for key, value in more.items()}, Appearance=gff.Dword(0)), f"{kind} ".upper().encode())


def item(name, tag):
    return packed(gff.Struct(0xFFFFFFFF, LocalizedName=called(name), Tag=gff.CExoString(tag), BaseItem=gff.Int(0), Cost=gff.Dword(5)), b"UTI ")


BAY = {**{f"{name}.nss": code.encode() for name, code in SCRIPTS.items()},
       "bay_door.utd": part("utd", "Cottage", "BAY_DOOR", {"Row": "cottage", "House": 0}, "Hütte", OnFailToOpen="bay_knock", Locked=1, Lockable=1, Plot=1),
       "bay_sign.utp": part("utp", "Cottage Sign", "BAY_SIGN", {"Row": "cottage", "House": 0, "Coins": 300, "Lasts": 172800}, OnUsed="bay_rent", Useable=1),
       "bay_chest.utp": part("utp", "Sea Chest", "BAY_CHEST", {"Room": 25}, OnClosed="bay_fill", HasInventory=1, Useable=1),
       "bay_tin.utp": part("utp", "Vein (Tin)", "BAY_VEIN", {"Yields": "bay_tinore", "Luck": 30}, OnUsed="bay_dig", Useable=1),
       "bay_salt.utp": part("utp", "Vein (Salt)", "BAY_VEIN", {"Yields": "bay_saltbag", "Luck": 60}, OnUsed="bay_dig", Useable=1),
       "bay_hole.utp": part("utp", "Smugglers' Hole", "BAY_HOLE", {"To": ""}, OnUsed="bay_go", Useable=1),
       "bay_rain.utp": part("utp", "Rain", "BAY_RAIN", {"Kind": 1}, OnHeartbeat="bay_sky"),
       "bay_tinore.uti": item("Tin Ore", "BAY_TIN"), "bay_saltbag.uti": item("Bag of Salt", "BAY_SALT"), "bay_silver.uti": item("Silver Ore", "BAY_SILVER")}


def world():
    """The small game of the shops, and a module that is built with Lantern Bay. For kept results, too"""
    return test_shops.world().with_files({"nw_waypoint001.utw": packed(gff.Struct(0xFFFFFFFF, LocalizedName=called("Waypoint"), Tag=gff.CExoString("NW_WAYPOINT001"), TemplateResRef=gff.ResRef("nw_waypoint001")), b"UTW ")})._replace(module=BAY)


class Read(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = ownparts.parts_of(BAY)
        cls.rows = {topic.title: [one.name for one in those] for topic, those in readyparts.sorted_out(cls.parts, readyparts.topics_for(BAY))[0]}

    def roles(self, file):
        return {one.name: one.role for one in self.parts[file].settings}

    def test_what_each_setting_is_for(self):
        """Nothing but the scripts says so, and an included one counts"""
        self.assertEqual(self.roles("bay_sign.utp"), {"Row": "which", "House": "which", "Coins": "price", "Lasts": "time"})
        self.assertEqual(self.roles("bay_tin.utp"), {"Yields": "thing", "Luck": "chance"})
        self.assertEqual(self.roles("bay_hole.utp"), {"To": "goal"})
        self.assertEqual(self.roles("bay_chest.utp"), {"Room": "most"})
        self.assertEqual(self.roles("bay_door.utd"), {"Row": "which", "House": "which"})

    def test_what_each_part_is(self):
        self.assertEqual(self.rows, {"homes that players rent": ["Cottage"], "chests that keep what is in them": ["Sea Chest"], "places where one gathers something": ["Vein (Salt)", "Vein (Tin)"],
                                     "ways to another place": ["Smugglers' Hole"], "settings for a whole area": ["Rain"]})
        self.assertEqual([one.name for one in readyparts.partners(self.parts["bay_door.utd"], self.parts)], ["Cottage Sign"])

    def test_the_price_in_the_database_is_not_the_name_it_stands_under(self):
        """What a database gives back for a name was taken for that name, so the number of a home was its price"""
        files = {"till.nss": b'void main() { TakeGoldFromCreature(GetCampaignInt("bay", GetLocalString(OBJECT_SELF, "Row")), GetLastUsedBy()); }',
                 "till.utp": part("utp", "Till", "TILL", {"Row": "a"}, OnUsed="till")}
        self.assertEqual({one.name: one.role for one in ownparts.parts_of(files)["till.utp"].settings}, {"Row": "which"})

    def test_a_kind_is_no_chance(self):
        files = {"mood.nss": b'void main() { int kind = GetLocalInt(OBJECT_SELF, "Kind"); if (kind == 3) SetWeather(GetArea(OBJECT_SELF), 1); if (kind > Random(9)) DestroyObject(OBJECT_SELF); }',
                 "mood.utp": part("utp", "Mood", "MOOD", {"Kind": 3}, OnHeartbeat="mood")}
        self.assertEqual({one.name: one.role for one in ownparts.parts_of(files)["mood.utp"].settings}, {"Kind": "number"})

    def test_a_time_counts_as_its_scripts_count_it(self):
        """Scripts that turn real time into the calendar by the length of an hour of the game had their time taken for one of the calendar: a home for 7 real days would have been rented for 210"""
        for turned, real in (("n / (HoursToSeconds(1) / 3600.0)", True), ("n * (3600.0 / HoursToSeconds(1))", True), ("n * (HoursToSeconds(1) / 3600.0)", False), ("n + 5.0", False)):
            files = {"let.nss": f'''int Turned(int n) {{ return FloatToInt(IntToFloat({turned.replace("n", "n)", 1)}); }}
void main() {{ int n = GetLocalInt(OBJECT_SELF, "Lasts"); SetCampaignInt("bay", "Until", Turned(n)); SpeakString(IntToString(n / 86400)); }}'''.encode(), "let.utp": part("utp", "Let", "LET", {"Lasts": 86400}, OnUsed="let")}
            its, = ownparts.parts_of(files)["let.utp"].settings
            self.assertEqual((its.role, its.real), ("time", real), turned)
            day, module = 86400, SimpleNamespace(files={})  # an hour of the game takes two minutes there, so its calendar goes thirty times as fast
            for said, lasts in (("a let, 7 days", 7 * day), ("a let, 7 real days", 7 * day if real else 210 * day), ("a let, 30 game days", day if real else 30 * day), ("a let, 30 days of the game", day if real else 30 * day)):
                with self.subTest(said, turned=turned):
                    self.assertEqual(partsetup.values_for(module, partwords.read(said), ownparts.parts_of(files)["let.utp"])[0], {"Lasts": lasts})

    def test_both_languages_of_a_name(self):
        self.assertEqual(self.parts["bay_door.utd"].names, ("Hütte", "Cottage"))

    def test_our_own_scripts_are_no_parts(self):
        files = {"au_hides.nss": b"void main() { DestroyObject(OBJECT_SELF); }", "own.utp": part("utp", "Own", "OWN", {"AU_TEXT": "Hello"}, OnUsed="au_hides")}
        self.assertEqual(ownparts.parts_of(files), {})

    def test_scripts_stay_read_while_only_areas_change(self):
        first = ownparts.scripts_of(BAY)
        self.assertIs(ownparts.scripts_of({**BAY, "hall.git": b"changed"}), first)
        self.assertIsNot(ownparts.scripts_of({**BAY, "bay_in.nss": b"void main() {}"}), first)


class Words(unittest.TestCase):
    def test_what_a_sentence_says(self):
        day = 86400
        for words, means in (
                ("the door of the mill becomes a home for rent, 500 gold, 7 days", {"what": "home for rent", "of": "the door of the mill", "price": 500, "time": 7 * day}),
                ("turn the front door into a home for 200 gold a week", {"what": "home", "of": "the front door", "price": 200, "time": 7 * day}),
                ("put a storage chest beside the innkeeper", {"what": "storage chest", "beside": "innkeeper"}),
                ("the chest in the cellar becomes a storage chest for up to 40 things", {"what": "storage chest", "of": "the chest in the cellar", "most": 40}),
                ("an ore vein beside the pond that gives iron ore, 40 %", {"what": "ore vein", "beside": "pond", "thing": "iron ore", "chance": 40}),
                ("a stall for players at 30, 40 in Old Crypt, 1,500 gold, 2 real days", {"what": "stall for players", "at": (30.0, 40.0), "area": "Old Crypt", "price": 1500, "time": 2 * day, "real": True}),
                ("a hole beside the altar that leads to the well in Millbrook", {"what": "hole", "beside": "altar", "goal": "well in Millbrook"}),
                ("three veins of tin in the Old Crypt", {"what": "veins of tin", "many": 3, "area": "Old Crypt"}),
                ('a sign called "Harbor Row" beside the door', {"what": "sign", "title": "Harbor Row", "beside": "door"}),
                ("a cottage sign, Coins = 700", {"what": "cottage sign", "named": {"Coins": 700}})):
            with self.subTest(words):
                self.assertEqual({key: value for key, value in partwords.read(words, ("Millbrook", "Old Crypt"), ("Coins",))._asdict().items() if value != partwords.Order._field_defaults[key]}, means)

    def test_a_point_is_no_comma(self):
        self.assertEqual([partwords.number(text) for text in ("1,500", "1.500", "250", "12.", "2.5")], [1500, 1500, 250, 12, 2])


class SetUp(unittest.TestCase):
    def setUp(self):
        self.module = self.enterContext(paper.opened(world()))
        for name in ("Millbrook", "Old Crypt"):
            self.module.call("new_area", name=name, tileset="tkeep", rooms="a hall")

    def says(self, what, **more):
        return "\n".join(map(str, self.module.call("use_ready_part", what=what, **more)))

    def code(self, title):
        return next(name[:-4] for name, data in self.module.files().items() if name.endswith(".are") and ownparts.named(load_gff(data)[0]) == (title,))

    def git(self, area="Millbrook"):
        return load_gff(self.module.files()[f"{self.code(area)}.git"])[0]

    def things(self, name, area="Millbrook"):
        return [one for one in self.git(area).get("Placeable List") or () if str(one["TemplateResRef"]) == name]

    def test_a_vein_that_gives_something_else(self):
        said = self.says("a vein in Millbrook that gives silver ore, 45 %")
        one, = self.things("bay_salt") + self.things("bay_tin")
        self.assertEqual(variables_of(one), {"Yields": "bay_silver", "Luck": 45})
        self.assertIn("What it gives: Silver Ore.", said)
        self.assertIn("Chance: 45 %.", said)

    def test_the_part_whose_name_says_what_it_gives(self):
        self.says("two veins of tin in Millbrook")
        self.assertEqual([variables_of(one)["Yields"] for one in self.things("bay_tin")], ["bay_tinore"] * 2)

    def test_what_nothing_is_called_so(self):
        """Nothing is written when one word of it is wrong"""
        before = self.module.files()[f"{self.code('Millbrook')}.git"]
        for words, why in (("a vein in Millbrook that gives moon cheese", "No item is called 'moon cheese'"), ("a storage chest beside the dragon in Millbrook", "dragon"), ("a hole in Millbrook that leads to Atlantis", "lead nowhere"),
                           ("a banana in Millbrook", "no ready part for 'banana'"), ("a home for rent in Millbrook", "which door becomes it")):
            with self.subTest(words), self.assertRaisesRegex(Exception, re.escape(why)):
                self.says(words)
        self.assertEqual(self.module.files()[f"{self.code('Millbrook')}.git"], before)

    def test_each_chest_has_a_tag_of_its_own(self):
        """Two with the tag of the blueprint would have the same things in them"""
        said = self.says("two storage chests in Millbrook for up to 40 things")
        tags = [str(one["Tag"]) for one in self.things("bay_chest")]
        self.assertEqual((len({*tags, "BAY_CHEST"}), [variables_of(one)["Room"] for one in self.things("bay_chest")]), (3, [40, 40]))
        self.assertIn("Mind: Two with the same tag", said)

    def test_boards_whose_scripts_look_only_at_the_beginning_of_a_tag(self):
        """All boards of a module shared their letters, though its scripts take each tag that begins like theirs"""
        asks = 'void main() { object o = GetItemActivatedTarget(); string s = "BAY_BOARD"; %s }'
        for how, own in (('if (GetStringLeft(GetTag(o), 9) == "BAY_BOARD") SpeakString("Yes");', False), ('if (GetTag(o) == "BAY_BOARD") SpeakString("Yes");', False)):
            self.assertEqual(ownparts.scripts_of({"a.nss": (asks % how).encode()}).begins("BAY_BOARD"), own)  # the text by itself could be anything
        files = {"a.nss": b'void main() { string s = GetTag(GetItemActivatedTarget()); if (GetStringLeft(s, 9) == "BAY_BOARD") SpeakString("Yes"); }'}
        self.assertTrue(ownparts.scripts_of(files).begins("BAY_BOARD"))
        self.assertFalse(ownparts.scripts_of(files).begins("BAY_CHEST"))
        tags = [partsetup.own_tag(self.module_of(tags), "Message Board", "BAY_BOARD") for tags in ((), ("BAY_BOARD_MESSAGE_BOARD",))]
        self.assertTrue(all(tag.startswith("BAY_BOARD_") and len(tag) <= 26 for tag in tags) and tags[0] != tags[1], tags)

    def module_of(self, tags):
        return SimpleNamespace(titles={"hall": "Hall"}, files={"hall.git": b""}, git=lambda area: {"Placeable List": [{"Tag": tag} for tag in tags]})

    def test_nothing_goes_on_top_of_a_light_or_a_waypoint(self):
        """Two portals of light stood on one spot, for nobody bumps into light"""
        for said in ("a vein of tin in Millbrook", "a smugglers' hole in Old Crypt that leads to Millbrook", "a vein of salt in Millbrook", "a storage chest in Millbrook"):
            self.says(said)
        root = self.git()
        spots = [(float(one["X"]), float(one["Y"])) for one in root["Placeable List"] if str(one["TemplateResRef"]).startswith("bay_")] + [(float(one["XPosition"]), float(one["YPosition"])) for one in root["WaypointList"]]
        self.assertEqual(len(spots), 4)
        self.assertGreater(min(math.dist(a, b) for n, a in enumerate(spots) for b in spots[:n]), 0.8)

    def test_a_tag_that_scripts_look_for_stays(self):
        self.module.take({"bay_find.nss": b'void main() { object o = GetObjectByTag("BAY_CHEST"); DestroyObject(o); }'})
        self.says("a storage chest in Millbrook")
        self.assertIn("the scripts of the module look for the tag BAY_CHEST", self.says("a storage chest in Millbrook"))
        self.assertEqual([str(one["Tag"]) for one in self.things("bay_chest")], ["BAY_CHEST"] * 2)

    def test_a_way_to_another_area(self):
        self.says("a smugglers' hole in Millbrook that leads to Old Crypt")
        goal = variables_of(self.things("bay_hole")[0])["To"]
        self.assertEqual([str(one["Tag"]) for one in self.git("Old Crypt")["WaypointList"] if str(one["Tag"]) == goal], [goal])

    def test_what_nobody_said_is_told(self):
        self.assertIn("STILL OPEN: where it leads (To)", self.says("a smugglers' hole in Millbrook"))
        self.assertIn("As its blueprint has it: at most: 25 (Room).", self.says("a storage chest in Millbrook"))
        self.assertIn("NOT SET, for Sea Chest has no setting for it: the price (90).", self.says("a storage chest in Millbrook for 90 gold"))

    def test_a_question_changes_nothing(self):
        before = self.module.files()
        said = self.says("what does this module have?")
        self.assertIn("- homes that players rent (1): Cottage", said)
        self.assertIn("Cottage Sign (placeable bay_sign): Row: which one it is (now cottage)", self.says("how do I make a home that players can rent?"))
        self.assertEqual(self.module.files(), before)

    def test_an_area_without_the_scripts_of_the_others(self):
        def with_scripts(area, **scripts):
            fields, kind = load_gff(self.module.files()[f"{area}.are"])
            self.module.take({f"{area}.are": packed(gff.Struct(fields.struct_id, **{**fields, **{key: gff.ResRef(value) for key, value in scripts.items()}}), kind)})
        self.module.call("new_area", name="Fort Elm", tileset="tkeep", rooms="a hall")
        for area in ("Millbrook", "Old Crypt"):
            with_scripts(self.code(area), OnEnter="bay_in", OnExit="bay_out")
        self.assertIn("Question: Fort Elm doesn't run bay_in at OnEnter and bay_out at OnExit, as the other areas do.", self.says("look over what is set up"))
        self.says("make the area Fort Elm ready")
        fields = load_gff(self.module.files()[f"{self.code('Fort Elm')}.are"])[0]
        self.assertEqual((str(fields["OnEnter"]), str(fields["OnExit"])), ("bay_in", "bay_out"))
        with_scripts(self.code("Fort Elm"), OnEnter="somebody_s")
        self.assertIn("NOT CHANGED: OnEnter runs somebody_s here", self.says("make the area Fort Elm ready"))
        self.assertEqual(str(load_gff(self.module.files()[f"{self.code('Fort Elm')}.are"])[0]["OnEnter"]), "somebody_s")


class Homes(unittest.TestCase):
    """Two houses, each with its front door"""
    def setUp(self):
        self.module = self.enterContext(paper.opened(world()))
        for name in ("Inn", "Mill"):
            self.module.call("new_area", name=name, tileset="tkeep", rooms="a hall, two bedrooms")
        self.says = lambda what: "\n".join(map(str, self.module.call("use_ready_part", what=what)))
        self.git = lambda area="inn": load_gff(self.module.files()[f"{area}.git"])[0]
        self.signs = lambda area="inn": [one for one in self.git(area).get("Placeable List") or () if str(one["TemplateResRef"]) == "bay_sign"]

    def changed(self, change):
        root, kind = load_gff(self.module.files()["inn.git"])
        change(root)
        self.module.take({"inn.git": packed(root, kind)})

    def test_a_door_becomes_a_home_with_its_sign(self):
        name = str(self.git()["Door List"][0]["Tag"])
        said = self.says("the front door in Inn becomes a home for rent, 500 gold, 7 days")
        door, (sign,) = self.git()["Door List"][0], self.signs()
        self.assertEqual((variables_of(door), str(door["OnFailToOpen"]), int(door["Locked"]), str(door["Tag"])), ({"Row": "cottage", "House": 1}, "bay_knock", 1, name))
        self.assertEqual(variables_of(sign), {"Row": "cottage", "House": 1, "Coins": 500, "Lasts": 604800})
        self.assertIn("number 1", said)
        self.assertGreater(math.dist((sign["X"], sign["Y"]), (door["X"], door["Y"])), 1.2)  # not in the way
        self.assertIn("leads somewhere", self.says("look over what is set up"))

        self.says("the front door in Inn becomes a home for rent, 900 gold")  # said once more: the same number, no second sign, and the seven days stay
        self.assertEqual([variables_of(one) for one in self.signs()], [{"Row": "cottage", "House": 1, "Coins": 900, "Lasts": 604800}])
        self.assertIn("number 2", self.says("the front door in Mill becomes a home for rent"))
        self.assertEqual([variables_of(one)["House"] for one in self.signs("mill")], [2])

    def test_the_door_at_a_spot(self):
        """The point was read and forgotten, and the first door that players come to became the home"""
        door = self.git()["Door List"][0]
        with self.assertRaisesRegex(Exception, "No door hangs at 60, 60 in Inn. The next one is at 5, 91"):
            self.says("the door at 60, 60 in Inn becomes a home for rent")
        self.says(f"the door at {float(door['X']) + 1:.0f}, {float(door['Y']):.0f} in Inn becomes a home for rent")
        self.assertEqual(len(self.signs()), 1)

    def test_somebody_else_s_script_stays(self):
        self.changed(lambda root: root["Door List"][0].update(OnFailToOpen=gff.ResRef("my_own")))
        with self.assertRaisesRegex(Exception, "already runs the script my_own at OnFailToOpen"):
            self.says("the front door in Inn becomes a home for rent")
        self.assertEqual((variables_of(self.git()["Door List"][0]).get("House"), self.signs()), (None, []))

    def test_what_is_set_up_wrong(self):
        self.says("the front door in Inn becomes a home for rent")
        self.changed(lambda root: root.update({"Placeable List": gff.List([one for one in root["Placeable List"] if str(one["TemplateResRef"]) != "bay_sign"])}))
        self.says("a smugglers' hole in Inn")
        found = partcheck.looked_over(partcheck.of_files(self.module.files()))
        self.assertEqual([(weight, area) for weight, area, _ in found], [(3, "inn")] * 2)
        for what in ("stands alone: no Cottage Sign has the same number", "leads nowhere: nothing in the module has the tag (empty) (To)"):
            self.assertTrue(any(what in one for _, _, one in found), what)
            self.assertTrue(any(what in one for weight, one in tilesense.remarks(self.module.files(), (), "inn", "") if weight == 3), what)  # who looks at the area hears it
            self.assertFalse(any(what in one for _, one in tilesense.remarks(self.module.files(), (), "mill", "")), what)
            self.assertTrue(any(what in one for ask in shelf.LOOSE for one in ask(self.module.files())), what)


class Without(unittest.TestCase):
    def test_a_module_without_ready_parts(self):
        module = self.enterContext(paper.opened(test_shops.world()))
        module.call("new_area", name="Millbrook", tileset="tkeep", rooms="a hall")
        self.assertIn("no ready parts", "\n".join(map(str, module.call("use_ready_part", what="what does this module have?"))))
        with self.assertRaisesRegex(Exception, "no ready part for 'storage chest'"):
            module.call("use_ready_part", what="a storage chest in Millbrook")
        self.assertEqual(partcheck.looked_over(partcheck.of_files(module.files())), [])


if __name__ == "__main__":
    unittest.main()
