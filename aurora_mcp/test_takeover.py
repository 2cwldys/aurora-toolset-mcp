"""Tests of taking areas, people and scripts over from another module: two made-up modules, without the game"""
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff

import footprint
import parcel
import rulebook
import store
import takeover
from creatures import text
from module_check import load_gff, packed, with_variables
from test_store import module

NONE = 0xFFFFFFFF
TABLES = {"ttx01.set": b"[GENERAL]", "placeables.2da": b"2DA V2.0\n\n Label ModelName\n0 Barrel barrel\n1 Chest chest\n", "appearance.2da": b"2DA V2.0\n\n LABEL RACE\n0 Dwarf d\n1 Elf e\n"}


def file(kind, **fields):
    return packed(gff.Struct(NONE, **fields), kind.encode() + b" ")


def standing(tag, **fields):
    return gff.Struct(4, Tag=gff.CExoString(tag), **fields)


def compiled(*texts):
    return b"NCS V1.0B" + b"".join(b"\x04\x05" + len(one).to_bytes(2, "big") + one.encode() for one in texts) + b"\x20\x00"


def sides(*names):
    return file("FAC", FactionList=gff.List([gff.Struct(n, FactionName=gff.CExoString(name), FactionParentID=gff.Dword(up)) for n, (name, up) in enumerate(names)]))


USUAL = [(name, NONE) for name in ("PC", "Hostile", "Commoner", "Merchant", "Defender")]
ENTER = '// "bob" in a comment stays\r\n#include "inc_mill"\r\nvoid main() { ExecuteScript(NEXT, OBJECT_SELF); CreateObject(OBJECT_TYPE_CREATURE, "Bob", l); object o = GetObjectByTag("WELL"); AddJournalQuestEntry("mill", 1, o); }'


def theirs():
    """A module with a mill, its cellar and a yard, and a miller who belongs to a faction of theirs"""
    door = standing("MILL_DOOR", LinkedTo=gff.CExoString("YARD_GATE"), LinkedToFlags=gff.Byte(1), FactionID=gff.Dword(5))
    cellar = standing("HATCH", LinkedTo=gff.CExoString("CELLAR_UP"), LinkedToFlags=gff.Byte(1))
    bob = standing("BOB", TemplateResRef=gff.ResRef("bob"), FactionID=gff.Word(5), Conversation=gff.ResRef("bob_talk"))
    return {
        "module.ifo": file("IFO", Mod_HakList=gff.List([gff.Struct(8, Mod_Hak=gff.CExoString("their_things"))])),
        "repute.fac": sides(*USUAL, ("Millers", 4)),
        "module.jrl": file("JRL", Categories=gff.List([gff.Struct(0, Tag=gff.CExoString("mill"), Name=text("The broken mill"))])),
        "mill.are": file("ARE", Name=text("Old Mill"), Tag=gff.CExoString("mill"), Tileset=gff.ResRef("ttx01"), Width=gff.Int(2), Height=gff.Int(2), OnEnter=gff.ResRef("mill_enter")),
        "mill.git": file("GIT", **{"Creature List": gff.List([bob]), "Door List": gff.List([door, cellar]), "Placeable List": gff.List([standing("BARREL", Appearance=gff.Dword(1))])}),
        "cellar.are": file("ARE", Name=text("Mill Cellar"), Tileset=gff.ResRef("ttx01")),
        "cellar.git": file("GIT", **{"Door List": gff.List([standing("CELLAR_UP", LinkedTo=gff.CExoString("HATCH"))])}),
        "yard.are": file("ARE", Name=text("Yard"), Tileset=gff.ResRef("ttx01")),
        "yard.git": file("GIT", **{"Door List": gff.List([standing("YARD_GATE")]), "Placeable List": gff.List([standing("WELL")])}),
        "mill_enter.nss": ENTER.encode(), "mill_enter.ncs": compiled("mill_next", "Bob", "WELL"), "inc_mill.nss": b'const string NEXT = "mill_next";', "mill_next.nss": b"void main() {}", "mill_next.ncs": compiled(),
        "bob.utc": file("UTC", FirstName=text("Bob"), TemplateResRef=gff.ResRef("bob"), Conversation=gff.ResRef("bob_talk"), FactionID=gff.Word(5), Comment=gff.CExoString("a miller")),
        "bob_talk.dlg": file("DLG", EntryList=gff.List([gff.Struct(0, Text=text("Hello"), Script=gff.ResRef("mill_next"))])),
    }


