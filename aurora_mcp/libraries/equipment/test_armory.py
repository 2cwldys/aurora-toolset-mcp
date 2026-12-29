"""Tests of armory.py, armorforms.py, shells.py and relief.py: words, pieces, sets and later changes"""
import functools
import inspect
import io
import math
import random
import re
import sys
import unittest
from unittest import mock
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]
from nwn import gff
from PIL import Image, ImageDraw, ImageFilter

import armorforms as forms
import armory
import aurora_mcp
import dyelayers
import glb
import hakbox
import modelbook
import modelbox
import paper
import people
import plans
import relief
import shelf
import shells
import test_rehearsal
import test_smallgame
import wardrobe
from module_check import load_gff
from shelf import Thing

ASKED = (  # sentence, kind, only, shoulders, signs, extras
    ("Spiked black plate with a red skull on the chest", "plate", (), ("", ""), {"chest": "skull"}, {"spikes"}),
    ("a robe-like ranger leather with leaf shoulders", "leather", (), ("leaf", "leaf"), {}, set()),
    ("only new shoulders: layered bronze, a lion's head on the left", "plate", ("sho",), ("layered", "layered"), {"shol": "lion"}, set()),
    ("a barbarian's hide armor with a wolf's head on the right shoulder", "hide", (), ("", ""), {"shor": "wolf"}, set()),
)
OTHERS = "a black battleaxe with gold trim", "a box of black metal", "black full plate with gold trim", "an armor stand", "a chest with a gold trim", "a red cloak", "an oak table", "a blue robe"
SET = "the Frostguard set: heavy ice blue plate with runes, for a paladin"


def packed(fields, kind=b"UTI "):
    out = io.BytesIO()
    gff.write(out, fields, kind)
    return out.getvalue()


class Bench:
    """What the server lends, without a module"""
    def __init__(self):
        self.own, self.hak, self.haks, self.packed, tables = {}, "zz_no_such_hak", (), packed, {}
        self.others = lambda rows: ({}, {}, [Thing(0, name.lower().replace(' ', '_')[:16], name, True, f'Made {name!r}.') for name, _ in rows])
        self.opened = lambda data: gff.read(io.BytesIO(data))[0]
        self.table = lambda name: tables.setdefault(name, hakbox.read_table(name, ())[0])

    def code(self, title, taken):
        base = code = re.sub(r"[^a-z0-9]", "_", title.lower())[:13]
        n = 1
        while f"{code}.uti" in self.own or f"{code}.uti" in taken:
            n += 1
            code = f"{base[:12]}{n}"
        return code

    def make(self, *rows):
        files, blueprints, things = armory.made(rows, self)
        self.own |= blueprints
        return files, blueprints, " ".join(one.told for one in things), things


