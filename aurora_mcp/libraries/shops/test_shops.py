"""Tests of the library "shops": who sells what in a sentence, what a level can afford, the store that comes of it, and how it opens. On a made-up game: neither the installed one nor the toolset is needed."""
import hashlib
import io
import re
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops"))]
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff
from nwn.nwscript.comp import Compiler

import aurora_mcp
import shelf

if not shelf.SHELF:
    shelf.load()
import counter
import demands
import dialogs
import forsale
import goods
import hakbox
import homemade
import keeping
import paper
import shops
import terrain
import test_smallgame
import trading
from creatures import text
from module_check import load_gff, packed, variables_of, with_variables
from shelf import Where

table = test_smallgame.table
# (blueprint, its folders and its name, what it is worth, whether it has powers, its row in KINDS). For each level a single thing may cost 100 gold more
WARES = tuple(goods.Ware(code, path.rpartition(" > ")[2], path.rpartition(" > ")[0], price, bool(magic), kind) for code, path, price, magic, kind in (
    ("x_sword", "Weapons > Bladed > Longswords > Longsword", 15, 0, 1), ("x_sword1", "Weapons > Bladed > Longswords > Longsword +1", 90, 1, 1), ("x_sword2", "Weapons > Bladed > Longswords > Longsword +2", 450, 1, 1),
    ("x_sword3", "Weapons > Bladed > Longswords > Sword of Storms", 950, 1, 1), ("x_dagger", "Weapons > Bladed > Daggers > Dagger", 2, 0, 5), ("x_dagger1", "Weapons > Bladed > Daggers > Dagger +1", 95, 1, 5),
    ("x_axe", "Weapons > Axes > Battleaxes > Battleaxe", 10, 0, 0), ("x_arrow", "Weapons > Ammunition > Arrows > Arrow", 0, 0, 20), ("x_staff", "Weapons > Mage-Specific > Staves > Staff of Fire", 400, 1, 6),
    ("x_mail", "Armor > Medium > Chainmail", 150, 0, 2), ("x_plate", "Armor > Heavy > Full Plate", 1500, 0, 2), ("x_shield", "Armor > Shields > Large Shield", 50, 0, 3), ("x_shield1", "Armor > Shields > Large Shield +1", 98, 1, 3),
    ("x_ale", "Miscellaneous > Potions > Ale", 4, 0, 9), ("x_wine", "Miscellaneous > Potions > Wine", 8, 0, 9), ("x_cure1", "Miscellaneous > Potions > Potion of Cure Light Wounds", 10, 1, 9),
    ("x_cure2", "Miscellaneous > Potions > Potion of Cure Moderate Wounds", 60, 1, 9), ("x_heal", "Miscellaneous > Potions > Potion of Heal", 600, 1, 9), ("x_fire", "Miscellaneous > Scrolls > Fireball", 540, 1, 10),
    ("x_light", "Miscellaneous > Scrolls > Light", 12, 1, 10), ("x_torch", "Miscellaneous > Other > Torch", 1, 0, 11), ("x_fish", "Miscellaneous > Other > Fish", 4, 0, 12), ("x_ring", "Miscellaneous > Rings > Ring of Stars", 92, 1, 13)))
KINDS = [*test_smallgame.KINDS, "potion pot 0 0x00000 **** ****", "scroll scr 0 0x00000 **** ****", "torch tor 0 0x00000 **** ****", "food foo 0 0x00000 **** ****", "ring rin 0 0x00000 **** ****", *["none **** 0 0x00000 **** ****"] * 6,
         "arrow arr 0 0x00000 **** ****"]
WIDE, PANEL = {0: (1, 4), 2: (2, 3), 3: (2, 3), 9: (1, 2), 13: (1, 1)}, {0: 1, 1: 1, 5: 1, 6: 1, 20: 1, 2: 0, 3: 0, 9: 2, 10: 2, 13: 3}
BASE = table("label Name ItemClass ModelType EquipableSlots WeaponWield WeaponSize ReqFeat0 ReqFeat1 ReqFeat2 ReqFeat3 ReqFeat4 InvSlotWidth InvSlotHeight StorePanel",
             *(f"{row.split()[0]} 1 {' '.join(row.split()[1:])} **** **** **** **** **** {' '.join(map(str, WIDE.get(n, (1, 2))))} {PANEL.get(n, 4)}" for n, row in enumerate(KINDS)))
VALUES = table("LABEL MAXSINGLEITEMVALUE", *(f"{n} {n * 100}" for n in range(1, 11)))
YARD = types.SimpleNamespace(dearest=lambda level: 100 * level, tables=lambda name: hakbox.Table(BASE) if name == "baseitems" else None)


def world():
    """The small keep with these things in its palette. For kept results, too"""
    small, shelves = test_smallgame.world(), []

    def folder(entries, names):
        if not names:
            return entries
        one = next((one for one in entries if str(one.get("NAME", "")) == names[0]), None)
        if one is None:
            entries.append(one := gff.Struct(0, NAME=gff.CExoString(names[0]), LIST=gff.List()))
        return folder(one["LIST"], names[1:])
    root, kind = load_gff(small.files["itempalstd.itp"])
    shelves = root["MAIN"]
    for ware in WARES:
        folder(shelves, ware.lies.split(" > ")).append(gff.Struct(0, NAME=gff.CExoString(ware.name), RESREF=gff.ResRef(ware.code)))
    things = {f"{ware.code}.uti": item(ware.code, ware.name, ware.price, ware.kind, ware.magic) for ware in WARES}
    return small.with_files({"itempalstd.itp": packed(root, kind), "baseitems.2da": BASE, "itemvalue.2da": VALUES} | things)


def item(code, name, price, kind, magic=False):
    out = io.BytesIO()
    gff.write(out, gff.Struct(0xFFFFFFFF, LocalizedName=text(name), Tag=gff.CExoString(name), Cost=gff.Dword(price), AddCost=gff.Dword(0), BaseItem=gff.Int(kind), Plot=gff.Byte(0), Cursed=gff.Byte(0), Stolen=gff.Byte(0), StackSize=gff.Word(1),
                              TemplateResRef=gff.ResRef(code), ModelPart1=gff.Byte(1), PropertiesList=gff.List([gff.Struct(0, PropertyName=gff.Word(6))] * magic)), counter.FileMagic(b"UTI "))
    return out.getvalue()


def as_said(words, wares=WARES, own=()):
    """What a sentence says about a shop, without all that it doesn't say"""
    some = lambda those: [f"{f'{one.many} ' * bool(one.many)}{'magic ' if one.magic else 'plain ' if one.magic is False else ''}{'fine ' * one.fine}{one.title or '?' + one.lost}" for one in those]
    offer, nothing = trading.read(words, wares, own), trading.Offer()._asdict()
    return {name: some(value) if isinstance(value, tuple) else value for name, value in offer._asdict().items() if value != nothing[name] or type(value) is not type(nothing[name])}


