"""Every note of a tune: its chords, a melody that has a thought and comes back to it, who goes along, and all of it as sound. A number (seed) gives a tune of its own"""
import array
import math
import random
from typing import NamedTuple

import instruments
import styles
from instruments import RATE

MADE = 1  # goes up when the same words give other music than before: a tune that somebody has keeps its file then
KEYS = ("C", "C sharp", "D", "E flat", "E", "F", "F sharp", "G", "A flat", "A", "B flat", "B")
# the chords of eight bars by their place in the scale, "+" is the major one on the fifth that leads home in a minor key; the first four are played before the tune begins again
CHORDS = {"major": (("0 3 0 4 0 3 4 0", "0 5 3 4 0 5 4 0", "0 0 3 0 1 4 4 0", "0 4 5 3 0 3 4 0"), ("5 3 0 4 5 3 4 0", "3 3 0 0 3 1 4 0", "5 2 3 0 1 3 4 0")),
          "mixolydian": (("0 0 6 0 0 3 6 0", "0 6 3 0 0 6 6 0", "0 3 6 0 3 0 6 0"), ("3 3 0 0 6 3 6 0", "6 6 0 0 6 3 6 0", "5 3 0 6 5 3 6 0")),
          "dorian": (("0 0 6 0 0 3 6 0", "0 6 0 3 0 6 6 0", "0 2 6 0 3 0 6 0"), ("2 6 0 3 2 6 6 0", "2 2 6 0 2 3 6 0", "3 0 3 0 2 6 6 0")),
          "minor": (("0 5 2 6 0 3 + 0", "0 3 6 2 5 3 + 0", "0 0 3 0 5 3 + 0", "0 6 5 6 0 5 + 0"), ("2 6 0 5 2 6 + 0", "5 5 2 2 3 0 + 0", "3 0 5 2 3 5 + 0")),
          "phrygian": (("0 1 0 6 0 1 6 0", "0 0 1 0 5 1 6 0"), ("5 1 0 0 5 1 6 0", "3 0 1 0 5 1 1 0")), "eastern": (("0 0 1 0 0 6 1 0", "0 1 0 0 3 1 1 0"), ("3 3 1 0 3 6 1 0", "5 1 0 0 3 6 1 0")),
          "lydian": (("0 1 0 1 0 4 1 0", "0 1 5 4 0 1 4 0"), ("5 1 0 4 5 1 4 0", "2 5 1 0 5 1 4 0"))}
# how long the notes of a bar are, in eighths, by how lively it is: 0 calm, 1 walking, 2 quick
WALKS = {"4/4": (((4, 4), (6, 2), (4, 2, 2), (3, 1, 4), (2, 2, 4)), ((2, 2, 2, 2), (3, 1, 2, 2), (2, 1, 1, 2, 2), (4, 2, 2), (3, 1, 3, 1), (1, 1, 2, 2, 2)), ((1,) * 8, (2, 1, 1, 1, 1, 1, 1), (1, 1, 1, 1, 2, 2), (2, 1, 1, 2, 1, 1), (3, 1, 1, 1, 1, 1))),
         "3/4": (((4, 2), (6,), (3, 1, 2), (2, 4)), ((2, 2, 2), (3, 1, 2), (4, 2), (2, 1, 1, 2), (1, 1, 2, 2)), ((1,) * 6, (2, 1, 1, 1, 1), (1, 1, 2, 1, 1), (3, 1, 1, 1))),
         "6/8": (((3, 3), (3, 2, 1), (2, 1, 3)), ((2, 1, 2, 1), (3, 2, 1), (2, 1, 1, 1, 1), (3, 1, 1, 1)), ((1,) * 6, (2, 1, 1, 1, 1), (2, 1, 2, 1), (1, 1, 1, 2, 1)))}
