"""The workflow error harness: finds here what would turn GitHub's checks red, and explains what did.

    check [COMMIT]  every check of the workflows on this computer, at the same time, as GitHub sees the project: only what is committed, and without the game.
                    The tests that need the game, or look for it, run once more here with it: GitHub can't
    check --here    the same with the files as they lie here, also those that aren't committed yet
    check --all     also what looks at nothing that changed since it was green here, at this commit or one below it. Otherwise it is skipped, by the same list as on GitHub (what_changed.py). So after a
                    mend only what was red runs again, and what the mend touches
    owed            the tests that could not be done while a game ran, for nothing heavy works beside one. check does them by itself, too, once no game runs
    look [BRANCH]   every job of the newest commit there: what failed first, what that means, and what helps. Also for the link of a run or a job on GitHub
    try             push to try/next, where every job of GitHub looks at it, and check it here at the same time. It ends when both have
    ship            try, then the same commit goes to main if all was green here and there, and its jobs are waited for as well. Then the wiki is made anew from it
    wiki [COMMIT]   only that: the pages of the wiki on GitHub, from what is on main
    speed [COMMIT]  is anything slower than in that commit, or else than on main? Some minutes, and only when somebody asks: on GitHub it is measured with every push (speed.py)
    push COMMIT ... what git runs by itself before each push (.githooks/pre-push): check, for each commit that wasn't found green yet
    trial COMMIT .. the same before a push that goes to try/next and nowhere else: nothing secret goes out, and every change has its patch note. That takes seconds, and GitHub looks at the rest

It is one of the big tasks of limits.ini: it waits for its turn, and uses no more of the processor than that file says. Nothing goes to main unless every job was green, also the experimental one. Needs only Python and git. GITHUB_TOKEN, if it is set, is used for asking GitHub, and for nothing else."""
import argparse
import ast
import hashlib
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from contextlib import contextmanager, suppress
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import every_workflow  # noqa: E402  (beside this file)
import what_changed  # noqa: E402
import wiki  # noqa: E402
from causes import explained, outside  # noqa: E402

sys.path.append(str(ROOT / "aurora_mcp"))
import turns  # noqa: E402  (who may work now)

TRIAL = "try/next"
FOR_A_TRIAL = "nothing secret", "patch notes"  # these checks come before a push there, too: what is out once stays out
OUTSIDE = 75  # what "try" and "ship" end with if only a server of somebody else had trouble: push_queue.py counts that as no try
API = "https://api.github.com"
LONG = "aurora_mcp/test_harness.py"  # the longest one
PARTS = {LONG: 5, "aurora_mcp/test_kept.py": 10, "toolset/test_by_hand.py": 4}  # files whose tests are run in so many parts, side by side
MOST = 300  # seconds for one check
SOON = 30  # seconds that a test gives at least to what shall be done at once, or to what it waits for
LITTLE = 10  # percent of the processor. With so little, beside a game, a check may take four times as long
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
FAILED = re.compile(r"^(?:FAIL|ERROR): .+", re.M)


def git(*args, folder=ROOT):
    return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, creationflags=NO_WINDOW).stdout.strip()


# ---- here -------------------------------------------------------------------
class Check(NamedTuple):
    name: str
    command: list
    folder: Path
    jobs: tuple = ()  # those that do this on GitHub, of checks.yml, or "security.yml: ours". It is skipped here when all of them are
    again: tuple = ()  # what runs those of its tests with the game that were skipped without it
    game: bool = False  # it needs the installed game and much of the computer. Two of these at the same time are enough
    draws: bool = False  # it starts a real browser that draws rooms. Without a graphics card one of these takes a whole computer
    first: bool = False  # it only reads, and that takes seconds. These run before all others, and one that is red stops the rest. engine_rule.py is none: it calls the tools of each library


@contextmanager
def as_committed(commit="HEAD"):
    """A copy with only what is in that commit, as GitHub gets it. It goes away again"""
    folder = Path(tempfile.mkdtemp(prefix="as_github_"))
    try:
        git("worktree", "add", "--detach", "--force", str(folder / "copy"), commit)
        yield folder / "copy"
    finally:
        try:
            git("worktree", "remove", "--force", str(folder / "copy"))
        except subprocess.CalledProcessError:
            pass
        shutil.rmtree(folder, ignore_errors=True)


def test_files(folder):
    """All files with tests, as FOLDER/test_x.py"""
    return sorted(path.relative_to(folder).as_posix() for part in {one.parent for one in folder.glob("*/test_*.py")} for path in part.rglob("test_*.py") if "agent_data" not in path.parts)


@contextmanager
def with_patterns(folder):
    """The search patterns that aurora_mcp/patterns.py has translated, from one check to the next. A fresh copy has none, and what starts first in it would translate all of them again"""
    kept, there = greens().with_name("workflow_harness_patterns.bin"), folder / "aurora_mcp/agent_data/patterns.bin"
    with suppress(OSError):
        there.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(kept, there)
    try:
        yield
    finally:
        with suppress(OSError):
            if not kept.is_file() or there.stat().st_size != kept.stat().st_size:
                shutil.copyfile(there, part := kept.with_suffix(f".{os.getpid()}"))
                os.replace(part, kept)


