"""Somebody works in the window of the toolset: the real page in a real browser without a window, with the real engine on a module of a made-up game. So what stands on the page as done is done in the file,
on any computer and on GitHub. What goes from the page to the engine and back is tested in test_toolset.py, and what the engine says in aurora_mcp/test_panels.py."""
import array
import base64
import contextlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent / "aurora_mcp"
sys.path[:0] = [str(ENGINE), str(HERE)]
import find_game  # noqa: E402,F401  must come before nwn.environ is used
from PIL import Image  # noqa: E402
from nwn import gff  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402
from nwn.types import FileMagic, GenderedLanguage  # noqa: E402
import browser  # noqa: E402
import colortext  # noqa: E402
import creatures  # noqa: E402
import gamesounds  # noqa: E402
import hakbox  # noqa: E402
import modelpack  # noqa: E402
import modfile  # noqa: E402
import paper  # noqa: E402
import parity  # noqa: E402
import pieces  # noqa: E402
import test_haklist  # noqa: E402
import test_modelpack  # noqa: E402
import test_smallgame  # noqa: E402
import test_spelling  # noqa: E402
import wavebox  # noqa: E402
sys.path.append(str(HERE.parent / "tools"))
import pretend_camera  # noqa: E402
import pretend_hex  # noqa: E402
from module_check import load_gff, packed, read_module  # noqa: E402

NODE = shutil.which("node")
STUCK = 75  # what phone_browser.mjs ends with if the browser never answered
SURE = bool(os.environ.get("AURORA_NEEDS_BROWSER"))  # on GitHub a missing browser is a fault, see .github/workflows/toolset.yml
GAME = '''
import faulthandler, os, shutil, sys, threading, time, traceback
from pathlib import Path
stands = open(Path(sys.argv[2]) / f"stands_{time.time_ns()}.txt", "w", encoding="utf-8")  # an engine that died gets a successor, and each has its own
faulthandler.enable(stands)  # where it died
def looks():  # and where it stands. The timer of faulthandler doesn't wait until the others stand still, and that alone killed two of three programs in a trial
    while True:
        time.sleep(20)
        stands.write(f"\\n\\nLooked after {time.perf_counter():.0f} s\\n" + "\\n".join("".join(traceback.format_stack(one)[-6:]) for who, one in sys._current_frames().items() if who != threading.get_ident()))  # not this one: its own line holds the words by which the last look is found, and all before it was cut off
        stands.flush()
threading.Thread(target=looks, daemon=True).start()
from unittest import mock
sys.path.insert(0, sys.argv[1])
import find_game, allowed, test_panels, test_smallgame, aurora_mcp, paper, toolset, turns
from nwn import gff
data, page = Path(sys.argv[2]), aurora_mcp.page
earnest = {name: getattr(aurora_mcp, name) for name in ("looks_first", "open_module", "close_toolset")}
real = {name: getattr(page, name) for name in ("show", "ask", "tell")}
wolves = paper.prints("encounter", {"nw_wolves": "Wolves"}, MaxCreatures=gff.Int(3), CreatureList=gff.List([gff.Struct(0, Appearance=gff.Int(7), CR=gff.Float(1), ResRef=gff.ResRef("nw_wolf"), SingleSpawn=gff.Byte(0))]))
with paper.opened(test_panels.game().with_files(paper.prints("trigger", {"newgeneric": "New Generic"}) | wolves | {"nw_lid.nss": b"// Of the game\\r\\nvoid main()\\r\\n{\\r\\n    int nLid = 7;\\r\\n}\\r\\n"}), looks_first=True) as small, mock.patch.object(toolset.Aurora, "lacking", return_value="It isn't here."), mock.patch.object(find_game, "is_game", lambda folder: True), mock.patch.object(turns, "game", lambda: ""), mock.patch.object(turns, "quiet", lambda: True):  # whoever runs this may be playing meanwhile
    for name, do in real.items():
        setattr(page, name, do)  # what is said in words is shown in the window first
    if os.environ.get("AURORA_SPELLS"):  # with the words of a game
        import spelling, test_spelling
        spelling.known = test_spelling.pretend
    for name, do in earnest.items():
        setattr(aurora_mcp, name, do)  # and what a person does with their own hand is not
    paper.MAY += [data.parent, *([Path(os.environ["AURORA_ALSO_IN"])] if os.environ.get("AURORA_ALSO_IN") else [])]
    aurora_mcp.session, aurora_mcp.DATA, page.folder = None, data, data / "stage"
    may, brought = allowed.may, allowed.real(data / "brought")
    allowed.may = lambda path, write=False: allowed.inside(allowed.real(path), brought) or may(path, write)  # else its data lies in its own project, and nobody is asked for that
    (small.home / "modules" / "yard.mod").write_bytes(test_panels.yard())
    if (data / "where.txt").exists():  # the engine before this one died. On a real computer the modules are still there then
        for one in Path((data / "where.txt").read_text("utf-8")).glob("yard*"):
            shutil.copy(one, small.home / "modules")
    (data / "where.txt").write_text(str(small.home / "modules"), "utf-8")
    (data / "engine.txt").write_text(str(os.getpid()), "utf-8")
    aurora_mcp.mcp.run()
'''
AGENT = '''
import os, sys
from pathlib import Path
from unittest import mock
sys.path.insert(0, sys.argv[1])
import find_game, allowed, test_smallgame, aurora_mcp, paper, present, toolset
data, page = Path(sys.argv[2]), aurora_mcp.page
real = {name: getattr(page, name) for name in ("show", "ask", "tell")}
with paper.opened(test_smallgame.world(), looks_first=True), mock.patch.object(toolset.Aurora, "lacking", return_value="It isn't here."):
    paper.MAY.append(data.parent)
    paper.MAY.append(Path((data / "where.txt").read_text("utf-8")).parent)
    for name, do in real.items():
        setattr(page, name, do)  # a module on paper has a page of its own that nobody sees
    aurora_mcp.session, aurora_mcp.DATA, page.folder, allowed.may = None, data, data / "stage", lambda path, write=False: True
    aurora_mcp.presence, aurora_mcp.PAGE_SAID = present.Here(data), Path(os.environ["AURORA_PAGE_SAID"]) if os.environ.get("AURORA_PAGE_SAID") else None
    aurora_mcp.listens()
    aurora_mcp.mcp.run()
'''


def stood(folder):
    """Where the engines of this window stood at last, looked at every 20 seconds, or where they died"""
    all_ = [one.read_text("utf-8").rpartition("Looked after ")[2][-3000:] or "it was over before anybody looked" for one in sorted(folder.glob("stands_*.txt"))]
    return "\n".join(f"Engine {n} of {len(all_)}: {words}" for n, words in enumerate(all_, 1)) or "No engine ever began"


def sells(files):
    """The talk of the module becomes one in which a bed is sold"""
    from nwn.nwscript import comp
    line = lambda text, does="", **below: gff.Struct(0, Text=creatures.text(text), Script=gff.ResRef(does), **{name: gff.List(those) for name, those in below.items()})  # noqa: E731
    to = lambda n, when="": gff.Struct(0, Index=gff.Dword(n), Active=gff.ResRef(when), IsChild=gff.Byte(0))  # noqa: E731
    says = [line("Welcome! A bed? It is 60 gold.", RepliesList=[to(0, "has_gold"), to(1), to(2, "was_here")]), line("Up the stairs, second door. Sleep well!", RepliesList=[to(3), to(4, "was_here")])]
    answers = [line("Yes, here you are.", "sells_bed", EntriesList=[to(1)]), line("No, thank you.", EntriesList=[]), line("The same bed as last time!", EntriesList=[to(1)]), line("Good night.", EntriesList=[]), line("Wake me at dawn, as always.", EntriesList=[])]
    files["talk.dlg"] = packed(gff.Struct(0xFFFFFFFF, EntryList=gff.List(says), ReplyList=gff.List(answers), StartingList=gff.List([to(0)])), b"DLG ")
    code = {"has_gold": "int StartingConditional() { return GetGold(GetPCSpeaker()) >= 60; }", "was_here": 'int StartingConditional() { return GetLocalInt(OBJECT_SELF, "BEDS") > 5; }',
            "sells_bed": 'void main() { TakeGoldFromCreature(60, GetPCSpeaker()); SetLocalInt(OBJECT_SELF, "BEDS", GetLocalInt(OBJECT_SELF, "BEDS") + 1); DelayCommand(2.0, SpeakString("Fresh sheets for the guest!")); }'}
    files.update({f"{name}.nss": text.encode() for name, text in code.items()})
    source = {**test_smallgame.functions(), **files}
    files.update({f"{name}.ncs": comp.Compiler(lambda name: source.get(name), debug_info=False).compile(name)[0] for name in code})
    return files


def plays(files):
    """Ada sells a bed, the first chest can be opened and has a dress in it, and the gate leads to the other door"""
    root, form = load_gff(sells(files)["hall.git"])
    root["Creature List"][0]["Conversation"] = gff.ResRef("talk")
    root["Placeable List"][0].update(Useable=gff.Byte(1), HasInventory=gff.Byte(1), Static=gff.Byte(0), ItemList=gff.List([gff.Struct(0, InventoryRes=gff.ResRef("dark_green_dress"), TemplateResRef=gff.ResRef("dark_green_dress"))]))
    root["Door List"][1].update(LocName=creatures.text("Gate"), X=gff.Float(20), Y=gff.Float(28), LinkedTo=gff.CExoString("nw_door_normal"), LinkedToFlags=gff.Byte(1))
    files["hall.git"] = packed(root, form)
    root, form = load_gff(files["module.ifo"])
    root.update(Mod_Entry_Area=gff.ResRef("hall"), Mod_Entry_X=gff.Float(21), Mod_Entry_Y=gff.Float(18), Mod_Entry_Z=gff.Float(0), Mod_Entry_Dir_X=gff.Float(0), Mod_Entry_Dir_Y=gff.Float(1))
    files["module.ifo"] = packed(root, form)
    return files


def cellar(files):
    """Behind the gate of the hall in which one plays is the cellar, which looks as the hall does and has nothing in it but the way back"""
    root, form = load_gff(files["hall.git"])
    gate = root["Door List"][1]
    gate.update(LinkedTo=gff.CExoString("BACK"))
    files["hall.git"] = packed(root, form)
    root, form = load_gff(files["hall.git"])
    back = gff.Struct(8, **{**gate, "Tag": gff.CExoString("BACK"), "LocName": creatures.text("Way back"), "LinkedTo": gate["Tag"]})
    files["cellar.git"] = packed(gff.Struct(0xFFFFFFFF, **{**{name: gff.List([]) if isinstance(value, gff.List) else value for name, value in root.items()}, "Door List": gff.List([back])}), form)
    are, form = load_gff(files["hall.are"])
    files["cellar.are"] = packed(gff.Struct(0xFFFFFFFF, **{**are, "Name": creatures.text("The cellar"), "Tag": gff.CExoString("cellar"), "ResRef": gff.ResRef("cellar")}), form)
    files["cellar.gic"] = files["hall.gic"]
    root, form = load_gff(files["module.ifo"])
    root["Mod_Area_list"] = gff.List([*root["Mod_Area_list"], gff.Struct(6, Area_Name=gff.ResRef("cellar"))])
    files["module.ifo"] = packed(root, form)
    return files


def rounds(files):
    """The same hall, and Ada walks from one end of it to the other"""
    root, form = load_gff(plays(files)["hall.git"])
    ada = root["Creature List"][0]
    by_night = gff.Struct(0, Name=gff.CExoString("NW_GENERIC_MASTER"), Type=gff.Dword(1), Value=gff.Int(0x400000))
    ada.update(ScriptSpawn=gff.ResRef("ada_walks"), WalkRate=gff.Int(4), VarTable=gff.List([*ada.get("VarTable", ()), by_night]))
    root["WaypointList"] = gff.List([*root["WaypointList"], *(gff.Struct(5, Tag=gff.CExoString(f"{kind}_{ada['Tag']}_0{n}"), XPosition=gff.Float(x), YPosition=gff.Float(y), ZPosition=gff.Float(0),
                                                                        XOrientation=gff.Float(1), YOrientation=gff.Float(0)) for kind, n, x, y in (("WP", 1, 21, 23), ("WP", 2, 38, 21), ("WN", 1, 9, 20)))])
    files["hall.git"], files["ada_walks.nss"] = packed(root, form), b"void main() { WalkWayPoints(); }"
    return files


