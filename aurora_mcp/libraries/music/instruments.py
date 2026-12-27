"""Instruments, made by numbers alone: a string that is plucked, a flute, a fiddle, a horn, a choir, an organ, drums and bells. Each note is a list of values between about -1 and 1"""
import functools
import math
import random

RATE = 22050
TAU = 2 * math.pi


def hertz(pitch):
    """Of a key: 69 is the a' with 440 Hz"""
    return 440.0 * 2 ** ((pitch - 69) / 12)


# ---- what is plucked or struck: each of its tones dies away by itself -------------------------------------------------
# (where the finger is on the string, seconds until the lowest tone is quiet, how much faster the higher ones are, how hard the attack, cents between its two strings, [(Hz, wide, how much)] of its body)
PLUCKED = {"lute": (0.16, 1.7, 0.30, 0.35, 2.2, ((115, 60, 0.9), (230, 90, 0.8), (480, 200, 0.5))), "harp": (0.36, 2.6, 0.22, 0.10, 0.0, ((180, 160, 0.6), (420, 260, 0.4))),
           "oud": (0.21, 1.1, 0.36, 0.45, 2.8, ((105, 50, 1.1), (200, 80, 0.8), (390, 150, 0.5))), "harpsichord": (0.09, 1.5, 0.16, 0.55, 1.2, ((220, 160, 0.4), (900, 700, 0.6))),
           "dulcimer": (0.12, 1.9, 0.20, 0.60, 3.0, ((260, 160, 0.5), (700, 500, 0.5))), "pizzicato": (0.24, 0.42, 0.45, 0.30, 0.0, ((196, 70, 1.0), (290, 90, 0.8), (460, 160, 0.4))), "bass lute": (0.18, 1.9, 0.38, 0.30, 0.0, ((80, 45, 0.9), (160, 80, 0.7)))}
BELLS = {"bell": ((0.5, 5.2, 0.55), (1.0, 4.6, 1.0), (1.19, 3.6, 0.55), (1.5, 3.0, 0.45), (2.0, 2.4, 0.6), (2.66, 1.6, 0.3), (4.1, 0.9, 0.2)), "chimes": ((1.0, 2.4, 1.0), (2.76, 1.5, 0.45), (5.4, 0.8, 0.22), (8.93, 0.4, 0.1)),
         "gong": ((0.56, 5.0, 0.5), (1.0, 6.0, 1.0), (1.48, 4.4, 0.6), (2.09, 3.4, 0.55), (2.95, 2.4, 0.4), (4.17, 1.5, 0.25)), "anvil": ((1.0, 0.5, 0.5), (2.41, 0.7, 1.0), (3.9, 0.5, 0.6), (5.7, 0.35, 0.5), (8.2, 0.2, 0.3))}


def ringing(parts, seconds, pick, click=0.0):
    """Tones that die away one over the other. parts: (Hz, seconds until quiet, how loud)"""
    many = int(RATE * seconds)
    out = [0.0] * many
    for hz, long, much in parts:
        if not 20 < hz < RATE * 0.46 or abs(much) < 0.002:
            continue
        turn, less, its = TAU * hz / RATE, math.exp(-6.9 / (long * RATE)), min(many, int(long * RATE))
        a, b, y1, y2 = 2 * less * math.cos(turn), less * less, 0.0, -much * math.sin(turn) / less
        values = []
        for _ in range(its):
            y1, y2 = a * y1 - b * y2, y1
            values.append(y1)
        out[:its] = [x + y for x, y in zip(out, values)]
    soft = 0.0
    for n in range(min(many, int(RATE * 0.02)) if click else 0):  # the finger, or the hammer
        soft += (pick.uniform(-1, 1) - soft) * 0.45
        out[n] += soft * click * math.exp(-n / (RATE * 0.004))
    for n in range(min(many, 24)):
        out[n] *= n / 24
    return ended(out)


def ended(out, soft=0.02):
    """Without a crack at its end"""
    last = min(len(out), int(RATE * soft))
    for n in range(last):
        out[-1 - n] *= n / last
    return out