def tests_in(folder, file):
    """The names of all tests in a file, read without running it"""
    return [f"{one.name}.{part.name}" for one in ast.parse((folder / file).read_text("utf-8")).body if isinstance(one, ast.ClassDef)
            for part in one.body if isinstance(part, ast.FunctionDef) and part.name.startswith("test")]


def in_parts(folder, file):
    """[(name, its tests)] of a file that is run in parts. Each test is in one of them"""
    names, many = tests_in(folder, file) if (folder / file).is_file() else (), PARTS[file]
    return [(f"{Path(file).stem} {n + 1}/{many}", names[n::many]) for n in range(many) if names[n::many]]


def checks(folder, base="origin/main"):
    """Everything the workflows do that can be done here"""
    python, out = [sys.executable, "-X", "utf8", "-W", "ignore"], []
    github = lambda system, file, *names: [*python, str(HERE / "as_github.py"), str(folder), system, file, *names]
    draws = lambda file: (folder / file).is_file() and "browser.on_windows()" in (folder / file).read_text("utf-8")
    out += [Check(name, github("windows", file, *some), folder, ("windows",) if file == LONG else what_changed.run_by(workflow(folder), file), github("here", file), draws=draws(file)) for file in PARTS for name, some in in_parts(folder, file)]
    out += [Check(f"{name} as on Linux", github("linux", LONG, *some), folder, ("wine",)) for name, some in in_parts(folder, LONG)]
    out += [Check(file, github("windows", file), folder, what_changed.run_by(workflow(folder), file), github("here", file), draws=draws(file)) for file in test_files(folder) if file not in PARTS]
    out += [Check(f"{file} with a plain Python", github("plain", file), folder, what_changed.run_by(workflow(folder), file)) for file in re.findall(r"(?m)^ *(?:run: *)?python3 (\w+/test_\w+\.py)", workflow(folder))]
    out += [Check("compile", [*python, "-m", "compileall", "-q", "-f", *(re.search(r"compileall -q (.+)", workflow(folder)) or ["", "."])[1].split()], folder, ("windows",), first=True),
            Check("docs and wiki", [*python, "docs/make_wiki.py", "--check"], folder, ("docs",), first=True), Check("cards", [*python, "docs/make_cards.py", "--check"], folder, ("docs",)),
            Check("engine and libraries", [*python, "workflow_harness/engine_rule.py", "check", "--base", base], folder, ("rule",)),
            Check("patch notes", [*python, "patchnotes/notes.py", "check", "--base", base], folder, ("notes",), first=True),
            Check("old tests stay", [*python, "workflow_harness/tests_stay.py", "check", "--base", base], folder, ("old",), first=True),
            Check("how previews look", [*python, "aurora_mcp/kept.py", "check", "--drawn"], folder, ("old",)),
            Check("nothing secret", [*python, "workflow_harness/leaks.py", "check", "--base", base], folder, ("secrets",), first=True),
            *(Check(f"kept results that need the game {n}/2", [*python, "aurora_mcp/kept.py", "check", "--with-game", "--part", f"{n}/2"], folder, ("old",), game=True) for n in (1, 2))]  # GitHub has none
    if (electron := ROOT / "window/electron/program/electron.exe").is_file():
        out.append(Check("the window as a program", [*python, "window/test_window.py", "--electron", str(electron)], folder, ("frame",)))
    if bash := shutil.which("bash"):
        scripts = sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*.sh") if not {"node_modules", "submodules", "runtime", "ollama"} & {*path.parts})
        out += [Check(f"bash -n {file}", [bash, "-n", file], folder, ("scripts",)) for file in scripts]
        if shellcheck := shutil.which("shellcheck"):
            out.append(Check("shellcheck", [shellcheck, "linux/aurora.sh", "workflow_harness/packages.sh"], folder, ("scripts",)))
    node, tiles = shutil.which("node"), ROOT / "nwntilemaker"  # its packages are only in the folder where it was set up
    if node and (tiles / "node_modules").is_dir():
        out += [Check("tile maker", [node, "--test", "tools/test/*.test.js"], tiles, ("tilesets",)), Check("tile maker's examples", [node, "tools/tileforge.js", "list"], tiles, ("tilesets",))]
    for one in every_workflow.found(folder, [check.command for check in out], test_files(folder), base):  # also of a workflow that nobody has told this file about
        out += [Check(f"{one.file}: {one.name}{f' {n}' if len(one.command) > 1 else ''}", [*words], folder / one.folder, ((one.job,) if one.file == every_workflow.MAIN else (f"{one.file}: {one.job}",))) for n, words in enumerate(one.command, 1)]
    return out


def workflow(folder):
    return (folder / what_changed.WORKFLOWS / "checks.yml").read_text("utf-8")


def to_do(folder, commit, here, every, base):
    """Those of the checks that have something to do, by the same list as on GitHub. Each is compared with the newest commit, this one or one below it, at which it was green here itself, whatever else
    was red there -> (these checks, [the commits that the others were compared with])"""
    plan, known, parts, choices, some, since = what_changed.plan(workflow(folder)), greens_known(), notes_of("parts"), {}, [], []
    line = {one: n for n, one in enumerate(git("rev-list", "-n", "3000", commit).split() if known or parts else ())}

    def choice(before):
        if before not in choices:
            changed = git("diff", "--name-only", "--no-renames", before, *([] if here else [commit])).splitlines() + (git("ls-files", "--others", "--exclude-standard").splitlines() if here else []) if before else None
            choices[before] = {*what_changed.choose(plan, changed).run, *every_workflow.touched(folder, changed)}
        return choices[before]
    for one in every:
        marks = parts.get(one.name, ())
        before = min((mark for mark in (*known, *(mark.split()[0] for mark in marks)) if mark in line), key=line.get, default="")
        if not one.jobs or (here or mark_of(one, commit, base) not in marks) and {*one.jobs} & choice(before):
            some.append(one)
        else:
            since.append(before)
    return some, sorted({*since}, key=line.get)


