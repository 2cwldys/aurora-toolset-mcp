"""Tests of two versions that become one: it comes out the same whoever does it, only what both changed is a question, and nothing comes twice or gets lost. Without the game"""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff

import dialogs
import merging
from module_check import load_gff, packed


def thing(tag, x, y, **more):
    return gff.Struct(4, Tag=gff.CExoString(tag), TemplateResRef=gff.ResRef(tag.lower()), X=gff.Float(x), Y=gff.Float(y), Z=gff.Float(0), **more)


def area(*things):
    return packed(gff.Struct(0xFFFFFFFF, **{"Placeable List": gff.List([*things])}), b"GIT ")


def there(data):
    return [(str(one["Tag"]), float(one["X"]), int(one.get("Locked", 0)), int(one.get("HP", 0))) for one in load_gff(data)[0]["Placeable List"]]


def talk(*lines):
    return dialogs.written(dialogs.understood([*lines])[0])


def says(words, *replies):
    return {"text": words, "replies": [*replies]}


class Merging(unittest.TestCase):
    def both_ways(self, name, base, one, other, choose=None):
        out, back = merging.merged(name, base, one, other, choose), merging.merged(name, base, other, one, choose)
        if not out.clashes:
            self.assertEqual(out.data, back.data)
        self.assertEqual(len(out.clashes), len(back.clashes))
        return out

    def test_each_thing_of_an_area_on_its_own(self):
        """One locks a chest, the other moves it. One takes a thing away, the other adds two. Both made the same bed: that is one"""
        base = area(thing("chest", 1, 1, Locked=gff.Byte(0), HP=gff.Short(5)), thing("chest", 9, 9), thing("old", 3, 3))
        one = area(thing("chest", 1, 1, Locked=gff.Byte(1), HP=gff.Short(5)), thing("chest", 9, 9), thing("bed", 7, 7))
        other = area(thing("chest", 2, 1, Locked=gff.Byte(0), HP=gff.Short(8)), thing("chest", 9, 9), thing("old", 3, 3), thing("bed", 7, 7), thing("lamp", 5, 5))
        out = self.both_ways("a.git", base, one, other)
        self.assertEqual((out.clashes, sorted(there(out.data))), ([], [("bed", 7, 0, 0), ("chest", 2, 1, 8), ("chest", 9, 0, 0), ("lamp", 5, 0, 0)]))
        self.assertIn((merging.THEIRS, "new", "lamp at 5, 5"), out.news)
        self.assertIn((merging.THEIRS, "new", "lamp at 5, 5"), merging.merged("a.git", base, base, other).news)  # also when only they did something

    def test_the_comment_of_an_area_comes_together_like_all_else(self):
        """One gives it another name, the other writes down that the roof leaks. That note was lost, whoever took the other's in"""
        area_ = lambda name, note: packed(gff.Struct(0xFFFFFFFF, Tag=gff.CExoString(name), Comments=gff.CExoString(note)), b"ARE ")
        out = self.both_ways("a.are", area_("YARD", ""), area_("GARDEN", ""), area_("YARD", "The roof leaks"))
        its = load_gff(out.data)[0]
        self.assertEqual((out.clashes, str(its["Tag"]), str(its["Comments"])), ([], "GARDEN", "The roof leaks"))
        out = self.both_ways("a.are", area_("YARD", ""), area_("YARD", "The roof leaks"), area_("YARD", "The door creaks"))
        self.assertEqual([one.what for one in out.clashes], ["Comments"])

    def test_the_place_is_one_question(self):
        base, one, other = (area(thing("chest", x, y)) for x, y in ((1, 1), (2, 2), (3, 3)))
        asked = []
        out = merging.merged("a.git", base, one, other, lambda clash: asked.append(clash) or merging.THEIRS)
        self.assertEqual((len(asked), there(out.data)[0][1]), (1, 3))
        self.assertEqual((asked[0].where, asked[0].what), ("chest at 2, 2", "where it stands"))
        self.assertEqual(there(merging.merged("a.git", base, one, other).data)[0][1], 2)  # nobody decided: ours stays

    def test_a_conversation_with_new_lines_on_both_sides(self):
        """Its lines point to each other by number, and each side has numbered its new ones the same"""
        base = talk(says("Hello", says("A bed?", says("Two gold.")), says("Bye")))
        one = talk(says("Hello there", says("A bed?", says("Two gold.")), says("Bye"), says("News?", says("None."))))
        other = talk(says("Hello", says("A bed?", says("Three gold.", says("Too much!"))), says("Work?", says("Rats."))))
        out = self.both_ways("a.dlg", base, one, other)

        def tree(lines):
            return {line["text"]: tree(line["replies"]) for line in lines}
        self.assertEqual((out.clashes, tree(dialogs.lines_in(out.data))), ([], {"Hello there": {"A bed?": {"Three gold.": {"Too much!": {}}}, "News?": {"None.": {}}, "Work?": {"Rats.": {}}}}))

    def test_a_long_line_is_named_by_how_it_begins(self):
        base, one, other = (talk(says(words, says("Bye"))) for words in ("Hello", "No ship leaves before the tide. And none before I have seen its papers.", "Welcome to Gull Harbor."))
        (asked,) = merging.merged("a.dlg", base, one, other).clashes
        self.assertEqual((asked.where, merging.worded(asked.mine)), ("the line 'No ship leaves before the tide. And none before I have seen ...'", "No ship leaves before the tide. And none before I have seen its papers."))
        self.assertEqual([merging.begins(text, 12) for text in ("Hello, there", "Hello, there you", "Unbelievable!")], ["Hello, there", "Hello, there ...", "Unbelievable ..."])

    def test_a_script_line_by_line(self):
        merge = merging.Merge()
        self.assertEqual((merging.lines("a\nb\nc\nd", "a\nB\nc\nd", "a\nb\nc\nd\ne", merge).split(), merge.clashes), (["a", "B", "c", "d", "e"], []))
        merging.lines("a\nb", "a\nx", "a\ny", merge)
        self.assertEqual(merge.clashes, [merging.Clash("line 2", "text", "x", "y")])

    def test_it_doesnt_matter_who_does_it(self):
        """400 areas that two people changed at random"""
        for seed in range(400):
            rnd = random.Random(seed)
            some = lambda: thing(rnd.choice("ABC"), rnd.randint(0, 5), rnd.randint(0, 5), HP=gff.Short(rnd.randint(1, 3)), Locked=gff.Byte(0))

            def changed(things):
                out = [gff.Struct(4, **one) for one in things if rnd.random() > .15]
                for one in out:
                    one["HP"] = gff.Short(rnd.randint(1, 9)) if rnd.random() < .3 else one["HP"]
                    one["X"] = gff.Float(rnd.randint(0, 9)) if rnd.random() < .2 else one["X"]
                for _ in range(rnd.randint(0, 2)):
                    out.insert(rnd.randint(0, len(out)), some())
                return out
            base = [some() for _ in range(rnd.randint(0, 6))]
            one, other = area(*changed(base)), area(*changed(base))
            with self.subTest(seed):
                self.both_ways("a.git", area(*base), one, other)
                self.assertTrue(merging.same("a.git", merging.merged("a.git", area(*base), one, area(*base)).data, one))  # only one side did something: it is what comes of it

    def test_numbers_that_both_took(self):
        """Each thing has one number for both, each number one thing, and nothing goes. What only got its number since then keeps it"""
        for seed in range(2000):
            rnd = random.Random(seed)
            base = {n: f"b{n}" for n in range(3)}
            one, other = (dict(zip(range(8), rnd.sample([*base.values(), *"pqrstuvw"], rnd.randint(0, 8)))) for _ in "ab")
            moves = []
            for mine, theirs in ((one, other), (other, one)):
                last = [max({-1, *base, *one, *other})]
                moves.append(merging.apart({thing: n for n, thing in base.items()}, mine, theirs, lambda _: (last.append(last[-1] + 1), last[-1])[1]))
            to = moves[0]
            self.assertEqual(to, moves[1], seed)  # whoever asks
            self.assertEqual(({*to}, len({*to.values()})), ({*one.values(), *other.values()}, len(to)), seed)
            for n, thing in one.items():
                if other.get(n) == thing:
                    self.assertEqual(to[thing], n, seed)
                elif thing not in other.values() and n not in other:
                    self.assertIn(to[thing], (n, *range(8, 99)), seed)


if __name__ == "__main__":
    unittest.main()
