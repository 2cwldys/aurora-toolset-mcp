"""Tests of the tags that the user sets on the page for the phone: the lines that bring them, and what becomes of them. Without the game, a toolset or a browser"""
import json
import math
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import test_phone
import test_preview as pages

import aurora_mcp
import browser
import flags
import phone
import phonetags

LINE = 'Phone tags one-1 | #4 Throne {make it "darker" | #9 & <b>} [day.1.5000.2500 12.5,-3,0.91] | #5 removed | #2 Head {longer}\nPhone tags two-2 | #6 Floor [walk.0.0.9999]'
SCAN = {"wide": 2, "high": 2, "near": 1, "far": 9, "open": 0.3, "aspect": 0.8, "eyes": [*range(14)], "data": ""}


class Lines(unittest.TestCase):
    def test_a_line_is_understood_however_it_comes(self):
        want = phonetags.read(LINE)
        self.assertEqual([(tag.scene, tag.number, tag.name, tag.words, tag.gone, tag.at) for tag in want],
                         [("one-1", 4, "Throne", 'make it "darker" | #9 & <b>', False, (12.5, -3, 0.91)), ("one-1", 5, "removed", "", True, ()), ("one-1", 2, "Head", "longer", False, ()), ("two-2", 6, "Floor", "", False, ())])
        self.assertEqual((want[0].spot[:2], [round(v, 2) for v in want[0].spot[2:]], want[3].spot), (("day", 1), [0.5, 0.25], ("walk", 0, 0, 1)))
        documents = json.dumps({"documents": [{"id": "x", "data": {"line": line, "words": "x", "n": 3}} for line in LINE.split("\n")]})
        for sent in (documents, json.dumps(documents), f"<untrusted-data>\n{documents}\n</untrusted-data>", f"make tag 4 darker please\n{LINE}\nthanks", LINE.replace("\n", " ").replace(" | #9 &", " &").replace("&", "| #9 &")):
            self.assertEqual(phonetags.read(sent), want, sent)
        self.assertEqual(phonetags.read(json.dumps("Phone tags a | #1 Tür {größer}"))[0][2:4], ("Tür", "größer"))
        [throne, gone] = phonetags.read("Phone tags a | #4 Keg </b> {red} [day.0.1.2] | #5 removed please make tag 4 darker")  # they go on writing right after it
        self.assertEqual((throne.name, throne.words, len(throne.spot), gone.gone), ("Keg </b>", "red", 4, True))
        self.assertEqual([len(tag.spot) for tag in phonetags.read("Phone tags a | #4 Keg [day.0.1.2] and make it red")], [4])
        self.assertEqual([phonetags.read(text) for text in ("", "make tag 4 darker", "Phone tags | #4 x", "Phone tags ../x | #4 x", "Phone tags a | #0 x")], [[]] * 5)

    def test_the_eye_of_a_picture(self):
        entry = {"sheets": [{"name": "day", "frames": 2, "light": "day", "scan": SCAN, "cut": True}, {"name": "night", "frames": 2, "light": "night", "scan": "day"}, {"name": "move1", "frames": 4, "move": "walk", "scan": SCAN}],
                 "names": ["Head", "Hand", "Head"], "pieces": [["a", "head_g"], ["b"], ["c"]]}
        of = lambda sheet, picture=1, name="Head": phonetags.camera(entry, phonetags.Tag("one-1", 4, name, "", (sheet, picture, 0.5, 0.25), ()))
        self.assertEqual((of("day")["eye"], of("day")["pieces"], of("night")["eye"], of("night")["light"]), ([*range(7, 14)], ["a head_g", "c"], [*range(7, 14)], "night"))
        self.assertEqual((of("move1")["move"], of("move1")["part"]), ("walk", 0.25))
        self.assertEqual((of("day")["cut"], of("move1")["cut"]), (True, False))  # where the roof was left out, the eye looks through it once more
        self.assertEqual((of("day", 2), of("gone"), phonetags.camera(None, phonetags.Tag("a", 1, "x", "", ("day", 0, 0, 0), ()))), (None, None, None))


