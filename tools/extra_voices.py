"""Natural voices for conversations: our own copy of Kokoro, a small model that speaks English, with all it needs (extras.py fetches it).

It runs on the processor, without a window, only while it speaks, and talks to nobody. It has 27 voices, and each person gets a mixture of two of them: so everybody in a module can have another one, and
none of them is somebody real. kokoro.py does the speaking, in a process of its own."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import extras
import turns
from extras import NotThere, Piece, Problem

RATE = 24000
TRIAL = "Well met, traveler. The road to the old mill is not safe after dark, so stay for a bowl of soup."
# How high each speaks, in Hz: the middle of six lines. British ones first, for they fit an old tale: the larger part of everybody is one of these
MEN = {"bm_george": 144, "bm_daniel": 130, "bm_fable": 128, "bm_lewis": 94}
WOMEN = {"bf_emma": 185, "bf_lily": 197, "bf_isabella": 212, "bf_alice": 222}
BESIDE = {"man": {"am_eric": 160, "am_fenrir": 141, "am_liam": 124, "am_puck": 121, "am_michael": 120, "am_adam": 119, "am_echo": 112, "am_onyx": 89},
          "woman": {"af_bella": 202, "af_heart": 198, "af_sarah": 195, "af_aoede": 185, "af_river": 185, "af_nova": 164, "af_kore": 159, "af_alloy": 149}}
USUAL = {"man": 125, "woman": 200}
WHISPERS = {"af_nicole": 152}  # she does it by nature
DEEP, HIGH = 0.95, 1.06  # who is born with such a voice gets one from that half of them


def half(names, born):
    """Those that fit somebody whose voice is so high by nature: [name]"""
    names = sorted(names, key=names.get)
    return names[:len(names) // 2] if born < DEEP else names[len(names) // 2:] if born > HIGH else names


def mixed(sex, who, born=1.0, whispers=False):
    """{voice: how much of it} of somebody. sex: "man", or anything else for the voice of a woman or a child. who: whatever tells one person from another: the same person has the same voice each time. born:
    how high it is by nature, 1 is usual: a giant gets a deep one, a goblin a high one"""
    kind, dice = "man" if sex == "man" else "woman", hashlib.sha256(str(who).encode()).digest()
    mains = MEN if kind == "man" else WOMEN
    main = (some := half(mains, born))[dice[0] % len(some)]
    others = [name for name in half(BESIDE[kind] | mains, born) if name != main]
    part = 0.55 + dice[1] / 255 * 0.2
    out = {main: round(part, 3), others[dice[2] % len(others)]: round(1 - part, 3)}
    return {name: round(part * 0.4, 3) for name, part in out.items()} | {"af_nicole": 0.6} if whispers and kind == "woman" else out


def nature(voice, born=1.0):
    """How much deeper or higher than usual this mixture is already, for somebody who was born so: then it needs that much less of being played slower or faster. 1 for everybody else"""
    kind = "man" if any(name in MEN for name in voice) else "woman"
    its = sum(part * (MEN | WOMEN | BESIDE["man"] | BESIDE["woman"] | WHISPERS)[name] for name, part in voice.items()) / sum(voice.values()) / USUAL[kind]
    return min(1.0, its) if born < DEEP else max(1.0, its) if born > HIGH else 1.0


class Narrator(extras.Extra):
    name, title, about = "voices", "The speaker", "Natural voices for conversations, another one for each person. English only"
    mixed, nature = staticmethod(mixed), staticmethod(nature)

    def pieces(self, size=""):
        model = self.pinned["model"]
        site = f"https://huggingface.co/{model['repository']}/resolve/{model['revision']}/"
        each = [(one, *f"models/{one['file']}".rsplit("/", 1)) for one in model["files"]]
        return [*(Piece(one["site"], one["file"], one["size"], one["checksum"], "program") for one in self.pinned["program"]),
                *(Piece(site + folder.removeprefix("models").strip("/") + "/" * (folder != "models"), file, one["size"], one["checksum"], folder) for one, folder, file in each)]

    def newest(self):
        """Its packages as PyPI has them now. The voices themselves stay: with another model everybody in a module would sound otherwise"""
        out, versions = [], []
        for one in self.pinned["program"]:
            kind = re.sub(r"(?<=-)\d[\w.]*?(?=-(?:cp|py)\d)", "@", one["file"], count=1)  # onnxruntime-@-cp313-cp313-win_amd64.whl
            said = extras.asked(f"https://pypi.org/pypi/{one['package']}/json")
            for file in said["urls"]:
                if re.fullmatch(re.escape(kind).replace("@", r"\d[\w.]*?"), file["filename"]):
                    site, name = file["url"].rsplit("/", 1)
                    out.append(Piece(site + "/", name, file["size"], file["digests"]["sha256"], "program"))
                    versions.append(f"{one['package']} {said['info']['version']}")
                    break
        return (", ".join(versions[:3]), out) if len(out) == len(self.pinned["program"]) else None

    @staticmethod
    def place():
        """A big place in the line for heavy work if one is free: it speaks five times as fast there. Beside a game only a small one"""
        return turns.BIG if not turns.game() and len(turns.others(turns.BIG)) < turns.limits(turns.BIG).at_once else turns.SMALL

    def speak(self, lines, folder="program", timeout=None):
        """[{"text", "voice": see mixed, "high", "fast": so many times the usual}] -> [the bytes of a .wav], in the same order"""
        if not self.installed() or not (self.home / folder).is_dir():
            raise NotThere(f"The speaker isn't here yet. It would be {self.told()}.")
        with tempfile.TemporaryDirectory(prefix="aurora_voices_", ignore_cleanup_errors=True) as own:
            wanted = [{"text": one["text"], "voice": one["voice"], "speed": round(max(0.5, min(2.0, one.get("fast", 1) / one.get("high", 1))), 3), "rate": round(RATE * one.get("high", 1)), "file": str(Path(own, f"{n}.wav"))}
                      for n, one in enumerate(lines)]  # it can speak faster and not higher. So who shall be higher speaks slower, and is played faster
            (words := Path(own, "lines.json")).write_text(json.dumps(wanted), "utf-8")
            try:
                done = self.started([sys.executable, "-X", "utf8", "-I", extras.HERE / "kokoro.py", words, self.home / "models"], "a voice speaks", timeout=timeout or 180 + 15 * len(lines),
                                    folder=self.home / folder, kind=self.place())
            except subprocess.TimeoutExpired:
                raise Problem("The speaker took too long. This computer may be too busy") from None
            out = [Path(one["file"]) for one in wanted]
            if done.returncode or not all(file.is_file() for file in out):
                raise Problem(f"The speaker said nothing: {' | '.join((done.stderr or done.stdout).strip().splitlines()[-3:])[:400]}")
            return [file.read_bytes() for file in out]

    def works(self, folder):
        began = time.monotonic()
        said, = self.speak([{"text": TRIAL, "voice": mixed("man", 1)}], folder)
        if len(said) < 2 * RATE * 2:  # two seconds for nineteen words
            raise Problem("it said hardly anything")
        return time.monotonic() - began

    def used(self, words):
        file = self.home / "tried" / f"{time.strftime('%Y%m%d-%H%M%S')}.wav"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(self.speak([{"text": words, "voice": mixed("man", words)}])[0])
        return str(file)


here = Narrator()
