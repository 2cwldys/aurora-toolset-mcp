"""Tests of the recipes themselves, small files of text: each is whole, each of its sentences means it, and somebody can add one without a line of code. The tables are made up; with the installed game its own are tried, too"""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import test_harness as base  # noqa: E402, F401  the first import: it sets up what the others need
import amounts  # noqa: E402
import modelbox  # noqa: E402
import recipecards  # noqa: E402
import rowwork  # noqa: E402
import thingnames  # noqa: E402
import tweaks  # noqa: E402
from hakbox import Table  # noqa: E402
from owntables import Tables  # noqa: E402
from test_smallgame import table  # noqa: E402

GAME = bool(modelbox.game())
LAMPS = {"lamps.2da": table("Label Glow Price", "lantern 5 10", "torch 2 1", "candle 1 1")}
RECIPE = """# How bright a lamp is
example: lanterns are twice as bright | a candle glows with 3
say: bright*, glow*
of: lamp
table: lamps
takes: number 1 to 20
set: Glow = n
told: brightness {n}
sure: only read
sources: a made-up table

## Know
- Moths come.

## See
Light one.
"""


def on(files, sentence, kinds=None):
    """What a sentence does to these tables: [(row, column, before, after)]"""
    with mock.patch.object(Tables, "before", lambda self, name: files.get(name if name.endswith(".2da") else f"{name}.2da", b"")), mock.patch.object(thingnames, "kinds", lambda stamp=0: kinds or thingnames.kinds.__wrapped__()):
        tables = Tables("no_such_hak", ())
        names = thingnames.Names(tables.data)
        work = rowwork.Work(tables, names)
        return [(cell.row, cell.column, cell.before, cell.after) for wish in tweaks.Reader(names).settled(sentence) for cell in work.carry_out(wish).cells]


class Cards(unittest.TestCase):
    def test_every_recipe_is_whole(self):
        cards = recipecards.all_cards()
        self.assertEqual(recipecards.BROKEN, {})
        self.assertGreater(len(cards), 60)
        for card in cards:
            with self.subTest(card=f"{card.file}: {card.title}"):
                self.assertEqual(recipecards.slips(card), [])
        self.assertEqual(len({card.title for card in cards}), len(cards), "two recipes with one title")

    def test_what_is_missing_is_said(self):
        for left_out, said in (("told: brightness {n}\n", "told: how does it read"), ("say: bright*, glow*\n", "say: what do people say"), ("sure: only read\n", "sure: one of"), ("## See\nLight one.\n", "## See"), ("takes: number 1 to 20", "bounds")):
            with self.subTest(left_out=left_out):
                self.assertIn(said, " ".join(recipecards.slips(recipecards.read(RECIPE.replace(left_out, "takes: number" if "takes" in left_out else ""))[0])))
        self.assertIn("belongs into ## Then", " ".join(recipecards.slips(recipecards.read(RECIPE.replace("## Know\n", '## Know\n- Another one: make_thing(what="a lamp").\n'))[0])))
        self.assertIn("unknown field 'colour'", recipecards.slips(recipecards.read(RECIPE.replace("sources:", "colour: red\nsources:"))[0]))

    def test_somebody_adds_one_with_a_few_lines_of_text(self):
        """As recipebook/README.md tells: the table, the words and the cell, and it works"""
        lamp = thingnames.Kind("lamp", "lamps", "Label", (), False, ((("light",), "lantern"),))
        cards = tuple(recipecards.read(RECIPE, "lamps"))
        with mock.patch.object(recipecards, "all_cards", lambda: cards):
            kinds = {"lamp": lamp}
            self.assertEqual(on(LAMPS, "lanterns are twice as bright", kinds), [(0, "Glow", "5", "10")])
            self.assertEqual(on(LAMPS, "a candle glows with 3", kinds), [(2, "Glow", "1", "3")])
            self.assertEqual(on(LAMPS, "the light glows with 7", kinds), [(0, "Glow", "5", "7")])
            with self.assertRaisesRegex(ValueError, "Nothing was changed"):
                on(LAMPS, "a candle glows with 900", kinds)

    def test_the_form_of_a_recipe_is_told_whole(self):
        """Every line that a recipe can have stands in recipebook/README.md, or nobody finds it"""
        told = (recipecards.BOOK / "README.md").read_text("utf-8")
        used = {name for card in recipecards.all_cards() for name in card.fields}
        self.assertEqual([name for name in sorted(used) if f"`{name}`" not in told], [])
        self.assertEqual([one for one in recipecards.SURE if one not in told], [])

    @unittest.skipUnless(GAME, "needs the tables of the installed game")
    def test_each_example_means_its_own_recipe(self):
        tables = Tables("no_such_hak", ())
        names = thingnames.Names(tables.data)
        reader = tweaks.Reader(names)
        for card in recipecards.all_cards():
            for sentence in card.field("example").split(" | "):
                with self.subTest(card=card.title, sentence=sentence):
                    wishes = reader.settled(sentence)
                    self.assertEqual([(wish.card.title if wish.card else None, wish.lacks, wish.lost) for wish in wishes if not wish.card or wish.card.title != card.title or wish.lacks or wish.lost], [])
                    if not card.answers:
                        for wish in wishes:  # and it can be done, each in a game as it is
                            fresh = Tables("no_such_hak", ())
                            self.assertTrue(rowwork.Work(fresh, names).carry_out(wish).lines)


