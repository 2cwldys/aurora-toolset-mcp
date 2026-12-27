"""Reads a SoundFont (.sf2), a file with recorded instruments, and plays single notes of it. Of its many megabytes only those recordings are read that a note needs. Whoever wrote the file is a stranger, so
nothing in it is trusted: each size and each number of a row is checked before it is used.

There is no numpy here. A row of values is a picture of one row of dots for Pillow (mode "F"): so stretching, adding and multiplying happen at its speed, some twenty times faster than one by one in Python"""
import array
import functools
import math
import struct
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageMath

RATE = 44100
QUIET = 84.0        # dB below the full sound: nobody hears what comes then
LARGEST = 2 << 30   # bytes of a file, so that every place in it fits what the format can say
TABLE = 32 << 20    # bytes of one of its tables
LAYERS = 12         # recordings that sound at once for one note
LONGEST = 120.0     # seconds of one note
FASTEST = 64.0      # so many times as fast as it was recorded: six octaves higher
MOST = 40_000_000   # values of a recording that one note goes through, its loop laid out
BLOCK = 64          # values for which a filter stays as it is
RECORDS = {"phdr": "<20sHHHIII", "pbag": "<HH", "pmod": "<HHhHH", "pgen": "<HH", "inst": "<20sH", "ibag": "<HH", "imod": "<HHhHH", "igen": "<HH", "shdr": "<20s5IBbHH"}
# what a zone says, by the numbers of the format
START, END, LOOP, LOOP_END, LFO_PITCH, VIB_PITCH, ENV_PITCH, CUTOFF, Q, LFO_CUTOFF, ENV_CUTOFF, LFO_LOUD, PAN = 0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 13, 17
LFO_LATE, LFO_OFTEN, VIB_LATE, VIB_OFTEN, ENV2, ENV1, KEYS, STROKES, LESS, COARSE, FINE, SAMPLE, MODE, SCALE, ROOT = 21, 22, 23, 24, 25, 33, 43, 44, 48, 51, 52, 53, 54, 56, 58
FURTHER = {4: START, 12: END, 45: LOOP, 50: LOOP_END}  # the same, 32768 values each
USUAL = {CUTOFF: 13500, LFO_LATE: -12000, VIB_LATE: -12000, 25: -12000, 26: -12000, 27: -12000, 28: -12000, 30: -12000, 33: -12000, 34: -12000, 35: -12000, 36: -12000, 38: -12000, 46: -1, 47: -1, SCALE: 100, ROOT: -1}
ONLY_INSIDE = {0, 1, 2, 3, 4, 12, 45, 46, 47, 50, MODE, 57, ROOT}  # a preset can't say these
UNSIGNED = {KEYS, STROKES, SAMPLE, 41}
STROKE = {(1282, LESS, 0): 960}  # a weaker stroke is quieter, unless the file says how. What the format also has as usual, a duller sound, most players leave out, and files are made for them
AT_REST = {7: 127, 10: 64, 11: 127}  # where the knobs of a keyboard stand that nobody touches


class Unreadable(ValueError):
    """It is no SoundFont, or a damaged one"""


class Zone(NamedTuple):
    says: dict    # {number: value}
    turns: dict   # {(source, what it changes, a second source): how much}, the "modulators" of the format


class Recording(NamedTuple):
    start: int
    end: int
    loop: int
    loop_end: int
    rate: int
    root: int
    cents: int


def signed(value):
    return value - 65536 if value > 32767 else value


def seconds_of(cents):
    """Times are told in cents of an octave from one second on"""
    return 0.0 if cents <= -12000 else 2 ** (min(cents, 8000) / 1200)


