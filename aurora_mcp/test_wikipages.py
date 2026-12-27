"""Tests of wikipages.py: look_up names the page of the wiki that tells more, and the library behind it. The questions at the end look at the real study pages, so test_docs.py asks them"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import test_harness as base  # noqa: F401  first: it keeps the tests away from the user's own files

import aurora_mcp
import catalog
import lookup
import paper
import slips
from test_kept import ask, world
import wikipages

# what a user asks -> the page that has to be among the first three that are named
ASKED = {
    "can it make boats": "Areas-and-the-land",
    "how do my friends play this": "Play-it-with-friends",
    "can people have their own voice": "Conversations-and-voices",
    "can I have custom classes and races": "Spells-classes-and-races-of-your-own",
    "is there a way to make shops that sell things": "Shops",
    "can it make quests with a reward": "Quests",
    "can it change how the sky looks": "A-sky-from-a-sentence",
    "can monsters patrol a route": "Patrols-and-the-map",
    "can it make my own music": "Music-for-every-place",
    "what happens when a player dies, can it be changed": "When-a-player-dies",
    "can it put a loading screen on an area": "Loading-screens-of-your-own-places",
    "can it make weapons with runes that glow": "Gear-with-a-name-and-magic",
}


class Pages(unittest.TestCase):
    def find(self, where, call):
        return lookup.Find(where, call, "Some words about it.")

    def test_a_guide_without_a_study_page_leads_to_its_own_page(self):
        with mock.patch.object(wikipages.study, "about", lambda name: ""):
            self.assertEqual(wikipages.of(self.find("guide custom content", 'guide("custom_content")')), ("Guide-custom-content", ""))
            self.assertEqual(wikipages.of(self.find("guide shops", 'guide("shops")')), ("Guide-shops", "shops"))
            self.assertEqual(wikipages.of(self.find("about make_shop", 'guide("make_shop")')), ("Tools#make_shop", "shops"))

    def test_what_was_mended_leads_to_the_pitfalls_of_its_topic(self):
        head = wikipages.headings()[0]
        self.assertEqual(wikipages.of(self.find(f"{catalog.BUILT}, {head}, more", "docs/PITFALLS.md")), (f"Pitfalls-{wikipages.words(head)}", ""))

    def test_what_the_wiki_says_nothing_about_gets_no_line(self):
        for where, call in (("your notes", 'guide("start")'), ("the game's table traps.2da", 'look_up("traps.2da", where="tables")'), ("faults of the toolset", 'guide("fault 004F0685")')):
            self.assertEqual(wikipages.lines([self.find(where, call)]), [], call)

    def test_each_page_is_named_once_with_the_files_of_its_library(self):
        with mock.patch.object(wikipages.study, "about", lambda name: ""):
            said = wikipages.lines([self.find("guide shops", 'guide("shops")'), self.find("guide shops, Change it", 'guide("shops")')])
        self.assertEqual(len(said), 1)
        self.assertRegex(said[0], rf"\AOn the wiki: {wikipages.WIKI}Guide-shops \(library aurora_mcp/libraries/shops: \w+\.py.*\)\Z")
        self.assertNotIn("test_", said[0])


FUNCTIONS = b"#define ENGINE_NUM_STRUCTURES 1\n#define ENGINE_STRUCTURE_0 effect\nvoid SpeakString(string sText);\n"
WRONG = {  # what goes wrong -> (the code inside main, what the compiler says, what the second time brings)
    "no_semicolon": ('int n = 1 n++;', "PARSING VARIABLE LIST", "lack its `;`"),
    "no_function": ('SendMessageToPlayer("Hello");', "UNDEFINED IDENTIFIER", "only what stands above"),
    "wrong_kind": ('int n = "five";', "MISMATCHED TYPES", "IntToString"),
    "a_keyword": ('int action = 1;', "PARSING VARIABLE LIST", "words of the language"),
}


class Scripts(unittest.TestCase):
    """Compiled by the game's own compiler, which comes with the runtime, with made-up functions of the game"""
    def test_a_script_that_does_not_compile_names_the_guide_and_the_wiki_and_the_second_time_brings_more(self):
        small = world()
        small.files["nwscript.nss"] = FUNCTIONS
        with paper.opened(small) as module, tempfile.TemporaryDirectory() as folder:
            for name, (code, message, more) in WRONG.items():
                with self.subTest(name):
                    call = f'make_script(name="{name}", code={f"void main() {{ {code} }}"!r})'
                    said = ask(module, call)
                    self.assertTrue(said.startswith("NOT COMPILED: "), said)
                    self.assertIn(message, said)
                    self.assertRegex(said.splitlines()[-1], rf'\AMore: guide\("nwscript"\), {wikipages.WIKI}\S+\Z')
                    stuck = slips.Slips(Path(folder) / f"{name}.json", aurora_mcp.known_about)
                    given = {"name": name, "code": code}
                    self.assertEqual(stuck.went("make_script", given, [said]), "")
                    second = stuck.went("make_script", given, [said])
                    self.assertIn(f"({lookup.STUCK}, since it came twice: ", second)
                    self.assertIn(more, second)
                    self.assertIn(wikipages.WIKI, second)
                    self.assertLess(len(second), 520, second)

    def test_a_script_that_compiles_gets_no_such_line(self):
        small = world()
        small.files["nwscript.nss"] = FUNCTIONS
        with paper.opened(small) as module:
            self.assertNotIn("More: ", ask(module, 'make_script(name="fine", code="void main() { SpeakString(\\"Hi\\"); }")'))


@unittest.skipIf(os.environ.get("AURORA_STUDY") == "none", "these look at the study pages: test_docs.py asks them")
class Asked(unittest.TestCase):
    def test_a_question_of_a_user_names_the_right_page(self):
        for question, page in ASKED.items():
            with self.subTest(question):
                said = aurora_mcp.look_up(question)
                named = [line.split(wikipages.WIKI)[1].split(" ")[0] for line in said.splitlines() if line.startswith("On the wiki: ")]
                self.assertIn(page, named[:3], said)


if __name__ == "__main__":
    unittest.main()
