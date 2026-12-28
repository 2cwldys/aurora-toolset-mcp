"""Tests of the list of all there is on the preview page: what it holds, that a click draws, and that small pictures never cost anybody's time. Without the game, a toolset or a window"""
import array
import json
import os
import shutil
import subprocess
import threading
import time
import types
import unittest
from pathlib import Path
from unittest import mock

import test_preview as pages  # first: it keeps the tests away from the user's own files
import test_harness as base
from PIL import Image

import aurora_mcp
import browser
import dialogs
import flags
import following
import module_check
import phone
import phonetags
import reading
import rehearsal
import scenes
import shelf
import switcher
import turns
import windowbook

ADDRESS = "http://127.0.0.1"
READ = ["Conversations", "Quests", "Scripts", "Windows in the game", "Shops", "Encounters"]


class Camera:
    """Stands for the phone: its hidden page takes the small pictures"""
    def __init__(self, folder):
        self.folder, self.on, self.took, self.rested = folder, False, [], 0

    def small(self, scene):
        self.took.append(scene)
        path = self.folder / "albums" / f"{scene}-photo.jpg"
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (480, 320), (10, 200, 10)).save(path)
        return path

    def rest(self):
        self.rested += 1


class Lists(pages.Follows):
    """The list of a small module"""
    for name in [name for name in dir(pages.Follows) if name.startswith("test_")]:
        locals()[name] = None  # they run with the preview
    del name

    def setUp(self):
        super().setUp()
        self.told, self.wish = [], None
        self.page = types.SimpleNamespace(folder=self.folder, runs=True, watched=True, tell=lambda **what: self.told.append(what), about=self.about)
        self.recipes = browser.Recipes(self.folder / "shown.json")
        self.camera, self.busy = Camera(self.folder), False
        self.files = self.plan.drv.check.files
        self.mine = {}  # the palette of the module
        self.driver.check = types.SimpleNamespace(files=lambda: {**self.files(), **self.mine})
        self.enterContext(mock.patch.object(switcher, "SHOWS", []))
        self.enterContext(mock.patch.object(browser, "in_the_way", lambda: ""))
        self.enterContext(mock.patch.multiple(turns, quiet=lambda: True, game=lambda: ""))
        self.hand = self.fresh()

    def fresh(self):
        """As after a new start of the server"""
        hand = switcher.Switcher(self.page, self.camera, self.recipes, lambda: self.busy)
        hand.thread = threading.current_thread()  # the test does the work of the thread
        return hand

    def about(self, scene):
        try:
            return self.scene(scene)
        except OSError:
            return {}

    def person(self, title, **more):
        return base.template("UTC ", FirstName=title, Appearance_Type=pages.gff.Word(1), **more)

    def keg(self, title):
        """Something that the small game can draw"""
        return base.template("UTP ", LocName=title, Appearance=pages.gff.Dword(0))

    def list(self):
        """Saves, and lets the list be written -> {title: row}"""
        self.saves += 1
        self.hand.after(self.driver, wish=self.wish)
        self.hand.wants.clear()
        self.hand.list()
        self.all = json.loads((self.folder / "switch" / "list.json").read_text("utf-8"))
        return {row[2]: row for row in self.all["rows"]}

    def titles(self, tab):
        return [row[2] for row in self.all["rows"] if self.all["tabs"][row[1]][0] == tab]

    def test_all_of_the_module_is_listed_by_tabs(self):
        self.plan.place(self.area, [{"kind": "placeable", "what": "Barrel", "x": 5, "y": 5}, {"kind": "placeable", "what": "Barrel", "x": 9, "y": 5}, {"kind": "creature", "what": "Goblin", "x": 20, "y": 5}])
        self.mine = {"guard.utc": self.person("Guard", ClassList=pages.gff.List([pages.gff.Struct(2, ClassLevel=pages.gff.Short(3))]))}
        rows = self.list()
        self.assertEqual([tab for tab, _ in self.all["tabs"]], ["Areas", "People and creatures", "Items and things", *READ, "Previews"])
        self.assertTrue(all("our agent" in none for _, none in self.all["tabs"][:8]))
        self.assertEqual((self.all["module"], self.all["open"]), ("mill_agent.mod", True))
        self.assertEqual({title: row[3] for title, row in rows.items()}, {"Old Mill": "5 × 5 tiles, 1 creature", "Barrel": "From the game, in Old Mill", "Goblin": "From the game, in Old Mill", "Guard": "Level 3"})
        self.assertEqual({title: self.all["groups"][row[4]] for title, row in rows.items()}, {"Old Mill": "All the others", "Barrel": "Placed", "Goblin": "Placed", "Guard": "Only in the palette"})
        self.assertEqual(self.told, [{"list": 1}])

    def test_an_area_whose_name_is_a_number_of_the_games_list(self):
        fields = {"Name": pages.gff.CExoLocString(64324, {}), "Width": 2, "Height": 2}
        with mock.patch.object(switcher, "load_gff", lambda data: (fields, "ARE ")), mock.patch.object(switcher.palette, "game_text", lambda number: f"Text {number}"):
            self.assertEqual(switcher.About(self.dir / "about.json").of("m1.are", b"1")["title"], "Text 64324")

    def test_the_same_name_is_told_apart_and_what_is_used_comes_first(self):
        self.game["wolf2.utc"] = self.person("Wolf")
        self.rows["creature"].append(("wolf2", "Wolf"))
        self.mine = {"wolf1.utc": self.person("Wolf"), "wolf2.utc": self.person("Wolf"), "adder.utc": self.person("Adder")}
        self.plan.place(self.area, [{"kind": "creature", "what": "Wolf", "x": 20, "y": 5}])
        self.list()
        self.assertEqual([(row[2], row[8]) for row in self.all["rows"] if row[1] == 1], [("Wolf", "wolf2"), ("Adder", ""), ("Wolf", "wolf1")])

    def test_what_somebody_wears_is_in_use(self):
        about = switcher.About(self.dir / "about.json")
        worn = pages.gff.Struct(0, TemplateResRef=pages.gff.ResRef("crown"))
        sold = pages.gff.Struct(0, ItemList=[pages.gff.Struct(0, InventoryRes=pages.gff.ResRef("ring"))])
        fields = {"Creature List": [{"TemplateResRef": "king", "Tag": "King", "Equip_ItemList": [worn], "ItemList": []}], "StoreList": [{"TemplateResRef": "shop", "Tag": "Shop", "StoreList": [sold]}]}
        with mock.patch.object(switcher, "load_gff", lambda data: (fields, "GIT ")):
            places = switcher.Places({"a.git": b"1"}, about)
        row = lambda code: places.of(switcher.Row(code, "X", "", b""))
        self.assertEqual([(one.said, one.where) for one in map(row, ("crown.uti", "ring.uti", "sword.uti", "king.utc"))], [("With King", ("King",)), ("With Shop", ("Shop",)), ("", ()), ("In a", ("a",))])

    def test_the_newest_stands_first_and_the_rest_by_the_alphabet(self):
        self.mine = {f"p{n}.utc": self.person(name) for n, name in enumerate(("Dora", "Anna", "Carl"))}
        self.list()
        self.assertEqual(self.titles("People and creatures"), ["Anna", "Carl", "Dora"])
        self.mine["p9.utc"] = self.person("Zed")
        self.assertEqual(self.all["groups"][self.list()["Zed"][4]], "Newest")
        self.assertEqual(self.titles("People and creatures"), ["Zed", "Anna", "Carl", "Dora"])
        self.hand = self.fresh()  # the next day
        with mock.patch.object(switcher.time, "time", lambda now=time.time() + 90000: now):
            self.mine["p2.utc"] = self.person("Carla")
            self.list()
        self.assertEqual(self.titles("People and creatures"), ["Carla", "Zed", "Anna", "Dora"])
        with mock.patch.object(switcher, "FRESH", 1):
            self.list()
        self.assertEqual(self.titles("People and creatures"), ["Carla", "Anna", "Dora", "Zed"])

    def test_what_is_only_shown_so_far_is_marked(self):
        self.mine = {"anna.utp": self.keg("Anna")}
        self.wish = types.SimpleNamespace(number=4, steps=[1], changes={"bert.utp": self.keg("Bert")}, files={}, over="")
        rows = self.list()
        self.assertEqual({title: row[6] for title, row in rows.items() if row[1] == 2}, {"Anna": 0, "Bert": 1})
        self.hand.draw("thing:bert.utp", "me")
        scene = self.scene(self.told[-1]["picked"])
        self.assertEqual((scene["state"], scene["number"], scene["picked"]), ("preview", 4, "Items and things: Bert"))

    def test_previews_wait_in_a_tab_of_their_own(self):
        on = self.stage()
        first, second, done = (on.written(title, {"title": title, "state": "preview", "number": n}) for n, title in enumerate(("Hut", "Tower", "Gate"), 1))
        for n, (scene, title) in enumerate(((first, "Hut"), (second, "Tower"), (done, "Gate")), 1):
            self.recipes.add(n, scene, title, [["place", {}]])
        self.recipes.note(3, made=True)
        self.list()
        self.assertEqual([(row[0], row[2], row[3]) for row in self.all["rows"] if self.all["tabs"][row[1]][0] == "Previews"], [(f"scene:{second}", "Tower", "Preview 2"), (f"scene:{first}", "Hut", "Preview 1")])

    def test_a_scene_is_read_once_for_the_tab_of_previews(self):
        """After each step the list read every scene of the last sixty previews, and the step after it had to share the time with that"""
        on, read, read_text = self.stage(), [], Path.read_text
        for n, title in enumerate(("Hut", "Gate"), 1):
            self.recipes.add(n, on.written(title, {"title": title, "state": "preview"}), title, [["place", {}]])
        scenes_ = [one["scene"] for one in self.recipes.all()]
        waits = lambda: self.list() and self.titles("Previews")
        with mock.patch.object(Path, "read_text", lambda path, *given, **more: read.append(path.stem) or read_text(path, *given, **more)):
            self.assertEqual(waits(), ["Gate", "Hut"])
            self.assertEqual(sorted(one for one in read if one in scenes_), sorted(scenes_))
            read.clear()
            self.assertEqual((waits(), [one for one in read if one in scenes_]), (["Gate", "Hut"], []))
            flags.changed(self.folder, scenes_[1], state="made")
            read.clear()
            self.assertEqual((waits(), [one for one in read if one in scenes_]), (["Hut"], [scenes_[1]]))
            (self.folder / "scenes" / f"{scenes_[0]}.json").unlink()
            self.assertEqual(waits(), [])

    def test_the_list_lets_the_next_step_go_first_and_a_click_does_not_wait(self):
        did, self.hand.thread = [], None
        self.page.watched = False  # no small pictures here
        with mock.patch.object(self.hand, "list", lambda: did.append("list")), mock.patch.object(self.hand, "draw", lambda key, ask: did.append(key)), mock.patch.object(following, "LATEST", 60):
            until = lambda what, seconds=20: any(what() or time.sleep(0.01) for _ in range(seconds * 100))
            self.busy = True
            for _ in range(3):
                self.saves += 1
                self.hand.after(self.driver)
                time.sleep(0.05)
            self.assertEqual(did, [])
            self.hand.wanted({"draw": "area:mill", "ask": "me"})
            self.assertTrue(until(lambda: did))
            self.assertEqual(did, ["area:mill"])
            self.hand.wanted({"list": True})  # the page was just opened
            self.assertTrue(until(lambda: len(did) > 1))
            self.busy = False
            self.assertTrue(until(lambda: not self.hand.wants))
            time.sleep(0.2)
            self.assertEqual((did[0], {*did[1:]}, len(did) < 4), ("area:mill", {"list"}, True))

    def test_a_preview_that_was_shown_anew_waits_no_more(self):
        on = self.stage()
        scene = lambda title, **more: on.written(title, {"title": title, "state": "preview", **more})
        old, hut, new, gate, other = scene("Old Mill", area="mill"), scene("Hut"), scene("The Old Mill", area="mill"), scene("Gate"), scene("Gate")
        for n, (one, title) in enumerate(((old, "Old Mill"), (hut, "Hut"), (new, "The Old Mill"), (gate, "Gate"), (other, "Gate")), 1):
            self.recipes.add(n, one, title, [["place", {}]])
        self.recipes.note(5, made=True)
        self.list()
        rows = [row for row in self.all["rows"] if self.all["tabs"][row[1]][0] == "Previews"]
        self.assertEqual([(row[2], row[3], row[4], row[6]) for row in rows], [("The Old Mill", "Preview 3", switcher.OTHERS, 1), ("Hut", "Preview 2", switcher.OTHERS, 1),
            ("Gate", "Preview 4, made since, as 5", switcher.EARLIER, 0), ("Old Mill", "Preview 1, 3 came after it", switcher.EARLIER, 0)])
        self.assertEqual(self.all["groups"][switcher.EARLIER], "Earlier previews")
        self.assertIn(f"const EARLIER = {switcher.EARLIER};", (pages.HERE / "page" / "switcher.js").read_text("utf-8"))

    def test_a_click_draws_for_the_one_who_asked(self):
        self.mine = {"anna.utp": self.keg("Anna")}
        self.list()
        self.hand.draw("thing:anna.utp", "me")
        told = self.told[-1]
        self.assertEqual((told["key"], told["ask"], self.scene(told["picked"])["where"]), ("thing:anna.utp", "me", "mill_agent.mod"))
        self.hand.draw("thing:anna.utp", "me")
        self.assertEqual(self.told[-1], told)  # nothing is drawn twice
        self.hand.draw(f"area:{self.area}", "me")
        self.assertEqual(self.scene(self.told[-1]["picked"])["area"], self.area)
        self.hand.draw("thing:nobody.utp", "me")
        self.assertEqual(self.told[-1], {"lost": "This can't be shown: It is not there any more", "key": "thing:nobody.utp", "ask": "me"})

    def test_a_thing_of_the_game_is_shown_though_it_is_in_no_list(self):
        """The plan of what a guard wears holds a sword of the game. A click on it said that it is not there any more"""
        self.game |= {"sword.uti": base.template("UTI ", LocalizedName="Short Sword", BaseItem=pages.gff.Int(0), ModelPart1=pages.gff.Byte(1)), "wswss_001.mdl": self.game["barrel.mdl"]}
        self.enterContext(mock.patch.object(scenes.wardrobe, "base_items", lambda haks=(): {0: {"label": "shortsword", "ItemClass": "WSwSs", "ModelType": "0"}}))
        self.assertNotIn("Short Sword", self.list())
        self.hand.draw("thing:sword.uti", "me")
        told = self.told[-1]
        self.assertNotIn("lost", told)
        self.assertEqual((told["key"], self.scene(told["picked"])["title"]), ("thing:sword.uti", "Short Sword"))
        self.hand.draw("person:sword.uti", "me")  # only a thing is lent
        self.assertIn("not there any more", self.told[-1]["lost"])

    def test_a_library_brings_its_own_tab(self):
        drawn = lambda on, code, title, **more: on.written(title, {"title": title, **more})
        row = switcher.Row("7", "Blue Fire", "Wizard 3", b"look")
        switcher.SHOWS += [switcher.Kind("light", "Lights", "None yet.", lambda files, haks, find: [row], drawn), switcher.Kind("broken", "Broken", "None.", lambda *_: [][1], drawn, drawable=False)]
        rows = self.list()
        self.assertEqual([tab for tab, _ in self.all["tabs"]][9:], ["Lights", "Broken", "Previews"])
        self.assertEqual(rows["Blue Fire"][:5], ["light:7", 9, "Blue Fire", "Wizard 3", switcher.OTHERS])
        self.hand.draw("light:7", "me")
        self.assertEqual(self.scene(self.told[-1]["picked"])["title"], "Blue Fire")

    # ---- what is read -------------------------------------------------------------------------------------------------------
    def tale(self):
        """A miller who gives a quest, a shop, wolves, and the scripts between them"""
        gff, words = pages.gff, lambda text: base.creatures.text(text)
        made = lambda kind, **fields: module_check.packed(gff.Struct(0xFFFFFFFF, **fields), base.FileMagic(kind.encode()))
        lines, _ = dialogs.understood([{"text": "Rats are in my mill!", "replies": [
            {"text": "I will help.", "do": "mill_yes", "replies": [{"text": "Thank you."}]}, {"text": "What do you pay?", "replies": [{"text": "Ten gold.", "if": "mill_rich"}]}, "No."]}])
        talk = switcher.load_gff(dialogs.written(lines))[0]
        thanks = next(line for line in talk["EntryList"] if "Thank" in str(line["Text"].entries))
        thanks |= {"Quest": gff.CExoString("rats"), "QuestEntry": gff.Dword(10)}
        pay = next(line for line in talk["ReplyList"] if "pay" in str(line["Text"].entries))
        ten = next(n for n, line in enumerate(talk["EntryList"]) if "Ten" in str(line["Text"].entries))
        again = gff.Struct(0, Index=gff.Dword(talk["ReplyList"].index(pay)), Active=gff.ResRef(""), IsChild=gff.Byte(1))
        talk["EntryList"][ten]["RepliesList"] = gff.List([again])
        entry = lambda number, text, end=0: gff.Struct(number, ID=gff.Dword(number), Text=words(text), End=gff.Word(end))
        page = lambda number, *items: gff.Struct(number, ItemList=gff.List([gff.Struct(n, InventoryRes=gff.ResRef(item), Infinite=gff.Byte(n)) for n, item in enumerate(items)]))
        self.mine = {
            "mill.dlg": module_check.packed(talk, base.FileMagic(b"DLG ")), "ann.utc": made("UTC ", FirstName=words("Ann"), Conversation=gff.ResRef("mill"), Tag=gff.CExoString("ann")),
            "mill_yes.nss": b'// Gives the quest\r\n#include "mill_inc"\r\nvoid main() { AddJournalQuestEntry("rats", 10, GetPCSpeaker()); ExecuteScript("mill_end"); }', "mill_inc.nss": b"int RATS = 3;",
            "mill_end.nss": b'void main() { object o = "<b>&"; }', "bell.nss": b"void main() {}", "bell.uti": made("UTI ", LocalizedName=words("Bell"), Tag=gff.CExoString("BELL")),
            "module.jrl": made("JRL ", Categories=gff.List([gff.Struct(0, Tag=gff.CExoString("rats"), Name=words("Rats in the mill"), XP=gff.Dword(50), EntryList=gff.List([entry(20, "All dead.", 1), entry(10, "Find them.")]))])),
            "board.jui": windowbook.changed({}, "board", {"New": "question", "Title": "Notice board"})[0]["board.jui"],
            "smith.utm": made("UTM ", LocName=words("Smithy"), MarkUp=gff.Int(120), MarkDown=gff.Int(40), StoreGold=gff.Int(900), StoreList=gff.List([page(4, "bell", "bell"), page(0)])),
            "wolves.ute": made("UTE ", LocalizedName=words("Wolves"), DifficultyIndex=gff.Int(3), RecCreatures=gff.Int(2), MaxCreatures=gff.Int(4), Active=gff.Byte(1), CreatureList=gff.List([gff.Struct(0, ResRef=gff.ResRef("ann"), CR=gff.Float(2.0), SingleSpawn=gff.Byte(1))]))}

    def shown_parts(self, key):
        self.hand.draw(key, "me")
        self.assertIn("picked", self.told[-1], self.told[-1])
        return self.scene(self.told[-1]["picked"])["read"]

    def test_what_is_read_is_listed_with_who_uses_it(self):
        self.tale()
        rows = {row[0]: (row[2], row[3]) for row in (self.list(), self.all["rows"])[1]}
        self.assertEqual({key: said for key, said in rows.items() if key.split(":")[0] in reading.PAGE}, {
            "talk:mill.dlg": ("Ann", "“Rats are in my mill!”"), "quest:rats": ("Rats in the mill", "2 entries"), "window:board.jui": ("Notice board", "board, 3 parts"), "shop:smith.utm": ("Smithy", "2 wares"), "encounter:wolves.ute": ("Wolves", "1 kind of creatures"),
            "script:mill_yes.nss": ("mill_yes", "Ann: with a line of the talk"), "script:mill_inc.nss": ("mill_inc", "mill_yes: takes it in"), "script:mill_end.nss": ("mill_end", "mill_yes: runs it"),
            "script:bell.nss": ("bell", "Bell: by its tag")})
        self.assertEqual(self.titles("Scripts"), ["bell", "mill_end", "mill_inc", "mill_yes"])
        self.assertTrue(all(row[7] == row[0].split(":")[0] for row in self.all["rows"] if row[0].split(":")[0] in reading.PAGE))  # a sign and no small picture

    def test_a_window_is_drawn_and_says_what_it_does(self):
        self.tale()
        self.mine |= windowbook.changed(self.mine, "board > 2.2", {"Runs": "mill_yes", "Opens": "other"})[0]
        self.list()
        drawn, does, who = self.shown_parts("window:board.jui")
        self.assertEqual((drawn["window"]["title"], [one["kind"] for one in drawn["window"]["root"]["below"]]), ("Notice board", ["long text", "row"]))
        self.assertEqual(does["marks"], [["runs mill_yes", "script:mill_yes.nss"], ["opens other", "window:other.jui"]])
        self.assertEqual(who["marks"], [["nobody yet", ""]])
        (alone,), _ = [self.hand.texts(99999, 999)["window:board.jui"][:1], 0]
        self.assertEqual((alone["window"]["pictures"], alone["window"]["letters"]), ({}, ""))

    def test_a_conversation_is_a_tree_with_who_speaks(self):
        self.tale()
        self.list()
        head, first, *answers = self.shown_parts("talk:mill.dlg")
        self.assertEqual(head["marks"], [["Ann", "person:ann.utc"]])
        self.assertEqual((first["by"], first["side"], first["text"]), ("Ann", reading.NPC, "Rats are in my mill!"))
        self.assertEqual([(one["by"], one["text"]) for one in answers], [("You, 1", "I will help."), ("You, 2", "What do you pay?"), ("You, 3", "No.")])
        self.assertEqual(answers[0]["marks"], [["does mill_yes", "script:mill_yes.nss"]])
        self.assertEqual(answers[0]["below"][0]["marks"], [["quest rats, entry 10", "quest:rats"]])
        ten, back = answers[1]["below"]
        self.assertEqual((ten["marks"], back["marks"], answers[1]["no"]), ([["only if mill_rich", "script:mill_rich.nss"]], [["goes on at 1", "#1"]], 1))

    def voiced(self):
        """The miller says his first line aloud, his last one with a sound of the game, and another with one that is gone"""
        tone = switcher.wavebox.written(switcher.wavebox.Sound(44100, array.array("h", ([9000] * 50 + [-9000] * 50) * 441 * 3)))
        self.spoken, talk = dialogs.sound_name("mill", "Rats are in my mill!"), self.mine["mill.dlg"]
        self.mine["mill.dlg"] = dialogs.sounding(talk, {one.number: {"Rats": self.spoken, "Than": "as_an_rat", "Ten ": "gone"}[one.text[:4]] for one in dialogs.said_in(talk)})
        self.enterContext(mock.patch.object(scenes.Stage, "sound_file", lambda on, name: None if name == "gone" else tone))
        self.enterContext(mock.patch.object(reading.hakbox, "own_file", lambda haks, name: tone))

    def test_a_line_is_heard_beside_its_words(self):
        self.tale()
        self.voiced()
        self.list()
        _, first, help_, pay, no = self.shown_parts("talk:mill.dlg")
        self.assertRegex(first["hear"], r"^sounds/\w+\.wav$")
        self.assertTrue((self.folder / first["hear"]).is_file())
        self.assertEqual((help_["below"][0]["hear"], "hear" in help_, "hear" in no), (first["hear"], False, False))
        self.assertEqual(("hear" in pay["below"][0], pay["below"][0]["marks"][-1]), (False, ["its sound gone is nowhere", ""]))

    def test_the_phone_plays_what_was_spoken_here_and_nothing_of_the_game(self):
        self.tale()
        self.voiced()
        self.list()
        all_ = self.for_the_phone()["all"]
        self.assertEqual(all_["clips"], {})  # it stands beside its words
        _, first, help_, *_ = json.loads((self.away.folder / all_["read"]).read_text("utf-8").split("window.texts = ")[1].rstrip(";\n"))["talk:mill.dlg"]
        self.assertIn(first["hear"], self.files_there)
        self.assertLess((self.away.folder / first["hear"]).stat().st_size, 120000)
        self.assertNotIn("hear", help_["below"][0])
        self.assertIn("hear", self.shown_parts("talk:mill.dlg")[2]["below"][0])  # the PC has it all the same

    def test_a_conversation_without_an_end_ends_on_the_page(self):
        gff = pages.gff
        line = lambda field, index: gff.Struct(0, Text=base.creatures.text("On and on"), **{field: gff.List([gff.Struct(0, Index=gff.Dword(index)), gff.Struct(1, Index=gff.Dword(index)), gff.Struct(2, Index=gff.Dword(99))])})
        broken = base.template("DLG ", EntryList=gff.List([line("RepliesList", 0)]), ReplyList=gff.List([line("EntriesList", 0)]), StartingList=gff.List([gff.Struct(0, Index=gff.Dword(0))]))  # a file that no program would write
        self.mine = {"round.dlg": broken}
        with mock.patch.object(reading, "MOST", 200):
            self.list()
            self.assertIn("too long", self.shown_parts("talk:round.dlg")[-1]["text"])

    def test_scripts_quests_shops_and_encounters_have_a_page(self):
        self.tale()
        self.list()
        hangs, uses, code = self.shown_parts("script:mill_yes.nss")
        self.assertEqual(hangs["marks"], [["Ann: with a line of the talk", "talk:mill.dlg"]])
        self.assertEqual(uses["marks"], [["includes mill_inc", "script:mill_inc.nss"], ["runs mill_end", "script:mill_end.nss"]])
        self.assertIn('AddJournalQuestEntry("rats", 10', code["code"])
        self.assertIn("<b>&", self.shown_parts("script:mill_end.nss")[-1]["code"])
        about, ten, twenty = self.shown_parts("quest:rats")
        self.assertEqual((about["text"], about["marks"]), ("Tag rats, worth 50 experience", [["mill_yes: writes it", "script:mill_yes.nss"]]))
        self.assertEqual((ten["by"], ten["text"], ten["marks"]), ("Entry 10", "Find them.", [["Ann: tells it", "talk:mill.dlg"]]))
        self.assertEqual((twenty["by"], twenty["marks"]), ("Entry 20", [["ends the quest", ""]]))
        terms, wares = self.shown_parts("shop:smith.utm")
        self.assertEqual(terms["text"], "Sells for 120 % of the price and buys for 40 %. Has 900 gold.")
        self.assertEqual((wares["text"], [(one["text"], one["marks"]) for one in wares["below"]]), ("Weapons", [("Bell", [["bell", "thing:bell.uti"]]), ("Bell", [["never runs out", ""], ["bell", "thing:bell.uti"]])]))
        terms, wolf = self.shown_parts("encounter:wolves.ute")
        self.assertEqual(terms["text"], "Hard, 2 to 4 creatures, one after the other, once.")
        self.assertEqual((wolf["text"], wolf["marks"]), ("Ann", [["challenge 2", ""], ["only one of it", ""], ["ann", "person:ann.utc"]]))

    def test_a_library_shows_what_the_engine_lists_in_its_own_way(self):
        self.tale()
        with mock.patch.object(switcher, "DRAWS", [switcher.Draw("shop", lambda on, code, title, **more: on.written(title, {"title": f"Counter of {title}", **more})), switcher.Draw("shop", lambda *_, **__: None)]):
            self.list()
            self.hand.draw("shop:smith.utm", "me")
        self.assertEqual(self.scene(self.told[-1]["picked"])["title"], "Counter of Smithy")

    def test_a_large_module_is_read_little_by_little(self):
        self.tale()
        with mock.patch.object(switcher, "AT_ONCE", -1):
            self.list()
        self.assertEqual([none for tab, none in self.all["tabs"] if tab in READ], ["Your module is being read for the first time."] * len(READ))
        self.assertEqual((self.hand.wants, self.titles("Scripts"), self.titles("Areas")), ([{"list": True}], [], ["Old Mill"]))
        self.list()
        self.assertEqual({self.all["groups"][row[4]] for row in self.all["rows"] if row[0].startswith("script")}, {"All the others"})  # they were there before, so they are no news
        self.mine["new.nss"] = b"void main() {}"
        self.assertEqual(self.all["groups"][self.list()["new"][4]], "Newest")

    def test_it_is_there_again_before_a_module_is_open(self):
        self.mine = {"anna.utc": self.person("Anna")}
        self.list()
        self.hand = self.fresh()
        with mock.patch.object(switcher, "ModuleCheck", lambda path: self.driver.check), mock.patch.object(switcher.content, "in_module", lambda check: ([], [])):
            self.hand.list()
        all_ = json.loads((self.folder / "switch" / "list.json").read_text("utf-8"))
        self.assertEqual((all_["module"], all_["open"], [row[2] for row in all_["rows"]]), ("mill_agent.mod", False, ["Anna", "Old Mill"]))

    def test_nothing_private_is_on_the_page(self):
        self.mine = {"anna.utc": self.person("Anna")}
        self.list()
        text = (self.folder / "switch" / "list.json").read_text("utf-8")
        self.assertNotIn(str(self.dir), text)
        self.assertNotIn(self.dir.name, text)

    def test_nothing_is_read_twice_while_nothing_is_another(self):
        self.list()
        with mock.patch.object(self.driver.check, "files", side_effect=AssertionError("it read the module")):
            self.hand.after(self.driver)
        self.page.runs = False
        self.saves += 1
        with mock.patch.object(self.driver.check, "files", side_effect=AssertionError("nobody has a page")):
            self.hand.after(self.driver)

    # ---- small pictures -----------------------------------------------------------------------------------------------------
    def test_small_pictures_come_for_what_is_seen_first(self):
        self.mine = {f"p{n}.utp": self.keg(name) for n, name in enumerate(("Anna", "Bert", "Carl"))}
        self.list()
        self.hand.worked = 0
        self.hand.wanted({"near": ["thing:p2.utp"]})
        self.assertEqual(self.hand.next_small(), "thing:p2.utp")
        self.hand.small("thing:p2.utp")
        look = self.told[-1]["small"]["thing:p2.utp"]
        with Image.open(self.folder / "switch" / f"{look}.jpg") as small:
            self.assertEqual(small.size, switcher.SMALL)
        self.assertEqual(self.list()["Carl"][5], look)
        self.assertEqual(self.hand.next_small(), "thing:p0.utp")
        self.mine["p2.utp"] = self.keg("Carla")
        self.assertEqual(self.list()["Carla"][5], "")  # another look, another picture

    def test_they_give_way_to_all_that_is_more_important(self):
        self.mine = {"anna.utp": self.keg("Anna")}
        self.list()
        self.assertFalse(self.hand.may())  # a tool was only just done
        self.hand.worked = 0
        self.assertTrue(self.hand.may())
        for change in (mock.patch.object(self, "busy", True), mock.patch.object(self.page, "watched", False), mock.patch.object(self.hand, "wants", [{"draw": "x"}]),
                       mock.patch.object(turns, "game", lambda: "nwmain.exe"), *(mock.patch.object(browser, "in_the_way", lambda why=why: browser.BUSY[why]) for why in (2, 3, 4))):
            with change:
                self.assertFalse(self.hand.may())
        self.page.watched, self.camera.on = False, True  # they look at the phone
        self.assertTrue(self.hand.may())
        drawn = switcher.Gentle.model

        def begins(*given, **more):
            self.busy = True  # a tool begins while it is being drawn
            return drawn(*given, **more)
        with mock.patch.object(switcher.Gentle, "model", begins), self.assertRaises(switcher.Halted):
            self.hand.small("thing:anna.utp")
        self.assertEqual((self.camera.took, self.hand.skipped), ([], set()))

    def test_who_scrolls_on_does_not_wait_for_what_is_out_of_sight(self):
        self.mine = {"anna.utp": self.keg("Anna"), "bert.utp": self.keg("Bert")}
        self.list()
        self.hand.worked = 0
        self.hand.wanted({"near": ["thing:anna.utp"]})
        drawn = switcher.Gentle.model

        def scrolls(*given, **more):
            self.hand.wanted({"near": ["thing:bert.utp"]})
            return drawn(*given, **more)
        with mock.patch.object(switcher.Gentle, "model", scrolls), self.assertRaises(switcher.Halted):
            self.hand.small("thing:anna.utp")
        self.assertEqual((self.camera.took, self.hand.skipped, self.hand.next_small()), ([], set(), "thing:bert.utp"))
        self.hand.small("thing:bert.utp")
        self.hand.small("thing:anna.utp")  # nothing before them lacks one any more: the others go on
        self.assertEqual(len(self.camera.took), 2)

    def test_small_pictures_are_kept_over_a_new_start(self):
        self.mine = {"anna.utp": self.keg("Anna")}
        self.list()
        self.hand.worked = 0
        self.hand.small("thing:anna.utp")
        self.hand = self.fresh()
        self.assertTrue(self.list()["Anna"][5])
        self.assertEqual(self.hand.next_small(), f"area:{self.area}")

    def test_what_can_not_be_drawn_is_tried_once(self):
        self.mine = {"anna.utp": self.keg("Anna")}
        self.list()
        self.hand.worked = 0
        with mock.patch.object(self.camera, "small", side_effect=RuntimeError("no light")):
            self.hand.small("thing:anna.utp")
        self.assertEqual(self.hand.next_small(), f"area:{self.area}")

    def test_the_thread_works_and_lets_the_hidden_page_rest(self):
        self.mine = {"anna.utp": self.keg("Anna")}
        self.hand.thread = None
        with mock.patch.multiple(switcher, CALM=0, IDLE=0.1):
            self.saves += 1
            self.hand.after(self.driver)
            self.until(lambda: len(self.camera.took) == 2 and self.camera.rested)
            self.hand.wanted({"draw": "thing:anna.utp", "ask": "me"})
            self.until(lambda: any("picked" in what for what in self.told))
        self.assertEqual(self.hand.trouble, "")

    def test_a_line_of_others_goes_first(self):
        self.list()
        self.hand.worked, self.hand.thread = 0, None
        with mock.patch.object(turns, "quiet", lambda: False), mock.patch.object(self.hand, "next_small", return_value=f"area:{self.area}"):
            self.hand.ask(None)
            time.sleep(0.2)
        self.assertEqual(self.camera.took, [])

    def test_what_a_page_draws_gives_a_small_picture_too(self):
        self.mine = {"anna.utp": self.keg("Anna")}
        self.list()
        self.hand.draw("thing:anna.utp", "me")
        big = self.folder / "big.png"
        Image.new("RGB", (900, 300)).save(big)
        self.hand.pictured(self.told[-1]["picked"], big)
        self.assertEqual([*self.told[-1]["small"]], ["thing:anna.utp"])
        self.assertTrue(self.list()["Anna"][5])

    def until(self, done):
        end = time.monotonic() + 60  # it takes three seconds, and four times as long beside other work
        while time.monotonic() < end:
            if done():
                return
            time.sleep(0.01)
        self.fail(f"it never came. {self.hand.trouble}")

    # ---- the page for the phone ---------------------------------------------------------------------------------------------
    def test_the_phone_gets_the_list_with_its_small_pictures(self):
        self.mine = {f"p{n:03}.utc": self.person(f"Guest {n:03}") for n in range(130)}
        self.list()
        for row in self.hand.rows.values():
            Image.new("RGB", switcher.SMALL, (200, 30, 30)).save(self.folder / "switch" / f"{row[2]}.jpg")
        self.list()
        away = types.SimpleNamespace(page=self.page, folder=self.dir / "phone", texts=self.hand.texts, playable=dict)
        everything, sheets = phone.Phone.everything(away)
        self.assertEqual((len(everything["rows"]), len(everything["sheets"]), len(everything["large"]), everything["sheets"] + everything["large"]), (131, 2, 6, sheets))
        self.assertEqual(sorted(row[7] for row in everything["rows"]), [*range(131)])
        with Image.open(away.folder / sheets[0]) as sheet:
            self.assertEqual(sheet.size, (1200, 800))
        with Image.open(away.folder / sheets[-1]) as sheet:
            self.assertEqual(sheet.size, (1200, 800))
        self.assertLess(len(json.dumps(everything)), 30000)
        self.assertEqual(phone.Phone.everything(types.SimpleNamespace(page=types.SimpleNamespace(folder=self.dir / "nowhere"), folder=away.folder, texts=self.hand.texts, playable=dict)), (None, []))

    def for_the_phone(self):
        """The page for the phone as it is written now -> what it holds"""
        self.away = phone.Phone(self.page, types.SimpleNamespace())
        self.away.texts, self.away.clips = self.hand.texts, self.hand.clips
        self.enterContext(mock.patch.object(phone.allowed, "WORKSPACE", self.dir / "workspace"))
        self.away.folder.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (720, 576), (60, 70, 90)).save(self.away.folder / "one.jpg")
        self.files_there = self.away.write(built={"file": "one.jpg", "words": "Old Mill: New: Barrel", "time": 1, "key": f"area:{self.area}"})
        return json.loads((self.away.folder / "index.html").read_text("utf-8").split('id="data">')[1].split("</script>")[0])

    def test_the_phone_gets_all_that_is_read_in_a_file_of_its_own(self):
        self.tale()
        self.mine["long.nss"] = b"void main() { }\r\n" * 3000
        self.list()
        all_ = self.for_the_phone()["all"]
        self.assertIn(all_["read"], self.files_there)
        code = (self.away.folder / all_["read"]).read_text("utf-8")
        texts = json.loads(code.split("window.texts = ")[1].rstrip(";\n"))
        self.assertTrue({"talk:mill.dlg", "quest:rats", "script:mill_yes.nss", "script:long.nss", "shop:smith.utm", "encounter:wolves.ute"} <= {*texts})
        self.assertLess(len(texts["script:long.nss"][-1]["code"]), phone.SCRIPT + 50)
        self.assertNotIn("Find them.", (self.away.folder / "index.html").read_text("utf-8"))  # the page itself stays light
        self.assertEqual(self.for_the_phone()["all"]["read"], all_["read"])  # nothing new, no file to send again
        few = [*self.hand.texts(1800, 100)]
        self.assertTrue(few and len(few) < len(texts))  # what has no room stays away
        self.assertEqual([key.startswith("script:") for key in few], sorted(key.startswith("script:") for key in few))  # and that is a script first
        self.mine["mill_yes.nss"] = b"void main() { int NEW; }"
        self.saves += 1
        self.hand.after(self.driver)
        self.assertIn("NEW", json.dumps(self.hand.texts(99999, 999)["script:mill_yes.nss"]))  # nobody waits for the thread

    def sings(self, on, code, title):
        """One is ours, and of the other the game has the sound"""
        tone = switcher.wavebox.Sound(44100, array.array("h", ([9000] * 50 + [-9000] * 50) * 441 * 10))
        return [(title, switcher.wavebox.written(tone), "'Hen' by Ann, CC0")] if title == "Hen" else []

    def test_the_list_on_the_phone(self):
        node, program = shutil.which("node"), browser.on_windows()
        if not node or not program or subprocess.run([node, "-e", "process.exit(typeof WebSocket === 'function' ? 0 : 1)"], creationflags=browser.NO_WINDOW).returncode:
            self.skipTest("needs node 22 and a browser")
        self.tale()
        self.mine["mill_yes.nss"] += b"\r\n// <b>more</b>" * 20
        self.voiced()
        on = self.stage()
        for n, title in enumerate(("Hut", "Tower", "Hut"), 1):
            self.recipes.add(n, on.written(title, {"title": title, "state": "preview"}), title, [["place", {}]])
        self.enterContext(mock.patch.object(switcher, "SHOWS", [switcher.Kind("bird", "Birds", "None.", lambda *_: [switcher.Row("9", "Crow", "Sings", b""), switcher.Row("8", "Hen", "", b"")], None, drawable=False, clips=self.sings)]))
        self.list()
        phonetags.Kept(self.folder).fresh({1700000000000: "preview 9"})
        self.hand.draw(f"area:{self.area}", "me")
        flags.changed(self.folder, self.told[-1]["picked"], facts=[["Size", "50 x 50 m", ""]])
        Image.new("RGB", switcher.SMALL, (200, 30, 30)).save(self.folder / "switch" / f"{self.hand.rows[f'area:{self.area}'][2]}.jpg")
        self.list()
        self.for_the_phone()
        got = subprocess.run([node, str(Path(phone.__file__).with_name("phone_list.mjs")), program, str(self.away.folder)], capture_output=True, text=True, encoding="utf-8", creationflags=browser.NO_WINDOW, timeout=300)
        self.assertEqual(got.returncode, 0, got.stderr[-3000:])
        saw = json.loads(got.stdout)
        self.assertEqual((saw["errors"], saw["low"], saw["wide"], saw["one_row"], saw["light"]), ([], [], [390, 390], 1, 0))
        self.assertRegex(saw["when"], r"^mill_agent\.mod, as of \d+:\d\d")
        self.assertEqual((saw["jump"], saw["there"]), (["Built", "Everything"], [True, "true"]))
        self.assertEqual(saw["kinds"], ["Areas 1", "People and creatures 1", "Items and things 1", "Conversations 1", "Quests 1", "Scripts 4", "Windows in the game 1", "Shops 1", "Encounters 1", "Birds 2", "Previews 2"])
        says = {row.title: switcher.called(kind.name, row.code, row.title) for kind, row, _, _ in self.hand.rows.values() if kind.name not in ("person", "bird")}
        self.assertEqual({title: words.split(": show me " if ": show me " in words else "In the chat it is ")[1].rstrip(".") for title, words in saw["calls"].items() if title in says}, says)
        self.assertEqual((saw["calls"]["Tower"], saw["calls"]["Crow"]), ("In the chat, say: show me preview 2.", "Only your PC can show this. Say there: show me the bird Crow (9)."))
        self.assertIn("copy it, and paste it", saw["wished"])
        self.assertEqual([*phonetags.wishes(saw["line"]).values()], ["the creature Ann (ann.utc)", "preview 2"])
        self.assertTrue(all(words in text for words in ("the creature Ann (ann.utc)", "preview 2") for text in (saw["stay"], saw["told"])))
        self.assertEqual((phonetags.wishes(json.dumps(saw["docs"])), saw["wanted_low"], "next message" in saw["told"]), (phonetags.wishes(saw["line"]), 0, True))
        self.assertEqual(saw["place"][:2], ["Old Mill", True])
        self.assertIn("Size: 50 x 50 m", saw["place"][2])
        self.assertEqual((saw["sound"][0], saw["sound"][2], round(saw["sound"][1])), ("Hen. 'Hen' by Ann, CC0", False, 6))
        self.assertLess(sum(path.stat().st_size for path in self.away.folder.glob("*.wav")), 320000)
        self.assertEqual(saw["voice"], [1, "false", "true", "false"])  # one line can be heard, and a second tap ends it
        self.assertIn("Rats are in my mill!", saw["talk"])
        self.assertEqual((saw["window"][0], saw["window"][2]), ("The window closes", True))
        self.assertGreater(saw["window"][1], 40)  # a finger meets the button
        self.assertNotIn("Thank you.", saw["talk"])  # it comes with a tap
        self.assertGreater(saw["talk_shut"], 0)
        self.assertIn("All 23 lines", saw["script"])
        self.assertIn("<b>more</b>", saw["code"])
        self.assertEqual((saw["back"], saw["closed"]), (["Ann", True], True))
        self.assertEqual(saw["found"], ["Areas", "Old Mill", "Conversations", "Ann", "Quests", "Rats in the mill", "Scripts", "mill_end", "mill_inc", "mill_yes"])
        self.assertEqual(saw["narrow"], ["mill_end", "mill_inc", "mill_yes"])
        self.assertEqual((saw["previews"][0].count("Preview"), saw["previews"][1], saw["old"].count("Preview 1, 3 came after it")), (2, "Show 1 earlier", 1))

    def test_what_the_page_calls_something_is_understood_in_the_chat(self):
        self.tale()
        self.list()
        for key, says in (("talk:mill.dlg", "show me the conversation Ann (mill.dlg)"), ("quest:rats", "the quest Rats in the mill (rats)"), ("person:ann.utc", "the creature Ann (ann.utc)"), ("thing:bell.uti", "the item Bell (bell.uti)"),
                          ("encounter:wolves.ute", "the encounter Wolves (wolves.ute)"), (f"area:{self.area}", f"the area Old Mill ({self.area})")):
            kind, row, _, _ = self.hand.rows[key]
            self.assertEqual(f"{'show me ' * says.startswith('show')}{switcher.called(kind.name, row.code, row.title)}", says)
            self.assertEqual(self.hand.named(says), [key], says)
        for words, keys in (("mill.dlg", ["talk:mill.dlg"]), ("Script mill_yes", ["script:mill_yes.nss"]), ("conversation \u201cAnn\u201d.", ["talk:mill.dlg"]), ("quest:rats", ["quest:rats"]), ("shop smithy", ["shop:smith.utm"])):
            self.assertEqual(self.hand.named(words), keys, words)
        with mock.patch.object(self.hand, "list", side_effect=AssertionError):  # a wish doesn't wait for a list, and stays a wish
            self.assertEqual([self.hand.meant(words) for words in ("wolves", "Ann", "a shop with swords", "an old dwarf, angry", "talk")], [""] * 5)
        self.assertEqual(self.hand.named("person with a red beard"), [])

    def in_the_chat(self, **asked):
        """What preview answers -> (its text, the scenes that the page shows)"""
        shown = []
        self.page.show = lambda scene, how="", **_: shown.append(scene) or (None, "")
        with mock.patch.multiple(aurora_mcp, hand=self.hand, recipes=self.recipes, page=self.page, session=self.driver, module_haks=lambda: (), wish=None, phone=types.SimpleNamespace(on=False), own_files=self.driver.check.files):
            try:
                return aurora_mcp.preview(**asked)[0], shown
            except aurora_mcp.ToolError as err:
                return f"ERROR {err}", shown

    def test_preview_shows_what_the_list_has(self):
        self.tale()
        text, shown = self.in_the_chat(what="the conversation Ann (mill.dlg)\nmill_yes.nss")  # with no list before it
        self.assertEqual(text, "Ann, mill_yes: is there already, nothing was made.")
        self.assertEqual(["read" in self.scene(scene) for scene in shown], [True, True])
        self.assertIn("ERROR The module has no nobody.dlg. Nothing was made.", self.in_the_chat(what="nobody.dlg")[0])
        self.mine["mill2.dlg"] = self.mine["mill.dlg"]
        self.mine["ann2.utc"] = self.mine["ann.utc"]
        self.list()
        self.assertIn("ERROR 'creature Ann' can be: person:ann2.utc, person:ann.utc. Say which one.", self.in_the_chat(what="creature Ann")[0])

    def test_an_earlier_preview_is_shown_again_by_its_number(self):
        on = self.stage()
        shown = [on.written(title, {"title": title, "state": "preview"}) for title in ("Hut", "Tower", "Gate")]
        self.recipes.add(1, shown[0], "Hut", [["place", {}]])
        self.recipes.add(2, shown[2], "Gate", [["place", {}]], scenes=shown[1:])
        self.recipes.note(2, made=True)
        self.assertEqual(self.in_the_chat(number=1), ("Preview 1: Hut, once more as it was shown then. Nothing of it is made; after the user's yes make_it(1) makes it.", shown[:1]))
        self.assertEqual(self.in_the_chat(what="show me preview 2"), ("Preview 2: Gate, once more as it was shown then. It is made since then.", shown[1:]))
        self.assertEqual(self.in_the_chat(number=7), ("ERROR There is no preview 7. The last one is 2.", []))
        self.assertEqual(len(self.recipes.all()), 2)  # none of that is a new preview