def plucked(kind, pitch, seconds, pick):
    where, long, faster, hard, apart, body = PLUCKED[kind]
    hz, parts = hertz(pitch), []
    long *= (220 / hz) ** 0.45
    for k in range(1, 26):
        if k * hz > min(9000, RATE * 0.45):
            break
        its = k * hz * math.sqrt(1 + 0.00006 * k * k)  # a real string is a little stiff
        much = math.sin(math.pi * k * where) / k ** (1.15 - 0.4 * hard) * (0.55 + sum(gain / (1 + ((its - at) / wide) ** 2) for at, wide, gain in body)) * pick.uniform(0.88, 1.12)
        for n in ((-0.5, 0.5) if apart else (0,)):
            parts.append((its * 2 ** (n * apart / 1200), long / (1 + faster * (k - 1)) * pick.uniform(0.93, 1.07), much / (2 if apart else 1)))
    return level(ringing(parts, min(seconds + 0.35, long * 1.05), pick, 0.10 * hard + 0.02))


def struck(kind, pitch, seconds, pick):
    hz = hertz(pitch)
    return level(ringing([(hz * times * pick.uniform(0.998, 1.002), long, much) for times, long, much in BELLS[kind]], max(times[1] for times in BELLS[kind]), pick, 0.05 if kind != "anvil" else 0.5))


def level(out, most=0.8):
    top = max(map(abs, out), default=0) or 1
    return [v * most / top for v in out]


# ---- what sounds as long as it is blown or bowed ----------------------------------------------------------------------
def formed(peaks):
    """How loud a tone at so many Hz is in a mouth or a body: [(Hz, wide, how much)]"""
    return lambda hz: sum(much * math.exp(-((hz - at) / wide) ** 2) for at, wide, much in peaks)


def dulled(hz, edge):
    """How much a filter leaves of a tone: all of it far below its edge, little above, and a bit more right on it"""
    return (1 + 0.6 * math.exp(-((hz - edge) / (0.35 * edge)) ** 2)) / (1 + (hz / edge) ** 4) ** 0.5


