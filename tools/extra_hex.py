"""Hex writes down what somebody says, on this computer: https://github.com/anomalyco/hex (MIT). So people can speak where they would type. Of its command line only what its readme promises is used here:

    hex transcribe FILE     prints what is said in a recording, whether Hex runs or not
    hex status              what the running Hex says of itself
    hex model install       fetches its speech model, whether Hex runs or not, or says that it is there
    hex --version           which one it is: its files don't say it

It is no program for this project alone: its own setup puts it into Windows, where its key works in every box of every program, and its own uninstaller takes it away again. So only that setup is fetched, checked and
opened, or that uninstaller, and whoever sits there goes through it. Its speech model it fetches itself, right after that. Nothing here ever opens a microphone."""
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
GETS_MODEL = 7200  # seconds for its speech model: 731 MB take a while on a slow line
NOTHING_SAID = re.compile(r"\bno[ -]speech\b(?! model)", re.I)  # that is no fault, but Hex ends as if it was one
GOES_ON = 120  # seconds for its uninstaller after it seems to have ended: it goes on in a copy of itself, or it couldn't delete its own file
APPS = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
ENDINGS = (".com", ".exe") if os.name == "nt" else ("",)  # as Windows itself looks for a program: the small .com is the one for a command line
ALONE = 740  # what Windows says of a setup that wants to ask for the rights of an administrator first
SIGNS = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|[\x00-\x08\x0b-\x1f\x7f-\x9f]")
PAGE = "https://github.com/anomalyco/hex#downloads"


def apps():
    """[{name: value}] of what Windows can take away again, as its own list of apps has it"""
    out = []
    with contextlib.suppress(ImportError):
        import winreg
        for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            with contextlib.suppress(OSError), winreg.OpenKey(root, APPS) as all_of_them:
                for n in range(winreg.QueryInfoKey(all_of_them)[0]):
                    with contextlib.suppress(OSError), winreg.OpenKey(all_of_them, winreg.EnumKey(all_of_them, n)) as one:
                        out.append({name: str(value) for name, value, _ in (winreg.EnumValue(one, k) for k in range(winreg.QueryInfoKey(one)[1]))})
    return out