class WhoElse(unittest.TestCase):
    def test_somebody_else_is_no_part_of_what_is_sold(self):
        """ "Bread, her son Pip carries flour sacks" was the offer of the shop, and nobody heard of Hilda or of old Quint"""
        for wish, shop in (("A bakery where Hilda sells bread, her son Pip carries flour sacks, and a cat sleeps.", "Hilda sells bread"), ("A shop where old Quint sells potions and torches.", "old Quint sells potions and torches"),
                           ("Hilda sells bread, two cold drinks and his best torches.", "Hilda sells bread, two cold drinks and his best torches")):
            with self.subTest(wish):
                self.assertEqual([one.words for one in forsale.hears(wish)], [shop])


class Words(unittest.TestCase):
    def test_who_sells_what(self):
        for words, who, sold in (
                ("a stout blacksmith who sells weapons and armor", "a stout blacksmith", ["weapons", "armor"]), ("the smith sells swords and shields", "the smith", ["swords", "shields"]), ("she sells flowers", None, ["flowers"]), ("she sells pipes", None, ["?pipes"]),
                ("Old Marta: a fat innkeeper who sells ale and bread", "Old Marta: a fat innkeeper", ["ale", "bread"]), ("two merchants who sell cloth and jewels", "two merchants", ["cloth", "jewelry"]),
                ("an elf with rare longswords and tower shields for sale", "an elf", ["fine longswords", "shields"]), ("a seller of magic scrolls", "a seller", ["scrolls"]), ("swords and shields", None, ["swords", "shields"]),
                ("a trader selling healing potions, scrolls of fireball and lamp oil", "a trader", ["healing potions", "scrolls of fireball", "?lamp oil"]), ("a smith who sells swords and repairs armor", "a smith who repairs armor", ["swords"]),
                ("a wizard who sells ordinary and magic staves", "a wizard", ["magic staves"]), ("a merchant who sells ten healing potions and everything", "a merchant", ["10 healing potions", "goods for every day"]),
                ('an innkeeper with a red beard who says "Come in!" and sells ale', 'an innkeeper with a red beard who says "Come in!"', ["ale"]), ("the smith sells swords, longswords and Sword of Storms", "the smith", ["swords", "longswords", "Sword of Storms"])):
            had = as_said(words)
            self.assertEqual((had.get("who"), had.get("goods")), (who, sold), words)
        self.assertEqual(as_said("a merchant who sells ale, bread and lucky charms")["goods"], ["ale", "bread", "?lucky charms"])  # the last one was lost
        self.assertEqual(as_said("a merchant who sells ale, bread and charms")["goods"], ["ale", "bread", "?charms"])  # one row with one "and": its last word is one of them
        self.assertEqual(as_said("a witch who sells potions, herbs and dried frogs")["goods"][2:], ["?dried frogs"])
        for others in ("ale, bread and greets dwarves", "ale, bread and sings", "ale and bread and gossips"):
            self.assertEqual(as_said(f"a merchant who sells {others}")["goods"], ["ale", "bread"], others)
        self.assertEqual(as_said("a merchant who sells the Crown of Kings", own=(goods.Ware("crown", "Crown of Kings", "", 5000, True, 4, True),))["goods"], ["1 the Crown of Kings"])  # there is only one of what the user made
        self.assertIn("who sells", as_said("a guard who tells everybody that the smith sells swords").get("lost", "") + " who sells")  # gossip is no shop
        self.assertNotIn("goods", as_said("a guard who tells everybody that the smith sells swords"))

    def test_the_terms_of_the_trade(self):
        for words, terms in (
                ("the smith sells swords for level 5", {"level": 5}), ("the smith sells swords for level 3 to 5", {"level": 5}), ("the shop is for level 8 now", {"level": 8}), ("Berta sells ale for half the price", {"times": 0.5}),
                ("Berta sells ale at 120 percent", {"asks": 120}), ("20 percent cheaper", {"times": 0.8}), ("Berta sells ale 20 percent cheaper", {"times": 0.8}), ("Berta sells ale half price", {"times": 0.5}), ("Berta sells ale twice as dear", {"times": 2.0}), ("everything should be twice the price", {"times": 2.0}), ("Berta sells ale cheaply", {"asks": 100}), ("Berta's shop is very expensive", {"asks": 300}),
                ("the smith pays only 20 percent", {"pays": 20}), ("the smith buys nothing", {"pays": 0}), ("the smith pays well", {"pays": 60}), ("Berta buys stolen goods", {"stolen": True}), ("Berta buys no stolen goods", {"stolen": False}),
                ("the smith has 1,500 gold and pays at most 100 gold for one thing", {"gold": 1500, "most": 100}), ("the smith buys only swords and shields", {"only": ["swords", "shields"]}), ("the smith never buys potions", {"never": ["potions"]}),
                ("the smith buys everything", {"only": []}), ("the smith buys everything but swords and shields", {"only": [], "never": ["swords", "shields"]}), ("the smith buys everything, but pays badly", {"only": [], "pays": 15}), ("the smith identifies things for 50 gold", {"knows": 50}), ("the smith doesn't identify anything", {"knows": -1}), ("the smith never runs out", {"each": 0}), ("the smith has two of each", {"each": 2}),
                ("the smith's shop is open from eight to six", {"hours": "8-18"}), ("the shop is always open", {"hours": trading.ALWAYS}), ("from 8 to 18", {"hours": "8-18"}), ("only at night", {"hours": "20-6"}), ("Berta sells ale only at night", {"hours": "20-6"}), ("Berta sells ale only", {}), ("a fence who sells rings at night", {"hours": "20-6"}), ("a smith who sells swords, open from 9 am to 5 pm", {"hours": "9-17"})):
            had = as_said(words)
            self.assertEqual({name: value for name, value in had.items() if name not in ("who", "goods")}, terms, words)
        for words in ("everything is 20 percent cheaper", "the smith also sells ale, and everything is 20 percent cheaper", "the smith sells ale and swords, all of it at 20 percent less, everything 20 percent cheaper"):
            self.assertEqual((as_said(words)["times"], "everything" in str(as_said(words))), (0.8, False), words)  # that is about prices, and no goods called "everything"
        self.assertEqual(as_said("the smith sells swords at noon and sleeps at night"), {"who": "the smith", "goods": ["swords"], "hours": "12-14", "lost": "sleeps at night"})  # the night is not about the shop

    def test_what_comes_and_what_goes(self):
        for words, who, change in (
                ("the smith also sells rings", "the smith", {"more": ["rings"]}), ("the smith sells rings, too", "the smith", {"more": ["rings"]}), ("add ten healing potions to the smith's shop", "the smith", {"more": ["10 healing potions"]}),
                ("he now also has shields and helmets", None, {"more": ["shields", "helmets"]}), ("no scrolls", None, {"less": ["scrolls"]}), ("take the scrolls out", None, {"less": ["scrolls"]}),
                ("the smith no longer sells scrolls", "the smith", {"less": ["scrolls"]}), ("weapons, armor, ten healing potions, no scrolls", None, {"goods": ["weapons", "armor", "10 healing potions"], "less": ["scrolls"]}),
                ("close the smith's shop", "the smith", {"closes": True}), ("the smith sells nothing any more", "the smith", {"closes": True}), ("close the shop", None, {"closes": True})):
            had = as_said(words)
            self.assertEqual((had.pop("who", None), had), (who, change), words)

    def test_shops_in_a_wish(self):
        for wish, those, rest in (
                ("a small smithy with a stout blacksmith who sells weapons and armor, and a fat innkeeper who sells ale", ["a stout blacksmith sells weapons and armor", "a fat innkeeper sells ale"], "a small smithy with a stout blacksmith, and a fat innkeeper"),
                ("the king sits on the throne and the smith sells swords", ["the smith sells swords"], "the king sits on the throne"), ("a smith who sells all kinds of armor and a lot of potions, a guard", ["a smith sells all kinds of armor and a lot of potions"], "a smith, a guard"), ("a smith who sells swords, greets dwarves and has a red beard", ["a smith sells swords"], "a smith, greets dwarves and has a red beard"),
                ("an innkeeper who sells ale, three tables and a fireplace", ["an innkeeper sells ale"], "an innkeeper, three tables and a fireplace"), ("an innkeeper who sells ale, a guard and two farmers", ["an innkeeper sells ale"], "an innkeeper, a guard and two farmers"),
                ("an innkeeper who says 'Come in!' and sells ale from 8 to 22", ["an innkeeper who says 'Come in!' who sells ale from 8 to 22"], "an innkeeper who says 'Come in!'"),
                ("a merchant who sells traps and tools for locks, a nun", ["a merchant sells traps and tools for locks"], "a merchant, a nun"), ("a priest who sells scrolls of protection from evil and a nun", ["a priest sells scrolls of protection from evil"], "a priest, and a nun"),
                ("At the door stands an innkeeper named Tom who sells ale", ["an innkeeper named Tom sells ale"], "At the door stands an innkeeper named Tom"), ("In the hall sits an old smith who sells swords", ["an old smith sells swords"], None),
                ("a merchant with swords and shields for sale", ["a merchant sells swords and shields"], "a merchant"), ("a dog, a cat, with flowers for sale", None, None), ("a tavern where nobody sells anything", [], None),
                ("a guard who says 'The smith sells swords'", [], None), ("a guard who tells that the smith sells swords", [], None), ("a farmer who wants to sell his land", [], None), ("a thief who sells his soul", [], None),
                ("a thief who sells secrets", [], None), ("the smith doesn't sell swords", [], None), ("a king whose kingdom was sold", [], None)):
            had = [*demands.heard_by(forsale.hears, wish, (), wish, [])]
            if those is not None:
                self.assertEqual([one.how.partition('what="')[2][:-2] for one in had], those, wish)
            if rest is not None:
                self.assertEqual(demands.without(wish, had), rest, wish)
        self.assertEqual({one.kind for one in had} | {"shop"}, {"shop"})
        self.assertIn("shop", demands.KINDS)  # a kind that isn't there is dropped without a word

    def test_words_that_were_left_over(self):
        def its(words, tool="make_person", alone=True, before="", area="keep"):
            where = Where(area=area)
            where.tool, where.alone, where.before = tool, alone, before
            return (forsale.takes([words], where) or {}).get("what")
        self.assertEqual(its("who sells swords", before="a stout smith"), "a stout smith sells swords")
        for before in ("a guard, Berta: a smith in blue", "a guard and Berta, a smith in blue"):  # she stands there by then, maybe beside another smith. Before that nobody would know who she is
            self.assertEqual((its("who sells swords", before=before), its("who sells swords", "furnish", before=before)), ("Berta sells swords", f"{before[before.index('Berta'):]} who sells swords"), before)
        self.assertEqual(its("who sells swords", before="a king, a queen, a smith in blue"), "a smith in blue sells swords")
        self.assertEqual(its("the smith sells swords", before="a king and"), "the smith sells swords")
        self.assertEqual(its("a smith who sells swords", "new_area", alone=False), "a smith who sells swords")  # who is still to be made comes with the shop
        self.assertIsNone(its("who sells swords", "new_area", before="a smith"))  # and stays in one piece until then
        self.assertIsNone(its("who sells swords", before="a smith", area=""))
        self.assertIsNone(its("two guards"))


