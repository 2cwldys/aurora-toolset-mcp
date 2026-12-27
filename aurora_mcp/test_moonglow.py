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


class Findings(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patch = mock.patch.object(reference, "HOME", Path(folder.name))
        patch.start()
        self.addCleanup(patch.stop)
        self.path = Path(folder.name) / moonglow.FOLDER / moonglow.FILES[0]

    def fetched(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text(FOUND, "utf-8", newline="\r\n")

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


if __name__ == "__main__":
    unittest.main()
