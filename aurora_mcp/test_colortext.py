"""Text in color: how it is written, what stands in the files then, and how it is told again. Without a game and without a toolset."""
import io
import re
import unittest
from pathlib import Path
from unittest import mock

import test_harness  # noqa: F401  first: it keeps the tests away from the user's own files
from nwn import gff
from nwn.types import Gender, GenderedLanguage, Language

import aurora_mcp
import colortext
import footprint
import gfftree
import module_check
import naming
import palette
import paper
import test_smallgame

ENGLISH = GenderedLanguage(Language.ENGLISH, Gender.MALE)


class Words(unittest.TestCase):
    def test_the_games_signs_stand_for_color_in_words(self):
        for said, there in (("<red>Beware!</red> Go.", "<c\xfeHH>Beware!</c> Go."), ("<#f80>a</>", "<c\xfe\u02c6 >a</c>"), ("<#FF8800>a</#ff8800>", "<c\xfe\u02c6 >a</c>"), ("<color=\"red\">a</color>", "<c\xfeHH>a</c>"),
                            ("<rgb(254, 72, 72)>a</rgb>", "<c\xfeHH>a</c>"), ("<red>never closed", "<c\xfeHH>never closed</c>"), ("<red></red>none", "none"), ("<cyan>sea</cyan>", "<ch\xe8\xfe>sea</c>"),
                            ("<red>a<blue>b</blue>c</red>", "<c\xfeHH>a</c><cp\xa4\xfe>b</c><c\xfeHH>c</c>")):  # one color in another
            with self.subTest(said):
                self.assertEqual(colortext.written(said), there)
                self.assertEqual(colortext.plain(said), colortext.plain(there))

    def test_what_is_no_color_stays_to_the_letter(self):
        """<FirstName> is the player's name in a talk, <CUSTOM100> a text that a script puts there, and others have made colors before us"""
        for text in ("Welcome, <FirstName>. <CUSTOM100>", "5 < 6 and 7 > 6", "<c\xfe  >old</c>", "<c\x81\x01>>odd</c>", "<rgb(300,0,0)>", "<StartAction>[Bow]</Start>", "a </c> b", "", "<reddish>"):
            self.assertEqual(colortext.written(text), text)
        self.assertEqual(colortext.written("<c\x81\x01>>odd</c> <red>x</red>"), "<c\x81\x01>>odd</c> <c\xfeHH>x</c>")

    def test_each_number_is_a_letter_that_goes_through_everywhere(self):
        """The same letters as a player's own tool for it gives, https://colortoken.nwn1.net, but for thirteen that get lost on the way or end the text: those are one step beside"""
        letters = bytes(colortext.LETTERS).decode("cp1252")  # each is one that Python and Windows know
        self.assertFalse(set(letters) & set('"\\<>\t\r\n\0'))
        self.assertEqual({n for n in range(32, 256) if colortext.NEAREST[n] != n}, colortext.LOST | {255})
        self.assertEqual(max(abs(colortext.NEAREST[n] - n) for n in range(32, 256)), 1)
        self.assertTrue(all(min(color) >= 32 for color in colortext.KNOWN.values()))

    def test_it_is_told_in_words_again(self):
        """Nobody can read three letters. What we wouldn't write like that stays, so a text that is read and written again is the same"""
        for there, told in (("<c\xfeHH>a</c>", "<red>a</red>"), ("<c\xa0\xb4\xc8>a</c>", "<c\xa0\xb4\xc8>a</c>"), ("<c\xa1\xb4\xc8>a</c>", "<#a1b4c8>a</#a1b4c8>"), ("<c\x01\x02\x03>a</c><c\xfeHH>b</c>", "<c\x01\x02\x03>a</c><red>b</red>")):
            self.assertEqual(colortext.read(there), told)
            self.assertEqual(colortext.written(told), there)
        signs = [colortext.sign(color) for color in (*colortext.NAMED.values(), *colortext.STYLES.values())]
        self.assertEqual(len(signs), len({*signs}))  # so <emote> is told as <emote>, and not as a color that looks alike
        self.assertEqual([colortext.read(colortext.written(f"<{name}>a</{name}>")) for name in colortext.STYLES], [f"<{name}>a</{name}>" for name in colortext.STYLES])

    def test_the_page_gets_each_piece_with_its_color(self):
        self.assertEqual(colortext.shown({"text": ["<c\xfe  >a</c> b", "<emote>*bows*</emote>", "5 < 6", 7, None]}), {"text": ["<#fe2020>a</> b", "<#d4bcfe>*bows*</>", "5 < 6", 7, None]})
        self.assertEqual(colortext.pieces("<StartAction>[Bow]</Start> now"), [("[Bow]", (64, 224, 64)), (" now", None)])
        self.assertEqual(colortext.plain(colortext.shown("<c\xfe  >a</c> b")), "a b")

    def test_in_a_script_only_texts_are_in_color(self):
        code = 'void main()\n{\n    // "<red>not here</red>"\n    if (a<red && red>b) Say("<red>Beware!</red> \\"<blue>x</blue>\\"");  /* <red> */\n}\n'
        self.assertEqual(colortext.in_script(code), 'void main()\n{\n    // "<red>not here</red>"\n    if (a<red && red>b) Say("<c\xfeHH>Beware!</c> \\"<cp\xa4\xfe>x</c>\\"");  /* <red> */\n}\n')
        self.assertEqual(colortext.script_file('x = "<red>a</red>";'), b'x = "<c\xfeHH>a</c>";')
        self.assertIn("<c\xfeHH>a</c>", footprint.on_script('x = "<red>a</red>";'))


    def test_half_a_sign_is_made_whole_or_goes(self):
        """Modules of others have them: cut off where a field was full, or typed with a letter that got lost"""
        gold = "<c\xf0\xc4\x58>"
        for text, whole in ((f"{gold}Hilda", f"{gold}Hilda</c>"), (f"{gold}a{gold}b</c>", f"{gold}a{gold}b</c></c>"), ("<c\xf0\xc4\x58Hilda</c>, a smith", f"{gold}Hilda</c>, a smith"), ("<c\xf0\xc4>Hilda</c>, a smith", "Hilda, a smith"),
                            ("<c>Hilda</c>", "Hilda"), ("Hilda <c\xf0", "Hilda "), ("Hilda <c", "Hilda "), (f"<c\xf0>{gold}Hilda</c></c>", f"{gold}Hilda</c>")):
            with self.subTest(text):
                self.assertEqual((colortext.healed(text), colortext.healed(whole)), (whole, whole))
        for text in ("", "a < c", f"{gold}Hilda</c>", "Hilda</c>", "<class>", "<coughs loudly>", "<cough>", f"<coughs> {gold}Hilda</c>", "<c> is a letter", "<CUSTOM100>"):
            with self.subTest(text):
                self.assertEqual(colortext.healed(text), text)


