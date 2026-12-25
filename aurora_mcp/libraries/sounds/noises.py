"""Sounds of things, made here: something is struck and rings on, sticks and slips, bubbles, burns or blows. Each seed gives a sound of its own"""
import math
import random

RATE = 22050
# What rings on when something is struck: (Hz, seconds until it is quiet, how loud)
RINGS = {"wood": ((165, 0.11, 1.0), (390, 0.08, 0.7), (820, 0.05, 0.4), (1580, 0.03, 0.25)), "metal": ((410, 0.6, 0.25), (1130, 0.8, 1.0), (1720, 0.6, 0.6), (2390, 0.5, 0.8), (3350, 0.4, 0.6), (4420, 0.3, 0.45), (6100, 0.2, 0.35)),
         "stone": ((230, 0.05, 1.0), (640, 0.04, 0.8), (1510, 0.03, 0.6), (3300, 0.02, 0.5)), "glass": ((1900, 0.35, 0.8), (3900, 0.28, 1.0), (6100, 0.2, 0.6), (8800, 0.12, 0.4)),
         "bell": ((196, 3.4, 0.5), (392, 3.0, 1.0), (470, 2.5, 0.6), (588, 2.1, 0.7), (784, 1.5, 0.5), (1176, 1.0, 0.4), (1960, 0.6, 0.3)),
         "gong": ((112, 2.6, 0.35), (208, 4.2, 1.0), (331, 3.4, 0.55), (497, 2.8, 0.6), (742, 2.2, 0.5), (1130, 1.7, 0.45), (1690, 1.2, 0.35), (2510, 0.8, 0.25)), "skin": ((62, 0.32, 1.0), (108, 0.2, 0.6), (171, 0.12, 0.35))}


def ring(material, pick, size=1.0, hard=0.5, long=1.0):
    """One stroke. size: larger is deeper and rings longer; hard: with how much of a click"""
    parts = [(hz * pick.uniform(0.97, 1.03) / size, decay * long * size ** 0.5 * pick.uniform(0.85, 1.15), much * pick.uniform(0.7, 1.2)) for hz, decay, much in RINGS[material]]
    many = int(RATE * min(5.0, 1.3 * max(decay for _, decay, _ in parts) + 0.03))
    out = [0.0] * many
    for hz, decay, much in parts:
        if hz > RATE * 0.45:
            continue
        r = math.exp(-5.0 / (decay * RATE))
        a, b = 2 * r * math.cos(2 * math.pi * hz / RATE), r * r
        y1, y2 = 0.0, -much * math.sin(2 * math.pi * hz / RATE)
        for n in range(many):
            y = a * y1 - b * y2
            out[n] += y
            y1, y2 = y, y1
    dull = 0.0
    for n in range(min(many, int(RATE * 0.012))):
        dull += (pick.uniform(-1, 1) - dull) * min(1.0, 0.25 + hard)
        out[n] += dull * hard * 2.2 * math.exp(-n / (RATE * 0.003))
    return out


def noise(seconds, low, high, pick, shape=lambda t: 1.0):
    """Air or water: noise between two heights (Hz, or a function of the time from 0 to 1), as loud as the shape says"""
    many, out, slow, soft, under = int(RATE * seconds), [], 0.0, 0.0, 0.0
    for n in range(many):
        t = n / many
        if n % 32 == 0:
            top, bottom, much = high(t) if callable(high) else high, low(t) if callable(low) else low, shape(t)
            up, down = 1 - math.exp(-2 * math.pi * top / RATE), 1 - math.exp(-2 * math.pi * bottom / RATE)
        slow += (pick.uniform(-1, 1) - slow) * up
        soft += (slow - soft) * up
        under += (soft - under) * down
        out.append((soft - under) * much)
    most = max(map(abs, out), default=0) or 1
    return [v / most for v in out]


def bubble(pick, hz, much=1.0):
    """A drop: a short tone that rises"""
    many, at, out = int(RATE * pick.uniform(0.03, 0.07) * (900 / hz) ** 0.4), 0.0, []
    for n in range(many):
        t = n / many
        at += 2 * math.pi * hz * (1 + 0.5 * t) / RATE
        out.append(math.sin(at) * math.exp(-5 * t) * min(1, n / 20) * much)
    return out