def owed_now(folder, some):
    """The tests that waited until no game runs, as checks, if none runs now. some: the checks that are done anyway: they may hold them"""
    if turns.game() or not os.environ.get("NWN_ROOT"):
        return []
    out = []
    for file, one in notes_of("owed").items():
        if (folder / file).is_file() and not any(file in other.command for other in some) and (names := [name for name in one["tests"] if name in tests_in(folder, file)]):
            out.append(Check(f"{file}, owed since {one['since'][:7]}", [sys.executable, "-X", "utf8", "-W", "ignore", str(HERE / "as_github.py"), str(folder), "here", file, *names], folder, game=True))
    return out


def lost(folder):
    """Programs that won't find a file beside them: the bundled Python knows the folder aurora_mcp, and not the one in which the program lies that it runs"""
    out = []
    for path in (folder / file for file in git("ls-files", "*.py", folder=folder).splitlines()):
        text = path.read_text("utf-8") if path.is_file() and path.parent != folder / "aurora_mcp" else ""
        if '__name__ == "__main__"' in text and (beside := [name for name in re.findall(r"(?m)^(?:import|from) (\w+)", text.partition("sys.path")[0]) if path.with_name(f"{name}.py").is_file()]):
            out.append(f"{path.relative_to(folder).as_posix()} imports {beside[0]}, which lies beside it, and doesn't say so to sys.path before")
    return out


def unasked(folder):
    """Tests that start a program which isn't on every computer, and don't ask first whether it is there: under Wine there is no git"""
    out = []
    for file in test_files(folder):
        tree = ast.parse((folder / file).read_text("utf-8"))
        for group in (one for one in tree.body if isinstance(one, ast.ClassDef)):
            for test in (one for one in group.body if isinstance(one, ast.FunctionDef)):
                lists = [call.args[0].elts for call in ast.walk(test) if isinstance(call, ast.Call) and call.args and isinstance(call.args[0], ast.List)]
                started = [those[0].value for those in lists if those and isinstance(those[0], ast.Constant) and those[0].value in ("git", "bash", "sh", "npm")]
                started += ["git" for one in ast.walk(test) if isinstance(one, ast.Attribute) and one.attr == "git" and isinstance(one.value, ast.Name) and one.value.id in ("harness", "notes")
                            and not re.search(r"patch\.object\(\w+, ['\"]git['\"]", ast.unparse(test))]  # through the function that calls it
                if started and not re.search(r"\bwhich\b|\bskip", " ".join(map(ast.unparse, (*group.decorator_list, test)))):
                    out.append(f"{file} starts {started[0]} in {group.name}.{test.name}, and doesn't ask before whether it is there")
    return out


def hasty(folder):
    """Tests that give something less than SOON seconds: what shall be done at once, or a wait that ends by itself. On GitHub as many files run at once as the computer has room for, and there 3 s of work
    once took 4. On a computer that somebody works at, a small script once got no turn for half a minute. A wait that is long enough costs nothing, for it ends when the thing is there"""
    clock = re.compile(r"\btime\.(?:time|monotonic|perf_counter)\(\)")
    small = lambda node: node.value if isinstance(node, ast.Constant) and type(node.value) in (int, float) and 1 <= node.value < SOON else None  # less than a second is meant: nothing shall come
    out = []
    for file in test_files(folder):
        text = (folder / file).read_text("utf-8")
        for call in ast.walk(ast.parse(text)):
            few = None
            if isinstance(call, ast.Call):
                name, first = call.func.attr if isinstance(call.func, ast.Attribute) else "", next(iter(call.args), None)
                if name in ("assertLess", "assertLessEqual") and len(call.args) > 1 and clock.search(ast.unparse(first)):
                    few = small(call.args[1])
                elif name in ("wait", "join") and len(call.args) == 1:
                    few = small(first)
                for key in call.keywords:
                    few = small(key.value) if key.arg == "timeout" and small(key.value) is not None else few
            elif isinstance(call, ast.Assign) and isinstance(call.value, ast.BinOp) and isinstance(call.value.op, ast.Add) and clock.fullmatch(ast.unparse(call.value.left)):  # until = time.time() + 5
                few = small(call.value.right)
            elif isinstance(call, ast.Constant) and isinstance(call.value, str) and (hit := re.search(r"\[\d-(\d)\](?!\+|\{) ?s(?:econds)?\b", call.value)):
                few = int(hit[1])
            if few is not None:
                out.append(f"{file}, line {call.lineno}, gives something only {few:g} s, and the computer may be busy with something else: give it {SOON} s at least, two minutes if it starts programs, and let "
                           "what shall not be waited for take ten")
    return sorted(out, key=lambda line: (line.split(",")[0], int(re.search(r"line (\d+)", line)[1])))


