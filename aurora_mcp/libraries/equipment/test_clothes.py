"""Tests of tailor.py, cloaks.py and plainwear.py: cloaks of every color, and the game's armor and robes as items of the module. The game's items are made up"""
import sys
import unittest
from pathlib import Path
from unittest import mock

from nwn import gff
from nwn.types import FileMagic

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import aurora_mcp  # noqa: E402
import cloaks  # noqa: E402
import colors  # noqa: E402
import creatures  # noqa: E402
import module_check  # noqa: E402
import paper  # noqa: E402
import plainwear  # noqa: E402
import plans  # noqa: E402
import shelf  # noqa: E402
import tailor  # noqa: E402
import test_smallgame  # noqa: E402
import wardrobe  # noqa: E402


class Clothes(base.WithToolset):
    def test_cloaks_of_every_color(self):
        self.society()
        look = lambda words: (one := cloaks.understood(words)) and (one.look, one.main, one.trim, one.title)
        self.assertEqual(look("a black hooded cloak with silver trim"), (5, "black", "silver", "Black Hooded Cloak with Silver Trim"))
        self.assertEqual(look("cloak: green with gold trim"), (6, "green", "gold", "Green Cloak with Gold Trim"))
        self.assertEqual(look("cloak of stars")[0], 15)
        self.assertEqual([look(w) for w in ("cloak of protection", "full plate")], [None] * 2)
        again = cloaks.changed("Red Cloak", cloaks.understood("cloak: dark blue with gold trim"), 1)  # the plain cut has no trim, another one has
        self.assertEqual(look("a runed black cloak"), (2, "black", "", "Runed Black Cloak"))
        self.assertEqual((again.title, again.look, cloaks.changed(again.title, cloaks.understood("cloak: dark blue with gold trim"), 6)), ("Dark Blue Cloak with Gold Trim", 6, again))
        kept = cloaks.changed("Red Cloak", cloaks.understood("cloak: green"), 3)  # somebody chose another cut by hand
        self.assertEqual((kept.title, kept.look, kept.dyes["Cloth 1"], kept.dyes["Leather 1"]), ("Green Cloak", 3, "green", "green"))
        new = lambda name, words: cloaks.changed(name, cloaks.understood(words)).title
        self.assertEqual([new("Black Hooded Cloak with Silver Trim", w) for w in ("cloak: dark blue", "gold trim cloak")], ["Dark Blue Hooded Cloak with Silver Trim", "Black Hooded Cloak with Gold Trim"])
        self.assertEqual(new("Cloak of Stars", "cloak: purple"), "Purple Cloak of Stars")
        self.assertEqual([cloaks.color_of(w) for w in ("dark green watch", "festive dark red", "jet black watch", "old purplish red", "gold")], ["dark green", "dark red", "jet black", "purplish red", "gold"])
        self.assertEqual([new(name, "cloak: dark green") for name in ("Watch Cloak", "Dark Red Watch Cloak with Silver Trim", "Nightfall")],  # words of its own stay, a color of its own goes
                         ["Dark Green Watch Cloak", "Dark Green Watch Cloak with Silver Trim", "Dark Green Nightfall Cloak"])
        hood = {"Leather 1": 23, "Leather 2": 23, "Cloth 1": 20, "Cloth 2": 23, "Metal 1": 1, "Metal 2": 1}  # black, its edges of silver, and its name says nothing about it
        dyes = lambda words, has: cloaks.changed("Watch Cloak", cloaks.understood(words), 5, has).dyes
        self.assertEqual(dyes("cloak: dark green", hood), dict.fromkeys(hood, "dark green") | {"Cloth 1": "20", "Metal 1": "1", "Metal 2": "1"})
        self.assertEqual(dyes("cloak with gold trim", hood), {"Leather 1": "23", "Leather 2": "23", "Cloth 1": "gold", "Cloth 2": "23", "Metal 1": "gold", "Metal 2": "gold"})
        self.assertEqual(dyes("cloak: dark green", hood | {"Cloth 1": 23})["Cloth 1"], "dark green")  # an edge of the same color is no trim
        made = module_check.load_gff(cloaks.item(cloaks.understood("dark red hooded cloak"), "dark_red_cloak"))[0]
        self.assertEqual((int(made["ModelPart1"]), len(made["PropertiesList"]), int(made["Cloth2Color"]), str(made["TemplateResRef"])), (5, 0, colors.number("Cloth 2", "dark red"), "dark_red_cloak"))

    def test_clothes_from_a_sentence_are_an_item_of_the_module(self):
        plate = base.template("UTI ", LocalizedName="Full Plate", BaseItem=gff.Int(16), Metal1Color=gff.Byte(3))
        row = {"resref": "black_full_plate", "path": ["Special", "Black Full Plate"], "tab": "Custom"}

        def outfit(plan, wears, somebody, later):
            plan.made["black_full_plate"] = plate
            plan.notes.append("new item black_full_plate (Black Full Plate): Metal 1: 3 (black)")
            return {"chest": row}, {}
        with mock.patch.object(plans.Plan, "outfit", outfit), mock.patch.object(wardrobe, "kind_of", lambda *_: ("armor", 3, ["chest"])):
            sewn, files = tailor.made("black full plate", "Night Watch")
            self.assertEqual((sewn.code, sewn.title, sewn.said, sewn.fresh, list(files)), ("night_watch", "Night Watch", "Metal 1: 3 (black)", True, ["night_watch.uti"]))
            again, _ = tailor.made("black full plate", "Night Watch", own=files)
            self.assertEqual((again.code, again.fresh), ("night_watch", False))
            self.assertIsNone(tailor.made("a gold plate on the table"))
        self.assertIn("Changed 'Night Watch', blueprint night_watch", tailor.told_of(again))

    def test_make_thing_makes_a_cloak(self):
        """The server's own tool with every library on the shelf"""
        self.society()
        brought = {}
        with mock.patch.object(aurora_mcp, "jobs", plans.Plan), \
                mock.patch.object(aurora_mcp, "own_files", dict), mock.patch.object(aurora_mcp, "module_haks", list), mock.patch.object(aurora_mcp, "item_rows", lambda: self.rows), \
                mock.patch.object(base.palette, "rows", lambda *_: self.rows), mock.patch.object(aurora_mcp, "brought_in", lambda hak, files, blueprints: brought.update(files | blueprints) or "In."):
            said = aurora_mcp.make_thing("a dark red hooded cloak", hak="no_such_hak")
        self.assertIn("Made 'Dark Red Hooded Cloak', blueprint dark_red_hooded", said[0])
        (name, data), = brought.items()
        self.assertEqual(int(module_check.load_gff(data)[0]["ModelPart1"]), 5)
        self.assertRegex(aurora_mcp.footprint.found(data), "equipment 2.0")

    def test_without_the_library_nobody_makes_cloaks(self):
        self.assertEqual(wardrobe.cut_for("a red hooded cloak")[1].title, "Red Hooded Cloak")
        self.assertIn("equipment", shelf.SHELF)
        with mock.patch.object(wardrobe, "CUTS", []):
            self.assertIsNone(wardrobe.cut_for("a red hooded cloak"))


