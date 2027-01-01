"""Tests of the shelf: a library that stands on it brings its tools, guides, permissions and places along, and one with a fault stops nobody"""
import asyncio
import contextlib
import inspect
import io
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import test_harness as base  # first: it keeps the tests away from the user's own files
from PIL import Image

import allowed
import aurora_mcp
import creatures
import demands
import dialogs
import footprint
import kept
import module_check
import paintbox
import paper
import reference
import shelf
import shelving
import study
import test_smallgame
import wardrobe
from nwn import gff

LANTERNS = '''from shelf import Library, Net, Place, bench
import lanterns
here = Library(__file__, "1.2", "lanterns that go on at dusk", words=r"\\blanterns?\\b", parts=[["a lantern", r"\\blanterns?\\b", "make_lantern, one sentence for each"]],
               online={"oil": Net("buy oil", "buy oil", "Oil for {words}?")}, places={"wicks": Place("wicks", ".", ".nss", "wicks")})

@here.tool(asks=("oil", lambda given: True), always=True)
def make_lantern(what: str) -> str:
    """Hang up a lantern."""
    return lanterns.lit(what, bench.data)
'''


WICKS = r'''from shelf import Library
import wicks
here = Library(__file__, "1.0", " ", words=r"\w+", parts=[["a wick", "wick", "make_it"]])

@here.tool(doing="Makes {it}", asks=("oil", bool), means=print)
def make_wicks(what: str) -> str:
    "LONG"
'''.replace("LONG", "long " * 200)


LAMPS = r'''from shelf import Library
import lamps
here = Library(__file__, "1.0", "lamps", words=r"\blamps?\b", parts=[["a lamp", r"\blamp\b", "make_lamp"]])

@here.tool(doing="Makes {what}")
def make_lamp(what: str) -> str:
    "Hangs up a lamp."
    return lamps.lit(what)
'''
LIT = "def lit(what): return what\n"
# One fault for each sentence of the rule, planted alone into a library without any: (file, what stands there, what comes in its place, how the sentence begins). None for what stands there: a new file.
# None for what comes: it goes. A file of home/ is one of the engine
PLANTED = (
    ("library.py", None, None, "library.py is missing"),
    ("test_lamps.py", None, None, "it has no tests"),
    ("bang.wav", None, "RIFF", "bang.wav looks like a part of a game"),
    ("names.txt", None, "a" * 1_000_001, "names.txt has 1.0 MB"),
    ("names.txt", None, "made in C:/Us" + "ers/anna/lamps", "names.txt holds something private"),
    ("lamps.py", LIT, LIT + "def dark(): return night\n", "lamps.py uses night, and nothing gives it that name"),
    ("lamps.py", LIT, LIT + LIT, "lamps.py gives the name lit twice"),
    ("lamps.py", LIT, LIT + "class Lamp:\n    def oil(self): self.oil = 1\n", "lamps.py gives the name oil twice"),
    ("wicks.py", None, "def lit(:\n", "wicks.py can't be read"),
    ("lamps.py", LIT, "import http.client\n" + LIT, "lamps.py goes online by itself with http.client"),
    ("lamps.py", LIT, "def far():\n    from urllib.request import urlopen\n    return urlopen\n" + LIT, "lamps.py goes online by itself with urllib.request"),
    ("lamps.py", LIT, "def lit(what): return what.desktop\n", "lamps.py works in the windows of one editor with .desktop"),
    ("lamps.py", LIT, "def lit(what): return what.act('key')\n", "lamps.py works in the windows of one editor with .act(\"key\")"),
    ("lamps.py", LIT, "import driver\n" + LIT, "lamps.py works in the windows of one editor with driver"),
    ("guides/lamps.md", "<!--", "<--", "guides/lamps.md has to begin with its line for the wiki"),
    ("library.py", '"lamps", words', '" ", words', "it doesn't say in one line what it is for"),
    ("library.py", 'words=r"\\blamps?\\b", ', "", "it has tools and no words"),
    ("library.py", r"\blamps?\b", r"\w+", "words fits nearly everything"),
    ("library.py", r"\blamp\b", r"\w+", "the part 'a lamp' fits nearly everything"),
    ("lamps.py", LIT, "import editors\n" + LIT, "lamps.py asks who has the module open"),
    ("library.py", '"make_lamp"]', '"make_it"]', "the part 'a lamp' doesn't say with which of its tools"),
    ("library.py", '"lamps", words', '"lamps", alive=["a lamp"], words', "alive has two texts"),
    ("library.py", '"lamps", words', '"lamps", traps={"make_lamp": ""}, words', "traps has a short text for each tool"),
    ("library.py", '"lamps", words', '"lamps", tries=[("a lamp", {})], words', "tries has wishes with their checks"),
    ("library.py", '    "Hangs up a lamp."\n', "", "make_lamp says nothing about itself"),
    ("library.py", "Hangs up a lamp.", "long " * 200, "the text of make_lamp is too long: 1000 characters"),
    ("library.py", '"Hangs up a lamp."', '"""Hangs up.\n\n    ' + "long " * 1300 + '"""', "the text of make_lamp is too long: 9 characters"),
    ("library.py", "{what}", "{it}", "make_lamp has no argument it"),
    ("library.py", 'doing="', 'less=("size",), doing="', "make_lamp has no argument size"),
    ("library.py", 'doing="', 'means=print, doing="', "make_lamp says with means what preview shall show"),
    ("library.py", 'doing="', 'asks=("fire", bool), doing="', "make_lamp asks for 'fire'"),
    ("home/engine.py", "", "def f():\n    import lamps\n    return lamps\n", "engine.py imports lamps from it"),
    ("lamps.py", LIT, "import candles\n" + LIT + "drop = candles\n", "it uses the library candles: say needs=('candles',)"),
    ("library.py", '"lamps", words', '"lamps", needs=("candles",), words', "it says that it needs candles, and imports nothing of it"),
    ("library.py", "here =", "here = =", "it can't be opened: SyntaxError"),
    ("jobs.py", None, "", "it takes names that are there already: file jobs of the engine"),
)
OF_THE_ENGINE = (("def f(): return lost\n", "engine.py uses lost, and nothing gives it that name"), ("def f(): pass\nf = 1\n", "engine.py gives the name f twice"), ("def f(:\n", "engine.py can't be read"))


