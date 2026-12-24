"""The sounds of a monster: a sound set (.ssf) from files, from another creature, or from voices that are made here"""
import array
import io
import math
import random
import struct
import wave
from pathlib import Path

RATE = 22050
KINDS = {"battlecry": (1, 2, 3), "taunt": (8,), "attack": (11, 12, 13), "hurt": (14, 15, 16), "near death": (17,), "death": (18,), "select": (33,), "hello": (34,)}
SHORT = {"battlecry": "bat", "taunt": "tnt", "attack": "atk", "hurt": "hit", "near death": "ndt", "death": "ded", "select": "slc", "hello": "hel"}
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


def from_file(path):
    """A .wav as the game wants it (one channel, 16 bits), or an .mp3, which it takes with its own mark in front"""
    path = Path(path).expanduser()
    data = path.read_bytes()
    if data[:8] == b"BMU V1.0":
        return data
    if data[:3] == b"ID3" or path.suffix.lower() == ".mp3" and data[:1] == b"\xff":
        return b"BMU V1.0" + data
    try:
        with wave.open(io.BytesIO(data)) as file:
            channels, width, rate, frames = file.getnchannels(), file.getsampwidth(), file.getframerate(), file.readframes(file.getnframes())
    except (wave.Error, EOFError) as error:
        raise ValueError(f"{path.name} is no .wav with plain samples and no .mp3 ({error}). Save it as WAV, 16 bit PCM.") from None
    if width == 1:
        values = [(v - 128) / 128 for v in frames]
    elif width in (2, 4):
        values = [v / (1 << 8 * width - 1) for v in array.array("h" if width == 2 else "i", frames)]
    else:
        values = [int.from_bytes(frames[n:n + 3], "little", signed=True) / (1 << 23) for n in range(0, len(frames) - 2, 3)]
    if len(values) / channels / rate > 20:
        raise ValueError(f"{path.name} is {len(values) / channels / rate:.0f} s long. The sound of a monster has 0.3 to 3 s.")
    return written([sum(values[n:n + channels]) / channels for n in range(0, len(values), channels)] if channels > 1 else values, rate)


def read_set(data):
    """{number of the entry: (file, text number)}"""
    many, table = struct.unpack_from("<2I", data, 8)
    out = {}
    for n in range(many):
        at, = struct.unpack_from("<I", data, table + 4 * n)
        out[n] = data[at:at + 16].split(b"\0")[0].decode("latin1").lower(), struct.unpack_from("<I", data, at + 16)[0]
    return out


def write_set(entries, many=49):
    many = max(many, *entries, 0) if entries else many
    start = 40 + 4 * many
    out = struct.pack("<8s2I24x", b"SSF V1.0", many, 40) + b"".join(struct.pack("<I", start + 20 * n) for n in range(many))
    for n in range(many):
        name, text = entries.get(n, ("", 0xFFFFFFFF))
        out += name.encode("latin1").ljust(16, b"\0") + struct.pack("<I", text)
    return out


def sound_set(code, wanted, donor=None, large=1.0):
    """wanted {"attack": ["C:/a.wav", "growl"], "death": "roar"}; donor: the entries of another set for all others -> ({file: bytes}, [what was made])"""
    entries, files, said = dict(donor or {}), {}, []
    for kind, given in wanted.items():
        if kind not in KINDS:
            raise ValueError(f"No sound {kind!r}. There are: {', '.join(KINDS)}; and like: another creature for all others")
        given = [given] if isinstance(given, str) else list(given)
        if not given or len(given) > len(KINDS[kind]):
            raise ValueError(f"{kind} takes 1 to {len(KINDS[kind])} sounds")
        names = []
        for n, sound in enumerate(given, 1):
            name = f"{code}_{SHORT[kind]}{n}"
            if sound.lower() in VOICES:
                files[f"{name}.wav"] = made(sound.lower(), name, large)
            elif Path(sound).expanduser().is_file():
                files[f"{name}.wav"] = from_file(sound)
            else:
                raise ValueError(f"{kind}: {sound!r} is no file and no voice. Voices: {', '.join(VOICES)}")
            names.append(name)
        for n, entry in enumerate(KINDS[kind]):
            entries[entry] = names[n % len(names)], 0xFFFFFFFF
        said.append(f"{kind}: {', '.join(Path(s).name for s in given)}")
    files[f"{code}.ssf"] = write_set(entries)
    return files, said
