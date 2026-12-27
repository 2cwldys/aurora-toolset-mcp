"""Tests of the real instruments: how a SoundFont is read, and how a tune is played with it. The SoundFont here is written by the test itself, some sines of a few hundred bytes, so nobody needs the large one"""
import array
import math
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)

import composer  # noqa: E402
import instruments  # noqa: E402
import recorded  # noqa: E402
import soundfont  # noqa: E402
from test_music import hertz_of  # noqa: E402

RATE, WAVE = 22000, 50  # 440 Hz: one swing is fifty values
FOREVER = {43: (0, 127), 44: (0, 127)}
BIG = "GeneralUser-GS.sf2"


def written(path, presets, kind=1, cut=None, **changed):
    """A SoundFont with one instrument for each preset. presets: {(bank, program): [zone]}, zone: {the number of what it says: value}, with "sine": so many times 440 Hz, and "turns": [(what turns it, what it changes, how much)]. Its recording swings eight times, and
    the last four go round. changed: a table of its own in place of one of them"""
    values, heads, tables = array.array("h"), [], {name: b"" for name in ("phdr", "pbag", "pmod", "pgen", "inst", "ibag", "imod", "igen", "shdr")}
    bags = gens = mods = 0
    for n, ((bank, program), zones) in enumerate(presets.items()):
        tables["phdr"] += struct.pack("<20sHHHIII", b"Preset %d" % n, program, bank, n, 0, 0, 0)
        tables["pbag"] += struct.pack("<HH", n, 0)
        tables["pgen"] += struct.pack("<HH", 41, n)
        tables["inst"] += struct.pack("<20sH", b"Instrument %d" % n, bags)
        for zone in zones:
            says, start = {**FOREVER, 54: 1, **{key: value for key, value in zone.items() if isinstance(key, int)}}, len(values)
            values.extend(int(16000 * math.sin(2 * math.pi * zone.get("sine", 1) * at / WAVE)) for at in range(WAVE * 8))
            values.extend([0] * 46)
            heads.append(struct.pack("<20s5IBbHH", b"Sine", start, start + WAVE * 8, start + WAVE * 4, start + WAVE * 8, RATE, 69, 0, 0, kind))
            tables["ibag"] += struct.pack("<HH", gens, mods)
            for turn in zone.get("turns", ()):
                tables["imod"], mods = tables["imod"] + struct.pack("<HHhHH", *turn, 0, 0), mods + 1
            for number, value in [*sorted(says.items()), (53, len(heads) - 1)]:
                tables["igen"] += struct.pack("<HBB", number, *value) if isinstance(value, tuple) else struct.pack("<HH", number, value & 65535)
                gens += 1
            bags += 1
    many = len(presets)
    tables["phdr"] += struct.pack("<20sHHHIII", b"EOP", 0, 0, many, 0, 0, 0)
    tables["pbag"] += struct.pack("<HH", many, 0)
    tables["pgen"] += bytes(4)
    tables["inst"] += struct.pack("<20sH", b"EOI", bags)
    tables["ibag"] += struct.pack("<HH", gens, mods)
    tables["igen"] += bytes(4)
    tables |= {"pmod": bytes(10), "imod": tables["imod"] + bytes(10), "shdr": b"".join(heads) + bytes(46)} | changed
    piece = lambda name, data: name.encode() + struct.pack("<I", len(data)) + data + bytes(len(data) & 1)
    all_ = b"sfbk" + piece("LIST", b"INFO" + piece("ifil", struct.pack("<HH", 2, 1))) + piece("LIST", b"sdta" + piece("smpl", values.tobytes())) + piece("LIST", b"pdta" + b"".join(piece(*one) for one in tables.items()))
    Path(path).write_bytes((b"RIFF" + struct.pack("<I", len(all_)) + all_)[:cut])
    return Path(path)


def values_of(row):
    return array.array("f", row.tobytes()).tolist()


class Folder(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="recorded_"))).resolve()

    def font(self, zones=({},), name="small.sf2", **more):
        return soundfont.Font(written(self.folder / name, {(0, 24): list(zones)}, **more))