def left_out(folder):
    """What no program finds: tests that nobody runs, files beside a program that it doesn't look for there, programs that a test takes for granted, and packages whose checksum isn't the locked one"""
    run = {*test_files(folder)}
    out = [f"{file} is run by nobody: all_tests.py finds what lies in FOLDER/test_x.py, and below such a folder" for file in git("ls-files", ":(glob)**/test_*.py", folder=folder).splitlines() if file not in run]
    out += [*lost(folder), *unasked(folder), *hasty(folder)]
    lock = folder / "vendor/requirements.lock"
    known = lock.read_text("utf-8") if lock.is_file() else ""
    return out + [f"{path.name} isn't in requirements.lock" for path in sorted((folder / "vendor/wheels").glob("*.whl")) if not path.name.startswith("pip-") and hashlib.sha256(path.read_bytes()).hexdigest() not in known]


def patience():
    """Seconds that one check may take here"""
    return MOST * (4 if 0 < turns.limited() <= LITTLE else 1)


took = {}  # {name of a check: seconds} of all that run_all() has seen to its end


def run_all(every, most, say=print, longest=0, ended=None, browsers=99):
    """[(check, what it said)] of those that failed. The long ones first, a few at the same time. longest: seconds for one of them. ended: a list that gets each one: (check, whether it was green, [its tests
    that wait until no game runs]). browsers: how many of those that draw may run at the same time"""
    longest, usual, gives_way = longest or patience(), most, False
    until = {}  # {the file with what it says: seconds that it may take}
    first = {}  # {the name of a check: what is to be said of it} whose second half, with the game, still has to run: nobody says before that it is green
    waiting, running, bad, number = sorted(every, key=lambda one: (not (one.draws and browsers == 1), not one.name.startswith(("test_harness", "test_kept", "kept results")))), {}, [], itertools.count()
    with tempfile.TemporaryDirectory(prefix="harness_", ignore_cleanup_errors=True) as notes:
        may = lambda one: (not one.game or sum(other.game for other, *_ in running.values()) < 2) and (not one.draws or sum(other.draws for other, *_ in running.values()) < browsers)
        while waiting or running:
            if waiting and gives_way != bool(game := turns.game()):  # somebody began to play: what starts from now on takes a little of the processor only, and what runs already ends soon. Or they stopped
                gives_way, most = bool(game), min(usual, 2) if game else usual
                say(f"{game} runs. From here on this goes slowly, beside it" if game else "The game is over. From here on this goes as fast as it may again")
            env = {**turns.inside(), "AURORA_RULE": notes, "AURORA_PREVIEW": "address", "PYTHONDONTWRITEBYTECODE": "1"} | ({turns.LIMITED: f"{LITTLE}"} if gives_way else {})
            while len(running) < most and (one := next((one for one in waiting if may(one)), None)):
                waiting.remove(one)
                path = Path(notes) / f"{next(number)}.txt"
                with path.open("wb") as file:
                    running[path] = one, subprocess.Popen(one.command, cwd=one.folder, stdout=file, stderr=file, stdin=subprocess.DEVNULL, creationflags=NO_WINDOW, env=env), time.time()
                if gives_way:  # each by itself, and not this program: what is capped once never gets more again
                    turns.cap(running[path][1], LITTLE / most)
                # a page that draws has to share the graphics card, too, and on a full computer five minutes were too few twice. GitHub gives fifteen
                until[path] = max(longest, MOST * 4 if gives_way else 0, MOST * 3 if one.draws and longest >= MOST else 0)
            time.sleep(0.1)
            for path, (one, process, began) in [*running.items()]:
                late = process.poll() is None and time.time() - began > until[path]
                if late:
                    process.kill()
                    process.wait()
                if process.poll() is None:
                    continue
                del running[path]
                text = path.read_text("utf-8", "replace") + (f"\ntimed out after {until[path]} seconds" if late else "")
                if process.returncode:
                    bad.append((one, text))
                took[one.name] = round(time.time() - began)
                say(f"  {'RED  ' if process.returncode else 'green'} {took[one.name]:3} s  {one.name}")
                left = re.findall(r"^left out: .+ isn't here.*", text, re.M)
                if need := one.again and re.search(r"^needs the game: (.+)", text, re.M):
                    if os.environ.get("NWN_ROOT"):  # find_game.py says so
                        first[f"{one.name}, what needs the game"] = one, not process.returncode, []
                        waiting.insert(0, Check(f"{one.name}, what needs the game", [*one.again, *need[1].split()], one.folder, one.jobs, game=True))
                    else:
                        left.append(f"left out: {len(need[1].split())} tests need the installed game, and it isn't here")
                later = found[1].split() if (found := re.search(r"^later: (.+)", text, re.M)) else []
                left += [f"later: {len(later)} of its tests wait until no game runs"] if later else []
                for line in left:
                    say(f"               {line}")
                if ended is not None and f"{one.name}, what needs the game" not in first:
                    ended.extend(filter(None, (first.pop(one.name, None), (one, not process.returncode, later))))  # both at once
    return bad



def first_of(text, most=24):
    """The first test that failed, with its message, or the last lines. Of a long one the middle goes, but never the line that says what was wrong"""
    lines = whole_of(text, most)
    if len(lines) <= most:
        return "\n".join(lines)
    wrong = next((n for n, line in enumerate(lines) if re.match(r"\w+(?:\.\w+)*(?:Error|Exception|Expired)\b", line)), 0)
    said = [*lines[wrong:wrong + 6], "  ..."] if 4 <= wrong < len(lines) - 14 else []
    return "\n".join([*lines[:4], "  ...", *said, *lines[4 + len(said) - most:]])