class Shelf(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir=base.HOME)
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        self.enterContext(mock.patch.dict(shelf.SHELF, clear=True))
        self.enterContext(mock.patch.dict(shelf.BROKEN, clear=True))
        self.enterContext(mock.patch.object(sys, "path", [*sys.path]))
        self.enterContext(mock.patch.dict(sys.modules))
        self.enterContext(mock.patch.object(sys, "stderr"))

    def library(self, name, sheet=LANTERNS, **files):
        folder = self.dir / name
        (folder / "guides").mkdir(parents=True)
        (folder / "library.py").write_text(sheet, "utf-8")
        for file, text in files.items():
            (folder / f"{file}.py").write_text(text, "utf-8")
        return folder

    def test_a_guide_tells_who_does_what(self):
        self.library("lamps", LANTERNS.replace("always=True", "always=True, adds=True") + "\nfrom wardrobe import FINE\nimport re\nFINE.append((re.compile('x'), 'y'))\n", lanterns="")
        before = [*wardrobe.FINE]
        self.addCleanup(lambda: wardrobe.FINE.__setitem__(slice(None), before))
        shelf.load(self.dir)
        text = shelf.who(["new_area", "place"])
        self.assertIn("## The engine\nnew_area, place\n", text)
        self.assertIn("- lamps: lanterns that go on at dusk. Tools: make_lantern (what stands in the area comes first)", text)
        self.assertLessEqual(set(shelf.WITHIN), set(shelf.HOOKS))

    def test_words_that_were_left_over_go_to_who_claims_them(self):
        def library(name, word, words="(?!)"):
            def make(what):
                """Makes it."""
            make.__name__ = f"make_{name}"
            one = SimpleNamespace(name=name, words=words, parts=[], tools=[shelf.Tool(make, (), False, False, True, "", (), takes=lambda pieces, where: {"what": ", ".join(pieces), "area": where["area"]} if all(word in one for one in pieces) else None)])
            shelf.SHELF[name] = one
        library("lamps", "lamp", r"\blights?\b")
        library("lanterns", "lantern")
        hall = {"area": "Hall"}
        mine, others = shelf.shared_out([("a lamp", hall), ("two lamps", hall), ("a lantern", hall), ("a lamp in a lantern", hall), ("a light", hall), ("a duck", hall)])
        self.assertEqual([(one.name, given, words) for one, _, given, words in mine], [("lamps", {"what": "a lamp, two lamps", "area": "Hall"}, ["a lamp", "two lamps"]), ("lanterns", {"what": "a lantern", "area": "Hall"}, ["a lantern"])])
        self.assertEqual(others, [("a lamp in a lantern", ['make_lamps(what="a lamp in a lantern", area="Hall")', 'make_lanterns(what="a lamp in a lantern", area="Hall")']),
                                  ("a light", ["make_lamps(the user's words)"]), ("a duck", [])])
        asked = []
        said, took = aurora_mcp.handed("Made Tom. Not used: 'a lamp', 'a duck'.\nNot understood: a lamp in a lantern; a light; a goose", [], hall, lambda *call: asked.append(call) or ["It is lit."])
        self.assertEqual((asked, took), ([("make_lamps", {"what": "a lamp", "area": "Hall"})], True))
        self.assertEqual(said[:3], ["Made Tom. Not used: 'a duck'.", "Library lamps took 'a lamp', with make_lamps:", "It is lit."])
        self.assertRegex("\n".join(said[3:]), r"^LEFT OVER: 'a lamp in a lantern'\. Several tools could take it, so none did\. Ask the user which is meant: make_lamps\(.*\) or make_lanterns\(.*\)\n"
                                              r"LEFT OVER: 'a light'\. This call may do it: make_lamps\(the user's words\)\nLEFT OVER: 'a goose'\. No tool knows these words: say them another way, or tell the user\. guide\('who'\) names who does what$")

    def test_a_library_without_a_tool_gets_its_words_too(self):
        """What its maker can make in a longer sentence comes to make_thing, each thing with a line of its own"""
        lines = lambda words: [f"a {one} lantern" for one in re.findall(r"(\w+) lanterns?", words)]
        shelf.SHELF["lamps"] = lamps = SimpleNamespace(name="lamps", words="(?!)", parts=[], tools=[])
        with mock.patch.object(shelf, "MAKERS", [shelf.Maker(None, None), shelf.Maker(None, lines, lines=lines)]), mock.patch.object(shelf, "of", lambda fn: lamps if fn is lines else None):
            hall = {"area": "Hall", "next_to": "", "x": 0, "room": "last"}
            (library, tool, given, words), = shelf.shared_out([("a red lantern and a blue lantern", hall), ("a green lantern", hall), ("a duck", hall)])[0]
            self.assertEqual((library.name, tool.do.__name__, given, words), ("lamps", "make_thing", {"what": "a red lantern\na blue lantern\na green lantern", "area": "Hall", "x": 0}, ["a red lantern and a blue lantern", "a green lantern"]))
            self.assertEqual([shelf.lines_of(words) for words in ("a red lantern and a blue lantern", "a duck")], [["a red lantern", "a blue lantern"], ["a duck"]])
            lamps.tools.append(tool._replace(takes=None))  # one with a tool says there what it takes
            self.assertEqual(shelf.shared_out([("a red lantern", hall)])[0], [])

    def test_somebody_in_the_words_for_a_place_is_named_with_the_call(self):
        """ "An old miner in the first chamber" were words that no tool knows"""
        with mock.patch.multiple(aurora_mcp, session=SimpleNamespace(), own_files=dict, module_haks=list, are_people=lambda own, haks: lambda words: "miner" in words):
            said, took = aurora_mcp.handed("Not understood: an old miner in the first chamber; a zeppelin", [], {"area": "Mine"}, None)
        self.assertEqual((said[0], took), ('LEFT OVER: \'an old miner in the first chamber\'. make_person(who="an old miner in the first chamber", area="Mine") makes them', False))
        self.assertTrue(said[1].startswith("LEFT OVER: 'a zeppelin'. No tool knows these words"), said)

    def test_words_in_a_mood_go_to_who_claims_them(self):
        """The engine knows no mood of "a red lantern" and would make no area, or pass over the words without a sound if there are others"""
        shelf.SHELF["lamps"] = SimpleNamespace(name="lamps", words="(?!)", parts=[], tools=[shelf.Tool(self.setUp, (), False, False, True, "", (), takes=lambda pieces, where: {"what": ", ".join(pieces)} if all("lantern" in one for one in pieces) else None)])
        for mood, rest, lost in (("candle light, with a lantern", "candle light", ["with a lantern"]), ("candle light and a red lantern", "candle light", ["a red lantern"]), ("a small and red lantern", None, ["a small and red lantern"]),
                                 ("a lantern", None, ["a lantern"]), ("blue mist", "blue mist", []), ("a duck, blue mist", "a duck, blue mist", [])):
            its = lambda name, given: (lambda left, theirs: (left, [words for words, _ in theirs]))(*aurora_mcp.without_their_mood(name, given))
            self.assertEqual(its("new_area", {"name": "Hall", "mood": mood}), ({"name": "Hall"} | ({"mood": rest} if rest else {}), lost), mood)
            self.assertEqual(its("set_properties", {"what": "Hall", "values": {"Mood": mood}}), ({"what": "Hall", "values": {"Mood": rest}} if rest else None, lost), mood)
            step = {"do": "raise", "at": [1, 1]}
            self.assertEqual(its("shape_terrain", {"area": "Hall", "steps": [step, {"do": "mood", "what": mood}]}), ({"area": "Hall", "steps": [step, *([{"do": "mood", "what": rest}] if rest else [])]}, lost), mood)
            self.assertEqual({where.beside for _, where in aurora_mcp.without_their_mood("new_area", {"name": "Hall", "mood": mood})[1]}, {rest or ""} if lost else set(), mood)  # so a library doesn't undo what the engine does
        self.assertEqual([aurora_mcp.hands_on(*call) for call in (("set_properties", {"values": {"Mood": "a lantern"}}), ("set_properties", {"values": {"Name": "Hall"}}), ("set_properties", {}), ("new_area", {}))], [True, False, False, True])

    def test_what_is_the_work_of_one_library_from_beginning_to_end_never_reaches_the_engine(self):
        """Of "a crypt where four skeletons ambush the party" the engine made a crypt with four skeletons who stand there"""
        def hears(wish, so_far=()):
            return [demands.Demand(hit[0], "fight", hit[0][:2] != "no", "the king" if "his" in hit[0] else "", hit.start()) for hit in re.finditer(r"(?:no|a|his) red lanterns?(?: in the \w+ one)?", wish)]
        shelf.SHELF["lamps"] = lamps = SimpleNamespace(name="lamps", words="(?!)", parts=[], tools=[shelf.Tool(self.setUp, (), False, False, True, "", (), takes=lambda pieces, where: where["area"] and {**where, "what": f"{', '.join(pieces)} / {where.before}"})])
        its = lambda tool, **given: (lambda left, theirs: (left, [(words, {**where}) for words, where in theirs]))(*aurora_mcp.without_whole(tool, given))
        red, hall = "a red lantern", {"area": "Hall"}
        with mock.patch.object(demands, "WHOLE", [hears]), mock.patch.object(shelf, "of", lambda fn: lamps if fn is hears else None), mock.patch.object(aurora_mcp, "session", SimpleNamespace(front_area=lambda: "Yard")):
            self.assertEqual(its("new_area", name="Hall", rooms="a crypt with two rooms, a red lantern in the last one, and a chest"), ({"name": "Hall", "rooms": "a crypt with two rooms, and a chest"}, [("a red lantern in the last one", hall)]))
            self.assertEqual(its("new_area", name="Hall", rooms=red), ({"name": "Hall"}, [(red, hall)]))  # the area is made all the same
            self.assertEqual(its("furnish", area="Hall", what="a table with a red lantern"), ({"area": "Hall", "what": "a table"}, [(red, hall)]))
            self.assertEqual(its("make_person", who=red, x=3, y=4), (None, [(red, {"area": "Yard", "x": 3, "y": 4})]))  # nobody said where, so it is the area that is open
            self.assertEqual(its("place", area="Hall", things=[{"what": "a well", "x": 1}, {"what": red, "x": 3, "y": 4}]), ({"area": "Hall", "things": [{"what": "a well", "x": 1}]}, [(red, {**hall, "x": 3, "y": 4})]))
            steps = [{"do": "raise", "box": [1, 1, 2, 2]}, {"do": "rooms", "what": "a cave where a red lantern is"}, {"do": "look", "what": red}]
            self.assertEqual(its("shape_terrain", area="Hall", steps=steps), ({"area": "Hall", "steps": [steps[0], {"do": "rooms", "what": "a cave, is"}, steps[2]]}, [(red, hall)]))
            for same in ("no red lanterns", "a king with his red lantern", "a green lantern"):  # what shall not be there, and what is somebody's, stays with the rest
                self.assertEqual(its("make_person", who=same), ({"who": same}, []))
            _, two = aurora_mcp.without_whole("furnish", {"area": "Hall", "what": "a red lantern, a table, a red lantern in the last one"})
            self.assertEqual([given["what"] for *_, given, _ in shelf.shared_out(two)[0]], ["a red lantern / ", "a red lantern in the last one / a red lantern, a table, "])  # two things, so two calls, and each knows what was said before it
            mine, said = [], lambda name, given, does: aurora_mcp.done_and_handed_on(name, given, does)
            with mock.patch.object(aurora_mcp, "library_tool", lambda name: SimpleNamespace(do=lambda **given: mine.append(given) or "It is lit.")), mock.patch.object(aurora_mcp, "called_so", lambda name, values: values):
                self.assertRegex(said("furnish", {"area": "Hall", "what": "a table, a red lantern"}, lambda given: f"There: {given['what']}"), r"^There: a table\nLibrary lamps took 'a red lantern', with setUp:\nIt is lit\.$")

                def cant(given):
                    raise ValueError("No such table.")
                with self.assertRaisesRegex(ValueError, r"^No such table\.\nSo this was not made either: 'a red lantern'\.$"):
                    said("furnish", {"area": "Hall", "what": "a table, a red lantern"}, cant)
                self.assertEqual(len(mine), 1)
        with mock.patch.object(demands, "WHOLE", [hears]), mock.patch.object(shelf, "of", lambda fn: None):  # one hears them, and another one takes such words: that one waits its turn
            self.assertEqual(its("furnish", area="Hall", what=red), ({"area": "Hall", "what": red}, []))

    def test_who_got_the_words_and_for_which_room(self):
        """What a library's tool is called with stays as small as ever, and who claims the words can ask for more"""
        for name, given, where, room in (("new_area", {"name": "Hall", "rooms": "x"}, {"area": "Hall"}, ""), ("furnish", {"area": "Hall", "where": "last chamber"}, {"area": "Hall"}, "the last chamber"), ("furnish", {"area": "Hall", "where": "3"}, {"area": "Hall"}, "room 3"),
                                         ("furnish", {"area": "Hall", "where": "12, 30"}, {"area": "Hall"}, ""), ("place", {"area": "Hall"}, {"area": "Hall"}, "")):
            got = aurora_mcp.belongs(name, given)
            self.assertEqual((got, got.tool, got.room), (where, name, room))
        self.assertEqual(aurora_mcp.belongs("place", {"area": "Hall"}, {"x": 3}), {"area": "Hall", "x": 3})
        asked = []
        shelf.SHELF["lamps"] = SimpleNamespace(name="lamps", words="(?!)", parts=[], tools=[shelf.Tool(self.setUp, (), False, False, True, "", (), takes=lambda pieces, where: asked.append((where.tool, where.room)))])
        shelf.shared_out([("a lamp", {"area": "Hall"}), ("a lamp", aurora_mcp.belongs("furnish", {"area": "Hall", "where": "kitchen"}))])
        self.assertEqual(asked, [("", ""), ("furnish", "the kitchen")])

    def test_a_library_brings_everything_along(self):
        folder = self.library("lamps", lanterns="def lit(what, data):\n    return f'{what} is lit'\n")
        (folder / "guides/dusk.md").write_text("<!-- wiki: L | Dusk | When it gets dark | The whole module -->\n# Dusk\nLight it.\n", "utf-8")
        one = shelf.load(self.dir)["lamps"]
        self.assertEqual((one.name, one.version, [*one.guides], shelf.BROKEN), ("lamps", "1.2", ["dusk"], {}))
        self.assertEqual(one.tools[0].do("The lamp"), "The lamp is lit")
        sheet = one.sheet(one.tools[0])["aurora"]
        self.assertEqual((sheet["library"], sheet["always"], sheet["guides"], sheet["parts"][0][0], sheet["alive"]), ("lamps", True, ["dusk"], "a lantern", []))
        self.assertEqual(shelf.listed(), "   - dusk: lanterns that go on at dusk")
        self.assertEqual(shelf.without_notes(shelf.guides()["dusk"].read_text("utf-8")), "# Dusk\nLight it.\n")

    def test_a_library_without_a_tool_answers_through_that_of_another(self):
        """It hangs itself up in a hook of that library"""
        self.addCleanup(shelf.HOOKS.pop, "lanterns.LASTS")
        self.library("lamps", lanterns="import shelf\nLASTS = shelf.Hook('lanterns.LASTS', within='make_lantern')\ndef lit(what, data):\n    return what\n")
        self.library("wicks", "import lanterns\nfrom shelf import Library\nhere = Library(__file__, '1.0', 'how long they burn: ask make_lantern', words=r'\\bburns?\\b', needs=('lamps',))\n"
                              "def lasts(what):\n    return 'an hour'\nlanterns.LASTS.append(lasts)\n")
        (self.dir / "wicks/guides/wax.md").write_text("<!-- wiki: W | Wax | How long | The whole module -->\n# Wax\n", "utf-8")
        lamps, wicks = shelf.load(self.dir).values()
        sheet = lamps.sheet(lamps.tools[0])["aurora"]
        self.assertEqual((bool(re.search(sheet["words"], "how long does it burn?")), sheet["guides"], sheet["library"]), (True, ["wax"], "lamps"), "whoever asks for it gets that tool in front, and its guide")
        wicks.lends = {"make_lantern": r"\bburns? out\b"}
        said = lamps.sheet(lamps.tools[0])["aurora"]["words"]
        self.assertEqual([bool(re.search(said, one)) for one in ("how long does it burn?", "when does it burn out?")], [False, True], "a library for servers hangs one thing into make_system, and not each server needs that")
        self.assertEqual(shelf.near_call(wicks, "how long does it burn?"), "make_lantern(the user's words)")
        self.assertIn("- wicks: how long they burn: ask make_lantern. Works by itself within make_lantern.", shelf.who([]))

    def test_what_a_library_needs_comes_first(self):
        hook = shelf.Hook("test.HOOK")
        self.addCleanup(shelf.HOOKS.pop, "test.HOOK")
        sheet = lambda needs="", more="": f"import shelf\nfrom shelf import Library\nhere = Library(__file__, '1.0', 'x'{needs})\nshelf.HOOKS['test.HOOK'].append(__name__)\n{more}\n"
        self.library("a_first", sheet(", needs=('z_last',)", "import lamp"))
        self.library("b_lost", sheet(", needs=('nobody',)"))
        self.library("c_broken", sheet(more="1 / 0"))
        self.library("d_too", sheet(", needs=('c_broken',)"))
        self.library("e_round", sheet(", needs=('f_round',)"))
        self.library("f_round", sheet(", needs=('e_round',)"))
        self.library("z_last", sheet(), lamp="")
        self.assertEqual([*shelf.load(self.dir)], ["z_last", "a_first"])
        self.assertEqual(hook, ["library_z_last", "library_a_first"])  # one that was left out hangs nothing up
        self.assertIn("needs the library nobody", shelf.BROKEN["b_lost"])
        self.assertIn("c_broken: ZeroDivisionError", shelf.BROKEN["d_too"])
        self.assertLessEqual({"e_round", "f_round"}, {*shelf.BROKEN})

    def test_a_library_can_go_ahead_of_others(self):
        """Who hears a sentence first takes the words that both know: a library whose folder got another name must not lose its place by the alphabet"""
        hook = shelf.Hook("test.HOOK")
        self.addCleanup(shelf.HOOKS.pop, "test.HOOK")
        sheet = lambda more="": f"import shelf\nfrom shelf import Library\nhere = Library(__file__, '1.0', 'x'{more})\nshelf.HOOKS['test.HOOK'].append(__name__)\n"
        for name, more in {"a_heads": "", "b_other": "", "c_round": ", ahead_of=('d_round',)", "d_round": ", ahead_of=('c_round',)", "h_hats": ", ahead_of=('a_heads', 'nobody')", "z_wool": ", ahead_of=('h_hats',)"}.items():
            self.library(name, sheet(more))
        self.assertEqual([*shelf.load(self.dir)], ["b_other", "z_wool", "h_hats", "a_heads", "c_round", "d_round"])
        self.assertEqual([one.removeprefix("library_") for one in hook], [*shelf.SHELF])
        self.assertEqual((shelf.BROKEN, shelving.hints("h_hats")[:1]), ({}, ["ahead_of names nobody, and there is no such library here"]))

    def test_whose_an_entry_is_stands_with_its_library_however_it_got_there(self):
        hook = shelf.Hook("test.HOOK", True)
        self.addCleanup(shelf.HOOKS.pop, "test.HOOK")
        words = shelf.Hook("test.WORDS")
        self.addCleanup(shelf.HOOKS.pop, "test.WORDS")
        self.library("a_lamps", "import shelf\nfrom shelf import Library\nhere = Library(__file__, '1.0', 'x')\ndef lit():\n    return ['lit']\n"
                     "shelf.HOOKS['test.HOOK'] += [lit, lit]\nshelf.HOOKS['test.WORDS'].append(('dusk', 'dark'))\nshelf.HOOKS['test.WORDS'].append(shelf.names_of)\n")
        self.library("b_wicks", "import shelf\nfrom shelf import Library\nhere = Library(__file__, '1.0', 'x')\nshelf.HOOKS['test.WORDS'] += ['wick']\n")
        there = shelf.load(self.dir)
        self.assertEqual(there["a_lamps"].hung, {"test.HOOK": [*hook], "test.WORDS": [("dusk", "dark")]})  # what the engine hung up meanwhile is not its own
        self.assertEqual((there["b_wicks"].hung, len(words)), ({"test.WORDS": ["wick"]}, 3))
        footprint.worked.clear()
        self.addCleanup(footprint.worked.clear)
        hook[1]()
        self.assertEqual([one.split()[0] for one in footprint.worked], ["a_lamps"])  # += signs as append does. What wishes hung up like that left no trace

    def test_a_search_pattern_is_read_once(self):
        """Python forgets all but the last 512, and all libraries together ask for more than that with each sentence"""
        many = [rf"a{number}b+" for number in range(3000)]
        for pattern in many:
            re.search(pattern, "x")
        with mock.patch.object(re._compiler, "compile", side_effect=AssertionError("read anew")):
            for pattern in many:
                re.search(pattern, "x")

    def test_a_library_adds_materials_and_fine_words(self):
        """Its own words count before those of the engine, and all is as before without it"""
        bone, before = paintbox.Material("dragon ?bone|oak", "tdt01_bone01", "polished", (10, 200, 30)), paintbox.materials_in("an old oak box of dragon bone")
        with mock.patch.object(paintbox, "MORE", [paintbox.Paints((bone,), {"mauve": (200, 150, 220)}, {"ashen": (r"\bashen\b", (90, 90, 90))})]):
            self.assertEqual([said for _, _, said in paintbox.materials_in("a mauve oak box of dragon bone")], ["mauve oak", "dragon bone"])
            self.assertEqual((paintbox.color_in("mauve")[0], paintbox.known().stuff[0][2]), ((200, 150, 220), "polished"))
            self.assertIn("ashen", paintbox.known().over)
        self.assertEqual((paintbox.materials_in("an old oak box of dragon bone"), paintbox.color_in("mauve")[0]), (before, None))
        with mock.patch.object(wardrobe, "FINE", []):
            self.assertEqual(wardrobe.fine("royal robes"), "royal robes")
        self.assertEqual(wardrobe.fine("royal robes"), "purple robes with gold trim")

    def test_birch_wood_is_birch(self):
        """The last word won, so everything of birch wood, walnut wood or gold metal was plain brown wood or gray metal"""
        self.addCleanup(paintbox.made_of.cache_clear)
        self.enterContext(mock.patch.object(paintbox, "opened", lambda name: Image.new("RGB", (8, 8), (len(name) * 5, sum(map(ord, name)) % 200, 90))))  # GitHub has no game
        paintbox.made_of.cache_clear()
        for sort, some in (("wood", ("birch", "pine", "walnut", "mahogany", "ebony", "dark oak")), ("metal", ("brass", "gold", "copper", "black iron")), ("stone", ("marble", "granite", "white marble"))):
            for one in some:
                with self.subTest(material=one):
                    self.assertEqual(paintbox.stuff(f"{one} {sort}").mean, paintbox.stuff(one).mean)
                    self.assertEqual([said for _, _, said in paintbox.materials_in(f"a table of old {one} {sort} and glass")], [f"old {one} {sort}", "glass"])

    def test_a_fault_in_one_stops_nobody(self):
        self.library("a_syntax", "here = = 1")
        self.library("b_nothing", "x = 1")
        self.library("c_version", LANTERNS.replace('"1.2"', '"new"'), lanterns="")
        self.library("d_good", lanterns="def lit(what, data): return what")
        self.library("e_twice", LANTERNS.replace("import lanterns\n", ""))
        self.library("f_engine", LANTERNS.replace("import lanterns\n", "").replace("make_lantern", "make_f").replace('"oil"', '"f"').replace('"wicks"', '"w"'), allowed="")
        self.assertEqual([*shelf.load(self.dir)], ["d_good"])
        self.assertEqual([*shelf.BROKEN], ["a_syntax", "b_nothing", "c_version", "e_twice", "f_engine"])
        self.assertIn("SyntaxError", shelf.BROKEN["a_syntax"])
        self.assertIn("version such as 1.0", shelf.BROKEN["c_version"])
        self.assertIn("there already: permission oil, place wicks, tool make_lantern", shelf.BROKEN["e_twice"])
        self.assertIn("there already: file allowed", shelf.BROKEN["f_engine"])
        self.assertIn("The library a_syntax has a fault and was left out", shelf.listed())
        self.assertTrue(sys.modules["lanterns"].__file__.startswith(str(self.dir / "d_good")))
        self.assertFalse([path for path in sys.path if path.endswith(("a_syntax", "f_engine"))])

    def test_a_library_brings_the_wishes_that_prove_it(self):
        sheet = "from shelf import Library\nhere = Library(__file__, '1.0', 'lamps', tries=%s)\n"
        self.library("lamps", sheet % "[('hang up a lamp', {'a lamp': lambda old, new: new > old})]")
        self.library("wicks", sheet % "[('a wick', {})]")
        self.library("oils", sheet % "()")
        there = shelf.load(self.dir)
        self.assertTrue(there["lamps"].tries[0][1]["a lamp"](1, 2))
        self.assertEqual([bool([one for one in shelving.in_its_sheet(there[name]) if "tries has wishes" in one]) for name in ("lamps", "wicks", "oils")], [False, True, False])
        self.assertEqual([bool(shelving.hints(name)) for name in ("lamps", "wicks", "oils")], [False, False, True])  # to have none is no fault

    def test_a_new_one_works_at_once(self):
        there = shelving.new("night_lamps", self.dir)
        self.assertEqual(sorted(path.name for path in shelving.files_in(there)), ["library.py", "night_lamps.md", "night_lamps.md", "night_lamps.py", "test_night_lamps.py"])
        self.assertEqual(shelving.check("night_lamps", self.dir), [])
        library = shelf.SHELF["night_lamps"]
        self.assertIn("red, 1.5 times", library.tools[0].do("a large red one"))
        self.assertRegex("three Night Lamps", f"(?i){library.words}")
        before = (there / "library.py").read_bytes()
        for name in ("night_lamps", "furniture", "thing", "Night Lamps", "../x", ""):  # there already, a file and a tool of the engine, no names
            with self.assertRaises((ValueError, FileExistsError)):
                shelving.new(name, self.dir)
        self.assertEqual((there / "library.py").read_bytes(), before)
        self.assertEqual([path.name for path in self.dir.iterdir()], ["night_lamps"])

    def test_a_new_one_has_the_draft_of_its_page_in_the_wiki(self):
        """All its parts are there and it covers what the library has. What only its author can give is named: the pictures"""
        page = study.read(shelving.new("night_lamps", self.dir) / "study" / "night_lamps.md")
        self.assertEqual((page.kind, page.title, page.covers), ("feature", "Night lamps", ("night_lamps", "make_night_lamps")))
        lacks = study.faults(page, {"make_night_lamps": ["what"], "night_lamps": []}, self.dir)
        self.assertEqual([one.split(" ", 1)[1] for one in lacks], ["has 0 pictures, and a feature has at least 2"])
        shelf.load(self.dir)
        wrong = ["libraries/night_lamps/study/night_lamps.md has 0 pictures", "make_night_lamps has no study page", "make_rule has no study page", "libraries/rules/study/rules.md has 1 pictures"]
        with mock.patch.object(study, "files", lambda home: [page.path]), mock.patch.object(study, "wrong", lambda home: wrong):
            self.assertEqual(shelving.unexplained("night_lamps"), wrong[:2])
            page.path.write_text("It lies in C:" + "/Users/" + "anna/lamps", "utf-8")
            self.assertEqual([one.split(",")[0] for one in shelving.unexplained("night_lamps")], ["study/night_lamps.md holds something private", *wrong[:2]])
            self.assertEqual(shelving.check("night_lamps", self.dir), [])  # it doesn't open the page: on GitHub these tests don't run when only that has changed
        self.assertEqual(shelving.unexplained("nobody"), [])

    def test_who_makes_one_hears_of_kept_results(self):
        with mock.patch.object(shelving, "new", lambda name: shelf.FOLDER / name), contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(shelving.main(["new", "night_lamps"]), 0)
        call = re.search(r"kept\.py new night_lamps/first \"a night lamp from a sentence\" '(.+)'", said.getvalue())[1]
        self.assertEqual(kept.meant(call), ("make_night_lamps", {"what": "a large red one"}))
        shelf.load()
        with mock.patch.object(kept, "cases", lambda *_: []):
            self.assertIn("no kept result shows its make_rule, so nobody", "\n".join(shelving.check("rules")))

    def ruled(self, *planted):
        """What the whole rule says of a small engine and its two libraries, with these faults in them"""
        for name in ("lamps", "candles", "wicks", "jobs"):
            sys.modules.pop(name, None)
        shelf.SHELF.clear(), shelf.BROKEN.clear()
        with tempfile.TemporaryDirectory(dir=self.dir) as folder, mock.patch.object(sys, "path", [*sys.path]):
            there, home = Path(folder, "libraries"), Path(folder, "home")
            for path, text in ((there / "lamps/library.py", LAMPS), (there / "lamps/lamps.py", LIT), (there / "lamps/test_lamps.py", ""), (there / "lamps/guides/lamps.md", "<!-- wiki: 1 | Lamps | Lamps | The world -->\n# Lamps\n"),
                               (there / "candles/library.py", 'from shelf import Library\nhere = Library(__file__, "1.0", "candles")\n'), (there / "candles/candles.py", ""), (there / "candles/test_candles.py", ""), (home / "engine.py", "")):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, "utf-8")
            for file, old, new in planted:
                path = home / file[5:] if file.startswith("home/") else there / "lamps" / file
                if new is None:
                    path.unlink()
                    continue
                self.assertEqual(old is None, not path.exists(), file)
                self.assertIn(old or "", "" if old is None else (was := path.read_text("utf-8")))
                path.write_text(new if not old else was.replace(old, new), "utf-8")
            return shelving.every(there, home)

    def test_each_sentence_of_the_rule_finds_its_fault(self):
        """Each fault alone, so that the one who finds it is that sentence and no other"""
        self.assertEqual(self.ruled(), {"": [], "lamps": [], "candles": []})
        for file, old, new, begins in PLANTED:
            with self.subTest(begins):
                found = self.ruled((file, old, new))
                if begins.startswith("it can't be opened"):  # its file says the same by itself
                    self.assertIn("library.py can't be read", found["lamps"].pop(0))
                self.assertEqual({name: [one[:len(begins)] for one in wrong] for name, wrong in found.items()}, {"": [], "lamps": [begins], "candles": []})
        for source, begins in OF_THE_ENGINE:
            with self.subTest(begins):
                found = self.ruled(("home/engine.py", "", source))
                self.assertEqual({name: [one[:len(begins)] for one in wrong] for name, wrong in found.items()}, {"": [begins], "lamps": [], "candles": []})
        both = self.ruled(*(one[:3] for one in PLANTED if one[0] in ("test_lamps.py", "home/engine.py", "bang.wav")))
        self.assertEqual([one.split(" ")[0] for one in both["lamps"]], ["it", "bang.wav", "engine.py"])
        there = self.dir / "Night-Lamps"
        there.mkdir()
        (there / "library.py").write_text("", "utf-8")
        self.assertIn("its folder needs a simple name", shelving.in_its_files(there)[0])

    def test_the_check_of_our_own_asks_what_nobody_sees_and_what_falls_over(self):
        shelf.load()
        with mock.patch.object(kept, "lacks", lambda name: [f"{name} is never shown"]), mock.patch.object(shelving, "too_early", lambda tools: [f"{tools[0].__name__} falls over"]):
            self.assertEqual(shelving.check("rules"), ["rules is never shown", "make_rule falls over"])

    def test_the_whole_rule_reads_each_source_once(self):
        """Each of the forty libraries read all of the engine anew, and four rules took each source apart, each for itself. That was most of what the check waited for"""
        shelving.read.cache_clear()
        parse, opened = shelving.ast.parse, []
        with mock.patch.object(shelving.ast, "parse", lambda source, *more: (opened.append(source), parse(source, *more))[1]), mock.patch.object(shelf, "needs_of", lambda *_: []):
            self.ruled(("lamps.py", LIT, "import candles\n" + LIT + "drop = candles\n"), ("home/engine.py", "", "def f(): pass\n"))
        self.assertEqual(sorted(opened), sorted({*opened}))

    def test_the_check_says_what_is_missing(self):
        shelving.new("lamps", self.dir)
        folder, home = shelving.new("wicks", self.dir), self.dir / "home"
        home.mkdir()
        (home / "engine.py").write_text("import wicks\n", "utf-8")
        (folder / "library.py").write_text(WICKS, "utf-8")
        (folder / "wicks.py").write_text("import urllib.request, lamps\nPLACE = 'C:/Us" + "ers/anna/x'\ndef f(): return lost\ndef f(): pass\n", "utf-8")
        (folder / "guides/wicks.md").write_text("# Wicks\n", "utf-8")
        (folder / "test_wicks.py").unlink()
        (folder / "bang.wav").write_bytes(b"RIFF")
        said = "\n".join(shelving.check("wicks", self.dir, home))
        for part in ("no tests", "wicks.py uses lost", "gives the name f twice", "online by itself with urllib.request", "something private", "guides/wicks.md has to begin", "bang.wav looks like a part of a game",
                     "what it is for", "words fits nearly everything", "'a wick' doesn't say", "make_wicks is too long", "no argument it", "has no sees", "asks for 'oil'", "engine.py imports wicks", "needs=('lamps',)"):
            self.assertIn(part, said)
        (folder / "LICENSE.txt").write_text("bang.wav: made by us, CC0", "utf-8")
        self.assertNotIn("bang.wav", "\n".join(shelving.check("wicks", self.dir, home)))
        self.assertIn("no folder nobody", shelving.check("nobody", self.dir)[0])
        self.library("broken", "here = = 1")
        self.assertIn("can't be opened: SyntaxError", "\n".join(shelving.check("broken", self.dir)))