class Plainwear(unittest.TestCase):
    """Shirts, vests, coats, aprons, doublets and rags that are put together from the game's own pieces"""
    def test_words(self):
        with paper.opened(test_smallgame.world()):
            for phrase, garb, tones, title in (
                    ("a brown vest over a cream shirt and dark brown trousers", "vest", {"vest": "brown", "shirt": "cream", "trousers": "dark brown"}, "Brown Vest and Cream Shirt"), ("a cream shirt under a brown vest", "vest", {"vest": "brown", "shirt": "cream"}, "Brown Vest and Cream Shirt"),
                    ("Dark grey shirt", "shirt", {"shirt": "dark gray"}, "Dark Gray Shirt"), ("black trousers", "shirt", {"trousers": "black"}, "Black Trousers"), ("a leather apron", "apron", {"apron": "brown"}, "Leather Apron"),
                    ("a long green coat with silver buttons", "coat", {"coat": "green", "trim": "silver"}, "Green Coat and Silver Buttons"), ("coat: dark red", "coat", {"coat": "dark red"}, "Dark Red Coat"), ("clothes: a red shirt", "shirt", {"shirt": "red"}, "Red Shirt"),
                    ("burgundy regalia with white lining", "regalia", {"regalia": "burgundy", "lining": "white"}, "Burgundy Regalia"), ("royal clothes", "regalia", {}, "Royal Clothes"), ("a red vest and a blue vest", "vest", {"vest": "blue"}, "Blue Vest"), ("rags", "rags", {}, "Rags"), ("tattered clothes", "rags", {}, "Tattered Clothes"), ("a coat over a very old shirt", "coat", {}, "Coat and Shirt")):
                plain = plainwear.understood(phrase)
                self.assertEqual((plain.garb, plain.tones, plain.title, plain.unused), (garb, tones, title, ()), phrase)
            self.assertEqual(plainwear.understood("a torn, dirty red shirt").unused, ("torn", "dirty"))  # nobody would see it, so it is told
            for phrase in ("noble's tunic", "chainmail with a red vest", "a coat of mail", "a purple coat of stars", "a red dress", "full plate", "", "a box of shirts"):  # these are for others
                self.assertIsNone(plainwear.understood(phrase), phrase)
            dyes = lambda phrase: {layer: int(plainwear.numbers(plainwear.understood(phrase))[f"{layer.replace(' ', '')}Color"]) for layer in ("Cloth 1", "Cloth 2", "Leather 1", "Metal 1")}
            of = lambda *names: {layer: colors.number(layer, name) for layer, name in zip(("Cloth 1", "Cloth 2", "Leather 1", "Metal 1"), names)}
            self.assertEqual(dyes("purple regalia"), of("purple", "purple", "gold", "gold"))  # what isn't said goes with the rest
            self.assertEqual(dyes("regalia with white lining and silver trim"), of("burgundy", "white", "silver", "silver"))
            self.assertEqual(dyes("green vest and gray trousers"), of("gray", "green", "cream", "iron"))
        with mock.patch.object(plainwear.tilebook, "base", dict):
            self.assertIsNone(plainwear.understood("a green coat"))  # a game that lacks the pieces

    def test_each_garment_dresses_a_man_and_a_woman(self):
        """The trousers of a man leave a woman's hips bare, so she has other pieces. What is no skin has the color that was said"""
        with paper.opened(test_smallgame.world()):
            for garb in plainwear.GARBS:
                phrase = f"red {garb}"
                (cut, wish), look = wardrobe.cut_for(phrase), {}
                self.assertIs(cut, plainwear.CUT, phrase)
                for female in (0, 1):
                    mine = cut.fitted(wish, {"Gender": female})
                    fields = look[female] = module_check.load_gff(cut.item(mine, "red_thing", ()))[0]
                    self.assertTrue(cut.same(fields, mine, ()))
                    layer = next(layer for layer, piece in plainwear.GARBS[garb].dyes.items() if piece == garb)
                    self.assertEqual((str(fields["TemplateResRef"]), int(fields[f"{layer.replace(' ', '')}Color"])), ("red_thing", colors.number(layer, "red")), phrase)
                    self.assertEqual({int(value) == int(fields[field[1:]]) for field, value in fields.items() if field.startswith("xArmorPart_")} | {True}, {True})  # each number is there twice, and the second counts
                self.assertNotEqual(*(tuple(int(look[female][f"ArmorPart_{part}"]) for part in ("Pelvis", "LThigh")) for female in (0, 1)))

    def test_what_was_made_for_a_woman_is_not_for_a_man(self):
        """An item of the same name was taken as it is: a man in the "Gray Rags" of a woman stood there in her robe"""
        with paper.opened(test_smallgame.world()) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")
            for who in ("Ann: a woman in gray rags", "Bob: a man in gray rags", "Cid: a man in gray rags", "Dot: a woman in a brown coat over a white shirt", "Eve: a woman in a brown coat over a white shirt"):
                module.call("make_person", who=who, area="Hall")
            files = module.files()
            worn = {name[:-4]: str(next(one["EquippedRes"] for one in module_check.load_gff(files[name])[0]["Equip_ItemList"] if one.struct_id == 2)) for name in files if name.endswith(".utc")}
            robe = lambda who: int(module_check.load_gff(files[f"{worn[who]}.uti"])[0]["ArmorPart_Robe"])
            self.assertEqual([robe(who) for who in ("ann", "bob", "cid", "dot", "eve")], [3, 0, 0, 20, 20])  # Dot stood there in a robe, too, with "coat" and "over" left over
            self.assertEqual((worn["bob"], worn["dot"]), (worn["cid"], worn["eve"]))  # the same clothes are one item

    def test_the_rags_of_the_palette_are_nothing_to_wear(self):
        """The game has a misc item "Rags", so "a beggar in rags" ended in "A miscsmall can't be worn there" """
        with paper.opened(test_smallgame.world()) as module:
            rows, carry = aurora_mcp.palette.rows, {"path": ["Miscellaneous", "Other", "Rags"], "resref": "nw_it_msmlmisc21", "tab": "Standard"}
            self.enterContext(mock.patch.object(aurora_mcp.palette, "rows", lambda kind, *given: [*rows(kind, *given), *([carry] if kind == "item" else [])]))
            blueprint, misc = wardrobe.blueprint, base.template("UTI ", LocalizedName="Rags", BaseItem=gff.Int(24))
            self.enterContext(mock.patch.object(wardrobe, "blueprint", lambda code, *given: module_check.load_gff(misc)[0] if code == "nw_it_msmlmisc21" else blueprint(code, *given)))
            module.call("new_area", name="Hall", tileset="tkeep", width=2, height=2)
            module.call("make_person", who="Bob: a beggar in rags")
            worn, = module_check.load_gff(module.files()["bob.utc"])[0]["Equip_ItemList"]
            self.assertEqual(int(module_check.load_gff(module.files()[f"{worn['EquippedRes']}.uti"])[0]["ArmorPart_Torso"]), plainwear.GARBS["rags"].his["Torso"])