def whole_of(text, most=24):
    """The same with nothing left out -> its lines"""
    found = FAILED.search(text)
    lines = text[found.start():].splitlines() if found else text.strip().splitlines()[-most:]
    end = next((n for n, line in enumerate(lines[3:], 3) if line.startswith("=====") or FAILED.match(line) or re.match(r"Ran \d+ tests? in", line)), len(lines))
    return lines[:end]


def told(name, text):
    names = [found[0].split(" (")[0] for found in FAILED.finditer(text)]
    first = first_of(text)
    return "\n".join([f"\n== {name}" + (f": {len(names)} failed: {', '.join(dict.fromkeys(names))}" if len(names) > 1 else ""), *(f"   {line[:220]}" for line in first.splitlines()),
                      f"=> {explained(chr(10).join(whole_of(text)) if FAILED.search(text) else text)}"])


def greens():
    """Where the commits are noted that were green here. Beside git's own files, so the other worktrees know them, too"""
    return Path(git("rev-parse", "--path-format=absolute", "--git-common-dir")) / "workflow_harness_green"


def greens_known():
    return greens().read_text("utf-8").split() if greens().is_file() else []


def was_green(commit):
    return commit in greens_known()


def notes_of(name):
    """What is noted beside it. "parts": {check: [see mark_of]}, each at which it was green, "owed": {file with tests: {"tests": [names], "since": commit}}"""
    try:
        return json.loads(greens().with_name(f"workflow_harness_{name}.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def keep_notes(name, what):
    """In one piece: whoever is stopped while they write leaves the old ones there"""
    path = greens().with_name(f"workflow_harness_{name}.json")
    fresh = path.with_suffix(".new")
    fresh.write_text(json.dumps(what, indent=1), "utf-8")
    for left in range(20, -1, -1):
        try:
            os.replace(fresh, path)
            return
        except PermissionError:  # somebody reads it at this moment
            if not left:
                raise
            time.sleep(0.1)


class Noted(list):
    """What has ended so far. What was green is written down as it goes on, so a check that is stopped after three hundred of its parts doesn't begin with the first one again"""
    EVERY = 30  # seconds

    def __init__(self, commit, base):
        super().__init__()
        self.commit, self.base, self.last = commit, base, time.time()

    def extend(self, some):
        super().extend(some)
        if time.time() - self.last >= self.EVERY:
            keep(self, self.commit, self.base, whole=False)
            self.last = time.time()


def mark_of(one, commit, base):
    """What a check was green for: a commit, and what that was compared with, if the check compares"""
    return f"{commit} {git('rev-parse', base)}" if "--base" in one.command else commit


def keep(ended, commit, base, whole=True):
    """Notes what was green at this commit, although something else may have been red, and what is still owed. whole: all of it has ended. Before that nobody knows what is owed: a file can be run in parts"""
    parts, owed, name_of = notes_of("parts"), notes_of("owed"), lambda one: one.name.partition(", what needs the game")[0]
    red = {name_of(one) for one, good, _ in ended if not good}
    for one, _, _ in ended:
        if one.name == name_of(one) and ", owed since " not in one.name:
            old = [mark for mark in parts.get(one.name, ()) if mark.split()[0] != commit]
            parts[one.name] = [*old[-40:], *([mark_of(one, commit, base)] if one.name not in red else [])]
    keep_notes("parts", parts)
    if not whole:
        return
    for file in {one.command[one.command.index("here") + 1] if "here" in one.command else one.name.partition(",")[0] for one, _, _ in ended}:
        its = [(one, good, later) for one, good, later in ended if file in one.command]
        if later := sorted({name for *_, some in its for name in some}):
            owed[file] = {"tests": later, "since": commit}
        elif file in owed and its and all(good for _, good, _ in its):
            del owed[file]
    keep_notes("owed", owed)


def check(here=False, most=0, base="origin/main", say=print, commit="HEAD", all_of_it=False, only_owed=False):
    """Whether everything is green here. only_owed: only what waited until no game runs"""
    with turns.turn(turns.BIG, "workflow harness", say):
        share = turns.limits(turns.PUSH).percent
        turns.cap(None, share)
        return check_now(here, most or max(2, min(12, round((os.cpu_count() or 4) * (share or 50) / 100))), base, say, commit, all_of_it, only_owed)


NOT_BEGUN = "No test was started: mend this first, and then the check does the rest"


def check_now(here, most, base, say, commit, all_of_it, only_owed=False):
    import find_game  # noqa: F401  it tells by the environment where the game is. The copy of a commit has no settings.txt that could
    began, commit = time.time(), git("rev-parse", f"{commit}^{{commit}}")
    ended = [] if here else Noted(commit, base)
    if only_owed and (turns.game() or not notes_of("owed")):
        say(f"{turns.game()} runs, and nothing heavy works beside a game." if notes_of("owed") else "Nothing is owed: all tests were done.")
        return not notes_of("owed")
    if not here and (open_ones := git("status", "--porcelain", "--untracked-files=normal")):
        say(f"Not committed, so not looked at (check --here takes it along):\n{open_ones}\n")

    def go(folder):
        if missing := left_out(folder):  # these only read, and take a few seconds. Whatever they find is red at the end, too, so nothing long begins before it is mended
            say("\n".join([*(f"\n== {line}" for line in missing), f"\n{NOT_BEGUN}"]))
            return False
        every = checks(folder, base)
        some, since = (every, []) if all_of_it else ([], []) if only_owed else to_do(folder, commit, here, every, base)
        if all_of_it and os.environ.get("NWN_ROOT"):  # then each test runs with the game, too, whether it asked for it or not
            some = [one._replace(again=()) for one in some] + [Check(f"{one.name}, with the game", [*one.again, *one.command[len(one.again):]], one.folder, one.jobs, game=True) for one in some if one.again]
        if since:
            say(f"Skipped, for nothing of it changed since it was green here, at {' and '.join(one[:7] for one in since)}: {len(every) - len(some)} of {len(every)} checks. check --all looks at them, too")
        quick = [one for one in some if one.first]
        stopped = bad = run_all(quick, most, say, 0, ended) if quick else []
        if not stopped:
            bad = run_all([*owed_now(folder, some), *(one for one in some if not one.first)], most, say, 0, ended)
        for one, text in bad:
            say(told(one.name, text))
        if stopped:
            say(f"\n{NOT_BEGUN}")
            return False
        if left := every_workflow.told(every_workflow.found(folder, [one.command for one in every], test_files(folder), base)):
            say("\n" + "\n".join(left))
        return not bad
    if here:
        good = go(ROOT)
    else:
        with as_committed(commit) as folder, with_patterns(folder):
            good = go(folder)
    if not here:
        keep(ended, commit, base)
        if left := notes_of("owed"):
            say(f"\nOwed: {sum(len(one['tests']) for one in left.values())} tests of {', '.join(left)} wait until no game runs. The next check then does them first, and so does harness.py owed")
    if not here and not only_owed:  # and one that is red now isn't green any more, whatever an earlier look said
        old = [one for one in greens_known() if one != commit]
        greens().write_text("\n".join([*old[-200:], *([commit] if good else [])]) + "\n", "utf-8")
    import all_tests  # not at the top: it begins with this file
    for line in all_tests.uneven(took):
        say(f"\n{line}")
    say(f"\n=> {'GREEN: nothing here speaks against a push' if good else 'RED: mend this first, GitHub would say the same'} ({time.time() - began:.0f} s)")
    return good


# ---- on GitHub --------------------------------------------------------------
class Limit(Exception):
    """GitHub's questions for this hour are used up"""
    def __init__(self, until):
        super().__init__(f"GitHub's limit is used up until {time.strftime('%H:%M', time.localtime(until))}")
        self.until = until


left = {"questions": 60, "until": 0}  # as GitHub said last


def ask(path):
    key = os.environ.get("GITHUB_TOKEN")
    asked = urllib.request.Request(f"{API}{path}", headers={"User-Agent": "workflow-harness", "Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {key}"} if key else {})})
    try:
        with urllib.request.urlopen(asked, timeout=30) as answer:
            left.update(questions=int(answer.headers.get("X-RateLimit-Remaining", 60)), until=int(answer.headers.get("X-RateLimit-Reset", 0)))
            return json.load(answer)
    except urllib.error.HTTPError as err:
        if err.code in (403, 429) and err.headers.get("X-RateLimit-Remaining") == "0":
            raise Limit(int(err.headers.get("X-RateLimit-Reset") or time.time() + 3600)) from None
        raise