class Server(unittest.TestCase):
    """What stands in the project's own shelf is in the server"""
    def test_the_engine_comes_first(self):
        """In the list that every client gets, and in the guide that tells who does what"""
        names = [one.name for one in aurora_mcp.mcp._tool_manager.list_tools()]
        theirs = {one.do.__name__ for library in shelf.SHELF.values() for one in library.tools}
        self.assertEqual({*names[-len(theirs):]}, theirs)
        text = aurora_mcp.guide("who")
        self.assertLess(text.index("new_area"), text.index("## The libraries"))
        for name, library in shelf.SHELF.items():
            line = next(line for line in text.splitlines() if line.startswith(f"- {name}: "))
            self.assertTrue(all(one.do.__name__ in line for one in library.tools), line)
            self.assertTrue(library.tools or "Works by itself within" in line, f"nobody learns where the library {name} works: give its hook a place in shelf.WITHIN")

    def test_nothing_falls_over_that_is_called_too_early(self):
        """All tools of the libraries, and those of the engine that need no module or make something in an area. (All others of the engine take minutes: shelving.too_early does them, too)"""
        for name, library in shelf.SHELF.items():
            with self.subTest(name):
                self.assertEqual(shelving.too_early([one.do for one in library.tools]), [])
        self.assertEqual(shelving.too_early([getattr(aurora_mcp, name) for name in ("make_item", "make_placeable", "link_areas", "list_door_slots", "repair_model")]), [])

    def test_a_tool_that_falls_over_is_found(self):
        def grade(area: str, what: str) -> str:
            pass
        for fault, words in ((KeyError("castlehall.git"), "just falls over"), (AttributeError("'NoneType' object has no attribute 'check'"), "just falls over"), (ValueError("There is no Castle Hall"), "not what comes first")):
            with self.subTest(fault), mock.patch.object(paper.Module, "call", side_effect=fault):
                self.assertIn(words, "\n".join(shelving.too_early([grade])))
        with mock.patch.object(paper.Module, "call", side_effect=ValueError("No area is called 'Castle Hall'. Make it first: new_area(name='Castle Hall')")):
            self.assertEqual(shelving.too_early([grade]), [])

    def test_the_engine_makes_the_place_for_its_own_tools_too(self):
        game = test_smallgame.with_castles()
        for name, given in (("make_person", {"who": "an old king"}), ("place", {"things": [{"what": "Mushroom", "x": 15, "y": 15}]})):
            for looks_first in (True, False):
                with self.subTest(name, looks_first=looks_first), paper.opened(game, looks_first=looks_first) as module:
                    self.assertIn("Castle Library was not there, so the engine made it first.", module.call(name, area="Castle Library", **given)[0])
                    if looks_first:
                        self.assertFalse([one for one in module.files() if one.endswith(".are")])
                        module.yes()
                    self.assertEqual([one for one in module.files() if one.endswith(".are")], ["castlelibrary.are"])

    def test_everything_of_each_library_is_there(self):
        tools = {one.name: one for one in asyncio.run(aurora_mcp.mcp.list_tools())}
        start = aurora_mcp.guide("start")
        self.assertNotIn("{libraries}", start)
        for name, library in shelf.SHELF.items():
            for one in library.tools:
                self.assertEqual(tools[one.do.__name__].meta["aurora"]["library"], name)
                self.assertEqual(bool(one.asks), one.do.__name__ in aurora_mcp.ONLINE)
            for topic in library.guides:
                self.assertTrue(aurora_mcp.guide(topic).startswith("# "), topic)
                self.assertIn(topic, start)
            self.assertLessEqual({*library.online}, {*allowed.ONLINE})
            self.assertLessEqual({*library.places}, {*reference.PLACES})
        for where in reference.PLACES:
            self.assertIn(f"{where}: ", aurora_mcp.MORE["look_up"])

    def test_what_the_engine_offers_stands_in_its_page(self):
        page = (Path(shelf.__file__).resolve().parents[1] / "docs/ENGINE.md").read_text("utf-8")
        lost = lambda names: [name for name in names if not re.search(rf"`{re.escape(name)}[`(]", page)]
        self.assertGreater(len(shelf.HOOKS), 10)
        self.assertEqual(lost(shelf.HOOKS), [], "A hook has a line in docs/ENGINE.md: when it is called, with what, and an example")
        self.assertEqual(lost(f"bench.{name}" for name in vars(shelf.bench)), [], "So has everything that the server lends")
        given = lambda call: [name for name in inspect.signature(call).parameters if name != "self"]
        self.assertEqual(lost([*given(shelf.Library.__init__), *given(shelf.Library.tool), *shelf.Net._fields, *shelf.Place._fields]), [])
        table = page.split("## Hooks")[1].split("\n## ")[0]
        self.assertEqual({*re.findall(r"(?m)^\| `([\w.]+)` \|", table)}, {*shelf.HOOKS}, "A hook in that table is gone")
    def test_a_library_plans_the_rooms(self):
        """The last one counts, and without any the answer says so"""
        from land import Land
        land, drawn = mock.Mock(spec=Land), mock.Mock(rooms={1: {(0, 0)}}, said=["1 burrow"], extras=[])
        land.extras, nobody = [], [lambda *_: None] * 9
        with mock.patch.object(shelf, "PLANNERS", [shelf.Planner(None, *nobody), shelf.Planner(lambda land, words, box: words == "a burrow" and drawn, *nobody)]):
            Land._step(land, {"do": "rooms", "what": "a burrow"}, notes := [])
            self.assertEqual((notes, land.rooms), (["1 burrow"], {1: {(0, 0)}}))
        with mock.patch.object(shelf, "PLANNERS", []), self.assertRaisesRegex(ValueError, "No library that is here plans rooms"):
            Land._step(land, {"do": "rooms", "what": "a burrow"}, [])

    def test_a_library_makes_what_somebody_wears(self):
        """A Maker gets its sentence, and only that one; files and blueprints go along in one step"""
        rows, brought = [], []

        def made(some, tools):
            rows.append((some, tools.hak, tools.trying))
            return {"x.mdl": b"m"}, {"zz_shell.uti": b"u"}, [shelf.Thing(0, "zz_shell", "Shell", True, "Made a shell.")]
        with mock.patch.object(shelf, "MAKERS", [shelf.Maker(lambda name, text, own: "snail" in text, made)]), mock.patch.object(aurora_mcp, "own_files", dict), mock.patch.object(aurora_mcp, "module_haks", list), \
                mock.patch.object(aurora_mcp, "item_rows", list), mock.patch.object(aurora_mcp, "brought_in", lambda *a, **_: brought.append(a) or "In."):
            self.assertEqual(aurora_mcp.armed(["Boots", "armor: a snail shell"], "h")[:2], (["Boots", "armor: zz_shell"], ["Made a shell.", "In."]))
            self.assertEqual((rows, brought), ([([("", "a snail shell")], "h", False)], [("h", {"x.mdl": b"m"}, {"zz_shell.uti": b"u"})]))
            later = {}
            aurora_mcp.armed(["a snail shell"], "h", later, {"y.mdl": b"n"})
            self.assertEqual((later, brought[-1]), ({"zz_shell": b"u"}, ("h", {"x.mdl": b"m", "y.mdl": b"n"}, {})))
            crafted = aurora_mcp.crafted(["a snail shell"], "", "h")
            self.assertEqual(([one.code for one in crafted.things], crafted.of[0].code), (["zz_shell"], "zz_shell"))

    def test_a_library_sees_what_somebody_gets_by_its_name(self):
        """edit_blueprint(wears=["boots_night"]) went past what makes the clothes fit them, and make_person didn't"""
        asked, brought = [], []

        def before(person, gift, old, tools):
            asked.append((person.code, person.title, person.wears, gift, old))
            return person._replace(wears=["zz_coat", *person.wears]), {"x.mdl": b"m"}, {"zz_coat.uti": b"u"}, ["the coat shows it"]
        ida = {"FirstName": gff.CExoLocString(0xFFFFFFFF, {0: "Ida"}), "Tag": "IDA"}
        with mock.patch.object(shelf, "GIVERS", [shelf.Giver(None, None, None, None, before), shelf.Giver(None, None, None)]), mock.patch.object(shelf, "MAKERS", []), mock.patch.object(aurora_mcp, "own_files", dict), \
                mock.patch.object(aurora_mcp, "module_haks", list), mock.patch.object(aurora_mcp, "item_rows", list), mock.patch.object(aurora_mcp, "brought_in", lambda *a, **_: brought.append(a) or "In."):
            self.assertEqual(aurora_mcp.armed(["zz_boots"], "h", who=("IDA", lambda: ida))[:2], (["zz_coat", "zz_boots"], ["the coat shows it", "In."]))
            self.assertEqual((asked, brought), ([("ida", "Ida", ["zz_boots"], None, ida)], [("h", {"x.mdl": b"m"}, {"zz_coat.uti": b"u"})]))
            self.assertEqual(aurora_mcp.armed([], "h", who=("ida", lambda: 1 / 0)), ([], [], []))

    def test_things_of_one_step_have_names_of_their_own(self):
        with mock.patch.object(aurora_mcp, "module_haks", list):
            tools, taken = shelf.bench.made_for("no_such_hak", {"ice_boots.uti": b""}), {}
            for title in ("Ice Plate", "Ice Boots", "Ice Plate", "Frostguard Plate"):
                taken[f"{tools.code(title, taken)}.uti"] = b""
        self.assertEqual([*taken], ["ice_plate.uti", "ice_boots2.uti", "ice_plate2.uti", "plate.uti"])

    def test_no_picture_is_drawn_that_nobody_sees(self):
        """A wish is shown as a whole, on the page. What each of its steps would have beside its answer is not wanted then, and not once more after the yes"""
        with mock.patch.object(aurora_mcp, "module_haks", list):
            self.assertEqual([shelf.bench.made_for("no_such_hak", {}, trying=trying).pictures for trying in (False, True)], [True, False])
            with mock.patch.object(aurora_mcp, "calm", True):
                self.assertFalse(shelf.bench.made_for("no_such_hak", {}).pictures)
            asked, one = [], shelf.Person("bob", "Bob", "base", {}, [], 1, [], [])  # nor of what somebody will wear: he is drawn with it
            giver = shelf.Giver(None, None, None, None, lambda person, gift, old, tools: asked.append(tools.pictures) or (person, {}, {}, []))
            with mock.patch.object(shelf, "GIVERS", [giver]), mock.patch.object(aurora_mcp, "own_files", dict):
                aurora_mcp.prepared([one], [("a red cloak",)], {}, "no_such_hak")
            self.assertEqual(asked, [False])

    def test_words_of_a_library_hide_nobody(self):
        giver = shelf.Giver(lambda line, haks: (line.replace(" with a scar on the nose", ""), None), None, None, lambda line, names: ("Bob", "a scar") if line == "give Bob a scar" else None)
        with mock.patch.object(shelf, "GIVERS", [giver]), mock.patch.object(aurora_mcp, "item_rows", list), mock.patch.object(aurora_mcp.palette, "rows", lambda *_: []):
            who = aurora_mcp.are_people({}, ())
            self.assertEqual([bool(who(words)) for words in ("a dwarf with a scar on the nose", "a table with a scar on the nose", "a dwarf on the lid")], [True, False, False])
            self.assertEqual([aurora_mcp.called_in([line], name, {}) for line, name in (("give Bob a scar", ""), ("give Bob a scar", "Ann"), ("a cook", ""))],
                             [("Bob", ["a scar"]), ("Ann", ["give Bob a scar"]), ("", ["a cook"])])

    def test_a_preview_counts_with_the_new_row_of_a_table(self):
        """Somebody shall have number 9 of a table that so far only the preview knows"""
        before = aurora_mcp.terrain.over
        with aurora_mcp.tables_seen({"builds.2da": b"2DA V2.0\n\nLABEL\n0 none\n1 lizard\n", "x.mdl": b"m"}):
            self.assertEqual(aurora_mcp.creatures.row_of("builds", "LABEL", "1"), 1)
            self.assertNotIn("x.mdl", aurora_mcp.terrain.over)
        self.assertIs(aurora_mcp.terrain.over, before)

    def test_a_preview_shows_what_the_hak_has_from_another_module(self):
        """The tail was in the hak already, so nothing made it again, and in the preview it was missing"""
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(aurora_mcp, "DATA", Path(folder)), mock.patch.object(aurora_mcp, "module_haks", lambda: ["old"]), mock.patch.object(
                aurora_mcp.hakbox, "hak_path", lambda name: Path(folder) / f"{name}.hak"):
            for name in ("mine", "theirs"):
                (Path(folder) / f"{name}.hak").write_bytes(b"")
            with mock.patch.object(aurora_mcp.hakbox, "ours", lambda path: path.stem == "mine"):
                self.assertEqual([aurora_mcp.stage_for({}, {}, hak).haks for hak in ("mine", "theirs", "none", "OLD", "")], [("mine", "old"), *[("old",)] * 4])

    def test_no_library_sees_the_mark_of_what_somebody_says(self):
        """It would write the mark down with its words, and no file can hold one: nine steps of a hall failed over that"""
        said, seen = [], []
        line = dialogs.spoken("a noblewoman in crimson gown, says 'What a lovely feast!' and carries a fan", said)
        self.assertRegex(line, dialogs.MARK)

        def heard(words, haks):
            seen.append(words)
            return words.replace(" in crimson gown", ""), "crimson" in words
        with mock.patch.object(shelf, "GIVERS", [shelf.Giver(heard, None, None)] * 2):
            (left,), given = aurora_mcp.gifts_in([line], ())
            self.assertEqual(aurora_mcp.gifts_in(["a dwarf , with a beard"], ())[0], ["a dwarf , with a beard"])  # without a mark nothing is touched
        self.assertEqual(seen[:2], ["a noblewoman in crimson gown and carries a fan", "a noblewoman and carries a fan"])
        self.assertEqual((dialogs.taken(left, said), given), (("a noblewoman and carries a fan", ["What a lovely feast!"]), [(True, False)]))

    def test_what_a_word_stands_for_is_there_before_any_library_hears_the_line(self):
        """The horns of a people came into the line after the library for horns had heard it"""
        horns = shelf.Giver(lambda line, haks: (line.replace(", horns", ""), "horns" in line), None, None)
        people = shelf.Giver(lambda line, haks: (line, None), None, None, means=lambda line, haks: line + ", horns" * ("emberkin" in line))
        with mock.patch.object(shelf, "GIVERS", [horns, people]):
            self.assertEqual(aurora_mcp.gifts_in(["an emberkin smith", "a smith"], ()), (["an emberkin smith", "a smith"], [(True, None), (False, None)]))

    def test_the_next_copies_of_somebody_can_have_a_face_of_their_own(self):
        """A library says what the next copy has of its own. Without one, all are as their blueprint"""
        folk = shelf.Folk(*[None] * 5, lambda fields, nth, haks, files: {"Appearance_Head": fields["Appearance_Head"] + nth} if nth else {})
        guard, those = {"TemplateResRef": "guard", "Appearance_Head": 4, "Color_Hair": 1}, [{"TemplateResRef": "Guard"}, {"TemplateResRef": "wolf"}, {"TemplateResRef": "guard"}]
        with mock.patch.object(shelf, "FOLK", [folk]):
            self.assertEqual((shelf.own_face(those, guard), shelf.own_face([], guard)), ({"Appearance_Head": 6}, {}))
            self.assertEqual([shelf.face_given(guard | {"Appearance_Head": head}, guard) for head in (4, 6, 99)], [0, 2, 0])  # 99: chosen by hand, so it doesn't follow the blueprint
            twice = guard | {"xAppearance_Head": 4}  # the game counts the second number, so with only the first each had the face of the first, and a woman the head of a man, which she hasn't got
            self.assertEqual(shelf.own_face(those, twice), {"Appearance_Head": 6, "xAppearance_Head": 6})
            self.assertEqual(shelf.face_given(twice | {"Appearance_Head": 6}, twice), 2)  # one from before that was mended is still known
        some = folk._replace(another=lambda fields, nth, haks, files: [{}, {"Gender": 1}, {"Appearance_Head": 9}, {"Gender": 1, "Appearance_Head": 9}][nth % 4])
        with mock.patch.object(shelf, "FOLK", [some]):  # the third woman got the clothes of the first: both are women, and of the first nothing else is said
            self.assertEqual([shelf.face_given(guard | {"Gender": 0} | some.another({}, nth, (), {}), guard | {"Gender": 0}) for nth in range(4)], [0, 1, 2, 3])
        for none in ([], [folk._replace(another=None)]):
            with mock.patch.object(shelf, "FOLK", none):
                self.assertEqual((shelf.own_face(those, guard), shelf.face_given(guard | {"Appearance_Head": 6}, guard)), ({}, 0))

    def test_a_library_hears_of_each_step_that_was_made(self):
        """With the words that led to it, and what it does with them can't turn a step into a failure"""
        heard, one = [], {"number": 7, "yes": "yes, please", "wishes": ["a hall", "darker"]}
        call = SimpleNamespace(request_context=SimpleNamespace(meta={"wish": " a  king "}), session=SimpleNamespace(client_params=SimpleNamespace(client_info=SimpleNamespace(name="a-client"))))
        self.assertEqual((aurora_mcp.told_along(call), aurora_mcp.told_along(None)), (("a king", "a-client"), ("", "")))
        with mock.patch.object(shelf, "MADE", [lambda step: 1 / 0, heard.append]), mock.patch.object(aurora_mcp.recipes, "get", lambda number: one if number == 7 else None), \
                mock.patch.multiple(aurora_mcp, made_here=[], calling=aurora_mcp.told_along(call), fast_until=1):
            aurora_mcp.in_it_now([["place", {"area": "hall"}, {"name": "Barrel"}]], 7)
            aurora_mcp.in_it_now([["run_skill", {"name": "guard_post"}, {}]], again=False)
            self.assertEqual(aurora_mcp.made_here, [["place", {"area": "hall"}, {"name": "Barrel"}]])  # a script is no part of another one
        self.assertEqual(heard, [shelf.Made("place", {"area": "hall"}, {"name": "Barrel"}, ("a hall", "darker"), "yes, please", 7, True, "a-client"), shelf.Made("run_skill", {"name": "guard_post"}, {}, ("a king",), "", 0, True, "a-client")])

    def test_a_wish_is_counted_with_what_is_only_shown(self):
        """What the user has not said yes to yet is a part of the answer to their wish, and without their words nothing is counted"""
        ledger, before = aurora_mcp.demands.Ledger(), {"hall.git": b"1", "hall.are": b"1"}
        tables = []  # a rule of the game is in one that goes into a hak
        seen = lambda one, files, areas: tables.append([name for name in files if name.startswith("base")]) or ((aurora_mcp.demands.THERE, "") if files.get("hall.git") == b"2" and areas == ("hall",) else None)
        hears = lambda wish, so_far: [aurora_mcp.demands.Demand("a bell", "thing")] if "a bell" in wish else []
        with mock.patch.multiple(aurora_mcp.demands, HEARS=(hears,), WHOLE=(), CHECKS=(seen,)), mock.patch.multiple(aurora_mcp, ledger=ledger, calling=("", ""), told_once=("", 0), own_files=lambda: before, its_module=lambda: "a", open_wish=lambda: None):
            aurora_mcp.count_again()
            self.assertEqual(ledger.some, [])
            aurora_mcp.calling = "a bell", "a-client"
            aurora_mcp.count_again()
            self.assertEqual(ledger.some[0].state, aurora_mcp.demands.OPEN)
            aurora_mcp.open_wish = lambda: SimpleNamespace(changes={"hall.git": b"2"}, files={"baseitems.2da": b"3", "base.mdl": b"4"})
            aurora_mcp.count_again()
            self.assertEqual((ledger.some[0].state, ledger.some[0].area, tables), (aurora_mcp.demands.THERE, "hall", [[], ["baseitems.2da"]]))
            aurora_mcp.calling, aurora_mcp.told_once = ("", "a-client"), ("a bell", 4)  # an agent that told the words itself, while preview 4 was open
            for number, many in ((4, 1), (5, 0)):
                aurora_mcp.open_wish = lambda: SimpleNamespace(changes={"hall.git": b"2"}, files={}, number=number)
                self.assertEqual(len(aurora_mcp.count_again()), many)

    def test_what_libraries_know_of_a_module_is_told_when_it_opens(self):
        with mock.patch.object(aurora_mcp, "world_told", lambda: "\nA cold kingdom."), mock.patch.object(shelf, "OPENED", [lambda: "", lambda: 1 / 0, lambda: "Yesterday: a hall."]):
            self.assertEqual(aurora_mcp.known_of_it(), "\nA cold kingdom.\nYesterday: a hall.")

    def test_the_words_of_a_wish_stay_with_its_preview(self):
        with tempfile.TemporaryDirectory() as folder:
            kept_ = aurora_mcp.browser.Recipes(Path(folder, "shown.json"))
            for wish in ("a hall", "", "darker", "a hall"):
                kept_.add(1, "s1", "Hall", [["new_area", {}]], wish=wish)
            kept_.add(2, "s2", "Barrel", [["place", {}]])
            self.assertEqual((kept_.get(1)["wishes"], kept_.get(2).get("wishes")), (["a hall", "darker"], None))
            kept_.add(3, "s3", "Hall", [["new_area", {}]], asked=[{"words": "a hall", "state": "there"}])
            self.assertEqual((kept_.get(3)["asked"], "asked" in kept_.get(2)), ([{"words": "a hall", "state": "there"}], False))

    def test_the_second_of_one_step_sees_what_the_first_got(self):
        """Or two suits of armor for two people take the same number, and both wear half of each"""
        one, seen = shelf.Person("bob", "Bob", "base", {}, [], 1, [], []), []

        def before(person, gift, old, tools):
            table = tools.table("tails")
            seen.append((len(table.rows), sorted(tools.also)))
            aurora_mcp.hakbox.change_table(table, [{"row": "new", "set": {"LABEL": gift}}])
            return person, {f"{gift}.mdl": b"m", "tails.2da": table.data()}, {}, []
        first = lambda *_: aurora_mcp.hakbox.Table(b"2DA V2.0\n\nLABEL\n0 none\n")
        with mock.patch.object(shelf, "GIVERS", [shelf.Giver(None, None, None, None, before)]), mock.patch.object(aurora_mcp, "own_files", dict), mock.patch.object(aurora_mcp, "module_haks", list), mock.patch.object(aurora_mcp, "table_for", first):
            _, files, _ = aurora_mcp.prepared([one, one], [("long",), ("short",)], {}, "h")
        self.assertEqual(seen, [(1, []), (2, ["long.mdl", "tails.2da"])])
        self.assertEqual([row[0] for row in aurora_mcp.hakbox.Table(files["tails.2da"]).rows], ["none", "long", "short"])

    def test_two_things_of_one_step_with_the_same_title_are_two(self):
        """Or the first one wears what was made for the second"""
        one = shelf.Person("bob", "Bob", "base", {}, [], 1, [], [])

        def before(person, gift, old, tools):
            code = tools.code("Black Plate", {})
            return person._replace(wears=[code]), {}, {f"{code}.uti": gift.encode()}, []
        with mock.patch.object(shelf, "GIVERS", [shelf.Giver(None, None, None, None, before)]), mock.patch.object(aurora_mcp, "own_files", dict), mock.patch.object(aurora_mcp, "module_haks", list):
            crowd, _, prints = aurora_mcp.prepared([one, one], [("with spikes",), ("with runes",)], {}, "no_such_hak")
        self.assertEqual([prints[f"{person.wears[0]}.uti"] for person in crowd], [b"with spikes", b"with runes"])

    def test_a_library_helps_before_somebody_is_made(self):
        one = shelf.Person("bob", "Bob", "base", {"Skin": "red"}, [], 1, [], [])
        there = one._replace(code="ann", base="", ready=True)
        giver = shelf.Giver(None, None, None, None, lambda person, gift, old, tools: (person._replace(values=person.values | {"Tail": gift}, ready=False), {"t.mdl": b"t"}, {}, ["it has a tail"]))
        with mock.patch.object(shelf, "GIVERS", [giver]), mock.patch.object(aurora_mcp, "own_files", dict), mock.patch.object(aurora_mcp, "module_haks", list):
            crowd, files, prints = aurora_mcp.prepared([one, there, there._replace(named=True)], [("long",), (None,), ("short",)], {}, "h")
        self.assertEqual(([p.values.get("Tail") for p in crowd], crowd[1].ready, crowd[0].told, files, prints), (["long", None, "short"], True, ["it has a tail"], {"t.mdl": b"t"}, {}))

    def test_a_library_does_its_part_when_all_stand_there(self):
        """A picture of somebody can only be painted when they are dressed. The preview of a sentence shows what it will be"""
        asked, seen = [], []

        def after(people, hak):
            stand = [str(one["TemplateResRef"]).lower() for name, data in aurora_mcp.own_files().items() if name.endswith(".git") for one in module_check.load_gff(data)[0].get("Creature List", ())]
            asked.append(([(code, gift, title, None if old is None else str(old["FirstName"])) for code, gift, title, old in people], sorted(set(stand)), hak))
            return ["A scar for each."]
        scar = shelf.Giver(lambda line, haks: (line.replace(" with a scar", ""), "deep" if "scar" in line else None), lambda *_: [], lambda gift: "", None, None, after, lambda fields, gift, on: seen.append((creatures.called(fields), gift)))
        with mock.patch.dict(os.environ), paper.opened(test_smallgame.world()) as module, mock.patch.object(shelf, "GIVERS", [scar]):
            module.call("new_area", name="Hall", tileset="tkeep", width=5, height=5, rooms="an empty chamber")
            module.call("preview", what="King Aldric: a king with a scar\na cook")
            self.assertEqual((asked, seen), ([], [("King Aldric", "deep"), ("Cook", None)]))
            self.assertIn("A scar for each.", str(module.call("make_person", who="King Aldric: a king with a scar\na cook", area="Hall")))
            module.call("make_person", who="red hair", name="King Aldric")
        self.assertEqual(asked, [([("king_aldric", "deep", "King Aldric", None), ("cook", None, "Cook", None)], ["cook", "king_aldric"], "my_things"),
                                 ([("king_aldric", None, "King Aldric", "King Aldric")], ["cook", "king_aldric"], "my_things")])

    def test_what_a_library_writes_into_somebody_brings_its_files_and_reaches_who_stands_there(self):
        """A script in an event is nothing without its file. And who stood in the area already was brought up to date before the libraries had their turn: the blueprint had the script, and the one that players meet had not"""
        def give(fields, gift, files, haks, title):
            if gift:
                fields["ScriptSpawn"] = gff.ResRef("zz_deep")
            return []
        scar = shelf.Giver(lambda line, haks: (line.replace(" with a scar", ""), "deep" if "scar" in line else None), give, lambda gift: "",
                           needs=lambda fields: {"zz_deep.nss": b"void main() {}", "zz_deep.ncs": b"NCS V1.0"} if str(fields.get("ScriptSpawn")) == "zz_deep" else {})
        with mock.patch.dict(os.environ), paper.opened(test_smallgame.world()) as module, mock.patch.object(shelf, "GIVERS", [scar]):
            module.call("new_area", name="Hall", tileset="tkeep", width=5, height=5, rooms="an empty chamber")
            module.call("make_person", who="a cook", area="Hall")
            self.assertNotIn("zz_deep.ncs", aurora_mcp.own_files())
            module.call("make_person", who="red hair with a scar", name="Cook")
            files = aurora_mcp.own_files()
        there = [str(one["ScriptSpawn"]) for one in module_check.load_gff(files["hall.git"])[0]["Creature List"]]
        self.assertEqual((str(module_check.load_gff(files["cook.utc"])[0]["ScriptSpawn"]), there, files.get("zz_deep.ncs")), ("zz_deep", ["zz_deep"], b"NCS V1.0"))

    def test_the_file_for_the_user_explains_every_permission(self):
        with tempfile.TemporaryDirectory(dir=base.HOME) as folder, mock.patch.object(allowed, "FILE", Path(folder) / "permissions.txt"), mock.patch.object(allowed, "WORKSPACE", Path(folder) / "w"):
            allowed.started()
            text = allowed.FILE.read_text("utf-8")
            for what, net in allowed.ONLINE.items():
                self.assertIn(f"#   {net.line}\n", text)
                self.assertFalse(allowed.may_go_online(what))  # an example is no permission
                self.assertTrue(allowed.question_online("rain", what).endswith("Is that all right?"))


if __name__ == "__main__":
    unittest.main()