class Goods(unittest.TestCase):
    stock = lambda self, words, level, wares=WARES, **more: goods.stock(goods.good(words, wares)._replace(**more), wares, YARD, level, goods.seeded("shop", level, words))
    codes = lambda self, *given, **more: {ware.code: many for ware, many in self.stock(*given, **more).wares}

    def test_what_words_mean(self):
        for words, title, codes in (("swords", "swords", ()), ("three healing potions", "healing potions", ()), ("longswords", "longswords", ()), ("longsword", "longsword", ("x_sword",)), ("battleaxes", "battleaxes", ()), ("Sword of Storms", "Sword of Storms", ("x_sword3",)), ("scrolls of fireball", "scrolls of fireball", ("x_fire",)),
                                    ("large shields", "large shields", ("x_shield", "x_shield1")), ("elven swords", "swords", ()), ("horses", "", ()), ("a bit of everything", "goods for every day", ())):
            one = goods.good(words, WARES)
            self.assertEqual((one.title, one.codes), (title, codes), words)
        self.assertEqual((goods.good("elven swords", WARES).lost, goods.good("swords of doom", WARES).lost), ("elven", "of doom"))  # what is lost is said
        self.assertEqual([goods.good(words, WARES).many for words in ("a bit of everything", "a wide selection of swords", "a lot of ale", "a sword", "three swords")], [0, 0, 0, 1, 3])
        icy = (*WARES, goods.Ware("x_ice", "Gloves of Fire and Ice", "Armor > Gloves", 90, True, 36))  # some names have an "and" in them, where a row of goods would go on
        self.assertEqual((as_said("the smith sells Gloves of Fire and Ice and swords", icy)["goods"], as_said("the smith sells gloves and ice", icy)["goods"]), (["Gloves of Fire and Ice", "swords"], ["gloves", "?ice"]))
        pond = goods.Ware("the_star", "The Star in the Pond", "", 90, True, 52, True)
        self.assertEqual([as_said(f"Hilda sells {words}", own=(pond,))["goods"] for words in ("The Star in the Pond", "swords, the star in the pond and ale", "Star in the Pond")], [["1 The Star in the Pond"], ["swords", "1 the star in the pond", "ale"], ["1 Star in the Pond"]])
        self.assertIsNone(goods.good("greets dwarves", WARES))
        self.assertEqual([one.title for one in goods.of_trade("a stout blacksmith in an apron")], ["weapons", "armor"])
        self.assertEqual(goods.of_trade("a king"), [])

    def test_a_shop_is_for_a_level(self):
        self.assertEqual(self.codes("weapons", 1), {"x_sword": 0, "x_dagger": 0, "x_axe": 0, "x_arrow": 0, "x_sword1": 1, "x_dagger1": 1})  # one of each with powers, and no end of the rest
        self.assertEqual({"x_sword2", "x_sword3"} & self.codes("weapons", 5).keys(), {"x_sword2"})
        self.assertIn("x_plate", self.codes("armor", 1))  # without powers it is for everybody who has the gold
        self.assertEqual(self.codes("healing potions", 1), {"x_cure1": 0})  # what is used up at once may cost only a part of that
        self.assertEqual(self.codes("healing potions", 5), {"x_cure1": 0, "x_cure2": 0})
        self.assertEqual(self.codes("magic swords", 1), {"x_sword1": 1})
        self.assertEqual(self.codes("plain swords", 5), {"x_sword": 0})
        self.assertEqual(self.codes("five healing potions", 5), {"x_cure1": 2, "x_cure2": 3})  # so many and no more, of the dear one more

    def test_what_is_too_dear_or_not_there(self):
        self.assertEqual(self.codes("scrolls of fireball", 6), {"x_fire": 0})  # called by its name it is wanted for itself, whatever a scroll may cost
        dear = self.stock("scrolls of fireball", 1)
        self.assertEqual(({ware.code for ware, _ in dear.wares}, dear.told), ({"x_fire"}, ("Fireball is worth 540 gold, more than somebody of level 1 can use: 100",)))
        dear = self.stock("magic staves", 2)
        self.assertEqual(({ware.code: many for ware, many in dear.wares}, dear.told), ({"x_staff": 1}, ("nothing of 'magic staves' is worth 200 gold or less, which is the most for level 2, so these are the cheapest: Staff of Fire (400)",)))
        self.assertEqual(goods.stock(goods.good("horses", WARES), WARES, YARD, 1, goods.seeded("x")), goods.Stock((), ("the game has nothing for 'horses'",)))

    def test_many_things_are_chosen_from_every_folder_and_always_the_same(self):
        many = tuple(goods.Ware(f"w{n}", f"Sword {n}", f"Weapons > Bladed > {'Longswords' if n % 9 else 'Rapiers'}", n, n > 100, 1) for n in range(1, 400))
        first, again = self.stock("weapons", 3, many), self.stock("weapons", 3, many)
        self.assertEqual(first, again)
        plain, better = [ware for ware, _ in first.wares if not ware.magic], [ware for ware, _ in first.wares if ware.magic]
        self.assertEqual((len(plain), len(better)), (goods.PLAINLY, goods.BETTER))
        self.assertGreater(sum("Rapiers" in ware.lies for ware in plain), 9)  # a ninth of all, and more than a ninth of the shop
        self.assertEqual({ware.price > 300 for ware in better}, {False})