class Words(unittest.TestCase):
    def test_sentences(self):
        for sentence, kind, only, shoulder, signs, extras in ASKED:
            with self.subTest(sentence):
                order = armory.understood(sentence)
                self.assertTrue(armory.claims("", sentence, {}))
                self.assertEqual((order.look.kind, order.only, order.look.shoulder, {k: v[0] for k, v in order.look.signs.items()}, set(order.look.extras), order.unused), (kind, only, shoulder, signs, extras, ()))

    def test_what_others_make_better(self):
        for sentence in OTHERS:
            self.assertFalse(armory.claims("", sentence, {}), sentence)

    def test_a_coat_of_the_game_goes_first(self):
        """"A long green coat" became a mantle of our own with bare legs under it, though the game has a coat, a shirt and trousers. What the game lacks is still made"""
        for sentence, known, own in (("a long green coat", True, False), ("a long green coat", False, True), ("a long green coat with a wolf on the chest", False, True), ("a custom long green coat", True, True)):
            with mock.patch.object(wardrobe, "cut_for", lambda phrase: (None, None) if known else None):  # known: plainwear.py has pieces of the game for it
                self.assertEqual(armory.claims("", sentence, {}), own, (sentence, known))

    def test_a_set(self):
        order = armory.understood(SET)
        self.assertEqual((order.name, order.whole, order.trade, order.main, order.unused), ("Frostguard", True, "paladin", "ice blue", ()))
        self.assertEqual([what for what, _ in armory.held(order)], ["weapon", "shield", "cloak"])

    def test_words_that_mean_nothing_are_named(self):
        self.assertEqual(armory.understood("spiked black plate with bananas").unused, ("bananas",))

    def test_horns_of_the_helmet(self):
        order = armory.understood("the Doom set: black plate with a red dragon on the chest and a great helm with horns")
        self.assertEqual((order.helm, order.helm_more, order.look.signs["chest"][0], order.unused), ("great", ("horns",), "dragon", ()))

    def test_layers_have_names(self):
        order = armory.understood("black plate with gold trim, red cloth, brown straps")
        self.assertEqual((order.look.kind, order.main, order.dyes, order.unused), ("plate", "black", {"Metal 2": "gold", "Cloth 1": "red", "Leather 1": "brown"}, ()))
        self.assertEqual(armory.understood("own green leather with cloth 2 dark red").dyes, {"Cloth 2": "dark red"})
        self.assertEqual(armory.order_of(("spiked plate", "brown cloth")).look.kind, "plate")

    def test_later_changes(self):
        order = armory.order_of(("spiked black plate with a red skull on the chest", "no spikes, a gold trim", "red instead"))
        self.assertEqual((set(order.look.extras), order.look.signs["chest"][0], order.colors["Metal 1"], order.colors["Metal 2"]), (set(), "skull", "red", "gold"))
        self.assertEqual(armory.order_of(("black plate with glowing green runes", "no runes")).look.glow, None)


    def test_each_word_of_a_piece_makes_it_or_is_named(self):
        for sentence, dyes, unused in (("a knight's plate with a red cloth tabard, brown leather straps and gold trim", {"Cloth 1": "red", "Leather 1": "brown", "Metal 2": "gold"}, ()),
                                       ("plate with a white surcoat and a blue sash", {"Cloth 1": "white", "Cloth 2": "blue"}, ()), ("chainmail with a green skirt and black boots", {"Cloth 1": "green", "Leather 2": "black"}, ()),
                                       ("black plate with gold shoulders and red breeches", {"Metal 2": "gold", "Cloth 1": "red"}, ()), ("a breastplate with blue sleeves, brown bracers and black gloves", {"Cloth 1": "blue", "Leather 2": "brown"}, ("black gloves (Leather 2 is brown already)",)),
                                       ("black plate with a red collar and a cape", {}, ("red collar", "cape")), ("spiked plate with a great helm", {}, ("great", "helm"))):
            with self.subTest(sentence):
                order = armory.understood(sentence)
                self.assertEqual((order.dyes, order.unused), (dyes, unused))
        self.assertEqual(armory.understood("plate with a red tabard and a blue sash").look.forms, {"hang": "tabard", "belt": "sash"})
        self.assertNotIn("hang", armory.order_of(("black plate with a red tabard", "no tabard")).look.forms)

    def test_a_color_in_numbers_is_one_too(self):
        """Boots in ice blue: "too many values to unpack (expected 3)". That color is noted in numbers here, and only its words were turned into some"""
        self.assertEqual((armory.rgb_of("#a8d0e8"), armory.rgb_of("ice blue")), ((168, 208, 232), (169, 200, 220)))
        self.assertGreater(armory.shade_of("ice blue")[0], armory.shade_of("blue")[0])
        self.assertIsNone(armory.shade_of("rainbow"))

    def test_no_color_is_lost_in_silence(self):
        order = armory.understood("robe-like half plate, dark blue cloth, gold trim, layered steel shoulders, glowing cyan runes, a silver star on the chest")
        self.assertEqual((order.dyes, order.look.signs, order.unused), ({"Cloth 1": "dark blue", "Metal 2": "gold"}, {"chest": ("star", "metal1")}, ()))  # silver is near to steel: lighter on a dark groove
        self.assertEqual(order.look.cover("robe")[1].dye, "cloth1")  # and the blue is to be seen
        for sentence, dyes, sign, unused in (
                ("half plate, a silver star on the chest, gold trim", {"Metal 2": "gold"}, "metal1", ()), ("black plate with a silver star on the chest, gold trim", {"Metal 2": "gold", "Cloth 2": "silver"}, "cloth2", ()),
                ("steel plate with a silver star on the chest", {"Metal 2": "silver"}, "metal2", ()), ("black plate, a gold lion on the chest, red trim, a blue sash", {"Metal 2": "red", "Cloth 2": "blue", "Leather 1": "gold"}, "leather1", ()),
                ("black plate with gold shoulders and silver trim", {"Metal 2": "gold"}, None, ("silver trim (Metal 2 is gold already)",)),
                ("brown leather with black trim and red gloves", {"Leather 2": "black"}, None, ("red gloves (Leather 1 is brown already)",)),
                ("black plate, red trim, blue sash, brown straps, green boots, green cloth, a gold sun on the chest", {"Metal 2": "red", "Cloth 2": "blue", "Leather 1": "brown", "Leather 2": "green", "Cloth 1": "green"}, "metal2",
                 ("gold for the sun (all fields have a color already, so it takes that of the trim)",))):
            with self.subTest(sentence):
                order = armory.understood(sentence)
                self.assertEqual((order.dyes, order.look.signs.get("chest", (0, None))[1], order.unused), (dyes, sign, unused))

    def test_its_runes_shine_however_it_is_said(self):
        for said in ("black plate covered with runes that glow red", "black plate bearing glowing red runes", "black plate with runes glowing in red"):
            order = armory.understood(said)
            self.assertEqual((order.look.extras, order.look.glow, order.unused), (frozenset({"runes"}), armory.understood("black plate with glowing red runes").look.glow, ()), said)

    def test_a_sign_that_comes_later_leaves_the_trim_alone(self):
        order = armory.order_of(("black plate with gold trim", "a silver star on the chest"))
        self.assertEqual((order.colors["Metal 2"], order.colors["Cloth 2"], order.look.signs), ("gold", "silver", {"chest": ("star", "cloth2")}))
        order = armory.order_of(("black plate with gold trim", "a silver star on the chest", "a green star on the chest", "red trim"))
        self.assertEqual((order.colors["Metal 2"], order.colors["Cloth 2"], order.look.signs, order.unused), ("red", "green", {"chest": ("star", "cloth2")}, ()))

    def test_a_name_that_was_split_off(self):
        self.assertEqual(armory.in_one("the Frostguard set", "heavy plate"), ("", "the Frostguard set: heavy plate"))
        self.assertEqual(armory.in_one("only new shoulders", "layered bronze"), ("", "only new shoulders: layered bronze"))
        self.assertEqual(armory.in_one("Thorn", "spiked plate"), ("Thorn", "spiked plate"))

    def test_what_our_own_names_say_is_understood(self):
        """A suit with runes is called "Runed Steel Plate", and nobody knew that word: a knight in runed steel plate wore the game's plate, dyed"""
        for sentence in ("steel plate with runes", "a blue robe with silver runes", "rune-covered red plate", "spiked black plate", "a fur-lined leather", "studded black leather"):
            order = armory.understood(sentence)
            again = armory.understood(armory.named(order, "armor"))
            self.assertEqual((again.look.kind, again.look.extras, again.main, again.unused, order.unused), (order.look.kind, order.look.extras, order.main, (), ()), sentence)
        for sentence, glow in (("runed black plate", ""), ("runic black plate", ""), ("glowing runed black plate", "white"), ("black plate with blue runes", "blue")):  # the plate is black, not its runes
            order = armory.understood(sentence)
            self.assertEqual((order.look.extras, order.main, order.glow), ({"runes"}, "black", glow), sentence)
        self.assertEqual(armory.worn_in("an old knight in runed steel plate, with a sword")[1], "runed steel plate")

    def test_a_crown_is_an_emblem_only_where_the_words_say_so(self):
        self.assertIsNone(armory.worn_in("an old king in a crimson robe and a crown"))
        self.assertEqual(armory.worn_in("a king in spiked black plate and a golden crown")[1], "spiked black plate")
        for words in ("blue plate with a crown on the chest", "chainmail and a tabard with a golden crown"):
            self.assertEqual(armory.worn_in(f"a guard in {words}")[1], words)

    def test_what_somebody_holds_is_no_emblem(self):
        """A sword is a sign for the chest, too. So a knight "in spiked black plate with a sword" had an emblem that was about a sword, and got no armor of his own at all"""
        for more in ("a sword", "two swords", "a sword at his belt", "a sword on his back", "a hammer over his shoulder", "a sword and a shield", "blue eyes", "glowing red eyes"):
            for joint in (" with ", ", ", " and "):
                self.assertEqual(armory.worn_in(f"a knight in spiked black plate{joint}{more}")[1], "spiked black plate", more)
        for words in ("spiked black plate with a golden sword on the chest", "steel plate with a hammer on the left shoulder", "steel plate with the sign of Tyr on the chest", "steel plate with a tabard with a sword"):
            self.assertEqual((armory.claims("", words, {}), armory.understood(words).unused), (True, ()), words)
            self.assertEqual(armory.worn_in(f"a knight in {words}")[1], words)
        for words in ("an armor stand with a skull on the front", "a statue of a knight in spiked plate with a sword on the chest", "a table with a suit of plate armor", "a sword with a skull on the guard"):
            self.assertFalse(armory.claims("", words, {}), words)

    def test_a_file_name_is_no_word_of_the_game(self):
        self.assertEqual([armory.short(title) for title in ("Frostguard Plate", "Frostguard Boots", "Black Plate", "Thorn", "Robe")], ["frostgu plate", "frostgu boots", "Black Plate", "Thorn", "My Robe"])

    def test_what_somebody_wears(self):
        for sentence, clause, rest in (("a knight in spiked black plate with a red skull on the chest and a longsword", "spiked black plate with a red skull on the chest", "a knight and a longsword"),
                                       ("an old elf ranger with black hair in a robe-like green leather with leaf shoulders, next to the well", "a robe-like green leather with leaf shoulders", "an old elf ranger with black hair, next to the well"),
                                       ("a dwarf in spiked plate with a red beard", "spiked plate", "a dwarf with a red beard")):
            with self.subTest(sentence):
                words, what = armory.worn_in(sentence)
                self.assertEqual((what, " ".join(sentence.replace(words, " ").split()).replace(" ,", ",")), (clause, rest))
        for sentence in ("a guard in black armor with a red cloak", "a tiefling in black full plate with gold trim and a flaming axe", "a woman in a blue dress"):
            self.assertIsNone(armory.worn_in(sentence), sentence)


