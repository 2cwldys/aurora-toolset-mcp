"""Tests of triage.py: modules that are broken on purpose, each in another way. It says what is wrong and what mends it, mends it, and what was whole before stays as it was. None of them needs the game"""
import ast
import re
import sys
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
from nwn import gff  # noqa: E402
from nwn.types import FileMagic  # noqa: E402

import aurora_mcp  # noqa: E402
import checkup  # noqa: E402
import copies  # noqa: E402
import creatures  # noqa: E402
import modfile  # noqa: E402
import newmodule  # noqa: E402
import paper  # noqa: E402
import test_checkup  # noqa: E402
import test_smallgame  # noqa: E402
import toolset  # noqa: E402
import triage  # noqa: E402
import whatswrong  # noqa: E402
from module_check import load_gff, packed  # noqa: E402

HOME = Path(__file__).resolve().parent
OPEN, CLOSE = aurora_mcp.open_module, aurora_mcp.close_toolset  # as they are for a user: a module on paper has a short way instead


def setUpModule():
    """Nobody here starts Moonglow, also where it is installed"""
    unittest.enterModuleContext(mock.patch.object(whatswrong.second, "extra", SimpleNamespace(installed=lambda: False, unfit=lambda: "It is of no use in a test.")))


def moonglow(**says):
    """It is here, and says this"""
    return mock.patch.object(whatswrong.second, "extra", SimpleNamespace(installed=lambda: True, verify=mock.Mock(**says)))


