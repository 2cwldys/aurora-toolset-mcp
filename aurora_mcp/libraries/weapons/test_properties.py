"""Tests of own properties of things. The tables are made up: GitHub has no game."""
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[2]), str(HERE.parents[1] / "rules")]  # the engine, and the tests of the library that this one works with
import find_game  # noqa: F401  must come before nwn.environ is used

import aurora_mcp  # noqa: F401  puts the libraries on their shelf
import hakbox
import itemeffects
import palette
import properties
import reckoning
import rulebench
import rules
import test_callings
import tilebook
from test_spellbook import table

SAID = {}  # {number: words} of the texts here


def said(words):
    """The number of a text of the small game"""
    return next((n for n, one in SAID.items() if one == words), None) or SAID.setdefault(max(SAID, default=4999) + 1, words) and max(SAID)


def named(columns, *names, **more):
    """A table whose rows have these names, None for one without. more: {column: {row: what stands there}}"""
    return table(["Name", "Label", "Cost", *columns], [{"Name": said(name) if name else None, "Label": name and name.replace(" ", "_"), "Cost": "1", **{c: cells.get(n) for c, cells in more.items()}} for n, name in enumerate(names)])


EFFECTS = {0: ("Ability Bonus", "iprp_abilities", 1), 1: ("AC Bonus", None, 2), 4: ("AC Bonus vs. Race", "racialtypes", 2), 6: ("Enhancement Bonus", None, 2), 16: ("Damage Bonus", "iprp_damagetype", 4),
           17: ("Damage Bonus vs. Alignment", "iprp_aligngrp", 4), 18: ("Damage Bonus vs. Race", "racialtypes", 4), 20: ("Damage Immunity", "iprp_damagetype", 5), 26: ("Darkvision", None, 0), 27: ("Decreased Ability", "iprp_abilities", 21),
           29: ("Decreased Skill", "skills", 21), 35: ("Haste", None, 0), 37: ("Immunity", "iprp_immunity", 0), 48: ("On Hit", "iprp_onhit", 24), 51: ("Regeneration", None, 2), 52: ("Skill Bonus", "skills", 25), 63: ("Only For", "classes", 0),
           67: ("Vampiric Regeneration", None, 2), 74: ("Massive Criticals", None, 4), 82: ("On Hit Cast Spell", "iprp_onhitspell", 26)}
ALLOWED = {"0_Melee": {*EFFECTS}, "1_Ranged": {*EFFECTS} - {6, 16, 17, 18, 48, 67, 82}, "3_Staves": {*EFFECTS} - {67}, "6_Arm_Shld": {*EFFECTS} - {6, 16, 17, 18, 48, 67, 74}, "16_Misc": {*EFFECTS} - {6, 16, 17, 18, 48, 67, 74, 82}}
PLUS = [None, *(f"+{n}" for n in range(1, 13))]


def world():
    """The same as a whole small game, for kept results"""
    small = test_callings.world().with_files(game(0))
    calls = b"""itemproperty GetFirstItemProperty(object oItem);
itemproperty GetNextItemProperty(object oItem);
itemproperty ItemPropertyCustom(int nType, int nSubType=-1, int nCostTableValue=-1, int nParam1Value=-1);
int Get2DARowCount(string s2DA);
int GetIsItemPropertyValid(itemproperty ipProperty);
int GetItemPropertyCostTableValue(itemproperty iProp);
int GetItemPropertySubType(itemproperty iProperty);
int GetItemPropertyType(itemproperty ip);
object GetPCItemLastEquipped();
void AddItemProperty(int nDurationType, itemproperty ipProperty, object oItem, float fDuration=0.0f);
"""
    known = small.files["nwscript.nss"]
    more = [row for row in calls.splitlines(True) if re.search(rb"\w+\(", row)[0] not in known]  # said twice, none after it is understood
    return small.with_files({"nwscript.nss": known + b"".join(more)})._replace(texts={**small.texts, **SAID})


