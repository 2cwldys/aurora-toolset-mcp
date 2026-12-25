"""Tests of the store: a made-up module with a lever that opens a door"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import erf, gff
from nwn.types import FileMagic

import allowed
import test_harness as base
import content
import footprint
import newmodule
import store
import test_rehearsal
import whole
from creatures import text
from module_check import packed

LEVER = '''// GetLocalInt(oPC, "no_such") in a comment is none
#include "inc_mill"
void main()
{
    object oDoor = GetObjectByTag("MILL_DOOR"); /* SetLocalInt(oDoor, "nor_this", 1);
    */
    SetLocalInt(GetModule(), MILL_OPEN, GetLocalInt(OBJECT_SELF, "nTimes") + 1);
    AddJournalQuestEntry("mill", 2, GetLastUsedBy());
}
'''


def one(**fields):
    return gff.Struct(4, **{k: gff.ResRef(v) if k in ("OnUsed", "OnOpen", "OnEnter", "TemplateResRef", "Conversation") else v for k, v in fields.items()})


def blueprint(kind, fields):
    return packed(fields, kind.encode() + b" ")


def module(path, files):
    with path.open("wb") as handle, erf.Writer(handle, FileMagic(b"MOD ")) as out:
        for name, data in files.items():
            out.add_file_data(name, data)
    return path


def world():
    """For kept results: a meadow with a mill that has a lever, a script of its own and somebody who works there"""
    import paper
    from test_kept import MEADOW
    grass = gff.List([gff.Struct(1, Tile_ID=gff.Int(0), Tile_Orientation=gff.Int(0), Tile_Height=gff.Int(0)) for _ in range(4)])
    lever = one(Tag=gff.CExoString("MILL_LEVER"), LocName=text("Rusty Lever"), TemplateResRef="", X=gff.Float(4.0), Y=gff.Float(5.0), OnUsed=gff.ResRef("mill_lever"))
    miller = {"Tag": gff.CExoString("MILLER"), "FirstName": text("The Miller"), "TemplateResRef": "miller"}
    mill = {
        "mill.are": blueprint("ARE", gff.Struct(0xFFFFFFFF, Name=text("Old Mill"), Tag=gff.CExoString("mill"), Tileset=gff.ResRef("tmead"), Width=gff.Int(2), Height=gff.Int(2), Tile_List=grass)),
        "mill.git": blueprint("GIT", gff.Struct(0xFFFFFFFF, **{"Placeable List": gff.List([lever]), "Creature List": gff.List([one(**miller, XPosition=gff.Float(9.0), YPosition=gff.Float(9.0))])})),
        "miller.utc": blueprint("UTC", one(**miller)), "mill_lever.nss": b'#include "inc_mill"\r\nvoid main() { SetLocalInt(GetModule(), MILL, 1); }\r\n', "mill_lever.ncs": b"NCS V1.0", "inc_mill.nss": b'const string MILL = "mill_open";\r\n'}
    return paper.World({"tmead.set": MEADOW.encode(), **paper.prints("placeable", {"plc_well": "Well"})}, {}, mill | whole.area_files(mill, "mill"))


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (self.dir / "work").mkdir()
        self.enterContext(mock.patch.object(allowed, "WORKSPACE", self.dir / "work"))
        self.enterContext(mock.patch.object(allowed, "opened", Path))
        self.enterContext(mock.patch.object(allowed, "may", lambda path, write=False: True))
        self.enterContext(mock.patch.object(store.palette, "game_text", lambda n: ""))
        self.places = mock.patch.object(store, "places", lambda: [self.dir])
        self.places.start()
        self.addCleanup(mock.patch.stopall)
        lever = one(Tag=gff.CExoString("MILL_LEVER"), LocName=text("Rusty Lever"), TemplateResRef="plc_lever", OnUsed="mill_lever", XPosition=gff.Float(4.0), YPosition=gff.Float(5.0),
                    VarTable=gff.List([gff.Struct(0, Name=gff.CExoString("nTimes"), Type=gff.Dword(1), Value=gff.Int(3))]))
        door = one(Tag=gff.CExoString("MILL_DOOR"), LocName=text("Oak Door"), OnOpen="mill_door", Locked=gff.Byte(1), OpenLockDC=gff.Byte(25), X=gff.Float(1.0), Y=gff.Float(2.0))
        self.files = {
            "mill.are": blueprint("ARE", gff.Struct(0xFFFFFFFF, Name=text("Old Mill"), Tag=gff.CExoString("mill"), Tileset=gff.ResRef("ttr01"), Width=gff.Int(4), Height=gff.Int(3), OnEnter=gff.ResRef("nw_enter"))),
            "mill.git": blueprint("GIT", gff.Struct(0xFFFFFFFF, **{"Placeable List": gff.List([lever, lever]), "Door List": gff.List([door])})),
            "mill_lever.nss": LEVER.encode(), "inc_mill.nss": b'const string MILL_OPEN = "nMillOpen";\n', "mill_door.nss": b'void main()\r\n{\r\n    if (GetLocalInt(GetModule(), "nMillOpen") > 3) SpeakString("It creaks");\r\n}\r\n',
            "hidden.ncs": b"NCS V1.0", "rats.2da": b"2DA V2.0\n\n  Label Teeth\n0 Brown 4\n1 White 8\n", "broken.utc": b"no such thing"}
        self.path = module(self.dir / "Mill Town.mod", self.files)

    def number(self, words):
        return store.re.search(r"^\[(\d+)\]", store.look(words), store.re.M)[1]


class Store(Base):
    def test_it_is_found_by_words(self):
        said = store.add("mill town")
        self.assertRegex(said, r"In the store: Mill Town, .*4 scripts, 2 placeables, 1 door, 1 area, 1 table")
        self.assertIn("Could not be read: broken.utc", said)
        self.assertRegex(store.look("which rusty lever"), r"\[\d+\] placeable Rusty Lever \(plc_lever, MILL_LEVER\), Old Mill at 4, 5, Mill Town, 2 of them")
        self.assertRegex(store.look("creaking"), r"script mill_door.*\n    3: if \(GetLocalInt")
        self.assertRegex(store.look("white teeth"), r"table rats, Mill Town: 2 rows: Label, Teeth\n    4: 0|table rats, Mill Town: 2 rows: Label, Teeth\n    3: Label Teeth\n    5: 1 White 8")
        self.assertIn("a door locked".split()[1], store.look("a locked door"))
        self.assertRegex(store.look("oak"), r"opens one:\n\[\d+\] door Oak Door")
        self.assertIn("none with all of the words", store.look("lever dragon"))
        self.assertIn("nothing about dragon", store.look("dragon"))
        self.assertIn("only compiled", store.look("hidden"))
        with self.assertRaisesRegex(ValueError, "'Moon' isn't in the store. There: mill town"):
            store.look("Moon > lever")

    def test_from_the_lever_to_the_door(self):
        store.add("Mill Town.mod")
        lever = store.look(self.number("rusty lever"))
        self.assertIn("Variables: nTimes = 3.", lever)
        self.assertRegex(lever, r"OnUsed: \[\d+\] mill_lever: looks for MILL_DOOR \(line 5\); sets nMillOpen = GetLocalInt\(OBJECT_SELF, \"nTimes\"\) \+ 1 \(line 7\); reads nTimes \(line 7\)")
        self.assertRegex(lever, r"nMillOpen: .*\[\d+\] script mill_door reads it, line 3")
        self.assertNotIn("no_such", lever + store.look("mill_lever").split("\n1: ")[0])
        script = store.look("mill_lever")
        self.assertRegex(script, r"Started by \[\d+\] placeable Rusty Lever, Old Mill at 4, 5 \(OnUsed\)")
        self.assertRegex(script, r"writes mill \(line 8\)")
        self.assertRegex(script, r"Includes \[\d+\] inc_mill\.")
        self.assertRegex(store.look(f"{self.number('mill_lever')}:7"), r"\n7:     SetLocalInt")
        door = store.look("Mill Town > oak door")
        self.assertRegex(door, r"door Oak Door \(MILL_DOOR\), Old Mill at 1, 2, Mill Town: locked, lock DC 25")
        self.assertRegex(door, r"By its tag MILL_DOOR: \[\d+\] script mill_lever looks for it, line 5")
        self.assertRegex(store.look("Old Mill"), r"area Old Mill \(mill\), Mill Town: 4x3 tiles of ttr01, 1 door, 2 placeables|area Old Mill \(mill\), Mill Town: 4x3 tiles of ttr01, 2 placeables, 1 door")
        self.assertIn("nw_enter, not in here", store.look("Old Mill"))

    def test_put_in_again_and_gone(self):
        store.add("Mill Town")
        self.assertIn("in the store already", store.add("Mill Town"))
        module(self.path, self.files | {"moon.nss": b"void main() {} // moonlight"})
        self.assertIn("was changed since", store.look("mill_door"))
        self.assertIn("Read again: Mill Town", store.add("Mill Town", keep=True))
        self.assertIn("moon", store.look("moonlight"))
        self.path.unlink()
        self.assertIn("It creaks", store.look("mill_door"))  # out of the copy
        self.assertIn("with a copy", store.look(""))

    def test_clearing_leaves_the_files(self):
        self.assertIn("The store is empty", store.look("lever"))
        self.assertIn("empty already", store.clear("everything"))
        store.add("Mill Town")
        module(self.dir / "Second.erf", {"moon.nss": b"void main() {}"})
        store.add("second")
        with self.assertRaisesRegex(ValueError, "Nothing was cleared"):
            store.clear("Moon")
        self.assertIn("Cleared: Second", store.clear("second"))
        self.assertIn("nothing about moon", store.look("moon"))
        self.assertIn("The files themselves were not touched", store.clear("everything"))
        self.assertEqual(list(store.folder().rglob("*.db")), [])
        self.assertTrue(self.path.exists() and (self.dir / "Second.erf").exists())

    def test_a_folder_and_two_of_one_name(self):
        module(self.dir / "Mill Town.hak", {"plc_x.mdl": b"model"})
        (self.dir / "rats.2da").write_bytes(self.files["rats.2da"])
        self.assertEqual(store.add(str(self.dir)).count("In the store"), 3)
        self.assertIn("Mill Town.mod (.mod", store.look(""))
        self.assertIn("model plc_x, Mill Town", store.look("plc_x"))

    def test_broken_and_hostile_files(self):
        (self.dir / "junk.mod").write_bytes(b"MOD V1.0" + b"\xff" * 200)
        self.assertIn("NOT put in: junk.mod is broken", store.add("junk"))
        data = bytearray(module(self.dir / "liar.mod", {"moon.nss": b"void main() {}", "sun.nss": b"void main() {}"}).read_bytes())
        at = int.from_bytes(data[28:32], "little")
        data[at + 4:at + 8] = (2 ** 31).to_bytes(4, "little")  # a size far beyond the file
        (self.dir / "liar.mod").write_bytes(data)
        self.assertRegex(store.add("liar"), "1 script. 1 files with names or sizes that can't be were left out")
        data = module(self.dir / "way.mod", {"abcdefgh.nss": b"void main() {}"}).read_bytes().replace(b"abcdefgh", b"..\\..\\ab")
        (self.dir / "way.mod").write_bytes(data)
        self.assertIn("nothing that can be found. 1 files with names", store.add("way"))
        with self.assertRaisesRegex(ValueError, "Nothing was put in"):
            store.add("nobody")

    def test_things_without_their_area(self):
        module(self.dir / "half.mod", {"mill.git": self.files["mill.git"]})
        self.assertIn("1 area", store.add("half"))
        self.assertIn("mill at 1, 2, half", store.look("oak door"))

    def test_our_own_line_is_no_part_of_a_script(self):
        module(self.dir / "ours.mod", {"moon.nss": b"void main() {}\r\n\r\n// " + footprint.SIGN + b", update 74 | weapons 1.0 | 2026-12-25\r\n"})
        store.add("ours")
        self.assertIn("nothing about weapons", store.look("weapons"))

    def test_a_library_says_what_it_is_about(self):
        def about(file, kind, raw):
            return "moves a barrier" if kind == "script" and "DOOR" in raw else ""
        with mock.patch.object(store, "ABOUT", [lambda *_: 1 / 0, about]):
            store.add("Mill Town")
        self.assertRegex(store.look("barrier"), r"1 hit, .*\n\[\d+\] script mill_lever, Mill Town: 9 lines; moves a barrier")

    def test_the_users_own_modules_are_found_by_name(self):
        self.places.stop()
        with mock.patch.object(store.environ, "resolve_alias", lambda alias: self.dir / alias.name):
            self.assertIn(self.dir / "MODULES", store.places())

    def test_the_tool(self):
        aurora_mcp = base.aurora_mcp
        self.assertIn("In the store", aurora_mcp.store("add", "Mill Town"))
        self.assertIn("Rusty Lever", aurora_mcp.store("look", "lever"))
        self.assertIn("Cleared", aurora_mcp.store("clear", "everything"))


class Takeover(Base):
    """An area with a lever, a door, a talk and an include comes into a module that has other things under some of its names"""
    def setUp(self):
        super().setUp()
        bob = blueprint("UTC", one(Tag=gff.CExoString("BOB"), FirstName=text("Bob"), TemplateResRef="bob", Conversation="bob_talk", ScriptSpawn=gff.ResRef("bob_spawn"), FactionID=gff.Word(5)))
        talk = blueprint("DLG", gff.Struct(0xFFFFFFFF, EntryList=gff.List([gff.Struct(0, Text=text("The mill is loud"), Script=gff.ResRef("mill_door"))])))
        way = one(Tag=gff.CExoString("MILL_WAY"), LocName=text("Gate"), LinkedTo=gff.CExoString("TOWN_GATE"), X=gff.Float(1.0), Y=gff.Float(2.0))
        place = store.load_gff(self.files["mill.git"])[0]
        place["Creature List"] = gff.List([one(Tag=gff.CExoString("BOB"), FirstName=text("Bob"), TemplateResRef="bob", XPosition=gff.Float(1.0), YPosition=gff.Float(1.0))])
        place["Door List"].append(way)
        factions = gff.List([*(gff.Struct(n, FactionName=gff.CExoString(name)) for n, name in enumerate(("PC", "Hostile", "Commoner", "Merchant", "Defender", "Millers"))), *(gff.Struct(n, FactionName=gff.CExoString(name), FactionParentID=gff.Dword(parent)) for n, name, parent in ((6, "Rats", 1), (7, "Kobolds", 3), (8, "Peddlers", 3), (9, "Captives", 1)))])
        views = gff.List([gff.Struct(n, FactionID1=gff.Dword(who), FactionID2=gff.Dword(group), FactionRep=gff.Dword(view)) for n, (who, group, view) in enumerate(((0, 1, 0), (0, 5, 50), (0, 7, 0), (0, 8, 50), (0, 9, 50), (7, 8, 0)))])
        self.files |= {"mill.git": blueprint("GIT", place), "bob.utc": bob, "bob_talk.dlg": talk, "repute.fac": blueprint("FAC", gff.Struct(0xFFFFFFFF, FactionList=factions, RepList=views)),
                       "bob_spawn.nss": b'#include "inc_mill"\nvoid main() { SpeakString("bob"); CreateItemOnObject("flour"); object o = GetObjectByTag("flour"); }\n', "bob_spawn.ncs": b"NCS bob",
                       "flour.uti": blueprint("UTI", one(Tag=gff.CExoString("flour"), LocalizedName=text("Flour"), TemplateResRef="flour")),
                       "town.are": blueprint("ARE", gff.Struct(0xFFFFFFFF, Name=text("Town"), Tag=gff.CExoString("town"), Tileset=gff.ResRef("ttr01"), Width=gff.Int(2), Height=gff.Int(2))),
                       "town.git": blueprint("GIT", gff.Struct(0xFFFFFFFF, **{"Door List": gff.List([one(Tag=gff.CExoString("TOWN_GATE"), LocName=text("Town Gate"), X=gff.Float(1.0), Y=gff.Float(2.0))])})),
                       "module.ifo": blueprint("IFO", gff.Struct(0xFFFFFFFF, Mod_Name=text("Mill Town"), Mod_Description=text("Made by Ann. You may use the areas. Credits: Ann."), Mod_CustomTlk=gff.CExoString("")))}
        del self.files["broken.utc"]
        module(self.path, self.files)
        self.before = self.path.read_bytes()
        store.add("Mill Town")
        self.has("ttr01")

    def tearDown(self):
        self.assertEqual(self.path.read_bytes(), self.before)  # the module it comes from is only read

    def has(self, *grounds):
        """The tilesets that the game has here, and nothing else"""
        there = {f"{one}.set": b"[GENERAL]" for one in grounds}
        for one in (mock.patch.multiple(store.takeover.rulebook, base=lambda: there, shipped=lambda: there), mock.patch.object(store.takeover.tilebook, "base", dict), mock.patch.object(store, "game_has", lambda file: None)):
            self.enterContext(one)

    def taken(self, what, own):
        return store.take(what, own, [])

    def test_all_that_belongs_to_an_area_comes_along(self):
        plan, said = self.taken("Mill Town > Old Mill", {})
        self.assertEqual(sorted(plan.files), ["bob.utc", "bob_spawn.ncs", "bob_spawn.nss", "bob_talk.dlg", "flour.uti", "inc_mill.nss", "mill.are", "mill.git", "mill_door.nss", "mill_lever.nss"])
        self.assertTrue(plan.files["mill_lever.nss"].startswith(self.files["mill_lever.nss"].rstrip()))  # nothing had to change in it
        self.assertEqual((plan.renamed, plan.loose), ({}, ["mill_door", "mill_lever"]))
        self.assertTrue(said.startswith("Tell the user: Mill Town says of itself: Made by Ann. You may use the areas."), said)
        self.assertRegex(said, "About its use: .*You may use the areas. Credits: Ann")
        self.assertIn("MILL_WAY in Old Mill led to TOWN_GATE in Town", said)
        self.assertIn("written into the journal of this module: mill", said)
        self.assertIn("Factions: 1 person of Millers joins the commoners. Whether", said)
        self.assertEqual(int(store.load_gff(plan.files["bob.utc"])[0]["FactionID"]), 2)
        self.assertEqual([store.takeover.standard(n, store.takeover.factions(self.files)) for n in (1, 5, 6, 7, 8, 9, 99)], [1, 2, 1, 1, 3, 2, 2])  # kobolds were made from the merchants and fight the player, captives from the hostile ones and don't

    def test_who_fights_the_player_there_does_so_here(self):
        one_of = lambda tag, group: one(Tag=gff.CExoString(tag), FirstName=text(tag), TemplateResRef="", XPosition=gff.Float(1.0), YPosition=gff.Float(1.0), FactionID=gff.Word(group))
        place = store.load_gff(self.files["mill.git"])[0]
        place["Creature List"] = gff.List([*(one_of("KOBOLD", 7) for _ in range(3)), one_of("PEDDLER", 8), one_of("RAT", 6), one_of("CAPTIVE", 9)])
        files = self.files | {"mill.git": blueprint("GIT", place)}
        group = lambda plan: [int(who["FactionID"]) for who in store.load_gff(plan.files["mill.git"])[0]["Creature List"]]
        plan = store.takeover.planned(["mill"], files, {})
        self.assertEqual(group(plan), [1, 1, 1, 3, 1, 2])
        said = " ".join(plan.said)
        for row in ("3 people of Kobolds join the hostile ones;", "1 person of Peddlers joins the merchants", "1 person of Rats joins the hostile ones", "1 person of Captives joins the commoners, for that group was made from the hostile ones and left the player alone there"):
            self.assertIn(row, said)
        ours = gff.List([gff.Struct(n, FactionName=gff.CExoString(name)) for n, name in enumerate(("PC", "Hostile", "Commoner", "Merchant", "Defender", "Guards", "kobolds"))])
        plan = store.takeover.planned(["mill"], files, {"repute.fac": blueprint("FAC", gff.Struct(0xFFFFFFFF, FactionList=ours))})
        self.assertEqual(group(plan), [6, 6, 6, 3, 1, 2])  # a group of the same name is taken first
        self.assertIn("3 people of Kobolds join kobolds, which is here too", " ".join(plan.said))

    def test_scripts_that_turn_people_against_the_player(self):
        files = self.files | {"inc_mill.nss": b"void Wake(object o)\n{\n  ChangeToStandardFaction(o, STANDARD_FACTION_HOSTILE);\n}\nvoid Angry(object o) { Wake(o); }\nvoid Calm() { }\n",
                              "mill_door.nss": b'#include "inc_mill"\nvoid main() { Angry(OBJECT_SELF); }\n', "mill_lever.nss": b'#include "inc_mill"\nvoid main() { Calm(); } // Wake(\n',
                              "far.nss": b'void main() { AdjustReputation(GetFirstPC(), GetObjectByTag("BOB"), -100); }\n', "other.nss": b'void main() { AdjustReputation(GetFirstPC(), GetObjectByTag("NOBODY"), -100); }\n'}
        said = store.takeover.planned(["mill"], files, {}).said
        self.assertIn("Scripts that change who fights whom, and come along: mill_door.nss", said)
        self.assertIn("Scripts that change who fights whom, speak of somebody here and stay behind: far.nss", said)

    def test_names_that_are_taken_get_new_ones_and_all_follows(self):
        own = {"inc_mill.nss": b'const string MILL_OPEN = "other";\n', "bob_talk.dlg": blueprint("DLG", gff.Struct(0xFFFFFFFF, NumWords=gff.Dword(3))), "flour.uti": blueprint("UTI", one(Tag=gff.CExoString("x"), TemplateResRef="flour")),
               "mill_door.nss": self.files["mill_door.nss"], "bob_spawn.nss": self.files["bob_spawn.nss"], "repute.fac": self.files["repute.fac"]}
        plan, said = self.taken("Mill Town > Old Mill", own)
        self.assertEqual(plan.renamed, {"inc_mill": "inc_mil2", "bob_talk": "bob_tal2", "flour": "flou2", "bob_spawn": "bob_spaw2"})  # bob_spawn is the same, but includes another inc_mill
        self.assertEqual(plan.there, ["mill_door.nss"])
        self.assertFalse(set(plan.files) & set(own))
        self.assertIn('#include "inc_mil2"', plan.files["mill_lever.nss"].decode())
        self.assertEqual(plan.files["bob_spaw2.nss"].decode().splitlines()[1], 'void main() { SpeakString("bob"); CreateItemOnObject("flou2"); object o = GetObjectByTag("flour"); }')
        self.assertNotIn("bob_spaw2.ncs", plan.files)  # it was compiled from the old text
        self.assertEqual(plan.loose, ["bob_spaw2", "mill_lever"])
        bob = store.load_gff(plan.files["bob.utc"])[0]
        self.assertEqual((str(bob["Conversation"]), str(bob["ScriptSpawn"]), int(bob["FactionID"])), ("bob_tal2", "bob_spaw2", 5))
        self.assertEqual(str(store.load_gff(plan.files["flou2.uti"])[0]["TemplateResRef"]), "flou2")
        self.assertIn("inc_mill -> inc_mil2", said)

    def test_a_script_of_the_game_that_was_changed_there_gets_its_own_name(self):
        game = {"mill_door.nss": self.files["mill_door.nss"], "bob_spawn.nss": b"void main() { }", "bob_spawn.ncs": b"NCS of the game"}
        self.files["mill_lever.nss"] = b'const string WAKE = "bob_spawn";\nvoid main() { ExecuteScript("bob_spawn", OBJECT_SELF); ExecuteScript(WAKE); SetEventScript(OBJECT_SELF, 5009, "bob_spawn"); ExecuteScript("bob_" + GetTag(OBJECT_SELF)); Later("bob_spawn"); }\n'
        module(self.path, self.files)
        self.before = self.path.read_bytes()
        store.add("Mill Town")
        with mock.patch.object(store, "game_has", game.get):
            plan, said = self.taken("Mill Town > Old Mill", {})
        self.assertIn("its own version of bob_spawn, which the game has, too. Here it is called bob_spaw2, and only what comes along uses it: under the game's name everybody", said)
        lever = plan.files["mill_lever.nss"].decode()
        self.assertIn('ExecuteScript("bob_spaw2", OBJECT_SELF); ExecuteScript(WAKE); SetEventScript(OBJECT_SELF, 5009, "bob_spaw2");', lever)  # who calls it by name calls the new one
        self.assertIn("whether they mean what has another name now, so look: mill_lever, line 2: \"bob_spawn\"", said)  # Later("bob_spawn")
        self.assertIn("Names that a script only puts together, so look whether they are there: ", said)  # and what nobody can follow is named
        self.assertEqual((plan.renamed, plan.there), ({"bob_spawn": "bob_spaw2"}, ["mill_door.nss"]))  # else everybody in this module would get the other one, and the toolset leaves both out
        self.assertEqual(str(store.load_gff(plan.files["bob.utc"])[0]["ScriptSpawn"]), "bob_spaw2")

    def test_an_area_of_the_same_name(self):
        own = {"mill.are": self.files["town.are"], "mill.git": self.files["town.git"]}
        plan, _ = self.taken("Mill Town > Old Mill", own)
        self.assertLessEqual({"mil2.are", "mil2.git"}, set(plan.files))
        again, said = store.take("Mill Town > Old Mill", dict(self.files), [])
        self.assertEqual(again.files, {})
        self.assertIn("this module has all of it already", said)

    def test_somebody_by_number(self):
        plan, _ = self.taken(self.number("Bob"), {})
        self.assertIn("bob.utc", plan.files)
        self.assertNotIn("mill.are", plan.files)
        lever = store.re.search(r"\[(\d+)\] placeable Rusty", store.look("rusty lever"))[1]
        with self.assertRaisesRegex(ValueError, "only stands in Old Mill at 4, 5. Take that area"):
            store.take(lever, {}, [])

    def test_a_tileset_that_is_missing(self):
        self.has()
        with self.assertRaisesRegex(ValueError, "stands on the tileset ttr01, which this module doesn't have.*Nothing was taken"):
            store.take("Mill Town > Old Mill", {}, [])
        self.has("ttr01")
        module(self.dir / "twins.mod", {f"{name}.{kind}": self.files[f"town.{kind}"] for name in ("east", "west") for kind in ("are", "git")})
        store.add("twins")
        with self.assertRaisesRegex(ValueError, r"twins has 2 of that name. Take one by its number: \[\d+\] area Town \(east"):
            store.take("twins > Town", {}, [])
        self.assertIn("area: west", store.take("twins > west", {}, [])[1])
        with self.assertRaisesRegex(ValueError, "Say from where"):
            store.take("Old Mill", {}, [])

    def test_through_the_tool_into_the_open_module(self):
        aurora_mcp, played = base.aurora_mcp, base.WithToolset("call")
        with mock.patch.object(aurora_mcp, "session", None), mock.patch.object(aurora_mcp, "DATA", aurora_mcp.DATA), mock.patch.object(aurora_mcp.tilesense, "NOTES", aurora_mcp.tilesense.NOTES):
            played.setUp()
            base.write_mod(played.mod, extra={"flour.uti": blueprint("UTI", one(Tag=gff.CExoString("x"), TemplateResRef="flour"))})
            brought, made = [], []

            def comes(plan, show="", signed=False):
                brought.append((show, signed))
                module(played.mod, played.drv.check.files() | plan.drv.check.kept)
                return []
            work = mock.Mock(brought=comes)
            work.plan.return_value.drv.check.kept = {}
            store.agree(store.rights_of("Mill Town > Old Mill"), "yes, she said I may")
            with mock.patch.object(aurora_mcp, "jobs", lambda: work), mock.patch.object(aurora_mcp, "scripts_made", lambda scripts: made.append(scripts) or []):
                error, said, _ = played.call("store", do="take", what="Mill Town > Old Mill")
                self.assertFalse(error, said)
                self.assertIn("files: area: mill; ", said)
            self.assertEqual(brought, [("mill", True)])  # what others made gets no line of ours
            self.assertEqual(sorted(made[0]), ["bob_spawn", "mill_door", "mill_lever"])
            there = played.drv.check.files()
            self.assertIn('CreateItemOnObject("flou2")', there["bob_spawn.nss"].decode())
            self.assertTrue({"area1.are", "mill.are", "mill.git", "bob_talk.dlg", "inc_mill.nss", "flour.uti", "flou2.uti"} <= set(there))

    def test_it_is_shown_first_and_the_next_step_finds_it(self):
        """On the stage the area lies in a copy of the module: seen on the page, measured by the tools that look, and nothing is written before the yes"""
        aurora_mcp, played = base.aurora_mcp, test_rehearsal.Stage("fine")
        ground = store.load_gff(self.files["mill.are"])[0]
        ground |= {"Tileset": gff.ResRef("thill"), "Tile_List": gff.List([gff.Struct(1, Tile_ID=gff.Int(0), Tile_Orientation=gff.Int(0), Tile_Height=gff.Int(0)) for _ in range(12)])}
        module(self.path, self.files | {"mill.are": blueprint("ARE", ground)})
        self.before = self.path.read_bytes()
        store.add("Mill Town")
        self.has("thill")
        with mock.patch.object(aurora_mcp, "session", None), mock.patch.object(aurora_mcp, "DATA", aurora_mcp.DATA), mock.patch.object(aurora_mcp.tilesense, "NOTES", aurora_mcp.tilesense.NOTES):
            self.addCleanup(played.doCleanups)
            played.setUp()
            text = played.fine("store", do="take", what="Mill Town > Old Mill")
            self.assertIn("NOTHING WAS MADE YET. Preview 1: 1. take Mill Town > Old Mill.\nTell the user: Mill Town says of itself: Made by Ann.", text)
            self.assertIn("MILL_WAY in Old Mill led to TOWN_GATE in Town", text)
            self.assertIn("10 files: area: mill; ", text)
            self.assertNotIn("saved module", text)
            self.assertIn("Credits: Ann", played.on.area.call_args.kwargs["said"])  # who says yes on the page has read whose it is
            self.assertEqual(played.pages, ["bob-1", "mill-2"])
            self.assertNotIn("NOT there", text)
            self.assertIn("mill | mill | thill | 4 x 3", played.fine("inspect_module"))
            self.assertIn("MILL_LEVER", played.fine("inspect_module", name="mill.git"))
            text = played.fine("place", area="Old Mill", things=[{"what": "Barrel", "x": 5, "y": 5}])  # one barrel, but it stands in what is only shown so far
            self.assertIn("Preview 1, step 2: place Barrel (Old Mill)", text)
            self.assertNotIn("Preview", played.fine("store", do="look", what="lever"))
            text = played.fine("store", do="take", what="Mill Town > Old Mill")  # taken in this very wish
            self.assertIn("Old Mill is there already, as mill. Once more, as a second one? Ask the user", text)
            self.assertNotIn("step 3", text)
            self.assertEqual(len(aurora_mcp.wish.steps), 2)
            played.untouched()
            done, meanwhile = [], played.made()[1]
            with meanwhile, mock.patch.object(aurora_mcp, "made_so", lambda name, values, where=(): done.append((name, values)) or ["done"]):
                played.fine("make_it", user_said="yes, she said I may")
            self.assertEqual([name for name, _ in done], ["store", "place"])
            self.assertIn("NOTHING WAS MADE YET", played.fine("store", do="take", what="Mill Town > Bob"))  # that yes was for the mill
            aurora_mcp.wish = None

    def test_the_work_of_somebody_else_needs_one_yes_even_without_previews(self):
        aurora_mcp, played = base.aurora_mcp, test_rehearsal.Stage("fine")
        with mock.patch.object(aurora_mcp, "session", None), mock.patch.object(aurora_mcp, "DATA", aurora_mcp.DATA), mock.patch.object(aurora_mcp.tilesense, "NOTES", aurora_mcp.tilesense.NOTES):
            self.addCleanup(played.doCleanups)
            played.setUp()
            taken = []
            played.enterContext(mock.patch.object(aurora_mcp, "taken_over", lambda plan, about, real=aurora_mcp.taken_over: real(plan, about) if aurora_mcp.session is not played.drv else taken.append(sorted(plan.files)) or f"{about}\nTaken: {len(plan.files)} files are in the saved module."))
            played.enterContext(mock.patch.object(aurora_mcp, "at_once", lambda *_: (0, [])))
            played.enterContext(mock.patch.object(aurora_mcp, "fast_until", aurora_mcp.time.time() + 600))
            self.assertRegex(store.rights_of("Mill Town > Flour").asks, r"^May I take something over from Mill Town, which isn't marked as your own work \(Mill Town says of itself: Made by Ann\..*Credits: Ann\)\?$")
            said = played.fine("store", do="take", what="Mill Town > Flour")
            self.assertIn("NOTHING WAS MADE YET. Preview 1: 1. take Mill Town > Flour.\nTell the user: Mill Town says of itself: Made by Ann.", said)
            self.assertIn("Then ask the user once", said)
            self.assertEqual(played.pages, [])  # they are asked, but no page opens
            taken.clear()
            error, said, _ = played.call("make_it", number=1)
            self.assertTrue(error)
            self.assertIn("the user has not said yes to it", said)
            with self.assertRaisesRegex(aurora_mcp.ToolError, "NOTHING WAS TAKEN YET. Ask the user: May I take something over from Mill Town"):  # past the preview, such as from a script
                aurora_mcp.store("take", "Mill Town > Flour")
            self.assertEqual(taken, [])
            self.assertIn("Taken: 1 files", played.fine("make_it", number=1, user_said="yes, Ann said so"))
            self.assertEqual(taken, [["flour.uti"]])
            said = played.fine("store", do="take", what="Mill Town > Bob")  # one yes is enough for that source
            self.assertRegex(said, r"^On \d{4}-\d\d-\d\d the user said yes to taking things from Mill Town: 'yes, Ann said so'\.")
            self.assertNotIn("Preview", said)
            self.assertEqual(len(taken), 2)
        ifo = blueprint("IFO", gff.Struct(0xFFFFFFFF, Mod_Description=text("Nobody may use this."), Mod_CustomTlk=gff.CExoString("")))
        module(self.path, self.files | {"module.ifo": ifo})
        self.before = self.path.read_bytes()
        store.add("Mill Town")
        self.assertIn("Nobody may use this", store.rights_of("Mill Town > Flour").asks)  # it says something else now
        store.agree(store.rights_of("Mill Town > Flour"), "yes")
        self.assertEqual(store.rights_of("Mill Town > Flour").asks, "")
        store.clear("Mill Town")
        store.add("Mill Town")
        self.assertTrue(store.rights_of("Mill Town > Flour").asks)

    def test_the_users_own_work_needs_no_yes(self):
        store.give("Old Mill", self.files, [])
        self.assertEqual((store.rights_of("old_mill > Old Mill").asks, store.rights_of("old_mill > Old Mill").told), ("", "old_mill is the user's own work."))
        module(self.dir / "mine.mod", self.files | {"module.ifo": newmodule.files("Mine")["module.ifo"]})
        store.add("mine")
        self.assertEqual(store.rights_of("mine > Flour").asks, "")

    def test_what_is_there_already_is_no_wish(self):
        aurora_mcp, played = base.aurora_mcp, test_rehearsal.Stage("fine")
        with mock.patch.object(aurora_mcp, "session", None), mock.patch.object(aurora_mcp, "DATA", aurora_mcp.DATA), mock.patch.object(aurora_mcp.tilesense, "NOTES", aurora_mcp.tilesense.NOTES):
            self.addCleanup(played.doCleanups)
            played.setUp()
            base.write_mod(played.mod, extra={"flour.uti": self.files["flour.uti"]})
            text = played.fine("store", do="take", what="Mill Town > Flour")
            self.assertIn("this module has all of it already", text)
            self.assertNotIn("Preview", text)
            self.assertIsNone(aurora_mcp.wish)

    def test_given_and_taken_again(self):
        said = store.give("Old Mill", self.files, ["my_hak"])
        self.assertIn('store("take", "old_mill > Old Mill")', said)
        plan, _ = self.taken("old_mill > Old Mill", {})
        self.assertIn("mill.git", plan.files)
        self.assertIn("what was only given into the store is gone", store.clear("old_mill"))
        self.assertEqual(list((store.folder() / "own").glob("*")), [])


if __name__ == "__main__":
    unittest.main()
