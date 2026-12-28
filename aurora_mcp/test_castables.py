"""Tests of what somebody has prepared or knows by heart, castables.py, with a made-up game: a wizard, a bard who knows few, and a fighter. The windows ask for it in test_panels.py, a hand in test_by_hand.py"""
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
from nwn import gff  # noqa: E402
from nwn.types import FileMagic  # noqa: E402

import castables  # noqa: E402
import jobs  # noqa: E402
import paper  # noqa: E402
import reckoning  # noqa: E402
import test_reckoning  # noqa: E402
import test_smallgame  # noqa: E402
from module_check import load_gff, packed  # noqa: E402
from test_sheets import wider  # noqa: E402
from test_smallgame import table  # noqa: E402

NAMES = {3101: "Spark", 3102: "Dart", 3103: "Shield", 3104: "Flame", 3105: "Storm, Great", 3106: "Heal", 3107: "Fighter", 3108: "Wizard", 3109: "Bard", 3110: "Priest", 3111: "Stronger Spell", 3112: "Quicker Spell"}
SPELLS = table("Label Name Wiz_Sorc Bard Cleric MetaMagic", "Spark 3101 0 0 **** 0x01", "Dart 3102 1 1 **** 0x09", "Shield 3103 1 **** **** 0x02", "Flame 3104 2 **** **** 0x01", "Storm 3105 3 **** **** 0x00", "Heal 3106 **** 1 1 0x01", "Gone **** 1 **** **** 0x00")
CLASSES = table("Label Name HitDie AttackBonusTable FeatsTable SavingThrowTable SkillsTable SkillPointBase SpellGainTable SpellKnownTable PlayerClass MemorizesSpells SpellTableColumn SpellcastingAbil Package Arcane MaxLevel",
                "Fighter 3107 10 a1 cls_feat saves cls_skill 2 **** **** 1 0 **** **** 0 0 0", "Wizard 3108 4 a2 cls_feat saves cls_skill 2 gains **** 1 1 Wiz_Sorc INT 1 1 0", "Bard 3109 6 a2 cls_feat saves cls_skill 4 sings knows 1 0 Bard CHA 2 1 0",
                "Priest 3110 8 a2 cls_feat saves cls_skill 2 gains **** 1 1 Cleric WIS 1 0 0")
RULES = {"classes": CLASSES, "spells": SPELLS, "metamagic": table("Name Label LevelAdjustment FeatRequired", "1 None 0 ****", "1 Quicken 4 41", "1 Empower 2 11", "1 Extend 1 12"),
         "feat": table("LABEL FEAT CRValue", *(f"F{n} {({11: 3111, 41: 3112}.get(n, 1))} 1" for n in range(45))), "gains": table("SpellLevel0 SpellLevel1 SpellLevel2 SpellLevel3", "3 1 **** ****", "4 2 **** ****", "4 2 1 0", "4 3 2 0", "4 3 2 1")}
WORLD = test_reckoning.WORLD.with_files({f"{name}.2da": data for name, data in RULES.items()} | {"appearance.2da": wider(test_smallgame.world().files["appearance.2da"], MOVERATE="NORM")})
WORLD = WORLD._replace(texts={**WORLD.texts, **NAMES})


def with_magic(small):
    """A made-up game whose wizards prepare spells, for the windows and the browser: see test_panels.game()"""
    head, *rows = wider(small.files["classes.2da"], SpellKnownTable="****", MemorizesSpells=1, SpellTableColumn="****").decode().split("\r\n")[2:-1]
    cells = [head.split(), *(row.split()[1:] for row in rows)]
    for row in cells[1:]:
        if row[0] == "Wizard":
            for name, value in (("SpellGainTable", "gains"), ("SpellTableColumn", "Wiz_Sorc"), ("SpellcastingAbil", "INT"), ("Arcane", "1")):
                row[cells[0].index(name)] = value
    names = {3030: "Cone of Acid", 3131: "Ray of Light", 3132: "Small Flame"}
    return small.with_files({"classes.2da": table(" ".join(cells[0]), *(" ".join(row) for row in cells[1:])), "gains.2da": table("SpellLevel0 SpellLevel1 SpellLevel2 SpellLevel3", *(f"{2 + (n > 2)} {1 + (n > 2)} {'1' if n > 2 else '****'} ****" for n in range(40))),
                             "spells.2da": table("Label Name Wiz_Sorc MetaMagic", "Cone_of_Acid 3030 5 0x01", "Ray 3131 0 0x01", "Flame 3132 1 0x01"), "metamagic.2da": table("Name Label LevelAdjustment FeatRequired", "1 None 0 ****", "1 Empower 2 2")})._replace(texts={**small.texts, **names})


