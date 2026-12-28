"""Tests of mobile mode: the pictures for the phone, their page, and what the agent is told. Without the game, a toolset, a window or a real browser"""
import contextlib
import http.client
import io
import json
import math
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import types
import unittest
from unittest import mock

import test_preview as pages  # first: it keeps the tests away from the user's own files
from nwn import FileMagic, GenderedLanguage, gff
from PIL import Image

import allowed
import aurora_mcp
import browser
import flags
import following
import phone

WEBP, JPEG = b"RIFF1234WEBP a sheet", b"\xff\xd8 a photo"
SHEET = {"name": "day", "kind": "around", "word": "Day", "frames": 2, "columns": 2, "rows": 1, "size": [576, 720], "tags": [{"n": 1, "at": [[0.5, 0.2], 0]}]}


class Shots(pages.Pages):
    """What a hidden page takes goes through both servers"""
    for name in [name for name in dir(pages.Pages) if name.startswith("test_")]:
        locals()[name] = None  # they run with the preview
    del name

    def test_both_servers_take_pictures_and_nothing_else(self):
        for command in self.servers():
            with self.subTest(command[-1][-12:]), self.running(command) as (server, url, lines):
                port, secret = int(url.split(":")[2].split("/")[0]), url.rstrip("/").rsplit("/", 1)[1]
                own = {"Origin": f"http://127.0.0.1:{port}"}
                send = lambda path, body, **more: self.ask(port, f"/{secret}/{path}", "POST", body, **(more or own))[0]
                self.assertEqual([send("album/one-1/day", WEBP), send("album/one-1/photo", JPEG)], [200, 200])
                self.assertEqual({path.name: path.read_bytes() for path in (self.folder / "albums").iterdir()}, {"one-1-day.webp": WEBP, "one-1-photo.jpg": JPEG})
                for path, body in (("album/one-1/day", b"<html>"), ("album/one-1/..%2fx", WEBP), ("album/one-1/", WEBP), ("album/one-1", WEBP), ("album/..%2f/day", WEBP), ("captured/one-1", b"no")):
                    self.assertGreaterEqual(send(path, body), 400, path)
                self.assertEqual(send("album/one-1/day", WEBP, Origin="http://evil.example"), 403)
                self.assertEqual(self.ask(port, f"/{secret}/albums/one-1-day.webp")[0], 404)
                self.assertEqual(self.ask(port, f"/{secret}/?camera")[0], 200)
                self.assertEqual(send("captured/one-1", b'{"id": 3}'), 200)
                heard = next(told for line in iter(lambda: next(lines), None) if "captured" in (told := json.loads(line)))
                self.assertEqual(heard, {"captured": {"id": 3}, "scene": "one-1"})
                self.assertEqual(len(list((self.folder / "albums").iterdir())), 2)
                shutil.rmtree(self.folder / "albums")


    def test_who_is_refused_hears_it(self):
        for command in self.servers():
            with self.subTest(command[-1][-12:]), self.running(command) as (server, url, lines):
                port, path = int(url.split(":")[2].split("/")[0]), "/" + url.rstrip("/").rsplit("/", 1)[1] + "/album/one-1/day"
                with socket.create_connection(("127.0.0.1", port), timeout=60) as line:
                    line.sendall(f"POST {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nOrigin: http://evil.example\r\nContent-Length: 60000\r\nConnection: close\r\n\r\n".encode() + b"x" * 60000)
                    time.sleep(0.4)  # a slow computer looks for the answer only now
                    self.assertIn(b" 403 ", line.recv(4096).split(b"\r\n")[0])


class Camera:
    """The pretend browser: it takes what it is told to, in no time"""
    def __init__(self, case, url, folder, gently):
        self.case, self.url, self.gently, self.dead, self.wishes = case, url, gently, None, []
        case.cameras.append(self)
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        port, secret = int(self.url.split(":")[2].split("/")[0]), self.url.split("/")[3]
        line = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
        send = lambda path, body: self.case.ask(port, f"/{secret}/{path}", "POST", body, Origin=f"http://127.0.0.1:{port}")
        with contextlib.suppress(OSError, http.client.HTTPException, AttributeError, ValueError):
            line.request("GET", f"/{secret}/news?camera")
            news = line.getresponse()
            while text := news.readline():
                if not text.startswith(b"data: ") or not (wish := json.loads(text[6:]).get("capture")):
                    continue
                self.wishes.append(wish)
                time.sleep(self.case.slow)
                told = {"id": wish["id"], "sheets": []}
                if self.case.breaks:
                    told["trouble"] = self.case.breaks
                else:
                    if wish["photo"]:
                        send(f"album/{wish['scene']}/photo", self.case.jpeg)
                    if wish["album"]:
                        send(f"album/{wish['scene']}/day", WEBP + b"x" * self.case.large)
                        told["sheets"] = [SHEET, {**SHEET, "name": "../bad"}, {**SHEET, "name": "lost"}]
                    told["flags"] = self.case.given
                send(f"captured/{wish['scene']}", json.dumps(told).encode())
        line.close()

    def poll(self):
        return self.dead

    def kill(self):
        self.dead = 1

    def wait(self, seconds):
        return self.dead


