"""Tests of the names and stories of the library "rarities": each story fits each thing that it may be about, no text denies itself, no name is one that people know, and what a module had already comes last."""
import random
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops", "rarities"))]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import aurora_mcp  # noqa: E402, F401
import finds  # noqa: E402
import legends  # noqa: E402
import shelf  # noqa: E402

if not shelf.SHELF:
    shelf.load()
# Each kind of thing that a find can be, as finds.py calls it: its word, whether it is many, what it is made of, how its names end
THINGS = {tuple(finds.kind_of(label, lies)) for label, lies in [
    *((label, "") for label in "longsword dagger battleaxe kama flail warhammer mace club crossbow longbow sling spear halberd scythe trident quarterstaff whip shield helmet armor amulet ring belt boots gloves bracer cloak".split()),
    ("armor", "Armor > Light"), ("armor", "Armor > Clothing")]}
# "These boots was", "they rings", "it hang": what fit() gets wrong if a sentence says it without a brace
OF_MANY = re.compile(r"\b(?:they|these \w+) (?:was|is|has|does)\b|\bthey (?!always\b|across\b)\w+[^\Ws]s\b|, and was (?:there|home)\b|\bIt (?:had belonged|was found|has been)\b|(?:[.,:;]|\b(?:and|that|when|until|while)) them (?:is|was|has|are|were)\b|\bitself\b", re.I)
OF_ONE = re.compile(r"\b(?<!as if )it (?:are|were|have|do|ring|smell|make|look|want|hum|lie)\b|\bthemselves\b|\bthis \w+ (?:are|were|have)\b", re.I)
# What no reader would believe of one thing. By words, not by the marks of legends.py: a mark that was forgotten shows here
DENIED = [(re.compile(one, re.I), re.compile(other, re.I)) for one, other in (
    (r"warm|hiss", r"colder than|rime|turns to mist|keeps fresh|hot summer|always damp"), (r"far too light|can swim|could swim", r"heavier than"), (r"\brings? far|\bticks?\b|make a sound|makes a sound|\bhums?\b|creaks? slightly", r"no sound at all"),
    (r"stamped|notch|dents|filed|taken off|worn quite smooth|mended|turned it into", r"nothing leaves a scratch|ever made a hole"), (r"at the first try", r"slips off|searched the house"), (r"river", r"taste"), (r"so many lies", r"tells a lie"), (r"eleven times lost", r"nine times"))]
HANGS, HAS_SEAMS = re.compile(r"\b(?:stamped|engraved|filed|notch|scratched into|dents|polish|hammer)\b", re.I), re.compile(r"\b(?:seams?|sewn|sewed|stitch(?:es)?|mended)\b", re.I)


def told(tale, thing, theme="frost", seed=0, **more):
    teller = legends.Teller(random.Random(f"{tale.key} {thing} {theme} {seed}"))
    teller.tale = lambda _: tale
    return teller.tell(*thing, theme, **more)