def somebody(*classes, **more):
    """classes: (which one, its level, {level of a spell: the rows of those that are there})"""
    lists = lambda n, has: {f"{'Known' if n == 2 else 'Memorized'}List{high}": gff.List([gff.Struct(3, Spell=gff.Word(spell), SpellMetaMagic=gff.Byte(0), SpellFlags=gff.Byte(1)) for spell in those]) for high, those in has.items()}
    return test_reckoning.somebody(**{"Int": gff.Byte(13), "Cha": gff.Byte(13), **more, "ClassList": gff.List([gff.Struct(2, Class=gff.Int(n), ClassLevel=gff.Short(level), **lists(n, has)) for n, level, has in classes])})


class Cast(unittest.TestCase):
    def setUp(self):
        self.enterContext(paper.opened(WORLD))
        self.book = reckoning.Book()
        self.mage = somebody((1, 4, {0: [0, 0, 0, 0], 1: [1, 1, 2, 2], 2: [3, 3]}))  # four of the lowest, three and one more for a clever head, two

    def has(self, one):
        return {name: many for name, _, many in castables.now(one, self.book)}

    def put(self, wish, one=None):
        return castables.put(self.mage if one is None else one, wish, self.book)

    def refused(self, wish, why, one=None):
        """And nothing of it is there afterwards, not even what would have been possible"""
        one = self.mage if one is None else one
        before = packed(one, FileMagic(b"UTC "))
        with self.assertRaisesRegex(ValueError, why) as got:
            self.put(wish, one)
        self.assertTrue(str(got.exception).endswith("Nothing was changed."), got.exception)
        self.assertEqual(packed(one, FileMagic(b"UTC ")), before)

    def test_what_is_there_and_how_many_places_there_are(self):
        self.assertEqual(castables.now(self.mage, self.book)[1:3], [["Dart", "Dart, level 1, 2 a day", 2], ["Shield", "Shield, level 1, 2 a day", 2]])
        self.assertEqual(castables.places(self.mage, self.book), ["Wizard, level 4, prepares for a day: 4 of 4 of level 0, 4 of 4 of level 1, 2 of 2 of level 2"])
        self.assertEqual((castables.now(somebody((0, 5, {})), self.book), castables.places(somebody((0, 5, {})), self.book)), ([], []))

    def test_a_new_one_takes_the_place_of_another_and_the_answer_says_of_which(self):
        self.assertEqual(self.put("Dart 3"), ["All places of level 1 were taken, so Shield (once) went for it"])
        self.assertEqual(self.has(self.mage), {"Spark": 4, "Dart": 3, "Shield": 1, "Flame": 2})
        self.assertEqual(self.put("no Dart"), [])
        self.assertEqual(self.put("Shield 2"), [])  # now there is room
        self.assertEqual(self.has(self.mage), {"Spark": 4, "Shield": 2, "Flame": 2})

    def test_only_these_and_none_at_all(self):
        self.put("only Dart twice a day, Flame")
        self.assertEqual(self.has(self.mage), {"Dart": 2, "Flame": 1})
        self.put("none")
        self.assertEqual(self.has(self.mage), {})

    def test_what_cannot_be_is_refused_with_the_reason_and_a_way(self):
        self.refused("Dart 5", r"Wizard of level 4: there are 4 places for spells of level 1, and that would be 5.*\"Special Abilities\": \"Dart 2\"")
        self.refused("Dart 1, Storm, Great", "Storm, Great takes a place of level 3, and a Wizard of level 4 has places up to level 2")
        self.refused("Dart 1, Heal", "Heal is no spell for a Wizard")
        self.refused("Dart 1, Flam", r"No spell is called 'Flam'\. Similar: Flame")
        self.refused("Heal", r"None of their classes casts anything \(Fighter 5\)", somebody((0, 5, {})))
        self.refused("Dart as Bard", "They have no levels as Bard, only as Wizard")
        self.assertEqual(self.put("no Storm, Great"), ["Storm, Great wasn't there"])  # as it was wished already

    def test_a_metamagic_takes_a_higher_place_and_brings_its_feat(self):
        self.assertEqual(self.put("Empowered Spark"), ["All places of level 2 were taken, so Flame (once) went for it", "It needs the feat Stronger Spell, which they have now"])
        self.assertEqual((self.has(self.mage), [int(one["Feat"]) for one in self.mage["FeatList"]]), ({"Spark": 4, "Dart": 2, "Shield": 2, "Empowered Spark": 1, "Flame": 1}, [11]))
        self.assertEqual([int(one["SpellMetaMagic"]) for one in self.mage["ClassList"][0]["MemorizedList2"]], [0, 1])
        self.put("no Empowered Spark")
        self.assertEqual(self.has(self.mage)["Spark"], 4)
        self.refused("Extended Dart", "There is no Extended Dart: the game doesn't let that spell be extended")
        self.refused("Quickened Dart", "Quickened Dart takes a place of level 5")
        self.refused("Silent Dart", "The game has no metamagic 'Silent'")

    def test_who_knows_them_by_heart_knows_each_once(self):
        bard = somebody((2, 3, {0: [0], 1: [1]}))
        self.assertEqual(castables.now(bard, self.book), [["Spark", "Spark, level 0", 1], ["Dart", "Dart, level 1", 1]])
        self.assertEqual(self.put("Heal 3", bard)[0], "All places of level 1 were taken, so Dart went for it")
        self.assertEqual(self.has(bard), {"Spark": 1, "Heal": 1})
        self.refused("Empowered Heal", "A Bard prepares nothing, and makes a spell stronger while casting it: the feat Stronger Spell is all it takes", bard)

    def test_two_classes_that_cast(self):
        both = somebody((1, 1, {0: [0]}), (2, 3, {1: [1]}))
        self.assertEqual([row[0] for row in castables.now(both, self.book)], ["Spark as Wizard", "Dart as Bard"])
        self.put("Heal, Dart as Wizard, no Dart as Bard", both)  # the first class has no such spell
        self.assertEqual([row[0] for row in castables.now(both, self.book)], ["Spark as Wizard", "Dart as Wizard", "Heal as Bard"])

    def test_the_list_to_choose_from_has_what_they_can_cast_and_the_stronger_ones_last(self):
        asked = castables.print_of(self.mage, self.book)
        self.assertEqual((asked, castables.offered(self.book, asked)), ("1-2", [["Spark", "Spark", "level 0"], ["Dart", "Dart", "level 1"], ["Shield", "Shield", "level 1"], ["Flame", "Flame", "level 2"],
                                                                                ["Empowered Spark", "Empowered Spark", "level 2"], ["Extended Shield", "Extended Shield", "level 2"]]))
        self.assertEqual(castables.offered(self.book, ""), [])
        for value, *_ in castables.offered(self.book, asked):  # whatever is offered can be had
            self.put(f"only {value}")
            self.assertEqual(self.has(self.mage), {value: 1})

    def test_a_head_that_is_too_slow_for_it_is_told(self):
        slow = somebody((1, 4, {}), Int=gff.Byte(11))
        self.assertEqual(self.put("Flame", slow), ['LOOK: a Wizard needs Intelligence 12 for spells of level 2, and this one has 11. {"Intelligence": 12} is enough'])
        self.assertEqual(self.put("Dart", slow), [])

    def test_with_the_window_of_the_toolset_it_goes_into_the_file_afterwards_and_is_refused_before(self):
        """Its table shows one class and one level at a time, and nobody has to click through that. With new levels it is the new ones that count"""
        work = jobs.Jobs(types.SimpleNamespace(windows=True, desktop=None), None, None)
        with mock.patch.multiple(work, files=lambda: {}, haks=lambda: []):
            self.assertEqual(work.spelled({"Tag": "X", "spells": "Dart 3"}, self.mage, None), ({"Tag": "X"}, {"spells": "Dart 3"}))
            self.assertEqual(self.has(self.mage)["Dart"], 2)  # only tried
            self.assertEqual(work.spelled({"Tag": "X"}, self.mage, None), ({"Tag": "X"}, None))
            climb = types.SimpleNamespace(levels=[("Wizard", 1, 5)], fresh=False, scores={}, alignment=None, skills={}, feats=[])
            self.assertEqual(work.spelled({"Spells": "Storm, Great"}, self.mage, climb), ({}, {"Spells": "Storm, Great"}))
            with self.assertRaisesRegex(ValueError, "has places up to level 2"):
                work.spelled({"Spells": "Storm, Great"}, self.mage, None)
            before = float(self.mage.get("ChallengeRating", 0))
            self.assertEqual((work.cast(self.mage, {"Spells": "Dart 3"}), self.has(self.mage)["Dart"]), ("Spells = Dart 3", 3))
            self.assertEqual(work.notes, ["All places of level 1 were taken, so Shield (once) went for it"])
            self.assertNotEqual(float(self.mage["ChallengeRating"]), before)
        paper_one = jobs.Jobs(types.SimpleNamespace(windows=False, desktop=None), None, None)  # who writes files does it in one go
        self.assertEqual(paper_one.spelled({"Spells": "Dart 3"}, self.mage, None), ({"Spells": "Dart 3"}, None))


if __name__ == "__main__":
    unittest.main()
