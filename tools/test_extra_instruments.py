"""Tests of the recorded instruments as an extra, with a pretend GitHub and a small SoundFont that the test writes itself: nothing is downloaded, and nobody hears anything"""
import contextlib
import hashlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extras  # first: it knows where the others lie
import engine
import extra_instruments

sys.path.append(extra_instruments.LIBRARY)
import recorded  # noqa: E402
from test_recorded import written  # noqa: E402

NEWER = "ab" * 20


def git_number(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


class Band(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="band_"))).resolve() / "instruments"
        self.band = extra_instruments.Instruments()
        self.band.home = self.home
        self.home.mkdir()
        presets = {player.presets[0]: [{}] for player in recorded.BAND.values()}
        self.whole = written(self.home / "GeneralUser-GS.sf2", presets).read_bytes()
        presets.pop((0, 46))
        self.poor = written(self.home / "poor.sf2", presets).read_bytes()
        (self.home / "poor.sf2").unlink()
        self.band.pinned = {**self.band.pinned, "file": {"file": "GeneralUser-GS.sf2", "size": len(self.whole), "checksum": hashlib.sha256(self.whole).hexdigest()}, "terms": {"file": "LICENSE.txt", "size": 4, "checksum": "aa"}}
        (self.home / "LICENSE.txt").write_bytes(b"free")

    def offered(self, data, revision=NEWER):
        """The project on GitHub has this file now"""
        said = lambda url: [{"sha": revision, "commit": {"committer": {"date": "2027-03-01T10:00:00Z"}}}] if "/commits?" in url else [{"name": "README.md", "size": 1, "sha": "00"}, {"name": "GeneralUser-GS.sf2", "size": len(data), "sha": git_number(data)}]
        self.enterContext(mock.patch.object(extras, "asked", said))
        self.enterContext(mock.patch("urllib.request.urlopen", lambda *_, **__: contextlib.closing(Answer(data))))
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))

    def test_each_instrument_is_tried(self):
        self.assertTrue(self.band.installed())
        self.assertGreater(self.band.works("program"), 0)
        self.band.file().write_bytes(self.poor)
        with self.assertRaisesRegex(engine.Problem, "it has no harp"):
            self.band.works("program")
        self.band.file().write_bytes(b"no sound at all")
        with self.assertRaisesRegex(engine.Problem, r"GeneralUser-GS\.sf2 is no SoundFont"):
            self.band.works("program")

    def test_a_newer_file_takes_over_once_it_plays_everything(self):
        """The project has no releases: the newest is the last commit that changed the file, and GitHub's own number of the file says whether it came whole"""
        self.assertTrue(self.band.installed())
        self.offered(self.whole, self.band.pinned["revision"])
        self.assertIn("is up to date: 2.0.3", self.band.renew())
        newer = self.whole + b"JUNK\0\0\0\0"
        self.offered(newer)
        self.assertIn("The band is now of 2027-03-01. It was tried first.", self.band.renew(lambda words: None))
        self.assertEqual((self.band.file().read_bytes(), sorted(file.name for file in self.home.iterdir()), self.band.installed()), (newer, ["GeneralUser-GS.sf2", "LICENSE.txt", "notes.json"], True))
        self.assertIn(NEWER, self.band.pieces()[0].site)
        self.assertIn("is up to date: of 2027-03-01", self.band.renew())

    def test_one_that_lacks_an_instrument_goes_away(self):
        self.offered(self.poor)
        self.assertIn("was no good here: it has no harp. The old one stays", self.band.renew(lambda words: None))
        self.assertEqual((self.band.file().read_bytes(), self.band.installed()), (self.whole, True))
        self.assertIn("is up to date: 2.0.3", self.band.renew(lambda words: self.fail("it was tried again")))

    def test_without_internet_the_old_one_goes_on(self):
        with mock.patch.object(extras, "asked", side_effect=OSError("no network")):
            self.assertIn("The one that is here goes on working", self.band.renew())

    def test_its_licence_is_shown_before_the_question(self):
        self.band.file().unlink()
        out, asked = io.StringIO(), []
        with mock.patch.object(extras, "named", lambda name: self.band), contextlib.redirect_stdout(out), mock.patch("builtins.input", lambda question: asked.append(out.getvalue()) or "no"):
            self.assertEqual(extras.main(["instruments"]), 1)
        self.assertRegex(asked[0], r"(?s)without restriction for your own music creation.*cannot be 100% sure.*This downloads the recorded instruments of GeneralUser GS")
        self.assertIn("Nothing was downloaded.", out.getvalue())
        self.assertEqual(self.band.told().count("raw.githubusercontent.com"), 1)


class Answer(io.BytesIO):
    status = 200


class Download(unittest.TestCase):
    def test_a_file_is_known_by_the_number_that_git_gives_it(self):
        data, home = b"some sound" * 50, Path(self.enterContext(tempfile.TemporaryDirectory(prefix="band_")))
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        with mock.patch("urllib.request.urlopen", lambda *_, **__: contextlib.closing(Answer(data))):
            for checksum in (f"git:{git_number(data)}", hashlib.sha256(data).hexdigest()):
                self.assertEqual(engine.download("a.sf2", len(data), checksum, "https://x.example/", home).read_bytes(), data)
            for checksum in (f"git:{'0' * 40}", git_number(data), f"git:{hashlib.sha256(data).hexdigest()}"):
                with self.assertRaisesRegex(engine.Problem, "damaged on the way"):
                    engine.download("a.sf2", len(data), checksum, "https://x.example/", home)


if __name__ == "__main__":
    unittest.main()
