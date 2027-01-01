"""Tests of what a wish names and what of it an area lacks. With a made-up palette and area: neither the game nor the toolset is needed"""
import io
import re
import sys
import unittest
from types import SimpleNamespace
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used
from nwn import gff
from nwn.types import Gender, GenderedLanguage, Language

import furniture
import jobs
import shelf
from module_check import packed

shelf.load()
import wanted  # noqa: E402  the shelf knows where it stands

PALETTE = {"placeable": ("Barrel", "Campfire", "Chair - Wood", "Gold", "Stand - Weapons"), "creature": ("Crow - Walking", "House Guard", "Old Marta")}


def rows(kind):
    return [{"path": ["Any", name], "resref": f"x{n}", "tab": "Standard"} for n, name in enumerate(PALETTE[kind])]


class Wanted(unittest.TestCase):
    """What a wish names, and what of it an area lacks"""
    def names(self, wish):
        return [(what, many) for what, _, many, _ in wanted.named(wish, rows("creature"), rows("placeable"))]

    def test_a_creature_whose_name_tells_what_it_has(self):
        """"Something with tentacles lies in the water" is nobody of the palette until our own octopus is made under that very name"""
        creatures = [{"path": ["Undead", name], "resref": name.lower()[:8], "tab": "Standard"} for name in ("Something with Tentacles", "Troll")]
        self.assertEqual([(words, many) for _, words, _, many, *_ in wanted.spots("something with tentacles and two trolls", creatures)], [("something with tentacles", 1), ("trolls", 2)])

    def test_several_of_a_creature_are_the_same_creature(self):
        """"Four mummies" were nobody: the palette knows a mummy"""
        creatures = [{"path": ["Undead", name], "resref": name.lower(), "tab": "Standard"} for name in ("Mummy", "Lich", "Wolf", "Troll")]
        for wish, some in (("four mummies", [("mummies", 4)]), ("two liches", [("liches", 2)]), ("three wolves", [("wolves", 3)]), ("a mummy", [("mummy", 1)]), ("a troll", [("troll", 1)])):
            self.assertEqual([(words, many) for _, words, _, many, *_ in wanted.spots(wish, creatures)], some, wish)

    def test_what_a_wish_names(self):
        for wish, names in (("a hall with the king and three servants", [("king", 1), ("servants", 3)]), ("two dwarves in a dwarven smithy with an anvil", [("dwarves", 2), ("anvil", 1)]),
                            ("a tavern called The Rusty Anvil, without guards", []), ("put a guard with a spear next to the barrel", [("guard", 1), ("barrel", 1)]),
                            ("the king's throne", [("throne", 1)]), ("a witch's hut", [("witch", 1)]), ("the tomb of a king, guarded by four crows", [("crows", 4)]),
                            ("I want to hear crows", []), ("make it dark and foggy", []), ("a black campfire-like glow", []),
                            ("the king stands behind the barrel and pays 100 gold", [("king", 1), ("barrel", 1)])):
            self.assertEqual(self.names(wish), names, wish)
        self.assertEqual([furniture.one_of(w) for w in "guards wolves thieves fishermen priestess ladies witches boss dwarves zombies cookies".split()],
                         "guard wolf thief fisherman priestess lady witch boss dwarf zombie cookie".split())

    def test_whoever_is_asked_about_is_there(self):
        """"Why doesn't the guard walk?" left the guard out, as if nobody wanted one"""
        for words in ("why doesn't the guard walk?", "Why doesn't any guard walk?", "don't the guards sleep?", "why can’t a guard see me?"):
            self.assertIn("guard", wanted.NOT.sub("", words), words)
        for words in ("I don't want a guard", "a cook who doesn't like the guard", "an inn without a guard", "a cook who never sees a guard"):
            self.assertNotIn("guard", wanted.NOT.sub("", words), words)

    def test_words_that_only_say_who_somebody_is_or_what_they_do(self):
        """With a Skeleton Guard of the user's own in the palette, the review of "a crypt with a skeleton guard" asked for a skeleton to be furnished, and that of "a guard who stands at the gate" for a stand"""
        palette = {"placeable": ("Skeleton", "Stand", "Drum", "Chest"), "creature": ("Skeleton Guard", "Crow - Walking")}
        its = lambda kind: [{"path": ["Any", name], "resref": f"x{n}", "tab": "Custom"} for n, name in enumerate(palette[kind])]
        for wish, names in (("a crypt with a skeleton guard who patrols", ["guard"]), ("a skeleton on the floor", ["skeleton"]), ("a guard who stands at the gate", ["guard"]), ("a crow that slowly drums, and two drums", ["crow", "drums"]),
                            ("a stand for that chest", ["stand", "chest"]), ("he always stands there", [])):
            self.assertEqual([what for what, *_ in wanted.named(wish, its("creature"), its("placeable"))], names, wish)

    def test_what_another_library_knows_is_there(self):
        """The post of a guard is a waypoint, and no thing that one could furnish"""
        git = packed(gff.Struct(0xFFFFFFFF, **{"Creature List": gff.List([]), "Placeable List": gff.List([])}), b"GIT ")
        work = SimpleNamespace(drv=SimpleNamespace(check=SimpleNamespace(files=lambda: {"hall.git": git})), haks=lambda: [], standing=lambda area: [], land=lambda area: SimpleNamespace(set=SimpleNamespace(interior=True)))
        with mock.patch.object(wanted.palette, "rows", lambda kind, own, haks=(): rows(kind)):
            for knows, said in ((lambda words, files, areas: [("hall", {})] if words == "barrel" else [], ["campfire"]), (lambda *_: [], ["barrel, campfire"])):
                with mock.patch.object(wanted.demands, "MEANT", [knows]):
                    self.assertEqual([re.search(r"the wish names (.*?), and nothing", line)[1] for line in wanted.told("a barrel and a campfire", "hall", work)], said)

    def test_two_bears_are_somebody_though_each_has_another_name(self):
        rows = [{"path": ["Monsters", *path], "resref": "x", "tab": "Standard"} for path in (("Animals", "Bear", "Black Bear"), ("Dragons", "Adult Red Dragon"), ("Giant", "Ogres", "Ogre Mage"), ("Humanoid", "Fey", "Satyr Archer"))]
        self.assertEqual(wanted.beasts(rows), {"bear", "dragon"})
        self.assertEqual([one[:3] for one in wanted.named("two bears sleep, and a dragon", rows)], [("bears", "somebody", 2), ("dragon", "somebody", 1)])

    def test_what_an_area_lacks(self):
        def git(folk, things):
            root = gff.Struct(0xFFFFFFFF)
            def one(name, code, where):
                text = gff.CExoLocString(0xFFFFFFFF, {GenderedLanguage(Language.ENGLISH, Gender.MALE): name})
                return gff.Struct(4, **({"FirstName": text} if where == "c" else {"LocName": text}), Tag=gff.CExoString("T"), TemplateResRef=gff.ResRef(code))
            root["Creature List"], root["Placeable List"] = gff.List([one(*w, "c") for w in folk]), gff.List([one(*w, "p") for w in things])
            out = io.BytesIO()
            gff.write(out, root, b"GIT ")
            return out.getvalue()
        wish = "a hall with a king, two guards, servants, an anvil and a barrel"
        work = lambda files: SimpleNamespace(drv=SimpleNamespace(check=SimpleNamespace(files=lambda: files)), haks=lambda: [], standing=lambda area: [], land=lambda area: SimpleNamespace(set=SimpleNamespace(interior=True)))
        with mock.patch.object(wanted.palette, "rows", lambda kind, own, haks=(): rows(kind)):
            lacks = lambda *there: [(what, have, many) for what, _, have, many in wanted.missing(wish, git(*there), {})]
            self.assertEqual(lacks([], []), [("king", 0, 1), ("guards", 0, 2), ("servants", 0, 2), ("anvil", 0, 1), ("barrel", 0, 1)])
            self.assertEqual(lacks([("The Old King", "a"), ("House Guard", "nw_guard")], [("Something", "plc_anvil")]), [("guards", 1, 2), ("barrel", 0, 1)])
            self.assertEqual(lacks([("The Old King", "a"), ("Guard Tom", "b"), ("Guard Bob", "c")], [("Barrel", "x"), ("Anvil", "y")]), [])
            people, things = jobs.lacking(wish, "hall", work({"hall.git": git([("House Guard", "nw_guard")], [])}))
            self.assertEqual(jobs.lacking(wish, "yard", work({})), [])
        self.assertIn("king, guards (1 of 2)", people)
        self.assertIn('make_person(who=', people)
        self.assertIn('furnish(area="hall", what="anvil, barrel")', things)

    def test_a_place_that_shall_be_full(self):
        """A hall "filled with the king and his loyal servants" had eight long tables and seven people"""
        def git(folk, chairs):
            root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
            root["Creature List"] = gff.List([gff.Struct(4, Tag=gff.CExoString("T")) for _ in range(folk)])
            root["Placeable List"] = gff.List([gff.Struct(9, TemplateResRef=gff.ResRef("a_chair")) for _ in range(chairs)])
            gff.write(out, root, b"GIT ")
            return {"hall.git": out.getvalue()}
        work = lambda files: SimpleNamespace(drv=SimpleNamespace(check=SimpleNamespace(files=lambda: files)), haks=lambda: [])
        with mock.patch.object(wanted.palette, "rows", lambda kind, own, haks=(): rows(kind)), mock.patch.dict(wanted.furniture.ROLE_OF, {"a_chair": "chair"}):
            line, = wanted.filled("a dining hall filled with the king and his loyal servants", "hall", work(git(7, 60)))
            self.assertIn("the wish says 'filled', and only 7 people are in hall, with 60 seats", line)
            self.assertRegex(line, r'keeps the trade in it, or nobody knows them for (?:loyal )?servants: "Servant Tom: [.]{3}"')  # a model filled the hall with knights and ladies
            self.assertIn('who="7 servants who serve at the tables\\n6 guests who sit', line)
            self.assertRegex(line, r"\d servants who serve at the tables\\n\d guests who sit at the tables")
            self.assertIn("12 guests", wanted.filled("a crowded tavern", "hall", work(git(0, 99)))[0])
            for wish, folk in (("a hall with the king and his servants", 2), ("a dining hall filled with servants", 20), ("a chest full of gold", 1), ("an inn called 'The Full Moon'", 1), ("a hall not crowded", 1)):
                self.assertEqual(wanted.filled(wish, "hall", work(git(folk, 60))), [], wish)
            self.assertIn("stand together", wanted.filled("a bustling market", "hall", work(git(1, 0)))[0])


if __name__ == "__main__":
    unittest.main()
