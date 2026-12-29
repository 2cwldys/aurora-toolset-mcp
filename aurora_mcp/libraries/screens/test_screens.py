"""Tests of the game's own windows: how they are found by their names, drawn, given another look, and brought back. In a small game that the tests make up, with windows of its own"""
import io
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

from nwn import gff  # noqa: E402
from nwn.types import FileMagic  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import flatview  # noqa: E402
import gamewindows  # noqa: E402
import hakbox  # noqa: E402
import newlook  # noqa: E402
import paper  # noqa: E402
import reskin  # noqa: E402
import shelving  # noqa: E402
import test_modelpack  # noqa: E402
import test_smallgame  # noqa: E402
from gamepictures import dds, read_picture  # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402
from module_check import packed  # noqa: E402
from palette import game_text  # noqa: E402

GOLD, BLACK, BLUE, RED = (214, 168, 60), (10, 10, 12), (40, 90, 230), (200, 30, 30)
SAID = {9001: "Close", 9002: "Weight", 9003: "Wrong password"}


def framed(wide, high, *more):
    """Black in a golden frame, as the game's windows are. more: (box, color)"""
    page = Image.new("RGB", (wide, high), BLACK)
    ImageDraw.Draw(page).rectangle((0, 0, wide - 1, high - 1), outline=GOLD, width=4)
    for box, color in more:
        ImageDraw.Draw(page).rectangle(box, fill=color)
    return page


def flat(name, picture, wide, high, *more, moves=""):
    """A flat model of this size, its left lower corner at 0"""
    spots = [(0, 0), (wide, 0), (wide, high), (0, high)]
    rows = f"  bitmap {picture}\n  verts 4\n" + "".join(f"    {x} {y} 0\n" for x, y in spots) + "  tverts 4\n    0 0 0\n    1 0 0\n    1 1 0\n    0 1 0\n  faces 2\n    0 1 2 1 0 1 2 1\n    0 2 3 1 0 2 3 1\n"
    return test_modelpack.text(name, test_modelpack.node("animmesh" if moves else "trimesh", "face", name, rows) + "".join(more), moves=moves)


def part(model, x=0.0, y=0.0, said=0, color=(1, 1, 1), children=(), label=None):
    """A row of a .gui"""
    fields = {"Obj_Tag": gff.CExoString(model or "words"), "Obj_ResRef": gff.ResRef(model), "Obj_X": gff.Float(x), "Obj_Y": gff.Float(y), "Obj_Z": gff.Float(0.1)}
    if said:
        colors = {f"AurString_Color{axis}": gff.Float(one) for axis, one in zip("RGBA", (*color, 1))}
        fields["Obj_Caption"] = gff.Struct(0, Obj_StrRef=gff.Dword(said), AurString_AlignH=gff.Float(0.5), AurString_AlignV=gff.Float(0.5), **colors)
    if label:
        fields |= {f"Obj_Label_{key}": gff.Float(one) for key, one in zip(("X", "Y", "Z", "Width", "Height"), label)}
    return gff.Struct(0, **fields, Obj_ChildList=gff.List([*children]))


def window(*given, **more):
    return packed(gff.Struct(0xFFFFFFFF, **part(*given, **more)), FileMagic(b"GUI "))


