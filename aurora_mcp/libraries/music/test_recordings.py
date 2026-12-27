"""Tests of which sound a tune gets: recorded instruments or computed ones. The words and the notes are the same with both"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import allowed  # noqa: E402
import composer  # noqa: E402
import playing  # noqa: E402
import recorded  # noqa: E402
import recordings  # noqa: E402
import tracks  # noqa: E402
from test_music import by_frames, by_mark  # noqa: E402
from test_recorded import BIG, Folder, written  # noqa: E402


class Choosing(Folder):
    def setUp(self):
        super().setUp()
        self.by = []
        for where, what, new in ((composer, "played", lambda tune: self.by.append(("computed", tune)) or by_mark(tune)), (recorded, "played", lambda tune, font: self.by.append((font.path.name, tune)) or by_mark(tune)),
                                 (tracks, "mp3", by_frames), (allowed, "WORKSPACE", self.folder / "workspace"), (playing, "folder", lambda: self.folder), (recordings, "fetched", lambda: self.big)):
            self.enterContext(mock.patch.object(where, what, new))
        allowed.WORKSPACE.mkdir()
        self.big = None
        recordings.opened.clear()
        recordings.seen.clear()

    def made(self, words):
        order, = playing.read(words)
        track, told = playing.played(order)
        return track, " ".join(told)

    def test_real_ones_play_as_soon_as_they_are_here(self):
        before, told = self.made("a merry dance with a fiddle")
        self.assertIn(r"tools\install_instruments.cmd", told)
        self.big = written(self.folder / BIG, {(0, 24): [{}]})
        after, told = self.made("a merry dance with a fiddle")
        self.assertRegex(told, "Real, recorded instruments play, from GeneralUser GS")
        back, told = self.made("a merry dance with a fiddle, without the recordings")
        self.assertNotIn("recorded", told)
        self.assertEqual([by for by, _ in self.by], ["computed", BIG])  # the third was here already
        self.assertEqual((self.by[0][1].notes, before.code, before.title), (self.by[1][1].notes, back.code, "a merry dance with a fiddle"))
        self.assertNotEqual(before.code, after.code)  # the one that somebody has already keeps its file
        for words, by in (("a sad harp with computed instruments", "computed"), ("a sad harp, without the recordings, with real instruments", BIG), ("a slow harp in the old sound", "computed"), ("a slow harp with no recorded instruments", "computed")):
            self.made(words)
            self.assertEqual(self.by[-1][0], by, words)
        with mock.patch.dict("os.environ", {"AURORA_REAL_INSTRUMENTS": "off"}):
            self.assertEqual(self.made("a sad song")[1], "")
            self.assertEqual(self.by[-1][0], "computed")
            self.made("a sad song with real instruments")
            self.assertEqual(self.by[-1][0], BIG)

    def test_a_word_about_the_sound_changes_no_note(self):
        """The words give a tune its chance, so "without the recordings" must not stand among them"""
        for words in ("a merry dance, without the recordings", "without the recordings, a merry dance", "a merry dance with real instruments", "a merry dance with the recordings", "a merry dance"):
            self.assertEqual(recordings.apart(words)[0], "a merry dance", words)
        for words in ("a song about real life", "a merry dance with a fiddle", "without drums"):
            self.assertEqual(recordings.apart(words), (words, "", ""))
        self.assertTrue(playing.CHANGE.fullmatch("without the recordings") and playing.CHANGE.fullmatch("real instruments"))
        order, = playing.read("without the recordings", {"day": "a merry dance", "night": "a merry dance", "battle": None})
        self.assertEqual(order.words, "a merry dance, without the recordings")

    def test_a_file_of_the_users_own(self):
        """In workspace it plays by itself. Named with its path it plays once, and only its name goes into the module"""
        self.big = written(self.folder / BIG, {(0, 24): [{}]})
        there = written(self.folder / "My Band.sf2", {(0, 46): [{}]})
        with mock.patch.object(allowed, "always", lambda: [(self.folder, True)]):
            for words in (f"a slow dance, with {there}", f'a merry dance with "{there}"', "a merry dance, with My Band.sf2, slower", "a sad dance, with my band.sf2"):
                track, told = self.made(recordings.short(words))
                self.assertEqual(self.by.pop()[0], "My Band.sf2", words)
                self.assertNotIn(str(self.folder), track.title)
                self.assertIn("from My Band.sf2", told)
        with mock.patch.object(allowed, "always", lambda: []), self.assertRaisesRegex(Exception, "outside of what the agent may open"):
            self.made(f"a harp, with {there}")
        recordings.seen.clear()
        with self.assertRaisesRegex(ValueError, r"There is no Other\.sf2\. Put it into .*Nothing was changed"):
            self.made("a harp, with Other.sf2")
        with mock.patch.object(allowed, "always", lambda: [(self.folder, True)]):
            written(allowed.WORKSPACE / "own.sf2", {(0, 24): [{}]})
            self.made("a quiet lute")
            self.assertEqual(self.by[-1][0], "own.sf2")

    def test_a_damaged_one_stops_nothing(self):
        """The tune is computed then, and the answer says why. Whoever has named the file hears that nothing was changed"""
        (allowed.WORKSPACE / "bad.sf2").write_bytes(b"RIFF and nothing else")
        self.assertIn("bad.sf2 is no SoundFont (.sf2). So the instruments are computed.", self.made("a merry dance")[1])
        with mock.patch.object(allowed, "always", lambda: [(self.folder, True)]), self.assertRaisesRegex(ValueError, r"bad\.sf2 is no SoundFont .*Nothing was changed"):
            self.made("a merry dance, with bad.sf2")
        written(allowed.WORKSPACE / "bad.sf2", {(5, 5): [{}]})
        self.assertIn("bad.sf2 has none of the instruments that are needed here", self.made("a sad dance")[1])

    def test_a_machine_is_computed_always(self):
        self.big = written(self.folder / BIG, {(0, 24): [{}]})
        for words in ("a chiptune for the tavern", "dungeon synth for the crypt", "a chiptune with a lute"):
            track, told = self.made(words)
            self.assertEqual((self.by[-1][0], told), ("computed", ""), words)
            self.assertRegex(track.code, r"^mus_[a-z]{1,6}_[0-9a-f]{5}$")

    def test_the_page_offers_them_once_they_would_help(self):
        band = mock.Mock(installed=lambda: False, unfit=lambda: "", costs=lambda: "32 MB from raw.githubusercontent.com", title="The band", **{"install.side_effect": OSError("no network")}, to_download=lambda: 32e6)
        allowed_, given = [], {"what": "a merry dance"}
        self.enterContext(mock.patch.multiple(recordings.BAND, extra=band, download=None))
        self.enterContext(mock.patch.object(recordings, "given_up", []))
        self.enterContext(mock.patch.multiple(recordings.allowed, go_online=lambda *more: allowed_.append(more), online=lambda what: None))
        self.assertRegex(recordings.offered("make_music", given), r"computed.*S\. Christian Collins, which is free for any music.*32 MB from")
        self.assertEqual([recordings.offered(*one) for one in (("make_thing", given), ("make_music", {"what": "a dance, without the recordings"}), ("make_music", {"what": "a chiptune"}))], [""] * 3)
        self.assertIn("Call make_music again with the same words", recordings.wanted("make_music", given))
        self.assertEqual(allowed_, [(recordings.NET, True)])
        self.assertFalse(recordings.lacking())
        with mock.patch.dict("os.environ", {"AURORA_REAL_INSTRUMENTS": "on"}):
            self.assertTrue(recordings.lacking())
            self.assertRegex(playing.given("a merry dance"), r"(?s)The band isn't ready: no network\n.*the instruments are computed: call this again")
            self.assertFalse(recordings.lacking())  # it is said once, and nobody waits for them any more
        written(allowed.WORKSPACE / "own.sf2", {(0, 24): [{}]})
        self.assertEqual(recordings.offered("make_music", given), "")


if __name__ == "__main__":
    unittest.main()
