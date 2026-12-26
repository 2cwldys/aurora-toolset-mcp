"""The door to whatever speaks. A Speaker gets lines and gives sounds, and nothing else here knows which program that is, so a better one is one more entry in SPEAKERS.
Natural voices come from Kokoro, once the user wants them (tools/extra_voices.py). Until then the voices speak that Windows or Linux has itself: plain ones, but free of any download. Nothing leaves this
computer"""
import array
import html
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Callable, NamedTuple

import allowed
import fetching
import outside
import progress
import settings
import turns
import wavebox

SETTING, UPDATES, NET = "natural voices", "voice updates", "speaker"
NATURAL = fetching.Fetched("voices", NET, UPDATES)
RATE = 22050      # samples a second, as most sounds of the game
LONGEST = 60.0    # seconds of one line
LOUD = 0.16       # how loud a line is in the usual way, see wavebox.fitted
AT_ONCE = 40      # lines for one start of the program

WINDOWS = r"""$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$lines = Get-Content -Raw -Encoding UTF8 -LiteralPath $env:AURORA_LINES | ConvertFrom-Json
$form = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(22050, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
$speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer
$there = @($speaker.GetInstalledVoices() | Where-Object { $_.Enabled } | ForEach-Object { $_.VoiceInfo } | Sort-Object { -not $_.Culture.Name.StartsWith('en') })
foreach ($line in $lines) {
  $fit = @($there | Where-Object { [string]$_.Gender -eq $line.sex })
  if (-not $fit) { $fit = $there }
  $voice = $fit[($line.number - 1) % $fit.Count]
  $speaker.SetOutputToWaveFile($line.file, $form)
  $speaker.SpeakSsml('<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="' + $voice.Culture.Name + '"><voice name="' + $voice.Name + '">' + $line.said + '</voice></speak>')
}
$speaker.Dispose()"""

LISTENS = r"""$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
foreach ($file in Get-ChildItem -LiteralPath $env:AURORA_LINES -Filter *.wav | Sort-Object Name) {
  $ear = New-Object System.Speech.Recognition.SpeechRecognitionEngine((New-Object System.Globalization.CultureInfo 'en-US'))
  $ear.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar))
  $ear.SetInputToWaveFile($file.FullName)
  $all = ''
  while ($true) { try { $part = $ear.Recognize() } catch { break }; if (-not $part) { break }; $all += ' ' + $part.Text }
  $ear.Dispose()
  [Console]::WriteLine($all)
}"""


class Line(NamedTuple):
    text: str
    voice: object  # casting.Voice
    way: object    # saying.Way


class Speaker(NamedTuple):
    name: str
    about: str  # what the user should know about how it sounds
    there: Callable  # () -> whether it can speak on this computer
    speak: Callable  # ([Line]) -> [wavebox.Sound], in the same order. It leaves the size of the body, the roughness and the loudness to made()
    hear: Callable | None = None  # ([.wav]) -> [what it understands], if it can listen, too
    license: str = ""  # of the program and of its voices
    size: int = 0      # bytes that have to be fetched for it. Then there() is only true once they lie here, and the user is asked first, with this number: nothing here fetches anything by itself


def tuned(line):
    """(so many times as high, so many times as fast) a program has to speak: what a larger body changes afterwards is taken out before"""
    return line.voice.high * line.way.high * line.voice.large, line.voice.fast * line.way.fast * line.voice.large


def percent(times):
    return f"{round((times - 1) * 100):+d}%"


def by_windows(lines):
    with tempfile.TemporaryDirectory(prefix="aurora_speech_") as folder:
        wanted = []
        for n, line in enumerate(lines):
            high, fast = tuned(line)
            said = f'<prosody pitch="{percent(high)}" rate="{percent(fast)}">{html.escape(line.text, quote=False)}</prosody>'
            wanted.append({"file": str(Path(folder, f"{n}.wav")), "sex": "Male" if line.voice.sex == "man" else "Female", "number": line.voice.number, "said": said})
        (list_ := Path(folder, "lines.json")).write_text(json.dumps(wanted), "utf-8")
        done = powershell(WINDOWS, list_, "a voice speaks", 120 + 5 * len(lines), folder)
        return [heard(Path(folder, f"{n}.wav"), done.stderr) for n in range(len(lines))]


