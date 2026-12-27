"""Tests: what people wear, chests hold and shops sell is whole in an area, for the toolset makes empty things of bare names. Needs no game."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: E402,F401  must come before nwn.environ is used
from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402
from nwn import erf, gff  # noqa: E402
from nwn.types import FileMagic  # noqa: E402

import aurora_mcp  # noqa: E402
import copies  # noqa: E402
import footprint  # noqa: E402
import hakbox  # noqa: E402
import paper  # noqa: E402
import whole  # noqa: E402
from module_check import load_gff, packed, read_module  # noqa: E402
from test_smallgame import table  # noqa: E402

NOBODY = 0xFFFFFFFF


def item(code, base=16, **more):
    return packed(gff.Struct(NOBODY, TemplateResRef=gff.ResRef(code), Tag=gff.CExoString(code.upper()), BaseItem=gff.Int(base), Comment=gff.CExoString("x"), PaletteID=gff.Byte(1), **more), FileMagic(b"UTI "))


def worn(slot, code):
    return gff.Struct(slot, EquippedRes=gff.ResRef(code))


def kept(number, code, **more):
    return gff.Struct(number, InventoryRes=gff.ResRef(code), Repos_PosX=gff.Word(number), Repos_Posy=gff.Word(0), **more)


EMPTY = {"TemplateResRef": gff.ResRef(""), "BaseItem": gff.Int(0), "Tag": gff.CExoString("")}
GUARD = {"TemplateResRef": gff.ResRef("guard"), "Tag": gff.CExoString("GUARD"), "Equip_ItemList": gff.List([worn(2, "coat"), worn(16, "blade"), worn(64, "nowhere")]),
         "ItemList": gff.List([kept(0, "coat", Dropable=gff.Byte(1))])}
CHEST = {"TemplateResRef": gff.ResRef("chest"), "Tag": gff.CExoString("CHEST"), "ItemList": gff.List([kept(0, "blade"), kept(1, "coat")])}
SHOP = {"ResRef": gff.ResRef("shop"), "Tag": gff.CExoString("SHOP"), "StoreList": gff.List([gff.Struct(0, ItemList=gff.List([kept(0, "coat", Infinite=gff.Byte(1))])), gff.Struct(4)])}
FILES = {"coat.uti": item("coat"), "blade.uti": item("blade", 1), "guard.utc": packed(gff.Struct(NOBODY, **GUARD), FileMagic(b"UTC ")), "chest.utp": packed(gff.Struct(NOBODY, **CHEST), FileMagic(b"UTP ")),
         "shop.utm": packed(gff.Struct(NOBODY, **SHOP), FileMagic(b"UTM "))}


def area(**lists):
    """The .git of an area with these: creatures, placeables, stores"""
    return packed(gff.Struct(NOBODY, **{name.replace("_", " "): gff.List([gff.Struct(whole.LISTS[name.replace("_", " ")], **one) for one in those]) for name, those in lists.items()}), FileMagic(b"GIT "))


def all_there():
    return area(Creature_List=[GUARD], Placeable_List=[CHEST], StoreList=[SHOP])


class Whole(unittest.TestCase):
    find = staticmethod(whole.finder(FILES))

    def test_what_somebody_wears_is_whole_in_the_area(self):
        made = whole.with_things(gff.Struct(4, **GUARD), self.find)
        coat, blade = made["Equip_ItemList"]  # one that is nowhere is left out
        self.assertEqual((coat.struct_id, int(coat["BaseItem"]), "EquippedRes" in coat, "Comment" in coat, "PaletteID" in coat, float(coat["XPosition"])), (2, 16, False, False, False, -1.0))
        self.assertEqual((blade.struct_id, str(blade["TemplateResRef"])), (16, "blade"))
        (carried,) = made["ItemList"]
        self.assertEqual((int(carried["Repos_PosX"]), "InventoryRes" in carried, int(carried["Dropable"])), (0, False, 1))
        placed = load_gff(whole.things(area(Creature_List=[{**GUARD, "Comment": gff.CExoString("x"), "Tail": gff.Byte(2)}]), None, self.find)[0])[0]["Creature List"][0]
        self.assertEqual((int(placed["Tail_New"]), "Tail" in placed, str(placed["Comment"]), len(placed["Equip_ItemList"])), (2, False, "x", 2))  # an older file calls it Tail. Of creatures alone the toolset keeps the comment in here, too

    def test_a_thing_is_called_after_its_file(self):
        """In some haks another name stands in the file of a thing. In an area nobody found its blueprint again then"""
        chest = whole.with_things(gff.Struct(4, ItemList=gff.List([kept(0, "axe")])), whole.finder(FILES | {"axe.uti": item("old_axe")}))
        self.assertEqual(str(chest["ItemList"][0]["TemplateResRef"]), "axe")

    def test_chests_and_shops_too(self):
        git, _ = whole.things(all_there(), None, self.find)
        root = load_gff(git)[0]
        self.assertEqual([str(one["TemplateResRef"]) for one in root["Placeable List"][0]["ItemList"]], ["blade", "coat"])
        self.assertEqual([int(one["Repos_PosX"]) for one in root["Placeable List"][0]["ItemList"]], [0, 1])
        first, last = root["StoreList"][0]["StoreList"]
        self.assertEqual((str(first["ItemList"][0]["TemplateResRef"]), int(first["ItemList"][0]["Infinite"]), last.struct_id, "ItemList" in last), ("coat", 1, 4, False))
        self.assertEqual(whole.lacking(root), [])

    def test_without_a_finder_an_area_stays_as_it_is(self):
        git, _ = whole.things(all_there())
        self.assertEqual(str(load_gff(git)[0]["Creature List"][0]["Equip_ItemList"][0]["EquippedRes"]), "coat")

    def test_what_is_whole_stays_as_it_is(self):
        """A coat that somebody dyed by hand is no longer that of its blueprint"""
        mine = gff.Struct(2, TemplateResRef=gff.ResRef("coat"), Tag=gff.CExoString("COAT"), BaseItem=gff.Int(16), Cloth1Color=gff.Byte(33))
        data = area(Creature_List=[{**GUARD, "Equip_ItemList": gff.List([mine]), "ItemList": gff.List([])}])
        self.assertEqual(whole.refilled(data, self.find), (data, []))
        self.assertEqual(int(load_gff(whole.things(data, None, self.find)[0])[0]["Creature List"][0]["Equip_ItemList"][0]["Cloth1Color"]), 33)

    def test_what_the_toolset_adds_to_an_area_is_there_from_the_start(self):
        """Seen when it saved one that was made here: seventy chests and barrels had no picture any more. Theirs was there by its name, and the toolset only knows the number"""
        tables = {"portraits": table("BaseResRef Sex", "**** 0", "plc_x05_ 4"), "skills": table("Label", "Hide", "Ride", "Spot")}
        mail = item("mail", ArmorPart_LThigh=gff.Byte(4), PropertiesList=gff.List([gff.Struct(1240424, PropertyName=gff.Word(6))]))
        old = {"Tag": gff.CExoString("OLD"), "TemplateResRef": gff.ResRef("old")}
        somebody = {**old, "Equip_ItemList": gff.List([worn(2, "mail")]), "SkillList": gff.List([gff.Struct(0, Rank=gff.Byte(2))])}
        data = area(Creature_List=[somebody], Placeable_List=[{**old, "Portrait": gff.ResRef("PO_plc_x05_"), "Bearing": gff.Float(4.712389)}, {**old, "Portrait": gff.ResRef("po_strange_")}],
                    StoreList=[{**SHOP, "TemplateResRef": gff.ResRef("shop"), "ID": gff.Byte(5)}])
        with mock.patch.object(hakbox, "read_table", lambda name, haks=(): (hakbox.Table(tables[name]), "")):
            root = load_gff(whole.things(data, None, whole.finder({**FILES, "mail.uti": mail}))[0])[0]
        (one,), (chest, strange), (shop,) = root["Creature List"], root["Placeable List"], root["StoreList"]
        self.assertEqual((int(chest["PortraitId"]), "Portrait" in chest, round(float(chest["Bearing"]), 4)), (1, False, -1.5708))
        self.assertEqual((str(strange["Portrait"]), "PortraitId" in strange), ("po_strange_", False), "nobody knows its number, and none is no picture")
        worn_, = one["Equip_ItemList"]
        self.assertEqual({name: int(worn_[name]) for name in ("Cursed", "ArmorPart_Robe", "xArmorPart_Robe", "xArmorPart_LThig")}, {"Cursed": 0, "ArmorPart_Robe": 0, "xArmorPart_Robe": 0, "xArmorPart_LThig": 4})
        self.assertEqual((worn_["PropertiesList"][0].struct_id, [int(row["Rank"]) for row in one["SkillList"]], type(one["DecayTime"]), "Comment" in one), (0, [2, 0, 0], gff.Dword, False))
        self.assertEqual((str(shop["ResRef"]), int(shop["StoreGold"]), {"TemplateResRef", "ID"} & {*shop}), ("shop", -1, set()))

    def test_an_empty_thing_becomes_what_the_blueprint_has(self):
        data = area(Creature_List=[{**GUARD, "Equip_ItemList": gff.List([gff.Struct(2, **EMPTY), gff.Struct(16, **EMPTY)])}],
                    Placeable_List=[{**CHEST, "ItemList": gff.List([gff.Struct(0, **EMPTY), gff.Struct(1, **EMPTY)])}, {"TemplateResRef": gff.ResRef("unknown"), "ItemList": gff.List([gff.Struct(0, **EMPTY)])}])
        made, who = whole.refilled(data, self.find)
        root = load_gff(made)[0]
        self.assertEqual(who, ["GUARD", "CHEST"])  # nobody knows what the third one had
        self.assertEqual([(one.struct_id, str(one["TemplateResRef"])) for one in root["Creature List"][0]["Equip_ItemList"]], [(2, "coat"), (16, "blade")])
        self.assertEqual([str(one["TemplateResRef"]) for one in root["Placeable List"][0]["ItemList"]], ["blade", "coat"])

    def test_the_toolset_on_paper_empties_bare_names_like_the_real_one(self):
        """So a tool that hands over bare names is caught by every test on paper"""
        root = load_gff(paper.Module.opened(all_there()))[0]
        self.assertEqual({len(whole.lacking(root)), *(int(one["BaseItem"]) for one in root["Creature List"][0]["Equip_ItemList"])}, {3, 0})
        good = whole.things(all_there(), None, self.find)[0]
        self.assertEqual(paper.Module.opened(good), good)


class Made(unittest.TestCase):
    def test_whoever_is_placed_in_a_wish_keeps_what_they_wear(self):
        """From the wish to the finished module, with a toolset that makes empty things of bare names"""
        import test_store
        town = test_store.world()
        named = {"FirstName": whole.words("Guard"), "Appearance_Type": gff.Word(6), "LastName": whole.words()}
        town = town._replace(module={**town.module, **FILES, "guard.utc": packed(gff.Struct(NOBODY, **GUARD, **named), FileMagic(b"UTC "))})
        with paper.opened(town, looks_first=True) as module:
            paper.aurora_mcp.recipes.add(1, "", "Guard", [["place", {"area": "mill", "things": [{"kind": "creature", "what": "guard", "x": 5, "y": 5}]}]])
            said = module.call("make_it", number=1, user_said="yes, make it")[0]
            self.assertIn("creature Guard at (5, 5) m", said)
            self.assertNotIn("not as planned", said)
            guard = next(one for one in load_gff(module.files()["mill.git"])[0]["Creature List"] if str(one["TemplateResRef"]) == "guard")
        self.assertEqual([(one.struct_id, str(one["TemplateResRef"])) for one in guard["Equip_ItemList"]], [(2, "coat"), (16, "blade")])


class Empty(unittest.TestCase):
    """The toolset saves no module without an area"""
    def test_a_wish_with_a_hak_is_made_in_a_module_without_an_area(self):
        """A wedding with a ring and a cake of its own: its hak came first, a blueprint was imported into the empty module, and nothing could be saved any more"""
        import test_smallgame
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            self.assertEqual(module.areas(), [])
            module.call("new_area", name="Chapel", tileset="tkeep", width=5, height=5, rooms="an empty chamber")
            module.call("make_thing", what="Wedding Ring: a gold ring", size=[0.3, 0.3], area="Chapel", x=25, y=25, hak="rings")
            said = str(module.yes()[0])
            self.assertEqual((module.areas(), module.haks().keys(), "rings" in str(aurora_mcp.module_haks())), (["chapel"], {"rings"}, True), said)
            self.assertIn("Made as shown: 1. new area Chapel; 2.", said)  # all at once, and not one by one because the import failed
            self.assertEqual(len(load_gff(module.files()["chapel.git"])[0]["Placeable List"]), 1)

    def test_own_things_alone_are_made_once(self):
        """A sword as the only wish: its hak was written, then nobody could begin in an area that isn't there, and the sword was made once more, beside the files of the first"""
        import test_smallgame
        made = []
        for first in (False, True):
            with paper.opened(test_smallgame.world(), looks_first=first) as module, mock.patch.object(hakbox, "write", wraps=hakbox.write) as write:
                module.call("make_thing", what="a black longsword with gold trim")
                said = str(module.yes()[0]) if first else "Made as shown: 1. thing a black longsword"
                self.assertIn("Made as shown: 1. thing a black longsword", said)
                made.append((module.haks(), {name: data for name, data in module.files().items() if name.endswith(".uti")}, write.call_count, module.areas()))
                module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")
                module.yes()
                self.assertIn("Black Longsword", str(load_gff(module.files()["itempalcus.itp"])[0]))  # with the first area the palette lists it
        self.assertEqual(made[0], made[1])
        self.assertEqual((len(made[1][1]), made[1][2:]), (1, (1, [])))

    def test_before_any_module_is_open_it_is_shown_first_too(self):
        """A war hammer was written into the user's hak at once, and nobody had seen it: what goes into a hak only was shown first while a module was open, and for the makers from Blender not even that worked"""
        import test_smallgame
        sword = ("make_thing", dict(what="a black longsword with gold trim", name="Nightfall"))
        tower = ("make_placeable", dict(hak="my_things", code="my_tower", name="Watchtower", model="tower.glb"))
        for tool, values in (sword, tower):
            with self.subTest(tool), paper.opened(test_smallgame.world(), looks_first=True) as module:
                with mock.patch.object(aurora_mcp, "session", None):
                    self.assertIn("SHOWN ONLY. NOTHING WAS MADE YET. Preview 1:", module.call(tool, **values)[0])
                    self.assertEqual((module.haks(), len(module.scenes)), ({}, 1))
                    said = str(module.yes()[0])
                self.assertIn("No module is open: open_module, then add_haks(['my_things'], on_top=True)", said)
                self.assertRegex(said, r"\nIt is in my_things\.hak, and no module has it yet: say which one shall have it\.$")
                self.assertEqual([*module.haks()], ["my_things"])

    def test_what_was_shown_before_goes_on_in_the_module_that_is_opened(self):
        """Else the preview was gone with the first module, and the agent believed that the sword was on its way"""
        import test_smallgame
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            with mock.patch.object(aurora_mcp, "session", None):
                module.call("make_thing", what="a black longsword with gold trim", name="Nightfall")
                self.assertEqual(aurora_mcp.goes_on_here(), "")
            self.assertIsNone(aurora_mcp.open_wish())
            self.assertRegex(aurora_mcp.goes_on_here(), r"^\nSHOWN ONLY\. NOTHING WAS MADE YET\. Preview 1 was shown before, and goes on in this module: 1\. thing Nightfall")
            self.assertEqual((aurora_mcp.goes_on_here(), aurora_mcp.open_wish().number), ("", 1))
            module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")
            said = str(module.yes()[0])
            self.assertIn("Made as shown: 1. thing Nightfall", said)
            self.assertEqual(([name for name in module.files() if name.endswith(".uti")], module.areas(), "my_things" in str(aurora_mcp.module_haks())), (["nightfall.uti"], ["hall"], True))

    def test_somebody_of_another_module_comes_before_the_first_area(self):
        import test_store
        town = test_store.world()
        for first in (False, True):
            with self.subTest(first=first), paper.opened(town._replace(module={}, others={"mills": town.module}), looks_first=first) as module:
                module.call("store", do="add", what="mills")
                module.call("store", do="take", what="mills > The Miller")
                module.yes()
                self.assertEqual(("miller.utc" in module.files(), module.areas()), (True, []))

    def test_who_needs_an_area_is_told_so_before_anybody_says_yes(self):
        """The window for levels opens only in an area. Somebody was shown, the user said yes, their sword came into the hak, and only then it was said"""
        import test_smallgame
        none_yet = lambda: self.assertRaisesRegex(ToolError, "this module has none yet. Make one with new_area")
        for first in (False, True):
            with self.subTest(first=first), paper.opened(test_smallgame.world(), looks_first=first) as module, mock.patch.object(hakbox, "write", wraps=hakbox.write) as write:
                with none_yet():
                    module.call("make_person", who="Hild: a guard with a black longsword with gold trim")
                self.assertEqual((aurora_mcp.open_wish(), write.call_count, [name for name in module.files() if name[-4:] in (".utc", ".uti")]), (None, 0, []))
                module.call("make_thing", what="a black longsword with gold trim")
                module.yes()
                with none_yet():
                    module.call("preview", tool="edit_blueprint", values={"kind": "item", "name": "black_longswo", "values": {"Cost": 5}})
                module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")
                self.assertIn("Hild", str(module.call("make_person", who="Hild: a guard with a black longsword with gold trim", area="Hall")[0]))  # in the same wish as the hall

    def test_an_item_that_was_shown_first_keeps_its_name_its_price_and_its_magic(self):
        """The answer was "Made as shown", and the armor had its old name, its old price and no magic. Beside it lay a second one, or "king's mail.uti", which is no name for a file"""
        import test_smallgame
        from jobs import Jobs
        price, magic = {"Additional Cost": 200}, [{"effect": "Damage Bonus > Cold", "value": "1d6 Damage"}]
        for title, code, values, effects, later in (("King's Mail", "kings_mail", {}, None, ""), ("dusk", "dusk", {"Color": "black", "Item Name": "Duskfall"}, None, ""),
                                                    ("Frost Bite", "frost_bite", price, magic, "Additional Cost, Damage Bonus > Cold"), ("dawn", "dawn", {"Color": "black", **price}, None, "Additional Cost")):
            with self.subTest(title), paper.opened(test_smallgame.world(), looks_first=True) as module:
                module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")
                module.yes()
                before, by_hand = {*module.files()}, []
                said = module.call("edit_blueprint", name=title, copy_of="nw_aarcl004", kind="item", values=values, effects=effects)[0]
                self.assertEqual(f"No picture shows this, it is set after the yes: {later}." in said, bool(later), said)
                self.assertEqual(sorted({*aurora_mcp.wish.changes} & {f"{code}.uti", *(name for name in aurora_mcp.wish.changes if name.endswith(".uti"))}), [f"{code}.uti"])
                called = values.get("Item Name") or (title if title.lower() != code else "")
                with mock.patch.object(Jobs, "blueprint", lambda self, *given, **more: by_hand.append(given) or ["done"]):
                    module.yes()
                if later:  # its window in the toolset gets all that was said, for that one does it
                    (kind, name, wants, like, does, *_), = by_hand
                    self.assertEqual((kind, name, like, [*does]), ("item", code, "nw_aarcl004", effects or []))
                    self.assertEqual((wants["Additional Cost"], wants.get("Item Name", "")), (200, called))
                else:
                    self.assertEqual((by_hand, {name for name in {*module.files()} - before if name.endswith(".uti")}), ([], {f"{code}.uti"}))
                    self.assertIn(called, str(load_gff(module.files()[f"{code}.uti"])[0]["LocalizedName"].entries))

    def test_an_item_that_is_only_shown_so_far_gets_another_color_itself(self):
        """There were two after the yes: the old one and "spikyguard2" """
        import test_smallgame
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")
            for more in ({"copy_of": "nw_aarcl004", "values": {"Color": "black"}}, {"values": {"Metal 2": "gold"}}, {"values": {"Item Name": "Dusk"}}):
                module.call("edit_blueprint", name="old_mail", **more)
                self.assertEqual([name for name in aurora_mcp.wish.changes if name.endswith(".uti")], ["old_mail.uti"], more)
            module.yes()
            self.assertEqual([name for name in module.files() if name.endswith(".uti")], ["old_mail.uti"])
            made = load_gff(module.files()["old_mail.uti"])[0]
            self.assertNotEqual(int(made["Metal1Color"]), int(made["Metal2Color"]))  # black, and gold
            self.assertIn("Dusk", str(made["LocalizedName"].entries))

    def test_a_weapon_of_ones_own_is_asked_for_by_its_file_and_not_by_the_words_of_its_name(self):
        """The toolset gave "King's Frost" its red glow. The preview before that said that no shape is known in "king's frost with a red glow", and named all that it knows"""
        import test_smallgame
        for name, code in (("King's Frost", "kings_frost"), ("The Old Frost", "old_frost")):
            with self.subTest(name), paper.opened(test_smallgame.world(), looks_first=True) as module:
                module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")
                module.call("edit_blueprint", name=name, kind="item", copy_of="nw_wswls001", values={"Glow": "blue"})
                self.assertRegex(str(module.call("edit_blueprint", name=name, values={"Glow": "red"})), r"Shown: .*from Longsword: glow in red")
                self.assertEqual([one for one in aurora_mcp.wish.changes if one.endswith(".uti")], [f"{code}.uti"])
                module.yes()
                self.assertEqual({one: name in load_gff(data)[0]["LocalizedName"].entries.values() for one, data in module.files().items() if one.endswith(".uti")}, {f"{code}.uti": True})

    def test_an_item_that_is_only_shown_so_far_gets_its_magic_in_a_later_step(self):
        """ "The module has no item blueprint Frostbite": magic has no look, so the step seemed to have nothing to do with what is shown. And the sword was still called Longsword"""
        import test_smallgame
        from jobs import Jobs
        with paper.opened(test_smallgame.world(), looks_first=True) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")
            said, by_hand = module.call("edit_blueprint", name="Frostbite", copy_of="nw_aarcl004", kind="item")[0], []
            self.assertIn("Frostbite (frostbite).", said)
            later = [{"effects": [{"effect": "Damage Bonus > Cold", "value": "1d6 Damage"}]}, {"values": {"Additional Cost": 200}}, {"remove_effects": ["Damage Bonus"]}]
            for n, more in enumerate(later, 3):
                self.assertIn("No picture shows this, it is set after the yes: ", module.call("edit_blueprint", name="Frostbite", kind="item", **more)[0])
                self.assertEqual(len(aurora_mcp.wish.steps), n)
            with mock.patch.object(Jobs, "blueprint", lambda self, *given, **more: by_hand.append(given) or ["done"]):
                module.yes()
            self.assertEqual([(name, wants.get("Additional Cost"), len(effects), [*gone]) for _, name, wants, _, effects, gone, *_ in by_hand],
                             [("frostbite", None, 1, []), ("frostbite", 200, 0, []), ("frostbite", None, 0, ["Damage Bonus"])])
            self.assertIn("Frostbite", str(load_gff(module.files()["frostbite.uti"])[0]["LocalizedName"].entries))

    def test_what_a_copy_is_called(self):
        for said, code, title in (("Frostbite", "frostbite", "Frostbite"), ("King Harald", "king_harald", "King Harald"), ("my_wolf", "my_wolf", None), ("NW_WOLF2", "nw_wolf2", None), ("McDuff", "mcduff", "McDuff")):
            self.assertEqual(aurora_mcp.titled_copy("creature", said, {}), (code, {"First Name": title} if title else {}), said)

    def test_blueprints_come_into_its_file_while_it_is_closed(self):
        import test_smallgame
        with paper.opened(test_smallgame.world()) as module:
            guard = packed(gff.Struct(NOBODY, FirstName=whole.words("Guard")), FileMagic(b"UTC "))
            aurora_mcp.jobs().imported({"guard.utc": guard}, module.home / "import")
            aurora_mcp.jobs().imported({"guard.utc": b"", "maid.utc": guard}, module.home / "import", replace=False, ours=False)
            self.assertEqual((module.areas(), str(load_gff(module.files()["guard.utc"])[0]["FirstName"]) == str(whole.words("Guard")), "maid.utc" in module.files()), ([], True, True))
            self.assertEqual(aurora_mcp.jobs().show_blueprints(module.home / "import"), [])