def game(first=0x1000000):
    files = test_callings.game(first)
    about = lambda n: dict(zip(("Name", "SubTypeResRef", "CostTableResRef"), (said(EFFECTS[n][0]), *EFFECTS[n][1:]))) | {"Label": EFFECTS[n][0].replace(" ", ""), "Cost": 1, "Param1ResRef": 0 if n in (17, 18) else None} if n in EFFECTS else {}
    costs = {1: "bonus", 2: "melee", 4: "damage", 5: "immune", 21: "less", 24: "hard", 25: "skill", 26: "level"}
    return files | {f"{name}.2da": data for name, data in {
        "itempropdef": table(["Name", "Label", "SubTypeResRef", "Cost", "CostTableResRef", "Param1ResRef", "GameStrRef", "Description"], [about(n) for n in range(88)]),
        "itemprops": table([*ALLOWED, "StringRef", "Label"], [{c: 1 for c, those in ALLOWED.items() if n in those} | {"Label": n} if n in EFFECTS else {} for n in range(88)]),
        "iprp_costtable": table(["Name", "Label", "ClientLoad"], [{"Name": f"C_{costs[n]}".upper(), "Label": costs[n]} if n in costs else {"Name": "C_BONUS", "Label": n} for n in range(31)]),
        "iprp_paramtable": table(["Name", "Lable", "TableResRef"], [{"Name": said("Type"), "TableResRef": "iprp_damagetype"}, {"Name": said("Duration"), "TableResRef": "iprp_onhitdur"}]),
        "c_bonus": named((), *PLUS), "c_melee": named((), *PLUS), "c_skill": named((), *PLUS), "c_less": named((), None, "-1", "-2", "-3"), "c_level": named((), *(f"Level {n}" for n in range(1, 11))),
        "c_damage": named((), None, "1 Damage", "2 Damage", "1d4 Damage", "1d6 Damage", "2d6 Damage"), "c_immune": named((), None, "25% Immunity", "50% Immunity"), "c_hard": named((), "DC=14", "DC=16", "DC=18"),
        "iprp_abilities": named((), "Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma"), "iprp_aligngrp": named((), None, "Neutral", "Lawful", "Chaotic", "Good", "Evil"),
        "iprp_damagetype": named((), "Bludgeoning", "Piercing", "Slashing", None, None, "Magical", "Acid", "Cold", "Divine", "Electrical", "Fire", "Negative Energy", "Positive Energy", "Sonic"),
        "iprp_immunity": named((), "Sneak Attack", "Drain", "Mind", "Poison", "Disease", "Fear"), "iprp_onhit": named(("Param1ResRef",), "Sleep", "Stun", *[None] * 7, "Slow", Param1ResRef=dict.fromkeys(range(10), 1)),
        "iprp_onhitdur": named((), "5% / 5 Rounds", "10% / 4 Rounds", "25% / 3 Rounds", "50% / 2 Rounds"), "iprp_onhitspell": table(["Label", "Name", "SpellIndex", "Cost"], [{"Label": "Acid_Fog", "Name": said("Acid Fog"), "SpellIndex": 0, "Cost": 6}]),
        "baseitems": table(["label", "PropColumn", "Name"], [{"label": "shortsword", "PropColumn": 0}, {"label": "longsword", "PropColumn": 0}, {"label": "ring", "PropColumn": 16}])}.items()}


class Things(test_callings.Lives):
    def setUp(self):
        super().setUp()
        self.files.update(game())
        self.texts = {}
        self.enterContext(mock.patch.object(palette, "own", lambda n: str(self.texts.get(n - 0x1001000) or test_callings.NAMES.get(n - 0x1000000, ""))))
        self.enterContext(mock.patch.object(palette, "game_text", lambda n: SAID.get(n, "")))

    def there(self, made):
        """From now on it is in the hak"""
        self.files.update(made.files)
        self.own.update({f"{n}.nss": text.encode() for n, text in made.scripts.items()})
        self.texts = dict(self.talk.texts) if isinstance(self.talk.texts, dict) else dict(enumerate(self.talk.texts))

    def parts(self, made, n=88):
        """[(choice, strength, what it gives, about, much, more)] of a property"""
        rows = hakbox.Table(made.files["prop_parts.2da"])
        return [tuple(None if one is None else int(one) for one in row[1:7]) for row in rows.rows if row[0] == str(n)]