class Marks(unittest.TestCase):
    def test_on_its_way_through_the_tools_a_color_is_no_word(self):
        """"<gold>Hilda</gold>, a smith" had her in golden clothes"""
        given = {"who": "<gold>Hilda</gold>, a smith who says \"Mind the <c\xfe\x81 >fire</c>, <FirstName>\"", "steps": [{"what": "a <red>b</red>"}], "size": 4, "area": None, "plain": "5 < 6 </c>"}
        got = colortext.within(given)
        self.assertEqual(re.sub(r"[^\w ,\"<>]", "", got["who"]), "Hilda, a smith who says \"Mind the fire, <FirstName>\"")
        self.assertEqual((got["size"], got["area"], got["plain"]), (4, None, given["plain"]))
        self.assertEqual(colortext.written(got["who"]), "<c\xf0\xc4X>Hilda</c>, a smith who says \"Mind the <c\xfe\x81 >fire</c>, <FirstName>\"")
        self.assertEqual(colortext.read(got["steps"][0]["what"]), "a <red>b</red>")
        self.assertEqual((colortext.plain(got["who"][:12]), colortext.shown(got["steps"])), ("Hilda, a ", [{"what": "a <#fe4848>b</>"}]))

    def test_a_name_is_read_without_its_color_and_written_with_it(self):
        """"<gold>Hilda</gold>, a dwarven smith" was called Dwarf Smith and became a man, for no name begins like that"""
        self.addCleanup(colortext.called.clear)
        given, names = colortext.named(colortext.within({"who": "<gold>Hilda Ironbrow</gold>, a smith in a <red>red</red> apron who says \"<Red>Fire</Red>!\"", "name": "The <gold>Gilded</gold> Hall",
                                                        "lines": [{"text": "<gold>The King</gold> is dead"}]}))
        self.assertEqual(names, ["Hilda Ironbrow", "The Gilded Hall"])
        self.assertEqual(given["name"], "The Gilded Hall")
        self.assertTrue(given["who"].startswith("Hilda Ironbrow, a smith in a "))
        self.assertIn('"<c\xfeHH>Fire</c>!"', colortext.written(given["who"]))
        self.assertEqual(colortext.written(given["lines"][0]["text"]), "<c\xf0\xc4X>The King</c> is dead")
        text = lambda words: gff.CExoLocString(0xFFFFFFFF, {ENGLISH: words})
        data = module_check.packed(gff.Struct(0xFFFFFFFF, FirstName=text("Hilda"), LastName=text("Ironbrow"), Tag=gff.CExoString("HILDA"), Area=gff.Struct(1, Name=text("The Gilded Hall"),
                                              Tag=gff.CExoString("The<c\xf0\xc4X>Gilded</c>Hall<red>x</red>"))), b"UTC ")
        for part in (b"<c\xf0\xc4X>Hilda</c>", b"<c\xf0\xc4X>Ironbrow</c>", b"The <c\xf0\xc4X>Gilded</c> Hall", b"TheGildedHallx"):
            self.assertIn(part, data)
        self.assertEqual(colortext.shown({"title": "The Gilded Hall"}), {"title": "The <#f0c458>Gilded</> Hall"})
        self.assertEqual(colortext.named(colortext.within({"name": "<plain>The Gilded Hall</plain>", "who": "<plain>Hilda</plain>"})), ({"name": "The Gilded Hall", "who": "Hilda"}, []))
        self.assertEqual(colortext.shown({"title": "The Gilded Hall"}), {"title": "The Gilded Hall"})

    def test_the_guide_names_every_color_and_every_style(self):
        text = aurora_mcp.guide("colors")
        for name in (*colortext.NAMED, *colortext.STYLES):
            self.assertRegex(text, rf"\b{name}\b")
        self.assertNotIn("{color_", text)
        self.assertIn("colors (text in color", aurora_mcp.guide("start"))

    def test_every_color_comes_out_of_its_marks_as_it_went_in(self):
        for color in ((0, 0, 0), (255, 255, 255), (1, 2, 3), (240, 15, 16), (15, 240, 129)):
            for theirs in (False, True):
                self.assertEqual(colortext.of_mark(colortext.marked(color, theirs)), (color, theirs))


