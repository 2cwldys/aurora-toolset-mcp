"""Tests of the library "rarities": the rarities of a server, what a sentence says about finds, magic by its price, names and stories, and what lies in the chests in the end. On a made-up game with prices of its own; the script
is played by the machine for scripts of the library "life"."""
import collections
import hashlib
import random
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops", "rarities"))]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn import gff  # noqa: E402
from nwn.nwscript import Object  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

import aurora_mcp  # noqa: E402, F401
import colortext  # noqa: E402
import demands  # noqa: E402
import finds  # noqa: E402
import gifts  # noqa: E402
import legends  # noqa: E402
import module_check  # noqa: E402
import paper  # noqa: E402
import rareasked  # noqa: E402
import reckoning  # noqa: E402
import scenes  # noqa: E402
import shelf  # noqa: E402
import terrain  # noqa: E402
import test_scripts  # noqa: E402
import test_shops  # noqa: E402
import test_smallgame  # noqa: E402
import tiers  # noqa: E402
from module_check import load_gff, packed, variables_of, with_variables  # noqa: E402

if not shelf.SHELF:
    shelf.load()
table, SCRIPTS, NOBODY = test_smallgame.table, HERE / "scripts", Object.INVALID
OPENED, BROKEN = 9008, 9002
# Which magic a kind of thing may have, by its row in test_shops.KINDS: 0 weapons, 6 armor, 7 shields, 16 helmets, 21 what else is worn
COLUMNS = {0: 0, 1: 0, 2: 6, 3: 7, 4: 16, 5: 0, 6: 0, 7: 21, 13: 21}
# The effects of this game: (row, what it is about, how much a step costs). The prices are made up
EFFECTS = {0: ("t_abilities", "t_bonus"), 1: (None, "t_bonus"), 6: (None, "t_bonus"), 16: ("t_damage", "t_dice"), 23: ("t_damage", "t_resist"), 40: ("t_saves", "t_bonus"), 41: ("t_throws", "t_bonus"), 44: (None, "t_light"),
           51: (None, "t_bonus"), 52: ("t_skills", "t_skill"), 67: (None, "t_bonus"), 74: (None, "t_dice"), 83: ("iprp_visualfx", None)}
COSTS = {"t_bonus": (21, 0.5), "t_dice": (16, 0.2), "t_resist": (11, 0.3), "t_light": (5, 0.1), "t_skill": (51, 0.1)}
WIDE = {"t_abilities": 6, "t_damage": 14, "t_saves": 17, "t_throws": 4, "t_skills": 28}


def world():
    """The small game of the shops with magic: what it can do, and what that costs. For kept results, too"""
    small = test_shops.world()
    head, *rows = small.files["baseitems.2da"].decode().split("\r\n")[2:]
    goods = [f"{row.partition(' ')[2]} {COLUMNS.get(n, '****')} {10 * n} 1" for n, row in enumerate(filter(None, rows))]
    costs = [*COSTS]
    effect = lambda n: f"E{n} **** {EFFECTS[n][0] or '****'} {int(n != 83)} {costs.index(EFFECTS[n][1]) + 1 if EFFECTS[n][1] else '****'} ****" if n in EFFECTS else "**** **** **** **** **** ****"
    box, kind = load_gff(small.files["plc_chest1.utp"])
    box |= {"HasInventory": gff.Byte(1), "Useable": gff.Byte(1), "Static": gff.Byte(0)}  # there it is only a look
    return small.with_files({
        "plc_chest1.utp": packed(box, kind), "baseitems.2da": table(f"{head.strip()} PropColumn BaseCost ItemMultiplier", *goods), "itemvalue.2da": table("LABEL MAXSINGLEITEMVALUE", *(f"{n} {n * n * 300}" for n in range(1, 41))),
        "itempropdef.2da": table("Label Name SubTypeResRef Cost CostTableResRef Param1ResRef", *map(effect, range(85))), "iprp_costtable.2da": table("Name Label", "**** none", *(f"{name} {name}" for name in costs)),
        "itemprops.2da": table("0_Melee 6_Arm_Shld 7_Shield 16_Helm 21_Misc Label", *(f"{int(n != 1)} 1 1 1 1 E{n}" if n in EFFECTS else "**** **** **** **** **** ****" for n in range(85))),
        **{f"{name}.2da": table("Label Cost", *(f"{n} {n * each:.1f}" for n in range(many))) for name, (many, each) in COSTS.items()},
        **{f"{name}.2da": table("Label Cost", *(f"{name}{n} 1" for n in range(many))) for name, many in WIDE.items()}})


OWN = [test_shops.WARES[0]._replace(code=name.lower().replace(" ", ""), name=name, own=True) for name in ("Winterbrand", "Longsword", "Ring", "Old Tom")]  # two of them are called like a kind of thing


def source(name):
    file = SCRIPTS / name
    return file.read_bytes().replace(b"\r\n", b"\n") if file.is_file() else test_smallgame.functions().get(name)


def ordered(words, there=tiers.USUAL, titles=("Old Crypt", "The Sunken Ruins", "Deep Mine"), own=OWN):
    return rareasked.read(words, [*there], test_shops.WARES, own, titles)


def said(words, there=tiers.USUAL, **more):
    """What a sentence says about finds, in short: "2 epic ring", and beside it what else it says"""
    [order] = ordered(words, there, **more)
    some = lambda want: " ".join(filter(None, [str(want.many), there[want.tier].name if want.tier is not None else "", want.good.said if want.good else "", *(theme.key for theme in want.themes), f"+{want.plus}" if want.plus else "", want.name]))
    return [some(want) for want in order.wants], {name: value for name, value in order._asdict().items() if name not in ("wants", "marks") and value != order._field_defaults[name]}


