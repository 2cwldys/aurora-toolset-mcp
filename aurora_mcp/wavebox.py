"""Sounds as numbers: reads what the game, the user or the internet has, says what can be said about it without ears, and writes what the game wants"""
import array
import ctypes
import io
import math
import struct
import sys
import uuid
import wave
from collections import namedtuple

import allowed
import outside

Sound = namedtuple("Sound", "rate samples")  # one channel of 16 bits: the game places only such in a room, everything else is heard everywhere
STEPS = [7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494,
         544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487,
         12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767]
QUIET, LOUD = 0.03, 0.2  # of the loudest moment: below it is silence; and how loud the loud parts of the game's own sounds are, of the most there is
MARK = b"BMU V1.0"  # the game writes it in front of an .mp3


class NoSound(ValueError):
    pass


# ---- reading ---------------------------------------------------------------------
def read(data):
    """A sound file of any kind -> Sound"""
    rate, its = lanes_of(data)
    return Sound(rate, together(its))


def channels(data):
    """How many channels a sound file has, from its head alone. 0: that doesn't say it"""
    data = data.removeprefix(MARK)
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        at = 12
        while at + 12 <= len(data):
            name, size = struct.unpack_from("<4sI", data, at)
            if name == b"fmt ":
                return struct.unpack_from("<H", data, at + 10)[0]
            at += 8 + size + size % 2
        return 0
    if data[:3] == b"ID3" and len(data) > 10:  # in front of an .mp3 may be who made it, and how long that is stands there in four times seven bits
        data = data[10 + sum((byte & 127) << bits for byte, bits in zip(data[6:10], (21, 14, 7, 0))):]
    return (1 if data[3] >> 6 == 3 else 2) if len(data) > 3 and data[0] == 255 and data[1] >> 5 == 7 else 0


def lanes_of(data):
    """A sound file of any kind -> (rate, the lanes of its channels), as music needs them"""
    data = data.removeprefix(MARK)
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        return by_windows(data)
    parts, at = {}, 12
    while at + 8 <= len(data):
        name, size = struct.unpack_from("<4sI", data, at)
        parts.setdefault(name, data[at + 8:at + 8 + size])
        at += 8 + size + size % 2
    if b"fmt " not in parts or b"data" not in parts or len(parts[b"fmt "]) < 16:
        raise NoSound("This .wav is damaged: it doesn't say how it is written")
    kind, channels, rate, _, block, bits = struct.unpack_from("<HHIIHH", parts[b"fmt "])
    if kind == 0xFFFE and len(parts[b"fmt "]) >= 26:
        kind, = struct.unpack_from("<H", parts[b"fmt "], 24)
    if not (channels and rate and block):
        raise NoSound("This .wav is damaged")
    body = parts[b"data"]
    if kind == 17 and bits == 4:
        lanes = ima(body, channels, block)
    elif kind in (1, 3) and bits in (8, 16, 24, 32, 64):
        lanes = plain(body, channels, bits, kind == 3)
    else:
        return by_windows(data)
    return rate, lanes