def little():
    """{file: bytes}: an inventory with a hole in it and what lies in the hole, a shop with the same button, and a main menu"""
    half = "newanim up ctl_close\n  length 0\n  transtime 0\nnode dummy ctl_close\n  parent NULL\nendnode\nnode animmesh face\n  parent ctl_close\n  animtverts 4\n    0 0.5 0\n    1 0.5 0\n    1 1 0\n    0 1 0\nendnode\ndoneanim up ctl_close\n"
    marks = test_modelpack.node("dummy", "text0", "ctl_close", "  position 0.1 0.35 0\n"), test_modelpack.node("dummy", "text1", "ctl_close", "  position 0.9 0.05 0\n")
    button = framed(64, 64, ((0, 0, 63, 31), BLACK), ((0, 32, 63, 63), RED))  # above it is at rest, below it is pressed: v = 0.5 to 1 is the upper half
    ImageDraw.Draw(button).rectangle((0, 0, 63, 31), outline=GOLD, width=3)
    close = part("ctl_close", 1.0, 0.1, said=9001)
    return {
        "inv_panel.gui": window("pnl_low", children=[part("pnl_top", 0, 2.6), close, part("", said=9002, label=(0.1, 0.9, 0, 1.5, 0.3))]),
        "inv_equip.gui": window("pnl_worn"), "ingame_store.gui": window("pnl_low", children=[close, part("", said=9003, color=(0.9, 0.15, 0.15), label=(0.1, 0.9, 0, 1.5, 0.3))]),
        "pre_main.gui": window("pnl_top", children=[close]),
        "pnl_low.mdl": flat("pnl_low", "pnl_low", 3, 1), "pnl_top.mdl": flat("pnl_top", "pnl_top", 3, 0.4), "pnl_worn.mdl": flat("pnl_worn", "pnl_worn", 3, 1.6), "ctl_close.mdl": flat("ctl_close", "ctl_close", 1, 0.4, *marks, moves=half),
        "pnl_low.tga": test_smallgame.as_file(framed(96, 64)), "pnl_top.tga": test_smallgame.as_file(framed(96, 48, ((40, 20, 50, 30), BLUE))), "pnl_worn.tga": test_smallgame.as_file(framed(96, 64)),
        "ctl_close.tga": test_smallgame.as_file(button), "ctl_close.dds": dds(button),
        "gui_pre_bknd3.tga": test_smallgame.as_file(Image.new("RGB", (96, 54), (60, 40, 20))), "gui_mp_default.tga": test_smallgame.as_file(framed(32, 32))}


def world():
    """A small game whose windows can be seen, too"""
    small = test_smallgame.world().with_files(little())
    return small._replace(texts=small.texts | SAID)


def like(color, other, most=40):
    return all(abs(a - b) <= most for a, b in zip(color[:3], other[:3]))