class Files(unittest.TestCase):
    def test_every_file_that_is_written_has_the_games_signs(self):
        fields = gff.Struct(0xFFFFFFFF, FirstName=gff.CExoLocString(0xFFFFFFFF, {ENGLISH: "<gold>Hilda</gold>"}), Tag=gff.CExoString("HILDA"),
                            Lines=gff.List([gff.Struct(0, Text=gff.CExoString("<emote>*waves*</emote> <FirstName>"))]))
        data = module_check.packed(fields, b"UTC ")
        self.assertIn(b"<c\xf0\xc4X>Hilda</c>", data)
        self.assertIn(b"<c\xd4\xbc\xfe>*waves*</c> <FirstName>", data)
        self.assertEqual(gfftree.read(data)[0]["FirstName"].entries[ENGLISH], "<c\xf0\xc4X>Hilda</c>")

    def test_a_module_with_letters_that_python_does_not_know_is_read(self):
        """Somebody's sword had the letter 129 in its color, and the whole module couldn't be opened"""
        out = io.BytesIO()
        gff.write(out, gff.Struct(0xFFFFFFFF, Tag=gff.CExoString("<c\x81\x8d\x9d>Oath</c>")), b"UTI ")
        self.assertIn(b"<c\x81\x8d\x9d>Oath</c>", out.getvalue())
        fields, kind = gfftree.read(out.getvalue())
        self.assertEqual(fields["Tag"], "<c\x81\x8d\x9d>Oath</c>")
        self.assertEqual(module_check.packed(fields, kind), out.getvalue())
        self.assertEqual(bytes(range(256)).decode(colortext.WHOLE).encode(colortext.WHOLE), bytes(range(256)))

    def test_what_is_made_again_keeps_the_color_of_its_name(self):
        self.addCleanup(colortext.called.clear)
        text = lambda words: gff.CExoLocString(0xFFFFFFFF, {ENGLISH: words})
        named = lambda words: gff.Struct(0xFFFFFFFF, LocalizedName=text(words))
        old = named("Blue <c\xf0\xc4X>Oath</c>")
        again, other, bare = named("Blue Oath"), named("Red Oath"), named("Blue Oath")
        self.assertEqual([colortext.kept(again, old), colortext.kept(other, old)], [True, False])
        self.assertEqual((again["LocalizedName"].entries[ENGLISH], other["LocalizedName"].entries[ENGLISH]), ("Blue <c\xf0\xc4X>Oath</c>", "Red Oath"))
        colortext.named({"name": "<plain>Blue Oath</plain>"})  # said on purpose: without any color
        self.assertFalse(colortext.kept(bare, old))
        self.assertEqual(bare["LocalizedName"].entries[ENGLISH], "Blue Oath")

    def test_names_are_read_from_a_file_without_their_color(self):
        """"The <gold>Gilded</gold> Oak" was made, and then: no area is called 'The Gilded Oak'"""
        engine = Path(__file__).parent
        reads = re.compile(r"""next\(iter\([^()]*(?:\([^()]*\)[^()]*)*\[["'](?:Name|LocName|LocalizedName|FirstName|LastName)["']\]\.entries""")
        past = [f"{path.name}: {hit[0]}" for path in (*engine.glob("*.py"), *engine.glob("libraries/*/*.py")) if not path.name.startswith("test_") for hit in reads.finditer(path.read_text("utf-8"))]
        self.assertEqual(past, [], "colortext.title(field) reads a name as people say it")

    def test_no_other_way_leads_into_a_file(self):
        """One place writes all files of this kind. Whoever writes one past it has the words in the game instead of the color"""
        engine = Path(__file__).parent
        past = [path.name for path in (*engine.glob("*.py"), *engine.glob("libraries/*/*.py")) if not path.name.startswith("test_") and path.name != "gfftree.py" and re.search(r"\bgff\.write\(", path.read_text("utf-8"))]
        self.assertEqual(past, [])