AAH, OOH = formed(((700, 170, 1.0), (1150, 200, 0.55), (2700, 350, 0.18), (3400, 400, 0.10))), formed(((330, 130, 1.0), (850, 170, 0.35), (2500, 350, 0.05)))
FIDDLE = formed(((280, 90, 0.9), (460, 120, 1.0), (850, 260, 0.6), (1300, 400, 0.6), (2500, 700, 0.75), (3600, 900, 0.3)))
# name: (how loud each tone is by its number and Hz when it is played softly, and when loudly; seconds until it is there, seconds until it is gone, [(cents beside, how loud)] of those who play it together,
# how far it trembles in cents, how often a second, after so many seconds; how much breath; how loud it stays)
BLOWN = {"flute": (lambda k, hz: (1.0, 0.30, 0.10, 0.03, 0.01)[k - 1] if k < 6 else 0, lambda k, hz: (1.0, 0.55, 0.24, 0.10, 0.05, 0.02)[k - 1] if k < 7 else 0, 0.06, 0.10, ((0, 1.0),), 14, 4.9, 0.35, 0.045, 0.9),
         "recorder": (lambda k, hz: (1.0, 0.06, 0.20, 0.02, 0.05)[k - 1] if k < 6 else 0, lambda k, hz: (1.0, 0.10, 0.34, 0.05, 0.12, 0.02, 0.03)[k - 1] if k < 8 else 0, 0.035, 0.07, ((0, 1.0),), 7, 4.6, 0.45, 0.03, 0.95),
         "ney": (lambda k, hz: (1.0, 0.5, 0.16, 0.06)[k - 1] if k < 5 else 0, lambda k, hz: (1.0, 0.8, 0.40, 0.16, 0.08, 0.04)[k - 1] if k < 7 else 0, 0.09, 0.14, ((0, 1.0),), 22, 5.1, 0.25, 0.13, 0.85),
         "fiddle": (lambda k, hz: FIDDLE(hz) / k ** 0.75, lambda k, hz: FIDDLE(hz) / k ** 0.45, 0.07, 0.10, ((0, 1.0),), 17, 5.6, 0.22, 0.012, 0.92),
         "strings": (lambda k, hz: FIDDLE(hz) / k ** 1.15, lambda k, hz: FIDDLE(hz) / k ** 0.85, 0.42, 0.60, ((-9, 0.8), (-3, 1.0), (4, 1.0), (10, 0.8)), 9, 5.2, 0.4, 0.004, 0.95),
         "low strings": (lambda k, hz: FIDDLE(hz * 1.7) / k ** 1.0, lambda k, hz: FIDDLE(hz * 1.7) / k ** 0.7, 0.09, 0.16, ((-6, 1.0), (5, 1.0)), 7, 5.0, 0.4, 0.006, 0.8),
         "horn": (lambda k, hz: 1 / k ** 1.9, lambda k, hz: math.exp(-((hz - 480) / 900) ** 2) + 0.4 / k ** 1.2, 0.09, 0.16, ((0, 1.0),), 5, 4.6, 0.6, 0.006, 0.88),
         "horns": (lambda k, hz: 1 / k ** 1.8, lambda k, hz: math.exp(-((hz - 520) / 1000) ** 2) + 0.4 / k ** 1.1, 0.10, 0.2, ((-7, 0.9), (0, 1.0), (8, 0.9)), 5, 4.5, 0.6, 0.006, 0.88),
         "bagpipe": (lambda k, hz: 1 / k ** 0.55 if k % 2 else 0.6 / k ** 0.6, lambda k, hz: 1 / k ** 0.45 if k % 2 else 0.7 / k ** 0.5, 0.02, 0.03, ((0, 1.0), (4, 0.5)), 3, 5.5, 0.3, 0.004, 1.0),
         "hurdy-gurdy": (lambda k, hz: FIDDLE(hz) / k ** 0.35, lambda k, hz: FIDDLE(hz) / k ** 0.3, 0.05, 0.08, ((-4, 1.0), (4, 1.0)), 4, 6.0, 0.1, 0.02, 1.0),
         "squeezebox": (lambda k, hz: 1 / k ** 0.9 if k % 2 else 0.5 / k, lambda k, hz: 1 / k ** 0.7 if k % 2 else 0.6 / k ** 0.8, 0.04, 0.06, ((-7, 1.0), (7, 1.0)), 2, 5.0, 0.3, 0.004, 1.0),
         "organ": (lambda k, hz: {1: 1.0, 2: 0.8, 3: 0.35, 4: 0.5, 6: 0.22, 8: 0.25}.get(k, 0), lambda k, hz: {1: 1.0, 2: 0.9, 3: 0.5, 4: 0.7, 5: 0.12, 6: 0.4, 8: 0.45, 12: 0.15}.get(k, 0), 0.05, 0.22, ((-2, 1.0), (2, 1.0)), 0, 5.0, 1.0, 0.01, 1.0),
         "choir": (lambda k, hz: OOH(hz), lambda k, hz: AAH(hz), 0.35, 0.55, ((-11, 0.8), (-4, 1.0), (3, 1.0), (12, 0.8)), 16, 5.3, 0.3, 0.012, 0.95),
         "low choir": (lambda k, hz: OOH(hz * 1.15), lambda k, hz: AAH(hz * 1.12), 0.40, 0.60, ((-10, 0.8), (-3, 1.0), (4, 1.0), (9, 0.8)), 12, 4.9, 0.3, 0.010, 0.95),
         "drone": (lambda k, hz: FIDDLE(hz * 1.4) / k ** 0.6, lambda k, hz: FIDDLE(hz * 1.4) / k ** 0.5, 0.8, 0.9, ((-5, 1.0), (4, 1.0)), 3, 0.31, 0.0, 0.01, 1.0),
         # the voices of an old game: they are there at once, and tremble late
         "square wave": (lambda k, hz: k % 2 / k, lambda k, hz: k % 2 / k, 0.003, 0.012, ((0, 1.0),), 12, 6.0, 0.22, 0.0, 0.62),
         "pulse wave": (lambda k, hz: abs(math.sin(math.pi * k / 4)) / k, lambda k, hz: abs(math.sin(math.pi * k / 8)) / k, 0.003, 0.010, ((0, 1.0),), 8, 6.0, 0.25, 0.0, 0.55),
         "triangle wave": (lambda k, hz: k % 2 / k ** 2 + 0.02 * (k in (15, 17)), lambda k, hz: k % 2 / k ** 2 + 0.03 * (k in (15, 17, 31, 33)), 0.003, 0.012, ((0, 1.0),), 0, 6.0, 1.0, 0.0, 0.95),
         # those of an old synthesizer: a saw, or something like glass, behind a filter, and never quite in tune
         "synth lead": (lambda k, hz: dulled(hz, 900) / k, lambda k, hz: dulled(hz, 1900) / k, 0.05, 0.30, ((-5, 1.0), (4, 1.0)), 9, 4.7, 0.45, 0.004, 0.85),
         "warm pad": (lambda k, hz: dulled(hz, 420) / k, lambda k, hz: dulled(hz, 800) / k, 0.9, 1.4, ((-8, 0.9), (-3, 1.0), (3, 1.0), (9, 0.9)), 4, 0.37, 0.0, 0.004, 1.0),
         "synth bass": (lambda k, hz: dulled(hz, 220) / k, lambda k, hz: dulled(hz, 420) / k, 0.02, 0.22, ((-4, 1.0), (3, 1.0)), 2, 0.5, 0.0, 0.0, 0.6),
         "soft keys": (lambda k, hz: {1: 1.0, 2: 0.28, 3: 0.10, 4: 0.12}.get(k, 0), lambda k, hz: {1: 1.0, 2: 0.45, 3: 0.18, 4: 0.28, 7: 0.08}.get(k, 0), 0.006, 0.5, ((-3, 1.0), (3, 1.0)), 3, 0.8, 0.0, 0.0, 0.06)}