class Font:
    """One file. presets: {(bank, program): its name}"""
    def __init__(self, path):
        self.path = Path(path)
        size = self.path.stat().st_size
        with self.path.open("rb") as file:
            head = file.read(12)
            if len(head) < 12 or head[:4] != b"RIFF" or head[8:] != b"sfbk":
                raise Unreadable(f"{self.path.name} is no SoundFont (.sf2)")
            if size > LARGEST:
                raise Unreadable(f"{self.path.name} has {size / 1e9:.1f} GB, and 2 GB are the most")
            places = {}
            self.walk(file, 12, min(size, 8 + struct.unpack("<I", head[4:8])[0]), places)
            tables = {name: self.table(file, places, name, layout) for name, layout in RECORDS.items()}
        if "smpl" not in places:
            raise Unreadable(f"{self.path.name} has no recordings in it")
        self.at, self.long = places["smpl"][0], places["smpl"][1] // 2
        self.tables = tables
        self.samples = tables["shdr"][:-1]
        self.rows = {(row[2], row[1]): n for n, row in reversed([*enumerate(tables["phdr"][:-1])])}
        self.presets = {place: tables["phdr"][n][0].split(b"\0")[0].decode("latin1").strip() for place, n in self.rows.items()}
        self.zones = functools.lru_cache(None)(self.zones_of)
        self.values = functools.lru_cache(48)(self.values_from)

    def walk(self, file, at, end, places, depth=0):
        """{name of a piece: (where, how long)}"""
        while at + 8 <= end:
            file.seek(at)
            name, long = struct.unpack("<4sI", file.read(8))
            if at + 8 + long > end:
                raise Unreadable(f"{self.path.name} ends in the middle: it was cut off or damaged")
            if name == b"LIST" and long >= 4 and depth == 0:
                self.walk(file, at + 12, at + 8 + long, places, 1)
            else:
                places.setdefault(name.decode("latin1"), (at + 8, long))
            at += 8 + long + (long & 1)

    def table(self, file, places, name, layout):
        each, (at, long) = struct.calcsize(layout), places.get(name, (0, 0))
        if not long or long % each or long > TABLE:
            raise Unreadable(f"{self.path.name} is damaged: its table {name} {'is missing' if not long else 'has a wrong size'}")
        file.seek(at)
        return [*struct.iter_unpack(layout, file.read(long))]

    # ---- which recordings a note has ----
    def zones_of(self, preset):
        """[Zone] of a preset, ready to use: what all its instruments say and what the preset adds, put together. preset: (bank, program)"""
        out, row = [], self.rows[preset]
        for first, usual in self.bags("p", "phdr", 3, row):
            for number, said in first:
                over = {**usual.says, **said.says}
                inst = over.pop(41, None)
                if inst is None or number is None:
                    continue
                if not inst < len(self.tables["inst"]) - 1:
                    raise Unreadable(f"{self.path.name} is damaged: a preset names an instrument that isn't there")
                more = {**usual.turns, **said.turns}
                for inner, base in self.bags("i", "inst", 1, inst):
                    for place, own in inner:
                        says = {**USUAL, **base.says, **own.says}
                        if place is None or SAMPLE not in says or not says[SAMPLE] < len(self.samples):
                            continue
                        spans = [narrowed(says.get(what, 0x7F00), over.get(what, 0x7F00)) for what in (KEYS, STROKES)]
                        for what, value in over.items():
                            if what not in ONLY_INSIDE and what not in (KEYS, STROKES):
                                says[what] = says.get(what, 0) + value
                        turns = {**STROKE, **base.turns, **own.turns}
                        for what, value in more.items():
                            turns[what] = turns.get(what, 0) + value
                        out.append(Zone({**says, KEYS: spans[0], STROKES: spans[1]}, {what: value for what, value in turns.items() if value}))
                        if len(out) > 20000:
                            raise Unreadable(f"{self.path.name} is damaged: one of its presets has too many parts")
        return out

    def bags(self, kind, table, column, row):
        """[([(number, Zone)], the Zone that counts for all of them)] of one preset or instrument"""
        bag, first, last = self.tables[f"{kind}bag"], self.tables[table][row][column], self.tables[table][row + 1][column]
        gens, mods = self.tables[f"{kind}gen"], self.tables[f"{kind}mod"]
        if not first <= last < len(bag):
            raise Unreadable(f"{self.path.name} is damaged: its tables don't fit together")
        out, whole = [], Zone({}, {})
        for n in range(first, last):
            (g, m), (g2, m2) = bag[n], bag[n + 1]
            if not (g <= g2 <= len(gens) and m <= m2 <= len(mods)):
                raise Unreadable(f"{self.path.name} is damaged: its tables don't fit together")
            says = {}
            for what, value in gens[g:g2]:
                value = value if what in UNSIGNED else signed(value)
                if what in FURTHER:
                    says[FURTHER[what]] = says.get(FURTHER[what], 0) + 32768 * value
                elif what in (START, END, LOOP, LOOP_END):
                    says[what] = says.get(what, 0) + value
                else:
                    says[what] = value
            zone = Zone(says, {(source, what, second): much for source, what, much, second, _ in mods[m:m2]})
            if (41 if kind == "p" else SAMPLE) in says:
                out.append((n, zone))
            elif n == first:
                whole = zone
        return [(out, whole)]

    def recording(self, says):
        """-> Recording, with what the zone shifts. A loop that can't be is none: loop == loop_end"""
        _, start, end, loop, loop_end, rate, root, cents, _, kind = self.samples[says[SAMPLE]]
        if kind & 0x8010:  # in the memory of an old sound card, or packed as in an .sf3
            raise Unreadable(f"{self.path.name} has recordings that are packed or lie elsewhere. An ordinary .sf2 works")
        start, end, loop, loop_end = (int(at + says.get(what, 0)) for at, what in ((start, START), (end, END), (loop, LOOP), (loop_end, LOOP_END)))  # a stroke can shift them by a part of one
        if not (0 <= start < end <= self.long and end - start < 1 << 25 and 400 <= rate <= 200000):
            raise Unreadable(f"{self.path.name} is damaged: a recording lies outside of the file")
        if not start <= loop < loop_end <= end:
            loop = loop_end = end
        return Recording(start, end, loop, loop_end, rate, root if root < 128 else 60, cents)

    def values_from(self, start, end):
        with self.path.open("rb") as file:
            file.seek(self.at + 2 * start)
            data = file.read(2 * (end - start))
        if len(data) != 2 * (end - start):
            raise Unreadable(f"{self.path.name} ends in the middle: it was cut off or damaged")
        return data

    # ---- a note ----
    def note(self, preset, key, stroke, seconds, shift=0.0):
        """-> [(a row of values, where it is from -1, left, to 1)]. key: from 0 to 127, stroke: how hard, from 1 to 127, shift: so many half tones higher than that key usually sounds"""
        out = []
        for zone in self.zones(preset):
            (low, high), (soft, hard) = zone.says[KEYS], zone.says[STROKES]
            if low <= key <= high and soft <= stroke <= hard and len(out) < LAYERS and (made := self.layer(zone, key, stroke, min(seconds, LONGEST), shift)):
                out.append(made)
        return out

    def layer(self, zone, key, stroke, seconds, shift):
        says = {**zone.says}
        key, stroke = says[46] if 0 <= says[46] < 128 else key, says[47] if 0 < says[47] < 128 else stroke
        loud = 0.4 * max(0, min(1440, says.get(LESS, 0)))  # as the first sound cards for these files understood it, and all since
        for (source, what, second), much in zone.turns.items():
            its = much * knob(source, key, stroke) * (knob(second, key, stroke) if second else 1)
            if what == LESS:
                loud += its
            else:
                says[what] = says.get(what, 0) + its
        one = self.recording(says)
        cents = (key - (says[ROOT] if 0 <= says[ROOT] < 128 else one.root)) * says[SCALE] + 100 * says.get(COARSE, 0) + says.get(FINE, 0) + one.cents + 100 * shift
        step = min(FASTEST, 2 ** (max(-9600, min(9600, cents)) / 1200) * one.rate / RATE)
        outer = Envelope(says, ENV1, key, seconds, False)
        many = min(int(outer.long * RATE), int(LONGEST * 1.5 * RATE), int(MOST / step))
        mode = int(says.get(MODE, 0)) & 3
        row, there = self.unrolled(one, mode, step, many, int(seconds * RATE))
        many = min(many, there)
        if many < 8:
            return None
        inner = Envelope(says, ENV2, key, seconds, True) if says.get(ENV_PITCH) or says.get(ENV_CUTOFF) else None
        sways = [(says.get(what, 0), says[late], says.get(often, 0)) for what, late, often in ((LFO_PITCH, LFO_LATE, LFO_OFTEN), (VIB_PITCH, VIB_LATE, VIB_OFTEN)) if says.get(what)]
        if sways or inner and says.get(ENV_PITCH):
            out, at = Image.new("F", (many, 1)), 0.0
            for n in range(0, many, 256):  # it trembles, or slides to its pitch: a little faster or slower for each piece
                t, wide = (n + 128) / RATE, min(256, many - n)
                bend = sum(much * wave(t, late, often) for much, late, often in sways) + (says.get(ENV_PITCH, 0) * inner.at(t) if inner else 0)
                far = min(row.width, at + wide * step * 2 ** (max(-4800, min(4800, bend)) / 1200))
                if far - at < 0.01:
                    break
                out.paste(row.resize((wide, 1), Image.Resampling.BICUBIC, box=(at, 0, far, 1)), (n, 0))
                at = far
        else:
            out = row.resize((many, 1), Image.Resampling.BICUBIC, box=(0, 0, min(row.width, many * step), 1))
        out = self.dulled(out, says, inner)
        gain = 10 ** (-max(0.0, loud) / 200) / 32768
        shape = outer.drawn(many)
        if says.get(LFO_LOUD):
            much, late, often = says[LFO_LOUD], says[LFO_LATE], says.get(LFO_OFTEN, 0)
            shape = ImageMath.lambda_eval(lambda v: v["a"] * v["b"], a=shape, b=curved([10 ** (much * wave(n * 256 / RATE, late, often) / 200) for n in range(many // 256 + 2)], many))
        return ImageMath.lambda_eval(lambda v: v["a"] * v["b"] * gain, a=out, b=shape), max(-1.0, min(1.0, says.get(PAN, 0) / 500))

    def unrolled(self, one, mode, step, many, held):
        """The recording as long as it is needed, with its loop laid out again and again: so there is no seam to be heard -> (a row, how many values of the note it is enough for)"""
        need, loops = int(many * step) + 4, mode in (1, 3) and one.loop_end > one.loop
        if not loops:
            data = self.values(one.start, min(one.end, one.start + need))
        else:
            data, piece = self.values(one.start, one.loop_end), self.values(one.loop, one.loop_end)
            until = int(held * step) if mode == 3 else need  # 3: when the key is let go, it goes on to its end
            data += piece * max(0, math.ceil((until - len(data) // 2) / (len(piece) // 2)))
            if mode == 3:
                data += self.values(one.loop_end, one.end) if one.end > one.loop_end else b""
        wide = len(data) // 2
        return Image.frombytes("F", (wide, 1), data, "raw", "F;16S"), int(wide / step)

    @staticmethod
    def dulled(row, says, inner):
        """Without what is higher than the zone lets through, 12 dB for each octave. It can open and close while the note sounds, as a horn gets brighter when it is blown"""
        base, wide, sway = says[CUTOFF], says.get(ENV_CUTOFF, 0), says.get(LFO_CUTOFF, 0)
        if not (wide and inner) and not sway and base >= 13300:
            return row
        values, out = array.array("f", row.tobytes()).tolist(), []
        x1 = x2 = y1 = y2 = 0.0
        sharp = 10 ** ((max(0, min(960, says.get(Q, 0))) / 10 - 3.01) / 20)
        less, before = 1 / math.sqrt(max(1.0, sharp)), None
        for n in range(0, len(values), BLOCK):
            t = n / RATE
            cents = base + (wide * inner.at(t) if wide and inner else 0) + (sway * wave(t, says[LFO_LATE], says.get(LFO_OFTEN, 0)) if sway else 0)
            if cents != before:
                before, turn = cents, 2 * math.pi * min(0.45, 8.1758 * 2 ** (max(1500, min(14000, cents)) / 1200) / RATE)
                s, c = math.sin(turn) / (2 * sharp), math.cos(turn)
                b, a1, a2 = (1 - c) / 2 / (1 + s) * less, -2 * c / (1 + s), (1 - s) / (1 + s)
            for x in values[n:n + BLOCK]:
                y = b * (x + x1 + x1 + x2) - a1 * y1 - a2 * y2
                x2, x1, y2, y1 = x1, x, y1, y
                out.append(y)
        return Image.frombytes("F", row.size, array.array("f", out).tobytes())


def narrowed(one, other):
    """The span that is in both: (lowest, highest). In the file they are two bytes"""
    return max(one & 255, other & 255), min(one >> 8, other >> 8)


def knob(source, key, stroke):
    """How far something is turned that changes the sound, from 0 to 1, or from -1 to 1: how hard a key is struck, which one, or a knob that nobody touches"""
    number = source & 127
    if source & 128:
        value = AT_REST.get(number, 0) / 127
    elif number in (2, 3):
        value = (stroke if number == 2 else key) / 127
    else:
        value = 1.0 if not number else 0.5 if number == 14 else 0.0
    value = 1 - value if source & 256 else value
    bent = {1: lambda v: 1.0 if v >= 1 else min(1.0, -40 / 96 * math.log10(1 - v)), 2: lambda v: 0.0 if v <= 0 else max(0.0, 1 + 40 / 96 * math.log10(v)), 3: lambda v: float(v >= 0.5)}.get(source >> 10)
    value = bent(value) if bent else value
    return 2 * value - 1 if source & 512 else value


def wave(t, late, often):
    """What sways: up, down and back, from -1 to 1, after a while"""
    t -= seconds_of(late)
    turn = t * 8.1758 * 2 ** (max(-16000, min(4500, often)) / 1200) % 1 if t > 0 else 0
    return 4 * turn if turn < 0.25 else 2 - 4 * turn if turn < 0.75 else 4 * turn - 4


# ---- how a note comes and goes ------------------------------------------------------------------------------------------------
STEPS = 4096
LINE = Image.frombytes("F", (STEPS + 2, 1), array.array("f", ((n - 0.5) / STEPS for n in range(STEPS + 2))).tobytes())        # from 0 to 1
FALL = Image.frombytes("F", (STEPS + 2, 1), array.array("f", (10 ** (-5 * (n - 0.5) / STEPS) for n in range(STEPS + 2))).tobytes())  # from the full sound to 100 dB below it
LINEAR = Image.Resampling.BILINEAR


def drawn_from(master, begin, end, many):
    """A part of one of the two above, so many values wide"""
    begin, end = (1 + STEPS * v for v in (begin, max(end, begin + 1e-6)))
    return master.resize((many, 1), LINEAR, box=(begin, 0, end, 1))


def curved(values, many):
    """A few values as a smooth row of many"""
    row = Image.frombytes("F", (len(values), 1), array.array("f", values).tobytes())
    return row.resize((many, 1), LINEAR, box=(0.5, 0, len(values) - 0.5, 1))


class Envelope:
    """It waits, rises, holds, falls to where it stays, and dies away when the key is let go. first: the number of its first value in the zone. The one for the loudness falls in dB, the inner one evenly"""
    def __init__(self, says, first, key, held, even):
        late, rise, hold, fall, stay, gone, by_hold, by_fall = (says.get(first + n, 0) for n in range(8))
        self.late, self.rise, self.gone, self.even, self.held = seconds_of(late), seconds_of(rise), max(0.004, seconds_of(gone)), even, held
        self.hold, self.fall = seconds_of(hold + (60 - key) * by_hold), max(0.001, seconds_of(fall + (60 - key) * by_fall))
        self.stay = max(0.0, 1 - max(0, stay) / 1000) if even else min(100.0, max(0.0, stay / 10))
        self.peak, self.falls = self.late + self.rise, self.late + self.rise + self.hold
        if not even:
            self.at_end = self.before(held)
            quiet = self.falls + self.fall * QUIET / 100 if self.stay >= QUIET else math.inf  # a plucked string is silent some time, however long it is held
            self.long = min(quiet, held + self.gone * max(0.0, QUIET - self.at_end) / 100)
        else:
            self.at_end = self.before(held)

    def before(self, t):
        """While the key is held: from 0 to 1 for the inner one, in dB below the full sound for the other"""
        if t < self.peak:
            part = max(0.0, (t - self.late) / self.rise) if self.rise else 0.0
            return part if self.even else -20 * math.log10(part) if part > 1e-5 else 100.0
        far = max(0.0, t - self.falls) / self.fall
        return max(self.stay, 1 - far) if self.even else min(self.stay, 100 * far)

    def at(self, t):
        """Of the inner one"""
        return self.before(t) if t <= self.held else max(0.0, self.at_end - (t - self.held) / self.gone)

    def drawn(self, many):
        """The outer one as a row"""
        out, at = Image.new("F", (many, 1)), 0

        def put(until, make):
            nonlocal at
            if (end := min(many, int(until * RATE))) > at:
                make(at, end)
                at = end
        level = lambda begin, end, a, b: out.paste(drawn_from(FALL, a / 100, b / 100, end - begin), (begin, 0))
        flat = lambda value: lambda begin, end: out.paste(10 ** (-value / 20), (begin, 0, end, 1))
        put(min(self.held, self.late), lambda *_: None)
        put(min(self.held, self.peak), lambda begin, end: out.paste(drawn_from(LINE, max(0.0, (begin / RATE - self.late) / self.rise), min(1.0, (end / RATE - self.late) / self.rise), end - begin), (begin, 0)))
        put(min(self.held, self.falls), flat(0.0))
        there = self.falls + self.fall * self.stay / 100
        put(min(self.held, there), lambda begin, end: level(begin, end, self.before(begin / RATE), self.before(end / RATE)))
        put(self.held, flat(self.stay))
        begun = at / RATE
        put(self.held + self.gone, lambda begin, end: level(begin, end, *(min(100.0, self.at_end + 100 * (n / RATE - begun) / self.gone) for n in (begin, end))))
        return out