RESTS = {"4/4": ((4, 4), (2, 2, 4), (6, 2)), "3/4": ((6,), (2, 4)), "6/8": ((2, 1, 3), (3, 3))}  # at the end of a thought
EIGHTHS = {"4/4": 8, "3/4": 6, "6/8": 6}
STRONG = {"4/4": (0, 4), "3/4": (0,), "6/8": (0, 3)}
# (at which eighth, which drum, how loud from 1 to 4). "" is the drum of the style
BEATS = {"battle": ((0, "", 4), (1.5, "", 2), (3, "", 3), (4, "", 4), (6, "", 3), (7, "war rim", 2), (2, "war rim", 2), (5, "war rim", 1)), "march": ((0, "dum", 3), (0, "", 3), (2, "", 2), (3, "", 1), (3.5, "", 1), (4, "dum", 3), (4, "", 3), (6, "", 2), (7, "", 1)),
         "reel": ((0, "dum", 3), (2, "tek", 2), (3, "ka", 1), (4, "dum", 2), (6, "tek", 2), (7, "ka", 1)), "jig": ((0, "dum", 3), (2, "ka", 1), (3, "tek", 2), (5, "ka", 1)), "waltz": ((0, "dum", 2), (2, "tek", 1), (4, "tek", 1)),
         "desert": ((0, "dum", 3), (1, "tek", 2), (2, "ka", 1), (3, "tek", 2), (4, "dum", 3), (5, "ka", 1), (6, "tek", 2), (7, "ka", 1), (7.5, "ka", 1)), "stately": ((0, "", 2), (4, "", 1), (5, "", 1), (6, "", 2)),
         "slow": ((0, "", 3), (4, "", 2)), "wild": ((0, "", 4), (1, "war rim", 1), (2, "", 2), (3, "war rim", 2), (4, "", 3), (5, "", 2), (6, "war rim", 2), (7, "war rim", 1)), "secret": ((2, "", 1), (6, "", 1), (7, "", 1)), "sparks": ()}
PLAIN_DRUMS = ("dum", "tabor")  # the others play their own strokes where a frame drum has its rim: a tambourine jingles there
CENTER = {"flute": 77, "recorder": 77, "ney": 69, "fiddle": 71, "horns": 60, "horn": 58, "bagpipe": 70, "hurdy-gurdy": 67, "squeezebox": 71, "organ": 67, "choir": 69, "low choir": 52, "strings": 69, "low strings": 50, "lute": 65, "harp": 70, "oud": 60, "harpsichord": 70,
          "square wave": 77, "pulse wave": 72, "synth lead": 69, "soft keys": 72, "dulcimer": 69, "pizzicato": 65, "chimes": 84, "bell": 60, "gong": 55}
LOUD = {"lead": 0.60, "second": 0.32, "chords": 0.40, "bass": 0.50, "pad": 0.17, "drums": 0.42}
SIDE = {"lead": 0.12, "second": 0.45, "chords": -0.38, "bass": 0.0, "pad": 0.0, "drums": -0.12}  # from -1, left, to 1
FEWER = {"horns": 0.9, "choir": 1.15, "low choir": 1.1, "strings": 1.0, "organ": 0.75, "bagpipe": 0.7, "hurdy-gurdy": 0.75, "squeezebox": 0.7, "harp": 1.25, "lute": 1.35, "oud": 1.35, "harpsichord": 1.3, "dulcimer": 1.3, "pizzicato": 1.5, "chimes": 0.7, "bell": 0.7, "gong": 0.8, "bass lute": 1.3,
         "square wave": 0.55, "pulse wave": 0.45, "triangle wave": 1.0, "synth lead": 1.1, "warm pad": 1.2, "synth bass": 0.9, "soft keys": 0.6, "chip kick": 0.6, "chip snare": 0.45, "chip hat": 0.6, "war": 1.0, "dum": 0.9, "jingle": 0.6, "snare": 0.7}


CHIPS = {"dum": "chip kick", "war": "chip kick", "tek": "chip snare", "ka": "chip hat", "war rim": "chip hat"}  # whose strokes an old game plays with which of its three drums
CALLED = {**dict.fromkeys(("dum", "tek", "ka"), "frame drum"), "war": "war drums", "tabor": "small drum", "jingle": "tambourine", "snare": "snare drum", "chip drums": "noise for drums"}  # what a user reads
FADES = 1.5  # seconds behind the last bar


class Note(NamedTuple):
    start: float  # seconds
    long: float
    kind: str  # who plays it
    pitch: int
    loud: int  # 1 to 4


class Tune(NamedTuple):
    style: object
    key: str
    seconds: float
    notes: dict  # {part: [Note]}
    bars: int
    form: str

    @property
    def bar(self):
        """How long one is, in seconds"""
        return (self.seconds - FADES) / self.bars