def world():
    """For a kept result: that module beside the open one, which has a Bob of its own"""
    import paper
    import plans
    from terrain import Tileset
    from test_kept import MEADOW
    ground, made = Tileset(MEADOW.encode()), theirs()
    fields, kind = load_gff(made["module.ifo"])
    with_variables(fields, {"aurora_mcp": footprint.SIGN.decode()})
    made["module.ifo"] = packed(fields, kind)  # the user's own work, so nobody has to be asked
    ground.file, ground.title, ground.haks, ground.usual["default"], ground.entries = "ttx01", "Meadow", (), "Grass", []
    plan = plans.Plan({}, (), lambda name: ground)
    for name in ("Old Mill", "Mill Cellar", "Yard"):
        area, code = plan.new_area(name, ground, 3, 3), name.split()[-1].lower()
        fields, kind = load_gff(plan.drv.check.files()[f"{area}.are"])
        fields["SkyBox"] = gff.Byte(0)  # an installed game would give it one, and GitHub has none
        if code == "mill":
            fields["OnEnter"] = gff.ResRef("mill_enter")
        things = load_gff(made[f"{code}.git"])[0]
        for one in (one for rows in things.values() if isinstance(rows, list) for one in rows):
            one |= {"XPosition": gff.Float(12), "YPosition": gff.Float(9)} if str(one["Tag"]) == "BOB" else {"X": gff.Float(15), "Y": gff.Float(15)}
        made |= {f"{code}.are": packed(fields, kind), f"{code}.git": packed(things, load_gff(made[f"{code}.git"])[1])}
    return paper.World({**TABLES, "ttx01.set": MEADOW.encode()}, module={"bob.utc": file("UTC", FirstName=text("Bobby"), TemplateResRef=gff.ResRef("bob"))}, others={"Chapter9": made})


