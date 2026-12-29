"""Runs a test file as GitHub's computers do: as_github.py FOLDER windows|linux|plain|here FILE [names of tests]
Always without the game, wherever it is installed here. linux: file names and Node.js as the server has them there, where it runs through Wine.
plain: with a Python that has none of our packages, as a job has it that only says python3, and so has each Python that a test starts. Tests that are skipped there for want of them run once more with them.
It names the tests that would do something else with the game: those that are skipped for want of it, and those that look for it and find none. The harness runs them once more with
"here": with the game of this computer, and with an empty folder instead of the user's own, so nothing of theirs is touched, and nothing of theirs changes what comes out.
windows: the folder for what is only needed for a while has a short name there, C:\\Users\\RUNNER~1\\..., and it has one here, too. A path that was compared with the long name of the same folder is no longer found then.
One that can't be done now because a game runs on this computer is named after "later": the harness keeps it in mind, and does it before anything else once no game runs.
It is red, too, if a test opens a file of the project that isn't in the line "covers" of its job: when that file changes, GitHub would skip the test (what_changed.py)."""
import contextlib
import ctypes
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import what_changed  # noqa: E402  (beside this file)

for one in ("what_changed", "run_page"):
    sys.modules.pop(one)  # their own tests take those of the folder that is looked at

GAME = ("NWN_ROOT", "NWN_HOME", "NWN_USER_DIRECTORY")
PACKED = re.compile(r"\bneeds our packages\b", re.I)
LATER = re.compile(r"\bgame runs\b", re.I)  # as blender.not_now says it: no fault, for beside a game nothing heavy is done
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def only_if_told(real, missed, *told):
    """The game is found only where a test itself says that it is. missed is called when it isn't"""
    def find(*args, **kwargs):
        if any(os.environ.get(name) for name in told):
            return real(*args, **kwargs)
        missed()
        raise FileNotFoundError(f"Could not locate NWN; try setting {told[0]}")
    find.cache_clear = getattr(real, "cache_clear", lambda: None)  # a test that says another folder wants to forget the one before
    return find


BARE = ("import sys\nfrom pathlib import Path\nsys.path[:] = [path for path in sys.path if 'site-packages' not in Path(path).parts]\n"
        "sys.modules['winreg'] = sys.modules['winsound'] = None\n")


def bare(args):
    """The same call of this Python, for one that has none of our packages either. Any other program stays as it is"""
    if isinstance(args, str) or not [*args] or str(args[0]) != sys.executable:
        return args
    args, n = [*args], 1
    while n < len(args) and str(args[n]).startswith("-") and args[n] not in ("-c", "-m"):
        n += 2 if args[n] in ("-X", "-W") else 1
    if n >= len(args) or args[n] == "-m":
        return args
    if args[n] == "-c":
        return [*args[:n + 1], BARE + args[n + 1], *args[n + 2:]]
    return [*args[:n], "-c", f"{BARE}import runpy\nsys.argv = sys.argv[1:]\nsys.path.insert(0, str(Path(sys.argv[0]).resolve().parent))\nrunpy.run_path(sys.argv[0], run_name='__main__')", *args[n:]]


def without_packages():
    """From now on this is a Python as Linux brings it: what we carry along isn't there, and nothing that only Windows has"""
    sys.path[:] = [path for path in sys.path if "site-packages" not in Path(path).parts]
    sys.modules["winreg"] = sys.modules["winsound"] = None
    begin = subprocess.Popen.__init__
    subprocess.Popen.__init__ = lambda self, args, *more, **given: begin(self, bare(args), *more, **given)  # and what a test starts is no better off
    return begin


def asked_again(root, file, names):
    """The tests that need our packages, once more with them: the job of GitHub leaves them out, and here somebody has to run them -> what is wrong"""
    done = subprocess.run([sys.executable, "-X", "utf8", str(root / file), *names], cwd=root, stdin=subprocess.DEVNULL, creationflags=NO_WINDOW, env={key: value for key, value in os.environ.items() if key != "AURORA_STUDY"})
    return [f"with our packages: {' '.join(names)}"] if done.returncode else []


def forget():
    for name in GAME:
        os.environ.pop(name, None)


def removed(folder):
    """By another program: the guards of the server (allowed.py, paper.py) can't be taken back once a test has called for them, and refuse to delete what isn't theirs"""
    subprocess.run([sys.executable, "-I", "-c", "import shutil, sys; shutil.rmtree(sys.argv[1], ignore_errors=True)", folder], stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)


@contextlib.contextmanager
def nobody():
    """Meanwhile an empty folder is the user's, and the server may not change anything in the game's either"""
    os.environ.pop("NWN_USER_DIRECTORY", None)
    home = os.environ["NWN_HOME"] = tempfile.mkdtemp(prefix="nobody_")
    os.environ["AURORA_TRIAL"] = os.environ.get("AURORA_TRIAL") or "zz_"
    try:
        yield
    finally:
        removed(home)


def short(path):
    """The short name that Windows has for a long one, or \"\" if this disk has none"""
    if not hasattr(ctypes, "WinDLL"):
        return ""
    ask, held = ctypes.WinDLL("kernel32").GetShortPathNameW, ctypes.create_unicode_buffer(1024)
    ask.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint32]
    return held.value if 0 < ask(str(path), held, 1024) < 1024 else ""


@contextlib.contextmanager
def short_folder():
    """Meanwhile the folder for what is only needed for a while has a name as on GitHub's Windows"""
    there, before = tempfile.mkdtemp(prefix="runneradmin_"), {name: os.environ.get(name) for name in ("TEMP", "TMP")}
    if "~" in (name := short(there)):
        os.environ["TEMP"], os.environ["TMP"], tempfile.tempdir = name, name, name
    try:
        yield
    finally:
        tempfile.tempdir = None
        for name, was in before.items():
            os.environ.pop(name, None) if was is None else os.environ.update({name: was})
        removed(there)