class Stories(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.facts = {thing: legends.facts_of(thing[0], *thing[2:]) for thing in THINGS}
        cls.pairs = [(tale, thing) for tale in legends.TALES for thing in sorted(THINGS) if legends.fits(tale.of, cls.facts[thing])]
        cls.texts = []  # (thing, all that is said of it): each theme has two or three sentences for either place, so four turns show nearly all
        for tale, thing in cls.pairs:
            for theme in legends.ROOTS:
                for seed in range(4):
                    one = told(tale, thing, theme, seed, lies="the Old Crypt")
                    cls.texts.append((thing, f"{one.seen} {one.told}"))

    def none_has(self, wrong, texts):
        self.assertEqual([(thing[0], hit[0], text) for thing, text in texts if (hit := wrong.search(text))][:3], [])

    def test_every_thing_has_enough_stories_and_every_story_a_thing(self):
        for thing in THINGS:
            those = [tale for tale, one in self.pairs if one == thing]
            self.assertGreaterEqual(len(those), 12, thing)
            self.assertGreaterEqual(min(len(legends.that_fit(tale.names, self.facts[thing])) for tale in those), 3, thing)
        self.assertEqual({tale.key for tale, _ in self.pairs}, {tale.key for tale in legends.TALES})

    def test_each_sentence_is_right_for_one_thing_and_for_several(self):
        self.none_has(re.compile(r"[{}|]|  |\.\.|\n$|(?<!last seen near the Old Crypt\.)\Z"), self.texts)
        self.none_has(OF_MANY, [(thing, text) for thing, text in self.texts if thing[1]])
        self.none_has(OF_ONE, [(thing, text) for thing, text in self.texts if not thing[1]])

    def test_no_text_denies_itself(self):
        for one, other in DENIED:
            self.none_has(other, [(thing, text) for thing, text in self.texts if one.search(text)])

    def test_nothing_sewn_is_stamped_and_nothing_hard_has_seams(self):
        self.none_has(HANGS, [(thing, text) for thing, text in self.texts if legends.HARD not in self.facts[thing]])
        self.none_has(HAS_SEAMS, [(thing, text) for thing, text in self.texts if legends.HARD in self.facts[thing]])

    def test_a_story_leaves_something_to_say_of_its_theme(self):
        silent = [(tale.key, thing[0], theme) for tale, thing in self.pairs for theme, both in legends.FELT.items() if not all(legends.that_fit(some, self.facts[thing], legends.claims(tale.of)) for some in both)]
        self.assertEqual(silent, [])


class Names(unittest.TestCase):
    def test_no_name_is_doubled_or_known(self):
        every = set()
        for word, _, _, end in THINGS:
            for theme in legends.ROOTS:
                every |= {*(names := legends.grown(theme, end, word))}
                self.assertGreaterEqual(len(names), 8, (word, theme))
        self.assertEqual([name for name in every if re.search(r"(\w{3,})\1|thth|shsh", name, re.I) or legends.KNOWN_BY_ALL.search(name)], [])
        self.assertEqual({name.lower() for name in every} & set("dawnbreak stormbreak oathbreak winterfall windwake frostbrand frostbite nightwing windfall heartbreak hartheart moththorn stormwall".split()), {"stormwall"})

    def test_who_is_told_of_is_from_no_known_book(self):
        self.assertEqual({*legends.FIRST} & {"Yorick", "Osric", "Perrin", "Hestia", "Nestor", "Mirabel", "Dagny", "Volkmar"}, set())
        for some in (legends.FIRST, legends.LAST, legends.PLACES):
            self.assertEqual(len(some), len({*some}))

    def test_one_letter_makes_no_other_name(self):
        for name, known, wanted in (("dawnbreak", "dawnbreaker", True), ("winterfall", "winterfell", True), ("oathkeeper", "oathkeeper", True), ("frostbrands", "frostbrand", True), ("rimefan", "rimefang", True), ("dawnsong", "nightsong", False), ("stormwall", "stormwind", False)):
            self.assertEqual(legends.alike(name, known), wanted, (name, known))


class Again(unittest.TestCase):
    def wish(self, many, before=(), seed=1):
        teller = legends.Teller(random.Random(seed), (), (), before)
        things = sorted(THINGS)
        return [teller.tell(*things[n % len(things)], [*legends.ROOTS][n % len(legends.ROOTS)]) for n in range(many)]

    def who(self, those, names):
        return [name for one in those for name in names if re.search(rf"\b{re.escape(name)}\b", one.told)]

    def test_a_second_wish_is_about_others(self):
        first = self.wish(20)
        second = self.wish(12, [one.told for one in first], 2)
        for names in (legends.PLACES, legends.FIRST):
            had, now = self.who(first, names), self.who(second, names)
            self.assertEqual((len(had), len(now)), (len({*had}), len({*now})))
            self.assertEqual({*had} & {*now}, set())

    def test_when_all_were_used_they_come_again(self):
        before = [name for some in (legends.PLACES, legends.FIRST, legends.LAST) for name in some]
        self.assertEqual(len(self.wish(9, before)), 9)
        self.assertEqual(legends.Teller(random, (), (), [*before, *legends.PLACES[1:]]).one_of(legends.PLACES), legends.PLACES[0])


if __name__ == "__main__":
    unittest.main()
