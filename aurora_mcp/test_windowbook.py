"""Tests of windows of the module's own: what a line means, what stands in the file, who opens it, and that the two scripts do in the game what the window says. The scripts are compiled from their sources and run
here, by the machine of the library "life". """
import ast
import hashlib
import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent / "libraries" / "life")]  # the engine, and the library with the machine
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
import asking  # noqa: E402
import creatures  # noqa: E402
import dialogs  # noqa: E402
import everywhere  # noqa: E402
import filenames  # noqa: E402
import merging  # noqa: E402
import module_check  # noqa: E402
import panels  # noqa: E402
import parcel  # noqa: E402
import release  # noqa: E402
import takeover  # noqa: E402
import test_panels  # noqa: E402
import test_scripts  # noqa: E402
import test_smallgame  # noqa: E402
import unused  # noqa: E402
import uses  # noqa: E402
import windowbook  # noqa: E402
from module_check import load_gff, scripts_of, variables_of, with_variables  # noqa: E402
from nwn import gff  # noqa: E402
from nwn.nwscript import Object  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402

USED, ENTERS, NOBODY = 9012, 7001, test_scripts.NOBODY
BOARD = "text: Wolves! | color gold\nrow\n  tick: I am brave | name brave | start yes\n  input: Your name | name who | most 20 | width 150\nrow\n  space\n  button: I will go | runs hunt | closes\n  button: More | opens other | tip Who else?"


def new(files, what, **values):
    changed, said, gone = windowbook.changed(files, what, {name.replace("_", " "): value for name, value in values.items()})
    files |= changed
    for name in gone:
        del files[name]
    return said


def source(name):
    file = windowbook.SCRIPTS / name
    return file.read_bytes().replace(b"\r\n", b"\n") if file.is_file() else test_smallgame.functions().get(name)


