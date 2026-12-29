"""Tests of speaking instead of typing: what a recording becomes, that nobody's voice is kept, and that nothing is fetched before somebody pressed the button that names it. tools/pretend_hex.py stands for Hex:
nothing is downloaded, no microphone listens, and the game isn't needed"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "tools")]
import allowed  # noqa: E402
import dictation  # noqa: E402
import offers  # noqa: E402
import pretend_hex  # noqa: E402
import settings  # noqa: E402
import shelf  # noqa: E402
import turns  # noqa: E402

VOICE = b"\x1aE\xdf\xa3 a recording"  # how a WebM begins


class Spoken(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="spoken_", ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()
        self.answers = self.folder / "answers.json"
        for what in (mock.patch.dict(os.environ, AURORA_HEX="[]"), mock.patch.object(dictation.EAR.it, "home", self.folder / "hex"), mock.patch.object(settings, "FILE", self.folder / "settings.txt"),
                     mock.patch.object(allowed, "TEMP", self.folder / "temp"), mock.patch.object(turns, "game", lambda: ""), mock.patch.object(dictation.EAR.it, "unfit", lambda: "")):
            self.enterContext(what)
        os.environ.pop("AURORA_VOICE_INPUT", None)

    def there(self, **said):
        os.environ["AURORA_HEX"] = pretend_hex.command(self.answers, **said)

    def kept(self):
        return [file.name for file in self.folder.rglob("*") if file.name.startswith("spoken")]


class Heard(Spoken):
    def test_a_recording_becomes_words_and_is_gone(self):
        self.there(says="Build a small inn.")
        self.assertEqual(dictation.answer(kind="audio/webm;codecs=opus", data=VOICE), {"text": "Build a small inn."})
        self.assertEqual(pretend_hex.asked(self.answers), [["transcribe", len(VOICE), VOICE[:4].hex()]])
        self.assertEqual(self.kept(), [])

    def test_it_is_gone_also_when_hex_fails(self):
        self.there(fails="No model")
        self.assertRegex(dictation.answer(kind="audio/ogg", data=VOICE)["trouble"], "^Hex wrote nothing down: No model")
        self.there(waits=60)
        with mock.patch.object(dictation.EAR.it, "write_down", lambda file, really=dictation.EAR.it.write_down: really(file, timeout=0.5)):
            self.assertIn("it was stopped", dictation.answer(kind="audio/mp4", data=VOICE)["trouble"])
        self.assertEqual(self.kept(), [])

    def test_one_that_a_crash_left_behind_goes_with_the_next(self):
        (old := self.folder / "temp" / "spoken_old").mkdir(parents=True)
        (old / "spoken.webm").write_bytes(VOICE)
        (fresh := self.folder / "temp" / "spoken_fresh").mkdir()  # of somebody who speaks just now
        os.utime(old, (time.time() - 3600,) * 2)
        self.there(says="hello")
        dictation.heard(VOICE, "audio/webm")
        self.assertEqual((old.exists(), fresh.exists()), (False, True))

    def test_what_is_no_recording_is_not_even_written(self):
        self.there(says="hello")
        for kind, data in (("text/html", VOICE), ("", VOICE), ("audio/webm", b""), ("audio/webm", bytes(dictation.MOST + 1))):
            self.assertIn("no recording", dictation.answer(kind=kind, data=data)["trouble"])
        self.assertEqual((pretend_hex.asked(self.answers), self.kept()), ([], []))

    def test_it_never_waits_for_an_agent(self):
        """One can speak while it builds. Here all places for its work are taken, and still the words come at once"""
        def works(kind, begun):
            with turns.turn(kind, "an agent"):
                begun.set()
                over.wait(60)
        self.there(says="And a well in front of it.")
        os.environ.pop(turns.WITHIN, None)  # the harness runs these within its own turn
        self.enterContext(mock.patch.object(turns, "main_folder", lambda: self.folder))
        over, places = threading.Event(), [(kind, threading.Event()) for kind in (turns.SMALL, turns.BIG) for _ in range(turns.USUAL[kind].at_once)]
        agents = [threading.Thread(target=works, args=place, daemon=True) for place in places]
        for agent in agents:
            agent.start()
        try:
            for _, begun in places:
                self.assertTrue(begun.wait(30))
            self.assertEqual(dictation.answer(kind="audio/webm", data=VOICE), {"text": "And a well in front of it."})
        finally:
            over.set()
            for agent in agents:
                agent.join(30)


class Asked(Spoken):
    """Without Hex: one press says what it would fetch, a second one fetches it, a no is a no"""
    def test_a_page_learns_what_it_may_say(self):
        said = dictation.answer()
        self.assertEqual((said["choice"], said["here"], said["coming"], said["trouble"]), ("ask", False, "", ""))
        what, how = said["offer"].split("\n")
        self.assertIn("You read it, change it, and send it yourself.", what)
        for words in ("Hex by anomalyco (MIT)", "35 MB from github.com", "puts it into Windows", "731 MB", "never leaves this computer"):
            self.assertIn(words, how)
        self.there()
        self.assertEqual({key: dictation.state()[key] for key in ("here", "offer")}, {"here": True, "offer": ""})

    def test_only_a_press_fetches_it_and_only_once(self):
        with mock.patch.object(subprocess, "Popen") as started:
            dictation.answer()
            started.assert_not_called()
            self.assertEqual(dictation.answer(["on"])["coming"], "Hex is being fetched")
            self.assertEqual(started.call_args.args[0][-2:], [str(HERE / "dictation.py"), "fetch"])
            self.assertEqual(dictation.begins(), dictation.BUSY)
            self.assertEqual(started.call_count, 1)
            self.assertEqual(settings.of("voice input"), "on")
            self.assertEqual(dictation.answer(["off"])["choice"], "off")
            self.there()
            self.assertEqual(dictation.begins(), "Hex is here.")
            self.assertEqual(started.call_count, 1)

    def test_everybody_sees_how_far_it_is_and_what_went_wrong(self):
        def fetched(tells=None, **_):
            tells("hex-setup.exe", 10e6, 35e6)
            seen.append(dictation.state()["coming"])
            time.sleep(1)
            tells("The setup of Hex", 0, 0, "is open: go through it")
            seen.append(dictation.state()["coming"])
            raise OSError("no network")
        seen = []
        with mock.patch.object(dictation.EAR.it, "install", fetched):
            dictation.fetches()
        self.assertEqual(seen, ["Hex is being fetched: 10 of 35 MB", "The setup of Hex is open: go through it"])
        self.assertEqual({key: dictation.state()[key] for key in ("coming", "trouble")}, {"coming": "", "trouble": "no network"})
        with mock.patch.object(dictation.EAR.it, "install", lambda tells=None: self.there()):
            dictation.fetches()
        self.assertEqual({key: dictation.state()[key] for key in ("here", "coming", "trouble")}, {"here": True, "coming": "", "trouble": ""})
        self.assertFalse((self.folder / "hex").exists())

    def test_it_arrives_between_two_looks(self):
        """It wasn't here yet, and a moment later nobody was fetching it any more: so the page said that it was not fetched"""
        with mock.patch.object(dictation, "on_its_way", lambda: self.there() or {}):
            self.assertTrue(dictation.state()["here"])

    def test_one_that_was_cut_off_can_be_begun_again(self):
        """The computer was shut down in the middle: nobody waits for that one for ever"""
        dictation.keeps(words="Hex is being fetched: 3 of 35 MB")
        said = json.loads(dictation.coming().read_text("utf-8"))
        dictation.coming().write_text(json.dumps(said | {"at": time.time() - 2 * dictation.STALE}), "utf-8")
        self.assertEqual(dictation.state()["coming"], "")
        dictation.coming().write_text("half a f", "utf-8")
        self.assertEqual(dictation.state()["coming"], "")

    def test_an_agent_never_starts_it(self):
        """It puts itself into Windows. So prefer("voice input", "on") only keeps the wish, and says who can do the rest"""
        self.assertIn("only the user fetches it", dictation.by_hand("voice input", "on"))
        self.assertEqual((dictation.by_hand("voice input", "off"), dictation.by_hand("image help", "on")), ("", ""))
        self.there()
        self.assertEqual(dictation.by_hand("Voice input ", "ON"), "")

    def test_the_switch_of_the_page_is_there_and_no_card_ever_comes(self):
        [offer] = [one for one in shelf.OFFERS if one.setting == "voice input"]
        self.assertEqual((offer.title, offer.fits("make_thing", {})), ("Voice input", ""))
        with mock.patch.object(subprocess, "Popen") as started:
            self.assertRegex(offer.then("", {}), "^The user has turned voice input on. Hex is being fetched, 35 MB from github.com.*nothing to do for you")
        self.assertEqual(started.call_count, 1)

    def test_a_page_asks_once(self):
        """Whoever has never answered is asked. A not now is kept, or each start would ask again, and the microphone stays"""
        self.assertEqual([dictation.state()[key] for key in ("asks", "choice", "here")], [True, "ask", False])
        self.assertEqual([dictation.answer(["later"])[key] for key in ("asks", "choice", "offer")], [False, "later", dictation.state()["offer"]])
        self.assertIn("35 MB", dictation.state()["offer"])  # whoever presses it is told as before
        settings.put("voice input", "ask")
        with mock.patch.object(dictation.EAR.it, "unfit", lambda: "Not on this computer."):
            self.assertFalse(dictation.state()["asks"])
        dictation.keeps(words="Hex is being fetched")
        self.assertFalse(dictation.state()["asks"])
        dictation.coming().unlink()
        self.there()
        self.assertFalse(dictation.state()["asks"])  # it is here
        settings.put("voice input", "ask")
        offers.answered("voice input", "later")  # the preview page tells the agent's server
        self.assertEqual(settings.of("voice input"), "later")

    def test_the_microphone_says_what_it_needs(self):
        self.assertRegex(dictation.state()["tip"], r"^Speak instead of typing\. For that it needs Hex, 35 MB from github\.com, and its speech model of 731 MB: press, and you are asked before anything is fetched$")
        with mock.patch.object(dictation.EAR.it, "unfit", lambda: "Not on this computer."):
            self.assertIn("you read how it comes to this computer", dictation.state()["tip"])
        self.assertEqual((dictation.state()["leave"], dictation.state()["gathered"]), ([], ""))
        self.there()
        self.assertIn("With the right button of the mouse you can remove Hex", dictation.state()["tip"])

    def test_it_can_go_again(self):
        """After a press that says so. Its own uninstaller does it, every page sees how far it is, and whoever has just removed it isn't asked at once whether they want it"""
        it = dictation.EAR.it
        self.there()
        with mock.patch.object(it, "uninstaller", lambda: ["unins000.exe"]), mock.patch.object(it, "gathers", lambda: "742 MB"), mock.patch.object(subprocess, "Popen") as started:
            said = dictation.state()
            self.assertEqual((said["here"], said["gathered"], said["leave"][1]), (True, "742 MB", "Its own uninstaller opens, and you go through it."))
            self.assertIn("in every other program", said["leave"][0])
            said = dictation.answer(["leave-all"])
            self.assertEqual((started.call_args.args[0][-3:], said["leaves"], said["coming"]), ([str(HERE / "dictation.py"), "goes", "leave-all"], True, "The uninstaller of Hex opens"))
            dictation.answer(["leave"])
            self.assertEqual(started.call_count, 1)  # it is open already
            with mock.patch.object(it, "takes_away", side_effect=OSError("it was closed")):
                dictation.main(["goes", "leave"])
            self.assertEqual({key: dictation.state()[key] for key in ("here", "coming", "trouble", "leaves")}, {"here": True, "coming": "", "trouble": "it was closed", "leaves": True})
            settings.put("voice input", "on")
            with mock.patch.object(it, "takes_away", side_effect=lambda tells, all_of_it: os.environ.update(AURORA_HEX="[]") or self.assertTrue(all_of_it)):
                dictation.main(["goes", "leave-all"])
        self.assertEqual({key: dictation.state()[key] for key in ("here", "coming", "trouble", "leaves", "asks", "choice")}, {"here": False, "coming": "", "trouble": "", "leaves": False, "asks": False, "choice": "later"})

    def test_an_agent_says_who_removes_it(self):
        self.assertEqual(dictation.by_hand("voice input", "off"), "")
        self.there()
        self.assertIn("they do that themselves: a right-click on the microphone", dictation.by_hand("voice input", "off"))

    def test_a_terminal_says_it_in_one_line(self):
        self.assertEqual(dictation.told(), "You can speak instead of typing: /speak says how.")
        self.there()
        self.assertEqual(dictation.told(), "You can speak, too: hold the key of Hex, and what you say lands in this line. Enter sends it.")
        settings.put("voice input", "off")
        self.assertEqual(dictation.told(), "")


