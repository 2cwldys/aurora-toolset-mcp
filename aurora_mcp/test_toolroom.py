"""Tests of the room that the tools take in every talk"""
import asyncio
import copy
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "local_agent")]
import find_game  # noqa: F401  must come before nwn.environ is used

import aurora_mcp
import shelf
import toolbox
import toolroom
import trials
from mcp.server.mcpserver.exceptions import ToolError

THEIRS = {one.do.__name__: name for name, library in shelf.SHELF.items() for one in library.tools}


def tool(name, text, *needs):
    return SimpleNamespace(name=name, description=text, parameters={"type": "object", "required": [*needs]} if needs else {"type": "object"})


def sent():
    return {one.name: one for one in asyncio.run(aurora_mcp.mcp.list_tools())}


class Room(unittest.TestCase):
    def test_each_budget_holds(self):
        """If this fails for the engine: details belong behind an empty line in the description, where guide(tool) finds them. If it fails for the libraries, even their shortest texts and
        their arguments are too much together: the message names who takes how much. One tool that takes a sentence needs less than one with ten arguments"""
        spent = {name: len(one.description) + len(json.dumps(one.input_schema, separators=(",", ":"))) for name, one in sent().items()}
        topics = {name: toolroom.named(library.guides) for name, library in shelf.SHELF.items()}
        spent["guide"] -= sum(topics.values())  # a new library with a guide shall not fill the engine's room
        ours = {name: many for name, many in spent.items() if name not in THEIRS}
        self.assertLessEqual(sum(ours.values()), toolroom.ENGINE, sorted(ours.items(), key=lambda one: -one[1])[:8])
        each = {**topics}
        for name, library in THEIRS.items():
            each[library] += spent[name]
        self.assertLessEqual(sum(each.values()), toolroom.LIBRARIES, f"Too long: {sorted(each.items(), key=lambda one: -one[1])}")
        self.assertLessEqual(toolroom.ENGINE + toolroom.LIBRARIES, 56_000)

    def test_the_last_step_leaves_out_what_the_arguments_say_anyway(self):
        """With campaigns, texts on the screen and rare finds there was no room left, though each of their texts was as short as can be"""
        lamp = tool("make_lamp", "Hang up a lamp.", "what", "area")
        self.assertEqual(toolroom.brief(lamp, toolroom.BARE), "Hang up a lamp. See guide.")
        lamp.parameters["properties"] = {"what": {"type": "string"}, "hak": {"default": "my_things", "type": "string"}}
        spent = toolroom.cost(lamp)
        self.assertEqual((toolroom.fitted([lamp], room=spent), lamp.parameters["properties"]["hak"]), ({}, {"default": "my_things", "type": "string"}))  # not before it is needed
        toolroom.fitted([lamp], room=spent - 10)
        self.assertEqual((lamp.parameters["properties"]["hak"], lamp.parameters["required"]), ({"type": "string"}, ["what", "area"]))
        self.assertLess(toolroom.cost(lamp), spent - 10)

    def test_what_free_names_hold_is_left_out_last_and_names_that_are_fixed_stay(self):
        """The forms of a few tools with ten arguments took as much room as five whole tools"""
        words = {"additionalProperties": {"type": "string"}, "type": "object"}
        form = {"properties": {"files": words, "doors": {"items": {"properties": {"x": {"type": "number"}, "additionalProperties": {"type": "string"}, "paint": words}, "required": ["x"], "type": "object"}, "type": "array"}}, "required": ["doors"]}
        self.assertEqual(toolroom.bare(form), {"properties": {"files": {"type": "object"}, "doors": {"items": {"properties": {"x": {"type": "number"}, "additionalProperties": {"type": "string"}, "paint": {"type": "object"}}, "required": ["x"],
                                                                                                                 "type": "object"}, "type": "array"}}, "required": ["doors"]})
        self.assertEqual(form["properties"]["files"], words)
        several = {"anyOf": [{"type": "string"}, {"type": "array", "items": {"type": "string"}}, {"type": "null"}], "description": "which"}
        self.assertEqual(toolroom.bare({"properties": {"which": several}})["properties"]["which"], {"type": ["string", "array", "null"], "items": {"type": "string"}, "description": "which"})
        for apart in ({"anyOf": [{"type": "string", "enum": ["all"]}, {"type": "integer"}]}, {"anyOf": [{"type": "array", "items": {"type": "string"}}, {"type": "array", "items": {"type": "number"}}]}):
            self.assertEqual(toolroom.bare({"properties": {"which": apart}})["properties"]["which"], apart)  # in one list it would say something else
        self.assertEqual(toolroom.bare({"properties": {"closed": {"additionalProperties": False, "type": "object"}}}), {"properties": {"closed": {"additionalProperties": False, "type": "object"}}})

    def test_the_name_of_the_hak_goes_last_of_all_and_is_heeded_as_before(self):
        """With the thirty-fifth tool of a library there was no room left. In which hak something lands is the one argument that nearly all of them have, and hardly anybody says it"""
        lamp, bell = tool("make_lamp", "Hang up a lamp.", "what"), tool("make_bell", "Cast a bell.", "what", "hak")
        for one in (lamp, bell):
            one.parameters["properties"] = {"what": {"type": "string"}, "hak": {"type": "string"}}
        with mock.patch.dict(toolroom.silent, clear=True):
            toolroom.fitted([lamp, bell], room=10)
            self.assertEqual(([*lamp.parameters["properties"]], [*bell.parameters["properties"]]), (["what"], ["what", "hak"]))  # what must be said stays
            self.assertEqual(toolroom.silent, {"make_lamp": ["hak"], "make_bell": []})
        left = [(name, one) for name, some in toolroom.silent.items() for one in some]
        self.assertGreater(len({one for _, one in left}), 1, left)  # with cutscenes the name of the hak was not enough any more: a code, a title, a repair
        for name, one in left:
            self.assertEqual(aurora_mcp.all_heard(name, {one: "my_own"}), ({one: "my_own"}, []))
        name = left[0][0]
        self.assertIn("LEFT OVER: level=5", aurora_mcp.all_heard(name, {"level": 5})[1][0])

    def test_a_short_text_says_what_for_and_what_it_needs(self):
        lamp = tool("make_lamp", 'Hang up a lamp (oil, gas. or none): "a red one. Over the door", as you like. More of it, and more.', "what", "area")
        self.assertEqual(toolroom.brief(lamp), 'Hang up a lamp (oil, gas. or none): "a red one. Over the door", as you like. Needs what, area. Rest: guide(\'make_lamp\').')
        self.assertLessEqual(len(toolroom.first_of("word " * 100)), toolroom.MOST + 1)
        self.assertEqual(toolroom.first_of("Set a building into a difficult place of a tileset (cliff, castle wall, water) as a new one of it", 75), "Set a building into a difficult place of a tileset.")
        self.assertEqual(toolroom.first_of("Makes a lamp that shines at night; " + "and then on and on " * 20), "Makes a lamp that shines at night.")

    def test_only_as_many_as_needed_are_shortened(self):
        some = [tool("a", "It makes one. " + "x" * 300), tool("b", "It makes two. " + "x" * 600), tool("c", "It makes three. " + "x" * 900), tool("d", "Short.")]
        before = [one.description for one in some]
        self.assertEqual(toolroom.fitted(some, room=5000), {})
        self.assertEqual([*toolroom.fitted(some, last={"c"}, room=1500)], ["b"])
        self.assertEqual([one.description == text for one, text in zip(some, before)], [True, False, True, True])
        self.assertEqual([*toolroom.fitted(some, last={"c"}, room=100 + sum(map(toolroom.cost, some[1::2])))], ["a", "c"])  # what is short stays, "b" had been cut before

    def test_the_tighter_it_is_the_closer_they_are_cut(self):
        """The longest first, always from the whole text, and no closer than there is need for"""
        text = "It makes a lamp of oak or iron for a wall, a table or the corner of a tavern, and it never goes out even in the rain: with one flame or with many, as you like it best. And more. " + "x" * 300
        some = [tool("long", text), tool("short", "It makes a bell. " + "x" * 300)]
        sizes = []
        for room in range(400, 100, -20):
            for one, whole in zip(some, (text, "It makes a bell. " + "x" * 300)):
                one.description = whole
            before = toolroom.fitted(some, room=room)
            self.assertEqual(before.get("long"), text)
            self.assertRegex(some[0].description, r"^It makes a lamp of oak or iron.*[.] (?:Rest: guide\('long'\)|See guide)[.]$")
            sizes.append(len(some[0].description))
        self.assertEqual(sizes, sorted(sizes, reverse=True))
        self.assertGreater(len({*sizes}), 3)
        self.assertEqual([one.description.partition(" See ")[2] for one in some], ["guide.", "guide."])  # its name goes last of all
        self.assertEqual(toolroom.brief(some[1], 60, "It makes a bell. And more."), "It makes a bell. Rest: guide('short').")

    def test_many_libraries_cost_little(self):
        some = [tool(f"make_{n}", f"Make thing number {n} from a sentence. " + "All about it. " * 30, "what") for n in range(25)]
        self.assertGreater(len(toolroom.fitted(some)), 9)
        self.assertLess(sum(map(toolroom.cost, some)), toolroom.LIBRARIES)