class Lines(unittest.TestCase):
    def setUp(self):
        self.files = {}

    def window(self, name="board"):
        return windowbook.read(self.files[f"{name}.jui"])

    def refused(self, words, what="board", **values):
        before = dict(self.files)
        with self.assertRaisesRegex(ValueError, words):
            new(self.files, what, **values)
        self.assertEqual(self.files, before)

    def test_each_beginning_is_whole_and_says_itself(self):
        """Written out as lines and read in again it is the same window, and all of it fits"""
        for start in windowbook.STARTS:
            with self.subTest(start):
                said = new(self.files, start, New=start)
                window = self.window(start)
                self.assertEqual([one for one in said if one.startswith("LOOK")], [])
                self.assertEqual(window["geometry"]["h"], windowbook.fitting(window))
                self.assertEqual((window["version"], window["root"]["type"]), (1, "col"))
                new(self.files, start, Content=windowbook.outline(window))
                self.assertEqual(self.window(start), window)

    def test_lines_become_what_the_game_wants(self):
        new(self.files, "board", Content=BOARD, Title="Notice board")
        text, first, second = self.window()["root"]["children"]
        self.assertEqual((text["type"], text["value"], text["foreground_color"], text["text_halign"]), ("label", "Wolves!", {"r": 240, "g": 196, "b": 88, "a": 255}, 1))
        tick, field = first["children"]
        self.assertEqual((tick["type"], tick["label"], tick["value"], tick["id"]), ("check", "I am brave", {"bind": "brave"}, "brave"))
        self.assertEqual((field["type"], field["label"], field["value"], field["max"], field["width"]), ("textedit", "Your name", {"bind": "who"}, 20, 150))
        self.assertEqual([one["type"] for one in second["children"]], ["spacer", "button", "button"])
        self.assertEqual(self.window()["au"], {"start": {"brave": True, "who": ""}, "does": {"i_will_go": {"runs": "hunt", "closes": True}, "more": {"opens": "other"}}})
        self.assertTrue(self.files["board.jui"].isascii(), "whatever the game takes the letters for")
        self.assertEqual({*self.files}, {"board.jui", "au_window.nss", "au_window.ncs", "au_windowdo.nss", "au_windowdo.ncs"})

    def test_several_to_choose_from(self):
        new(self.files, "board", Content="choice: Ale, Mead, Water | name drink | start Mead\noptions: North; South, by the sea | across\ntabs: One, Two\nslider | from 1 | to 5 | start 3\nbar | start 30\ncolor | start #102030")
        drink, way, tabs, slider, bar, color = self.window()["root"]["children"]
        self.assertEqual((drink["elements"], self.window()["au"]["start"]["drink"]), ([["Ale", 0], ["Mead", 1], ["Water", 2]], 1))
        self.assertEqual((way["elements"], way["direction"], way["height"]), (["North", "South, by the sea"], 0, 25))
        self.assertEqual((tabs["type"], slider["min"], slider["max"], bar["value"]), ("tabbar", 1, 5, 0.3))
        self.assertEqual(self.window()["au"]["start"][color["id"]], {"r": 16, "g": 32, "b": 48, "a": 255})
        new(self.files, "board > drink", Words="Ale, Wine")
        self.assertEqual(self.window()["au"]["start"]["drink"], 1)
        new(self.files, "board > drink", Words="Wine")
        self.assertEqual(self.window()["au"]["start"]["drink"], 0, "what was chosen isn't there any more")
        self.refused("'Beer' is none of Wine", "board > drink", Start="Beer")

    def test_a_script_fills_in_what_stands_in_braces(self):
        new(self.files, "board", New="empty")
        new(self.files, "board > 1", Words="{gold}", Start="0 gold")
        self.assertEqual((self.window()["root"]["children"][0]["value"], self.window()["au"]["start"]), ({"bind": "gold"}, {"gold": "0 gold"}))
        self.assertIn("text: {gold} | start 0 gold", windowbook.outline(self.window()))
        self.refused("stands alone", "board > 1", Words="You have {gold}")
        new(self.files, "board > 1", Words="Plain")
        self.assertEqual(self.window()["root"]["children"][0]["value"], "Plain")

    def test_parts_are_put_in_moved_and_taken_away(self):
        new(self.files, "board", New="notice")
        self.assertRegex(new(self.files, "board > 2", Add="button: Ask | closes")[0], r"button \"Ask\" \(ask\) is there at 2\.4")
        self.assertRegex(new(self.files, "board > ask", Move="up")[0], r"stands at 2\.3 now")
        self.assertRegex(new(self.files, "board > 1", Add="text: Below")[0], r"is there at 2$")
        self.assertRegex(new(self.files, "board > 1", Add_Before="text: Above")[0], r"is there at 1$")
        self.assertEqual(self.window()["geometry"]["h"], windowbook.fitting(self.window()), "the window grew with it")
        new(self.files, "board > ask", Remove=True)
        self.assertNotIn("ask", self.window()["au"]["does"])
        self.assertEqual([windowbook.short(self.window(), part) for _, part, _ in windowbook.walked(self.window()["root"])][-4:], ["row", "space", 'button "Close" (close)', "space"])
        self.refused("It is the first one there already", "board > 1", Move="up")
        self.refused("There is no part '9' in it. It has: 1 text \"Above\"", "board > 9", Words="x")

    def test_a_frame_holds_one_and_gets_a_column_for_more(self):
        new(self.files, "board", Content="frame | height 90\n  text: A\n  text: B")
        frame, = self.window()["root"]["children"]
        self.assertEqual(([one["type"] for one in frame["children"]], len(frame["children"][0]["children"])), (["col"], 2))
        new(self.files, "board", Content="frame | height 90\n  text: A")
        new(self.files, "board > 1", Add="text: B")
        frame, = self.window()["root"]["children"]
        self.assertEqual([[inner["value"] for inner in one["children"]] for one in frame["children"]], [["A", "B"]])

    def test_a_name_goes_along_with_what_it_does(self):
        new(self.files, "board", Content=BOARD)
        new(self.files, "board > brave", Name="bold")
        new(self.files, "board > i_will_go", Name="go")
        ours = self.window()["au"]
        self.assertEqual((ours["start"], ours["does"]["go"]), ({"bold": True, "who": ""}, {"runs": "hunt", "closes": True}))
        self.assertEqual(self.window()["root"]["children"][1]["children"][0]["value"], {"bind": "bold"})
        self.refused("Another part is called Go already", "board > who", Name="Go")
        self.refused("can't be the name of a part", "board > who", Name="1st")

    def test_what_is_wrong_changes_nothing_and_is_told(self):
        new(self.files, "board", New="notice")
        for words, values in {"Line 2 begins with 'knob'": {"Content": "text: A\nknob: B"}, "'big' is no setting": {"Content": "text: A | big yes"}, "Only a row, a column or a frame holds others": {"Content": "text: A\n  text: B"},
                              "Nobody presses a text": {"Content": "text: A | closes"}, "is no color": {"Content": "text: A | color pinkish-brown"}, "A space has no words": {"Content": "space: A"}, "There is a window board already": {"New": "notice"},
                              "'colour of the bar' is no setting|'colourofthebar' is no setting": {"Colour of the bar": "red"}, "Place is middle, mouse": {"Place": "somewhere"}, "Width is a number from 100 to 2000": {"Width": 5}}.items():
            with self.subTest(words):
                with self.assertRaisesRegex(ValueError, words) as told:
                    windowbook.changed(self.files, "board", values)
                self.assertTrue(str(told.exception).endswith("Nothing was changed."))
        self.refused("There is no window 'bord'. There are: board", "bord", Title="x")
        self.refused("A text has one line", "board", Add="text: A\\nB")

    def test_what_the_guide_says_works(self):
        """Its examples one after the other, as an agent would send them"""
        text = Path(windowbook.__file__).with_name("guides").joinpath("own_windows.md").read_text("utf-8")
        calls = [ast.parse(re.sub(r"\btrue\b", "True", call), mode="eval").body for block in re.findall(r"```\n(.+?)```", text, re.S) for call in re.findall(r"^set_properties\(.+?\)$", block, re.S | re.M)]
        given = [[ast.literal_eval(one) for one in call.args] for call in calls]
        for what, values in given:
            if what.startswith("window > "):
                self.assertEqual([one for one in new(self.files, what[9:], **values) if one.startswith("LOOK") and "there is no " not in one], [], what)  # the script and the second window come later
        self.assertEqual((len(given), sorted(name for name in self.files if name.endswith(".jui"))), (7, ["board.jui", "hunt.jui", "hunt_2.jui"]))
        self.assertRegex(windowbook.outline(self.window("hunt")), r"button: I'll do it .*\| runs hunt_begins \| closes")
        for word in ("Title", "Width", "Height", "Content", *re.findall(r"`([A-Z][a-z]*(?: [A-Z][a-z]*)*)`", text)):
            self.assertIn(windowbook.plain(word), windowbook.plain(Path(windowbook.__file__).read_text("utf-8")), word)

    def test_what_somebody_should_know(self):
        said = new(self.files, "board", Content="text: A\nbutton: B\nbutton: C | opens other | runs there", Has_A_Cross=False, Height=50)
        self.assertRegex("\n".join(said), r"(?s)needs a height of about \d+, and the window has 50.*nothing happens with button \"B\".*there is no window other yet.*there is no script there")
        self.assertRegex("\n".join(new(self.files, "board", Content="text: A")), "nobody can close it")

    def test_a_window_of_somebody_else_is_kept_whole(self):
        """Parts that we don't know, drawings and settings of theirs stay as they are, and only what one changes is other than before"""
        theirs = {"version": 1, "title": {"bind": "t"}, "geometry": {"bind": "g"}, "closable": True, "root": {"type": "col", "children": [
            {"type": "list", "row_count": 3, "row_template": []}, {"type": "label", "value": {"strref": 12}, "draw_list": [{"type": 3}], "aspect": 2.0}, {"type": "button", "label": "Go", "id": "go", "encouraged": True}]}}
        self.files["theirs.jui"] = json.dumps(theirs).encode()
        self.assertEqual(windowbook.listed(self.files), [["theirs.jui", "{t}", "theirs, 3 parts"]])
        self.assertRegex(windowbook.outline(theirs), r"list \| \(and list\)\ntext: \(text 12 of the game\) \| .*\(and aspect, draw_list\)|list \| \(and list\)\ntext: \(text 12 of the game\).*\(and draw_list, aspect\)")
        self.refused("has parts that lines can't say", "theirs", Content="text: A")
        self.refused("A script says where this window stands", "theirs", Width=300)
        new(self.files, "theirs > go", Closes=True)
        after = self.window("theirs")
        self.assertEqual(after.pop("au"), {"does": {"go": {"closes": True}}})
        self.assertEqual(after, theirs)
        self.assertEqual(asking.windowbook.tabs(self.files, "theirs", "1")["Basic"][0]["kind"], "said")
        self.assertEqual(windowbook.page(self.files["theirs.jui"], "theirs")["root"]["below"][0]["kind"], "list")
        for broken in (b"{", b"[1]", b"\xff"):
            self.assertEqual(len(windowbook.listed({"x.jui": broken})), 1)

    def test_it_is_copied_renamed_and_taken_away_only_if_nobody_opens_it(self):
        new(self.files, "board", New="notice")
        self.assertEqual(new(self.files, "board", Copy_To="Second Board"), ["New window second_board, like board"])
        self.assertEqual(self.files["second_board.jui"], self.files["board.jui"])
        new(self.files, "second_board > close", Opens="board")
        self.refused("The window board is opened by the window second_board. Take it from there first", Remove=True)
        self.refused("they know it by this name", Name="other")
        new(self.files, "second_board", Name="third")
        self.assertEqual({name for name in self.files if name.endswith(".jui")}, {"board.jui", "third.jui"})
        new(self.files, "third", Remove=True)
        new(self.files, "board", Remove=True)
        self.assertEqual([name for name in self.files if name.endswith(".jui")], [])


