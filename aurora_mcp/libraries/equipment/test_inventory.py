"""Tests of inventory.py: what somebody has on, laid out beside them as in the window of the game"""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
from nwn import gff
from PIL import Image

import armory
import aurora_mcp
import flags
import inventory
import paper
import scenes
import shelf
import slots
import test_outfits
from test_armory import few_bodies

shelf.load()


class Plan(unittest.TestCase):
    @few_bodies()
    def setUp(self):
        self.module = self.enterContext(paper.opened(test_outfits.world(), looks_first=True))
        self.module.call("new_area", name="The Armory", tileset="tkeep")

    def shown(self, what):
        """The scene of a preview, as the page reads it"""
        with few_bodies():
            self.module.call("preview", what=what)
        return json.loads(flags.file_of(aurora_mcp.page.folder, self.module.scenes[-1]).read_text("utf-8"))

    def test_each_place_says_what_lies_there(self):
        scene = self.shown("Tom: an old man in a commoner's tunic with boots with spurs and white gloves")
        plan = scene["plan"]
        places = {one["name"]: one for one in plan["places"]}
        self.assertEqual((plan["wide"], plan["high"]), slots.WINDOW)
        self.assertEqual({name: one.get("what") for name, one in places.items() if one.get("what")}, {"Body": "Tom's Clothes", "Feet": "Boots with Spurs", "Hands": "White Gloves"})
        self.assertRegex(" ".join(places["Feet"]["told"]), "Without magic .*Others see it only as the shins and feet of what is worn on the body")
        self.assertEqual(places["Head"]["told"], ['Nothing is here. Say to your agent: "a winged helmet".'])
        self.assertRegex(places["Feet"]["key"], r"^thing:\w+\.uti$")
        with Image.open(aurora_mcp.page.folder / places["Feet"]["picture"]) as look:
            self.assertEqual((look.format, look.mode, look.size), ("PNG", "RGBA", (64, 64)))  # two squares in each direction, and nothing of it is cut off

    def test_who_is_in_the_module_already_has_one_too(self):
        """The list of all there is shows them. The sword in their hand is the game's own, and a click shows it all the same"""
        self.shown("Tom: an old man in a commoner's tunic with boots with spurs and a longsword")
        with few_bodies():
            self.module.yes()
            plan = self.shown("the creature Tom")["plan"]
            places = {one["name"]: one for one in plan["places"] if one.get("what")}
            self.assertEqual({name: one["what"] for name, one in places.items()}, {"Body": "Tom's Clothes", "Feet": "Boots with Spurs", "Right hand": "Longsword"})
            told = []
            with mock.patch.object(aurora_mcp.page, "tell", lambda **what: told.append(what)):
                for name in ("Right hand", "Feet"):
                    aurora_mcp.hand.draw(places[name]["key"], "me")
        told = [one for one in told if "key" in one]  # beside that the list says that it is a new one
        self.assertEqual([one.get("lost") for one in told], [None, None])
        self.assertEqual([json.loads(flags.file_of(aurora_mcp.page.folder, one["picked"]).read_text("utf-8"))["title"] for one in told], ["Longsword", "Boots with Spurs"])

    def test_each_place_has_room_of_its_own(self):
        """Two places over one another would hide a picture, and one outside of the plan would never be seen"""
        wide, high = slots.WINDOW
        taken = {}
        for name, slot in slots.SLOTS.items():
            if slot.spot:
                x, y, w, h = slot.spot
                self.assertTrue(0 <= x and x + w <= wide and 0 <= y and y + h <= high, name)
                for a in range(round(x * 10), round((x + w) * 10)):
                    for b in range(round(y * 10), round((y + h) * 10)):
                        self.assertNotIn((a, b), taken, f"{name} lies over {taken.get((a, b))}")
                        taken[a, b] = name
        self.assertEqual(len(taken), wide * high * 100)
        self.assertEqual(sorted(sum(inventory.AROUND, ())), sorted(name for name, slot in slots.SLOTS.items() if slot.spot))  # in a wide window they stand around the figure, each once

    def test_only_who_wears_something_has_a_plan(self):
        """A wolf has no pockets, and the figure that shows a coat alone wears nothing else on purpose"""
        on = scenes.Stage(aurora_mcp.page.folder)
        self.assertIsNone(self.shown("a coat of black leather with spikes").get("plan"))
        self.assertIsNone(inventory.plan(on, {"Appearance_Type": gff.Word(181), "Equip_ItemList": gff.List([])}))


if __name__ == "__main__":
    unittest.main()