class Takes(unittest.TestCase):
    def setUp(self):
        self.dir = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (self.dir / "work").mkdir()
        self.enterContext(mock.patch.object(store.allowed, "WORKSPACE", self.dir / "work"))
        self.enterContext(mock.patch.multiple(store.allowed, opened=Path, may=lambda path, write=False: True))
        self.enterContext(mock.patch.object(store.palette, "game_text", lambda n: ""))
        self.enterContext(mock.patch.object(store, "places", lambda: [self.dir]))
        self.enterContext(mock.patch.multiple(rulebook, base=lambda: TABLES, shipped=lambda: TABLES))
        self.enterContext(mock.patch.object(takeover.tilebook, "base", lambda: {"nw_gam2.utc": b""}))
        self.enterContext(mock.patch.object(takeover.hakbox, "hak_folder", lambda: self.dir))
        self.theirs = theirs()
        self.mine = {"module.ifo": file("IFO"), "repute.fac": sides(*USUAL), "home.are": file("ARE", Name=text("Home")), "home.git": file("GIT")}
        self.save()

    def save(self):
        module(self.dir / "Chapter9.mod", self.theirs)
        store.add("Chapter9")

    def bring(self, what="Chapter9 > Old Mill", again=False):
        self.made, self.said = store.take(what, self.mine, [], again)
        return self.made.files

    def fields(self, name):
        return load_gff(self.made.files[name])[0]

    def test_an_area_comes_with_all_that_hangs_on_it(self):
        files = self.bring()
        self.assertEqual(sorted(files), ["bob.utc", "bob_talk.dlg", "inc_mill.nss", "mill.are", "mill.git", "mill_enter.ncs", "mill_enter.nss", "mill_next.ncs", "mill_next.nss"])
        self.assertEqual((self.made.areas, self.made.loose), (["mill"], []))
        self.assertIn("\n9 files: area: mill; ", self.said)
        self.assertEqual(self.fields("bob.utc")["FactionID"], 4)  # the millers were made from the defenders
        self.assertIn("Factions: 2 people of Millers join the defenders.", self.said)
        doors = self.fields("mill.git")["Door List"]
        self.assertEqual([(str(one["LinkedTo"]), one["LinkedToFlags"]) for one in doors], [("", 0), ("", 0)])
        self.assertIn("what lies behind these doors stays there: MILL_DOOR in Old Mill led to YARD_GATE in Yard, HATCH in Old Mill led to CELLAR_UP in Mill Cellar.", self.said)
        self.assertIn("Scripts look for things that don't come along: WELL (mill_enter.nss, line 3), in Yard.", self.said)
        self.assertIn("written into the journal of this module: mill (The broken mill).", self.said)
        self.assertIn("Tell the user: Chapter9 says nothing of itself, also not who made it.", self.said)
        self.assertNotIn("may look wrong", self.said)

    def test_areas_that_come_together_stay_linked(self):
        self.bring("Chapter9 > Old Mill, Mill Cellar")
        self.assertEqual(self.made.areas, ["mill", "cellar"])  # the first one is shown
        self.assertEqual([str(one["LinkedTo"]) for one in self.fields("mill.git")["Door List"]], ["", "CELLAR_UP"])
        self.mine["home.git"] = file("GIT", **{"Door List": gff.List([standing("Cellar_Up")])})
        self.bring("Chapter9 > Old Mill, Mill Cellar")
        self.assertIn("LOOK, doors lead to the tags Cellar_Up, and this module has such tags already", self.said)

    def test_the_same_names_get_free_ones_everywhere(self):
        self.mine |= {"mill.are": file("ARE", Name=text("Mill of mine")), "mill.git": file("GIT"), "bob.utc": file("UTC", FirstName=text("Bobby")), "mill_next.nss": b"void main() { int n; }", "mill_next.ncs": b"NCS"}
        files = self.bring()
        self.assertFalse(files.keys() & self.mine.keys())
        self.assertIn("mil2.are", files)
        self.assertEqual(str(self.fields("mil2.are")["OnEnter"]), "mill_enter")
        self.assertEqual((str(self.fields("bo2.utc")["TemplateResRef"]), str(self.fields("mil2.git")["Creature List"][0]["TemplateResRef"])), ("bo2", "bo2"))
        self.assertEqual(str(self.fields("bob_talk.dlg")["EntryList"][0]["Script"]), "mill_nex2")
        self.assertEqual(str(self.fields("mil2.git")["Creature List"][0]["Tag"]), "BOB")
        code = files["mill_enter.nss"].decode()
        self.assertIn('// "bob" in a comment stays', code)
        self.assertIn('CREATURE, "bo2", l)', code)
        self.assertIn(b'NEXT = "mill_nex2"', files["inc_mill.nss"])
        self.assertEqual({*parcel.strings_in(files["mill_enter.ncs"])}, {"mill_nex2", "bo2", "WELL"})
        self.assertEqual(len(files["mill_enter.ncs"]), len(self.theirs["mill_enter.ncs"]))  # nothing in it moved
        self.assertIn("all that speaks of them follows: bob -> bo2, mill -> mil2, mill_next -> mill_nex2.", self.said)

    def test_what_speaks_of_another_name_gets_one_itself(self):
        self.bring()
        self.mine |= self.made.files | {"bob_talk.dlg": file("DLG", EntryList=gff.List([gff.Struct(0, Text=text("Go away"))]))}
        self.mine.pop("mill.are")
        files = self.bring()
        self.assertIn("bob_tal2.dlg", files)
        self.assertEqual(str(self.fields("bo2.utc")["Conversation"]), "bob_tal2")  # Bob himself was the same, but he says something else now
        self.assertIn("Here already, just the same: inc_mill.nss, mill_next.ncs, mill_next.nss.", self.said)

    def test_what_is_there_already_is_not_brought_twice(self):
        self.mine |= {one: data for one, data in self.bring().items()}
        fields, kind = load_gff(self.mine["bob.utc"])
        fields["PaletteID"] = gff.Byte(5)  # the toolset fills in what was missing
        self.mine["bob.utc"] = packed(fields, kind)
        self.assertEqual(self.bring(), {})
        self.assertIn("Old Mill is there already, as mill. Once more, as a second one? Ask the user, then the same call with keep=true.", self.said)
        self.assertEqual([*self.bring("Chapter9 > Old Mill, Mill Cellar")], ["cellar.are", "cellar.git"])
        self.assertIn("Old Mill is there already, as mill.", self.said)
        self.assertEqual(sorted(self.bring(again=True)), ["mil2.are", "mil2.git"])  # and who stands in there is the same Bob
        self.assertIn("Here already, just the same: bob.utc, bob_talk.dlg", self.said)
        self.assertEqual(self.bring("Chapter9 > mill_next.nss"), {})
        self.assertIn("mill_next.nss is there already, as mill_next.", self.said)

    def test_what_came_under_another_name_is_known_the_next_time(self):
        self.mine |= {"mill.are": file("ARE", Name=text("Mill of mine")), "mill.git": file("GIT"), "bob.utc": file("UTC", FirstName=text("Bobby")), "bob_talk.dlg": file("DLG"), "mill_next.nss": b"void main() { int n; }", "mill_next.ncs": b"NCS"}
        self.mine |= self.bring()
        self.assertEqual(self.bring(), {})
        self.assertIn("Old Mill is there already, as mil2.", self.said)
        self.assertEqual([*self.bring("Chapter9 > Mill Cellar")], ["cellar.are", "cellar.git"])
        fields, kind = load_gff(self.mine["bo2.utc"])
        fields["FirstName"] = text("Robert")  # the user made him their own
        self.mine["bo2.utc"] = packed(fields, kind)
        self.assertEqual(self.bring("Chapter9 > bob.utc"), {})
        self.assertIn("Robert is there already, as bo2.", self.said)
        self.assertEqual([*self.bring("Chapter9 > bob.utc", again=True)], ["bo3.utc"])

    def test_a_script_that_means_two_things_is_compiled_anew(self):
        self.theirs["mill_enter.nss"] = ENTER.replace('GetObjectByTag("WELL")', 'GetObjectByTag("bob")').encode()
        self.theirs["mill_enter.ncs"] = compiled("mill_next", "Bob", "bob")
        self.mine["bob.utc"] = file("UTC", FirstName=text("Bobby"))
        self.save()
        files = self.bring()
        self.assertIn(b'GetObjectByTag("bob")', files["mill_enter.nss"])
        self.assertIn(b'CREATURE, "bo2"', files["mill_enter.nss"])
        self.assertEqual((self.made.loose, "mill_enter.ncs" in files), (["mill_enter"], False))

    def test_a_text_that_nobody_understands_is_told(self):
        self.theirs["mill_enter.nss"] = ENTER.replace('GetObjectByTag("WELL")', 'Wake("bob")').encode()
        self.mine["bob.utc"] = file("UTC", FirstName=text("Bobby"))
        self.save()
        self.bring()
        self.assertIn('whether they mean what has another name now, so look: mill_enter, line 3: "bob".', self.said)

    def test_without_its_text_a_script_can_not_be_changed(self):
        del self.theirs["mill_enter.nss"]
        self.mine["bob.utc"] = file("UTC", FirstName=text("Bobby"))
        self.save()
        with self.assertRaisesRegex(ValueError, "The script mill_enter is there only compiled, and it names Bob, .*Nothing was taken"):
            self.bring()
        self.mine.pop("bob.utc")
        self.assertIn("mill_enter.ncs", self.bring())

    def test_it_needs_its_ground_and_says_which_hak_has_it(self):
        self.theirs["mill.are"] = self.theirs["mill.are"].replace(b"ttx01", b"zzx01")
        self.save()
        with self.assertRaisesRegex(ValueError, r"tileset zzx01, which this module doesn't have. It comes with their_things \(not installed\): ask the user, then add_haks.*Nothing was taken"):
            self.bring()

    def test_rows_that_are_missing_here_are_told(self):
        self.theirs["mill.git"] = file("GIT", **{"Placeable List": gff.List([standing("BARREL", Appearance=gff.Dword(700))])})
        self.save()
        self.bring()
        self.assertRegex(self.said, r"LOOK, some of it is otherwise or missing in this module's haks and may look wrong: row 700 of placeables \(for .*\)\. That module has these haks, too: their_things \(not installed\)")

    def test_a_name_from_the_games_texts_becomes_a_text(self):
        self.theirs["mill.are"] = file("ARE", Name=gff.CExoLocString(62597, {}), Tileset=gff.ResRef("ttx01"))
        with mock.patch.object(store.palette, "game_text", lambda n: "Peninsula: Mill" if n == 62597 else ""):
            self.save()
            self.bring("Chapter9 > Peninsula: Mill")
            self.assertEqual([*self.fields("mill.are")["Name"].entries.values()], ["Peninsula: Mill"])
            self.assertIn("MILL_DOOR in Peninsula: Mill", self.said)

    def test_a_number_of_the_store_and_what_it_does_not_know(self):
        with store.opened() as db:
            number = db.execute("select id from piece where file = 'bob.utc'").fetchone()[0]
            placed = db.execute("select id from piece where at != '' and name = 'bob'").fetchone()[0]
        for one in (number, placed):
            self.assertIn("bob.utc", self.bring(f"[{one}]"))
        for what, words in (("Old Mill", "Say from where: .*Chapter9"), ("Chapter9", "Say from where"), ("99999", "no piece 99999"), ("Chapter9 > Old Mil", "nothing called 'Old Mil'")):
            with self.assertRaisesRegex(ValueError, words):
                self.bring(what)
        (self.dir / "Chapter9.mod").unlink()
        with self.assertRaisesRegex(ValueError, "is gone.*Nothing was taken"):
            self.bring()

    def test_each_file_says_where_it_came_from_and_gets_no_line_of_ours(self):
        files = self.bring()
        self.assertEqual({footprint.origin(files[one]) for one in ("mill.are", "bob.utc", "mill_enter.nss")}, {("Chapter9", "mill"), ("Chapter9", "bob"), ("Chapter9", "mill_enter")})
        self.assertRegex(str(self.fields("bob.utc")["Comment"]), r"^a miller\r\nBrought from Chapter9 > bob \| [\d-]+$")
        self.assertEqual(footprint.marked(files, again=True), files)
        self.assertEqual(footprint.from_module("bob.utc", files["bob.utc"], "Another", "bob"), files["bob.utc"])

    def test_names_are_free_and_as_long_as_before(self):
        self.assertEqual([takeover.free(*one) for one in (("mill", ()), ("mill", {"mil2", "mil3"}), ("a", {"2"}))], ["mil2", "mil4", "3"])
        many = {f"mil{one}" for one in takeover.LETTERS}
        self.assertTrue(re.fullmatch(r"mi_\w", takeover.free("mill", many)))


if __name__ == "__main__":
    unittest.main()