class Player(test_scripts.World):
    """Somebody before a thing that opens windows. files: the windows of the module"""
    def __init__(self, files, talk=False, **variables):
        for script in (windowbook.OPENS, windowbook.HEARS):
            test_scripts.built.setdefault(script, Compiler(source, debug_info=True).compile(f"{script}.nss")[:2])
        super().__init__({"vars": variables, "tag": "BOARD"}, {"name": "Hero", "pc": True}, {"name": "Wolf"})
        self.files, self.talk, self.hero, self.open, self.given, self.gives, self.logs = files, talk, Object(2), {}, {}, {}, []

    def params(self, **given):
        self.given = given
        return self

    def opens(self, event=USED, who=None):
        self.happens(event, windowbook.OPENS, who=who or self.hero)
        return self.open

    def press(self, number, part, kind="click"):
        self.event_ = (self.hero, number, part, kind)
        self.me = self.hero  # it is the player to whom this happens
        return [one for one in self.happens(0, windowbook.HEARS, who=self.hero) if one[0] in ("runs", "closed")]

    # ---- what the scripts ask --------------------------------------------------------------------------
    GetLastUsedBy = GetEnteringObject = lambda self, *_: self.event.get("who", NOBODY)
    GetPCSpeaker = lambda self, *_: self.event.get("who", NOBODY) if self.talk else NOBODY
    GetIsPC = lambda self, who: int(bool(self.one(who).get("pc")))
    GetScriptParam = lambda self, name: self.given.get(name, "")
    ResManGetFileContents = lambda self, name, kind, *_: self.files.get(f"{name}.jui", b"").decode("ascii") if kind == 2083 else ""
    WriteTimestampedLogEntry = lambda self, words: self.logs.append(words)
    NuiGetEventType = lambda self: self.event_[3]
    NuiGetEventPlayer = lambda self: self.event_[0]
    NuiGetEventWindow = lambda self: self.event_[1]
    NuiGetEventElement = lambda self: self.event_[2]
    NuiGetWindowId = lambda self, who, number: self.open[number]["id"]
    NuiGetUserData = lambda self, who, number: self.open[number]["data"]
    NuiGetBind = lambda self, who, number, name: self.open[number]["binds"].get(name)
    JsonGetType = lambda self, one: next(n for n, kind in ((1, dict), (2, list), (3, str), (6, bool), (4, int), (5, float), (0, object)) if isinstance(one, kind))
    JsonObjectGet = lambda self, whole, key, *_: whole.get(key) if isinstance(whole, dict) else None
    JsonObjectSet = lambda self, whole, key, value: {**whole, key: value}
    JsonObjectDel = lambda self, whole, key: {name: value for name, value in whole.items() if name != key}
    JsonObjectKeys = lambda self, whole: [*whole] if isinstance(whole, dict) else []
    JsonGetLength = lambda self, those: len(those)
    JsonArrayGet = lambda self, those, n: those[n]
    JsonGetString = lambda self, one: one if isinstance(one, str) else ""
    JsonGetInt = lambda self, one: int(one) if isinstance(one, (int, float)) else 0
    JsonGetFloat = lambda self, one: float(one or 0)
    FloatToInt = lambda self, one: int(one)

    def JsonParse(self, text, *_):
        try:
            return json.loads(text)
        except ValueError:
            return None

    def SetScriptParam(self, name, value):
        self.gives[name] = value

    def ExecuteScript(self, name, who):
        """The next script gets the values that were set, and only that one"""
        before, self.given, self.gives = self.given, self.gives, {}
        self.did.append(("runs", name, who, self.given))
        if name in (windowbook.OPENS, windowbook.HEARS):
            test_scripts.Machine(name, self, who).run()
        self.given = before

    def NuiCreate(self, who, window, name, script):
        self.open[number := len(self.open) + 1] = {"who": who, "window": window, "id": name, "script": script, "binds": {}, "data": None}
        return number

    def NuiSetUserData(self, who, number, data):
        self.open[number]["data"] = data

    def NuiSetBind(self, who, number, name, value):
        self.open[number]["binds"][name] = value

    def NuiDestroy(self, who, number):
        self.did.append(("closed", self.open[number]["id"]))

    def SetLocalJson(self, who, name, value):
        self.vars[who, name] = value

    SetLocalObject = SetLocalJson

    def knows(self, name):
        """What the player has from the window, for the scripts"""
        return self.vars.get((self.hero, name))