class Names(unittest.TestCase):
    def test_a_name_in_color_makes_the_same_file_name(self):
        self.assertEqual(naming.code_of("<gold>Blue Oath</gold>"), naming.code_of("Blue Oath"))

    def test_answers_tell_colors_in_words(self):
        self.assertEqual(aurora_mcp.color_in_words(["Made '<c\xfeHH>Oath</c>'", 7]), ["Made '<red>Oath</red>'", 7])
        self.assertEqual(aurora_mcp.color_in_words(f"it says {colortext.within('Mind the <red>forge</red>.')!r}"), "it says 'Mind the <red>forge</red>.'")


    def test_the_fields_of_a_file_are_shown_with_their_letters(self):
        """Each letter beyond plain English came as a number, so a color was no color any more and Jörg was J\\u00f6rg"""
        ring = module_check.packed(gff.Struct(0xFFFFFFFF, LocalizedName=gff.CExoLocString(0xFFFFFFFF, {GenderedLanguage(Language.ENGLISH, Gender.MALE): colortext.written("<magic>Jörg's ring</magic>")})), b"UTI ")
        check = module_check.ModuleCheck.__new__(module_check.ModuleCheck)
        with mock.patch.object(module_check.ModuleCheck, "files", lambda self: {"ring.uti": ring}):
            self.assertIn("<magic>Jörg's ring</magic>", aurora_mcp.color_in_words(check.inspect("ring.uti")))