class Server(unittest.TestCase):
    """The real tools, all as short as they can get"""
    def setUp(self):
        manager = aurora_mcp.mcp._tool_manager
        self.known = {name: manager.get_tool(name) for name in THEIRS}
        for one in self.known.values():
            for patch in (mock.patch.object(one, "description", one.description), mock.patch.dict(one.meta["aurora"])):
                patch.start()
                self.addCleanup(patch.stop)
        for patch in (mock.patch.dict(aurora_mcp.MORE), mock.patch.dict(aurora_mcp.untold), mock.patch.object(aurora_mcp.toolroom.fitted, "__defaults__", ((), 0, 0))):
            patch.start()
            self.addCleanup(patch.stop)
        self.whole = {name: one.meta["aurora"].get("text", one.description) for name, one in self.known.items()}
        for name, one in self.known.items():
            one.description = self.whole[name]
        aurora_mcp.untold.clear()
        aurora_mcp.make_room()
        self.words = {name: text.partition("\nMore: guide(")[0] for name, text in self.whole.items()}

    def test_the_whole_text_is_one_step_away(self):
        self.assertGreater(len(aurora_mcp.untold), 8)
        for name in aurora_mcp.untold:
            self.assertLess(len(self.known[name].description), len(self.whole[name]))
            for need in needs if len(needs := self.known[name].parameters.get("required", ())) > 1 and "guide('" in self.known[name].description else ():  # else it stands in the form of the tool alone
                self.assertIn(need, self.known[name].description)
            self.assertIn(self.words[name], aurora_mcp.guide(name))

    def test_a_wrong_call_brings_the_whole_text_once(self):
        name = next(iter(aurora_mcp.untold))
        call = lambda: asyncio.run(aurora_mcp.mcp._tool_manager.call_tool(name, {"no_such": 1}, mock.Mock()))
        with self.assertRaises(ToolError) as first:
            call()
        self.assertIn(self.words[name], str(first.exception))
        with self.assertRaises(ToolError) as second:
            call()
        self.assertNotIn(self.words[name], str(second.exception))

    def test_what_a_tool_does_not_have_is_told(self):
        """grade(..., level=5) answered as if it had heeded the level: the check of the arguments leaves unknown keys out without a word, in a list, too"""
        for name, given, left in (("guide", {"topic": "pitfalls", "level": 5}, "LEFT OVER: level=5. guide has no level, so it was not heeded. It has: topic. Say it with one of these."), ("guide", {"topic": "pitfalls"}, ""),
                                  ("guide", {"topic": "pitfalls", "level": None, "more": {}, "permission": "yes", "_meta": {"wish": "a crypt"}}, "")):
            text = asyncio.run(aurora_mcp.mcp._tool_manager.call_tool(name, given, mock.Mock(), convert_result=True)).content[0].text
            self.assertEqual(text.split("\n")[0] if text.startswith("LEFT") else "", left)
        things = [{"what": "Barrel", "x": 1, "y": 2, "colour": "red"}, {"what": "Chest", "colour": "blue", "tag": "MINE"}]
        for given in (things, json.dumps(things)):  # a small model puts a list into quotation marks now and then
            call, lines = aurora_mcp.all_heard("place", {"area": "inn", "things": given})
            self.assertEqual((call["things"], len(lines)), (things, 1))
            self.assertIn("LEFT OVER: colour='red', 'blue'. place has no colour in things, so it was not heeded. It has: what, x, y, next_to", lines[0])
        steps = [{"tool": "place", "area": "inn", "things": things}, {"tool": "place", "area": "inn", "where": 1, "things": []}, {"action": "click", "x": 1, "y": 2}]
        self.assertEqual(len(aurora_mcp.all_heard("do_steps", {"steps": steps})[1]), 1)  # what isn't in a list is refused there, before anything is done
        self.assertEqual(aurora_mcp.all_heard("place", {"area": "inn", "things": [{"what": "Barrel", "room": 4}]}), ({"area": "inn", "things": [{"what": "Barrel in room 4"}]}, []))

    def test_a_local_agent_reads_whole_texts(self):
        name = next(iter(aurora_mcp.untold))
        self.assertEqual(toolbox.for_model(sent()[name])["function"]["description"][:60], self.whole[name][:60])
        self.assertNotIn("Rest: guide(", toolbox.for_model(sent()[name])["function"]["description"])

    def test_a_local_agent_chooses_as_before(self):
        """For each wish of its trials, and for one that opens each library, a model has the very same in front of it as with whole texts"""
        short = copy.deepcopy([*sent().values()])  # as they were sent
        for name, one in self.known.items():
            one.description = self.whole[name]
            one.meta["aurora"].pop("text", None)
        whole = [*sent().values()]
        self.assertGreater(sum(a.description != b.description for a, b in zip(short, whole)), 8)
        wishes = [words for talk in trials.TRIALS.values() for words, *_ in talk]
        self.assertGreater(len(wishes), 10)
        for words in wishes:
            boxes = [toolbox.Toolbox(tools) for tools in (short, whole)]
            for box in boxes:
                box.heard(words)
            self.assertEqual(boxes[0].shown, boxes[1].shown, words)
        for group in boxes[0].groups:
            said = [box.asked(group) for box in boxes]
            self.assertEqual((said[0], boxes[0].shown), (said[1], boxes[1].shown), group)


if __name__ == "__main__":
    unittest.main()