class Made(Things):
    def test_what_the_game_can_do_is_all_that_it_needs(self):
        made = self.one("a weapon property called Soulbiting: +1d6 damage against elves, and it heals the wielder", info={"Mod_OnPlrEqItm": "x2_mod_def_equ"})
        row = self.row(made, "itempropdef", 88)
        self.assertEqual((row["Label"], row["CostTableResRef"], row.get("SubTypeResRef")), ("Soulbiting", "0", None))
        self.assertEqual({c for c, v in self.row(made, "itemprops", 88).items() if v == "1"}, {"0_Melee"})  # not on bows, on staves, or on armor: the game has no such damage or no such healing there
        elf = next(n for n, one in enumerate(hakbox.Table(self.files["racialtypes.2da"]).rows) if "Elf" in one)
        self.assertEqual(self.parts(made), [(None, None, 18, elf, 4, 5), (None, None, 67, 0, 2, None)])
        self.assertEqual({*made.scripts}, {"prop_put_on", "prop_on_equip"})  # no spell, and nothing that runs all the time
        self.assertNotIn("spells.2da", made.files)
        self.assertEqual(made.fields, {"Mod_OnPlrEqItm": "prop_on_equip"})
        self.assertRegex(made.scripts["prop_on_equip"], r'(?s)ExecuteScript\("x2_mod_def_equ", OBJECT_SELF\);.*ExecuteScript\("prop_put_on", GetPCItemLastEquipped\(\)\);')
        told = made.made[0].told
        self.assertIn("Damage Bonus vs. Race : Elf [1d6 Damage] [Magical]; Vampiric Regeneration [+2]", told)
        self.assertIn("so it is magical", told)
        self.assertIn("Not for staves, throwing weapons, bows, slings, ammunition, gloves and the claws of creatures: ", told)
        self.there(made)
        self.assertEqual(properties.check(88, lambda name: hakbox.Table(self.files[f"{name}.2da"]), self.files.get), [])

    def test_choices_and_strengths(self):
        made = self.one("Elemental Bane: a weapon property with a choice of fire, cold or acid, 1d4/1d6/2d6 damage")
        row = self.row(made, "itempropdef", 88)
        self.assertEqual((row["SubTypeResRef"], row["CostTableResRef"]), ("IPX_ELEMENTALBA", "31"))
        self.assertEqual(self.row(made, "iprp_costtable", 31)["Name"], "IPC_ELEMENTALBA")
        self.assertEqual(self.parts(made), [(a, k + 1, 16, sort, 3 + k, None) for a, sort in enumerate((10, 7, 6)) for k in range(3)])
        self.there(made)
        name = lambda table_: [*itemeffects.names_in(reckoning.Book(()).rows(table_)).values()]
        self.assertEqual((name("ipx_elementalba"), name("ipc_elementalba")), (["Fire", "Cold", "Acid"], ["1d4", "1d6", "2d6"]))

    def test_what_only_a_script_can_do_comes_with_a_hit(self):
        made = self.one("Emberstorm: a weapon property, on a hit a chance of 25% to do 2d6 fire damage to all around, reflex half, DC 18")
        [(_, _, gives, about, much, _)] = self.parts(made)
        self.assertEqual((gives, much), (82, 4))
        hit = self.row(made, "iprp_onhitspell", about)
        spell = self.row(made, "spells", int(hit["SpellIndex"]))
        self.assertEqual((hit["Label"], spell["UserType"], spell["ImpactScript"], spell["HostileSetting"], spell["ConjTime"]), ("OnHit_Emberstorm", "4", "hit_embersto", "1", "0"))
        script = made.scripts["hit_embersto"]
        self.assertRegex(script, r"void main\(\)\n\{\n    if \(Random\(100\) >= 25\)")
        self.assertIn("int nDC = 18;", script)
        self.assertIn("SHAPE_SPHERE", script)
        self.assertNotIn("X2PreSpellCastCode()", script)  # nobody casts it
        self.assertIn("On a hit, with a chance of 25 %: ", made.made[0].told)
        self.assertNotIn("hurls", made.made[0].told)
        plain = self.one("Spite: an armor property, whoever strikes the wearer takes 3d6 cold damage")
        self.assertIn("GetSpellTargetObject()", plain.scripts["hit_spite"])
        self.assertNotIn("ReflexAdjusted", plain.scripts["hit_spite"])  # who is hit is hit
        self.assertIn("When somebody strikes the wearer: Who strikes takes 3d6 points of cold damage.", plain.made[0].told)
        both = self.one("Whirl: a weapon property, on a hit the wielder gets haste for 2 rounds and the target is stunned for 1 round")
        self.assertEqual([part[2] for part in self.parts(both)], [82, 82])
        self.assertIn("EffectHaste", both.scripts["hit_whirlone"])
        self.assertIn("EffectStunned", both.scripts["hit_whirl"])

    def test_a_strength_that_the_game_lacks_is_done_by_a_script(self):
        made = self.one("Pyre: a weapon property, 1d6/2d6/3d6 fire damage")
        self.assertEqual([part[2] for part in self.parts(made)], [16, 16, 82])
        self.assertIn("Dice(3, 6, nMeta)", made.scripts["hit_pyre3d6"])

    def test_each_hit_has_a_script_of_its_own(self):
        """All of "fire 3d6", "cold 3d6" and "acid 3d6" were called hit_elemental, so the last one did what all others should: the cold sword burned with acid"""
        made = self.one("Elemental Bane: a weapon property with a choice of fire, cold or acid, 3d6/4d6 damage")
        hits, spells = (hakbox.Table(made.files[f"{name}.2da"]) for name in ("iprp_onhitspell", "spells"))
        does = {}
        for a, k, gives, about, *_ in self.parts(made):
            script = spells.rows[int(hits.rows[about][hits.column("SpellIndex")])][spells.column("ImpactScript")]
            does[a, k] = script, re.search(r"Dice\((\d)", made.scripts[script])[1], re.search(r"DAMAGE_TYPE_(\w+)", made.scripts[script])[1]
        self.assertEqual([one[1:] for one in does.values()], [("3", "FIRE"), ("4", "FIRE"), ("3", "COLD"), ("4", "COLD"), ("3", "ACID"), ("4", "ACID")])
        self.assertEqual(len({one[0] for one in does.values()}), 6)
        self.assertLessEqual(max(map(len, made.scripts)), 16)
        self.there(made)
        again = self.one("Elemental Bane: a weapon property with a choice of fire, cold or acid, 3d6/4d6 damage")
        self.assertEqual((len(hakbox.Table(again.files["spells.2da"]).rows), {*again.scripts}), (len(spells.rows), {*made.scripts}))  # made again it takes its own rows
        with self.assertRaisesRegex(ValueError, r"no Regeneration of \+19.*Nothing was made"):
            self.one("Pyre: a weapon property, regenerates 19")

    def test_only_where_the_game_has_it(self):
        with self.assertRaisesRegex(ValueError, "Enhancement Bonus can't be on rings, amulets.*the game has it for melee weapons and staves.*Nothing was made"):
            self.one("Sharp: a ring property, +2 enhancement")
        with self.assertRaisesRegex(ValueError, "no effect of a thing that does this.*Nothing was made"):
            self.one("Strange: a weapon property that makes people dance")
        with self.assertRaisesRegex(ValueError, "The game has a property Haste already"):
            self.one("a weapon property called Haste: +2 dexterity")
        with self.assertRaisesRegex(ValueError, "nothing here knows what .*wobble.* is on a hit"):
            self.one("Odd: a weapon property, on a hit they wobble and take 1d6 fire damage to all around")

    def test_made_again_it_keeps_its_row(self):
        self.there(self.one("Frost: a weapon property, 1d6 cold damage"))
        with self.assertRaisesRegex(ValueError, "Frost is a property, and those are made anew when they change"):
            self.one("2d6 and green", name="Frost")
        self.there(self.one("Moonlit: a ring property, darkvision"))
        made = self.one("Frost: a weapon property, 2d6 cold damage")
        self.assertIn("Changed the property Frost: row 88 ", made.made[0].told)
        self.assertEqual((self.parts(made), self.parts(made, 89)), ([(None, None, 16, 7, 5, None)], [(None, None, 26, 0, 0, None)]))

    def test_rows_go_behind_those_of_the_users_haks(self):
        theirs = hakbox.Table(self.files["itempropdef.2da"])
        theirs.rows.append([str(said("Bone Splitter")), "BoneSplitter", *[None] * 6])
        self.files["itempropdef.2da"] = theirs.data()
        made = self.one("Frost: a weapon property, 1d6 cold damage")
        self.assertEqual((self.row(made, "itempropdef", 88)["Label"], self.row(made, "itempropdef", 89)["Label"], self.row(made, "itemprops", 89)["Label"], len(self.parts(made, 89))), ("BoneSplitter", "Frost", "Frost", 1))
        with self.assertRaisesRegex(ValueError, "One of the haks of the module has a property Bone Splitter already"):
            self.one("Bone Splitter: a weapon property, 1d6 cold damage")