class Forms(unittest.TestCase):
    """What stands in the tables fits together, so that a new entry is all that a new form needs"""
    def test_tables(self):
        for name, kind in forms.KINDS.items():
            re.compile(kind.words)
            self.assertTrue({kind.main, kind.under, kind.second, kind.belt, kind.legs} <= forms.COVERS.keys(), name)
            self.assertTrue(all(form in forms.FORMS[part] for part, form in kind.forms.items()), name)
            self.assertIn(kind.shoulder, forms.SHOULDERS)
            self.assertIn(name, armory.SUITS)
        for part, some in forms.FORMS.items():
            for form, rows in some.items():
                self.assertEqual([row[0] for row in rows], sorted(row[0] for row in rows), (part, form))
        for words, shapes in forms.SIGNS.values():
            re.compile(words)
            self.assertTrue(shapes)

    def test_a_blur_is_worked_out_only_where_something_is(self):
        """For each rivet the whole page was blurred, a tenth of the time of a suit. It looks the same to the dot, also at the edges, where the page goes on at its other side"""
        chance = random.Random(7)
        for n in range(60):
            (w, h), dots = chance.choice(((256, 128), (100, 300), (64, 64))), chance.choice((0.4, 1.3, 2.7, 6.0, 11.5))
            mask, side = Image.new("L", (w, h)), min(w, math.ceil(dots * 3))
            for _ in range(chance.choice((0, 1, 1, 2))):
                x, y = chance.randrange(-5, w), chance.randrange(-5, h)
                ImageDraw.Draw(mask).ellipse((x, y, x + chance.randrange(1, 40), y + chance.randrange(1, 40)), fill=chance.randrange(40, 256))
            page = Image.new("L", (w + 2 * side, h))
            for x in (side - w, side + w, side):
                page.paste(mask, (x, 0))
            whole = page.filter(ImageFilter.GaussianBlur(dots)).crop((side, 0, side + w, h))
            self.assertEqual(relief.soft(mask, dots).tobytes(), whole.tobytes(), (n, w, h, dots))