class Counter(unittest.TestCase):
    def test_nothing_lies_on_something_else(self):
        size = counter.sizes(hakbox.Table(BASE))
        laid = counter.laid([(ware.code, ware.kind, True) for ware in WARES] * 3, size)
        for page, those in laid.items():
            fields = [(x + a, y + b) for code, x, y, _ in those for a in range(size[next(ware.kind for ware in WARES if ware.code == code)][1]) for b in range(size[next(ware.kind for ware in WARES if ware.code == code)][2])]
            self.assertEqual(len(fields), len(set(fields)), page)
            self.assertLess(max((x for x, _ in fields), default=0), counter.WIDE)
        self.assertEqual({page: {code for code, *_ in those} for page, those in laid.items()}[0], {"x_mail", "x_plate", "x_shield", "x_shield1"})  # armor on its own page, as the game shows it

    def test_a_store_is_read_as_it_was_written(self):
        laid = counter.laid([("x_sword", 1, True), ("x_cure1", 9, False), ("x_cure1", 9, False)], counter.sizes(hakbox.Table(BASE)))
        common = counter.fields("Berta's Shop", "shop_berta", "SHOP_BERTA", counter.USUAL | {"MarkUp": 120, "StoreGold": 500}, {1}, {9})
        for store in (load_gff(counter.blueprint(common, laid, "make_shop: Berta sells swords"))[0], counter.standing(common, laid, 1.0, 2.0, 0.0)):
            self.assertEqual(counter.there(store), {"x_sword": 0, "x_cure1": 2})
            self.assertEqual((counter.terms(store)["MarkUp"], counter.terms(store)["StoreGold"], [int(one["BaseItem"]) for one in store["WillOnlyBuy"]], [int(one["BaseItem"]) for one in store["WillNotBuy"]]), (120, 500, [1], [9]))
        self.assertEqual(counter.terms({}), counter.USUAL)


def somebody(name, talk="", x=5.0, **own):
    entry = gff.Struct(4, FirstName=text(name), LastName=text(""), Tag=gff.CExoString(name.upper().replace(" ", "_")), TemplateResRef=gff.ResRef(name.lower().replace(" ", "")[:16]), Conversation=gff.ResRef(talk), ScriptDialogue=gff.ResRef("nw_c2_default4"),
                       XPosition=gff.Float(x), YPosition=gff.Float(5.0), ZPosition=gff.Float(0.0), FactionID=gff.Word(2))
    with_variables(entry, own)
    return entry


def talk(*lines):
    return dialogs.written(dialogs.understood([*lines])[0])


def site(*those, files=None, **root):
    """An area with these people, as shops.py sees it"""
    root = gff.Struct(0xFFFFFFFF, **{"Creature List": gff.List(those), **root})
    return shops.Site("hall", "Hall", {"hall.git": packed(root, counter.FileMagic(b"GIT ")), "hall.are": b""} | (files or {}), root, YARD, WARES, ())


