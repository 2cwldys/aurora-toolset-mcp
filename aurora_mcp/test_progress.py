"""Tests of how far a long step is: who hears it, and what is told while a wish is made. The toolset and the game are made up"""
import asyncio
import unittest
from unittest import mock

import test_harness as base  # first: it keeps the tests away from the user's own files

import aurora_mcp
import progress
import test_rehearsal


class HowFar(unittest.TestCase):
    def test_who_listens_hears_it_and_nobody_else(self):
        told = []
        progress.say("into the dark", 1, 2)
        with progress.told_to(lambda *so_far: told.append(so_far)):
            progress.say("two  guards\nat the gate", 3, 12)
            with progress.told_to(None):
                progress.say("not this")
            progress.say("x" * 200)
        progress.say("nor this")
        self.assertEqual(told, [("two guards at the gate", 3, 12), ("x" * 117 + "...", 0, 0)])
        with progress.told_to(mock.Mock(side_effect=RuntimeError("the client is gone"))):
            progress.say("the work goes on")

    def test_the_numbers_of_a_call_only_grow(self):
        sent = []
        hear = progress.rising(lambda *one: sent.append(one))
        for words, done, total in (("a", 1, 3), ("waits", 0, 0), ("b", 2, 3), ("b again", 2, 3), ("c", 3, 3)):
            hear(words, done, total)
        self.assertEqual(sent, [(1, 3, "a"), (1.001, 3, "waits"), (2, 3, "b"), (2.001, 3, "b again"), (3, 3, "c")])


class Told(test_rehearsal.Stage):
    """What a client hears while it waits for a tool"""
    def test_a_wish_that_is_made_tells_each_step(self):
        self.camp()
        heard = []

        async def far(*so_far):
            heard.append(so_far)

        async def go():
            async with base.Client(aurora_mcp.mcp) as client:
                return (await client.call_tool("make_it", {"user_said": "yes"}, progress_callback=far)).content[0].text
        with mock.patch.multiple(aurora_mcp, made_so=lambda name, *_: [f"{name} done"], own_files=lambda: {}, at_once=lambda *_: (0, [])):
            self.assertIn("It is in ", asyncio.run(go()))
        self.assertEqual(heard, [(1, 3, "new area Goblin Camp"), (2, 3, "place Barrel, Barrel, Barrel, Barrel, Barrel (Goblin Camp)"), (3, 3, "place Chair, Chair (Goblin Camp)")])


if __name__ == "__main__":
    unittest.main()
