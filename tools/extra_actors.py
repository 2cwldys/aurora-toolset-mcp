"""Lively voices for conversations: our own copy of Qwen3-TTS VoiceDesign, a model that makes a voice from its description, with an accent, a temper and a mood (extras.py fetches it).

It runs on a graphics card of NVIDIA, without a window, only while it speaks, and talks to nobody. Nobody real is copied: it takes no sample of anybody, only words. Whoever has spoken once keeps that voice:
the first line lies with the person as sound codes, and each new one goes on from there (actors.py). A computer without such a card takes the small voices of extra_voices.py instead."""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import extras
import engine
import turns
from extra_pictures import on_the_card
from extras import NotThere, Piece, Problem

NEEDS = 6  # GB of the graphics card's own memory. It takes 4.4 of them, and each line that is spoken at the same time a little more
TRIAL = {"how": "A hearty dwarf with a thick Glaswegian Scottish accent, deep bass voice, growling, loud and full of life", "said": "Halt, ye wee scunner! Naebody passes this gate after dark.", "seed": 3, "codes": ""}


class Actors(extras.Extra):
    name, title, about = "actors", "The voice actors", "Lively voices for conversations, with accents and moods. Each person keeps theirs. English, and a graphics card of NVIDIA"
    renews = False  # its packages only work in the versions that were tried together
    instead = "voices"
    leaves = r"torch/(?:include|test|share)/|torch/lib/[^/]+\.lib$|.*/tests?/"  # for those who write programs with it: long names, and never read here
    grows = 2

    def pieces(self, size=""):
        model = self.pinned["model"]
        site, out = f"https://huggingface.co/{model['repository']}/resolve/{model['revision']}/", []
        for one in model["files"]:
            folder, _, file = one["file"].rpartition("/")
            out.append(Piece(site + folder + "/" * bool(folder), file, one["size"], one["checksum"], f"model/{folder}".rstrip("/")))
        return [*(Piece(one["site"], one["file"], one["size"], one["checksum"], "program") for one in self.pinned["program"]), *out]

    def unfit(self):
        if os.environ.get("AURORA_GPU_GB"):  # through Wine no program reaches the graphics card
            return "These voices run on Windows only so far."
        fits = [memory for name, memory in engine.cards() if "NVIDIA" in name and memory >= NEEDS - 0.5]
        return "" if fits else f"The lively voices need a graphics card of NVIDIA with at least {NEEDS} GB of memory of its own."

    def busy(self):
        return f"{game} is running, and these voices need the graphics card. Try again when it is closed." if (game := turns.game()) else ""

    def speak(self, voices, lines, folder="program", timeout=None):
        """voices: {id: {"how", "said", "seed", "codes"}}, see actors.py. lines: [{"text", "voice": id, "how"}] -> ([the bytes of a .wav] in the same order, the voices, each with its codes now)"""
        if not self.installed() or not (self.home / folder).is_dir():
            raise NotThere(f"The voice actors aren't here yet. It would be {self.told()}.")
        if why := self.busy():
            raise Problem(why)
        with tempfile.TemporaryDirectory(prefix="aurora_actors_", ignore_cleanup_errors=True) as own:
            wanted = [one | {"file": str(Path(own, f"{n}.wav"))} for n, one in enumerate(lines)]
            (asked := Path(own, "asked.json")).write_text(json.dumps({"voices": voices, "lines": wanted}), "utf-8")
            try:
                done = on_the_card(self, self.title, f"{'One line is' if len(lines) == 1 else f'{len(lines)} lines are'} spoken", f"up to {-(-len(lines) // 4) * 4} lines", "the voice actors speak",
                                   lambda: self.started([sys.executable, "-X", "utf8", "-W", "ignore", "-I", extras.HERE / "actors.py", asked, self.home / "model"], "the voice actors speak",
                                                        timeout=timeout or 300 + 20 * (len(lines) + len(voices)), folder=self.home / folder, kind=turns.CARD))
            except subprocess.TimeoutExpired:
                raise Problem("The voice actors took too long. The graphics card may be too busy") from None
            files = [Path(one["file"]) for one in wanted]
            if done.returncode or not all(file.is_file() for file in files):
                raise Problem(f"The voice actors said nothing: {' | '.join((done.stderr or done.stdout).strip().splitlines()[-3:])[:400]}")
            new = Path(own, "voices.json")
            return [file.read_bytes() for file in files], json.loads(new.read_text("utf-8")) if new.is_file() else voices

    def works(self, folder):
        began = time.monotonic()
        (said,), voices = self.speak({"one": TRIAL}, [{"text": "Well met, friend. The road to the old mill is not safe after dark.", "voice": "one", "how": TRIAL["how"]}], folder)
        if len(said) < 2 * 24000 * 2 or not voices["one"]["codes"]:  # two seconds for thirteen words
            raise Problem("it said hardly anything")
        return time.monotonic() - began

    def used(self, words):
        """"A dwarf with a Scottish accent: Welcome!", or only what is said"""
        how, colon, said = words.partition(": ")
        file = self.home / "tried" / f"{time.strftime('%Y%m%d-%H%M%S')}.wav"
        file.parent.mkdir(parents=True, exist_ok=True)
        how = how if colon else TRIAL["how"]
        file.write_bytes(self.speak({"one": TRIAL | {"how": how, "said": TRIAL["said"] if not colon else "Well met, traveler. Come closer, and tell me what brings you here at this hour."}}, [{"text": said if colon else words, "voice": "one", "how": how}])[0][0])
        return str(file)


here = Actors()