class Words(unittest.TestCase):
    def test_how_much_is_meant(self):
        for said, how, n in (("to 500", "set", 500), ("costs 10 gold", "set", 10), ("weigh nothing", "nothing", None), ("twice as much", "times", 2), ("half as long", "times", 0.5), ("30% less", "times", 0.7), ("by 25 percent more", "times", 1.25),
                             ("two more", "plus", 2), ("+2", "plus", 2), ("3 fewer", "plus", -3), ("a d10", "dice", (1, 10)), ("2d8", "dice", (2, 8)), ("to -5", "set", -5), ("a little faster", "step", 0.5), ("thirty thousand", "set", 30000)):
            with self.subTest(said=said):
                hits = [one for one in amounts.amounts(said) if one.how != "step" or how == "step"]
                self.assertTrue(hits, said)
                self.assertEqual((hits[0].how, tuple(hits[0].n) if isinstance(hits[0].n, (list, tuple)) else hits[0].n and round(hits[0].n, 3)), (how, n))

    def test_what_it_was_before_is_no_wish(self):
        """"a d6 instead of a d4" wants a d6, and "from 99 to 500" wants 500"""
        self.assertEqual([one.n for one in amounts.amounts("stack to 500 instead of 99")], [500])
        self.assertEqual([one.n for one in amounts.amounts("raise it from 99 to 500")], [500])

    def test_one_name_however_it_is_written(self):
        self.assertEqual({thingnames.key(one) for one in ("Long Swords", "long-sword", "longsword", "Longswords")}, {"longsword"})
        self.assertEqual(thingnames.plain("Goblin_Chief_A"), "Goblin Chief A")

    def test_people_write_as_they_like(self):
        for said, simple in (("I'd like potions to weigh nothing", "potions to weigh nothing"), ("Can't be used", "can not be used"), ("4 skillpoints per lvl", "4 skill points per level"), ("half of the XP in my module", "half of the experience")):
            with self.subTest(said=said):
                self.assertEqual(re.sub(r"\s+", " ", tweaks.simple(said)).strip(), simple)


class Rows(unittest.TestCase):
    def test_a_number_is_written_as_the_table_has_it(self):
        self.assertEqual((rowwork.written(5, "3.0f"), rowwork.written(1.5, "2.00"), rowwork.written(500, "99")), ("5.0f", "1.5", "500"))

    def test_no_row_goes_and_none_changes_its_number(self):
        with mock.patch.object(recipecards, "all_cards", lambda: tuple(recipecards.read(RECIPE, "lamps"))), mock.patch.object(Tables, "before", lambda self, name: LAMPS.get(f"{name.removesuffix('.2da')}.2da", b"")), \
                mock.patch.object(thingnames, "kinds", lambda stamp=0: {"lamp": thingnames.Kind("lamp", "lamps", "Label", (), False, ())}):
            tables = Tables("no_such_hak", ())
            names = thingnames.Names(tables.data)
            for wish in tweaks.Reader(names).settled("lanterns are twice as bright"):
                rowwork.Work(tables, names).carry_out(wish)
            (file, data), before = [*tables.changed().items()][0], Table(LAMPS["lamps.2da"])
        now = Table(data)
        self.assertEqual((file, now.columns, len(now.rows), now.notes), ("lamps.2da", before.columns, len(before.rows), []))
        self.assertEqual([(n, a, b) for n, (a, b) in enumerate(zip(before.rows, now.rows)) if a != b], [(0, ["lantern", "5", "10"], ["lantern", "10", "10"])])


if __name__ == "__main__":
    unittest.main()