class Away(pages.Follows):
    """Mobile mode from the first save to the page"""
    for name in [name for name in dir(pages.Follows) if name.startswith("test_")]:
        locals()[name] = None
    del name
    ask, once = pages.Pages.ask, pages.Pages.once

    def setUp(self):
        super().setUp()
        self.cameras, self.given, self.slow, self.breaks, self.large = [], [pages.flag(1, (12, 14, 0), thing=0, auto=True)], 0, "", 0
        self.jpeg = JPEG
        self.enterContext(mock.patch.object(allowed, "WORKSPACE", self.dir / "workspace"))
        self.enterContext(mock.patch.object(browser, "hidden", lambda url, folder, gently: Camera(self, url, folder, gently)))
        self.enterContext(mock.patch.object(browser, "in_the_way", lambda: ""))
        self.enterContext(mock.patch.object(phone, "WAIT", 60))  # as soon as the picture is there it goes on, and beside a long check that takes more than two seconds
        self.enterContext(mock.patch.object(browser, "server", lambda folder: [sys.executable, str(pages.HERE.parent / "aurora_mcp" / "pageserver.py"), str(folder)]))
        self.page = browser.Browser(self.folder, opens=lambda url: self.fail("it opened a window"))
        self.follower = following.Follower(self.page)
        self.phone = phone.Phone(self.page, self.follower)
        self.addCleanup(self.page.close)
        self.addCleanup(setattr, flags, "numbering", False)
        self.phone.folder.parent.mkdir(exist_ok=True)

    def save(self, area=""):
        self.saves += 1
        self.follower.after(self.driver, area)
        return self.phone.news()

    def barrel(self, x):
        self.plan.place(self.area, [{"kind": "placeable", "what": "Barrel", "x": x, "y": 14}])

    def data(self):
        return json.loads(re.search(r'id="data">(.+?)</script>', (self.phone.folder / "index.html").read_text("utf-8"))[1])

    def test_each_change_comes_with_a_picture(self):
        self.assertEqual(self.save(), "")  # it is off, and nothing runs for it
        self.assertFalse(self.page.runs or self.cameras)
        self.assertIn("PHONE: file | words", self.phone.switch(True))
        self.assertTrue(self.cameras[0].url.endswith("/?camera"))
        self.assertEqual(self.save(), "")  # from now on it is known what is new
        self.barrel(12)
        said = self.save("Old Mill")
        path = self.phone.folder / re.search(r"([\w-]+\.jpg) \|", said)[1]
        self.assertEqual((said, path.read_bytes()), (f"\nPHONE: {path} | Old Mill: New: Barrel", JPEG))
        self.assertEqual(self.cameras[0].wishes[-1]["photo"], "news")
        self.assertEqual((self.save(), self.phone.news()), ("", ""))  # saved, but nothing is new
        self.assertEqual([one["words"] for one in self.data()["built"]], ["Old Mill: New: Barrel"])
        self.assertEqual(self.scene(self.page.scene)["flags"][0]["auto"], True)
        self.barrel(17)
        self.saves += 1
        self.follower.after(self.driver, "")
        self.assertEqual(self.phone.news(hurry=True), "")  # fast mode: only at the end
        self.assertIn("New: Barrel", self.phone.news())

    def test_a_slow_or_missing_picture_never_stops_the_work(self):
        self.phone.switch(True)
        self.save()
        self.slow = 0.6
        self.barrel(12)
        with mock.patch.object(phone, "WAIT", 0.1):
            self.assertIn("still being drawn", self.save())  # so it didn't wait for it
        self.assertIn("New: Barrel", self.phone.switch(True))  # asked for by hand
        self.slow, self.breaks = 0, "no light"
        self.barrel(17)
        self.assertEqual(self.save(), "\nPHONE: no picture of this step, no light")
        self.cameras[0].dead, self.breaks = 1, ""  # it ended by itself: another one is started
        self.barrel(22)
        self.assertIn("New: Barrel", self.save())
        self.assertEqual(len(self.cameras), 2)

    def test_what_is_new_in_the_palette_is_shown_too(self):
        self.phone.switch(True)
        self.save()
        fields = gff.Struct(0xFFFFFFFF, TemplateResRef=gff.ResRef("keg"), LocName=gff.CExoLocString(0xFFFFFFFF, {GenderedLanguage.from_id(0): "Royal Keg"}), Appearance=gff.Dword(1), Static=gff.Byte(1))
        self.plan.kept("keg.utp", fields, FileMagic("UTP "))
        self.assertIn("| New in the palette: Royal Keg", self.save())
        fields["Useable"] = gff.Byte(1)  # nobody sees that
        self.plan.kept("keg.utp", fields, FileMagic("UTP "))
        self.assertEqual(self.save(), "")
        fields["Appearance"] = gff.Dword(0)
        self.plan.kept("keg.utp", fields, FileMagic("UTP "))
        self.assertIn("| Changed: Royal Keg", self.save())

    def test_a_preview_becomes_a_page(self):
        self.phone.switch(True)
        on = self.stage()
        write = lambda title: on.written(title, {"title": title, "state": "preview", "number": 4, "things": [{"name": "Keg </script>", "at": [12, 14, 0]}], "facts": [["Size", "1 m", "#fff"]]})
        first, short = write("A Keg"), lambda scene: scene.rsplit("-", 1)[1]
        self.assertEqual(self.page.pages, 1)  # so nobody opens another one
        picture, text = self.phone.preview(first)
        self.assertEqual(picture, f"PHONE: {self.phone.folder / f'{short(first)}-photo.jpg'} | Preview 4: A Keg. Shall I make it like this?")
        self.assertIn(f"title 'Aurora preview': index.html, {short(first)}-{{photo.jpg, day.webp}}.", text)
        self.assertNotIn("Is it up", text)
        page = (self.phone.folder / "index.html").read_text("utf-8")
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        self.assertNotIn("{data}", page)
        [one] = self.data()["previews"]
        self.assertEqual((one["tags"], one["facts"], [sheet["file"] for sheet in one["sheets"]]), ([{"n": 1, "what": "Keg </script>"}], [["Size", "1 m"]], [f"{short(first)}-day.webp"]))
        flags.changed(self.folder, first, state="made")
        others = [write(f"Keg {n}") for n in range(phone.PREVIEWS)]
        text = [self.phone.preview(other)[1] for other in others][-1]
        self.assertIn(f"update the same artifact with only index.html, {short(others[-1])}-{{photo.jpg, day.webp}}, and remove {short(first)}-{{day.webp, photo.jpg}}.", text)
        self.assertEqual(len(self.data()["previews"]), phone.PREVIEWS)
        self.large = phone.MOST
        self.phone.preview(write("Large"))
        self.assertEqual([one["title"] for one in self.data()["previews"]], ["Large"])  # mobile data
        self.breaks = "no light"
        self.assertEqual(self.phone.preview(write("Dark")), ["PHONE: no picture, no light"])

    def test_a_preview_that_is_a_picture_itself_goes_as_it_is(self):
        """A loading screen: nobody has to draw it, on the page of a phone it lies like any other, and with an area it comes along"""
        self.phone.switch(True)
        on = self.stage()
        file, taken = on.flat(Image.new("RGB", (800, 256), "teal")), []
        first = on.written("loading", {"title": "Loading screen of Hall", "state": "preview", "number": 4, "read": [{"by": "Hall", "picture": file}]})
        with mock.patch.object(self.phone, "take", side_effect=lambda *given, wrapped=self.phone.take, **more: taken.append(given) or wrapped(*given, **more)):
            picture, text = self.phone.preview(first)
            self.assertEqual(taken, [])
            self.assertRegex(picture, r"^PHONE: .*-picture1\.jpg \| Preview 4: Loading screen of Hall\. Shall I make it like this\?$")
            self.phone.preview(on.written("hall", {"title": "Hall", "state": "preview", "number": 5, "things": [{"name": "Keg", "at": [12, 14, 0]}], "facts": [["Size", "1 m"], ["Loading screen", "", "", file, "wide"]]}))
            self.assertEqual(len(taken), 1)
        hall, alone = self.data()["previews"]
        self.assertEqual([(sheet["word"], sheet["size"]) for sheet in alone["sheets"]], [("Hall", [800, 256])])
        self.assertEqual(([sheet["name"] for sheet in hall["sheets"]], hall["sheets"][-1]["word"], hall["facts"]), (["day", "picture1"], "Loading screen", [["Size", "1 m"]]))
        self.assertTrue(all((self.phone.folder / sheet["file"]).is_file() for one in (hall, alone) for sheet in one["sheets"]))

    def test_what_somebody_has_with_them_is_a_picture_with_numbers(self):
        """Nobody can point at a place there, so each has a number, and below the places stands what lies in them"""
        self.phone.switch(True)
        on = self.stage()
        boots = {"at": [9, 4, 2, 2], "name": "Feet", "what": "Boots with Spurs", "told": ["Without magic", "Others see it only as the shins and feet"], "picture": on.flat(Image.new("RGBA", (64, 64), (230, 20, 20, 255)), clear=True)}
        plan = {"title": "What they wear", "wide": 11, "high": 6, "places": [{"at": [7, 0, 2, 2.4], "name": "Head", "told": ["Nothing is here."]}, boots]}
        self.phone.preview(on.written("tom", {"title": "Tom", "state": "preview", "number": 6, "things": [{"name": "Tom", "at": [0, 0, 0]}], "plan": plan}))
        sheet = self.data()["previews"][0]["sheets"][-1]
        self.assertEqual((sheet["word"], sheet["size"]), ("What they wear", [720, 450]))
        with Image.open(self.phone.folder / sheet["file"]) as page:
            feet, head, below = (page.convert("RGB").getpixel(at) for at in ((650, 330), (520, 80), (700, 440)))
            self.assertTrue(feet[0] > 200 > 60 > feet[1], feet)
            self.assertLess(max(*head, *below), 60)
            self.assertGreater(page.convert("L").crop((0, 390, 720, 450)).getextrema()[1], 180)  # its words

    def test_an_earlier_step_of_a_wish_is_nothing_to_compare_with(self):
        """Castle Dining Hall stood there twice, under the same number. What was tagged in the first picture still reaches the agent"""
        self.phone.switch(True)
        on, short = self.stage(), lambda scene: scene.rsplit("-", 1)[1]
        write = lambda title, number, code: on.written(code, {"title": title, "area": code, "state": "preview", "number": number, "things": [{"name": "Keg", "at": [12, 14, 0]}]})
        hall, folk, other, next_, last = write("Hall", 1, "hall"), write("2 people", 1, "folk"), write("Hall", 2, "hall2"), write("Hall", 1, "hall"), write("Hall", 1, "hall")
        for scene in (hall, folk, other, next_, last):
            self.phone.preview(scene)
        data = self.data()
        self.assertEqual([(one["number"], one["title"], one["scene"]) for one in data["previews"]], [(1, "Hall", last), (2, "Hall", other), (1, "2 people", folk)])
        self.assertEqual(data["older"], {next_: last, hall: last})
        self.assertFalse((self.phone.folder / f"{short(hall)}-day.webp").is_file() and f"{short(hall)}-day.webp" in self.phone.sent)
        with mock.patch.object(phone.phonetags, "put", lambda folder, some, entries, look: ([(scene, 4) for scene in sorted(entries)], [])):
            self.assertEqual(self.phone.tags(f"Phone tags {hall} | #4 Keg {{larger}} [day.0.5000.5000 1,2,3]")[0], [(scene, 4) for scene in sorted([hall, folk, other, next_, last])])

    def test_what_is_only_planned_has_a_small_picture_in_the_list(self):
        """There was an empty gray box beside its name"""
        self.phone.switch(True)
        scene = self.stage().written("hall", {"title": "Hall", "area": "hall", "state": "preview", "number": 1, "things": [{"name": "Keg", "at": [12, 14, 0]}]})
        switch = self.folder / "switch"
        switch.mkdir()
        (switch / "list.json").write_text(json.dumps({"module": "x.mod", "groups": [], "tabs": [], "rows": [["area:hall", 0, "Hall", "", 1, "", 1, "", ""], ["area:inn", 0, "Inn", "", 1, "", 0, "", ""], [f"scene:{scene}", 1, "Hall", "", 0, "", 1, "", ""]]}), "utf-8")
        phone.Image.new("RGB", (100, 80), "#806040").save(made := io.BytesIO(), "JPEG")
        self.jpeg = made.getvalue()
        self.phone.preview(scene)
        self.assertEqual([row[7] for row in self.data()["all"]["rows"]], [0, 0, -1])  # the previews come first
        with phone.Image.open(next(self.phone.folder.glob("all-*.webp"))) as sheet:
            self.assertGreater(sheet.convert("RGB").getpixel((60, 40))[0], 110)

    def test_back_at_the_pc_all_is_as_before(self):
        self.phone.switch(True)
        camera, scene = self.cameras[0], self.stage().written("Keg", {"title": "Keg", "things": [{"name": "Keg", "at": [0, 0, 0]}]})
        self.phone.preview(scene)
        self.assertEqual(self.scene(self.stage().written("Keg", {"title": "Keg", "things": [{"name": "Keg", "at": [0, 0, 0]}]}))["flags"][0]["n"], 1)  # the numbers stay while they are away
        self.assertIn("at the PC again", self.phone.switch(False))
        self.assertEqual((camera.dead, self.page.pages, self.phone.camera), (1, 0, None))
        self.assertNotIn("flags", self.scene(self.stage().written("Keg", {"title": "Keg", "things": [{"name": "Keg", "at": [0, 0, 0]}]})))
        self.barrel(12)
        self.assertEqual(self.save(), "")

    def test_without_a_browser_it_says_so(self):
        with mock.patch.object(browser, "hidden", lambda *_, **__: None):
            self.assertIn("so there are no pictures.", self.phone.switch(True))
            self.assertIn("PHONE: no picture, No browser", self.phone.preview("x")[0])
        with mock.patch.object(browser, "in_the_way", lambda: "a game is running"):
            self.assertNotIn("so there are no", self.phone.switch(True))
        self.assertTrue(self.cameras[0].gently)

    def test_a_browser_that_hangs_as_it_starts_gets_a_second_try(self):
        """Seen beside a long check: it never came, and the picture was missing though nothing was wrong with it"""
        hangs = lambda: mock.Mock(poll=lambda: None)  # it runs, and never asks for the page
        for tries, works in (([hangs], True), ([hangs, hangs], False)):
            with self.subTest(works=works), mock.patch.object(phone, "PATIENCE", (0.3, 5 if works else 0.3)), \
                    mock.patch.object(browser, "hidden", lambda *way, **how: tries.pop()() if tries else Camera(self, *way, **how)):
                self.assertEqual(self.phone.start(), "" if works else "The hidden browser that takes the pictures did not start")
                self.assertEqual((tries, bool(self.phone.camera)), ([], works))
                self.phone.stop()

    def test_what_a_phone_cannot_show_is_said(self):
        self.phone.switch(True)
        talk, sound = (self.stage().written("Ann", {"title": "Ann", **more}) for more in ({"read": [{"text": "Hello"}]}, {"sounds": [{"name": "Crow"}]}))
        said = self.phone.preview(talk)
        self.assertIn('Ann can be read on the page for the phone: under "Everything in your module"', said[0])
        self.assertIn("PHONE PAGE", said[1])
        self.assertEqual(self.phone.preview(sound), [f"PHONE: {phone.SILENT}"])
        self.assertFalse(any(wish["album"] for camera in self.cameras for wish in camera.wishes))
        with mock.patch.multiple(aurora_mcp, phone=self.phone, page=mock.Mock(show=lambda *_, **__: (None, "")), stage_for=mock.Mock(), dry=None):
            self.assertEqual(aurora_mcp.played("Crows", []), [phone.SILENT])
            self.phone.on = False
            self.assertIn("The page plays them", aurora_mcp.played("Crows", [])[0])

    def test_numbers_have_names(self):
        scene = {"area": "", "things": [{"name": "Olga"}], "flags": [pages.flag(1, (0, 0, 1.7), part=["head_g"], thing=0), pages.flag(2, (0, 0, 1), thing=0, words="too dark")], "places": []}
        self.assertEqual(phone.names_of(scene), [{"n": 1, "what": "Head"}, {"n": 2, "what": "Olga", "words": "too dark"}])
        self.assertEqual(phone.names_of({**scene, "area": "hall"})[0]["what"], "Olga")
        self.assertEqual(phone.names_of({"flags": [pages.flag(3, (5, 5, 0))], "places": [[0, 0, 10, 10, "Inn", "1 x 1"]]}), [{"n": 3, "what": "Inn"}])