class Writer:
    """One tune. scale: the half tones of its key from low to high, so that a step in it is one number"""
    def __init__(self, style, seed=1):
        self.style, self.pick = style, random.Random(f"{style} {seed}")
        self.eighths, self.eighth = EIGHTHS[style.meter], 60 / style.beats / (3 if style.meter == "6/8" else 2)
        center = CENTER.get(style.lead, 67)
        self.root = center - 7 + self.pick.choice((0, 2, 3, 5, -2) if style.lead not in ("bagpipe",) else (2,))
        self.scale = [self.root + 12 * octave + step for octave in range(-4, 4) for step in styles.MODES[style.mode]]
        self.home = 28  # the place of the root in it
        self.notes = {part: [] for part in LOUD}

    # ---- chords ------------------------------------------------------------------------------------------------
    def chord(self, place):
        """The half tones of the chord on that place, from the root below the tune up"""
        base = 4 if place == "+" else int(place)
        out = [self.scale[self.home + base + step] for step in (0, 2, 4)]
        if place == "+":
            out[1] = self.root + 11  # the tone that leads home
        return [pitch - 12 if base > 3 else pitch for pitch in out]

    def fits(self, pitch, place):
        return any((pitch - tone) % 12 == 0 for tone in self.chord(place))

    # ---- the tune ----------------------------------------------------------------------------------------------
    def rhythm(self, meter):
        """Eight bars: a thought of two, what answers it, the thought again, and home"""
        walks, rests = WALKS[meter][self.style.walk], RESTS[meter]
        a, b, c, d = (self.pick.choice(walks) for _ in range(4))
        return (a, b, a, self.pick.choice(rests), a, b, d if self.pick.random() < 0.6 else c, self.pick.choice(rests))

    def melody(self, chords, rhythm, high=0, like=None):
        """[(bar, at which eighth, how long, its place in the scale)], the way from tone to tone that costs least. high: so many steps higher than usual, like: a tune whose first bars it takes up"""
        spots = [(bar, sum(bars[:n]), long) for bar, bars in enumerate(rhythm) for n, long in enumerate(bars)]
        low, top = self.home - 3 + high, self.home + 8 + high
        places = range(low, top + 1)
        wave = self.pick.choice((lambda t: math.sin(math.pi * t), lambda t: math.sin(2 * math.pi * t) * 0.8, lambda t: 1 - t, lambda t: t if t < 0.75 else 3 * (1 - t)))
        said = {(bar, at): place for bar, at, _, place in like or ()}
        first = {}  # {(bar of the thought, at): the place} is known only when it is sung, so both bars are tied by what they should be
        ties = {4: 0, 5: 1, 2: 0}
        goal = lambda n: self.home + 2 + high + 3.5 * wave(n / max(1, len(spots) - 1))
        noise = [{place: self.pick.uniform(0, 1.5) for place in places} for _ in spots]
        twin = {}
        for n, (bar, at, _) in enumerate(spots):  # the thought that comes again has the same chance, so it comes again alike
            if bar in ties and (other := next((m for m, spot in enumerate(spots) if spot[:2] == (ties[bar], at)), None)) is not None:
                twin[n] = other
                shift = 0 if bar != 2 else self.shift(chords[ties[bar]], chords[bar])
                noise[n] = {place: noise[other].get(place - shift, 1.2) for place in places}
        strong = STRONG[self.style.meter]
        def alone(n, place):
            bar, at, long = spots[n]
            fits = self.fits(self.scale[place], chords[bar])
            out = noise[n][place] + abs(place - goal(n)) * 0.16
            if at in strong or long >= 4:
                out += 0 if fits else 5
            elif long >= 2:
                out += 0 if fits else 1.2
            if n == len(spots) - 1:
                out += 0 if (place - self.home) % 7 == 0 else 30
            elif bar == 3 and spots[n + 1][0] == 4:
                out += 0 if (place - self.home) % 7 in (1, 4) else 2.5
            if chords[bar] == "+" and self.scale[place] % 12 == (self.root + 10) % 12:  # it rubs against the tone that leads home
                out += 8
            if (bar, at) in said:
                out += abs(place - said[bar, at]) * 1.5
            return out
        steps = {0: 1.5 if self.style.walk < 2 else 2.2, 1: 0.0, 2: 0.5, 3: 1.3, 4: 1.9, 5: 3.4, 7: 3.0}
        def way(a, b):
            far = abs(a - b)
            return steps.get(far, 5 + far) + (3 if abs(self.scale[a] - self.scale[b]) == 6 else 0)
        best = {(place, 0): (alone(0, place), None) for place in places}
        rows = [best]
        for n in range(1, len(spots)):  # behind a leap one goes back a step
            now = {}
            for (a, turn), (cost, _) in rows[-1].items():
                for b in places:
                    far = b - a
                    more = cost + way(a, b) + alone(n, b) + (1.8 if abs(turn) > 2 and turn * far > 0 else 0) + (1.4 if far and far == -turn else 0)  # not to and fro all the time
                    key = b, max(-4, min(4, far))
                    if key not in now or more < now[key][0]:
                        now[key] = more, (a, turn)
            rows.append(now)
        key, out = min(rows[-1], key=lambda one: rows[-1][one][0]), []
        for n in reversed(range(len(spots))):
            out.append((*spots[n], key[0]))
            key = rows[n][key][1]
        return out[::-1]

    @staticmethod
    def shift(one, other):
        a, b = (4 if place == "+" else int(place) for place in (one, other))
        return min((b - a, b - a + 7, b - a - 7), key=abs)

    # ---- who plays when ------------------------------------------------------------------------------------------
    def put(self, part, kind, bar, at, long, pitch, loud=2, short=0.96):
        start = (bar * self.eighths + at) * self.eighth
        swing = self.eighth * 0.10 if self.style.meter == "6/8" and at % 3 == 1 else 0
        if self.style.called.endswith("chiptune"):  # a machine plays everything right on time, and has three drums
            kind = (CHIPS.get(kind) or ("chip kick" if at in STRONG[self.style.meter] else "chip snare")) if part == "drums" else kind
            if part == "drums" and any(note.start == start and note.kind == kind for note in self.notes[part][-2:]):
                return
        else:
            start = start + swing + self.pick.gauss(0, 0.006)
        self.notes[part].append(Note(max(0.0, start), max(0.05, long * self.eighth * short), kind, int(pitch), max(1, min(4, loud))))

    def play(self, bar, tune, part="lead", kind="", chords=(), busy=False, loud=3, below=0, octave=0):
        """A melody from that bar on. busy: with small notes between, below: so many steps under it"""
        kind = kind or self.style.lead
        for n, (its, at, long, place) in enumerate(tune):
            place -= below
            if below and chords and not self.fits(self.scale[place], chords[its]) and long >= 2:  # the second voice stays in the chord
                place = next((place + d for d in (1, -1, 2, -2) if self.fits(self.scale[place + d], chords[its])), place)
            after = tune[n + 1][3] - below if n + 1 < len(tune) else None
            strong = at in STRONG[self.style.meter]
            if busy and after is not None and long in (2, 3) and self.pick.random() < 0.45:  # on its way it steps through what lies between, or around its own tone
                between = place + (1 if after > place else -1) if abs(after - place) in (0, 2) else place + (1 if after > place else -1) * max(1, abs(after - place) // 2)
                self.put(part, kind, bar + its, at, long - 1, self.scale[place] + 12 * octave, loud)
                self.put(part, kind, bar + its, at + long - 1, 1, self.scale[between] + 12 * octave, loud - 1)
                continue
            if busy and strong and kind in ("fiddle", "recorder", "flute", "bagpipe", "ney") and self.pick.random() < 0.3:  # a grace note
                self.put(part, kind, bar + its, at - 0.22, 0.24, self.scale[place + 1] + 12 * octave, loud - 1)
            self.put(part, kind, bar + its, at, long, self.scale[place] + 12 * octave, loud if strong else loud - 1, 0.98 if long > 2 or kind in ("choir", "low choir", "strings", "organ") else 0.90)

    def voicing(self, place, low):
        """Five tones of a chord from there up"""
        tones = sorted({(pitch - low) % 12 for pitch in self.chord(place)})
        root = (self.chord(place)[0] - low) % 12
        out = [low + root, *(low + 12 * octave + tone for octave in (0, 1, 2) for tone in tones if 12 * octave + tone > root)]
        return out[:6]

    def accompany(self, bar, place, how, last=False):
        """One bar of chords and bass"""
        style, many = self.style, self.eighths
        if style.bass and not (how == "sparse" and style.bass != "drone"):
            low = self.chord(place)[0]
            while low > 47:
                low -= 12
            while low < 33:
                low += 12
            if style.bass == "drone":
                if bar % 4 == 0:
                    base = self.root % 12 + 36
                    for pitch in (base, base + 7) if style.mode != "phrygian" else (base, base + 12):
                        self.put("bass", "drone", bar, 0, many * 4, pitch, 2)
            elif how == "arpeggio":  # to and fro between two octaves
                for n in range(many):
                    self.put("bass", style.bass, bar, n, 1, low + 12 * (n % 2 if many == 8 else n % 3 == 1), 3 if n in STRONG[style.meter] else 2, 0.8)
            elif how == "driving":
                for n in range(0, many):
                    self.put("bass", style.bass, bar, n, 1, low + (12 if n in (3, 6) else 0), 4 if n in (0, 3, 6) else 2, 0.72)
            else:
                self.put("bass", style.bass, bar, 0, many / 2 if not last else many, low, 3)
                if not last:
                    fifth = low + 7 if (low + 7 - self.root) % 12 in styles.MODES[style.mode] else low
                    self.put("bass", style.bass, bar, many / 2 if style.meter != "3/4" else 4, many / 2 if style.meter != "3/4" else 2, fifth if self.pick.random() < 0.7 else low + 12, 2)
        if not style.chords:
            return
        kind = style.chords
        low = {"low strings": 48, "organ": 52, "harp": 50, "lute": 48, "oud": 45, "harpsichord": 50, "dulcimer": 52, "pizzicato": 48, "squeezebox": 55, "pulse wave": 60, "soft keys": 57}.get(kind, 50)
        tones = self.voicing(place, low)
        if last or how == "held":
            for n, pitch in enumerate(tones[:4]):
                self.put("chords", kind, bar, 0 if kind not in instruments.PLUCKED else 0.06 * n, many, pitch, 2)
        elif how == "arpeggio":  # one voice alone plays the chord, so fast that it sounds like one
            fast = 4 if self.eighth < 0.3 else 6
            for n in range(many * fast):
                self.put("chords", kind, bar, n / fast, 1 / fast, tones[n % 4], 2 if n % (fast * 2) < fast else 1, 1.0)
        elif how == "strummed":
            beats = {"4/4": (2, 6) if style.walk < 2 else (2, 3, 6, 7), "3/4": (2, 4), "6/8": (2, 5) if style.beats > 100 else (1, 2, 4, 5)}[style.meter]
            for at in beats:
                for n, pitch in enumerate(tones[1:4]):
                    self.put("chords", kind, bar, at + 0.05 * n, 1, pitch, 2 if at in beats[::2] else 1, 0.7)
        elif how == "driving":
            for at in range(0, many):
                for pitch in (tones[0], tones[2]) if at in (0, 3, 6) else (tones[0],):
                    self.put("chords", kind, bar, at, 1, pitch, 3 if at in (0, 3, 6) else 1, 0.6)
        elif how == "sparse":
            if self.pick.random() < 0.7:
                at = self.pick.choice((0, 2, 4))
                for n, pitch in enumerate(self.pick.sample(tones[:5], self.pick.choice((1, 2)))):
                    self.put("chords", kind, bar, at + n * 1.5, 5, pitch, 2)
        else:
            order = self.order[:many]
            for at, n in enumerate(order):
                self.put("chords", kind, bar, at, 2, tones[min(n, len(tones) - 1)], 2 if at in STRONG[style.meter] else 1)

    def support(self, bar, places):
        """What is held below or above four bars: each voice goes to the nearest tone of the next chord"""
        if not (kind := self.style.pad):
            return
        voices = getattr(self, "voices", None) or self.voicing(places[0], {"low choir": 45, "choir": 57, "strings": 55}.get(kind, 52))[:3]
        for n, place in enumerate(places):
            voices = [min((pitch for pitch in range(voice - 6, voice + 7) if self.fits(pitch, place)), key=lambda pitch: (abs(pitch - voice), pitch)) for voice in voices]
            for voice in dict.fromkeys(voices):
                self.put("pad", kind, bar + n, 0, self.eighths, voice, 2, 1.0)
        self.voices = voices

    def drum(self, bar, soft=False, fill=False):
        style = self.style
        if not style.drums:
            return
        if style.beat == "sparks":  # single bright tones over it
            if self.pick.random() < 0.5:
                self.put("drums", style.drums, bar, self.pick.randrange(self.eighths), 3, self.scale[self.home + 14 + self.pick.choice((0, 2, 4))], 1)
            return
        for at, drum, loud in BEATS[style.beat]:
            if at >= self.eighths or soft and loud < 2:
                continue
            kind = drum or style.drums
            if style.drums not in PLAIN_DRUMS and drum in ("tek", "ka") and style.drums in ("jingle", "snare"):
                kind = style.drums
            elif style.drums == "war" and drum in ("dum", "tek"):
                kind = "war" if drum == "dum" else "war rim"
            self.put("drums", kind, bar, at, 1, 60, loud - (1 if soft else 0) + (1 if loud > 1 and self.pick.random() < 0.15 else 0))
        if fill:
            for n in range(3 if self.eighths == 6 else 4):
                self.put("drums", "tek" if style.drums in PLAIN_DRUMS else "war rim" if style.drums == "war" else style.drums, bar, self.eighths - 2 + n * 0.5, 1, 60, 2 + n // 2)

    def written(self, seconds=None):
        style, bar_long = self.style, self.eighths * self.eighth
        self.order = self.pick.choice({"4/4": ((0, 2, 3, 4, 3, 2, 3, 2), (0, 1, 2, 3, 4, 3, 2, 1), (0, 2, 4, 2, 3, 2, 4, 2)), "3/4": ((0, 2, 3, 4, 3, 2), (0, 1, 2, 3, 2, 1), (0, 2, 4, 3, 4, 2)), "6/8": ((0, 2, 3, 1, 2, 3), (0, 1, 2, 3, 2, 1))}[style.meter])
        first, second = (self.pick.choice(rows).split() for rows in CHORDS[style.mode])
        rhythm = self.rhythm(style.meter)
        a = self.melody(first, rhythm)
        b = self.melody(second, self.rhythm(style.meter), 2)
        home = self.melody(first, rhythm, 0, a)
        wanted = (seconds or 88.0) / bar_long
        # which parts, one after the other. Each stands for eight bars; a dance is played again and again, and what is slow goes on for two or three
        body = max(1, round((wanted - (4 if wanted > 16 else 2)) / 8))
        if wanted < 9:  # a slow one of half a minute has no time for eight bars: the thought once more, and home
            first, a, home = first[4:], *([(bar - 4, *more) for bar, *more in tune if bar > 3] for tune in (a, home))
        form = {1: "A", 2: "AB", 3: "ABa", 4: "AaBa", 5: "AaBAa", 6: "AaBbAa", 7: "AaBbCAa", 8: "AaBbAaBa"}.get(body) or ("AaBbAaBa" * (body // 8 + 1))[:body - 1] + "a"
        bar = 0
        intro = 4 if wanted > 16 and style.how != "sparse" else 2 if wanted > 7 else 1
        for n in range(intro):
            self.accompany(bar + n, first[n % 4], style.how)
        if intro > 2:
            self.support(bar, first[:2])
        for n in range(intro // 2, intro):
            self.drum(n, soft=True, fill=n == intro - 1 and style.beat not in ("stately", "slow", "secret"))
        bar += intro
        calm = style.how == "sparse"
        c = self.melody(second, self.rhythm(style.meter), -2) if "C" in form else b
        for n, letter in enumerate(form):
            chords, tune = (second, c if letter == "C" else b) if letter in "BbC" else (first, a if letter == "A" else home)
            full, busy = n > 0 and (letter.islower() or n == len(form) - 1), letter.islower() and not calm and style.walk > 0
            if letter in "BbC" and style.second and n % 2 == 0 and style.second not in ("bell", "gong", "chimes") and letter != "b":  # the other one has the tune
                shift = round((CENTER.get(style.second, 67) - CENTER.get(style.lead, 67)) / 12)
                self.play(bar, tune, "lead", style.second, chords, busy, 3, 0, shift)
                other = style.lead
            else:
                self.play(bar, tune, "lead", style.lead, chords, busy, 3 if not calm else 2)
                other = style.second
            if full and other and other not in ("bell", "gong", "chimes"):  # a second voice below it
                shift = round((CENTER.get(other, 67) - CENTER.get(style.lead, 67)) / 12)
                self.play(bar, tune, "second", other, chords, False, 2, 2 if self.pick.random() < 0.6 else 5, shift)
            elif other in ("bell", "gong", "chimes"):
                for k in range(0, len(chords), 4):
                    self.put("second", other, bar + k, 0, self.eighths * 2, self.root + (0 if k == 0 else 7) + (12 if other == "chimes" else 0), 2)
            for k, place in enumerate(chords):
                self.accompany(bar + k, place, style.how)
                self.drum(bar + k, soft=n == 0 and style.walk < 2, fill=k == len(chords) - 1 and style.beat not in ("stately", "slow", "secret", "sparks", "") and n + 1 < len(form))
            for k in range(0, len(chords), 4):
                self.support(bar + k, chords[k:k + 4])
            bar += len(chords)
        ends = ["5" if style.mode == "major" and self.pick.random() < 0.3 else "3" if style.mode != "eastern" else "1", "0"]  # one last breath, and home
        self.accompany(bar, ends[0], style.how)
        self.support(bar, ends)
        self.drum(bar, soft=True)
        self.accompany(bar + 1, "0", style.how, last=True)
        self.put("lead", style.lead, bar, 0, self.eighths * 0.9, self.near(a[-1][3], ends[0]), 2)
        self.put("lead", style.lead, bar + 1, 0, self.eighths, self.root + (12 if a[-1][3] - self.home > 4 else 0), 2)
        if style.drums and style.beat not in ("sparks", "secret"):
            self.put("drums", style.drums if style.drums != "jingle" else "dum", bar + 1, 0, 1, 60, 3)
        bar += 2
        whole = bar * bar_long + FADES
        return Tune(style, KEYS[self.root % 12], whole, {part: slowed(notes, (bar - 2) * bar_long, bar_long) for part, notes in self.notes.items() if notes}, bar, form)

    def near(self, place, chord):
        return self.scale[min((place + d for d in range(-3, 4) if self.fits(self.scale[place + d], chord)), key=lambda one: abs(one - place), default=place)]


def slowed(notes, begin, bar_long):
    """The last two bars take their time"""
    out = []
    for note in notes:
        over = max(0.0, note.start - begin)
        out.append(note._replace(start=note.start + over * over / bar_long * 0.09, long=note.long * (1.12 if over else 1)))
    return out


# ---- as sound -----------------------------------------------------------------------------------------------------
def played(tune):
    """-> (left, right), lists of values. Each part is laid out by itself, gets its place from left to right, and all of them share one room"""
    many = int((tune.seconds + 1.2 + 2.2 * tune.style.room) * RATE)
    left, right, wet = ([0.0] * many for _ in range(3))
    turns = random.Random(5)
    for part, notes in tune.notes.items():
        lane = [0.0] * many
        for note in notes:
            values = instruments.note(note.kind, note.pitch, max(1, round(note.long * 20)), note.loud, turns.randrange(3))
            begin = int(note.start * RATE)
            much = (0.45 + 0.18 * note.loud) * FEWER.get(note.kind, 1.0)
            end = min(many, begin + len(values))
            lane[begin:end] = [a + much * b for a, b in zip(lane[begin:end], values)]
        gain, side = LOUD[part], SIDE[part]
        l, r = gain * math.cos((side + 1) * math.pi / 4), gain * math.sin((side + 1) * math.pi / 4)
        left = [a + l * b for a, b in zip(left, lane)]
        right = [a + r * b for a, b in zip(right, lane)]
        send = gain * (0.5 if part in ("bass", "drums") else 1.2 if part == "pad" else 1.0)
        wet = [a + send * b for a, b in zip(wet, lane)]
    room, tape = tune.style.room, tune.style.called.endswith("dungeon synth")
    much = 0.10 + 0.32 * room
    if tape:
        wet = repeated(wet, 45 / tune.style.beats)
    echo_l, echo_r = echoes(wet, room, 0), echoes(wet, room, 23)
    left, right = ([a + much * b for a, b in zip(side, echo)] for side, echo in ((left, echo_l), (right, echo_r)))
    return finished(*(taped(left, right) if tape else (left, right)), tune.seconds + 0.6 + 2.0 * room, 0.08 if tune.style.beat == "battle" else 0.06)


def repeated(values, late):
    """All of it again after so many seconds, duller and weaker each time"""
    late, out = int(late * RATE), []
    before = [0.0] * (late + 1)
    for at in range(0, len(values), late):
        now = [v + 0.45 * (0.5 * a + 0.5 * b) for v, a, b in zip(values[at:at + late], before[1:], before)]
        out += now
        before = [before[-1], *now]
    return out


def taped(*sides):
    """As an old tape plays it: its speed is never quite even, what is loud is pressed, the highest tones are gone, and it hisses a little"""
    by, out = 0.2 / (math.sqrt(sum(v * v for side in sides for v in side) / sum(map(len, sides))) or 1), []
    away = lambda n: 12 + 10 * math.sin(3.4 * n / RATE) + 0.4 * math.sin(36 * n / RATE)  # so many values late
    for number, side in enumerate(sides):
        hiss, soft, lane = random.Random(number).random, 0.0, []
        side = [*[0.0] * 24, *side]
        for begin in range(0, len(side) - 24, 256):
            many = min(256, len(side) - 24 - begin)
            at = begin + 24 - away(begin)
            step = 1 + (away(begin) - away(begin + 256)) / 256
            for _ in range(many):
                n = int(at)
                soft += (side[n] + (side[n + 1] - side[n]) * (at - n) - soft) * 0.75
                lane.append(math.tanh(by * soft) + (hiss() - 0.5) * 0.0025)
                at += step
        out.append(lane)
    return out


def echoes(values, room, apart):
    """What the walls give back: four echoes that go round and get duller, then two that blur them"""
    whole = [0.0] * len(values)
    for late in (558, 594, 638, 678):  # samples at this rate
        late += apart
        keeps = 0.70 + 0.21 * room
        before, out = [0.0] * (late + 1), []
        for at in range(0, len(values), late):
            block = values[at:at + late]
            now = [v + keeps * (0.62 * a + 0.38 * b) for v, a, b in zip(block, before[1:], before)]
            out += now
            before = [before[late], *now, *([0.0] * (late - len(now)))]
        whole = [a + 0.25 * b for a, b in zip(whole, out)]
    for late in (278, 113):
        late += apart
        line, out = [0.0] * late, []
        for at in range(0, len(whole), late):
            block = whole[at:at + late]
            now = [v + 0.5 * a for v, a in zip(block, line)]
            out += [a - 0.5 * v for a, v in zip(line, now)]
            line = now + [0.0] * (late - len(now))
        whole = out
    return whole


def finished(left, right, seconds, loud=0.06):
    """Without what is too deep to be heard, as loud as the game's own music, nothing over the edge, and quiet at the end"""
    out, many = [], min(len(left), int(seconds * RATE))
    lanes = []
    for lane in (left, right):
        low, clean = 0.0, []
        for v in lane[:many]:
            low += (v - low) * 0.008
            clean.append(v - low)
        lanes.append(clean)
    power = math.sqrt(sum(a * a + b * b for a, b in zip(*lanes)) / max(1, 2 * many)) or 1
    by, fade = loud / power, int(0.8 * RATE)
    for lane in lanes:
        values = [math.copysign(0.4 + 0.5 * math.tanh((abs(by * v) - 0.4) / 0.5), v) if abs(by * v) > 0.4 else by * v for v in lane]
        for n in range(min(fade, many)):
            values[-1 - n] *= n / fade
        out.append(array.array("h", (int(max(-1.0, min(1.0, v)) * 32000) for v in values)))
    return tuple(out)


def composed(words, seed=1, seconds=None, place=""):
    """-> (Tune, what was understood)"""
    wish = styles.understood(words, place)
    return Writer(wish.style, f"{words.lower().strip()} {seed}").written(seconds or wish.seconds), wish