class Given(Things):
    def test_a_thing_gets_and_loses_all_of_it(self):
        self.there(self.one("Elemental Bane: a weapon property with a choice of fire, cold or acid, 1d4/1d6 damage, and it heals the wielder 3"))
        item = {"BaseItem": 1}
        on = itemeffects.Effects(item, reckoning.Book(()))
        self.assertIn("Elemental Bane", on.offered().values())
        self.assertNotIn("Elemental Bane", itemeffects.Effects({"BaseItem": 2}, reckoning.Book(())).offered().values())
        self.assertEqual(on.changed([{"effect": "Elemental Bane > Cold", "value": "1d6"}]), ["Elemental Bane : Cold [1d6]", "Damage Bonus : Cold [1d6 Damage]", "Vampiric Regeneration [+3]"])
        self.assertEqual(on.changed(remove=["Elemental Bane"]), [])
        on.changed([{"effect": "Damage Bonus > Cold", "value": "1d4"}, {"effect": "Elemental Bane > Cold", "value": "1d6"}])
        self.assertEqual(on.told(), ["Damage Bonus : Cold [1d4 Damage]", "Elemental Bane : Cold [1d6]", "Vampiric Regeneration [+3]"])  # what it had stays as it was
        on.remove("Elemental Bane")
        self.assertEqual(on.told(), ["Damage Bonus : Cold [1d4 Damage]"])

    def test_a_game_without_own_properties_is_as_before(self):
        self.assertEqual(itemeffects.Effects(item := {"BaseItem": 1}, reckoning.Book(())).changed([{"effect": "Haste"}]), ["Haste"])
        self.assertEqual(len(item["PropertiesList"]), 1)