class Command(Spoken):
    """/speak of a local agent"""
    def test_it_says_what_comes_before_a_yes(self):
        with mock.patch.object(subprocess, "Popen") as started:
            for words in ("", " how", "on"):
                said = dictation.asked_for(words)
                self.assertRegex(said, r"(?s)Hex by anomalyco.*35 MB from github\.com.*731 MB.*\n/speak yes fetches it\. /speak off")
            started.assert_not_called()
            self.assertIn("Hex is being fetched, 35 MB", dictation.asked_for(" YES "))
            self.assertEqual(started.call_count, 1)
            self.assertEqual(dictation.asked_for(), "Hex is being fetched.")
            dictation.keeps(trouble="no network")
            self.assertRegex(dictation.asked_for(), r"^The last try went wrong: no network\nYou can speak instead of typing")

    def test_with_hex_it_says_how(self):
        self.there(status="ready")
        self.assertRegex(dictation.asked_for(), r"(?s)^Hold the key of Hex and speak.*while your agent works, too\.\nHex says of itself: ready\n")
        self.there()
        self.assertIn("Its key only works while Hex is open", dictation.asked_for("on"))

    def test_it_removes_hex_after_a_second_word(self):
        self.assertIn("nothing to remove", dictation.asked_for("remove"))
        self.there(status="ready")
        self.assertIn("/speak remove takes Hex away again", dictation.asked_for())
        self.assertRegex(dictation.asked_for("remove yes"), "(?s)goes the way it came.*Settings > Apps")  # nobody knows its uninstaller
        with mock.patch.object(dictation.EAR.it, "uninstaller", lambda: ["unins000.exe"]), mock.patch.object(dictation.EAR.it, "gathers", lambda: "742 MB"), mock.patch.object(subprocess, "Popen") as started:
            self.assertRegex(dictation.asked_for("remove"), r"(?s)you can fetch it again.*\n/speak remove yes opens it\. /speak remove all deletes what Hex has gathered, too, 742 MB")
            started.assert_not_called()
            self.assertIn("go through it", dictation.asked_for(" Remove  all"))
            self.assertEqual(started.call_args.args[0][-2:], ["goes", "leave-all"])
            self.assertEqual(dictation.asked_for(), "The uninstaller of Hex opens.")

    def test_a_no_stays(self):
        self.assertIn("/speak on brings it back", dictation.asked_for("off"))
        self.assertEqual((settings.of("voice input"), dictation.told()), ("off", ""))
        dictation.asked_for("on")
        self.assertEqual(settings.of("voice input"), "on")