def repository():
    found = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?$", git("remote", "get-url", "origin"))
    if not found:
        raise SystemExit("origin is no repository on GitHub")
    return found[1]


class Job(NamedTuple):
    workflow: str
    name: str
    state: str    # green, waiting, skipped, RED
    said: str     # what a failed one said
    page: str


def slowest(job, stopped):
    """Whether another step had taken most of the time of a job, so that the one in which it was stopped is innocent"""
    when = lambda what, end: datetime.fromisoformat(what[end].replace("Z", "+00:00")).timestamp()
    spent = {step["name"]: when(step, "completed_at") - when(step, "started_at") for step in job.get("steps") or () if step.get("started_at") and step.get("completed_at")}
    name = max(spent, key=spent.get, default="")
    return f', after "{name}" had taken {spent[name] / 60:.0f} of {sum(spent.values()) / 60:.0f} minutes' if name and name != stopped and spent[name] > sum(spent.values()) / 2 else ""


def read(job, workflow, home):
    """A job as GitHub tells it. Only one that failed costs a second question"""
    state = "waiting" if job["status"] != "completed" else {"success": "green", "skipped": "skipped"}.get(job["conclusion"], "RED")
    said = "\n".join(one["message"] for one in ask(f"{home}/check-runs/{job['id']}/annotations") if one["annotation_level"] == "failure") if state == "RED" else ""
    if stopped := next((step["name"] for step in job.get("steps") or () if step.get("conclusion") == "cancelled"), "") if "maximum execution time" in said else "":
        said = f"Stopped in its step \"{stopped}\"{slowest(job, stopped)}.\n{said}"
    name = "all of its jobs" if "${{" in job["name"] else job["name"]  # one that was skipped before it knew for how many languages
    return Job(workflow, name, state, said or job["conclusion"] or "", job["html_url"])


