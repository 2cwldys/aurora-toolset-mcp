"""Tests of helpers that draft beside the user's agent, and of tools that go on beside the others. The toolset and the game are made up"""
import asyncio
import threading
import time
import unittest
from unittest import mock

import test_harness as base  # first: it keeps the tests away from the user's own files

import aurora_mcp
import drafts
import progress
import shelf
import test_rehearsal


class Doors(unittest.TestCase):
    """One call at a time"""
    def test_the_agent_goes_first_and_a_helper_after_it(self):
        gate, order, helper = drafts.Gate(), [], drafts.Helper("helper 1", None)

        def one(name, as_helper=False):
            with helper.at_work() if as_helper else mock.MagicMock():
                with gate:
                    order.append(name)
                    time.sleep(0.05)
        with gate:
            some = [threading.Thread(target=one, args=("helper", True)), threading.Thread(target=one, args=("agent",)), threading.Thread(target=one, args=("agent",))]
            for thread in some[1:]:
                thread.start()
            while gate.first < 2:
                time.sleep(0.005)
            some[0].start()
            time.sleep(0.05)
        for thread in some:
            thread.join(60)
        self.assertEqual((order, gate.locked(), gate.first), (["agent", "agent", "helper"], False, 0))

    def test_a_helper_does_not_wait_for_ever(self):
        gate = drafts.Gate()
        gate.first, gate.PATIENCE = 1, 0.05
        with drafts.Helper("helper 1", None).at_work(), gate:
            self.assertTrue(gate.locked())

    def test_who_only_asks_does_not_wait(self):
        gate = drafts.Gate()
        with gate.if_free() as free:
            self.assertTrue(free and gate.locked())
        with gate, gate.if_free() as free:
            self.assertFalse(free)
        self.assertFalse(gate.locked())

    def test_steps_are_named_as_preview_takes_them(self):
        self.assertEqual([drafts.in_words(some) for some in ([], [3], [4, 5, 6, 9], [2, 1])], ["", "3", "4-6, 9", "1-2"])


class Helpers(test_rehearsal.Stage):
    """A helper calls the same tools through the same server, from a thread of its own"""
    def setUp(self):
        super().setUp()
        self.helper = drafts.Helper("helper 1", self.mod, ways="helper(1) waits for it.")

    def by_helper(self, name, /, helper=None, **given):
        out, helper = [], helper or self.helper

        def go():
            with helper.at_work():
                out.append(self.call(name, **given))
        thread = threading.Thread(target=go)
        thread.start()
        thread.join(120)
        return out[0]

    def drafted(self, name, /, **given):
        error, text, _ = self.by_helper(name, **given)
        self.assertFalse(error, text)
        return text

    def test_what_it_makes_joins_the_open_wish_as_its_part(self):
        self.camp()
        text = self.drafted("place", area="Goblin Camp", things=[{"what": "Barrel", "x": 5, "y": 35}])
        self.assertIn("SHOWN ONLY. NOTHING WAS MADE YET. Preview 1, step 4: place Barrel (Goblin Camp)", text)
        self.fine("place", area="Goblin Camp", things=[{"what": "Chair", "x": 9, "y": 35}])
        self.drafted("place", area="Goblin Camp", things=[{"what": "Chair", "x": 12, "y": 35}])
        self.assertEqual(self.helper.steps(aurora_mcp.open_wish()), [4, 6])
        self.fine("preview", number=1, drop="2")  # the agent took one out: the numbers are others now, its steps are the same
        self.assertEqual(self.helper.steps(aurora_mcp.open_wish()), [3, 5])
        self.assertEqual(self.helper.steps(None), [])
        self.untouched()

    def test_it_begins_a_wish_if_none_is_open_and_nothing_is_made_at_once(self):
        """Not even one barrel, not in fast mode, not for who wants no previews, and not because of a yes to something else"""
        self.enterContext(mock.patch.multiple(aurora_mcp, looks_first=lambda: False, agreed_until=time.time() + 99))
        self.assertIn("NOTHING WAS MADE YET. Preview 1: 1. place Barrel (area1)", self.drafted("place", area="area1", things=[{"what": "Barrel", "x": 5, "y": 15}]))
        self.assertIn("Preview 1, step 2", self.drafted("set_properties", what="area1", values={"Name": "New Yard"}))
        self.assertEqual(self.helper.steps(aurora_mcp.open_wish()), [1, 2])
        self.untouched()

    def test_tools_that_look_need_no_wish_and_no_window(self):
        for name, given, words in (("inspect_module", {}, "area1"), ("find_blueprints", {"kind": "placeable", "contains": "barrel"}, "Barrel"), ("guide", {"topic": "start"}, "preview")):
            self.assertIn(words, self.drafted(name, **given))
        self.assertIsNone(aurora_mcp.wish)
        self.untouched()

    def test_all_else_is_the_agents(self):
        for name, given in (("click", {"x": 5, "y": 5}), ("save_module", {}), ("open_module", {"module": "other"}), ("make_it", {"user_said": "yes"}), ("update_original", {"module": "t", "user_said": "yes"}), ("prefer", {"what": "preview", "choice": "off"}),
                            ("fast_mode", {"on": True}), ("world", {"says": "no elves"})):
            error, text, _ = self.by_helper(name, **given)
            self.assertEqual((error, "isn't for helpers" in text), (True, True), text)
        self.assertIn("You only look with preview", self.by_helper("preview", what="a red barrel")[1])
        self.assertIn("The settings of the module aren't for helpers", self.by_helper("set_properties", what="module", values={"Name": "Mine"})[1])
        self.untouched()

    def test_it_changes_only_its_own_areas(self):
        self.camp()
        mine = drafts.Helper("helper 1", self.mod, ["Orc Camp"])
        barrel = [{"what": "Barrel", "x": 5, "y": 15}]
        self.assertIn("Your task is only about Orc Camp. Leave Goblin Camp as it is.", self.by_helper("place", mine, area="Goblin Camp", things=barrel)[1])
        self.assertIn("Leave Goblin Camp as it is.", self.by_helper("set_properties", mine, what="Goblin Camp > BARREL", values={"Name": "Mine"})[1])
        self.assertIn("Call the new area 'Orc Camp', just so.", self.by_helper("new_area", mine, name="Orc Cave", tileset="thill", width=4, height=4)[1])
        self.assertFalse(self.by_helper("new_area", mine, name="Orc Camp", tileset="thill", width=4, height=4)[0])
        self.assertFalse(self.by_helper("place", mine, area="orccamp", things=barrel)[0])  # its file name means the same
        self.assertEqual(mine.steps(aurora_mcp.open_wish()), [4, 5])
        free = drafts.Helper("helper 2", self.mod)
        self.assertIn("Orc Camp is there already, in this preview. Go on in it", self.by_helper("new_area", free, name="Orc Camp", tileset="thill", width=8, height=8)[1])  # it would begin the other's area anew
        self.assertIn("6 x 6 tiles", self.by_helper("new_area", mine, name="Orc Camp", tileset="thill", width=6, height=6)[1])  # its own it may
        self.assertEqual(mine.steps(aurora_mcp.open_wish()), [4, 5])
        self.untouched()

    def test_nothing_is_made_before_it_has_finished(self):
        self.camp()
        with self.helper.at_work():
            pass
        with mock.patch.object(drafts, "busy", [self.helper]):
            error, text, _ = self.call("make_it", user_said="yes")
        self.assertEqual((error, "helper 1 is still at work on preview 1. helper(1) waits for it." in text), (True, True), text)
        self.assertEqual(drafts.busy, [])
        self.untouched()

    def test_it_ends_with_the_stop_key_and_with_the_module(self):
        self.fine("inspect_module")
        with mock.patch.object(self.drv, "module", self.dir / "other.mod"):
            self.assertIn("Your task has ended here", self.by_helper("inspect_module")[1])
        self.assertFalse(self.helper.stop.is_set())
        self.drv.halted = True
        self.assertIn("Your task has ended here", self.by_helper("inspect_module")[1])
        self.assertTrue(self.helper.stop.is_set())

    def test_what_the_user_says_is_for_their_agent(self):
        with mock.patch.object(aurora_mcp, "heard", lambda: "\n\nTHE USER SAYS: blue curtains"), mock.patch.object(shelf, "NEWS", [lambda: "helper 1 has made two steps", lambda: "", lambda: 1 / 0]):
            self.assertNotIn("THE USER SAYS", self.drafted("inspect_module"))
            text = self.fine("inspect_module")
            self.assertIn("THE USER SAYS: blue curtains", text)
            self.assertTrue(text.endswith("\nhelper 1 has made two steps"), text)
            self.assertNotIn("THE USER SAYS", self.by_helper("click", x=1, y=1)[1])


