"""Tests of own skills. The tables are made up: GitHub has no game."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: F401  must come before nwn.environ is used

import aurora_mcp  # noqa: F401  puts the libraries on their shelf
import hakbox
import levels
import ownskills
import palette
import rules
import test_callings
from test_spellbook import table

COLUMNS = "Label Name Description Icon Untrained KeyAbility ArmorCheckPenalty AllClassesCanUse Category MaxCR Constant HostileSkill HideFromLevelUp".split()
NAMES = test_callings.NAMES | {200 + n: f"Craft {n}" for n in range(28)} | {300: "Sailing"}


def game(first=0x1000000):
    files = test_callings.game(first)
    named = {0: ("Lore", 38), 1: ("Hide", 39), 2: ("Concentration", 40)}
    row = lambda n: {"Label": named.get(n, (f"Craft{n}",))[0], "Name": first + (named[n][1] if n in named else 200 + n), "AllClassesCanUse": 1, "Untrained": 1}
    files["skills.2da"] = table(COLUMNS, [row(n) for n in range(28)])  # as many as the game has
    return files


def world():
    """A made-up game for the results that are kept (kept.py), with as many skills as there are"""
    return test_callings.world().with_files(game(0))._replace(texts=NAMES)


class Skills(test_callings.Lives):
    def setUp(self):
        super().setUp()
        self.files.update(game())
        self.enterContext(mock.patch.object(palette, "own", lambda n: NAMES.get(n - 0x1000000, "")))

    def cells(self, made, name, n):
        rows = hakbox.Table((made.files | {})[f"{name}.2da"])
        return dict(zip(rows.columns, rows.rows[n]))

    def learns(self, files, table="cls_skill_all"):
        """{skill: 1 or 0} in the table of a class"""
        rows = hakbox.Table(files[f"{table}.2da"])
        return {int(row[1]): row[2] for row in rows.rows}

    def skills_table(self, made, name):
        """That of the class with this label"""
        rows = hakbox.Table(made.files.get("classes.2da") or self.files["classes.2da"])
        return next(str(row[rows.column("SkillsTable")]).lower() for row in rows.rows if row[0] == name)


class Made(Skills):
    def test_a_skill_has_its_row_its_words_and_its_picture(self):
        made = self.one("a skill called Herbalism that everybody can learn, based on wisdom, needs training")
        cells = self.cells(made, "skills", 28)
        self.assertEqual({key: cells[key] for key in ("Label", "Untrained", "KeyAbility", "ArmorCheckPenalty", "AllClassesCanUse", "Constant", "HostileSkill", "HideFromLevelUp", "Category")},
                         {"Label": "Herbalism", "Untrained": "0", "KeyAbility": "WIS", "ArmorCheckPenalty": "0", "AllClassesCanUse": "1", "Constant": "SKILL_HERBALISM", "HostileSkill": "0", "HideFromLevelUp": "0", "Category": None})
        self.assertIn(f"{cells['Icon']}.tga", made.files)
        self.assertLessEqual(len(cells["Icon"]), 16)
        said = "\n".join(map(str, self.talk.texts))
        self.assertIn("Herbalism", said)
        self.assertIn("Ability: Wisdom.\nRequires Training: Yes.\nClasses: All.\n\n", said)
        self.assertEqual(self.learns(made.files), {0: "0", 2: "1", 28: "1"})
        self.assertFalse([file for file in made.files if file.startswith("sp")], "It was a spell")
        self.assertEqual((made.made[0].kind, made.made[0].row, [*made.scripts]), ("skill", 28, ["skill_check", "skill_use"]))  # what asks for it comes along
        for code in made.scripts.values():
            self.assertEqual([code.count(a) - code.count(b) for a, b in ("()", "{}")], [0, 0])

    def test_who_may_learn_it_gets_a_line_and_nobody_else(self):
        """As the game does it: a skill that only some can learn stands in no table of the others, and AllClassesCanUse is 0"""
        made = self.one("a skill called Herbalism that wizards and druids can learn, based on wisdom")
        self.assertEqual(self.cells(made, "skills", 28)["AllClassesCanUse"], "0")
        wizard, druid, fighter = (self.skills_table(made, name) for name in ("Wizard", "Druid", "Fighter"))
        self.assertEqual((fighter, wizard == druid, wizard != fighter), ("cls_skill_all", True, True))  # in this small game all share one table, so those who learn it get one of their own
        self.assertEqual(self.learns(made.files, wizard), {0: "0", 2: "1", 28: "1"})
        self.assertNotIn("cls_skill_all.2da", made.files)

    def test_for_others_it_may_cost_two_points(self):
        made = self.one("Sailing: a skill for bards, everybody else pays double, armor hinders it")
        self.assertEqual((self.cells(made, "skills", 28)["AllClassesCanUse"], self.cells(made, "skills", 28)["ArmorCheckPenalty"]), ("1", "1"))
        self.assertEqual((self.learns(made.files)[28], self.learns(made.files, self.skills_table(made, "Bard"))[28]), ("0", "1"))

    def test_what_nobody_said_is_told(self):
        text = self.one("a new skill Sailing").made[0].told
        self.assertRegex(text, "Nobody said which ability it goes by, so it is wisdom")
        self.assertRegex(text, "Nobody said who can learn it, so all classes can")
        self.assertRegex(self.one("a skill called Etiquette for clerics, based on charisma, heals 1d6").made[0].told, "Not used: heals, 1d6")
        with self.assertRaisesRegex(ValueError, "how shall the skill be called"):
            self.one("a skill")

    def test_said_again_it_is_the_same_row(self):
        first = self.one("a skill called Herbalism that everybody can learn, based on wisdom")
        self.kept(first)
        again = self.one("a skill called Herbalism, for clerics only, based on intelligence")
        self.assertEqual((again.made[0].row, len(hakbox.Table(again.files["skills.2da"]).rows), self.cells(again, "skills", 28)["KeyAbility"]), (28, 29, "INT"))
        self.assertNotIn(28, self.learns(again.files))
        self.assertEqual(self.learns(again.files, self.skills_table(again, "Cleric"))[28], "1")
        self.assertIn("Changed the skill Herbalism", again.made[0].told)

    def test_one_that_is_there_is_left_alone(self):
        with self.assertRaisesRegex(ValueError, "The game has a skill Lore already.*Nothing was made"):
            self.one("a skill called Lore, based on wisdom")
        rows = hakbox.Table(self.files["skills.2da"])
        rows.rows.append(["Sailing", str(0x1000000 + 300), None, "isk_theirs"] + [None] * 9)
        self.files["skills.2da"] = rows.data()
        with self.assertRaisesRegex(ValueError, "One of the module's haks has a skill Sailing already .row 28"):
            self.one("a skill called Sailing, based on wisdom")
        made = self.one("a skill called Cooking, based on wisdom")
        self.assertEqual((made.made[0].row, self.cells(made, "skills", 28)["Icon"]), (29, "isk_theirs"))  # theirs stays where it was

    def test_what_points_to_nothing_is_found(self):
        made = self.one("a skill called Herbalism that everybody can learn")
        files = self.files | made.files
        tables = lambda name: hakbox.Table(files[f"{name}.2da"])
        with mock.patch.object(palette, "text_of", lambda n: "words"):
            self.assertEqual(ownskills.check(28, tables, files.get), [])
            self.assertEqual(ownskills.check(28, tables, {name: data for name, data in files.items() if not name.endswith(".tga")}.get), ["there is no picture isk_o_herbalism"])


    def test_the_answer_says_who_pays_two_points(self):
        for said, who, wizard, fighter in (("for everybody, two points for wizards", "All, for one point a rank. Two points: Wizard", "0", "1"), ("for wizards, two points for all others", "All, for two points a rank. One point: Wizard", "1", "0"),
                                           ("for wizards", "Wizard", "1", None), ("for all but wizards", "All but Wizard", None, "1"), ("one point for wizards, two for fighters", "Fighter and Wizard. Two points a rank: Fighter", "1", "0"),
                                           ("cross-class for everybody", "All, for two points a rank", "0", "0")):
            with self.subTest(said):
                made = self.one(f"a skill called Sailing, {said}, based on wisdom")
                self.assertIn(f"Classes: {who}.\n", made.made[0].told)
                self.assertEqual([self.learns(self.files | made.files, self.skills_table(made, name)).get(28) for name in ("Wizard", "Fighter")], [wizard, fighter])


class Used(Skills):
    """What a skill is good for, in the same call and in the next"""
    def test_a_feat_of_the_same_call_needs_it_and_makes_it_better(self):
        made = self.one("a skill called Herbalism that everybody can learn, based on wisdom\nSkilled Herbalist: a feat, +3 to Herbalism, needs 4 ranks in Herbalism")
        feat = self.cells(made, "feat", 1116)
        self.assertEqual((feat["REQSKILL"], feat["ReqSkillMinRanks"]), ("28", "4"))
        self.assertIn("Give(1116, EffectSkillIncrease(28, 3));  // Skilled Herbalist", made.scripts["rule_passive"])
        self.assertIn("Herbalism", made.made[1].told)

    def test_a_class_of_the_same_call_learns_it(self):
        made = self.one("a skill called Herbalism that druids can learn, based on wisdom\na bog witch: a class like a wizard, skills: Herbalism and Lore")
        self.assertEqual(self.learns(made.files, self.skills_table(made, "Bog_Witch"))[28], "1")

    def test_a_skill_of_somebody_elses_hak_is_known_by_its_name(self):
        rows = hakbox.Table(self.files["skills.2da"])
        rows.rows.append(["Theirs_1", str(0x1000000 + 300), None, "isk_theirs"] + [None] * 9)
        self.files["skills.2da"] = rows.data()
        made = self.one("Old Salt: a feat, +2 to sailing, needs 3 ranks in Sailing")
        self.assertEqual(self.cells(made, "feat", 1116)["REQSKILL"], "28")
        self.assertIn("EffectSkillIncrease(28, 2)", made.scripts["rule_passive"])

    def test_nothing_of_a_call_stays_known_if_it_was_only_understood(self):
        import terrain
        before = terrain.over
        self.one("a skill called Herbalism that everybody can learn")
        self.assertIs(terrain.over, before)


class Ranks(Skills):
    """Somebody who has ranks in a skill, from the sentence about them"""
    def test_what_is_heard(self):
        for line, rest, some in (("a druid with 8 ranks in Lore", "a druid", ((0, 8, "Lore"),)), ("an old smith with 8 ranks in Craft 5 and 4 in lore, in a brown apron", "an old smith, in a brown apron", ((5, 8, "Craft 5"), (0, 4, "lore"))),
                                 ("a thief skilled in Hide", "a thief", ((1, 0, "Hide"),)), ("a thief trained in Hide and Lore who steals", "a thief who steals", ((1, 0, "Hide"), (0, 0, "Lore"))),
                                 ("Lore: 5 ranks, a sage", ", a sage", ((0, 5, "Lore"),)), ("a guard of the lower ranks", "a guard of the lower ranks", None), ("a man who knows much lore", "a man who knows much lore", None)):
            with self.subTest(line):
                self.assertEqual(ownskills.heard(line, ()), (rest, some))

    def test_they_have_them(self):
        fields = {"ClassList": [{"ClassLevel": 2}, {"ClassLevel": 3}], "SkillList": [{"Rank": 1}] * 3}
        said = ownskills.give(fields, ((0, 0, "Lore"), (5, 12, "Craft 5")), {}, (), "Fenna")
        self.assertEqual([int(one["Rank"]) for one in fields["SkillList"]], [8, 1, 1, 0, 0, 12] + [0] * 22)  # an entry for each row, also behind those that were there
        self.assertEqual(said, ["Fenna has 8 ranks in Lore and 12 ranks in Craft 5. A player of level 5 could have 8 at most: Craft 5 12 is more."])
        self.assertEqual((ownskills.give({}, None, {}, (), "x"), ownskills.told(None), ownskills.told(((0, 0, "Lore"),))), ([], "", "will have ranks in Lore"))


class Words(unittest.TestCase):
    def setUp(self):
        self.skills = Skills("setUp")
        self.skills.setUp()
        self.addCleanup(self.skills.doCleanups)
        self.rules = levels.Rules(())

    def test_sentences(self):
        for text, title, key, classes, others, more in (
                ("a skill called Herbalism that wizards and druids can learn, based on wisdom", "Herbalism", "WIS", ["Wizard", "Druid"], None, {}),
                ("new skill: Cooking, for everybody", "Cooking", "INT", "all", "1", {"said": False, "nobody": False}),
                ("skill Climb: based on strength, needs training, heavy armor hinders it", "Climb", "STR", "all", "1", {"untrained": False, "armor": True, "nobody": True}),
                ("make me a druid skill called Brewing", "Brewing", "INT", ["Druid"], None, {}),
                ("a skill called rune reading for wizards and bards, intelligence based, only with training", "Rune Reading", "INT", ["Wizard", "Bard"], None, {"untrained": False}),
                ("Herbalism, a wisdom skill for druids", "Herbalism", "WIS", ["Druid"], None, {}),
                ("Cooking: a skill for everybody, two points for wizards", "Cooking", "INT", ["Fighter", "Cleric", "Druid", "Bard"], "1", {"dear": ["Wizard"]}),
                ("a skill called Cooking that everybody can learn, but it costs wizards two points", "Cooking", "INT", ["Fighter", "Cleric", "Druid", "Bard"], "1", {"dear": ["Wizard"]}),
                ("a skill called Runes, one point for wizards, two for fighters", "Runes", "INT", ["Wizard"], None, {"dear": ["Fighter"]}),
                ("a skill called Smithing: it shows how well somebody works iron, fighters learn it for one point, all others for two", "Smithing", "INT", ["Fighter"], "0", {"for": "shows how well somebody works iron"})):
            with self.subTest(text):
                called, rest = ownskills.called(text)
                one = ownskills.understood(rest, called, self.rules)
                names = [self.rules.name(n) for n in one["classes"]]
                one["dear"] = [self.rules.name(n) for n in one["dear"]]
                self.assertEqual((called, one["key"], names if len(names) < 5 else "all", one["others"]), (title, key, classes, others))
                self.assertEqual({key: one[key] for key in more}, more)
                self.assertEqual(one["unused"], [])


if __name__ == "__main__":
    unittest.main()
