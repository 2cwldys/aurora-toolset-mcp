"""Tests of ships: when a ship is the place, what is on its deck and what below, and that it lies on the water. Neither the game nor the toolset is needed"""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used

import demands
import ready
import shelf
import terrain

if not shelf.SHELF:
    shelf.load()
import housing  # noqa: E402  the shelf knows where they stand
import insides  # noqa: E402
import ships  # noqa: E402

SHIP = "A merchant ship on the open sea. On the deck four benches stand. Below deck there is a hold with ten crates, and a cabin with a bed. A table is there."


class Ships(unittest.TestCase):
    def calls(self, wish):
        return {given["name"]: given for one in demands.heard(wish) for tool, given in ready.calls(demands.way(one)) if tool == "new_area"}

    def test_a_ship_with_a_deck_and_rooms_below_is_two_places(self):
        """All of a ship was one cabin, with the crew, the sea and the hold in it"""
        made = self.calls(SHIP)
        self.assertEqual([*made], ["Merchant Ship", "Below Deck"])
        self.assertEqual((made["Merchant Ship"]["tileset"], made["Below Deck"]["inside_of"], made["Below Deck"]["rooms"]), (ships.FILE, f"Merchant Ship > {ships.HULL}", "a cargo hold, a cabin"))
        there = {one.words: one.place for one in demands.heard(SHIP) if one.kind == "thing"}
        self.assertEqual(there, {"four benches": "Merchant Ship", "ten crates": "Below Deck", "a bed": "Below Deck", "A table": "Below Deck"})
        self.assertNotIn("place(", next(one.how for one in demands.heard(SHIP) if one.kind == "area"))  # nobody puts a house onto the sea when the way below is refused

    def test_one_turns_to_the_deck_and_below_again(self):
        wish = "A galleon at anchor. The deck: two chairs. In the hold: a chest. On deck there is a barrel, and below it a bench. At the bow stands a statue."
        at = ships.belongs(wish, "up", "down")
        self.assertEqual([at(wish.index(word)) for word in ("two chairs", "a chest", "a barrel", "a bench", "a statue")], ["up", "down", "up", "down", "up"])

    def test_a_sentence_that_only_comes_to_the_hold_leaves_the_others_on_deck(self):
        """All of the crew stood in the hold, for the first sentence ended there"""
        wish = "A schooner at sea: the deck, and below it a second area with a cabin and a hold. A captain waits. In the hold lie sacks. A rat sleeps. Three sailors at the rail sing. A cook snores."
        at = ships.belongs(wish, "up", "down")
        self.assertEqual([at(wish.index(word)) for word in ("a cabin", "A captain", "sacks", "A rat", "Three sailors", "A cook")], ["down", "up", "down", "down", "up", "down"])

    def test_not_every_ship_is_a_place(self):
        for wish in ("A harbor with a ship and three benches on the deck", "A ship with a captain's cabin and a cargo hold", "A village with a tavern and a deck of cards on the table", "Two men wait for a ship at anchor"):
            self.assertIsNone(ships.spoken_of(wish), wish)
        for name, words, roof in (("Pirate Ship", "a captain's cabin, two cabins, a galley", True), ("Pirate Ship", "", True), ("Deck of the Gull", "", False), ("The Gull", "the deck of a ship", False), ("Pirate Ship", "at anchor", False)):
            self.assertEqual(insides.fitting(name, words)[0] != ships.FILE, roof, (name, words))

    def test_what_lies_below_is_named(self):
        """new_area for a ship with its cabins: nothing up there can hold them, and whoever asked hears where they belong"""
        work = SimpleNamespace(tileset=None, heard="", set=lambda file: SimpleNamespace(interior=False, title="Sea Ships"))
        with mock.patch.object(housing.worlds, "now", lambda name: SimpleNamespace(climate=lambda: "")):
            file, wide, deep, rooms, _, _, told = housing.begun(work, "The Gull", "tss13", 0, 0, "the deck of a ship, a captain's cabin, two cabins and the hold", "")
            self.assertEqual((file, wide, deep, rooms, work.aboard), (ships.FILE, *ships.SIZE, "", True))
            self.assertIn(f"new_area(name=\"Below Deck\", inside_of=\"The Gull > {ships.HULL}\", rooms=\"a captain's cabin, two cabins, a cargo hold\")", told[0])
            self.assertEqual(housing.begun(work, "The Gull", "", 9, 10, "the deck of a ship", "")[:4], (ships.FILE, 9, 10, ""))

    def test_the_sea_around_it_is_water(self):
        """Its grounds are called Castle, City, Rural and Tropical, and whoever looked for the sea found none"""
        ground = dict(terrains=["Castle", "Rural"], tiles={0: [("castle", 0)] * 4, 1: [("rural", 0)] * 4}, models={0: "wet_1", 1: "wet_2"})
        with mock.patch.object(terrain, "is_wet", lambda models: all(name.startswith("wet") for name in models)):
            self.assertEqual(terrain.wet(SimpleNamespace(file="TSS13", **ground)), {"castle", "rural"})
            self.assertEqual(terrain.wet(SimpleNamespace(file="ttr01", **ground)), set())  # the models of a meadow may name water, too

    def test_the_ship_lies_on_the_water(self):
        paths = [["Ship.", "City", "Both", ships.HULL], ["Ship.", "City", "None", "Boat 1"], ["Ship.", "City", "None", ships.HULL]]
        placed, stands = [], []
        plan = SimpleNamespace(aboard=True, tileset=lambda area: SimpleNamespace(file="TSS13"), standing=lambda area: stands, shown=lambda area: "The Gull", furnish=lambda area, things: placed.extend(things) or ["OK: Boat 5"],
                               land=lambda area: SimpleNamespace(width=6, height=8, set=SimpleNamespace(entries=[{"path": path} for path in paths])))
        told = ships.launched(plan, "gull", "")
        self.assertEqual(placed, [{"kind": "building", "what": f"Ship. > City > None > {ships.HULL}", "x": 2, "y": 2}])  # no quay beside it, and water all around
        self.assertIn(f"The Gull > {ships.HULL}", told[1])
        self.assertEqual(ships.launched(plan, "gull", ""), [])  # only once
        plan.aboard, stands[:] = True, ["Boat 1"]
        self.assertEqual(ships.launched(plan, "gull", ""), [])


if __name__ == "__main__":
    unittest.main()
