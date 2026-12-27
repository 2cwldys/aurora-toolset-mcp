"""The band that plays a tune with real, recorded instruments, out of a SoundFont: who is played by which of its recordings, how loud each of them is beside the others, and all of them in one room. The same
notes as from instruments.py, and what the file has no recording of is played from there"""
import array
import functools
import math
import random
from typing import NamedTuple

from PIL import Image, ImageMath

import composer
import instruments
import soundfont
from soundfont import LINEAR, RATE


class Player(NamedTuple):
    """presets: (bank, program) that can play it, the best first. level: how loud a note of it is beside the others. key: a drum has this one key. shift: so many half tones higher. as_: what it is, if the file has
    no such instrument and another one stands for it"""
    presets: tuple
    level: float
    key: int | None = None
    shift: float = 0.0
    as_: str = ""


GUITAR = "a guitar with nylon strings"
KIT, HALL = (128, 0), (128, 48)  # the drums of every such file, and those of an orchestra
BAND = {"lute": Player(((0, 24),), 0.44, None, 0, GUITAR), "bass lute": Player(((0, 24),), 0.12, None, 0, GUITAR), "oud": Player(((0, 24),), 0.21, None, 0, GUITAR), "harp": Player(((0, 46),), 0.47),
        "harpsichord": Player(((0, 6),), 0.20), "dulcimer": Player(((0, 15),), 0.24), "pizzicato": Player(((0, 45),), 0.22), "chimes": Player(((0, 9), (0, 10)), 0.19, None, 0, "a glockenspiel"), "bell": Player(((8, 14), (0, 14)), 0.08),
        "flute": Player(((0, 73),), 0.43), "recorder": Player(((0, 74),), 0.39), "ney": Player(((0, 77), (0, 75)), 0.32, None, 0, "a shakuhachi, a flute of bamboo"), "fiddle": Player(((0, 110), (0, 40)), 0.52),
        "strings": Player(((0, 48),), 0.46), "low strings": Player(((0, 48),), 0.39), "horn": Player(((1, 60), (0, 60)), 0.36), "horns": Player(((0, 60),), 0.36), "bagpipe": Player(((0, 109),), 0.22),
        "hurdy-gurdy": Player(((0, 110), (0, 40)), 0.33, None, 0, "a fiddle"), "squeezebox": Player(((0, 21),), 0.24), "organ": Player(((0, 19),), 0.33), "choir": Player(((0, 52),), 0.41), "low choir": Player(((0, 52),), 0.47),
        "drone": Player(((0, 43),), 0.40, None, 0, "a double bass"),
        "dum": Player((HALL, KIT), 0.14, 64, -4, "a conga"), "tek": Player((HALL, KIT), 0.06, 60), "ka": Player((HALL, KIT), 0.05, 62), "jingle": Player((HALL, KIT), 0.06, 54), "snare": Player((HALL, KIT), 0.12, 38),
        "tabor": Player(((0, 117),), 0.18, 64, 0, "a tom"), "war": Player(((0, 116),), 0.16, 52, 0, "a taiko"), "war rim": Player((HALL, KIT), 0.05, 37), "clap": Player((KIT,), 0.06, 39), "step": Player((HALL, KIT), 0.08, 36)}
STROKES = {1: 54, 2: 74, 3: 94, 4: 114}  # how hard a key is struck for how loud a note is written
UNLIKE = 5                               # and so much harder or weaker, for no two strokes are the same


def with_all(how, **rows):
    """Reckons with whole rows of values: with_all(lambda v: v["a"] + 0.5 * v["b"], a=.., b=..)"""
    return ImageMath.lambda_eval(how, **rows)


def preset_of(font, kind):
    """Which recordings of this file play it, or None"""
    return next((preset for preset in BAND[kind].presets if preset in font.presets), None) if kind in BAND else None


def told(font, kinds, called):
    """[sentences for the user]: from where they are, then who stands for whom, and who had to be computed"""
    stand, lacks = {}, []
    for kind in dict.fromkeys(kinds):
        name = composer.CALLED.get(kind, kind)
        if not preset_of(font, kind):
            lacks.append(name)
        elif BAND[kind].as_:
            stand.setdefault(BAND[kind].as_, []).append(f"the {name}")
    out = [f"Real, recorded instruments play, from {called}. \"without the recordings\" gives the computed ones."]
    if stand:
        said = ", ".join(f"{as_} for {' and '.join(names)}" for as_, names in stand.items())
        out.append(f"{said[0].upper()}{said[1:].replace(' for ', ' stands for ', 1)}.")
    return out + [f"No recording there: {', '.join(lacks)}, so that is computed."] * bool(lacks)


def struck(font, kind, pitch, stroke, seconds):
    player = BAND[kind]
    return font.note(preset_of(font, kind), pitch if player.key is None else player.key, stroke, seconds, player.shift)


