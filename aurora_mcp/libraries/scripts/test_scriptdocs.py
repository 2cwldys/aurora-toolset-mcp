"""Tests of the script reference (scriptdocs.py), with made-up function texts: GitHub has no game."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import test_harness as base  # noqa: E402,F401  first: it keeps the tests away from the user's own files

import allowed
import aurora_mcp
import compiler
import entries
import reference
import scriptdocs
import tilebook
import terrain
from skills import Memory

SPEC = """// made up for the tests
#define ENGINE_NUM_STRUCTURES   2
#define ENGINE_STRUCTURE_0      effect
#define ENGINE_STRUCTURE_1      location

int    TRUE                     = 1;
int    FALSE                    = 0;

// Kinds of objects
int    OBJECT_TYPE_CREATURE     = 1;
int    OBJECT_TYPE_DOOR         = 8; // a door
int    OBJECT_TYPE_PLACEABLE    = 64;

int    HOLD_TYPE_INSTANT        = 0;
int    HOLD_TYPE_LASTING        = 2;

int    CRITERIA_CLASS           = 2;
int    CRITERIA_ALIVE           = 4;
int    CLASS_KIND_BARD          = 1;
int    CLASS_KIND_DRUID         = 3;

float  PI                       = 3.141592;
string sLanguage = "nwscript";

// Sit in oChair.
// * Not every creature can sit.
// void main() { ActionSit(GetNearestSeat()); }
void ActionSit(object oChair);

// Get the seat nearest to oTarget.
object GetNearestSeat(object oTarget=OBJECT_SELF, int nNth=1);

// Open oDoor.
void ActionOpenDoor(object oDoor);

// Make an object of a kind at lWhere.
// - nObjectType: OBJECT_TYPE_*
// - sTemplate: its blueprint
object CreateObject(int nObjectType, string sTemplate, location lWhere, int bShown=FALSE);

// Lay an effect on oTarget.
// - nHoldType: HOLD_TYPE_*
void ApplyEffectToObject(int nHoldType, effect eEffect, object oTarget, float fSeconds=0.0f);

// Get one creature by criteria.
// - nCriteria: CRITERIA_*
// - nValue:
//   -> CLASS_KIND_* if nCriteria was CRITERIA_CLASS
//   -> TRUE or FALSE if nCriteria was CRITERIA_ALIVE
object GetCreatureBy(int nCriteria, int nValue);

// The creature's class (CLASS_KIND_*) at nPosition.
int GetClassAt(int nPosition);

// Get where oObject stands.
location GetLocation(object oObject);

// Set where oObject stands.
void SetLocation(object oObject, location lWhere, vector vTurn=[0.0,0.0,0.0]);

// Do a thing later.
void DelayCommand(float fSeconds, action aWhat);

