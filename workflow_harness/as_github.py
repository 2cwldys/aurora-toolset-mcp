"""Runs a test file as GitHub's computers do: as_github.py FOLDER windows|linux FILE [names of tests]
Always without the game, wherever it is installed here. linux: file names and Node.js as the server has them there, where it runs through Wine.
It is red, too, if a test opens a file of the project that isn't in the line "covers" of its job: when that file changes, GitHub would skip the test (what_changed.py)."""
import contextlib
import os
import re
import runpy
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import what_changed  # noqa: E402  (beside this file)

sys.modules.pop("what_changed")  # its own test takes the one of the folder that is looked at

GAME = ("NWN_ROOT", "NWN_HOME", "NWN_USER_DIRECTORY")


def only_if_told(real, *told):
    """The game is found only where a test itself says that it is"""
    def find(*args, **kwargs):
        if any(os.environ.get(name) for name in told):
            return real(*args, **kwargs)
        raise FileNotFoundError(f"Could not locate NWN; try setting {told[0]}")
    find.cache_clear = getattr(real, "cache_clear", lambda: None)  # a test that says another folder wants to forget the one before
    return find


def forget():
    for name in GAME:
        os.environ.pop(name, None)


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
    done = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, text=True, encoding="utf-8", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    ours = {*done.stdout.split("\0")}  # all of them: a test opens hundreds of files of Python itself, too many for the line of a command
    return [path for path in left if path in ours]


def main(root, system, file, names):
    here = (Path(sys.prefix).parent / "aurora_mcp").resolve()
    folders = [root / "aurora_mcp", (root / file).parent]
    # what isn't in that folder must be missing there, too, and not come from the one that this Python belongs to
    sys.path[:] = [*map(str, folders), *(path for path in sys.path if Path(path).resolve() not in (here, Path(__file__).resolve().parent))]
    os.environ.setdefault("AURORA_TURN", "1")  # as within a turn: a test never waits in the line for heavy work
    forget()
    import find_game  # noqa: F401  it looks for the game, and tells the others by the environment
    forget()
    from nwn import environ
    environ.get_install_directory = only_if_told(environ.get_install_directory, "NWN_ROOT")
    environ.get_user_directory = only_if_told(environ.get_user_directory, "NWN_HOME", "NWN_USER_DIRECTORY")
    if system == "linux":
        os.environ["WINEPREFIX"] = "Z:/home/runner/.wine"
        import outside
        outside.here, outside.which = lambda: True, lambda *programs: f"/usr/bin/{programs[0]}"
    sys.argv, seen = [file, *names], opened(root)
    try:
        runpy.run_path(str(root / file), run_name="__main__")
    finally:
        if left := unnamed(root, file, seen):
            print(f"FAIL: {file} opens files that the lines covers of its jobs don't name in .github/workflows/checks.yml: {' '.join(left)}", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3], sys.argv[4:])