def loudness(rows):
    """Of a note: the middle of its loudest fifth of a second"""
    wide = max(row.width for row, _ in rows)
    whole = Image.new("F", (max(wide, RATE // 5), 1))
    for row, _ in rows:
        added(whole, row, 0, 1.0)
    parts = max(1, whole.width // (RATE // 10))
    power = array.array("f", with_all(lambda v: v["a"] * v["a"], a=whole).resize((parts, 1), Image.Resampling.BOX).tobytes())
    return math.sqrt(max(sum(power[n:n + 2]) / len(power[n:n + 2]) for n in range(parts)))


@functools.lru_cache(256)
def gain(font, kind):
    """Files differ in how loud each instrument is. Here every one of them is as loud as it has to be beside the others"""
    rows = struck(font, kind, composer.CENTER.get(kind, 60), STROKES[3], 0.6)
    return BAND[kind].level / max(1e-4, loudness(rows)) if rows else 0.0


def added(whole, row, at, much):
    """Lays a row over a longer one, from there on"""
    long = min(row.width, whole.width - at)
    if long > 0:
        row = row if long == row.width else row.crop((0, 0, long, 1))
        whole.paste(with_all(lambda v: v["a"] + v["b"] * much, a=whole.crop((at, 0, at + long, 1)), b=row), (at, 0))


def computed(kind, pitch, long, loud, turn):
    """What the file doesn't have, as instruments.py plays it"""
    values = instruments.note(kind, pitch, long, loud, turn)
    much = (0.45 + 0.18 * loud) * composer.FEWER.get(kind, 1.0)
    row = Image.frombytes("F", (len(values), 1), array.array("f", values).tobytes())
    return [(with_all(lambda v: v["a"] * much, a=row.resize((len(values) * RATE // instruments.RATE, 1), Image.Resampling.BICUBIC)), 0.0)]


def played(tune, font):
    """-> (left, right) with RATE values a second. Each note is made once, and laid wherever it stands"""
    many = int((tune.seconds + 1.2 + 2.2 * tune.style.room) * RATE)
    left, right, wet = (Image.new("F", (many, 1)) for _ in range(3))
    turns, alike = random.Random(5), {}
    for part, notes in tune.notes.items():
        for note in notes:
            alike.setdefault((note.kind, note.pitch, max(1, round(note.long * 20)), note.loud, turns.randrange(3)), []).append((part, int(note.start * RATE)))
    for (kind, pitch, long, loud, turn), places in alike.items():
        there = preset_of(font, kind) is not None and gain(font, kind)
        rows, much = (struck(font, kind, pitch, STROKES[loud] + UNLIKE * (turn - 1), long / 20), there) if there else (computed(kind, pitch, long, loud, turn), 1.0)
        for part, begin in places:
            own = composer.LOUD[part] * much
            for row, side in rows:
                turned = (max(-1.0, min(1.0, composer.SIDE[part] + 0.6 * side)) + 1) * math.pi / 4
                added(left, row, begin, own * math.cos(turned))
                added(right, row, begin, own * math.sin(turned))
                added(wet, row, begin, own * (0.5 if part in ("bass", "drums") else 1.2 if part == "pad" else 1.0))
    room = tune.style.room
    dull = array.array("f", wet.resize((many * composer.RATE // RATE, 1), Image.Resampling.BICUBIC).tobytes()).tolist()
    much, sides = 0.10 + 0.32 * room, []
    for side, apart in ((left, 0), (right, 23)):
        echo = array.array("f", composer.echoes(dull, room, apart))
        echo = Image.frombytes("F", (len(echo), 1), echo.tobytes()).resize((many, 1), Image.Resampling.BICUBIC)
        sides.append(with_all(lambda v: v["a"] + v["b"] * much, a=side, b=echo))
    return finished(sides, tune.seconds + 0.6 + 2.0 * room, 0.08 if tune.style.beat == "battle" else 0.06)


def finished(sides, seconds, loud):
    """As composer.finished: without what is too deep to be heard, as loud as the game's own music, nothing over the edge, and quiet at the end"""
    many = min(sides[0].width, int(seconds * RATE))
    sides = [side.crop((0, 0, many, 1)) for side in sides]
    slow = max(4, many // 1600)
    sides = [with_all(lambda v: v["a"] - v["b"], a=side, b=side.resize((slow, 1), Image.Resampling.BICUBIC).resize((many, 1), Image.Resampling.BICUBIC)) for side in sides]
    power = math.sqrt(sum(with_all(lambda v: v["a"] * v["a"], a=side).resize((1, 1), Image.Resampling.BOX).getpixel((0, 0)) for side in sides) / 2) or 1
    by, fade = loud / power, min(int(0.8 * RATE), many)

    def bent(v):  # what is loud is pressed together softly: nearly tanh, as a fraction
        size = v["max"](abs(v["a"] * by), 1e-6)
        over = v["min"](v["max"](size - 0.4, 0.0) / 0.5, 3.0)
        press = 0.5 * over * (27 + over * over) / (27 + 9 * over * over)
        return v["a"] * by * 32000 * (v["min"](size, 0.4) + press) / size
    out = []
    for side in sides:
        row = with_all(bent, a=side)
        end = with_all(lambda v: v["a"] * v["b"], a=row.crop((many - fade, 0, many, 1)), b=soundfont.LINE.resize((fade, 1), LINEAR, box=(1, 0, 1 + soundfont.STEPS, 1)).transpose(Image.Transpose.FLIP_LEFT_RIGHT))
        row.paste(end, (many - fade, 0))
        out.append(array.array("h", map(int, array.array("f", row.tobytes()))))
    return tuple(out)