STEPS = 1024


@functools.lru_cache(512)
def round_of(kind, loud, hz):
    """One round of the wave as a table, only with tones that this rate can hold"""
    how = BLOWN[kind][1 if loud else 0]
    parts = [(k, how(k, k * hz)) for k in range(1, 40) if k * hz < RATE * 0.44]
    whole = math.sqrt(sum(much * much for _, much in parts)) or 1
    turn = random.Random(kind)
    parts = [(k, much / whole, turn.uniform(0, TAU) if k > 1 else 0) for k, much in parts if much > 0.002]
    table = [sum(much * math.sin(TAU * k * n / STEPS + at) for k, much, at in parts) for n in range(STEPS)]
    return [*table, table[0], table[1]]


def blown(kind, pitch, seconds, pick, loud=0.6, slide=0.0):
    """slide: from so many half tones below up to its pitch, as a fiddler does"""
    _, _, there, gone, those, wide, often, late, breath, stays = BLOWN[kind]
    hz = hertz(pitch)
    near = hertz(round(pitch / 3) * 3)
    soft, hard = round_of(kind, False, near), round_of(kind, True, near)
    there, many = min(there, seconds * 0.5), int(RATE * (seconds + gone))
    held, out = int(RATE * seconds), None
    for cents, much in those:
        at, base, drift = pick.uniform(0, STEPS), hz * 2 ** (cents / 1200) * STEPS / RATE, pick.uniform(0, TAU)
        fast, values = often * pick.uniform(0.94, 1.06), []
        for n in range(0, many, 64):  # everything that changes slowly is reckoned once for so many values
            t = n / RATE
            trembling = wide * min(1.0, max(0.0, t - late) / 0.4) * math.sin(TAU * fast * t + drift) if late < seconds or not late else 0
            glide = -100 * slide * max(0.0, 1 - t / 0.09) if slide else 0
            step = base * 2 ** ((trembling + glide) / 1200)
            rise = min(1.0, t / there) if there else 1.0
            bright = min(1.0, loud * (0.35 + 0.65 * rise) * (1.0 - 0.25 * min(1.0, t / max(0.3, seconds))))
            dull = 1 - bright
            for _ in range(min(64, many - n)):
                i = int(at)
                f = at - i
                values.append((soft[i] + (soft[i + 1] - soft[i]) * f) * dull + (hard[i] + (hard[i + 1] - hard[i]) * f) * bright)
                at += step
                if at >= STEPS:
                    at -= STEPS
        out = [much * v for v in values] if out is None else [x + much * v for x, v in zip(out, values)]
    whole = 1 / math.sqrt(sum(much * much for _, much in those))
    blur, under, last = 0.0, 0.0, max(1, many - held)
    up = max(1, int(there * RATE))
    noise = min(0.9, hz * 3 * TAU / RATE)
    for n in range(many):
        shape = (0.5 - 0.5 * math.cos(math.pi * n / up)) if n < up else 1.0 if n < up * 2 else stays + (1 - stays) * math.exp(-(n - 2 * up) / (0.4 * RATE))
        if n >= held:
            shape *= (0.5 + 0.5 * math.cos(math.pi * (n - held) / last))
        if breath:
            blur += (pick.random() * 2 - 1 - blur) * noise
            under += (blur - under) * 0.1
            out[n] = (out[n] * whole * 0.55 + (blur - under) * breath * (1.6 if n < up * 2 else 1.0)) * shape
        else:
            out[n] *= whole * 0.55 * shape
    return out


