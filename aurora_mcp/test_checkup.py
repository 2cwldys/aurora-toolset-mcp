"""Tests of the look at a saved module from outside: checkup.py. A module that was made by files alone is whole, and whatever is broken in one is said. None of them needs the game"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
from nwn import gff  # noqa: E402

import checkup  # noqa: E402
import paper  # noqa: E402
import test_smallgame  # noqa: E402
import walk  # noqa: E402
from module_check import load_gff, packed  # noqa: E402

MADE = (
    ("new_area", {"name": "Hall", "tileset": "tkeep", "width": 6, "height": 6, "rooms": "an empty hall"}), ("new_area", {"name": "Cellar", "tileset": "tkeep", "width": 4, "height": 4}),
    ("place", {"area": "Hall", "things": [{"kind": "building", "what": "Exit 1", "x": 0, "y": 5}]}), ("place", {"area": "Cellar", "things": [{"kind": "building", "what": "Exit 1", "x": 1, "y": 1}]}),
    ("place", {"area": "Hall", "things": [{"kind": "placeable", "what": "Chest", "x": 25, "y": 25, "tag": "HALL_CHEST"}, {"kind": "door", "what": "nw_door_normal", "x": 5, "y": 51, "tag": "HALL_DOOR"}]}),
    ("place", {"area": "Cellar", "things": [{"kind": "door", "what": "nw_door_normal", "x": 15, "y": 11, "tag": "CELLAR_DOOR"}]}),
    ("link_areas", {"area": "Hall", "tag": "HALL_DOOR", "to_area": "Cellar", "to_tag": "CELLAR_DOOR"}),
    ("make_person", {"who": "a guard with a sword", "area": "Hall"}), ("make_script", {"name": "lever", "code": "void main()\n{\n    SpeakString(\"Click\");\n}"}),
    ("write_conversation", {"name": "talk", "lines": [{"text": "Hello", "replies": [{"text": "Bye", "replies": []}]}], "speaker": "Guard"}))


class Checkup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """One module for all of them, made in fast mode, as files alone"""
        cls.module = cls.enterClassContext(paper.opened(test_smallgame.world()))
        cls.module.call("fast_mode", on=True)
        for tool, values in MADE:
            cls.module.call(tool, **values)
        cls.files = cls.module.check.files()

    def wrong(self, files):
        path = self.module.home / "modules" / "looked_at.mod"
        self.module.written(files, path)
        return checkup.wrong(path, game=False)

    def with_other(self, file, change):
        """What is said once somebody has changed the fields of this file"""
        fields, kind = load_gff(self.files[file])
        change(fields)
        return self.wrong(self.files | {file: packed(fields, kind)})

    def says(self, what, faults):
        self.assertTrue(any(what in one for one in faults), f"{what!r} is said nowhere in {faults}")

    def test_what_is_made_by_files_alone_is_whole(self):
        self.assertEqual(self.wrong(self.files), [])
        self.assertTrue({"hall.are", "hall.git", "hall.gic", "cellar.are", "talk.dlg", "lever.ncs", "guard.utc", "module.ifo", "creaturepalcus.itp"} <= {*self.files}, sorted(self.files))

    def test_what_is_broken_is_said(self):
        named = lambda stands, kind, tag: next(one for one in stands[kind] if str(one["Tag"]) == tag)
        chest = lambda stands: named(stands, "Placeable List", "HALL_CHEST")
        for file, change, said in (
                ("module.ifo", lambda info: info["Mod_Area_list"].pop(), "module.ifo doesn't list cellar, so the game doesn't know of it"),
                ("module.ifo", lambda info: info["Mod_Area_list"].append(info["Mod_Area_list"][0]), "module.ifo lists hall more than once"),
                ("module.ifo", lambda info: info["Mod_Area_list"].append(gff.Struct(6, Area_Name=gff.ResRef("attic"))), "module.ifo lists areas that aren't there: attic"),
                ("module.ifo", lambda info: info.update(Mod_Entry_Area=gff.ResRef("attic")), "players begin in attic, which isn't there"),
                ("module.ifo", lambda info: info.update(Mod_Entry_X=gff.Float(999)), "players begin outside of hall, at 999, "),
                ("module.ifo", lambda info: info.update(Mod_HakList=gff.List([gff.Struct(8, Mod_Hak=gff.CExoString("gone"))])), "haks that aren't installed: gone"),
                ("hall.are", lambda ground: ground["Tile_List"].pop(), "hall is 6 x 6 tiles large, and has 35"),
                ("hall.are", lambda ground: [ground.pop(name) for name in ("Width", "Height")], "hall is 0 x 0 tiles large, and has 36"),
                ("hall.are", lambda ground: [ground.pop(name) for name in ("Width", "Height", "Tile_List", "Tileset")], "hall is 0 x 0 tiles large, and has 0"),
                ("hall.are", lambda ground: ground["Tile_List"][0].update(Tile_ID=gff.Int(999)), "hall has tiles that its tileset hasn't: 999"),
                ("hall.are", lambda ground: ground["Tile_List"][14].update({name: ground["Tile_List"][0][name] for name in ("Tile_ID", "Tile_Orientation")}),
                 "hall has tiles that don't fit to their neighbors, at the corners "),
                ("hall.are", lambda ground: ground.update(ResRef=gff.ResRef("attic")), "hall.are says that it is attic"),
                ("hall.are", lambda ground: ground.update(Tileset=gff.ResRef("tnone")), "the tileset of hall: "),
                ("hall.gic", lambda notes: notes["Placeable List"].clear(), "hall.gic has 0 notes for the "),
                ("hall.git", lambda stands: chest(stands).update(X=gff.Float(-20)), "outside of hall: "),
                ("hall.git", lambda stands: stands["Placeable List"].insert(0, gff.Struct(4, **stands["Placeable List"].pop(0))), "hall.git counts "),
                ("hall.git", lambda stands: chest(stands).update(HP=gff.Int(15)), "hall.git has fields of another type than the game's own: HP is Int and not Short"),
                ("hall.git", lambda stands: named(stands, "Door List", "HALL_DOOR").update(LinkedTo=gff.CExoString("ATTIC_DOOR")),
                 "door 'HALL_DOOR' in hall leads to door 'ATTIC_DOOR', which isn't in any saved area"),
                ("hall.git", lambda stands: stands["Creature List"][0]["Equip_ItemList"].append(gff.Struct(2, EquippedRes=gff.ResRef("coat"))),
                 "what these have in hall is empty or only a name: GUARD"),
                ("guard.utc", lambda guard: guard.update(FactionID=gff.Word(77)), "repute.fac has 5 factions, and these belong to another one: GUARD"),
                ("guard.utc", lambda guard: guard.update(FactionID=gff.Word(0)), "the faction PC is for the players alone, and the game makes these their enemies: GUARD"),
                ("talk.dlg", lambda talk: talk["StartingList"].clear(), "talk.dlg has no line to begin with"),
                ("talk.dlg", lambda talk: talk["EntryList"][0]["RepliesList"][0].update(Index=gff.Dword(7)), "talk.dlg points to lines that aren't there: 7 of 1 in RepliesList"),
                ("creaturepalcus.itp", lambda palette: palette["MAIN"].clear(), "the palette of creatures doesn't list guard"),
                ("creaturepalcus.itp", lambda palette: palette["MAIN"].append(gff.Struct(0, RESREF=gff.ResRef("ann"), NAME=gff.CExoString("Ann"))),
                 "the palette of creatures lists ann, and there is no such blueprint")):
            with self.subTest(said):
                self.says(said, self.with_other(file, change))

    def test_who_stands_in_a_wall_is_said(self):
        """New ground may come under somebody. The toolset moves them then before it saves"""
        square = [(-3.0, -3.0, 0.0), (3.0, -3.0, 0.0), (3.0, 3.0, 0.0), (-3.0, 3.0, 0.0)]  # of each tile of 10 meters only the middle is ground
        put = lambda x, y: self.with_other("hall.git", lambda stands: stands["Creature List"][0].update(XPosition=gff.Float(x), YPosition=gff.Float(y)))
        self.addCleanup(walk.forget)
        walk.forget()
        with mock.patch.object(walk, "floor", lambda model, haks=(): [((square[0], square[n], square[n + 1]), True) for n in (1, 2)]):
            self.assertEqual(put(25, 15), [])
            self.assertEqual(put(29, 19), ["these stand in hall where nobody can walk, and the toolset never saves such an area: GUARD_1"])
        walk.stands.cache_clear(), walk.paths.cache_clear(), walk.sheet.cache_clear()
        self.assertEqual(put(29, 19), [])  # the tiles of this made-up game have no walk map, so nobody knows

    def test_a_sound_with_two_channels_at_a_spot_is_said(self):
        bell = lambda placed: lambda stands: stands.update(SoundList=gff.List([gff.Struct(6, Tag=gff.CExoString("BELL"), Positional=gff.Byte(placed), Sounds=gff.List([gff.Struct(0, Sound=gff.ResRef("bong"))]))]))
        for channels, placed, said in ((1, 1, False), (2, 0, False), (2, 1, True)):
            head = b"RIFF" + bytes(4) + b"WAVEfmt " + bytes((16, 0, 0, 0, 1, 0, channels, 0)) + bytes(12)
            with mock.patch.object(checkup.gamesounds, "data_of", lambda name, haks=(): head):
                self.assertEqual("only a sound with one channel comes from a spot, and these in hall have two: BELL (bong)" in self.with_other("hall.git", bell(placed)), said, (channels, placed))

    def test_two_on_one_spot_are_said(self):
        double = lambda stands: stands.update({"Creature List": gff.List([*stands["Creature List"], gff.Struct(4, **{**stands["Creature List"][0], "Tag": gff.CExoString("TOM")})])})
        self.assertIn("two stand on one and the same spot of hall: TOM and GUARD_1", self.with_other("hall.git", double))

    def test_a_file_that_is_missing_or_no_file_at_all_is_said(self):
        without = lambda name: {file: data for file, data in self.files.items() if file != name}
        for files, said in ((without("cellar.git"), "cellar.git is missing"), (without("hall.gic"), "hall.gic is missing"), (without("lever.ncs"), "lever.nss isn't compiled"),
                            (self.files | {"box.utp": self.files["guard.utc"]}, "box.utp isn't what its ending says: it begins with b'UTC V3.2'"),
                            (self.files | {"guard.utc": self.files["guard.utc"][:80]}, "guard.utc can't be read: "),
                            (self.files | {"a:b.nss": b"int A = 1;"}, "a:b.nss: no file can be called so")):
            with self.subTest(said):
                self.says(said, self.wrong(files))
        path = self.module.home / "modules" / "looked_at.mod"
        self.module.written(self.files, path)
        path.write_bytes(path.read_bytes()[:-400])
        self.assertEqual(checkup.wrong(path, game=False), ["its end is missing"])

    def test_an_odd_name_hides_nothing(self):
        """The game's own modules have dozens of files with a space in their names. The look ended at the first of them, and nothing else was told"""
        said = self.wrong({name: data for name, data in self.files.items() if name != "hall.gic"} | {"old gate.nss": b"int A = 1;"})
        self.assertEqual([line for line in said if "hall.gic" not in line], ["old gate.nss: no file can be called so"])
        self.says("hall.gic is missing", said)

    def test_it_says_what_the_game_would_look_for_in_vain(self):
        """Only where the game is, for a made-up one has hardly any scripts"""
        guard, kind = load_gff(self.files["guard.utc"])
        guard["ScriptHeartbeat"] = gff.ResRef("snore")
        path = self.module.home / "modules" / "looked_at.mod"
        self.module.written(self.files | {"guard.utc": packed(guard, kind)}, path)
        self.says("snore (guard.utc)", checkup.wrong(path))


if __name__ == "__main__":
    unittest.main()
