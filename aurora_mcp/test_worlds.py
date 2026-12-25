"""Tests of the palette of a user's world: what is kept, where it belongs, what tools take from it, and that a wish itself always counts more"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import allowed  # noqa: E402
import aurora_mcp  # noqa: E402
import furniture  # noqa: E402
import worlds  # noqa: E402


class Palette(base.WithToolset):
    def setUp(self):
        super().setUp()
        for each in (mock.patch.object(allowed, "WORKSPACE", self.dir / "workspace"), mock.patch.object(worlds, "named", [lambda: "north"]), mock.patch.object(worlds, "where", [lambda: ""])):
            each.start()
            self.addCleanup(each.stop)
        worlds.taken.clear()

    def test_each_line_finds_its_part(self):
        for text, part in (("a cold northern kingdom", "kind"), ("Theme: after the great flood", "kind"), ("it is a dark fantasy world", "kind"), ("guards wear black and silver", "people"), ("villagers are halflings", "people"),
                           ("nobles speak in an old-fashioned way", "people"), ("always dusk and fog", "light"), ("dark oak, black iron and deep red banners", "looks"), ("roofs are blue", "looks"),
                           ("large areas with winding roads", "areas"), ("deep pine forests", "areas"), ("bandits on the roads, undead below the castle", "monsters"), ("for levels 3 to 6", "level"), ("little magic", "level"),
                           ("no elves", "never"), ("never any bright colors", "never"), ("people: grey stone", "people")):
            with self.subTest(text):
                (line,) = worlds.lines_in(text)
                self.assertEqual(line.part, part)
        self.assertEqual([line.text for line in worlds.lines_in("no elves, no guns or bright colors")], ["elves", "guns", "bright colors"])  # each can be there alone
        self.assertEqual([line.text for line in worlds.lines_in("Please remember: in our world guards wear red.\n- villagers are poor; # nothing")], ["guards wear red", "villagers are poor"])

    def test_one_sentence_may_tell_of_many_things(self):
        """Most people, and most local models, say it all at once"""
        for text, lines in (
                ("a cold northern kingdom after a long war, guards wear black and silver, dark oak and iron, no elves, level 5 party of four",
                 ["kind: a cold northern kingdom after a long war", "people: guards wear black and silver", "looks: dark oak and iron", "never: elves", "level: level 5 party of four"]),
                ("in our world, guards wear black, silver and dark red, and nobles wear blue", ["people: guards wear black, silver and dark red", "people: nobles wear blue"]),
                ("guards wear black and the villagers are poor, hungry and afraid of the forest", ["people: guards wear black", "people: the villagers are poor, hungry and afraid of the forest"]),
                ("a gothic world, always foggy, for levels 3 to 6, no elves, guns or bright colors", ["kind: a gothic world", "light: always foggy", "level: for levels 3 to 6", "never: elves", "never: guns", "never: bright colors"]),
                ("small villages, winding roads and deep woods, bandits on the roads, undead below the castle", ["areas: small villages, winding roads and deep woods", "monsters: bandits on the roads, undead below the castle"]),
                ("no magic, always dusk, everybody is pale, tall and has red hair", ["never: magic", "light: always dusk", "people: everybody is pale, tall and has red hair"]),
                ("looks: gloomy, dark wood, foggy windows, people: tired and grey", ["looks: gloomy, dark wood, foggy windows", "people: tired and grey"]),
                ("in the harbor, roofs are blue, always foggy", ["[harbor] looks: roofs are blue", "[harbor] light: always foggy"]),
                ("an old empire, which is rich, has castles", ["kind: an old empire, which is rich, has castles"])):
            with self.subTest(text):
                self.assertEqual([f"{f'[{line.region}] ' if line.region else ''}{line.part}: {line.text}" for line in worlds.lines_in(text)], lines)
        with self.assertRaisesRegex(ValueError, "a wish for one thing"):
            worlds.change("north", "guards wear black, make a smithy by the gate")

    def test_the_new_line_takes_the_place_of_the_old(self):
        worlds.change("north", "guards wear black and silver\nguards carry halberds\nfor levels 3 to 6\nlittle magic")
        known, out = worlds.change("north", "the guards are always dressed in red")
        self.assertEqual([line.text for line in known.lines], ["guards carry halberds", "for levels 3 to 6", "little magic", "the guards are always dressed in red"])
        self.assertIn("Gone for the new one: people: guards wear black and silver", out)
        known, _ = worlds.change("north", "for levels 8 to 10")
        self.assertEqual(known.of("level"), ["little magic", "for levels 8 to 10"])
        known, out = worlds.change("north", "forget the guards")
        self.assertEqual(([line.part for line in known.lines], len(out)), (["level", "level"], 2))
        self.assertEqual(worlds.change("north", "forget the dragons")[1], ["Nothing about 'dragons' stood there, so nothing went"])
        self.assertFalse(worlds.change("north", "forget everything")[0])

    def test_a_wish_for_one_thing_is_no_rule_for_the_world(self):
        with self.assertRaisesRegex(ValueError, "a wish for one thing"):
            worlds.change("north", "guards wear black\nmake a guard in red armor")
        self.assertFalse(worlds.read("north"))  # and nothing of it was kept
        self.assertTrue(worlds.change("north", "make everybody pale")[0])

    def test_two_climates_are_asked_about(self):
        _, out = worlds.change("north", "a snowy kingdom\nareas: hot desert with dunes")
        self.assertRegex(" ".join(out), "don't have the same climate")
        self.assertEqual(worlds.now().climate(), "snow")
        self.assertEqual(worlds.change("south", "a snowy kingdom")[1], [])
        self.assertEqual(worlds.change("south", "hot desert with dunes", region="harbor")[1], [])  # there it may be another one

    def test_a_region_counts_only_there(self):
        worlds.change("north", "always sunny\nguards wear black")
        worlds.change("north", "fog and rain\nin the castle, guards wear gold", region="")
        worlds.change("north", "thick fog", region="Harbor")
        self.assertEqual((worlds.now("OldHarbor_2").light(False), worlds.now("Harbour Street").light(False)), ("thick fog, sunny, fog and rain", "sunny, fog and rain"))
        self.assertEqual([what for _, _, what, _ in worlds.now("castle_hall").sentences("people")], ["gold", "black"])  # what is closer comes first
        self.assertEqual([what for _, _, what, _ in worlds.now("mill").sentences("people")], ["black"])

    def test_light_inside_and_outside(self):
        worlds.change("north", "light: always dusk and fog; inside: warm candle light")
        worlds.change("north", "light: warm candle light inside")
        self.assertEqual((worlds.now().light(True), worlds.now().light(False)), ("warm candle light", "dusk and fog"))

    def test_style_of_furniture(self):
        for says, style in (("a kingdom in the north", ""), ("looks: rich and golden", "rich"), ("villagers are dwarves", ""), ("people are dwarves", "dwarf")):
            worlds.change("north", "forget everything")
            worlds.change("north", says)
            self.assertEqual(worlds.now().style(furniture.style_of), style, says)

    def test_what_never_belongs_there(self):
        worlds.change("north", "no elves\nno bright colors")
        for words, hit in (("an elven ranger", "elven"), ("two elves and a dwarf", "elves"), ("a dress in a bright color", "bright color"), ("a shelf", None), ("twelve guards", None), ("a bright lamp", None)):
            self.assertEqual([one for _, one in worlds.now().against(words)], [hit] if hit else [], words)

    def test_what_was_taken_is_told_once(self):
        worlds.change("north", "a snowy kingdom")
        self.assertEqual(worlds.told(), "")
        worlds.now().climate(), worlds.now().climate()
        self.assertEqual(worlds.told(), "The wish left this open, so it comes from the palette of the user's world: the climate from 'a snowy kingdom'. What a wish says itself counts more.")
        self.assertEqual(worlds.told(), "")

    def test_the_file_may_be_written_by_hand(self):
        path = worlds.path_of("north_agent.mod")
        self.assertEqual((path.name, worlds.path_of("../../x/evil?.mod").parent), ("north.txt", self.dir / "workspace" / "worlds"))  # the copy has the palette of the original
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\ufeff# mine\r\nTheme: vikings\r\nguards wear furs\r\n\r\n[Harbor]\r\nlight: fog\r\n", "utf-8")
        self.assertEqual(worlds.read("north").lines, [worlds.Line("kind", "vikings"), worlds.Line("people", "guards wear furs"), worlds.Line("light", "fog", "harbor")])
        self.assertEqual(worlds.World("x", worlds.read("north").lines).written(), "kind: vikings\npeople: guards wear furs\n[harbor]\nlight: fog")
        with self.assertRaisesRegex(ValueError, "at most"):
            worlds.change("north", "\n".join(f"guard number {n} wears red" for n in range(80)))
        self.assertEqual(len(worlds.read("north").lines), 3)

    def test_without_a_module_there_is_no_palette(self):
        with mock.patch.object(worlds, "named", [lambda: ""]):
            self.assertEqual((bool(worlds.now()), worlds.now().climate(), worlds.now().made_of("wood", "metal"), worlds.now().against("an elf")), (False, "", ["", ""], []))

    # ---- in the tools -----------------------------------------------------------------------------------------------------------
    def test_the_tool_keeps_tells_and_warns(self):
        with mock.patch.object(worlds, "named", [lambda: self.mod.stem]):
            self.assertIn("nothing about this world yet", self.call("world")[1])
            error, text, _ = self.call("world", says="a cold northern kingdom\nguards wear black\nno elves")
            self.assertFalse(error)
            self.assertIn("kind: a cold northern kingdom\npeople: guards wear black\nnever: elves", text)
            self.assertIn("guards wear black", self.call("world")[1])
            self.assertIn("guards wear black", aurora_mcp.world_told())
            self.assertTrue(self.call("world", says="make a guard in red")[0])
            self.assertIn("never 'elves'", aurora_mcp.in_the_world({"what": "an elven bard", "area": "mill"}, True))
            self.assertEqual(aurora_mcp.in_the_world({"area": "elves_wood", "what": "a bard"}, True), "")  # a name of something there is no wish
            self.assertEqual(aurora_mcp.in_the_world({"what": "an elven bard"}, False), "")  # who only looks makes nothing


if __name__ == "__main__":
    unittest.main()