class Rarities(unittest.TestCase):
    def changed(self, words, there=tiers.USUAL):
        [words] = tiers.meant([*there], words)  # as the tool does. "Add a rarity Mythic: red" became one called "add", and only here nobody saw it
        new, names = tiers.changed([*there], words)
        self.assertEqual(sum(tier.often for tier in new), tiers.ALL, words)
        return [tier.name for tier in new], names, {tier.name: tier for tier in new}

    def test_what_a_server_says_about_its_rarities(self):
        for words, name, wanted in (("the rarity Legendary is purple, one in 200, from level 12", "Legendary", ("purple", 5, 12, 100)), ("Rarity epic: #ff8800, 2 percent", "Epic", ("#ff8800", 20, 7, 70)),
                                    ("add a rarity Mythic: red, one in 1,000, from level 20", "Mythic", ("red", 1, 20, 100)), ("a new rarity Heroic: one in 50", "Heroic", (None, 20, None, None)),
                                    ("the rarity Rare is worth 60 percent of the magic", "Rare", ("blue", 100, 3, 60)), ("the rarity Epic is called Heroic and is pink, from level 9", "Heroic", ("pink", 40, 9, 70))):
            tier = self.changed(words)[2][name]
            self.assertEqual([got for got, want in zip(tier[1:], wanted) if want is not None], [want for want in wanted if want is not None], words)
        names = self.changed("a new rarity Heroic: one in 50")[0]
        self.assertEqual(names, ["Common", "Uncommon", "Rare", "Epic", "Heroic", "Legendary"])  # where its chance puts it
        self.assertEqual(self.changed("the rarities are Worn, Fine, Storied and Mythic")[0], ["Worn", "Fine", "Storied", "Mythic"])
        self.assertEqual(self.changed("the rarities are A, B, C, D, E, F, G")[0], [*"ABCDEFG"])
        self.assertEqual(self.changed("remove the rarity Uncommon")[:2], (["Common", "Rare", "Epic", "Legendary"], {"Uncommon": "Common"}))

    def test_the_examples_of_the_guide_do_what_they_say(self):
        usual, new = [tier.name for tier in tiers.USUAL], {"the rarities are worn, fine, storied and mythic": ["Worn", "Fine", "Storied", "Mythic"], "add a rarity mythic": ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"],
                                                           "the rarity epic is called heroic": ["Common", "Uncommon", "Rare", "Heroic", "Legendary"], "remove the rarity uncommon": ["Common", "Rare", "Epic", "Legendary"]}
        those = {said for said in re.findall(r"\"([^\"\n]*\brarit(?:y|ies)\b[^\"\n]*)\"", (HERE / "guides/rarities.md").read_text("utf-8")) if re.match(r"(?:the|add|remove) (?:a |the )?rarit", said, re.I)}
        self.assertGreater(len(those), 5)
        for said in (*those, "Add a rarity Mythic: red, one in 500.", "The rarity Legendary is gold, one in 200, from level 15.", "The rarities are normal again."):  # and those of the wiki page
            self.assertEqual(self.changed(said)[0], new.get(re.split(r"[:.]", said.lower())[0], usual), said)

    def test_what_can_not_be_is_said_and_nothing_changes(self):
        for words, part in (("the rarity Golden is red", "There is no rarity 'Golden'"), ("the rarity Rare is one in 5000", "One in 1000"), ("the rarity Uncommon is 95 percent", "more than all finds"), ("the rarities are Fine and fine", "each another one"),
                            ("remove the rarity Golden", "There are: Common"), ("rename the rarity Rare to Epic", "already")):
            with self.assertRaisesRegex(ValueError, re.escape(part)):
                tiers.changed([*tiers.USUAL], words)
        self.assertIsNone(tiers.changed([*tiers.USUAL], "three rare finds"))

    def test_people_say_it_in_many_ways(self):
        for words, wanted in (("legendary should be gold", ["the rarity legendary is gold"]), ("make legendary items gold", ["the rarity legendary is gold"]), ("change the color of legendary to gold", ["the rarity legendary is gold"]),
                              ("the rarity Legendary is gold and epic is pink", ["the rarity Legendary is gold", "the rarity epic is pink"]), ("add rarities Mythic and Godly", ["add a rarity Mythic", "add a rarity Godly"]), ("Mythic: red, 1 in 500", ["add a rarity Mythic: red, 1 in 500"]),
                              ("add mythic as a rarity, red", ["add a rarity Mythic: red"]), ("remove Common", ["remove the rarity Common"]), ("the rarity Common is removed", ["remove the rarity Common"]), ("rename Rare to Magic", ["rename the rarity Rare to Magic"]),
                              ("a legendary gold ring", ["a legendary gold ring"]), ("make a rare ring", ["make a rare ring"])):
            self.assertEqual(tiers.meant([*tiers.USUAL], words), wanted, words)
        for words in ("the rarities are normal again", "reset the rarities", "back to the usual rarities"):
            self.assertEqual(tiers.changed(tiers.spread(["Worn", "Fine"]), words), ([*tiers.USUAL], {}), words)
        told = self.changed("the rarities are Poor (gray), Common (white) and Mythic (red)")[2]
        self.assertEqual({name: tier.color for name, tier in told.items()}, {"Poor": "gray", "Common": "white", "Mythic": "red"})
        with self.assertRaisesRegex(ValueError, "100 % is all"):
            tiers.changed([*tiers.USUAL], "the rarity Epic has 300 % of the magic")
        self.assertEqual(tiers.alike(tiers.changed([*tiers.USUAL], "the rarity Legendary is purple")[0]), [("Epic", "Legendary", "purple")])
        self.assertEqual([bool(tiers.ASKS.search(words)) for words in ("list all legendary items", "how many finds are there?", "show me the rare finds", "a rare ring", "five rare finds for level 8")], [True, True, True, False, False])

    def test_they_stand_in_the_module_where_everybody_can_change_them(self):
        info = gff.Struct(0xFFFFFFFF)
        self.assertEqual(tiers.of_module(info), [*tiers.USUAL])
        self.assertTrue(tiers.into_module(info, [*tiers.USUAL]))
        self.assertFalse(tiers.into_module(info, [*tiers.USUAL]))
        self.assertEqual((variables_of(info)["AU_RARITY_3"], tiers.of_module(info)), ("100 in 1000, Rare, blue, from level 3, 45 % of the magic", [*tiers.USUAL]))
        with_variables(info, {"AU_RARITY_3": "90 in 1000, Scarce, teal, from level 4, 50 % of the magic"})  # by hand, in the toolset
        self.assertEqual(tiers.of_module(info)[2], tiers.Tier("Scarce", "teal", 90, 4, 50))