class Keepers(unittest.TestCase):
    def sells(self, there, words):
        """The same as make_shop does with a sentence, without a module -> the first who keeps the shop, their store, the answer"""
        offer = trading.read(words, there.wares, there.own)
        numbers = shops.keepers(there, offer.who, keeping.written(0, offer.each, offer.goods).partition(" | ")[2])
        done = shops.closed(there, numbers) if offer.closes else shops.made(there, offer, words, numbers)
        there.files.update(done.new)
        first = there.root["Creature List"][numbers[0]]
        return first, next((one for one in there.root.get("StoreList") or () if str(one["Tag"]) == keeping.store_of(first)), None), "\n".join(done.told)

    def test_a_shop_from_a_sentence_and_what_changes_it(self):
        there = site(somebody("Smith"), somebody("King"))
        smith, store, told = self.sells(there, "the smith sells swords and shields for level 1")
        self.assertEqual(counter.there(store), {"x_sword": 0, "x_sword1": 1, "x_shield": 0, "x_shield1": 1})
        self.assertEqual({name: value for name, value in variables_of(smith).items()}, {"AU_SHOP": "SHOP_SMITH", "AU_NEXT_TALK": "nw_c2_default4", "AU_SELLS": "level 1 | swords | shields", "AU_LAID": "x_shield x_shield1:1 x_sword x_sword1:1"})
        self.assertEqual((str(smith["ScriptDialogue"]), "shop_smith.utm" in there.files, float(store["XPosition"])), ("au_react", True, 5.0))
        self.assertIn("Smith sells 4 different things, for level 1 (as you said):\n- swords: Longsword for 23, Longsword +1 for 135\n- shields: Large Shield for 75, Large Shield +1 for 147\n2 of these things never run out, of the others there is one each.\n"
                      "Prices are 150 % of what a thing is worth. For what players bring it pays 35 %.", told)
        _, store, told = self.sells(there, "the smith also sells three healing potions, for level 5, and pays half")
        self.assertEqual(({code: many for code, many in counter.there(store).items() if "cure" in code or code == "x_sword2"}, counter.terms(store)["MarkDown"]), ({"x_cure1": 1, "x_cure2": 2, "x_sword2": 1}, 50))
        smith, store, told = self.sells(there, "the smith no longer sells swords")
        self.assertEqual((str(variables_of(smith)["AU_SELLS"]), any("sword" in code for code in counter.there(store)), len(there.root["StoreList"])), ("level 5 | shields | three healing potions | no swords", False, 1))
        _, store, _ = self.sells(there, "the smith sells one of each weapon")
        self.assertEqual(set(counter.there(store).values()), {1})
        self.assertIn("The game has no horses, so nobody can buy that yet.", self.sells(there, "the smith sells swords and horses")[2])
        self.assertNotIn("horses", self.sells(there, "the smith also sells ale")[2])  # once is enough

    def test_one_ware_that_nobody_has_leaves_the_shop_open(self):
        """A shop was refused as a whole for one word. Now they sell what such people sell, and the answer says what is missing"""
        there = site(somebody("Smith"), somebody("King"))
        _, store, told = self.sells(there, "the smith sells horses for level 1")
        self.assertIn("x_sword", counter.there(store))
        self.assertIn("The game has no horses, so nobody can buy that yet.", told)
        self.assertIn("Tell the user: instead of that Smith sells weapons, armor, as such people do.", told)
        _, store, told = self.sells(there, "the king sells horses for level 1")  # no trade at all: a bit of everything
        self.assertTrue(counter.there(store))
        self.assertIn("instead of that King sells goods for every day", told)
        _, store, told = self.sells(there, "the smith also sells dogs")  # their shop is there already, and stays as it is
        self.assertIn("x_sword", counter.there(store))
        self.assertNotIn("instead of that", told)

    def test_what_somebody_did_by_hand_stays(self):
        there = site(somebody("Smith"))
        _, store, _ = self.sells(there, "the smith sells swords for level 1")
        page = next(page for page in store["StoreList"] if page.get("ItemList"))
        page["ItemList"] = gff.List([one for one in page["ItemList"] if str(one["InventoryRes"]) != "x_sword1"] + [gff.Struct(5, InventoryRes=gff.ResRef("x_plate"), Repos_PosX=gff.Word(0), Repos_Posy=gff.Word(0), Charges=gff.Byte(7))])
        _, store, told = self.sells(there, "the smith also sells shields")
        self.assertEqual(counter.there(store), {"x_sword": 0, "x_shield": 0, "x_shield1": 1, "x_plate": 1})  # the sword +1 was taken out, the plate was put in
        self.assertEqual([int(one["Charges"]) for page in store["StoreList"] for one in page.get("ItemList") or () if "Charges" in one], [7])  # with all that it had
        self.assertIn("as before, put there by hand: Full Plate", told)
        _, store, _ = self.sells(there, "the smith also sells Longsword +1")  # who says its name wants it back
        self.assertIn("x_sword1", counter.there(store))
        there = there._replace(wares=(*WARES, goods.Ware("x_new", "Rapier", "Weapons > Bladed > Rapiers", 20, False, 1)))  # a hak came to the module since, and nobody has taken that rapier out
        self.assertIn("x_new", counter.there(self.sells(there, "the smith sells swords")[1]))
        there.files["shop_smith.utm"] = counter.blueprint(counter.fields("Mine", "shop_smith", "SHOP_SMITH", counter.USUAL), counter.laid([("x_torch", 11, True)], counter.sizes(hakbox.Table(BASE))), "my own shop")
        self.sells(there, "the smith also sells ale")
        self.assertEqual(counter.there(load_gff(there.files["shop_smith.utm"])[0]), {"x_torch": 0})  # a blueprint without our comment is the user's

    def test_a_store_that_stood_there_already(self):
        laid = counter.laid([("x_torch", 11, True), ("x_fish", 12, False)], counter.sizes(hakbox.Table(BASE)))
        there = site(somebody("Smith", AU_SHOP="MINE"), StoreList=gff.List([counter.standing(counter.fields("Mine", "mine", "MINE", counter.USUAL | {"MarkUp": 90}), laid, 1.0, 1.0, 0.0)]), files={"mine.utm": b""})
        _, store, told = self.sells(there, "the smith also sells swords for level 1")
        self.assertEqual((counter.there(store), counter.terms(store)["MarkUp"], str(store["Tag"]), there.files["mine.utm"]), ({"x_torch": 0, "x_fish": 1, "x_sword": 0, "x_sword1": 1}, 90, "MINE", b""))

    def test_who_keeps_it(self):
        there = site(somebody("Berta"), somebody("Smith"), somebody("Merchant"), somebody("Merchant"))
        for who, those in (("Berta", [0]), ("the smith", [1]), ("the merchant", [3]), ("the merchants", [2, 3]), ("two merchants", [2, 3]), ("a merchant", [3]), ("a baker", []), ("the baker", [])):
            self.assertEqual(shops.keepers(there, who), those, who)
        with self.assertRaisesRegex(ValueError, "It wasn't said who sells that. In Hall it could be: Smith, Merchant"):
            shops.keepers(there, "")
        self.sells(there, "the smith sells swords")
        self.assertEqual(shops.keepers(there, ""), [1])  # there is only one shop
        self.sells(there, "a merchant sells rings")
        self.assertEqual(shops.keepers(there, "a merchant", "ale"), [2])  # whoever has no shop yet
        self.sells(there, "a merchant sells ale")
        self.assertEqual([shops.keepers(there, "a merchant", again) for again in ("rings", "ale", "swords")], [[3], [2], []])  # the same words once more mean the same one, and other goods are for another merchant
        self.assertEqual([shops.may_be_made(there, trading.Offer(who=who)) for who in ("a baker", "the baker", "Hugo", "Hugo: a stout baker")], [True, True, False, True])
        self.assertIn("Nobody in Hall is called 'Hugo'", shops.nobody(there, "Hugo"))
        two = there._replace(files=there.files | {"inn.git": packed(gff.Struct(0xFFFFFFFF, **{"Creature List": gff.List([somebody("Baker")])}), counter.FileMagic(b"GIT ")), "inn.are": b""})
        self.assertIn('The baker stands in inn, not in Hall: call it with area="inn"', shops.nobody(two, "the baker"))
        self.assertFalse(shops.may_be_made(two, trading.Offer(who="the baker")))  # that one is meant, and no second one

    def test_for_which_level(self):
        level = lambda there, words="the smith sells swords", had=None: shops.level_for(there, trading.read(words, WARES), had)
        other = lambda **own: {"cave.git": packed(with_own(gff.Struct(0xFFFFFFFF, **{"Creature List": gff.List([somebody("Trader", **own)])}), own), counter.FileMagic(b"GIT ")), "cave.are": b""}

        def with_own(root, own):
            with_variables(root, {name: value for name, value in own.items() if name == shops.yardstick.OURS})
            return root
        self.assertEqual(level(site(somebody("Smith"))), (1, "nobody said one, and no area of this module is for a level yet"))
        self.assertEqual(level(site(somebody("Smith")), "the smith sells swords for level 7"), (7, "as you said"))
        self.assertEqual(level(site(somebody("Smith")), had=keeping.Kept(4, None, [], [])), (4, "as before"))
        self.assertEqual(level(site(somebody("Smith"), somebody("Trader", AU_SELLS="level 6 | rings"))), (6, "as the other shop here is"))
        self.assertEqual(level(site(somebody("Smith"), files=other(AU_LEVEL="5"))), (5, "as the other areas are"))
        self.assertEqual(level(site(somebody("Smith"), files=other(AU_SELLS="level 3 | rings"))), (3, "as the other shops of this module are"))
        here = site(somebody("Smith"))
        with_variables(here.root, {shops.yardstick.OURS: "9"})
        self.assertEqual(level(here), (9, "as this area is"))

    def test_what_is_bought_there(self):
        for words, terms, only, never in (("the smith buys nothing", {}, {shops.OF_NOBODY}, set()), ("the smith buys only swords", {}, {1, 5} - {5}, set()), ("the smith never buys potions", {}, set(), {9}), ("the smith pays 60 percent", {"MarkDown": 60}, set(), set()),
                                          ("the smith buys stolen goods and has 500 gold", {"BlackMarket": 1, "StoreGold": 500}, set(), set())):
            there = site(somebody("Smith"))
            store = self.sells(there, f"{words} and sells ale")[1]
            self.assertEqual((counter.terms(store), {int(one["BaseItem"]) for one in store["WillOnlyBuy"]}, {int(one["BaseItem"]) for one in store["WillNotBuy"]}), (counter.USUAL | terms, only, never), words)
        self.assertEqual(shops.bought(there, counter.USUAL, {shops.OF_NOBODY}, set()), "It buys nothing.")
        self.assertIn("it buys only weapons, shields", shops.bought(there, counter.USUAL, {0, 1, 5, 20, 3}, set()))  # as people say it, and not folder by folder
        store = self.sells(there, "the smith pays 40 percent")[1]
        self.assertEqual([*store["WillOnlyBuy"]], [])
        for words, only, never in (("the smith buys only swords and potions", {1, 9}, set()), ("the smith never buys potions", {1}, set()), ("the smith never buys swords", {shops.OF_NOBODY}, set()), ("the smith buys everything but potions", set(), {9})):
            store = self.sells(there, words)[1]  # one after the other: a store has one of both lists
            self.assertEqual(({int(one["BaseItem"]) for one in store["WillOnlyBuy"]}, {int(one["BaseItem"]) for one in store["WillNotBuy"]}), (only, never), words)

    def test_a_line_of_a_whole_conversation_opens_it(self):
        lines = [{"text": "Mind the sparks.", "replies": [{"text": "Who taught you?", "replies": ["My mother."]}, "Goodbye."]}]
        there = site(somebody("Smith", "smith_talk"), somebody("Boy", "smith_talk"), files={"smith_talk.dlg": talk(*lines)})
        smith, _, told = self.sells(there, "the smith sells swords")
        copy = str(smith["Conversation"])
        said = lambda name: [(line["text"], line["do"]) for line in dialogs.lines_in(there.files[f"{name}.dlg"])[0]["replies"]]
        self.assertEqual((said(copy), said("smith_talk")), ([("Who taught you?", ""), (shops.SHOW, "au_shop"), ("Goodbye.", "")], [("Who taught you?", ""), ("Goodbye.", "")]))  # the boy sells nothing
        self.assertEqual((variables_of(smith).get("AU_STORE"), "AU_SHOP" in variables_of(smith), str(smith["ScriptDialogue"]), {"au_shop.nss", "au_shop.ncs"} <= there.files.keys()), ("SHOP_SMITH", False, "nw_c2_default4", True))
        self.assertIn("belongs to others as well", told)
        self.assertEqual(said(str(self.sells(there, "the smith also sells ale")[0]["Conversation"])), said(copy))  # once is enough
        smith, store, _ = self.sells(there, "close the smith's shop")
        self.assertEqual((said(copy), store, variables_of(smith)), ([("Who taught you?", ""), ("Goodbye.", "")], None, {}))

    def test_a_line_that_is_there_already(self):
        asks = lambda *lines: [(line["text"], line["do"]) for line in dialogs.every(dialogs.lines_in(shops.with_line(talk(*lines))[0])) if line["do"]]
        self.assertEqual(asks({"text": "Yes?", "replies": ["What do you sell?", "Nothing."]}), [("What do you sell?", "au_shop")])
        deeper = {"text": "Yes?", "replies": [{"text": "What do you sell?", "replies": [{"text": "Swords. Will you see them?", "replies": ["Show me your wares.", "No."]}]}, "Nothing."]}
        self.assertEqual(asks(deeper), [("Show me your wares.", "au_shop")])  # the last one of several in a row
        self.assertEqual(asks({"text": "Yes?"}), [(shops.SHOW, "au_shop")])
        self.assertEqual([line["text"] for line in dialogs.every(dialogs.lines_in(shops.without_line(shops.with_line(talk(deeper))[0])))], [line["text"] for line in dialogs.every(dialogs.lines_in(talk(deeper)))])

    def test_when_it_is_open(self):
        there = site(somebody("Smith"))
        smith, _, told = self.sells(there, "the smith sells swords from 8 to 18")
        self.assertEqual((variables_of(smith)["AU_OPEN"], variables_of(smith)["AU_CLOSED"], variables_of(smith)["AU_SHOP"]), ("8-18", "We are closed. Come back at eight.", "SHOP_SMITH"))
        self.assertIn("open from 8:00 to 18:00", told)
        self.assertEqual(str(variables_of(self.sells(there, "the smith also sells ale")[0])["AU_OPEN"]), "8-18")
        self.assertNotIn("AU_OPEN", variables_of(self.sells(there, "the smith's shop is always open")[0]))

    def test_two_with_one_shop(self):
        there = site(somebody("Merchant"), somebody("Merchant"))
        self.sells(there, "two merchants who sell rings")
        tags = {keeping.store_of(one) for one in there.root["Creature List"]}
        self.assertEqual((tags, len(there.root["StoreList"])), ({"SHOP_MERCHANT"}, 1))
        shops.closed(there, [0])
        self.assertEqual((len(there.root["StoreList"]), [keeping.store_of(one) for one in there.root["Creature List"]]), (1, ["", "SHOP_MERCHANT"]))  # the other one goes on

    def test_whether_a_wish_was_done(self):
        there = site(somebody("Smith"))
        state = lambda words: forsale.checks(demands.Demand(words, "shop"), {"hall.git": packed(there.root, counter.FileMagic(b"GIT "))}, ["hall"])
        self.assertEqual(state("who sells swords"), (demands.MISSING, "nobody there keeps a shop yet"))
        self.sells(there, "the smith sells swords and ale")
        self.assertEqual((state("who sells swords"), state("who sells rings")), ((demands.THERE, ""), (demands.WRONG, "this shop sells ale, swords, and no rings")))
        self.assertIsNone(forsale.checks(demands.Demand("a table", "thing"), {}, []))
        known = keeping.Kept(1, None, [goods.Good("fish", "", lost="fish")], [])  # fish is no kind of goods, but one thing of the game is called so: "sells , and no fish"
        with mock.patch.object(keeping, "known", lambda entry: known):
            self.assertEqual(state("who sells fish"), (demands.WRONG, "this shop sells other things, and no fish"))
            with mock.patch.object(forsale.creatures, "called", lambda fields: "Smoked Fish"):
                self.assertEqual(state("who sells fish"), (demands.THERE, ""))
        self.assertEqual(keeping.tells(there.root["Creature List"][0]), [("Sells", "swords, ale, for level 1")])
        self.assertEqual(keeping.tells(somebody("King")), [])
        self.sells(there, "the smith also sells soap")
        self.assertEqual(state("who sells soap"), (demands.WRONG, "this shop sells ale, swords, and no soap"))  # nobody can buy what the game has none of, whatever the smith was asked to sell

    def test_questions(self):
        there = site(somebody("Smith"), somebody("King"))
        self.assertEqual(shops.listed(there), ['Nobody in Hall keeps a shop. make_shop(area, "a blacksmith sells swords and shields") makes one.'])
        self.sells(there, "the smith sells swords for level 1")
        self.assertEqual(shops.listed(there, "the smith")[0], "Smith sells 2 different things (swords, for level 1): Longsword, Longsword +1.")
        self.assertIn("The king sells nothing", shops.listed(there, "the king")[0])
        self.assertEqual([shops.asked(words) for words in ("what does the smith sell?", "which shops are there?", "what is in Berta's shop?", "what does she sell?")], ["the smith", "", "Berta", ""])