def powershell(script, about, who, timeout, folder):
    """Runs it without a window. about: the file or folder it reads, so no word of a user ever stands in the program itself"""
    script = script.replace("$env:AURORA_LINES", "'" + str(about).replace("'", "''") + "'")
    return turns.run([shutil.which("powershell") or "powershell", "-NoProfile", "-NonInteractive", "-Command", script], who, timeout, folder, turns.SMALL)


def windows_hears(sounds):
    """[.wav] -> [the words that the speech recognition of Windows finds in them], [] if it has none for English"""
    with tempfile.TemporaryDirectory(prefix="aurora_speech_") as folder:
        for n, data in enumerate(sounds):
            Path(folder, f"{n:03}.wav").write_bytes(data)
        done = powershell(LISTENS, folder, "listening to a voice", 60 + 10 * len(sounds), folder)
    found = done.stdout.splitlines()
    return found if not done.returncode and len(found) == len(sounds) else []


def by_espeak(lines):
    program, out = outside.which("espeak-ng", "espeak"), []
    with tempfile.TemporaryDirectory(prefix="aurora_speech_") as folder:
        for n, line in enumerate(lines):
            (high, fast), words, file = tuned(line), Path(folder, f"{n}.txt"), Path(folder, f"{n}.wav")
            words.write_text(line.text, "utf-8")
            voice = f"en+{'m' if line.voice.sex == 'man' else 'f'}{line.voice.number}"
            done = outside.run([program, "-v", voice, "-p", str(max(0, min(99, round(50 * high ** 2)))), "-s", str(max(80, min(400, round(165 * fast)))), "-w", outside.name_of(file), "-f", outside.name_of(words)], 60)
            out.append(heard(file, done.stderr))
    return out


def by_kokoro(lines):
    """Each person has a voice of their own, mixed from two. Who is deep by nature gets deep ones"""
    voices, wanted = NATURAL.it, []
    for line in lines:
        high, fast = tuned(line)
        voice = voices.mixed(line.voice.sex, line.voice.who, line.voice.born, line.way.name == "whispers")
        wanted.append({"text": line.text, "voice": voice, "high": high / voices.nature(voice, line.voice.born), "fast": fast})
    return [wavebox.read(data) for data in voices.speak(wanted)]


def natural():
    """Whether the natural voices speak: they are here and work, and the user hasn't turned them off"""
    return settings.of(SETTING) != "off" and NATURAL.it.installed() and not NATURAL.it.notes().get("fault")


# ---- natural voices, if the user wants them ----
given_up = []  # why they didn't come in this talk: then the plain one speaks


def offered(tool, given):
    """shelf.Offer.fits: what the card on the page says"""
    if tool != "give_voice" or not NATURAL.lacks():
        return ""
    return (f"The plain voice of this computer speaks here. There are more natural ones, another one for each person, in English. They speak on your own computer, too. For the first time they are fetched: "
            f"{NATURAL.costs()}. They look there once a week for newer programs.")


def wanted(tool, given):
    """shelf.Offer.then: they said yes on the page. If the card named what is fetched, that was allowed, too"""
    given_up.clear()
    if tool and NATURAL.lacks():
        allowed.go_online(NET, True)
    return "The user has turned natural voices on. Call give_voice again with the same words: they are fetched then, and speak everything from now on."


def lacking():
    """The user wants the natural voices, and they aren't here yet"""
    return settings.of(SETTING) == "on" and NATURAL.lacks() and not given_up


def fetched():
    """They are fetched beside the talk -> what to say about it"""
    said = NATURAL.meanwhile()
    if said and not NATURAL.download:
        given_up.append(said)
        return f"{said}\nUntil that works, the plain voice of this computer speaks: call this again with the same words."
    return said or "The natural voices are here now. Call this again with the same words, and the user hears them."