def weight(files):
    size = 0
    for file in files:
        with contextlib.suppress(OSError):
            size += file.stat().st_size if file.is_file() else 0
    return size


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
        return self.pinned["programs"].get(platform.machine().lower(), self.pinned["programs"]["amd64"])

    def pieces(self, size=""):
        one = self.its()
        return [Piece(f"https://github.com/{self.pinned['repository']}/releases/download/{self.pinned['version']}/", one["file"], one["size"], one["checksum"], "download")]

    def unfit(self):
        if self.installed():
            return ""
        if outside.here() or os.name != "nt":
            return f"On Linux you install Hex yourself, as its own page says: {PAGE}. As soon as there is a program 'hex', it is used here by itself."
        return "" if platform.machine().lower() in self.pinned["programs"] else "There is no Hex for this computer: it needs Windows with 64 bits."

    def version(self):
        """The one that is here, as its own file says, or it does, or \"\" if neither says anything"""
        if not (program := self.program()):
            return self.pinned["version"]
        if found := version_of(Path(program[0]).with_suffix(".exe")) or version_of(program[0]):
            return found
        with contextlib.suppress(OSError, subprocess.TimeoutExpired, Problem):
            if said := re.search(r"\bhex v?(\d+(?:\.\d+)+)", plain(self.called("--version", timeout=20).stdout), re.I):
                return f"v{said[1]}"
        return ""

    def model(self):
        return large(self.pinned["model"]["size"])

    def told(self, size=""):
        return (f"{self.pinned['about']}, is fetched once: {self.costs()}. Its own setup opens then and puts it into Windows. After that Hex fetches its speech model, for English {self.model()}. "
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
        if done.returncode and NOTHING_SAID.search(done.stderr or done.stdout or ""):
            return ""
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
        self.brings_model(tells or engine.bar)

    def brings_model(self, tells):
        """Hex fetches its speech model by a command of its own, so nobody has to open it first. What is there already it only looks at"""
        whole, there, until = self.pinned["model"]["size"], Path(os.environ.get("LOCALAPPDATA", ""), "hex", "models"), time.monotonic() + GETS_MODEL
        with tempfile.TemporaryFile() as said:
            getting = subprocess.Popen([*self.program(), "model", "install"], stdin=subprocess.DEVNULL, stdout=said, stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            while getting.poll() is None and time.monotonic() < until:
                tells("The speech model of Hex", min(weight(there.rglob("*")), whole), whole)
                time.sleep(1)
            if ended := getting.poll():
                said.seek(0)
                raise Problem(f"Hex is here, but its speech model isn't yet: {plain(said.read().decode('utf-8', 'replace'))[-300:] or f'it ended with {ended}'}. Open Hex once, and it fetches it itself")
            if ended is None:
                getting.kill()
                raise Problem("Hex is here, but its speech model isn't yet: that took longer than two hours, so it was stopped. Open Hex once, and it fetches it itself")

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

    # ---- taking it away ----
    def uninstaller(self):
        """[the program that takes Hex away again, its words], or []. Another program can be called Hex, too: it has to lie where the one lies that is used here"""
        program = Path((self.program() or [""])[0])
        for one in apps() if self.installed() and not outside.here() else ():
            if not re.fullmatch(r"Hex(?: v?[\d.]+)?", one.get("DisplayName", "")) or not (line := one.get("UninstallString", "").strip()):
                continue
            command = [line] if Path(line).is_file() else [quoted or word for quoted, word in re.findall(r'"([^"]+)"|(\S+)', line)]
            if Path(one.get("InstallLocation", "").strip('" ') or Path(command[0]).parent.parent) in program.parents:
                return command
        return []

    def by_windows(self):
        return ("Hex was installed on this computer in another way, so it goes the way it came: on Windows with Settings > Apps > Installed apps > Hex > Uninstall, on Linux with what has brought it. "
                "Without it you type as before. In the pages the microphone goes away with the setting \"voice input\": off")

    def gathered(self):
        """[the folders and files with what Hex has gathered]: its speech models and its logs, its settings and its history. Its uninstaller leaves all of that behind, as its page docs/windows.md says"""
        if outside.here():
            return []
        near, far = (Path(os.environ[name], "hex") if os.environ.get(name) else None for name in ("LOCALAPPDATA", "APPDATA"))
        return [one for one in (near, *(far / name for name in ("settings.json", "history.json") if far)) if one and one.exists() and not one.is_symlink() and not one.is_junction()]

    def gathers(self):
        """How large that is, in words, "" if there is nothing"""
        size = sum(weight(one.rglob("*") if one.is_dir() else [one]) for one in self.gathered())
        return large(size) if size else ""

    def forgets(self):
        """Deletes it. Only when Hex itself is gone, or it would miss it"""
        if self.installed():
            raise Problem("Hex is still here, so what it has gathered stays, too")
        for one in self.gathered():
            try:
                shutil.rmtree(one) if one.is_dir() else one.unlink()
            except OSError as err:
                raise Problem(f"Hex is gone, but not all that it has gathered could be deleted: {err.strerror or err}. What is left lies in {one}") from err

    def takes_away(self, tells=None, all_of_it=False):
        """Opens its own uninstaller, and waits until Hex is gone. Whoever sits there goes through it: nobody clicks for them. all_of_it: what it has gathered goes, too"""
        if not self.installed():
            raise Problem("Hex isn't here")
        if not (command := self.uninstaller()):
            raise Problem(self.by_windows())
        begun, until, over = opened(command[0], self.held_back, *command[1:]), time.monotonic() + SETS_UP, 0
        while self.installed():
            (tells or engine.bar)("The uninstaller of Hex", 0, 0, "is open: go through it")
            if begun and begun.poll() is not None:
                over = over or time.monotonic() + GOES_ON
            if time.monotonic() > (over or until):
                raise Problem("Hex is still here: its uninstaller was closed, or nobody has gone through it yet. Nothing was changed")
            time.sleep(1)
        shutil.rmtree(self.home, ignore_errors=True)
        if all_of_it:
            self.forgets()

    def goodbye(self):
        return "Open the uninstaller of Hex? Without Hex its key writes in no program any more" if self.installed() else ""

    def remove(self):
        """--remove -> bytes freed"""
        there = lambda: weight(Path(os.environ["APPDATA"], "hex").rglob("*")) if os.environ.get("APPDATA") else 0
        before = there()
        self.takes_away()
        return max(0, before - there())

    def rest(self):
        """Its uninstaller has left it, and so does this"""
        return (f"What Hex has gathered is still there, {size}: its speech model, its settings and its history. If you don't want that any more, delete {' and '.join(map(str, self.gathered()))}."
                if (size := self.gathers()) else "")


def waited_for(done, seconds=8):
    """A setup may end a moment before all of it is in its place"""
    until = time.monotonic() + seconds
    while not (there := done()) and time.monotonic() < until:
        time.sleep(0.5)
    return there


def opened(setup, held_back, *words):
    """Opens a setup or an uninstaller -> its process, or None if Windows asks for more rights first and starts it itself"""
    try:
        return subprocess.Popen([str(setup), *words], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
