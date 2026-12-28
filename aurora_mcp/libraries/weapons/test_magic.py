"""Tests of the magic in a sentence about a weapon. The tables are made up: GitHub has no game."""
import io
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from nwn import gff

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[2]), str(HERE.parents[1] / "rules")]
import find_game  # noqa: F401  must come before nwn.environ is used

import aurora_mcp  # noqa: F401  puts the libraries on their shelf
import itemeffects
import magic
import smithy
import trinkets
import creatures
import wardrobe
from module_check import load_gff, packed
from test_properties import Things


def sword():
    out = io.BytesIO()
    gff.write(out, gff.Struct(0xFFFFFFFF, BaseItem=gff.Int(1), TemplateResRef=gff.ResRef("a_sword"), ModelPart1=gff.Byte(11)), b"UTI ")
    return out.getvalue()


class Read(Things):
    def parts(self, sentence):
        rest, those = magic.taken(sentence)
        return rest, [one.own or one.plus or [tuple(part) for part in one.parts] or one.lost for one in those]

    def test_look_and_magic_are_told_apart(self):
        for sentence, rest, those in (("a longsword, +2, 1d6 cold damage", "a longsword, cold", [2, [(16, 7, 4, None)]]), ("a longsword with 1d6 cold damage and a red gem", "a longsword, cold, a red gem", [[(16, 7, 4, None)]]),
                                      ("Doomcleaver: a black battleaxe with a red glow, +3, 2d6 damage against elves", "Doomcleaver: a black battleaxe with a red glow", [3, [(18, 1, 5, 5)]]),
                                      ("a silver longsword that gives haste and is immune to fear, poison and disease", "a silver longsword", [[(35, 0, 0, None)], [(37, 5, 0, None), (37, 3, 0, None), (37, 4, 0, None)]]),
                                      ("a +2 longsword", "a longsword", [2]), ("a longsword +2", "a longsword +2", []), ("a longsword with a blue light", "a longsword with a blue light", []), ("a longsword with a red gem", "a longsword with a red gem", []),
                                      ("two daggers with 3 red gems", "two daggers with 3 red gems", [])):
            with self.subTest(sentence):
                self.assertEqual(self.parts(sentence), (rest, those))

    def test_what_the_game_has_no_strength_for_is_said(self):
        rest, (lost,) = self.parts("a longsword, 9d6 fire damage")
        self.assertEqual(rest, "a longsword, fire")  # it still looks like it
        self.assertRegex(lost, "no Damage Bonus of 9d6.*1d6 Damage.*A property of one's own")

    def test_a_name_ends_where_the_magic_begins(self):
        """"A longsword called Winterbite with 1d6 cold damage" was called "Winterbite with 1d6 cold damage", and had none"""
        self.there(self.one("Bone Splitter: a weapon property, 1d6 cold damage"))
        for name, short, more in (("Winterbite with Bone Splitter and +2", "Winterbite", "with Bone Splitter and +2"), ("Winterbite with 1d6 cold damage", "Winterbite", "with 1d6 cold damage"), ("Winterbite +2", "Winterbite +2", ""),
                                  ("Fire and Ice", "Fire and Ice", ""), ("Haste", "Haste", ""), ("Sword of Haste and Fury", "Sword of Haste and Fury", "")):
            self.assertEqual(magic.named(name), (short, more))

    def test_a_name_ends_where_its_look_begins(self):
        """"A longsword called Winterbite with a red glow" was called "Winterbite with a red glow", and had none"""
        for name, short, more in (("Winterbite with a red glow", "Winterbite", "with a red glow"), ("Winterbite with 1d6 cold damage and a red glow", "Winterbite", "with 1d6 cold damage and a red glow"),
                                  ("Lady with a Lamp", "Lady with a Lamp", ""), ("Dusk and a red glow", "Dusk and a red glow", "")):
            self.assertEqual(magic.named(name, looks=lambda words: words == "a red glow"), (short, more))

    def test_magic_alone_changes_no_look(self):
        """"+3 and haste" said to a black longsword made a plain one of it"""
        rows = [{"path": ["Weapons", "Longsword"], "resref": "a_sword", "tab": "Standard"}]
        own = {"a_sword.uti": sword()}
        self.enterContext(mock.patch.object(wardrobe, "base_items", lambda haks=(): {1: {"label": "longsword", "ItemClass": "WSwLs", "ModelType": "2"}}))
        for step, looks in (("+3 and haste", {"main": "black"}), ("with haste", {"main": "black"}), ("regenerates 2", {"main": "black"}), ("with haste and a red gem", {"main": "black", "gem": "red"}), ("+1 and gold", {"main": "gold"}),
                            ("with quuxes", {"main": "black"})):
            with self.subTest(step):
                self.assertEqual(smithy.steps_of(f"a black longsword | {step}", rows, own)[-1].looks, looks)
        self.assertIsNone(smithy.changed(smithy.understood("a black longsword", rows, own), "with quuxes", rows, own))  # so make_thing says that it didn't understand, and changes nothing

    def test_a_property_that_somebody_made(self):
        self.there(self.one("Elemental Bane: a weapon property with a choice of fire, cold or acid, 1d4/1d6 damage"))
        for said, own in (("elemental bane", ("Elemental Bane", "", "")), ("Elemental Bane fire 1d6", ("Elemental Bane", "Fire", "1d6")), ("Elemental Bane (cold, 1d4)", ("Elemental Bane", "Cold", "1d4")), ("Elemental Bane > Acid", ("Elemental Bane", "Acid", ""))):
            rest, those = self.parts(f"a longsword, {said}")
            self.assertEqual((rest, those), ("a longsword", [own]), said)


