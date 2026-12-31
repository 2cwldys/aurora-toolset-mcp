"""Programs and models of other people that this project can use besides, if you want them. None of them is needed. Each is fetched once, after a yes, and stays in a folder of its own beside this file:

    pictures    paints pictures from words, before something is modeled
    actors      speaks the lines of a conversation, with accents and moods. It needs a graphics card of NVIDIA
    voices      the same without one: smaller and calmer
    instruments a band of real, recorded instruments, for music from words
    moonglow    another toolset for the same modules: it checks what was built, without a window
    nim         builds nasher and the programs of neverwinter.nim, for modules in git and for the files of the game
    node        Node.js, which runs the window of our own toolset. Only for a computer that has none
    hex         writes down what you say, so you can speak where you would type. Its own setup puts it into Windows

    extras.py                          which of them are here, how large the others are, and what they are good for
    extras.py NAME [--install] [--yes] says what it needs and how large that is, asks once, then downloads
    extras.py NAME --newer             looks for a newer program, tries it beside the old one, and takes it only if it works as well. Without NAME: all that are here
    extras.py NAME --try WORDS         uses it once, to see whether it works
    extras.py NAME --remove [--yes]    asks once, then deletes all of it

install_pictures.cmd, install_voices.cmd, install_instruments.cmd, install_moonglow.cmd, install_nim.cmd, install_node.cmd and install_hex.cmd are the same with one name less to type, and .sh for Linux.
What is fetched stands in extra_NAME.json: each file with its address, its size and its checksum, so nobody can put something else into its place. Nothing but Hex is installed into the system, and nothing you
say or build is sent anywhere. The program is kept up to date by itself. A model only changes with an update of this project, for another one paints or speaks otherwise."""
import argparse
import contextlib
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
sys.path += [folder for folder in (str(HERE), str(HERE.parent / "aurora_mcp"), str(HERE.parent / "local_agent")) if folder not in sys.path]  # behind all others: the server opens this, too
import engine  # noqa: E402  it downloads, checks, and shows how far that is
import turns  # noqa: E402
from engine import GB, Problem, large  # noqa: E402

WEEK = 7 * 24 * 3600
HELD_BACK = 5, 225, 1260  # what Windows says when something on the computer doesn't let a program start


class NotThere(Problem):
    """It isn't on this computer yet"""


class Piece(NamedTuple):
    """One file that is fetched"""
    site: str
    name: str
    size: int      # bytes
    checksum: str  # SHA-256
    into: str      # a folder of the extra. An archive is unpacked there, anything else lies there as it is

    @property
    def packed(self):
        return self.name.endswith((".zip", ".whl", ".7z"))


def asked(url):
    """What a public list of versions says. It is told nothing"""
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "aurora-toolset-mcp", "Accept": "application/json"}), timeout=30) as answer:
        return json.load(answer)


def newest_release(repository, kind):
    """The newest release of a project on GitHub, if it has a file of this kind -> (version, [Piece]), or None"""
    found = asked(f"https://api.github.com/repos/{repository}/releases/latest")
    for one in found.get("assets", ()):
        if re.fullmatch(kind, one["name"]) and str(one.get("digest", "")).startswith("sha256:"):
            return found["tag_name"], [Piece(f"https://github.com/{repository}/releases/download/{found['tag_name']}/", one["name"], one["size"], one["digest"].removeprefix("sha256:"), "program")]
    return None


def unpacked(archives, folder, leaves=""):
    """All of them into one folder. It takes the place of the old one only when everything is there. leaves: a pattern of files that nobody needs"""
    fresh = folder.with_name(folder.name + ".partial")
    shutil.rmtree(fresh, ignore_errors=True)
    for archive in archives:
        if Path(archive).suffix == ".7z":
            opened_by_windows(archive, fresh)
            continue
        with zipfile.ZipFile(archive) as packed:
            packed.extractall(fresh, [name for name in packed.namelist() if not leaves or not re.match(leaves, name)])
            for one in packed.infolist() if os.name != "nt" else ():
                if one.external_attr >> 16 & 0o100:  # a program: Python unpacks it, and forgets that it is one
                    (fresh / one.filename).chmod(0o755)
    shutil.rmtree(folder, ignore_errors=True)
    fresh.rename(folder)