class InTheGame(unittest.TestCase):
    def setUp(self):
        self.files = {}
        new(self.files, "board", Content=BOARD, Title="Notice board")
        new(self.files, "other", New="notice")

    def test_it_opens_for_whoever_uses_the_thing(self):
        player = Player(self.files, AU_WINDOW="board")
        one = player.opens()[1]
        self.assertEqual((one["who"], one["id"], one["script"], one["window"]["title"]), (player.hero, "board", "au_windowdo", "Notice board"))
        self.assertNotIn("au", one["window"], "what is ours the game doesn't hear of")
        self.assertEqual(one["window"]["geometry"], {"bind": "au_at"}, "else nobody could move it")
        self.assertEqual({name: one["binds"][name] for name in ("brave", "who")}, {"brave": True, "who": ""})
        self.assertEqual(one["binds"]["au_at"]["w"], 400.0)
        self.assertEqual(player.knows("AU_WINDOW_OF"), Object(1))

    def test_only_players_see_it_and_one_that_is_missing_is_logged(self):
        self.assertEqual(Player(self.files, AU_WINDOW="board").opens(ENTERS, Object(3)), {})
        player = Player(self.files, AU_WINDOW="gone")
        self.assertEqual((player.opens(), player.logs), ({}, ["au_window: there is no window gone"]))

    def test_what_stood_there_before_still_runs(self):
        player = Player(self.files, AU_WINDOW="board", AU_WINDOW_USED="old_one", AU_WINDOW_ENTER="other_one")
        player.opens()
        self.assertEqual([one for one in player.did if one[0] == "runs"], [("runs", "old_one", Object(1), {})])

    def test_in_a_conversation_it_is_named_by_the_value(self):
        player = Player(self.files, talk=True).params(AU_WINDOW="other")
        self.assertEqual(player.opens(0)[1]["id"], "other")

    def test_a_button_keeps_what_was_filled_in_runs_and_closes(self):
        player = Player(self.files, AU_WINDOW="board")
        player.opens()[1]["binds"] |= {"who": "Ada", "brave": False}
        self.assertEqual(player.press(1, "i_will_go"), [("runs", "hunt", player.hero, {"AU_PART": "i_will_go", "AU_WINDOW": "board"}), ("closed", "board")])
        self.assertEqual((player.knows("who"), player.knows("brave")), ("Ada", 0))
        self.assertEqual([player.press(1, "i_will_go", "mousedown"), player.press(1, "brave")], [[], []], "the mouse button alone does nothing, and a tick neither")

    def test_a_button_opens_another_one(self):
        player = Player(self.files, AU_WINDOW="board")
        player.opens()
        self.assertEqual(player.press(1, "more"), [("closed", "board"), ("runs", "au_window", player.hero, {"AU_WINDOW": "other"})])
        self.assertEqual((player.open[2]["id"], player.open[2]["who"]), ("other", player.hero))
        self.assertEqual(player.knows("AU_WINDOW_OF"), Object(1), "it is still the board that opened it")

    def test_the_scripts_are_those_of_their_sources(self):
        rows = dict(line.split() for line in (windowbook.SCRIPTS / "compiled.txt").read_text("utf-8").splitlines() if line and not line.startswith("#"))
        for name in (windowbook.OPENS, windowbook.HEARS):
            self.assertEqual(rows[name], hashlib.sha256(source(f"{name}.nss")).hexdigest(), "The source was changed: compile it and put its fingerprint into compiled.txt")


