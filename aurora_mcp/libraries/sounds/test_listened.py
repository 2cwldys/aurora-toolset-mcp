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
        self.assertEqual(self.heard("a bard who plays music"), [])  # the bard is heard in the hall: nobody shall change the music of the whole area for it
        self.assertEqual([one.words for one in demands.heard("a bard who plays music") if one.kind == "doing"], ["plays music"])

    def test_how_it_is_brought(self):
        self.assertEqual([one.how for one in demands.heard("dripping water") if one.kind == "mood"], ['make_sound(area="AREA", what="dripping water, everywhere")'])

    def test_who_laughs_sings_and_squeaks(self):
        """A crowd that claps was heard as one that cheers, squeaking was a grate, and whoever wanted singing got a spell"""
        how = lambda wish: [one.how for one in demands.heard(wish) if one.kind == "mood"]
        self.assertEqual(how("The crowd laughs and claps."), ['make_sound(area="AREA", what="a laughing crowd, everywhere")', 'make_sound(area="AREA", what="a clapping crowd, everywhere")'])
        self.assertEqual(how("applause"), ['make_sound(area="AREA", what="a clapping crowd, everywhere")'])
        self.assertIn("as_pl_chantingm1", how("singing")[0])
        self.assertNotIn("as_pl_chantingm1", how("A haunted crypt. singing.")[-1])
        self.assertIn('make_sound(area="AREA", what="squeaking rats, everywhere")', how("A cellar with rats. squeaking."))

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
        self.assertEqual(self.heard("A temple with sick people who moan."), ["moan"])  # there was a sound called "who moan"
        self.assertEqual(self.heard("a dog that barks at strangers"), [])

    def test_a_list_of_noises_at_the_end_of_a_wish(self):
        """Nobody is said to make them, so they were taken for things to put there, or for nothing"""
        self.assertEqual(self.heard("A mill. Bubbling, hammering and singing."), ["Bubbling", "hammering", "singing"])
        self.assertEqual(self.heard("A mill. Heat, rumbling and hissing."), ["rumbling", "hissing"])
        self.assertEqual(self.heard("A mill. Whispering and applause out of nowhere."), ["Whispering", "applause"])
        self.assertEqual(self.heard("Sounds: squeaking rats, a far rumbling and dripping water."), ["squeaking rats", "rumbling", "dripping water"])
        self.assertEqual(self.heard("Two smiths, hammering and singing."), [])  # they do it
        self.assertIn('name="Singing"', next(one.how for one in demands.heard("A mill. Bubbling and singing.") if one.words == "singing"))  # the game has only something like it, and it was called "Sound"

    def test_an_animal_of_somebody_is_there_and_heard(self):
        """The whole of "their dog barks" was a sound, so nobody made the dog"""
        self.assertEqual([(one.words, one.how) for one in listened.hears("Three children play. Their dog barks.")], [("barks", 'make_sound(area="AREA", what="dog barks, everywhere")')])
        self.assertEqual([one.words for one in listened.hears("Two dogs bark.")], ["Two dogs bark"])

    def test_wind_that_nobody_hears_is_not_done(self):
        """The grass moved, so the count said that it was there"""
        wind = next(one for one in demands.heard("A village in rain and wind.") if one.words == "wind")
        self.assertEqual(listened.checks(wind, area(), ("land",)), (MISSING, "it blows there, and nobody hears it", True, 'make_sound(area="AREA", what="wind, everywhere")'))
        self.assertIsNone(listened.checks(wind, area(("Wind", "al_wt_gustcavrn1")), ("land",)))  # how strong it blows, air.py sees

    def test_now_and_then_is_no_part_of_the_sound(self):
        self.assertIn('what="a groan, everywhere"', next(one.how for one in demands.heard("One hears a groan now and then.") if one.kind == "mood"))

    def test_the_time_is_no_part_of_the_noise(self):
        """"At night wolves howl" was night wolves, and a pack of them came"""
        for wish in ("At night wolves howl.", "At dusk frogs croak."):
            self.assertEqual([one.kind for one in demands.heard(wish) if one.kind == "person"], [], wish)


if __name__ == "__main__":
    unittest.main()