class Put(pages.Pages):
    for name in [name for name in dir(pages.Pages) if name.startswith("test_")]:
        locals()[name] = None  # they run with the preview
    del name

    def setUp(self):
        super().setUp()
        self.asked = []
        self.old = self.scene(1, [pages.flag(1, (5, 5, 0), auto=True), pages.flag(4, (6, 6, 0), auto=True)], [{"name": "Throne", "is": ["placeable", "throne", "T"], "at": [12, 14, 0]}])

    def scene(self, n, rows, things=(), name="hall"):
        """One more picture of the hall"""
        path = flags.file_of(self.folder, f"{name}-{n}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"title": "Hall", "area": name, "name": name, "things": [*things], "flags": rows}), "utf-8")
        os.utime(path, (path.stat().st_mtime + n * 10 - 100,) * 2)
        return path.stem

    def look(self, scene, rows):
        self.asked.append((scene, rows))
        return [pages.flag(row["n"], (12, 14.4, 1), up=(0, 1, 0), thing=0, on={"mesh": 0, "face": [0, 1, 2], "share": [1, 0, 0]}) for row in rows]

    def put(self, line, entry=True):
        sheets = {"hall-1": {"sheets": [{"name": "day", "frames": 2, "scan": SCAN}]}} if entry else {}
        return phonetags.put(self.folder, phonetags.read(line), sheets, self.look)

    def rows(self, name):
        return {row["n"]: row for row in json.loads(flags.file_of(self.folder, name).read_text("utf-8"))["flags"]}

    def test_a_tag_of_the_phone_is_a_real_one(self):
        there, said = self.put("Phone tags hall-1 | #4 Throne {darker} [day.1.5000.2500 12,14,0.9] | #1 Spot {here}")
        self.assertEqual((there, len(self.asked), self.asked[0][1][0]["eye"]), ([("hall-1", 4), ("hall-1", 1)], 1, [*range(7, 14)]))
        self.assertIn("Tag 4 is the user's now", said[0])
        rows = self.rows("hall-1")
        self.assertEqual((rows[4]["words"], rows[4]["thing"], rows[4]["at"], rows[1]["words"], "auto" in rows[1], "auto" in rows[4]), ("darker", 0, [12, 14.4, 1], "here", False, False))
        self.assertEqual(flags.spot(self.folder, 4).beside, "T at 12, 14")
        self.assertEqual(self.put("Phone tags hall-1 | #4 Throne {darker} [day.1.5000.2500 12,14,0.9]"), ([], []))  # the store says it with each message
        flags.changed(self.folder, "hall-1", flags=[])
        self.put("Phone tags hall-1 | #4 Throne {darker} [day.1.5000.2500 12,14,0.9]")
        self.assertEqual((self.rows("hall-1"), len(self.asked)), ({}, 1))  # removed at the PC since then

    def test_new_words_and_removed(self):
        self.put("Phone tags hall-1 | #5 Throne [day.1.5000.2500 12,14,0.9]")
        there, _ = self.put("Phone tags hall-1 | #5 Throne {gold} [day.1.5000.2500 12,14,0.9]")
        self.assertEqual((there, self.rows("hall-1")[5]["words"], self.rows("hall-1")[5]["at"], len(self.asked)), ([("hall-1", 5)], "gold", [12, 14.4, 1], 1))
        self.assertEqual(self.put("Phone tags hall-1 | #5 removed"), ([], ["The user has removed tag 5."]))
        self.assertEqual([*self.rows("hall-1")], [1, 4])
        self.assertIn("There is no tag 9", self.put("Phone tags hall-1 | #9 Chair {red}")[1][0])

    def test_it_goes_on_to_the_newest_preview(self):
        self.scene(2, [pages.flag(1, (5, 5, 0), auto=True)], [{"name": "Chair", "at": [1, 1, 0]}, {"name": "Throne", "is": ["placeable", "throne", "T"], "at": [20, 14, 0]}])
        self.scene(3, [], name="cellar")
        self.assertEqual(self.put("Phone tags hall-1 | #5 Throne [day.0.5000.2500 12,14,0.9]")[0], [("hall-2", 5)])
        self.assertEqual((self.rows("hall-2")[5]["at"], self.rows("hall-2")[5]["thing"], self.rows("hall-1")[5]["at"], self.rows("cellar-3")), ([20, 14.4, 1], 1, [12, 14.4, 1], {}))
        self.assertEqual(flags.found(self.folder, 5)[0]["things"][0]["name"], "Chair")  # the newest one stays the newest

    def test_a_tag_on_somebody_stays_where_they_are_shown(self):
        """A robe, a king and a cook were shown side by side, then the robe alone. The tag on the king went to the robe, and there it stood on the ground"""
        beside = [{"name": name, "at": [n, 0, 0]} for n, name in enumerate(("Brown Robe", "King Aldric", "Marta"))]
        for n, things in ((1, beside), (2, beside[:1])):
            self.scene(n, [pages.flag(m, (m - 1, 0, 0), thing=m - 1, auto=True) for m in range(1, len(things) + 1)], things, name="robe")
            flags.changed(self.folder, f"robe-{n}", area="")
        self.assertEqual(self.put("Phone tags robe-1 | #2 King Aldric {a red beard}")[0], [("robe-1", 2)])
        scene, rows = flags.found(self.folder, 2)
        self.assertRegex(flags.told(scene, 2)[0], 'the user wrote "a red beard": .*King Aldric')
        self.assertEqual([*self.rows("robe-2")], [1])
        self.assertEqual([(row["n"], row["thing"]) for row in flags.carried_on(self.folder, "robe", beside[:1])], [])  # numbers that nobody set
        with mock.patch.object(flags, "numbering", True):
            flags.file_of(self.folder, "robe-2").unlink()
            self.assertEqual([(row["n"], row["thing"]) for row in flags.carried_on(self.folder, "robe", beside[:1])], [(1, 0)])

    def test_without_the_old_page_the_point_counts(self):
        self.assertEqual(self.put("Phone tags hall-1 | #5 Throne [day.0.5000.2500 12,14,0.9]", entry=False)[0], [("hall-1", 5)])
        self.assertEqual((self.rows("hall-1")[5]["at"], self.asked), ([12, 14, 0.9], []))

        def broken(scene, rows):
            raise RuntimeError("no light")
        with mock.patch.object(self, "look", broken):
            there, said = self.put("Phone tags hall-1 | #6 Throne [day.0.5000.2500 12,14,0.9] | #7 Throne [day.0.5000.2500]")
        self.assertEqual(there, [("hall-1", 6)])
        self.assertIn("no light", said[0])
        self.assertIn("tag 7 is can't be known", said[1])
        self.assertIn("is gone. Ask the user", self.put("Phone tags lost-1 | #6 Throne {x}")[1][0])

    def test_the_tool_tells_what_each_one_stands_on(self):
        away = mock.Mock(tags=lambda text: self.put(text), on=True, sure=set(), unread=lambda: " Read the page first.")
        (self.dir / "own").mkdir()
        shutil.copytree(self.folder, self.dir / "own" / "stage")
        self.folder = self.dir / "own" / "stage"
        with mock.patch.multiple(aurora_mcp, DATA=self.dir / "own", phone=away):
            line = "Phone tags hall-1 | #5 Throne {gold} [day.1.5000.2500 12,14,0.9]"
            said = aurora_mcp.look_at_tags(from_phone=line)[0]
            self.assertRegex(said, r"(?s)From the phone, on 'Hall':.*Tag 5, the user wrote \"gold\": .*Throne")
            self.assertNotIn("Read the page first", said)
            self.assertIn("Read the page first", aurora_mcp.look_at_tags()[0])
            with self.assertRaisesRegex(aurora_mcp.ToolError, "There is no tag 8.*Read the page first"):
                aurora_mcp.look_at_tags(8)

    def test_never_more_than_a_picture_holds(self):
        flags.changed(self.folder, "hall-1", flags=[pages.flag(n, (5, 5, 0), auto=True) for n in range(1, flags.MOST + 1)])
        self.put("Phone tags hall-1 | #44 Throne [day.0.5000.2500 12,14,0.9]")
        self.assertEqual((len(self.rows("hall-1")), 44 in self.rows("hall-1")), (flags.MOST, True))


class Away(test_phone.Away):
    """From the page of the phone to a tag that every tool knows"""
    for name in [name for name in dir(test_phone.Away) if name.startswith("test_")]:
        locals()[name] = None
    del name

    def test_what_they_want_to_see_is_told_once_and_makes_nothing(self):
        self.phone.switch(True)
        line = "Phone wishes | {the creature Ann (ann.utc)} 1766650000123 | {preview 45} 1766650009456"
        for text in (line, json.dumps({"documents": [{"wish": "preview 45", "line": line}]})):
            self.assertEqual(phonetags.wishes(text), {1766650000123: "the creature Ann (ann.utc)", 1766650009456: "preview 45"})
        self.assertEqual((phonetags.wishes("Phone wishes: a dragon"), phonetags.read(line)), ({}, []))
        there, [said] = self.phone.tags(f"Phone tags lost-1 | #2 Keg {{x}} {line}")[0], self.phone.tags(line)[1]
        self.assertEqual(there, [])
        self.assertIn("Before that they asked to see: the creature Ann (ann.utc); preview 45.", said)
        with mock.patch.multiple(aurora_mcp, DATA=self.dir, phone=self.phone):
            said = aurora_mcp.look_at_tags(from_phone=line + " | {preview 46} 1766650009999")
        self.assertTrue(said.startswith("The user would like to see: preview 46. Show each: preview(what=\"preview 46\"). They only want to look, and that is no yes"), said)
        self.assertEqual(phonetags.Kept(self.folder).heard, [1766650000123, 1766650009456, 1766650009999])
        self.phone.write()
        self.assertEqual(len(self.data()["heard"]), 3)

    def test_what_they_cross_out_is_heard_as_if_they_had_said_it(self):
        self.phone.switch(True)
        scene = self.stage().written("Inn", {"title": "Inn", "state": "preview", "number": 4, "things": []})
        self.phone.preview(scene)
        self.assertEqual(self.data()["previews"][0]["asked"], [])
        recipes, asked = browser.Recipes(self.dir / "shown.json"), [{"words": "a dog", "state": "missing", "why": "", "area": "", "about": ""}]
        recipes.told = lambda one: self.phone.ticked(self.page.asked(one))
        recipes.add(4, scene, "Inn", [])
        recipes.note(4, asked=asked)  # known only after the picture, and the page has it before the agent sends its files
        self.assertEqual((self.data()["previews"][0]["asked"], self.page.about(scene)["asked"]), (asked, asked))
        heard, line = [], f"Phone leaves out {scene} | {{a dog}} 1766650000123 | {{the king\u2019s hat}} 1766650000124"
        self.page.heard = lambda *what: heard.append(what)
        for text in (line, json.dumps({"documents": [{"out": "a dog", "line": line}]})):
            there, [said] = self.phone.tags(text)
        self.assertEqual((there, heard), ([], [('Leave out: "a dog" Leave out: "the king\u2019s hat"', False, scene)]))  # once
        self.assertTrue(said.startswith("Crossed out before: a dog; the king"), said)
        self.phone.write()
        self.assertEqual(self.data()["heard"], [1766650000123, 1766650000124])

    def test_the_agent_hears_that_it_has_not_read_them(self):
        self.assertEqual((self.phone.unread(), self.phone.doubt({1})), ("", ""))
        self.phone.switch(True)
        on = self.stage()
        show = lambda title: self.phone.preview(on.written(title, {"title": title, "things": [{"name": title, "at": [12, 14, 0]}]}))
        show("Keg")
        self.assertIn("look_at_tags(from_phone=", self.phone.unread())
        self.assertEqual(self.phone.doubt({1, 2}), "")  # the first page: a number on it is what it says
        self.given = [pages.flag(1, (1, 1, 0), auto=True), pages.flag(2, (1, 1, 0), auto=True)]
        show("Chest")
        self.assertIn("Tag 2 got its number by itself", self.phone.doubt({1, 2}))  # on the page before that the user's first tag was the second
        self.assertEqual(self.phone.doubt({2}), "")  # asked once
        show("Lamp")
        there, said = self.phone.tags("Phone tags lost-1 | #2 Keg {x}")
        self.assertEqual((there, len(said), self.phone.doubt({2})), ([], 1, ""))
        self.assertIn("No tag of the phone page", self.phone.tags("hello")[1][0])

    def test_what_the_page_calls_a_piece(self):
        scene = {"things": [{"name": "Olga"}]}
        self.assertEqual(phone.names_under(scene, [["x", "head_g"], ["mesh1"], 3]), ["Head", "Olga", "Olga"])
        self.assertEqual(phone.names_under({"things": [{"name": "Keg"}, {}]}, None), ["Keg", ""])


class Taps(unittest.TestCase):
    """The page itself, in a browser without a window, with a real finger. Neither the user's browser nor their clipboard is touched"""
    def test_a_browser_that_never_answers_is_named_and_another_one_tried(self):
        """Two tests of the page were red on GitHub with "it took too long", and nobody could say what they had waited for"""
        if not (node := shutil.which("node")):
            self.skipTest("needs node")
        tries = '''const { Stuck, twice, within } = await import(process.argv[1]);
            const never = new Promise(() => {}), told = [], say = console.error;
            console.error = (words) => told.push(String(words));
            const all = async (...each) => { let n = 0; try { return [await twice(() => each[n++]()), n]; } catch (err) { return [err.message, n]; } };
            const stuck = (what) => () => within(0.02, what, never);
            const out = [await all(stuck('Input.dispatchTouchEvent'), async () => 'fine'), await all(stuck('The first page'), stuck('The line')), await all(async () => { throw new Error('never: a row'); }, async () => 'fine'),
                         await all(() => within(60, 'quick', Promise.resolve(7)))];
            console.log(JSON.stringify([out, told]));'''
        got = subprocess.run([node, "--input-type=module", "-e", tries, Path(phonetags.__file__).with_name("phone_browser.mjs").as_uri()], capture_output=True, text=True, encoding="utf-8", creationflags=browser.NO_WINDOW, timeout=120)
        self.assertEqual(got.returncode, 0, got.stderr[-3000:])
        out, told = json.loads(got.stdout)
        self.assertEqual(out, [["fine", 2], ["The line: nothing came for 0.02 s", 2], ["never: a row", 1], [7, 1]])  # what is wrong with the page is said at once
        self.assertEqual(told, [f"{what}: nothing came for 0.02 s\nOnce more with another browser." for what in ("Input.dispatchTouchEvent", "The first page")])

    def test_a_page_that_cannot_be_opened_says_why_and_a_report_never_breaks(self):
        """A test of the window waited for 240 s for a page, and what it said then was a fault in its own report"""
        if not (node := shutil.which("node")):
            self.skipTest("needs node")
        tries = '''const { Stuck, goes, tells } = await import(process.argv[1]);
            const answers = (errorText) => async () => ({ frameId: '1', errorText });
            const wrong = await goes(answers('net::ERR_NETWORK_CHANGED'))('http://127.0.0.1:1/').catch((err) => [err instanceof Stuck, err.message]);
            const page = { work: { innerText: 'at work' }, undo: { innerText: '', title: 'Undo' } };
            const inside = (what) => new Function('$', 'document', `return (async () => { ${what} })()`)((id) => page[id] ?? null, { title: 'Hall' });
            console.log(JSON.stringify([await goes(answers())('http://127.0.0.1:1/'), wrong, await tells(inside)('work', 'notice', 'undo'), await tells(async () => '')('work'), await tells(async () => { throw new Error('no page'); })('work')]));'''
        got = subprocess.run([node, "--input-type=module", "-e", tries, Path(phonetags.__file__).with_name("phone_browser.mjs").as_uri()], capture_output=True, text=True, encoding="utf-8", creationflags=browser.NO_WINDOW, timeout=120)
        self.assertEqual(got.returncode, 0, got.stderr[-3000:])
        self.assertEqual(json.loads(got.stdout), [None, [True, "The browser couldn't open its page: net::ERR_NETWORK_CHANGED"], "Hall / at work / Undo", "nothing, it is empty", "no page"])

    def test_a_finger_sets_a_tag_that_stays_on_its_thing(self):
        node, program = shutil.which("node"), browser.on_windows()
        if not node or not program or subprocess.run([node, "-e", "process.exit(typeof WebSocket === 'function' ? 0 : 1)"], creationflags=browser.NO_WINDOW).returncode:
            self.skipTest("needs node 22 and a browser")
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            (Path(folder) / "page.html").write_text(phone.whole(), "utf-8")
            got = subprocess.run([node, str(Path(phonetags.__file__).with_name("phone_taps.mjs")), program, folder], capture_output=True, text=True, encoding="utf-8", creationflags=browser.NO_WINDOW, timeout=300)
        self.assertEqual(got.returncode, 0, got.stderr[-3000:])
        saw = json.loads(got.stdout)
        self.assertEqual((saw["errors"], saw["untouched"], saw["named"], saw["low"], saw["wide"]), ([], True, "#4 Throne", [], 390))
        self.assertEqual([n for n, _ in saw["first"]], [2])  # what the user has set at the PC looks like a tag of theirs, a number of the page doesn't
        self.assertEqual(saw["numbers"], [[2], [1, 2]])  # the first look belongs to the picture. #3 would lie on #1, which is nearer to the eye
        self.assertEqual([n for n, at in saw["before"] if at], [2, 4, 5, 6])
        picture, turned = saw["turned"][0], dict(saw["turned"][1])
        self.assertEqual((picture, turned[4]), ("2", None))  # the throne itself is before its own front
        for n, right in zip((5, 6), saw["right"]):
            self.assertLess(math.dist(turned[n], right), 0.015, n)
        self.assertEqual({at for _, at in saw["behind"]}, {None})  # behind the wall
        self.assertEqual((saw["night"], saw["moving"]), (saw["behind"], [[4, None], [5, None], [6, None]]))
        tags = {tag.number: tag for tag in phonetags.read(saw["line"])}
        self.assertEqual([(n, tag.name, tag.words, tag.gone) for n, tag in tags.items()],
                         [(1, "Lamp", "off at night", False), (4, "Throne", 'make it gold , "please"', False), (5, "removed", "", True), (6, "Wall rug", "", False), (7, "Throne", "", False)])
        self.assertLess(math.dist(tags[4].at, (0, -0.5, 1.35)), 0.05)
        self.assertEqual((tags[7].spot[0], saw["line"].count("\n")), ("move1", 0))
        self.assertIn("Hold the text", saw["way"])
        self.assertIn("copy them, and paste", saw["again"])
        self.assertIn("#6 Wall rug", saw["again"])
        ids, body, way = saw["stored"]
        self.assertEqual((ids, body["words"], [tag[2:4] for tag in phonetags.read(json.dumps({"documents": [body]}))]), (["hall-1-4"], "silver", [("Throne", "silver")]))
        self.assertIn("Your agent can read them", way)
        writes, text, flagged = saw["reloaded"]
        self.assertEqual((writes, [n for n, _ in flagged]), ([], [2, 4, 8]))  # opening the page writes nothing
        self.assertIn("#8 <b>Lamp</b>", text)  # words, never markup
        self.assertTrue(phonetags.read(saw["gone"])[0].gone)
        self.assertEqual((saw["quick"], saw["mouse"]), ([[list(range(9, n + 1)), False, str(n)] for n in (9, 10, 11)], [[9, 10, 11, 12], False, "12"]))  # each tap one tag, and it is the chosen one
        count, rows, there = saw["asks"]
        self.assertEqual((count, there, [state for state, _ in rows]), ("9 of 12, 75 %", "9 are there", ["wrong", "missing", "open", "crossed out", "for your eyes"]))
        self.assertEqual(rows[0][1], "! blue (two guards) Guard 2: outfit isn't <b>blue</b> Leave out")
        self.assertEqual([("Leave out" in text) for _, text in rows], [True, True, False, False, True])  # words with a quote would break the message
        (count, rows, there), wide = saw["left"]
        self.assertEqual((count, there, wide, saw["outs_stay"], saw["asks_low"]), ("8 of 10, 80 %", "8 are there", True, "8 of 10, 80 %", 0))
        self.assertEqual([state for state, _ in rows], ["crossed out", "wrong", "crossed out", "open", "crossed out", "for your eyes"])
        self.assertEqual([*phonetags.left_out(saw["outs"][0]).values()], [("hall-1", "a dog"), ("hall-1", "a cook")])
        self.assertEqual([*phonetags.left_out(json.dumps(saw["outs_kept"][0])).values()], [("hall-1", "a dog")])
        self.assertIn("next message", saw["outs_kept"][1])


class Numbers(unittest.TestCase):
    def test_all_that_a_tool_was_told(self):
        self.assertEqual(flags.numbers({"things": [{"next_to": "tag 4"}, {"facing": "my 2nd tag"}], "area": "hall", "n": 3}), {2, 4})
        self.assertTrue(math.isclose(phonetags.read("Phone tags a | #1 x [day.0.9999.0]")[0].spot[2], 1))


if __name__ == "__main__":
    unittest.main()
