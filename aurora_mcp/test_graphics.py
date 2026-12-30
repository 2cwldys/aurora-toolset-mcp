"""Tests of how the graphics card is shared: with a made-up card. No model is loaded, and nothing is painted"""
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import graphics
import turns


class Shared(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="card_", ignore_cleanup_errors=True))).resolve()
        self.enterContext(mock.patch.object(turns, "main_folder", lambda: self.home))
        self.enterContext(mock.patch.object(graphics, "OFTEN", 0.005))
        self.used = 3.0
        self.enterContext(mock.patch.object(graphics, "memory", lambda: None if self.used is None else (self.used, 16.0)))

    def until(self, what):
        end = time.monotonic() + 60
        while not what():
            self.assertLess(time.monotonic(), end, "it never came")
            time.sleep(0.005)

    def test_there_is_room_only_with_some_to_spare(self):
        self.assertEqual([graphics.room_for(gb) for gb in (4, 13 - graphics.SPARE, 13 - graphics.SPARE + 0.1, 13)], [True, True, False, False])
        self.assertEqual([graphics.room_for(8, crowded) for crowded in (0, 1.0, 4.5, 4.6)], [True, True, True, False], "more than what was too little once")
        self.assertFalse(graphics.room_for(0), "nobody knows yet what it needs")
        self.used = None
        self.assertFalse(graphics.room_for(1), "nobody can say how full the card is")

    def test_what_a_work_needs_is_measured_at_its_peak(self):
        with graphics.at_work("The painter", "Paints a picture") as work:
            self.assertEqual(work.began, 3.0)
            for used in (7.5, 9.25, 4.0):
                self.used = used
                self.until(lambda used=used: work.most >= used)
        self.assertEqual(work.peak, 6.25)

    def test_without_a_known_card_nothing_is_measured(self):
        self.used = None
        with graphics.at_work("The painter", "Paints a picture") as work:
            time.sleep(0.05)
        self.assertIsNone(work.peak)

    def test_the_others_learn_who_works_and_for_how_long(self):
        self.assertIsNone(graphics.now())
        with mock.patch.object(graphics, "SIGN", 0.01), graphics.at_work("The painter", "Paints  a\npicture", beside=True):
            first = graphics.now()
            self.assertEqual({key: first[key] for key in ("name", "does", "beside")}, {"name": "The painter", "does": "Paints a picture", "beside": True})
            self.until(lambda: (graphics.now() or first)["at"] > first["at"])  # it goes on giving signs of life
        self.assertIsNone(graphics.now())
        self.assertEqual(list(graphics.file().parent.iterdir()), [], "nothing is left behind")

    def test_a_model_waits_for_whoever_works_there_even_without_a_place_in_the_line(self):
        """A program that runs within a turn takes no second place, so nobody saw the painter, and the model came back in the middle of the picture"""
        self.assertEqual(graphics.who_needs_it(), [])
        with graphics.at_work("The painter", "Paints a picture"):
            self.assertEqual(graphics.who_needs_it(), ["The painter"])
        with mock.patch.dict(os.environ), graphics.at_work("The painter", "Paints a picture", beside=True):
            os.environ.pop(turns.WITHIN, None)
            with turns.turn(turns.CARD, "a picture from words"):
                self.assertEqual(graphics.who_needs_it(), [])
        with mock.patch.dict(os.environ):
            os.environ.pop(turns.WITHIN, None)
            with turns.turn(turns.CARD, "a picture from words"):
                self.assertEqual(graphics.who_needs_it(), ["a-picture-from-words"])

    def test_who_fell_is_not_there_any_more(self):
        graphics.file().parent.mkdir(parents=True)
        for text, there in ((json.dumps({"name": "The painter", "does": "", "beside": True, "at": time.time() - 5}), True), (json.dumps({"name": "The painter", "does": "", "beside": True, "at": time.time() - 60}), False),
                            ("{", False), ("[]", False), ("{}", False)):
            graphics.file().write_text(text, "utf-8")
            with self.subTest(text):
                self.assertEqual(bool(graphics.now()), there)

    def test_a_fault_ends_it_too(self):
        with self.assertRaises(RuntimeError), graphics.at_work("The painter", "Paints a picture"):
            raise RuntimeError
        self.assertIsNone(graphics.now())
        self.assertFalse([one for one in threading.enumerate() if one.name == "card"])

    def test_the_memory_of_a_model_that_leaves_is_waited_for(self):
        self.used, before = 12.0, (12.0, 16.0)

        def leaves():
            time.sleep(0.05)
            self.used = 5.5
        thread = threading.Thread(target=leaves)
        thread.start()
        self.assertTrue(graphics.became_free(7, before, patience=60))
        thread.join()
        self.assertTrue(graphics.became_free(7, before, patience=0.05), "it was gone before anybody looked")
        self.assertFalse(graphics.became_free(7, (5.5, 16.0), patience=0.05), "somebody else took its room")
        self.used = None
        self.assertFalse(graphics.became_free(7, None, patience=60), "nobody can say it, so nobody waits")


@unittest.skipUnless(sys.platform == "win32", "the driver is asked on Windows only")
class Driver(unittest.TestCase):
    def test_a_computer_without_such_a_driver_says_nothing(self):
        with mock.patch.object(graphics.ctypes, "WinDLL", side_effect=OSError):
            self.assertIsNone(graphics.memory([]))
        with mock.patch.dict(os.environ, SystemRoot=r"C:\nowhere"):
            self.assertIsNone(graphics.memory([]))


if __name__ == "__main__":
    unittest.main()