class OnPaper(unittest.TestCase):
    """The whole way, from a sentence to the saved module of a small game"""
    def test_a_smith_with_a_shop(self):
        with paper.opened(world()) as module:
            module.call("new_area", name="Keep", tileset="tkeep", rooms="a hall")
            said = "\n".join(map(str, module.call("make_person", area="Keep", who="a stout blacksmith who says 'Mind the sparks!' and sells weapons and shields for level 1")))
            self.assertIn("Library shops took 'sells weapons and shields for level 1', with make_shop", said)
            files = module.files()
            root = load_gff(files["keep.git"])[0]
            (smith,), (store,) = root["Creature List"], root["StoreList"]
            self.assertEqual((variables_of(smith)["AU_SHOP"], str(store["Tag"]), str(smith["ScriptDialogue"])), ("SHOP_BLACKSMITH", "SHOP_BLACKSMITH", "au_react"))
            self.assertEqual(counter.there(store), {"x_sword": 0, "x_dagger": 0, "x_axe": 0, "x_arrow": 0, "x_sword1": 1, "x_dagger1": 1, "x_shield": 0, "x_shield1": 1})
            self.assertLessEqual({"shop_blacksmith.utm", "au_react.ncs", "au_react.nss"}, files.keys())
            self.assertIn("they say their line with it", said)
            self.assertEqual(module.call("make_shop", area="Keep", what="what does the blacksmith sell?")[0].splitlines()[0], "Blacksmith sells 8 different things (weapons, shields, for level 1): Arrow, Battleaxe, Dagger, Dagger +1, Large Shield, Large Shield +1, Longsword, Longsword +1.")
            # a conversation that comes later: behind an open shop nobody would hear it
            said = "\n".join(map(str, module.call("write_conversation", name="smith_talk", speaker="BLACKSMITH", lines=[{"text": "Yes?", "replies": ["Show me your wares.", "Nothing."]}])))
            self.assertIn('players can say "Show me your wares.", and the shop opens', said)
            files = module.files()
            smith, = load_gff(files["keep.git"])[0]["Creature List"]
            self.assertEqual((variables_of(smith).get("AU_STORE"), "AU_SHOP" in variables_of(smith), str(smith["ScriptDialogue"]), "au_shop.ncs" in files), ("SHOP_BLACKSMITH", False, "", True))  # as it was before: people of the small game have no scripts
            self.assertEqual([line["do"] for line in dialogs.lines_in(files["smith_talk.dlg"])[0]["replies"]], ["au_shop", ""])

    def test_a_question_makes_nothing(self):
        """The story of the module had "a shop, in Smithy: what is sold here?", and that was a step for a script"""
        told = []
        with mock.patch.object(aurora_mcp, "made_here", []), mock.patch.object(shelf, "MADE", [told.append]), paper.opened(world()) as module:
            module.call("new_area", name="Keep", tileset="tkeep", rooms="a hall")
            for what in ("the innkeeper sells ale and wine", "what is sold here?", "What does the innkeeper sell"):
                self.assertIn("Innkeeper sells", str(module.call("make_shop", area="Keep", what=what)))
            for steps in ([(one.tool, one.given) for one in told], [(name, given) for name, given, _ in aurora_mcp.made_here]):
                self.assertEqual([given["what"] for name, given in steps if name == "make_shop"], ["the innkeeper sells ale and wine"])
        same = {"a.git": b"1"}
        self.assertTrue(aurora_mcp.only_asked("make_shop", {"what": "What is sold here?"}, same, dict(same)))
        for name, given, after in (("make_shop", {"what": "What is sold here?"}, {"a.git": b"2"}), ("make_shop", {"what": "a shop for swords", "area": "What Cheer Inn"}, same), ("make_sound", {"what": "Who goes there?"}, same), ("share_work", {"what": "the inn"}, same)):  # the last two make something outside of the module
            self.assertFalse(aurora_mcp.only_asked(name, given, same, after), given)

    def test_what_the_game_has_none_of_is_made_when_a_shop_sells_it(self):
        """Honey, candles, toys: the shop said that nobody can buy them yet"""
        with paper.opened(world()) as module:
            module.call("new_area", name="Keep", tileset="tkeep", rooms="a hall")
            before = module.files()
            said = "\n".join(map(str, module.call("make_shop", area="Keep", what="Honey Seller: a woman in a brown dress who sells honey, candles and wooden toys")))
            self.assertNotIn("the game has nothing", said)
            new = {name for name in module.files().keys() - before.keys() if name.startswith(homemade.MARK)}
            self.assertGreaterEqual(len(new), 3, new)
            self.assertIn("au_g_jar_honey.uti", {name.replace("jar_of", "jar") for name in new} | new)
            for name in new:
                item = load_gff(module.files()[name])[0]
                self.assertEqual((int(item["BaseItem"]) in (homemade.SMALL, homemade.WIDE, homemade.TALL), int(item["AddCost"]) > 0), (True, True), name)

    def test_a_good_has_the_name_that_was_said(self):
        """Wool was sold as a Bale of Cloth, and apple pies and honey cakes were both a Sweet Pie"""
        for said, name in (("wool", "Bale of Wool"), ("linen", "Bale of Linen"), ("cloth", "Bale of Cloth"), ("fresh apple pies", "Apple Pie"), ("honey cakes", "Honey Cake"), ("meat pies", "Meat Pie"), ("cakes", "Cake"), ("pies", "Sweet Pie")):
            self.assertEqual([thing.name for thing in goods.those_of(goods.good(said), goods.HOMEMADE)], [name], said)
        self.assertEqual(goods.good("pastries").parts, ("cakes", "pies"))

    def test_each_plain_good_has_a_name_of_its_own(self):
        self.assertEqual(len({one.code for one in homemade.THINGS}), len(homemade.THINGS))
        self.assertLessEqual(max(len(one.code) for one in homemade.THINGS), 16)
        for one in homemade.THINGS:
            self.assertTrue(not one.said and any(other.said and other.kind == one.kind for other in homemade.THINGS) or any(re.fullmatch(one.said, word, re.I) for word in (one.kind, one.kind.split(" and ")[0], one.name)), one)

    def test_the_merchant_ada_is_ada(self):
        """She was called Merchant Ada, and nothing could hang behind Ada"""
        for said, asked in (("The merchant Ada", "Ada: a merchant"), ("the old apple seller Rosa Brown", "Rosa Brown: an old apple seller"), ("the smith", "a smith"), ("A merchant from Waterdeep", "A merchant from Waterdeep"),
                            ("a man called Ada", "a man called Ada"), ("Ada", "Ada"), ("Old Marta: a fat innkeeper", "Old Marta: a fat innkeeper"), ("three merchants", "three merchants")):
            with self.subTest(said):
                self.assertEqual(shops.as_new(said), asked)

    def test_whoever_is_missing_is_made(self):
        with paper.opened(world()) as module:
            module.call("new_area", name="Keep", tileset="tkeep", rooms="a hall")
            said = "\n".join(map(str, module.call("make_shop", area="Keep", what="the innkeeper sells ale and wine")))
            self.assertIn("Made 'Innkeeper'", said)
            self.assertIn("Innkeeper sells 2 different things, for level 1", said)
            before = module.files()
            for words, why in (("Berta sells rings", "Nobody in Keep is called 'Berta'"), ("close the smith's shop", "Nobody in Keep is called 'the smith'"), ("the innkeeper sells", "Nothing was understood that Innkeeper's shop shall have")):
                with self.assertRaisesRegex(Exception, why, msg=words):
                    module.call("make_shop", area="Keep", what=words)
            self.assertEqual(module.files().keys(), before.keys())
            its = lambda: {str(one["Tag"]): variables_of(one).get("AU_SHOP") for one in load_gff(module.files()["keep.git"])[0]["Creature List"]}
            module.call("make_person", area="Keep", who="the innkeeper has a red beard")
            self.assertEqual(its(), {"INNKEEPER": "SHOP_INNKEEPER"})  # who is changed keeps the shop
            for who in ("a blacksmith", "Hilda, a blacksmith who sells armor", "a tall blacksmith who sells weapons"):
                module.call("make_person", area="Keep", who=who)
            self.assertEqual(its(), {"INNKEEPER": "SHOP_INNKEEPER", "BLACKSMITH": None, "HILDA": "SHOP_HILDA", "BLACKSMITH2": "SHOP_BLACKSMITH"})  # and not the first of several blacksmiths


class Compiled(unittest.TestCase):
    source = staticmethod(lambda name: shops.SCRIPT.with_name(name).read_bytes().replace(b"\r\n", b"\n") if shops.SCRIPT.with_name(name).is_file() else test_smallgame.functions().get(name))

    def test_the_file_is_what_the_source_says(self):
        """compiled.txt has the fingerprint of the source that au_shop.ncs was made from, so a changed source without a new .ncs is seen on every computer"""
        self.assertEqual(shops.SCRIPT.with_name("compiled.txt").read_text("utf-8").split()[-1], hashlib.sha256(self.source("au_shop.nss")).hexdigest())

    def test_the_real_functions_give_the_same_bytes(self):
        try:
            nwscript = terrain.found_file("nwscript.nss")[0]
        except (ValueError, OSError):  # GitHub has no game
            self.skipTest("needs the installed game")
        find = lambda name: nwscript if name == "nwscript.nss" else self.source(name)
        self.assertEqual(Compiler(find, debug_info=False).compile("au_shop.nss")[0], shops.SCRIPT.with_suffix(".ncs").read_bytes())


if __name__ == "__main__":
    unittest.main()
