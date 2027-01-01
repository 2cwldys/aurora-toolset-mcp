"""Nim, and with it two projects of others that are written in it: nasher, which keeps a module as a folder of text files, and the programs of neverwinter.nim, which read and write the files of the game.

Both are built here out of submodules/, as they lie there. So an update of a submodule is an update of the program: it is built anew the next time somebody asks for it, and never before that. Nim, its C
compiler, the packages that both need and what was built stay in the folder nim/ beside this file. Nothing goes into Windows, into its PATH or into the user's own .nimble."""
import hashlib
import json
import os
import re
import shutil
import time
from contextlib import contextmanager
from pathlib import Path

import extras
import outside
import turns
from extras import NotThere, Piece, Problem

SITE = "https://nim-lang.org/download/"
NAMES = "https://raw.githubusercontent.com/nim-lang/packages/master/packages.json"  # the public list that says where each package of Nim lies
SUBMODULES = Path(__file__).resolve().parent.parent / "submodules"
PATIENCE = 1500  # seconds for one build: neverwinter.nim brings a script compiler in C++ along
FIRST = ("nasher", "nwn_script_comp", "nwn_erf", "nwn_gff", "nwn_tlk")  # nasher calls the other four
AS_IT_IS = ("nwnt",)  # it asks for neverwinter.nim itself, and nimble would get that from the internet and build all of its programs, though it lies here. So only its text is fetched
SAID = 1500  # letters of what a build says that are handed on when it fails