class Walks(unittest.TestCase):
    def walker(self, free, wide=3, high=3):
        return types.SimpleNamespace(width=wide, height=high, free=lambda x, y, room: free(x, y), up=lambda x, y, free=False: 1.0, nearest=lambda x, y, reach: next(((a, b) for a, b in ((x, y), (15, 15)) if free(a, b)), None))

    def test_a_walk_goes_round_a_wall_to_the_far_end(self):
        wall = lambda x, y: 0 < x < 30 and 0 < y < 30 and not (14 < y < 16 and x < 25)
        way = phone.way_through(self.walker(wall))
        self.assertTrue(not any(14.4 < y < 15.6 and x < 24.6 for x, y, *_ in way))
        self.assertLess(way[0][1], 3)
        self.assertGreater(way[-1][1], 25)
        self.assertGreater(max(x for x, *_ in way), 24)
        self.assertLessEqual(len(way), phone.STEPS + phone.ROUND)
        self.assertEqual({one[2] for one in way}, {1.0})
        self.assertEqual(len({tuple(one[:2]) for one in way[-phone.ROUND:]}), 1)  # a look around at the end

    def test_a_walk_goes_to_what_is_worth_seeing_and_looks_at_it(self):
        """It began behind two barrels of the kitchen and went along a bare wall, and the thrones were in none of its pictures"""
        way = phone.way_through(self.walker(lambda x, y: 0 < x < 30 and 0 < y < 30), (15, 28), [(5, 15), (25, 4)])
        looks = lambda one, at: abs((math.degrees(math.atan2(one[0] - at[0], at[1] - one[1])) - one[3] + 180) % 360 - 180) < 1
        self.assertLess(math.dist(way[0][:2], (15, 28)), 1)
        self.assertTrue(looks(way[0], (25, 4)))  # who comes in sees what the room is about
        self.assertTrue(any(looks(one, (5, 15)) for one in way))
        last = way[-phone.ROUND]
        self.assertTrue(phone.BEFORE[0] <= math.dist(last[:2], (25, 4)) <= phone.BEFORE[1] and looks(last, (25, 4)), last)
        self.assertTrue(min(math.dist(one[:2], (5, 15)) for one in way) <= phone.BEFORE[1])
        self.assertTrue(all(math.dist(one[:2], at) > 2 for one in way for at in ((5, 15), (25, 4))))  # not through them

    def test_in_a_closet_one_only_looks_around(self):
        self.assertEqual(len(phone.way_through(self.walker(lambda x, y: 14.6 < x < 15.4 and 14.6 < y < 15.4))), phone.ROUND)
        self.assertEqual(phone.way_through(self.walker(lambda x, y: False)), [])


