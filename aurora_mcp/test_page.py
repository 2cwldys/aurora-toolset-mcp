"""A real browser without a window draws the real page of the previews, with things of a made-up game, so it works on any computer and on GitHub. All else about the page is tested in test_preview.py,
where nothing is drawn. The workflow previewer.yml sets AURORA_NEEDS_BROWSER: there a missing browser is a fault, and nothing is skipped."""
import array
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import find_game  # noqa: F401  must come before nwn.environ is used
from PIL import Image, ImageChops, ImageStat

import aurora_mcp
import browser
import dictation
import findindex
import offers
import paper
import phone
import scenes
import settings
import shelf
import test_preview
import test_smallgame
import wavebox

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import pretend_hex  # noqa: E402

SURE = bool(os.environ.get("AURORA_NEEDS_BROWSER"))
os.environ.setdefault("AURORA_VOICE_INPUT", "later")  # or each page would ask whether Hex shall be fetched
NODE = shutil.which("node")  # before the pretend toolset puts its own programs before all others


def parts(picture, across=8, down=6):
    """How bright each part of a picture is, and how much there is to see in it -> [(mean, spread)], row by row"""
    wide, high = picture.width / across, picture.height / down
    each = [ImageStat.Stat(picture.crop((int(x * wide), int(y * high), int((x + 1) * wide), int((y + 1) * high))).convert("L")) for y in range(down) for x in range(across)]
    return [(one.mean[0], one.stddev[0]) for one in each]