class InTheModule(test_panels.Window):
    """As our toolset asks and as an agent says it, see test_panels.Window"""
    def setUp(self):
        super().setUp()
        self.set("window > board", {"New": "question", "Title": "The mill"})

    def set(self, what, values):
        return test_panels.called("set_properties", test_panels.by_hand("x"), what=what, values=values)

    def files(self):
        return aurora_files()

    def test_it_is_in_the_list_and_has_its_fields(self):
        tree = panels.tree(session(), session_about(self))
        self.assertEqual(tree["windows"], [["board.jui", "The mill", "board, 3 parts"]])
        self.assertEqual([one["now"] for one in self.fields("window:board.jui")[1].values() if one["label"] in ("Title", "Has A Cross")], ["The mill", True])
        fields = self.fields("part:board.jui/2.2")[1]
        self.assertEqual((fields["Words"]["now"], fields["Closes"]["now"], fields["Width"]["now"], fields["Runs"]["from"]), ("Go in", True, 130, "script"))

    def test_a_sign_opens_it(self):
        self.change("thing:hall/placeable/0", {"Opens A Window": "board"})
        chest = load_gff(self.files()["hall.git"])[0]["Placeable List"][0]
        self.assertEqual((scripts_of(chest, "OnUsed")[0], variables_of(chest)["AU_WINDOW"], int(chest["Useable"])), ("au_window", "board", 1))
        self.assertEqual(self.fields("thing:hall/placeable/0")[1]["Opens A Window"]["now"], "board")
        self.assertIn("in hall", self.fields("window:board.jui")[1]["Who opens it"]["now"])
        with self.assertRaisesRegex(Exception, "The window board is opened by .* in hall. Take it from there first"):
            self.set("window > board", {"Remove": True})
        self.change("thing:hall/placeable/0", {"Opens A Window": ""})
        chest = load_gff(self.files()["hall.git"])[0]["Placeable List"][0]
        self.assertNotIn("au_window", scripts_of(chest, "OnUsed"))
        self.assertNotIn("AU_WINDOW", variables_of(chest))
        self.set("window > board", {"Remove": True})
        self.assertNotIn("board.jui", self.files())

    def test_a_conversation_opens_it(self):
        talk = {"smith.dlg": dialogs.written(dialogs.understood([{"text": "Read this.", "do": "au_window", "do_values": {"AU_WINDOW": "board"}}])[0])}
        self.assertEqual(windowbook.openers(self.files() | talk, "board"), ["the conversation smith"])


