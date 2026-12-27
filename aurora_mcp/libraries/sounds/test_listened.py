"""Tests of the sounds and the music in a wish. The areas are made up, neither the game nor the toolset is needed"""
import io
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the engine
import find_game  # noqa: E402, F401  must come before nwn.environ is used
from nwn import gff

import creatures
import demands
import moods
import shelf

shelf.load()
import listened  # noqa: E402  the shelf knows where it stands
from demands import MISSING, THERE, WRONG  # noqa: E402


def area(*sounds, **background):
    root, out = gff.Struct(0xFFFFFFFF), io.BytesIO()
    root["AreaProperties"] = gff.Struct(100, **{name: gff.Int(n) for name, n in background.items()})
    root["SoundList"] = gff.List([gff.Struct(6, LocName=creatures.text(name), Tag=gff.CExoString("S"), Sounds=gff.List([gff.Struct(0, Sound=gff.ResRef(file))])) for name, file in sounds])
    gff.write(out, root, b"GIT ")
    return {"land.git": out.getvalue()}


class Listened(unittest.TestCase):
    def heard(self, wish):
        return [one.words for one in demands.heard(wish) if one.kind == "mood"]

    def state(self, wish, files):
        return [listened.checks(one, files, ("land",))[0] for one in demands.heard(wish) if one.kind == "mood"]

    def test_the_words_for_it(self):
        self.assertEqual(self.heard("One shall hear gulls and waves."), ["shall hear gulls", "waves"])
        self.assertEqual(self.heard("There is soft music"), ["soft music"])
        self.assertEqual(self.heard("fog, and war drums far away"), ["fog", "war drums far away"])  # and no drums to put there
        self.assertEqual(self.heard("a cook who hears everything"), [])
        self.assertEqual(self.heard("a bard who plays music"), ["music"])

    def test_how_it_is_brought(self):
        self.assertEqual([one.how for one in demands.heard("dripping water") if one.kind == "mood"], ['make_sound(area="AREA", what="dripping water, everywhere")'])

    def test_music(self):
        self.enterContext(mock.patch.object(moods, "table", lambda name, haks=(): [{}] * 91))  # as many as the game has
        self.assertEqual(self.state("soft music", area()), [MISSING])
        self.assertEqual(self.state("soft music", area(MusicDay=25)), [THERE])
        self.assertEqual(self.state("tavern music", area(MusicDay=25)), [WRONG])
        self.assertEqual(self.state("tavern music", area(MusicDay=22)), [THERE])
        self.assertEqual(self.state("no music", area(MusicDay=22)), [WRONG])
        self.assertEqual(self.state("no music", area()), [THERE])
        self.assertEqual(self.state("tavern music", area(MusicDay=91)), [THERE])  # a tune of their own, in a row behind those of the game
        self.assertEqual(self.state("no music", area(MusicDay=91)), [WRONG])

    def test_sounds_in_the_background_and_placed_ones(self):
        self.assertEqual(self.state("hear gulls and waves", area(AmbientSndDay=108)), [MISSING, THERE])
        self.assertEqual(self.state("hear gulls and waves", area(("Sea Gulls", "as_an_gull1"))), [THERE, MISSING])

    def test_wind_and_magic_have_sounds_of_their_own(self):
        self.assertIn("howls", self.heard("a tower where the wind howls"))
        self.assertEqual([one.how for one in demands.heard("soft magical light and sounds") if one.words == "sounds"], ['make_sound(area="AREA", what="magical chimes, everywhere")'])
        howls = next(one for one in demands.heard("the wind howls") if one.words == "howls")
        self.assertEqual(listened.checks(howls, area(("Howling Wind", "as_wt_gustsoft1")), ("land",))[0], THERE)

    def test_no_background_of_the_game_plays_drums(self):
        self.assertEqual(self.state("war drums far away", area(AmbientSndDay=108)), [MISSING])


    def test_who_makes_a_sound_is_heard(self):
        self.assertEqual(self.heard("Crickets chirp, a bell that tolls."), ["Crickets chirp", "a bell that tolls"])
        self.assertEqual(self.heard("A yard. Ravens, an owl and a dog."), ["Ravens", "an owl", "a dog"])
        self.assertEqual(self.heard("applause and laughter"), ["applause", "laughter"])
        self.assertEqual(self.heard("a dog that barks at strangers"), [])

    def test_now_and_then_is_no_part_of_the_sound(self):
        self.assertIn('what="a groan, everywhere"', next(one.how for one in demands.heard("One hears a groan now and then.") if one.kind == "mood"))


if __name__ == "__main__":
    unittest.main()
