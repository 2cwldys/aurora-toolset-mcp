"""Tests of the story of a module: what is made writes itself down with the words that led to it, whoever opens the module next hears of it, and what the user writes into the file stays"""
import asyncio
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

from mcp import Client  # noqa: E402

import allowed  # noqa: E402
import aurora_mcp  # noqa: E402
import chronicle  # noqa: E402
import paper  # noqa: E402
import shelf  # noqa: E402
import shelving  # noqa: E402
import test_smallgame  # noqa: E402

HALL, KING = "a dining hall with the king and his loyal servants", "King Aldric in a purple robe who sits on the throne"


class Fresh(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.multiple(chronicle, newest={}, coming={}))


class File(Fresh):
    def setUp(self):
        super().setUp()
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.object(allowed, "WORKSPACE", folder))
        self.enterContext(mock.patch.object(shelf.bench, "its_module", lambda: Path("harbor_agent.mod")))
        self.enterContext(mock.patch.object(shelf.bench, "own_files", lambda: {}))

    def made(self, tool="make_person", preview=0, who="a sailor", **more):
        chronicle.made(shelf.Made(tool, {"who": who, "area": "pier"}, {"name": who.split()[-1].title(), "area": "pier"}, preview=preview, **more))

    def test_what_the_user_writes_stays_where_it_is(self):
        self.made()
        path = chronicle.path_of("harbor.mod")
        self.assertEqual(path.name, "harbor.md")  # the copy that is worked on and the module itself have one story
        path.write_text(path.read_text("utf-8").replace("## Made", "My own words, which nobody asked for.\n\n## Ideas\nA kraken below the pier\n- a lighthouse\n\n## Made") + "\n## After it\nThe end\n", "utf-8")
        self.made(who="a drunk")
        chronicle.kept("harbor", "the cellar comes later")
        self.made(preview=7, who="a mermaid")
        text = path.read_text("utf-8")
        self.assertEqual([line for line in text.split("\n") if line.startswith("## ")], ["## Ideas", "## Decided", "## Made", "## After it"])
        self.assertIn("My own words, which nobody asked for.\n\n## Ideas\nA kraken below the pier\n- a lighthouse\n", text)
        self.assertRegex(text, r"(?s)## Decided\n- the cellar comes later\n\n## Made\n\n### [\d :-]+\n- Sailor, in pier: a sailor\n- Drunk, in pier: a drunk\n\n### [\d :-]+\n- Mermaid, in pier: a mermaid\n\n## After it\nThe end\n$")
        self.assertIn("A kraken below the pier", chronicle.told("harbor", "is there a kraken?"))
        self.assertEqual([*path.parent.iterdir()], [path])  # nothing is left of writing it

    def test_what_is_decided_counts_until_it_is_forgotten(self):
        self.assertEqual(chronicle.opened(), "")  # nothing to tell costs nothing
        self.assertIn("Kept for this module", chronicle.kept("harbor", "the cellar comes later"))
        self.assertEqual(chronicle.kept("harbor", "The cellar comes later"), "That is kept already.")
        chronicle.kept("harbor", "never at night")
        self.assertIn("Decided: never at night; the cellar comes later", chronicle.opened())
        self.assertIn("Nothing that was decided says 'the moon'", chronicle.kept("harbor", "forget the moon"))
        self.assertEqual(chronicle.kept("harbor", "forget the cellar"), "Forgotten: the cellar comes later.")
        self.assertNotIn("cellar comes", chronicle.opened())

    def test_a_wish_is_what_belongs_together(self):
        self.made(preview=1, wishes=(HALL, "no, a purple robe", "yes"), yes="yes, but later with a dog", who="a king")
        self.made(preview=1, wishes=(HALL, "no, a purple robe", "yes"), yes="yes, but later with a dog", who="a queen")
        self.made(preview=2, who="a cook", quick=True)
        with mock.patch.object(chronicle.time, "time", lambda now=time.time(): now + chronicle.PAUSE + 60):
            self.made(preview=2, who="a maid")  # so much later it is something else
            self.assertEqual(chronicle.kept("harbor", "wish: a maid for the kitchen"), "Kept with what was made for it.")
            self.assertEqual(chronicle.kept("harbor", 'The user\'s wish was "a dog"'), "Kept: it will stand above what you make now.")
            self.made(preview=3, who="a dog", tool="make_monster")
        _, wishes, _ = chronicle.parts(chronicle.read("harbor"))
        self.assertEqual([(one.words, len(one.lines)) for one in wishes], [(HALL, 4), ("", 1), ("a maid for the kitchen", 1), ("a dog", 1)])
        self.assertEqual(wishes[0].lines[:2], ['then they said: "no, a purple robe"', 'and to what they saw: "yes, but later with a dog"'])
        self.assertIn("(fast mode)", chronicle.read("harbor"))
        self.assertRegex(chronicle.opened(), rf'(?m)^\w+ \d+ "{HALL}": King, Queen$')

    def test_a_long_story_is_told_in_short(self):
        for n in range(60):
            self.made(preview=n + 1, who=f"a sailor called Tom{n}", wishes=(f"wish number {n} is about somebody at the pier who has quite a lot to say",))
        chronicle.kept("harbor", "x" * 900)
        said = chronicle.opened()
        self.assertLess(len(said), chronicle.OPENING + 100)
        self.assertRegex(said, r"Tom59\n(?:.*Tom5[678]\n)+5\d before that, since")
        self.assertLess(len(chronicle.told("harbor")), chronicle.WHOLE + 300)
        self.assertRegex(chronicle.told("harbor", "Tom17"), r"wish number 17 .*\n- Tom17, in pier: a sailor called Tom17$")
        self.assertIn("is about 'a unicorn'", chronicle.told("harbor", "a unicorn"))

    def test_each_kind_of_step_has_its_line(self):
        for tool, given, what, line in (
                ("place", {"area": "pier", "things": [{"what": "Barrel", "many": 3}, {"what": "Crate"}, {"what": "Barrel"}]}, {"name": "Barrel", "area": "pier"}, "In pier: 4 x Barrel, Crate"),
                ("new_area", {"name": "Pier", "tileset": "tcn01", "rooms": "a pier at night"}, {"name": "Pier", "code": "pier", "area": "pier"}, "Pier, a new area: a pier at night"),
                ("link_areas", {"area": "pier", "to_area": "tavern"}, {}, "pier, linked with tavern"),
                ("run_skill", {"name": "guard_post", "where": "the well"}, {}, "guard_post, a script of steps: the well"),
                ("write_conversation", {"speaker": "Old Bess", "lines": ["Ahoy!", "The sea calls."]}, {"code": "bess"}, "Old Bess, what they say: Ahoy!, The sea calls."),
                ("make_person", {"area": "pier", "who": "Hilda: a smith who sells weapons"}, {"name": "Hilda", "area": "pier"}, "Hilda, in pier: a smith who sells weapons"),
                ("make_rule", {"what": "Ice Burst: a ball of blue fire"}, {}, "Ice Burst, a rule: a ball of blue fire")):
            self.assertEqual(chronicle.line_of(shelf.Made(tool, given, what)), line)

    def test_what_a_library_makes_is_called_by_its_word_for_it(self):
        """The story said "grade, in Old Mine: one more trap in the last chamber", and "Chest, in Old Mine" when there was new loot in it: nobody asks for a grade, or for the chest that stood there before"""
        measures = SimpleNamespace(name="levels", parts=[["loot", r"\bloot\b", "measure(area, the user's words about it)"], ["traps", r"\btraps\b", "measure(area, the user's words about them)"]], tools=[SimpleNamespace(do=mock.Mock(__name__="measure"))])
        sells = SimpleNamespace(name="shops", parts=[["a shop", r"\bsells\b", "sell(area, the user's words)"]], tools=[SimpleNamespace(do=mock.Mock(__name__="sell"))])
        with mock.patch.dict(shelf.SHELF, {"levels": measures, "shops": sells}):
            for tool, words, line in (("measure", "one more trap in the last chamber", "traps, in pier: one more trap in the last chamber"), ("measure", "make the loot fit for level 5", "loot, in pier: make the loot fit for level 5"),
                                      ("measure", "better loot, and two traps", "loot and traps, in pier: better loot, and two traps"), ("measure", "fit for four players of level 5", "levels, in pier: fit for four players of level 5"),
                                      ("sell", "Bess has ten potions", "a shop, in pier: Bess has ten potions")):
                with self.subTest(words):
                    self.assertEqual(chronicle.line_of(shelf.Made(tool, {"area": "pier", "what": words}, {"name": "Chest", "area": "pier"})), line)
            chronicle.made(shelf.Made("measure", {"area": "pier", "what": "two traps before the door"}, {"name": "Chest", "area": "pier"}, wishes=("a pier with two traps",)))
        self.assertIn('"a pier with two traps": traps', chronicle.opened())  # and whoever opens it next hears of traps

    def test_nothing_is_missing(self):
        self.assertEqual(shelving.check("memory"), [])