def opened_by_windows(archive, folder):
    """A .7z, for which Python has nothing: Windows has a program of its own that opens it"""
    folder.mkdir(parents=True, exist_ok=True)
    tar = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "tar.exe"
    done = turns.run([str(tar), "-xf", str(archive), "-C", str(folder)], f"unpacking {Path(archive).name}", kind=turns.SMALL) if tar.is_file() else None
    if done is None or done.returncode:
        raise Problem(f"{Path(archive).name} can't be unpacked here: {(done.stderr.strip()[:300] if done else '') or 'this Windows has no tar.exe. It came with an update of Windows 10 in 2018'}")


class Extra:
    """One of them. extra_NAME.py says what it is made of, whether it is of use on this computer, how it is tried, and what it can do"""
    name, title, about = "", "", ""
    instead = ""   # another extra, for a computer that this one doesn't suit
    leaves = ""    # what of its archives stays packed, as a pattern
    grows = 4      # so many times as large is an archive once it is unpacked, for a moment beside itself
    renews = True  # it looks for a newer one of itself. False: that comes with an update of this project
    downloads = "This downloads "  # and then what told() says

    def __init__(self):
        self.pinned = json.loads((HERE / f"extra_{self.name}.json").read_text("utf-8"))
        self.home = Path(os.environ.get(f"AURORA_{self.name.upper()}_HOME") or HERE / self.name)  # several copies of the project can share one

    # ---- what each of them says itself ----
    def pieces(self, size=""):
        """[Piece], all that it needs here"""
        raise NotImplementedError

    def chosen(self):
        """If there is a large and a small one: which of them is here, or else suits this computer"""
        return ""

    def unfit(self):
        """Why it is of no use on this computer, or \"\""""
        return ""

    def busy(self):
        """Why it isn't used now, or \"\""""
        return ""

    def suits(self):
        """A sentence about this computer, for whoever is asked"""
        return ""

    def terms(self):
        """Its licence, if that wants to be read before somebody takes it, or \"\""""
        return ""

    def works(self, folder):
        """Uses the program in this folder of its home once -> how long that took, in seconds. A Problem says what is wrong with it"""
        raise NotImplementedError

    def newest(self):
        """(version, [Piece]) of the newest program, or None"""
        return None

    def used(self, words):
        """For --try -> what it made of these words, as text"""
        raise NotImplementedError

    # ---- the same for all ----
    def there(self, one):
        if one.packed:  # its folder only gets its name when all of it is unpacked
            return (self.home / one.into).is_dir()
        file = self.home / one.into / one.name
        return file.is_file() and file.stat().st_size == one.size

    def missing(self, size=""):
        return [one for one in self.pieces(size or self.chosen()) if not self.there(one)]

    def installed(self):
        return not self.unfit() and not self.missing()

    def to_download(self, size=""):
        """Bytes that are still missing"""
        return sum(one.size for one in self.missing(size))

    def hosts(self, size=""):
        return " and ".join(dict.fromkeys(one.site.split("/")[2] for one in self.missing(size) or self.pieces(size or self.chosen())))

    def costs(self, size=""):
        """"7.2 GB from github.com and huggingface.co\""""
        return f"{large(self.to_download(size))} from {self.hosts(size)}"

    def told(self, size=""):
        """What it would download, for a person"""
        return f"{self.pinned['about']}, {self.costs(size).replace(' from ', ' in all from ', 1)}, into {self.home}{self.suits()}"

    def started(self, command, who, **more):
        """turns.run for a program that was fetched. Whoever hears that it may not start also hears where to look"""
        try:
            return turns.run([*map(str, command)], who, **more)
        except OSError as err:
            raise self.held_back(command[0], err) from None

    def held_back(self, program, err):
        """What to tell about a program that didn't start -> the fault"""
        if getattr(err, "winerror", None) not in HELD_BACK:
            return err
        return Problem(f"Windows does not let {Path(program).name} start: {err.strerror}. Mostly a virus scanner holds it back, because it has hardly ever seen it. Look there for a message about it, and "
                       f"allow it if you trust {self.pinned.get('repository', self.title)}. Nothing here works around that")

    def install(self, size="", tells=None):
        """Gets what is missing. It goes on where an earlier try stopped, and each file is checked"""
        if why := self.unfit():
            raise Problem(why)
        lacking = self.missing(size)
        self.home.parent.mkdir(parents=True, exist_ok=True)
        engine.room(sum(one.size * (self.grows if one.packed else 1) for one in lacking) / GB, self.home.parent)
        for into in dict.fromkeys(one.into for one in lacking):
            some = [one for one in lacking if one.into == into]
            got = [engine.download(one.name, one.size, one.checksum, one.site, self.home, tells) for one in some]
            if archives := [file for one, file in zip(some, got) if one.packed]:
                unpacked(archives, self.home / into, self.leaves)
                self.noted(version=self.pinned["version"], looked=time.time())
            (self.home / into).mkdir(parents=True, exist_ok=True)
            for one, file in zip(some, got):
                if not one.packed:
                    file.replace(self.home / into / one.name)
        shutil.rmtree(self.home / "download", ignore_errors=True)
        if lacking and not self.busy():
            with contextlib.suppress(TimeoutError):  # this computer has other things to do now: then it shows when it is used
                self.proven()

    def proven(self):
        """It is used once: so a fault shows here, and not in the middle of a wish. It is kept, for whoever can do without"""
        try:
            self.works("program")
        except Problem as err:
            self.noted(fault=str(err))
            raise
        self.noted(fault="")

    def remove(self):
        """Deletes the program, its model and everything else of it -> bytes freed"""
        size = sum(file.stat().st_size for file in self.home.rglob("*") if file.is_file()) if self.home.exists() else 0
        if self.home.exists():
            try:
                shutil.rmtree(self.home)
            except OSError as err:
                raise Problem(f"Not everything could be deleted. Wait until {self.title} has nothing to do and run this again. ({err})") from err
        return size

    def goodbye(self):
        """The question before all of it goes, or "" if there is nothing to ask about"""
        return f"Delete {self.home} with all of {self.title}?" if self.home.exists() else ""

    def rest(self):
        """What stays nevertheless, in words, or \"\""""
        return ""

    def notes(self):
        try:
            return json.loads((self.home / "notes.json").read_text("utf-8"))
        except (OSError, ValueError):
            return {}

    def noted(self, **what):
        self.home.mkdir(parents=True, exist_ok=True)
        (self.home / "notes.json").write_text(json.dumps(self.notes() | what, indent=1), "utf-8")

    def version(self):
        return self.notes().get("version") or self.pinned["version"]

    def is_due(self):
        """Whether it is time to look for a newer one: once a week"""
        return self.installed() and time.time() - self.notes().get("looked", 0) > WEEK

    def renew(self, say=print, tells=None):
        """Looks for a newer program, tries it beside the old one, and changes over only if it does the same and not much slower -> what became of it, in words. The old one stays until then, and the one
        that was no good isn't tried again"""
        if not self.installed():
            return f"{self.title} isn't here yet."
        if why := self.busy():
            return why
        before = self.version()
        try:
            found = self.newest()
        except (urllib.error.URLError, OSError, ValueError, KeyError) as err:
            return f"Nobody could say whether there is a newer {self.title} ({getattr(err, 'reason', err)}). The one that is here goes on working."
        self.noted(looked=time.time())
        if not found or found[0] in (before, *self.notes().get("no good", ())):
            return f"{self.title} is up to date: {before}."
        version, pieces = found
        say(f"There is a newer {self.title}: {version}, {large(sum(one.size for one in pieces))}. It is tried first.")
        program, fresh, old = (self.home / name for name in ("program", "next", "old"))
        try:
            unpacked([engine.download(one.name, one.size, one.checksum, one.site, self.home, tells) for one in pieces], fresh)
            took = {folder.name: self.works(folder.name) for folder in (program, fresh)}
            if took["next"] > 2 * took["program"] + 5:
                raise Problem(f"it took {took['next']:.0f} seconds for what takes {took['program']:.0f}")
            program.rename(old)
            fresh.rename(program)
            self.noted(version=version, before=before)
            return f"{self.title} is now {version}. It was tried beside {before}, and did the same in {took['next']:.0f} seconds."
        except (Problem, OSError, subprocess.SubprocessError) as err:
            self.noted(**{"no good": [*self.notes().get("no good", ()), version][-20:]})
            return f"{self.title} {version} was no good here: {err}. The old one stays, and that one isn't tried again."
        finally:
            if old.is_dir() and not program.is_dir():  # it was cut off between the two: the old one goes back to its place
                old.rename(program)
            for name in ("old", "next", "next.partial", "trial", "download"):
                shutil.rmtree(self.home / name, ignore_errors=True)


