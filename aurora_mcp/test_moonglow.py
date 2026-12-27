"""Tests of what look_up takes from Moonglow's documentation. The documentation is made up here, so it needn't be fetched"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import test_harness as base  # noqa: F401  first: it keeps the tests away from the user's own files

import aurora_mcp
import lookup
import moonglow
import reference
from mcp.server.mcpserver.exceptions import ToolError

FOUND = """---
type: Finding
title: Findings
---

# Findings

What they learned.

## Items and costs

### Created items are priced anew

`GetGoldPieceValue` straight after `CreateObject` equals the value
above, not the [stored](#x) `Cost`.

- **Checked:** engine, the log of `engine_item_cost.rs` (logged, not
  asserted).
- **Moonglow:** `mg_rules::price`.
- **Wiki:** says nothing about it.

### Lanterns

A lantern burns for:

- one hour in rain
- two hours in "dry" air

```
# this is no heading
```
"""


MANUAL = """# Findings

## Pictures

### What the framebuffer's copies hold

The client makes 5 copies of its picture and depth for the programs that read them. Whoever makes a copy of it once more pays for it in each frame.

### Talk tables as JSON

`nwn_tlk` writes the entries. How do the numbers tie in with a second table? They tie to the first one that has them.

### Challenge rating, as Aurora computes it

The formula takes the sum of all levels, a sum for the feats and a formula for each spell. An excel sheet shows it.

### A script that won't start

Fix it in the machine where it was compiled, for a washing out of its lines breaks it. The machine is named in its head.

### The whirligig chunk

A whirligig chunk holds four bytes, and the client reads none of them.

### A door that opens by itself

Place a door and it opens by itself if its state is 1.
"""
NOBODY = ("how do I tie a tie", "excel formula for a sum", "how do I fix my washing machine")  # nothing of ours answers these


def theirs(find):
    return find.where.startswith("Moonglow, ")


def told(question):
    """The passages that look_up finds for it, the best first"""
    return [find for _, find in aurora_mcp.found_here(question, aurora_mcp.looked_through())]


class Findings(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patch = mock.patch.object(reference, "HOME", Path(folder.name))
        patch.start()
        self.addCleanup(patch.stop)
        self.path = Path(folder.name) / moonglow.FOLDER / moonglow.FILES[0]

    def fetched(self, text=FOUND):
        self.path.parent.mkdir(parents=True)
        self.path.write_text(text, "utf-8", newline="\r\n")

    def test_they_never_stand_before_what_is_known_here_and_answer_nothing_that_nobody_knows(self):
        """With their manual there, "make 5 copies of it" was answered with what a graphics card copies, and "how do I tie a tie" had an answer at all"""
        questions = ("make 5 copies of it", "place a door", "how do I place a door that opens by itself", "how hard is a monster", "a script won't start", *NOBODY)
        before = {question: told(question) for question in questions}
        self.assertEqual([question for question, finds in before.items() if not finds], [*NOBODY])
        self.fetched(MANUAL)
        for question in questions:
            with self.subTest(question):
                finds = told(question)
                self.assertEqual(finds[:len(before[question])], before[question], "What is known here is told as if they weren't there")
                self.assertTrue(all(map(theirs, finds[len(before[question]):])))
                self.assertTrue(before[question] or not finds)

    def test_they_answer_what_only_they_know_and_what_is_asked_of_them(self):
        self.assertEqual(told("what is in the whirligig chunk"), [])
        self.fetched(MANUAL)
        self.assertEqual(told("what is in the whirligig chunk")[0].where, "Moonglow, The whirligig chunk")
        self.assertEqual(told("what does Moonglow say about a door that opens by itself")[0].where, "Moonglow, A door that opens by itself")
        for question in ("how do I install Moonglow", "check my module with Moonglow"):
            self.assertFalse(theirs(told(question)[0]), "What to do with it is told by our own page")

    def test_each_finding_stands_by_itself_with_how_it_was_checked(self):
        self.fetched()
        priced, lanterns = moonglow.findings()
        self.assertEqual(priced, ("Created items are priced anew", "`GetGoldPieceValue` straight after `CreateObject` equals the value above, not the stored `Cost`.\n- **Wiki:** says nothing about it.",
                                  "engine, the log of `engine_item_cost.rs` (logged, not asserted)."))
        self.assertEqual(lanterns[0], "Lanterns")
        self.assertIn("A lantern burns for:\n- one hour in rain\n- two hours in \"dry\" air", lanterns[1])
        self.assertIn("# this is no heading", lanterns[1])
        self.assertEqual(lanterns[2], "")

    def test_look_up_finds_it_by_plain_words_and_says_whose_it_is(self):
        self.fetched()
        said = aurora_mcp.look_up("are items priced when they are created", where="moonglow")
        self.assertTrue(said.startswith("## Created items are priced anew\n`GetGoldPieceValue`"), said)
        self.assertIn("\nHow it was checked: engine, the log of", said)
        self.assertIn("makers of Moonglow: https://github.com/jadzziaa/moonglow-toolset (GPLv3)", said)
        [found] = [one for one in moonglow.finds(None, None) if one.where == "Moonglow, Lanterns"]
        self.assertEqual(found.call, 'look_up("Lanterns", where="moonglow")')
        self.assertTrue(aurora_mcp.look_up("Lanterns", where="moonglow").startswith("## Lanterns\n"))
        self.assertIn("wrote nothing down about 'dragons'", aurora_mcp.look_up("dragons", where="moonglow"))
        self.assertIn(moonglow.finds, [one.__wrapped__ for one in lookup.FINDS if isinstance(one, lookup.Steady)])  # and so it is asked for each question

    def test_who_has_not_fetched_it_hears_how(self):
        self.assertEqual(moonglow.finds(None, None), [])
        with self.assertRaisesRegex(ToolError, "It is optional: .*git submodule update --init --depth 1 submodules/moonglow-toolset"):
            aurora_mcp.look_up("lanterns", where="moonglow")


@unittest.skipUnless((reference.HOME / moonglow.FOLDER / moonglow.FILES[0]).is_file(), "the submodule moonglow-toolset isn't there: git submodule update --init --depth 1 submodules/moonglow-toolset")
class TheirManual(unittest.TestCase):
    """The same with what they really wrote"""
    def test_it_changes_no_answer_of_ours(self):
        questions = ("make 5 copies of it", "place a door", "how do I make a shop", *NOBODY)
        found = {question: told(question) for question in questions}
        with mock.patch.object(reference, "HOME", Path("nowhere")):
            for question in questions:
                with self.subTest(question):
                    ours = told(question)
                    self.assertEqual(found[question][:len(ours)], ours)
                    self.assertTrue(ours or not found[question])

    def test_it_answers_what_nobody_else_knows(self):
        self.assertTrue(theirs(told("what does Moonglow say about the order of the points in a trigger's outline")[0]))


if __name__ == "__main__":
    unittest.main()