def heard(file, why):
    try:
        return wavebox.read(file.read_bytes())
    except (OSError, ValueError):
        raise RuntimeError(f"The voice of this computer said nothing: {' '.join(str(why).split())[-300:] or 'no file came'}") from None


SPEAKERS = [Speaker("Kokoro", "natural voices, made on this computer by the small model Kokoro", natural, by_kokoro, None,  # nobody listens: the ear of Windows only knows clear American English, and misses half of what a natural British voice says well
                    "Apache-2.0, with espeak-ng under GPL-3.0-or-later. All of it is fetched after the user's yes"),
            Speaker("Windows", "the plain voices of Windows", lambda: os.name == "nt" and not outside.here() and bool(shutil.which("powershell")), by_windows, windows_hears, "a part of Windows"),
            Speaker("espeak", "the plain voices of espeak-ng", lambda: outside.here() and bool(outside.which("espeak-ng", "espeak")), by_espeak, None, "GPL-3.0-or-later, a program of its own that the user installs")]  # the first that is there speaks, so a better one stands in front


MUTE = "Nothing on this computer can speak, so the conversations stay as they are, without sound. Go on with the rest."


def now():
    """The best speaker that this computer has, or None"""
    return next((one for one in SPEAKERS if one.there()), None)


def silence():
    """What to tell a user whose computer has no voice"""
    return MUTE + (" On Linux the program espeak-ng brings voices, if the user wants to install it." if os.name != "nt" or outside.here() else "")


def made(sound, line):
    """What a program said, with the body, the roughness and the loudness of this voice: one channel, as loud as all others, without silence at its ends"""
    large = line.voice.large
    sound = resampled(wavebox.Sound(max(1, round(sound.rate / large)), sound.samples), RATE)  # played slower it is deeper, as from a larger body
    if line.voice.rough:
        turn, much = 2 * math.pi * 68 / RATE, line.voice.rough * 0.55
        sound = wavebox.Sound(RATE, array.array("h", (int(value * (1 - much * (0.5 + 0.5 * math.sin(n * turn + 2.2 * math.sin(n * turn * 0.37))))) for n, value in enumerate(sound.samples))))
    return wavebox.fitted(sound, LONGEST, loud=min(0.4, LOUD * line.way.loud))


def resampled(sound, rate):
    """The same with so many samples a second, along straight lines between the old ones"""
    if sound.rate == rate:
        return sound
    values, by = sound.samples, sound.rate / rate
    last, out = len(values) - 1, array.array("h")
    for n in range(int(len(values) / by)):
        at = n * by
        low = int(at)
        a = values[low]
        out.append(int(a + (values[min(low + 1, last)] - a) * (at - low)))
    return wavebox.Sound(rate, out)


def spoken(lines, speaker=None):
    """[Line] -> [a .wav for the game]"""
    speaker, out = speaker or now(), []
    for begin in range(0, len(lines), AT_ONCE):
        progress.say("Lines are spoken", begin, len(lines))
        some = lines[begin:begin + AT_ONCE]
        out += [wavebox.written(made(sound, line)) for sound, line in zip(speaker.speak(some), some, strict=True)]
    if speaker.name == "Kokoro":
        NATURAL.keeps_up()
    return out


def speak(text, voice, way):
    """One line -> its .wav"""
    return spoken([Line(text, voice, way)])[0]


def unclear(said):
    """[(text, .wav)] -> [the texts of which less than half is understood]. Only for a line with some words: a "Halt!" alone is hard for any listener"""
    said = [(text, data) for text, data in said if len(words(text)) >= 6]
    if not said or not (listen := now().hear):
        return []
    try:
        heard = listen([data for _, data in said])
    except (OSError, RuntimeError, subprocess.SubprocessError):  # no ear is no fault of the voice
        return []
    return [text for (text, _), got in zip(said, heard) if sum(word in words(got) for word in words(text)) < 0.45 * len(words(text))]


def words(text):
    return re.findall(r"[^\W\d_]+", text.lower())