# ---- drums ------------------------------------------------------------------------------------------------------------
def skin(low, high, long, much, pick, slap=0.2, bright=0.4):
    """Something with a skin: its tone falls a little after the stroke"""
    many, at, over, soft, out = int(RATE * long), 0.0, 0.0, 0.0, []
    for n in range(many):
        t = n / RATE
        hz = low + (high - low) * math.exp(-t / 0.03)
        at += TAU * hz / RATE
        over += TAU * hz * 1.59 / RATE
        soft += (pick.random() * 2 - 1 - soft) * bright
        out.append((math.sin(at) * math.exp(-6 * t / long) + 0.35 * math.sin(over) * math.exp(-13 * t / long)) * much + soft * slap * math.exp(-t / 0.012))
    return ended(out)


def jingles(pick, long=0.22, much=0.5):
    many, out, last = int(RATE * long), [], 0.0
    beats = [pick.uniform(0, 0.03) for _ in range(5)]
    tones = [(pick.uniform(5200, 9400), pick.uniform(0.3, 1.0), pick.uniform(0, TAU)) for _ in range(6)]
    for n in range(many):
        t = n / RATE
        how = sum(math.exp(-(t - beat) / 0.045) for beat in beats if t >= beat) / 3
        noise = pick.random() * 2 - 1
        out.append((0.5 * (noise - last) + 0.25 * sum(m * math.sin(TAU * hz * t + at) for hz, m, at in tones)) * how * much)
        last = noise
    return ended(out)


def chip(low, high, long, much, pick, noise=0.0, held=1):
    """A drum of an old game: a square wave that falls, or noise that stays for so many values, which makes it deeper"""
    many, at, rough, out = int(RATE * long), 0.0, 0.0, []
    for n in range(many):
        t = n / RATE
        at += (low + (high - low) * math.exp(-t / 0.025)) / RATE
        rough = pick.choice((-1.0, 1.0)) if n % held == 0 else rough
        out.append(((1.0 if at % 1 < 0.5 else -1.0) * (1 - noise) + rough * noise) * much * round(15 * (1 - n / many) ** 1.6) / 15)  # as loud as one of sixteen steps
    return ended(out, 0.003)


DRUMS = {"chip kick": lambda p: chip(48, 260, 0.14, 0.75, p), "chip snare": lambda p: chip(170, 330, 0.13, 0.5, p, 0.8, 3), "chip hat": lambda p: chip(0, 0, 0.045, 0.26, p, 1.0), "dum": lambda p: skin(82, 150, 0.55, 0.9, p, 0.18, 0.3), "tek": lambda p: skin(310, 420, 0.13, 0.45, p, 0.55, 0.8), "ka": lambda p: skin(420, 520, 0.08, 0.30, p, 0.40, 0.9), "jingle": lambda p: jingles(p),
         "war": lambda p: skin(52, 105, 1.05, 1.0, p, 0.30, 0.25), "war rim": lambda p: skin(190, 240, 0.10, 0.4, p, 0.6, 0.7), "tabor": lambda p: skin(150, 215, 0.24, 0.7, p, 0.45, 0.6),
         "snare": lambda p: [a + b for a, b in zip(skin(185, 240, 0.20, 0.5, p, 0.3, 0.7), jingles(p, 0.20, 0.5))], "clap": lambda p: jingles(p, 0.09, 0.4), "step": lambda p: skin(68, 95, 0.22, 0.7, p, 0.5, 0.15)}


@functools.lru_cache(4096)
def note(kind, pitch, long, loud, turn):
    """The values of a note, kept: long in twentieths of a second, loud from 1 to 4, turn: which of several, for no two strokes are the same"""
    pick = random.Random(f"{kind} {pitch} {long} {loud} {turn}")
    if kind in DRUMS:
        return DRUMS[kind](pick)
    if kind in PLUCKED:
        return plucked(kind, pitch, long / 20, pick)
    if kind in BELLS:
        return struck(kind, pitch, long / 20, pick)
    return blown(kind, pitch, long / 20, pick, 0.25 + 0.2 * loud, 0.6 if kind in ("fiddle", "ney") and turn == 0 else 0.0)
