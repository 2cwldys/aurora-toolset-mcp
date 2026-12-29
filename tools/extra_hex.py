"""Hex writes down what somebody says, on this computer: https://github.com/anomalyco/hex (MIT). So people can speak where they would type. Of its command line only what its readme promises is used here:

    hex transcribe FILE     prints what is said in a recording, whether Hex runs or not
    hex status              what the running Hex says of itself

It is no program for this project alone: its own setup puts it into Windows, where its key works in every box of every program, and Windows takes it away again. So only that setup is fetched, checked and
opened, and whoever sits there goes through it. Its speech model it fetches itself at its first start. Nothing here ever opens a microphone."""
import contextlib
import ctypes
import json
import os
import platform
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import wave
from pathlib import Path

import extras
import engine
import outside
import turns
from engine import large
from extras import NotThere, Piece, Problem

PATIENCE = 120  # seconds for one recording. A page sends at most two minutes
SETS_UP = 1800  # seconds for somebody to go through its setup
ENDINGS = (".com", ".exe") if os.name == "nt" else ("",)  # as Windows itself looks for a program: the small .com is the one for a command line
ALONE = 740  # what Windows says of a setup that wants to ask for the rights of an administrator first
SIGNS = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|[\x00-\x08\x0b-\x1f\x7f-\x9f]")
PAGE = "https://github.com/anomalyco/hex#downloads"


def plain(text):
    """What it printed, as one line: it goes into a box, and nothing in it may steer a terminal"""
    return " ".join(SIGNS.sub(" ", text or "").split())