class OnPaper(unittest.TestCase):
    """As an agent calls it, in a small made-up game, so also where no game is"""
    def test_another_color_takes_nothing_away(self):
        """The name says which thing is meant. Its magic, its price, its words and the tag that a script looks for are somebody's own"""
        with paper.opened(test_smallgame.world()) as module:
            for name, first, later in (("Watch Cloak", "a black hooded cloak", "a dark red hooded cloak"), ("Night Watch", "black full plate with gold trim", "dark red full plate")):
                with self.subTest(name):
                    file, given = f"{name.lower().replace(' ', '_')}.uti", {"PropertiesList": gff.List([gff.Struct(0, PropertyName=gff.Word(1), CostValue=gff.Word(3))]), "Cost": gff.Dword(900), "DescIdentified": creatures.text("The captain's own")}
                    module.call("make_thing", what=first, name=name)
                    fields = module_check.load_gff(module.files()[file])[0]
                    self.assertEqual(str(fields["Tag"]), name.upper().replace(" ", "_"))  # not that of what it was made from: a script would find both
                    fields.update(given, Tag=gff.CExoString("CAPTAINS"))
                    module.check.kept[file] = module_check.packed(fields, FileMagic(b"UTI "))
                    said, *_ = module.call("make_thing", what=later, name=name)
                    after = module_check.load_gff(module.files()[file])[0]
                    self.assertIn(f"Changed {name!r}", said)
                    self.assertEqual((int(after["PropertiesList"][0]["CostValue"]), int(after["Cost"]), after["DescIdentified"].entries, str(after["Tag"])), (3, 900, given["DescIdentified"].entries, "CAPTAINS"))
                    self.assertEqual(int(after["Leather1Color"]), colors.number("Leather 1", "dark red"))

    def test_gems_on_clothes_are_told_as_missing(self):
        """"A blue robe with two ruby gems" was a red robe: the clothes of the game have no gems, and their colors aren't those of the cloth"""
        with paper.opened(test_smallgame.world()) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=2, height=2)
            said, *_ = module.call("make_person", who="Bram: a guard in black full plate with two ruby gems")
            self.assertIn("Wears: Black Full Plate, Longsword, Large Shield. Not used: 'two ruby gems'.", said)
            said = "\n".join(map(str, module.call("preview", tool="edit_blueprint", values={"name": "Bram", "kind": "creature", "wears": ["white full plate with two ruby gems"]})))
            self.assertIn("not used: 'two ruby gems', for the clothes of the game have no gems", said)

    def test_a_color_is_enough_for_a_thing_with_a_name(self):
        """"The same name again changes that thing", says make_thing. "dark red" alone was refused, and "a dark green cloak" took the hood off a hooded one"""
        with paper.opened(test_smallgame.world()) as module:
            look = lambda code: module_check.load_gff(module.files()[f"{code}.uti"])[0]
            module.call("new_area", name="Hall", tileset="tkeep", width=2, height=2)
            module.call("make_thing", what="Watch Cloak: a black hooded cloak with silver trim\nNight Watch: black full plate with gold trim\nNight Watch: a black pot helmet")
            trim = [look("watch_cloak")[f"{layer}Color"] for layer in ("Cloth1", "Metal1", "Metal2")]
            module.call("make_person", who="Bram: a guard in chainmail with a Watch Cloak")
            module.call("make_person", who="a dark blue cloak", name="Bram")  # the same said to somebody
            worn, = (str(one["EquippedRes"]) for one in module_check.load_gff(module.files()["bram.utc"])[0]["Equip_ItemList"] if one.struct_id == 64)
            self.assertEqual((worn, int(look(worn)["ModelPart1"]), int(look(worn)["Cloth2Color"]), [look(worn)[f"{layer}Color"] for layer in ("Cloth1", "Metal1", "Metal2")]), ("dark_blue_watch", 5, colors.number("Cloth 2", "dark blue"), trim))
            for magic, cloth in ((False, "Cloth 2"), (True, "Cloth 1")):  # with magic it is a copy that is dyed as a whole, the second cloth a shade darker. Without it is made anew, and its trim stays
                if magic:
                    fields = look("watch_cloak")
                    fields.update(PropertiesList=gff.List([gff.Struct(0, PropertyName=gff.Word(1), CostValue=gff.Word(3))]))
                    module.check.kept["watch_cloak.uti"] = module_check.packed(fields, FileMagic(b"UTI "))
                for color, words in (("dark red", "dark red"), ("dark green", "a dark green cloak"), ("blue", "make it blue, please")):
                    with self.subTest(words, magic=magic):
                        said, *_ = module.call("make_thing", what=words, name="Watch Cloak")
                        after = look("watch_cloak")
                        self.assertEqual((int(after["ModelPart1"]), int(after[f"{cloth.replace(' ', '')}Color"]), len(after["PropertiesList"])), (5, colors.number(cloth, color), int(magic)))
                        self.assertTrue(magic or [after[f"{layer}Color"] for layer in ("Cloth1", "Metal1", "Metal2")] == trim)
                        self.assertIn(f"Changed 'Watch Cloak', blueprint watch_cloak: a cloak{'' if magic else ' without magic'}. The game", said)
            for words, code, kept in (("dark red with silver trim", "night_watch", "ArmorPart_Torso"), ("a dark red helmet", "night_watch2", "ModelPart1")):  # two have that name: the suit, unless another one is said
                before = look(code)
                said, *_ = module.call("make_thing", what=words, name="Night Watch")
                self.assertIn(f"Changed 'Night Watch', blueprint {code}: ", said)
                self.assertEqual((look(code)[kept], int(look(code)["Leather1Color"])), (before[kept], colors.number("Leather 1", "dark red")))
            self.assertEqual(sorted(name for name in module.files() if name.endswith(".uti")), ["dark_blue_watch.uti", "night_watch.uti", "night_watch2.uti", "watch_cloak.uti"])


if __name__ == "__main__":
    unittest.main()