def jobs_of(commit, branch):
    """Every job that GitHub has for this commit on this branch. A run goes on until it says itself that it is done, also if no job of it is waiting: GitHub names those that wait for the first one later"""
    home, out = f"/repos/{repository()}", []
    for run in ask(f"{home}/actions/runs?head_sha={commit}&branch={branch}&per_page=20")["workflow_runs"]:
        jobs = [read(job, run["name"], home) for job in ask(f"{home}/actions/runs/{run['id']}/jobs?per_page=50")["jobs"]]
        more = run.get("status", "completed") != "completed" and not any(job.state == "waiting" for job in jobs)
        out += jobs + ([Job(run["name"], "what comes next", "waiting", "", run.get("html_url", ""))] if more else [])
    return out


def jobs_behind(link):
    """The jobs of a run, or the one job, that a link to GitHub shows -> (which commit it was about, jobs), or None if it is no such link"""
    found = re.match(r"https://github\.com/([\w.-]+/[\w.-]+)/actions/runs/(\d+)(?:/attempts/\d+)?(?:/job/(\d+))?", link)
    if not found:
        return None
    home = f"/repos/{found[1]}"
    run = ask(f"{home}/actions/runs/{found[2]}")
    jobs = [ask(f"{home}/actions/jobs/{found[3]}")] if found[3] else ask(f"{home}/actions/runs/{found[2]}/jobs?per_page=50")["jobs"]
    return f"{run['head_branch']} at {run['head_sha'][:7]}, \"{run['display_title']}\"", [read(job, run["name"], home) for job in jobs]


def verdict(jobs):
    """RED as soon as one failed, waiting while one runs or none has begun, else green"""
    states = {job.state for job in jobs}
    return "RED" if "RED" in states else "waiting" if "waiting" in states or not states else "green"


class Outside(Exception):
    """Red, and only because a server of somebody else had trouble"""


def nobodys_fault(jobs):
    """Raises Outside if each red job is red for such a reason"""
    if (red := [job for job in jobs if job.state == "RED"]) and all(outside(job.said) for job in red):
        raise Outside(f"Nothing of the project is at fault: {', '.join(job.name for job in red)}")


def show(jobs, say=print):
    for job in jobs:
        say(f"  {job.state:7} {job.workflow}: {job.name}{', nothing of it changed' if job.state == 'skipped' else ''}")
    for job in jobs:
        if job.state == "RED":
            say(told(f"{job.workflow}: {job.name}  {job.page}", job.said))


def pause(cost):
    """Seconds until the next look: often enough, and so that the questions last until there are new ones"""
    span = max(0, left["until"] - time.time())
    return max(45, min(600, span * cost / max(1, left["questions"] - 5))) if left["questions"] < 1000 else 20


def wait_for(commit, branch, say=print, most=60 * 60):
    """The jobs, once all have ended or one has failed"""
    began, before = time.time(), None
    while time.time() - began < most:
        try:
            jobs = jobs_of(commit, branch)
            now = [(job.name, job.state) for job in jobs]
            if now != before:
                say(f"  {time.strftime('%H:%M')}  " + (", ".join(f"{name}: {state}" for name, state in now) or "not begun yet"))
            before = now
            if verdict(jobs) != "waiting":
                return jobs
            time.sleep(pause(2 + len({job.workflow for job in jobs})))
        except Limit as limit:
            say(f"  {limit}. Waiting for that.")
            time.sleep(max(5, limit.until - time.time() + 5))
        except (OSError, ValueError) as err:  # no internet for a moment, or half an answer
            say(f"  GitHub didn't answer: {err}")
            time.sleep(60)
    raise SystemExit(f"Still not done after {most // 60} minutes: https://github.com/{repository()}/actions")


def look(branch):
    if there := jobs_behind(branch):
        about, jobs = there
        print(about)
        show(jobs)
        print(f"\n=> {verdict(jobs)}")
        return verdict(jobs)
    commit = git("ls-remote", "origin", f"refs/heads/{branch}").split("\t")[0]
    if not commit:
        raise SystemExit(f"GitHub has no branch {branch}")
    jobs = jobs_of(commit, branch)
    print(f"{branch} at {commit[:7]}")
    show(jobs)
    print(f"\n=> {verdict(jobs)}")
    return verdict(jobs)


def may_be_tried(commit, base="origin/main", say=print):
    """Whether it may go to the trial branch. Everybody can read that, so nothing secret goes there, and each change has its patch note"""
    with as_committed(commit) as folder:
        bad = run_all([one for one in checks(folder, base) if one.name in FOR_A_TRIAL], len(FOR_A_TRIAL), say)
    for one, text in bad:
        say(told(one.name, text))
    return not bad


def on_trial(commit):
    git("push", "--force-with-lease", "origin", f"{commit}:refs/heads/{TRIAL}")
    print(f"\n{commit[:7]} is on {TRIAL}. Waiting for its jobs:", flush=True)


def awaited(commit, say=print):
    """Whether each job was green for this commit on the trial branch"""
    jobs = wait_for(commit, TRIAL, say)
    show(jobs, say)
    say(f"\n=> {verdict(jobs)}")
    nobodys_fault(jobs)
    return verdict(jobs) == "green"


def tried(commit):
    """The same for one that was green here already"""
    on_trial(commit)
    return awaited(commit)