def paths():
    """The folders in which a program is looked for. One that was only just installed isn't in the PATH of those that run already, so what Windows gives to new ones is asked, too"""
    out = [os.environ.get("PATH", "")]
    with contextlib.suppress(ImportError):
        import winreg
        for root, key in ((winreg.HKEY_CURRENT_USER, "Environment"), (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
            with contextlib.suppress(OSError), winreg.OpenKey(root, key) as there:
                out.append(os.path.expandvars(str(winreg.QueryValueEx(there, "Path")[0])))
    return [one for one in dict.fromkeys(part.strip(' "') for part in os.pathsep.join(out).split(os.pathsep)) if os.path.isabs(one)]  # never the folder one happens to be in


def processor():
    """amd64, arm64. Python asks Windows itself for it, and doesn't expect that the answer can be empty"""
    with contextlib.suppress(KeyError):
        return platform.machine().lower()
    return os.environ.get("PROCESSOR_ARCHITECTURE", "amd64").lower()


class Hex(extras.Extra):
    name, title, about, renews = "hex", "Hex", "Writes down what you say, so you can speak where you would type. Its own setup puts it into Windows", False
    downloads = ""  # told() is a whole sentence here

    # ---- whether it is here ----
    def program(self):
        """[what starts its command line, ...], or None. AURORA_HEX names another one, in JSON, and [] none: for tests"""
        if (given := os.environ.get("AURORA_HEX")) is not None:
            return json.loads(given or "[]") or None
        if outside.here():
            return [there] if (there := outside.which("hex")) else None
        found = next((file for folder in paths() for ending in ENDINGS if (file := Path(folder, f"hex{ending}")).is_file()), None)
        return [str(found)] if found else None

    def installed(self):
        return bool(self.program())

    def missing(self, size=""):
        return [] if self.installed() else self.pieces()

    def its(self):
        """The row of the setup for this kind of processor"""
        return self.pinned["programs"].get(processor(), self.pinned["programs"]["amd64"])

    def pieces(self, size=""):
        one = self.its()
        return [Piece(f"https://github.com/{self.pinned['repository']}/releases/download/{self.pinned['version']}/", one["file"], one["size"], one["checksum"], "download")]

    def unfit(self):
        if self.installed():
            return ""
        if outside.here() or os.name != "nt":
            return f"On Linux you install Hex yourself, as its own page says: {PAGE}. As soon as there is a program 'hex', it is used here by itself."
        return "" if processor() in self.pinned["programs"] else "There is no Hex for this computer: it needs Windows with 64 bits."

    def version(self):
        """The one that is here, as its own file says, or \"\" if that says nothing"""
        program = self.program()
        return version_of(Path(program[0]).with_suffix(".exe")) or version_of(program[0]) if program else self.pinned["version"]

    def told(self, size=""):
        model = self.pinned["model"]
        return (f"{self.pinned['about']}, is fetched once: {self.costs()}. Its own setup opens then and puts it into Windows. At its first start Hex fetches its speech model itself, for English {large(model['size'])}. "
                "What you say never leaves this computer")

    # ---- using it ----
    def called(self, *words, timeout=PATIENCE):
        """One command -> what subprocess.run gives"""
        if not (program := self.program()):
            raise NotThere(f"Hex isn't here yet. {self.told()}.")
        command = [*program, *map(str, words)]
        if outside.here() and not os.environ.get("AURORA_HEX"):
            return turns.run_there(command, "What you say", timeout, None, kind=turns.VOICE)
        return self.started(command, "What you say", timeout=timeout, kind=turns.VOICE)

    def says(self):
        """What the running Hex says of itself, in its own words, or \"\" if it doesn't run. Nobody here takes them apart: its readme doesn't say how they look"""
        done = self.called("status", timeout=20)
        return "" if done.returncode else plain(done.stdout)

    def write_down(self, recording, timeout=PATIENCE):
        """What is said in it, in one line, \"\" if nothing is"""
        there = outside.name_of(recording) if outside.here() and not os.environ.get("AURORA_HEX") else recording
        try:
            done = self.called("transcribe", there, timeout=timeout)
        except subprocess.TimeoutExpired:
            raise Problem(f"Hex took longer than {timeout} seconds, so it was stopped, and nothing was written down. Say it in shorter pieces, or look at which speech model is chosen in Hex") from None
        except OSError as err:  # it was there a moment ago, or something of Linux is missing
            raise Problem(f"Hex could not be started: {err.strerror or err}. Nothing was written down. Was it taken away just now?") from None
        if done.returncode:
            raise Problem(f"Hex wrote nothing down: {plain(done.stderr or done.stdout)[-300:] or f'it ended with {done.returncode}'}. If you have never opened Hex, open it once: it fetches its speech model then")
        return plain(done.stdout)

    def works(self, folder=""):
        """It gets half a second of silence. What it makes of that doesn't matter"""
        began = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="hex_", ignore_cleanup_errors=True) as own:
            with wave.open(str(silence := Path(own) / "silence.wav"), "wb") as out:
                out.setparams((1, 2, 16000, 0, "NONE", ""))
                out.writeframes(bytes(16000))
            self.write_down(silence)
        return time.monotonic() - began

    def used(self, words):
        """For --try: a recording is written down. Without one it says how it is"""
        if words.strip():
            if not Path(words).is_file():
                raise Problem(f"There is no recording {words}. Give the whole path of one, such as D:\\\\hello.wav. Nothing here listens to your microphone by itself")
            return self.write_down(words) or "Hex heard no words in it."
        took = self.works()
        return f"Hex works: it needed {took:.1f} seconds for a short recording. " + (f"It says of itself: {said}" if (said := self.says()) else "It gives no answer about itself just now. Its key only works while it is open; the microphone in the pages works without.")

    # ---- getting it ----
    def install(self, size="", tells=None):
        if why := self.unfit():
            raise Problem(why)
        if not self.installed():
            self.brought(self.pieces()[0], tells or engine.bar, self.installed)

    def brought(self, one, tells, done):
        """Fetches its setup, checks it and opens it. done() -> whether it has put there what was wanted"""
        engine.room(one.size * 8 / engine.GB, self.home.parent)
        try:
            self.set_up(engine.download(one.name, one.size, one.checksum, one.site, self.home, tells), tells, done)
        finally:
            shutil.rmtree(self.home / "download", ignore_errors=True)  # it has done its work, or begins anew: it is small
            with contextlib.suppress(OSError):
                self.home.rmdir()

    def set_up(self, setup, tells, done):
        """Whoever sits there goes through its setup: nobody clicks for them"""
        begun, until = opened(setup, self.held_back), time.monotonic() + SETS_UP
        while (runs := begun and begun.poll() is None) or not done():
            tells("The setup of Hex", 0, 0, "is open: go through it")
            if begun and not runs and not waited_for(done):
                raise Problem("The setup of Hex was closed, and Hex isn't there. Nothing else was changed. Start this again when you want it")
            if time.monotonic() > until:
                raise Problem("The setup of Hex is still open. Go through it, and then this works by itself")
            time.sleep(1)

    def newest(self):
        return extras.newest_release(self.pinned["repository"], self.its()["newer"])

    def is_due(self):
        """Never by itself: a setup that opens in the middle of something is in everybody's way"""
        return False

    def renew(self, say=print, tells=None):
        """--newer: its own setup puts the newer one over the old one, so there are never two"""
        if not self.installed():
            return "Hex isn't here yet."
        if outside.here():
            return f"On Linux your package manager brings a newer Hex, or its own page: {PAGE}."
        before = self.version()
        try:
            found = self.newest()
        except (urllib.error.URLError, OSError, ValueError, KeyError) as err:
            return f"Nobody could say whether there is a newer Hex ({getattr(err, 'reason', err)}). The one that is here goes on working."
        if not found or before and number(found[0]) <= number(before):
            return f"Hex is up to date: {before or 'the makers name no newer one'}."
        version, [one] = found
        say(f"There is a newer Hex: {version}, {large(one.size)}{f', and here is {before}' if before else ''}. Its own setup opens.")
        try:
            self.brought(one, tells or engine.bar, lambda: not before or number(self.version()) >= number(version))
        except (Problem, OSError) as err:
            return f"Hex stays as it is: {err}."
        return f"Hex is now {self.version() or version}."

    def remove(self):
        shutil.rmtree(self.home, ignore_errors=True)
        raise Problem(f"Its own setup has put Hex into Windows, so Windows takes it away again: Settings > Apps > Installed apps > Hex > Uninstall.\n  Without it you type as before. In the pages the microphone goes away with the setting "
                      "\"voice input\": off." if self.installed() else "Hex isn't here.")


def waited_for(done, seconds=8):
    """A setup may end a moment before all of it is in its place"""
    until = time.monotonic() + seconds
    while not (there := done()) and time.monotonic() < until:
        time.sleep(0.5)
    return there


def opened(setup, held_back):
    """Opens a setup -> its process, or None if Windows asks for more rights first and starts it itself"""
    try:
        return subprocess.Popen([str(setup)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as err:
        if getattr(err, "winerror", None) != ALONE:
            raise held_back(setup, err) from None
        os.startfile(str(setup))
        return None


def number(version):
    return tuple(map(int, re.findall(r"\d+", version)[:3]))


def version_of(file):
    """What Windows shows as the version of a program, "v3.9.1", or \"\" """
    if os.name != "nt" or not Path(file).is_file():
        return ""
    api, name, size = ctypes.WinDLL("version"), str(file), ctypes.c_uint()
    if not (many := api.GetFileVersionInfoSizeW(name, None)):
        return ""
    data, found = ctypes.create_string_buffer(many), ctypes.c_void_p()
    if not api.GetFileVersionInfoW(name, 0, many, data) or not api.VerQueryValueW(data, "\\", ctypes.byref(found), ctypes.byref(size)) or size.value < 16:
        return ""
    high, low = (ctypes.c_uint32 * 4).from_address(found.value)[2:4]
    return f"v{high >> 16}.{high & 0xffff}.{low >> 16}" if high or low else ""


here = Hex()