class Reading(Folder):
    def test_each_key_sounds_as_high_as_it_should(self):
        font = self.font()
        self.assertEqual(font.presets, {(0, 24): "Preset 0"})
        for key in (45, 57, 69, 70, 81, 93):
            (row, side), = font.note((0, 24), key, 127, 1.0)
            cents = 1200 * math.log2(hertz_of(values_of(row)[2000:40000]) / instruments.hertz(key))
            self.assertLess(abs(cents), 2, key)
            self.assertEqual(side, 0)
        (row, _), = font.note((0, 24), 69, 127, 1.0, shift=-1)
        self.assertAlmostEqual(hertz_of(values_of(row)[2000:40000]), instruments.hertz(68), delta=0.6)

    def test_its_loop_goes_round_without_a_click(self):
        """The recording has a fiftieth of a second, and the note a whole one. A seam would be a bend that the tone itself never has"""
        (row, _), = self.font().note((0, 24), 64, 127, 1.0)
        values = values_of(row)[1000:43000]
        bends, top = [abs(a - 2 * b + c) for a, b, c in zip(values, values[1:], values[2:])], max(map(abs, values))
        self.assertGreater(top, 0.3)
        self.assertLess(max(bends), 1.1 * top * (2 * math.pi * instruments.hertz(64) / soundfont.RATE) ** 2)
        self.assertLess(max(bends), 1.2 * max(bends[:200]))

    def test_the_key_and_the_stroke_choose_the_recording(self):
        """43 and 44 are for which keys and strokes, 48 how much quieter in tenths of a dB, 17 how far to the right, 58 the key that it was recorded with"""
        font = self.font([{43: (0, 59)}, {43: (60, 127), 58: 57, 44: (0, 63), 17: 500}, {43: (60, 127), 58: 81, 44: (64, 127), 17: -250}])
        for key, stroke, wanted, side in ((57, 90, 57, 0), (60, 30, 72, 1), (60, 90, 48, -0.5)):
            (row, where), = font.note((0, 24), key, stroke, 0.5)
            self.assertAlmostEqual(hertz_of(values_of(row)[1000:20000]), instruments.hertz(wanted), delta=1)
            self.assertEqual(where, side)
        loud, quiet = (max(map(abs, values_of(self.font([{48: less}]).note((0, 24), 69, 127, 0.5)[0][0]))) for less in (0, 500))
        self.assertAlmostEqual(20 * math.log10(loud / quiet), 20, delta=0.3)  # 500 are 50 dB on paper, and 20 with all players: the first sound cards for these files made it so
        hard, soft = (max(map(abs, values_of(self.font().note((0, 24), 69, stroke, 0.5)[0][0]))) for stroke in (127, 40))
        self.assertGreater(hard, 3 * soft)
        self.assertEqual(self.font([{43: (60, 72)}]).note((0, 24), 40, 90, 0.5), [])

    def test_a_stroke_can_turn_what_the_zone_says(self):
        """Source 2 is how hard a key is struck. A soft stroke can begin a little later in the recording, and 41.7 values later is no place in a file: it stopped the whole tune"""
        note = lambda stroke, *turns: values_of(self.font([{"turns": turns, 54: 0}]).note((0, 24), 69, stroke, 0.5)[0][0])
        self.assertLess(len(note(53, (2, 0, 100))), len(note(53)) - 60)
        tuned = lambda stroke: hertz_of(values_of(self.font([{"turns": [(2, 51, 12)]}]).note((0, 24), 57, stroke, 0.5)[0][0])[1000:20000])
        self.assertAlmostEqual(tuned(127), 440, delta=1)  # twelve half tones higher for the hardest
        self.assertLess(tuned(64), 330)
        whole = lambda stroke: max(map(abs, values_of(self.font([{"turns": [(1282, 48, 0)]}]).note((0, 24), 69, stroke, 0.5)[0][0])))
        self.assertAlmostEqual(whole(20), whole(120), delta=0.001)  # the file says that the stroke changes nothing

    def test_a_note_comes_and_goes_as_its_zone_says(self):
        """34 how long it rises, 36 how long it falls, 37 where to, in tenths of a dB, 38 how long it dies away: times in cents of an octave from one second on"""
        (row, _), = self.font([{38: -1200}]).note((0, 24), 69, 127, 0.5)
        self.assertAlmostEqual(row.width / soundfont.RATE, 0.5 + 0.5 * 0.84, delta=0.01)
        values = values_of(row)
        at = lambda second: max(map(abs, values[int(second * 44100):][:200]))
        self.assertAlmostEqual(20 * math.log10(at(0.55) / at(0.65)), 20, delta=1)
        plucked, _ = self.font([{36: 0, 37: 1000}]).note((0, 24), 69, 127, 3.0)[0]
        self.assertAlmostEqual(plucked.width / soundfont.RATE, 0.84, delta=0.01)  # it is silent before the key is let go
        slow = values_of(self.font([{34: -1200}]).note((0, 24), 69, 127, 1.0)[0][0])
        self.assertAlmostEqual(max(map(abs, slow[11000:11200])) / max(map(abs, slow[30000:30200])), 0.5, delta=0.02)

    def test_what_is_too_high_goes(self):
        """8 is the edge of the filter in cents, here 440 Hz: a tone two octaves higher loses 24 dB"""
        level = lambda **more: max(map(abs, values_of(self.font([{**{int(key[1:]): value for key, value in more.items()}}]).note((0, 24), 93, 127, 0.4)[0][0])[4000:14000]))
        self.assertAlmostEqual(20 * math.log10(level() / level(_8=6900)), 24, delta=3)

    def test_a_damaged_file_is_named_and_does_no_harm(self):
        whole = self.font().path.stat().st_size
        row = lambda *how: struct.pack("<20s5IBbHH", b"Sine", *how)
        for what, more in {"is no SoundFont": {"cut": 9}, "ends in the middle": {"cut": whole - 60}, "a wrong size": {"shdr": bytes(45)}, "its table inst": {"inst": b""}, "lies outside": {"shdr": row(0, 9 ** 9, 0, 0, 22000, 69, 0, 0, 1) + bytes(46)},
                           "packed": {"kind": 0x11}, "an instrument that isn't there": {"pgen": struct.pack("<HH", 41, 7) + bytes(4)}, "don't fit together": {"pbag": struct.pack("<HHHH", 0, 0, 999, 0)}}.items():
            with self.subTest(what), self.assertRaisesRegex(soundfont.Unreadable, rf"^broken\.sf2 .*{what}"):
                self.font(name="broken.sf2", **more).note((0, 24), 69, 90, 0.2)
            (self.folder / "broken.sf2").unlink()  # nobody holds it
        (self.folder / "text.sf2").write_bytes(b"RIFF is only a word here, and no sound at all")
        with self.assertRaisesRegex(soundfont.Unreadable, r"text\.sf2 is no SoundFont"):
            soundfont.Font(self.folder / "text.sf2")
        font = self.font([{52: 32767, 51: 32767, 38: 8000}])  # as high and as long as numbers go
        self.assertLess(font.note((0, 24), 127, 127, 100.0)[0][0].width, 5_300_001)