def side_by_side(commit, most):
    """Whether it is green at GitHub and here. Both look at the same time, for one after the other took twice as long. What is red here ends it at once, and what is red there is said at once"""
    if not may_be_tried(commit):
        print(f"\n=> RED: mend this first. Nothing went to {TRIAL}")
        return False
    on_trial(commit)
    came = []

    def asks():
        try:
            came.append(awaited(commit, lambda words: print("\n".join(f"GitHub: {line}" for line in str(words).splitlines() if line.strip()), flush=True)))
        except BaseException as err:  # it is raised where everybody hears it
            came.append(err)
    (there := threading.Thread(target=asks, daemon=True)).start()
    if not check(most=most, commit=commit):
        if there.is_alive():
            print(f"GitHub still works at it: harness.py look {TRIAL} tells how that ends")
        return False
    there.join()
    if isinstance(came[0], BaseException):
        raise came[0]
    return came[0]


def ship(commit):
    git("push", "origin", f"{commit}:refs/heads/main")
    print(f"\n{commit[:7]} is on main. Waiting for its jobs:")
    jobs = wait_for(commit, "main")
    show(jobs)
    if git("ls-remote", "origin", f"refs/heads/{TRIAL}").startswith(commit):  # nobody tries something newer there
        git("push", "origin", "--delete", TRIAL)
    if verdict(jobs) == "green":
        print(f"\n{renew_wiki(commit)}", flush=True)
    print(f"\n=> main is {verdict(jobs)}")
    nobodys_fault(jobs)
    return verdict(jobs) == "green"


def renew_wiki(commit):
    with as_committed(commit) as copy:
        return wiki.publish(ROOT, copy, git)


def mixed(root=ROOT, prefix=sys.prefix):
    """What to say if this Python belongs to another folder of the project, "" if it doesn't. A program that a test starts takes its modules from there then, from another state of the project"""
    home = Path(prefix).resolve().parent
    if home == Path(root).resolve() or not (home / "aurora_mcp").is_dir():
        return ""
    return (f"This Python belongs to another folder of the project, {home}, and what the tests start would take its modules from there.\n"
            f"Copy its folder runtime to {root} and take that one: {Path('runtime') / 'python.exe'} workflow_harness/harness.py ...")


def main():
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_PREFIX"):  # git tells them to a hook, but the copy to look at is another one
        os.environ.pop(name, None)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("check", "look", "try", "ship", "push", "trial", "speed", "owed", "wiki"))
    parser.add_argument("what", nargs="*", help="a commit for check, speed and wiki; a branch, or a link to GitHub, for look")
    parser.add_argument("--here", action="store_true")
    parser.add_argument("--all", action="store_true", dest="all_of_it", help="skip nothing")
    parser.add_argument("--at-once", type=int, default=0, help="how many checks run at the same time")
    args = parser.parse_args()
    if args.do in ("check", "try", "ship", "push", "trial", "owed") and (why := mixed()):
        print(f"{why}\n\n=> RED: nothing was looked at")
        return True
    try:
        if args.do == "look":
            return look(*args.what[:1] or ["main"]) == "RED"
        if args.do == "check":
            return not check(args.here, args.at_once, commit=(args.what or ["HEAD"])[0], all_of_it=args.all_of_it)
        if args.do == "wiki":
            git("fetch", "-q", "origin", "main")
            said = renew_wiki(git("rev-parse", (args.what or ["origin/main"])[0]))
            print(said)
            return "was not published" in said
        if args.do == "owed":
            return not check(most=args.at_once, only_owed=True)
        if args.do == "speed":
            with turns.turn(turns.BIG, "speed"):
                turns.cap(None, turns.limits(turns.BIG).percent)
                return subprocess.run([sys.executable, "-X", "utf8", str(HERE / "speed.py"), "compare", "--base", (args.what or ["origin/main"])[0]], stdin=subprocess.DEVNULL, creationflags=NO_WINDOW, env=turns.inside()).returncode
        if args.do == "trial":
            return not all([may_be_tried(commit) for commit in dict.fromkeys(git("rev-parse", f"{one}^{{commit}}") for one in args.what)])
        if args.do == "push":
            new = [commit for commit in dict.fromkeys(git("rev-parse", f"{one}^{{commit}}") for one in args.what) if not was_green(commit)]
            if new:
                print("The workflow harness looks at this first, as GitHub will. That takes a minute or two. (git push --no-verify goes without it)", flush=True)
            return not all([check(most=args.at_once, commit=commit) for commit in new])
        commit = git("rev-parse", "HEAD")
        git("fetch", "-q", "origin", "main")
        if args.do == "ship" and git("merge-base", "origin/main", commit) != git("rev-parse", "origin/main"):
            print("main on GitHub has commits that aren't here. Merge origin/main first.")
            return True
        return not ((tried(commit) if was_green(commit) else side_by_side(commit, args.at_once)) and (args.do == "try" or ship(commit)))
    except Outside as why:
        print(why)
        return OUTSIDE
    except Limit as limit:
        print(f"{limit}. Until then the page shows it: https://github.com/{repository()}/actions")
        return True
    except subprocess.CalledProcessError as err:
        print(f"git {' '.join(err.cmd[3:])}\n{err.stderr.strip()}")
        return True


if __name__ == "__main__":
    sys.exit(code if (code := main()) == OUTSIDE else int(bool(code)))
