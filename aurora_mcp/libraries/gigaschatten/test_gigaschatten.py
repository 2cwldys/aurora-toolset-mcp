"""Tests of what the library knows about Gigaschatten. Nothing of that module is needed for them, and nothing of it is in here: the parts are made up, with the plain English words that such things are called by"""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops", "encounters", "campaigns", "doors", "gamescripts", "persistent", "gigaschatten"))]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn import gff  # noqa: E402

import ownparts  # noqa: E402
import partcheck  # noqa: E402
import partwords  # noqa: E402
import readyparts  # noqa: E402
import shelf  # noqa: E402
import test_readyparts  # noqa: E402
from module_check import packed  # noqa: E402

if not shelf.SHELF:
    shelf.load()
KIT = next(kit for kit in readyparts.KITS if kit.title == "Gigaschatten")
SAYS_SO = {f"s{n}.nss": b"// Gigaschatten\nvoid main() { }" for n in range(8)}


def world():
    """Lantern Bay, the made-up world of the library persistent, in a module that says it is built with Gigaschatten. For kept results"""
    bay = test_readyparts.world()
    bench = test_readyparts.part("utp", "Workstation: Glass", "BAY_GLASS", {"Craft": 7}, OnUsed="s1", Useable=1)
    return bay._replace(module={**bay.module, **SAYS_SO, "bay_glass.utp": bench})


def part(name, *traits, kind="placeable"):
    return ownparts.Part(f"{name.lower()[:12]}.utp", kind, (name,), name.upper(), "", {"OnUsed": "x"}, (), (), frozenset(traits))


class Known(unittest.TestCase):
    def test_a_module_that_is_built_with_it(self):
        self.assertTrue(KIT.known(SAYS_SO))
        self.assertFalse(KIT.known({"s.nss": b"// as in Gigaschatten\nvoid main() { }", **{f"t{n}.nss": b"void main() { }" for n in range(9)}}))  # one word about it makes no module of it
        self.assertEqual(readyparts.topics_for({"t.nss": b"void main() { }"}), [*readyparts.TOPICS])

    def test_which_part_is_what(self):
        for one, title in ((part("Workstation: Glass"), "places to craft"), (part("Tombstone", "keeps"), "where one wakes up after death"), (part("Ambience: Swamp", "sets its area", "vanishes"), "the weather, sky and light of an area"),
                           (part("Arena Entry", kind="door"), "the arena"), (part("Well"), "the needs of the body"), (part("Oak Chest", "gives things", "holds things"), "treasure by its worth"),
                           (part("Trash Barrel", "holds things"), "what buys and what destroys things"), (part("Planar Portal", "takes one away"), "portals")):
            with self.subTest(one.name):
                self.assertEqual(readyparts.sorted_out({one.file: one}, readyparts.topics_for(SAYS_SO))[0][0][0].title, title)

    def test_a_portal_is_put_down_by_the_part_that_puts_it_into_the_list(self):
        """A portal placed as it is was in nobody's list, so no player could ever go there"""
        parts = {one.file: one for one in (ownparts.Part(f"{n}.utp", "placeable", (name,), "P", "", {"OnUsed": "x"}, (), (), frozenset({"takes one away"} if name.startswith("Planar") else {"vanishes"}))
                                           for n, name in enumerate(("Planar Portal", "Planar Portal Source", "Planar Portal Destination", "Startup: Register Portal", "Startup: Register Portal Destination")))}
        for said, name in (("a planar portal", "Startup: Register Portal"), ("a portal", "Startup: Register Portal"), ("a portal destination", "Startup: Register Portal Destination"), ("planar portal source", "Planar Portal Source")):
            with self.subTest(said):
                part, topic, others = readyparts.meant(partwords.Order(what=said), parts, readyparts.topics_for(SAYS_SO))
                self.assertEqual((part.name, topic.title), (name, "portals"))
                self.assertNotIn(part, others)

    def test_each_example_is_about_its_own_topic(self):
        for topic in (*KIT.topics, *readyparts.TOPICS):
            if topic.example:
                self.assertRegex(topic.example, topic.said)


class Checks(unittest.TestCase):
    def files(self, tags, **events):
        area = lambda tag: packed(gff.Struct(0xFFFFFFFF, Tag=gff.CExoString(tag), Name=gff.CExoLocString(gff.Dword(0xFFFFFFFF), {})), b"ARE ")
        ifo = packed(gff.Struct(0xFFFFFFFF, **{name: gff.ResRef(script) for name, script in events.items()}), b"IFO ")
        return {**SAYS_SO, "module.ifo": ifo, **{f"a{n}.are": area(tag) for n, tag in enumerate(tags)}, **{f"a{n}.git": packed(gff.Struct(0xFFFFFFFF), b"GIT ") for n in range(len(tags))}}

    def found(self, files):
        return [what for _, _, what in KIT.checks(partcheck.of_files(files), [])]

    def test_two_areas_with_one_tag(self):
        said = self.found(self.files(["HALL", "HALL", "CELLAR"]))
        self.assertIn("a0 and a1 have the same tag HALL", said[0])
        self.assertFalse([one for one in self.found(self.files(["HALL", "CELLAR"])) if "same tag" in one])

    def test_a_portal_that_nobody_can_choose(self):
        one = SimpleNamespace(area="a0", part=part("Planar Portal", "takes one away"), named="Planar Portal at (3, 4)")
        files = self.files(["HALL"])
        self.assertIn("in nobody's list", KIT.checks(partcheck.of_files(files), [one])[0][2])
        self.assertFalse([what for _, _, what in KIT.checks(partcheck.of_files(files), [one.__class__(**{**vars(one), "part": part("Planar Portal Source", "takes one away")})]) if "list" in what])

    def test_events_that_run_nothing(self):
        said = self.found(self.files(["HALL"], Mod_OnModLoad="s1", Mod_OnHeartbeat="s2"))
        self.assertIn("The module runs nothing at OnClientEnter, OnClientLeave, OnActivateItem", said[0])


class Credits(unittest.TestCase):
    def test_who_is_to_be_thanked_is_named(self):
        """The original creator first"""
        for file in ("LICENSE.txt", "guides/gigaschatten.md"):
            text = (HERE / file).read_text(encoding="utf-8")
            self.assertIn("original creator", text, file)
            first = [text.index(name) for name in ("Gigaschatten", "Mithreas", "Arelith")]
            self.assertEqual(first, sorted(first), file)


if __name__ == "__main__":
    unittest.main()