class Nim(extras.Extra):
    name, title, about, renews = "nim", "Nim", "Builds nasher and the programs of neverwinter.nim, for modules in git and for the files of the game", False

    def pieces(self, size=""):
        return [Piece(SITE, one["file"], one["size"], one["checksum"], into) for one, into in ((self.pinned["program"], "program"), (self.pinned["compiler"], "compiler"))]

    def unfit(self):
        return "On Linux Nim comes from your package manager or from choosenim, and nasher from its own releases." if outside.here() else ""

    # ---- Nim itself ----
    def tool(self, name, folder="program"):
        if not (found := next(iter(sorted((self.home / folder).rglob(f"bin/{name}.exe"))), None)):
            raise NotThere(f"Nim isn't here yet. It would be {self.told()}.")
        return found

    def around(self):
        """What its programs find in their environment: each other, a folder of their own for packages and settings, and git"""
        bins = [self.tool("nim").parent, self.tool("gcc", "compiler").parent, self.home / "bin"]
        return {"PATH": os.pathsep.join([*map(str, bins), os.environ.get("PATH", "")]), "NIMBLE_DIR": str(self.home / "packages"), "XDG_CONFIG_HOME": str(self.home / "data"), "APPDATA": str(self.home / "data"),
                "XDG_CACHE_HOME": str(self.home / "cache")}

    def ran(self, command, who, folder, timeout=PATIENCE, more=None):
        """One program, with that environment -> what turns.run gives"""
        (self.home / "data").mkdir(parents=True, exist_ok=True)
        return self.started(command, who, timeout=timeout, folder=folder, kind=turns.SMALL, around=self.around() | (more or {}))

    def works(self, folder):
        began = time.monotonic()
        done = self.ran([self.tool("nim", folder), "--version"], "Nim: its version", self.home, timeout=60)
        if "Nim Compiler Version" not in (done.stdout or ""):
            raise Problem(f"Nim doesn't run: {(done.stderr or done.stdout or 'it says nothing').strip()[:300]}")
        return time.monotonic() - began

    # ---- what is built with it ----
    def source(self, program):
        """The submodule that a program comes from"""
        home = SUBMODULES / ("nasher" if program == "nasher" else "neverwinter.nim")
        if not next(home.glob("*.nimble"), None):
            raise NotThere(f"submodules/{home.name} isn't here. Get it with: git submodule update --init --depth 1 submodules/{home.name}")
        return home

    def programs(self):
        """[each program that the two projects have now], read from their own lists"""
        out = []
        for name in ("nasher", "neverwinter.nim"):
            for listed in (SUBMODULES / name).glob("*.nimble"):
                if names := re.search(r"^bin\s*=\s*@\[(.*?)\]", listed.read_text("utf-8"), re.S | re.M):
                    out += re.findall(r'"([^"]+)"', names[1])
        return out

    def stand(self, program):
        """What a program was built from, as one number: another one means that it is built anew"""
        found = hashlib.sha256(self.pinned["version"].encode())
        for home in sorted({self.source(program), self.source("nwn_gff")}):  # nasher has parts of the other one in it. In one order: a set has another one in each program, and then it was built anew for nothing
            for path in sorted(one for one in home.rglob("*") if one.suffix in (".nim", ".nimble", ".c", ".cpp", ".h", ".hpp", ".cfg", ".nims") and "nimcache" not in one.parts and "tests" not in one.parts):
                found.update(path.relative_to(home).as_posix().encode() + path.read_bytes().replace(b"\r\n", b"\n"))
        return found.hexdigest()[:20]

    def there_now(self, program):
        """The program, if it was built from what lies in submodules/ now, or None"""
        made = self.home / "bin" / f"{program}.exe"
        return made if made.is_file() and self.notes().get("built", {}).get(program) == self.stand(program) else None

    def built(self, *programs):
        """Builds those that aren't there or are older than their submodule -> {name: path}"""
        if unknown := [one for one in programs if one not in self.programs()]:
            raise Problem(f"Neither nasher nor neverwinter.nim has {', '.join(unknown)}. There are: {', '.join(self.programs())}")
        if any(not self.there_now(one) for one in programs):
            with self.alone():
                lacking = [one for one in programs if not self.there_now(one)]  # once more: whoever built before us may have built these
                for home in dict.fromkeys(map(self.source, lacking)):
                    self.build(home, [one for one in lacking if self.source(one) == home])
        return {one: self.there_now(one) for one in programs}

    @contextmanager
    def alone(self):
        """One build at a time, also of two programs: both would write into the same folder. Whoever comes second waits. If one is ended in the middle, Windows gives its place away by itself"""
        self.home.mkdir(parents=True, exist_ok=True)
        with open(self.home / "building.lock", "a+b") as file:
            until = time.monotonic() + PATIENCE
            while True:
                try:
                    turns.lock(file)
                    break
                except OSError:
                    if time.monotonic() > until:
                        raise Problem("Another agent has been building nasher or neverwinter.nim here for too long. Nothing was built. Try again when it is through.") from None
                    time.sleep(0.3)
            yield

    def build(self, home, some):
        """In a copy, so that nothing is ever written into the submodule. Both see the same neverwinter.nim: the one that lies here, and none from the internet"""
        work = self.home / "work"
        shutil.rmtree(work, ignore_errors=True)
        try:
            for one in {home, self.source("nwn_gff")}:
                shutil.copytree(one, work / one.name, ignore=shutil.ignore_patterns(".git", "nimcache"))
            library = work / "neverwinter.nim"
            self.packages(work, library, home)
            (self.home / "bin").mkdir(parents=True, exist_ok=True)
            for program in some:
                stand, fresh = self.stand(program), self.home / "bin" / f"{program}.exe.partial"
                where = work / home.name
                main = next((path for path in (where / "src" / f"{program}.nim", where / f"{program}.nim") if path.is_file()), None)
                if not main:
                    raise Problem(f"{program}.nim isn't where {home.name} had it before. Its makers may have moved it: tell us, and take the older submodule until then.")
                self.told_by([self.tool("nim"), "c", "-d:release", "--hints:off", "--warnings:off", f"--path:{library}", *(f"--path:{one}" for one in self.shelves()), f"--nimcache:{self.home / 'cache' / program}", f"--out:{fresh}", main],
                             f"building {program}", where)
                fresh.replace(self.home / "bin" / f"{program}.exe")
                self.noted(built=self.notes().get("built", {}) | {program: stand})
        finally:
            shutil.rmtree(work, ignore_errors=True)

    def shelves(self):
        """Where the packages lie, each by its own path, as nimble says it: the settings of neverwinter.nim turn the search for them off"""
        lie = self.home / "packages"
        texts = [folder for name in AS_IT_IS for folder in (lie / "text" / name, lie / "text" / name / "src")]
        return [folder for folder in (*sorted((lie / "pkgs2").glob("*")), *texts) if folder.is_dir()]

    def packages(self, work, library, home):
        """The packages that both name in their own lists, fetched once by nimble into nim/packages"""
        wanted = "|".join(sorted(re.sub(r"\s+", " ", hit) for one in {home.name, library.name} for listed in (work / one).glob("*.nimble") for hit in re.findall(r'^\s*requires\s+"([^"]+)"', listed.read_text("utf-8"), re.M)))
        if self.notes().get("packages", {}).get(home.name) == wanted:
            return
        needs = [re.sub(r"^([\w.-]+)\s*(?=[<>=^~#])", r"\1@", one) for one in wanted.split("|") if not re.match(rf"(?:nim|neverwinter|{'|'.join(AS_IT_IS)})\b", one)]  # "blarg >= 0.1.0" is blarg@>= 0.1.0 for its command, and "glob#ab60" is glob@#ab60
        listed, known = self.home / "packages" / "packages_official.json", []
        listed.parent.mkdir(parents=True, exist_ok=True)
        try:
            listed.write_text(json.dumps(known := extras.asked(NAMES)), "utf-8")  # nimble goes by its own list of certificates, which can be too old for that address: ours is that of Windows
        except (OSError, ValueError) as err:
            raise Problem(f"The list of Nim's packages can't be read: {getattr(err, 'reason', err)}. Run this again when there is internet.") from None
        self.told_by([self.tool("nimble"), "install", "-y", "--noColor", *needs], f"packages for {home.name}", work)
        for one in wanted.split("|"):
            if (name := one.split()[0]) in AS_IT_IS:
                self.as_it_is(name, one, next(row["url"] for row in known if row.get("name") == name))
        self.noted(packages=self.notes().get("packages", {}) | {home.name: wanted})

    def as_it_is(self, name, wish, url):
        """The newest release of a package that fits what was asked for, as text"""
        numbers = lambda text: [int(n) for n in re.findall(r"\d+", text)]
        said = self.told_by(["git", "ls-remote", "--tags", "--refs", url], f"looking for {name}", self.home).stdout
        least = numbers(low[1]) if (low := re.search(r">=\s*([\d.]+)", wish)) else []
        fit = [tag for tag in re.findall(r"refs/tags/(v?\d+(?:\.\d+)+)$", said, re.M) if numbers(tag) >= least]
        if not fit:
            raise Problem(f"There is no release of {name} for \"{wish}\" at {url}.")
        folder = self.home / "packages" / "text" / name
        shutil.rmtree(folder, ignore_errors=True)
        self.told_by(["git", "clone", "--quiet", "--depth", "1", "--branch", max(fit, key=numbers), url, folder], f"fetching {name}", self.home)

    def told_by(self, command, who, folder):
        done = self.ran(command, f"Nim: {who}", folder)
        if done.returncode:
            raise Problem(f"Nim stopped at {who}:\n{((done.stdout or '') + (done.stderr or '')).strip()[-SAID:]}")
        return done

    def install(self, size="", tells=None):
        super().install(size, tells)
        self.built(*FIRST)

    def installed(self):
        """Nim alone is of no use to anybody who wants nasher"""
        return super().installed() and all((self.home / "bin" / f"{one}.exe").is_file() for one in FIRST)

    def stale(self):
        """[those of the first programs that are older than their submodule]"""
        return [one for one in FIRST if not self.there_now(one)]

    def ask(self, program, *words, folder=None, timeout=600, more=None):
        """Runs nasher or one of the nwn_ programs -> what turns.run gives. It is built first if need be"""
        self.tool("nim")
        path = self.built(program)[program]
        if program == "nasher":
            self.built(*FIRST)
        return self.ran([path, *words], program, folder or self.home, timeout, more)

    def used(self, words):
        first, *rest = words.split()
        done = self.ask(first, *rest)
        return ((done.stdout or "") + (done.stderr or "")).strip()


here = Nim()
