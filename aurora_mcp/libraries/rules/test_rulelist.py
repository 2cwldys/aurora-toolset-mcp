"""Tests of the races, classes, feats, skills and tables in the list of the preview page. The tables are made up: GitHub has no game."""
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: F401  must come before nwn.environ is used

import aurora_mcp  # noqa: F401  puts the libraries on their shelf
import hakbox
import rulelist
import scenes
import switcher
import test_callings
import test_ownskills
import tilebook


class Listed(test_callings.Lives):
    def setUp(self):
        super().setUp()
        self.game = test_callings.game()
        self.enterContext(mock.patch.object(tilebook, "base", lambda: self.game))
        self.kinds = {kind.name: kind for kind in switcher.SHOWS}

    def rows(self, kind, haks=()):
        return {row.title: row for row in self.kinds[kind].rows({}, haks, self.files.get)}

    def page(self, kind, title):
        on = SimpleNamespace(pictures=SimpleNamespace(find=self.files.get))
        return self.kinds[kind].text(on, self.rows(kind)[title].code, title)

    def test_own_races_and_their_feats_are_listed_and_read(self):
        self.assertEqual([self.rows(kind) for kind in ("race", "class", "feat")], [{}, {}, {}])  # those of the game are no news
        self.kept(self.one("a race of frost dwarves, +2 constitution, -2 charisma, once a day a ball of blue fire that does 2d6 cold damage"))
        [(title, row)] = self.rows("race").items()
        self.assertEqual((title, row.code, row.said), ("Frost Dwarf", "30", "Race, +2 constitution, -2 charisma"))
        text = json.dumps(page := self.page("race", title), ensure_ascii=False)
        self.assertIn("Racial Traits", page[0]["text"])
        self.assertIn('"Darkvision", "feat:1"', text)
        own = self.rows("feat")
        theirs = [feat for feat in own.values() if f'"feat:{feat.code}"' in text]
        self.assertTrue(theirs and all(int(feat.code) >= 1116 for feat in own.values()), text)
        self.assertIn("Once a day", theirs[0].said)
        self.assertIn('"spell:', json.dumps(self.page("feat", theirs[0].title)))
        before = row.look
        table = hakbox.Table(self.files["race_feat_" + "frostd" + ".2da"]) if "race_feat_frostd.2da" in self.files else None
        if table:
            table.rows.append(["IronWill", "2"])
            self.files["race_feat_frostd.2da"] = table.data()
            self.assertNotEqual(self.rows("race")[title].look, before)  # another feat, another page

    def test_a_class_says_what_each_level_gives(self):
        self.kept(self.one("a class called Storm Knight: d10, 4 skill points, at level 3 once a day a bolt of lightning that does 3d6 electrical damage"))
        [(title, row)] = self.rows("class").items()
        self.assertEqual((title, row.said), ("Storm Knight", "Class, d10 for hit points, 4 skill points"))
        self.assertIn("Level 3", [one.get("text") for one in self.page("class", title)])

    def test_a_skill_says_who_can_learn_it(self):
        self.game = test_ownskills.game()  # with as many skills as there are
        self.files.update(self.game)
        self.assertEqual(self.rows("skill"), {})
        self.kept(self.one("a skill called Sailing, for fighters, based on wisdom, two points for all others, armor hinders it"))
        [(title, row)] = self.rows("skill").items()
        self.assertEqual((title, row.code, row.said), ("Sailing", "28", "Skill, by wisdom, hindered by armor"))
        page = {one.get("text"): [mark["name"] if isinstance(mark, dict) else mark[0] for mark in one.get("marks") or ()] for one in self.page("skill", title)}
        self.assertEqual(page["One point a rank"], ["Fighter"])
        self.assertIn("Wizard", page["Two points a rank"])
        before = row.look
        self.kept(self.one("a skill called Sailing, for wizards, based on wisdom, two points for all others, armor hinders it"))
        self.assertNotEqual(self.rows("skill")[title].look, before)  # its row is the same: who learns it stands in the tables of the classes

    def test_only_tables_that_were_made_here(self):
        self.kept(self.one("a race of frost dwarves, +2 constitution"))
        path = mock.Mock(is_file=lambda: True)
        with mock.patch.multiple(hakbox, hak_path=lambda name: path, files_of=lambda hak: ["racialtypes.2da", "x.mdl", "skills.2da", "mine.2da"]):
            with mock.patch.object(hakbox, "ours", lambda hak: False):
                self.assertEqual(self.rows("table", ("zz",)), {})
            with mock.patch.object(hakbox, "ours", lambda hak: True):
                self.files["mine.2da"] = b"2DA V2.0\n\n A B\n0 1 ****\n"
                rows = self.rows("table", ("zz",))
        self.assertEqual([*rows], ["mine", "racialtypes"])  # one that is as in the game is no news
        self.assertEqual((rows["mine"].said, rows["racialtypes"].said), ("A new table with 1 rows", "1 rows added (30 to 30)"))
        on = SimpleNamespace(pictures=SimpleNamespace(find=self.files.get))
        page = rulelist.table_page(on, "racialtypes.2da", "")
        self.assertEqual([one.get("by") for one in page], [None, "Row 30"])
        self.assertIn("ConAdjust: 2", page[1]["text"])
        self.assertEqual(rulelist.table_page(on, "mine.2da", "")[1]["text"], "A: 1")
        self.files["skills.2da"] = b"2DA V2.0\n\n Label Name\n" + b"".join(b"%d Skill%d %d\n" % (n, n, n) for n in range(99))
        page = rulelist.table_page(on, "skills.2da", "")
        self.assertEqual((len(page), page[-1]["text"], page[1]["by"], page[4]["by"]), (rulelist.MOST + 2, "... and 39 more rows", "Row 0, changed", "Row 3"))

    def test_the_page_draws_them_as_text(self):
        self.kept(self.one("a race of frost dwarves, +2 constitution"))
        hand = switcher.Switcher(mock.Mock(folder=self.dir), mock.Mock(), None)
        kind = next(kind for kind in hand.kinds() if kind.name == "race")
        on = scenes.Stage(self.dir / "stage", files=self.files)
        with mock.patch.object(on.pictures, "find", self.files.get):
            scene = json.loads((self.dir / "stage" / "scenes" / f"{kind.drawn(on, '30', 'Frost Dwarf', state='saved')}.json").read_text("utf-8"))
        self.assertEqual((scene["title"], scene["state"], bool(scene["read"])), ("Frost Dwarf", "saved", True))



if __name__ == "__main__":
    unittest.main()