def plain(body, channels, bits, real):
    wide = bits // 8
    body = body[:len(body) // (wide * channels) * wide * channels]
    if real:
        whole = array.array("h", (int(max(-1.0, min(1.0, v)) * 32767) for v in array.array("f" if bits == 32 else "d", body)))
    elif bits == 8:
        whole = array.array("h", ((v - 128) << 8 for v in body))
    elif bits == 16:
        whole = array.array("h", body)
    else:  # the two upper bytes of each number
        upper = bytearray(len(body) // wide * 2)
        upper[::2], upper[1::2] = body[wide - 2::wide], body[wide - 1::wide]
        whole = array.array("h", bytes(upper))
    return [whole[n::channels] for n in range(channels)]


def ima(body, channels, block):
    """IMA ADPCM, in which most of the game's own sounds are written: 4 bits say how far it is to the next sample"""
    lanes = [array.array("h") for _ in range(channels)]
    for start in range(0, len(body) - 4 * channels + 1, block):
        piece = body[start:start + block]
        for lane, out in enumerate(lanes):
            now, step = struct.unpack_from("<hB", piece, 4 * lane)
            step = min(step, 88)
            out.append(now)
            for four in range(4 * (channels + lane), len(piece), 4 * channels):
                for byte in piece[four:four + 4]:
                    for code in (byte & 15, byte >> 4):
                        size = STEPS[step]
                        by = (size >> 3) + (size if code & 4 else 0) + (size >> 1 if code & 2 else 0) + (size >> 2 if code & 1 else 0)
                        now = max(-32768, now - by) if code & 8 else min(32767, now + by)
                        out.append(now)
                        step = max(0, min(88, step + ((code & 7) * 2 - 6 if code & 4 else -1)))
    return lanes


def together(lanes):
    if len(lanes) == 1:
        return lanes[0]
    return array.array("h", (sum(all_of) // len(lanes) for all_of in zip(*lanes)))


def by_windows(data):
    """What Windows itself can read: .mp3, .m4a, .flac, .wma, and .ogg if its extension for web media is there"""
    kind = "ogg" if data[:4] == b"OggS" else "flac" if data[:4] == b"fLaC" else "m4a" if data[4:8] == b"ftyp" else "mp3" if data[:3] == b"ID3" or data[:1] == b"\xff" else ""
    if not kind:
        raise NoSound("This is no sound file that I know: .wav, .mp3, .flac, .m4a or .ogg")
    allowed.TEMP.mkdir(parents=True, exist_ok=True)
    path = allowed.TEMP / f"{uuid.uuid4().hex}.{kind}"
    path.write_bytes(data)
    try:
        if outside.here():
            return by_ffmpeg(path, kind)
        return media(str(path))
    except OSError as err:
        raise NoSound(f"Windows can't read this .{kind} ({err.winerror or err}). Save it as .wav") from None
    finally:
        path.unlink(missing_ok=True)


def by_ffmpeg(path, kind):
    """On Linux: its ffmpeg reads everything, and what Wine has instead of Media Foundation often lacks"""
    ffmpeg, out = outside.which("ffmpeg"), path.with_suffix(".wav")
    if not ffmpeg:
        if sys.platform == "win32":
            return media(str(path))
        raise NoSound(f"An .{kind} needs ffmpeg on Linux. Ask the user to install it, or save the sound as .wav")
    try:
        done = outside.run([ffmpeg, "-v", "error", "-y", "-i", outside.name_of(path), "-vn", "-c:a", "pcm_s16le", "-t", "1200", outside.name_of(out)], 120)
        if done.returncode or not out.is_file():
            raise NoSound(f"ffmpeg can't read this .{kind}: {done.stderr.strip()[-200:]}")
        return lanes_of(out.read_bytes())
    finally:
        out.unlink(missing_ok=True)


def guid(text):
    return (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(text).bytes_le)


number, handle = ctypes.c_uint32, ctypes.c_void_p


class Foundation:
    """Media Foundation, which is part of Windows, as long as a with-block goes on. What is made in it is given back at its end"""
    AUDIO, PCM, MP3 = (f"{first}-0000-0010-8000-00aa00389b71" for first in ("73647561", "00000001", "00000055"))
    KIND = {"kind": "48eba18e-f8c9-4687-bf11-0a74c9f96a8f", "form": "f7e34c9a-42e8-4714-b74b-cb29d72c35e5"}  # what is said of a stream: what it is, how it is written
    SAID = {"bits": "f2deb57f-40fa-4764-aa33-ed4f2d1ff669", "channels": "37e48bf5-645e-4c5b-89de-ada9e29b696a", "rate": "5faeeae7-0290-4c31-9e8a-c534f68d9dba", "speed": "1aab75c8-cfef-451c-ab95-ac034b8e1731",
            "block": "322de230-9eeb-43bd-ab7a-ff412251541d"}

    def __enter__(self):
        self.held, self.ole, self.base, self.files = [], ctypes.OleDLL("ole32"), ctypes.OleDLL("mfplat"), ctypes.OleDLL("mfreadwrite")
        try:
            self.ole.CoInitializeEx(None, 0)
            self.mine = True
        except OSError:  # this thread has it already, in another way
            self.mine = False
        try:
            self.base.MFStartup(0x20070, 1)  # 1: without its network part
        except OSError:
            if self.mine:
                self.ole.CoUninitialize()
            raise
        return self

    def __exit__(self, *_):
        self.back(0)
        self.base.MFShutdown()
        if self.mine:
            self.ole.CoUninitialize()

    @staticmethod
    def ask(this, place, *given, types=()):
        """Calls the method at this place of an object's table"""
        table = ctypes.cast(this, ctypes.POINTER(ctypes.POINTER(handle)))[0]
        return ctypes.WINFUNCTYPE(ctypes.HRESULT, handle, *types)(table[place])(this, *given)

    def new(self, make, *given):
        out = handle()
        make(*given, ctypes.byref(out))
        self.held.append(out)
        return out

    def back(self, first):
        """Gives back what was made last, down to the first so many"""
        while len(self.held) > first:
            release(self.held.pop())

    def stream(self, form, **said):
        """How a stream is written, such as stream(PCM, bits=16)"""
        out = self.new(self.base.MFCreateMediaType)
        for name, value in ((self.KIND["kind"], self.AUDIO), (self.KIND["form"], form)):
            self.ask(out, 24, ctypes.byref(guid(name)), ctypes.byref(guid(value)), types=(handle, handle))
        for name, value in said.items():
            self.ask(out, 21, ctypes.byref(guid(self.SAID[name])), value, types=(handle, number))
        return out

    def said(self, stream, name):
        out = number()
        self.ask(stream, 7, ctypes.byref(guid(self.SAID[name])), ctypes.byref(out), types=(handle, handle))
        return out.value


def media(path):
    """What Windows reads there -> (rate, the lanes of its channels)"""
    first, every = 0xFFFFFFFD, 0xFFFFFFFE  # the first stream with sound, all streams
    with Foundation() as windows:
        ask, new, body = windows.ask, windows.new, bytearray()
        reader = new(windows.files.MFCreateSourceReaderFromURL, ctypes.c_wchar_p(path), None)
        ask(reader, 4, every, 0, types=(number, ctypes.c_int))
        ask(reader, 4, first, 1, types=(number, ctypes.c_int))
        ask(reader, 7, first, None, windows.stream(windows.PCM, bits=16), types=(number, handle, handle))
        got = new(lambda out: ask(reader, 6, first, out, types=(number, handle)))
        many, fast, kept = windows.said(got, "channels"), windows.said(got, "rate"), len(windows.held)
        while True:
            flags, sample = number(), handle()
            ask(reader, 9, first, 0, None, ctypes.byref(flags), None, ctypes.byref(sample), types=(number, number, handle, handle, handle, handle))
            if sample:
                windows.held.append(sample)
                whole, start, size = new(lambda out: ask(sample, 41, out, types=(handle,))), handle(), number()
                ask(whole, 3, ctypes.byref(start), None, ctypes.byref(size), types=(handle, handle, handle))
                body += ctypes.string_at(start, size.value)
                ask(whole, 4)
                windows.back(kept)
            if flags.value & 3 or len(body) > 200 * 2**20:  # an error, or the end
                break
    if not body:
        raise NoSound("There is no sound in it")
    return fast, plain(bytes(body), many, 16, False)


def release(this):
    if this:
        table = ctypes.cast(this, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
        ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(table[2])(this)


# ---- listening -------------------------------------------------------------------
def seconds(sound):
    return len(sound.samples) / sound.rate


def louder(sound, long=0.01):
    """How loud it is, for each hundredth of a second, from 0 to 1"""
    step = max(1, int(sound.rate * long))
    skip = max(1, sound.rate // 11025)  # so many samples are enough for that
    out = []
    for at in range(0, len(sound.samples) - step // 2, step):
        piece = sound.samples[at:at + step:skip]
        out.append(math.sqrt(sum(v * v for v in piece) / len(piece)) / 32768)
    return out or [0.0]


def takes(sound, rest=0.25, least=0.05):
    """[(begin, end) in seconds] of what lies between silences. One file often holds the same sound several times"""
    loud = louder(sound)
    edge, found, start, still = max(max(loud) * QUIET, 0.0004), [], None, 0
    for n, much in enumerate([*loud, *[0.0] * (int(rest * 100) + 1)]):
        if much > edge:
            start, still = n if start is None else start, 0
        elif start is not None:
            still += 1
            if still > rest * 100:
                found.append((start / 100, (n - still + 1) / 100))
                start = None
    most = max(loud)
    kept = [(a, b) for a, b in found if b - a >= least and max(loud[round(a * 100):round(b * 100)] or [0]) > most * 0.12]
    return [(max(0.0, a - 0.01), min(seconds(sound), b + 0.04)) for a, b in kept] or [(0.0, seconds(sound))]


def about(sound):
    """What a sound is like, in words"""
    loud = louder(sound)
    most = max(loud)
    if most < 0.0005:
        return "silence"
    many = takes(sound)
    first, last = many[0][0], many[-1][1]
    halves = [sum(loud[n:n + 50]) for n in range(round(first * 100), round(last * 100) - 49, 50)]  # half seconds
    even = len(halves) > 2 and min(halves) > 0.4 * max(halves)
    # a hit: suddenly much louder than just before
    hits, before = 0, 0.0
    for n, much in enumerate(loud):
        around = loud[max(0, n - 6):n]
        if much > most * 0.25 and much > 2.5 * (sum(around) / len(around) if around else 0) and n - before > 5:
            hits, before = hits + 1, n
    peak = loud.index(most) / 100
    out = [f"{seconds(sound):.1f} s"]
    if len(many) > 1:
        out.append(f"{len(many)} times with silence between")
    out.append("goes on evenly" if even else f"{hits} hits" if hits > 1 and len(many) == 1 else "starts suddenly" if peak - first < 0.12 else "swells")
    return ", ".join(filter(None, [*out, pitch(sound, peak)]))


def pitch(sound, at):
    """How high it is where it is loudest: a tone, a noise that is dark or bright, or "" for one between them"""
    skip = max(1, round(sound.rate / 11025))
    rate, start = sound.rate / skip, max(0, int((at - 0.03) * sound.rate))
    piece = sound.samples[start:start + int(0.09 * sound.rate):skip]
    if len(piece) < 200:
        return "a click"
    middle = sum(piece) / len(piece)
    piece = [v - middle for v in piece]
    half = len(piece) // 2
    power = sum(v * v for v in piece[:half]) or 1
    fits = [1.0, 1.0]  # how well it fits to itself, so many samples later
    for shift in range(2, half):
        there = piece[shift:shift + half]
        fits.append(sum(a * b for a, b in zip(piece, there)) / math.sqrt(power * (sum(v * v for v in there) or 1)))
    low = next((n for n, fit in enumerate(fits) if fit < 0.5), half)
    best = max(fits[low:], default=0)
    if best > 0.8:  # the first top that is nearly as high: later ones are the same wave again
        lag = next(n for n in range(low, half) if fits[n] > 0.9 * best and fits[n] >= max(fits[n - 1], *fits[n + 1:n + 2]))
        tone = rate / lag
        return f"a tone of {tone:.0f} Hz" + (", deep" if tone < 160 else ", high" if tone > 900 else "")
    around = sum(a < 0 <= b or b < 0 <= a for a, b in zip(piece, piece[1:])) / 2 / (len(piece) / rate)
    return "dark" if around < 450 else "bright" if around > 1800 else ""


def shape(sound, many=90):
    """So many heights from 0 to 1, to draw it"""
    step = max(1, len(sound.samples) // many)
    skip = max(1, step // 200)
    tops = [max(map(abs, sound.samples[n:n + step:skip]), default=0) for n in range(0, step * many, step)]
    most = max(tops) or 1
    return [round(v / most, 2) for v in tops]


# ---- writing ---------------------------------------------------------------------
def part(sound, begin, end):
    return Sound(sound.rate, sound.samples[max(0, int(begin * sound.rate)):int(end * sound.rate)])


def fitted(sound, most=20.0, loop=False, loud=LOUD):
    """As the game wants it: without silence at both ends, not longer than that, as loud as its own sounds (None: as loud as it is), and for a loop without a gap where it
    begins again"""
    many = takes(sound)
    sound = part(sound, many[0][0], many[-1][1])
    if sound.rate > 48000:
        sound = slower(sound, sound.rate // 2)
    cut = seconds(sound) > most
    values = sound.samples[:int(most * sound.rate)] if cut else sound.samples
    levels = sorted(louder(Sound(sound.rate, values)))
    level, top = levels[int(len(levels) * 0.9)] or 0.001, max(max(map(abs, values), default=1), 1) / 32768
    by = min(loud / level, 0.95 / top) if loud else 1.0
    if loop and len(values) > sound.rate * 0.4:
        over = min(len(values) // 4, sound.rate // 2)
        head, tail = values[:over], values[-over:]
        values = array.array("h", (int(t * math.cos(n / over * math.pi / 2) + h * math.sin(n / over * math.pi / 2)) if abs(t) + abs(h) < 46000 else int(t + (h - t) * n / over)
                                   for n, (h, t) in enumerate(zip(head, tail)))) + values[over:-over]
        soft = 0
    else:
        soft = min(len(values) // 4, int(sound.rate * (0.25 if cut else 0.01)))
    out = array.array("h", (max(-32768, min(32767, round(v * by))) for v in values))
    for n in range(soft):  # it doesn't end with a crack
        out[-1 - n] = int(out[-1 - n] * n / soft)
    return Sound(sound.rate, out)


def slower(sound, rate):
    """With fewer samples: the average of those that become one"""
    by = sound.rate / rate
    edges = [int(n * by) for n in range(int(len(sound.samples) / by) + 1)]
    return Sound(rate, array.array("h", (sum(sound.samples[a:b]) // max(1, b - a) for a, b in zip(edges, edges[1:]))))


def written(sound):
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(sound.rate)
        file.writeframes(sound.samples.tobytes())
    return out.getvalue()