// Get the tag.
string GetTag(object oObject);
"""


class Index(unittest.TestCase):
    library = scriptdocs.Library(SPEC.replace("\n", "\r\n"))

    def test_everything_is_read_as_written(self):
        lib = self.library
        self.assertEqual(lib.structures, ["effect", "location"])
        self.assertEqual(lib.functions["CreateObject"].signature, "object CreateObject(int nObjectType, string sTemplate, location lWhere, int bShown=FALSE)")
        self.assertIn("vector vTurn=[0.0,0.0,0.0])", lib.functions["SetLocation"].signature)
        self.assertIn("action aWhat", lib.functions["DelayCommand"].signature)
        self.assertEqual(lib.functions["ActionSit"].summary, "Sit in oChair.")
        self.assertNotIn("made up", " ".join(lib.functions["ActionSit"].doc))
        self.assertEqual((lib.constants["OBJECT_TYPE_DOOR"].note, lib.constants["OBJECT_TYPE_CREATURE"].note), ("a door", "Kinds of objects"))
        self.assertEqual(lib.constants["HOLD_TYPE_INSTANT"].note, "")  # the comment above the group before is not its own
        self.assertEqual((lib.constants["PI"].value, lib.constants["sLanguage"].value), ("3.141592", '"nwscript"'))

    def test_constants_that_fit_a_parameter(self):
        lib = self.library
        self.assertEqual(lib.fitting(lib.functions["CreateObject"]), {"nObjectType": ["OBJECT_TYPE_"]})
        self.assertEqual(lib.fitting(lib.functions["GetCreatureBy"]), {"nCriteria": ["CRITERIA_"], "nValue": ["CLASS_KIND_"]})
        self.assertEqual(lib.fitting(lib.functions["GetClassAt"]), {})
        self.assertIn("nObjectType takes OBJECT_TYPE_* (3): OBJECT_TYPE_CREATURE=1", lib.answer("CreateObject"))
        self.assertIn("Taken by: CreateObject(nObjectType)", lib.answer("OBJECT_TYPE_DOOR"))

    def test_one_name_gives_all_about_it(self):
        told = self.library.answer("ActionSit")
        self.assertTrue(told.startswith("void ActionSit(object oChair)\n  Sit in oChair."), told)
        self.assertNotIn("void main", told)
        self.assertEqual(told, self.library.answer(" ActionSit(); "))
        self.assertEqual(told, self.library.answer("void ActionSit(object oChair);"))
        self.assertIn("case sensitive, it is ActionSit", self.library.answer("actionsit"))
        self.assertIn("Related: SetLocation", self.library.answer("GetLocation"))
        self.assertIn("location: an engine type. 1 functions return it, 2 take it.", self.library.answer("location"))

    def test_found_by_plain_words_parts_and_families(self):
        for words, best in {"make a creature sit": "ActionSit", "open a door": "ActionOpenDoor", "how do I spawn something": "CreateObject",
                            "wait before doing it": "DelayCommand"}.items():
            self.assertEqual(self.library.search(words)[0].name, best, words)
            self.assertIn(best, self.library.answer(words).split("\n")[1], words)
        self.assertIn("1 functions and 1 constants contain Door", self.library.answer("Door"))
        self.assertEqual(self.library.answer("OBJECT_TYPE_*").split("\n")[0], "3 constants begin with OBJECT_TYPE_:")
        self.assertIn("No function or constant fits", self.library.answer("zebra crossing"))

    def test_a_wrong_name_gets_the_right_ones(self):
        self.assertIn("There is no ActionSitt. Nearest:\nvoid ActionSit(object oChair)", self.library.answer("ActionSitt"))
        self.assertIn("Nearest: OBJECT_TYPE_DOOR.\nOBJECT_TYPE_* (3): OBJECT_TYPE_CREATURE=1, OBJECT_TYPE_DOOR=8", self.library.answer("OBJECT_TYPE_DOR"))
        self.assertEqual(self.library.nearest("CreateObjekt")[0], "CreateObject")

    def test_what_was_noted_earlier_is_told_with_it(self):
        with mock.patch.object(scriptdocs, "load", lambda haks=(): self.library):
            told = scriptdocs.ask("ActionSit", notes="- the door sticks\n- ActionSit needs a useable chair\n- ActionSitting is another word")
        self.assertIn("Noted earlier:\n- ActionSit needs a useable chair", told)
        self.assertNotIn("another word", told)

    def test_a_window_gets_all_of_them_as_a_list(self):
        with mock.patch.object(scriptdocs, "load", lambda haks=(): self.library):
            rows = {name: (call, does) for names in compiler.NAMES for name, call, does in names(())}
        self.assertEqual(len(rows), len(self.library.functions) + len(self.library.constants))
        self.assertEqual((rows["ActionSit"][0], rows["ActionSit"][1].startswith("Sit in oChair. * Not every creature can sit.")), ("void ActionSit(object oChair)", True))
        self.assertEqual(rows["OBJECT_TYPE_DOOR"], ("int OBJECT_TYPE_DOOR = 8", "a door"))


class Compiling(unittest.TestCase):
    def explain(self, message, body):
        code = "void Mine(int n) {}\nvoid main()\n{\n" + body + "\n}\n"
        with mock.patch.object(scriptdocs, "load", lambda haks=(): Index.library):
            return compiler.explain(f"one.nss(4): ERROR: {message}", "one", code)

    def test_the_right_signature_is_shown(self):
        told = self.explain("DECLARATION DOES NOT MATCH PARAMETERS", '    ActionOpenDoor("door");')
        self.assertIn("It is: void ActionOpenDoor(object oDoor)", told)
        told = self.explain("DECLARATION DOES NOT MATCH PARAMETERS", '    ApplyEffectToObject(\n        1,\n        "x");')
        self.assertIn("It is: void ApplyEffectToObject(int nHoldType", told)

    def test_an_unknown_name_gets_the_right_one_whatever_the_compiler_calls_it(self):
        told = self.explain("PARSING VARIABLE LIST", "    object o = GetNearestSeet();")
        self.assertIn("no engine function GetNearestSeet. Nearest: object GetNearestSeat(", told)
        told = self.explain("VARIABLE DEFINED WITHOUT TYPE", "    int n = OBJECT_TYPE_CREATUR;")
        self.assertIn("no constant OBJECT_TYPE_CREATUR. Nearest: OBJECT_TYPE_CREATURE=1", told)
        told = self.explain("UNDEFINED IDENTIFIER (actionsit)", "    actionsit(OBJECT_SELF);")
        self.assertIn("ActionSit", told)
        self.assertIn("neither an engine function nor in this script", self.explain("UNDEFINED IDENTIFIER (Zog)", "    Zog();"))

    def test_nothing_is_said_about_what_is_right_or_the_scripts_own(self):
        for body in ('    Mine(1); ActionSit(OBJECT_SELF);', '    ActionOpenDoor(GetNearestSeat()); // Zog() OBJECT_TYPE_CREATUR', '    DelayCommand(1.0, Mine("GetNearestSeet() OBJECT_TYPE_CREATUR"));'):
            told = self.explain("NO SEMICOLON AFTER EXPRESSION", body)
            for word in ("Nearest:", "It is:", "neither"):
                self.assertNotIn(word, told, body)
        with mock.patch.object(scriptdocs, "load", mock.Mock(side_effect=ValueError("no game"))):
            self.assertEqual(scriptdocs.hint("void main() { Zog(); }", 1, "ERROR"), [])


class Tool(unittest.TestCase):
    def test_look_up_answers_both_ways(self):
        with tempfile.TemporaryDirectory() as folder:
            game = Path(folder) / "NWNEEGameData" / "nwscript" / "game"
            game.mkdir(parents=True)
            (game / "nw_seat.nss").write_bytes(b"void main()\r\n{\r\n    ActionSit(oSeat);\r\n}")
            with mock.patch.object(reference, "HOME", Path(folder)), mock.patch.object(scriptdocs, "load", lambda haks=(): Index.library), \
                    mock.patch.object(aurora_mcp, "DATA", Path(folder) / "data"), mock.patch.object(aurora_mcp, "session", None):
                Memory(Path(folder) / "data").add_note("ActionSit: the chair must be useable")  # as save_note does
                told = aurora_mcp.look_up("ActionSit", "functions")
                self.assertIn("void ActionSit(object oChair)", told)
                self.assertIn("the chair must be useable", told)
                self.assertEqual(aurora_mcp.look_up("ActionSit", "game").split("\n"), ["void ActionSit(object oChair)", "nw_seat:3  ActionSit(oSeat);"])
                with mock.patch.object(entries, "books", []), mock.patch.object(tilebook, "shipped", lambda: None):  # with the game's own scripts at hand another library answers a sentence, see gamescripts
                    self.assertIn("As a function:\nFunctions for 'open a door'", aurora_mcp.look_up("open a door", "game"))
                self.assertIn("Kept", aurora_mcp.save_note("script chairs: a seat must be useable"))
                self.assertIn("a seat must be useable", aurora_mcp.look_up("chairs", "functions"))
            missing = mock.Mock(side_effect=ValueError("nwscript.nss wasn't found"))
            with mock.patch.object(reference, "HOME", Path(folder)), mock.patch.object(scriptdocs, "load", missing):
                self.assertEqual(aurora_mcp.look_up("actionsit", "game"), "nw_seat:3  ActionSit(oSeat);")  # the search stands without the function file
                with self.assertRaisesRegex(aurora_mcp.ToolError, "wasn't found"):
                    aurora_mcp.look_up("ActionSit", "functions")


class Pages(unittest.TestCase):
    """The map of pages to read online (guides/web.md), which is shipped."""

    def test_every_row_has_its_five_cells_and_one_link(self):
        rows = [line for line in scriptdocs.MAP.read_text("utf-8").splitlines() if line.startswith("| ") and "https://" in line]
        self.assertGreater(len(rows), 15)
        links = []
        for row in rows:
            cells = [cell.strip() for cell in row.split("|")[1:-1]]
            self.assertEqual(len(cells), 5, row)
            self.assertRegex(cells[2], r"^https://\S+$")
            self.assertIn(cells[4], ("read", "title", "link only"), row)
            links.append(cells[2])
        self.assertEqual(len(links), len(set(links)))

    def test_words_lead_to_the_page(self):
        self.assertIn("Conversation+Editor", scriptdocs.reading("conversation editor condition")[0])
        self.assertIn("Resource+Limits", scriptdocs.reading("hak size limit")[0])
        self.assertEqual(scriptdocs.reading("how to"), [])
        self.assertEqual(scriptdocs.reading("zebra crossing"), [])
        with mock.patch.object(scriptdocs, "load", lambda haks=(): Index.library), mock.patch.object(entries, "books", []):
            told = scriptdocs.ask("animations of a door")
        self.assertIn("ask the user first): https://nwn.wiki/display/NWN1/Animations", told)


class Page(unittest.TestCase):
    def test_a_page_for_people_is_one_file_without_the_internet(self):
        risky = SPEC + '\n// </script><img src=x onerror=alert(1)>\nvoid Odd();\n'
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(allowed, "WORKSPACE", Path(folder) / "workspace"), \
                mock.patch.object(terrain, "found_file", lambda name, haks=(): (risky.encode(), "the base game")):
            told = scriptdocs.ask("html")
            path = Path(folder) / "workspace" / scriptdocs.PAGE_NAME
            self.assertIn(str(path), told)
            page = path.read_text("utf-8")
        self.assertNotRegex(page, r"(src|href)=[\"']?https?:")
        self.assertNotIn("<img", page)
        rows = json.loads(re.search(r'id="data">(.*?)</script>', page, re.S)[1])
        self.assertIn(["ActionSit", "void ActionSit(object oChair)", "Sit in oChair.\n* Not every creature can sit.\nvoid main() { ActionSit(GetNearestSeat()); }"], rows)
        if node := shutil.which("node"):
            with tempfile.TemporaryDirectory() as folder:
                script = Path(folder) / "page.js"
                script.write_text(re.findall(r"<script>(.*?)</script>", page, re.S)[0], "utf-8")
                got = subprocess.run([node, "--check", str(script)], capture_output=True, text=True, creationflags=0x08000000)
                self.assertEqual(got.returncode, 0, got.stderr)


if __name__ == "__main__":
    unittest.main()