class Triage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """One module for all of them, made in fast mode, as files alone"""
        cls.game = cls.enterClassContext(paper.opened(test_smallgame.world()))
        cls.game.call("fast_mode", on=True)
        for tool, values in test_checkup.MADE:
            cls.game.call(tool, **values)
        cls.files = cls.game.check.files()

    def setUp(self):
        self.module, self.backups = self.game.home / "modules" / "inn_agent.mod", self.game.home / "saves"
        self.anew()

    def anew(self):
        """No module, and no earlier save of one"""
        for file in (*self.module.parent.glob("inn*"), *self.backups.glob("*")):
            file.unlink()

    def put(self, files, module=None):
        modfile.write(module or self.module, files)

    def saved(self, files=None, when="20260101_120000"):
        """An earlier save"""
        self.backups.mkdir(exist_ok=True)
        self.put(self.files if files is None else files, self.backups / f"inn_agent_{when}.mod")

    def look(self, **more):
        return triage.Case(self.module, self.backups, game=False, **more)

    def other(self, file, change, files=None):
        fields, kind = load_gff((files or self.files)[file])
        change(fields)
        return (files or self.files) | {file: packed(fields, kind)}

    def of(self, words, case):
        """The number of the fault that says this"""
        found = [n for n, one in enumerate(case.faults, 1) if words in one.words]
        self.assertTrue(found, f"{words!r} is said nowhere in {[one.words for one in case.faults]}")
        return found[0]

    def mends(self, words, which=None, grade=None, says="", left=()):
        """Mends the fault that says this, and only what is in left is wrong afterwards -> (what was said, the files)"""
        case = self.look()
        n = self.of(words, case)
        one = case.faults[n - 1]
        self.assertIn(says, one.says)
        if grade is not None:
            self.assertEqual(one.grade, grade, one)
        said, written = triage.mended(case, which or n)
        self.assertTrue(written, said)
        self.assertIn("MENDED: ", said)
        self.assertNotIn("NOT MENDED", said)
        self.assertEqual([fault.words for fault in self.look().faults], [*left], said)
        self.assertEqual(copies.flaws(self.module), set())
        return said, modfile.read(self.module.read_bytes()).files

    def test_nothing_is_wrong_with_a_module_that_is_whole(self):
        self.put(self.files)
        case = self.look()
        self.assertEqual((case.faults, case.whole), ([], True))
        self.assertEqual(case.told(), "WHAT STOPS IT FROM OPENING: nothing that a look at its files can find\nWHAT PLAYERS WOULD RUN INTO: nothing that a look at its files can find\n"
                                      "WHAT ONLY LOOKS ODD: nothing that a look at its files can find")
        with self.assertRaisesRegex(ValueError, "Nothing is wrong with inn_agent.mod that a look at its files can find"):
            triage.mended(case, "2")

    # ---- a file that no program can open ---------------------------------------------------------
    def test_cut_off_in_the_middle(self):
        """What is whole in it stays, also what was made after the last save. Only what is cut off comes from there"""
        self.saved()
        now = self.files | {"lever.nss": b"void main()\n{\n    // new\n}"}
        self.put({name: data for name, data in now.items() if name != "hall.git"} | {"hall.git": now["hall.git"]})
        self.module.write_bytes(self.module.read_bytes()[:-400])
        self.assertEqual(copies.flaws(self.module), {"its end is missing"})
        said, files = self.mends("hall.git is cut off", grade=triage.STOPS, says="it comes from the save of 2026-01-01 12:00:00")
        self.assertEqual({name: data for name, data in files.items()}, now)
        self.assertIn("inn_agent_broken.mod", said)

    def test_cut_off_in_its_list_of_contents(self):
        self.put(self.files)
        self.module.write_bytes(self.module.read_bytes()[:300])
        case = self.look()
        self.assertRegex(case.told(), r"(?s)Nothing in inn_agent.mod can be read: its list of contents is cut off.*Ask the user for a copy")
        self.assertEqual([one.how for one in case.faults], [""])
        with self.assertRaisesRegex(ValueError, "1 can't be mended from here. Nothing here has an earlier save"):
            triage.mended(case, "1")
        self.saved()
        _, files = self.mends("nothing in inn_agent.mod can be read", which="all", grade=triage.STOPS)
        self.assertEqual(files, self.files)

    def test_an_area_without_its_git(self):
        without = {name: data for name, data in self.files.items() if name != "cellar.git"}
        self.put(without)
        _, files = self.mends("cellar.git is missing", which="all", says="cellar is empty then", left=[
            "door 'HALL_DOOR' in hall leads to door 'CELLAR_DOOR', which isn't in any saved area"])
        self.assertEqual(sum(len(rows) for rows in load_gff(files["cellar.git"])[0].values() if isinstance(rows, gff.List)), 0)
        self.anew()
        self.put(without)
        self.saved()
        _, files = self.mends("cellar.git is missing", which="all", says="it comes from the save of 2026-01-01 12:00:00")
        self.assertEqual(files, self.files)

    def test_a_git_with_a_broken_list(self):
        """The other lists stay as they are now, and of the broken one what can be read. Only where nothing of it is left it comes from an earlier save"""
        data = self.files["hall.git"]
        fields, kind = load_gff(data)
        many = len(fields["Placeable List"])
        fields["Placeable List"].append(gff.Struct(9, Tag=gff.CExoString("NEW"), TemplateResRef=gff.ResRef("nw_chest"), X=gff.Float(12), Y=gff.Float(12)))
        broken = bytearray(packed(fields, kind))
        structs, lists = (int.from_bytes(broken[at:at + 4], "little") for at in (8, 48))
        names = [bytes(broken[at:at + 16]).split(b"\0")[0].decode() for at in range(int.from_bytes(broken[24:28], "little"), int.from_bytes(broken[32:36], "little"), 16)]
        at = next(at for at in range(int.from_bytes(broken[16:20], "little"), int.from_bytes(broken[24:28], "little"), 12) if names[int.from_bytes(broken[at + 4:at + 8], "little")] == "Placeable List")
        begins = lists + int.from_bytes(broken[at + 8:at + 12], "little")
        broken[begins + 4:begins + 8] = (99999999).to_bytes(4, "little")  # its first entry is nowhere
        left, lost = triage.what_is_left(bytes(broken))
        self.assertEqual((lost, [str(one["Tag"]) for one in left["Placeable List"]][-1], len(left["Placeable List"])), (["Placeable List"], "NEW", many))
        self.put(self.files | {"hall.git": bytes(broken)})
        self.assertEqual(copies.flaws(self.module), set())  # a quick look doesn't see it
        case = self.look()
        self.assertRegex(case.faults[self.of("hall.git is damaged", case) - 1].says, r"^the \d+ things in it that can be read stay. These lists can't be, or only in part: Placeable List$")
        self.saved()
        _, files = self.mends("hall.git is damaged", which="all", says="what can be read of it stays, and these lists come from the save of 2026-01-01 12:00:00 (")
        self.assertEqual({name: rows for name, rows in load_gff(files["hall.git"])[0].items()}, {name: rows for name, rows in load_gff(data)[0].items()})

    def test_ground_that_nobody_has_any_more(self):
        """Then the area can only go, and that is for the user to say. Nothing else can be mended before"""
        self.put(self.other("creaturepalcus.itp", lambda palette: palette["MAIN"].clear(), self.files | {"cellar.are": self.files["cellar.are"][:90]}))
        case = self.look()
        n = self.of("cellar.are is damaged", case)
        self.assertEqual((case.faults[n - 1].safe, case.whole), (False, False))
        with self.assertRaisesRegex(ValueError, f"{n} comes first"):
            triage.mended(case, "all")
        said, written = triage.mended(case, str(n))
        self.assertTrue(written, said)
        after = self.look()
        self.of("module.ifo lists areas that aren't there: cellar", after)
        said, written = triage.mended(after, "all")
        self.assertEqual([one.words for one in self.look().faults], ["door 'HALL_DOOR' in hall leads to door 'CELLAR_DOOR', which isn't in any saved area"], said)

    def test_a_module_without_its_settings(self):
        self.put({name: data for name, data in self.files.items() if name != "module.ifo"})
        case = self.look()
        self.assertFalse(case.faults[self.of("module.ifo is missing", case) - 1].safe)  # its name and its haks are lost, so the user is asked
        self.saved()
        _, files = self.mends("module.ifo is missing", which="all")
        self.assertEqual(files, self.files)

    # ---- what can be read, and is wrong ------------------------------------------------------------
    def test_a_hak_that_is_missing(self):
        self.put(self.other("module.ifo", lambda info: info.update(Mod_HakList=gff.List([gff.Struct(8, Mod_Hak=gff.CExoString("gone"))]))))
        case = self.look()
        self.assertFalse(triage.mended(case, "all")[1])  # nobody takes it away without the user's word
        _, files = self.mends("haks that aren't installed: gone", grade=triage.STOPS, says="Better: ask the user for the file")
        self.assertEqual(load_gff(files["module.ifo"])[0]["Mod_HakList"], [])

    def test_a_door_to_nowhere(self):
        door = lambda stands, tag: next(one for one in stands["Door List"] if str(one["Tag"]) == tag)
        self.saved()
        self.put(self.other("cellar.git", lambda stands: door(stands, "CELLAR_DOOR").update(Tag=gff.CExoString("STAIRS"))))
        _, files = self.mends("leads to door 'CELLAR_DOOR', which isn't", which="all", grade=triage.PLAYERS, says="it leads to the door STAIRS in cellar, which leads here")
        self.assertEqual(str(door(load_gff(files["hall.git"])[0], "HALL_DOOR")["LinkedTo"]), "STAIRS")
        self.put(self.other("cellar.git", lambda stands: stands["Door List"].clear()))
        case = self.look()
        one = case.faults[self.of("leads to door 'CELLAR_DOOR', which isn't", case) - 1]
        self.assertEqual((one.how, one.says.partition(" in the save")[0], one.says.partition("). ")[2]), ("", "CELLAR_DOOR stood in cellar", 'link_areas("hall", "HALL_DOOR", to_area=..., to_tag=...) leads it to a door that is there'))
        self.assertRegex(case.told(), r"HALL_DOOR.* \(it stands at 5, 51 in hall\)")
        self.assertRegex(case.told(), r'open_module\("inn", back_to="2026-01-01 12:00:00"\): .* takes back changes in cellar')

    def test_a_script_that_does_not_compile(self):
        without = {name: data for name, data in self.other("talk.dlg", lambda talk: talk.update(EndConversation=gff.ResRef("lever"))).items() if name != "lever.ncs"}
        with mock.patch.object(triage, "compiled", lambda case, name: None), mock.patch.object(triage.Bench, "compiled", lambda work, name, code: work.check.kept.update({f"{name}.ncs": self.files["lever.ncs"]})):
            self.put(without)
            self.mends("lever.nss isn't compiled", which="all", grade=triage.PLAYERS)
        self.anew()
        with mock.patch.object(triage, "compiled", lambda case, name: "lever.nss(3): ERROR: NO SEMICOLON AFTER EXPRESSION"):
            self.put(without | {"lever.nss": b"void main()\n{\n    int n = 1\n}"})
            case = self.look()
            one = case.faults[self.of("it has a mistake: lever.nss(3): ERROR: NO SEMICOLON", case) - 1]
            self.assertEqual((one.how, one.grade, one.says), ("", triage.PLAYERS, 'read_script("lever") shows it, change_script("lever", ...) mends the line, compile_script("lever") tries it'))
            self.saved()
            self.assertFalse(triage.mended(self.look(), "all")[1])  # what the user wrote last is not given up without their word
            _, files = self.mends("lever.nss isn't compiled", says="the script comes from the save of 2026-01-01 12:00:00")
            self.assertEqual({name for name in self.files if files.get(name) != self.files[name]}, {"talk.dlg"})

    def test_a_creature_without_its_blueprint(self):
        """Who stands there needs none, but an encounter that asks for it brings nobody"""
        gone = "1 creature nowhere to be found: guard (Hall)"
        without = {name: data for name, data in self.files.items() if name != "guard.utc"}
        real = checkup.wrong
        with mock.patch.object(checkup, "wrong", lambda module, game=True: real(module, game=False) + ([gone] if "guard.utc" not in modfile.read(Path(module).read_bytes()).files else [])):
            self.put(without)
            said, files = self.mends("the creature guard is nowhere to be found", which="all", grade=triage.ODD, says="as the one that stands in hall")
            guard, _ = load_gff(files["guard.utc"])
            self.assertEqual((str(guard["TemplateResRef"]), "XPosition" in guard, len(guard["Equip_ItemList"])), ("guard", False, len(load_gff(self.files["guard.utc"])[0]["Equip_ItemList"])))
            self.anew()
            call = gff.List([gff.Struct(7, Tag=gff.CExoString("AMBUSH"), CreatureList=gff.List([gff.Struct(0, ResRef=gff.ResRef("guard"))]), XPosition=gff.Float(5), YPosition=gff.Float(5))])
            self.put(self.other("hall.git", lambda stands: stands.update({"Encounter List": call, "Creature List": gff.List([])}), without))
            case = self.look()
            one = case.faults[self.of("the creature guard is nowhere to be found", case) - 1]
            self.assertEqual((one.grade, one.how), (triage.PLAYERS, ""))
            self.assertIn("make_person", one.says)
            self.saved()
            case = self.look()
            self.assertIn("it comes back from the save of", case.faults[self.of("the creature guard", case) - 1].says)

    def test_a_palette_that_names_what_is_gone(self):
        for change in (lambda palette: palette["MAIN"].append(gff.Struct(0, RESREF=gff.ResRef("ann"), NAME=gff.CExoString("Ann"))), lambda palette: palette["MAIN"].clear(),
                       lambda palette: palette["MAIN"].append(palette["MAIN"][0])):
            self.put(self.other("creaturepalcus.itp", change))
            _, files = self.mends("the palette of creatures ", which="all", grade=triage.ODD)
            self.assertEqual(files["creaturepalcus.itp"], self.files["creaturepalcus.itp"])

    def test_a_blueprint_that_got_lost_and_whose_copies_still_stand_there(self):
        """The palette still knows it. It is not enough to take it out of there: the user would miss their guard"""
        without = {name: data for name, data in self.files.items() if name != "guard.utc"}
        self.put(without)
        said, files = self.mends("the palette of creatures lists guard", which="all", says="guard gets a blueprint again, as the one that stands in hall")
        self.assertNotIn("No blueprint is changed", str(said))
        self.assertEqual(files["creaturepalcus.itp"], self.files["creaturepalcus.itp"])
        self.anew()
        self.put(without)
        self.saved()
        _, files = self.mends("the palette of creatures lists guard", which="all", says="guard comes back from the save of")
        self.assertEqual(files, self.files)

    def test_it_comes_back_into_its_folder_of_the_palette(self):
        """The palettes of the game have folders with numbers. A blueprint that was made from the one who stands there had the number 0, which no folder has, so the toolset would show it nowhere"""
        def folders(palette):
            palette["MAIN"] = gff.List([gff.Struct(0, NAME=gff.CExoString("People"), LIST=gff.List([gff.Struct(0, NAME=gff.CExoString("Elves"), ID=gff.Byte(4), LIST=gff.List([])),
                                                                                                    gff.Struct(0, NAME=gff.CExoString("Humans"), ID=gff.Byte(7), LIST=gff.List([*palette["MAIN"]]))]))])
        self.put(self.other("creaturepalcus.itp", folders, {name: data for name, data in self.files.items() if name != "guard.utc"}))
        case = self.look()
        _, written = triage.mended(case, "all")
        self.assertTrue(written)
        now = self.look()
        self.assertEqual((now.faults, int(load_gff(now.files["guard.utc"])[0]["PaletteID"])), ([], 7), now.told())

    def test_a_color_that_never_ends(self):
        """A name in color is whole. Half a sign is a small fault, wherever in a file it stands"""
        def called(first, last=""):
            return lambda guard: guard.update(FirstName=creatures.text(first), LastName=creatures.text(last))
        names = lambda files, file, find: [next(iter(find(load_gff(files[file])[0])[name].entries.values()), "") for name in ("FirstName", "LastName")]
        for first, last in (("<c\xfe\xd0\xa5>Hilda</c>", "Ironbrow"), ("<c\xfe\xd0\xa5>Hilda", "Ironbrow</c>"), ("Hilda <coughs>", "")):
            self.put(self.other("guard.utc", called(first, last)))
            self.assertFalse([one for one in self.look().faults if "color" in one.words], first)
        for first, last, mended in (("<c\xfe\xd0\xa5>Hilda", "Ironbrow", ["<c\xfe\xd0\xa5>Hilda</c>", "Ironbrow"]), ("<c\xfe>Hilda</c>", "Ironbrow", ["Hilda", "Ironbrow"])):
            self.put(self.other("guard.utc", called(first, last)))
            _, files = self.mends("guard.utc has half a sign for a color in 'Hilda'", which="all", grade=triage.ODD)
            self.assertEqual(names(files, "guard.utc", lambda guard: guard), mended)
            self.anew()
        self.put(self.other("hall.git", lambda stands: called("<c\xfe\xd0\xa5Hilda</c>")(stands["Creature List"][0])))
        _, files = self.mends("hall.git has half a sign for a color in 'Hilda'", which="all")
        self.assertEqual(names(files, "hall.git", lambda stands: stands["Creature List"][0]), ["<c\xfe\xd0\xa5>Hilda</c>", ""])

    def test_a_name_with_a_space_is_none_of_our_business(self):
        """The game's own modules have dozens of them, and everybody has played those. But no file can have a colon in its name"""
        self.put(self.files | {"old gate.nss": b"int A = 1;"})
        self.assertEqual(self.look().faults, [])
        self.put(self.files | {"old:gate.nss": b"int A = 1;"})
        case = self.look()
        self.assertEqual([(one.words.partition(":")[0], one.grade, one.safe) for one in case.faults], [("old", triage.STOPS, False)])
        self.assertIn("it is called old_gate.nss", case.told())

    def test_many_of_a_kind_are_told_short(self):
        self.put(self.files | {f"idea_{n}.nss": b"void main()\n{\n    int n = 1\n}" for n in range(20)})
        with mock.patch.object(triage, "compiled", lambda case, name: "NO SEMICOLON AFTER EXPRESSION"):
            case = self.look()
        self.assertEqual({one.grade for one in case.faults}, {triage.ODD})  # nothing asks for them, so nobody misses them
        told = case.told()
        self.assertIn("  5. idea_4.nss isn't compiled, and nothing asks for it, for it has a mistake: NO SEMICOLON AFTER EXPRESSION", told)
        self.assertNotIn("  6. ", told)
        self.assertIn("  and 15 more like 1: 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20 (idea_5, idea_6, ", told)

    def test_the_rest_is_mended_too(self):
        """All that a look from outside can find and that has a safe remedy, see test_checkup.py"""
        named = lambda stands, kind, tag: next(one for one in stands[kind] if str(one["Tag"]) == tag)
        chest = lambda stands: named(stands, "Placeable List", "HALL_CHEST")
        double = lambda stands: stands.update({"Creature List": gff.List([*stands["Creature List"], gff.Struct(4, **{**stands["Creature List"][0], "Tag": gff.CExoString("TOM")})])})
        for file, change, words, same in (
                ("module.ifo", lambda info: info["Mod_Area_list"].pop(), "module.ifo doesn't list cellar", True), ("module.ifo", lambda info: info["Mod_Area_list"].append(info["Mod_Area_list"][0]), "more than once", True),
                ("module.ifo", lambda info: info["Mod_Area_list"].append(gff.Struct(6, Area_Name=gff.ResRef("attic"))), "lists areas that aren't there: attic", True),
                ("module.ifo", lambda info: info.update(Mod_Entry_Area=gff.ResRef("attic")), "players begin in attic", False), ("module.ifo", lambda info: info.update(Mod_Entry_X=gff.Float(999)), "players begin outside of hall", False),
                ("hall.are", lambda ground: ground.update(ResRef=gff.ResRef("attic")), "hall.are says that it is attic", False), ("hall.gic", lambda notes: notes["Placeable List"].clear(), "hall.gic has 0 notes", False),
                ("hall.git", lambda stands: chest(stands).update(X=gff.Float(-20)), "outside of hall: ", False), ("hall.git", lambda stands: chest(stands).update(HP=gff.Int(15)), "HP is Int and not Short", True),
                ("hall.git", lambda stands: stands["Placeable List"].insert(0, gff.Struct(4, **stands["Placeable List"].pop(0))), "hall.git counts ", False), ("hall.git", double, "two stand on one and the same spot", False),
                ("hall.git", lambda stands: stands["Creature List"][0]["Equip_ItemList"].append(gff.Struct(2, EquippedRes=gff.ResRef("coat"))), "is empty or only a name: GUARD", False),
                ("talk.dlg", lambda talk: talk["EntryList"][0]["RepliesList"].append(gff.Struct(1, Index=gff.Dword(7))), "talk.dlg points to lines that aren't there", True)):
            with self.subTest(words):
                self.put(self.other(file, change))
                _, files = self.mends(words, which="all")
                if same:
                    self.assertEqual(files, self.files)

    def test_what_the_user_has_to_decide_is_not_in_all(self):
        self.put(self.other("talk.dlg", lambda talk: talk["StartingList"].clear(), self.other("guard.utc", lambda guard: guard.update(FactionID=gff.Word(77)))))
        case = self.look()
        self.assertEqual([one.safe for one in case.faults], [False, False], case.told())
        said, written = triage.mended(case, "1 and 2")
        self.assertTrue(written)
        self.assertEqual(self.look().faults, [], said)

    def test_ground_that_does_not_fit_comes_from_an_earlier_save(self):
        self.put(self.other("hall.are", lambda ground: ground["Tile_List"].pop()))
        case = self.look()
        self.assertEqual(case.faults[self.of("hall is 6 x 6 tiles large, and has 35", case) - 1].how, "")
        self.saved()
        _, files = self.mends("hall is 6 x 6 tiles large, and has 35", which="all", grade=triage.STOPS, says="What stands in it stays")
        self.assertEqual(files, self.files)

    # ---- nothing gets worse, and nothing of the user's is touched ------------------------------------
    def test_a_remedy_that_breaks_something_else_changes_nothing(self):
        self.put(self.other("module.ifo", lambda info: info["Mod_Area_list"].pop()))
        before = self.module.read_bytes()
        with mock.patch.object(triage.Bench, "to_areas", lambda work, *_: work.check.kept.pop("cellar.git")):
            said, written = triage.mended(self.look(), "all")
        self.assertEqual((written, self.module.read_bytes()), (False, before))
        self.assertIn("NOTHING WAS CHANGED: with that, something else would be broken: cellar.git is missing", said)
        self.assertEqual([*self.module.parent.glob("inn*")], [self.module])

    def test_an_area_that_comes_back_may_have_faults_of_its_own(self):
        """A door in it that leads nowhere any more is no reason to leave the whole area lost"""
        self.saved(self.other("cellar.git", lambda stands: stands["Door List"][0].update(LinkedTo=gff.CExoString("ATTIC_DOOR"))))
        self.put({name: data for name, data in self.files.items() if not name.startswith("cellar.")})
        said, files = self.mends("lists areas that aren't there: cellar", which="all", left=["door 'CELLAR_DOOR' in cellar leads to door 'ATTIC_DOOR', which isn't in any saved area", "one way: door 'HALL_DOOR' in hall leads to door 'CELLAR_DOOR', "
                                                                                              "which doesn't lead back to it"])
        self.assertIn("cellar.are", files)

    def test_a_look_writes_nothing(self):
        own = self.module.with_name("inn.mod")
        self.put(self.files, own)
        self.put(self.files | {"hall.git": self.files["hall.git"][:200]})
        self.saved()
        state = {file: (file.read_bytes(), file.stat().st_mtime_ns) for file in (own, self.module, *self.backups.iterdir())}
        case = self.look(own=own)
        self.assertIn("the user's own module, saved", case.saves[0].said)
        self.assertEqual({file: (file.read_bytes(), file.stat().st_mtime_ns) for file in (own, self.module, *self.backups.iterdir())}, state)
        triage.mended(case, "all")
        self.assertEqual((own.read_bytes(), own.stat().st_mtime_ns), state[own])

    def test_what_going_back_loses_is_said(self):
        self.saved({name: data for name, data in self.files.items() if not name.startswith(("cellar.", "lever."))})
        self.put(self.other("module.ifo", lambda info: info["Mod_Area_list"].pop()))
        told = self.look(steps=[(0, "an old one"), (4e9, "A cellar with a lever")]).told()
        self.assertRegex(told, r"takes back the whole area cellar, .*the script lever.*so these steps: A cellar with a lever$|takes back the whole area cellar, .*the script lever, so these steps: A cellar with a lever\n")

    def test_another_toolset_says_what_it_thinks_if_it_is_here(self):
        """"Check it with Moonglow": each line names the thing, and what may be meant so is a hint"""
        self.put(self.files)
        with moonglow(return_value={"findings": [{"severity": "warning", "resource": "other.2da", "at": "", "message": "row 12 has no model"}, {"severity": "error", "resource": "hall.git", "at": "Door List[0]", "message": "it has no tag"}]}):
            head, fault, hint = self.look().second()
        self.assertTrue(head.startswith("MOONGLOW, another toolset, has read the same file: 1 fault and 1 hint. A hint may be meant so."), head)
        self.assertRegex(fault, r"^  Fault: the door \S.*: It has no tag \(it stands at .* in hall\)$")
        self.assertEqual(hint, "  Hint: Other.2da: row 12 has no model")
        with moonglow(return_value={}):
            self.assertEqual(self.look().second(), ["MOONGLOW, another toolset, has read the same file: nothing wrong."])
        with moonglow(side_effect=Exception("its answer has no end")):
            self.assertEqual(self.look().second(), ["MOONGLOW, another toolset, was asked, too. Moonglow couldn't look at it: its answer has no end"])

    def test_nobody_waits_for_minutes_until_the_other_toolset_has_read_it(self):
        self.put(self.files)
        goes = threading.Event()
        with moonglow(side_effect=lambda module: goes.wait(120) and {}) as there, mock.patch.object(whatswrong, "WAITS", 0.05):
            self.assertIn("is still reading the same file", self.look().second()[0])
            goes.set()
            with mock.patch.object(whatswrong, "WAITS", 120):
                self.assertIn("nothing wrong", self.look().second()[0])
            self.assertEqual((there.verify.call_count, whatswrong.asked), (1, {}))

    def test_the_other_toolset_is_offered_once_and_never_fetched(self):
        self.put(self.files)
        with mock.patch.object(whatswrong.second, "extra", SimpleNamespace(installed=lambda: False, unfit=lambda: "", costs=lambda: "63 MB from github.com")), mock.patch.object(triage, "offered", set()):
            self.assertRegex(self.look().second()[0], r"it isn't here \(63 MB from github.com\)\. If the user wants one, they start tools\\install_moonglow\.cmd\. Offer it once\.")
            self.assertEqual(self.look().second(), [])

    def test_every_sentence_of_the_checkup_has_its_place(self):
        """A new check there needs a row in triage.RULES: else nobody knows how bad it is and what mends it"""
        said = []
        for file, names in (("checkup.py", None), ("gameplay.py", {"transitions"})):
            for part in ast.walk(ast.parse((HOME / file).read_text("utf-8"))):
                if isinstance(part, ast.FunctionDef) and (part.name.startswith("of_") if names is None else part.name in names):
                    for one in ast.walk(part):
                        if isinstance(one, ast.Yield) or isinstance(one, ast.Call) and getattr(one.func, "attr", "") == "append" and getattr(one.func.value, "id", "") == "problems":
                            value = one.value if isinstance(one, ast.Yield) else one.args[0]
                            said += [part for part in ([value.body, value.orelse] if isinstance(value, ast.IfExp) else [value])]
        texts = ["".join(str(piece.value) if isinstance(piece, ast.Constant) else "7" for piece in getattr(one, "values", [one])) for one in said]
        texts = [re.sub("^7 (leads|has no complete)", r"door 'A' in b \1", text.replace("leads to 7 7,", "leads to door 'C',").replace("one way: 7", "one way: door 'A' in b").replace("leads to 7, but", "leads to 'C', but")
                        .replace("leads to door 7,", "leads to door 'C',").replace("waypoint 7", "waypoint 'W'")) for text in texts]
        texts = [re.sub("^7 (has no line|points to)", r"7.dlg \1", text).replace("7 isn't compiled", "7.nss isn't compiled") for text in texts]
        first = ("it has 7 files, but only", "7: no file can be called so", "7 isn't what its ending says")  # they come first, see Case.of_the_file
        self.assertGreater(len(texts), 35)
        for text in texts:
            with self.subTest(text):
                self.assertTrue(text.startswith(first) or any(re.match(rule.pattern, text) for rule in triage.RULES), text)
        for rule in triage.RULES:
            self.assertTrue(rule.says or hasattr(triage.Remedies, f"for_{rule.how}"), rule)
            self.assertTrue(not rule.how or hasattr(triage.Remedies, f"for_{rule.how}") or hasattr(triage.Bench, f"to_{rule.how}"), rule)