try:
    modelbox.game()["pmh0.mdl"]
    GAME = True
except (KeyError, OSError, ValueError):
    GAME = False


@functools.cache
def plain(body, kind):
    """A suit of that kind and nothing more. Several tests look at the same ones"""
    return forms.suit(shells.Body(body), forms.Look(kind))


FEW = ["pmh0", "pfh0", "pmd2"]


def few_bodies():
    """For what isn't about the bodies: with these three of 24 it takes an eighth of the time"""
    return mock.patch.object(modelbox, "BODIES", FEW)


def world():
    """The small made-up game with these three bodies, for a kept result"""
    game = test_smallgame.world()
    return game._replace(instead=(*game.instead, (modelbox, "BODIES", FEW)))


@unittest.skipUnless(GAME, "needs the models of the installed game")
class Pieces(unittest.TestCase):
    def test_each_kind_on_both_bodies(self):
        for body in ("pmh0", "pfh0"):
            for kind in forms.KINDS:
                with self.subTest(f"{kind} {body}"):
                    suit = plain(body, kind)
                    self.assertEqual(set(suit), set(modelbox.BODY))
                    for part, (whole, shine) in suit.items():
                        self.assertTrue(whole.faces, part)
                        self.assertLessEqual(max(map(max, whole.faces)), len(whole.spots) - 1)
                        self.assertTrue(all(-0.001 <= v <= 1.001 for spot in whole.laid for v in spot), part)
                    self.assertLess(sum(len(whole.faces) for whole, _ in suit.values()), 6000)
                    if body == "pmh0":  # as large as the game's own, or somewhat larger. A part without anything is a dot
                        self.assertEqual(modelbook.unlike({part: whole for part, (whole, _) in suit.items() if max(b - a for a, b in zip(*glb.box([whole]))) > 0.05}), [])

    def test_glowing_runes_lie_on_the_surface_and_need_no_picture_of_their_own(self):
        suit = forms.suit(shells.Body("pmh0"), armory.understood("spiked plate with glowing green runes").look)
        lit = {part: shine for part, (_, shine) in suit.items() if shine}
        self.assertTrue({"chest", "forer", "shinl", "shor", "shol"} <= set(lit))
        for part, shine in lit.items():
            whole = suit[part][0]
            self.assertTrue(shine.material.picture is None and shine.material.tint[1] == 1 and shine.material.shines)
            (u, v), = {*shine.laid}  # one white dot of the picture that the part has anyway
            page = whole.material.picture
            self.assertGreater(page.getpixel((int(u * page.width), int((1 - v) * page.height)))[0], 250, part)
            low, high = ([f(p[k] for p in whole.spots) for k in range(3)] for f in (min, max))
            self.assertTrue(all(low[k] - 0.004 <= p[k] <= high[k] + 0.004 for p in shine.spots for k in range(3)), part)

    def test_each_form_in_the_table(self):
        body = shells.Body("pfh0")
        for part, some in forms.FORMS.items():
            for form in some:
                with self.subTest(f"{part} {form}"):
                    self.assertTrue(forms.suit(body, forms.Look("plate", forms={part: form}), (part,)))
        for style in forms.SHOULDERS:
            for sign in (None, *forms.SIGNS):
                look = forms.Look("plate", shoulder=(style, style), signs={"shor": (sign, "metal2", "head"), "chest": (sign, "cloth2")} if sign else {})
                forms.suit(body, look, ("sho",) if style != "round" else ("sho", "chest"))
                if style != "round":
                    break

    def test_helmets_are_closed(self):
        for form in forms.HELMS:
            for extras in ((), tuple(forms.HELM_EXTRAS)):
                whole, _ = shells.packed(forms.helmet(forms.Look("plate"), form, extras))
                self.assertFalse(modelbox.openings([whole.moved(modelbox.FACING, modelbox.FACING)]), form)

    def test_black_metal_shows_light_and_shadow(self):
        numbers = armory.numbers_of(armory.understood("spiked black plate"))
        page = modelbox.dyed(Image.linear_gradient("L").convert("RGBA"), Image.new("L", (256, 256), modelbox.DYES.index("metal1")), numbers)
        low, high = page.convert("L").getextrema()
        self.assertGreater(high - low, 60)

    def test_a_set_and_a_change_of_one_piece(self):
        bench = Bench()
        files, blueprints, said, things = bench.make(("", SET))
        self.assertEqual({one.piece for one in armory.those_of(bench.own, bench.opened)}, set(armory.WORN))
        self.assertIn("full Frostguard set", said)
        for one in things:  # the server sends them as JPEG, which has no clear parts
            if one.picture:
                one.picture.save(io.BytesIO(), "JPEG")
        self.assertEqual([one.title for one in things if one.picture], ["Frostguard Plate"])  # all of it is on one page, for only three pictures of a step are ever shown, and a set has nine things
        self.assertEqual([(one.line, one.title) for one in things if one.line >= 0], [(0, "Frostguard Plate")])
        self.assertEqual([one.title for one in things[-3:]], ["Frostguard Longsword", "Frostguard Shield", "Frostguard Cloak"])
        self.assertTrue(armory.claims("Frostguard Helmet", "a red plume", bench.own) and armory.claims("the Frostguard set", "black instead", bench.own))
        self.assertFalse(armory.claims("Frostguard Longsword", "a red gem", bench.own))
        self.assertEqual(sum(name.endswith(".mdl") and "_chest" in name for name in files), len(modelbox.BODIES))
        before = dict(bench.own)
        later, _, said, _ = bench.make(("Frostguard Helmet", "a red plume"))
        self.assertEqual([name for name in bench.own if before.get(name) != bench.own[name]], ["frostg_helmet.uti"])
        old, new = (bench.opened(some["frostg_helmet.uti"]) for some in (before, bench.own))
        self.assertEqual({k for k in old if old[k] != new[k]} - {"Comment"} - {k for k in old if k.endswith("Color")}, set())
        self.assertIn("plume", said)
        bench.make(("Frostguard", "black instead"))
        self.assertEqual({one.said[-1] for one in armory.those_of(bench.own, bench.opened)}, {"black instead"})
        self.assertEqual(armory.group_in("a knight in the full Frostguard set", armory.those_of(bench.own, bench.opened)), (" in the full Frostguard set", "Frostguard"))

    def test_somebody_puts_a_set_on(self):
        """It takes the place of the usual clothes and weapons, but not of a weapon that was named"""
        shelf.load()
        giver, bench = next(one for one in shelf.GIVERS if one.heard.__name__ == "heard" and inspect.unwrap(one.heard).__globals__.get("armory") is armory), Bench()
        for name, piece in (("ice_plate", "nw_aarcl007"), ("ice_sword", "nw_wswls001"), ("ice_shield", "nw_ashlw001")):
            fields = bench.opened(modelbox.original_blueprint(f"{piece}.uti"))
            fields["LocalizedName"] = gff.CExoLocString(0xFFFFFFFF, {modelbox.GenderedLanguage.from_id(0): f"Ice {name[4:]}"})
            fields["Comment"] = gff.CExoString(f"{armory.MARK}armor | Ice | ice plate" if name == "ice_plate" else "")
            bench.own[f"{name}.uti"] = packed(fields)
        with mock.patch.object(shelf.bench, "own_files", lambda: bench.own, create=True):
            for line, wears, on in (("a knight in the full Ice set", ["Full Plate", "Longsword", "Large Shield", "Torch"], ["ice_plate", "ice_sword", "ice_shield"]),
                                    ("a knight in the full Ice set with a greataxe", ["Full Plate", "Greataxe"], ["ice_plate", "Greataxe"]),
                                    ("a knight in the full Ice set", ["Full Plate", "ice_shield"], ["ice_plate", "ice_shield", "ice_sword"])):
                rest, gift = giver.heard(line, ())
                self.assertNotIn("Ice", rest)
                self.assertEqual(sorted(giver.before(people.Person("k", "K", "b", {}, wears, 1, [], []), gift, None, bench)[0].wears), sorted(on))

    def test_magic_stays_when_the_look_changes(self):
        self.enterContext(few_bodies())
        bench = Bench()
        bench.make(("Thorn", "spiked black plate"))
        fields = bench.opened(bench.own["thorn.uti"])
        fields["Cost"] = gff.Dword(777)
        bench.own["thorn.uti"] = packed(fields)
        bench.pictures = False
        with mock.patch.object(armory, "shown", side_effect=AssertionError("nobody sees it")):  # a wish is shown as a whole
            bench.make(("Thorn", "no spikes"))
        self.assertEqual(bench.opened(bench.own["thorn.uti"])["Cost"], 777)

    def test_a_change_of_colors_only_changes_numbers(self):
        self.enterContext(few_bodies())
        bench = Bench()
        bench.make(("Thorn", "black plate with gold trim, red cloth, brown straps"))
        before = bench.opened(bench.own["thorn.uti"])
        before["Leather1Color"] = gff.Byte(77)  # as the user does it in the toolset
        bench.own["thorn.uti"] = packed(before)
        files, _, said, _ = bench.make(("Thorn", "swap the trim to silver"))
        after = bench.opened(bench.own["thorn.uti"])
        self.assertEqual((files, {k for k in after if after[k] != before[k]}), ({}, {"Metal2Color", "Comment"}))
        self.assertIn("only its colors, metal 2 silver", said)

    def test_every_layer_is_the_wearers(self):
        """Nothing is painted into the armor: each kind has its main color and its trim, and both sides of a suit are dyed"""
        seen = {}
        for kind in forms.KINDS:
            seen[kind] = set()
            for part, (whole, _) in plain("pmh0", kind).items():
                layers = dyelayers.on_model(whole)
                self.assertTrue(layers.keys() <= {*modelbox.DYES[2:8], "skin"}, (kind, part, layers))
                seen[kind] |= {layer for layer, much in layers.items() if much > 0.03}
            main = armory.hard_of(kind)
            self.assertTrue({main, main[:-1] + "2"} <= seen[kind], (kind, seen[kind]))
        self.assertTrue({"metal1", "metal2", "cloth1", "cloth2", "leather1", "leather2"} <= seen["plate"], seen["plate"])

    def test_each_field_that_was_named_shows(self):
        body = shells.Body("pmh0")
        for sentence in ("a knight's plate with a red cloth tabard, brown leather straps and gold trim, leather 2 black", "plate with a white surcoat and a blue sash", "chainmail with a green skirt and black boots", "black plate with cloth 2 blue"):
            order, seen = armory.understood(sentence), {}
            suit = forms.suit(body, order.look)
            for whole, _ in suit.values():
                for layer, much in dyelayers.on_model(whole).items():
                    seen[layer] = seen.get(layer, 0) + much
            for field in order.dyes:
                self.assertGreater(seen.get(field.replace(" ", "").lower(), 0) / sum(seen.values()), 0.02, (sentence, field, seen))

    def test_each_part_has_the_dyed_picture_of_its_own_name(self):
        """The toolset shows any other as silver: that was so for the left arm and leg"""
        files, _, _, _ = Bench().make(("One", "spiked black plate"))
        for name, data in files.items():
            if name.endswith(".mdl"):
                used = {word.decode().lower() for word in re.findall(rb"bitmap (\w+)", data)}
                mine = f"p{name[1]}h0_{name[5:-4]}"
                self.assertEqual({one for one in used if f"{one}.plt" in files}, {mine}, name)

    def test_two_in_one_step_have_numbers_of_their_own(self):
        self.enterContext(few_bodies())
        bench = Bench()
        bench.make(("One", "spiked black plate"), ("Two", "spiked red plate"))
        one, two = (bench.opened(bench.own[f"{name}.uti"]) for name in ("one", "two"))
        self.assertNotEqual(one["ArmorPart_Torso"], two["ArmorPart_Torso"])