class Words(unittest.TestCase):
    def test_what_is_wished_for(self):
        for words, wants, more in (
                ("five rare finds for level 8", ["5"], {"level": 8}), ("a rare longsword", ["1 Rare longsword"], {}), ("some rare finds", ["3"], {}), ("rare finds", ["5"], {}), ("a legendary longsword called Winterbrand, of frost, for level 12", ["1 Legendary longsword frost Winterbrand"], {"level": 12}),
                ("two epic rings and a rare shield against fire", ["2 Epic rings", "1 Rare shield ember"], {}), ("two rings and a helmet, all of them epic", ["2 Epic rings", "1 Epic helmet"], {}), ("a +3 dagger, legendary", ["1 Legendary dagger +3"], {}),
                ("Excalibur, a legendary longsword", ["1 Legendary longsword Excalibur"], {}), ("Three rings, a dagger", ["3 rings", "1 dagger"], {}), ('Frostbite: a legendary longsword', ["1 Legendary longsword Frostbite"], {}),
                ("the chests in the Old Crypt hand out three rare finds, again after 30 minutes", ["3"], {"boxes": "chests", "place": "Old Crypt", "again": 1800}), ("every chest in The Sunken Ruins holds an epic find", ["1 Epic"], {"boxes": "chest", "place": "The Sunken Ruins", "chance": 100}),
                ("one in ten chests of the Old Crypt holds one of three rare finds", ["3"], {"boxes": "chests", "place": "Old Crypt", "chance": 10}), ("Hilda sells an epic ring", ["1 Epic ring"], {"shop": "Hilda"}),
                ("all containers of the Old Crypt hold an epic ring, one in ten", ["1 Epic ring"], {"boxes": "containers", "place": "Old Crypt", "chance": 10}),
                ("jewelry for level 6", ["1 rings", "1 necklaces"], {"level": 6}), ("no more rare finds in the chests of the Old Crypt", [], {"boxes": "chests", "place": "Old Crypt", "ends": True}), ("tag all items of the module for level 8", [], {"level": 8, "every": True}),
                ("a legendary ring and a wobbly gizmo", ["1 Legendary ring"], {"lost": ("a wobbly gizmo",)})):
            got = said(words)
            self.assertEqual(got, (wants, more), words)
        self.assertIn("epic, which is no rarity here (Worn, Fine)", said("an epic ring", tiers.spread(["Worn", "Fine"]))[1]["lost"])

    def test_a_word_that_is_no_rarity_here_still_says_how_rare(self):
        for words, wants, note in (("a mythic ring", ["1 Legendary ring"], "'mythic' is no rarity here, so it is Legendary, the best there is."), ("a very rare dagger", ["1 Epic dagger"], "'very rare' is no rarity here, so it is Epic.")):
            self.assertEqual(said(words), (wants, {"notes": (note,)}), words)
        self.assertEqual(said("a mythic ring", tiers.spread(["Worn", "Mythic"])), (["1 Mythic ring"], {}))
        self.assertEqual(said("a ring called The Ultimate Loop")[0], ["1 ring The Ultimate Loop"])  # a name stays a name

    def test_one_for_each_of_several_things(self):
        rings = [f"1 Rare rings {key}" for key in ("ember", "frost", "storm", "venom")]
        for words in ("four rare rings, one for each element", "a set of rare rings, one for each element", "rare rings of all elements"):
            self.assertEqual(said(words), (rings, {}), words)
        self.assertEqual(said("three rare rings, one each for fire, frost and luck")[0], ["1 Rare rings ember", "1 Rare rings frost", "1 Rare rings luck"])

    def test_nothing_that_was_said_is_dropped_without_a_word(self):
        for words, wants, more in (
                ("create rare items and their own descriptions for them and remarkable names", ["5"], {}), ("3 epic items with cool names and lore for level 15", ["3 Epic"], {"level": 15}),  # each find has that anyway, and "lore" is no wizard's magic here
                ("a rare cloak that belonged to a dead king", ["1 Rare cloak grave tongue"], {"past": ("that belonged to a dead king",)}), ("a rare shield with a story about a drowned miller", ["1 Rare shield tide"], {"past": ("with a story about a drowned miller",)}),
                ("a rare black cloak", ["1 Rare black cloak"], {"lost": ("black",)}), ("an epic ring of invisibility", ["1 Epic ring"], {"lost": ("of invisibility",)}), ("a rare ring for my players", ["1 Rare ring"], {})):
            self.assertEqual(said(words), (wants, more), words)

    def marked(self, words, **more):
        """What a sentence changes of the things that are there, and how many new ones it wants"""
        [order] = ordered(words, **more)
        return {code: {name: value for name, value in want._asdict().items() if value != finds.Want._field_defaults[name]} for code, want in order.marks}, len(order.wants)

    def test_what_is_there_changes_only_when_the_sentence_is_about_it(self):
        for words, code, change in (("Winterbrand is epic", "winterbrand", {"tier": 3}), ("make Winterbrand stronger", "winterbrand", {"step": 1}), ("give Winterbrand another story", "winterbrand", {"anew": ("story",)}), ("rename Winterbrand to Summerbrand", "winterbrand", {"name": "Summerbrand"}),
                                    ("Longsword is epic", "longsword", {"tier": 3}), ("make Ring legendary", "ring", {"tier": 4}), ("tag Old Tom as rare", "oldtom", {"tier": 2}), ("Winterbrand is not legendary, but rare", "winterbrand", {"tier": 2})):
            self.assertEqual(self.marked(words), ({code: change}, 0), words)
        self.assertEqual(self.marked("Winterbrand and Old Tom are epic")[0], {"winterbrand": {"tier": 3}, "oldtom": {"tier": 3}})
        for words in ("a rare longsword", "an epic ring", "a rare ring to go with Winterbrand", "two rare daggers like Winterbrand"):  # new things, though something there is called so
            self.assertEqual(self.marked(words), ({}, 1), words)
        self.assertEqual(said("a rare ring to go with Winterbrand")[1]["lost"], ("to go with Winterbrand",))
        self.assertIn("nothing is deleted here", ordered("delete Winterbrand")[0].lost[0])

    def test_a_name_that_nothing_has_is_told(self):
        """Winterbrand was renamed, and "Winterbrand is exotic" made a sickle"""
        name = lambda words: rareasked.stranger(words, tiers.USUAL, test_shops.WARES, {"ratbane", "old crypt"})
        for words in ("Winterbrand is epic", "Winterbrand is exotic", "Winterbrand is rare now", "Winterbrand is unique", "make Winterbrand stronger", "give Winterbrand another story", "make Winterbrand legendary for level 10", "tag Winterbrand as epic", "rename Winterbrand to Summerbrand", "Winterbrand is of fire", "Winterbrand gets a new name"):
            self.assertEqual(name(words), "Winterbrand", words)
        self.assertEqual(name("The Third Door is epic"), "The Third Door")
        for words in ("Ratbane is epic", "Rings are rare", "The Rings are rare", "All rings are epic", "Hilda sells an epic ring", "Hilda gets a rare sword", "Hilda is a smith who sells an epic ring", "Epic rings for level 8", "Everything is rare", "Make three rare rings", "Winterbrand, an epic sword", "Winterbrand is an epic sword of frost", "Two are epic", "Make Ratbane stronger",
                      "Make a rare ring called Moonfall", "Give Hilda an epic ring", "Five rare finds for level 8", "Legendary is gold"):
            self.assertEqual(name(words), "", words)

    def test_what_it_shall_not_be(self):
        for words, never in (("ten rare finds, no weapons", ["weapons"]), ("an epic ring without fire", ["ember"]), ("an epic ring, no rings of fire", ["ember"]), ("a rare helmet, no light", ["dawn"])):
            order = ordered(words)[0]
            self.assertEqual([getattr(one, "key", None) or one.title for one in order.never], never, words)
        self.assertTrue(order.dark)
        self.assertEqual(said("a rare ring, no smell")[1], {"lost": ("no smell",)})

    def test_a_price_a_number_and_a_name(self):
        for words, wants, more in (
                ("two rare rings worth 5000 gold", ["2 Rare rings"], ("worth 5000 gold, for what it is worth goes by its level and rarity",)), ("twenty-one rare finds", ["21"], None), ("two dozen rare rings", ["24 Rare rings"], None), ("rare ring x3", ["3 Rare ring"], None),
                ("a rare dagger called The 13th Hour", ["1 Rare dagger The 13th Hour"], None), ("a rare dagger named 'The Rusty Nail'", ["1 Rare dagger The Rusty Nail"], None), ('a rare dagger: "Moonfall"', ["1 Rare dagger Moonfall"], None), ("a rare dagger (called Moonfall)", ["1 Rare dagger Moonfall"], None),
                ("a rare dagger called old tooth", ["1 Rare dagger Old Tooth"], None), ("an epic ring and a legendary spoon called Sting", ["1 Epic ring"], ("a legendary spoon called Sting",)), ("an epic dagger, black, with a skull on the hilt", ["1 Epic dagger"], ("black", "with a skull on the hilt"))):
            got = said(words)
            self.assertEqual((got[0], got[1].get("lost")), (wants, more), words)
        for words, level in (("a rare ring for level eight", 8), ("a rare ring for lvel 8", 8), ("a rare ring for level 41", 40), ("a rare ring for level 0", 1), ("rare rings for a party of five level 9 players", 9)):
            self.assertEqual(ordered(words)[0].level, level, words)
        self.assertEqual((said("40 rare rings")[0], said("40 rare rings")[1]["notes"]), (["24 Rare rings"], ("24 finds at once are the most, and not 40. Say it once more for others.",)))

    def test_several_rarities_and_levels_in_one_sentence(self):
        for words, wants in (("three rings: one rare, one epic, one legendary", ["1 Rare rings", "1 Epic rings", "1 Legendary rings"]), ("a rare, an epic and a legendary dagger", ["1 Rare dagger", "1 Epic dagger", "1 Legendary dagger"]), ("epic helmets and rings", ["5 Epic helmets", "5 Epic rings"]),
                             ("three finds, but only one of them is legendary", ["1 Legendary", "2"]), ("epic finds: a ring, a dagger and a rare helmet", ["1 Epic ring", "1 Epic dagger", "1 Rare helmet"]), ("quest reward: an epic ring", ["1 Epic ring"]), ("something epic for a rogue", ["1 Epic silence"])):
            self.assertEqual(said(words)[0], wants, words)
        self.assertEqual([(want.many, want.level) for want in ordered("two rare rings for level 3 and two for level 12")[0].wants], [(2, 3), (2, 12)])
        [want] = ordered("a rare dagger with +2 str and hide +5")[0].wants
        self.assertEqual(want.exact, ((0, 0, 2), (52, 5, 5)))

    def test_where_finds_shall_lie(self):
        for words, more in (("the chests hand out a rare ring, 10%", {"chance": 10}), ("the chests hand out a rare ring with a chance of 10 %", {"chance": 10}), ("the chests hand out a rare ring, chance 1 in 20", {"chance": 5}), ("the chests always hold a rare ring", {"chance": 100}), ("the chests in the Old Crypt, one in ten, now hold a rare ring", {"place": "Old Crypt", "chance": 10}),
                            ("the chests hold a rare ring and refill every hour", {"again": 3600}), ("the chests hold a rare ring, never again", {"again": 0}), ("put a rare ring in a chest", {"boxes": "chest", "chance": 100, "single": 1}), ("put a rare ring into one of the chests", {"chance": 100, "single": 1}),
                            ("the chests in the Old Crypt and the Deep Mine hand out a rare ring", {"place": "Old Crypt", "places": ("Old Crypt", "Deep Mine")}), ("the chests in the crypt, the Deep Mine and the Lost Hall hand out a rare ring", {"place": "Old Crypt", "places": ("Old Crypt", "Deep Mine", "the Lost Hall")}), ("a rare ring in the chests of the Lost Hall and the Old Crypt", {"place": "the Lost Hall", "places": ("the Lost Hall", "Old Crypt")}),
                            ("all chests everywhere hold a rare ring", {"chance": 100, "places": (rareasked.EVERY_AREA,)})):
            self.assertEqual(said(words), (["1 Rare ring"], {"boxes": "chests", **more}), words)
        for words in ("no more rare finds in the chests", "no more finds", "the chests hold nothing special any more", "stop the chests", "the chests no longer hand out finds", "remove the finds from the chests"):
            self.assertEqual(said(words), ([], {"boxes": "chests", "ends": True}), words)
        for words in ("Hilda sells a rare ring", "a rare ring in Hilda's shop", "sell a rare ring at Hilda's", "a rare ring that Hilda sells"):
            self.assertEqual(said(words), (["1 Rare ring"], {"shop": "Hilda"}), words)
        places = lambda words: [(len(order.wants), order.shop, order.boxes, order.place, order.level) for order in ordered(words)]
        self.assertEqual(places("two rare rings for level 8 in the chests of the Old Crypt and one epic dagger in the Deep Mine"), [(1, "", "chests", "Old Crypt", 8), (1, "", "chests", "Deep Mine", 8)])
        self.assertEqual(places("two rings in the chests of the crypt and an epic sword in the mine"), [(1, "", "chests", "Old Crypt", 0), (1, "", "chests", "Deep Mine", 0)])  # as people call them, and in the guide
        self.assertEqual([order.place for order in ordered("a rare ring in the chests of the temple", titles=("Temple of Light", "Old Crypt"))], ["Temple of Light"])
        self.assertEqual([order.place for order in ordered("a rare ring in the chests of the crypt", titles=("New Crypt", "Old Crypt"))], ["the crypt"])  # which one? Whoever looks for the area asks
        self.assertEqual(places("Hilda sells two rare rings and the chests in the Old Crypt hold a rare shield"), [(1, "Hilda", "", "", 0), (1, "", "chests", "Old Crypt", 0)])

    def test_own_words_are_taken_to_the_letter(self):
        [one] = ordered('a ring called "The Third Door": story: It was found twice. Nobody lost it, they say. Before it is identified: It hums, softly.')[0].wants
        self.assertEqual((one.name, one.told, one.seen), ("The Third Door", "It was found twice. Nobody lost it, they say.", "It hums, softly."))
        [one] = ordered('an epic dagger, hint: "It is warm, always.", for level 9')[0].wants
        self.assertEqual((one.seen, one.tier), ("It is warm, always.", 3))

    def test_in_a_whole_wish(self):
        for wish, wanted in (
                ("An old crypt with four ghouls. The chests in the crypt hand out three rare finds.", [("The chests in the crypt hand out three rare finds", 3, 'make_finds(what="The chests in the crypt hand out three rare finds", area="AREA")')]),
                ("Make five rare finds for level 8 and a legendary sword called Winterbrand", [("five rare finds for level 8", 5, 'make_finds(what="five rare finds for level 8")'), ("a legendary sword called Winterbrand", 1, 'make_finds(what="a legendary sword called Winterbrand")')]),
                ("a knight with a legendary sword", []), ("a rare flower on the table", []), ("a crypt with no rare finds", [("no rare finds", 0, None)])):
            heard = [(one.words, one.many, one.how) for one in rareasked.hears(wish)]
            self.assertEqual([(words, many) for words, many, _ in heard], [(words, many) for words, many, _ in wanted], wish)
            self.assertEqual([how for _, many, how in heard if many], [how for *_, how in wanted if how], wish)
        self.assertEqual(rareasked.takes(["three rare finds"], {"area": "Old Crypt"}), {"what": "three rare finds"})
        self.assertIsNone(rareasked.takes(["an old barrel"], {"area": "Old Crypt"}))


