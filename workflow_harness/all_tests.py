"""Runs all tests of this project, several files at the same time where the computer has room for it. test.cmd and linux/aurora.sh begin here, so Windows, Linux and GitHub run the same ones, and a
new file with tests is found by itself.

    all_tests.py            all of them, also after one that failed. On GitHub with all that its computer has, elsewhere as one of the big tasks of limits.ini
    all_tests.py NAME ...   only these of aurora_mcp/test_harness.py, such as Tests.test_transitions
    all_tests.py aurora_mcp/test_page.py  all of this file. What failed stands on the public page of a run at GitHub
    all_tests.py --part 1/6 a sixth of them: on GitHub several computers share them, and each needs about as long as the others
    all_tests.py --part 1/3 toolset/test_by_hand.py  one of the parts of a long file (harness.PARTS)"""
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the bundled Python doesn't look there by itself
import harness  # noqa: E402
import run_page  # noqa: E402
import turns  # noqa: E402  harness.py knows where it lies

# GitHub has jobs of their own for these: {file: the workflow with that job}. Once more here, the browser stood beside the two longest other files, and all three were cut off after 900 seconds
APART = {"workflow_harness/test_docs.py": "checks.yml", "toolset/test_by_hand.py": "previewer.yml", "aurora_mcp/test_page.py": "previewer.yml"}
MOST = 900  # seconds for one file: under Wine they take a while
USUAL = 6    # seconds that a file takes that isn't named here
SLOW = 25    # from so many on it is named
# So many letters of the beginning and of the end of what failed stand on the page of a run: GitHub cuts a message off after about 4096. In red runs the reason began before letter 1100, or it stood
# at the end: an error deep in Python takes 900 there, and what a browser says with its calls 1260 (test_by_hand.py: seen)
ENDS = 1600, 2100
# As harness.py check measured them on 2026-12-27. Roughly is enough: they begin first, and each computer gets about as many seconds. When that is no longer so, harness.py check says it, and what belongs here
SECONDS = {"aurora_mcp/test_kept.py": 249, "aurora_mcp/libraries/sculpting/test_sculpting.py": 166, "aurora_mcp/test_layers.py": 142, "aurora_mcp/test_rehearsal.py": 133,
           "aurora_mcp/test_page.py": 109, "aurora_mcp/libraries/music/test_music.py": 99, "aurora_mcp/test_shelf.py": 135, "aurora_mcp/test_trips.py": 131,
           "aurora_mcp/libraries/people/test_people.py": 94, "aurora_mcp/libraries/encounters/test_foes.py": 88, "aurora_mcp/libraries/life/test_life.py": 79,
           "toolset/test_by_hand.py": 150, "aurora_mcp/test_guests.py": 98, "aurora_mcp/libraries/pictures/test_carved.py": 72, "aurora_mcp/libraries/tilesets/test_tilesets.py": 70,
           "aurora_mcp/test_panels.py": 99, "aurora_mcp/libraries/things/test_things.py": 62, "aurora_mcp/test_preview.py": 58, "aurora_mcp/libraries/rooms/test_furnishing.py": 54,
           "local_agent/test_agent.py": 48, "aurora_mcp/libraries/rooms/test_insides.py": 47, "aurora_mcp/test_held.py": 43, "aurora_mcp/libraries/life/test_responding.py": 40,
           "aurora_mcp/libraries/rarities/test_rarities.py": 48, "aurora_mcp/libraries/doors/test_doors.py": 42, "aurora_mcp/libraries/skies/test_skies.py": 37, "aurora_mcp/libraries/campaigns/test_quests.py": 36, "aurora_mcp/test_harness.py": 35,
           "aurora_mcp/libraries/pictures/test_modeled.py": 33, "aurora_mcp/libraries/bodies/test_races.py": 32, "aurora_mcp/libraries/writs/test_writs.py": 32, "aurora_mcp/test_sheets.py": 31,
           "aurora_mcp/libraries/equipment/test_armory.py": 30, "workflow_harness/test_wiki.py": 29, "aurora_mcp/libraries/equipment/test_outfits.py": 29,
           "aurora_mcp/test_ownscripts.py": 28, "aurora_mcp/test_roomsense.py": 27, "aurora_mcp/test_whole.py": 27, "aurora_mcp/libraries/levels/test_newcomers.py": 26,
           "aurora_mcp/test_roundtrip.py": 26, "aurora_mcp/test_switcher.py": 26, "aurora_mcp/test_without_toolset.py": 26}


def parts(folder, github):
    """A harness.Check for each file with tests. The longest ones are cut into parts, each test is in one of them"""
    python = [sys.executable, "-W", "ignore"]  # not in the mode that reads each file as UTF-8, for a user has none either
    apart = APART if github else ()
    files = [file for file in harness.test_files(folder) if file not in harness.PARTS and file not in apart]
    draws = lambda file: "browser.on_windows()" in (folder / file).read_text("utf-8")
    return [*(harness.Check(name, [*python, file, *some], folder, draws=draws(file)) for file in harness.PARTS if file not in apart for name, some in harness.in_parts(folder, file)),
            *(harness.Check(file, [*python, file], folder, draws=draws(file)) for file in sorted(files, key=lambda file: (-SECONDS.get(file, 0), -(folder / file).stat().st_size)))]