class Told(pages.Tried):
    def test_the_tools_know_that_nobody_sits_at_the_pc(self):
        shown, sent = [], []
        page = mock.Mock(show=lambda scene, how="browser": shown.append(how) or (None, ""), answer=lambda seconds: self.fail("it waited for a page that nobody sees"))
        away = types.SimpleNamespace(on=True, preview=lambda scene: sent.append(scene) or ["PHONE: a.jpg | A"], news=lambda hurry: f"\nhurry {hurry}")
        with mock.patch.multiple(aurora_mcp, page=page, phone=away, seen_words=lambda *_: ("a-1", "A", ["A thing"], []), module_haks=lambda: []):
            self.assertIn("A thing\nPHONE: a.jpg | A", self.call("preview", what="Barrel", wait=30)[1])
            self.desk.fast = True
            self.assertNotIn("PHONE", self.call("preview", what="Barrel")[1])
        self.assertEqual((shown, sent), (["", ""], ["a-1"]))

    def test_the_page_is_whole_and_asks_nobody(self):
        text = phone.whole()
        self.assertRegex(text, r'(?s)^<!DOCTYPE html>.*<title>Aurora preview</title>\s*<meta name="claude:search" content="[^"]{80,600}">')
        self.assertIsNone(re.search(r"https?://|\balert\(|\bprint\(|fetch\(|download=", text))
        self.assertGreaterEqual(min(float(size) for size in re.findall(r"font-size: (\d+)px", text)), 13)
        if node := shutil.which("node"):
            script = self.dir / "page.js"
            script.write_text(re.findall(r"(?s)<script>(.*?)</script>", text)[-1], "utf-8")
            got = subprocess.run([node, "--check", str(script)], capture_output=True, text=True, creationflags=browser.NO_WINDOW)
            self.assertEqual((got.returncode, got.stderr), (0, ""))


if __name__ == "__main__":
    unittest.main()