class Beside(test_rehearsal.Stage):
    """A tool that only thinks or waits"""
    def tool(self, do):
        """What the server makes of it, without registering it"""
        library = mock.Mock(tools=[shelf.Tool(do, (), False, False, False, "", (), beside=True)], sheet=lambda one: {"aurora": {"library": "lamps", "version": "1.0", "always": False}})
        self.addCleanup(aurora_mcp.mcp._tool_manager._tools.pop, do.__name__)
        aurora_mcp.tool(do, library)

    def test_it_waits_for_nobody_and_tells_how_far_it_is(self):
        def ponder(about: str):
            """Think about something."""
            progress.say(f"About {about}", 1, 2)
            if about == "nothing":
                raise ValueError("There is nothing to think about")
            return f"{about} is fine"
        self.tool(ponder)
        self.assertEqual(aurora_mcp.mcp._tool_manager.get_tool("ponder").parameters, {"properties": {"about": {"type": "string"}}, "required": ["about"], "type": "object"})
        heard = []

        async def far(*so_far):
            heard.append(so_far)

        async def go(about):
            async with base.Client(aurora_mcp.mcp) as client:
                answer = await client.call_tool("ponder", {"about": about}, progress_callback=far)
                return answer.is_error, answer.content[0].text
        with aurora_mcp.lock:  # the toolset is at work meanwhile
            self.assertEqual(asyncio.run(go("the inn")), (False, "the inn is fine"))
        self.assertEqual(heard, [(1.0, 2.0, "About the inn")])
        error, text = asyncio.run(go("nothing"))
        self.assertTrue(error and text.endswith("ValueError: There is nothing to think about"), text)
        with mock.patch.object(aurora_mcp, "heard", lambda: "\nTHE USER SAYS: hurry"):
            self.assertEqual(self.fine("ponder", about="the inn"), "the inn is fine\nTHE USER SAYS: hurry")
        with drafts.Helper("helper 1", self.mod).at_work():
            self.assertIn("ponder isn't for helpers", self.call("ponder", about="it")[1])


if __name__ == "__main__":
    unittest.main()
