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


def source(name):
    file = SCRIPTS / name
    return file.read_bytes().replace(b"\r\n", b"\n") if file.is_file() else test_smallgame.functions().get(name)


def said(words, there=tiers.USUAL, titles=("Old Crypt", "The Sunken Ruins")):
    """What a sentence says about finds, in short: "2 epic ring", and beside it what else it says"""
    order = rareasked.read(words, [*there], test_shops.WARES, (), titles)
    some = lambda want: " ".join(filter(None, [str(want.many), there[want.tier].name if want.tier is not None else "", want.good.said if want.good else "", *(theme.key for theme in want.themes), f"+{want.plus}" if want.plus else "", want.name]))
    return [some(want) for want in order.wants], {name: value for name, value in order._asdict().items() if name not in ("wants", "marks") and value != order._field_defaults[name]}


class Rarities(unittest.TestCase):
    def changed(self, words, there=tiers.USUAL):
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

    def test_what_can_not_be_is_said_and_nothing_changes(self):
        for words, part in (("the rarity Golden is red", "There is no rarity 'Golden'"), ("the rarity Rare is one in 5000", "One in 1000"), ("the rarity Uncommon is 95 percent", "more than all finds"), ("the rarities are Fine and fine", "each another one"),
                            ("remove the rarity Golden", "There are: Common"), ("rename the rarity Rare to Epic", "already")):
            with self.assertRaisesRegex(ValueError, re.escape(part)):
                tiers.changed([*tiers.USUAL], words)
        self.assertIsNone(tiers.changed([*tiers.USUAL], "three rare finds"))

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
                ("Excalibur, a legendary longsword", ["1 Legendary longsword Excalibur"], {}), ("Three rings, a dagger", ["3 rings", "1 dagger"], {}), ('Winterbrand: a legendary longsword', ["1 Legendary longsword Winterbrand"], {}),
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

    def test_own_words_are_taken_to_the_letter(self):
        [one] = rareasked.read('a ring called "The Third Door": story: It was found twice. Nobody lost it, they say. Before it is identified: It hums, softly.', [*tiers.USUAL], test_shops.WARES).wants
        self.assertEqual((one.name, one.told, one.seen), ("The Third Door", "It was found twice. Nobody lost it, they say.", "It hums, softly."))
        [one] = rareasked.read('an epic dagger, hint: "It is warm, always.", for level 9', [*tiers.USUAL], test_shops.WARES).wants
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
        self.assertTrue("in 100 of 100 cases" in again and "Of what is there already" in again and len(self.finds()) == 4, again)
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