class Listed(Things):
    def test_own_properties_are_in_the_list_and_can_be_read(self):
        before = dict(self.files)
        self.enterContext(mock.patch.object(tilebook, "base", lambda: before))
        self.assertEqual(properties.KIND.rows({}, (), self.files.get), [])  # those of the game are no news
        self.there(self.one("Frost: a weapon property, 1d6 cold damage"))
        [row] = properties.KIND.rows({}, (), self.files.get)
        self.assertEqual((row.title, row.code, row.said), ("Frost", "88", "Property of things"))
        page = [one.get("text") for one in properties.KIND.text(SimpleNamespace(pictures=SimpleNamespace(find=self.files.get)), "88", "Frost")]
        self.assertEqual(page, ["Frost: Damage Bonus : Cold [1d6 Damage]", "For melee weapons and staves.", "Row 88 of itempropdef.2da"])
        self.there(self.one("Frost: a weapon property, 2d6 cold damage"))
        self.assertNotEqual(properties.KIND.rows({}, (), self.files.get)[0].look, row.look)


class Words(Things):
    def test_sentences(self):
        for text, columns, parts, hits in (
                ("Watchful: a helmet property, +4 to hide and lore and +2 wisdom and charisma", ["7_Helm"], [(0, 4, 2), (0, 5, 2), (52, 1, 4), (52, 0, 4)], 0),
                ("Stony: an item property, immune to poison, disease and fear, 50% immune to fire, -2 dexterity", None, [(27, 1, 2), (37, 3, 0), (37, 4, 0), (37, 5, 0), (20, 10, 2)], 0),
                ("a custom enchantment for swords and axes called Kiss: heals the wielder 3, regenerates 1", ["0_Melee"], [(51, 0, 1), (67, 0, 3)], 0),
                ("Slumber: a weapon property, on a hit a chance of 25% to slow for 3 rounds DC 16", None, [(48, 9, 1)], 0),
                ("Slumber: a weapon property, on a hit a chance of 40% to slow for 3 rounds", None, [], 1),
                ("Bane: a property for bows, only for fighters, 1d6 damage on critical hits", ["1_Ranged"], [(74, 0, 4), (63, None, 0)], 0),
                ("Rage: a weapon property, with every hit 1d6 fire damage, and it drinks blood", None, [(16, 10, 4), (67, 0, 2)], 0),
                ("Gale: a weapon property, on a hit stun for 1 round, 2d6 sonic damage, it also gives haste", None, [(35, 0, 0)], 2)):
            with self.subTest(text):
                title, rest = properties.called(text)
                words = properties.Words(rest)
                things = properties.things_in(words)
                if columns:
                    self.assertEqual(things, columns)
                found, struck, rest = properties.parted(words.text.strip(" ,.:;"), properties.Reader(reckoning.Book(()), ()))
                self.assertEqual(rest, [])
                self.assertEqual([part[:3] for part in found], [(gives, found[n].about if about is None else about, much) for n, (gives, about, much) in enumerate(parts)])
                self.assertEqual(len(struck), hits)

    def test_it_is_a_kind_of_rule_that_the_library_rules_knows_through_its_hook(self):
        self.assertEqual(rules.kind_of("a weapon property called Frost: 1d6 cold damage"), "property")
        self.assertIs(rules.maker("property").__wrapped__ if hasattr(rules.maker("property"), "__wrapped__") else rules.maker("property"), properties.the_property)
        self.assertEqual(rulebench.event_scripts({}, {}), ({}, {}))


if __name__ == "__main__":
    unittest.main()
