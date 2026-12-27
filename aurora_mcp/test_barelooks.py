"""Looks that a hak brings without a blueprint (barelooks.py): what is listed, what isn't, and that a click puts one somewhere"""
import json
import re
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import erf, gff
from nwn.types import FileMagic

import aurora_mcp
import barelooks
import hakbox
import paper
import test_smallgame
from module_check import load_gff


def world():
    """The small game, with a plain placeable to begin from"""
    small = test_smallgame.world()
    plain = paper.prints("placeable", {"x3_plc_alchem1": "Alchemist"}, Appearance=gff.Dword(1), Static=gff.Byte(0), Useable=gff.Byte(1), HasInventory=gff.Byte(0), PortraitId=gff.Word(3))
    return small.with_files({"x3_plc_alchem1.utp": plain["x3_plc_alchem1.utp"]})


def packed(path, files):
    with path.open("wb") as handle, erf.Writer(handle, FileMagic(b"HAK ")) as out:
        for name, data in files.items():
            out.add_file_data(name, data)


def longer(table, *rows):
    """The table of the game with these rows behind its own -> (its bytes, the number of the first new one). rows: {column: cell}"""
    table = hakbox.Table(table.data())
    first = len(table.rows)
    table.rows += [[row.get(column) for column in table.columns] for row in rows]
    return table, first


