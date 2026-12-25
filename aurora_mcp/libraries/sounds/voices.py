"""The voices of beasts, made here. Finding and choosing sounds: soundbook.py"""
import array
import io
import math
import random
import wave

RATE = 22050
# pitch at the start and end in Hz, part of noise, rattle in Hz, seconds, the resonances of the throat
VOICES = {"growl": (75, 60, 0.35, 28, 0.9, (320, 800, 1900)), "roar": (120, 70, 0.5, 34, 1.5, (450, 1050, 2300)), "grunt": (110, 75, 0.3, 0, 0.35, (380, 950, 2100)),
          "screech": (720, 1150, 0.3, 45, 0.8, (1300, 2600, 4200)), "hiss": (300, 260, 0.97, 17, 1.0, (2800, 4600, 6800)), "moan": (140, 95, 0.2, 5, 1.7, (420, 900, 2200)),
          "squeal": (480, 330, 0.2, 12, 0.6, (900, 1900, 3300)), "rumble": (38, 30, 0.8, 11, 1.4, (110, 260, 620)), "chitter": (420, 380, 0.6, 21, 0.7, (1700, 3100, 5200))}


def made(voice, seed, large=1.0):
    """A sound of its own for each seed. large: a bigger throat is deeper"""
    first, last, noise, rattle, long, throat = VOICES[voice]
    pick = random.Random(seed)
    deep = large ** -0.5 * pick.uniform(0.88, 1.13)
    first, last, long, rattle = first * deep, last * deep, long * pick.uniform(0.85, 1.2) * large ** 0.25, rattle * pick.uniform(0.85, 1.15)
    many, phase, drift = int(RATE * long), 0.0, 0.0
    source = []
    for n in range(many):
        t = n / many
        drift = drift * 0.995 + pick.gauss(0, 0.004)
        phase = (phase + (first + (last - first) * t) * (1 + 0.12 * math.sin(math.pi * t) + drift) / RATE) % 1
        tone = 2 * phase - 1 + 0.5 * (4 * abs(phase - 0.5) - 1)
        shake = 1 - (0.75 * (0.5 + 0.5 * math.sin(2 * math.pi * rattle * n / RATE + 3 * drift)) if rattle else 0)
        source.append(((1 - noise) * tone + noise * pick.uniform(-1, 1)) * shake * min(1, t / 0.06) * (1 - t) ** 0.7)
    out = [0.12 * s for s in source]
    for middle, loud in zip(throat, (1.0, 0.7, 0.4)):
        middle = min(middle * deep ** 0.6, RATE * 0.45)
        r = math.exp(-math.pi * middle * 0.18 / RATE)
        a, b, y1, y2 = 2 * r * math.cos(2 * math.pi * middle / RATE), -r * r, 0.0, 0.0
        gain = loud * (1 - r)
        for n, s in enumerate(source):
            y = gain * s + a * y1 + b * y2
            y1, y2 = y, y1
            out[n] += y
    most = max(map(abs, out)) or 1
    return written([v / most * 0.85 for v in out], RATE)


def written(samples, rate):
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(rate)
        file.writeframes(array.array("h", (round(max(-1, min(1, v)) * 32767) for v in samples)).tobytes())
    return out.getvalue()