class Words(unittest.TestCase):
    """What a look means"""
    def test_each_part_gets_its_color(self):
        look, unknown = reskin.heard("black marble with gold edges, green light and pale blue letters")
        self.assertEqual((look.metal, unknown), (tuple(bytes.fromhex(reskin.METALS["gold"])), []))
        self.assertTrue(look.light[1] > max(look.light[0], look.light[2]) and look.letters[2] > look.letters[0] and max(look.ground) < 60, look)
        self.assertEqual(reskin.heard("silver frame")[0], reskin.Look(metal=tuple(bytes.fromhex(reskin.METALS["silver"]))))
        self.assertEqual(reskin.heard("gold text on dark blue")[0].metal, None)  # it is the letters that are golden

    def test_what_says_nothing_is_named(self):
        self.assertEqual(reskin.heard("marzipan with gold edges")[1], ["marzipan"])
        self.assertEqual(reskin.heard("marzipan"), (reskin.Look(), ["marzipan"]))

    def test_a_color_belongs_to_the_part_that_was_just_named(self):
        """"Text in gold" made the ground golden, and nobody was told"""
        metal = lambda name: tuple(bytes.fromhex(reskin.METALS[name]))
        for words, wanted in (("text in gold", {"letters": metal("gold")}), ("edges in silver", {"metal": metal("silver")}), ("edges with silver", {"metal": metal("silver")}),
                              ("letters and edges in silver", {"letters": metal("silver"), "metal": metal("silver")}), ("silver edges and letters", {"letters": metal("silver"), "metal": metal("silver")}),
                              ("a black window with silver", {"ground": "black", "metal": metal("silver")}), ("silver and black", {"ground": "black", "metal": metal("silver")}),
                              ("silver edges and letters on black", {"ground": "black", "metal": metal("silver"), "letters": metal("silver")}), ("mithril ground with steel edges", {"ground": metal("mithril"), "metal": metal("steel")}),
                              ("black & silver edges", {"ground": "black", "metal": metal("silver")}), ("black/silver edges", {"ground": "black", "metal": metal("silver")}),
                              ("light green ground", {"ground": "light green"}), ("light blue edges, green light", {"metal": "light blue", "light": "green"}), ("light in green", {"light": "green"}),
                              ("ground: black; letters: silver", {"ground": "black", "letters": metal("silver")})):
            with self.subTest(words):
                wanted = {part: reskin.color_of(one) if isinstance(one, str) else one for part, one in wanted.items()}
                self.assertEqual(reskin.heard(words), (reskin.Look(**wanted), []))

    def test_what_shall_not_be_there_is_no_color(self):
        """Black marble without gold was a ground of black and gold, mixed"""
        for words, lost in (("black without gold", "without gold"), ("black, no gold", "no gold"), ("black with silver edges but not gold", "not gold")):
            look, unknown = reskin.heard(words)
            self.assertEqual((look.ground, unknown), (reskin.color_of("black"), [lost]), words)

    def test_of_two_colors_for_one_part_it_says_which_one_counts(self):
        for words, part, counts, other in (("gold letters and silver letters", "letters", "silver letters", "gold letters"), ("black, red, gold edges", "ground", "red", "black")):
            look, unknown, said = reskin.read(words)
            self.assertEqual((getattr(look, part), unknown), (reskin.color_of(counts, reskin.METALS), []))
            self.assertEqual(said, [f"Two colors for the {part}: {counts} counts, and not {other}."])
        self.assertEqual(reskin.read("gold edges, gold edges")[2], [])

    def test_it_says_what_white_and_black_become(self):
        """White marble came out dark gray and black letters light gray, and only the guide knew why"""
        self.assertRegex(" ".join(reskin.read("white with gold edges")[2]), "The ground stays dark")
        self.assertRegex(" ".join(reskin.read("black letters")[2]), "The letters are brighter than black")
        self.assertEqual(reskin.read("black with silver edges and pale gold letters")[2], [])

    def test_letters_can_be_read_on_every_ground(self):
        bright = lambda color: 0.3 * color[0] + 0.59 * color[1] + 0.11 * color[2]
        for words in ("black letters", "dark red letters", "midnight blue text", "white letters"):
            self.assertGreaterEqual(bright(reskin.heard(words)[0].letters), reskin.READABLE - 2, words)
        for color in ((255, 255, 255), (250, 20, 20), (90, 200, 240), (12, 12, 12)):
            self.assertLessEqual(bright(reskin.dark(color)), reskin.LIGHTEST + 1, color)

    def test_a_picture_is_changed_by_its_colors_and_keeps_its_shape(self):
        page = framed(64, 64, ((20, 20, 30, 30), BLUE), ((40, 40, 50, 50), RED)).convert("RGBA")
        page.putpixel((60, 60), (*GOLD, 90))
        new = reskin.dressed(page, reskin.Look(metal=(196, 204, 214), ground=(20, 40, 20), light=(60, 200, 60)))
        self.assertTrue(abs(new.getpixel((1, 30))[0] - new.getpixel((1, 30))[2]) < 40, new.getpixel((1, 30)))  # gold is silver now
        self.assertTrue(new.getpixel((25, 25))[1] > new.getpixel((25, 25))[2], new.getpixel((25, 25)))
        self.assertTrue(like(new.getpixel((45, 45)), RED), new.getpixel((45, 45)))  # what means something stays
        self.assertGreater(new.getpixel((10, 10))[1], new.getpixel((10, 10))[0])
        self.assertEqual(new.getpixel((60, 60))[3], 90)

    def test_the_game_has_a_name_for_each_window(self):
        for words, title in (("shop", "the shop"), ("The Backpack", "the inventory"), ("hotbar", "the quick bar"), ("inv_panel", "the inventory"), ("cursors", "the pointers"), ("the title screen", "the main menu")):
            self.assertEqual([one.title for one in gamewindows.found(words)], [title], words)
        self.assertEqual([one.title for one in gamewindows.found("the journal and the map")], ["the journal", "the map"])
        self.assertEqual(len(gamewindows.windows()), len({one.title for one in gamewindows.windows()}))
        self.assertRaisesRegex(ValueError, "no window 'teapot'. It has: the inventory", gamewindows.found, "teapot")
        titles = [name for one in gamewindows.windows() for name in (one.title, *one.words)]
        self.assertEqual(len(titles), len({*titles}))


