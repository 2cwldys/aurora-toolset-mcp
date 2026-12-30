"""docs/TOOLSET_PARITY.md says how much of the Aurora toolset and of Moonglow our own toolset has. These tests hold it to the code: nobody has to believe the page"""
import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "aurora_mcp"), str(Path(__file__).resolve().parent)]
import find_game  # noqa: E402,F401  must come before nwn.environ is used

import aurora_mcp  # noqa: E402
import parity  # noqa: E402
import test_panels  # noqa: E402

FORMS = ("tfrmframe", "tfrmviewerarea", "tframainpalette", "tframaininventory", "tdlgconversationeditor", "tfraconversationtree", "tdlgscripteditor", "tdlgjournaleditor", "tdlgfactioneditor", "tdlgverifymodule")
INSIDE = re.compile(r"(?:[a-z]+|ToolButton)[A-Z\d]\w*$|--")  # what a button is called in the program that shows a picture and no words, and what its makers left behind
MENUS = ("TMainMenu", "TPopupMenu", "TTBXPopupMenu", "TTBXToolbar", "TTBToolbar", "TToolBar")
TEXT = parity.PAGE.read_text("utf-8")
ROWS = parity.rows(TEXT)


def every(part):
    yield part
    for one in part["kids"]:
        yield from every(one)


def captions(form):
    """What stands in the menus of a window of the Aurora toolset, in its bars and behind a right click, without the headings"""
    behind = {one["name"]: one["props"] for one in every(form) if one["class"].endswith("Action")}
    for menu in (one for one in every(form) if one["class"] in MENUS):
        for one in every(menu):
            action = behind.get(str(one["props"].get("Action", "")).rpartition(".")[2], {})
            words = (one["props"].get("Caption") or action.get("Caption") or "").replace("&", "").rstrip(". ")
            if one is not menu and words and not INSIDE.match(words) and not any("Item" in kid["class"] for kid in one["kids"]) and one["props"].get("Visible", True) and action.get("Visible", True):
                yield words


def named(row):
    return re.findall(r"`([^`]+)`", row.by)


class Page(unittest.TestCase):
    def test_its_numbers_are_those_of_today(self):
        self.assertEqual(TEXT, parity.written(TEXT), "runtime/python.exe toolset/parity.py write")

    def test_what_comes_next_cannot_be_done_by_hand_yet(self):
        """The one line of the page that a person writes: it names nothing that is there by now"""
        rows = {"the ground of an area": ("The ground", "Paint terrain"), "new blueprints of the kinds that words don't make yet": ("Palettes, blueprints and wizards", "Make a new one"),
                "copies of an area": ("The ground", "Copy an area"), "taking an area away": ("The ground", "Take an area away"),
                "conversations": ("Conversations", "Begin a new one"), "scripts": ("Scripts", "Begin a new one, change it, save it"),
                "triggers drawn with the mouse": ("What stands in an area", "Draw a trigger"), "encounters drawn with the mouse": ("What stands in an area", "Draw an encounter"),
                "choosing several things at once": ("What stands in an area", "Choose several at once"),
                "several things in one window": ("What stands in an area", "Several things in one window"),
                "areas that belong to one builder": ("Haks, tables and other content", "Whose area is whose"),
                "a template on top of a creature": ("Settings windows", "Creature: a template on top, such as a vampire"),
                "the heights of tiles in a table": ("The ground", "Heights of tiles in a table"), "another tileset under an area": ("The ground", "Another tileset under it"),
                "several areas beside each other": ("Looking at an area", "Several areas beside each other"),
                "items by chance": ("Palettes, blueprints and wizards", "Items by chance"), "things in a row": ("What stands in an area", "Line up, space out, mirror, lock"),
                "tilesets by hand": ("Haks, tables and other content", "Make and change tilesets"), "haks made by hand": ("Haks, tables and other content", "Look into a hak, make one, change one"),
                "windows of one's own": ("Scripts", "Windows of one's own in the game"), "hearing an area": ("Looking at an area", "Hear the area"), "playing it": ("Check, build and play", "Play it"), "all of it with keys alone": ("The window itself", "All of it with keys alone"),
                "texts of the module's own talk table": ("Haks, tables and other content", "Texts of the module's own talk table")}
        hand = {(row.part, row.what): row.hand for row in ROWS}
        for one in re.split(r", (?:and after that )?| and ", re.search(r"\*\*What comes next, in this order:\*\* (.+)\.", TEXT)[1]):
            with self.subTest(one):
                self.assertIn(one, rows, "say here which line of the table this is")
                self.assertNotEqual(hand[rows[one]], "yes", "it is there: take it out of the line")

    def test_each_name_in_the_last_column_exists(self):
        tools = {one.name for one in aurora_mcp.mcp._tool_manager.list_tools()}
        given = {str(one).partition("{")[0] for one in (*aurora_mcp.mcp._resource_manager._resources, *aurora_mcp.mcp._resource_manager._templates)}
        code = {path.name: path.read_text("utf-8") for path in (*(ROOT / "toolset" / "page").glob("*.*"), *(ROOT / "toolset").glob("*.mjs"))}
        for row in ROWS:
            for name in named(row):
                with self.subTest(row.what, name=name):
                    if name.startswith("settings: "):
                        continue  # the next test
                    if name.startswith("aurora://"):
                        self.assertIn(name, given)
                    elif ": " in name:
                        file, _, what = name.partition(": ")
                        self.assertRegex(code[file], rf"\b{re.escape(what)}\b")
                    else:
                        self.assertIn(name, tools)

    def test_each_way_in_the_window_is_there(self):
        """"Where in our window": the menus have such a row, and the page, or what the engine tells it, has a button, a page or a field that is called so"""
        page = {path: path.read_text("utf-8") for folder in ("toolset/page", "previewer/page") for path in (ROOT / folder).glob("*.*") if path.suffix in (".js", ".html")}
        code = "\n".join([*page.values(), *(path.read_text("utf-8") for path in (ROOT / "aurora_mcp").glob("*.py") if not path.name.startswith("test_"))])
        menus = "\n".join(page[ROOT / "toolset" / "page" / name] for name in ("menus.js", "wizards.js", "size.js")).lower()
        for row in ROWS:
            with self.subTest(row.what):
                self.assertTrue(row.where, "how somebody gets to it")
                for words in re.findall(r"\*([^*]+)\*", row.where):
                    self.assertRegex(code, rf"['\"`>(\[]\s*{re.escape(words)}\s*['\"`<.,:(|]")
                for words in re.findall(r"(?:File|Edit|View|Make|Tools|Play|Help) > ([^,:*]+?(?:, and their order)?)(?=,|:| and |$)", row.where):
                    self.assertIn(words.lower(), menus)

    def test_who_says_yes_names_what_does_it(self):
        for row in ROWS:
            by_hand = [name for name in named(row) if ": " in name]
            with self.subTest(row.what):
                self.assertEqual(row.hand in ("yes", "partly"), bool(by_hand) or "of the browser" in row.by, "a page of the window or a function of it")
                if row.agent in ("yes", "partly"):
                    self.assertTrue(set(named(row)) - set(by_hand), "a tool or a resource")