class AsPartOfAModule(unittest.TestCase):
    """What else goes through the files of a module knows windows, too: what they run is used, and they go along"""
    def setUp(self):
        self.files = {"hunt.nss": b"void main() {}", "hunt.ncs": b"NCS V1.0", "lonely.nss": b"void main() {}"}
        new(self.files, "board", Content=BOARD, Title="Notice board")
        new(self.files, "other", New="picture")
        new(self.files, "alone", New="notice", Title="Nobody opens me")
        sign = gff.Struct(0xFFFFFFFF, Tag=gff.CExoString("SIGN"), LocName=creatures.text("Sign"))
        with_variables(sign, {"AU_WINDOW": "board"})
        self.files["sign.utp"] = module_check.packed(sign, b"UTP ")

    def test_what_nobody_uses(self):
        self.assertEqual([one[0] for one in unused.found(self.files) if one[0].endswith((".jui", ".nss")) and not one[0].startswith("au_")], ["lonely.nss", "alone.jui"])
        self.assertEqual(next(one[1:] for one in unused.found(self.files) if one[0] == "alone.jui"), ("Nobody opens me", "nobody opens it"))

    def test_a_word_is_found_and_changed_in_the_whole_module(self):
        self.assertEqual(everywhere.found(self.files, "brave")[0], [["part:board.jui/2.1", "words", "I am brave", "board.jui"]])
        self.assertEqual(everywhere.found(self.files, "notice board")[0][0][:2], ["window:board.jui", "title"])
        trees, _, many = everywhere.replaced(self.files, "Notice", "Black")
        self.assertEqual((many, windowbook.read(trees["board.jui"])["title"]), (1, "Black board"))
        new(self.files, "board", Add="choice: Ale, Mead | tip Old ale")
        after = windowbook.read(everywhere.replaced(self.files, "Ale", "Wine")[0]["board.jui"])["root"]["children"][-1]
        self.assertEqual((after["elements"], after["tooltip"]), ([["Wine", 0], ["Mead", 1]], "Old ale"), "letter by letter, as everywhere")

    def test_who_uses_it(self):
        self.assertEqual(uses.used(self.files, "script:hunt.nss")["rows"], [["window:board.jui", "Notice board", "a button runs it", "board.jui"]])
        self.assertEqual(uses.used(self.files, "window:other.jui")["rows"], [["window:board.jui", "Notice board", "a button opens it", "board.jui"]])
        self.assertEqual([row[:3] for row in uses.used(self.files, "window:board.jui")["rows"]], [["blueprint:sign.utp", "Sign", "its variable AU_WINDOW"]])
        self.assertEqual(uses.key_of(self.files, "board.jui"), "window:board.jui")

    def test_a_part_takes_its_windows_along(self):
        self.assertEqual({*parcel.chosen(["Sign"], self.files)}, {"sign.utp", "board.jui", "hunt.nss", "hunt.ncs", "other.jui"})
        self.assertIn("board.jui", parcel.chosen(["Notice board"], self.files))

    def test_new_names_are_followed(self):
        out = takeover.Names(self.files).all({"hunt": "hun2", "other": "othe2"})
        self.assertEqual(sorted((how, name) for how, _, name in filenames.in_window(out["board.jui"]) if how != "shows"), [("opens", "othe2"), ("runs", "hun2")])
        self.assertEqual(windowbook.read(out["othe2.jui"]), windowbook.read(self.files["other.jui"]))

    def test_what_is_missing_is_told(self):
        asked = release.references(self.files)
        self.assertEqual((asked["ncs", "hunt"], asked["jui", "other"], asked["jui", "board"], asked["texture", "ls_altar_01"]), ({"board.jui"}, {"board.jui"}, {"sign.utp"}, {"other.jui"}))

    def test_two_sides_become_one(self):
        mine, theirs = dict(self.files), dict(self.files)
        new(mine, "board > 1", Words="Bears!")
        new(theirs, "board > more", Closes=True)
        one = merging.merged("board.jui", self.files["board.jui"], mine["board.jui"], theirs["board.jui"], lambda clash: self.fail(clash))
        both = windowbook.read(one.data)
        self.assertEqual((both["root"]["children"][0]["value"], both["au"]["does"]["more"]), ("Bears!", {"opens": "other", "closes": True}))
        new(theirs, "board > 1", Words="Boars!")
        for side, words in ((merging.MINE, "Bears!"), (merging.THEIRS, "Boars!")):
            self.assertEqual(windowbook.read(merging.merged("board.jui", self.files["board.jui"], mine["board.jui"], theirs["board.jui"], lambda _, side=side: side).data)["root"]["children"][0]["value"], words)
        self.assertTrue(merging.same("board.jui", mine["board.jui"], json.dumps(json.loads(mine["board.jui"]), indent=3).encode()))


def aurora_files():
    return session().check.files()


def session():
    import aurora_mcp
    return aurora_mcp.now()


def session_about(test):
    import switcher
    import tempfile
    folder = test.enterContext(tempfile.TemporaryDirectory())
    return switcher.About(Path(folder) / "about.json")


if __name__ == "__main__":
    unittest.main()