class Built(Fresh):
    """In a whole module, as clients build it. The game is the small one that the tests make up"""
    def test_what_is_made_writes_itself_down_with_the_words_of_the_user(self):
        async def built(first):
            async with Client(aurora_mcp.mcp) as client:
                async def call(tool, said="", **given):
                    answer = await client.call_tool(tool, given, meta={"wish": said} if said else None)
                    self.assertFalse(answer.is_error, answer.content)
                    return "\n".join(one.text for one in answer.content if one.type == "text")
                await call("new_area", HALL, name="Royal Hall", tileset="tkeep", width=5, height=5, rooms="an empty chamber")
                self.assertEqual(bool(chronicle.read(aurora_mcp.now().module)), not first)  # what is only shown was not made
                await call("make_person", f"{HALL}, and he is called Aldric" if first else HALL, who=KING, area="Royal Hall")
                if first:
                    await call("make_it", "yes, but make it brighter soon", number=aurora_mcp.open_wish().number, user_said="yes, but make it brighter soon")
                return await call("story", "what did we do?")
        for first in (False, True):
            chronicle.newest.clear()
            with self.subTest(first=first), mock.patch.dict(os.environ), paper.opened(test_smallgame.world(), looks_first=first):
                said = asyncio.run(built(first))
                self.assertIn(f"- Royal Hall, a new area: an empty chamber\n- King Aldric, in Royal Hall: {KING}", said)
                self.assertIn("- people who say nothing: 1 in Royal Hall\n- doors that are locked because they lead nowhere yet: 1 in Royal Hall", said)
                self.assertIn(f'"{HALL}"' + (f':\n- then they said: "{HALL}, and he is called Aldric"\n- and to what they saw: "yes, but make it brighter soon"' if first else ""), said)
                self.assertIn(f'"{HALL}": Royal Hall, King Aldric', aurora_mcp.known_of_it())  # and whoever opens it next hears that


if __name__ == "__main__":
    unittest.main()