def names():
    """Each extra_NAME.py is one of them: a new one is found by itself"""
    return sorted(path.stem.removeprefix("extra_") for path in HERE.glob("extra_*.py"))


def named(name):
    return importlib.import_module(f"extra_{name}").here


def told_all():
    """For a person who looks at what there is"""
    out = []
    for name in names():
        one = named(name)
        there = f"here, {one.version()}" if one.installed() else one.unfit() or f"not here, {large(one.to_download())}"
        out.append(f"  {name:11} {one.about}\n  {'':11} {there}")
    return "\n".join(out)


def yes(question):
    return input(f"  {question} (yes / no) ").strip().lower() in ("y", "yes")


def main(argv=None):
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("name", nargs="?", choices=names())
    ask.add_argument("--install", action="store_true", help="also without this word, if there is none of the others")
    ask.add_argument("--yes", action="store_true")
    ask.add_argument("--size", default="")
    ask.add_argument("--newer", action="store_true")
    ask.add_argument("--remove", action="store_true")
    ask.add_argument("--try", dest="words", default=None)
    given = ask.parse_args(argv)
    try:
        if not given.name:
            if given.newer:
                print("\n".join(f"  {named(name).renew()}" for name in names() if named(name).installed()) or "  None of them is here.")
            else:
                print(told_all())
            return 0
        one = named(given.name)
        if one.instead and not one.home.exists() and (one.unfit() or (given.remove or given.newer or given.words is not None) and not one.installed()):
            if why := one.unfit():
                print(f"  {why} So this is about the smaller ones that every computer can use.")
            one = named(one.instead)
        if given.remove:
            if (question := one.goodbye()) and not given.yes and not yes(question):
                return 1
            print(f"  {large(one.remove())} are free again.")
            if rest := one.rest():
                print(f"  {rest}")
        elif given.newer:
            print(f"  {one.renew()}")
        elif given.words is not None:
            print(one.used(given.words))
            if one.notes().get("fault"):
                one.noted(fault="")  # it works now
        else:
            if one.installed() and given.size in ("", one.chosen()):
                print(f"  {one.title} is here already: {one.version()}.")
                return 0
            if why := one.unfit():
                raise Problem(why)
            if terms := one.terms():
                print("\n".join(["  Its licence:", "", *(f"    {line}" for line in terms.splitlines()), ""]))
            print(f"  {one.downloads}{one.told(given.size)}.{' While it is in use it looks for a newer program once a week, and tries that first.' if one.renews else ''}")
            if not given.yes and not yes("Shall it?"):
                print("  Nothing was downloaded.")
                return 1
            if one.renews:
                one.noted(weekly=True)
            one.install(given.size)
            print(f"  Ready. {one.pinned['ready']}")
    except (Problem, EOFError, KeyboardInterrupt) as err:
        print(f"\n  {err or 'Stopped.'}")
        return 1
    return 0


if __name__ == "__main__":
    sys.modules["extras"] = sys.modules["__main__"]  # or the extra would be made of a second one
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