@unittest.skipUnless(GAME, "needs the models of the installed game")
class Tools(unittest.TestCase):
    """make_person as the server has it, with every library on the shelf. The module is a plan"""
    def test_two_people_in_one_call_each_get_their_own_suit(self):
        self.enterContext(few_bodies())
        plan, hak = plans.Plan({}, ()), {}
        plan.needs_area = lambda: None  # there is one somewhere
        with mock.patch.object(aurora_mcp, "jobs", lambda: plan), mock.patch.object(aurora_mcp, "own_files", lambda: dict(plan.drv.check.files())), mock.patch.object(aurora_mcp, "module_haks", list), \
                mock.patch.object(aurora_mcp, "shown", lambda text: [text]), mock.patch.object(aurora_mcp, "brought_in", lambda _, files, blueprints=None: hak.update(files) or plan.drv.check.kept.update(blueprints or {}) or "In."):
            aurora_mcp.make_person("Ann: a human guard in spiked black plate with a red skull on the chest\nBob: a human guard in spiked black plate with a white lion on the chest", hak="no_such_hak")
        files, worn = plan.drv.check.files(), []
        for name in ("ann", "bob"):
            things = load_gff(files[f"{name}.utc"])[0]["Equip_ItemList"]
            worn.append(load_gff(files[f"{next(str(one['EquippedRes']) for one in things if one.struct_id == 2)}.uti"])[0])
        self.assertEqual(*(str(one["LocalizedName"]) for one in worn))  # the same title
        self.assertRegex(str(worn[0]["Comment"]), "skull")
        self.assertRegex(str(worn[1]["Comment"]), "lion")
        self.assertNotEqual(int(worn[0]["ArmorPart_Torso"]), int(worn[1]["ArmorPart_Torso"]))