class Made(unittest.TestCase):
    """On paper, in the made-up game"""
    def setUp(self):
        self.module = self.enterContext(paper.opened(world()))
        self.module.call("new_area", name="Old Crypt", tileset="tkeep", rooms="a hall")
        [self.area] = [name[:-4] for name in self.module.files() if name.endswith(".git")]

    def finds(self):
        return {name[:-4]: load_gff(data)[0] for name, data in self.module.files().items() if name.endswith(".uti") and finds.RARITY in variables_of(load_gff(data)[0])}

    def make(self, what, **more):
        return "\n".join(self.module.call("make_finds", what=what, **more))

    def test_each_is_worth_what_its_rarity_and_level_allow(self):
        self.make("two legendary longswords, two epic rings, two rare shields and two uncommon daggers for level 12")
        book, dearest = reckoning.Book(()), 12 * 12 * 300
        share = collections.defaultdict(list)
        for fields in self.finds().values():
            had = variables_of(fields)
            self.assertEqual((int(fields["Cost"]), int(fields["Identified"]), had["AU_LEVEL"]), (book.price(fields), 0, 12))
            tier = tiers.USUAL[int(had[finds.RARITY]) - 1]
            self.assertLessEqual(len(fields["PropertiesList"]), tier.many + 1)  # one more is only what plays around the blade
            share[tier.name].append(100 * book.price(fields) / dearest)
            self.assertLessEqual(share[tier.name][-1], tier.share, had)
        self.assertEqual({name: len(those) for name, those in share.items()}, {"Legendary": 2, "Epic": 2, "Rare": 2, "Uncommon": 2})
        self.assertGreater(min(share["Legendary"]), max(share["Rare"]))
        self.assertGreater(min(share["Legendary"]), 60)  # it isn't enough to stay below

    def test_what_it_can_do_belongs_to_what_it_is_about(self):
        self.make("a legendary longsword called Winterbrand, of frost, for level 12")
        [fields] = self.finds().values()
        effects = {(int(one["PropertyName"]), int(one["Subtype"])) for one in fields["PropertiesList"]}
        self.assertTrue({(16, 7), (83, 1)} <= effects, effects)  # it hits with cold, and frost plays around it
        self.assertTrue(effects <= {(gift.effect, gift.about) for gift in (*gifts.KNOWN["frost"].gifts, gifts.BETTER)} | {(83, 1)}, effects)
        self.assertEqual((colortext.title(fields["LocalizedName"]), str(fields["Tag"])), ("Winterbrand", "WINTERBRAND"))
        self.make("Winterbrand is rare")  # weaker, and still of frost
        [weaker] = self.finds().values()
        self.assertTrue(int(weaker["Cost"]) < int(fields["Cost"]) and (16, 7) in {(int(one["PropertyName"]), int(one["Subtype"])) for one in weaker["PropertiesList"]})
        self.assertEqual(self.story(weaker)[:-1], self.story(fields)[:-1])

    def story(self, fields):
        """The paragraphs of its story. The last one is its rarity"""
        return colortext.plain(next(iter(fields["DescIdentified"].entries.values()))).split("\n\n")

    def effects(self, code=None):
        fields = next(iter(self.finds().values())) if code is None else self.finds()[code]
        return {(int(one["PropertyName"]), int(one["Subtype"])): int(one["CostValue"]) for one in fields["PropertiesList"]}

    def test_the_rarer_the_better_the_blade(self):
        """By price alone a common sword put all of its gold into its edge, and a legendary one had to share it with everything else"""
        for name in ("common", "rare", "legendary"):
            self.make(f"a {name} longsword called {name.capitalize()} One for level 14")
        edges = [self.effects(f"{name}_one").get((6, 0), 0) for name in ("common", "rare", "legendary")]
        self.assertTrue(edges[0] < edges[1] < edges[2], edges)

    def test_against_something_protects_from_it(self):
        self.make("an epic ring called Coldproof, against frost, for level 12")
        self.assertIn((23, 7), self.effects())
        for words in ("resistant to fire", "that protects from fire", "against ice and fire"):
            self.assertTrue(all(theme.ward for theme in gifts.heard(words)), words)
        self.assertEqual([theme.ward for theme in gifts.heard("of fire")], [False])
        self.make("Coldproof is legendary")
        self.assertIn((23, 7), self.effects())

    def test_what_somebody_asked_for_comes_before_a_better_blade(self):
        for level in (6, 8, 12):
            self.make(f"a rare dagger called Blaze {level}, of fire, for level {level}")
            self.assertIn((16, 10), self.effects(f"blaze_{level}"), level)
            self.make(f"Blaze {level} is uncommon")
        self.make("an epic dagger called Tidy of silence for level 9")
        self.assertIn((52, 8), self.effects("tidy"))

    def test_a_spell_more_is_only_for_the_class_that_somebody_named(self):
        slots = lambda words: [gift for theme in gifts.heard(words) for gift in theme.gifts if gift.effect == gifts.SLOTS]
        self.assertEqual([slots(words) for words in ("of fire", "for a rogue", "of lore")], [[], [], []])
        self.assertEqual([slots(f"for a {who}")[0].about for who in ("wizard", "sorcerer", "paladin", "bard")], [10, 9, 6, 1])
        self.assertEqual(max(slots("for a paladin")[0].steps), 4)
        for words in ("for a wizard", "against fire", "of wisdom", "of frost and luck"):
            self.assertEqual(gifts.of_marks(finds.keys_of(gifts.heard(words))), tuple(gifts.heard(words)), words)

    def test_what_was_said_to_the_letter_holds(self):
        told = self.make("an epic ring called Quickhand with +3 dex and +7 hide for level 6")
        self.assertEqual({key: self.effects()[key] for key in ((0, 1), (52, 5))}, {(0, 1): 3, (52, 5): 7})
        self.make("Quickhand is rare")
        self.assertEqual({key: self.effects()[key] for key in ((0, 1), (52, 5))}, {(0, 1): 3, (52, 5): 7})
        told = self.make("a rare longsword called Overdone, +25, for level 6")
        self.assertTrue(self.effects("overdone")[6, 0] == 20 and "+20 is the most there is" in told, told)
        told = self.make("a rare ring called Dull with +2 attack for level 6")
        self.assertIn("Not on it: '+2 attack'", told)

    def test_what_it_shall_not_be_is_not_made(self):
        self.make("sixteen rare finds for level 10, no weapons")
        kinds = {int(fields["BaseItem"]) for fields in self.finds().values()}
        self.assertTrue(kinds and all(gifts.Forge(reckoning.Book(())).kind(kind) == gifts.WORN for kind in kinds), kinds)
        self.make("a rare shield called Dim, no light, for level 12")
        self.assertNotIn(44, {effect for effect, _ in self.effects("dim")})

    def test_leather_is_sewn_also_when_it_gets_another_story(self):
        tables = {("baseitems", 16): {"label": "armor"}, ("parts_chest", 3): {"ACBONUS": "2"}, ("parts_chest", 5): {"ACBONUS": "8"}, ("parts_chest", 9): {"ACBONUS": "0"}}
        bench = mock.Mock(book=mock.Mock(row=lambda table, row: tables.get((table, row), {})))
        self.assertEqual([(kind.word, kind.makes) for torso in (3, 5, 9) for kind in [finds.Bench.kind(bench, {"BaseItem": 16, "ArmorPart_Torso": torso})]], [("armor", (legends.SEWN,)), ("armor", (legends.METAL,)), ("robe", (legends.SEWN,))])

    def test_a_find_that_is_there_becomes_another(self):
        self.make("a rare ring called Moonwell for level 6")
        worth = lambda: int(self.finds()["moonwell"]["Cost"])
        first, story = worth(), self.story(self.finds()["moonwell"])
        self.make("Moonwell for level 14")
        self.assertTrue(worth() > first and variables_of(self.finds()["moonwell"])["AU_LEVEL"] == 14)
        self.make("make Moonwell stronger")
        self.assertEqual(variables_of(self.finds()["moonwell"])[finds.CALLED], "Epic")
        self.make("Moonwell is legendary")
        self.assertIn("Legendary already", self.make("make Moonwell stronger"))
        self.assertEqual(self.story(self.finds()["moonwell"])[:-1], story[:-1])
        self.make("give Moonwell another story")
        self.assertNotEqual(self.story(self.finds()["moonwell"])[0], story[0])
        self.make("rename Moonwell to Sunwell")
        self.assertEqual(colortext.title(self.finds()["moonwell"]["LocalizedName"]), "Sunwell")
        self.assertIn("two things called Sunwell", self.make("a rare dagger called Sunwell"))
        self.assertIn("nothing is deleted here", str(self.raised("delete Sunwell")))

    def raised(self, words):
        with self.assertRaises(Exception) as caught:
            self.make(words)
        return caught.exception

    def test_a_name_that_nothing_has_makes_nothing(self):
        self.make("a rare ring called Cap for level 8")
        before = self.module.files()
        self.assertIn("Nothing in this module is called 'Nightfall'. Its finds: Cap.", str(self.raised("Nightfall is exotic")))
        self.assertEqual(self.module.files(), before)
        self.assertIn("epic", self.make("Cap is epic").lower())

    def test_only_finds_that_are_others_now_are_counted(self):
        self.make("two rare rings and an epic dagger for level 8")
        self.assertIn("1 find that is there has gone along", self.make("the rarity Epic is pink"))
        self.assertNotIn("gone along", self.make("the rarity Uncommon is from level 2"))
        self.assertIn("Epic and Legendary have the same color", self.make("the rarity Legendary is pink"))

    def test_a_find_says_how_rare_it_is_and_only_once(self):
        self.make("an epic ring for level 9")
        self.make("the rarity Epic is called Heroic and is pink")
        self.make("the rarity Heroic is teal")
        [fields] = self.finds().values()
        name = next(iter(fields["LocalizedName"].entries.values()))
        self.assertEqual((colortext.pieces(name)[0][1], self.story(fields)[-1], [piece for piece in self.story(fields) if piece in ("Epic", "Heroic")]), (colortext.rgb("teal"), "Heroic", ["Heroic"]))
        self.assertEqual({key: variables_of(fields)[key] for key in (finds.RARITY, finds.CALLED)}, {finds.RARITY: 4, finds.CALLED: "Heroic"})
        self.assertEqual(self.make("which rarities are there?").count("Heroic"), 2)
        self.assertIn("4. Heroic: teal, 40 in 1000", self.make("which rarities are there?"))

    def test_no_name_and_no_story_comes_twice(self):
        for _ in range(3):
            self.make("eight rare finds for level 10")
        those = [*self.finds().values()]
        names, stories = [colortext.title(one["LocalizedName"]) for one in those], [self.story(one)[0] for one in those]
        self.assertEqual((len(those), len(set(names)), len(set(stories))), (24, 24, 24))
        self.assertEqual([name for name in names if name.lower() in {ware.name.lower() for ware in test_shops.WARES} or legends.KNOWN_BY_ALL.search(name)], [])
        self.assertGreater(len({variables_of(one)[finds.TALE] for one in those}), 18)  # of 28, though not each fits each thing

    def test_the_same_words_in_the_same_module_make_the_same(self):
        shown = self.make("three rare finds for level 8")
        with paper.opened(world()) as other:
            other.call("new_area", name="Old Crypt", tileset="tkeep", rooms="a hall")
            self.assertEqual("\n".join(other.call("make_finds", what="three rare finds for level 8")), shown)

    def test_chests_hand_them_out(self):
        self.module.call("place", area=self.area, things=[{"kind": "placeable", "what": "Keep Chest", "x": x, "y": 15} for x in (3, 5, 7)])
        told = self.make("the chests hand out four rare finds for level 8, one in ten, again after 20 minutes")
        root = load_gff(self.module.files()[f"{self.area}.git"])[0]
        boxes = [one for one in root["Placeable List"] if str(one["OnOpen"]) == "au_rare"]
        self.assertEqual({(variables_of(one)["AU_RARE"], variables_of(one)["AU_RARE_AGAIN"], str(one["OnDeath"])) for one in boxes}, {(10, 1200, "au_rare")})
        self.assertIn("in 10 of 100 cases", told)
        again = self.make("every chest holds one of them")  # that is about the chance, and makes nothing new
        self.assertTrue("hold one of them as long as any are left" in again and "Of what is there already" in again and len(self.finds()) == 4, again)
        waits = {int(name[-1]): value.split() for name, value in variables_of(root).items() if name.startswith("AU_RARE_")}
        self.assertEqual({code: n for n, codes in waits.items() for code in codes}, {code: variables_of(fields)[finds.RARITY] for code, fields in self.finds().items()})
        self.assertTrue({"au_rare.nss", "au_rare.ncs"} <= {*self.module.files()})
        name = colortext.title(next(iter(self.finds().values()))["LocalizedName"])
        self.make(f"{name} is legendary")  # its list goes along
        code = next(code for code, fields in self.finds().items() if colortext.title(fields["LocalizedName"]) == name)
        self.assertIn(code, variables_of(load_gff(self.module.files()[f"{self.area}.git"])[0])["AU_RARE_5"].split())
        self.make("no more rare finds in the chests")
        root = load_gff(self.module.files()[f"{self.area}.git"])[0]
        self.assertEqual(([one for one in root["Placeable List"] if str(one["OnOpen"]) == "au_rare"], [name for name in variables_of(root) if name.startswith("AU_RARE_")], len(self.finds())), ([], [], 4))

    def test_a_find_for_one_chest_lies_in_that_one(self):
        self.module.call("place", area=self.area, things=[{"kind": "placeable", "what": "Keep Chest", "x": x, "y": 15} for x in (3, 5, 7)])
        boxes = lambda: [variables_of(one) for one in load_gff(self.module.files()[f"{self.area}.git"])[0]["Placeable List"] if str(one["OnOpen"]) == "au_rare"]
        self.assertIn("One chest in Old Crypt", self.make("put a legendary ring called Lonely for level 9 in a chest"))
        [box] = boxes()
        self.assertEqual({key: box.get(key) for key in (finds.CHANCE, finds.OWN, "AU_RARE_5")}, {finds.CHANCE: 100, finds.OWN: 1, "AU_RARE_5": "lonely"})
        self.make("the chests hand out two rare rings for level 9, 10%")  # the others do that, and this one keeps what it has
        self.assertEqual(sorted((box[finds.CHANCE], box.get("AU_RARE_5", "")) for box in boxes()), [(10, ""), (10, ""), (100, "lonely")])
        self.make("Lonely is rare")
        self.assertEqual([box["AU_RARE_3"] for box in boxes() if finds.OWN in box], ["lonely"])
        self.assertIn("in the chests of", self.make("list all rare finds"))
        self.make("no more finds")
        self.assertEqual((boxes(), len(self.finds())), ([], 3))

    def test_finds_for_several_areas(self):
        self.module.call("new_area", name="Deep Mine", tileset="tkeep", rooms="a hall")
        areas = [name[:-4] for name in self.module.files() if name.endswith(".git")]
        self.assertIn("No area has a chest", str(self.raised("all chests everywhere hold a rare ring")))
        self.module.call("place", area=self.area, things=[{"kind": "placeable", "what": "Keep Chest", "x": 5, "y": 15}])
        self.make("the chests hand out a rare ring for level 4")  # only one area has any
        for area in areas:
            self.module.call("place", area=area, things=[{"kind": "placeable", "what": "Keep Chest", "x": 7, "y": 15}])
        waits = lambda area: {*finds.Bench.listed_in(load_gff(self.module.files()[f"{area}.git"])[0])}
        self.assertEqual([len(waits(area)) for area in sorted(areas, key=lambda area: area != self.area)], [1, 0])
        self.make("the chests in the Old Crypt and the Deep Mine hand out two rare daggers for level 8")
        self.assertEqual((len(waits(areas[0]) & waits(areas[1])), len(self.finds())), (2, 3))
        self.assertIn("Say in which area", str(self.raised("the chests hand out a rare ring")))
        self.assertIn("No area is called 'the Lost Hall'", str(self.raised("the chests in the Old Crypt and the Lost Hall hand out two rare daggers")))
        self.make("a common ring called Pin for level 8 in the chests of the mine and the crypt")
        self.assertTrue(all("pin" in waits(area) for area in areas))
        self.make("a rare ring called Hat for level 8 in the chests of the Deep Mine and a rare ring called Cap for level 8 in the old crypt")
        self.assertEqual([[code for code in ("hat", "cap") if code in waits(area)] for area in sorted(areas, key=lambda area: area != self.area)], [["cap"], ["hat"]])

    def test_what_was_put_on_a_chest_later_stays_and_so_does_its_own_treasure(self):
        self.module.call("place", area=self.area, things=[{"kind": "placeable", "what": "Keep Chest", "x": 5, "y": 15}])
        chest = lambda: load_gff(self.module.files()[f"{self.area}.git"])[0]["Placeable List"][-1]

        def change(work):
            root, kind = load_gff(self.module.files()[f"{self.area}.git"])
            work(root["Placeable List"][-1])
            self.module.check.kept |= {f"{self.area}.git": packed(root, kind)}
        rows = lambda: [module_check.scripts_of(chest(), event) for event in finds.NEXT]
        change(lambda box: box.update(OnOpen=gff.ResRef("my_gold")))
        self.make("the chests hand out two rare finds for level 8")
        self.make("the chests hand out an epic ring for level 8")
        self.assertEqual(rows(), [["au_rare", "my_gold"], ["au_rare"]])
        with mock.patch.object(module_check, "CHAINS", [*module_check.CHAINS, {"au_later": "LATER"}]):
            change(lambda box: module_check.in_front(box, "OnOpen", "au_later"))
            self.make("the chests hand out a rare dagger for level 8")
            self.assertEqual(rows(), [["au_later", "au_rare", "my_gold"], ["au_rare"]])
            self.make("no more rare finds in the chests")
            self.assertEqual((rows(), [name for name in variables_of(chest()) if name.startswith(("AU_RARE", "AU_NEXT"))]), ([["au_later", "my_gold"], []], []))

    def test_a_shop_sells_them(self):
        self.module.call("make_person", who="Hilda: an old merchant", area=self.area)
        told = self.make("Hilda sells an epic ring called Moonwell for level 9")
        self.assertIn("Moonwell for", told)
        [code] = self.finds()
        self.assertTrue([name for name, data in self.module.files().items() if name.endswith((".utm", ".git")) and code.encode() in data])

    def test_an_item_of_the_module_gets_a_rarity_and_keeps_its_magic(self):
        code = "my_blade"
        fields = load_gff(test_shops.item(code, "Old Blade", 9000, 1))[0]
        fields["PropertiesList"] = gff.List([gff.Struct(0, PropertyName=gff.Word(6), Subtype=gff.Word(0), CostTable=gff.Byte(1), CostValue=gff.Word(2), Param1=gff.Byte(255), Param1Value=gff.Byte(0), ChanceAppear=gff.Byte(100))])
        self.module.check.kept |= {f"{code}.uti": packed(fields, b"UTI ")}
        told = self.make("tag all items of the module for level 8")
        self.assertIn("1 item got", told)
        [mine] = self.finds().values()
        self.assertEqual((variables_of(mine)[finds.CALLED], mine["PropertiesList"], self.story(mine)), ("Epic", fields["PropertiesList"], ["Epic"]))  # 9,000 of 19,200 is 47 %
        self.assertIn("No item", self.make("tag all items of the module for level 8"))
        self.make("Old Blade is legendary, story: My grandfather had it.")
        [mine] = self.finds().values()
        self.assertEqual(self.story(mine), ["My grandfather had it.", "Legendary"])

    def test_what_can_not_be_made_is_said(self):
        for words, part in (("a rare potion", "is for weapons"), ("the chests in Nowhere hand out a rare ring", "No area is called"), ("hello there", "It isn't clear"), ("the chests hand out a rare ring", "can be opened")):
            with self.assertRaisesRegex(Exception, part):
                self.make(words)
        self.assertEqual(self.finds(), {})

    def test_the_preview_tells_its_story(self):
        self.make("an epic ring called Moonwell for level 9")
        [fields] = self.finds().values()
        told = dict(row[:2] for row in scenes.told_of(fields))
        self.assertTrue(told["Rarity"].startswith("Epic, for level 9") and told["Before it is identified"] and not told["Its story"].endswith("Epic"), told)

    def test_the_list_of_a_wish_finds_them(self):
        wish = "three rare finds for level 8"
        [demand] = rareasked.hears(wish)
        files = lambda: self.module.files()
        self.assertEqual(rareasked.checks(demand, files(), [self.area])[0], demands.MISSING)
        self.make(wish)
        self.assertEqual(rareasked.checks(demand, files(), [self.area]), (demands.THERE, ""))


