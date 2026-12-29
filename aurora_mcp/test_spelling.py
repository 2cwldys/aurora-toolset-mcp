"""Whether what players read is spelled right, with the words of a game that is made up here"""
import functools
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn import gff
from nwn.types import GenderedLanguage

import spelling
import test_smallgame
from module_check import load_gff

COMMON = ("house the a of and in is it to he she who here stands old new tavern guard guards sword temple captain receive separate merchant innkeeper hammer iron door behind for from lies long king castle "
          "weapon weapons shield treasure friend people bring brings believe their there where with without house north south gate key locks hall wind").split()
LONG = " ".join(f"{a}{b}{c}ombra" for a in "bdfgklmnprstvz" for b in "aeiou" for c in ("lt", "rk", "nd", "sp", "mm", "rr", "xt", "ph", "gl", "br", "st", "ck", "dw", "pl", "zz", "vr", "th", "sch", "gn", "kr", "fl", "pr", "tz", "ns", "lf", "rg", "bb", "dd", "nk", "wh"))
WORDS = " ".join([*COMMON * 90, LONG])  # what stands in for the talk file of the game: enough words, and the usual ones often


def pretend():
    """{language: its Words}, in place of known()"""
    return {0: english}


@functools.cache
def english():
    return spelling.Words(WORDS)


class Spelling(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.object(spelling, "known", pretend))
        self.enterContext(mock.patch.object(spelling, "allowed", lambda: frozenset(self.right)))
        self.right = set()

    def right_for(self, text):
        return {word: right for word, right, _ in spelling.doubted(text, english())}

    def test_a_slip_is_known_by_the_word_it_is_nearest_to(self):
        self.assertGreater(len(english().many), spelling.LEAST)
        self.assertEqual(self.right_for("The gaurd brings a swrod to the tavren, and the inkeeper hides the tresure."), {"gaurd": "guard", "swrod": "sword", "tavren": "tavern", "inkeeper": "innkeeper", "tresure": "treasure"})
        self.assertEqual(self.right_for("GAURD! Gaurd!"), {"GAURD": "GUARD", "Gaurd": "Guard"})
        self.assertEqual(self.right_for("I recieve alot, and he dont."), {"recieve": "receive", "alot": "a lot", "dont": "don't"})  # too far for its letters, or in the game's texts, too

    def test_what_is_only_rare_is_left_alone(self):
        for text in ("Berta, Aldric, Grom and Tharn stand at the gate", "ironhouse, guardhouse", "the castles, unlocks, tavern's, weaponless, guarding", "He's comin' and fallin', 'tis so", "<FirstName> <gaurd>", "lamb moth fable", "colour"):
            self.assertEqual(self.right_for(text), {}, text)
        self.assertEqual((self.right_for("Ohle and Dloor"), self.right_for("the ohuse")), ({}, {"ohuse": "house"}))  # the first letter of a name is right

    def module(self):
        said = lambda text, tongue=0: gff.CExoLocString(gff.Dword(0xFFFFFFFF), {GenderedLanguage.from_id(tongue): text})
        root = lambda kind, **fields: spelling.packed(gff.Struct(0xFFFFFFFF, **fields), kind)
        return {"guard.utc": root(b"UTC ", FirstName=said("Gaurd"), LastName=said("of the Tavren"), Tag=gff.CExoString("GAURD"), Comment=gff.CExoString("a gaurd"), Description=said("The gaurd of the old tavren is here.")),
                "wache.utc": root(b"UTC ", FirstName=said("Die Wache hinter dem Tor schaut nach Norden", 4)),
                "gaurd.nss": b"// the gaurd\nvoid main() {}\n",
                "names.utp": root(b"UTP ", LocName=said("Swrod"), Description=said("Tresures, Tresures, Tresures, Tresures. " * 2 + "Hlal, Hlal, Hlal, Hlal."))}

    def test_a_module_is_looked_through_where_players_read(self):
        files = self.module()
        report = spelling.of_module(files)
        self.assertEqual([(row["key"], row["what"], row["wrong"], row["right"], row["times"]) for row in report.rows], [
            ("blueprint:guard.utc", "name", "Gaurd", "Guard", 1), ("blueprint:guard.utc", "last name", "Tavren", "Tavern", 1), ("blueprint:guard.utc", "description", "gaurd", "guard", 1),
            ("blueprint:guard.utc", "description", "tavren", "tavern", 1), ("blueprint:names.utp", "name", "Swrod", "Sword", 1)])  # neither tags nor comments nor scripts, and what is written so often is meant
        self.assertEqual(report.said, ["What stands there as German is in none of the languages that the game has here, and wasn't looked at"])
        self.assertIn("Gaurd -> Guard? | guard.utc, name | Gaurd\n", spelling.told(files))
        self.assertIn('set_properties("spelling", {"Gaurd": "Guard"})', spelling.told(files))
        self.right = {"gaurd", "tavren"}
        self.assertEqual([row["wrong"] for row in spelling.of_module(files).rows], ["Swrod"])
        shown = spelling.for_people(files)
        self.assertEqual((shown["many"], shown["found"][0]["words"]), (1, "Swrod, in the name: Swrod"))
        with mock.patch.object(spelling, "known", dict):
            self.assertIn("aren't here", spelling.for_people(files)["trouble"])
            self.assertEqual(spelling.of_module(files).rows, [])

    def test_it_is_put_right_only_where_players_read_it(self):
        files = self.module()
        trees, many = spelling.put_right(files, {"Gaurd": "Guard", "gaurd": "guard"})
        self.assertEqual((sorted(trees), dict(many)), (["guard.utc"], {"Gaurd": 1, "gaurd": 1}))
        one = load_gff(trees["guard.utc"])[0]
        self.assertEqual((*one["FirstName"].entries.values(), one["Tag"], one["Comment"], *one["Description"].entries.values()), ("Guard", "GAURD", "a gaurd", "The guard of the old tavren is here."))

    def test_what_was_put_right_is_not_put_right_again(self):
        """One word after the other was looked for in what the one before had left, so both became the last one"""
        out, many = spelling.put_right(self.module(), {"tavren": "tavern", "tavern": "inn", "old": "tavern"})
        text = str(spelling.load_gff(out["guard.utc"])[0]["Description"])
        self.assertIn("of the tavern tavern is here", text)
        self.assertEqual(dict(many), {"old": 1, "tavren": 1})

    def test_only_a_word_is_the_right_one(self):
        """false was written into the texts as "False", an empty text left two spaces, and whoever only wanted a capital was told that the word is right"""
        self.assertEqual(spelling.meant({"tavern": "Tavern", "Zvim": True, "Grom": "Grom", "treu": "true", "rigth": "right", "alot": " a lot "}),
                         (["Zvim", "Grom"], {"tavern": "Tavern", "treu": "true", "rigth": "right", "alot": "a lot"}))
        for other in (False, "", "  ", 3, 0.5, "true", "False", "yes", "...", "12"):
            with self.subTest(other), self.assertRaisesRegex(ValueError, "'tavren': .* is no word to put there. .* Nothing was changed"):
                spelling.meant({"gaurd": "guard", "tavren": other})

    def test_the_settings_of_one_thing_say_it_beside_their_texts(self):
        field = lambda label, now, **more: {"label": label, "kind": "text", "now": now, **more}
        sheet = {"tabs": [{"name": "Basic", "fields": [field("Name", "The Tavren", colors=True), field("Tag", "TAVREN"), field("Description", "Der alte Gaurd", colors=True, tongue="German"), field("Hit Points", 5)]}]}
        self.assertEqual(spelling.beside(sheet), {"Name": [("Tavren", "Tavern")]})

    def test_the_words_of_the_game_are_read_from_its_talk_file(self):
        with mock.patch.object(spelling, "WORD", spelling.WORD):
            folder = Path(self.enterContext(__import__("tempfile").TemporaryDirectory()))
            for name, tongue, text in (("en", 0, WORDS), ("de", 2, "die Wache und das Tor " * 50)):
                (folder / "lang" / name / "data").mkdir(parents=True)
                (folder / "lang" / name / "data" / "dialog.tlk").write_bytes(b"TLK V3.0" + spelling.struct.pack("<3I", tongue, 1, 60) + bytes(40) + text.encode("cp1252"))
            mock.patch.stopall()
            with mock.patch.object(spelling.palette, "talk_table", lambda: folder / "lang" / "en" / "data" / "dialog.tlk"):
                there = KNOWN()
                self.assertEqual(sorted(there), [0, 2])
                self.assertEqual((there[0]().right_for("gaurd"), there[2]().many["wache"]), ("guard", 50))