def portion(every, words):
    """What one of several computers does of them: "1/3" is the first of three. The longest are given out first, each to the one who has the least to do so far. All of them reckon the same, so
    each test has its computer"""
    said = re.fullmatch(r"(\d+)/(\d+)", words)
    if not said or not 1 <= int(said[1]) <= int(said[2]):
        raise SystemExit(f"--part takes a share such as 1/2, not {words!r}")
    shares = [[] for _ in range(int(said[2]))]
    long = [sum(map(seconds, some)) for some in shares]
    for one in sorted(every, key=lambda one: (not one.draws, -seconds(one))):
        least = min(range(len(long)), key=lambda n: (sum(other.draws for other in shares[n]) if one.draws else 0, long[n]))  # a browser on each, and not two of them on one
        shares[least].append(one)
        long[least] += seconds(one)
    return shares[int(said[1]) - 1]


def uneven(took, many=6, folder=harness.ROOT):
    """What to say if the computers on GitHub no longer get about as much to do each -> [lines]. took: {name of a harness.Check: seconds that it took}"""
    every = parts(folder, github=True)
    if sum(one.name in took for one in every) < 0.8 * len(every):
        return []  # only what was changed ran, and that says nothing about the whole
    long = [round(sum(took.get(one.name, seconds(one)) for one in portion(every, f"{n + 1}/{many}"))) for n in range(many)]
    if max(long) <= 1.25 * sum(long) / many:
        return []
    files = {}
    for one in every:
        files.setdefault(one.command[3], []).append(took.get(one.name, 0))
    slow = {file: round(sum(some) / len(some)) for file, some in files.items() if sum(some) / len(some) >= SLOW}
    return [f"The computers on GitHub that share the tests would need {', '.join(map(str, long))} seconds: one of them may be cut off. This belongs into all_tests.py now:",
            f"SECONDS = {{{', '.join(f'{file!r}: {most}' for file, most in sorted(slow.items(), key=lambda row: -row[1]))}}}".replace("'", '"')]


def seconds(one):
    """About how long this harness.Check takes. "test_kept 2/3" is a part of a file"""
    return next((many for file, many in SECONDS.items() if one.name == file or re.fullmatch(rf"{Path(file).stem} \d+/\d+", one.name)), USUAL)


def both_ends(text):
    """What of it stands on the page of a run, and how much is left out: the beginning of the first failure and the end. Before a failure are only dots and what the tools said"""
    text = text.strip()
    if len(text) <= sum(ENDS):
        return text
    first = found.start() if (found := harness.FAILED.search(text)) else 0
    before, rest = f"... {first} letters before it are left out ...\n\n" if first else "", text[first:]
    if (lost := len(rest) - sum(ENDS)) > 0:
        rest = f"{rest[:ENDS[0]]}\n\n... {lost} letters are left out here ...\n\n{rest[-ENDS[1]:]}"
    return before + rest


def told(command, folder, file, say=print):
    """Runs one file and says all of it line by line. Each test that failed stands on the public page of the run, too -> its exit code"""
    lines = []
    with subprocess.Popen(command, cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=os.environ | {"PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}) as run:
        for line in run.stdout:
            lines.append(line.decode("utf-8", "replace").rstrip())
            say(lines[-1])
    if run.returncode:
        text = "\n".join(lines)
        for one in [part for part in re.split(r"(?m)^=+$", text) if harness.FAILED.search(part)][:8] or [text]:
            run_page.point_out("error", both_ends(one), title=(harness.FAILED.search(one) or [file])[0].split("(")[0].strip())
    return run.returncode


def main(names, folder=harness.ROOT, say=print):
    mine = names[1] if names[:1] == ["--part"] and len(names) == 2 else ""
    if names[:1] == ["--part"] and len(names) == 3 and names[2] in harness.PARTS:  # one of the parts of one long file, where nothing else is to run
        here = {name.split()[-1]: some for name, some in harness.in_parts(folder, names[2])}
        if names[1] not in here:
            raise SystemExit(f"{names[2]} has the parts {', '.join(here)}, not {names[1]!r}")
        return told([sys.executable, "-W", "ignore", names[2], *here[names[1]]], folder, names[2], say)
    if len(names) == 1 and names[0].endswith(".py") and (folder / names[0]).is_file():
        return told([sys.executable, "-W", "ignore", names[0]], folder, names[0].replace("\\", "/"), say)
    if names and not mine:
        return subprocess.run([sys.executable, harness.LONG, *names], cwd=folder).returncode
    github = bool(os.environ.get("GITHUB_ACTIONS"))
    every = portion(parts(folder, github), mine or "1/1")
    os.environ["PYTHONIOENCODING"] = "utf-8"  # what they print goes into a file
    os.environ["AURORA_STUDY"] = "none"  # only test_docs.py looks at the study pages, so whoever writes one waits for no other test
    if github:
        bad = harness.run_all(every, os.cpu_count() or 2, say, MOST, browsers=1)  # they have no graphics card
    else:
        with turns.turn(turns.BIG, "all tests", say):
            share = turns.limits(turns.BIG).percent
            turns.cap(None, share)
            bad = harness.run_all(every, max(1, min(8, round((os.cpu_count() or 4) * (share or 50) / 100))), say, MOST)
    bad = sorted(bad, key=lambda pair: pair[0].name)  # and not by who was ready first, which is another one on each computer
    for one, text in bad:
        say(f"\n== {one.name}\n{text}")
        run_page.point_out("error", both_ends(text), title=one.name)  # only who has an account there can read what a job has printed
    say(f"\n{len(bad)} of {len(every)} are RED: {', '.join(one.name for one, _ in bad)}" if bad else f"\nAll {len(every)} are green.")
    return int(bool(bad))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    raise SystemExit(main(sys.argv[1:]))
