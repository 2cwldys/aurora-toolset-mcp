"""Runs all tests of this project, several files at the same time where the computer has room for it. test.cmd and linux/aurora.sh begin here, so Windows, Linux and GitHub run the same ones, and a
new file with tests is found by itself.

    all_tests.py            all of them, also after one that failed. On GitHub with all that its computer has, elsewhere as one of the big tasks of limits.ini
    all_tests.py NAME ...   only these of aurora_mcp/test_harness.py, such as Tests.test_transitions
    all_tests.py --part 1/2 every second file: on GitHub two computers share them, and each needs half the time"""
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
SLOW = ("aurora_mcp/test_rehearsal.py", "aurora_mcp/libraries/life/test_life.py")  # these begin right after those in parts, so that nobody waits for one of them in the end


def parts(folder, github):
    """A harness.Check for each file with tests. The longest ones are cut into parts, each test is in one of them"""
    python = [sys.executable, "-W", "ignore"]  # not in the mode that reads each file as UTF-8, for a user has none either
    files = [file for file in harness.test_files(folder) if file not in harness.PARTS and not (github and file == APART)]
    return [*(harness.Check(name, [*python, file, *some], folder) for file in harness.PARTS for name, some in harness.in_parts(folder, file)),
            *(harness.Check(file, [*python, file], folder) for file in sorted(files, key=lambda file: (file not in SLOW, -(folder / file).stat().st_size)))]


def portion(every, words):
    """What one of several computers does of them: "1/2" is every second one. The longest stand first, so each of them gets as many of those"""
    said = re.fullmatch(r"(\d+)/(\d+)", words)
    if not said or not 1 <= int(said[1]) <= int(said[2]):
        raise SystemExit(f"--part takes a share such as 1/2, not {words!r}")
    return every[int(said[1]) - 1::int(said[2])]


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
