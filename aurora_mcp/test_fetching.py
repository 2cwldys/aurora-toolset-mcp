"""Tests of what is fetched beside the talk: with a pretend lamp, so nothing is downloaded"""
import sys
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import allowed
import fetching
import settings


class Lamp:
    """What an extra_NAME.py in tools/ would be"""
    title = "The lamp"

    def __init__(self, here=False, fits=True):
        self.here, self.fits, self.fetches, self.fails, self.gate, self.newer, self.kept = here, fits, 0, "", threading.Event(), "", {}
        self.gate.set()

    def installed(self):
        return self.here

    def unfit(self):
        return "" if self.fits else "This needs a socket."

    def to_download(self):
        return 400_000_000

    def costs(self):
        return "400 MB from lamps.example"

    def install(self, tells):
        self.fetches += 1
        tells("bulb", 100_000_000, 100_000_000)
        tells("shade", 50_000_000, 300_000_000)
        self.gate.wait(120)
        if self.fails:
            raise ValueError(self.fails)
        self.here = True

    def notes(self):
        return self.kept

    def is_due(self):
        return bool(self.newer)

    def renew(self, say):
        said, self.newer = self.newer, ""
        return said


class Fetched(unittest.TestCase):
    def setUp(self):
        self.lamp = Lamp()
        self.one = fetching.Fetched("lamp", net="lamp", updates="lamp updates")
        self.one.extra = self.lamp
        self.asked, self.may = [], True
        for what in (mock.patch.object(allowed, "online", self.asked.append), mock.patch.object(allowed, "may_go_online", lambda net: self.may), mock.patch.object(settings, "of", lambda name: "on")):
            what.start()
            self.addCleanup(what.stop)

    def test_it_comes_once_and_then_it_is_here(self):
        self.assertEqual((self.one.lacks(), self.one.costs()), (True, "400 MB from lamps.example"))
        self.assertEqual(self.one.meanwhile(), "")
        self.assertEqual((self.lamp.fetches, self.asked), (1, ["lamp"]))  # the user's yes was looked for first
        self.assertEqual((self.one.meanwhile(), self.lamp.fetches, self.one.lacks(), self.one.costs()), ("", 1, False, ""))

    def test_without_a_yes_nothing_is_fetched(self):
        with mock.patch.object(allowed, "online", side_effect=allowed.NotAllowed("no")), self.assertRaises(allowed.NotAllowed):
            self.one.meanwhile()
        self.assertEqual((self.lamp.fetches, self.one.download), (0, None))

    def test_nobody_waits_long_for_it(self):
        self.lamp.gate.clear()
        clock = [0.0]
        with mock.patch.object(fetching.time, "monotonic", lambda: clock[0]), mock.patch.object(fetching.time, "sleep", lambda seconds: clock.__setitem__(0, clock[0] + seconds)):
            said = self.one.meanwhile()
        self.assertRegex(said, r"^The lamp is being fetched, \d+ of 400 MB so far\. That goes on by itself: tell the user, go on with something else")
        self.lamp.gate.set()
        self.assertEqual(self.one.meanwhile(), "")
        self.assertEqual(self.lamp.fetches, 1)

    def test_what_went_wrong_is_said_once_and_then_tried_again(self):
        self.lamp.fails = "lamps.example does not answer"
        self.assertEqual(self.one.meanwhile(), "The lamp isn't ready: lamps.example does not answer")
        self.lamp.fails = ""
        self.assertEqual((self.one.meanwhile(), self.lamp.fetches), ("", 2))

    def test_one_that_is_here_and_does_not_start_is_no_success(self):
        """Such as a program that a virus scanner holds back: its files are there, and nothing works"""
        def install(tells):
            self.lamp.here = True
            raise ValueError("Windows does not let lamp.exe start")
        self.lamp.install = install
        self.assertEqual(self.one.meanwhile(), "The lamp isn't ready: Windows does not let lamp.exe start")

    def test_where_it_is_of_no_use_nothing_is_fetched(self):
        self.lamp.fits = False
        self.assertEqual((self.one.lacks(), self.one.costs(), self.one.meanwhile(), self.lamp.fetches), (False, "", "This needs a socket. So go on without.", 0))

    def renewed(self):
        self.one.keeps_up()
        if self.one.renewing:
            self.one.renewing.join(120)
        return self.one.told()

    def test_a_newer_one_is_told_once(self):
        self.lamp.newer = "The lamp is now 2.0. It was tried beside 1.0, and did the same in 3 seconds."
        self.assertIn("The lamp is now 2.0", self.renewed())
        self.assertEqual((self.renewed(), self.one.told()), ("", ""))
        self.lamp.newer = "The lamp is up to date: 2.0."
        self.assertEqual(self.renewed(), "")  # nobody needs to hear that

    def test_it_only_looks_where_the_user_wants_that(self):
        self.lamp.newer = "The lamp is now 2.0"
        with mock.patch.object(settings, "of", lambda name: "off"):
            self.assertEqual(self.renewed(), "")
        self.may = False
        self.assertEqual(self.renewed(), "")
        self.lamp.kept = {"weekly": True}  # they said yes in the window of its script
        self.assertIn("is now 2.0", self.renewed())

    def test_each_extra_can_be_opened_from_here(self):
        for file in sorted(fetching.TOOLS.glob("extra_*.py")):
            name = file.stem.removeprefix("extra_")
            one = fetching.Fetched(name, net=name)
            self.assertEqual(one.it.name, name)
            self.assertIn(one.named(), (one.it.title, one.it.title.replace("The ", "the ")))


if __name__ == "__main__":
    unittest.main()