class On(Things):
    def put(self, sentence, item):
        said = magic.put_on(item, magic.taken(sentence)[1])
        return said, [(int(one["PropertyName"]), int(one["Subtype"]), int(one["CostValue"])) for one in item.get("PropertiesList", ())]

    def test_it_is_on_the_thing(self):
        self.there(self.one("Elemental Bane: a weapon property with a choice of fire, cold or acid, 1d4/1d6 damage"))
        sword = {"BaseItem": 1}
        said, has = self.put("a longsword, +2, 1d6 cold damage, Elemental Bane fire 1d6", sword)
        self.assertEqual(has, [(6, 0, 2), (16, 7, 4), (88, 0, 2), (16, 10, 4)])  # with all that its property brings along
        self.assertEqual(said, ["Its magic: Enhancement Bonus [+2]; Damage Bonus : Cold [1d6 Damage]; Elemental Bane : Fire [1d6]; Damage Bonus : Fire [1d6 Damage]"])
        self.assertEqual(self.put("a longsword, +3, Elemental Bane fire 1d4", sword)[1], [(16, 7, 4), (6, 0, 3), (88, 0, 1), (16, 10, 3)])  # said again it is another strength, and not both
        self.assertIn("Cost", sword)

    def test_what_a_thing_cant_have_is_said(self):
        self.there(self.one("Elemental Bane: a weapon property with a choice of fire, cold or acid, 1d6 damage"))
        ring = {"BaseItem": 2}
        said, has = self.put("a ring, 1d6 cold damage, +4 lore, elemental bane", ring)
        self.assertEqual(has, [(52, 0, 4)])
        self.assertEqual(len(said), 3)
        self.assertRegex(said[1], "^Not used: '1d6 cold damage': the game has no Damage Bonus for this kind of thing")
        self.assertRegex(said[2], "^Not used: 'elemental bane': ")
        said, has = self.put("a longsword, elemental bane", {"BaseItem": 1})
        self.assertEqual(has, [])
        self.assertRegex(said[0], "elemental bane.*needs one of these after it: Acid; Cold; Fire")


class Trinkets(Things):
    """"A ring that gives +4 to Lore" was made as a ring of stone, 1 m wide, that lies in the scenery"""
    def test_what_is_worn_and_has_powers_is_told_from_what_stands_somewhere(self):
        for sentence, what in (("a ring that gives +4 to Lore", "ring"), ("a golden ring, +4 lore", "ring"), ("an amulet of +4 lore", "amulet"), ("gloves of haste", "gloves"), ("a stone ring 2 m wide", None),
                               ("a ring of stones with 3 candles", None), ("a longsword, +4 lore", None), ("a ring", None)):
            with self.subTest(sentence):
                its = trinkets.meant(sentence)
                self.assertEqual(its and its[0], what)

    def test_it_is_an_item_with_that_power(self):
        ring = gff.Struct(0xFFFFFFFF, BaseItem=gff.Int(2), LocalizedName=creatures.text("Silver Ring"), PropertiesList=gff.List([]))
        tools = SimpleNamespace(haks=(), own={}, opened=lambda data: load_gff(data)[0], packed=packed, code=lambda title, taken=(): "ring_lore")
        with mock.patch.object(wardrobe, "blueprint", lambda *_: ring), mock.patch.object(trinkets.outfits, "claims", lambda sentence: False):
            files, blueprints, (thing,) = trinkets.made([("", "a ring that gives +4 to Lore")], tools)
            tools.own = blueprints
            again = trinkets.made([(thing.title, "a ring that gives +2 to Lore")], tools)[2][0]
        item = load_gff(blueprints["ring_lore.uti"])[0]
        self.assertEqual((files, thing.kind, thing.title, thing.fresh, [(int(one["PropertyName"]), int(one["CostValue"])) for one in item["PropertiesList"]]), ({}, "item", "Ring of Lore", True, [(52, 4)]))
        self.assertEqual((again.code, again.fresh), ("ring_lore", False))
        self.assertEqual(len(ring["PropertiesList"]), 0)  # the game's own stays as it is


if __name__ == "__main__":
    unittest.main()