class Tool(unittest.TestCase):
    """What a client gets. The module lies in a folder of its own, with the user's own one beside it"""
    def setUp(self):
        self.home = self.enterContext(paper.opened(test_smallgame.world())).home
        self.enterContext(mock.patch.object(checkup, "wrong", lambda module, game=True, real=checkup.wrong: real(module, game=False)))  # the made-up game has hardly anything that a module asks for
        self.enterContext(mock.patch.multiple(aurora_mcp, open_module=OPEN, close_toolset=CLOSE))
        self.enterContext(mock.patch.multiple(toolset.Aurora, lacking=lambda one: "it isn't here", running=lambda one: False, holds=lambda one, module: False))
        self.enterContext(mock.patch.dict("os.environ", {"AURORA_TRIAL": ""}))  # as for a user, also where trials run
        aurora_mcp.session = None
        self.own, self.copy = (self.home / "modules" / name for name in ("inn.mod", "inn_agent.mod"))
        newmodule.make(self.own)
        self.whole = modfile.read(self.own.read_bytes()).files

    def call(self, **given):
        said = aurora_mcp.mcp._tool_manager.get_tool("triage").fn(**given)
        return said if isinstance(said, str) else "\n".join(map(str, said))

    def broken(self, file):
        modfile.write(file, self.whole | {"placeablepalcus.itp": packed(gff.Struct(0xFFFFFFFF, MAIN=gff.List([gff.Struct(0, RESREF=gff.ResRef("lamp"), NAME=gff.CExoString("Lamp"))])), FileMagic(b"ITP "))})

    def test_the_users_own_module_is_only_read(self):
        """Without a copy it is looked at itself, and mended in a copy that is made for it"""
        self.broken(self.own)
        before = self.own.read_bytes(), self.own.stat().st_mtime_ns
        self.assertIn("inn.mod, THE USER'S OWN MODULE. It is only read: what is mended goes into a copy, which is made then, saved ", self.call(module="inn"))
        self.assertFalse(self.copy.exists())
        self.assertIn('open_module("inn") opens it.', self.call(module="inn", mend="all"))
        self.assertEqual((self.own.read_bytes(), self.own.stat().st_mtime_ns), before)
        self.assertEqual(load_gff(modfile.read(self.copy.read_bytes()).files["placeablepalcus.itp"])[0]["MAIN"], [])
        said = self.call()  # the one that was worked in last
        self.assertRegex(said, r"inn_agent.mod, the agent's copy.*\n?.*THE USER'S OWN MODULE inn.mod: UNTOUCHED, as it was when the copy was made\.")
        self.broken(self.copy)
        self.assertIn("The user has it in their own module, too.", self.call())
        self.own.write_bytes(self.own.read_bytes()[:50])
        self.assertRegex(self.call(), r"inn.mod: changed since the copy was made, .* It is broken, too: its beginning is no module's\. So that didn't begin here\.")

    def test_the_other_toolset_stands_in_the_answer(self):
        with moonglow(return_value={}) as there:
            self.assertIn("\nMOONGLOW, another toolset, has read the same file: nothing wrong.", self.call(module="inn"))
        self.assertEqual(there.verify.call_args, mock.call(self.own))

    def test_a_number_means_what_was_told(self):
        """The user says yes to what they were told, whatever has become of the list since then"""
        self.broken(self.copy)
        self.assertTrue(self.call(module="inn", mend="2").startswith("NOTHING WAS MENDED YET, for nobody has seen what is wrong."))
        told = self.call(module="inn")
        n = re.search(r"(\d+)\. The palette of placeables lists lamp", told)[1]
        modfile.write(self.copy, self.whole)
        before = self.copy.read_bytes()
        with self.assertRaisesRegex(aurora_mcp.ToolError, f"^{n} is no longer there: something has mended it since. triage\\(\\) looks again. Nothing was changed.$"):
            self.call(module="inn", mend=n)
        with self.assertRaisesRegex(aurora_mcp.ToolError, "There is no fault 99: they go from 1 to"):
            self.call(module="inn", mend="99")
        self.assertEqual(self.copy.read_bytes(), before)

    def test_one_that_is_open_is_saved_mended_and_opened_again(self):
        modfile.write(self.copy, self.whole)
        OPEN("inn")
        opened = aurora_mcp.session
        self.assertEqual(opened.module, self.copy)
        opened.check.kept["placeablepalcus.itp"] = packed(gff.Struct(0xFFFFFFFF, MAIN=gff.List([gff.Struct(0, RESREF=gff.ResRef("lamp"), NAME=gff.CExoString("Lamp"))])), FileMagic(b"ITP "))
        self.assertIn("What isn't saved yet isn't looked at: save_module() first.", self.call())
        opened.save()
        self.assertIn("The palette of placeables lists lamp", self.call())
        said = self.call(mend="all")
        self.assertRegex(said, r"MENDED: \d.*\n(.*\n)*inn_agent.mod is open again\.")
        self.assertEqual((aurora_mcp.session is opened, aurora_mcp.session.module), (False, self.copy))
        self.assertEqual(load_gff(aurora_mcp.session.check.files()["placeablepalcus.itp"])[0]["MAIN"], [])

    def test_opening_says_where_to_go(self):
        """A module that nothing can open isn't tried, and one that lacks a part is opened with a warning"""
        modfile.write(self.copy, self.whole)
        self.copy.write_bytes(self.copy.read_bytes()[:-50])
        with self.assertRaisesRegex(aurora_mcp.ToolError, r'inn_agent.mod can.t be opened: its end is missing. triage\(module="inn"\) says what is still whole in it'):
            OPEN("inn")
        self.call(module="inn")
        self.assertIn("MENDED: ", self.call(module="inn", mend="all"))
        modfile.write(self.copy, self.whole | {"attic.git": packed(gff.Struct(0xFFFFFFFF), FileMagic(b"GIT "))})
        with mock.patch.object(copies, "mend", lambda module, backups: ""):
            self.assertIn("WARNING: attic.are is missing. triage() says what mends it.", "\n".join(map(str, OPEN("inn"))))

    def test_somebody_else_has_it_open(self):
        self.broken(self.copy)
        self.call(module="inn")
        before = self.copy.read_bytes()
        with mock.patch.object(toolset.Aurora, "holds", lambda one, module: True), self.assertRaisesRegex(aurora_mcp.ToolError, "has inn_agent.mod open, and would write over what is mended"):
            self.call(module="inn", mend="all")
        self.assertEqual(self.copy.read_bytes(), before)

    def test_which_module(self):
        self.own.unlink()
        with self.assertRaisesRegex(aurora_mcp.ToolError, "Which module"):
            self.call()
        newmodule.make(self.home / "modules" / "tavern.mod")
        with self.assertRaisesRegex(aurora_mcp.ToolError, r"There is no module .*taverne.mod. Is it tavern\?"):
            self.call(module="taverne")

    def test_only_mending_needs_a_click(self):
        """With "yes: button" the user is asked with the words of the faults, not with their numbers"""
        self.broken(self.copy)
        self.assertTrue(aurora_mcp.changes_nothing("triage", {"module": "inn"}, None))
        self.assertFalse(aurora_mcp.changes_nothing("triage", {"module": "inn", "mend": "all"}, None))
        self.assertEqual([aurora_mcp.changes_nothing(*one, None) for one in (("open_module", {}), ("open_module", {"back_to": "last"}), ("close_toolset", {"keep_changes": True}), ("close_toolset", {}), ("update_original", {}))],
                         [True, False, True, False, False])
        self.call(module="inn")
        with mock.patch.object(aurora_mcp.held, "only_click", lambda: True):
            self.assertRegex(aurora_mcp.click_for("triage", {"module": "inn", "mend": "all"}), r"^Shall this be mended in the agent's copy of inn: .*the palette of placeables lists lamp.*\? How it is now is kept, too\.$")
            self.assertEqual(aurora_mcp.click_for("triage", {"module": "inn"}), "")


if __name__ == "__main__":
    unittest.main()