def opened(root):
    """-> a set that gets each file of the project that is opened from now on, also one whose name another program gets"""
    seen, inside = set(), os.path.normcase(str(root)) + os.sep

    def note(path, folder="."):
        with contextlib.suppress(TypeError, ValueError, OSError):
            path = os.path.abspath(os.path.join(folder, os.fsdecode(path)))
            if os.path.normcase(path).startswith(inside) and os.path.isfile(path):
                seen.add(path[len(inside):].replace("\\", "/"))

    def hook(event, given):
        if event == "open" and not isinstance(given[0], int):
            note(given[0])
        elif event == "subprocess.Popen":  # Windows tells it as one line
            for one in map("".join, re.findall(r'"([^"]*)"|(\S+)', given[1])) if isinstance(given[1], str) else given[1]:
                note(one, given[2] or ".")
    sys.addaudithook(hook)
    return seen


def without_it():
    """Sets that get the tests that would do something else with the game, from now on: each one that is skipped for want of it, or its class if none of it could begin, those of them that only wait
    until no game runs, each one that looks for it and finds none, and those that need our packages -> (these four, and what to call when it is looked for)"""
    skipped, later, looked, packed, now, run, skip = set(), set(), set(), set(), [], unittest.TestCase.run, unittest.TestResult.addSkip

    def name(test):
        found = re.search(r"\b__main__\.(\w+(?:\.\w+)?)", test.id())
        return found[1] if found else test.id()

    def runs(test, result=None):
        now.append(name(test))
        try:
            return run(test, result)
        finally:
            now.pop()

    def is_skipped(result, test, why):
        if re.search(r"\bgame", why):
            skipped.add(name(test))
        if LATER.search(why):
            later.add(name(test))
        if PACKED.search(why):
            packed.add(name(test))
        skip(result, test, why)
    unittest.TestCase.run, unittest.TestResult.addSkip = runs, is_skipped
    return skipped, later, looked, packed, lambda: looked.update(now[-1:])


def unnamed(root, file, seen):
    """Those of them that git knows, and that a job which runs this file doesn't name"""
    workflow = root / what_changed.WORKFLOWS / "checks.yml"
    if not workflow.is_file():
        return []
    text = workflow.read_text("utf-8")
    known = what_changed.plan(text)
    lists = [those for job in what_changed.run_by(text, file) if what_changed.ALL not in (those := known.covers.get(job, [what_changed.ALL]))]
    left = sorted(path for path in seen if not what_changed.covered(path, known.all_when) and not all(what_changed.covered(path, those) for those in lists))
    if not left:
        return []
    done = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, text=True, encoding="utf-8", creationflags=NO_WINDOW)
    ours = {*done.stdout.split("\0")}  # all of them: a test opens hundreds of files of Python itself, too many for the line of a command
    return [path for path in left if path in ours]


def main(root, system, file, names):
    here = (Path(sys.prefix).parent / "aurora_mcp").resolve()
    folders = [root / "aurora_mcp", (root / file).parent]
    # what isn't in that folder must be missing there, too, and not come from the one that this Python belongs to
    sys.path[:] = [*map(str, folders), *(path for path in sys.path if Path(path).resolve() not in (here, Path(__file__).resolve().parent))]
    os.environ.setdefault("AURORA_TURN", "1")  # as within a turn: a test never waits in the line for heavy work
    os.environ["AURORA_STUDY"] = "none"  # as all_tests.py does it
    skipped, later, looked, packed, missed = without_it()
    if system != "here":
        forget()
        import find_game  # noqa: F401  it looks for the game, and tells the others by the environment
        forget()
    if system == "plain":
        begin = without_packages()
    elif system != "here":
        from nwn import environ
        environ.get_install_directory = only_if_told(environ.get_install_directory, missed, "NWN_ROOT")
        environ.get_user_directory = only_if_told(environ.get_user_directory, lambda: None, "NWN_HOME", "NWN_USER_DIRECTORY")
    if system == "linux":
        os.environ["WINEPREFIX"] = "Z:/home/runner/.wine"
        shutil.which = lambda *_, **__: None  # Wine finds no program of Linux by its name: neither node nor git
        import outside
        outside.here, outside.which = lambda: True, lambda *programs: f"/usr/bin/{programs[0]}"
    sys.argv, seen, end = [file, *names], opened(root), 0
    with nobody() if system == "here" else short_folder() if system == "windows" else contextlib.nullcontext():
        try:
            runpy.run_path(str(root / file), run_name="__main__")
        except SystemExit as done:  # so unittest ends
            end = done.code
    wrong = []
    if left := unnamed(root, file, seen):
        wrong.append(f"opens files that the lines covers of its jobs don't name in .github/workflows/checks.yml: {' '.join(left)}")
    if system == "plain" and packed:
        subprocess.Popen.__init__ = begin
        wrong += asked_again(root, file, sorted(packed))
    if system == "here":
        if later:
            print(f"later: {' '.join(sorted(later))}", file=sys.stderr)
        if skipped - later:
            wrong.append(f"skips tests although the game is here, so nobody runs them at all: {' '.join(sorted(skipped - later))}")
    elif need := {**dict.fromkeys(sorted(skipped)), **dict.fromkeys(sorted(looked))}:
        print(f"needs the game: {' '.join(need)}", file=sys.stderr)
    sys.exit("\n".join(f"FAIL: {file} {one}" for one in wrong) or end)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3], sys.argv[4:])
