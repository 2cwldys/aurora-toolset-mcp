"""Music as the game wants it: an .mp3 with a steady 128 kbit a second behind the mark "BMU V1.0", with the name .bmu, and a row of ambientmusic.2da that says how it is called. Engine."""
import array
import ctypes
import io
import uuid
import wave

import allowed
import outside
import wavebox
from wavebox import MARK, NoSound, handle, number

RATE, KBIT, MOST = 44100, 128, 256  # of the game's own music: samples and kbit a second, and the most that one of its pieces has
KBITS = (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320)
LONGEST = 15 * 60  # seconds: such a file has 14 MB, and NWSync takes 15


def frames_of(data):
    """The music in an .mp3 without what is written before and behind it -> (its frames, rate, kbit a second or 0 if they change), or None if it is no .mp3 as games have it"""
    if data[:3] == b"ID3" and len(data) > 10:
        size = 0
        for one in data[6:10]:
            size = size << 7 | one & 127
        data = data[10 + size + (10 if data[5] & 16 else 0):]
    data = data[:-128] if data[-128:-125] == b"TAG" else data
    at, seen, begin, rate = 0, [], None, 0
    while at + 4 <= len(data):
        head = int.from_bytes(data[at:at + 4], "big")
        kbit, its = KBITS[(head >> 12 & 15) % 15], (44100, 48000, 32000, 0)[head >> 10 & 3]
        if head >> 17 != 0x7FFD or not kbit or not its or rate and its != rate:  # version 1, layer 3
            if begin is not None:
                break
            at += 1
            if at > 8192:
                return None
            continue
        rate, begin = its, at if begin is None else begin
        seen.append(kbit)
        at += 144000 * kbit // its + (head >> 9 & 1)
    if len(seen) < 3:
        return None
    steady = seen[1:] if seen[0] != seen[1] else seen  # the first one may only hold what the program wrote about itself
    return data[begin:at], rate, steady[0] if len(set(steady)) == 1 else 0


def bmu(data):
    """The file of the game, from a sound file of any kind. An .mp3 that it takes stays as it is, everything else is written anew -> (its bytes, seconds, what was done)"""
    known = frames_of(data.removeprefix(MARK))
    if known and known[1] == RATE and 0 < known[2] <= MOST:
        return MARK + known[0], len(known[0]) * 8 / known[2] / 1000, "kept as it is"
    rate, lanes = wavebox.lanes_of(data)
    return MARK + mp3(rate, lanes), len(lanes[0]) / rate, f"written anew with {KBIT} kbit a second"


def mp3(rate, lanes):
    """The same as an .mp3 with two channels. lanes: one or two, each an array of 16 bits"""
    lanes = [at_rate(lane, rate) for lane in (lanes[:2] if len(lanes) > 1 else lanes[:1] * 2)]
    many = min(map(len, lanes))
    if many < RATE // 2:
        raise NoSound("That is shorter than half a second, and no music")
    if many > LONGEST * RATE:
        raise NoSound(f"That is {many / RATE / 60:.0f} minutes long. More than {LONGEST // 60} minutes is too much for one piece: cut it")
    both = array.array("h", bytes(4 * many))
    both[::2], both[1::2] = lanes[0][:many], lanes[1][:many]
    allowed.TEMP.mkdir(parents=True, exist_ok=True)
    path = allowed.TEMP / f"{uuid.uuid4().hex}.mp3"
    try:
        writer = by_ffmpeg if outside.here() or not (made := by_windows(path, both)) else None
        if writer:
            writer(path, both)
        done = frames_of(path.read_bytes()) if path.is_file() else None
        if not done:
            raise NoSound("No .mp3 came out")
        return done[0]
    except OSError as err:
        raise NoSound(f"This computer can't write an .mp3 ({getattr(err, 'winerror', None) or err}). Give one with {KBIT} kbit a second and 44100 Hz") from None
    finally:
        path.unlink(missing_ok=True)