class Settings(test_panels.Window):
    """The windows of the Aurora toolset have a line for each of their pages"""
    def tabs(self):
        """{"creature/Basic": whether all of its fields can be changed} of the made-up module with a bit of everything"""
        out = {}
        test_panels.called("set_properties", test_panels.by_hand("a faction of one's own"), what="faction > Smugglers", values={"Parent": "Hostile"})
        module = test_panels.reads(aurora_mcp.its_tree)
        areas = {f"area:{area['code']}": [f"thing:{area['code']}/{kind}/{n}" for kind, n, *_ in area["things"]] for area in module["areas"]}
        prints = [f"blueprint:{file}" for those in module["blueprints"].values() for file, *_ in those]
        keys = ["module", *areas, *(key for those in areas.values() for key in those), *prints, *(f"quest:{code}" for code, *_ in module["quests"]),
                *(key for file, *_ in module["talks"] for key in (f"talk:{file}", f"line:{file}/1", f"line:{file}/1.1")), *(f"script:{file}" for file, *_ in module["scripts"]), *(f"faction:{n}" for n in range(len(module["factions"])))]
        for key in keys:
            about = test_panels.reads(aurora_mcp.its_settings, key)
            for tab in about.get("tabs", ()):
                out[f"{about['kind']}/{tab['name']}"] = all(field["kind"] != "said" for field in tab["fields"])
        return out

    def test_a_page_of_settings_is_there_and_yes_means_all_of_it(self):
        there = self.tabs()
        for row in ROWS:
            for name in named(row):
                if name.startswith("settings: "):
                    with self.subTest(row.what):
                        self.assertIn(name.removeprefix("settings: "), there)
                        if row.hand == "yes":
                            self.assertTrue(there[name.removeprefix("settings: ")], "some of it is only shown")


class Menus(unittest.TestCase):
    """What the Aurora toolset has in its menus and right clicks stands in its own program"""
    @unittest.skipUnless(sys.platform == "win32" and Path(os.environ.get("NWN_ROOT", ""), "bin/win32/nwtoolset.exe").is_file(), "needs the Aurora toolset's program")
    def test_no_menu_of_the_aurora_toolset_is_missing(self):
        import labels
        told, forms = " ".join(row.aurora for row in ROWS).lower(), labels.Labels(Path(os.environ["NWN_ROOT"], "bin/win32/nwtoolset.exe")).forms
        missing = sorted({f"{form}: {words}" for form in FORMS for words in captions(forms[form]) if words.lower() not in told})
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
