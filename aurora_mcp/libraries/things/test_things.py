"""Tests of the library things: sentences that become placeables"""
import contextlib
import io
import itertools
import random
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from nwn import gff

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402  (first: it keeps the tests away from the user's own files)

import glb  # noqa: E402
import hakbox  # noqa: E402
import maker  # noqa: E402
import mender  # noqa: E402
import naming  # noqa: E402
import paintbox  # noqa: E402
import paper  # noqa: E402
import recipes  # noqa: E402
import shapebox  # noqa: E402
import test_smallgame  # noqa: E402
import walk  # noqa: E402
import whereto  # noqa: E402
import workshop  # noqa: E402
import worlds  # noqa: E402
from PIL import Image, ImageChops, ImageFilter, ImageFont, ImageStat  # noqa: E402
from hakbox import Table  # noqa: E402
from module_check import load_gff, packed  # noqa: E402
from test_guests import hall, nobody_opened_one  # noqa: E402
from test_harness import HOME  # noqa: E402


class Things(base.WithToolset):
    def test_as_big_as_something_everybody_knows(self):
        """"A pearl as big as a fist" was a pearl with "Not used: 'big', 'fist'" """
        for words, high in (("a pearl as big as a fist", 0.11), ("a pearl as large as a pumpkin", 0.3), ("a candle as tall as a man", 1.8)):
            one = maker.understood(words)
            self.assertAlmostEqual(one.size[2], high, delta=0.02, msg=words)
            self.assertFalse(one.unused, words)

    def test_nets_hang_to_dry(self):
        for words, made in (("nets", True), ("two old nets by the wall", True), ("a spider's net", False), ("a butterfly net", False)):
            self.assertEqual("drying nets" in [name for _, _, name in maker.shapes_in(maker.NETS.sub(r"\g<first>fishing nets", words))], made, words)

    def test_what_stands_on_a_pedestal_gives_it_its_name(self):
        """A pearl on a pedestal was called "Pedestal", so nobody could guard the pearl"""
        pictures, swatches, *_ = self.materials()
        with pictures, swatches:
            for what, title in (("a pearl on a pedestal", "Pearl on a Pedestal"), ("a black pearl on a marble pedestal", "Black Pearl on a Marble Pedestal"), ("a pedestal", "Pedestal"), ("a book on a table", "Table")):
                self.assertEqual(maker.title_upon(what, maker.first_of(what)), title)
        for said in ("the pearl", "the pedestal"):
            self.assertEqual(whereto.meant_by(said.removeprefix("the "), [["pearl on a pedestal"], ["chest"]]), [0])

    def test_things_are_made_of_what_the_world_is_made_of(self):
        pictures, swatches, *_ = self.materials()
        with pictures, swatches:
            of = lambda sentence: maker.understood(sentence)[1:3]
            self.assertEqual(of("a chest"), ("", ""))
            base.in_world(self, "looks: dark oak, black iron, grey stone and deep red banners")
            self.assertEqual([of(what) for what in ("a chest", "a pillar", "a banner")], [("dark oak", "black iron"), ("grey stone", ""), ("deep red cloth", "black iron")])
            self.assertIn("what it is made of from 'dark oak", worlds.told())
            self.assertEqual([of(what) for what in ("a chest of green glass", "a red chair")], [("green glass", ""), ("red wood", "")])  # who says it themselves gets that
            base.in_world(self, "looks: sandstone and brass")
            self.assertEqual([of(what) for what in ("a chest", "a pillar")], [("", "brass"), ("sandstone", "")])

    def test_a_sentence_is_understood(self):
        pictures, swatches, *_ = self.materials()
        with pictures, swatches:
            wish = maker.understood("hey I want a box placeable and its gonna be black metal with a X lattice on the texture, and properly made")
            self.assertEqual((wish.shape, wish.main, wish.patterns, wish.unused), ("box", "black metal", ("lattice", "frame"), ""))
            for sentence, shape, main, trim in (("an old oak chest bound in brass", "chest", "old oak", "brass"), ("a table of white marble with golden legs", "table", "white marble", "gold"),
                                                ("a stone wall", "wall", "stone", ""), ("a mossy stone", "boulder", "mossy stone", ""), ("a red chest", "chest", "red wood", ""),
                                                ("Two thrones, black marble, with gold trim", "throne", "black marble", "gold")):
                wish = maker.understood(sentence)
                self.assertEqual((wish.shape, wish.main, wish.trim), (shape, main, trim), sentence)
            wish = maker.understood("a stone altar with glowing blue runes, 2 m wide, that people can walk through")
            self.assertEqual((wish.patterns, wish.light, wish.lit, wish.size[0], wish.solid), (("runes",), "glowing blue light", ("runes",), 2.0, None if wish.solid is None else False))
            for sentence, colors in (("a green and white striped market stall", ("", "green cloth", "white cloth")), ("a banner with blue and gold stripes", ("blue cloth", "gold", "")),
                                     ("a black and white checkered table", ("black wood", "white wood", "")), ("a red striped market stall", ("", "red cloth", ""))):
                wish = maker.understood(sentence)  # the colors of the stripes go where the stripes are
                self.assertEqual((wish.main, wish.trim, wish.other), colors, sentence)
            self.assertEqual([(wish.patterns, wish.light, wish.lit) for wish in map(maker.understood, ("a stone altar with runes that glow blue", "a stone altar with runes carved into its top with a blue glow"))], [(("runes",), "glowing blue light", ("runes",))] * 2)
            self.assertEqual(maker.understood("a rusty cage, 3 m high").size[2], 3.0)
            self.assertEqual(maker.understood("a barrel with loot").use, "container")
            self.assertEqual([maker.understood(s).shape for s in ("a pickaxe", "a rusty pick", "a shovel", "gold ore", "pick a nice chest")], ["pickaxe", "pickaxe", "shovel", "ore", "chest"])
            self.assertIn("wobbly", maker.understood("a wobbly table").unused)
            # its fire has a color, and burning coals are no trim
            self.assertEqual([maker.understood(s).light for s in ("a torch with blue flames", "a campfire with green fire", "an iron brazier with burning coals")],
                             ["glowing blue light", "glowing green light", ""])
            self.assertEqual(maker.understood("an iron brazier with burning coals").trim, "")
            with self.assertRaisesRegex(ValueError, "chest, .*barrel"):
                maker.understood("a spaceship")

    def test_where_a_thing_is_does_not_make_it_another_one(self):
        self.assertEqual([maker.understood(text).shape for text in ("a crate that fell open near the dock", "a barrel next to a table", "a chest behind the altar", "a table near the entrance")],
                         ["open box", "barrel", "chest", "table"])
        self.assertEqual([maker.understood(text).shape for text in ("a chest at the wall", "a lamp at the gate")], ["chest", "lantern"])  # they were a wall and a gate
        with self.assertRaisesRegex(ValueError, r"No shape is known in 'a fishing rod'.*furnish\(area=\.\.\., what='a fishing rod'\)"):  # the same step came back thirteen times
            maker.understood("a fishing rod hanging from a post")

    def test_what_somebody_holds_or_stands_on_is_not_made_instead(self):
        """"A farmer with a shovel" became a shovel, "a raven on a pedestal" a pedestal and "a tavern with a stage" a platform, and nobody was told"""
        for sentence in ("a farmer with a shovel", "a raven on a pedestal", "a farmer with a straw hat", "a spaceship with a ladder", "a tavern with a clock", "a ship at anchor", "a sailor in a boat"):
            with self.assertRaisesRegex(ValueError, "No shape is known in", msg=sentence):
                maker.understood(sentence)
        self.assertEqual([maker.understood(text).shape for text in ("two rows of barrels", "of old oak with iron bands, a chest", "a big one of stone, with runes: an altar", "a machine with a wheel", "a table with a candle on it")],
                         ["barrel", "chest", "altar", "winch", "table"])

    def test_scenery_is_a_thing_and_a_use(self):
        """"Painted scenery" was asked for, and the answer was: do you mean painted scenery?"""
        for sentence in ("painted scenery", "scenery", "scenery for a theater", "stage scenery", "a backdrop"):
            self.assertEqual((maker.understood(sentence).shape, maker.understood(sentence).use), ("painted scenery", None), sentence)
        for sentence, shape in (("a stone box, just scenery", "box"), ("a barrel, scenery only", "barrel"), ("a wooden crate as scenery", "crate")):
            self.assertEqual((maker.understood(sentence).shape, maker.understood(sentence).use), (shape, "static"), sentence)

    def test_plain_things_of_a_yard_a_harbor_and_a_house(self):
        """A saw, a barrier, a boat: nobody could have one"""
        for sentence, name in (("a barrier across the road", "barrier"), ("a small rowing boat", "boat"), ("two oars", "oar"), ("an anchor", "anchor"), ("a ship's cannon", "cannon"), ("a pile of cannonballs", "cannonballs"), ("a harbor crane", "crane"),
                               ("a dog house", "kennel"), ("a garden swing", "swing"), ("a snowman", "snowman"), ("an old saw", "saw"), ("a broomstick", "broom"), ("a grandfather clock", "clock"), ("a duck pond", "pool"), ("a bath tub", "bathtub"),
                               ("a cradle", "cradle"), ("a trap door", "trapdoor"), ("a wrapped gift", "parcel"), ("a cushion", "pillow")):
            self.assertEqual(maker.understood(sentence).shape, name, sentence)
        self.assertEqual([maker.understood(text).shape for text in ("a tub", "a bowl", "a sign post", "a tree trunk chest")], ["open box", "bowl", "signpost", "chest"])  # as before

    def test_a_stone_lion_is_no_stone(self):
        """A stone lion became a boulder, and "I did not use these words: lion" stood at the end of the answer"""
        for sentence in ("a stone griffin", "a huge stone griffin with golden eyes", "a stone troll at the gate"):
            with self.assertRaisesRegex(ValueError, "No shape is known in"):
                maker.understood(sentence)
        self.assertEqual(maker.understood("a stone lion").shape, "lion statue")  # it has a shape of its own now
        for sentence, name in (("a mossy stone", "boulder"), ("a large stone with runes", "boulder"), ("a stone in the ground", "boulder"), ("a stone, 2 m high", "boulder"), ("a flat stone to sit on", "boulder"), ("a stone wall", "wall")):
            self.assertEqual(maker.understood(sentence).shape, name, sentence)
        for there in (True, False):  # nobody hears of a tool that isn't there
            with mock.patch.dict(maker.shelf.SHELF, {"sculpting": None} if there else {}, clear=True):
                self.assertEqual("sculpt('a stone griffin')" in maker.unknown("a stone griffin"), there)

    def test_what_is_in_it_and_what_it_carries(self):
        """ "I did not use these words: beer" stood behind a barrel of beer, and a hay cart was made of hay, wheels and all"""
        for words, shape, title, main in (("a barrel of beer", "barrel", "Barrel of Beer", ""), ("two kegs of dark ale", "barrel", "Keg of Dark Ale", ""), ("a barrel full of water", "barrel", "Barrel of Water", ""),
                                          ("a sack of flour", "sack", "Sack of Flour", ""), ("a hay cart", "cart", "Hay Cart", ""), ("a wagon loaded with hay", "cart", "Hay Wagon", ""),
                                          ("a cart of oak", "cart", "Oak Cart", "oak"), ("a barrel of oak with iron bands", "barrel", "Oak Barrel", "oak")):
            with self.subTest(words):
                wish = maker.understood(words)
                self.assertEqual((wish.shape, maker.title_of(wish), wish.main, wish.unused), (shape, title, main, ""))
                self.assertEqual(wish.goods, "hay" if title.startswith("Hay") else "")
        pictures, swatches, *_ = self.materials()
        with pictures, swatches:
            high = {words: glb.box(maker.made(words)[0])[1][2] for words in ("a cart", "a hay cart")}
        self.assertGreater(high["a hay cart"], high["a cart"] + 0.5)

    def test_a_palisade_is_higher_than_a_man_and_pointed(self):
        """It was the garden fence of 1.2 m"""
        for words, shape in (("a palisade", "palisade"), ("a log wall", "palisade"), ("a wooden stockade", "palisade"), ("a wooden fence", "fence"), ("a stone wall", "wall")):
            self.assertEqual(maker.understood(words).shape, shape, words)
        pictures, swatches, *_ = self.materials()
        with pictures, swatches:
            for words, wide in (("a palisade", 3), ("a palisade 6 m long", 6)):
                parts = maker.made(words)[0]
                low, top = glb.box(parts)
                self.assertAlmostEqual(top[0] - low[0], wide, delta=0.1)
                self.assertAlmostEqual(top[2], 2.8, delta=0.15)
                tips = {round(p[0], 1) for part in parts for p in part.spots if p[2] > 2.55}
                self.assertGreater(len(tips), 3.5 * wide)

    def test_what_is_written_on_a_thing(self):
        pictures, swatches, *_ = self.materials()
        with pictures, swatches:
            for sentence, says, shape in (('a gravestone that says "Here lies Bob, who fed the dragon"', "Here lies Bob, who fed the dragon", "gravestone"),
                                          ("a crate that says 'FRAGILE'", "FRAGILE", "crate"), ("a sign reading Beware of the Dog", "Beware of the Dog", "sign"),
                                          ("a signpost pointing to Millbrook, Old Mine and Harbor", "Millbrook, Old Mine and Harbor", "signpost"),
                                          ('a banner with the words "Widow\'s Watch" on it', "Widow's Watch", "banner"), ("a chest that people read about", "", "chest")):
                wish = maker.understood(sentence)
                self.assertEqual((wish.says, wish.shape), (says, shape), sentence)
            wish = maker.understood('a blue banner with golden letters "Castle Guard"')
            self.assertEqual((wish.trim, wish.patterns, wish.says), ("gold", ("text",), "Castle Guard"))
            wish = maker.understood('an obelisk with glowing red letters "Remember"')
            self.assertEqual((wish.light, wish.lit), ("glowing red light", ("text",)))
            stone, dark = paintbox.stuff("stone"), paintbox.stuff("black metal")
            plain = paintbox.painted(1, 0.5, 200, stone)[0]
            for more in ({}, {"around": True}, {"trim": paintbox.stuff("gold")}):  # it changes the picture where the letters are, and nowhere at the rim
                said = paintbox.painted(1, 0.5, 200, stone, ("text",), text="Old Mine", **more)[0]
                self.assertEqual(said.size, plain.size)
                self.assertNotEqual(said.tobytes(), plain.tobytes())
            tall = paintbox.Relief(0.3, 2, 100)
            tall.text = "Remember"
            paintbox.lettered(tall, 0.2, False)
            left, top, right, low = tall.letters.getbbox()
            self.assertGreater(low - top, 3 * (right - left))  # it runs upwards on what is narrow
            self.assertIsNotNone(dark)

    def test_words_are_read_on_any_board_and_in_the_shade(self):
        """Dark letters stood on a dark board: nobody could read the sign of an inn. The letters are at least four and a half times as bright (what is asked of web pages) as what is around them, or the other way round"""
        light = lambda page, where: sum(part * (value / 255) ** 2.2 for part, value in zip((0.2126, 0.7152, 0.0722), ImageStat.Stat(page, where).mean)) + 0.05
        for face in (paintbox.letters, ImageFont.load_default):  # a computer without old-looking letters has only the plain ones, which are thinner
            with self.subTest(face=face.__name__), mock.patch.object(paintbox, "letters", face):
                relief = paintbox.Relief(1.2, 0.42, 300)
                relief.text = "Greenhill Inn"
                paintbox.lettered(relief, 0.25, False)
                letters = relief.letters.crop((relief.pad, relief.pad, relief.size[0] - relief.pad, relief.size[1] - relief.pad)).resize((360, 126), Image.Resampling.BOX)
                inside, near = letters.point(lambda v: 255 * (v > 200)), ImageChops.subtract(letters.filter(ImageFilter.MaxFilter(7)).point(lambda v: 255 * (v > 40)), letters.point(lambda v: 255 * (v > 20)))
                for kind in ("wood", "stone", "metal", "cloth"):
                    for gray in (20, 60, 90, 95, 104, 106, 130, 160, 200, 235):
                        board = paintbox.Stuff("a board", Image.new("RGB", (32, 32), (gray, round(gray * 0.9), round(gray * 0.8))), 1.0, kind)
                        page, _ = paintbox.painted(1.2, 0.42, 300, board, ("text",), text="Greenhill Inn")
                        one, other = light(page, inside), light(page, near)
                        self.assertGreater(max(one, other) / min(one, other), 4.5, f"{kind} {gray}")

    def test_a_picture_of_the_game_is_found_by_its_whole_name(self):
        """Its line was taken for a space: game:tcn01_wood05 was looked for as tcn01"""
        with mock.patch.object(paintbox, "opened", return_value=Image.new("RGB", (8, 8), "#806040")) as opened:
            paintbox.made_of.cache_clear()
            self.assertEqual(paintbox.stuff("old game:tcn01_wood05").wear, 1.7)
            paintbox.made_of.cache_clear()
        opened.assert_called_once_with("tcn01_wood05")

    def test_sentences_become_things(self):
        table = "2DA V2.0\n\n Label StrRef ModelName LightColor LightOffsetX LightOffsetY LightOffsetZ SoundAppType Static\n0 Chest 5645 PLC_A01 **** **** **** **** 1 1\n"
        sounds = "2DA V2.0\n\n Label Opened Closed Destroyed Used Locked ArmorType\n0 chest_large a b c **** d wood\n1 lever a b c d **** wood\n"
        lights = "2DA V2.0\n\n RED GREEN BLUE LABEL\n" + "".join(f"{n} {r} {g} {b} {name}\n" for n, (r, g, b, name) in enumerate((
            (0, 0, 0, "Black"), (1, 1, 1, "DimWhite"), (1, 0, 0, "DarkRed"), (0, 0, 1, "DarkBlue"), (2, 0, 0, "Red"), (0, 0, 2, "Blue"), (2, 2, 1, "PaleYellow"))))
        tables = {"placeables": hakbox.Table(table.encode()), "placeableobjsnds": hakbox.Table(sounds.encode()), "lightcolor": hakbox.Table(lights.encode())}
        folder = HOME / "things"
        with contextlib.ExitStack() as patched:
            for one in (*self.materials(), mock.patch.object(shapebox.finished, "__defaults__", (96, 512))):  # small pictures: quicker
                patched.enter_context(one)
            files, made = workshop.built("Loot Box: a box of black metal with an X lattice\na crate that says 'FRAGILE'\na stone altar with glowing blue runes\nan oak chest",
                                         hak="zz_things", tables=tables.__getitem__, folder=folder)
            self.assertEqual([(m.code, m.title, m.use) for m in made], [("loot_box", "Loot Box", "static"), ("crate2", "Crate", "static"), ("stone_altar", "Stone Altar", "static"),
                                                                       ("oak_chest", "Oak Chest", "container")])
            rows = hakbox.Table(files["placeables.2da"])
            self.assertEqual([r[rows.column("ModelName")] for r in rows.rows[-4:]], ["loot_box", "crate2", "stone_altar", "oak_chest"])  # all in one table
            light = dict(zip(rows.columns, rows.rows[-2]))
            self.assertIn(light["LightColor"], ("3", "5"))  # the runes are blue, and so is their light
            self.assertLess(0.2, float(light["LightOffsetZ"]))
            self.assertIsNone(rows.rows[-1][rows.column("LightColor")])
            self.assertEqual(gff.read(io.BytesIO(files["crate2.utp"]))[0]["Comment"], "a crate that says 'FRAGILE'")
            self.assertIn(b"newanim open oak_chest", files["oak_chest.mdl"])
            self.assertTrue((folder / "oak_chest.glb").is_file())
            self.assertIn("a container", workshop.told_of(made[3]))
            self.assertNotIn("Repaired", workshop.told_of(made[0]))
            self.assertEqual(len(mender.mended(glb.read(folder / "loot_box.glb"))[1]), 0)  # nothing to repair
            with mock.patch.object(workshop, "person", lambda: ()):
                self.assertGreater(workshop.picture_of(made).width, 900)
                self.assertEqual(workshop.picture_of(made[:1]).size, (990, 346))
            with self.assertRaisesRegex(ValueError, "Line 2, 'a spaceship'"):
                workshop.built("a crate\na spaceship", hak="zz_things", tables=tables.__getitem__, folder=folder)
            _, made = workshop.built("a shrine", "Shrine", hak="zz_things", tables=tables.__getitem__, folder=folder, parts=[
                {"what": "stone platform", "size": [2, 2, 0.3]}, {"what": "stone pillar", "size": [0.25, 0.25, 2], "on": 1, "at": [-0.8, -0.8], "repeat": 2, "step": [1.6, 0, 0], "mirror": "y"},
                {"what": "iron rod", "from": [-0.8, -0.8, 2], "to": [0.8, -0.8, 2], "thick": 0.1}, {"profile": [[0.1, 0], [0.2, 0.3], [0.1, 0.4]], "material": "clay", "on": 1}])
            self.assertAlmostEqual(made[0].size[2], 2.3, 1)
            self.assertEqual([many for *_, many in made[0].told], [1, 4, 1, 1])
        for sentence, many, rest in (("two oak barrels", 2, "oak barrels"), ("make 12 chairs of dark wood", 12, "chairs of dark wood"), ("a three legged stool", 1, None), ("three-legged stool", 1, None), ("2 m wide box", 1, None),
                                     ("three candles on a table", 1, None), ("a pair of stone statues", 2, "stone statues"), ("a pair of boots", 1, None), ("some hay", 1, None), ("some crates with iron bands", 3, "crates with iron bands"),
                                     ("two handed greatsword", 1, None), ("a black box", 1, None), ("4 poster bed", 1, None), ("a dozen barrels", 12, "barrels"), ("fifteen old barrels", 15, "old barrels")):
            self.assertEqual(naming.how_many(sentence, maker.spread), (many, rest or sentence))

    def test_what_a_stall_sells_lies_on_its_boards(self):
        """"A stall with vegetables" was an empty one. Red cloth stays its canopy, and a stand with flowers no stall"""
        with contextlib.ExitStack() as patched:
            for one in (*self.materials(), mock.patch.object(shapebox.finished, "__defaults__", (96, 512))):
                patched.enter_context(one)
            for sentence, goods, main, trim, title in (
                    ("a stall with vegetables", "vegetables", "", "", "Vegetable Stall"), ("a market stall with fresh bread and cheese", "bread cheese", "", "", "Bread Stall"), ("a fruit stand", "fruit", "", "", "Fruit Stall"),
                    ("a stall full of apples, pears and cabbages", "fruit vegetables", "", "", "Fruit Stall"), ("a stall selling silks", "cloth", "", "", "Cloth Stall"),
                    ("a stall with a red canopy and fresh vegetables", "vegetables", "", "red cloth", "Vegetable Stall"), ("an oak market stall with red cloth", "", "oak", "red cloth", "Oak Market Stall"), ("a market stall", "", "", "", "Market Stall")):
                wish = maker.understood(sentence)
                self.assertEqual((wish.shape, wish.goods, wish.main, wish.trim, wish.unused, maker.title_of(wish)), ("market stall", goods, main, trim, "", title), sentence)
            self.assertEqual(maker.understood("a stand with a vase of flowers").shape, "pedestal")
            box = lambda parts: [round(a, 3) for corner in glb.box(parts) for a in corner]
            faces = lambda parts: sum(len(part.faces) for part in parts)
            plain = maker.made("a market stall")[0]
            for kind, _ in maker.GOODS:
                with self.subTest(kind):
                    full = maker.made(f"a {kind} stall")[0]
                    self.assertTrue(faces(plain) + 600 < faces(full) < 5000)
                    self.assertEqual(box(full), box(plain))  # nothing sticks out

    def test_the_ribbons_of_a_maypole_have_the_color_and_not_its_pole(self):
        """With "red and white ribbons" the pole was red, and the ribbons had all colors. And nobody danced around a "May Pole" """
        for sentence, main, trim, other in (("a maypole with red and white ribbons", "", "red cloth", "white cloth"), ("an oak maypole with ribbons in blue, green and gold", "oak", "blue cloth", "green cloth|gold cloth"),
                                            ("a maypole with colorful ribbons", "", "", "")):
            wish = maker.understood(sentence)
            self.assertEqual((wish.shape, wish.main.strip(), wish.trim, wish.other), ("maypole", main, trim, other), sentence)
        self.assertEqual(maker.title_of(maker.understood("a maypole with colorful ribbons")), "Maypole")

    def test_a_picture_is_only_drawn_if_somebody_sees_it(self):
        one, drawn = workshop.Made("crate", "Crate", "a crate", [], (1, 1, 1), "static", [], [], None, Path("crate.glb"), True), []
        with mock.patch.multiple(workshop, built=lambda *_, **__: ({}, [one, one]), picture_of=lambda out: drawn.append(len(out)) or "a picture"):
            for pictures, there in ((True, "a picture"), (False, None)):
                tools = SimpleNamespace(hak="zz_things", haks=(), table=None, parts=None, look={}, trying=False, pictures=pictures, own={})
                self.assertEqual([thing.picture for thing in workshop.all_made([("", "two crates")], tools)[2]], [there, None])
        self.assertEqual(drawn, [2])

    def test_a_pattern_is_drawn_only_where_it_is(self):
        """The two hundred stones of a well each went over the whole picture, and the well took five seconds"""
        chance = random.Random(4)
        for up, trim in ((0.6, False), (0.8, True), (-0.4, False), (-0.4, True), (0.0, False)):
            relief = paintbox.Relief(0.6, 0.4, 100)
            for part in (relief.heights, relief.trim):
                part.paste(Image.frombytes("L", (20, 20), chance.randbytes(400)).resize(relief.size), (0, 0))
            mask = Image.new("L", relief.size)
            mask.paste(Image.frombytes("L", (8, 5), chance.randbytes(40)).resize((37, 21)), (30, 40))
            level = Image.new("L", relief.size, round(128 + 100 * up))
            heights = Image.composite(ImageChops.lighter(relief.heights, level) if up > 0 else ImageChops.darker(relief.heights, level), relief.heights, mask)
            edge = ImageChops.lighter(relief.trim, mask) if trim else relief.trim.copy() if up < 0 else ImageChops.darker(relief.trim, ImageChops.invert(mask))
            relief.put(mask, up, trim)
            self.assertEqual((relief.heights.tobytes(), relief.trim.tobytes()), (heights.tobytes(), edge.tobytes()), (up, trim))
            relief.put(Image.new("L", relief.size), up, trim)  # nothing at all
            self.assertEqual((relief.heights.tobytes(), relief.trim.tobytes()), (heights.tobytes(), edge.tobytes()))

    def test_the_same_stone_is_brought_to_its_size_once(self):
        """And another stone, another size or one that lies the other way is another picture"""
        for one in self.materials()[:2]:  # GitHub has no pictures of the game
            one.start()
            self.addCleanup(one.stop)
        stone, wood = paintbox.stuff("stone"), paintbox.stuff("oak wood")
        paintbox.scaled.clear()
        pages = [paintbox.laid(stuff, (40, 30), scale, grain, seed).tobytes() for stuff, scale, grain, seed in ((stone, 90, "", 1), (stone, 90, "", 1), (stone, 90, "", 2), (stone, 120, "", 1), (wood, 90, "h", 1), (wood, 90, "v", 1))]
        self.assertEqual((pages[0] == pages[1], len({*pages}), len(paintbox.scaled)), (True, 5, 4))

    def test_the_shade_of_a_triangle_covers_each_dot_of_it(self):
        """Row by row from where it begins to where it ends, and it lays itself only before what is farther away"""
        chance, side = random.Random(3), 24
        for n in range(300):
            a, b, c = (tuple(chance.uniform(-6, 30) if n % 3 else chance.randrange(-4, 28) for _ in range(3)) for _ in range(3))
            depth, right = [[5.0] * side ** 2 for _ in range(2)]
            whole = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            for x, y in itertools.product(range(side), repeat=2) if abs(whole) > 1e-9 else ():
                v = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / whole
                w = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / whole
                if v >= -1e-12 and w >= -1e-12 and v + w <= 1 + 1e-12:
                    right[y * side + x] = max(5.0, a[2] + v * (b[2] - a[2]) + w * (c[2] - a[2]))
            shapebox.nearer(depth, side, a, b, c)
            self.assertEqual([round(far, 6) for far in depth], [round(far, 6) for far in right], (a, b, c))

    def test_what_the_game_has_of_its_own_is_said(self):
        """"A campfire" became a new one of stone beside those of the game, and nothing said that it has any"""
        for sentence, its in (("a campfire", "campfire"), ("two tables", "table"), ("a campfire with green fire", ""), ("a black iron table", ""), ("a table 3 m long", "")):
            with self.subTest(sentence):
                made = workshop.Made("", "", sentence, (), (1, 1, 1), "static", [(None, recipes.SHAPES[its or sentence.split()[-1].replace("fire", "campfire").replace("long", "table")], None, 1)], [], None, "", True)
                self.assertEqual(re.findall(r"has such a thing of its own.*what=\"(\w+?)s?\"", workshop.ready_made(made, {}, ())), [its] if its else [])

    def test_a_haystack_hides_somebody_and_a_bale_does_not(self):
        """Both words gave a bale of 65 cm, and a boy stood behind it in full view"""
        tall = {words: maker.understood(words).size[2] for words in ("a haystack", "a hayrick", "a straw stack", "a hay bale", "hay")}
        self.assertEqual([size > 1.8 for size in tall.values()], [True, True, True, False, False], tall)

    def test_the_guide_names_every_shape_pattern_and_material(self):
        text = (Path(maker.__file__).parent / "guides/things.md").read_text("utf-8").lower()
        self.assertEqual([name for name in recipes.SHAPES if not re.search(rf"(?<!\w){name}(?!\w)", text)], [])
        self.assertEqual([name for name, *_ in paintbox.PATTERNS if name != "text" and name not in text], [])
        named = [words for words, *_ in paintbox.STUFF if not words.search(text)]
        self.assertLess(len(named), 10, [w.pattern for w in named])  # the rest are other words for the same


class InAModule(unittest.TestCase):
    """make_thing as an agent calls it, on paper. The blueprint lay in the hak. There the toolset can't open it, edit_blueprint took it for one of the game, and made once more it was as on its first day"""
    def test_a_stage_on_a_meadow_is_higher_than_its_grass(self):
        """In the real game grass came up through the boards, around the feet of the mayor"""
        higher = lambda what, grass: workshop.above_grass(what, maker.first_of(what), grass)
        for what, grass, high in (("a stage", 1.2, 1.3), ("a wooden stage with red cloth", 1.5, 1.6), ("a stage, 5 m wide", 1.0, 1.1), ("a stage", 0.8, 0.9)):
            self.assertAlmostEqual(maker.first_of(higher(what, grass)).size[2], high, 2, what)
            self.assertEqual(maker.first_of(higher(what, grass)).size[:2], maker.first_of(what).size[:2], what)
        for what, grass in (("a stage", 0.0), ("a stage", 0.5), ("a stage, 0.5 m high", 1.2), ("a dock", 1.2), ("a round table", 1.2), ("a stage", 3.0)):  # indoors, short grass, as it was said, no stage, and grass that is higher than anybody can stand
            self.assertEqual(higher(what, grass), what)
        asked = []
        with paper.opened(test_smallgame.world()) as module, mock.patch.object(workshop.onground, "blades", lambda files, areas, haks=(): asked.append({*areas}) or (1.2 if areas else 0.0)):
            hall(module)
            code, (area,) = self.make(module, "Red Stage: a stage"), [name[:-4] for name in module.files() if name.endswith(".git")]
            module.call("place", area=area, things=[{"kind": "placeable", "what": code, "x": 15, "y": 15}])
            again = module.call("make_thing", what="Red Stage: a red stage")[0]
            first = module.call("make_thing", what="Blue Stage: a blue stage", area=area, x=5, y=5)[0]
        self.assertIn("x 1.30 m", first)
        self.assertEqual(asked, [set(), {area}, {area}])  # whoever changes one that stands somewhere names no area, and it sank back into the grass
        self.assertIn("x 1.30 m", again)

    def test_the_walk_map_of_a_stage_is_only_its_edge(self):
        """The mayor "on the stage" stood before it: all of its ground was closed. Now nobody walks onto it, and whoever was put there can stand"""
        with paper.opened(test_smallgame.world()) as module:
            hall(module)
            for what, there in (("a small stage", True), ("a table", False), ("a scaffold, 3 m high", False)):
                code = self.make(module, what)
                haks, files = tuple(module.haks()), module.haks()["my_things"]
                with mock.patch.object(walk, "found_file", lambda name, _=(), files=files: (files[name], "")):
                    walk.stage.cache_clear(), walk.footprint.cache_clear()
                    inner, whole = walk.stage(code, haks), walk.footprint(code, haks)
                self.assertEqual(bool(inner), there, what)
                if there:
                    self.assertTrue(all(0.1 < abs(a - b) < 0.15 for a, b in zip(inner, whole)), (inner, whole))  # for everybody and everything else all of it is in the way
        walk.stage.cache_clear(), walk.footprint.cache_clear()

    def make(self, module, what, **more):
        said = str(module.call("make_thing", what=what, **more)[0])
        return re.search(r"blueprint (\w+)", said)[1]

    def prints(self, files):
        return {name: load_gff(data)[0] for name, data in files.items() if name.endswith(".utp") and "stoo" in name}

    def test_who_makes_it_by_hand_waits_for_no_picture(self):
        """It stands in the area of their own window right away. An agent has no other eye than the picture"""
        with paper.opened(test_smallgame.world()) as module, mock.patch.object(workshop, "picture_of", side_effect=workshop.picture_of) as drawn:
            hall(module)
            for by_hand, many in (("", 1), ("Make a stool", 0)):
                with mock.patch.object(paper.aurora_mcp, "by_their_hand", lambda call, by_hand=by_hand: by_hand):
                    drawn.reset_mock()
                    answer = module.call("make_thing", what=f"a wooden stool, {1 + many} m high")
                self.assertEqual((drawn.call_count, len(answer) - 1), (many, many), by_hand)

    def test_made_once_more_it_keeps_what_it_got(self):
        found = []
        for first in (False, True):
            with self.subTest(first=first), paper.opened(test_smallgame.world(), looks_first=first) as module:
                hall(module)
                code = self.make(module, "Old Stool: a wooden stool")
                module.yes()
                self.assertEqual((code, [*self.prints(module.files())], self.prints(module.haks()["my_things"])), ("old_stool", ["old_stool.utp"], {}))
                fields, kind = load_gff(module.files()["old_stool.utp"])
                fields |= {"Tag": gff.CExoString("SEAT"), "OnUsed": gff.ResRef("my_seat")}
                module.take({"old_stool.utp": packed(fields, kind)})
                shape = module.haks()["my_things"]["old_stool.mdl"]
                self.assertEqual(self.make(module, "Old Stool: a wooden stool, 1 m high", use="usable"), code)
                module.yes()
                hak, now = module.haks()["my_things"], self.prints(module.files())
                self.assertNotEqual(hak["old_stool.mdl"], shape)
                self.assertEqual({name: {field for field in one if one[field] != fields.get(field)} for name, one in now.items()}, {"old_stool.utp": {"Comment", "Static", "Useable"}})
                rows = Table(hak["placeables.2da"])
                self.assertEqual(([row[rows.column("ModelName")] for row in rows.rows].count("old_stool"), rows.rows[now["old_stool.utp"]["Appearance"]][rows.column("ModelName")]), (1, "old_stool"))
                found.append((hak, module.files()["old_stool.utp"]))
        self.assertEqual(*found)

    def test_in_another_module_the_same_name_is_another_thing(self):
        """Both have the hak, and each its own old stool. The second one took the shape of the first"""
        with paper.opened(test_smallgame.world()) as module:
            hall(module)
            self.make(module, "Old Stool: a wooden stool")
            before = module.haks()["my_things"]
            with module.another("mill") as mill:
                hall(mill)
                self.assertIn('store("take", "my_things > Old Stool")', str(mill.call("add_haks", haks=["my_things"], on_top=True)[0]))
                self.assertEqual(self.make(mill, "Old Stool: a red iron stool"), "old_stool2")
                self.assertEqual([*self.prints(mill.files())], ["old_stool2.utp"])
            after = module.haks()["my_things"]
            self.assertEqual({name for name in before if after[name] != before[name]}, {"placeables.2da"})
            self.assertEqual([*self.prints(module.files())], ["old_stool.utp"])
            with nobody_opened_one():  # then it is the one that there is
                self.assertEqual(self.make(module, "Old Stool: a wooden stool, 1 m high"), "old_stool")

    def test_one_that_lies_in_the_hak_from_before_is_changed_there_too(self):
        """Another module may use it from there"""
        with paper.opened(test_smallgame.world()) as module:
            hall(module)
            self.make(module, "Old Stool: a wooden stool")
            hakbox.write("my_things", {"old_stool.utp": module.check.kept.pop("old_stool.utp")})  # as it was until this update
            self.assertEqual(self.make(module, "a wooden stool", use="usable"), "old_stool")  # the same sentence means the same thing
            for files in (module.haks()["my_things"], module.files()):
                self.assertEqual({name: one["Useable"] for name, one in self.prints(files).items()}, {"old_stool.utp": 1})


if __name__ == "__main__":
    unittest.main()
