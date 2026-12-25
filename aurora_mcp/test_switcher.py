"""Tests of the list of all there is on the preview page: what it holds, that a click draws, and that small pictures never cost anybody's time. Without the game, a toolset or a window"""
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
import phone
import rehearsal
import scenes
import shelf
import switcher
import turns

ADDRESS = "http://127.0.0.1"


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
        self.assertEqual([tab for tab, _ in self.all["tabs"]], ["Areas", "People and creatures", "Items and things", "Previews"])
        self.assertTrue(all("Say to your agent" in none for _, none in self.all["tabs"][:3]))
        self.assertEqual((self.all["module"], self.all["open"]), ("mill_agent.mod", True))
        self.assertEqual({title: row[3] for title, row in rows.items()}, {"Old Mill": "5 × 5 tiles, 1 creature", "Barrel": "From the game, in Old Mill", "Goblin": "From the game, in Old Mill", "Guard": "Level 3"})
        self.assertEqual({title: self.all["groups"][row[4]] for title, row in rows.items()}, {"Old Mill": "All the others", "Barrel": "Placed", "Goblin": "Placed", "Guard": "Only in the palette"})
        self.assertEqual(self.told, [{"list": 1}])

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
        self.assertEqual([(row[0], row[2], row[3]) for row in self.all["rows"] if row[1] == 3], [(f"scene:{second}", "Tower", "Preview 2"), (f"scene:{first}", "Hut", "Preview 1")])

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

    def test_a_library_brings_its_own_tab(self):
        drawn = lambda on, code, title, **more: on.written(title, {"title": title, **more})
        row = switcher.Row("7", "Blue Fire", "Wizard 3", b"look")
        switcher.SHOWS += [switcher.Kind("light", "Lights", "None yet.", lambda files, haks, find: [row], drawn), switcher.Kind("broken", "Broken", "None.", lambda *_: [][1], drawn, drawable=False)]
        rows = self.list()
        self.assertEqual([tab for tab, _ in self.all["tabs"]][3:], ["Lights", "Broken", "Previews"])
        self.assertEqual(rows["Blue Fire"][:5], ["light:7", 3, "Blue Fire", "Wizard 3", switcher.OTHERS])
        self.hand.draw("light:7", "me")
        self.assertEqual(self.scene(self.told[-1]["picked"])["title"], "Blue Fire")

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
        for _ in range(1000):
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
        away = types.SimpleNamespace(page=self.page, folder=self.dir / "phone")
        everything, sheets = phone.Phone.everything(away)
        self.assertEqual((len(everything["rows"]), len(sheets), everything["sheets"]), (131, 2, sheets))
        self.assertEqual(sorted(row[6] for row in everything["rows"]), [*range(131)])
        with Image.open(away.folder / sheets[0]) as sheet:
            self.assertEqual(sheet.size, (1200, 800))
        self.assertLess(len(json.dumps(everything)), 30000)
        self.assertEqual(phone.Phone.everything(types.SimpleNamespace(page=types.SimpleNamespace(folder=self.dir / "nowhere"), folder=away.folder)), (None, []))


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
                first, second = (pages.http.client.HTTPConnection("127.0.0.1", port, timeout=10) for _ in range(2))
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
        with mock.patch.object(browser, "hidden", hidden), mock.patch.object(phone, "tied", lambda process: None), mock.patch.object(turns, "cap", lambda process, percent: caps.append(percent)):
            self.assertEqual([away.start(small=True), away.start(small=True)], ["", ""])
            self.assertEqual((urls, caps), (["here/?camera&small"], [turns.limits(turns.SMALL).percent]))
            self.assertEqual(away.start(), "")  # for the phone somebody waits
        self.assertEqual((urls[1:], len(caps), page.pages), (["here/?camera"], 1, 1))

    def test_the_scripts_of_the_page_are_whole(self):
        if node := shutil.which("node"):
            for path in sorted((pages.HERE / "page").glob("*.js")):
                got = subprocess.run([node, "--check", str(path)], capture_output=True, text=True, creationflags=browser.NO_WINDOW)
                self.assertEqual((path.name, got.returncode, got.stderr), (path.name, 0, ""))
        text = (pages.HERE / "page" / "switcher.js").read_text("utf-8")
        self.assertIsNone(pages.re.search(r"innerHTML|https?://(?!www\.w3\.org)", text))  # names come from the user's module


if __name__ == "__main__":
    unittest.main()