class Playing(Folder):
    def test_a_tune_with_real_instruments(self):
        """The lute is there, the drum isn't: it is computed, and one hears both. Nothing jumps, and it ends in silence"""
        font, tune = self.font(), composer.composed("a lute and a drum", 1, 10)[0]
        left, right = recorded.played(tune, font)
        self.assertEqual((len(left), left.typecode), (len(right), "h"))
        self.assertAlmostEqual(len(left) / recorded.RATE, tune.seconds + 0.6 + 2 * tune.style.room, delta=0.1)
        self.assertTrue(6000 < max(map(abs, left)) <= 32000, max(map(abs, left)))
        self.assertLess(abs(sum(left)) / len(left), 200)
        self.assertNotEqual(left, right)
        self.assertLess(max(map(abs, left[-20:])), 40)
        self.assertLess(max(abs(a - b) for a, b in zip(left, left[1:])), 6000)
        self.assertEqual(recorded.told(font, ["lute", "dum", "bass lute", "lute"], "small.sf2")[1:], ["A guitar with nylon strings stands for the lute and the bass lute.", "No recording there: frame drum, so that is computed."])
        self.assertRegex(recorded.told(font, ["lute"], "small.sf2")[0], r"play, from small\.sf2\. \"without the recordings\"")

    def test_every_instrument_is_as_loud_as_it_should(self):
        """Files differ in that. Here one of them is twenty dB quieter than the other"""
        for less in (0, 500):
            font = self.font([{48: less}], f"{less}.sf2")
            with self.subTest(less):
                self.assertAlmostEqual(recorded.gain(font, "lute") * recorded.loudness(recorded.struck(font, "lute", composer.CENTER["lute"], recorded.STROKES[3], 0.6)), recorded.BAND["lute"].level, delta=0.01)

    def test_everybody_who_can_play_has_a_recording_or_is_named(self):
        """One more instrument in styles.py needs its row in BAND"""
        computed = {name for name in {*instruments.BLOWN, *instruments.DRUMS} if name.startswith(("chip ", "synth ", "warm ", "soft ", "square ", "pulse ", "triangle "))}
        self.assertEqual({*instruments.BLOWN, *instruments.PLUCKED, *instruments.BELLS, *instruments.DRUMS} - computed - {*recorded.BAND}, {"gong", "anvil"})


if __name__ == "__main__":
    unittest.main()