class Asks(pages.Pages):
    """What the page asks goes through both servers"""
    for name in [name for name in dir(pages.Pages) if name.startswith("test_")]:
        locals()[name] = None
    del name

    def test_both_servers_pass_on_what_the_page_wants(self):
        for command in self.servers():
            with self.subTest(command[-1][-12:]), self.running(command) as (server, url, lines):
                port, secret = int(url.split(":")[2].split("/")[0]), url.rstrip("/").rsplit("/", 1)[1]
                own = {"Origin": f"{ADDRESS}:{port}"}
                send = lambda body, **more: self.ask(port, f"/{secret}/wants", "POST", body, **(more or own))[0]
                self.assertEqual(send(b'{"draw": "area:a", "ask": "me"}'), 200)
                self.assertEqual(json.loads(next(lines)), {"wants": {"draw": "area:a", "ask": "me"}})
                self.assertEqual([send(b"[1]"), send(b"null"), send(b'{"near": "' + b"x" * 16384 + b'"}')], [400] * 3)
                self.assertGreaterEqual(send(b"no json"), 400)
                self.assertEqual(send(b"{}", Origin="http://evil.example"), 403)
                (self.folder / "switch").mkdir(exist_ok=True)
                (self.folder / "switch" / "list.json").write_text("{}")
                self.assertEqual(self.ask(port, f"/{secret}/switch/list.json")[:2], (200, b"{}"))

    def test_hidden_pages_are_counted_apart(self):
        for command in self.servers():
            with self.subTest(command[-1][-12:]), self.running(command) as (server, url, lines):
                port, secret = int(url.split(":")[2].split("/")[0]), url.rstrip("/").rsplit("/", 1)[1]
                first, second = (pages.http.client.HTTPConnection("127.0.0.1", port, timeout=60) for _ in range(2))
                first.request("GET", f"/{secret}/news?camera")
                self.assertEqual(json.loads(next(lines)), {"pages": 0, "cameras": 1})
                second.request("GET", f"/{secret}/news")
                self.assertEqual(json.loads(next(lines)), {"pages": 1, "cameras": 1})
                first.close()
                second.close()

    def test_a_hidden_page_is_nobody_who_looks_except_for_the_phone(self):
        page = browser.Browser(self.folder)
        page.pages, page.cameras = 1, 1
        away = types.SimpleNamespace(page=page)
        self.assertTrue(page.watched)
        phone.Phone.counts(away, True)
        self.assertEqual((page.pages, page.watched), (2, True))
        phone.Phone.counts(away, False)
        page.pages = 0
        self.assertFalse(page.watched)