class Drawn(unittest.TestCase):
    def setUp(self):
        self.module = self.enterContext(paper.opened(world(), looks_first=False))

    def test_a_window_is_drawn_from_the_files_of_the_game(self):
        shop = flatview.drawn("ingame_store")
        self.assertTrue(abs(shop.width - 300) < 3 and abs(shop.height - 100) < 3, shop.size)
        self.assertTrue(like(shop.getpixel((1, 50)), GOLD) and like(shop.getpixel((40, 15)), BLACK), (shop.getpixel((1, 50)), shop.getpixel((40, 15))))
        self.assertFalse(any(like(shop.getpixel((x, y)), RED, 30) and x > 100 for x in range(100, 200, 4) for y in range(52, 88, 4)))  # the button is seen as it is while nobody presses it
        self.assertEqual(game_text(9001), "Close")
        letters = sum(like(shop.getpixel((x, y)), (255, 255, 255), 60) for x in range(110, 190) for y in range(55, 86))
        self.assertGreater(letters, 20)

    def test_what_one_wears_lies_in_the_gap_of_the_inventory(self):
        both, = [gamewindows.view(one) for one in gamewindows.found("inventory")]
        self.assertTrue(abs(both.height - 300) < 4, both.size)  # and not one below the other
        self.assertEqual({both.getpixel((x, y))[3] for x in (20, 150, 280) for y in range(4, 296, 8)}, {255})

    def test_another_look_is_seen_before_anything_is_written(self):
        plan = newlook.planned("the shop", "silver edges and green letters")
        (title, picture), = newlook.shown_of(plan)
        self.assertEqual((title, len(plan.files)), ("the shop", 5))  # two pictures, one of them with both endings, the window itself and the note
        edge = picture.getpixel((1, 50))
        self.assertLess(max(edge[:3]) - min(edge[:3]), 50)
        green = sum(p[1] > 110 and p[1] > p[0] + 25 for p in (picture.getpixel((x, y)) for x in range(110, 190) for y in range(55, 86)))
        self.assertGreater(green, 20)
        self.assertIn("the inventory", " ".join(plan.said))  # the same button is there, too