KNOWN = spelling.known


class Tools(unittest.TestCase):
    def test_an_agent_hears_of_it_and_puts_it_right(self):
        import aurora_mcp
        import paper
        small = self.enterContext(paper.opened(test_smallgame.world(), looks_first=False))
        self.enterContext(mock.patch.object(spelling, "known", pretend))
        small.call("edit_blueprint", name="keg", kind="placeable", copy_of="plc_chest1", values={"Name": "The Tavren Chest", "Description": "A gaurd stands behind the tavern."})
        said = small.call("inspect_module", name="spelling")[0]
        self.assertRegex(said, r"(?m)^Tavren -> Tavern\? \| keg\.utp, name \| The Tavren Chest$")
        self.assertRegex(said, r"(?m)^gaurd -> guard\? \| keg\.utp, description")
        said = small.call("set_properties", what="spelling", values={"Tavren": "Tavern", "gaurd": True})[0]
        self.assertIn("'Tavren' is 'Tavern' now in 1 place", said)
        self.assertIn("gaurd: right from now on", said)
        self.assertEqual(spelling.allowed(), {"gaurd"})
        self.assertIn("No word that players read looks misspelled", small.call("inspect_module", name="spelling")[0])
        with self.assertRaisesRegex(Exception, "'Tavren' stands in nothing that players read"):
            small.call("set_properties", what="spelling", values={"Tavren": "Tavern"})
        self.assertEqual(json.loads(aurora_mcp.its_faults("spelling"))["many"], 0)
        before = small.files()
        with self.assertRaisesRegex(Exception, "'tavern': False is no word to put there"):
            small.call("set_properties", what="spelling", values={"stands": True, "tavern": False})
        self.assertEqual((small.files(), spelling.allowed()), (before, {"gaurd"}))
        self.assertIn("'tavern' is 'Tavern' now in 1 place", small.call("set_properties", what="spelling", values={"tavern": "Tavern"})[0])


if __name__ == "__main__":
    unittest.main()