class Tools(pages.Tried):
    def test_each_step_tells_the_list_but_a_rehearsal_does_not(self):
        told = []
        hand = types.SimpleNamespace(after=lambda *given: told.append(given[0]))
        with mock.patch.object(aurora_mcp, "hand", hand), mock.patch.object(aurora_mcp, "page", types.SimpleNamespace(runs=False)):
            aurora_mcp.at_hand()
            self.assertEqual(told, [])  # nobody has a page
            aurora_mcp.page.runs = True
            aurora_mcp.at_hand()
            self.assertEqual(told, [aurora_mcp.session])
            with mock.patch.object(aurora_mcp, "session", rehearsal.OnStage.__new__(rehearsal.OnStage)):
                aurora_mcp.at_hand()
            self.assertEqual(len(told), 1)
            with mock.patch.object(hand, "after", side_effect=KeyError("broken")):
                aurora_mcp.at_hand()  # the answer of the tool comes all the same

    def test_what_is_only_done_in_quiet_waits_for_every_line(self):
        with mock.patch.object(turns, "main_folder", lambda: self.dir), mock.patch.dict(os.environ):
            os.environ.pop(turns.WITHIN, None)
            self.assertTrue(turns.quiet())
            with turns.turn(turns.SMALL, "somebody"):
                self.assertFalse(turns.quiet())
            self.assertTrue(turns.quiet())

    def test_a_library_that_lists_something_tests_it_itself(self):
        """No kept result of a wish can show what only the page asks for"""
        for one in switcher.SHOWS:
            folder = Path(shelf.of(one.rows).folder)
            self.assertTrue(any("switcher.SHOWS" in path.read_text("utf-8") for path in folder.glob("test_*.py")), f"{one.name} of {folder.name}")

    def test_the_hidden_page_for_small_pictures_gets_what_a_small_task_may_use(self):
        page, urls, caps = types.SimpleNamespace(runs=True, url="here/", folder=self.dir, cameras=0, pages=1, camera_counts=False, start=lambda: None), [], []

        def hidden(url, folder, gently):
            urls.append(url)
            page.cameras += 1
            return mock.Mock(poll=lambda: None)
        away = phone.Phone(page, types.SimpleNamespace())
        with mock.patch.object(browser, "hidden", hidden), mock.patch.object(turns, "cap", lambda process, percent: caps.append(percent)):
            self.assertEqual([away.start(small=True), away.start(small=True)], ["", ""])
            self.assertEqual((urls, caps), (["here/?camera&small"], [turns.limits(turns.SMALL).percent]))
            self.assertEqual(away.start(), "")  # for the phone somebody waits
        self.assertEqual((urls[1:], len(caps), page.pages), (["here/?camera"], 1, 1))

    def test_the_search_finds_in_all_tabs(self):
        if not (node := shutil.which("node")):
            self.skipTest("There is no node here")
        rows = [{"tab": tab, "group": group, "words": words} for tab, group, words in ((1, 1, "wolf den"), (0, 3, "wolf wood"), (0, 3, "mill"), (2, 4, "wolf earlier"))]
        code = (pages.HERE / "page" / "switcher.js").read_text("utf-8") + f"\nconst rows = {json.dumps(rows)};\n" + \
            "console.log(JSON.stringify([['Wólf', 1, false], ['wolf', 1, true], ['', 0, false]].map((some) => { const got = hits(rows, [0, 0, 0], ...some); return [got.wide, got.many, got.found.map((row) => row.words)]; })));"
        got = subprocess.run([node, "--input-type=module", "-"], input=code, capture_output=True, text=True, encoding="utf-8", creationflags=browser.NO_WINDOW)
        self.assertEqual(got.stderr, "")
        self.assertEqual(json.loads(got.stdout), [[True, [1, 1, 1], ["wolf wood", "wolf den", "wolf earlier"]], [False, [1, 1, 1], ["wolf den"]], [False, [2, 1, 0], ["wolf wood", "mill"]]])

    def test_the_scripts_of_the_page_are_whole(self):
        if node := shutil.which("node"):
            for path in sorted((pages.HERE / "page").glob("*.js")):
                got = subprocess.run([node, "--check", str(path)], capture_output=True, text=True, creationflags=browser.NO_WINDOW)
                self.assertEqual((path.name, got.returncode, got.stderr), (path.name, 0, ""))
        text = (pages.HERE / "page" / "switcher.js").read_text("utf-8")
        self.assertIsNone(pages.re.search(r"innerHTML|https?://(?!www\.w3\.org)", text))  # names come from the user's module


if __name__ == "__main__":
    unittest.main()
