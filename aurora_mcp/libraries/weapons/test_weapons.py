"""Tests of the library weapons: their words, looks and glows, and how they reach who carries them"""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

from nwn import gff
from nwn.types import GenderedLanguage
from PIL import ImageStat

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import aurora_mcp  # noqa: E402
import colors  # noqa: E402
import gamepictures  # noqa: E402
import hakbox  # noqa: E402
import jobs  # noqa: E402
import modeltext  # noqa: E402
import module_check  # noqa: E402
import naming  # noqa: E402
import paintbox  # noqa: E402
import palette  # noqa: E402
import paper  # noqa: E402
import smithy  # noqa: E402
import test_smallgame  # noqa: E402
import wardrobe  # noqa: E402
from test_harness import as_gff, struct  # noqa: E402


class Weapons(base.WithToolset):
    def test_weapons_go_by_their_words(self):
        rows, *_ = self.armory(smithy)
        shade = lambda color: color and colors.called(smithy.full(color))
        glow = lambda wish: {k: shade(v) for k, v in wish.shining.items()} or (wish.glow if wish.glow is None or isinstance(wish.glow, int) else (wish.glow[0], shade(wish.glow[1])))
        for sentence, item, looks, light, title in (
                ("a black battleaxe with gold trim and a purplish red glow", "nw_waxbt001", {"main": "black", "trim": "gold"}, ("glow", "red"), "Black Battleaxe"),
                ("a glowing red axe", "nw_waxbt001", {"main": "red"}, ("glow", "red"), "Glowing Red Axe"), ("a purplish red glowing axe", "nw_waxbt001", {}, ("glow", "red"), "Purplish Red Glowing Axe"),
                ("a longsword with an ice blue glow", "nw_wswls001", {}, ("glow", "light blue"), "Ice Blue Glowing Longsword"), ("a longsword with a golden glow", "nw_wswls001", {}, ("glow", "yellow"), "Golden Glowing Longsword"),
                ("a steel longsword that glows green", "nw_wswls001", {"main": "steel"}, ("glow", "light green"), "Steel Longsword"),
                ("a flaming longsword", "nw_wswls001", {}, ("flames", None), "Flaming Longsword"), ("a holy sword", "nw_wswls001", {}, 5, "Holy Sword"),
                ("a tower shield in dark red with gold trim", "nw_ashto001", {"main": "dark red", "trim": "gold"}, None, "Dark Red Tower Shield"),
                ("an axe with a red blade and a black grip", "nw_waxbt001", {"blade": "red", "grip": "black"}, None, "Red Axe"),
                ("Doomcleaver: a rusty old axe with a ruby", "nw_waxbt001", {"main": "rusty old steel", "gem": "ruby"}, None, "Doomcleaver"),
                ("a wizard's staff of black oak with a glowing purple crystal", "nw_wmgst001", {"main": "black oak", "gem": "purple"}, {"gem": "purple"}, "Wizard's Staff"),
                ("a longsword with glowing blue runes", "nw_wswls001", {"runes": "blue"}, {"runes": "blue"}, "Runed Longsword"), ("a longsword with gold trim", "nw_wswls001", {"trim": "gold"}, None, "Gold Trimmed Longsword"),
                ("a black axe with ancient runes of gold", "nw_waxbt001", {"main": "black", "runes": "gold"}, None, "Black Axe"),
                ("arrows with red feathers", "nw_wamar001", {"trim": "red"}, None, "Red Trimmed Arrows")):
            wish = smithy.understood(sentence, rows)
            self.assertIsNotNone(wish, sentence)
            self.assertEqual((wish.row["resref"], wish.looks, glow(wish), wish.unused), (item, looks, light, []), sentence)
            self.assertEqual(wish.title, title)
        both = smithy.understood("a battleaxe with a green glow and glowing red runes", rows)
        self.assertEqual((shade(both.glow[1]), shade(both.shining["runes"])), ("light green", "red"))
        self.assertEqual(smithy.understood("a cursed longsword with a red dragon", rows).unused, ["red dragon"])  # it says what it left out
        for sentence in ("a sword rack", "a statue of a knight holding a sword", "a sword in a stone", "a chest", "an anvil with an axe", "a longsword on the wall", "a barrel of arrows", ""):
            self.assertIsNone(smithy.understood(sentence, rows), sentence)
        self.assertEqual([smithy.code_of(t) for t in ("Battleaxe", "Black Battleaxe", "Doomcleaver")], ["my_battleaxe", "black_battlea", "doomcleaver"])  # "battleaxe" stays the game's
        self.assertEqual(smithy.asked({"Glow": "green", "Tag": "X", "blade": "black"}), {"Glow": "green", "blade": "black"})
        self.assertEqual(smithy.in_words({"Glow": "ice blue", "Trim": "gold", "Gem": "none"}), "with an ice blue glow and a gold trim and no gem")
        self.assertEqual([smithy.asked(wish) for wish in ({"Color": "gold"}, {"Color": "gold", "Glow": "green"}, {"Metal": 3, "Glow": "green"})], [{}, {"Color": "gold", "Glow": "green"}, {"Glow": "green"}])  # a color alone is the toolset's work
        self.assertEqual(smithy.in_words({"Color": "gold", "Glow": "green"}, "longsword"), "gold longsword with a green glow")
        wish = smithy.understood(smithy.in_words({"Color": "gold", "Glow": "green"}, "longsword"), rows)
        self.assertEqual((wish.row["resref"], wish.looks, shade(wish.glow[1])), ("nw_wswls001", {"main": "gold"}, "light green"))

    def test_what_our_own_names_say_is_understood(self):
        """A longsword that is called "Runed Longsword" has runes, and "a runed longsword" had none: the word was left out"""
        with paper.opened(test_smallgame.world()):
            rows = palette.rows("item", {}, ())
            for sentence, looks, title in (
                    ("a longsword with runes", {"runes": "silver"}, "Runed Longsword"), ("a longsword with a ruby", {"gem": "ruby"}, "Jeweled Longsword"), ("a longsword with gold trim", {"trim": "gold"}, "Gold Trimmed Longsword"),
                    ("a longsword with a red grip", {"grip": "red"}, "Red Bound Longsword"), ("a rune-covered black longsword", {"runes": "silver", "main": "black"}, "Rune-covered Black Longsword"),
                    ("a dark red-trimmed black longsword", {"trim": "dark red", "main": "black"}, "Dark Red-trimmed Black Longsword"), ("an emerald-studded longsword", {"gem": "emerald"}, "Emerald-studded Longsword"),
                    ("a leather-bound longsword", {"grip": "leather"}, "Leather-bound Longsword")):
                wish = smithy.understood(sentence, rows)
                self.assertEqual((wish.looks, wish.unused, wish.title), (looks, [], title))
                self.assertEqual(smithy.understood(f"a {title.lower()}", rows).looks, looks, title)
            self.assertEqual(smithy.understood("a bound longsword", rows).unused, ["bound"])  # in what?

    def test_light_is_meant_however_it_is_said(self):
        """A staff that shines, a holy glow, a faint blue shimmer: each was left out, or painted the weapon itself"""
        for words, meant in (("holy light", (5, "", "")), ("holy glow", (5, "", "")), ("radiating holy light", (5, "", "")), ("evil energy", (6, "", "")), ("evil purple glow", ("glow", "purple", "")), ("shines", ("glow", "", "")),
                             ("pale blue light", ("glow", "pale blue", "")), ("faint blue shimmer", ("glow", "blue", "")), ("light around its head", ("glow", "", "")), ("bright light", ("glow", "", "")),
                             ("bright red glow", ("glow", "bright red", "")), ("shining in the dark", ("glow", "", "")), ("holy fire", ("flames", "", "holy"))):  # what it can't show, it says
            self.assertEqual(smithy.glow_in(words)[:3], meant, words)
        self.assertEqual([smithy.glow_in(words) for words in ("dark oak", "light oak", "polished steel", "soft leather")], [None] * 4)
        rows, *_ = self.armory(smithy)
        for sentence in ("a longsword of holy light", "a battleaxe with a faint blue shimmer", "a longsword that shines with a pale blue light"):
            self.assertEqual((wish := smithy.understood(sentence, rows)).looks | {"unused": wish.unused}, {"unused": []}, sentence)

    def test_what_is_said_of_runes_and_gems_belongs_to_them(self):
        """"Runes that glow blue" made the whole sword glow, "a large ruby in the pommel" a larger blade, and of blue runes and red runes only the red ones were left, without a word about it"""
        for said, meant in (("a war hammer with runes that glow blue", "a war hammer with glowing blue runes"), ("a longsword with blue runes that glow", "a longsword with glowing blue runes"),
                            ("a war hammer with runes carved into its head with a blue glow", "a war hammer with glowing blue runes carved into its head"), ("a mace, its runes glowing green", "a mace, its glowing green runes"),
                            ("a shield with runic symbols glowing softly in pale blue", "a shield with glowing pale blue runes"), ("a longsword with runes of blue fire", "a longsword with glowing blue runes"),
                            ("a sword with a ruby that glows", "a sword with a glowing ruby"), ("a dagger with two emeralds that glow", "a dagger with two glowing emeralds"), ("a staff with a crystal that shines white", "a staff with a glowing white crystal"),
                            ("an orb that glows", None), ("a sword with a ruby in gold", None), ("a longsword with silver runes that glow blue", None), ("blue runes that glows", None)):
            self.assertEqual(paintbox.in_order(said), meant or said)
        rows, *_ = self.armory(smithy)
        for said, looks, shining, shape, seat, unused in (
                ("a longsword with runes that glow blue", {"runes": "blue"}, ["runes"], "", "", []), ("a battleaxe bearing glowing green runes", {"runes": "green"}, ["runes"], "", "", []),
                ("a longsword with a large ruby in the pommel", {"gem": "ruby"}, [], "", "Bottom", ["large"]), ("a longsword featuring an emerald in its guard", {"gem": "emerald"}, [], "", "Middle", []),
                ("a longsword with blue runes and red runes", {"runes": "blue"}, [], "", "", ["red runes (runes is blue already)"]), ("a longsword with wide golden runes", {"runes": "golden"}, [], "", "", ["wide"]),
                ("a wide longsword", {}, [], "wide", "", []), ("a runed longsword with blue runes", {"runes": "blue"}, [], "", "", []),
                ("a longsword of black steel with glowing blue runes and a leather grip", {"main": "black steel", "runes": "blue", "grip": "leather"}, ["runes"], "", "", [])):
            wish = smithy.understood(said, rows)
            self.assertEqual((wish.looks, [*wish.shining], wish.glow, wish.shape, wish.seat, wish.unused), (looks, shining, None, shape, seat, unused), said)

    def test_a_material_beside_the_sentence_is_that_of_the_thing(self):
        """make_thing("a longsword with blue runes", material="black steel") gave runes of black steel: what comes last belongs to whatever was named last"""
        for said, material, more, whole in (("a longsword with blue runes", "black steel", [], "a longsword of black steel with blue runes"), ("Doom: an axe", "black steel", ["gold trim"], "Doom: an axe of black steel with gold trim"),
                                            ("a war hammer", "", ["a wolf's head", ""], "a war hammer with a wolf's head"), ("a shield, round and heavy", "oak", [], "a shield of oak, round and heavy")):
            self.assertEqual(naming.with_more(said, material, more), whole)
        with paper.opened(test_smallgame.world()) as module:
            said = "\n".join(map(str, module.call("make_thing", what="a longsword with glowing blue runes", name="Nightfall", material="black steel", trim="gold")))
            self.assertIn("from Longsword: black steel, glowing runes blue, trim gold.", said)
            self.assertNotIn("NOT USED", said)
            said = "\n".join(map(str, module.call("make_thing", what="a longsword with glowing blue runes", name="Nightfall", size=[0.2, 0.1, 1.4], use="usable", solid=False)))
            self.assertIn("NOT USED: size, use, solid, which are for things that stand somewhere.", said)

    def test_the_head_of_a_staff_looks_as_it_was_said(self):
        """The head of many a staff and club of the game is nothing but fittings. "With a golden head" was answered, and it stayed gray"""
        with paper.opened(test_smallgame.world()) as module:
            for name, metal in (("Goldstaff", "golden"), ("Redstaff", "copper")):
                self.assertIn(f"from Quarterstaff: black, blade {metal}", "\n".join(map(str, module.call("make_thing", what=f"a black staff with a {metal} head", name=name))))
            files = hakbox.contents(hakbox.hak_path("my_things"))
            for number, name in ((15, "goldstaff"), (16, "redstaff")):
                self.assertEqual([str(node.values["bitmap"][0]) for node in modeltext.read(files[f"wdbqs_t_0{number}.mdl"]).nodes if node.kind == "trimesh"], [f"{name}_1"])
                red, green, blue = ImageStat.Stat(gamepictures.opened(f"iwdbqs_t_0{number}", ("my_things",)).convert("RGB").crop((13, 5, 19, 36))).mean
                self.assertGreater(red, 2 * blue)
                self.assertGreater(red, green + 20)

    def test_the_parts_of_a_weapon_get_the_nearest_of_their_metals(self):
        self.armory(smithy)
        sword, work = {"BaseItem": 4, "ModelPart1": 11, "ModelPart2": 21, "ModelPart3": 31}, jobs.Jobs(self.drv, None, None)
        metals = {1: (129, 138, 150), 2: (180, 168, 107), 4: (52, 50, 54)}
        with mock.patch.object(wardrobe, "variants", lambda stem, part, shape, haks: metals if part == "top" else {1: metals[1], 2: metals[2]}), mock.patch.object(work, "haks", lambda: ()):
            self.assertEqual([wardrobe.weapon_fields(sword, {"Color": color}) for color in ("silver", "gold")], [{f"cbWeapon{part}Color": n for part in wardrobe.PLACE} for n in (1, 2)])
            self.assertEqual(wardrobe.weapon_fields(sword, {"Top": "black"}), {"cbWeaponTopColor": 4})
            with self.assertRaisesRegex(ValueError, "no longsword of this shape with a green top"):
                wardrobe.weapon_fields(sword, {"Top": "green"})
            fields, said, like = work.colored(sword, {"Color": "gold"})
            self.assertEqual((fields, said), ({"ModelPart1": 12, "ModelPart2": 22, "ModelPart3": 32}, "top gold, middle gold, bottom gold"))
            self.assertEqual([like({**sword, **more}) for more in ({}, fields)], [False, True])
            self.assertEqual(work.colored(sword, {"top": "gold"})[:2], ({"ModelPart3": 32}, "top gold"))
            self.assertEqual(work.colored(sword, {"cbWeaponTop": 5, "cbWeaponTopColor": 4})[:2], ({"ModelPart3": 54}, "top 54"))

    def test_a_weapon_gets_a_look_and_a_glow_of_its_own(self):
        rows, tables, game = self.armory(smithy)
        own, sentence = {}, "a black battleaxe with gold trim and a purplish red glow"
        now = lambda: rows + [{"path": ["Special", title], "resref": code, "tab": "Custom"} for code, (title, _) in smithy.those_of(own).items()]

        def forge(text, name=""):
            wish, said = smithy.wish_of(name, text, now(), own)
            self.assertIsNotNone(wish, text)
            files, blueprints, made = smithy.built([(name, said, wish)], "zz_arms", tables.__getitem__, own)
            own.update(blueprints)
            return files, load_gff(own[f"{made[0].code}.uti"])[0], made[0]
        load_gff = module_check.load_gff
        with mock.patch.object(smithy, "item_rows", lambda *_: now()):
            files, item, made = forge(sentence)
            self.assertEqual((made.code, made.fresh, made.said), ("black_battlea", True, []))
            self.assertEqual({k: int(item[k]) for k in ("ModelPart1", "ModelPart2", "ModelPart3")}, {"ModelPart1": 15, "ModelPart2": 11, "ModelPart3": 15})  # the wood stays the game's
            self.assertEqual([(int(p["PropertyName"]), int(p["Subtype"])) for p in item["PropertiesList"]], [(83, 7)])
            self.assertIn(sentence, str(item["Comment"]))
            self.assertNotIn("black_battlea.uti", files)  # it goes into the module, where it can be edited
            top = modeltext.read(files["waxbt_t_015.mdl"])
            self.assertEqual({str(n.values["bitmap"][0]) for n in smithy.painted_nodes(top)}, {"black_battlea_1"})
            lit = [n for n in smithy.painted_nodes(top) if max(n.numbers("selfillumcolor")) > 0.2]
            self.assertEqual((len(lit), len(lit[0].tables["faces"])), (1, 12))  # the blade shines, its golden middle does not
            self.assertGreater(lit[0].numbers("selfillumcolor")[0], 2 * lit[0].numbers("selfillumcolor")[1])
            page = gamepictures.read_picture(files["black_battlea_1.dds"], "x.dds").convert("RGB")
            dot = lambda field: page.getpixel(tuple(2 * (a + b) // 2 for a, b in zip(smithy.FIELDS[field][:2], smithy.FIELDS[field][2:])))
            self.assertLess(max(dot("steel")), 90)
            self.assertGreater(dot("gold")[0], 1.4 * dot("gold")[2])
            self.assertIn(b"envmaptexture", files["black_battlea_1.txi"])  # or the game takes what mirrors for holes
            row = hakbox.Table(files["iprp_visualfx.2da"]).rows[7]
            self.assertRegex(row[2], r"^g[0-9a-f]{3}$")
            glow = modeltext.read(files[f"waxbt_fx{row[2]}.mdl"])
            lights = [n for n in glow.nodes if n.kind == "emitter"]
            self.assertEqual(len(lights), 2)  # without the drops of acid
            self.assertGreater(lights[0].numbers("colorend")[0], 3 * lights[0].numbers("colorend")[1])
            self.assertIn(f"wmgst_fx{row[2]}.mdl", files)  # a glow is there for every kind of weapon
            self.assertGreater(made.picture.width, 300)
            self.assertIn("glow in ", smithy.told_of(made))
            # the same again is the same item, and somebody can be given it
            self.assertEqual(smithy.made_before(f"A {sentence[2:]}.", own), "black_battlea")
            need = smithy.needed(f"left hand: {sentence}", now(), own)
            self.assertEqual((need.slot, need.code), ("left hand: ", "black_battlea"))
            self.assertIsNone(smithy.needed("Battleaxe", now(), own))  # the game's own
            self.assertIsNone(smithy.needed("no helmet", now(), own))
            self.assertEqual(smithy.needed("a green glowing axe", now(), own).wish.glow[0], "glow")
            # what somebody did to it in the editor stays when its look changes
            item["PropertiesList"].append(gff.Struct(0, PropertyName=gff.Word(6), Subtype=gff.Word(0), CostValue=gff.Word(3)))
            item["Cost"] = gff.Dword(500)
            own["black_battlea.uti"] = as_gff(item, b"UTI ")
            files, item, made = forge("with a green glow", "Black Battleaxe")
            self.assertEqual((made.code, made.fresh, int(item["Cost"])), ("black_battlea", False, 500))
            self.assertEqual([int(p["PropertyName"]) for p in item["PropertiesList"]], [6, 83])
            self.assertIn(f"{sentence} | with a green glow", str(item["Comment"]))
            _, item, made = forge("no glow", "black_battlea")  # its file name does, too
            self.assertEqual(([int(p["PropertyName"]) for p in item["PropertiesList"]], made.title, made.wish.looks), ([6], "Black Battleaxe", {"main": "black", "trim": "gold"}))
            _, item, made = forge("red instead of black", "Black Battleaxe")
            self.assertEqual((made.wish.looks, made.code, made.title), ({"main": "red", "trim": "gold"}, "black_battlea", "Red Battleaxe"))  # nobody named it: its name follows its look
            self.assertIn("Changed 'Red Battleaxe' (was 'Black Battleaxe'), blueprint black_battlea", smithy.told_of(made))
            self.assertEqual(str(next(iter(item["LocalizedName"].entries.values()))), "Red Battleaxe")
            _, _, made = forge("without the trim but with a ruby", "Black Battleaxe")  # and its first name still means it
            self.assertEqual((made.wish.looks, made.code, made.title), ({"main": "red", "gem": "ruby"}, "black_battlea", "Red Battleaxe"))
            made = forge("a purplish red glowing battleaxe")[2]
            self.assertEqual((made.title, forge("with an ice blue glow", made.title)[2].title), ("Purplish Red Glowing Battleaxe", "Ice Blue Glowing Battleaxe"))
            self.assertEqual(forge("green instead", "Ice Blue Glowing Battleaxe")[2].title, "Green Battleaxe")
            self.assertEqual(forge("no glow", "Ice Blue Glowing Battleaxe")[2].code, made.code)  # any name it had
            made = forge("Doomcleaver: a green battleaxe")[2]
            self.assertEqual((made.title, forge("red instead of green", "doomcleaver")[2].title), ("Doomcleaver", "Doomcleaver"))  # somebody named this one
            mixed = [*rows, {"path": ["Special", "Old Chopper"], "resref": "battleaxe", "tab": "Custom"}]
            for words in ("a red battleaxe", "a red axe"):
                self.assertEqual(smithy.understood(words, mixed).row["path"][-1], "Battleaxe")  # a file of that name doesn't count
            # an axe made by hand keeps its shape, its name and what it can do
            own["old_axe.uti"] = as_gff(struct(BaseItem=gff.Int(0), LocalizedName=gff.CExoLocString(0xFFFFFFFF, {GenderedLanguage(0, 0): "Widowmaker"}), Comment=gff.CExoString("mine"), Tag=gff.CExoString("WIDOW"),
                                               ModelPart1=gff.Byte(11), ModelPart2=gff.Byte(11), ModelPart3=gff.Byte(31), PropertiesList=gff.List([gff.Struct(0, PropertyName=gff.Word(6))])), b"UTI ")
            rows.append({"path": ["Special", "Widowmaker"], "resref": "old_axe", "tab": "Custom"})
            files, item, made = forge("with a blue glow", "Widowmaker")
            self.assertEqual((made.code, made.title, str(item["Tag"]), int(item["ModelPart3"]), len(item["PropertiesList"])), ("old_axe", "Widowmaker", "WIDOW", 35, 2))
            self.assertTrue(str(item["Comment"]).startswith("mine\r\n"))  # as the toolset writes a new line
            self.assertIsNone(smithy.wish_of("Nobody", "with a blue glow", now(), own)[0])

    def test_gems_shields_staves_and_arrows(self):
        rows, tables, game = self.armory(smithy)
        forge = lambda text: (lambda built: (built[0], module_check.load_gff(next(iter(built[1].values())))[0], built[2][0]))(
            smithy.built([("", text, smithy.understood(text, rows))], "zz_arms", tables.__getitem__, {}))
        with mock.patch.object(smithy, "item_rows", lambda *_: rows):
            files, item, _ = forge("a battleaxe with a glowing ruby")  # one shape of the game has a gem
            self.assertEqual(int(item["ModelPart3"]), 35)
            self.assertIn("emitter", {n.kind for n in modeltext.read(files["waxbt_t_035.mdl"]).nodes})  # the light sits on the gem
            lights = [n for n in modeltext.read(game["waxbt_fxacid.mdl"]).nodes if n.kind == "emitter"][:1]
            smithy.tinted(lights, (160, 16, 255))  # and what shone already gets the new color
            self.assertEqual((lights[0].values["colorstart"], lights[0].values["colorend"]), ([0.577, 0.058, 0.92], [0.345, 0.035, 0.55]))
            self.assertEqual(len(item["PropertiesList"]), 0)  # and not around the blade
            files, item, _ = forge("a wizard's staff of black oak with a glowing purple crystal")  # here one is set onto it
            top = modeltext.read(files["wmgst_t_015.mdl"])
            self.assertTrue(any(n.name.endswith("_gem") for n in top.nodes))
            self.assertEqual(len(item["PropertiesList"]), 0)  # the magic of the game's staff is gone: nobody asked for it
            self.assertIn("wmgst_m_015.mdl", files)
            files, item, _ = forge("a wizard's staff with a red glow")  # it shines with its stone, not with its mount
            stone = next(n for n in modeltext.read(files["wmgst_t_015.mdl"]).nodes if n.name.endswith("_gem"))
            self.assertGreater(stone.values["selfillumcolor"][0], 5 * stone.values["selfillumcolor"][2])
            self.assertEqual([smithy.swallows(color, light) for color, light in (((124, 84, 44), (160, 16, 255)), ((160, 162, 170), (160, 16, 255)), ((124, 84, 44), (255, 250, 245)), (None, (255, 0, 0)))], [True, False, False, False])
            files, item, _ = forge("a dark red tower shield")
            self.assertEqual((int(item["ModelPart1"]), "iashto_015.tga" in files), (15, True))
            files, item, made = forge("arrows with red feathers")  # they have no model, only icons
            self.assertEqual((sorted(n for n in files if "wamar" in n), int(item["ModelPart1"])), (["iwamar_b_015.tga"], 15))
            files, item, made = forge("a battleaxe with glowing blue runes")
            top = modeltext.read(files["waxbt_t_015.mdl"])
            runes = next(n for n in top.nodes if n.name.endswith("_runes"))
            self.assertEqual((runes.values["bitmap"], runes.values["selfillumcolor"], len(item["PropertiesList"])), (["runed_battlea_r"], [1, 1, 1], 0))
            self.assertEqual({row[0] > 0 for row in runes.tables["verts"]}, {True, False})  # on both sides
            self.assertTrue(all(0.01 < abs(row[0]) < 0.0125 and abs(row[2]) < 0.15 for row in runes.tables["verts"]), "they lie on the blade")
            page = gamepictures.read_picture(files["runed_battlea_r.dds"], "x.dds")
            self.assertEqual((page.getchannel("A").getextrema(), max(page.getpixel((0, 0))[:3]) < 20, gamepictures.is_light(files["runed_battlea_r.txi"])), ((255, 255), True, True))  # light alone: nothing on a weapon is see-through
            page = gamepictures.see_through(page)
            red, _, blue = ImageStat.Stat(page.convert("RGB"), page.getchannel("A").point(lambda v: 255 if v > 200 else 0)).mean
            self.assertGreater(blue, 1.5 * red)
            self.assertIn("glowing runes blue", smithy.told_of(made))
            glow = smithy.rune_picture(None, (60, 90, 255)).getchannel("A")
            cells = [glow.crop((64 * n, 128 * k, 64 * n + 64, 128 * k + 128)) for n in range(8) for k in range(2)]
            self.assertLess(max(max(one.crop(edge).getextrema()[1] for edge in ((0, 0, 64, 1), (0, 127, 64, 128), (0, 0, 1, 128), (63, 0, 64, 128))) for one in cells), 12)  # it fades before the edge: one saw a row of squares
            files, item, made = forge("a battleaxe with golden runes")  # they don't shine: with a picture that is clear around them they lay on black squares in the toolset
            runes = next(n for n in modeltext.read(files["waxbt_t_015.mdl"]).nodes if n.name.endswith("_runes"))
            page = gamepictures.read_picture(files["runed_battlea_r.dds"], "x.dds")
            self.assertEqual((runes.values["transparencyhint"], runes.values["selfillumcolor"], page.getchannel("A").getextrema(), "runed_battlea_r.txi" in files), ([0], [0, 0, 0], (255, 255), False))
            spots, faces = runes.tables["verts"], runes.tables["faces"]
            out = lambda a, b, c: ((b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1])) * a[0]
            self.assertTrue(faces and all(out(*(spots[n] for n in face[:3])) > 0 for face in faces), "each strip of metal looks away from the blade")
            self.assertEqual({row[0] > 0 for row in spots}, {True, False})
            ring = smithy.rune_spots({(i, k): 0.1 for i in range(-60, 60) for k in range(-50, 50) if abs(i) + abs(k) > 12}, True)
            self.assertEqual((len(ring), len({round(y, 2) for y, *_ in ring})), (8, 5))  # around the middle of a shield
            self.assertEqual(smithy.rune_spots({(i, 0): 0.0 for i in range(20)}), [])  # no room
            row = smithy.rune_spots({(i, k): 0.0 for i in range(200) for k in range(-7, 8)})
            self.assertTrue(len(row) >= 5 and all(z == 0 for _, z, _ in row))
            wide = smithy.understood("a huge battleaxe", rows)
            self.assertEqual((wide.shape, smithy.shaped("waxbt", {"ModelPart3": 11, "ModelPart2": 11, "ModelPart1": 11}, "wide")["ModelPart3"]), ("wide", 31))
            self.assertEqual(int(forge("a flaming battleaxe")[1]["PropertiesList"][0]["Subtype"]), 3)  # the game's own flames, and no file for them
            self.assertEqual(forge("a flaming battleaxe")[0], {})
            with self.assertRaisesRegex(ValueError, "no column 'ModelSuffix'"):
                smithy.effect(("glow", (255, 0, 0)), hakbox.Table(b"2DA V2.0\n\n Label Name\n0 a 1\n"))

    @unittest.skipUnless(os.environ.get("NWN_ROOT"), "needs the game")
    def test_its_magic_is_in_the_same_sentence(self):
        """make_thing understood the look alone, and named the magic as not used, or took it into the name"""
        with paper.opened(None) as module:
            made = lambda what, name="": "\n".join(map(str, module.call("make_thing", what=what, name=name)))
            its = lambda file: module_check.load_gff(module.check.files()[file])[0]
            said = made("a longsword called Winterbite with a red glow, +2, 1d6 cold damage")
            self.assertRegex(said, r"(?s)Made 'Winterbite'.*glow in red.*Its magic: Enhancement Bonus \[\+2\]; Damage Bonus : Cold \[1d6 Damage\]\.")
            self.assertNotIn("Not used", said)
            before = its("winterbite.uti")
            said = made("+3 and haste", "Winterbite")  # later
            self.assertIn("glow in red", said)
            self.assertIn("Its magic: Enhancement Bonus [+3]; Haste", said)
            after = its("winterbite.uti")
            self.assertEqual(*([int(one[f"ModelPart{n}"]) for n in (1, 2, 3)] for one in (before, after)))
            self.assertEqual({int(one["PropertyName"]): int(one["CostValue"]) for one in after["PropertiesList"] if int(one["PropertyName"]) in (6, 16, 35)}, {6: 3, 16: 7, 35: 0})
            self.assertGreater(int(after["Cost"]), int(before["Cost"]))
            self.assertIn("'epic' did nothing here: make_finds knows rarities", made("an epic longsword called Dawn, +4"))
            self.assertIn("the game has no Damage Bonus for this kind of thing", made("a wooden shield, 1d6 cold damage"))

    def test_weapons_are_made_where_they_are_needed(self):
        rows, tables, _ = self.armory(smithy)
        brought = []
        with mock.patch.object(aurora_mcp, "session", None), mock.patch.object(palette, "rows", lambda *_: rows), mock.patch.object(aurora_mcp, "table_for", lambda hak, name: tables[name]), \
                mock.patch.object(aurora_mcp, "brought_in", lambda hak, files, blueprints=None: brought.append((sorted(files), sorted(blueprints or ()))) or "Brought in."):
            phrases, said, pictures = aurora_mcp.armed(["black full plate", "a black battleaxe with a purplish red glow", "left hand: Tower Shield"])
            self.assertEqual((phrases, len(pictures), len(brought)), (["black full plate", "black_battlea", "left hand: Tower Shield"], 1, 1))
            self.assertIn("Brought in.", said)
            self.assertEqual(aurora_mcp.armed(None), ([], [], []))
            self.assertEqual(aurora_mcp.armed(["Battleaxe"])[0], ["Battleaxe"])
            later = {}
            self.assertEqual((aurora_mcp.armed(["a green battleaxe"], later=later)[0], sorted(later), brought.pop()[1]), (["green_battlea"], ["green_battlea"], []))  # its blueprint comes in with others
            self.assertEqual(smithy.needed("Doom: battleaxe", rows).wish.title, "Doom")  # a name of its own is enough
            self.assertEqual(len(brought), 1)  # nothing was made for that
            with self.assertRaisesRegex(ValueError, "No weapon or shield is understood in 'with a green glow'"):
                aurora_mcp.forge(smithy.MAKER, "Nobody", "with a green glow")
            text = self.call("make_thing", what="Doomcleaver: a black battleaxe with gold trim\na red longsword")[1]
            self.assertIn("Made 'Doomcleaver', blueprint doomcleaver, from Battleaxe: black, trim gold.", text)
            self.assertIn("wears=['doomcleaver']", text)
            self.assertEqual(brought[-1][1], ["doomcleaver.uti", "red_longsword.uti"])
            self.assertIn("Made 'Red Longsword'", self.call("make_thing", what="Red Longswords: two red longswords")[1])  # each of them is one
            text = self.call("make_thing", what="a gold longsword and a black battleaxe", name="Sunblade")[1]
            self.assertIn("Made 'Sunblade', blueprint sunblade, from Longsword: gold", text)
            self.assertIn("Made 'Black Battleaxe'", text)
            for sentence, title in (("three black battleaxes with gold trim", "Black Battleaxe"), ("two oak tower shields with silver runes", "Oak Tower Shield")):
                self.assertEqual(smithy.wish_of("", sentence, rows)[0].title, title)

    def test_a_changed_weapon_reaches_who_carries_it(self):
        rows, tables, _ = self.armory(smithy)
        made, renewed = {}, []
        work = mock.Mock(renew=lambda old, kind: renewed.append(({code: str(fields["LocalizedName"]) for code, fields in old.items()}, kind)) or ["1 placed copy changed, too"])
        now = lambda *_: rows + [{"path": ["Special", title], "resref": code, "tab": "Custom"} for code, (title, _) in smithy.those_of(made).items()]
        with mock.patch.object(aurora_mcp, "session", None), mock.patch.object(palette, "rows", now), mock.patch.object(aurora_mcp, "table_for", lambda hak, name: tables[name]), mock.patch.object(aurora_mcp, "jobs", lambda: work), \
                mock.patch.object(aurora_mcp, "own_files", lambda: dict(made)), mock.patch.object(aurora_mcp, "brought_in", lambda hak, files, blueprints=None: made.update(blueprints or {}) or "Brought in."):
            self.assertNotIn("changed, too", self.call("make_thing", what="Doomcleaver: a black battleaxe with gold trim")[1])
            self.assertIn("1 placed copy changed, too", self.call("make_thing", what="with a green glow", name="Doomcleaver")[1])
            aurora_mcp.forge(smithy.MAKER, "Doomcleaver", "red instead of black")
        self.assertEqual([(list(old), kind) for old, kind in renewed], [(["doomcleaver"], "item")] * 2)


if __name__ == "__main__":
    unittest.main()