class OnPaper(unittest.TestCase):
    """As an agent calls it, in a small made-up game, so also where no game is"""
    def test_two_of_one_wish_stay_two_and_a_change_leaves_nothing_behind(self):
        """Before the yes nothing is in the hak yet: each change of a suit took a new number, and the 478 files of the one before stayed there for good"""
        self.enterContext(few_bodies())
        calls = [("new_area", dict(name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")),
                 *(("make_thing", dict(what=what, name=name)) for name, what in (("Thorn", "spiked black plate"), ("Wave", "a blue robe with silver runes"), ("Thorn", "no spikes, a red skull on the chest"), ("Wave", "shorter, with gold runes")))]
        (at_once, _), (hak, files) = (test_rehearsal.after(calls, first, test_smallgame.world()) for first in (False, True))
        self.assertEqual(sorted(hak), sorted(at_once))
        self.assertEqual([name for name, data in hak.items() if data != at_once[name]], [])
        thorn, wave = (load_gff(files[name])[0] for name in sorted(files) if name.endswith(".uti"))
        self.assertEqual({name for name in hak if re.match("pmh0_(?:chest|robe)", name) and name.endswith(".mdl")},
                         {f"pmh0_chest{int(one['ArmorPart_Torso']):03}.mdl" for one in (thorn, wave)} | {f"pmh0_robe{int(wave['ArmorPart_Robe']):03}.mdl"})
        self.assertNotEqual(thorn["ArmorPart_Torso"], wave["ArmorPart_Torso"])

    def test_a_king_wears_the_robes_that_were_made_for_him(self):
        """They are called "Robe", and so was their file. That word means the robe of a conjurer, and he wore that one"""
        self.enterContext(few_bodies())
        with paper.opened(test_smallgame.world()) as module:
            module.call("new_area", name="Hall", tileset="tkeep", width=2, height=2)
            module.call("make_person", who="Odo: an old king in royal robes")
            files = module.files()
        worn, = (str(one["EquippedRes"]) for one in load_gff(files["odo.utc"])[0]["Equip_ItemList"] if one.struct_id == 2)
        self.assertEqual((worn, str(load_gff(files["my_robe.uti"])[0]["LocalizedName"].entries.popitem()[1])), ("my_robe", "Robe"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    unittest.main()