class Looks(unittest.TestCase):
    """zz_top has the tables, zz_models the models: so large packs are made"""
    def setUp(self):
        self.m = self.enterContext(paper.opened(world()))
        table = lambda name: hakbox.read_table(name)[0]
        model = {"MODELTYPE": "S", "RACE": "zz_moth", "LABEL": "Giant_Moth", "RACIALTYPE": "1"}
        things, self.first = longer(table("placeables"), {"Label": "Mossy_Rock", "ModelName": "ZZ_Rock"}, {"Label": "Lost", "ModelName": "zz_nowhere"}, {"Label": "Reserved"},
                                    {"Label": "Used", "ModelName": "zz_used"}, {"Label": "Fern", "ModelName": "zz_fern"})
        self.changed = next(n for n, row in enumerate(things.rows) if row[things.column("ModelName")] and n != 1)
        beings, self.being = longer(table("appearance"), model, model | {"MODELTYPE": "P", "RACE": "z", "LABEL": "Parts"})
        beings.columns = ["RacialType" if column.upper() == "RACIALTYPE" else column for column in beings.columns]  # as some packs write it
        doors, self.door = longer(table("genericdoors"), {"Label": "Round_Gate", "ModelName": "zz_gate"})
        used = paper.prints("placeable", {"zz_used": "Used"}, Appearance=gff.Dword(self.first + 3))["zz_used.utp"]
        packed(self.m.home / "hak" / "zz_top.hak", {"placeables.2da": things.data(), "appearance.2da": beings.data(), "genericdoors.2da": doors.data(), "zz_used.utp": used})
        chest = next(data for name, data in test_smallgame.world().files.items() if name.endswith(".mdl"))
        packed(self.m.home / "hak" / "zz_models.hak", {f"{name}.mdl": chest for name in ("zz_rock", "zz_used", "zz_fern", "zz_moth", "z", "zz_gate")})
        self.m.call("fast_mode", on=True)
        self.m.call("new_area", name="Hall", tileset="keep", rooms="a hall")
        self.m.call("add_haks", haks=["zz_top", "zz_models"])

    def listed(self, kind):
        return [row for row in json.loads(aurora_mcp.its_choices(f"palette of {kind}"))["rows"] if row[2].startswith(barelooks.FOLDER)]

    def placed(self, list_name="Placeable List"):
        return load_gff(self.m.files()["hall.git"])[0][list_name]

    def test_what_nobody_could_place_is_listed(self):
        where = f"{barelooks.FOLDER} > zz_models"
        self.assertEqual(self.listed("placeable"), [[f"look:{self.first + 4}", "Fern", where], [f"look:{self.first}", "Mossy Rock", where]])  # not one without a model, and none that a blueprint has
        self.assertEqual(self.listed("creature"), [[f"look:{self.being}", "Giant Moth", where]])  # a body of parts needs somebody to choose them
        self.assertEqual(self.listed("door"), [[f"look:{self.door}", "Round Gate", where]])
        self.assertEqual(self.listed("item"), [])

    def test_a_click_puts_it_there_and_the_second_takes_the_same_blueprint(self):
        what = f"look:{self.first}"
        for x in (5, 15):
            said = "\n".join(self.m.call("place", area="hall", things=[{"kind": "placeable", "what": what, "x": x, "y": 12}]))
            self.assertIn("OK", said)
        code = f"look_{self.first}"
        self.assertEqual([name for name in self.m.files() if name.startswith("look_")], [f"{code}.utp"])
        made = load_gff(self.m.files()[f"{code}.utp"])[0]
        self.assertEqual((int(made["Appearance"]), str(made["Tag"]), next(iter(made["LocName"].entries.values()))), (self.first, "MOSSY_ROCK", "Mossy Rock"))
        ours = [one for one in self.placed() if str(one["TemplateResRef"]) == code]
        self.assertEqual([int(one["Appearance"]) for one in ours], [self.first] * 2)
        self.assertNotIn(what, [row[0] for row in self.listed("placeable")])  # it is with the others of the module now
        self.assertIn(code, [row[0] for row in json.loads(aurora_mcp.its_choices("palette of placeable"))["rows"]])

    def test_somebody_who_is_only_a_look(self):
        self.assertIn("OK", "\n".join(self.m.call("place", area="hall", things=[{"kind": "creature", "what": f"look:{self.being}", "x": 12, "y": 12}])))
        made = load_gff(self.m.files()[f"look_{self.being}.utc"])[0]
        self.assertEqual((int(made["Appearance_Type"]), int(made["Race"]), len(made["Equip_ItemList"])), (self.being, 1, 0))  # and not the shirt of the one it was made from

    def test_a_door_of_a_hak(self):
        code, data = barelooks.blueprint("door", f"look:{self.door}", {}, ("zz_top", "zz_models"))
        self.assertEqual((code, barelooks.look_in("door", data), int(load_gff(data)[0]["GenericType_New"])), (f"look_{self.door}", str(self.door), self.door))

    def test_it_is_seen_before_it_is_there(self):
        def seen(code):
            read = json.loads(aurora_mcp.its_look(f"blueprint:{code}.utp"))
            return json.loads((Path(read["folder"]) / "scenes" / f"{read['scene']}.json").read_text("utf-8"))["things"]
        first = seen(f"look:{self.first}")
        self.assertTrue(first[0]["model"])
        self.assertFalse([name for name in self.m.files() if name.startswith("look_")])  # to look makes nothing
        self.m.call("place", area="hall", things=[{"kind": "placeable", "what": f"look:{self.first}", "x": 5, "y": 5}])
        self.assertEqual([one["model"] for one in seen(f"look_{self.first}")], [one["model"] for one in first])

    def test_agents_find_it_by_its_name(self):
        said = self.m.call("find_blueprints", kind="placeable", contains="mossy")[0]
        self.assertIn(f"look:{self.first}", said)
        self.assertIn("place makes it", said)
        self.assertNotIn("place makes it", self.m.call("find_blueprints", kind="placeable", contains="used")[0])

    def test_shown_first_it_is_made_only_after_the_yes(self):
        self.m.call("fast_mode", on=False)
        before = self.m.files()
        said = "\n".join(map(str, self.m.call("preview", area="hall", things=[{"kind": "placeable", "what": f"look:{self.first}", "x": 5, "y": 12}])))
        self.assertNotIn("NOT POSSIBLE", said)
        self.assertEqual(self.m.files(), before)
        self.m.call("make_it", number=int(re.search(r"number=(\d+)|make_it\((\d+)", said)[1] or re.search(r"make_it\((\d+)", said)[1]))
        self.assertIn(f"look_{self.first}.utp", self.m.files())
        self.assertEqual([str(one["TemplateResRef"]) for one in self.placed()].count(f"look_{self.first}"), 1)

    def test_what_is_none_changes_nothing(self):
        before = self.m.files()
        for things, why in (([{"kind": "placeable", "what": "look:99999", "x": 5, "y": 5}], "placeables.2da has no look 99999"), ([{"kind": "placeable", "what": f"look:{self.first + 2}", "x": 5, "y": 5}], "has no look"),
                            ([{"what": f"look:{self.first}", "x": 5, "y": 5}], "needs its kind: placeable, creature, door"), ([{"kind": "placeable", "what": "look:t2", "x": 5, "y": 5}], "no look")):
            with self.assertRaisesRegex(Exception, why):
                self.m.call("place", area="hall", things=things)
        with self.assertRaisesRegex(Exception, "Attic"):
            self.m.call("place", area="Attic", things=[{"kind": "placeable", "what": f"look:{self.first}", "x": 5, "y": 5}])
        self.assertEqual(self.m.files(), before)

    def test_a_name_that_is_taken_stays_whose_it_is(self):
        haks = "zz_top", "zz_models"
        code, data = barelooks.blueprint("placeable", f"look:{self.first}", {}, haks)
        other = barelooks.blueprint("placeable", f"look:{self.first + 4}", {}, haks)[1]
        self.assertEqual(barelooks.blueprint("placeable", f"LOOK: {self.first}", {f"{code}.utp": data}, haks), (code, None))
        self.assertEqual(barelooks.blueprint("placeable", f"look:{self.first}", {f"{code}.utp": other}, haks)[0], f"{code}_2")

    def test_a_large_pack_is_read_once(self):
        rows = [{"Label": f"Rock_{n}", "ModelName": f"zzr{n}"} for n in range(10_000)]
        table, _ = longer(hakbox.read_table("placeables")[0], *rows)
        packed(self.m.home / "hak" / "zz_large.hak", {"placeables.2da": table.data(), **{f"zzr{n}.mdl": b"x" for n in range(10_000)}})
        ask = lambda: barelooks.rows("placeable", {}, ("zz_large",))
        with mock.patch.object(barelooks, "called", side_effect=barelooks.called) as named:
            start = time.process_time()
            self.assertEqual((len(ask()), named.call_count), (10_000, 10_000))
            self.assertLess(time.process_time() - start, 5)  # half a second on a quiet computer
            self.assertEqual((len(ask()), named.call_count), (10_000, 10_000))


if __name__ == "__main__":
    unittest.main()