@unittest.skipUnless(SURE or NODE and browser.on_windows(), "needs Node.js and a browser")
class ByHand(unittest.TestCase):
    def seen(self, script, *more, **given):
        """What the page showed, and the folder of it all. A browser that got stuck gets a second try, with everything new: in what the first one left behind the module is open already and half of the work is done"""
        for turn in (1, 2):
            got, folder = self.tried(script, *more, **given)
            if got.returncode != STUCK or turn == 2:
                break
            print(f"{script}: once more, with everything new.\n{got.stderr[-1500:]}", file=sys.stderr)
        self.assertEqual(got.returncode, 0, f"{stood(folder / 'data')}\n{got.stderr[-1900:]}")  # what the browser says stands last, and whole: of a long failure GitHub's page shows the last 2100 letters (all_tests.py: ENDS), and how many tests ran stands behind it
        return json.loads(got.stdout), folder

    def tried(self, script, *more, before=None, haks=None, around=lambda folder: {}):
        """What the script in the browser tells. The window works on a module of the made-up game. before: changes the files of that module while nobody has it open. haks: {name: its files} for the folder of that game, with a star behind the name for one that was made with this tool.
        around(folder) -> what the window and the browser find in their environment besides"""
        folder = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="by_hand_", ignore_cleanup_errors=True))).resolve()
        (folder / "engine.py").write_text(GAME, "utf-8")
        (folder / "agent.py").write_text(AGENT, "utf-8")
        (folder / "data").mkdir(exist_ok=True)
        around = around(folder)
        window = subprocess.Popen([NODE, str(HERE / "main.mjs")], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, creationflags=browser.NO_WINDOW, env=os.environ | {
            "AURORA_TRIAL": "", "TOOLSET_WINDOW": "address", "TOOLSET_DATA": str(folder / "data"), "AURORA_MOONGLOW_HOME": str(folder / "none"), "AURORA_HEX": "[]", "AURORA_VOICE_INPUT": "later", "AURORA_HEX_HOME": str(folder / "none"),
            "TOOLSET_ENGINE": json.dumps([sys.executable, "-X", "utf8", str(folder / "engine.py"), str(ENGINE), str(folder / "data")])} | around)
        self.addCleanup(window.stdout.close)
        self.addCleanup(window.wait, 60)
        self.addCleanup(window.terminate)
        url = json.loads(window.stdout.readline())["ready"]
        if before or haks:
            where = folder / "data" / "where.txt"
            for _ in range(600):
                if where.exists() and where.read_text("utf-8"):
                    break
                time.sleep(0.1)
            own = Path(where.read_text("utf-8")) / "yard.mod"
            modfile.write(own, before(read_module(own)) if before else read_module(own))
            for name, files in (haks or {}).items():
                test_haklist.hak(own.parent.parent, name.removesuffix("*"), files, ours=name.endswith("*"))
        got = subprocess.run([NODE, str(HERE / script), browser.on_windows(), str(folder), os.environ.get("AURORA_CARD_PICTURES", ""), url, *(one.replace("FOLDER", folder.as_posix()) for one in more)],
                             capture_output=True, text=True, encoding="utf-8", creationflags=browser.NO_WINDOW, timeout=560, env=os.environ | {"AURORA_ONE_BROWSER": "480"} | around)  # each single answer has 45 s, so this is only for a page that goes in circles
        if os.environ.get("AURORA_WAITS"):  # AURORA_WAITS=1: what it waited for longest, also when all is well
            print(f"{script}: {got.stderr.rpartition('The longest of ')[2]}", file=sys.stderr)
        return got, folder

    def test_a_browser_that_got_stuck_gets_a_second_try_with_everything_new(self):
        """On a crowded computer of GitHub the browser never answered. The second one came to a window in which the module was open already, and looked for the list of modules"""
        ends = lambda code, out="": SimpleNamespace(returncode=code, stdout=out, stderr="All of it together: nothing came for 480 s")
        (folder := Path(self.enterContext(tempfile.TemporaryDirectory(ignore_cleanup_errors=True))) / "data").mkdir()  # the browser is still closing its files
        (folder / "stands_1.txt").write_text("Looked after 20 s\nin a queue\n\nLooked after 40 s\nin a file\nWindows fatal exception: access violation", "utf-8")
        (folder / "stands_2.txt").write_text("", "utf-8")
        self.assertEqual(stood(folder), "Engine 1 of 2: 40 s\nin a file\nWindows fatal exception: access violation\nEngine 2 of 2: it was over before anybody looked")
        for answers, many, good in (((STUCK, 0), 2, True), ((0,), 1, True), ((1,), 1, False), ((STUCK, STUCK), 2, False)):  # what is really wrong is told at once
            with self.subTest(answers), mock.patch.object(self, "tried", side_effect=[(ends(code, '{"errors": []}'), folder.parent) for code in answers]) as tried, contextlib.redirect_stderr(io.StringIO()):
                if good:
                    self.assertEqual(self.seen("x.mjs", before=len)[0], {"errors": []})
                else:
                    self.assertRaises(AssertionError, self.seen, "x.mjs", before=len)
                self.assertEqual(tried.call_args_list, [mock.call("x.mjs", before=len)] * many)
        (Path(folder) / "stuck.mjs").write_text(f"import {{ drive }} from {json.dumps((ENGINE / 'phone_browser.mjs').as_uri())};\ndrive(async () => new Promise(() => {{}}));\n", "utf-8")
        got = subprocess.run([NODE, str(folder / "stuck.mjs"), browser.on_windows(), str(folder)], capture_output=True, text=True, encoding="utf-8", creationflags=browser.NO_WINDOW, timeout=60, env=os.environ | {"AURORA_ONE_BROWSER": "3"})
        self.assertEqual((got.returncode, got.stderr.count("nothing came for 3 s"), "Once more" in got.stderr), (STUCK, 1, False), got.stderr)
        self.assertEqual([one.name for one in Path(folder).glob("browser*")], [])  # whoever removes the folder now waits for no lock of the browser

    def test_a_chest_gets_a_name_and_the_module_is_handed_over(self):
        saw, folder = self.seen("by_hand.mjs")
        with self.subTest("it opens with the place where players begin"):
            self.assertEqual(saw["errors"], [])
            self.assertIn("yard", saw["modules"])
            self.assertNotIn("yard_agent", saw["modules"])
            self.assertEqual(saw["begins"], {"chosen": {"key": "area:hall", "name": saw["begins"]["chosen"]["name"], "seen": True}, "steps": ["", ""], "wide": True})
        with self.subTest("a search finds it, and it stays in sight without the search"):
            self.assertEqual([(name, where) for name, where in saw["hits"] if name == "Chest" and where == "Hall"], [("Chest", "Hall")] * 2)
            self.assertEqual((saw["found"]["key"], saw["found"]["seen"]), ("thing:hall/placeable/0", True))
        with self.subTest("a change is one step, to be undone and done again"):
            self.assertEqual((saw["named"]["chosen"]["name"], saw["named"]["steps"], saw["named"]["held"]), ("The iron chest", ["Undo: Chest, Name: The iron chest (Ctrl+Z)", ""], "Name"))
            self.assertEqual((saw["undone"]["chosen"]["name"], saw["undone"]["steps"]), ("Chest", ["", "Redo: Chest, Name: The iron chest (Ctrl+Y)"]))
        with self.subTest("what is typed while something else is saved stays where it was typed"):
            self.assertEqual((saw["typing"]["chosen"]["name"], saw["typing"]["held"]), ("The oak chest", "Tag: OAK"))
            self.assertEqual(saw["again"]["name"], "The iron chest")
        with self.subTest("a line of the check leads to the thing"):
            ours, words, others = saw["faults"]
            self.assertRegex(ours[0], r"^This toolset finds \d+ things\.$")  # the made-up game has none of the game's scripts
            self.assertIn("What only looks odd", ours)
            self.assertIn("The iron chest is empty, and no script fills it | CHEST \u00b7 Hall", ours)
            self.assertRegex(words[0], r"^Spelling couldn't look at it: words are looked up in the game's own texts")  # the made-up game has none
            self.assertRegex(others[0], r"^Moonglow isn't here\. .*tools/install_moonglow fetches it: \d+ MB")
            self.assertEqual((saw["led"]["key"], saw["led"]["seen"]), ("thing:hall/placeable/0", True))
        with self.subTest("it is in their own module after a yes, and the one of before beside it"):
            self.assertRegex(saw["hand"], r"(?s)^Hand over\nAll that you did is saved in yard_agent\.mod already\..*New Game > Other Modules > yard_agent\n.*Your yard\.mod is still as it was before\.\nNot now\nPut it into yard\.mod$")
            self.assertRegex(saw["question"], r"(?s)^Into your own yard\.mod\nShall yard\.mod get all that you made here\?.*\nNo\nYes, put it into yard\.mod$")
            self.assertRegex(saw["done"], r"(?s)^yard\.mod has it\nThe version before is yard_before_[\d_-]+\.BackupMod, beside it\..*New Game > Other Modules > yard\nGood$")
            modules = Path((folder / "data" / "where.txt").read_text("utf-8"))
            names = lambda file: [creatures.called(one) for one in load_gff(read_module(file)["hall.git"])[0]["Placeable List"]]
            self.assertEqual(names(modules / "yard.mod")[0], "The iron chest")
            self.assertEqual([names(file)[0] for file in modules.glob("yard_before_*.BackupMod")], ["Chest"])

    def test_somebody_speaks_instead_of_typing(self):
        """The microphone is that of the preview page, see test_page.py. Here it stands beside the wish in the palette and beside each question that is answered in words"""
        saw, _ = self.seen("../aurora_mcp/page_speak.mjs", "toolset", "FOLDER", around=lambda folder: pretend_hex.servers(folder) | {"AURORA_MADE_UP_MICROPHONE": "1"})
        pretend_hex.holds(self, saw)
        self.assertEqual(saw["question"][:2], [["rooms", "What is there, in your words"], ["mood", "Its mood"]])  # and not beside its name
        self.assertEqual(saw["question"][2], ["It listens. Press the microphone once more when you are done. Esc forgets it.", True])  # in the question itself: the line of the page is behind it
        self.assertEqual(saw["question"][3:], ["a mill by the river", True, 0])  # Esc left the question open
        self.assertIn("The options bring it back: voice input.", saw["no"]["notice"])

    def test_what_an_agent_shows_and_makes_appears_there(self):
        saw, folder = self.seen("with_agent.mjs", json.dumps([sys.executable, "-X", "utf8", "FOLDER/agent.py", str(ENGINE), "FOLDER/data"]), "FOLDER/data/where.txt")
        chests, people = saw["begins"]["chests"], saw["begins"]["people"]
        said = lambda what: [saw[what][name] for name in ("front", "button", "at", "chests", "people")]
        with self.subTest("what it shows comes to the front by itself, and is behind its button for whoever opens the window later"):
            self.assertEqual(saw["errors"], [])
            self.assertIn("The user has it open in their own toolset, too", saw["answers"][0])
            self.assertIn("SHOWN ONLY", saw["answers"][1])
            self.assertEqual(said("begins"), [False, False, "area:hall", 2, people])
            self.assertEqual(said("shows"), [True, True, "area:hall", chests, people])
            self.assertEqual(saw["over"], [], "nothing lies on its buttons")
            self.assertEqual(said("later"), [False, True, "area:hall", chests, people])
        with self.subTest("it is the page of the browser, to the dot"):
            self.assertGreater(len(saw["alone"]), 30)
            self.assertEqual(saw["framed"], saw["alone"])
            self.assertTrue({"Make it", "Send"} <= {word for one in saw["framed"] for word in ("Make it", "Send") if word in one})
        with self.subTest("after the yes in there the area shows it, and one Undo of the user takes it back"):
            self.assertEqual(said("made"), [False, True, "area:hall", chests, [*people, "Mirna"]])
            self.assertEqual(saw["fell"], ["read/module"], "one reading failed on the way, and it came nevertheless")
            self.assertRegex(saw["made"]["undo"], r"^Undo: .*Mirna.* \(Ctrl\+Z\)$")
            self.assertEqual(said("undone"), [False, True, "area:hall", chests, people])
        with self.subTest("what an agent puts there at once is seen at once, and nobody is led away from what they look at"):
            self.assertEqual(said("placed"), [False, True, "area:hall", chests + 1, people])
            self.assertEqual(saw["placed"]["undo"], "Undo: place Chest (Hall) (Ctrl+Z)")
        with self.subTest("the line below the picture says what is painted meanwhile, and all of it can be read"):
            self.assertEqual(saw["paints"], ["The painter: Paints 3 pictures: a longsword with a... The local agent waits for the card and hears you then.", True,
                                             "The painter: Paints 3 pictures: a longsword with a blue gem in its hilt and runes along the blade. The local agent waits for the card and hears you then."])
        with self.subTest("the agent hears what was done by hand"):
            self.assertRegex(saw["answers"][-1], r"In their own toolset the user has meanwhile changed this module: Chest, Name: The iron chest\.")
        with self.subTest("the button leads back to the page, and goes with the agent"):
            self.assertEqual((saw["back"]["front"], saw["gone"]["front"], saw["gone"]["button"]), (True, False, False))
            self.assertEqual([one["elsewhere"] for one in saw.values() if isinstance(one, dict) and "elsewhere" in one], [False] * 8)

    def test_a_hall_is_furnished_with_the_mouse(self):
        saw, folder = self.seen("with_mouse.mjs")
        begins, number = saw["begins"]["chests"], lambda name: [float(one) for one in saw[name]]
        with self.subTest("the palettes are there, and what one takes hangs at the mouse"):
            self.assertEqual(saw["errors"], [])
            self.assertEqual(saw["kinds"], ["Ground", "Creatures", "Placeables", "Doors", "Items", "Waypoints", "Merchants", "Sounds", "Triggers", "Encounters"])
            self.assertEqual(saw["held"]["hint"], "Click where plc_chest1 shall stand. The keys , and . turn it. With Shift, drag to scatter many. Esc ends it.")
            self.assertEqual((saw["held"]["chests"], saw["held"]["undo"], saw["held"]["does"]), (begins, "", []))
            self.assertEqual(saw["marked"], "put:placeable/plc_chest1")
        with self.subTest("a small picture shows all of it, and files tell apart what is called the same"):
            self.assertGreater(saw["picture"]["filled"], 0.2)
            self.assertEqual(saw["picture"]["edge"], 0)
            self.assertGreater(saw["picture"]["bright"], 60)
            self.assertEqual(saw["told"], ["Barrel plc_barrel", "Barrel tm_barrel_2", "Keg Containers"])
            self.assertEqual(saw["nowhere"], "There is no ground")
        with self.subTest("two quick clicks put two there, and the last one is chosen"):
            self.assertEqual((saw["put"]["chests"], saw["put"]["at"], saw["put"]["undo"]), (begins + 2, f"thing:hall/placeable/{begins + 1}", "Undo: plc_chest1 put there (Ctrl+Z)"))
            self.assertEqual((saw["put"]["hint"], saw["put"]["does"]), ("", ["Turn left", "Turn right", "Higher", "Lower", "Copy", "Take away"]))
        with self.subTest("it goes where the mouse lets go of it"):
            x, y = number("stands")
            self.assertRegex(saw["moved"]["undo"], rf"^Undo: .* moved to {x:g}, {y:g} \(Ctrl\+Z\)$")
            self.assertGreater(abs(x - number("stood")[0]) + abs(y - number("stood")[1]), 1)
        with self.subTest("three presses turn it by 45 degrees, in one step"):
            self.assertEqual((float(saw["faces"]) - float(saw["faced"])) % 360, 45)
            self.assertIn("turned to", saw["turned"]["undo"])
        with self.subTest("another one like it, and gone again"):
            self.assertEqual((saw["copied"]["chests"], saw["copied"]["at"], saw["like"]), (begins + 3, f"thing:hall/placeable/{begins + 2}", saw["faces"]))
            self.assertEqual((saw["away"]["chests"], saw["away"]["at"], saw["away"]["does"]), (begins + 2, "area:hall", []))
        with self.subTest("a new area is there with the tileset and the size one chose, and Undo takes it away"):
            words, groups = saw["asked"]
            self.assertEqual(words, ["Its name", "What is there, in your words", "Its mood", "Tileset", "Tiles from west to east", "and from south to north"])
            self.assertIn(True, groups)
            self.assertEqual((saw["area"]["at"], saw["area"]["undo"]), ("area:green", "Undo: New area Green (Ctrl+Z)"))
            self.assertIn("4 \u00d7 3 tiles", saw["area"]["said"])
            self.assertEqual((saw["unmade"]["at"], saw["unmade"]["undo"]), ("area:hall", ""))
        with self.subTest("seven steps back, and the module is as it was"):
            self.assertEqual((saw["undone"]["chests"], saw["undone"]["undo"]), (begins, ""))
            modules = Path((folder / "data" / "where.txt").read_text("utf-8"))
            self.assertEqual(read_module(modules / "yard_agent.mod"), read_module(modules / "yard.mod"))

    def test_the_ground_changes_with_the_mouse(self):
        saw, folder = self.seen("with_ground.mjs")
        with self.subTest("the ground stands first in the palette, with what this tileset has"):
            self.assertEqual(saw["errors"], [])
            self.assertEqual(saw["first"][:4], ["Ground", "Terrain", "Corridors and doorways", "Take away"])
            self.assertIn("With Shift it is all between.", saw["hint"])
            self.assertEqual((saw["cut"], saw["beside"] > 0), ([], True))  # the words at the mouse: at the right edge they stand on its other side
            self.assertTrue({"0, 0", "1, 1", "2, 2"} <= {*saw["corners"]}, saw["corners"])
        with self.subTest("a pool from one corner to the other is one step"):
            self.assertRegex(saw["pool"]["undo"], "^Undo: Water painted")
            self.assertNotEqual(saw["pool"]["map"], saw["map"])
        with self.subTest("it stays in the hand, and the next stroke is the next step"):
            self.assertEqual(saw["pool"]["held"], "put:ground/paint/Water")
            self.assertRegex(saw["way"]["undo"], "^Undo: Corridor drawn")
            self.assertNotEqual(saw["way"]["map"], saw["pool"]["map"])
        with self.subTest("Esc while they paint ends the stroke, and once more puts it away"):
            self.assertEqual((saw["stopped"]["undo"], saw["stopped"]["held"]), (saw["way"]["undo"], saw["way"]["held"]))
            self.assertEqual(saw["empty"]["held"], "")
        with self.subTest("what the tileset can't show is said in plain words, and nothing is changed"):
            self.assertRegex(saw["wrong"]["told"], "^no way for corridor from .* Nothing was changed.$")
            self.assertEqual((saw["wrong"]["undo"], saw["wrong"]["map"]), (saw["pool"]["undo"], saw["pool"]["map"]))
        with self.subTest("a building says where it has room, also in the solid rock that isn't drawn"):
            free, full = saw["room"]
            self.assertIn("0, 5", full)  # an exit stands there
            self.assertIn("4, 0", saw["tiles"])
            self.assertTrue(free)
            self.assertRegex(saw["stairs"]["undo"], "^Undo: Stairs Down 1 put there")
            self.assertIn(f"Stairs Down 1 at ({free[0]})", saw["stairs"]["map"])
            self.assertEqual((saw["twice"]["told"], saw["twice"]["undo"], saw["red"]), ("Stairs Down 1 can't stand there: Stairs Down 1 stands there.", saw["stairs"]["undo"], True))
        with self.subTest("both are taken away again"):
            self.assertEqual(saw["gone"]["undo"], "Undo: Buildings taken away (Ctrl+Z)")
            self.assertNotIn("Stairs Down", saw["gone"]["map"])
            self.assertEqual(saw["rubbed"]["undo"], "Undo: Roads and walls taken away (Ctrl+Z)")
            self.assertEqual([("\u2576\u2574" in saw[one]["map"]) for one in ("pool", "way", "gone", "rubbed")], [False, True, True, False])  # the corridor from one tile to the next
        with self.subTest("the answers are about what went wrong, and not about how it was done"):
            self.assertEqual([saw[one]["told"] for one in ("pool", "way", "stairs", "gone", "rubbed")], [""] * 5)
        with self.subTest("five steps back, and the module is as it was"):
            self.assertEqual((saw["undone"]["undo"], saw["undone"]["map"]), ("", saw["map"]))
            modules = Path((folder / "data" / "where.txt").read_text("utf-8"))
            self.assertEqual(read_module(modules / "yard_agent.mod"), read_module(modules / "yard.mod"))

    def test_a_module_whose_tileset_is_not_here_still_gets_people_and_things(self):
        def without_its_hak(files):
            hall = load_gff(files["hall.are"])[0]
            hall["Tileset"] = gff.ResRef("lostcity")
            return files | {"hall.are": packed(hall, b"ARE ")}
        saw, _ = self.seen("with_lost_hak.mjs", before=without_its_hak)
        self.assertTrue(saw["creatures"] and saw["again"] and saw["own"], saw)
        for what in ("ground", "buildings"):
            with self.subTest(what):
                self.assertEqual(saw[what][0], 0)
                self.assertIn("lostcity.set wasn't found", saw[what][1])
                self.assertIn('"Haks"', saw[what][1])  # and what helps
        with self.subTest("a new item stays in the palette, and nothing hangs at the mouse over a place that isn't drawn"):
            self.assertEqual(saw["after"], ["", "Undo: A new item: Lantern of the Deep (Ctrl+Z)"])

    def test_the_module_is_played_in_the_real_game(self):
        def around(folder):
            (folder / "nwscript.nss").write_bytes(test_smallgame.functions()["nwscript.nss"])
            walks = [str(HERE.parent / "tools" / "pretend_game.py"), str(folder / "nwscript.nss")]
            (folder / "game.py").write_text(f"import runpy, sys\nfrom pathlib import Path\nif 'au_tour' in sys.argv:\n    sys.argv = [*{walks}, 'breaks' if Path(__file__).with_name('breaks.txt').exists() else 'well', *sys.argv[1:]]\n"
                                            "    runpy.run_path(sys.argv[0], run_name='__main__')\n    sys.exit()\n" "import json, sys\nfrom pathlib import Path\nwith open(Path(__file__).with_name('begun.txt'), 'a', encoding='utf-8') as out:\n    out.write(json.dumps(sys.argv[1:]) + chr(10))\n", "utf-8")
            return {"AURORA_GAME": json.dumps([sys.executable, "-X", "utf8", str(folder / "game.py")])}
        saw, folder = self.seen("with_realgame.mjs", around=around)
        self.assertEqual(saw["errors"], [])
        self.assertRegex(saw["hand"], r"(?s)^Hand over\n.*\nPlay it in the game\nGood$")
        self.assertRegex(saw["asks"], r"(?s)^Play it in the game\n+Neverwinter Nights starts in a window of its own, with yard_agent as it is now\..*\n+Back\nTest it for me\nChoose a character\nPlay it$")
        self.assertEqual((saw["first"], saw["second"]), ("The game starts with yard_agent. It takes the first one of your characters.", "The game starts with yard_agent. There you choose a character."))
        self.assertTrue(saw["phone"])
        for _ in range(100):  # the last one may still be on its way
            begun = [json.loads(line)[:2] for line in (folder / "begun.txt").read_text("utf-8").splitlines()] if (folder / "begun.txt").exists() else []
            if len(begun) == 2:
                break
            time.sleep(0.1)
        self.assertEqual(begun, [["+TestNewModule", "yard_agent"], ["+LoadNewModule", "yard_agent"]])
        with self.subTest("it goes through the module by itself, and tells what it found"):
            tests, breaks = saw["tests"], saw["breaks"]
            self.assertRegex(tests["said"], r"(?s)^All of it is there\n+Neverwinter Nights went through a copy of yard_agent in \d+ seconds, to \d places, and was closed again\..*\nBack\nGood$")
            self.assertEqual((tests["wrong"], tests["own"], tests["fits"], saw["small"]), ([], 0, True, True))
            self.assertRegex("\n".join(tests["well"]), r"(?s)Hall: all is there.*Ada talks to the player\.")
            self.assertEqual(breaks["wrong"], ["The game ended by itself."])
            self.assertTrue(breaks["fits"])

    def test_the_same_module_is_built_on_a_phone(self):
        home = json.dumps([{"name": "Home", "address": "127.0.0.1", "netmask": "255.0.0.0"}])  # only this computer itself: a real network would ask the firewall
        saw, _ = self.seen("with_onphone.mjs", json.dumps([sys.executable, "-X", "utf8", "FOLDER/agent.py", str(ENGINE), "FOLDER/data"]), "FOLDER/data/where.txt", around=lambda folder: {"TOOLSET_HOME": home})
        self.assertEqual([one for one in saw["errors"] if "news" not in one], [])
        with self.subTest("the window shows the way in, and that it is open"):
            self.assertTrue(saw["hidden"] and saw["bar"] and saw["end"])
            self.assertRegex(saw["asks"], r"(?s)^On my phone\n.*same home network.*private networks.*\n+Back\nShow the code$")
            with Image.open(io.BytesIO(base64.b64decode(saw["scan"]))) as picture:  # a rule of the page once drew a line around each square, and then no camera could read it
                self.assertIn(pretend_camera.read(pretend_camera.seen(picture)), saw["code"].replace("\n", ""))
            self.assertRegex(saw["code"], r"(?s)http://127\.0\.0\.1:\d+/[\w-]{24}/\n.*one phone and for ten minutes.*\n+Back\nShut it\nAnother code$")
        with self.subTest("the phone has the same module, without what opens something on the computer"):
            self.assertEqual(saw["phone"], {"own": True, "bar": False, "microphones": 0, "wide": True})
            self.assertIn("Play it with others", saw["files"])
            self.assertFalse({"Play it in the game", "On my phone"} & {*saw["files"]})
        with self.subTest("each sees what the other one does, and nobody loses the word that they are writing"):
            self.assertEqual(saw["typing"], {"field": "half a wor", "there": False})
            self.assertEqual(len(saw["after"]), len(saw["before"]))
            self.assertTrue(all(any(name in one for one in saw["after"]) for name in ("Chest of the phone", "Chest of the window")), saw["after"])
        with self.subTest("what the agent shows is seen and made there"):
            self.assertEqual((saw["shown"], saw["over"]), ("shown/#whole", []), "nothing lies on its buttons")
            self.assertTrue(any("Mirna" in one for one in saw["people"]))
        self.assertIn("The toolset is out of reach", saw["shut"])

    def test_a_module_is_made_ready_for_friends_and_for_a_server(self):
        saw, folder = self.seen("with_friends.mjs", before=lambda files: files | {"module.ifo": test_haklist.with_haks(files["module.ifo"], "oak")}, haks={"oak*": {"oak_chest.utp": test_haklist.chest("Oak Chest")}})
        self.assertEqual(saw["errors"], [])
        workspace = Path((folder / "data" / "where.txt").read_text("utf-8")).parent / "workspace"
        with self.subTest("without an address it says where that goes"):
            self.assertIn("Write it down above", saw["without"]["steps"][0])
            self.assertIn("-nwsyncurl ADDRESS -nwsynchash", saw["without"]["lines"][0])
        with self.subTest("NWSync: the folder is there, and the line for the server can be copied alone"):
            self.assertEqual(len(saw["nwsync"]["steps"]), 4)
            self.assertRegex(saw["nwsync"]["lines"][0], r'^nwserver -module "\w+" -nwsyncurl https://files\.example\.org/yard -nwsynchash [0-9a-f]{40} -reloadwhenempty 0$')
            self.assertIn("What is left to do", saw["nwsync"]["heads"])
            self.assertIn("is whole: every file", saw["looked"]["all"])
            self.assertIn("There is nothing old in", saw["tidy"]["all"])
        with self.subTest("DeltaPatcher"):
            self.assertEqual([line.split(" ")[0] for line in saw["patcher"]["lines"]], ["deltapatcher"] * 4)
            self.assertTrue(all("(" not in line for line in saw["patcher"]["lines"]), saw["patcher"]["lines"])
            self.assertEqual(saw["patcher"]["links"], ["https://github.com/2cwldys/deltapatcher/releases/latest"])
        with self.subTest("a server"):
            self.assertEqual([line.split(" ")[0] for line in saw["server"]["lines"]], ["scp", "ssh", "cd"])
            for words in ("30 players", '"Old Harbor"', "5122/udp"):
                self.assertIn(words, saw["server"]["all"])
            self.assertIn("The script greet calls NWNX_Rename_SetPCNameOverride", saw["log"]["all"])
        with self.subTest("nothing in it is meant for an agent, and nothing is cut off on a phone"):
            for name in ("without", "nwsync", "looked", "patcher", "server", "log"):
                self.assertNotRegex(saw[name]["all"], r"\w+_\w+\(|the user|ADDRESS\b.*ADDRESS\b.*Ask")
            self.assertTrue(saw["phone"])

    def test_all_that_can_be_made_is_seen_in_pictures_with_what_one_says(self):
        pages = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name, first, text in (("people", "feature | x | People | Somebody with a face that nobody else has | none | oak_wish.webp", '## Say it like this\n\n| You say | What you get |\n|---|---|\n| *"Old Bram, a bald harbor master"* | One man with that name |\n| *"two fishermen who mend nets"* | Two of them |\n'),
                                  ("ways", "feature | x | Ways and doors | What lies behind a door | none | oak_room.webp", '## Say it like this\n\n*"Below the stairs is a cellar"*\n'),
                                  ("line", "system | x | The line | How it works | none | oak_room.webp", "Nothing to say.\n")):
            (pages / f"{name}.md").write_text(f"<!-- study: {first} -->\n# {name}\n\n{text}", "utf-8")
        with mock.patch.dict(os.environ, AURORA_STUDY=str(pages)):
            saw, _ = self.seen("with_gallery.mjs")
        self.assertEqual(saw["errors"], [])
        bram, nets = [["Old Bram, a bald harbor master", "One man with that name", "Copy"], ["two fishermen who mend nets", "Two of them", "Copy"]]
        with self.subTest("before a module is open"):
            self.assertEqual(saw["first"], [["", "Ways and doors", "What lies behind a door"], ["", "People", "Somebody with a face that nobody else has"]])
            self.assertEqual([len(one) for one in saw["before"]["says"]], [2])
            self.assertRegex(saw["about"][0], r"^Aurora toolset MCP(, update \d+)?\. Free software")
            self.assertEqual(saw["about"][1], 3)
        with self.subTest("a search in what stands on the pictures"):
            self.assertEqual(saw["found"], [[["people"], False], [[], True], [["ways", "people"], False]])
        with self.subTest("what one says, what comes of it, and where all of it stands"):
            self.assertEqual((saw["people"]["title"], saw["people"]["says"]), ("People", [[*bram, "Use it here"], [*nets, "Use it here"]]))
            self.assertTrue(saw["people"]["link"].endswith("/wiki/People"), saw["people"]["link"])
        with self.subTest("a sentence goes into the box below the palette"):
            self.assertEqual(saw["wish"], ["Old Bram, a bald harbor master", True])
        with self.subTest("nothing is cut off on a phone"):
            self.assertTrue(saw["phone"])

    def test_a_script_lies_in_another_editor_and_comes_back_with_each_save(self):
        saw, _ = self.seen("with_other_editor.mjs")
        self.assertEqual(saw["errors"], [])
        self.assertTrue(saw["lent"]["same"])
        self.assertIn("Each time you save it there, it goes into the module and is compiled", saw["lent"]["told"])
        with self.subTest("each save there is one step here"):
            self.assertIn("Compiled, and in the module.", saw["saved"]["told"])
            self.assertEqual(saw["saved"]["undo"].partition(" (")[0], "Undo: The script greet, from the other editor")
        with self.subTest("a mistake stands below the script, with its line, and is told if something else is looked at"):
            self.assertRegex(" ".join(saw["broken"]), r"^Line \d+ ")
            self.assertEqual(saw["away"], "greet came from your other editor, and is compiled.")
        with self.subTest("what changes in the window goes there, Undo as well, and nothing is left of it in the end"):
            self.assertEqual((saw["follows"], saw["undone"], saw["ended"]), (True, True, True))

    def test_a_tile_gets_its_light_and_movement_with_the_mouse(self):
        def with_lamps(files):
            return files | {"module.ifo": test_haklist.with_haks(files["module.ifo"], "lamps")}
        saw, folder = self.seen("with_tile.mjs", before=with_lamps, haks={"lamps": test_smallgame.lit()})
        self.assertEqual(saw["errors"], [])
        tiles = {}
        for name in ("brushed", "clicked", "many", "undone"):
            hall = load_gff(read_module(folder / f"{name}.mod")["hall.are"])[0]
            tiles[name] = {(n % int(hall["Width"]), n // int(hall["Width"])): [int(tile[f"Tile_{field}"]) for field in ("MainLight1", "MainLight2", "SrcLight1", "AnimLoop1")] for n, tile in enumerate(hall["Tile_List"])}
        with self.subTest("the brush only points, and what the tile has stands at the right"):
            self.assertIn("Click on a tile, or drag over several", saw["hint"])
            self.assertEqual(saw["tile"], {"title": "Tile 1, 1", "tabs": ["Light", "Movement"], "fields": ["First main light", "Second main light", "First light for lamps or fires"], "undo": True})
        with self.subTest("a color is chosen from a board of eight hues, each from dark to bright, and has a name"):
            self.assertEqual(saw["board"], {"many": 32, "columns": 8, "names": ["none", "red"], "under": "red"})
            self.assertRegex(saw["red"]["undo"], "^Undo: Tile 1, 1, First main light: red")
            self.assertEqual((saw["red"]["now"], tiles["brushed"][1, 1][0]), ("red", 27))
            self.assertEqual([at for at, its in tiles["brushed"].items() if its[0] == 27], [(1, 1)])
        with self.subTest("as long as a tile is chosen the picture shows its light as players see it, for the bright one swallows it"):
            self.assertEqual(saw["light"], ["day", "work", "day", "work"])  # who wants it bright all the same gets it, and what isn't a tile is bright as before
        with self.subTest("the right mouse button on the ground offers the tile below it, and its wheel stops without the tick"):
            self.assertIn("Light and movement of this tile 2, 2", saw["menu"])
            self.assertEqual((saw["second"], tiles["clicked"][2, 2][3], tiles["clicked"][1, 1][3]), ("Tile 2, 2", 0, 1))
        with self.subTest("all from the chosen one to there get it at once, and Undo takes it from all of them"):
            self.assertIn("The same for all from the chosen one to here", saw["more"])
            self.assertEqual((saw["all"]["title"], saw["all"]["mixed"]), ("Tiles 1, 1 to 2, 2", "different"))
            self.assertEqual({at for at, its in tiles["many"].items() if its[0] == 19}, {(1, 1), (1, 2), (2, 2)})  # the fourth has a wall and no light
            self.assertEqual(tiles["undone"], tiles["clicked"])

    def test_a_tile_gets_another_look_with_a_click(self):
        def with_stones(files):
            return files | {"module.ifo": test_haklist.with_haks(files["module.ifo"], "stones")}
        saw, folder = self.seen("with_looks.mjs", before=with_stones, haks={"stones": test_smallgame.littered()})
        stone, tiles = len(test_smallgame.tiles()), {}
        for name in ("once", "twice", "four", "alone", "plain"):
            hall = load_gff(read_module(folder / f"{name}.mod")["hall.are"])[0]
            tiles[name] = {(n % int(hall["Width"]), n // int(hall["Width"])) for n, tile in enumerate(hall["Tile_List"]) if tile["Tile_ID"] == stone}
        self.assertEqual(saw["errors"], [])
        self.assertIn("as often as you like", saw["hint"])
        with self.subTest("a click shows the next look, and after the last one comes the first"):
            self.assertEqual((tiles["once"], tiles["twice"]), ({(1, 1)}, set()))
            self.assertRegex(saw["once"]["undo"], "^Undo: Another look of the tile")
        with self.subTest("with Shift all tiles between two. Beside the wall there is only one, and this is said"):
            self.assertEqual(tiles["four"], {(1, 1), (1, 2), (2, 2)})
            self.assertEqual(saw["four"]["told"], "No other tile fits on (2, 1): NOT changed")
        with self.subTest("where only one tile fits this is said, and nothing is changed"):
            self.assertEqual(saw["alone"]["told"], "No other tile fits on (4, 0): NOT changed")
            self.assertEqual((tiles["alone"], saw["alone"]["undo"]), (tiles["four"], saw["four"]["undo"]))
        with self.subTest("plain ones are those without the stone"):
            self.assertEqual(tiles["plain"], {(1, 2), (2, 2)})

    def test_a_thing_of_the_palette_is_seen_large_before_it_is_taken(self):
        """With the button at the end of its row, or V. The area is there again with the same button, and by itself when it is taken"""
        saw, _ = self.seen("with_large.mjs")
        self.assertEqual((saw["errors"], saw["before"]["title"], saw["before"]["held"]), ([], "Hall", ""))
        self.assertEqual((saw["large"]["title"], saw["large"]["held"], saw["large"]["hears"]), (saw["row"], "", True))  # a chest has no music
        self.assertEqual([saw[when]["seen"] for when in ("before", "large", "back", "key", "taken")], [-1, 0, -1, 0, -1])
        self.assertEqual((saw["back"], saw["key"]["title"]), (saw["before"], saw["row"]))
        self.assertEqual((saw["taken"]["title"], bool(saw["taken"]["held"])), ("Hall", True))
        self.assertEqual(saw["last"], "North Hall")  # and not the one where players begin

    def test_a_misspelled_word_is_said_below_its_field_and_in_the_check(self):
        """With the right word as a button. What the user says is right is never doubted again, and neither tags nor comments are looked at"""
        words = lambda text: gff.CExoLocString(gff.Dword(0xFFFFFFFF), {GenderedLanguage.from_id(0): text})

        def slips(files):
            root, form = load_gff(files["hall.git"])
            root["Creature List"][0] |= {"Description": words("The gaurd of the old tavren stands here."), "Tag": gff.CExoString("GAURD")}
            root["Placeable List"][0]["LocName"] = words("Old Swrod")
            root["Placeable List"][1]["LocName"] = words("Tresure")
            module, kind = load_gff(files["module.ifo"])
            module["Mod_Description"] = words(f"Here is {' '.join(test_spelling.COMMON)}.")  # else nobody knows which language it is in
            return files | {"hall.git": packed(root, form), "module.ifo": packed(module, kind)}
        saw, _ = self.seen("with_spelling.mjs", before=slips, around=lambda folder: {"AURORA_SPELLS": "1"})
        self.assertEqual(saw["errors"], [])
        self.assertEqual(saw["below"], [["Description", "gaurd? guardIt is right"], ["Description", "tavren? tavernIt is right"]])
        self.assertEqual((saw["righted"]["text"], saw["righted"]["below"]), ("The guard of the old tavren stands here.", saw["below"][1:]))
        self.assertIn("Undo", saw["righted"]["undo"])
        self.assertEqual(saw["kept"], saw["righted"]["text"])
        self.assertEqual(len(saw["found"]), 5, saw["found"])
        self.assertRegex(saw["found"][0], "^Spelling doubts 2 words")
        self.assertIn("Swrod, in the name: Old Swrod", saw["found"][1])
        self.assertEqual(saw["found"][2], "Meant: Sword? Put it right It is right")
        self.assertRegex(saw["after"][0], "^Spelling doubts 1 word[.]")
        self.assertIn("Swrod is Sword", saw["undo"])
        self.assertEqual(saw["none"], ["Spelling doubts no word that players read."])

    def test_many_of_a_thing_are_scattered_with_one_stroke(self):
        saw, folder = self.seen("with_scatter.mjs")
        self.assertEqual(saw["errors"], [])
        self.assertIn("With Shift, drag to scatter many.", saw["hint"])
        many = saw["stroke"][0]
        with self.subTest("Esc before it is let go"):
            self.assertEqual(saw["stopped"], [0, "", "put:placeable/plc_chest1"])
        with self.subTest("one stroke is one step"):
            self.assertGreater(many, 12)  # from where the button went down
            self.assertTrue(saw["said"].endswith(f": {many}"), saw["said"])
            self.assertEqual(saw["stroke"][1:], [f"Undo: {many} \u00d7 plc_chest1 scattered (Ctrl+Z)", ""])
        with self.subTest("each looks somewhere else, and none stands in another one"):
            there = load_gff(read_module(folder / "strewn.mod")["hall.git"])[0]["Placeable List"][-many:]
            self.assertGreater(len({round(float(one["Bearing"]), 2) for one in there}), many // 2)
            self.assertGreater(min(math.dist((a["X"], a["Y"]), (b["X"], b["Y"])) for n, a in enumerate(there) for b in there[:n]), 0.79)
        with self.subTest("it stays in the hand, and a click puts one there as before"):
            self.assertEqual((saw["held"], saw["click"], saw["quiet"]), ("put:placeable/plc_chest1", [1, "Undo: plc_chest1 put there (Ctrl+Z)"], [1, "Undo: plc_chest1 put there (Ctrl+Z)"]))
            self.assertEqual(saw["undone"], [0, ""])
        with self.subTest("where one stands no second one comes into it, and that is said"):  # the click did nothing, and nobody said why
            self.assertRegex(saw["where"], r"^plc_chest1: \d+\.\d, \d+\.\d$")
            self.assertEqual(saw["again"], [0, "plc_chest1 stands there already. A little beside it there is room for one more."])

    def test_triggers_and_encounters_are_drawn_corner_by_corner(self):
        saw, folder = self.seen("with_corners.mjs")
        mine = lambda name, kind: [one for one in saw[name]["lies"] if one["kind"] == kind][len([one for one in saw["first"]["lies"] if one["kind"] == kind]):]
        near = lambda some, those: self.assertTrue(len(some) == len(those) and all(min(abs(a - x) + abs(b - y) for a, b, *_ in some) < 0.2 for x, y in those), (some, those))
        with self.subTest("what comes next is got ready while nobody does anything, once, and never while they hold a button down"):
            self.assertEqual(saw["errors"], [])
            self.assertGreater(saw["ahead"]["hall"], 0)
            self.assertEqual(saw["ahead"], {"hall": saw["ahead"]["hall"], "held": 0, "wolves": 1, "again": 0, "programs": 0})  # what the graphics card needs for pale wolves was made while nobody clicked, too
        with self.subTest("a trigger is drawn with a click for each corner, and lies where they were"):
            self.assertIn("Click each corner of New Generic", saw["hint"])
            self.assertRegex(saw["back"], "^Corner 4: ")
            self.assertEqual(saw["close"], "Click: the outline is done")
            self.assertEqual(saw["trigger"]["undo"], "Undo: New Generic drawn (Ctrl+Z)")
            near(mine("trigger", "trigger")[0]["round"], saw["corners"])
        with self.subTest("what can't be is said while one draws, and nothing is made"):
            self.assertIn("The edges cross each other so", saw["crosses"])
            self.assertEqual((saw["wrong"]["told"], saw["wrong"]["undo"]), ("Its edges cross each other", saw["trigger"]["undo"]))
            self.assertEqual(saw["empty"]["held"], "put:encounter/nw_wolves")  # Esc takes half an outline away first
        with self.subTest("an encounter asks where its creatures appear"):
            self.assertRegex(saw["asks"], "^Now click where its creatures shall appear")
            made, = mine("encounter", "encounter")
            self.assertEqual((len(made["round"]), saw["encounter"]["undo"], saw["free"]["held"]), (3, "Undo: Wolves drawn (Ctrl+Z)", ""))
            near(made["spots"], [saw["come"]])
        with self.subTest("it gets other spots, or another outline, and the rest stays"):
            spots, shape = mine("spots", "encounter")[0], mine("shape", "encounter")[0]
            self.assertEqual(spots["round"], made["round"])
            near(spots["spots"], [saw["other"]])
            self.assertEqual(shape["spots"], spots["spots"])
            self.assertNotEqual(shape["round"], made["round"])
            self.assertEqual((len(shape["round"]), saw["shape"]["held"]), (3, ""))
        with self.subTest("a trigger is copied with its outline"):
            self.assertEqual([len(one["round"]) for one in mine("copied", "trigger")], [4, 4])
        with self.subTest("five steps back, and the module is as it was"):
            self.assertEqual((saw["undone"]["undo"], saw["undone"]["lies"]), ("", saw["first"]["lies"]))
            modules = Path((folder / "data" / "where.txt").read_text("utf-8"))
            self.assertEqual(read_module(modules / "yard_agent.mod"), read_module(modules / "yard.mod"))

    def test_a_phone_can_do_what_the_wide_window_can(self):
        saw, folder = self.seen("with_phone.mjs")
        with self.subTest("a finger meets every button, and no page is wider than the screen"):
            self.assertEqual(saw["errors"], [])
            self.assertEqual({name: page["faults"] for name, page in saw["pages"].items() if page["faults"]}, {})
            self.assertGreater(len(saw["pages"]), 9)
            self.assertEqual(saw["signs"], [])
        with self.subTest("one part fills the screen, and what is chosen in the tree leads to it"):
            self.assertEqual([saw["pages"][name]["part"] for name in ("area", "tree", "settings")], ["middle", "left", "right"])
            self.assertEqual(saw["folded"], {"part": "left", "fewer": True, "again": True})
            self.assertEqual((saw["thing"]["part"], saw["thing"]["names"]), ("middle", ["On Paper", "Hall", saw["thing"]["title"]]))
            self.assertEqual(saw["module"], "right")  # there is nothing of it to look at
        with self.subTest("the picture is drawn only while one sees it, and a slow one leaves half of the time to the page"):
            self.assertEqual(saw["unseen"], 0)
            self.assertGreater(saw["seen"], 0)
            self.assertTrue(saw["slow"][0] and saw["slow"][1] < 0.65, saw["slow"])
        with self.subTest("a tap shows it there, and nothing is written before the button"):
            self.assertEqual((saw["held"]["part"], saw["held"]["buttons"], saw["held"]["ready"]), ("middle", ["Put it here", "Turn left", "Turn right", "Many", "Stop"], False))
            self.assertEqual(saw["held"]["hint"], "Tap where plc_chest1 shall stand.")
            self.assertRegex(saw["shown"]["there"], r"^plc_chest1: -?\d+\.\d, -?\d+\.\d$")
            self.assertEqual((saw["shown"]["ready"], saw["shown"]["undo"]), (True, ""))
            self.assertRegex(saw["put"]["undo"], "^Undo: plc_chest1 put there")
            self.assertEqual((saw["put"]["ready"], saw["put"]["there"]), (False, ""))  # the next one waits for the next tap
        with self.subTest("two fingers turn it and come closer, one goes over the ground"):
            turned, larger = saw["pinched"]
            self.assertGreater(larger, 1.2)
            self.assertGreater(turned, 8)
            self.assertAlmostEqual(saw["went"][1], 0.5, delta=0.2)  # the ground goes with the finger
            self.assertLess(abs(saw["went"][0] - 1), 0.25)
            self.assertEqual(saw["looked"], "")
        with self.subTest("a finger moves what is chosen, and with a second one it stays where it was"):
            self.assertRegex(saw["moved"], "^Undo: .* moved to ")
            self.assertEqual((saw["second"]["undo"], saw["second"]["at"]), (saw["moved"], saw["second"]["was"]))
        with self.subTest("many stand along the way of a finger, but not with a second one, and a tap shows one as before"):
            self.assertEqual((saw["strewn"]["second"], saw["strewn"]["tap"]["more"], saw["strewn"]["tap"]["ready"]), (0, 0, True))
            self.assertRegex(saw["strewn"]["tap"]["there"], r"^plc_chest1: -?\d")
            self.assertGreater(saw["strewn"]["many"], 3)
            self.assertEqual((saw["strewn"]["said"], saw["strewn"]["there"]), (f"plc_chest1: {saw['strewn']['many']}", ""))
            self.assertRegex(saw["strewn"]["undo"], "^Undo: .* scattered")
        with self.subTest("the ground is painted with one finger, and all between with a button instead of Shift"):
            self.assertEqual(saw["brush"]["buttons"], ["All between", "Stop"])
            self.assertEqual(saw["brush"]["hint"], "Tap or drag. Two fingers turn the picture.")
            self.assertEqual(saw["unpainted"], saw["brush"]["undo"])
            self.assertRegex(saw["pool"], "^Undo: Water painted")
        with self.subTest("a building shows where it would stand, too"):
            self.assertRegex(saw["stairs"]["there"], r"^Stairs Down 1: tile \d+, \d+$")
            self.assertRegex(saw["stairs"]["undo"], "^Undo: Stairs Down 1 put there")
        with self.subTest("a trigger is drawn with taps and buttons"):
            self.assertEqual((saw["corners"]["hint"], saw["corners"]["buttons"]), ("Tap each corner of New Generic.", ["Done", "Take one back", "Stop"]))
            self.assertRegex(saw["trigger"]["undo"], "^Undo: New Generic drawn")
            self.assertEqual(saw["trigger"]["corners"], 3)
        with self.subTest("all of it is undone, and the module is as it was"):
            self.assertEqual(saw["undone"], "")
            modules = Path((folder / "data" / "where.txt").read_text("utf-8"))
            self.assertEqual(read_module(modules / "yard_agent.mod"), read_module(modules / "yard.mod"))
        with self.subTest("a wide window has nothing of it"):
            self.assertEqual(saw["wide"], {"left": [0, 104, 296, 696], "middle": [296, 104, 636, 696], "right": [932, 104, 348, 696], "bar": [0, 0, 1280, 46], "parts": False, "fingers": False,
                                           "hint": "Click where plc_chest1 shall stand. The keys , and . turn it. With Shift, drag to scatter many. Esc ends it."})

    def test_a_phone_has_the_bar_the_windows_and_the_sets(self):
        """What came later into the wide window alone: a bar that is cut at the edge, windows over all of it, and several things at once, for which a finger has no Ctrl"""
        saw, _ = self.seen("with_phone_windows.mjs", haks={"oak": {"oak_chest.utp": test_haklist.chest("Oak Chest")}})
        with self.subTest("a finger meets every button, and no window is wider than the screen"):
            self.assertEqual((saw["errors"], saw["bad"]), ([], ""))
            self.assertEqual({name: page["faults"] for name, page in saw["pages"].items() if page["faults"]}, {})
            self.assertEqual(set(saw["pages"]), {"ground", "file", "another", "earlier", "bring", "give", "pack", "folder", "haks", "new_area", "layers", "map", "way", "doors", "door", "sounds", "music", "bunch", "several", "many", "keep", "sets"})
        with self.subTest("the bar goes sideways under the finger, and a kind leads to its palette"):
            self.assertEqual((saw["bar"]["goes"], saw["bar"]["went"]), (True, True))
            self.assertLess(saw["bar"]["high"], 66)  # the picture needs the room
            self.assertEqual(saw["kinds"], {"placeable": "Search placeables (/)", "creature": "Search creatures (/)", "ground": "Search ground (/)"})
            self.assertEqual(saw["start"], ["Put it here", "Turn left", "Turn right", "Stop"])
        with self.subTest("what the picture shows is chosen over the picture"):
            self.assertEqual((saw["layers"], saw["hidden"]), (True, "Show (1 hidden)"))
        with self.subTest("a tap for each corner of a way, and the line below says how long it is"):
            self.assertEqual((saw["way"]["buttons"], saw["way"]["hint"]), (["Take one back", "Stop"], "Tap where the way begins, and each corner of it."))
            begins, one, both, back = saw["way"]["said"]
            self.assertRegex(begins, r"^Begins here: \d")
            self.assertRegex(one, r"^[1-9][\d.]* m\. Running: ")
            self.assertRegex(both, r"^[1-9][\d.]* m, all of it ")
            self.assertEqual(back, one)
        with self.subTest("to listen is not to take"):
            self.assertEqual(saw["heard"], {"part": "left", "hand": ""})
        with self.subTest("each tap adds one, and as a set they are put somewhere else with one tap and a button"):
            self.assertEqual((saw["prints"]["part"], saw["prints"]["head"]), ("left", "2 chosen"))
            self.assertRegex(saw["prints"]["how"], '^What you set below .*"Pick several"')
            self.assertEqual(saw["picked"], {"part": "left", "many": 3})
            self.assertRegex(saw["how"], 'come along.*"Pick several"')
            self.assertNotIn("Shift", saw["how"])  # a finger has none
            self.assertEqual(saw["held"], {"part": "middle", "several": "false"})
            self.assertEqual((saw["put"]["more"], saw["undone"]), (3, 0))
            self.assertIn("The yard put there", saw["put"]["undo"])

    def test_a_phone_finds_files_and_chooses_from_lists(self):
        saw, _ = self.seen("with_phone_lists.mjs", before=lambda files: files | {"module.ifo": test_haklist.with_haks(files["module.ifo"], "oak")}, haks={"oak": {"oak_song.nss": b"// of oak\r\nvoid main() { }\r\n"}})
        with self.subTest("a finger meets every button, and no window is wider than the screen"):
            self.assertEqual((saw["errors"], saw["bad"]), ([], ""))
            self.assertEqual({name: page["faults"] for name, page in saw["pages"].items() if page["faults"]}, {})
            self.assertEqual(set(saw["pages"]), {"files", "read", "model", "options", "script", "pieces", "chosen", "scripts", "foreign", "text"})
            self.assertGreaterEqual(saw["link"], 43.5)
        with self.subTest("what a tap brings is seen at once, although it stands below the list"):
            self.assertEqual((saw["song"], saw["chest"]), ([1, 1, "// of oak\nvoid main() { }\n"], [1, 1]))
            self.assertEqual((saw["piece"], saw["condition"], saw["answer"]), (1, 1, [1, 1]))
            self.assertEqual(saw["made"], ["middle"] * 3)  # a script that was made from the tree, a copy of one of the game, and a conversation
        with self.subTest("and it works as in a wide window"):
            self.assertEqual((saw["web"], saw["grows"]), ("it never looks on the web, and doesn't ask", True))

    def test_a_browser_that_cannot_draw_for_a_moment_shows_the_area_later(self):
        saw, _ = self.seen("with_undrawn.mjs")
        self.assertEqual((saw["errors"], saw["shown"], saw["notice"]), ([], "area:hall", False))
        self.assertIn("Your browser can't draw at this moment", saw["says"])
        self.assertTrue(saw["tries"])  # and before that a part of the page didn't come: it was loaded anew by itself

    def test_the_window_goes_on_when_its_engine_dies(self):
        saw, _ = self.seen("with_fallen.mjs")
        self.assertEqual((saw["errors"], saw["engine"]), ([], {"another": True, "asked": True, "module": "yard"}))
        self.assertRegex(saw["undo"], "^Undo: plc_chest1 put there")

    def test_a_step_during_which_the_engine_dies_leaves_nothing_at_work(self):
        saw, _ = self.seen("with_dying.mjs")
        self.assertEqual(saw["errors"], [])
        (_, first), (_, second), (_, third) = saw["after"]
        self.assertEqual(second, ["1 They Welcome! A bed?", *first[1:], f"1.{len(first)} Player Said at choices/lines"])  # it was written before the engine died. Of the first one nobody knows, for it died over just that
        self.assertEqual(third, [*second, f"1.{len(second)} Player Said at settings/"])

    def test_two_areas_beside_each_other_are_worked_in_together(self):
        """The second picture is this page once more in a frame. What is chosen, held or kept in one is so in the other, and each step is one for Undo"""
        saw, _ = self.seen("with_beside.mjs")
        self.assertEqual(saw["errors"], [])
        two = {"left": "North Hall", "right": "Hall"}
        self.assertEqual(saw["two"], two | {"settings": "North Hall", "here": False, "there": False})
        self.assertEqual(sorted(saw["list"]), ["Hall *", "North Hall"])
        self.assertLessEqual(two.items(), saw["sign"].items())
        self.assertEqual((saw["sign"]["here"], saw["sign"]["there"]), (False, True), "the buttons for a thing stand below the picture that it is in")
        self.assertEqual(saw["whole"], two | {"settings": "Hall", "here": False, "there": False})
        self.assertEqual((saw["chest"]["left"], saw["chest"]["right"], saw["chest"]["here"], saw["chest"]["there"]), ("North Hall", "Hall", False, True))
        had = saw["many"]
        self.assertEqual(saw["copied"], had | {"north_hall": had["north_hall"] + 1})
        self.assertEqual(saw["put"], saw["copied"] | {"hall": had["hall"] + 1})
        self.assertEqual(saw["undone"], saw["copied"])
        self.assertEqual((saw["swapped"]["left"], saw["swapped"]["right"]), ("Hall", "North Hall"))
        self.assertEqual((saw["one"]["left"], saw["one"]["right"], saw["wide"]), ("Hall", "", 100))

    def test_a_hall_gets_another_tileset_from_a_list(self):
        """The one in which most of it stays is the first in the list, and all that stands in the hall stays there"""
        usual = test_smallgame.world().files
        old = re.search(rb"UnlocalizedName=(.+)", usual["tkeep.set"])[1].strip()
        other = {name.replace("tkeep", "tnewk"): data.replace(b"UnlocalizedName=" + old, b"UnlocalizedName=New Keep").replace(b"TKEEP", b"TNEWK") for name, data in usual.items() if name.startswith("tkeep")}
        saw, _ = self.seen("with_tilesets.mjs", before=lambda files: files | {"module.ifo": test_haklist.with_haks(files["module.ifo"], "newer")}, haks={"newer": other})
        self.assertEqual(saw["errors"], [])
        self.assertEqual((saw["before"], saw["after"], saw["back"]), ("Keep", "New Keep", "Keep"))
        self.assertEqual(saw["first"], ["New Keep", "Nearly all of it stays \u00b7 tnewk"])
        self.assertIn("Tileset", saw["undo"])
        self.assertEqual(saw["things"], "10")

    def test_the_heights_of_an_area_are_written_into_a_table(self):
        """Two terraces in one step. A number that no tile has changes nothing, and what was written is still there"""
        with mock.patch.dict(os.environ):  # it sets up a made-up game of its own, and this window has one already
            import test_growing

        def moor(files):
            return files | {"module.ifo": test_haklist.with_haks(files["module.ifo"], "hills"), "hall.are": test_growing.area(6, 6)["home.are"]}
        saw, _ = self.seen("with_levels.mjs", before=moor, haks={"hills": {"thill.set": test_growing.base.hill_set()} | test_growing.hill_models()})
        self.assertEqual(saw["errors"], [])
        flat = ["0 0 0 0 0 0 0"] * 7
        self.assertEqual((saw["flat"], saw["back"], saw["stands"]), (flat, flat, []))
        self.assertIn("One more is 5 m higher", saw["says"])
        self.assertEqual(saw["marked"], 2)
        self.assertIn("the height of 2 corners", saw["undo"])
        hill = ["0 0 0 0 0 0 0", "0 0 0 0 0 0 0", "0 0 1 1 1 0 0", "0 0 1 2 1 0 0", "0 0 1 1 1 0 0", "0 0 0 0 0 0 0", "0 0 0 0 0 0 0"]
        self.assertEqual(saw["hill"], hill)
        self.assertEqual(saw["beside"], "Height at 3 from the west and 3 from the south")
        self.assertEqual(saw["steep"], ["3 3", "4 3"])
        self.assertIn("No tile is as steep as that", saw["refused"])
        self.assertEqual(saw["kept"], [*hill[:3], "0 0 1 1 5 0 0", *hill[4:]])

    def test_several_people_see_who_works_where(self):
        """A list in a folder that all of them reach: each writes a file of their own, and nothing of it is a step in the module"""
        shared = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="by_hand_", ignore_cleanup_errors=True))).resolve()
        (shared / "who works where").mkdir()
        (shared / "who works where" / "Ben.txt").write_text("The Hall: Ben, since 2026-12-01\nHarbor: Ben, since 2026-12-02\n", "utf-8")
        with mock.patch.dict(os.environ, AURORA_ALSO_IN=str(shared)):
            saw, _ = self.seen("with_crew.mjs", str(shared))
        self.assertEqual(saw["errors"], [])
        self.assertEqual(saw["alone"][0], [])
        self.assertNotIn("I work here", saw["alone"][1])  # there is nobody to tell yet
        ben = [["Harbor", "Ben, since 2026-12-02. It is not in your module yet"], ["The Hall", "Ben, since 2026-12-01", "Go there"]]
        self.assertEqual(saw["first"], ben)
        self.assertEqual(saw["ben"], [["area:hall", "Ben", "At work here: Ben since 2026-12-01", False]])
        self.assertIn("Ben since 2026-12-01. What both of you change there has to be decided later", saw["asked"])
        self.assertEqual(saw["both"][0][1:3], ["you, Ben", "At work here: You since today, and Ben since 2026-12-01"])
        self.assertEqual(saw["list"], [["Hall", "You, since today", "Go there", "I am done"], *ben])
        self.assertEqual(saw["done"], [ben, saw["ben"]])
        self.assertIn("Ben works on The Hall, since 2026-12-01. What both of you change there has to be decided later", saw["told"])
        self.assertNotIn("Tell the user", saw["told"])
        self.assertIn("Tag", saw["changed"])
        self.assertEqual(saw["undo"], saw["changed"])  # who works where is no step in the module
        self.assertEqual((shared / "who works where" / "Anna.txt").read_text("utf-8"), "")

    def test_a_face_is_shaped_with_sliders_while_one_sees_it(self):
        """And with fingers on a phone. What is kept is what an agent would have said in words"""
        for phone in ((), ("phone",)):
            saw, _ = self.seen("with_slides.mjs", *phone)
            with self.subTest(phone or "a window"):
                self.assertEqual(saw["errors"], [])
                self.assertEqual({page: its["faults"] for page, its in saw["pages"].items() if its["faults"]}, {})
                self.assertEqual((saw["title"], sum(many for _, many in saw["parts"])), ("Shape the face: Ada", len(saw["first"])))
                self.assertGreater(len(saw["first"]), 25)
                self.assertEqual(sorted(saw["said"]), ["+70", "-40"])
                self.assertEqual(len({*saw["looks"].values()}), 5, saw["looks"])  # each pull, each turn and each person looks different
                self.assertEqual((saw["back"], saw["left"]), (saw["first"], [False, ""]))  # who leaves it has changed nothing
                self.assertEqual((saw["kept"][1], saw["told"]), ("", ""))
                self.assertRegex(saw["kept"][0], "^Undo: Another face: Ada")
                self.assertEqual({key: value for key, value in saw["again"].items() if value != saw["first"][key]}, {"jaw": 70})  # it goes on where it was

    def test_what_somebody_does_all_day_is_chosen_from_a_list(self):
        """And with fingers on a phone. Only what fits the deed is asked"""
        for phone in ((), ("phone",)):
            saw, folder = self.seen("with_chores.mjs", *phone)
            with self.subTest(phone or "a window"):
                self.assertEqual((saw["errors"], saw["told"], saw["left"]), ([], "", ""))  # who leaves it has changed nothing
                self.assertEqual({page: its["faults"] for page, its in saw["pages"].items() if its["faults"]}, {})
                self.assertEqual((saw["title"], saw["first"]), ("What they do: Ada", {"day": "talk", "place": "", "night": ""}))
                self.assertEqual(saw["headings"], ["What the game can show", "Movements that this toolset brings along"])
                self.assertEqual(saw["asked"], {"patrol": ["day", "from", "to", "night"], "sit": ["day", "seat", "night"], "own:hammer": ["day", "place", "night", "gives"], "work": ["day", "place", "night"],
                                                "night": ["day", "place", "night", "bed"]})
                self.assertRegex(saw["undo"], "^Undo: Ada: work at something by day, sleep at night")
                self.assertRegex(saw["missed"], "^NOT as said: no free seat for Ada")
                self.assertEqual({name: value for name, value in saw["again"].items() if name in ("day", "night")}, {"day": "work", "night": "sleep"})
                ada = load_gff(read_module(Path((folder / "data" / "where.txt").read_text("utf-8")) / "yard_agent.mod")["hall.git"])[0]["Creature List"][0]
                self.assertEqual({str(one["Name"]): str(one["Value"]) for one in ada["VarTable"] if str(one["Name"]).startswith("AU_DO")}, {"AU_DO": "stand", "AU_DO_N": "sleep"})

    def test_somebody_is_made_from_words_without_an_agent(self):
        saw, folder = self.seen("with_words.mjs")
        people = saw["begins"]["people"]
        with self.subTest("what is wanted hangs at the mouse, and nothing is made yet"):
            self.assertEqual(saw["errors"], [])
            self.assertEqual((saw["held"]["hint"], saw["held"]["undo"]), ("Click where that shall be. Esc ends it.", ""))
        with self.subTest("the page shows her in the window first, and changes her as they say"):
            self.assertEqual([(saw[when]["front"], saw[when]["people"], saw[when]["undo"]) for when in ("shown", "changed")], [(True, people, "")] * 2)
            self.assertIn("Mirna", saw["shown"]["says"])
            self.assertEqual(saw["shown"]["asks"], "What should be different?")  # there is no agent who would hear it
        with self.subTest("their click makes her, and she is chosen"):
            self.assertEqual((saw["made"]["front"], saw["made"]["people"]), (False, [*people, "Mirna"]))
            self.assertRegex(saw["made"]["undo"], "^Undo: .*Mirna")
            self.assertIn("Race: Elf", saw["made"]["fields"])
            self.assertEqual(saw["made"]["told"].count("Mirna"), 1, saw["made"]["told"])  # the last word about her, and nothing that one sees
        with self.subTest("one step back, and the module is as it was"):
            self.assertEqual((saw["undone"]["people"], saw["undone"]["undo"]), (people, ""))
            self.assertRegex(saw["undone"]["told"], "^Undone: ")
            modules = Path((folder / "data" / "where.txt").read_text("utf-8"))
            self.assertEqual(read_module(modules / "yard_agent.mod"), read_module(modules / "yard.mod"))
        with self.subTest("that yes was for her alone: what they say next is shown first again"):
            self.assertEqual((saw["next"]["front"], saw["next"]["undo"]), (True, ""))
        with self.subTest("a word that nobody understood is named"):
            self.assertEqual(saw["next"]["told"], "Not used: 'zorblax'.")
        with self.subTest("and whoever they had not wanted isn't made with it"):
            self.assertEqual((saw["table"]["front"], saw["table"]["people"]), (False, people))
            self.assertIn("long table", saw["table"]["undo"])

    def test_the_check_mends_what_it_finds(self):
        """A click on Mend it is one step, and Undo takes it back. What would lose something is asked first"""
        def twins(files):
            eva = load_gff(files["hall.git"])[0]["Creature List"][0]
            eva["Tag"] = gff.CExoString("EVA")
            return files | pieces.also(files, "hall", "Creature List", eva)
        saw, folder = self.seen("with_check.mjs", before=twins)
        with self.subTest("two people on one spot are found, with what mends that"):
            self.assertEqual(saw["errors"], [])
            self.assertEqual(saw["together"][0], saw["together"][1])
            said = [words for tag, look, words in saw["found"] if "a step aside" in words]
            self.assertEqual(said, ["Mend: one of them takes a step aside. | Mend it"])
        with self.subTest("only a part of the list, and that as a text"):
            self.assertEqual((saw["again"], saw["none"]), (saw["all"], []))
            self.assertEqual([one.split()[0] for one in saw["only"]], ["H4", "hint", "mend"])
            name, text = saw["text"]
            self.assertEqual(name, "On Paper, check.txt")
            self.assertRegex(text, r"^On Paper, .+\r\n\r\nThis toolset .+\r\n\r\n[^\r]+:\r\n- Two stand on one and the same spot[^\r]*\r\n    Mend: one of them takes a step aside\.\r\n")
            self.assertNotIn("Mend it", text)
        with self.subTest("only the area that is shown, looked at closely"):
            self.assertEqual(saw["closer"][:2], ["true", ["A close look at Hall", "This toolset"]])
            self.assertRegex(saw["closer"][2], r"^6 x 6 tiles, 60 x 60 m\. ")
            self.assertGreater(saw["closer"][3], 0)
        with self.subTest("a click mends it, and the check looks again"):
            self.assertNotEqual(*saw["mended"]["spot"])
            self.assertNotIn("a step aside", str(saw["mended"]["found"]))
            self.assertRegex(saw["mended"]["undo"], r"^Undo: Mend: Two stand on one and the same spot")
        with self.subTest("and one step back"):
            self.assertEqual(saw["undone"], {"spot": saw["together"], "stale": "Changed since then."})
        with self.subTest("what loses something asks first, and No changes nothing"):
            self.assertIn("Old.dlg is cut off. It goes out of the module.", saw["asked"])
            self.assertEqual(saw["no"], {"open": False, "spot": saw["together"]})
        with self.subTest("who is put into a wall stands beside it, and the page says so and shows it"):
            x, y = map(float, saw["walled"]["spot"])
            self.assertRegex(saw["walled"]["told"], rf"^MOVED \w+ from \(0\.5, [\d.]+\) to \({x:g}, {y:g}\) m in hall: nobody can stand on the ground there\.$")
            self.assertEqual(float(saw["walled"]["box"]), x)

    def test_a_name_gets_its_color_with_a_click(self):
        """Nobody has to type a sign for a color. What is marked gets it, all of it if nothing is marked, and below the box stands what players will see"""
        texts = ["<emote>*nods <red>hard</red>*</emote> <FirstName>, <#f80>ember</#f80>s 3 < 4", "<Gold>Hilda</gold>, <grey>old</grey>", "<gold>open to the end", "an end </gold> of nothing", "plain", "<quest>two\nlines</quest>"]
        saw, folder = self.seen("with_colors.mjs", json.dumps(texts))
        with self.subTest("the page reads colors as the engine does"):
            self.assertEqual(saw["shown"], [colortext.shown(text) for text in texts])
        with self.subTest("only what players read has colors, in one line beside its name"):
            self.assertEqual((saw["plain"]["seen"], saw["buttons"]["lines"], saw["buttons"]["tag"]), (None, 1, False))
            self.assertEqual(saw["buttons"]["names"], ["Language of the text", "red", "orange", "gold", "green", "blue", "purple", "pink", "gray", "More colors and styles", "No color"])
        with self.subTest("a marked word gets a color, and then another one"):
            self.assertEqual(saw["word"], {"box": "The <blue>iron</blue> chest", "marked": "iron", "there": True, "seen": [["The ", ""], ["iron", "rgb(112, 164, 254)"], [" chest", ""]]})
            self.assertEqual((saw["again"]["box"], saw["again"]["marked"]), ("The <gold>iron</gold> chest", "iron"))
            self.assertEqual(saw["named"], {"undo": "Undo: Chest, Name: The iron chest (Ctrl+Z)", "tree": "The iron chest", "now": "The <gold>iron</gold> chest"})
        with self.subTest("a style from the list, in a description"):
            self.assertEqual((saw["warning"]["box"], saw["warning"]["seen"][-1]), ("It hums. <warning>Do not open it!</warning>", ["Do not open it!", "rgb(254, 96, 80)"]))
            self.assertEqual((saw["described"]["undo"], saw["described"]["now"]), ("Undo: The iron chest, Description: It hums. Do not open it! (Ctrl+Z)", "It hums. <warning>Do not open it!</warning>"))
        with self.subTest("without a color again"):
            self.assertEqual((saw["off"]["box"], saw["off"]["seen"], saw["bare"]), ("The iron chest", None, "The iron chest"))
        with self.subTest("the journal"):
            self.assertEqual(saw["entry"][0], [10, "Kill the <green>rats</green>.", False, {"in": {}}])
        with self.subTest("the module has the game's own signs"):
            chest = load_gff(read_module(next(Path((folder / "data" / "where.txt").read_text("utf-8")).glob("yard_agent.mod")))["hall.git"])[0]["Placeable List"][0]
            self.assertIn(colortext.sign(colortext.STYLES["warning"]) + "Do not open it!</c>", str(next(iter(chest["Description"].entries.values()))))

    def test_a_whole_area_and_a_blueprint_are_copied_and_taken_away(self):
        saw, folder = self.seen("with_areas.mjs")
        begins = saw["begins"]
        things = begins["areas"][0][2]
        with self.subTest("another area like it stands there under the name they gave it, and is shown"):
            self.assertEqual(saw["errors"], [])
            self.assertEqual(saw["offered"], ["Another one like Hall", "Hall 2"])
            self.assertEqual((saw["copied"]["at"], saw["copied"]["areas"]), ("area:north_hall", [["hall", "Hall", things], ["north_hall", "North Hall", things]]))
            self.assertEqual(saw["copied"]["undo"], "Undo: Hall copied, as North Hall (Ctrl+Z)")
        with self.subTest("before it goes it is asked for, with what is in it"):
            self.assertRegex(saw["asked"], rf"(?s)^Take North Hall away\?.*All that is in it goes along: {things} things\..*Undo brings it back\.")
            self.assertEqual((saw["gone"]["at"], saw["gone"]["areas"], saw["gone"]["undo"]), ("area:hall", begins["areas"], "Undo: North Hall taken away (Ctrl+Z)"))
        with self.subTest("a blueprint, too, without a question"):
            self.assertEqual(saw["like"], ["Another one like Ada", "Ada 2"])
            self.assertEqual((saw["second"]["at"], sorted(saw["second"]["people"])), ("blueprint:eda.utc", sorted([*begins["people"], ["eda.utc", "Eda"]])))
            self.assertEqual((saw["less"]["people"], saw["less"]["undo"]), (begins["people"], "Undo: Eda taken away (Ctrl+Z)"))
        with self.subTest("and one is made of who stands there"):
            self.assertEqual(saw["turned"], ["Ada, into the palette", "Ada"])
            self.assertEqual((saw["captain"]["at"], saw["captain"]["undo"]), ("blueprint:captain_ada.utc", "Undo: Ada into the palette, as Captain Ada (Ctrl+Z)"))
        with self.subTest("five steps back, and the module is as it was"):
            self.assertEqual((saw["undone"]["undo"], saw["undone"]["areas"], saw["undone"]["people"]), ("", begins["areas"], begins["people"]))
            modules = Path((folder / "data" / "where.txt").read_text("utf-8"))
            self.assertEqual(read_module(modules / "yard_agent.mod"), read_module(modules / "yard.mod"))

    def test_a_conversation_is_written_line_by_line_and_played_through(self):
        saw, folder = self.seen("with_talks.mjs")
        with self.subTest("it begins with its first line, and whoever is chosen says it"):
            self.assertEqual(saw["errors"], [])
            self.assertEqual([saw["asked"][0], saw["asked"][2]], ["Ada", "ADA"])
            self.assertEqual((saw["begun"]["lines"], saw["begun"]["undo"]), (["1 | Welcome! A bed?"], "Undo: New conversation The bed (Ctrl+Z)"))
            self.assertEqual(saw["rests"], 0)  # the area isn't drawn while nobody can see it
        with self.subTest("a line is typed where it will stand, and is chosen then"):
            self.assertEqual((saw["answer"]["lines"][1:], saw["answer"]["at"]), (["1.1 | Yes."], "line:the_bed.dlg/1.1"))
            self.assertEqual(saw["typed"]["lines"], ["1 | Welcome! A bed?", "1.1 | Yes.", "1.1.1 | Sleep well.", "1.2 | No."])
            self.assertEqual(saw["typed"]["undo"], "Undo: the_bed, a line after 1.1 (Ctrl+Z)")
        with self.subTest("a marked line is found again, and keeps its mark where it goes"):
            self.assertEqual(saw["marked"], [["Sleep well.", "No."], "1.1.1", "1.1", ["No.", "Sleep well."], ["Sleep well."]])
            self.assertEqual(saw["follows"], [["1.1"], ["1.1.1"], ["1.1"]])  # by what stands below it, though both say nothing; with other words; and one that is gone
        with self.subTest("what is below a line is folded, with its button and with the keys"):
            self.assertEqual(saw["folded"], ["1 true", "1.1 false 1 line below", "1.2"])
            self.assertEqual((saw["unfolded"], saw["closed"]), (["1 true", "1.1 true", "1.1.1", "1.2"], ["1 false 3 lines below"]))
        with self.subTest("it moves, is copied and goes, and one is chosen all the time"):
            self.assertEqual((saw["up"]["lines"][1:], saw["up"]["at"]), (["1.1 | No.", "1.2 | Yes.", "1.2.1 | Sleep well."], "line:the_bed.dlg/1.1"))
            self.assertEqual((saw["copied"]["lines"][4:], saw["copied"]["at"]), (["1.3 | Yes.", "1.3.1 | Sleep well."], "line:the_bed.dlg/1.3"))
            self.assertEqual((saw["less"]["lines"], saw["less"]["at"]), (saw["up"]["lines"], "line:the_bed.dlg/1.2"))
        with self.subTest("a line leads to one that stands somewhere else, and of that only its way can be set there"):
            self.assertIn("Copy", saw["link"])
            self.assertIn("1.1.1 | Sleep well. | goes on at 1.2.1", saw["linked"]["lines"])
            self.assertEqual(saw["only"][0], ["Text Appears When"])
            self.assertIn("It only leads to line 1.2.1.", saw["only"][1])
        with self.subTest("a name that the game fills in stands where the cursor was, and below it what a player reads"):
            self.assertEqual(saw["named"], ["Sleep well, <sir/madam>!", 23, "Sleep well, madam!", ["Names", "their first name", "Sir or Madam", "sir or madam", "evening or morning", "the hour"], True])
        with self.subTest("its words are set at the right, with their colors in the tree"):
            self.assertEqual([one for one in saw["words"]["lines"] if one.startswith("1.2.1")], ["1.2.1 | Sleep well!"])
            self.assertRegex(saw["words"]["color"], r"^rgb\(\d+, \d+, \d+\)$")
        with self.subTest("it is played through, with the keys, too"):
            self.assertEqual(saw["far"], ["Play", 8])  # its button keeps its place at the right end
            self.assertEqual(saw["play"][0], ["Ada", "Welcome! A bed?", "No.", "Yes."])
            self.assertEqual(saw["play"][1][:3], ["No.", "Ada", "Sleep well!"])
            self.assertEqual(saw["after"]["at"], "line:the_bed.dlg/1.2.1")  # what was said last is what one may want to change
        with self.subTest("the whole of it goes, and who still asks for it is said"):
            self.assertTrue(saw["gone"]["left"])
            self.assertRegex(saw["gone"]["told"], "LOOK: .*still ask")
        with self.subTest("a quest begins with its name and what the journal says first"):
            self.assertRegex(saw["quest"]["at"], "^quest:")
            self.assertEqual(saw["quest"]["entry"], "Find the miller.")
        with self.subTest("a new faction begins like another one, and is chosen then"):
            self.assertEqual(saw["side"], ["The Millers", ""])
            self.assertEqual(saw["stays"], 0)  # it goes with a click, and those of the game stay
        with self.subTest("all of it is undone, and the module is as it was"):
            self.assertTrue(saw["undone"])
            modules = Path((folder / "data" / "where.txt").read_text("utf-8"))
            self.assertEqual(read_module(modules / "yard_agent.mod"), read_module(modules / "yard.mod"))

    def test_a_script_is_written_compiled_and_mended(self):
        def tower(files):
            code = {"tower": '#include "inc_bell"\n\nint Bells();\n\nvoid main()\n{\n    int nBells = Bells();\n    // Ring() is said here\n    Ring(nBells);\n    Deep();\n}\n\nint Bells()\n{\n    return 3;\n}\n',
                    "inc_bell": '#include "inc_deep"\n\nvoid Ring(int nTimes);\n\nvoid Ring(int nTimes)\n{\n    SpeakString("Ding");\n}\n', "inc_deep": 'void Deep()\n{\n    SpeakString("Dong");\n}\n'}
            return files | {f"{name}.nss": text.replace("\n", "\r\n").encode() for name, text in code.items()}

        saw, folder = self.seen("with_scripts.mjs", before=tower)
        with self.subTest("F12 goes to where a name comes from, also through the scripts that are taken in, and back"):
            self.assertEqual(saw["leads"][:5], ["tower.nss 13", "tower.nss 7", "inc_bell.nss 5", "tower.nss 9", "inc_deep.nss 1"])
            self.assertRegex(saw["leads"][5], r"^The game itself has it: void SpeakString\(string ")
            self.assertTrue(saw["leads"][6])
        with self.subTest("it begins with what every such script has"):
            self.assertEqual(saw["errors"], [])
            self.assertEqual((saw["begun"]["code"], saw["begun"]["faults"]), ("void main()\n{\n    \n}\n", []))
            self.assertEqual(saw["begun"]["undo"], "Undo: New script ring_bell (Ctrl+Z)")  # and it is no agent's, so it has no line that says so
        with self.subTest("the names of the game are offered, and what a function wants stands above"):
            self.assertIn("SpeakString", saw["offered"])
            self.assertRegex(saw["help"], r"^void SpeakString\(string ")
            self.assertEqual(saw["typed"]["code"], 'void main()\n{\n    SpeakString("Ding")\n}\n')
        with self.subTest("what doesn't compile is saved all the same, and says where it is wrong"):
            self.assertRegex(saw["wrong"]["faults"][0], r"(?s)^Line 4 No semicolon after expression.*missing ;")
            self.assertEqual((saw["wrong"]["wrong"], saw["marked"]), (["4"], "}"))
            self.assertIn("does not compile yet", saw["wrong"]["told"])
        with self.subTest("it goes into the module when somebody goes on to something else"):
            self.assertIn('SpeakString("Ding");', saw["left"]["code"])
            self.assertEqual(saw["left"]["undo"], "Undo: The script ring_bell (Ctrl+Z)")
        with self.subTest("a line of a talk gets a script of its own that asks something"):
            self.assertEqual(saw["asks"], "1")
            self.assertIn("int StartingConditional()", saw["condition"]["code"])
            self.assertIn("Ada: asked before a line", saw["hangs"])
            self.assertEqual(saw["found"], "SpeakString")
        with self.subTest("a script is tried at once, and another answer to its question changes what it does"):
            self.assertEqual(saw["tried"], [["It answers FALSE: a line with this condition is left out", "Whoever has this script says: Who goes there?"], ["Is it night?"]])
            self.assertEqual(saw["wide"], [0, 0])  # what is said begins where all others do: it was squeezed into the narrow column of the seconds, by the rules of another list with the same class
            self.assertEqual((saw["other"][0], saw["shut"]), ("It answers TRUE: a line with this condition is shown", True))
        with self.subTest("a word is found and replaced, in one step for all of them, and lines become a comment"):
            self.assertEqual((saw["finds"], saw["nexts"], saw["one"]), ("2", "2 of 2", 'Greet("dong"); Say("dong");'))
            self.assertEqual((saw["all"], saw["back"]), ('Hail("dong"); Say("dong");'.replace("dong", "ding"), 'Greet("dong"); Say("dong");'))
            self.assertEqual(saw["remark"], ["// a();\n    // b();", "a();\n    b();"])
        with self.subTest("a marked line keeps its mark when lines come in above it, and paper gets only the script"):
            self.assertEqual((saw["marks"], saw["leaps"]), ([["2", "4"], ["3", "5"], ["5"]], [2, 4]))
            self.assertEqual(saw["paper"], ["may_leave\nzero();\none();\ntwo();\nthree();\nfour();", False, "rgb(255, 255, 255)", True])
        with self.subTest("one goes, and all of it is undone"):
            self.assertTrue(saw["gone"] and saw["undone"])
            modules = Path((folder / "data" / "where.txt").read_text("utf-8"))
            self.assertEqual(read_module(modules / "yard_agent.mod"), read_module(modules / "yard.mod"))

    def test_a_conversation_is_played_with_the_scripts_behind_its_lines(self):
        saw, _ = self.seen("with_played.mjs", before=sells)
        self.assertEqual(saw["errors"], [])
        with self.subTest("they say what they would say, and an answer that is hidden stands below with the reason"):
            self.assertEqual(saw["first"][:5], ["Ada", "Welcome! A bed? It is 60 gold.", "Yes, here you are.", "No, thank you.", "The same bed as last time! was_here says no"])
        with self.subTest("what an answer does stands there, and is still true at the next line"):
            self.assertEqual(saw["paid"][:3], ["Yes, here you are.", "Ada", "Up the stairs, second door. Sleep well!"])
            self.assertEqual(saw["paid"][3:6], ["The player loses 60 gold, and Ada has it now", "Ada remembers BEDS = 1", "2 s Ada says: Fresh sheets for the guest!"])
        with self.subTest("who has less gold can't buy it"):
            self.assertIn("Yes, here you are. has_gold says no", saw["poor"])
        self.assertTrue(saw["back"].startswith("line:talk.dlg/1"))

    def test_somebody_looks_at_a_thing_of_the_bag_and_uses_it(self):
        sys.path.append(str(ENGINE / "libraries" / "writs"))
        import shelf
        if not shelf.SHELF:
            shelf.load()
        import writbook
        import writing

        def with_a_book(files):
            files = plays(files)
            root, form = load_gff(files["hall.git"])
            root["Placeable List"][0]["ItemList"] = gff.List([gff.Struct(0, InventoryRes=gff.ResRef(writbook.BOOK), TemplateResRef=gff.ResRef(writbook.BOOK))])
            files["hall.git"] = packed(root, form)
            root, form = load_gff(files["module.ifo"])
            root["Mod_OnActvtItem"] = gff.ResRef(writing.SCRIPT)
            files["module.ifo"] = packed(root, form)
            texts = writing.script_files() | test_smallgame.functions()  # its functions have other numbers than those of the game
            ready = {f"{name}.ncs": Compiler(texts.get, debug_info=False).compile(f"{name}.nss")[0] for name in ("au_writ", "au_writ_if")}
            return files | writing.script_files() | ready | {f"{writbook.TALK}.dlg": writbook.talk_of_all([]), f"{writbook.BOOK}.uti": writbook.thing(writbook.BOOK, writbook.BOOK_TAG, "Book of Writs", "All stands in it.", "", writbook.BOOKS, writbook.GILDED, uses=True)}
        saw, _ = self.seen("with_play_bag.mjs", before=with_a_book)
        self.assertEqual(saw["errors"], [])
        self.assertEqual(saw["puts"], ["Chest", "It is empty.", "Your bag", "Book of Writs", "Put in", "Close"])
        self.assertEqual((saw["bag"], saw["looks"], saw["away"]), (["Book of Writs Use Look"], ["Book of Writs Use Put away", "All stands in it."], ["Book of Writs Use Look"]))
        self.assertEqual(saw["reads"][1:], ["Its pages are empty: you have no writ at the moment.", "Close the book."])

    def test_somebody_uses_a_thing_of_the_bag_on_themselves_and_on_the_ground(self):
        import whole

        def with_dust(files):
            files = plays(files)
            root, form = load_gff(files["hall.git"])
            root["Placeable List"][0]["ItemList"] = gff.List([gff.Struct(0, InventoryRes=gff.ResRef("my_dust"), TemplateResRef=gff.ResRef("my_dust"))])
            use = gff.Struct(0, PropertyName=gff.Word(15), Subtype=gff.Word(329), CostTable=gff.Byte(3), CostValue=gff.Word(13), Param1=gff.Byte(255), Param1Value=gff.Byte(0), ChanceAppear=gff.Byte(100))
            dust = gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef("my_dust"), Tag=gff.CExoString("DUST"), BaseItem=gff.Int(24), LocalizedName=whole.words("Fairy Dust"), PropertiesList=gff.List([use]))
            return files | {"hall.git": packed(root, form), "my_dust.uti": packed(dust, FileMagic(b"UTI "))}
        saw, _ = self.seen("with_play_aims.mjs", before=with_dust)
        self.assertEqual(saw["errors"], [])
        self.assertEqual(saw["asks"][:3], ["Use Fairy Dust on what?", "Yourself", "The ground here"])
        self.assertIn("Fairy Dust on yourself", saw["self"])
        self.assertIn("Fairy Dust on the ground", saw["ground"])

    def test_somebody_plays_the_hall_while_it_is_being_built(self):
        saw, folder = self.seen("with_play.mjs", before=plays)
        self.assertEqual(saw["errors"], [])
        top = ["Hall", "100 gold", "Around", "Bag", "Journal", "Behind it", "Freeze", "Sound", "Keys"]
        with self.subTest("they begin where players begin, and the keys lead them to her"):
            self.assertEqual((saw["before"][:3], saw["begins"]), (["Play", True, False], {"shows": top, "at": [21, 18], "is": ["Stop", False, True, True]}))
            self.assertAlmostEqual(saw["near"][0], 21, delta=0.3)
            self.assertGreater(saw["near"][1], 18.5)
        with self.subTest("a talk with its scripts"):
            self.assertEqual(saw["talk"], [*top, "Ada", "Welcome! A bed? It is 60 gold.", "Yes, here you are.", "No, thank you.", "One answer is hidden: its condition says no."])
            self.assertEqual(saw["paid"], ["Hall", "40 gold", *top[2:], "You lose 60 gold, and Ada has it now", "Ada says: Fresh sheets for the guest!", "Ada", "Up the stairs, second door. Sleep well!", "Good night.", "One answer is hidden: its condition says no."])
        with self.subTest("she gets another name meanwhile, and what was done stays done"):
            self.assertEqual((saw["changed"]["shows"][:2], saw["changed"]["shows"][-1]), (["Hall", "40 gold"], "E Talk to Berta"))
        with self.subTest("a click leads there, and all that can be used is listed"):
            self.assertGreater(saw["clicked"], 0.2)
            self.assertEqual(sorted(one for one in saw["around"] if not re.fullmatch(r"\d+ m", one)), ["Open Door", "Open Gate", "Talk to Berta", "Use Chest"])  # the second chest can't be used
            self.assertEqual(saw["chest"]["shows"][-4:], ["Chest", "Dark Green Dress", "Take", "Close"])
            self.assertLess(math.dist(saw["chest"]["at"], (25, 25)), 3.3)
        with self.subTest("what they carry, what they were told and what no player sees"):
            self.assertEqual((saw["bag"], saw["journal"]), (["Dark Green Dress"], ["Nothing stands in your journal yet."]))
            self.assertEqual(saw["behind"], ["What the scripts do that no player sees", "Ada remembers BEDS = 1", "What if?", "Do you win your fights?", "Do enemies attack you by themselves?", "With how much gold do you begin?"])
        with self.subTest("through a door to the other one"):
            self.assertEqual(saw["through"]["says"], ["You open Gate"])
            self.assertLess(math.dist(saw["through"]["at"], (41, 55)), 5)  # there is no ground right at that door
        with self.subTest("nothing of it is in the module, only the new name"):
            self.assertEqual((saw["after"], saw["steps"]), (["Play", True, False, False], "Undo: Ada, First Name: Berta (Ctrl+Z)"))
            modules = Path((folder / "data" / "where.txt").read_text("utf-8"))
            now, was = (read_module(modules / name) for name in ("yard_agent.mod", "yard.mod"))
            self.assertEqual(sorted(now), sorted(was))
            self.assertEqual({name.partition(".")[0] for name in was if now[name] != was[name]}, {"hall"})  # an area is written as a whole, and counts how often
            now, was = (load_gff(files["hall.git"])[0] for files in (now, was))
            self.assertEqual(*({name: len(rows) for name, rows in its.items() if name.endswith("List")} for its in (now, was)))  # nobody is new there, and nobody is gone
            self.assertEqual((len(now["Placeable List"][0]["ItemList"]), [one for one in now["Creature List"][0]["VarTable"] if str(one["Name"]) == "BEDS"]), (1, []))  # the dress lies there, and she remembers no guest

    def test_whoever_plays_hears_the_place_and_what_happens_there(self):
        def with_a_cellar(files):
            """The gate leads down to another area, in which only the wind is heard"""
            files = plays(files)
            air = lambda **more: gff.Struct(100, **{name: gff.Int(0) for name in ("MusicDay", "MusicNight", "MusicDelay", "MusicBattle", "AmbientSndDay", "AmbientSndNight", "AmbientSndDayVol", "AmbientSndNitVol", "EnvAudio")} | {name: gff.Int(n) for name, n in more.items()})
            hall, below, looks, its = (load_gff(files[name])[0] for name in ("hall.git", "hall.git", "hall.are", "module.ifo"))
            hall["AreaProperties"] = air(MusicDay=3, AmbientSndDay=5, AmbientSndDayVol=90)
            hall["Creature List"][0]["SoundSetFile"] = gff.Word(1)
            hall["Door List"][1].update(LinkedTo=gff.CExoString("BELOW"), LinkedToFlags=gff.Byte(2))
            spot = gff.Struct(5, Tag=gff.CExoString("BELOW"), LocalizedName=creatures.text("Foot of the stairs"), XPosition=gff.Float(20), YPosition=gff.Float(24), ZPosition=gff.Float(0), XOrientation=gff.Float(0), YOrientation=gff.Float(1))
            below.update({name: gff.List([]) for name in below if name.endswith("List")} | {"WaypointList": gff.List([spot]), "AreaProperties": air(AmbientSndDay=6, AmbientSndDayVol=90)})
            looks.update(ResRef=gff.ResRef("cellar"), Tag=gff.CExoString("CELLAR"), Name=creatures.text("Cellar"))
            its["Mod_Area_list"].append(gff.Struct(6, Area_Name=gff.ResRef("cellar")))
            return files | {"hall.git": packed(hall, b"GIT "), "cellar.git": packed(below, b"GIT "), "cellar.are": packed(looks, b"ARE "), "cellar.gic": files["hall.gic"], "module.ifo": test_haklist.with_haks(packed(its, b"IFO "), "oak")}
        sounds, listed = test_smallgame.sounds(), lambda *rows: ("2DA V2.0\r\n\r\n Description Resource DisplayName\r\n" + "".join(f"{n} **** {row}\r\n" for n, row in enumerate(rows))).encode()
        long = lambda seconds: wavebox.written(wavebox.Sound(8000, array.array("h", (((n % 40) - 20) * 500 for n in range(round(8000 * seconds))))))
        noises = {"ambientmusic.2da": listed(*["**** ****"] * 3, "my_tune A_tune"), "ambientsound.2da": listed(*["**** ****"] * 5, "my_rain Rain", "my_wind Wind"), "my_tune.wav": sounds["al_cv_firecamp1.wav"],
                  "my_rain.wav": sounds["al_wt_draft1.wav"], "my_wind.wav": sounds["al_wt_draft1.wav"], "it_coins.wav": long(0.23), "my_hello.wav": long(0.37), "my_ada.ssf": gamesounds.write_set({34: ("my_hello", 0)}),
                  "soundset.2da": b"2DA V2.0\r\n\r\n Label Resref StrRef Gender Type\r\n0 None **** **** 1 4\r\n1 Ada my_ada **** 1 0\r\n"}
        saw, _ = self.seen("with_play_ears.mjs", before=with_a_cellar, haks={"oak": noises})
        self.assertEqual(saw["errors"], [])
        on = {"sound": "true", "bar": "true", "air": "running"}
        self.assertEqual([sorted(saw["dropped"][0]), saw["dropped"][1]], [[".glb", "read/look/player", "scenes/"], ""], "a question that got lost is asked once more, and nobody is told that the toolset is gone")
        with self.subTest("no page makes a noise by itself, and one click begins it"):
            self.assertEqual((saw["quiet"]["line"], saw["quiet"]["sound"], saw["quiet"]["starts"]), ("", "false", 0))
            self.assertEqual(saw["on"] | {"line": ""}, on | {"line": ""})
            self.assertRegex(saw["on"]["line"], "^A tune · Rain")
        with self.subTest("a key that is held a little too long pays for nothing"):
            self.assertEqual((saw["held"], saw["steered"]), (["100 gold", 2], 0), "and none of it goes to the camera of whoever builds")
        with self.subTest("coins"):
            self.assertEqual((saw["paid"], saw["focus"]), ([0.23], "Sound"), "and whoever goes through the buttons with Tab stays where they are")
        with self.subTest("the engine was started anew, and nothing is told or heard twice"):
            self.assertEqual(saw["lost"], {"gold": "40 gold", "twice": [], "starts": []})
        with self.subTest("they have looked something up, and come back to a place that is heard"):
            self.assertEqual(saw["back"] | {"line": ""}, on | {"line": ""})
        with self.subTest("what was turned off stays off"):
            self.assertEqual({name: saw["peace"][name] for name in ("line", "sound", "bar", "asked")}, {"line": "", "sound": "false", "bar": "false", "asked": 0})
        with self.subTest("a game whose sounds can't be read is still a game"):
            self.assertEqual({name: saw["deaf"][name] for name in ("title", "sound", "left")}, {"title": "Cellar", "sound": "false", "left": 0})
        with self.subTest("through the gate the next place is heard at once"):
            self.assertEqual(saw["below"], on | {"line": "Wind"})
        with self.subTest("it ends with the game, begins with the next one, and either button ends it"):
            self.assertEqual((saw["stopped"]["line"], saw["stopped"]["bar"], saw["stopped"]["air"]), ("", "false", "closed"))
            self.assertEqual({name: saw["again"][name] for name in ("sound", "bar")}, {"sound": "true", "bar": "true"})
            self.assertEqual({name: saw["off"][name] for name in ("line", "sound", "bar")}, {"line": "", "sound": "false", "bar": "false"})

    def test_an_agent_goes_on_building_while_somebody_plays(self):
        saw, _ = self.seen("with_play_agent.mjs", json.dumps([sys.executable, "-X", "utf8", "FOLDER/agent.py", str(ENGINE), "FOLDER/data"]), "FOLDER/data/where.txt", before=plays)
        self.assertEqual(saw["errors"], [])
        with self.subTest("what it does is there without a click, and whoever plays stands where they stood with what they had"):
            self.assertEqual(saw["before"]["around"], ["Open Door", "Open Gate", "Talk to Ada", "Use Chest"])
            self.assertEqual(saw["after"], saw["before"] | {"around": ["Open Door", "Open Gate", "Talk to Ada", "Talk to Ada", "Use Chest"]})
            self.assertEqual((saw["talk"]["gold"], saw["talk"]["talk"]), ("40 gold", "The beds are all taken."))
            self.assertEqual(saw["flew"], 0) # the camera stays with them and doesn't go to what was made
        with self.subTest("it plays the same module by itself, and that is another game"):
            self.assertRegex(saw["played"], "(?s)^PLAYED.*Ada: The beds are all taken.*with 100 gold")
            self.assertEqual(saw["still"], saw["talk"])

    def test_somebody_tells_their_agents_what_they_want(self):
        """The line below the picture: Claude, a local agent and both of them hear it, and know what "this" and "here" mean"""
        saw, folder = self.seen("with_tells.mjs", json.dumps([sys.executable, "-X", "utf8", "FOLDER/agent.py", str(ENGINE), "FOLDER/data"]), "FOLDER/data", before=plays,
                                around=lambda folder: {"TOOLSET_LOCAL": json.dumps([sys.executable, "-c", f"open({str(folder / 'began.txt')!r}, 'w').close()"])})
        self.assertEqual(saw["errors"], [])
        with self.subTest("nobody is there yet: it says so, and how one gets somebody"):
            self.assertEqual((saw["nobody"]["line"], saw["nobody"]["chips"]), ("No agent is here yet. What you say waits an hour for whoever comes first.", ["Who can hear me?"]))
            self.assertIn("Open the local agent", saw["nobody"]["asks"])
            self.assertTrue((folder / "began.txt").exists())
            self.assertRegex(saw["nobody"]["waits"], '^"a well in the yard": Whoever of your agents comes first hears it, within an hour')
            self.assertEqual(saw["nobody"]["back"], "a well in the yard")
        with self.subTest("Claude comes, and hears what was said with its next step"):
            self.assertEqual((saw["claude"]["chips"], saw["claude"]["chosen"]), (["Claude"], ["Claude"]))
            self.assertRegex(saw["claude"]["line"], "^Claude is at work")
            self.assertEqual(saw["claude"]["waits"], '"give this one a green hat": Claude hears it with its next step.Take it back')
            self.assertRegex(saw["claude"]["hears"], r"THE USER SAYS, WHILE YOU WORK: give this one a green hat\n\(Said in our own toolset\. Open there: the module yard, the area Hall\. Chosen there: Ada \(hall > creature/0\)\. That is \"this\"")
            self.assertEqual(saw["claude"]["line2"], 'Claude has heard it: "give this one a green hat"')
        with self.subTest("a local agent, and both at once: Claude leads"):
            self.assertEqual((saw["both"]["chips"], saw["both"]["chosen"]), (["Claude", "Local agent", "Both"], ["Both"]))
            self.assertEqual(saw["both"]["waits"], '"a hearth in the hall": Claude hears it with its next step, and leads.Take it back')
            self.assertNotIn("a hearth", saw["both"]["local"])  # it hears from Claude what its part is
            self.assertRegex(saw["both"]["claude"], r"a hearth in the hall\n[^\n]*\n\(They have chosen both of you, the local agent, too, and you lead\.")
            self.assertEqual(saw["both"]["line"], 'Claude has heard it and leads: "a hearth in the hall"')
        with self.subTest("a finger meets each button on a phone, too"):
            self.assertEqual(saw["both"]["phone"], [])
        with self.subTest("one says it while one plays, and doesn't walk by typing"):
            self.assertEqual(saw["plays"]["at"], saw["plays"]["still"])
            self.assertRegex(saw["plays"]["hears"], rf'wasd here a barrel\n[^\n]*They play in it just now and stand at {", ".join(saw["plays"]["at"].split()).replace(".", "[.]")} in Hall: that is "here"')
        with self.subTest("whoever goes is named no more"):
            self.assertEqual(saw["gone"], ["Claude"])

    def test_somebody_fights_searches_the_dead_and_wakes_up_at_the_temple(self):
        def with_rats(files):
            root, form = load_gff(plays(files)["hall.git"])
            rat = lambda name, x, y, *left: gff.Struct(4, **{**root["Creature List"][0], "Tag": gff.CExoString("RAT"), "FirstName": creatures.text(name), "LastName": creatures.text(""), "FactionID": gff.Word(1), "XPosition": gff.Float(x), "YPosition": gff.Float(y),
                                                             "Conversation": gff.ResRef(""), "ItemList": gff.List([gff.Struct(0, InventoryRes=gff.ResRef(code), Dropable=gff.Byte(1)) for code in left])})
            bat = rat("Bat", 27, 24)
            bat["ScriptDeath"] = gff.ResRef("ada_saw_it")
            files["ada_saw_it.nss"] = b'void main() { AssignCommand(GetObjectByTag("' + str(root["Creature List"][0]["Tag"]).encode() + b'"), ActionStartConversation(GetFirstPC())); }'
            files["ada_saw_it.ncs"] = Compiler((files | test_smallgame.functions()).get, debug_info=False).compile("ada_saw_it")[0]
            root["Creature List"] = gff.List([*root["Creature List"], rat("Gray rat", 25, 20, "dark_green_dress"), rat("Old rat", 30, 20), bat])
            root["WaypointList"] = gff.List([*root["WaypointList"], gff.Struct(5, Tag=gff.CExoString("NW_DEATH_TEMPLE"), XPosition=gff.Float(40), YPosition=gff.Float(22), ZPosition=gff.Float(0), XOrientation=gff.Float(1), YOrientation=gff.Float(0))])
            files["hall.git"] = packed(root, form)
            return files
        saw, _ = self.seen("with_play_fights.mjs", before=with_rats)
        self.assertEqual((saw["errors"], saw["first"]), ([], ["Attack Gray rat", "Attack Old rat"]))
        with self.subTest("nobody talks to somebody whom they are fighting, and the dead can be searched"):
            self.assertEqual((saw["fighting"], sorted(saw["dead"])), (["Attack Old rat"], ["Attack Old rat", "Search Gray rat"]))
        with self.subTest("what is left is taken, and then nothing is"):
            self.assertEqual((len(saw["holds"]), saw["empty"]), (2, ["Attack Old rat"]))
        with self.subTest("a key that was held during the fight ends no talk that begins after it, and one that is pressed anew does"):
            self.assertEqual((saw["early"], saw.get("talk"), saw["stood"]), (False, "Welcome! A bed? It is 60 gold.", True))
        with self.subTest("whoever loses lies there and wakes up at the temple"):
            self.assertNotEqual(saw["lies"], saw["before"])  # they went to it
            self.assertEqual((saw["wakes"], saw["again"]), ([40, 22], ["Attack Old rat"]))
            self.assertIn("You are alive again", saw["last"])

    def test_a_passage_takes_its_time_while_somebody_plays(self):
        def with_a_boat(files):
            """Whoever uses the boat is in the cellar a moment later, and hears after ten seconds that there is land"""
            root, form = load_gff(plays(files)["hall.git"])
            files["boat_sails.nss"] = b"""void main() {
                object oPC = GetLastUsedBy();
                FadeToBlack(oPC, FADE_SPEED_FAST);
                AssignCommand(oPC, DelayCommand(1.5, JumpToObject(GetObjectByTag("BACK"))));
                DelayCommand(4.0, FadeFromBlack(oPC, FADE_SPEED_FAST));
                DelayCommand(10.0, SendMessageToPC(oPC, "Land ahead!")); }"""
            files["boat_sails.ncs"] = Compiler((files | test_smallgame.functions()).get, debug_info=False).compile("boat_sails")[0]
            root["Placeable List"][1].update(LocName=creatures.text("Boat"), Useable=gff.Byte(1), HasInventory=gff.Byte(0), Static=gff.Byte(0), OnUsed=gff.ResRef("boat_sails"))
            files["hall.git"] = packed(root, form)
            return cellar(files)
        saw, _ = self.seen("with_play_passage.mjs", before=with_a_boat)
        self.assertEqual((saw["errors"], saw["before"]["dark"]), ([], False))
        with self.subTest("it gets dark while they are still here, and bright again when they are there"):
            self.assertEqual((saw["leaves"]["title"], saw["leaves"]["dark"]), ("Hall", True))
            self.assertEqual((saw["comes"]["title"], saw["comes"]["dark"]), ("The cellar", False))
            self.assertEqual(saw["seen"], [[True, "Hall"], [False, "The cellar"]])
        with self.subTest("what comes much later comes by itself, and not before its time"):
            self.assertFalse([one for one in saw["comes"]["told"] if "Land" in one])
            self.assertGreater(saw["lands"]["at"] - saw["leaves"]["at"], 8000)
        self.assertEqual(saw["veils"], 0)  # and nothing of it stays when they have stopped

    def test_somebody_comes_along_while_somebody_plays(self):
        def with_a_friend(files):
            """Whoever speaks to Ada takes her along, or leaves her where she is"""
            root, form = load_gff(plays(files)["hall.git"])
            files["ada_comes.nss"] = b"void main() { if (GetMaster() == GetFirstPC()) RemoveHenchman(GetFirstPC()); else AddHenchman(GetFirstPC()); }"
            files["ada_comes.ncs"] = Compiler((files | test_smallgame.functions()).get, debug_info=False).compile("ada_comes")[0]
            root["Creature List"][0]["ScriptDialogue"] = gff.ResRef("ada_comes")
            root["Placeable List"][1].update(LocName=creatures.text("Far chest"), Useable=gff.Byte(1), HasInventory=gff.Byte(1), Static=gff.Byte(0))
            files["hall.git"] = packed(root, form)
            return cellar(files)
        saw, _ = self.seen("with_play_comrades.mjs", before=with_a_friend)
        self.assertEqual((saw["errors"], saw["joins"]), ([], True))
        with self.subTest("she walks behind the player"):
            self.assertGreater(saw["walked"], 8)
            self.assertLessEqual(max(saw["behind"]), 7)
            self.assertLessEqual(saw["stops"], 3)
        with self.subTest("she comes through the gate, too"):
            self.assertEqual(saw["there"][0], "The cellar")
            self.assertLessEqual(saw["there"][1], 3)
        with self.subTest("whoever is sent away stays there"):
            self.assertEqual((saw["left"][0], saw["home"]), ("The cellar", ["Hall", 0]))
            self.assertGreaterEqual(saw["left"][1], 4)

    def test_a_guard_walks_the_rounds_while_somebody_plays(self):
        saw, _ = self.seen("with_play_rounds.mjs", before=rounds)
        self.assertEqual((saw["errors"], saw["began"]), ([], [21, 18]))
        with self.subTest("she goes to the other end of the hall"):
            self.assertLess(saw["far"][0], 9)
            self.assertGreaterEqual(saw["far"][-1], 12)
        with self.subTest("whoever wants to talk to her finds her where she is by then, and she stands still for it"):
            self.assertGreater(saw["met"][0], 25)
            self.assertLessEqual(max(saw["stands"]), 3)
        with self.subTest("then she goes on"):
            self.assertGreaterEqual(saw["goes"], 5)
        with self.subTest("at night she goes to her other post and stays there"):
            self.assertEqual(len({*saw["night"]}), 1)
            self.assertGreaterEqual(saw["night"][0], 14)

    def test_somebody_freezes_the_world_and_goes_on_building(self):
        def with_a_rat(files):
            root, form = load_gff(rounds(files)["hall.git"])
            rat = gff.Struct(4, **{**root["Creature List"][0], "Tag": gff.CExoString("RAT"), "FirstName": creatures.text("Gray rat"), "LastName": creatures.text(""), "FactionID": gff.Word(1), "XPosition": gff.Float(27), "YPosition": gff.Float(24),
                                   "Conversation": gff.ResRef(""), "ScriptSpawn": gff.ResRef("")})
            root["Creature List"] = gff.List([*root["Creature List"], rat])
            files["hall.git"] = packed(root, form)
            return files
        saw, _ = self.seen("with_play_frozen.mjs", json.dumps([sys.executable, "-X", "utf8", "FOLDER/agent.py", str(ENGINE), "FOLDER/data"]), before=with_a_rat)
        self.assertEqual(saw["errors"], [])
        with self.subTest("nobody moves, not even a finger, and whoever plays can walk about"):
            self.assertEqual((saw["ice"], saw["walked"]), ([True, "true", True], True))
            self.assertEqual(saw["stands"][0], saw["stands"][1])
            self.assertIn("The world is frozen. F lets it go on.", saw["answers"])
        with self.subTest("then it goes on from there"):
            self.assertNotEqual(saw["goes"][0], saw["stands"][1][0])
            self.assertEqual(saw["thawed"][:2], [False, "false"])
        with self.subTest("a talk that is open waits with the world"):
            self.assertTrue(saw["talk"][0])
            self.assertEqual(saw["talk"], [saw["talk"][0], "", saw["talk"][0]])
        with self.subTest("an agent can do it, too, and an enemy comes only if that is wanted"):
            self.assertIn("Remembered", saw["said"])
            self.assertNotIn("rat", saw["calm"])
            self.assertEqual(saw["asks"][:2], [["Do you win your fights?", True], ["Do enemies attack you by themselves?", False]])
            self.assertRegex(saw["fought"], r"(?s)Gray rat attacks you.*Gray rat is dead")
            self.assertEqual(saw["fought"].count("attacks you"), 1)
        self.assertTrue(saw["over"])

    def test_somebody_plays_on_a_phone(self):
        saw, _ = self.seen("with_phone_play.mjs", before=plays)
        self.assertEqual(saw["errors"], [])
        for page, its in saw["pages"].items():
            with self.subTest(page):
                self.assertEqual(its["faults"], [])

    def test_help_finds_the_pages_of_the_wiki_while_somebody_types(self):
        import findindex
        import test_smallgame
        real = tempfile.TemporaryDirectory
        def with_the_list(*more, **given):  # start.py writes it before the window opens
            made = real(*more, **given)
            with test_smallgame.few_pages():
                findindex.write(Path(made.name) / "data" / "stage" / "find")
            return made
        with mock.patch.object(tempfile, "TemporaryDirectory", with_the_list):
            saw, _ = self.seen("with_help.mjs")
        self.assertEqual(saw["errors"], [])
        self.assertRegex(str(saw["found"][:4]), "(?i)tavern|inn")
        self.assertTrue(all(there.startswith("https://github.com/2cwldys/aurora-toolset-mcp/wiki/") and target == "_blank" for _, there, target in saw["found"]), saw["found"])

    def test_a_page_of_the_wiki_is_read_here_and_its_examples_are_tried(self):
        """(the owner, 2026-12-28: "can the nodejs toolset be able to use it's api calls in the wiki as well?")"""
        import findindex
        import test_smallgame
        real = tempfile.TemporaryDirectory

        def with_the_pages(*more, **given):
            made = real(*more, **given)
            with test_smallgame.few_pages():
                findindex.write(Path(made.name) / "data" / "stage" / "find")
            return made
        with mock.patch.object(tempfile, "TemporaryDirectory", with_the_pages):
            saw, _ = self.seen("with_wikipage.mjs")
        self.assertEqual(saw["errors"], [])
        page = saw["page"]
        with self.subTest("the page is there with all that GitHub shows, and with nothing that acts by itself"):
            self.assertEqual(page["heads"], [["a-tavern-with-people-in-it", "A tavern with people in it"], ["say-it-like-this", "Say it like this"], ["step-by-step", "Step by step"]])
            self.assertEqual(page["first"], "A cosy room with three tables, a well, 2 < 3 & a harbor, the updates and the game.")
            self.assertEqual((page["cells"][1], page["list"], page["inner"], page["quote"], page["closed"], page["picture"]), ("Somebody behind a | b", 2, ["a small thing", "and another"], "Mind the fire.", False, "A room"))
            self.assertEqual((page["bad"], page["wide"], "bad" in page["title"]), ([0, None], True, False))
        with self.subTest("a page that lies here opens here, and any other one on the net"):
            self.assertEqual(page["links"], [["harbor", "#Ships-and-harbors#boats", ""], ["the updates", "https://github.com/2cwldys/aurora-toolset-mcp/wiki/Patch-notes", "_blank"], ["the game", "https://nwn.wiki/x/1", "_blank"]])
            self.assertEqual((saw["part"], saw["back"], saw["search"], saw["opened"]), (True, "A tavern with people in it", [False, "tavern"], []))
        with self.subTest("each whole call has a button, and each wish"):
            self.assertEqual(page["buttons"], ["Copy", "Try it here", "Try it here"])
        with self.subTest("the example is asked for with the names of this module"):
            self.assertEqual((saw["asks"][0], saw["asks"][2]), ("Try review_area", [["area", "Hall", 1]]))
            self.assertEqual(saw["looked"][0], "What review_area says")
            self.assertIn("Nobody can walk from the main part of the area", saw["looked"][1])
        with self.subTest("somebody new is shown first, over the area"):
            self.assertEqual((saw["shown"][:2], saw["front"]), ([False, False], ["shown", "3"]))

    def test_the_buttons_above_the_area_open_what_one_can_put_there(self):
        """Whoever opens the window for the first time sees at once that they can build with it (the owner didn't, 2026-12-27)"""
        saw, _ = self.seen("with_kit.mjs")
        self.assertEqual(saw["errors"], [])
        self.assertEqual(saw["buttons"], ["Choose", "Ground", "Buildings", "Creatures", "Placeables", "Doors", "Items", "Shops", "Waypoints", "Sounds", "Triggers", "Encounters", "Start", "New area", "Scripts", "Conversations", "Journal", "Factions", "Windows", "Haks"])
        self.assertEqual((saw["cut"], saw["begins"]), ([], ["Choose"]))  # each is wholly in the picture, and nothing is in the hand
        for name in saw["buttons"][1:-8]:
            with self.subTest(name):
                self.assertEqual((saw["opened"][name]["pressed"], saw["opened"][name]["search"]), ([name], f"Search {name.lower()} (/)"))
                if name in ("Shops", "Waypoints"):  # the small game has none
                    self.assertEqual((saw["opened"][name]["rows"], saw["opened"][name]["none"]), (0, "Neither the game nor this module nor its haks have any."))
                else:
                    self.assertGreater(saw["opened"][name]["rows"], 0)
        self.assertEqual((saw["chest"], saw["placed"]), (1, "Undo: plc_chest1 put there (Ctrl+Z)"))
        self.assertEqual((saw["painted"][:6], saw["free"], saw["all"]), ("Undo: ", "", 10))
        with self.subTest("where players begin is put somewhere, dragged and turned"):
            _, put, moved, turned = saw["starts"]
            self.assertEqual((put[0], moved[0], turned[0], saw["start"], saw["bad"]), ("hall", "hall", "hall", ["Turn left", "Turn right"], ""))
            self.assertGreater(abs(moved[1] - put[1]) + abs(moved[2] - put[2]), 1)
            self.assertEqual((moved[4:], turned[1:3]), (put[4:], moved[1:3]))  # it looks where it looked, and stands where it stood
            looks = [math.degrees(math.atan2(-one[4], one[5])) for one in (moved, turned)]
            self.assertAlmostEqual((looks[1] - looks[0]) % 360, 15, delta=1)

    def test_the_window_fits_at_each_size_and_all_of_it_is_in_the_menus(self):
        """(the owner, 2026-12-30: "I think the nodejs toolset could look bigger and also have its ui fit evenly, also I don't see on it clearly where you can use it yourself with total parity, or write scripts even")"""
        saw, _ = self.seen("with_menus.mjs")
        self.assertEqual(saw["errors"], [])
        for wide, its in saw["sizes"].items():
            with self.subTest("nothing is cut off, nothing lies over something else, and the buttons share the whole width", wide=wide):
                self.assertEqual(its["wrong"], [])
                self.assertTrue(all(0 <= left < 16 * its["large"] for left in its["even"]), its["even"])
            with self.subTest("the picture itself is as sharp as before", wide=wide):
                self.assertAlmostEqual(its["sharp"][0], 1, delta=0.01)
                self.assertLessEqual(abs(its["sharp"][1]), 1)
        large = [its["large"] for its in saw["sizes"].values()]
        self.assertEqual((large[0], large[1]), (1, 1))  # as it was made
        self.assertEqual(large, sorted(large))
        self.assertTrue(1.1 <= large[2] < large[3] < large[4], large)
        with self.subTest("where all is larger the mouse still means what lies under it"):
            self.assertLess(max(map(abs, saw["right"][:2])), 3)
            self.assertRegex(saw["right"][2], "/sound/")
            self.assertAlmostEqual(saw["dragged"], 90, delta=3)
        with self.subTest("the menus have what is done by hand, with its name in the Aurora toolset"):
            menus = {name: {words: rest for words, *rest in rows} for name, rows in saw["menus"].items()}
            self.assertEqual([*menus], ["File", "Edit", "View", "Make", "Tools", "Play", "Help"])
            self.assertEqual(menus["Tools"]["Scripts"][:3], ["Ctrl+Alt+S", "In the Aurora toolset: Tools > Script Editor", False])
            self.assertEqual([menus["Make"][words][2] for words in ("A new script", "A new conversation", "A new quest", "A new area", "A new creature")], [False] * 5)
            self.assertEqual((menus["Edit"]["Undo"][1:3], menus["Edit"]["Cut"][2]), (["Nothing was done yet.\nIn the Aurora toolset: Edit > Undo", True], False))  # gray, and it says why
            self.assertEqual([words for words, rest in menus["View"].items() if rest[3] == "true"], ["Bright", "All that is in the module", "As the window allows"])
        with self.subTest("and with keys alone"):
            self.assertEqual((saw["shut"], saw["keys"], saw["away"]), ([True, "Help"], ["File", "Another module", "Edit", True], True))
            self.assertEqual(saw["aurora"], ["Scripts", "Conversations", "Journal", "Factions"])
        with self.subTest("scripts are one click away, those that are there and a new one"):
            self.assertEqual((saw["scripts"][0], saw["scripts"][1][0], saw["scripts"][1][-1], saw["fresh"]), ("Scripts", "New script", "Close", "A new script"))
            self.assertGreater(len(saw["scripts"][1]), 2)
            self.assertEqual(saw["talks"], "Conversations")
        with self.subTest("whoever knows its name in Aurora finds it"):
            self.assertIn(["Factions", "Who is whose friend, and who is an enemy. (Ctrl+Alt+F) · in Aurora: Tools > Faction Editor"], [[words, more] for words, more in saw["found"]])
        with self.subTest("all that Aurora or Moonglow can do is in one list with the way to it, and each way that a menu has is really in that menu"):
            rows = parity.rows(parity.PAGE.read_text("utf-8"))
            self.assertEqual((len(saw["where"]["all"]), saw["where"]["heads"]), (sum(row.hand in ("yes", "partly") for row in rows), [*dict.fromkeys(row.part for row in rows)]))
            self.assertIn(f"All {len(rows)} things", saw["where"]["says"])
            for what, where in saw["where"]["all"]:
                for menu, words in re.findall(r"(File|Edit|View|Make|Tools|Play|Help) > ([^,:]+?(?:, and their order)?)(?=,|:| and |$)", where.partition("\nin Aurora")[0]):
                    self.assertIn(words.lower(), [one.lower() for one in menus[menu]], what)
        with self.subTest("a click goes there, or says the way"):
            self.assertEqual(saw["ways"]["said"][:2], [False, 'Levels for somebody: choose them, then their page "Classes".'])
            self.assertIn("Paint terrain", saw["ways"]["words"])
            self.assertEqual(saw["ways"]["ground"][:3], [False, "", "Ground"])
            self.assertEqual(saw["ways"]["fog"][:2], [False, 'Shadows and fog on or off: View > What the picture shows: "Shadows", "Fog".'])
        with self.subTest("larger letters are kept, and still fit"):
            self.assertAlmostEqual(saw["larger"][0], 1.15, delta=0.06)
            self.assertEqual((saw["larger"][1], saw["kept"], saw["keeps"]), ([], saw["larger"][0], "larger"))

    def test_all_that_one_can_do_is_in_one_list_and_a_chest_is_cut_and_pasted(self):
        """Ctrl+K: whoever doesn't know where a button is types what it does. What is cut out stays until it stands elsewhere, and one Undo brings it back"""
        saw, _ = self.seen("with_list.mjs")
        self.assertEqual(saw["errors"], [])
        first, chosen = [[words for words, _ in saw[when]] for when in ("first", "chosen")]
        for words in ("Creatures", "Haks", "New area", "Check", "Hand over", "Night", "Copy", "Take away", "Save under another name", "Search", "Choose all that is in the area"):
            self.assertEqual(first.count(words), 1, words)
        self.assertNotIn("Undo", first)  # nothing was done yet
        self.assertEqual(([one in first for one in ("Cut", "Turn left", "File")], [one in chosen for one in ("Cut", "Turn left", "Undo")]), ([False] * 3, [True] * 3))
        self.assertEqual((saw["none"], saw["copy"][0][0]), ([], "Copy"))
        (hall, many), (north, same) = sorted(saw["areas"], key=lambda row: row[0] != "hall")
        self.assertEqual((hall, many), ("hall", same))
        self.assertEqual(saw["said"], "Chest: Ctrl+V moves it to where you click, also into another area")
        self.assertEqual(dict(saw["still"]), {"hall": many, north: many})
        self.assertEqual((dict(saw["moved"][0]), saw["moved"][1:], saw["twice"]), ({"hall": many - 1, north: many + 1}, ["Undo: Chest moved to another place (Ctrl+Z)", ""], ""))
        self.assertEqual(saw["back"], saw["was"])
        with self.subTest("a door opens to its other side"):
            buttons, was, now = saw["door"]
            self.assertEqual((buttons, (now - was) % 360), (["Turn around", "Take away"], 180))

    def test_names_and_texts_are_written_in_other_languages(self):
        saw, folder = self.seen("with_tongues.mjs")
        self.assertEqual(saw["errors"], [])
        self.assertEqual(saw["first"], {"name": {"says": "Chest", "behind": "", "called": "Name"}, "has": []})
        with self.subTest("what everybody reads stands behind an empty field, and what is written stays there"):
            self.assertEqual(saw["german"], {"says": "", "behind": "Chest", "called": "Name"})
            self.assertEqual(saw["written"], {"name": {"says": "Fäßchen", "behind": "Chest", "called": "Name"}, "has": ["German"], "undo": "Undo: Chest, Name in German: Fäßchen (Ctrl+Z)"})
            self.assertEqual(saw["polish"], {"name": {"says": "Żółta beczka", "behind": "Chest", "called": "Name"}, "has": ["German", "Polish"]})
            self.assertEqual(saw["room"], {"round": True, "inside": True})
        with self.subTest("the language stays from one thing to the next"):
            self.assertEqual(saw["entry"], {"says": "", "behind": "Kill the rats.", "its": "Polish"})
            self.assertEqual(saw["quest"], {"says": "Zabij szczury.", "undo": "Undo: Rats in the cellar, 10 in Polish: Zabij szczury. (Ctrl+Z)", "main": "Kill the rats."})
        self.assertEqual(saw["last"], {"name": {"says": "Chest", "behind": "", "called": "Name"}, "has": ["German", "Polish"]})  # English is as it was
        self.assertEqual(saw["back"], [])

    def test_a_quest_is_copied_and_its_entries_go_elsewhere(self):
        saw, _ = self.seen("with_journal.mjs")
        self.assertEqual(saw["errors"], [])
        rats = [["Entry 10", "Kill the rats.", False], ["Entry 20", "They are dead.", True]]
        self.assertEqual((saw["begins"], saw["offers"]), (rats, "Rats in the cellar 2"))
        self.assertEqual(saw["heading"], "Rats in the cellar")  # and not its tag
        self.assertEqual(saw["copied"], {"at": "quest:Wolves", "entries": rats, "undo": "Undo: Rats in the cellar copied, as Wolves (Ctrl+Z)"})  # and it is chosen
        self.assertEqual(saw["free"], "30")  # its own number is taken there
        self.assertEqual(saw["over"], {"entries": [*rats, ["Entry 77", "Kill the rats.", False]], "undo": "Undo: Rats in the cellar, entry 10 copied into Wolves as entry 77 (Ctrl+Z)", "still": "80"})  # it can go into others, too
        self.assertEqual(saw["moved"], {"entries": [["Entry 5", "Kill the rats.", False], *rats], "undo": "Undo: Wolves, entry 77 made entry 5 (Ctrl+Z)", "still": None})
        self.assertEqual(saw["back"], ["Entry 10", "Entry 20", "Entry 77"])

    def test_a_whole_quest_from_a_few_questions(self):
        """The plot wizard: what is asked goes with what players shall do, and one sentence goes to the same tool that an agent has. What is wrong is said while the answers still stand there"""
        saw, _ = self.seen("with_quest.mjs")
        self.assertEqual(saw["errors"], [])
        paid = ["gold", "xp", "gives"]  # the rest is folded
        self.assertEqual(saw["asks"], {"": ["goal", "name", "text"], "fetch": ["goal", "who", "what", "where", *paid], "kill": ["goal", "who", "what", "many", "where", *paid], "gather": ["goal", "who", "what", "many", "where", *paid],
                                       "bring": ["goal", "who", "what", "to", *paid], "talk": ["goal", "who", "to", *paid], "reach": ["goal", "who", "where", *paid], "home": ["goal", "who", "what", "where", *paid]})
        self.assertEqual((saw["unnamed"], saw["known"], saw["nobody"][0]), (True, ["Ada"], True))
        self.assertIn("an old hermit", saw["nobody"][1])
        self.assertEqual(saw["folded"], [True, True])
        self.assertEqual(saw["made"], [["The lost ring", "Undo: New quest The lost ring (Ctrl+Z)", ""], [*saw["before"], ["LOST_RING", "The lost ring"]]])
        self.assertIn("The lost ring: Ada in Hall asks for it, for 200 gold", saw["told"])
        self.assertNotRegex(saw["told"], r"Tell the user|Journal: 10|LOST_RING|make_")  # that is for an agent, and the journal stands there
        self.assertEqual(saw["hers"], ["Ada asks for something", "Ada", "fetch"])
        self.assertEqual(saw["second"], [["The Rats", "Undo: New quest of Ada (Ctrl+Z)", ""], [*saw["before"], ["LOST_RING", "The lost ring"], ["RATS_2", "The Rats"]]])
        self.assertEqual(saw["sent"], [["make_quest", {"what": 'Ada has lost a silver ring, for 200 gold, for level 3, called "The lost ring", asks: “Have you seen my ring? It is gone, "stolen" I think.”'}],
                                       ["make_quest", {"what": 'Ada wants 2 rats dead, without a reward, only after "The lost ring"'}]])
        self.assertEqual(saw["undone"], saw["before"])  # with whoever and whatever came along

    def test_a_table_is_changed_cell_by_cell_in_a_hak_of_ones_own(self):
        """From the hak in which it lies. The first change asks for a name, the own hak comes above the other, and the one of others stays as it is"""
        lamps = b"2DA V2.0\r\n\r\n   Label Light\r\n0  Brass 3\r\n1  Tin   ****\r\n"
        def with_oak(files):
            return files | {"module.ifo": test_haklist.with_haks(files["module.ifo"], "oak")}
        saw, folder = self.seen("with_tables.mjs", before=with_oak, haks={"oak": {"lamps.2da": lamps, "oak.mdl": b"x"}})
        self.assertEqual((saw["errors"], saw["said"]), ([], ""))
        self.assertEqual((saw["inside"], saw["lamps"]), (["lamps.2da table", "oak.mdl model"], ["0|Brass|3", "1|Tin|\u00b7"]))
        self.assertEqual((saw["named"], saw["changed"][0], saw["changed"][2]), ("yard_own", ["0|Brass|3", "1|Tin|7"], ["yard_own", "oak"]))
        self.assertIn("Light", saw["changed"][1])
        self.assertEqual((saw["again"][0], saw["back"][0], saw["fresh"]), ("0|Brass|9", "0|Brass|3", [["0|Brass|3", "1|Tin|7", "2|Brass|3"], "2"]))
        self.assertTrue(saw["tables"][0].startswith("lamps"))
        self.assertTrue(saw["whole"][0] and saw["straight"], saw["whole"])
        self.assertRegex(saw["found"], r"^\d+ of \d+ rows$")

    def test_a_text_of_the_module_is_written_and_says_who_shows_it(self):
        """Tables name the texts of a module by a number. The first one makes the file, and one that something shows can't be emptied"""
        number = 0x1000001
        races = f"2DA V2.0\r\n\r\n   Label Name\r\n0  Dwarf 5\r\n1  Tin   {number}\r\n".encode()

        def with_oak(files):
            return files | {"module.ifo": test_haklist.with_haks(files["module.ifo"], "oak")}
        saw, _ = self.seen("with_moduletexts.mjs", before=with_oak, haks={"oak": {"racialtypes.2da": races}})
        self.assertEqual((saw["errors"], saw["begins"][0]), ([], []))
        self.assertIn("no texts of its own yet", " ".join(saw["begins"][1]))
        rows, (head, says, shows, those) = saw["first"]
        self.assertEqual((rows[1].split("|")[0], head, shows, those), ("1", "Text 1", "Shown by", ["racialtypes, row 1|Name"]))
        self.assertIn(f"Its number is {number}.", says)
        self.assertIn("Text 1 is used: racialtypes, row 1 (Name)", saw["kept"][0])
        self.assertTrue(saw["kept"][1].startswith("Tin folk"), "what was taken away stands there again")
        self.assertEqual((saw["there"][1], saw["back"]), (f"1|Tin|{number}", rows))

    def test_a_hak_of_ones_own_is_filled_and_emptied(self):
        """Files fall into it from the computer. What the game can't read stays out, and a hak of others is only copied from"""
        def with_oak(files):
            return files | {"module.ifo": test_haklist.with_haks(files["module.ifo"], "oak")}
        lamps = b"2DA V2.0\r\n\r\n   Label Light\r\n0  Brass 3\r\n"
        mill = test_modelpack.text("mill", test_modelpack.node("trimesh", "wheel", "mill", "  bitmap wood01\n" + test_modelpack.QUAD))
        saw, folder = self.seen("with_ownhak.mjs", mill.decode(), before=with_oak, haks={"oak": {"lamps.2da": lamps, "oak.mdl": b"x"}})
        self.assertEqual((saw["errors"], saw["first"]), ([], ["yard_own", True]))
        self.assertEqual(saw["dropped"][:2], ["MyLamp.2da", "hello.nss two of them are called so, and the last one goes in"])
        self.assertEqual(saw["dropped"][4], "Thumbs.db is nothing for the game: it takes no .db. It stays out")  # it held up all the others, and they had to be brought again
        self.assertEqual((saw["names"], saw["copies"]), ([True, True, False], [True, False]), "a name that the engine refuses is refused before anything is sent")
        self.assertIn("a name that the game can't read", saw["dropped"][2])
        self.assertIn("unpack it first", saw["dropped"][3])
        self.assertEqual(saw["made"], ["yard_own", ["mylamp.2da table", "hello.nss script"], ["yard_own", "oak"]])
        self.assertEqual((saw["less"], saw["others"]), (["mylamp.2da table"], [["Copy into a hak of my own", True]]))
        self.assertEqual((saw["asks"], saw["both"][0], saw["both"][2]), ("yard_own", "yard_own", ["yard_own", "oak"]))
        self.assertNotIn("close_toolset", saw["said"], "that is for an agent of the Aurora toolset")
        haks = Path((folder / "data" / "where.txt").read_text("utf-8")).parent / "hak"
        self.assertEqual({*hakbox.contents(haks / "yard_own.hak")}, {"mylamp.2da", "lamps.2da", "mill.mdl"})
        before, after, said = saw["models"]
        self.assertEqual([[one for one in buttons if "ready" in one] for buttons in (before, after)], [["Make 1 model ready"], []], "what is ready needs no button")
        self.assertIn("1 model made ready for the game", said)
        self.assertTrue(modelpack.is_ready(hakbox.contents(haks / "yard_own.hak")["mill.mdl"]))
        self.assertEqual({*hakbox.contents(haks / "oak.hak")}, {"lamps.2da", "oak.mdl"})
        self.assertFalse((folder / "data" / "brought").exists(), "what was brought is in the hak now")

    def test_a_tileset_is_changed_tile_by_tile(self):
        saw, folder = self.seen("with_setbook.mjs")
        self.assertEqual((saw["errors"], saw["tabs"]), ([], ["Tiles", "Groups", "Grounds", "Rules", "General"]))
        self.assertIn("Keep", " ".join(saw["listed"]))
        self.assertGreater(saw["tiles"], 10)
        self.assertRegex(saw["right"], r"(?s)^Row 1\s+Keep · Tiles.*the ground at this corner, north west")
        self.assertTrue(saw["picture"], "the tile itself is seen beside it")
        self.assertIn("40: the numbers of its tiles", saw["group"])
        self.assertRegex(saw["wrong"], r"TopLeft is Moss, and this tileset has the grounds Wall, Floor, Water")
        self.assertEqual((saw["cell"], saw["marked"]), ("Q", "other"))
        self.assertEqual(saw["grounds"][:2], ["0|terrain|Wall", "1|terrain|Floor"])
        where = Path((folder / "data" / "where.txt").read_text("utf-8"))
        hak = next(where.parent.joinpath("hak").glob("yard_own*.hak"))
        files = hakbox.contents(hak)
        self.assertRegex(files["tkeep.set"].decode("cp1252"), r"(?s)\[TILE1\]\r\n[^\[]*PathNode=Q")
        self.assertEqual(saw["asks"], ["Its name: My Keep", "Its short name, 3 to 8 letters and digits: mykeep01"])
        self.assertEqual(saw["twin"][0], "Lantern Keep")
        self.assertIn("Lantern Keep is made, in yard_own", saw["twin"][2])
        self.assertRegex(files["mykeep01.set"].decode("cp1252"), r"(?s)UnlocalizedName=Lantern Keep.*PathNode=Q")

    def test_all_scripts_of_somebody_are_kept_and_given_to_another_one(self):
        saw, folder = self.seen("with_scriptset.mjs")
        self.assertEqual((saw["errors"], saw["none"]), ([], False))
        self.assertIn("Kept as the set of scripts Cellar chests", saw["kept"])
        self.assertEqual(saw["offers"], ["Choose one", "Cellar chests"])
        self.assertEqual((saw["before"][2], saw["given"], saw["back"]), ("old_habit", ["chest_opens", "chest_shuts", ""], saw["before"]))  # one step there, and one back
        self.assertIn("There is a set Cellar chests already".lower(), saw["taken"].lower())
        self.assertNotIn("write_script", saw["lacks"])  # no news for a person
        self.assertIn("There is no script chest_opens yet", saw["lacks"])

    def test_a_script_of_the_game_is_read_and_copied_where_it_hangs(self):
        """Edit led to a fault of the page beside each script that the game brings, and most of those that hang somewhere are the game's"""
        saw, folder = self.seen("with_foreign.mjs")
        self.assertEqual(saw["errors"], [])
        with self.subTest("it is read where it lies, and a copy takes its place"):
            self.assertEqual(saw["button"], "Open")
            self.assertRegex(saw["read"], r"(?s)^nw_lid\nFrom the game, where it stays as it is\..*int nLid = 7;.*Close\nMake my own copy$")
            self.assertEqual((saw["offers"], saw["shown"]), ("my_lid", "script:my_lid.nss"))
            self.assertIn("int nLid = 7;", saw["copy"])
            self.assertEqual(saw["hangs"], ["my_lid", "Edit"])
        with self.subTest("what nobody has written yet is begun under its name"):
            self.assertEqual((saw["begins"], saw["begun"], saw["still"]), ("not_yet", "script:not_yet.nss", ["not_yet", "Edit"]))
        with self.subTest("a name that is taken writes nothing over"):
            self.assertIn("There is a script not_yet already, and it was not written over", saw["taken"])

    def test_how_the_program_behaves_is_chosen_in_the_window(self):
        saw, folder = self.seen("with_options.mjs")
        self.assertEqual(saw["errors"], [])
        self.assertGreater(saw["many"], 12)  # those of the libraries, too
        self.assertEqual((saw["before"][0], saw["after"]), ("ask", ["offline", False, "it never looks on the web, and doesn't ask"]))
        self.assertEqual(saw["again"][0], saw["after"])
        with self.subTest("what only the user's own hand in the file changes stands fast"):
            self.assertTrue(saw["folder"][1] and saw["again"][1][:2] == ["button", True])
            self.assertIn("by hand in settings.txt", saw["again"][1][2])
        with self.subTest("what can't be is said, and what was before still counts"):
            self.assertIn("has to be a page", saw["wrong"][0])
            self.assertEqual(saw["wrong"][1], "browser")

    def test_a_conversation_goes_out_as_a_text_and_comes_in_again(self):
        saw, folder = self.seen("with_textpage.mjs")
        self.assertEqual(saw["errors"], [])
        self.assertEqual(saw["begun"], "Nobody has it yet.")  # and not which tool an agent would take now
        with self.subTest("a file that each program for texts opens"):
            self.assertEqual((saw["gone"]["name"], saw["gone"]["bytes"]), ("the_bed.txt", [0xEF, 0xBB, 0xBF]))
            self.assertIn("\r\n[1] Welcome! A bed?\r\n", saw["gone"]["text"])
        with self.subTest("what is other and what is new comes in, as one step"):
            self.assertEqual(saw["lines"], ["1 Welcome! Do you want a bed?", "1.1 Yes, please.", "1.1.1 Sleep well.", "1.2 No.", "1.2.1 Then farewell, and mind the step."])
            self.assertIn("read in from a text", saw["undo"])
            self.assertIn("4 lines are new: 1.1, 1.1.1, 1.2, 1.2.1", saw["told"])
            self.assertIn("    [1.2] > No.\r\n        [1.2.1] Then farewell,\r\n        and mind the step.", saw["again"])
            self.assertEqual(saw["back"], ["1 Welcome! A bed?"])
        with self.subTest("a translator gets it in German, and nobody else notices"):
            its = saw["german"]
            self.assertTrue(its["gone"].lstrip("\ufeff").startswith("The conversation the_bed in German\r\n"), its["gone"][:80])
            self.assertIn("        [1.1.1] Sleep well.", its["gone"])
            self.assertEqual((its["told"], its["lines"]), ("2 lines are in German now: 1.1, 1.1.1", saw["lines"]))
            self.assertIn("    [1.1] > Ja, bitte.\r\n        [1.1.1] Schlaf gut.\r\n    [1.2] > No.", its["again"])
        with self.subTest("another file changes nothing"):
            self.assertIn("No line with its number in brackets", saw["wrong"])
            self.assertEqual(saw["still"], saw["back"])

    def test_a_script_is_chosen_from_a_list_instead_of_written(self):
        saw, folder = self.seen("with_wizard.mjs")
        self.assertEqual(saw["errors"], [])
        self.assertEqual([one.partition(":")[0] for one in saw["kinds"]], ["I choose from a list", "I write it myself"])
        with self.subTest("it says what is still missing, and can't be made before"):
            self.assertEqual(saw["empty"], ["The script grows here, as you choose.", True])
            self.assertEqual(saw["lacks"], '"opens a shop" lacks an answer: Its tag')
        with self.subTest("it grows beside the choices"):
            for line in ("GiveXPToCreature(oPC, 75);", 'SpeakString("Well done!");', "(GetGold(oPC) >= 100)", "&& (GetIsNight())"):
                self.assertIn(line, saw["both"])
            self.assertTrue(saw["joined"] and saw["colored"] >= 5)
        with self.subTest("it stands in the module, compiled and without a fault"):
            code, faults = saw["reward"]
            self.assertEqual((faults, saw["may"][1]), ([], []))
            for line in ("object oPC = GetLastUsedBy();", "|| (GetIsNight())", "// Only once for each player", "// Gives the player 75 experience"):
                self.assertIn(line, code)
            self.assertRegex(saw["may"][0], r"return !\(GetLevelByClass\(\d+, oPC\) >= 1\);")
            self.assertLessEqual({"reward.nss", "reward.ncs", "may_enter.ncs"}, {*read_module(Path((folder / "data" / "where.txt").read_text("utf-8")) / "yard_agent.mod")})

    def test_any_file_of_the_module_its_haks_and_the_game_is_found_and_seen(self):
        """A script is read, a model and a picture are drawn, a sound can be heard, and a table opens from there"""
        saw, _ = self.seen("with_allfiles.mjs", before=lambda files: files | {"module.ifo": test_haklist.with_haks(files["module.ifo"], "oak")},
                           haks={"oak": {"lamps.2da": b"2DA V2.0\r\n\r\n   Label Light\r\n0  Brass 3\r\n", "oak_song.nss": b"// of oak\r\nvoid main() { }\r\n"}})
        self.assertEqual((saw["errors"], saw["said"]), ([], ""))
        self.assertIn("from the module", saw["first"])
        self.assertRegex(saw["kinds"][0], r"^All kinds \([\d,]+\)$")
        self.assertEqual(saw["oak"], ["oak_song.nss script \u00b7 from oak"])
        self.assertIn("// of oak\nvoid main() { }", saw["song"])
        self.assertRegex(saw["model"][0], r"plc_chest1\.mdl\s+Model, \d+ (?:KB|bytes), from the game\.")
        self.assertGreater(min(saw["model"][1], saw["picture"]), 3)
        self.assertEqual((saw["fits"], saw["sound"], saw["kept"]), (True, True, "Sounds and music"))

    def test_haks_come_into_the_module_with_a_click(self):
        """What they bring is in the palette at once, the upper one wins, and Undo takes them out again"""
        saw, _ = self.seen("with_haks.mjs", haks={name.lower(): {"oak_chest.utp": test_haklist.chest(f"{name} Chest")} for name in ("Oak", "Ash", "Elm")})
        self.assertEqual(saw["errors"], [])
        self.assertEqual([len(one) for one in saw["empty"]], [0, 3])
        self.assertEqual([[one.split()[0] for one in saw[when]] for when in ("added", "order", "now")], [["ash", "oak"], ["oak", "ash"], ["oak", "ash"]])
        self.assertIn("1 blueprint", saw["now"][0])
        self.assertEqual((saw["undo"], saw["said"]), ("Undo: Haks: oak, ash (Ctrl+Z)", ""))
        self.assertEqual((saw["oak"], saw["ash"], saw["none"], saw["back"]), (["Oak Chest"], ["Ash Chest"], [], []))
        self.assertEqual(saw["newer"], ["Elm Chest"])  # another file lies there now, and nobody has opened the module anew

    def test_the_file_window_goes_back_and_gives_away_and_saves_under_another_name(self):
        """All with clicks: what has changed since an earlier state, that state again, an area as an .erf, and a second module"""
        saw, _ = self.seen("with_files.mjs", haks={"oak": {"oak_chest.utp": test_haklist.chest("Oak Chest")}},
                           before=lambda files: {**files, "module.ifo": test_haklist.with_haks(files["module.ifo"], "oak"), "old_idea.nss": b"void main()\n{\n}\n"})
        self.assertEqual((saw["errors"], saw["said"]), ([], ""))
        self.assertEqual((saw["since"], saw["back"][0]), (["Great Hall: called Hall before"], "Hall"))
        self.assertIn("is back to how it was at", saw["back"][1])
        self.assertRegex(saw["compiled"], r"^All \d+ are in order\.$")
        self.assertIn(["script:old_idea.nss", "Script: nothing runs it or takes it in"], saw["idle"])
        self.assertFalse(saw["lone"])  # one click, and it is open
        self.assertEqual(saw["called"], "hall")
        self.assertRegex(saw["written"], r"hall\.erf$")
        self.assertRegex(" | ".join(saw["sayings"]), r"^It has no door\. \d\d:\d\d, it went wrong \| The mill is closed\. \d\d:\d\d$")
        self.assertRegex(saw["round"], r"^Does it survive a save\?\s+Yes\. All \d+ files of this module were written anew in a copy, and nothing in them was lost or changed\.(?s:.*)Your module was only read\.")
        with self.subTest("packed for players, with its hak and a text"):
            self.assertEqual(saw["pack"], ["oak.hak, less than 0.1 MB"])
            for words in ("yard 0.9.zip", "modules/yard.mod", "hak/oak.hak", "Somebody else made oak?"):
                self.assertIn(words, saw["packed"])
            self.assertNotRegex(saw["packed"], "leave_out|the user|an agent")
        self.assertIn("1 area: Hall", saw["holds"])
        self.assertLessEqual({"yard", "Yard by night"}, {*saw["modules"]})

    def test_a_folder_for_git_goes_to_others_and_comes_back(self):
        """What somebody else changes in it comes in, what both change is asked, and a new module is made out of it"""
        saw, _ = self.seen("with_folder.mjs")
        self.assertEqual((saw["errors"], saw["said"]), ([], ""))
        self.assertRegex(saw["folder"], r"git[\\/]yard$")
        self.assertEqual(len(saw["first"]), 1)  # nothing is there yet, so there is no news either
        self.assertRegex(saw["written"][0], r"^Saved as \d+ files: ")
        self.assertLessEqual({"areas/hall.are.json", "areas/hall.git.json", "module/module.ifo.json", "scripts/greet.nss"}, {*saw["files"]})
        self.assertFalse([name for name in saw["files"] if name.endswith(".ncs")])
        self.assertTrue(saw["changed"])
        self.assertEqual(saw["news"][1:], ["New in the folder, by somebody else: the area Long Hall", "All of your module is in it already."])
        self.assertIn("Changed: the area hall", saw["taken"])
        self.assertEqual(saw["undone"], saw["news"])  # Undo took it out again, and so it is new once more
        self.assertRegex(saw["both"][-1], "^Changed by both of you, each in another way: one thing")
        self.assertIn("your module doesn't have them yet: the area hall", saw["stopped"][0])
        self.assertEqual(saw["asked"], ["The area Bright Hall, name Yours Bright Hall Theirs Dark Hall"])
        self.assertEqual({*saw["narrow"]}, {True})  # each of it is as large as a finger, also on a phone
        self.assertIn("Changed by both of you, and both changes are in it: the area hall", saw["joined"])  # her comment came, and the name is yours
        self.assertEqual({*saw["together"]}, {"Bright Hall", "Hers: the roof leaks"})
        self.assertEqual(saw["after"][1:], ["Nobody else has changed anything in it.", "All of your module is in it already."])
        self.assertRegex(saw["may"], r"wants to save to .*far_away_\w+[\\/]our module\. It is outside")
        self.assertIn("It is no git repository yet. You make it one with GitHub Desktop (File > Add local repository), or with git init.", saw["new"])
        self.assertEqual(saw["far"], [".gitattributes", ".gitignore", "nasher.cfg", "src"])
        self.assertNotRegex(str({name: said for name, said in saw.items() if name != "files"}), r"share_work|[Tt]he user|\.json")
        self.assertIn("second_yard", saw["second"])

    def test_a_set_is_kept_and_stands_there_again_with_one_click(self):
        """Three things at once from the palette, with one Undo for all of them"""
        saw, _ = self.seen("with_sets.mjs")
        self.assertEqual((saw["errors"], saw["said"]), ([], ""))
        self.assertIn("The yard", saw["kept"])
        self.assertEqual((saw["begins"], saw["once"], saw["undone"], saw["sets"]), ([1, 2], [2, 4], [1, 2], 0))

    def test_one_listens_to_a_sound_before_one_takes_it(self):
        """In the palette, where it lies and in the long list of music. A second click ends it, and nothing is taken by that"""
        saw, _ = self.seen("with_hear.mjs")
        self.assertEqual(saw["errors"], [])
        self.assertEqual((saw["palette"], saw["there"]), ([[200, "audio/wav"]], [[200, "audio/wav"]]))
        self.assertEqual((saw["hand"], saw["stopped"], saw["music"], saw["open"]), (True, True, True, True))
        self.assertEqual(saw["lies"], ["as_an_crow1", "as_an_crow2"])

    def test_all_of_an_area_is_heard_at_once(self):
        """Its music and its background by day and by night, and the crows as soon as the picture is close to them. What is changed doesn't begin the tune anew"""
        def with_music(files):
            hall = load_gff(files["hall.git"])[0]
            hall["AreaProperties"] = gff.Struct(100, MusicDay=gff.Int(3), MusicNight=gff.Int(0), MusicDelay=gff.Int(900000), MusicBattle=gff.Int(0), AmbientSndDay=gff.Int(5), AmbientSndNight=gff.Int(6), AmbientSndDayVol=gff.Int(40),
                                                AmbientSndNitVol=gff.Int(90), EnvAudio=gff.Int(0))
            turns = load_gff(files["hall.are"])[0]
            turns["DayNightCycle"] = gff.Byte(1)  # where the sun never moves, an area sounds the same under each light
            return files | {"hall.git": packed(hall, b"GIT "), "hall.are": packed(turns, b"ARE "), "module.ifo": test_haklist.with_haks(files["module.ifo"], "oak")}
        sounds = test_smallgame.sounds()
        listed = lambda name, *rows: ("2DA V2.0\r\n\r\n Description Resource DisplayName\r\n" + "".join(f"{n} **** {row}\r\n" for n, row in enumerate(rows))).encode()
        tune = {"ambientmusic.2da": listed("", *["**** ****"] * 3, "my_tune A_tune"), "ambientsound.2da": listed("", *["**** ****"] * 5, "my_rain Rain", "my_wind Wind"), "my_tune.wav": sounds["al_cv_firecamp1.wav"],
                "my_rain.wav": sounds["al_wt_draft1.wav"], "my_wind.wav": sounds["al_wt_draft1.wav"]}
        saw, _ = self.seen("with_ears.mjs", before=with_music, haks={"oak": tune})
        self.assertEqual(saw["errors"], [])
        self.assertEqual(saw["before"], ["", 0], "no page makes a noise by itself")
        self.assertRegex(saw["day"][0], r"^A tune · Rain")
        self.assertGreater(saw["day"][1], 0.02, "it is really played")
        self.assertRegex(saw["night"], "^Wind")
        self.assertRegex(saw["near"], r"^A tune · Rain · crowcaws, (?:[1-6] m|right here)$")
        self.assertEqual(saw["changed"], [saw["near"], []])
        self.assertEqual((saw["off"], saw["script"]), (["", ["closed", "false"]], ["", "closed"]), "with a second click, and with something else to look at")

    def test_feats_clothes_and_powers_are_chosen_from_lists(self):
        """All that a person can do, wears and holds, and what an item can do: each from a list with a search, and away again with a click"""
        def who_casts(files):
            hall = load_gff(files["hall.git"])[0]
            hall["Creature List"][0] |= {"ClassList": gff.List([gff.Struct(2, Class=gff.Int(2), ClassLevel=gff.Short(5))]), "Int": gff.Byte(12)}
            return files | {"hall.git": packed(hall, b"GIT ")}
        saw, _ = self.seen("with_choices.mjs", before=who_casts)
        self.assertEqual((saw["errors"], saw["said"]), ([], ""))
        with self.subTest("a feat"):
            had, more, back = [[one.removesuffix(" \u00d7") for one in those] for those in saw["feats"]]
            self.assertEqual((sorted([*had, "Cleave"]), had), (more, back))
            self.assertIn("Cleave", saw["undo"])
        with self.subTest("an ability, and once more a day with the second click"):
            self.assertEqual([[one.split(", level")[0] for one in those] for those in saw["casts"]], [["Cone of Acid, 1 a day"], ["Cone of Acid, 2 a day"]])
        with self.subTest("a spell, once more a day with the second click, a stronger one, and away again"):
            self.assertEqual([[one.removesuffix(" \u00d7") for one in those] for those in saw["spells"]], [
                [], ["Small Flame, level 1, 1 a day"], ["Small Flame, level 1, 2 a day"], ["Small Flame, level 1, 2 a day", "Empowered Ray of Light, level 2, 1 a day"], ["Empowered Ray of Light, level 2, 1 a day"]])
            self.assertIn("Wizard, level 5, prepares for a day: 0 of 3 of level 0, 2 of 3 of level 1, 1 of 1 of level 2", saw["places"])
        with self.subTest("made into a vampire, and herself again with one step back"):
            none, vampire, strong, before = saw["into"]
            self.assertEqual((none, vampire), ("(none)", "Vampire"))
            self.assertEqual(json.loads(strong)[0], json.loads(before)[0] + 6)
        with self.subTest("a sword for the right hand, and the clothes stay on"):
            before, held, after = [dict(zip(("right", "chest"), (those[0], those[3]))) for those in saw["wears"]]
            self.assertEqual((before["right"], held["right"], after), ("Right hand nothing", "Right hand Longsword \u00d7", before))
            self.assertEqual((held["chest"], saw["asked"]), (before["chest"], "Right hand"))
        with self.subTest("a power, and how strong it is"):
            cold = "Damage Bonus : Cold [1d6 Damage] \u00d7"
            self.assertEqual(saw["powers"], [[], [cold], [cold, "Haste \u00d7"], ["Haste \u00d7"]])
            self.assertEqual(saw["steps"], ["Add a power", "Damage Bonus > Cold: how much"])

    def test_a_chest_is_raised_with_the_mouse_and_settles_on_the_ground(self):
        saw, _ = self.seen("with_heights.mjs")
        self.assertEqual(saw["errors"], [])
        self.assertEqual(saw["buttons"], ["Turn left", "Turn right", "Higher", "Lower", "Copy", "Take away"])
        with self.subTest("with Alt and the mouse"):
            self.assertEqual(saw["first"], 0)
            self.assertGreater(saw["up"], 0.2)
            self.assertEqual(saw["says"], f"Chest: {saw['up']:.2f} m above the ground")
            self.assertEqual(saw["undo"], f"Undo: {saw['says'].replace(':', '')} (Ctrl+Z)")
        with self.subTest("with the buttons and the keys"):
            self.assertAlmostEqual(saw["pressed"], saw["up"] + 0.3, places=2)
            self.assertAlmostEqual(saw["keys"], saw["up"] + 0.1, places=2)
        with self.subTest("near the ground it settles there"):
            self.assertEqual((saw["down"], saw["ground"], saw["settled"]), ("Chest: on the ground", 0, "Undo: Chest on the ground (Ctrl+Z)"))
        with self.subTest("two at once, as one step"):
            for got in saw["both"]:
                self.assertAlmostEqual(got, 0.5, places=2)
            self.assertEqual(saw["together"], "Undo: 2 placeables higher by 0.50 m (Ctrl+Z)")
        with self.subTest("somebody who walks can't be raised"):
            self.assertEqual(saw["hers"], ["Turn left", "Turn right", "Copy", "Take away"])
            self.assertIn("Only placeables and items", saw["said"])

    def test_a_door_leads_to_another_one_and_back(self):
        saw, folder = self.seen("with_leads.mjs")
        self.assertEqual((saw["errors"], saw["said"]), ([], ""))
        self.assertRegex(saw["title"], r"^Where does .+ lead\?$")
        self.assertEqual((saw["rows"][0], saw["before"]), ("Nowhere", "Nowhere"))
        self.assertEqual([where for where in saw["where"] if not re.fullmatch(r"|Hall at \d+, \d+, (only there and not back|leads .+)", where)], [])  # no code of ours
        self.assertEqual(saw["after"], saw["chosen"])
        self.assertRegex(saw["undo"], "leads to .+ in Hall and back")
        self.assertIn("leads to", saw["other"])
        doors = load_gff(read_module(Path((folder / "data" / "where.txt").read_text("utf-8")) / "yard_agent.mod")["hall.git"])[0]["Door List"]
        self.assertEqual([str(one["LinkedTo"]) for one in doors], [str(one["Tag"]) for one in reversed(doors)])

    def test_words_float_over_a_chest(self):
        saw, folder = self.seen("with_overit.mjs")
        self.assertEqual((saw["errors"], saw["said"], saw["before"], saw["after"]), ([], "", "", "The mill is closed."))
        self.assertIn("“The mill is closed.”", saw["row"])
        files = read_module(Path((folder / "data" / "where.txt").read_text("utf-8")) / "yard_agent.mod")
        its = load_gff(files["hall.git"])[0]["Placeable List"][1]
        self.assertEqual((str(its["OnUsed"]), int(its["Useable"])), ("nw_g0_convplac", 1))  # a click begins it
        self.assertIn(f"{its['Conversation']}.dlg", files)

    def test_a_window_of_ones_own_is_made_tried_and_opened_by_a_chest(self):
        saw, folder = self.seen("with_windows.mjs")
        self.assertEqual((saw["errors"], saw["said"], saw["button"]), ([], "", ["Go in", True]))
        self.assertIn("The old mill", saw["listed"])
        self.assertEqual([one.split()[:2] for one in saw["begins"]], [["1", "long"], ["2", "row"], ["2.1", "space"], ["2.2", "button"], ["2.3", "button"], ["2.4", "space"]])
        self.assertEqual([one.split()[1] for one in saw["moved"][:3]], ["input", "long", "row"])
        self.assertEqual([one.split()[1] for one in saw["changed"][:3]], ["long", "input", "row"])
        self.assertIn("3.2 button Open the door closes", saw["changed"])
        self.assertEqual(saw["tried"], 'The player has input = "Ada". The window closes')
        self.assertRegex(saw["undo"], "Opens A Window: mill")
        files = read_module(Path((folder / "data" / "where.txt").read_text("utf-8")) / "yard_agent.mod")
        self.assertEqual(json.loads(files["mill.jui"])["title"], "The old mill")
        its = load_gff(files["hall.git"])[0]["Placeable List"][0]
        self.assertEqual((str(its["OnUsed"]), [str(one["Value"]) for one in its["VarTable"] if str(one["Name"]) == "AU_WINDOW"]), ("au_window", ["mill"]))

    def test_what_is_fixed_in_place_stays_there_until_it_is_let_go(self):
        saw, _ = self.seen("with_fixed.mjs")
        self.assertEqual(saw["errors"], [])
        for how in ("dragged", "turned", "away"):
            with self.subTest(how):
                self.assertRegex(saw[how], "Chest is fixed in place")
        self.assertEqual((saw["listed"], saw["free"], saw["stays"]), ("Chest fixed", "Chest", saw["begins"]))
        self.assertNotEqual(saw["moved"], saw["begins"])
        self.assertRegex(saw["undo"], "^Undo: Chest moved")

    def test_a_chest_holds_things_by_chance(self):
        saw, folder = self.seen("with_chances.mjs")
        self.assertEqual((saw["errors"], saw["said"], saw["none"]), ([], "", [["Gold besides, at most", "", 0]]))
        self.assertEqual([one[1:] for one in saw["one"][:1]], [["100 %", 1]])
        (first, second, *rest) = saw["all"]
        self.assertEqual((first[1:], second[1:]), (["75 %", 3], ["25 %", 1]))
        self.assertEqual([one[2] for one in rest], [2, 100, 50, 0])
        self.assertRegex(saw["undo"], r"^Undo: Chest, By chance besides: 2 of: ")
        self.assertEqual([one[2] for one in saw["quick"]], [5, 1, 3, 100, 50, 0], "each goes on from the one before it")
        self.assertEqual((saw["less"][0][0], saw["less"][0][1]), (second[0], "100 %"))
        files = read_module(Path((folder / "data" / "where.txt").read_text("utf-8")) / "yard_agent.mod")
        its = load_gff(files["hall.git"])[0]["Placeable List"][0]
        self.assertEqual((str(its["OnOpen"]), "au_bychance.ncs" in files), ("au_bychance", True))

    def test_a_portrait_a_loading_screen_and_a_look_are_chosen_by_their_pictures(self):
        saw, _ = self.seen("with_faces.mjs")
        self.assertEqual((saw["errors"], saw["said"]), ([], ""))
        for label, had, now, shape, wide, high in (("Portrait", "hu f 20", "wolf", "tall", 84, 131), ("Loading Screen", "Random", "Ship01", "wide", 230, 74), ("Appearance Type", "plc chest1", "plc chest2", "solid", 56, 56)):
            its = saw["lists"][label]
            with self.subTest(label):
                self.assertEqual((its["had"], its["now"], its["shape"]), (had, now, shape))
                self.assertGreater(its["its"]["full"], 0.3)  # there is something in the picture
                self.assertEqual((its["beside"]["full"], its["beside"]["color"]), (its["its"]["full"], its["its"]["color"]))  # the same one stands beside the setting now
                self.assertGreaterEqual(its["its"]["width"], wide)
                self.assertAlmostEqual(its["its"]["height"] / its["its"]["width"], high / wide, delta=0.02)
        self.assertEqual(saw["lists"]["Portrait"]["rows"], 6)

    def test_kinds_are_hidden_and_the_mouse_goes_by_steps(self):
        def sunny(files):
            root, form = load_gff(files["hall.are"])[:2]
            for name, value in {"SunDiffuseColor": 0xFFFFFF, "SunAmbientColor": 0x503030}.items():
                root[name] = gff.Dword(value)
            root["SunShadows"], root["DayNightCycle"] = gff.Byte(1), gff.Byte(1)
            return files | {"hall.are": packed(root, form)}

        saw, _ = self.seen("with_layers.mjs", before=sunny)
        self.assertEqual((saw["errors"], saw["said"]), ([], ""))
        with self.subTest("what is hidden is neither seen nor chosen, and the button says so"):
            self.assertIn("Placeables 2", saw["kinds"])
            self.assertEqual((saw["hidden"], saw["shown"]), ("Show (2 hidden)", "Show"))
            self.assertEqual(saw["less"][0], [one for one in saw["signs"] if one != "Sound"])
            self.assertIn("2 placeables", saw["all"])
            self.assertNotRegex(saw["less"][1], "placeable|sound")
        with self.subTest("a chest stands on the grid, and turns by as much as was chosen"):
            self.assertEqual([round(value % 5, 2) for value in saw["put"][:2]], [0, 0], saw["put"])
            self.assertEqual((saw["turned"][2] - saw["put"][2]) % 360, 45)
        self.assertEqual((saw["shut"], saw["full"]), (True, True))
        self.assertTrue(saw["begins"].startswith("Players begin"), saw["begins"])
        with self.subTest("the camera landed while the mouse lay still, and what is in the hand is where the mouse is now"):
            self.assertRegex(saw["landed"], r"^Begins here: (4|5)\d\.\d, (5|6)\d\.\d$")  # players begin at 45, 55, and the mouse is where the picture shows it then
        with self.subTest("a way is measured from corner to corner, and nothing of it is written"):
            first, second, third = saw["way"]
            start, end = ([float(one) for one in re.findall(r"-?\d+\.\d", words)] for words in (first, second))
            self.assertRegex(first, r"^Begins here: ")
            self.assertRegex(second, r"^\d+\.\d m\. Running: ")
            self.assertAlmostEqual(end[0] / 4, end[1], delta=0.1)  # a player runs four meters in a second
            self.assertEqual([one % 5 for one in start], [0, 0], first)  # it keeps to the grid of five meters
            self.assertRegex(third, r"^\d+\.\d m, all of it \d+\.\d m\. Running: ")
            self.assertGreater(float(third.split("all of it ")[1].split(" m")[0]), end[0])
            self.assertEqual((saw["after"], len(start)), (["", True, True], 2))  # nothing is held, written or chosen by it
        with self.subTest("the edges of the tiles, shadows and fog come and go"):
            still, tiles, calm, shadows = saw["other"]
            self.assertLess(max(still, calm), 150, saw["other"])
            self.assertGreater(tiles, still + 200, saw["other"])
            self.assertGreater(shadows, calm + 200, saw["other"])
            self.assertEqual((saw["even"], saw["day"]), ([True, True], [[False, False]] * 3))  # in the light to work in there is neither, and then it says so
        with self.subTest("walls that are cut off give no black tops, and all is back with one click"):
            before, less, some, after, none = saw["cut"]
            self.assertGreater(before, 500)
            self.assertLess(less, before / 10)
            self.assertEqual((some, after, none), ("Show (cut at 1 m)", before, "Show"))
        with self.subTest("the hall from above is a picture"):
            wide, high, lit, title = saw["map"]
            self.assertEqual((wide, high, title), (576, 576, "Hall from above"))
            self.assertGreater(lit, 0.3)

    def test_a_text_is_found_and_said_in_other_words_everywhere(self):
        """In the search at the left, below what is called so: a click opens the very line"""
        saw, _ = self.seen("with_search.mjs")
        self.assertEqual((saw["errors"], saw["said"], saw["left"]), ([], "", 0))
        self.assertEqual({where.split(", ")[1] for _, where in saw["found"]}, {"line", "line 3"})
        self.assertRegex(saw["head"], r"^In texts and scripts \d+ Replace$")
        self.assertIn('SpeakString("Hello");', saw["line"])
        self.assertEqual(saw["undo"], 'Undo: "Hello" is "Welcome" everywhere (Ctrl+Z)')
        self.assertEqual([said.replace("Welcome", "Hello") for said, _ in saw["now"]], [said for said, _ in saw["found"]])
        self.assertEqual(saw["back"], saw["found"])

    def test_several_things_stand_in_a_row_and_look_one_way(self):
        saw, _ = self.seen("with_rows.mjs")
        self.assertEqual((saw["errors"], saw["said"]), ([], ""))
        along = lambda spots, side: [spot[side] for spot in spots]
        last = saw["begins"][2]
        self.assertGreater(len(set(along(saw["begins"], 1))), 1)
        with self.subTest("in one row with the one that was chosen last"):
            self.assertEqual(along(saw["line"], 1), [last[1]] * 3)
            self.assertEqual(along(saw["line"], 0), along(saw["begins"], 0))
        with self.subTest("the first and the last stay, with the same gaps between"):
            row = sorted(along(saw["even"], 0))
            self.assertEqual((row[0], row[-1]), (min(along(saw["line"], 0)), max(along(saw["line"], 0))))
            self.assertAlmostEqual(row[1] - row[0], row[2] - row[1], delta=0.02)
        with self.subTest("all look where the last one looks"):
            self.assertEqual(along(saw["face"], 2), [last[2]] * 3)
        with self.subTest("left becomes right"):
            self.assertEqual([round(row[0] + row[-1] - x, 1) for x in along(saw["face"], 0)], [round(x, 1) for x in along(saw["mirror"], 0)])
            self.assertEqual(along(saw["mirror"], 2), [-last[2] % 360] * 3)
        self.assertEqual(saw["undo"], "Undo: 1 creature and 2 placeables mirrored (Ctrl+Z)")
        self.assertEqual(saw["wide"], [[296, 348], [396, 348], [396, 368], [296, 368]])

    def test_several_things_get_the_same_setting(self):
        """What all of them have stands below their names, and a change of it is one step"""
        saw, _ = self.seen("with_shared.mjs")
        self.assertEqual((saw["errors"], saw["said"], saw["head"], saw["still"]), ([], "", "2 chosen", "2 chosen"))
        self.assertNotIn("Location", saw["tabs"])
        self.assertEqual(saw["tag"], ["", "different"])
        self.assertEqual((saw["before"], saw["locked"], saw["undo"]), ([False, False], [True, True], "Undo: 2 placeables, Locked: yes (Ctrl+Z)"))
        self.assertEqual((saw["tags"], saw["back"]), (["LOOT", "LOOT"], ["CHEST", ""]))

    def test_whole_areas_and_blueprints_are_chosen_and_changed_together(self):
        """With Ctrl or Shift at the left, as things are. What all of them have stands at the right, and a change of it is one step"""
        saw, _ = self.seen("with_together.mjs")
        self.assertEqual((saw["errors"], saw["said"]), ([], ""))
        self.assertEqual((sorted(saw["areas"]["chosen"]), saw["areas"]["head"], sorted(saw["areas"]["who"])), (["area:hall", "area:north_hall"], "2 chosen 2 areas", ["Hall", "North Hall"]))
        self.assertEqual((saw["rest"], saw["undone"], sorted(saw["still"]["chosen"])), ([True, True], [False, False], ["area:hall", "area:north_hall"]))
        self.assertEqual((sorted(saw["prints"]["chosen"]), saw["prints"]["head"], saw["tags"]), (["blueprint:ada.utc", "blueprint:bea.utc"], "2 chosen 2 blueprints", ["GUEST", "GUEST"]))
        self.assertIn("leads nowhere yet", saw["told"])
        self.assertNotRegex(saw["told"] + saw["quiet"], r"new_area|link_areas|Step 1")  # what an agent does next is no news for a person
        self.assertEqual((len(saw["one"]), saw["kept"] - saw["left"], saw["away"]), (1, 2, "Undo: 2 blueprints taken away (Ctrl+Z)"))

    def test_several_things_are_chosen_and_moved_together(self):
        saw, _ = self.seen("with_many.mjs")
        here = saw["begins"]
        self.assertEqual(saw["errors"], [])
        with self.subTest("a click with Ctrl adds one, and the right side says who they are"):
            self.assertEqual((saw["two"]["head"], saw["two"]["chosen"]), ("2 chosen Hall \u00b7 2 placeables", ["thing:hall/placeable/0", "thing:hall/placeable/1"]))
            self.assertEqual(saw["two"]["does"], ["Turn left", "Turn right", "Higher", "Lower", "Copy", "Take away"])
        with self.subTest("dragged by one of them, both go the same way, in one step"):
            ways = [[now - was for now, was in zip(saw["moved"]["at"][n], here["at"][n])] for n in (0, 1)]
            for one, other in zip(*ways):
                self.assertAlmostEqual(one, other, delta=0.03)
            self.assertGreater(abs(ways[0][0]) + abs(ways[0][1]), 1)
            self.assertEqual((saw["moved"]["undo"], saw["moved"]["chosen"]), ("Undo: 2 placeables moved (Ctrl+Z)", saw["two"]["chosen"]))
        with self.subTest("a half turn changes their places, and each looks the other way"):
            for n in (0, 1):
                for now, other in zip(saw["turned"]["at"][n], saw["moved"]["at"][1 - n]):
                    self.assertAlmostEqual(now, other, delta=0.03)
            self.assertEqual([(now - was) % 360 for now, was in zip(saw["faces"][1], saw["faces"][0])], [180, 180])
        with self.subTest("one more of each, and those are chosen then"):
            many = here["many"]
            self.assertEqual((saw["copied"]["many"], saw["copied"]["chosen"]), (many + 2, [f"thing:hall/placeable/{many}", f"thing:hall/placeable/{many + 1}"]))
            apart = [[at[1][k] - at[0][k] for k in (0, 1)] for at in (saw["copied"]["at"][-2:], saw["turned"]["at"][:2])]
            for new, old in zip(*apart):
                self.assertAlmostEqual(new, old, delta=0.03)
        with self.subTest("both gone, and as many steps back as were made"):
            self.assertEqual((saw["away"]["many"], saw["away"]["chosen"]), (many, ["area:hall"]))
            self.assertEqual((saw["back"]["at"], saw["back"]["undo"]), (here["at"], ""))
        with self.subTest("a frame takes all that is in it, Esc lets go of them"):
            self.assertEqual(sorted(saw["framed"]), ["Ada", "At the well", "Chest", "Chest", "Rats", "The smithy", "Under the arch", "crowcaws"])
            self.assertEqual((saw["mixed"]["undo"], saw["mixed"]["chosen"], saw["mixed"]["said"]), ("Undo: 1 creature, 2 placeables, 1 waypoint, 1 sound, 1 merchant, 1 trigger and 1 encounter turned by 345 degrees (Ctrl+Z)", saw["framed"], ""))
            self.assertEqual(len(saw["freed"]["chosen"]), 1)
            self.assertEqual(len(saw["all"]), saw["everything"])

    def test_a_trigger_is_stepped_on_and_a_spell_is_cast_at_somebody(self):
        def magic(files):
            """The trigger of the hall says something, and the module has one spell of its own"""
            from nwn.nwscript import comp
            root, form = load_gff(files["hall.git"])
            root["TriggerList"][0]["ScriptOnEnter"] = gff.ResRef("steps_in")
            files["hall.git"] = packed(root, form)
            code = {"steps_in": 'void main() { FloatingTextStringOnCreature("The floor creaks.", GetEnteringObject()); }',
                    "spark": "void main() { object oAt = GetSpellTargetObject(); int nHurt = GetReflexAdjustedDamage(10, oAt, 14); ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectDamage(nHurt, DAMAGE_TYPE_ELECTRICAL), oAt); }"}
            source = {**test_smallgame.functions(), **{f"{name}.nss": text.encode() for name, text in code.items()}}
            files.update({f"{name}.nss": text.encode() for name, text in code.items()} | {f"{name}.ncs": comp.Compiler(source.get, debug_info=False).compile(name)[0] for name in code})
            files["spells.2da"] = b"2DA V2.0\n\n    Label      Name  ImpactScript  HostileSetting  Innate\n0   Big_Spark  ****  spark         1               2\n1   Unmade     ****  ****          ****            0\n"
            return files
        saw, _ = self.seen("with_try.mjs", before=magic)
        self.assertEqual(saw["errors"], [])
        self.assertEqual((saw["hung"], saw["entered"]), (["OnEnter steps_in"], ["Over the player floats: The floor creaks."]))
        self.assertEqual((saw["found"], saw["cast"]), (["Big Spark level 2, harmful"], ["Ada loses 10 hit points: 128 damage"]))
        self.assertEqual(saw["saved"], ["Ada loses 5 hit points: 128 damage"])  # the small game has no names for its values. The same with another answer to "What if?"

    def test_the_right_mouse_button_says_what_one_can_do(self):
        saw, folder = self.seen("with_rightclick.mjs")
        self.assertEqual(saw["errors"], [])
        with self.subTest("what belongs to its kind comes first, then what the buttons do"):
            self.assertEqual(saw["ada"][:3], ["Its conversation talk", "What they carry", "Turn left ,"])
            self.assertIn("Open a shop", saw["ada"])
            self.assertEqual(saw["chest"][:5], ["Words over it", "What lies in it", "Lock it", "As usual*", "Open"])
            self.assertIn("Take away Delete", saw["chest"])
            self.assertEqual(saw["fixed"][:3], ["Words over it", "What lies in it", "Turn left ,"])
            self.assertIn("Switch it off", saw["sound"])
        with self.subTest("a click there does it"):
            self.assertEqual(saw["does"], ["Undo: Chest, Initial State: Open (Ctrl+Z)", ["As usual", "Open*"], "Undo: Chest, Locked: yes (Ctrl+Z)", "Unlock it"])
            self.assertEqual(saw["bag"], ["Add Items", "Add"])
            self.assertEqual(saw["talks"], "talk:talk.dlg")
        with self.subTest("at the left, with keys alone, and it goes away again"):
            self.assertIn("Copy Ctrl+D", saw["left"])
            self.assertEqual(saw["keys"], ["Turn left ,", False, "view"])
            self.assertEqual(saw["moved"], [False, False])  # the camera was moved with that button, or something was in the hand
        with self.subTest("on the bare ground"):
            self.assertEqual(saw["bare"][0], "Paste Chest Ctrl+V")
            self.assertEqual(saw["held"], "thing:hall/placeable/0")

    def test_all_that_the_mouse_does_works_with_keys_alone(self):
        saw, folder = self.seen("with_aim.mjs")
        with self.subTest("not one event of a mouse was needed"):
            self.assertEqual((saw["errors"], saw["mice"]), ([], 0))
        with self.subTest("what is taken in the palette with Enter hangs at the cross, in the picture"):
            self.assertEqual((saw["taken"]["held"], saw["taken"]["focus"]), (saw["row"], "view"))
            self.assertIn("With keys alone: the arrows move it, Enter puts it there.", saw["taken"]["hint"])
        with self.subTest("half a meter for each press, five times as far with Shift, and only a little with Ctrl"):
            self.assertEqual([round(there[n] - here[n], 1) for here, there, n in ((saw["first"], saw["right"], 0), (saw["right"], saw["far"], 1), (saw["far"], saw["fine"], 1))], [1.5, 2.5, -0.2])
            self.assertEqual([round(value * 2) / 2 for value in saw["first"]], saw["first"])  # it begins on a whole step
        with self.subTest("Enter puts it there, it stays in the hand, and after Esc the keys are in the palette again"):
            self.assertRegex(saw["put"]["undo"], "put there")
            self.assertEqual((saw["put"]["things"], saw["put"]["held"], saw["stood"]), (saw["taken"]["things"] + 1, saw["row"], saw["fine"]))
            self.assertEqual((saw["free"]["held"], saw["free"]["focus"], saw["free"]["hint"]), ("", "palette", ""))
            self.assertRegex(saw["scatter"]["undo"], r"^Undo: \d+ . plc_chest1 scattered")
            self.assertGreater(saw["scatter"]["things"], saw["put"]["things"] + 1)
        with self.subTest("the cross says what it points at, chooses it, and takes it along as long as the space bar is held"):
            self.assertRegex(saw["over"], f"^{saw['put']['title']}: ")
            self.assertEqual(saw["chosen"]["title"], saw["put"]["title"])
            self.assertEqual((saw["moved"]["at"], saw["moved"]["things"]), ([saw["stood"][0] - 2, saw["stood"][1]], saw["put"]["things"]))
            self.assertRegex(saw["moved"]["undo"], "moved to")
            self.assertEqual((saw["stays"]["at"], saw["stays"]["undo"]), (saw["moved"]["at"], saw["moved"]["undo"]))  # Esc before it was let go
            self.assertEqual(saw["menu"], "Words over it")  # that of the chest, not that of the ground
        with self.subTest("a frame with Shift, an outline with a press for each corner, and the ground"):
            self.assertEqual((saw["frame"]["from"], saw["frame"]["to"]), ([25, 26.8], [36, 15.8]))
            self.assertEqual(sorted(saw["frame"]["chosen"]), ["At the well", "Chest", "Chest", "Rats", "The smithy", "Under the arch", "plc_chest1"])  # Ada stands at 20.9, and the sound at 30
            self.assertTrue(saw["both"])
            self.assertIn("Space is the click", saw["draws"]["hint"])
            self.assertEqual(sorted(saw["trigger"]["marks"][-1]), sorted(saw["corners"]))
            self.assertTrue(saw["palette"])
            self.assertRegex(saw["tile"], r"^Water: corner \d, \d$")
            here, there, then = saw["cells"]  # a tile to the right, and with the button down two to the left
            by = [b - a for a, b in zip(here, there)]
            self.assertEqual((sorted(map(abs, by)), [b - a for a, b in zip(there, then)]), ([0, 1], [-2 * one for one in by]), saw["cells"])
            self.assertRegex(saw["ground"]["undo"], "^Undo: Water painted")
            self.assertRegex(saw["way"], r"^3\.0 m\b")
        with self.subTest("up is away from whoever looks, but always along the tiles"):
            before, turned = [[round(b - a, 2) for a, b in zip(*those)] for those in (saw["turned"][:2], saw["turned"][1:])]
            self.assertEqual([sorted(map(abs, by)) for by in (before, turned)], [[0, 1], [0, 1]], saw["turned"])
            self.assertNotEqual(before, turned)
        with self.subTest("a mouse that is moved takes over, and a turned tile is a floor for it, too"):
            self.assertEqual((saw["on"]["focus"], bool(saw["on"]["says"]), saw["off"]["says"], saw["off"]["hint"]), ("view", True, "", ""))
            self.assertEqual(saw["floor"], 1)

    def test_the_camera_goes_with_keys_alone(self):
        saw, _ = self.seen("with_steer.mjs")
        self.assertEqual((saw["errors"], saw.get("lost", [])), ([], []))  # once no sign was to be seen before and after a key, and all that was told of it was that None is no number
        for there, back in (("d", "a"), ("ArrowRight", "ArrowLeft")):  # to the right: so all that is seen goes to the left
            self.assertLess(saw[there][0], -20, saw)
            self.assertGreater(saw[back][0], 20, saw)
        self.assertGreater(saw["w"][1], 10, saw)  # what one goes to comes down in the picture
        self.assertLess(saw["s"][1], -10, saw)
        self.assertGreater(saw["+"][2], 1.03, saw)  # how far one comes depends on how many pictures a computer draws while the key is down
        self.assertLess(saw["-"][2], 0.97, saw)
        self.assertGreater(abs(saw["e"][0]) + abs(saw["e"][1]), 5, saw)
        self.assertGreater(saw["PageUp"][3], 1.02, saw)  # from higher up the ground takes more of the picture. The middle of all signs hardly moves, for those in front go down and those behind go up
        self.assertLess(saw["PageDown"][3], 0.98, saw)
        self.assertEqual((saw["ctrl"], saw["typed"]), ([0, 0, 1, 1], [0, 0, 1, 1]))  # a letter in the search is a letter
        with self.subTest("only the picture, and all around it comes back as it was"):
            self.assertEqual((saw["all"][:5], saw["all"][6]), ([True] * 5, "search"))
            self.assertEqual((saw["roomy"][:5], saw["roomy"][5:]), ([False] * 5, [1280, "view"]))  # the list with the caret is gone, so the keys are at the picture
            self.assertEqual(saw["back"][:6], saw["all"][:6])

    def test_where_it_is_used_and_a_click_goes_there(self):
        finds = b'void main()\r\n{\r\n    object oAda = GetObjectByTag("ADA");\r\n    SpeakString("Ada");\r\n}\r\n'
        saw, _ = self.seen("with_used.mjs", before=lambda files: {**files, "finds.nss": finds})
        self.assertEqual(saw["errors"], [])
        self.assertEqual(saw["tag"], [["finds", 'line 3: object oAda = GetObjectByTag("ADA");']])  # what somebody says is no name
        self.assertEqual(saw["line"], 'object oAda = GetObjectByTag("ADA");')  # the script is open there
        self.assertIn(["Ada", "says it, in Hall"], saw["talk"])
        self.assertRegex(saw["there"], "^(thing:hall/creature/0|blueprint:ada.utc)$")
        self.assertIn("Nothing else in the module names it", saw["quest"])

    def test_every_value_stands_in_the_tab_raw(self):
        """What no other tab has a place for: it is read by itself, keeps its kind, and what is open stays open"""
        saw, folder = self.seen("with_raw.mjs")
        self.assertEqual(saw["errors"], [])
        self.assertEqual((saw["kind"], saw["open"], saw["chosen"]), (["Tag", "cexostring"], "Raw", "thing:hall/creature/0"))
        self.assertIn("Tag: ADA_RAW", saw["undo"])
        self.assertIn("whole number", saw["wrong"])
        self.assertEqual((saw["stays"], saw["files"], saw["deep"]), ("7", ["hall.are", "hall.git"], "ADA_RAW"))
        self.assertTrue(saw["first"].startswith("0: "), saw["first"])
        modules = Path((folder / "data" / "where.txt").read_text("utf-8"))
        its = load_gff(read_module(modules / "yard_agent.mod")["hall.git"])[0]["Creature List"][0]
        self.assertEqual((str(its["Tag"]), "Brave" in its), ("ADA_RAW", False))

    def test_things_of_ones_own_come_from_a_few_questions(self):
        """The wizards of Aurora: a button in the palette asks, what is made hangs at the mouse, a trigger is drawn, and somebody who stands there opens a shop"""
        ask = {"creature": {"name": "Berta", "last": "Millwright", "gender": "Female", "job": "Fighter", "level": "3", "side": "Commoner"},
               "item": {"name": "Lantern of the Deep", "about": "It never went out.", "secret": True, "before": "An old lantern.", "dearer": "250", "plot": True},
               "placeable": {"name": "The iron chest", "use": "click", "script": "greet", "about": "A name is scratched into the lid.", "hard": "15"},
               "door": {"name": "The iron door", "lock": "pick", "hard": "25"}, "waypoint": {"name": "By the old well", "tag": "WP_OLD", "note": "The old well"}, "merchant": {"name": "The Copper Kettle", "gold": "500"},
               "sound": {"name": "The brook", "what": "a bell"}}
        prints = paper.prints("waypoint", {"way": "Waypoint"}) | paper.prints("merchant", {"empty": "Empty shop"}) | paper.prints("trigger", {"plain": "Plain"}) | paper.prints("encounter", {"pack": "Pack"})
        own = {name.replace("palstd", "palcus"): data for name, data in prints.items()}  # as blueprints of this module
        saw, _ = self.seen("with_wizards.mjs", json.dumps(ask), before=lambda files: {**files, **own})
        self.assertEqual(saw["errors"], [])
        for kind, its in {"creature": {"First Name": "Berta", "Last Name": "Millwright", "Tag": "BERTA", "Gender": "Female", "Classes": "Fighter 3", "Faction": "Commoner"},
                          "item": {"Item Name": "Lantern of the Deep", "Tag": "LANTERN_OF_THE_DEEP", "Identified": False, "Identified Description": "It never went out.", "Unidentified Description": "An old lantern.", "Additional Cost": 250, "Plot Item": True},
                          "placeable": {"Name": "The iron chest", "Tag": "THE_IRON_CHEST", "Static": False, "Useable": True, "Has Inventory": False, "OnUsed": "greet", "Description": "A name is scratched into the lid.", "Locked": True, "Open Lock DC": 15}}.items():
            with self.subTest(f"what was answered about the new {kind}"):
                self.assertEqual({label: saw["its"][kind].get(label) for label in its}, its)
        with self.subTest("a long list has a search, what has a look is seen, and the next one begins as what was chosen in the palette"):
            nothing, sword, all_ = (saw["found"][words] for words in ("nothing like it", "sword", ""))
            self.assertEqual((nothing[0], nothing[2], nothing[5]), ("", False, "Nothing is called so."))
            self.assertIn("sword", sword[5].lower())
            self.assertEqual((sword[2], sword[4], sword[1]), (True, 0, min(4, sword[3])))
            self.assertEqual((all_[0], all_[1], all_[2]), (sword[0], 1, True))  # what was found stays chosen in the whole list
            self.assertTrue(all_[3] > 12 and all_[4] and saw["seen"], all_)
            self.assertEqual(saw["next"], "lantern_of_the_d")  # a file of the game has 16 letters at most
        for kind, title in (("creature", "A new creature"), ("item", "A new item"), ("placeable", "A new placeable"), ("door", "A new door"), ("waypoint", "A new waypoint"), ("merchant", "A new shop"), ("sound", "A new sound"), ("trigger", "A new trigger"), ("encounter", "A new encounter")):
            self.assertEqual(saw["asks"][kind][:2], [f"{title} of your own", title])
        for kind, given in ask.items():
            with self.subTest(kind):
                self.assertIn(given["name"], saw["made"][kind])
                self.assertEqual(saw["lies"][kind], "put:door/the_iron_door" if kind == "door" else f"Undo: {given['name']} put there (Ctrl+Z)")  # the only doorway of the hall has its door already
        count = lambda kind: saw["last"].get(kind, 0) - saw["first"].get(kind, 0)
        self.assertEqual([count(kind) for kind in ("creature", "item", "placeable")], [1, 1, 1])
        self.assertEqual([count(kind) for kind in ("door", "waypoint", "store", "sound", "trigger", "encounter")], [0, 1, 1, 1, 1, 0])
        self.assertEqual(saw["trap"][:2], ["Undo: At the altar drawn (Ctrl+Z)", "At the altar"])
        self.assertEqual([sorted(some) for some in saw["words"]], [["At the altar", "Plain"], ["By the road", "Pack"]])  # both are in the palette from now on
        self.assertIn("A new encounter: By the road", saw["pack"])
        self.assertEqual(saw["trapped"], 2)  # the script that runs, and how hard it is to find
        self.assertEqual((saw["asks"]["door"][3], saw["asks"]["trigger"][3], saw["asks"]["encounter"][3]), (["hard", "key"], ["find", "apart"], ["who", "where", "when", "again"]))  # nobody is asked for the key of an open door
        self.assertIn('called "krakens"', saw["nobody"][0])
        self.assertNotRegex(saw["nobody"][0], "make_monster|find_blueprints|All about this tool")  # those are tools of an agent
        self.assertEqual(saw["nobody"][1], saw["pack"])
        self.assertEqual(saw["shop"][0], ["make_shop", {"area": "hall", "what": "Ada sells weapons and armor, for level 5, 20 percent cheaper, buys stolen goods"}])

    def test_there_is_no_copy_of_the_preview_page(self):
        """One page in two places: what is mended in it is mended in both"""
        every = {path.read_bytes(): path.name for path in (HERE.parent / "previewer").rglob("*") if path.is_file() and "node_modules" not in path.parts and path.stat().st_size > 200}
        self.assertEqual([path.name for path in HERE.rglob("*") if path.is_file() and path.read_bytes() in every], [])
        page = (HERE / "page" / "preview.js").read_text("utf-8")
        self.assertIn("$('shown').src = shown ? `${shown}${own ? '?alone' : ''}#whole` : 'about:blank';", page)  # it is loaded from the agent's own server

    def test_delete_pressed_twice_takes_only_one_away(self):
        """A thing, an entry of a list and a line of a talk go by their number, and the next one has it as soon as the first is gone"""
        saw, _ = self.seen("with_twice.mjs")
        self.assertEqual((saw["errors"], saw["had"], saw["back"]), ([], ["Chest", "Chest"], ["Chest", "Chest"]))
        self.assertEqual(saw["left"], [["Chest"], "Undo: Chest taken away (Ctrl+Z)"])
        self.assertEqual(saw["raw"][0], ["Chest"])
        self.assertEqual([one.split(" ", 1)[1] for one in saw["talk"]], ["They Well?", "Player Two.", "Player Three."])

    def test_a_palette_gets_folders_of_ones_own(self):
        """A new one, one in another, a blueprint in it, another name, and away with an empty one: each of them one step"""
        saw, _ = self.seen("with_folders.mjs")
        self.assertEqual((saw["errors"], saw["made"]), ([], ["Chairs \u2026", "Undo: New folder Shops > Chairs (Ctrl+Z)"]))
        self.assertEqual((saw["empty"], saw["full"]), (["Cancel", "Take it away", "Rename"], ["Cancel", "Rename"]))
        self.assertEqual((saw["holds"], saw["renamed"]), ("Chairs 1 \u2026", ["Seats 1 \u2026", "Undo: Folder Shops > Chairs: Seats (Ctrl+Z)"]))
        self.assertEqual((saw["gone"], saw["back"]), ("Undo: Folder Tables taken away (Ctrl+Z)", [["Shops", 1], ["Shops > Seats", 1], ["Tables", 0]]))


if __name__ == "__main__":
    unittest.main()