class Told(unittest.TestCase):
    def test_each_story_fits_one_thing_and_several(self):
        """"These boots was", "it hangs" of gloves: every tale is told about one thing and about several, and none keeps a gap"""
        for tale in legends.TALES:
            for thing, many in (("sword", False), ("boots", True)):
                teller = legends.Teller(random.Random(tale.key), (), ())
                teller.tale = lambda _, tale=tale: tale
                one = teller.tell(thing, many, (), "blade", "frost", "", "the Old Crypt")
                words = f"{one.seen} {one.told}"
                self.assertNotRegex(words, r"[{}]|  |\b(?:boots|they|These) (?:was|is|has)\b|\b(?<!as if )(?:it|It|sword) (?:were|are|have)\b", (tale.key, thing))
                self.assertIn("last seen near the Old Crypt", one.told)


class Chests(test_scripts.World):
    """An area with chests, and somebody who opens them"""
    HERO = Object(1)

    def __init__(self, lists, chance=100, again=0, own="", often=None):
        for name in (path.stem for path in SCRIPTS.glob("*.nss")):
            test_scripts.built.setdefault(name, Compiler(source, debug_info=True).compile(f"{name}.nss")[:2])
        super().__init__({"name": "Hero", "tag": ""})
        self.module, self.area, self.box, self.made, self.ran, self.dice = Object(50), Object(900), Object(60), [], [], random.Random(7)
        self.beings |= {self.module: {"name": "Module", "items": []}, self.box: {"name": "Chest", "items": [], "area": self.area}}
        self.vars |= {(self.module, f"AU_RARITY_{n}"): tier.written() for n, tier in enumerate(often or tiers.USUAL, 1)}
        self.gone = set()  # blueprints that nobody has any more
        self.vars |= {(self.area, f"AU_RARE_{n}"): codes for n, codes in lists.items()} | {(self.box, "AU_RARE"): chance, (self.box, "AU_RARE_AGAIN"): again, (self.box, "AU_NEXT_RARE"): own}

    def opens(self, event=OPENED, takes=True):
        """-> what lies in it. takes: and is gone then"""
        self.event = {"event": event, "who": self.HERO}
        test_scripts.Machine("au_rare", self, self.box).run()
        there = [self.beings[one]["name"] for one in self.beings[self.box]["items"]]
        if takes:
            self.beings[self.box]["items"] = []
        return there

    def next_one(self, **more):
        """Another chest of the area, that is as this one was"""
        self.vars = {key: value for key, value in self.vars.items() if key != (self.box, "AU_RARE_DONE")} | {(self.box, name): value for name, value in more.items()}
        self.links = {}

    def CreateItemOnObject(self, code, who, *_):
        if code in self.gone:
            return NOBODY
        self.beings[it := Object(1000 + len(self.made))] = {"name": code, "items": []}
        self.vars[it, "AU_RARITY"] = 1
        self.beings[who]["items"].append(it)
        self.made.append(code)
        return it
    GetModule = lambda self: self.module
    GetArea = lambda self, _: self.area
    Random = lambda self, most: self.dice.randrange(most) if most > 0 else 0
    ExecuteScript = lambda self, name, *_: self.ran.append(name)


