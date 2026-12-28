"""Tests of examples.py: each tool has a call as its example, and each example fits what the tool takes.

    runtime\\python.exe aurora_mcp\\test_examples.py
"""
import time
import unittest

import aurora_mcp
import examples


class Examples(unittest.TestCase):
    def test_each_tool_has_one_and_it_fits(self):
        """What stands on the wiki is what somebody tries first"""
        there = {one.name: one for one in aurora_mcp.mcp._tool_manager.list_tools()}
        self.assertEqual(set(examples.takes()), set(there), "the tools read off the source are those of the server")
        self.assertEqual(sorted(set(there) - set(examples.of_tools())), [], "without an example: write one into examples.txt")
        for name, call in examples.of_tools().items():
            with self.subTest(call):
                said, given = examples.called(call)
                self.assertEqual(said, name)
                self.assertIsNotNone(given, "it isn't said in full")
                there[name].fn_metadata.arg_model.model_validate(given)

    def test_no_line_is_written_for_nothing(self):
        lines = [line for line in examples.OWN.read_text("utf-8").splitlines() if line and not line.startswith("#")]
        names = [found[0] if (found := examples.called(line)) else line for line in lines]
        self.assertEqual([name for name in names if names.count(name) > 1 or name not in examples.takes()], [])
        self.assertEqual([line for line in lines if line not in examples.of_tools().values()], [], "too long to be shown")

    def test_calls_are_read_as_agents_write_them(self):
        self.assertEqual(examples.called('open_module("Mill", create=true)'), ("open_module", {"module": "Mill", "create": True}))
        self.assertEqual(examples.called('place("Mill", [{"kind": "placeable", "what": "Well", "x": 1.5, "y": -2}])'), ("place", {"area": "Mill", "things": [{"kind": "placeable", "what": "Well", "x": 1.5, "y": -2}]}))
        for half in ('place("Mill", [...])', "place(area, things)", 'place("Mill", ...)', 'place("Mill", wrong=1)', 'place("Mill"', 'place("a", [], 1, 2, 3, 4, 5, 6)', "make_thing(what=\"a\" * 9)"):
            self.assertEqual(examples.called(half), (half.split("(")[0], None), half)
        for other in ("print(1)", "GetFirstPC()", "place", "a well", "", "__import__('os')"):
            self.assertIsNone(examples.called(other), other)

    def test_the_calls_of_a_page(self):
        page = 'Say `place("Mill", [...])` or `look()`, not `GetFirstPC()`.\n\n```python\nnew_area(name="Inn")\nreview_area(area="Inn")\n```\n\n```\nmake_quest(\n    what="a ring")\n```\nand `look()` once more.'
        self.assertEqual(examples.in_text(page), [('place("Mill", [...])', "place", None), ("look()", "look", {}), ('new_area(name="Inn")', "new_area", {"name": "Inn"}), ('review_area(area="Inn")', "review_area", {"area": "Inn"}),
                                                  ('make_quest(\n    what="a ring")', "make_quest", {"what": "a ring"})])

    def test_who_opens_a_page_does_not_wait_for_it(self):
        examples.tools.cache_clear()
        began = time.process_time()
        examples.tools()
        self.assertLess(time.process_time() - began, 3, "it is read each time that a page of ours starts")


if __name__ == "__main__":
    unittest.main()