class Opened(unittest.TestCase):
    """A copy in which an earlier version left people without their clothes"""
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "hall_agent.mod"

    def module(self, git, comment=""):
        ground = packed(gff.Struct(NOBODY, Comments=gff.CExoString(comment)), FileMagic(b"ARE "))
        info = packed(gff.Struct(NOBODY, Mod_Area_list=gff.List([gff.Struct(6, Area_Name=gff.ResRef("hall"))])), FileMagic(b"IFO "))
        with self.path.open("wb") as handle, erf.Writer(handle, FileMagic(b"MOD ")) as pack:
            for name, data in {**FILES, "hall.are": ground, "hall.git": git, "module.ifo": info}.items():
                pack.add_file_data(name, data)

    def test_who_lost_something_has_it_again_when_it_is_opened(self):
        self.module(area(Creature_List=[{**GUARD, "Equip_ItemList": gff.List([gff.Struct(2, **EMPTY)])}]), f"A hall.\n{footprint.line()}")
        said = copies.put_right(self.path, self.path.parent / "backups")
        self.assertRegex(said, r"had got lost in hall_agent\.mod .* they have it again: GUARD in hall\.$")
        coat, = load_gff(read_module(self.path)["hall.git"])[0]["Creature List"][0]["Equip_ItemList"]
        self.assertEqual((coat.struct_id, str(coat["TemplateResRef"]), int(coat["BaseItem"])), (2, "coat", 16))
        before = self.path.read_bytes()
        self.assertEqual((copies.put_right(self.path, self.path.parent / "backups"), self.path.read_bytes() == before), ("", True))  # once is enough

    def test_bare_names_are_filled_wherever_they_are(self):
        self.module(all_there())
        self.assertIn("GUARD, CHEST, SHOP in hall", copies.refill(self.path))

    def test_the_areas_of_others_stay_as_they_are(self):
        self.module(area(Creature_List=[{**GUARD, "Equip_ItemList": gff.List([gff.Struct(2, **EMPTY)]), "ItemList": gff.List([])}]), "A hall.")
        before = self.path.read_bytes()
        self.assertEqual((copies.refill(self.path), self.path.read_bytes() == before), ("", True))

    def test_a_file_that_cannot_be_read_is_opened_as_before(self):
        self.path.write_bytes(b"no module")
        self.assertEqual(copies.put_right(self.path, self.path.parent / "backups"), "")


if __name__ == "__main__":
    unittest.main()
