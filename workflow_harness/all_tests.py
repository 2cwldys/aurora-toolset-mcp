"""Runs all tests of this project, several files at the same time where the computer has room for it. test.cmd and linux/aurora.sh begin here, so Windows, Linux and GitHub run the same ones, and a
new file with tests is found by itself.

    all_tests.py            all of them, also after one that failed. On GitHub with all that its computer has, elsewhere as one of the big tasks of limits.ini
    all_tests.py NAME ...   only these of aurora_mcp/test_harness.py, such as Tests.test_transitions
    all_tests.py --part 1/3 a third of them: on GitHub several computers share them, and each needs about as long as the others"""
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the bundled Python doesn't look there by itself
import harness  # noqa: E402
import turns  # noqa: E402  harness.py knows where it lies

APART = "workflow_harness/test_docs.py"  # GitHub has a job of its own for the docs
MOST = 900  # seconds for one file: under Wine they take a while
USUAL = 6    # seconds that a file takes that isn't named here
SECONDS = {"aurora_mcp/test_kept.py": 110, "aurora_mcp/test_trips.py": 116, "aurora_mcp/test_layers.py": 113, "aurora_mcp/test_rehearsal.py": 94, "aurora_mcp/test_guests.py": 88,
           "aurora_mcp/libraries/equipment/test_armory.py": 79, "aurora_mcp/libraries/sculpting/test_sculpting.py": 67, "aurora_mcp/libraries/life/test_life.py": 60,
           "workflow_harness/test_wiki.py": 53, "aurora_mcp/test_page.py": 49, "aurora_mcp/libraries/levels/test_newcomers.py": 39, "aurora_mcp/libraries/rooms/test_furnishing.py": 37,
           "aurora_mcp/libraries/life/test_responding.py": 35, "aurora_mcp/libraries/rooms/test_insides.py": 31, "aurora_mcp/test_harness.py": 30, "workflow_harness/test_workflow_harness.py": 29,
           "aurora_mcp/libraries/skies/test_skies.py": 29, "aurora_mcp/libraries/pictures/test_carved.py": 28, "aurora_mcp/libraries/pictures/test_modeled.py": 28,
           "aurora_mcp/libraries/equipment/test_robes.py": 28}  # as harness.py check has measured them. Roughly is enough: they begin first, and each computer gets about as many seconds


def parts(folder, github):
    """A harness.Check for each file with tests. The longest ones are cut into parts, each test is in one of them"""
    python = [sys.executable, "-W", "ignore"]  # not in the mode that reads each file as UTF-8, for a user has none either
    files = [file for file in harness.test_files(folder) if file not in harness.PARTS and not (github and file == APART)]
    return [*(harness.Check(name, [*python, file, *some], folder) for file in harness.PARTS for name, some in harness.in_parts(folder, file)),
            *(harness.Check(file, [*python, file], folder) for file in sorted(files, key=lambda file: (-SECONDS.get(file, 0), -(folder / file).stat().st_size)))]


def portion(every, words):
    """What one of several computers does of them: "1/3" is the first of three. The longest are given out first, each to the one who has the least to do so far. All of them reckon the same, so
    each test has its computer"""
    said = re.fullmatch(r"(\d+)/(\d+)", words)
    if not said or not 1 <= int(said[1]) <= int(said[2]):
        raise SystemExit(f"--part takes a share such as 1/2, not {words!r}")
    shares = [[] for _ in range(int(said[2]))]
    long = [sum(map(seconds, some)) for some in shares]
    for one in sorted(every, key=lambda one: -seconds(one)):
        least = long.index(min(long))
        shares[least].append(one)
        long[least] += seconds(one)
    return shares[int(said[1]) - 1]


def seconds(one):
    """About how long this harness.Check takes. "test_kept 2/3" is a part of a file"""
    return next((many for file, many in SECONDS.items() if one.name == file or re.fullmatch(rf"{Path(file).stem} \d+/\d+", one.name)), USUAL)


def main(names, folder=harness.ROOT, say=print):
    mine = names[1] if names[:1] == ["--part"] and len(names) == 2 else ""
    if names and not mine:
        return subprocess.run([sys.executable, harness.LONG, *names], cwd=folder).returncode
    github = bool(os.environ.get("GITHUB_ACTIONS"))
    every = portion(parts(folder, github), mine or "1/1")
    os.environ["PYTHONIOENCODING"] = "utf-8"  # what they print goes into a file
    os.environ["AURORA_STUDY"] = "none"  # only test_docs.py looks at the study pages, so whoever writes one waits for no other test
    if github:
        bad = harness.run_all(every, os.cpu_count() or 2, say, MOST)
    else:
        with turns.turn(turns.BIG, "all tests", say):
            share = turns.limits(turns.BIG).percent
            turns.cap(None, share)
            bad = harness.run_all(every, max(1, min(8, round((os.cpu_count() or 4) * (share or 50) / 100))), say, MOST)
    for one, text in bad:
        say(f"\n== {one.name}\n{text}")
    say(f"\n{len(bad)} of {len(every)} are RED: {', '.join(one.name for one, _ in bad)}" if bad else f"\nAll {len(every)} are green.")
    return int(bool(bad))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    raise SystemExit(main(sys.argv[1:]))
