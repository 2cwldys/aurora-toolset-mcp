"""Tests of wikisearch.py: look_up(where="wiki") names pages with their calls, from the list in this copy and, after a yes, from the one on the net.

    runtime\\python.exe aurora_mcp\\test_wikisearch.py
"""
import asyncio
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import allowed
import aurora_mcp
import findindex
import test_harness as base
import wikisearch
from mcp import Client
from mcp.types import ElicitResult

ROWS = [["Shops", "Shops", "Who sells what, from a sentence.", "shops merchants how do I sell swords", "", ["make_shop", "place"]], ["The smith", "Shops#the-smith", "in Shops", "", "", ["make_shop"]],
        ["Boats", "Boats", "Boats that lie on the water.", "ships harbor", "shape_terrain", ["place"]], ["Items", "Guide-items", "Magic items and shops.", "", "", []]]
NEW = ["Airships", "Airships", "Ships that fly over your village.", "zeppelin balloon", "", ["make_airship"]]


class Wiki(unittest.TestCase):
    def setUp(self):
        self.dir, self.asked, self.said = Path(self.enterContext(tempfile.TemporaryDirectory(dir=base.HOME))), [], json.dumps({"pages": [*ROWS, NEW]}).encode()
        wikisearch.here.cache_clear()
        self.addCleanup(wikisearch.here.cache_clear)
        for patch in (mock.patch.object(findindex, "index", return_value={"pages": ROWS}), mock.patch.object(aurora_mcp.online, "fetch", self.fetch), mock.patch.object(allowed, "FILE", self.dir / "permissions.txt"),
                      mock.patch.dict(wikisearch.kept, clear=True)):
            self.enterContext(patch)
        self.addCleanup(allowed.once.clear)

    def fetch(self, url, *_, what=None, **__):
        allowed.online(what)
        aurora_mcp.online.right(url, what)
        self.asked.append(url)
        if isinstance(self.said, Exception):
            raise self.said
        return self.said

    def look(self, question, *answers, **given):
        """-> (what the user was asked, the answer)"""
        async def do():
            asked, left = [], list(answers)

            async def user(_, params):
                asked.append(params.message)
                return ElicitResult(action="accept", content={"answer": left.pop(0)})
            async with Client(aurora_mcp.mcp, elicitation_callback=user) as client:
                return asked, "\n".join(part.text for part in (await client.call_tool("look_up", {"question": question, "where": "wiki", **given})).content if part.type == "text")
        return asyncio.run(do())

    def test_a_page_comes_with_the_call_it_needs(self):
        asked, text = self.look("who sells swords?")
        self.assertEqual((asked, self.asked), ([], []), "it is all here")
        self.assertRegex(text, r'\A- Shops: Who sells what, from a sentence\. https://github\.com/2cwldys/aurora-toolset-mcp/wiki/Shops\n    make_shop\(area="Village", .+\)\n    place\(.+\)')
        self.assertNotIn("the-smith", text, "each page once")
        self.assertIn("No page of the wiki is about that", self.look("zeppelin")[1])

    def test_the_newest_list_needs_a_yes_and_no_word_goes_out(self):
        asked, text = self.look("a zeppelin for Zorbaz", "Only now", web=True)
        self.assertEqual(len(asked), 1)
        self.assertRegex(asked[0], r"2cwldys\.github\.io.*No word of your question goes out")
        self.assertEqual(self.asked, [wikisearch.LIVE])
        self.assertRegex(text, r"- Airships: .*/wiki/Airships \(NEWER than this copy")
        self.assertNotIn("make_airship", text, "a tool that isn't here can't be called")
        self.look("a zeppelin", "Only now", web=True)
        self.assertEqual(len(self.asked), 1, "it is read once an hour")

    def test_a_no_and_a_silent_net_leave_what_is_here(self):
        asked, text = self.look("who sells swords?", "No", web=True)
        self.assertEqual((len(asked), self.asked), (1, []))
        self.assertRegex(text, r"(?s)\A- Shops: .*The newest list wasn't read: The user just said no")
        for wrong in (OSError("no answer"), b"<html>", b'{"pages": []}', b'{"pages": [[1, 2, 3, 4, 5]]}', b"[]"):
            self.said = wrong
            allowed.once.clear()
            with self.subTest(wrong):
                self.assertRegex(self.look("who sells swords?", "Only now", web=True)[1], r"(?s)\A- Shops: .*The newest list gave no answer")

    def test_a_yes_for_the_web_is_none_for_this_and_the_other_way_round(self):
        """Somebody who allowed the game's wiki, its forum and its list of faults has allowed these three"""
        allowed.go_online("lookup", True)
        self.assertEqual(len(self.look("a zeppelin", "Always", web=True)[0]), 1)
        self.assertEqual([allowed.may_go_online(one) for one in ("lookup", "wiki", "faults")], [True, True, False])
        self.assertEqual((allowed.ONLINE["lookup"].hosts, allowed.ONLINE["wiki"].hosts), (("nwn.wiki", "forums.beamdog.com", "api.github.com"), ("2cwldys.github.io",)))

    def test_a_test_that_opens_a_page_does_not_hang_on_the_docs(self):
        """What the page of a test writes for its search bar has no texts of the wiki, and a list with them is never taken for it"""
        with mock.patch.dict(os.environ, AURORA_STUDY="none"):
            self.assertEqual(findindex.pages(), {})
            without = findindex.state()
        with mock.patch.dict(os.environ, AURORA_STUDY=""):
            self.assertNotEqual(findindex.state(), without)

    def test_who_wants_nothing_from_the_web_is_not_asked(self):
        with mock.patch.object(aurora_mcp.settings, "of", lambda name: "offline"):
            asked, text = self.look("who sells swords?", web=True)
        self.assertEqual((asked, self.asked), ([], []))
        self.assertRegex(text, r"(?s)\A- Shops: .*wants nothing looked up on the web")

    def test_what_comes_from_the_net_is_only_taken_in_its_form(self):
        self.assertEqual(wikisearch.right({"pages": [["a", "b", "c", "d", "e"], ["a", "b"], "x", ["a", "b", "c", "d", "e", ["make_shop", "rm -rf", 5]], None, [1, "b", "c", "d", "e"]]}), [["a", "b", "c", "d", "e", []], ["a", "b", "c", "d", "e", ["make_shop"]]])

    def test_a_program_gets_the_pages_and_their_text(self):
        with mock.patch.object(findindex, "of_now", lambda _: json.dumps({"Shops": {"title": "Shops", "text": "All about shops."}})):
            got = json.loads(aurora_mcp.its_wiki("who sells swords?"))
            self.assertEqual((got["live"], got["pages"][0]["address"], got["pages"][0]["newer"]), (False, "Shops", False))
            self.assertRegex(got["pages"][0]["calls"][0], "^make_shop")
            self.assertEqual(json.loads(aurora_mcp.its_wiki("page shops"))["text"], "All about shops.")
            self.assertEqual(len(json.loads(aurora_mcp.its_wiki("all"))["pages"]), 4)
            self.assertIn("no page", json.loads(aurora_mcp.its_wiki("page Airships"))["trouble"])
            self.assertEqual(self.asked, [], "nobody allowed the net")
            allowed.go_online("wiki", True)
            self.assertTrue(json.loads(aurora_mcp.its_wiki("a zeppelin"))["pages"][0]["newer"])
            self.said = OSError("no answer")
            wikisearch.kept.clear()
            self.assertFalse(json.loads(aurora_mcp.its_wiki("who sells swords?"))["live"], "the site is away, and this copy answers")

    def test_a_newer_page_is_read_from_the_site_and_nothing_else(self):
        def fetch(url):
            self.asked.append(url)
            return self.said if url == wikisearch.LIVE else b"All about airships."
        with mock.patch.object(findindex, "of_now", lambda _: "{}"):
            self.assertEqual(wikisearch.page("Airships", fetch), ("Airships", "All about airships."))
            self.assertIsNone(wikisearch.page("../secret", fetch))
        self.assertEqual(self.asked, [wikisearch.LIVE, wikisearch.SITE + "wiki/Airships.md"])


if __name__ == "__main__":
    unittest.main()