class Given(unittest.TestCase):
    """The whole way, as an agent calls it"""
    def begun(self, first=False):
        self.enterContext(mock.patch.dict(os.environ))
        return self.enterContext(paper.opened(world(), looks_first=first))

    def said(self, module, *what, **values):
        return "\n".join(one for one in module.call("game_screens", **dict(zip(("what", "look"), what)), **values) if isinstance(one, str))

    def hak(self, module, name="my_things"):
        return hakbox.contents(module.home / "hak" / f"{name}.hak")

    def test_a_look_comes_into_a_hak_and_goes_again(self):
        module = self.begun()
        said = self.said(module, "the shop", "silver edges and pale gold letters")
        self.assertIn("the shop: silver edges and pale gold letters.", said)
        held = self.hak(module)
        self.assertEqual({*held} & {*little()}, {"ctl_close.tga", "ctl_close.dds", "pnl_low.tga", "ingame_store.gui"})
        self.assertEqual(newlook.noted("my_things"), {"the shop": "silver edges and pale gold letters"})
        words = [part["Obj_Caption"] for part, *_ in flatview.rows(gff.read(io.BytesIO(held["ingame_store.gui"]))[0]) if "Obj_Caption" in part]
        self.assertEqual([round(float(one["AurString_ColorR"]), 2) for one in words][1:], [0.9])  # the warning stays red
        self.assertLess(float(words[0]["AurString_ColorB"]), 0.8)
        self.assertIn("): 2 pictures, silver edges and pale gold letters\n", self.said(module))
        self.assertIn("the game's own look again", self.said(module, "the shop", "the game's own"))
        self.assertEqual({*self.hak(module)} & {*little()}, set())
        self.assertRaisesRegex(ToolError, "nothing to take back", self.said, module, "all windows", "the game's own")

    def test_a_window_that_keeps_its_look_keeps_its_pictures(self):
        module = self.begun()
        self.said(module, "the shop, the inventory", "silver edges and red letters")
        self.said(module, "the shop", "the game's own")
        self.assertEqual({*self.hak(module)} & {*little()}, {"ctl_close.tga", "ctl_close.dds", "pnl_low.tga", "pnl_top.tga", "pnl_worn.tga", "inv_panel.gui", "inv_equip.gui"})
        self.assertEqual([*newlook.noted("my_things")], ["the inventory"])

    def test_a_second_look_does_not_lie_on_top_of_the_first(self):
        module = self.begun()
        self.said(module, "the shop", "copper edges, red ground")
        self.said(module, "the shop", "silver edges")
        once = newlook.both("pnl_low", reskin.dressed(framed(96, 64), reskin.heard("silver edges")[0]))["pnl_low.tga"]
        self.assertEqual(read_picture(self.hak(module)["pnl_low.tga"], ".tga").convert("RGB").tobytes(), read_picture(once, ".tga").convert("RGB").tobytes())

    def test_what_comes_before_a_module_goes_into_no_hak(self):
        module = self.begun()
        there = module.home / "castle.png"
        Image.new("RGB", (192, 108), (20, 60, 200)).save(there)
        said = self.said(module, "the main menu", picture=str(there))
        self.assertIn("folder override", said)
        self.assertFalse((module.home / "hak" / "my_things.hak").exists())
        self.assertFalse(any((module.home / "override").glob("*")) if (module.home / "override").exists() else False)
        new, = Path(newlook.bench.data / "windows").rglob("gui_pre_bknd3.tga")
        self.assertEqual(read_picture(new.read_bytes(), ".tga").size, (96, 54))
        self.assertRaisesRegex(ToolError, "takes the place of one", self.said, module, "the shop", picture=str(there))

    def test_a_picture_of_ones_own_in_place_of_one_of_the_game(self):
        module = self.begun()
        there = module.home / "door.png"
        Image.new("RGB", (64, 64), (20, 60, 200)).save(there)
        self.said(module, "ctl_close", picture=str(there))
        self.assertTrue(like(read_picture(self.hak(module)["ctl_close.tga"], ".tga").getpixel((30, 30)), (20, 60, 200)))
        self.assertIn("ctl_close: 64x64, in the inventory, the shop, the main menu", self.said(module, "ctl_close"))

    def test_nothing_is_done_for_words_that_say_nothing(self):
        module = self.begun()
        self.assertRaisesRegex(ToolError, "Nothing of 'marzipan' is a look", self.said, module, "the shop", "marzipan")
        self.assertRaisesRegex(ToolError, "no window 'teapot'", self.said, module, "teapot", "gold edges")
        self.assertIn("Not used: marzipan", self.said(module, "the shop", "marzipan, gold edges"))

    def test_it_is_shown_first(self):
        module = self.begun(first=True)
        said = self.said(module, "all windows", "black ground with silver edges and gold letters")
        self.assertFalse((module.home / "hak" / "my_things.hak").exists())
        self.assertTrue(module.scenes[0].startswith("game_screens") and "SHOWN ONLY" in said and "game screens all windows" in said, (module.scenes, said))
        self.said(module, "the shop", "the game's own")  # what is only shown so far can be taken back as well
        module.call("make_it", user_said="yes")
        self.assertEqual(newlook.noted("my_things"), {"the inventory": "black ground with silver edges and gold letters"})
        self.assertTrue("pnl_low.tga" in self.hak(module) and "ingame_store.gui" not in self.hak(module))

    def test_what_changes_only_when_it_is_named(self):
        module = self.begun()
        self.said(module, "all windows", "silver edges")
        self.assertFalse({"gui_mp_default.tga", "gui_pre_bknd3.tga", "pre_main.gui"} & {*self.hak(module)})
        self.said(module, "the pointers", "silver edges")
        self.assertIn("gui_mp_default.tga", self.hak(module))

    def test_nothing_is_missing(self):
        self.assertEqual(shelving.check("screens"), [])


if __name__ == "__main__":
    unittest.main()