class Pages(unittest.TestCase):
    def test_no_page_uses_the_recognition_of_the_browser(self):
        """That one sends the voice to whoever made the browser, so it isn't even there for a computer without Hex"""
        read = [path for where in ("previewer/page", "toolset/page", "window/page", "window/shell") for path in (HERE.parent / where).rglob("*") if path.suffix in (".js", ".cjs", ".html")]
        self.assertGreater(len(read), 20)
        self.assertEqual([str(path) for path in read if "speechrecognition" in path.read_text("utf-8", "replace").lower()], [])


class ForJavaScript(Spoken):
    """The two servers in JavaScript ask it as a program"""
    def asks(self, *words, data=b""):
        done = subprocess.run([sys.executable, "-X", "utf8", str(HERE / "dictation.py"), *words], input=data, capture_output=True, timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                              env=os.environ | {"AURORA_HEX_HOME": str(self.folder / "hex"), "AURORA_VOICE_INPUT": "ask"})
        return json.loads(done.stdout.decode("utf-8") or "null"), done.stderr.decode("utf-8")

    def test_it_answers_in_json(self):
        said, trouble = self.asks("state")
        self.assertEqual((said.get("here"), said.get("choice")), (False, "ask"), f"{said} {trouble}")
        self.there(says="Ein kleines Gasthaus, b\u00fcrgerlich.")
        self.assertEqual(self.asks("heard", "audio/webm", data=VOICE)[0], {"text": "Ein kleines Gasthaus, b\u00fcrgerlich."})
        self.assertIn("no recording", self.asks("heard", "audio/webm", data=bytes(dictation.MOST + 9))[0]["trouble"])


if __name__ == "__main__":
    unittest.main()
