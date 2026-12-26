"""Tests of working together: two people change the same module at once, and after both have taken in the other's work both have the same, and nothing is lost. Without the game"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff

import dialogs
import exchange
import merging
from creatures import text
from exchange import HAK, WORDS
from module_check import load_gff
from test_takeover import USUAL, compiled, file, sides, standing

LOOKS = HAK + "placeables.2da"


def talk(*lines):
    return dialogs.written(dialogs.understood([*lines])[0])


def said(words, *replies, **more):
    return {"text": words, "replies": [*replies], **more}


def begun():
    """The module that both begin with"""
    thing = lambda tag, x, **more: standing(tag, TemplateResRef=gff.ResRef(tag.lower()), X=gff.Float(x), Y=gff.Float(5), Z=gff.Float(0), **more)
    return {
        "module.ifo": file("IFO", Mod_ID=gff.VOID(b"\x07" * 16), Mod_Name=text("The Mill"), Mod_Area_list=gff.List([gff.Struct(6, Area_Name=gff.ResRef("mill"))]), Mod_Entry_Area=gff.ResRef("mill")),
        "repute.fac": sides(*USUAL),
        "module.jrl": file("JRL", Categories=gff.List([gff.Struct(0, Tag=gff.CExoString("mill"), Name=text("The broken mill"), EntryList=gff.List([]))])),
        "mill.are": file("ARE", Name=text("Old Mill"), Tag=gff.CExoString("mill"), Tileset=gff.ResRef("ttx01"), Width=gff.Int(2), Height=gff.Int(1), Tile_List=gff.List([gff.Struct(1, Tile_ID=gff.Int(n)) for n in (3, 4)])),
        "mill.git": file("GIT", **{"Placeable List": gff.List([thing("CHEST", 3, Locked=gff.Byte(0)), thing("BENCH", 9)])}),
        "bob.utc": file("UTC", FirstName=text("Bob"), TemplateResRef=gff.ResRef("bob"), Tag=gff.CExoString("BOB"), Conversation=gff.ResRef("bob"), HitPoints=gff.Short(5), Str=gff.Byte(10)),
        "bob.dlg": talk(said("Hello", said("A bed?", said("Two gold.")), said("Bye"))),
        "mill_go.nss": b"void main()\r\n{\r\n    int a = 1;\r\n    int b = 2;\r\n    int c = 3;\r\n}", "mill_go.ncs": compiled("one"),
    }


def changed(files, name, change):
    fields, kind = load_gff(files[name])
    change(fields)
    from module_check import packed
    files[name] = packed(fields, kind)


class Person:
    """Somebody with a copy of the module on a computer of their own"""
    def __init__(self, home, name):
        self.name, self.files, self.home = name, begun(), Path(home) / name
        self.log().note(self.files)
        self.count = 0
        log = self.log()
        log.first = {*self.files}
        log.note(self.files)
        log.save()

    def log(self):
        return exchange.History(self.home / "history")

    def state(self):
        info = load_gff(self.files["module.ifo"])[0]
        return exchange.State({**self.files}, bytes(info["Mod_ID"]).hex(), "The Mill", ["my_things"], [], {key[len(HAK):]: "my_things" for key in self.files if key.startswith(HAK)})

    def gives(self, *names):
        self.count += 1
        state, path = self.state(), self.home / f"{self.count}.zip"
        exchange.write(path, state, self.log(), exchange.part(state, names) if names else state.items, not names, self.name)
        return exchange.read(path)

    def takes(self, pack, choose=None):
        log = self.log()
        log.note(self.state().items)
        came = exchange.Join(self.state(), log, pack, choose).taken()
        self.files = {key: data for key, data in {**self.files, **came.items}.items() if key not in came.gone}  # as sharing.take_in does it
        log.taken(came, self.files)
        return came


def rows(**more):
    return json.dumps({"columns": [], "rows": {number.lstrip("n"): {"label": label, "modelname": label.lower()} for number, label in more.items()}}).encode()


class Together(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.anna, self.ben = Person(folder.name, "Anna"), Person(folder.name, "Ben")

    def assertSame(self):
        self.assertEqual({*self.anna.files}, {*self.ben.files})
        for key, data in self.anna.files.items():
            self.assertEqual(exchange.mark_of(key, data), exchange.mark_of(key, self.ben.files[key]), key)

    def at_once(self, **choose):
        """Both hand over what they have, and then each takes in what the other has given"""
        one, other = self.anna.gives(), self.ben.gives()
        return self.anna.takes(other, choose.get("anna")), self.ben.takes(one, choose.get("ben"))

    def test_both_change_the_same_module_at_once_and_have_the_same_afterwards(self):
        a, b = self.anna.files, self.ben.files
        changed(a, "mill.git", lambda it: it["Placeable List"][0].update(Locked=gff.Byte(1)))
        changed(a, "bob.utc", lambda it: it.update(HitPoints=gff.Short(9)))
        changed(a, "mill.are", lambda it: it["Tile_List"][0].update(Tile_ID=gff.Int(7)))
        changed(a, "module.jrl", lambda it: it["Categories"].append(gff.Struct(1, Tag=gff.CExoString("rats"), Name=text("Rats"))))
        a["bob.dlg"] = talk(said("Hello there", said("A bed?", said("Two gold.")), said("Bye")))
        a["mill_go.nss"] = a["mill_go.nss"].replace(b"a = 1", b"a = 10")
        a |= {"yard.are": file("ARE", Name=text("Yard"), Tileset=gff.ResRef("ttx01")), "yard.git": file("GIT")}
        changed(b, "mill.git", lambda it: (it["Placeable List"][0].update(X=gff.Float(4)), it["Placeable List"].append(standing("LAMP", X=gff.Float(1), Y=gff.Float(1)))))
        changed(b, "bob.utc", lambda it: it.update(Str=gff.Byte(16)))
        changed(b, "mill.are", lambda it: it["Tile_List"][1].update(Tile_ID=gff.Int(8)))
        changed(b, "module.jrl", lambda it: it["Categories"].append(gff.Struct(1, Tag=gff.CExoString("ghost"), Name=text("Ghost"))))
        b["bob.dlg"] = talk(said("Hello", said("A bed?", said("Two gold.")), said("Bye"), said("News?", said("None."))))
        b["mill_go.nss"] = b["mill_go.nss"].replace(b"c = 3", b"c = 30")
        b |= {"cave.are": file("ARE", Name=text("Cave"), Tileset=gff.ResRef("ttx01")), "cave.git": file("GIT")}
        came, _ = self.at_once()
        self.assertEqual(came.clashes, [])
        self.assertSame()
        there = self.anna.files
        chest, _, lamp = load_gff(there["mill.git"])[0]["Placeable List"]
        self.assertEqual((int(chest["Locked"]), float(chest["X"]), str(lamp["Tag"])), (1, 4.0, "LAMP"))
        self.assertEqual([int(one["Tile_ID"]) for one in load_gff(there["mill.are"])[0]["Tile_List"]], [7, 8])
        bob = load_gff(there["bob.utc"])[0]
        self.assertEqual((int(bob["HitPoints"]), int(bob["Str"])), (9, 16))
        self.assertEqual([one["text"] for one in dialogs.every(dialogs.lines_in(there["bob.dlg"]))], ["Hello there", "A bed?", "Two gold.", "Bye", "News?", "None."])
        self.assertTrue(b"a = 10" in there["mill_go.nss"] and b"c = 30" in there["mill_go.nss"])
        self.assertEqual((came.loose, "mill_go.ncs" in there), (["mill_go"], False))
        self.assertEqual({str(one["Tag"]) for one in load_gff(there["module.jrl"])[0]["Categories"]}, {"mill", "rats", "ghost"})
        self.assertEqual({str(one["Area_Name"]) for one in load_gff(there["module.ifo"])[0]["Mod_Area_list"]}, {"mill", "yard", "cave"})
        self.anna.files["module.ifo"] += b"\0"  # the toolset writes the same in other bytes
        came, other = self.at_once()  # and once more: nothing is left to do
        self.assertEqual((came.items, came.news, other.items, other.news), ({}, [], {}, []))

    def test_the_same_number_and_the_same_name_for_different_things(self):
        a, b = self.anna.files, self.ben.files
        look = lambda number: file("UTP", LocName=text("Box"), TemplateResRef=gff.ResRef("box"), Appearance=gff.Dword(number))
        person = lambda name, side: file("UTC", FirstName=text(name), TemplateResRef=gff.ResRef("guard"), FactionID=gff.Word(side))
        a |= {LOOKS: rows(n15100="Throne"), "throne.utp": look(15100), "guard.utc": person("Aldo", 5), "repute.fac": sides(*USUAL, ("Millers", 4))}
        b |= {LOOKS: rows(n15100="Altar", n15101="Throne"), "altar.utp": look(15100), "guard.utc": person("Berta", 5), "repute.fac": sides(*USUAL, ("Bandits", 1))}
        changed(a, "mill.git", lambda it: it.update({"Creature List": gff.List([standing("GUARD", TemplateResRef=gff.ResRef("guard"), FactionID=gff.Word(5))])}))
        a[WORDS], b[WORDS] = (json.dumps({"16777217": words}).encode() for words in ("Mill rat", "Cave bear"))
        changed(b, "altar.utp", lambda it: it.update(Description=gff.CExoLocString(gff.Dword(16777217), {})))
        came, other = self.at_once()
        self.assertEqual((came.clashes, other.clashes), ([], []))
        self.assertSame()
        there = self.anna.files
        table = {int(n): row["label"] for n, row in json.loads(there[LOOKS])["rows"].items()}
        self.assertEqual(sorted(table.values()), ["Altar", "Throne"])
        self.assertEqual([table[int(load_gff(there[name])[0]["Appearance"])] for name in ("throne.utp", "altar.utp")], ["Throne", "Altar"])
        guards = {str(load_gff(data)[0]["FirstName"]): (key[:-4], int(load_gff(data)[0].get("FactionID", 0))) for key, data in there.items() if key.endswith(".utc")}
        self.assertEqual({*guards}, {"Bob", "Aldo", "Berta"})
        group = [str(one["FactionName"]) for one in load_gff(there["repute.fac"])[0]["FactionList"]]
        self.assertEqual((group[guards["Aldo"][1]], group[guards["Berta"][1]]), ("Millers", "Bandits"))
        stands = load_gff(there["mill.git"])[0]["Creature List"][0]
        self.assertEqual((str(stands["TemplateResRef"]), int(stands["FactionID"])), guards["Aldo"])  # whoever stands somewhere goes along
        self.assertEqual(json.loads(there[WORDS])[str(load_gff(there["altar.utp"])[0]["Description"].strref)], "Cave bear")
        self.assertTrue(came.said and any("guard" in one for one in came.said))
        came, other = self.at_once()
        self.assertEqual((came.items, other.items), ({}, {}))

    def test_one_after_the_other_it_comes_to_the_same(self):
        person = lambda name: file("UTC", FirstName=text(name), TemplateResRef=gff.ResRef("guard"), Conversation=gff.ResRef("guard"))
        for names in (("Aldo", "Berta"), ("Berta", "Aldo"), ("Carl", "Dora")):
            with self.subTest(names):
                self.setUp()
                for one, name in zip((self.anna, self.ben), names):
                    one.files |= {"guard.utc": person(name), "guard.dlg": talk(said(f"I am {name}")), LOOKS: rows(n15100=name)}
                self.anna.takes(self.ben.gives())
                came = self.ben.takes(self.anna.gives())
                self.assertEqual(came.clashes, [])
                self.assertSame()
                self.assertEqual(len([key for key in self.ben.files if key.endswith(".utc")]), 3)
                self.assertEqual((self.anna.takes(self.ben.gives()).items, self.ben.takes(self.anna.gives()).items), ({}, {}))

    def test_what_both_changed_is_a_question_and_the_answer_counts_for_both(self):
        changed(self.anna.files, "bob.utc", lambda it: it.update(HitPoints=gff.Short(9), Str=gff.Byte(12)))
        changed(self.ben.files, "bob.utc", lambda it: it.update(HitPoints=gff.Short(20)))
        pack = self.ben.gives()
        came = self.anna.takes(pack, lambda key, clash: merging.THEIRS)
        (key, clash), = came.clashes
        self.assertEqual((key, clash.what, int(clash.mine), int(clash.theirs)), ("bob.utc", "HitPoints", 9, 20))
        other = self.ben.takes(self.anna.gives())
        self.assertEqual(other.clashes, [])  # nobody is asked twice
        self.assertSame()
        self.assertEqual([int(load_gff(self.ben.files["bob.utc"])[0][name]) for name in ("HitPoints", "Str")], [20, 12])

    def test_the_next_evening_counts_from_the_last_one(self):
        """Both have worked on Bob and have the same now. If one of them changes the same field once more, that is no question"""
        for hits, strength in ((9, 16), (12, 18), (15, 20)):
            changed(self.anna.files, "bob.utc", lambda it: it.update(HitPoints=gff.Short(hits)))
            changed(self.ben.files, "bob.utc", lambda it: it.update(Str=gff.Byte(strength)))
            came, other = self.at_once()
            self.assertEqual((came.clashes, other.clashes), ([], []))
            self.assertSame()
            bob = load_gff(self.anna.files["bob.utc"])[0]
            self.assertEqual((int(bob["HitPoints"]), int(bob["Str"])), (hits, strength))

    def test_undecided_ours_stays(self):
        changed(self.anna.files, "bob.utc", lambda it: it.update(HitPoints=gff.Short(9)))
        changed(self.ben.files, "bob.utc", lambda it: it.update(HitPoints=gff.Short(20)))
        for field in ("Str", "Str", "Dex"):  # the question comes again with the same pack and with the next one, for nobody has answered it
            changed(self.ben.files, "bob.utc", lambda it: it.update({field: gff.Byte(12)}))
            new = field not in load_gff(self.anna.files["bob.utc"])[0] or int(load_gff(self.anna.files["bob.utc"])[0][field]) != 12
            came = self.anna.takes(self.ben.gives())
            self.assertEqual([(clash.what, clash.mine, clash.theirs) for _, clash in came.clashes], [("HitPoints", 9, 20)])
            self.assertEqual((int(load_gff(self.anna.files["bob.utc"])[0]["HitPoints"]), [*came.items]), (9, ["bob.utc"] * new))
        self.anna.takes(self.ben.gives(), lambda key, clash: exchange.THEIRS)
        self.assertEqual((int(load_gff(self.anna.files["bob.utc"])[0]["HitPoints"]), self.anna.takes(self.ben.gives()).clashes), (20, []))

    def test_what_is_taken_away(self):
        """What the other has taken away goes, but not what I have worked on meanwhile, and not because a part of a module doesn't mention it"""
        self.ben.files.pop("bob.dlg")
        self.anna.takes(self.ben.gives("Old Mill"))
        self.assertIn("bob.dlg", self.anna.files)
        came = self.anna.takes(self.ben.gives())
        self.assertEqual((came.gone, "bob.dlg" in self.anna.files), (["bob.dlg"], False))
        self.ben.files.pop("bob.utc")
        changed(self.anna.files, "bob.utc", lambda it: it.update(HitPoints=gff.Short(9)))
        came = self.anna.takes(self.ben.gives())
        self.assertEqual((came.gone, [clash.what for _, clash in came.clashes]), ([], ["gone on one side, changed on the other"]))
        self.assertIn("bob.utc", self.anna.files)

    def test_a_part_brings_what_belongs_to_it_and_leaves_the_rest(self):
        b = self.ben.files
        b |= {LOOKS: rows(n15100="Throne", n15101="Altar"), HAK + "throne.mdl": b"newmodel throne\nbitmap gold01\n", HAK + "gold01.tga": b"gold", HAK + "other.tga": b"other",
              "throne.utp": file("UTP", LocName=text("Throne"), TemplateResRef=gff.ResRef("throne"), Appearance=gff.Dword(15100))}
        changed(b, "mill.git", lambda it: it["Placeable List"].append(standing("THRONE", TemplateResRef=gff.ResRef("throne"), Appearance=gff.Dword(15100), X=gff.Float(1), Y=gff.Float(2))))
        changed(b, "bob.utc", lambda it: it.update(Str=gff.Byte(3)))
        pack = self.ben.gives("Old Mill")
        self.assertEqual({*pack.items} - {"repute.fac"}, {"mill.are", "mill.git", "throne.utp", LOOKS, HAK + "throne.mdl", HAK + "gold01.tga"})
        self.assertEqual([*json.loads(pack.items[LOOKS])["rows"]], ["15100"])
        before = self.anna.files["bob.utc"]
        self.anna.takes(pack)
        self.assertEqual((self.anna.files["bob.utc"], len(load_gff(self.anna.files["mill.git"])[0]["Placeable List"])), (before, 3))
        self.anna.takes(self.ben.gives())
        self.assertSame()

    def test_a_way_leads_where_it_led(self):
        """Both made a door that leads to a new waypoint, and both called it WP_IN"""
        for one, area in ((self.anna, "yard"), (self.ben, "cave")):
            one.files |= {f"{area}.are": file("ARE", Name=text(area)), f"{area}.git": file("GIT", WaypointList=gff.List([standing("WP_IN", XPosition=gff.Float(3), YPosition=gff.Float(3))]))}
            changed(one.files, "mill.git", lambda it: it.update({"Door List": gff.List([*it.get("Door List", ()), standing(f"to_{area}", LinkedTo=gff.CExoString("WP_IN"), X=gff.Float(len(area)), Y=gff.Float(ord(area[0])))])}))
        came, _ = self.at_once()
        self.assertSame()
        there = self.anna.files
        led = {str(one["Tag"]): str(one["LinkedTo"]).lower() for one in load_gff(there["mill.git"])[0]["Door List"]}
        self.assertEqual(led, {f"to_{area}": str(load_gff(there[f"{area}.git"])[0]["WaypointList"][0]["Tag"]).lower() for area in ("yard", "cave")})
        self.assertEqual(len({*led.values()}), 2)
        came, other = self.at_once()
        self.assertEqual((came.items, other.items), ({}, {}))

    def test_nobody_knows_how_it_began(self):
        """Without an earlier version an area that both have is still one area, and not two with the same name"""
        changed(self.anna.files, "mill.git", lambda it: it["Placeable List"].append(standing("LAMP", X=gff.Float(1), Y=gff.Float(1))))
        for one in (self.anna, self.ben):
            log = one.log()
            log.marks, log.first = {}, set()
            log.note(one.files)
            log.save()
        came = self.ben.takes(self.anna.gives())
        self.assertEqual([key for key in self.ben.files if key.endswith(".are")], ["mill.are"])
        self.assertEqual((came.clashes, len(load_gff(self.ben.files["mill.git"])[0]["Placeable List"])), ([], 3))

    def test_a_remark_of_the_builder_goes_along(self):
        notes = lambda *said: file("GIC", **{"Placeable List": gff.List([gff.Struct(9, Comment=gff.CExoString(one)) for one in said])})
        items = exchange.of_module({**self.anna.files, "Mill.gic": notes("", "from the inn")})
        self.assertEqual([str(one.get("Comment", "")) for one in load_gff(items["mill.git"])[0]["Placeable List"]], ["", "from the inn"])
        self.assertNotIn("mill.gic", items)

    def test_a_file_from_somebody_is_not_believed(self):
        import zipfile
        path = Path(self.anna.home) / "bad.zip"
        with zipfile.ZipFile(path, "w") as out:
            out.writestr("about.json", json.dumps({"format": 1}))
            out.writestr("now/../../evil.nss", "x")
            out.writestr("now/good.nss", "x")
        self.assertEqual([*exchange.read(path).items], ["good.nss"])
        for broken in ({"x": "y"}, None, {"format": 1, "marks": {"a.utc": 5}}, {"format": 1, "where": {"a.2da": ["x"]}}):
            with zipfile.ZipFile(path, "w") as out:
                if broken:
                    out.writestr("about.json", json.dumps(broken))
            with self.assertRaises(ValueError):
                exchange.read(path)


if __name__ == "__main__":
    unittest.main()