def tone(seconds, hz, pick, wobble=0.0, waves=((1, 1.0),), shape=lambda t: 1.0):
    """A steady or gliding tone. hz: a number, or a function of the time from 0 to 1; waves: (times as high, how loud)"""
    many, at, drift, out = int(RATE * seconds), 0.0, 0.0, []
    for n in range(many):
        t = n / many
        drift = drift * 0.999 + pick.gauss(0, 0.02)
        at += 2 * math.pi * (hz(t) if callable(hz) else hz) * (1 + wobble * drift) / RATE
        out.append(sum(much * math.sin(at * times) for times, much in waves) * shape(t))
    return out


def together(seconds, *what):
    """(when, how loud, samples) one over the other. What goes on longer than that is cut off softly"""
    out = [0.0] * int(RATE * seconds)
    for when, much, samples in what:
        start = int(when * RATE)
        for n, v in enumerate(samples[:max(0, len(out) - start)], start):
            out[n] += v * much
    for n in range(min(len(out), RATE // 50)):
        out[-1 - n] *= n / (RATE // 50)
    return out


def often(pick, seconds, each, thin=0.0):
    """So many moments a second, by chance. thin: how much rarer they become towards the end"""
    now = 0.0
    while (now := now + pick.expovariate(each)) < seconds:
        if pick.random() > thin * now / seconds:
            yield now


def fading(fast):
    return lambda t: math.exp(-fast * t)


def swelling(top=0.4):
    """Up to the middle and down again"""
    return lambda t: (t / top if t < top else (1 - t) / (1 - top)) ** 1.5


def waving(pick, least=0.45):
    """Louder and softer without end, as wind is. The end fits to the beginning"""
    waves = [(n, pick.uniform(0.4, 1) / n, pick.uniform(0, 6.28)) for n in (1, 2, 3, 5)]
    return lambda t: least + (1 - least) * (0.5 + 0.5 * sum(much * math.sin(2 * math.pi * n * t + at) for n, much, at in waves) / 2)


def slipping(pick, seconds, rates, material, size, dry=0.5):
    """It sticks and slips, again and again: wood that creaks, a hinge that squeaks. rates: how often a second at the beginning, in the middle and at the end"""
    now, events = 0.0, []
    while now < seconds:
        t = now / seconds
        rate = rates[0] + (rates[1] - rates[0]) * t * 2 if t < 0.5 else rates[1] + (rates[2] - rates[1]) * (t * 2 - 1)
        events.append((now, pick.uniform(0.5, 1) * math.sin(math.pi * min(1, t * 1.02)) ** 0.5, ring(material, pick, size * pick.uniform(0.96, 1.04), dry, 0.5)))
        now += pick.uniform(0.75, 1.3) / rate
    return together(seconds + 0.15, *events)


def knock(p):
    first = p.uniform(0.19, 0.25)
    return together(0.95, *((n * first, 1 - 0.1 * n, ring("wood", p, 1.0, 0.5)) for n in range(3)))


def thud(p):
    return together(0.5, (0, 1.0, ring("skin", p, 1.1, 0.4)), (0.004, 0.6, ring("wood", p, 1.7, 0.6)), (0, 0.35, noise(0.12, 60, 500, p, fading(6))))


def slam(p):
    return together(1.0, (0, 1.0, ring("wood", p, 2.0, 1.0)), (0, 0.9, ring("skin", p, 1.3, 0.3)), (0.003, 0.5, noise(0.3, 80, 1400, p, fading(7))), *((0.09 + 0.05 * n, 0.22 * 0.6 ** n, ring("wood", p, 0.8)) for n in range(4)))


def creak(p):
    return slipping(p, p.uniform(1.0, 1.5), (p.uniform(16, 26), p.uniform(48, 85), p.uniform(18, 30)), "wood", p.uniform(0.42, 0.6))


def squeak(p):
    high, long = p.uniform(820, 1250), p.uniform(0.6, 1.0)
    glide = p.uniform(0.12, 0.3)
    return together(long, (0, 1.0, tone(long, lambda t: high * (1 + glide * math.sin(math.pi * t) + 0.04 * math.sin(23 * t)), p, 0.05, ((1, 1.0), (2, 0.5), (3, 0.35), (5, 0.15)), swelling(0.3))),
                    (0, 0.12, noise(long, 1500, 6000, p, swelling(0.3))))


def clank(p):
    return together(1.3, (0, 1.0, ring("metal", p, p.uniform(0.9, 1.4), 1.0)), (p.uniform(0.05, 0.09), 0.4, ring("metal", p, p.uniform(0.6, 0.9), 0.8)))


def clink(p):
    return together(0.7, (0, 1.0, ring("glass", p, p.uniform(0.9, 1.2), 0.6)), (p.uniform(0.06, 0.12), 0.45, ring("glass", p, p.uniform(0.8, 1.0), 0.5)))


def click(p):
    return together(0.22, (0, 1.0, ring("stone", p, 0.7, 1.0)), (p.uniform(0.05, 0.08), 0.8, ring("metal", p, 0.55, 1.0, 0.12)))


def rattle(p):
    return together(1.2, *((when, p.uniform(0.15, 1) ** 1.5, ring("metal", p, p.uniform(0.3, 0.7), 1.0, 0.2)) for when in often(p, 0.95, 46, 0.5)), (0, 0.12, noise(0.95, 1500, 8000, p, fading(2))))


def coins(p):
    return together(0.8, *((when, p.uniform(0.2, 1), ring("metal", p, p.uniform(0.2, 0.32), 0.7, 0.4)) for when in [0, *often(p, 0.5, 34, 0.6)]), (0, 0.1, noise(0.5, 2500, 9500, p, fading(3))))


def smash(p):
    return together(1.4, (0, 1.0, noise(0.9, 700, 9000, p, lambda t: math.exp(-12 * t) + 0.12 * math.exp(-3 * t))), (0, 0.4, ring("skin", p, 0.6, 0.8)),
                    *((when ** 1.7, p.uniform(0.1, 0.7) * (1 - 0.6 * when), ring("glass", p, p.uniform(0.45, 1.5), 1.0, 0.6)) for when in [0, *often(p, 1.05, 75, 0.7)]))


def crumble(p):
    return together(1.9, (0, 0.7, noise(1.6, 30, 260, p, fading(3))), *((when, p.uniform(0.25, 1) * (1 - 0.4 * when), ring("stone", p, p.uniform(0.5, 2.2), 0.8)) for when in [0, *often(p, 1.7, 34, 0.75)]))


def splash(p):
    return together(1.1, (0, 1.0, noise(0.7, 350, lambda t: 6500 - 4000 * t, p, lambda t: min(1, t / 0.04) * math.exp(-5 * t))), *((0.12 + when, p.uniform(0.2, 0.6), bubble(p, p.uniform(420, 1500))) for when in often(p, 0.8, 26, 0.6)))


def drip(p):
    return together(0.5, (0, 1.0, bubble(p, p.uniform(850, 1500))), (0.05, 0.3, bubble(p, p.uniform(1300, 2200))))


def whoosh(p):
    top = p.uniform(0.35, 0.5)
    return noise(p.uniform(0.45, 0.7), lambda t: 200 + 900 * swelling(top)(t), lambda t: 700 + 3800 * swelling(top)(t), p, swelling(top))


def boom(p):
    return together(2.4, (0, 1.0, noise(2.2, 25, lambda t: 2600 * math.exp(-7 * t) + 130, p, lambda t: min(1, t / 0.004) * math.exp(-4 * t))), (0, 0.9, ring("skin", p, 1.8, 0.5, 2.2)),
                    *((when, 0.3 * p.random(), ring("stone", p, p.uniform(0.6, 1.6), 0.6)) for when in often(p, 1.6, 12, 0.7)))


def chime(p):
    base = p.uniform(1040, 1250)
    steps = [0, 2, 4, 7, 9, 12, 14, 16]
    return together(2.2, *((0.07 * n + p.uniform(0, 0.02), 1 - 0.07 * n, tone(1.6, base * 2 ** (step / 12), p, 0.002, ((1, 1.0), (2.76, 0.3)), lambda t: min(1, t / 0.01) * math.exp(-5 * t)))
                           for n, step in enumerate(sorted(p.sample(steps, 6)))))


def bell(p):
    return together(4.0, (0, 1.0, ring("bell", p, p.uniform(0.75, 1.1), 0.5)))


def gong(p):
    return together(5.0, (0, 1.0, ring("gong", p, p.uniform(0.9, 1.15), 0.2)), (0.02, 0.25, noise(1.8, 900, 5000, p, lambda t: t ** 0.5 * math.exp(-4 * t))))


def heartbeat(p):
    return together(1.0, (0, 1.0, ring("skin", p, 1.15, 0.08)), (0.3, 0.7, ring("skin", p, 0.98, 0.05)))


def crackle(p):
    long = 6.0
    return together(long, (0, 0.28, noise(long, 60, 420, p, waving(p, 0.6))), *((when, p.uniform(0.1, 1) ** 2, ring("stone", p, p.uniform(0.25, 0.8), 1.0)) for when in often(p, long - 0.1, 16)))


def wind(p):
    long, wave = 9.0, waving(p, 0.35)
    return noise(long, lambda t: 90 + 160 * wave(t), lambda t: 260 + 800 * wave(t), p, wave)


def rain(p):
    long = 6.0
    return together(long, (0, 0.75, noise(long, 700, 8200, p, waving(p, 0.85))), *((when, p.uniform(0.05, 0.3), bubble(p, p.uniform(1500, 4200))) for when in often(p, long - 0.1, 55)))


def stream(p):
    long = 7.0
    return together(long, (0, 0.14, noise(long, 700, 5200, p, waving(p, 0.7))), *((when, p.uniform(0.1, 0.8), bubble(p, p.uniform(380, 1700))) for when in often(p, long - 0.1, 70)))


def bubbling(p):
    long = 5.0
    return together(long, (0, 0.06, noise(long, 60, 500, p)), *((when, p.uniform(0.2, 1), bubble(p, p.uniform(170, 620))) for when in often(p, long - 0.2, 14)))


def hum(p):
    long, base = 6.0, round(p.uniform(70, 105) * 6) / 6  # whole waves in that time, so that it goes on without a crack
    wave = waving(p, 0.6)
    return together(long, *((0, much, tone(long, base * times + add / long, p, 0, ((1, 1.0), (2, 0.35)), wave)) for times, add, much in ((1, 0, 1.0), (1, 3, 0.8), (2, 1, 0.5), (3, 2, 0.4), (6, 5, 0.16), (8, 1, 0.1))), (0, 0.12, noise(long, 1400, 6000, p, waving(p, 0.3))))


def hammer(p):
    return together(1.5, (0, 1.0, ring("metal", p, 0.8, 1.0, 1.1)), (0.001, 0.5, ring("skin", p, 0.9, 0.4)), (0.16, 0.25, ring("metal", p, 0.8, 0.7)), (0.27, 0.12, ring("metal", p, 0.8, 0.6)))


# {name: (how it is made, other words for it, does it go on without end)}
KINDS = {"knock": (knock, "knocks knocking door wood", False), "thud": (thud, "falls dull heavy drops body", False), "slam": (slam, "door slams shut closes bangs", False),
         "creak": (creak, "creaks wood door old hinge ship chair", False), "squeak": (squeak, "squeaks rusty metal gate hinge wheel", False), "clank": (clank, "metal iron hits armor clang", False),
         "clink": (clink, "glass bottle cup toast", False), "click": (click, "lever switch lock button latch", False), "rattle": (rattle, "chain chains rattles keys", False),
         "coins": (coins, "gold money purse treasure jingle", False), "smash": (smash, "glass breaks shatters pottery window vase", False), "crumble": (crumble, "stone rock rubble falls wall breaks", False),
         "splash": (splash, "water falls into plunge", False), "drip": (drip, "water drop cave", False), "whoosh": (whoosh, "swing air flies passes sword", False), "boom": (boom, "explosion explodes blast thunder cannon", False),
         "chime": (chime, "magic magical spell sparkle fairy bells wonder", False), "bell": (bell, "church tower temple rings", False), "gong": (gong, "temple rings", False), "heartbeat": (heartbeat, "heart beats", True),
         "crackle": (crackle, "fire campfire fireplace burns torch", True), "wind": (wind, "blows storm howling air", True), "rain": (rain, "rains weather", True), "stream": (stream, "water river brook flows", True),
         "bubbling": (bubbling, "bubbles cauldron potion boils swamp mud", True), "hum": (hum, "hums magic portal crystal machine energy drone", True), "hammer": (hammer, "anvil smith forge blacksmith strikes", False)}


def made(name, seed, large=1.0):
    """-> samples from -1 to 1. large: a bigger thing is deeper"""
    out = KINDS[name][0](random.Random(f"{name} {seed}"))
    if not KINDS[name][2]:  # the walls around it answer
        dry = out
        out = [*dry, *[0.0] * int(RATE * 0.15)]
        for late, much in ((0.023, 0.2), (0.041, 0.13), (0.067, 0.09), (0.098, 0.05)):
            for n, v in enumerate(dry, int(late * RATE)):
                out[n] += v * much
    if abs(large - 1) > 0.05:  # played slower or faster
        by = max(0.5, min(1.8, large ** -0.35))
        out = [out[int(n * by)] + (out[min(len(out) - 1, int(n * by) + 1)] - out[int(n * by)]) * (n * by % 1) for n in range(int((len(out) - 1) / by))]
    most = max(map(abs, out)) or 1
    return [v / most * 0.85 for v in out]