class OnPaper(unittest.TestCase):
    def test_a_name_in_two_languages_is_the_english_one(self):
        """The area was listed as "{'4': 'Demo: Burg', '0': 'Demo: Castle'}", and its people went by their German names"""
        both = gff.CExoLocString(0xFFFFFFFF, {GenderedLanguage(Language.GERMAN, Gender.MALE): "Burg", GenderedLanguage(Language.ENGLISH, Gender.MALE): "Castle"})
        only = gff.CExoLocString(0xFFFFFFFF, {GenderedLanguage(Language.GERMAN, Gender.MALE): "Burg", GenderedLanguage(Language.FRENCH, Gender.MALE): "Fort"})
        self.assertEqual([(colortext.title(one), palette.spoken(one)) for one in (both, only)], [("Castle", "Castle"), ("Burg", "Burg")])
        with paper.opened(test_smallgame.world()) as m:
            m.call("new_area", name="Hall", tileset="tkeep", width=4, height=4, rooms="an empty hall")
            file = next(name for name in m.files() if name.endswith(".are"))
            root = module_check.load_gff(m.files()[file])[0]
            root["Name"] = both
            aurora_mcp.now().take({file: module_check.packed(root, b"ARE ")})
            self.assertEqual(list(aurora_mcp.area_names().values()), ["Castle"])
            self.assertEqual(aurora_mcp.jobs().shown(file[:-4]), "Castle")
            self.assertEqual(aurora_mcp.area_file("the castle"), file[:-4])
            self.assertIn("Tiles with", str(m.call("review_area", area="Castle")))

    def test_a_hall_and_its_smith_are_found_by_their_names_without_color(self):
        self.addCleanup(colortext.called.clear)
        with paper.opened(test_smallgame.world(), looks_first=True) as m:
            m.call("new_area", name="The <gold>Gilded</gold> Oak", tileset="tkeep", width=4, height=4, rooms="an empty hall")
            m.yes()
            colortext.called.clear()  # another day
            m.call("make_person", who="<gold>Hilda Ironbrow</gold>, a dwarven smith", area="The Gilded Oak")
            told = m.call("write_conversation", name="hilda_talk", speaker="Hilda Ironbrow", lines=[{"text": "<emote>*nods*</emote> Mind the <red>forge</red>."}])
            self.assertNotIn("BUT NOT AS WANTED", str(told))  # it said so of each colored line, for the words are not the signs
            talk = m.on_page()[-1]  # what somebody is going to say is read before the yes: nothing else shows it
            self.assertEqual((talk["title"], talk["state"]), ("What <#f0c458>Hilda Ironbrow</> says", "preview"))
            self.assertEqual([part["text"] for part in talk["read"] if part.get("text")], ["Who says it", "<#d4bcfe>*nods*</> Mind the <#fe4848>forge</>."])
            m.yes()
            colortext.called.clear()
            told = m.call("set_properties", what="The Gilded Oak > Hilda Ironbrow", values={"Description": "Her hammer is <fire>still glowing</fire>."})
            self.assertRegex(str(told), "<fire>still glowing</fire>")
            m.yes()
            files = m.files()
            self.assertIn(b"The <c\xf0\xc4X>Gilded</c> Oak", next(data for name, data in files.items() if name.endswith(".are") and b"Oak" in data))
            git = next(data for name, data in files.items() if name.endswith(".git") and b"Ironbrow" in data)
            for part in (b"<c\xf0\xc4X>Hilda Ironbrow</c>", b"hilda_talk", b"Her hammer is <c\xfe\x888>still glowing</c>."):
                self.assertIn(part, git)
            self.assertIn(b"<c\xd4\xbc\xfe>*nods*</c> Mind the <c\xfeHH>forge</c>.", files["hilda_talk.dlg"])


if __name__ == "__main__":
    unittest.main()