class Played(unittest.TestCase):
    def test_the_script_in_the_library_is_the_one_that_was_compiled(self):
        rows = dict(line.split() for line in (SCRIPTS / "compiled.txt").read_text("utf-8").splitlines() if line and not line.startswith("#"))
        self.assertEqual(rows, {"au_rare": hashlib.sha256(source("au_rare.nss")).hexdigest()}, "The source was changed: compile it and put its fingerprint into compiled.txt")
        self.assertFalse(re.search(r"[^\x00-\x7f]", source("au_rare.nss").decode()))
        try:
            nwscript = terrain.found_file("nwscript.nss")[0]
        except (ValueError, OSError):  # GitHub has no game
            self.skipTest("needs the installed game")
        self.assertEqual(Compiler(lambda one: nwscript if one == "nwscript.nss" else source(one)).compile("au_rare.nss")[0], finds.script_files()["au_rare.ncs"])

    def test_each_find_comes_once(self):
        chests = Chests({2: "one two", 3: "three", 5: "five"})
        had = []
        for _ in range(8):
            had += chests.opens()
            chests.vars.pop((chests.box, "AU_RARE_DONE"), None)  # the next chest of the area
        self.assertEqual(sorted(had), ["five", "one", "three", "two"])

    def test_after_all_were_found_they_come_again_only_where_chests_fill_again(self):
        chests = Chests({2: "one two"}, again=60)
        had = []
        for _ in range(4):
            had += chests.opens()
            self.assertEqual(chests.opens(), [])  # the same one a second later
            chests.passes(61)
        self.assertEqual((sorted(had[:2]), sorted(had[2:])), (["one", "two"], ["one", "two"]))

    def test_a_find_that_nobody_took_keeps_the_next_one_away(self):
        chests = Chests({2: "one two"}, again=60)
        self.assertEqual(len(chests.opens(takes=False)), 1)
        chests.passes(61)
        self.assertEqual(len(chests.opens(takes=False)), 1)

    def test_what_somebody_put_into_a_chest_keeps_no_find_away(self):
        """Its own treasure may have a rarity, too"""
        chests = Chests({2: "one two"}, again=60)
        chests.beings[mine := Object(70)] = {"name": "my_gem", "items": []}
        chests.vars[mine, "AU_RARITY"] = 3
        chests.beings[chests.box]["items"].append(mine)
        self.assertEqual(len(chests.opens(takes=False)), 2)

    def test_a_find_that_nobody_has_any_more_takes_no_turn(self):
        chests = Chests({2: "lost gone there"})
        chests.gone = {"lost", "gone"}
        self.assertEqual(chests.opens(), ["there"])
        chests.next_one()
        chests.vars[chests.area, "AU_RARE_2"] = "lost gone"
        self.assertEqual(chests.opens(), [])  # and the script comes to an end

    def test_in_a_module_without_rarities_the_usual_ones_count(self):
        """An area that was exported has its finds with it, and not what stands in the module"""
        came = collections.Counter()
        for seed in range(60):
            chests = Chests({2: "plain", 5: "best"})
            chests.vars = {key: value for key, value in chests.vars.items() if not key[1].startswith("AU_RARITY_")}
            chests.dice.seed(seed)
            came.update(chests.opens())
        self.assertTrue(came["plain"] > 5 * came["best"] and sum(came.values()) == 60, came)

    def test_an_area_that_fills_again_frees_no_find_for_another(self):
        chests = Chests({2: "one"}, again=60)
        chests.vars[other := Object(901), "AU_RARE_2"] = "one"
        self.assertEqual(chests.opens(), ["one"])
        chests.passes(61)
        self.assertEqual(chests.opens(), ["one"])  # all of this area were found, so they begin again here
        chests.area = other
        chests.next_one(AU_RARE_AGAIN=0)
        self.assertEqual(chests.opens(), [])

    def test_a_chest_with_finds_of_its_own_holds_them_all_and_nothing_else(self):
        chests = Chests({2: "plain", 3: "blue"})
        chests.vars |= {(chests.box, "AU_RARE_OWN"): 1, (chests.box, "AU_RARE_4"): "epic other", (chests.box, "AU_RARE_5"): "best"}
        self.assertEqual(sorted(chests.opens()), ["best", "epic", "other"])
        chests.next_one()
        self.assertEqual(chests.opens(), [])  # they are out, and it was not said that they come again
        chests.next_one(AU_RARE_OWN=0)
        self.assertEqual(len(chests.opens()), 1)

    def test_the_rarer_the_less_often(self):
        came = collections.Counter()
        for seed in range(150):
            chests = Chests({2: "plain", 3: "blue", 5: "best"})
            chests.dice.seed(seed)
            came.update(chests.opens())
        self.assertTrue(came["plain"] > 2 * came["blue"] > 0 and came["blue"] > came["best"], came)
        chests = Chests({2: "one"}, chance=0)
        self.assertEqual(chests.opens(), [])

    def test_what_stood_there_before_still_happens(self):
        chests = Chests({2: "one"}, own="my_own")
        chests.vars[chests.box, "AU_NEXT_RARE_DEATH"] = "my_end"
        chests.opens()
        chests.opens(event=BROKEN)
        self.assertEqual((chests.ran, chests.made), (["my_own", "my_end"], ["one"]))


if __name__ == "__main__":
    unittest.main()