def at_rate(lane, rate):
    """With 44100 values a second: a curve through the four that lie around each of them"""
    if rate == RATE:
        return lane
    if rate * 2 == RATE:  # twice as many: each second one stays
        near = array.array("h", [lane[0], *lane, lane[-1], lane[-1]])
        out = array.array("h", bytes(4 * len(lane)))
        out[::2] = array.array("h", lane)
        out[1::2] = array.array("h", (max(-32768, min(32767, (9 * (b + c) - a - d) >> 4)) for a, b, c, d in zip(near, near[1:], near[2:], near[3:])))
        return out
    if rate > RATE * 1.5:
        lane, rate = wavebox.slower(wavebox.Sound(rate, lane), rate // round(rate / RATE)).samples, rate // round(rate / RATE)
    by, last = rate / RATE, len(lane) - 1
    return array.array("h", (int(lane[i] + (lane[min(i + 1, last)] - lane[i]) * (at - i)) for n in range(int(len(lane) / by)) for at in (n * by,) for i in (int(at),)))


def by_windows(path, both):
    """With the writer that Windows has -> whether it has one"""
    try:
        with wavebox.Foundation() as windows:
            ask, new, form = windows.ask, windows.new, windows.MP3
            kinds = new(lambda out: ctypes.OleDLL("mf").MFTranscodeGetAudioOutputAvailableTypes(ctypes.byref(wavebox.guid(form)), 0x3F, None, out))
            many, wanted = number(), None
            ask(kinds, 3, ctypes.byref(many), types=(handle,))
            for n in range(many.value):
                one = new(lambda out, n=n: ask(kinds, 4, n, out, types=(number, handle)))
                stream = new(lambda out, one=one: ask(one, 0, ctypes.byref(wavebox.guid("44ae0fa8-ea31-4109-8d2e-4cae4997c555")), out, types=(handle, handle)))
                if (windows.said(stream, "rate"), windows.said(stream, "channels"), windows.said(stream, "speed")) == (RATE, 2, KBIT * 125):
                    wanted = stream
                    break
            if wanted is None:
                return False
            writer, place = new(windows.files.MFCreateSinkWriterFromURL, ctypes.c_wchar_p(str(path)), None, None), number()
            ask(writer, 3, wanted, ctypes.byref(place), types=(handle, handle))
            ask(writer, 4, place, windows.stream(windows.PCM, bits=16, channels=2, rate=RATE, block=4, speed=4 * RATE), None, types=(number, handle, handle))
            ask(writer, 5)
            body, kept = both.tobytes(), len(windows.held)
            for at in range(0, len(body), 4 * RATE):  # a second at a time
                piece = body[at:at + 4 * RATE]
                whole, start = new(windows.base.MFCreateMemoryBuffer, len(piece)), handle()
                ask(whole, 3, ctypes.byref(start), None, None, types=(handle, handle, handle))
                ctypes.memmove(start, piece, len(piece))
                ask(whole, 4)
                ask(whole, 6, len(piece), types=(number,))
                sample = new(windows.base.MFCreateSample)
                ask(sample, 42, whole, types=(handle,))
                ask(sample, 36, at * 10**7 // (4 * RATE), types=(ctypes.c_int64,))
                ask(sample, 38, len(piece) * 10**7 // (4 * RATE), types=(ctypes.c_int64,))
                ask(writer, 6, place, sample, types=(number, handle))
                windows.back(kept)
            ask(writer, 11)
        return True
    except OSError:  # a Windows without its media part, as servers have it
        if not outside.which("ffmpeg"):
            raise
        return False


def by_ffmpeg(path, both):
    """On Linux, and where Windows lacks its writer: ffmpeg or lame"""
    raw = path.with_suffix(".wav")
    with io.BytesIO() as out:
        with wave.open(out, "wb") as file:
            file.setnchannels(2)
            file.setsampwidth(2)
            file.setframerate(RATE)
            file.writeframes(both.tobytes())
        raw.write_bytes(out.getvalue())
    try:
        if ffmpeg := outside.which("ffmpeg"):
            call = [ffmpeg, "-v", "error", "-y", "-i", outside.name_of(raw), "-c:a", "libmp3lame", "-b:a", f"{KBIT}k", "-write_xing", "0", "-id3v2_version", "0", outside.name_of(path)]
        elif lame := outside.which("lame"):
            call = [lame, "--quiet", "--cbr", "-b", str(KBIT), "-t", outside.name_of(raw), outside.name_of(path)]
        else:
            raise NoSound("Music needs ffmpeg or lame here, which write an .mp3. Ask the user to install one of them, or to give an .mp3 with 128 kbit a second and 44100 Hz")
        done = outside.run(call, 300)
        if done.returncode or not path.is_file():
            raise NoSound(f"{call[0]} can't write an .mp3: {done.stderr.strip()[-200:]}")
    finally:
        raw.unlink(missing_ok=True)
