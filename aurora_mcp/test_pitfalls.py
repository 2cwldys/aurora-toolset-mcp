"""Tests of what happens when the toolset stumbles: its faults understood, looked up and kept in mind, a new start when it is damaged, and copies so that nothing gets
lost. Without the game, the internet, a toolset or a window"""
import asyncio
import io
import json
import os
import struct
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import test_harness as base  # first: it keeps the tests away from the user's own files
from mcp.client import Client
from nwn import gff
from PIL import Image

import allowed
import aurora_mcp
import background
import copies
import driver
import gamepictures
import health
import online
import hakbox
import pitfalls
import popups
import rulebook

VIOLATION = "Access violation at address {} in module 'nwtoolset.exe'. Read of address {}."
START = VIOLATION.format("00A8E844", "00000058")
CLICK = {"x": 300, "y": 200, "button": "left", "count": 1, "held": None}


def program(windows, day=0):
    """A small made-up program with the tables that Borland's tools write. windows: {class: {function: address}}"""
    base_, there, here, body, records = 0x400000, 0x1000, 0x200, bytearray(b"\0" * 64), []
    for window, functions in windows.items():
        table = len(body)
        body += struct.pack("<H", len(functions))
        for name, address in functions.items():
            body += struct.pack("<HIB", 7 + len(name), address, len(name)) + name.encode()
        title = len(body)
        body += bytes([len(window)]) + window.encode() + b"\0" * 8
        records.append((table, title))
    for table, title in records:
        body += struct.pack("<3I", base_ + there + table, 0, base_ + there + title)
    body += b"\0" * 64
    head = bytearray(here)
    struct.pack_into("<I", head, 0x3C, 0x80)
    head[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<HHI", head, 0x84, 0x14C, 1, day)
    struct.pack_into("<H", head, 0x80 + 20, 0xE0)
    struct.pack_into("<I", head, 0x80 + 52, base_)
    struct.pack_into("<4I", head, 0x80 + 24 + 0xE0 + 8, 0x10000, there, len(body), here)
    return bytes(head + body)


def issue(number, title, body="", closed=None):
    return {"number": number, "title": title, "body": body, "closed_at": closed, "html_url": "https://example.com/not-this"}


class Web:
    """Stands in for the internet, and remembers what was asked"""
    def __init__(self, **answers):
        self.answers, self.asked = answers, []

    def __call__(self, url):
        self.asked.append(url)
        kind = "comments" if "/comments" in url else "issues" if "/nwn-issues/issues" in url else "wiki" if "nwn.wiki" in url else "address" if "/search/issues" in url else "forum"
        answer = self.answers.get(kind, {"issues": [], "comments": [], "address": {"items": []}, "forum": [], "wiki": {"body": {"view": {"value": ""}}}}[kind])
        if isinstance(answer, Exception):
            raise answer
        return json.dumps(answer).encode()


ISSUES = [issue(709, "Starting location does not render, re-adding it then closing and reopening the area results in errors", "I've even got some \"pure virtual method called\" errors", "2025-11-05T10:00:00Z"),
          issue(369, "EEFFACE error", "It happens when browsing creature appearances list"), issue(816, "Toolset calculates saving throws incorrectly", "At epic levels"),
          issue(766, "Toolset crashes when rotating areas.", "Rotate, then resize the area"), {**issue(5, "A change, crash"), "pull_request": {}}]
PAGE = {"body": {"view": {"value": "<p>Common</p><h2>List Index Out of Bounds Errors</h2><p>An ARE file uses a <b>Tile</b><b>set</b> that is no longer installed. The toolset will crash.</p>"
                                   "<h2>Access violation at address 7910CBC6 in module 'nvoglv32.dll'</h2><p>An invalid class &amp; a crash.</p><script>bad()</script>"}}}


class Fault(unittest.TestCase):
    def test_faults_are_told_from_questions_and_by_type(self):
        for words, kind, address in (
                (VIOLATION.format("004F0685", "000005B8"), "nothing there", "004F0685"), (VIOLATION.format("00B988AD", "D040B350"), "thrown away", "00B988AD"),
                ("Access violation at address 00000000. Read of address 00000000.", "damage", "00000000"), ("Access violation at address 00401234 in module 'nwtoolset.exe'. Write of address 00000010.", "damage", "00401234"),
                ("Access violation at address 7910CBC6 in module 'nvoglv32.dll'. Read of address C0305F3F.", "graphics", "7910CBC6"), (START, "damage", "00A8E844"),  # known to be worse than it looks
                ("Pure virtual function called", "damage", ""), ("List index out of bounds (210)", "list", ""), ("Range check error", "list", ""), ("Out of memory", "full", ""),
                ("External exception EEFFACE", "unknown", ""), ("Cannot focus a disabled or invisible window", "window", ""), ("Floating point division by zero", "number", "")):
            fault = pitfalls.read(words)
            self.assertEqual((fault.type, fault.address), (kind, address), words)
            self.assertIn(kind, pitfalls.TYPES)
        for words in ("Do you want to save the changes?", "", None, "The area name is already in use", "Remove Area 2?"):
            self.assertIsNone(pitfalls.read(words))

    def test_the_same_fault_has_the_same_sign(self):
        self.assertEqual(pitfalls.read(START).sign, pitfalls.read(START.replace("00000058", "00000060")).sign)
        self.assertEqual(pitfalls.read("List index out of bounds (210)").sign, pitfalls.read("List index out of bounds (7)").sign)

    def test_causes_depend_on_what_was_being_done(self):
        why = lambda words, about="": pitfalls.known(pitfalls.read(words), about)
        self.assertTrue(why(START).sure)
        self.assertIn("709", why(START).source)
        self.assertIn("start location", why("Pure virtual function called", "button Paint Start Location").why)
        self.assertIn(".mtr", why("Pure virtual function called", "field Name").why)
        self.assertIn(".set file names a model", why(VIOLATION.format("00A22653", "00000000"), "click_world terrain").why)
        self.assertIsNone(why(VIOLATION.format("009B4AA8", "D040B350")))
        for one in pitfalls.CAUSES:
            self.assertTrue(one.why and one.helps and (one.sure or one.source), one)

    def test_the_place_in_the_program_is_named(self):
        file = base.HOME / "made_up.exe"
        file.write_bytes(program({"TdlgCreatureEdit": {"FormShow": 0x401100, "FormPaint": 0x401900}, "TMyWindow": {"btnOKClick": 0x402000}}, 1759708800))
        self.assertEqual([one[1:] for one in pitfalls.functions(file.read_bytes())], [("TdlgCreatureEdit", "FormShow"), ("TdlgCreatureEdit", "FormPaint"), ("TMyWindow", "btnOKClick")])
        self.assertEqual(pitfalls.place(file, "00401200"), "the creature window (TdlgCreatureEdit, after FormShow)")
        self.assertEqual(pitfalls.place(file, "00402001"), "the window TMyWindow (TMyWindow, after btnOKClick)")
        self.assertEqual((pitfalls.place(file, "00400000"), pitfalls.place(file, "0040F000"), pitfalls.place(base.HOME / "none.exe", "00401200")), ("", "", ""))
        self.assertEqual((health.built(file), health.built(base.HOME / "none.exe"), health.built(None)), ("2025-10-06", "", ""))

    def test_measuring_never_gets_in_the_way(self):
        for look in (health.memory(os.getpid()), health.memory(0)):
            self.assertTrue(look is None or len(look) == 2 and all(isinstance(part, int) for part in look), look)
        self.assertIsInstance(health.parts(os.getpid()), list)
        self.assertEqual(health.guests(["DiscordHook.dll", "nvspcap.dll", "kernel32.dll"]), [("Discord", True), ("NVIDIA's overlay", False)])
        with mock.patch.object(health, "memory", lambda pid: (1900, 40)):
            self.assertIn("1.9 of the 2 GB", health.full(1))
        with mock.patch.object(health, "memory", lambda pid: (550, 1100)):
            self.assertEqual(health.full(1), "")


class Books(unittest.TestCase):
    def setUp(self):
        self.path = base.HOME / f"book_{self.id().rsplit('.', 1)[1]}.json"
        self.web = Web(issues=ISSUES, wiki=PAGE, comments=[{"body": "me too"}, {"body": "Reproduced. **We'll fix it** in a future version."}])
        self.library = pitfalls.Library(self.path.with_suffix(".list"), self.web)
        self.book = pitfalls.Logbook(self.path, self.library, "2025-10-06")

    def test_the_logbook_learns(self):
        fault = pitfalls.read(VIOLATION.format("009B4AA8", "D040B350"))
        for doing in ("menu exit", "menu exit", "save"):
            entry = self.book.note(fault, doing, lambda address: f"the main window at {address}")
        self.assertEqual((entry["times"], list(entry["doing"].items()), entry["where"]), (3, [("menu exit", 2), ("save", 1)], "the main window at 009B4AA8"))
        self.book.helped("closing the message")
        self.book.helped("closing the message")  # only once for each fault
        again = pitfalls.Logbook(self.path)
        self.assertEqual(again.seen[fault.sign]["helped"], {"closing the message": 1})
        self.assertTrue(again.learned("009B4AA8", "It is harmless. Go on"))
        self.assertFalse(again.learned("00999999", "nothing"))
        self.assertIn("Learned: It is harmless. Go on.", pitfalls.Logbook(self.path).lines()[0])
        text = pitfalls.told(fault, again.seen[fault.sign], 1, "Discord sits in the toolset")
        for part in ("THE TOOLSET STUMBLED", "009B4AA8", 'Type "thrown away"', "Measured now: Discord", "Learned before: It is harmless. Go on.", "It came 2 times before", "Then helped: closing the message"):
            self.assertIn(part, text)
        self.path.write_text("{broken", "utf-8")
        self.assertEqual(pitfalls.Logbook(self.path).seen, {})

    def test_known_ones_are_told_in_short(self):
        fault = pitfalls.read(VIOLATION.format("004F0685", "000005B8"))
        text = pitfalls.told(fault, self.book.note(fault, "menu fileimport"))
        self.assertTrue(text.startswith("(The toolset stumbled over a known fault") and len(text) < 420, text)
        fault = pitfalls.read(START)
        self.assertRegex(pitfalls.told(fault, self.book.note(fault, "button Paint Start Location")), r"(?s)^THE TOOLSET BROKE over a known fault.*issues/709")

    def test_what_others_wrote_is_found(self):
        find = lambda words, about="": [one["link"].rsplit("/", 1)[1] for one in self.library.about(pitfalls.read(words), about)]
        self.assertEqual(find(START, "camera zoom_out > button Paint Start Location > click_world")[0], "709")
        self.assertEqual(find("Pure virtual function called")[0], "709")
        self.assertEqual(find("External exception EEFFACE", "the creature window")[0], "369")
        self.assertEqual(find("List index out of bounds (210)")[0], "Q4NGAg")
        self.assertEqual(find("Access violation at address 7910CBC6 in module 'nvoglv32.dll'. Read of address C0305F3F.")[0], "Q4NGAg")
        self.assertEqual(find("Division by zero"), [])
        entries = self.library.entries()
        self.assertEqual([one["title"] for one in entries if "number" not in one], ["List Index Out of Bounds Errors", "Access violation at address 7910CBC6 in module 'nvoglv32.dll'"])
        self.assertIn("uses a Tileset that", entries[-2]["text"])
        self.assertNotIn("bad()", entries[-1]["text"])
        self.assertNotIn(5, [one.get("number") for one in entries])  # a change of the program is no report

    def test_the_lists_are_fetched_once_a_week_and_old_ones_are_better_than_none(self):
        self.library.entries()
        many = len(self.web.asked)
        self.assertEqual((many, len(self.library.entries()), len(self.web.asked)), (2, 6, 2))
        kept = json.loads(self.library.path.read_text("utf-8"))
        self.library.path.write_text(json.dumps({**kept, "when": time.time() - 8 * 24 * 3600}), "utf-8")
        self.web.answers["issues"] = OSError("offline")
        self.assertEqual((len(self.library.entries()), len(self.web.asked)), (6, 3))
        self.library.path.unlink()
        self.assertEqual(self.library.entries(), [])

    def test_only_the_fault_goes_out(self):
        doing = "choose Areas, Secret Keep of Nobody 2 > button Paint Start Location > click_world"
        self.web.answers["issues"] = []
        self.web.answers["forum"] = [{"name": "Toolset crash with the start location", "body": "It <b>crashes</b>", "url": "https://forums.beamdog.com/discussion/1/x"},
                                     {"name": "Toolset crash with the start location", "body": "crash", "url": "https://example.com/elsewhere"}]
        found = self.library.about(pitfalls.read(VIOLATION.format("00B988AD", "D040B350")), doing)
        self.assertEqual([one["link"] for one in found], ["https://forums.beamdog.com/discussion/1/x"])
        sent = " ".join(self.web.asked)
        self.assertIn("00B988AD", sent)
        self.assertIn("toolset+access+violation+start+location", sent)
        for word in ("Secret", "Keep", "Nobody"):
            self.assertNotIn(word, sent)

    def test_what_was_found_is_kept_and_says_whether_this_toolset_has_it(self):
        fault = pitfalls.read(START)
        entry = self.book.note(fault, "button Paint Start Location")
        self.assertEqual(self.book.look_up(fault)[0]["number"], 709)
        asked = len(self.web.asked)
        self.book.look_up(fault)
        self.assertEqual(len(self.web.asked), asked)
        self.assertRegex(" ".join(pitfalls.read_out(entry["found"], "2025-10-06")), "closed 2025-11-05, but this toolset is older .2025-10-06., so it still has it.*We'll fix it in a future version")
        self.assertIn("should not have it any more", " ".join(pitfalls.read_out(entry["found"], "2026-01-01")))
        text = self.book.explained("00A8E844")
        for part in ("issues/709", "take it as a hint", "Search the web yourself", "save_note(\"fault 00A8E844:"):
            self.assertIn(part, text)
        self.assertEqual(self.book.explained(), text)  # none named: the last one
        self.assertEqual(self.book.explained("Remove Area 2?"), "")
        self.assertIn('Type "list"', self.book.explained("List index out of bounds (210)"))  # one that never came up here

    def test_the_work_does_not_wait_for_a_slow_internet(self):
        begun = time.time()
        self.assertEqual(pitfalls.within(0.05, lambda: time.sleep(60) or "late", "nothing"), "nothing")
        self.assertLess(time.time() - begun, 30)
        self.assertEqual(pitfalls.within(2, lambda: "there"), "there")
        self.assertIsNone(pitfalls.within(2, lambda: 1 / 0))

    def test_the_internet_is_allowed_for_each_thing_alone(self):
        self.addCleanup(allowed.once.clear)
        self.assertFalse(allowed.may_go_online("faults"))
        with self.assertRaisesRegex(allowed.NotAllowed, "online toolset faults"):
            online.fetch("https://api.github.com/x", what="faults")
        allowed.go_online(what="faults")
        self.assertEqual((allowed.may_go_online("faults"), allowed.may_go_online("sounds")), (True, False))
        with self.assertRaises(ValueError):
            online.right("https://api.openverse.org/v1", "faults")
        with self.assertRaises(ValueError):
            online.right("http://nwn.wiki/x", "faults")
        self.assertEqual(online.right("https://nwn.wiki/x", "faults"), "https://nwn.wiki/x")
        allowed.stay_offline("faults", True)
        with self.assertRaisesRegex(allowed.NotAllowed, "just said no"):
            allowed.online("faults")
        self.assertIn("nothing about you or your module", allowed.question_online("", "faults"))


class Stumbling(unittest.TestCase):
    """A Driver whose toolset says what we want"""
    def setUp(self):
        self.dir = Path(base.tempfile.mkdtemp(dir=base.HOME))
        self.mod = self.dir / "t_agent.mod"
        base.write_mod(self.mod)
        self.desk = base.FakeDesktop()
        self.desk.faults, self.desk.asks = [], []
        self.desk.question = lambda: self.desk.asks[0] if self.desk.asks else None
        self.desk.heal = self.heal
        aurora_mcp.DATA = self.dir / "data"
        aurora_mcp.session = self.drv = driver.Driver(self.desk, self.mod, self.dir / "data")
        aurora_mcp.eyes.__init__()
        self.addCleanup(allowed.once.clear)

    def heal(self):
        while self.desk.asks and (fault := pitfalls.read(self.desk.asks[0][1])):
            self.desk.faults.append(fault)
            self.desk.asks.pop(0)

    def says(self, *words):
        self.desk.asks += [("Toolset", one, ["OK"]) for one in words]

    def call(self, name, /, **args):
        async def go():
            async with Client(aurora_mcp.mcp) as client:
                return await client.call_tool(name, args)
        result = asyncio.run(go())
        return result.is_error, "\n".join(c.text for c in result.content if c.type == "text")

    def test_a_fault_is_closed_told_once_and_the_work_goes_on(self):
        self.says(VIOLATION.format("00B988AD", "D040B350"))
        failed, text = self.call("click", x=300, y=200)
        self.assertFalse(failed)
        self.assertIn("THE TOOLSET STUMBLED", text)
        self.assertEqual(self.desk.did, [("click", (600, 400), None)])
        self.assertNotIn("STUMBLED", self.call("click", x=300, y=200)[1])
        self.assertEqual(self.drv.pitfalls.seen["nwtoolset.exe 00B988AD"]["times"], 1)

    def test_the_harmless_one_with_cloaks_is_not_even_told(self):
        self.says(VIOLATION.format("00453EF9", "00000010"))
        self.assertIsNone(self.drv.question())
        self.assertEqual((self.drv.news, self.drv.stumbles, self.drv.pitfalls.seen["nwtoolset.exe 00453EF9"]["times"]), ([], 0, 1))

    def test_a_question_is_still_a_question(self):
        self.says("Remove this area?")
        self.assertEqual(self.drv.question()[1], "Remove this area?")

    def test_after_the_second_unknown_one_it_isnt_trusted_any_more(self):
        self.says(VIOLATION.format("00B988AD", "D040B350"))
        self.drv.question()
        self.says(VIOLATION.format("00B988AE", "D040B350"))
        with self.assertRaisesRegex(RuntimeError, "the second one since the toolset was started"):
            self.drv.question()
        with self.assertRaisesRegex(RuntimeError, "the second one"):  # nothing is done or saved with it any more
            self.drv.act("click", CLICK)
        self.assertEqual(self.desk.did, [])

    def test_a_full_memory_is_told_apart(self):
        self.desk.pid = 1
        self.says(VIOLATION.format("00B988AD", "00000010"))
        with mock.patch.object(health, "memory", lambda pid: (1980, 12)), mock.patch.object(health, "parts", lambda pid: ["DiscordHook.dll"]):
            with self.assertRaisesRegex(RuntimeError, "(?s)Type .full.*1.9 of the 2 GB.*Discord sits in the toolset, which is known"):
                self.drv.question()

    def test_unknown_ones_are_looked_up_if_the_user_allowed_it(self):
        web = Web(issues=ISSUES, wiki=PAGE)
        self.drv.pitfalls.library.fetch = web
        self.drv.recent.append("rotate area")
        self.says(VIOLATION.format("00B988AD", "D040B350"))
        self.drv.question()
        self.assertEqual(web.asked, [])
        self.assertIn('guide("fault 00B988AD") looks it up', self.drv.news[0])
        self.drv.news, self.drv.troubles = [], 0
        allowed.go_online(what="faults")
        self.says(VIOLATION.format("00B988AD", "D040B350"))
        self.drv.question()
        self.assertIn("Toolset crashes when rotating areas", self.drv.news[0])

    def test_the_guide_explains_and_the_note_is_kept(self):
        self.assertIn("So far there was none", self.call("guide", topic="fault")[1])
        self.says(VIOLATION.format("00B988AD", "D040B350"))
        self.drv.question()
        failed, text = self.call("guide", topic="fault 00B988AD")
        self.assertFalse(failed)
        self.assertIn('Type "thrown away"', text)
        self.assertIn("online toolset faults", text)  # how the user allows it
        self.assertIn("Kept with that fault", self.call("save_note", text="fault 00B988AD: it is the wind")[1])
        self.assertIn("it is the wind", self.call("guide", topic="fault")[1])

    def test_it_goes_on_by_itself_after_the_toolset_ended(self):
        self.desk.ended = lambda: 0xC0000005
        with self.assertRaisesRegex(RuntimeError, "THE TOOLSET IS GONE.*an access violation nobody caught"):
            self.drv.question() or self.drv.still_there()
        self.assertTrue(self.drv.damaged)
        self.drv.damaged, self.desk.ended = None, lambda: 1
        with self.assertRaisesRegex(RuntimeError, "somebody stopped it"):
            self.drv.still_there()
        self.assertIsNone(self.drv.damaged)  # it isn't opened again against somebody's will

    def broken_toolset(self, steps, before=()):
        """set_properties breaks the toolset the first time -> (the answer of the tool, what was done)"""
        did, stop = [], lambda: did.append("stopped")
        self.desk.ended, self.desk.stop = lambda: None, stop

        def opened(module, **more):
            did.append("opened")
            aurora_mcp.session = driver.Driver(self.desk, self.mod, self.dir / "data")
            return "It is ready."

        def properties(what, values, wears):
            did.append(("set", dict(values)))
            values.clear()  # what it was given is used up
            steps.pop(0)()
            return ["Comments = x"]
        self.drv.done.update(dict(enumerate(before, -9)))
        with mock.patch.object(aurora_mcp, "open_module", opened), mock.patch.object(aurora_mcp, "jobs", lambda: SimpleNamespace(properties=properties, notes=[], fields_of=lambda what: {})):
            return self.call("set_properties", what="area1", values={"Comments": "x"}), did

    def breaks(self):
        aurora_mcp.session.act("click", CLICK)
        self.says(START)
        aurora_mcp.session.question()

    def test_a_broken_toolset_is_started_anew_and_the_step_done_again(self):
        (failed, text), did = self.broken_toolset([self.breaks, lambda: None])
        self.assertFalse(failed, text)
        self.assertEqual(did, [("set", {"Comments": "x"}), "stopped", "opened", ("set", {"Comments": "x"})])
        self.assertRegex(text, "(?s)Comments = x.*THE TOOLSET BROKE.*IT WAS STARTED AGAIN.*done again, from the beginning")

    def test_it_is_done_again_only_once(self):
        (failed, text), did = self.broken_toolset([self.breaks, self.breaks])
        self.assertTrue(failed)
        self.assertEqual([one for one in did if one != ("set", {"Comments": "x"})], ["stopped", "opened"])
        self.assertIn("THE TOOLSET BROKE", text)

    def test_what_was_not_saved_before_is_told_instead(self):
        (failed, text), did = self.broken_toolset([self.breaks], before=["place"])
        self.assertTrue(failed)
        self.assertEqual(did[1:], ["stopped", "opened"])
        self.assertIn("to be done again: place, set_properties", text)

    def test_the_start_location_is_not_lost(self):
        self.desk.area_tabs = lambda areas: (["area1", "area2"], "area1")
        self.desk.choose_tab = lambda name, then=None: self.desk.did.append(("tab", name, then))
        self.drv.perform = lambda name, data, points: self.desk.did.append(name)
        with mock.patch.object(self.drv, "areas", lambda: ["area1", "area2"]):
            self.assertFalse(self.drv.start_lost())
            self.drv.act("button", {"text": "Paint Start Location"})
            self.drv.act("click", CLICK)
            self.assertEqual(self.drv.started, "area1")
            for name, data in (("tab", {"tab": "area1", "then": "Close"}), ("popup", {"command": "Close"})):
                with self.assertRaisesRegex(RuntimeError, "the toolset loses it and breaks"):
                    self.drv.act(name, data)
            self.drv.act("tab", {"tab": "area2", "then": "Close"})
            self.assertFalse(self.drv.start_lost())
            self.desk.area_tabs = lambda areas: (["area2"], "area2")  # closed by hand
            self.assertTrue(self.drv.start_lost())
            with self.assertRaisesRegex(RuntimeError, "it starts the toolset anew first"):
                self.drv.act("button", {"text": "Paint Start Location"})
            self.drv.started, self.drv.replaced = None, {"area1"}
            with mock.patch.object(self.drv.check, "fields", lambda *names: "Area1"):
                self.assertTrue(self.drv.start_lost())

    def test_a_box_in_front_does_not_spoil_a_step(self):
        did = []

        def perform(name, data, points):
            did.append(name)
            if len(did) == 1:
                self.says(VIOLATION.format("00B988AD", "D040B350"))
                raise pitfalls.Covered("That window is waiting for a dialog")
        self.drv.perform = perform
        self.drv.act("click", CLICK)
        self.assertEqual(did, ["click", "click"])
        did[:] = ["x"]
        self.drv.perform = lambda *_: (_ for _ in ()).throw(pitfalls.Covered("waiting for a dialog"))  # a real question
        with self.assertRaisesRegex(RuntimeError, "waiting for a dialog"):
            self.drv.act("click", CLICK)

    def test_a_save_that_is_cut_off_does_not_count(self):
        good = self.mod.read_bytes()
        self.drv.whole()
        self.assertEqual(copies.last_whole(self.mod, self.drv.backups).read_bytes(), good)
        self.mod.write_bytes(good[:-40])
        with mock.patch.object(self.drv, "rest", lambda seconds: None), self.assertRaisesRegex(RuntimeError, "SAVED THE MODULE BROKEN: its (end is missing|list of contents is cut off)"):
            self.drv.whole()
        self.assertTrue(self.drv.damaged)
        self.assertEqual(copies.last_whole(self.mod, self.drv.backups).read_bytes(), good)
        self.assertIn("put back to its last whole save", copies.mend(self.mod, self.drv.backups))
        self.assertEqual(self.mod.read_bytes(), good)
        self.assertEqual((self.drv.backups / "t_agent_broken.mod").read_bytes(), good[:-40])
        self.assertEqual(copies.mend(self.mod, self.drv.backups), "")

    def test_a_backup_is_made_while_working(self):
        self.drv.whole()
        self.assertEqual(copies.kept_of(self.mod, self.drv.backups), [])
        self.drv.backed_up -= copies.OFTEN + 1
        self.drv.whole()
        self.assertEqual(len(copies.kept_of(self.mod, self.drv.backups)), 1)


class Closing(unittest.TestCase):
    """The boxes themselves, with made-up windows: {number: [class, title, text]}, the last one in front"""
    def desk(self, windows, still=True):
        desk = background.BackgroundWindow.__new__(background.BackgroundWindow)
        desk.faults, desk.panic, pressed = [], SimpleNamespace(sleep=lambda seconds: None, check=lambda: None), []
        desk.windows = lambda: [{"hwnd": number, "class": kind, "title": title} for number, (kind, title, _) in reversed(windows.items())]
        desk.question = lambda: next(((title, text, ["OK"]) for kind, title, text in reversed(windows.values()) if text), None)
        desk._press = lambda box, text: (pressed.append((box, text)), windows.pop(box))
        desk._children = lambda window: [window * 100]
        desk.until = lambda done, seconds: done()
        steps = iter(range(9)) if not still else None
        self.enterContext(mock.patch.object(background, "win32gui", SimpleNamespace(
            IsWindowEnabled=lambda window: window == max(windows), IsWindow=lambda window: window in windows, IsWindowVisible=lambda window: window in windows, GetClassName=lambda window: "TProgressBar")))
        self.enterContext(mock.patch.object(background, "ask", lambda window, what, *more, **how: next(steps, 9) if steps else 5))
        self.enterContext(mock.patch.object(background, "post", lambda window, what, *more: (pressed.append((window, "closed")), windows.pop(window))))
        return desk, pressed

    def test_several_boxes_and_the_progress_window_behind_them_go(self):
        windows = {1: ["TfrmFrame", "Aurora", ""], 2: ["TdlgProgress", "Loading Area", ""], 3: ["#32770", "Toolset", VIOLATION.format("004F0685", "000005B8")], 4: ["#32770", "Toolset", VIOLATION.format("004F0685", "000005B8")]}
        desk, pressed = self.desk(windows)
        self.assertEqual(len(desk.heal()), 2)
        self.assertEqual((pressed, list(windows), len(desk.faults)), ([(4, "OK"), (3, "OK"), (2, "closed")], [1], 2))

    def test_it_is_left_alone_as_long_as_it_moves(self):
        windows = {1: ["TfrmFrame", "Aurora", ""], 2: ["TdlgProgress", "Loading Area", ""]}
        desk, pressed = self.desk(windows, still=False)
        rests = []
        desk.panic.sleep = rests.append
        desk.cut_off()
        self.assertEqual((pressed, len(rests) > 9), ([(2, "closed")], True))

    def test_questions_are_never_answered(self):
        windows = {1: ["TfrmFrame", "Aurora", ""], 2: ["#32770", "Confirm", "Remove Area 2?"]}
        desk, pressed = self.desk(windows)
        self.assertEqual((desk.heal(), pressed, len(windows)), ([], [], 2))

    def test_only_a_toolset_of_our_own_is_stopped(self):
        desk = background.BackgroundWindow.__new__(background.BackgroundWindow)
        desk.process, desk.pid = None, 7
        with self.assertRaisesRegex(RuntimeError, "left alone"):
            desk.stop()
        desk.process = SimpleNamespace(pid=7, kill=mock.Mock(), wait=mock.Mock())
        desk.stop()
        desk.process.kill.assert_called_once()

    def test_what_a_box_means_is_said_with_it(self):
        self.assertIn("A fault of the toolset itself", popups.advice(("Toolset", VIOLATION.format("00B988AD", "D040B350"), ["OK"])))


GOOD = """[GENERAL]
Name=X
Transition=5
HasHeightTransition=1
[TILES]
Count=2
[TILE0]
Model=x_a01
Doors=1
[TILE0DOOR0]
Type=1
[TILE1]
Model=x_a02 ; the second one
[GROUPS]
Count=1
[GROUP0]
Name=Mill
Rows=1
Columns=2
Tile0=1
Tile1=-1
"""


class Haks(unittest.TestCase):
    """What the toolset would stumble over later is found before it is in a module"""
    def test_a_set_file_counts_what_it_has(self):
        look = lambda text: rulebook.of_set(text.encode(), lambda model: model in ("x_a01", "x_a02"), lambda kind: kind < 2)
        self.assertEqual(look(GOOD), [])
        for old, new, said in (("[TILES]\nCount=2", "[TILES]\nCount=1", "TILES. Count=1, but there is tile 1, too"), ("[TILES]\nCount=2", "[TILES]\nCount=4", "tile 2, 3 are missing"),
                               ("[TILES]\nCount=2", "[TILES]", "TILES. has no Count"), ("[GROUPS]\nCount=1", "[GROUPS]\nCount=0", "Count=0, but there is group 0"),
                               ("[TILE1]", "[TILE0]", "tile 0 is there twice"), ("Model=x_a01", "Model=x_b09", "tile0: there is no model x_b09"), ("Model=x_a01", "Doors=0", "tile0 names no Model"),
                               ("Type=1", "Type=7", "tile0: doortypes.2da has no row 7"), ("Columns=2", "Columns=3", "2 tiles for 1 x 3"), ("Tile0=1", "Tile0=5", "there is no tile 5"),
                               ("Tile0=1", "Tile0=-1", "first tile can't be left open"), ("Transition=5", "Transition=0", "HasHeightTransition=1, but Transition=0")):
            with self.subTest(new=new):
                self.assertRegex("; ".join(look(GOOD.replace(old, new, 1))), said)

    def test_bodies_without_a_name_and_pictures_with_odd_sides(self):
        """A body without a name looks right in every preview, and then the toolset takes it from everybody it saves"""
        rows = b"2DA V2.0\n\n Label Name DefaultPhenoType\n0 Normal 2223 0\n1 Skinny **** 0\n" + b"".join(b"%d **** **** 0\n" % n for n in range(2, 9)) + b"9 Own_cat **** 0\n10 **** **** 0\n"
        picture = Image.new("RGBA", (24, 12), (200, 40, 40, 255))
        usual = io.BytesIO()
        picture.save(usual, "DDS", pixel_format="DXT1")
        game = struct.pack("<4If", 24, 12, 3, 144, 1.0) + usual.getvalue()[128:]
        self.assertEqual([gamepictures.odd_sides(one) for one in (game, usual.getvalue(), gamepictures.dds(picture), b"")], [(24, 12), (24, 12), None, None])
        files = {"phenotype.2da": rows, "a_game.dds": game, "a_usual.dds": usual.getvalue()}
        with mock.patch.object(rulebook, "base", lambda: {}):
            with mock.patch.object(hakbox, "mended", dict):  # as somebody else made it
                hakbox.write("zz_odd", files)
            said = rulebook.check(rulebook.Shelf(["zz_odd"]), "zz_odd")
            self.assertIn("BROKEN: phenotype.2da, row 9 Own_cat: it has no Name", said)
            self.assertNotIn("Skinny", said)
            self.assertIn("Note: a_game.dds (24 x 12), a_usual.dds (24 x 12): the sides of a .dds should be powers of two", said)
            hakbox.hak_path("zz_odd").unlink()
            hakbox.write("zz_odd", files)  # whatever goes into a hak of ours is mended
            self.assertNotRegex(rulebook.check(rulebook.Shelf(["zz_odd"]), "zz_odd"), "BROKEN|powers")
            there = hakbox.contents(hakbox.hak_path("zz_odd"))
            hakbox.hak_path("zz_odd").unlink()
        self.assertEqual([row[1] for row in hakbox.Table(there["phenotype.2da"]).rows][8:], [None, "2223", None])
        for name in ("a_game.dds", "a_usual.dds"):
            seen = gamepictures.read_picture(there[name], name)
            self.assertEqual((seen.size, seen.getpixel((5, 5))[0] > 150), ((32, 16), True))
        with self.assertRaisesRegex(ValueError, "bad.dds is 24 x 12.*Nothing was changed"):
            hakbox.write("zz_odd", {"bad.dds": struct.pack("<4If", 24, 12, 3, 144, 1.0)})

    def test_the_picture_of_a_part_on_another_body(self):
        """The toolset looks for a .dds under the name of the usual body: silver if there is none, and somebody else's face if there is another one"""
        one, two = (gamepictures.dds(Image.new("RGBA", (16, 16), color)) for color in ("red", "blue"))
        part = base.modelbox.model("pmh9_head200", [])
        for more, said in (({}, "pmh9_head200.dds: the toolset takes this picture from pmh0_head200, which is not there"), ({"pmh0_head200.dds": two}, "which is another one"), ({"pmh0_head200.dds": one}, None),
                           ({"pmh9_head200.plt": b""}, None)):
            with mock.patch.object(rulebook, "base", lambda: {}):
                hakbox.write("zz_part", {"pmh9_head200.mdl": part, "pmh9_head200.dds": one, **more})
                found = rulebook.check(rulebook.Shelf(["zz_part"]), "zz_part")
                hakbox.hak_path("zz_part").unlink()
            self.assertIn(said, found) if said else self.assertNotIn("takes this picture", found)

    def test_a_hak_is_checked_for_it(self):
        rows = lambda many: ("2DA V2.0\n\n LABEL RED\n" + "".join(f"{n} Color{n} 1\n" for n in range(many))).encode()
        flat = lambda far: f"node aabb x\n verts 3\n  -5 -5 0\n  5 -5 0\n  0 {5 + far} 0\n faces 1\n  0 1 2 1 0 0 0 4\nendnode\n".encode()
        with mock.patch.object(rulebook, "base", lambda: {"lightcolor.2da": rows(3), "stone.tga": b""}), mock.patch.object(rulebook, "MANY", 0):
            files = {"x.set": GOOD.replace("Count=2", "Count=1").replace("Type=1", "Type=0").encode(), "x_a01.mdl": base.modelbox.model("x_a01", [base.modelbox.mesh(base.glb.Part(
                base.glb.Material("m", (1, 1, 1, 1), None, False), [(0, 0, 0), (1, 0, 0), (0, 0, 1)], [(0, 1, 0)] * 3, [(0, 0)] * 3, [(0, 1, 2)]), "g", "x_a01", "stone")]),
                "x_a01.wok": flat(2.5), "lightcolor.2da": rows(4), "a.mtr": b"texture0 stone\ntexture1 a_name_that_is_much_too_long\ntexture2 gone_n\ntexture3 NULL\n"}
            files["x_a02.mdl"], files["x_a02.wok"] = files["x_a01.mdl"], flat(0)
            hakbox.write("zz_flawed", files)
            said = rulebook.check(rulebook.Shelf(["zz_flawed"]), "zz_flawed")
            hakbox.hak_path("zz_flawed").unlink()
        for part in ("BROKEN: x.set, [TILES] Count=1, but there is tile 1, too", "BROKEN: a.mtr: the name a_name_that_is_much_too_long has more than 16 characters", "BROKEN: a.mtr: the picture gone_n is missing",
                     "BROKEN: lightcolor.2da has 4 rows, the game's 3", "Note: x_a01.wok reaches 2.5 m beyond its tile", "Note: x_a01.mdl has 1 faces. With more than 0"):
            self.assertIn(part, said)
        self.assertNotIn("x_a02.wok", said)
        self.assertNotIn("stone", said)


class Copies(unittest.TestCase):
    def setUp(self):
        self.dir = Path(base.tempfile.mkdtemp(dir=base.HOME))
        self.mod, self.backups = self.dir / "t_agent.mod", self.dir / "backups"
        base.write_mod(self.mod)

    def pack(self, **files):
        whole = {"area1.are": b"", "area1.git": b"", "module.ifo": b"", **{name.replace("_", "."): data for name, data in files.items()}}
        made = base.as_gff(base.struct(Tag=gff.CExoString("x")), b"ARE ")
        base.pack(self.mod, b"MOD ", {name: data or made for name, data in whole.items() if data is not None})
        return copies.flaws(self.mod)

    def test_a_whole_module_has_no_flaws(self):
        self.assertEqual(copies.flaws(self.mod), set())
        self.assertEqual(self.pack(), set())

    def test_flaws_are_seen(self):
        good = self.mod.read_bytes()
        self.assertEqual(self.pack(area1_git=None), {"area1.git is missing"})
        self.assertEqual(self.pack(area1_are=base.as_gff(base.struct(Tag=gff.CExoString("x" * 50)), b"ARE ")[:-30]), {"area1.are is damaged"})
        self.assertEqual(self.pack(area1_are=b"rubbish"), {"area1.are is damaged"})
        self.assertRegex(" ".join(self.pack(module_ifo=None)), "module.ifo is missing")
        for data, words in ((b"", "empty"), (b"MOD V1.0" + b"\0" * 20, "no module's"), (b"x" * 500, "no module's"), (good[:200], "cut off|missing"), (good[:-1], "cut off|missing")):
            self.mod.write_bytes(data)
            self.assertRegex(" ".join(copies.flaws(self.mod)), words)
        self.assertRegex(" ".join(copies.flaws(self.dir / "none.mod")), "can't be read")

    def test_backups_lie_closer_together_the_newer_they_are(self):
        now, times = 1_000_000_000, []
        for minute in range(0, 24 * 60, 5):  # a long day of work
            times.append(now + minute * 60)
            for gone in copies.too_many(times, now=now + minute * 60):
                times.remove(gone)
        ages = [(now + (24 * 60 - 5) * 60 - when) / 60 for when in sorted(times, reverse=True)]
        self.assertEqual((len(times), ages[:2], ages[-1]), (copies.KEEP, [0, 5], 24 * 60 - 5))
        self.assertTrue(any(20 <= age <= 60 for age in ages) and any(120 <= age <= 400 for age in ages), ages)

    def test_old_backups_go_but_only_this_modules(self):
        self.backups.mkdir()
        for name in [f"t_agent_20200101_0000{n:02}.mod" for n in range(14)] + ["other_20200101_000000.mod", "t_agent_last.mod"]:
            (self.backups / name).write_bytes(b"x")
        kept = copies.back_up(self.mod, self.backups)
        left = copies.kept_of(self.mod, self.backups)
        self.assertEqual((len(left), left[0][1], left[-1][1].name), (copies.KEEP, kept, "t_agent_20200101_000000.mod"))
        self.assertEqual(kept.read_bytes(), self.mod.read_bytes())
        self.assertTrue((self.backups / "other_20200101_000000.mod").exists() and (self.backups / "t_agent_last.mod").exists())

    def test_moments_are_understood(self):
        now = time.mktime((2026, 12, 24, 15, 0, 0, 0, 0, -1))
        clock = lambda words: time.strftime("%d %H:%M", time.localtime(copies.ago(words, now)))
        for words, wanted in (("20 minutes", "24 14:40"), ("20 min ago", "24 14:40"), ("an hour", "24 14:00"), ("half an hour ago", "24 14:30"), ("2 hours", "24 13:00"), ("yesterday", "23 15:00"),
                              ("14:30", "24 14:30"), ("22:10", "23 22:10"), ("2026-12-20 08:05", "20 08:05"), ("3 days", "21 15:00")):
            self.assertEqual(clock(words), wanted, words)
        self.assertIsNone(copies.ago("whenever"))
        self.assertIn("(20 minutes ago)", copies.spoken(now - 1200, now))
        self.assertIn("(1 hour ago)", copies.spoken(now - 5400, now).replace("2 hours", "1 hour"))

    def test_back_in_time(self):
        with self.assertRaisesRegex(ValueError, "no backups"):
            copies.as_it_was(self.mod, self.backups, "last")
        self.backups.mkdir()
        for ago, text in ((600, b"ten"), (1800, b"thirty"), (0, self.mod.read_bytes())):
            (self.backups / f"t_agent_{time.strftime('%Y%m%d_%H%M%S', time.localtime(time.time() - ago))}.mod").write_bytes(text)
        found = lambda words: copies.as_it_was(self.mod, self.backups, words)[1].read_bytes()
        self.assertEqual((found("15 minutes"), found("10 minutes"), found("3 hours"), found("last")), (b"thirty", b"ten", b"thirty", b"ten"))
        with self.assertRaisesRegex(ValueError, r"backups of .*30 minutes ago.*Say one of these"):
            found("whenever")

    def test_the_tool_goes_back_and_keeps_how_it_was(self):
        self.addCleanup(setattr, aurora_mcp, "session", None)
        self.addCleanup(setattr, aurora_mcp, "DATA", aurora_mcp.DATA)
        aurora_mcp.DATA, aurora_mcp.session, now = self.dir, None, self.mod.read_bytes()
        self.backups.mkdir()
        old = self.backups / f"t_agent_{time.strftime('%Y%m%d_%H%M%S', time.localtime(time.time() - 1200))}.mod"
        old.write_bytes(b"as it was")
        seen = []
        with mock.patch.object(aurora_mcp, "open_module", lambda module: seen.append(Path(module).read_bytes()) or "It is ready."):
            text = aurora_mcp.taken_back(self.dir / "t.mod", "20 minutes")
        self.assertEqual((seen, "back to how it was" in text, "It is ready." in text), ([b"as it was"], True, True))
        self.assertEqual(copies.kept_of(self.mod, self.backups)[0][1].read_bytes(), now)
        with self.assertRaisesRegex(aurora_mcp.ToolError, "Say one of these"):
            aurora_mcp.taken_back(self.dir / "t.mod", "whenever")


if __name__ == "__main__":
    unittest.main()
