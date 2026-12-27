"""Tests of the two kinds of tunes that machines play: an old game, and an old synthesizer on a tape. And that nothing of this has changed a tune that somebody has"""
import hashlib
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import composer  # noqa: E402
import hoped  # noqa: E402
import instruments  # noqa: E402
import musical  # noqa: E402
import styles  # noqa: E402
from test_music import hertz_of  # noqa: E402


class Machines(unittest.TestCase):
    """Sounds of an old game, and of an old synthesizer"""
    def test_they_are_heard_from_the_words_and_go_with_a_place(self):
        style = lambda words: styles.understood(words).style
        for words in ("a chiptune", "8-bit music", "a retro game tune", "chip music", "music like in an old video game"):
            self.assertEqual((style(words).lead, style(words).how, styles.understood(words).unused), ("square wave", "arpeggio", []), words)
        for words in ("dungeon synth", "dark ambient music", "slow synth music"):
            self.assertEqual((style(words).pad, style(words).mode, styles.understood(words).unused), ("warm pad", "minor", []), words)
            self.assertLess(style(words).beats, 70)
        for place in ("a tavern", "a battle", "a waltz", "the desert"):
            plain, chip, synth = style(place), style(f"a chiptune for {place}"), style(f"dungeon synth for {place}")
            self.assertEqual((chip.mode, chip.meter, chip.beat, chip.lead), (plain.mode, plain.meter, plain.beat, "square wave"), place)
            self.assertTrue(synth.meter == plain.meter and synth.beats < 73 and synth.mode not in ("major", "mixolydian", "lydian"), place)
        self.assertEqual((style("a chiptune with a flute").lead, style("a chiptune without drums").drums, style("a chiptune with drums for a temple").drums), ("flute", "", "chip drums"))
        self.assertEqual((styles.understood("8-bit battle music").when, styles.understood("a chiptune").machine, styles.understood("a dungeon").machine), (("battle",), True, False))
        self.assertTrue(style("a dungeon") == style("a cave"))  # the word alone is still a place

    def test_a_wish_for_one_is_a_wish_for_own_music(self):
        for words, own in (("a chiptune", True), ("with a chiptune by night", True), ("dungeon synth", True), ("8-bit music", True), ("a dungeon with music", False)):
            self.assertEqual(musical.is_own(words), own, words)
        for wish, heard in (("A tavern with a chiptune and a cat", ["a chiptune"]), ("A dark dungeon with dungeon synth, and a troll", ["dungeon synth"]), ("A dark dungeon with a troll", [])):
            self.assertEqual([one.words for one in hoped.hears(wish)], heard, wish)

    def test_an_old_game_plays_right_on_time(self):
        tune = composer.composed("a chiptune for the tavern", 1, 20)[0]
        eighth = 60 / tune.style.beats / 3
        early = tune.seconds - composer.FADES - 2 * tune.bar
        self.assertTrue(all(abs(note.start / eighth * 4 - round(note.start / eighth * 4)) < 1e-6 for note in tune.notes["chords"] if note.start < early))  # four tones in each eighth
        self.assertEqual({note.kind for note in tune.notes["drums"]}, {"chip kick", "chip snare", "chip hat"})
        self.assertEqual(len({(note.start, note.kind) for note in tune.notes["drums"]}), len(tune.notes["drums"]))
        kicks = [abs(v) for v in instruments.note("chip kick", 60, 2, 3, 0)]
        self.assertLessEqual(len({round(v / 0.05) for v in kicks[100:-100]}), 16)  # as loud as one of a few steps

    def test_one_hears_them(self):
        for words, seconds in (("a chiptune", 8), ("dungeon synth", 12)):
            left, right = composer.played(composer.composed(words, 1, seconds)[0])
            self.assertTrue(6000 < max(map(abs, left)) <= 32000, words)
            self.assertLess(abs(sum(left)) / len(left), 200, words)
        high = lambda values: sum(abs(a - b) for a, b in zip(values, values[1:])) / sum(map(abs, values))
        self.assertLess(high(left), 0.35)  # the tape has taken what is highest

    def test_an_echo_and_a_tape(self):
        beat = [0.0] * 100 + [1.0] + [0.0] * 60000
        out = composer.repeated(beat, 0.5)
        late = int(0.5 * composer.RATE)
        self.assertEqual(out[100], 1.0)
        self.assertTrue(0.3 < sum(out[100 + late - 3:100 + late + 4]) < 0.5 and 0.1 < sum(out[100 + 2 * late - 3:100 + 2 * late + 4]) < 0.25)
        tone = [math.sin(2 * math.pi * 440 * n / composer.RATE) for n in range(composer.RATE * 2)]
        lane, other = composer.taped(tone, tone)
        self.assertEqual((len(lane), len(other)), (len(tone),) * 2)
        self.assertNotEqual(lane, other)  # each side hisses by itself
        clean = lambda values: [sum(values[n:n + 9]) for n in range(len(values) - 9)]
        speeds = [hertz_of(clean(lane[n:n + 4000]), composer.RATE) for n in range(2000, 38000, 4000)]
        self.assertTrue(all(abs(1200 * math.log2(one / 440)) < 9 for one in speeds), speeds)
        self.assertGreater(max(speeds) - min(speeds), 0.2)

    def test_the_tunes_that_people_have_stay_as_they_are(self):
        """The same words give the same notes, today and after each update: a tune comes from its words and from its whole Style, so no field may be added to that. These marks were taken before there were real instruments"""
        for words, seed, place, mark in (("a merry tavern dance with a fiddle and a drum", 1, "", "53b056de2d"), ("a slow sad harp for a ruined chapel", 1, "", "2a4f92d1e5"), ("battle music with horns", 2, "", "ded65db96b"),
                                         ("a quiet lute", 1, "Deep Crypt", "cecb713e3b"), ("a waltz in a haunted manor", 3, "", "e152e466ae"), ("music of the desert", 1, "", "dcecb9536a"), ("a march", 1, "", "85e1eee9b6"),
                                         ("something enchanted with a choir", 1, "", "59860c456e"), ("a shanty, 45 seconds long", 4, "", "d8d6eb35c8"), ("quiet music", 1, "Old Inn by night", "8c46ae4f67")):
            tune = composer.composed(words, seed, None, place)[0]
            notes = "|".join(f"{part} {note.start:.2f} {note.long:.2f} {note.kind} {note.pitch} {note.loud}" for part, notes in tune.notes.items() for note in notes)
            self.assertEqual(hashlib.sha1(notes.encode()).hexdigest()[:10], mark, words)


if __name__ == "__main__":
    unittest.main()