@unittest.skipUnless(SURE or browser.on_windows(), "no browser here that can draw without a window")
class Drawn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        module = cls.enterClassContext(paper.opened(test_smallgame.world(), looks_first=True))
        module.call("new_area", name="Old Keep", tileset="tkeep", rooms="a hall with a long table, two benches and a throne")
        cls.scene, cls.page = module.scenes[-1], browser.Browser(aurora_mcp.page.folder, opens=lambda url: False)
        cls.addClassCleanup(cls.page.close)

    def test_a_room_is_drawn_and_nothing_goes_wrong(self):
        shot, said = self.page.show(self.scene, 90, how="off")
        self.assertEqual(said, "")
        with Image.open(shot) as drawn:
            seen = parts(drawn.convert("RGB"))
        self.assertGreater(sum(spread > 6 for _, spread in seen), 12, f"hardly anything to see: {[(round(a), round(b)) for a, b in seen]}")
        self.assertGreater(max(mean for mean, _ in seen) - min(mean for mean, _ in seen), 20, "one color everywhere")

    def test_a_map_shows_the_ground_from_above_and_one_color_where_nothing_is(self):
        """area_map: north at the top, each tile where it belongs. The solid rock around the rooms had another gray than what lies behind all of it"""
        about = self.page.about(self.scene)
        wide, high = (round(about["size"][1][n] / 10) for n in (0, 1))
        (self.page.folder / "scenes" / "keep-96.json").write_text(json.dumps(about | {"id": "keep-96", "eye": None, "strip": {"above": [wide, high]}, "shot": [wide, high]}), "utf-8")
        away = phone.Phone(self.page, types.SimpleNamespace())
        self.addCleanup(away.stop)
        seen = away.strip("keep-96")
        self.assertEqual(seen.size, (wide * 96, high * 96))
        tiles = {(int(x // 10), high - 1 - int(y // 10)) for tile in about["tiles"] for x, y, *_ in tile["spots"]}
        self.assertTrue(0 < len(tiles) < wide * high, "a hall with solid rock beside it")
        empty = set()
        for x in range(wide):
            for row in range(high):
                its = ImageStat.Stat(seen.crop((x * 96 + 8, row * 96 + 8, x * 96 + 88, row * 96 + 88)))
                if (x, row) in tiles:
                    self.assertGreater(max(its.stddev), 2, (x, row))
                else:
                    self.assertLess(max(its.stddev), 1, (x, row))
                    empty.add(tuple(round(one / 3) for one in its.mean))
        self.assertEqual(len(empty), 1, empty)

    def test_who_is_not_there_yet_is_pale_and_seen_through_what_hides_them(self):
        """Whoever waits in an ambush hides behind rocks, so the picture showed only rocks"""
        about, scenes = self.page.about(self.scene), self.page.folder / "scenes"
        throne = next(thing for thing in about["things"] if "throne" in thing["name"].lower())
        x, y, z = throne["at"]
        about |= {"inside": False, "eye": [x, y, z, 0, 35, 9]}  # always from the same spot
        others = [thing for thing in about["things"] if thing is not throne]

        def drawn(name, *more):
            (scenes / f"{name}.json").write_text(json.dumps(about | {"id": name, "things": [*others, *more]}), "utf-8")
            shot, said = self.page.show(name, 90, how="off")
            self.assertEqual(said, "")
            with Image.open(shot) as page:
                return page.convert("RGB")
        without, real = drawn("keep-91"), drawn("keep-92", throne)
        for name, thing, before in (("keep-93", throne | {"comes": "Ambush 1, at once"}, real), ("keep-94", throne | {"comes": "Ambush 1, at once", "at": [x, y, z - 4]}, without)):  # the second one is below the floor
            seen = drawn(name, thing)
            where = ImageChops.difference(seen, without).convert("L").point(lambda v: 255 if v > 12 else 0)
            many = ImageStat.Stat(where).sum[0] / 255
            self.assertGreater(many, 150, name)
            self.assertLess(many, seen.width * seen.height / 3, name)
            (red, _, blue), (was_red, _, was_blue) = (ImageStat.Stat(page, where).mean for page in (seen, before))
            self.assertGreater(blue - red, was_blue - was_red + 5, name)

    def test_two_agents_take_their_pictures_at_the_same_moment(self):
        """Both browsers wanted the same folder. The second one ended at once, and its picture was waited for in vain"""
        other, took = browser.Browser(self.page.folder, opens=lambda url: False), []
        self.addCleanup(other.close)
        take = lambda page: took.extend(bool(page.shown(self.scene, 150, "off", True)[0]) for _ in range(3))  # it goes on as soon as the picture is there: only a busy computer needs so long
        both = [threading.Thread(target=take, args=(page,)) for page in (self.page, other)]
        for one in both:
            one.start()
        for one in both:
            one.join()
        self.assertEqual(took, [True] * 6)

    def test_one_that_waited_draws_as_one_that_was_just_started(self):
        """A browser stays for the next picture. What it has drawn before may not be seen in that: neither the camera, nor the light, nor who stood there. One that is slow to answer is replaced after seconds,
        and one that finds little memory goes: both is as it should be on a crowded computer, and would leave nothing here to compare"""
        self.enterContext(mock.patch.multiple(browser, HEARS=300, IDLE=900, roomy=lambda: True))
        on = scenes.Stage(self.page.folder)
        near = self.page.about(self.scene)
        near |= {"id": "keep-95", "inside": False, "eye": [*near["things"][0]["at"], 0, 35, 9]}  # the same room from another place
        (self.page.folder / "scenes" / "keep-95.json").write_text(json.dumps(near), "utf-8")
        every = self.scene, on.together("tom", "Tom", [on.somebody()]), "keep-95"

        def drawn(name):
            shot, said = self.page.show(name, 90, how="off")
            self.assertEqual(said, "")
            with Image.open(shot) as page:
                return page.convert("RGB")
        alone = {}
        for name in every:
            self.page.leaves()
            alone[name] = drawn(name)
        if not self.page.waiting:
            self.assertNotEqual(os.name, "nt")
            self.skipTest("only on Windows a browser stays")
        self.page.leaves()
        first = drawn(every[0]) and self.page.waiting
        for name in (*every, *reversed(every)):
            seen = drawn(name)
            self.assertIs(self.page.waiting, first)
            self.assertEqual(seen.size, alone[name].size)
            self.assertLess(max(ImageStat.Stat(ImageChops.difference(seen, alone[name])).mean), 0.5, name)
        self.assertEqual(self.page.show(every[0], 90, how="address", picture=False)[0], None)

    def used(self, script, *more):
        """Somebody uses the page in a real browser -> what they saw"""
        program = browser.on_windows()
        if not NODE or not program or subprocess.run([NODE, "-e", "process.exit(typeof WebSocket === 'function' ? 0 : 1)"], creationflags=browser.NO_WINDOW).returncode:
            self.assertFalse(SURE, "needs Node.js 22 and a browser")
            self.skipTest("needs Node.js 22 and a browser")
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            got = subprocess.run([NODE, str(Path(__file__).with_name(script)), program, folder, os.environ.get("AURORA_CARD_PICTURES", ""), self.page.url, *more], capture_output=True, text=True, encoding="utf-8",
                                 creationflags=browser.NO_WINDOW, timeout=900 if os.environ.get("CI") else 300)
        heard = [self.page.said.get_nowait() for _ in range(self.page.said.qsize())] if got.returncode else ()
        self.assertEqual(got.returncode, 0, f"{got.stderr[-3000:]}\nThe page told: {[one for one in heard if 'trouble' in one]}")
        return json.loads(got.stdout)

    def test_a_browser_that_cannot_draw_for_a_moment_shows_it_later(self):
        """The program with which a browser draws had fallen on a slow computer. The page asked for it only once, stayed empty for good, and said nothing"""
        self.page.start()
        self.page.tell(show=self.scene)
        saw = self.used("page_undrawn.mjs")
        self.assertEqual((saw["errors"], saw["blind"]["ready"], saw["blind"]["on"]), ([], "", True))
        self.assertIn("Your browser can't draw at this moment", saw["blind"]["says"])
        self.assertEqual(saw["later"], {"ready": self.scene, "on": False, "says": "", "views": 1})

    def test_a_part_that_does_not_come_is_asked_for_again(self):
        """A network that changes breaks off what is on its way, on this computer, too. One missing part left the page empty for good, and a scene that didn't come was never asked for again"""
        self.page.start()
        self.page.tell(show=self.scene)
        saw = self.used("page_parts.mjs", self.scene)
        self.assertEqual(saw, {"errors": [], "late": self.scene, "left": None, "then": self.scene})

    def test_search_finds_the_pages_of_the_wiki_while_somebody_types(self):
        self.page.start()
        with test_smallgame.few_pages():  # it may run since the test before, so its list is written here
            findindex.write(self.page.folder / "find")
        self.page.tell(show=self.scene)
        saw = self.used("page_find.mjs")
        self.assertEqual((saw["errors"], saw["typed"], saw["person"]), ([], "tavren p", "false"))
        self.assertRegex(str(saw["found"][:4]), "(?i)tavern|inn")
        with self.subTest("a page opens here, and what stands in it goes into the box for the agent"):
            self.assertEqual(saw["buttons"], ["Say this", "Ask for this", "Ask for this"])
            self.assertEqual(saw["box"], [["A tavern with a cook", "words", False], ['Do this for me: make_person(who="a cook", area="Village")', "words", False]])
        self.assertTrue(all(there.startswith("https://github.com/2cwldys/aurora-toolset-mcp/wiki/") and target == "_blank" for _, there, target in saw["found"]), saw["found"])

    def test_a_plan_shows_one_thing_after_the_other(self):
        """What somebody has on lies beside them as in the game. A click shows one thing alone, and the plan leads back"""
        on, asked = scenes.Stage(self.page.folder), []
        page = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        page.paste((200, 160, 60, 255), (16, 8, 48, 60))
        boots = {"at": [9, 4, 2, 2], "beside": [1, 0], "name": "Feet", "what": "Boots with Spurs", "told": ["Without magic", "Others see it only as the shins and feet"], "picture": on.flat(page, clear=True), "key": "thing:zz_boots.uti"}
        plan = {"title": "What they wear", "wide": 11, "high": 6, "places": [{"at": [7, 0, 2, 2.4], "beside": [-1, 0], "name": "Head", "told": ["Nothing is here."]}, boots]}
        with mock.patch.object(scenes, "PLANS", [lambda on, fields: plan]):
            whole = on.together("tom", "Tom", [on.somebody()])
        alone = on.together("boots", "Boots with Spurs", [on.somebody()._replace(plan=None)])
        self.assertNotIn("plan", self.page.about(alone))

        def wants(what):
            if what.get("draw"):
                asked.append(what["draw"])
                self.page.tell(picked=alone, key=what["draw"], ask=what["ask"])
        with mock.patch.object(self.page, "wants", wants):
            self.page.start()
            self.page.tell(show=whole)
            saw = self.used("page_plan.mjs")
        self.assertEqual((saw["errors"], saw["drawn"]), ([], [True]))
        self.assertEqual([(one["title"], one["says"], one["side"], one["free"], one["offPanel"], one["wide"]) for one in saw["around"]], [("Head: nothing", "Head", -1, True, True, True), ("Feet: Boots with Spurs", "Boots with Spurs", 1, True, True, True)])
        self.assertEqual([(one["title"], one["onPanel"], one["wide"]) for one in saw["narrow"]], [("Head: nothing", True, True), ("Feet: Boots with Spurs", True, True)])
        self.assertEqual((saw["first"], saw["empty"]), ("Click on a place to see what lies there.", "HeadNothing is here."))
        self.assertEqual((saw["said"], asked), ("Boots with SpursWithout magicOthers see it only as the shins and feet", ["thing:zz_boots.uti"]))
        self.assertEqual(saw["alone"], {"hidden": False, "said": f"{saw['said']}Back to Tom", "marked": ["Feet: Boots with Spurs"]})
        self.assertEqual(saw["back"], {"button": False, "said": saw["first"]})

    def test_who_was_asked_can_look_first(self):
        """After a stop the card covered what it asks about, also the button to all there is. The user has to see what was made before they say that it stays"""
        came, pressed = threading.Event(), []
        self.page.clicked = lambda *what: (pressed.append(what), came.set())
        self.page.start()
        self.page.tell(show=self.scene)
        self.page.ask({"id": "stop", "title": "Stopped", "text": "You stopped everything.", "answers": [["on", "Go on"], ["back", "Take the last step back"], ["other", "Something else"]], "words": "What shall be different?"})
        saw = self.used("page_card.mjs")
        self.assertEqual((saw["errors"], saw["writes"]), ([], "words"))
        self.assertIn("TypeError", saw["early"])  # what can't be asked for yet is "not yet": this test fell over when it looked while the browser went from one page to the next
        self.assertEqual({name: (saw[name]["all"], saw[name]["look"], saw[name]["words"], saw[name]["yes"]) for name in ("large", "small", "narrow", "again")},
                         {"large": (False, True, "Look first", "hidden"), "small": (True, True, "Decide", "hidden"), "narrow": (True, True, "Decide", "hidden"), "again": (False, True, "Look first", "hidden")})
        self.assertLess(max(saw["small"]["height"], saw["narrow"]["height"]), 70)
        self.assertGreater(saw["large"]["height"], 200)
        self.assertEqual((saw["again"]["kept"], saw["gone"]), ("smaller", {"card": True, "body": "hand"}))  # the list that they opened meanwhile stays open
        self.assertTrue(came.wait(60))
        self.assertEqual(pressed, [("stop", "on", "smaller")])

    def test_what_a_library_can_do_besides_is_offered_beside_the_picture(self):
        """A small card that lies over nothing, a switch that is there after a no, too, and several pictures of which the user takes one"""
        likes, of = {}, settings.of
        lamps = shelf.Offer(setting="lamp help", title="Lamp help", about="Lamps come along by themselves.", fits=lambda tool, given: "A lamp could stand beside the throne. You take the one you like.", yes="Yes, some light",
                            then=lambda tool, given: "Now make lamps.")
        for what in (mock.patch.object(shelf, "OFFERS", [lamps]), mock.patch.dict(offers.asked, clear=True), mock.patch.object(settings, "of", lambda name: likes.get(name, "ask") if name == "lamp help" else of(name)),
                     mock.patch.object(settings, "put", likes.__setitem__), mock.patch.object(aurora_mcp, "page", self.page), mock.patch.object(aurora_mcp, "on_the_page", []), mock.patch.object(aurora_mcp, "PAGE_SAID", None),
                     mock.patch.object(self.page, "clicked", aurora_mcp.pressed_there), mock.patch.object(self.page, "switches", offers.switches), mock.patch.dict(aurora_mcp.choices, {"take 7": ("A lamp", "lamp(take={})", 3, "")})):
            self.enterContext(what)
        self.page.start()
        self.page.tell(show=self.scene)
        self.page.switch()
        self.page.ask(offers.card("make_thing", {}))
        saw = self.used("page_offers.mjs", "offer")
        free = {"all": True, "yes": True, "middle": True, "fits": True}
        self.assertEqual((saw["errors"], saw["large"], saw["narrow"], saw["answers"]), ([], free, free, ["Yes, some light", "Not now", "Don't ask again"]))
        self.assertEqual((saw["under"], saw["room"]), ([True, True], ""), "four switches beside each other lay over what is known about the thing")
        self.assertEqual((saw["before"], saw["lines"]), (["false", "Lamp helpoff"], "0px"))  # and no line stands above the first card at the right
        self.assertEqual(saw["refused"][:2], ["false", "Lamp helpoff"])
        self.assertIn("The switch Lamp help on this page turns it on whenever you like.", saw["refused"][2])
        self.assertEqual(saw["later"], ["true", "Lamp helpon", True])
        self.assertEqual((likes, aurora_mcp.on_the_page), ({"lamp help": "on"}, ["On the preview page: Lamp help: off. Go on without it, and don't ask for it again.", "On the preview page: Now make lamps."]))
        aurora_mcp.on_the_page.clear()
        shades = [(Image.new("RGB", (640, 640), color), "") for color in ("#7a5230", "#40566e", "#6e4048")]
        self.page.tell(show=aurora_mcp.stage_for().choice("A lamp", shades, "take 7", "Paint others", said="Take the one that comes closest."))
        saw = self.used("page_offers.mjs", "choice")
        self.assertEqual((saw["errors"], saw["wide"], saw["large"], saw["taken"], saw["fits"]), ([], True, True, ["false", "true", "false", "false"], True))
        self.assertEqual(aurora_mcp.on_the_page, ["On the preview page the user takes number 2 of 'A lamp': lamp(take=2)"])

    def test_somebody_speaks_instead_of_typing(self):
        """In a real browser with a microphone that is made up: nobody at this computer is ever listened to. Nothing is fetched, and nothing of what is said goes out before the user sends it"""
        folder = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="speaks_", ignore_cleanup_errors=True))).resolve()
        served = [NODE or "", str(Path(__file__).resolve().parents[1] / "previewer" / "server.mjs"), str(self.page.folder)]  # the one in Python is asked in test_preview.py
        for what in (mock.patch.object(browser, "server", lambda folder: served), mock.patch.dict(os.environ, pretend_hex.servers(folder) | {"AURORA_MADE_UP_MICROPHONE": "1"}), mock.patch.object(settings, "FILE", folder / "settings.txt"), mock.patch.object(dictation.EAR.it, "home", folder / "hex"),
                     mock.patch.object(dictation, "begins", lambda: dictation.keeps(words="Hex is being fetched: 10 of 35 MB") or "It is on its way."), mock.patch.object(shelf, "OFFERS", [one for one in shelf.OFFERS if one.setting == "voice input"]),
                     mock.patch.object(aurora_mcp, "page", self.page), mock.patch.object(aurora_mcp, "on_the_page", []), mock.patch.object(aurora_mcp, "PAGE_SAID", None), mock.patch.object(self.page, "clicked", aurora_mcp.pressed_there),
                     mock.patch.object(self.page, "switches", offers.switches)):
            self.enterContext(what)
        if not NODE:
            self.skipTest("needs Node.js 22 and a browser")
        self.page.close()  # the server of the tests before
        self.addCleanup(self.page.close)
        self.page.start()
        self.page.tell(show=self.scene)
        self.page.switch()
        saw = self.used("page_speak.mjs", "page", str(folder))
        pretend_hex.holds(self, saw)
        self.assertEqual(saw["phone"], 0)  # a phone has a microphone on its own keyboard
        self.assertIn("The switch Voice input at the top of this page brings it back.", saw["no"]["notice"])
        self.assertFalse([one for one in (self.page.said.get_nowait() for _ in range(self.page.said.qsize())) if one.get("said")])  # nothing was sent
        self.assertEqual(settings.of("voice input"), "on")

    def test_one_of_the_pictures_is_changed_by_words(self):
        """What shall be different is written before or after the button is pressed. Enter alone changes nothing before it is clear which one is meant, and no word gets lost"""
        came = []
        self.page.clicked = lambda *what: came.append(what)
        self.page.start()
        shades = [(Image.new("RGB", (640, 440), color), "") for color in ("#7a5230", "#40566e", "#6e4048")]
        self.page.tell(show=scenes.Stage(self.page.folder).choice("A lamp", shades, "take 7", "Paint others", True, said="Take the one that comes closest."))
        saw = self.used("page_offers.mjs", "change")
        self.assertEqual((saw["errors"], saw["buttons"], saw["whole"]), ([], ["Take this one", "Change this one"] * 3 + ["Paint others"], True))
        self.assertIn('press "Change this one"', saw["hint"])
        self.assertEqual((saw["enter"]["words"], saw["enter"]["painting"]), ("a bigger head", False))
        self.assertIn("Which one?", saw["enter"]["notice"])
        self.assertEqual((saw["first"]["words"], saw["first"]["painting"]), ("", True))
        self.assertIn("Picture 2 is changed: a bigger head.", saw["first"]["notice"])
        self.assertEqual((saw["asked"]["focus"], saw["asked"]["painting"]), (True, False))
        self.assertIn("on picture 3?", saw["asked"]["hint"])
        self.assertEqual((saw["then"]["words"], saw["then"]["painting"], saw["others"]["painting"], saw["taken"]["painting"]), ("", True, True, False))
        self.assertIn("You took number 1.", saw["taken"]["notice"])
        until = time.monotonic() + 60
        while len(came) < 4 and time.monotonic() < until:
            time.sleep(0.05)
        self.assertEqual(came, [("take 7", "2", "a bigger head"), ("take 7", "3", "the runes in red"), ("take 7", "more", "with a curved blade"), ("take 7", "1", "")])

    def test_text_in_color_is_seen_in_color(self):
        """In the game's own signs three letters that nobody can read stand before each colored word"""
        scene = scenes.Stage(self.page.folder).written("The <gold>Gilded</gold> Oak", {
            "title": "The <gold>Gilded</gold> Oak", "state": "read", "read": [{"by": "Hilda", "text": "<emote>*laughs*</emote> Mind the <c\xfe  >dragon</c>, <FirstName>."}, {"text": "5 < 6 & <b>no</b>"}]})
        self.page.start()
        self.page.tell(show=scene)
        self.page.ask({"id": "stop", "title": "Stopped", "text": "Is <blue>Blue Oath</blue> to stay?", "answers": [["on", "Go on"]], "words": ""})
        saw = self.used("page_colors.mjs")
        self.assertEqual((saw["errors"], saw["title"], saw["tab"]), ([], "The Gilded Oak", "The Gilded Oak · Aurora preview"))
        self.assertEqual((saw["titled"], saw["asked"], saw["asks"]), ([["Gilded", "rgb(240, 196, 88)"]], "Is Blue Oath to stay?", [["Blue Oath", "rgb(112, 164, 254)"]]))
        self.assertEqual((saw["read"], saw["text"]), (["*laughs*", "dragon"], ["*laughs* Mind the dragon, <FirstName>.", "5 < 6 & <b>no</b>"]))
        self.assertEqual([row[:2] for row in saw["painted"]], [["Lampkeeper", "#b880fe"], ["The Missing Scale", "#70a4fe"], ["Hawkflight", "#f6f1e4"], ["Hollowcrest", "#f6f1e4"]])
        tall = sorted(row[2] for row in saw["painted"])
        self.assertTrue(min(b - a for a, b in zip(tall, tall[1:])) >= 32 and tall[-1] <= 850, tall)  # none lies over another, though there is no room below

    def test_all_of_an_area_is_heard_at_once(self):
        """With a key or the button, by day and by night. A scene without a sound has no such button"""
        on, about = scenes.Stage(self.page.folder), self.page.about(self.scene)
        file = on.sound(wavebox.written(wavebox.Sound(8000, array.array("h", (((n % 40) - 20) * 500 for n in range(4000))))), packed=True)
        times = {"day": {"music": ["A tune", file], "around": None, "loud": 0}, "night": {"music": None, "around": ["Wind", file], "loud": 0.8}}
        (self.page.folder / "scenes" / "keep-96.json").write_text(json.dumps({name: value for name, value in about.items() if name != "earshot"} | {"id": "keep-96", "earshot": {**times, "wait": 1, "placed": []}}), "utf-8")
        self.page.start()
        self.page.tell(show="keep-96")
        saw = self.used("page_ears.mjs")
        self.assertEqual((saw["errors"], saw["before"], saw["day"], saw["night"], saw["off"]), ([], "", "A tune", "Wind", ["", "false"]))

    def test_a_voice_is_heard_before_somebody_gets_it(self):
        """find_sounds("voices of a dwarf"): each click on "Attack" plays the next of its attacks, and the one that is taken is said to the agent"""
        on = scenes.Stage(self.page.folder)
        tone = lambda high: wavebox.written(wavebox.Sound(8000, array.array("h", (((n % high) - high // 2) * 500 for n in range(4000)))))
        tones = {name: tone(high) for name, high in (("atk1", 20), ("atk2", 30), ("hel", 40))}
        row = lambda take, name, says: {"take": take, "name": name, "from": "voice", "data": tones["hel"], "wave": [0.5] * 90, "like": ", ".join(says), "says": says}
        with mock.patch.object(on.pictures, "find", lambda name: tones.get(name.removesuffix(".wav"))):
            code = on.listen("voices of a dwarf", [row("130", "Dwarf, Male, Veteran", {"attack": ["atk1", "atk2"], "hello": ["hel"]}), row("141", "Dwarf, Male, Older", {"hello": ["hel"]})])
            files = [on.sound(tones[name]).split("/")[1] for name in ("atk1", "atk2", "atk1", "hel")]
        self.page.start()
        self.page.tell(show=code)
        saw = self.used("page_voices.mjs")
        self.assertEqual((saw["errors"], saw["rows"], saw["heard"]), ([], [["Dwarf, Male, Veteran", ["Attack", "Hello"]], ["Dwarf, Male, Older", ["Hello"]]], files))
        said = [self.page.said.get_nowait() for _ in range(self.page.said.qsize())]
        self.assertIn("Take this voice: 141 (Dwarf, Male, Older)", str(said))

    def test_a_scene_is_played_again_and_again(self):
        """Somebody casts a spell: each thing comes and goes in its time, flies from here to there, and after the last one it begins anew"""
        throne = next(thing for thing in self.page.about(self.scene)["things"] if "throne" in thing["name"].lower())["model"]
        things = [{"model": throne, "at": [-2, 0, 0]}, {"model": throne, "at": [0, 0, 0], "seen": [1, 2]}, {"model": throne, "flies": [[-2, 0, 0], [2, 0, 0]], "seen": [1, 2]}]
        scene = scenes.Stage(self.page.folder).acted("Ball", "Ball", things, 3, 1.5, [[-3, -1, 0], [3, 1, 2]])
        self.page.start()
        self.page.tell(show=scene)
        saw = self.used("page_acting.mjs")
        self.assertEqual((round(saw["time"], 6), saw["shown"]), (1.5, [-2, 0, 0]))  # the picture is of the best moment: the second stands there, and the third is half way
        self.assertEqual((saw["before"], saw["after"]), ([-2, None, None], [-2, None, None]))
        self.assertAlmostEqual(saw["begins"][2], -1.8, delta=0.25)
        self.assertEqual((saw["again"], saw["names"]), ([0, [-2, None, None]], True))

    def test_what_is_wrong_with_a_movement_stands_beside_it(self):
        """The movement is marked, what is wrong with it is told while it plays, and a click shows that very moment. A good one says nothing"""
        on = scenes.Stage(self.page.folder, (), test_preview.snapping())
        code = on.together("Trunk", "Trunk", [on.placeable({"Appearance": 0}, "Trunk")])
        self.page.start()
        self.page.tell(show=code)
        saw = self.used("page_odd.mjs")
        self.assertEqual((saw["errors"], saw["marked"], saw["good"]), ([], ["default"], []))
        self.assertEqual(len(saw["told"]), 1)
        self.assertRegex(saw["told"][0], r"^lid snaps \d+ degrees")
        self.assertAlmostEqual(saw["there"], 14 / 30, delta=0.05)
        self.assertEqual(saw["pause"], "Go on")  # it stands still there
        self.assertLessEqual(saw["wide"], 0)  # nothing is cut off

    def test_a_cutscene_is_played_as_players_see_it(self):
        """scenes.REELS: a click plays it. The camera circles, a title stands in the middle between two black bars, somebody walks and the camera goes with them, and Esc puts back all that was moved"""
        about = self.page.about(self.scene)
        at = next(thing for thing in about["things"] if "throne" in thing["name"].lower())["at"]
        sheet = Image.new("RGBA", (40, 100), "white")  # two letters that are full slots: what is drawn of them is one patch of color
        sheet.save(self.page.folder / "pictures" / "reel-letters.png")
        letters = {kind: {"picture": "reel-letters.png", "slot": 20, "tall": tall, "spots": {"A": [0, 0], "B": [20, 0]}} for kind, tall in (("big", 100), ("small", 50))}
        there = [at[0], at[1] - 3, at[2]]
        reel = {"name": "The empty throne", "when": "when somebody enters", "lasts": 12, "black": True, "bars": True, "letters": letters, "actors": {"1": at}, "moments": [
            {"do": "bright", "from": 0, "for": 2},
            {"do": "shot", "from": 0, "for": 6, "at": at, "on": "1", "even": True, "view": [0, 30, 6, 1], "ends": [180, 30, 6, 1]},
            {"do": "title", "from": 4, "for": 2, "film": {"lines": ["A" * 20], "at": "middle", "color": "#ff2020"}},
            {"do": "shot", "from": 6, "for": 6, "at": at, "on": "1", "follow": True, "view": [90, 10, 4, 1], "ends": [90, 10, 4, 1]},
            {"do": "walks", "from": 6, "for": 4, "who": "1", "at": there},
            {"do": "says", "from": 9, "for": 3, "who": "1", "film": {"lines": ["B" * 20], "name": "AB", "color": "#ffffff"}}]}
        (self.page.folder / "scenes" / "keep-71.json").write_text(json.dumps(about | {"id": "keep-71", "reels": [reel]}), "utf-8")
        self.page.start()
        self.page.tell(show="keep-71")
        saw = self.used("page_reel.mjs")
        self.assertEqual((saw["list"], saw["begun"]), (["The empty throne12 seconds, when somebody enters"], [True, False, ["true"]]))
        near = lambda one, other: self.assertLess(max(abs(a - b) for a, b in zip(one, other, strict=True)), 0.12, (one, other))  # a step of the film is a tenth of a second
        x, y, z = at
        near(saw["dark"]["view"], [x, z + 1 + 3, -(y - 6 * 0.866), x, z + 1, -y, 55])
        near(saw["circles"]["view"], [x + 6 * 0.866, z + 4, -y, x, z + 1, -y, 55])  # half way around
        self.assertEqual((saw["dark"]["middle"], saw["circles"]["middle"]), ([0, 0, 0, 255], [0, 0, 0, 0]))
        self.assertEqual((saw["circles"]["top"], saw["circles"]["side"]), ([0, 0, 0, 255], [0, 0, 0, 0]))
        red, green, _, seen = saw["title"]["middle"]
        self.assertTrue(red > 200 > 80 > green and seen > 200, saw["title"])
        self.assertEqual(saw["title"]["side"][3], 0)
        moved = [(a, b) for a, b in zip(saw["before"][1], saw["walks"]["stands"], strict=True) if a != b]
        self.assertEqual(len(moved), 1)
        near(moved[0][1], [x, z, -(y - 1.5)])
        near(saw["walks"]["view"][3:6], [x, z + 1, -(y - 1.5)])  # it goes with whoever walks
        self.assertGreater(min(saw["line"]["low"]), 200)  # white, and above the lower bar
        self.assertEqual((saw["after"], saw["ended"]), (saw["before"], [False, True, ["false"], [0, 0, 0, 0]]))
        self.assertEqual((saw["alone"], saw["again"], saw["pressed"]), (["endfilm"], [True, True], False))  # nothing lies over the film but the way out of it

    def test_a_text_on_the_screen_stands_where_a_player_reads_it(self):
        """scenes.SHOWS: in a picture the newest one of an area is drawn, in its color. The one of a corner stands in that corner, and black covers the area"""
        about, folder = self.page.about(self.scene), self.page.folder / "scenes"
        row = {"text": "You feel a cold breath.", "how": "screen", "at": "top left", "seconds": 5, "color": "#30ff40", "fades": "", "chat": False, "title": "", "when": "when somebody enters", "spot": None}

        def drawn(name, *rows):
            (folder / f"{name}.json").write_text(json.dumps(about | {"id": name, "shows": list(rows)}), "utf-8")
            shot, said = self.page.show(name, 90, how="off")
            self.assertEqual(said, "")
            with Image.open(shot) as page:
                return page.convert("RGB")

        without = drawn("keep-81")
        for name, at, left, up in (("keep-82", "top left", True, True), ("keep-83", "bottom right", False, False)):
            seen = drawn(name, row | {"text": "An older one", "at": "middle"}, row | {"at": at})
            changed = ImageChops.difference(seen, without).convert("L").point(lambda v: 255 if v > 24 else 0)
            self.assertIsNotNone(changed.getbbox(), at)
            x0, y0, x1, y1 = changed.getbbox()
            self.assertTrue(x1 < seen.width / 2 if left else x0 > seen.width / 2, (at, changed.getbbox()))
            self.assertTrue(y1 < seen.height / 2 if up else y0 > seen.height / 2, (at, changed.getbbox()))
            red, green, blue = ImageStat.Stat(seen, changed).mean
            self.assertGreater(green, max(red, blue) + 20, at)  # with a dark edge around each letter
        bright = lambda page: ImageStat.Stat(page.convert("L").crop((0, page.height * 2 // 3, page.width, page.height))).mean[0]
        self.assertLess(bright(drawn("keep-84", row | {"how": "black", "at": "middle"})), bright(without) / 2)


if __name__ == "__main__":
    unittest.main()
