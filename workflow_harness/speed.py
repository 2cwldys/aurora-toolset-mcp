"""Is anything slower? Two versions are measured on the same computer, in turns, by what people wait for: a hall, a cave, a person, a thing, from a wish to its preview, and making it after the yes.

    compare [--base COMMIT] [--rounds 5] [--out FILE]   the code of that commit and the one that lies here, and a table of both. --out: all numbers, so that they can be compared later
    round FOLDER GAME                                   what compare starts: measures the code of one folder once
On your own computer, in its turn: runtime\\python.exe workflow_harness\\harness.py speed

All of it goes through the tools that an agent calls, in a small made-up game (aurora_mcp/test_smallgame.py) and in a module on paper (paper.py). So it needs neither the installed game nor the toolset, and
runs on GitHub, where the numbers count: there nothing else runs beside it. Slower is what takes 30 % and 50 ms longer in the middle of all rounds, and does so again in ten more. A good reason for that
stands in a line of its own in the message of the commit:    Slower: the lamps of a room cast shadows now"""
import argparse
import asyncio
import contextlib
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import run_page  # noqa: E402  (beside this file)
import what_changed  # noqa: E402

MORE, LONGER = 0.30, 0.05  # slower is what takes so much more of its time, and so many seconds more
ROUNDS, AGAIN = 5, 10
TOLD_ONLY = True  # until the first ten pushes have shown how much the numbers jump by themselves. Then it can be red
SAYS = re.compile(r"^Slower:\s*(\S.*)$", re.M | re.I)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
HALL = dict(tileset="tkeep", width=8, height=8, rooms="a royal dining hall for a king")
KING = "King Aldric: an old king with a white beard in a crimson robe, sits on the throne"
GOBLET = dict(what="a golden goblet with a red gem", next_to="King Aldric")


class Step(NamedTuple):
    name: str
    says: str      # what the table calls it
    calls: tuple   # (tool, {value}) of each call that belongs to it. "yes" is the user's yes
    needs: tuple = ()  # the steps before it that must have been done


START, TEXTS = "start", "texts"
AT_ONCE = (
    Step("hall", "A hall: planned, furnished and made", (("new_area", dict(name="Royal Hall", **HALL)),)),
    Step("next hall", "The next hall", (("new_area", dict(name="Second Hall", **HALL)),), ("hall",)),
    Step("cave", "A winding cave with a lake", (("new_area", dict(name="Wet Cave", tileset="tkeep", width=12, height=12, rooms="a winding cave with a lake, a chamber at its end")),)),
    Step("person", "A person from a sentence", (("make_person", dict(who=KING, area="Royal Hall")),), ("hall",)),
    Step("thing", "A thing from a sentence, with its model and its picture", (("make_thing", dict(name="Goblet of Aldric", area="Royal Hall", **GOBLET)),), ("hall", "person")),
    Step("look", "The preview of an area", (("preview", dict(what="Royal Hall")),), ("hall", "person", "thing")))
SHOWN_FIRST = (
    Step("wish", "From a wish to its preview: a hall, its king and his goblet", (("new_area", dict(name="Royal Hall", **HALL)), ("make_person", dict(who=KING, area="Royal Hall")), ("make_thing", dict(name="Goblet of Aldric", area="Royal Hall", **GOBLET)))),
    Step("yes", "Making all of it after the yes", (("yes", {}),), ("wish",)))
SAID = {START: "The server starts, until it can be asked for something"} | {step.name: step.says for step in (*AT_ONCE, *SHOWN_FIRST)}


# ---- one round, in a program of its own ----------------------------------------------------------
def measured(folder, game, only=(), born=0.0):
    """With the code of that folder -> {"seconds": {step: seconds}, "failed": {step: what it said}, "texts": {"all": characters, tool: characters}}. game: the .zip with the small game"""
    here = (Path(sys.prefix).parent / "aurora_mcp").resolve()  # this Python knows the code beside it, too
    sys.path[:] = [str(folder / "aurora_mcp"), *(path for path in sys.path if Path(path).resolve() != here)]
    out = {"seconds": {}, "failed": {}, "texts": {}}
    import aurora_mcp
    import shelf
    if not shelf.SHELF:
        shelf.load()
    tools = asyncio.run(aurora_mcp.mcp.list_tools())
    out["seconds"][START] = time.time() - born
    out["texts"] = {tool.name: len(tool.description) + len(json.dumps(tool.input_schema, separators=(",", ":"))) for tool in tools}
    try:
        import paper
    except ImportError:  # that version was made before there were modules on paper
        return out
    with zipfile.ZipFile(game) as file:
        files = {name: file.read(name) for name in file.namelist()}
    world = paper.World(files, {int(number): words for number, words in json.loads(files.pop("texts.json")).items()})
    wanted = {name for step in (*AT_ONCE, *SHOWN_FIRST) if not only or step.name in only for name in (step.name, *step.needs)}
    for steps, looks_first in ((AT_ONCE, False), (SHOWN_FIRST, True)):
        if not wanted & {step.name for step in steps}:
            continue
        with paper.opened(world, looks_first=looks_first) as module:
            for step in steps:
                if step.name not in wanted or not {*step.needs} <= out["seconds"].keys():
                    continue
                began = time.perf_counter()
                try:
                    for tool, values in step.calls:
                        module.yes() if tool == "yes" else module.call(tool, **values)
                    out["seconds"][step.name] = time.perf_counter() - began
                except Exception as err:
                    out["failed"][step.name] = f"{type(err).__name__}: {err}"[:300]
    return out


def play(folder, game, only=()):
    """One round of one version. One that can't even start is told like a step that fails"""
    done = subprocess.run([sys.executable, "-X", "utf8", "-W", "ignore", str(HERE / "speed.py"), "round", str(folder), str(game), *only], capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
                          cwd=folder, creationflags=NO_WINDOW, env={**os.environ, "SPEED_BORN": repr(time.time()), "AURORA_PREVIEW": "address", "AURORA_TURN": "1"})
    if done.returncode:
        return {"seconds": {}, "failed": {START: (done.stderr.strip() or "it said nothing").splitlines()[-1][:300]}, "texts": {}}
    return json.loads(done.stdout.splitlines()[-1])


# ---- both ------------------------------------------------------------------------------------------
def rounds(sides, game, many, only=(), say=print):
    """[{side: what one round gave}]: in the order A B, B A, A B ..., so that neither has the quieter moments"""
    out = []
    for n in range(many):
        order = [*sides] if n % 2 == 0 else [*reversed(sides)]
        out.append({side: play(sides[side], game, only) for side in order})
        say(f"  round {n + 1} of {many}: {', '.join(f'{side} {sum(out[-1][side]['seconds'].values()):.1f} s' for side in sides)}")
    return out


def middle(played, side, step):
    """Its median in seconds, or None if this side can't do it"""
    seconds = [one[side]["seconds"][step] for one in played if step in one[side]["seconds"]]
    return statistics.median(seconds) if len(seconds) == len(played) else None


def slower(played, steps):
    """[step] that takes longer than noise explains"""
    return [step for step in steps if (was := middle(played, "before", step)) and (now := middle(played, "now", step)) and now > was * (1 + MORE) and now - was > LONGER]


def small_game(folder):
    """The made-up game of the tests, once for both sides"""
    sys.path[:0] = [str(ROOT / "aurora_mcp")]
    import test_smallgame
    world = test_smallgame.world()
    path = Path(folder) / "game.zip"
    with zipfile.ZipFile(path, "w") as file:
        for name, data in world.files.items():
            file.writestr(name, data)
        file.writestr("texts.json", json.dumps(world.texts))
    return path


def changed(was, now):
    return "new" if was is None else "" if not was else f"{(now - was) / was * 100:+.0f} %"


def seconds(value):
    return "-" if value is None else f"{value * 1000:.0f} ms" if value < 1 else f"{value:.2f} s"


class Verdict(NamedTuple):
    slow: list    # [step] that is slower in both runs
    broken: dict  # {step: what it said} that worked before and doesn't now
    reasons: list


def both(played):
    """{step: (seconds before, seconds now)} of all that at least one of them can do"""
    numbers = {step: (middle(played, "before", step), middle(played, "now", step)) for step in SAID}
    return {step: pair for step, pair in numbers.items() if pair != (None, None)}


def told(verdict, played, budgets):
    """-> (the answer in one line, the rest for the page of the run)"""
    numbers = both(played)
    row = lambda step: f"{SAID[step]}: {seconds(numbers[step][1])}, was {seconds(numbers[step][0])} ({changed(*numbers[step])})"
    if verdict.broken:
        step, said = next(iter(verdict.broken.items()))
        answer = f"**Something doesn't work any more.** {SAID[step]}: {run_page.clean(said)}"
    elif verdict.slow:
        answer = f"**Yes{', and there is a reason' if verdict.reasons else ''}.** {row(verdict.slow[0])}" + (f", and {len(verdict.slow) - 1} more" if len(verdict.slow) > 1 else "") + (f". {run_page.clean(verdict.reasons[0])}" if verdict.reasons else "")
    else:
        shares = [now / was for was, now in numbers.values() if was and now]
        answer = f"**No.** {len(shares)} things were measured, and in the middle they take {(statistics.median(shares) - 1) * 100:+.0f} % of their time" if shares else "**Nobody can say.** The version before can do none of it"
    mark = lambda step: "**slower**" if step in verdict.slow else "**broken**" if step in verdict.broken else ""
    rows = [(SAID[step], seconds(was), seconds(now), changed(was, now) if now is not None else "", mark(step)) for step, (was, now) in numbers.items()]
    return answer, "\n\n".join(["### Speed", run_page.table(("What people wait for", "before", "now", "", ""), rows), *(f"Slower: {run_page.clean(reason)}" for reason in verdict.reasons),
                                run_page.table(("Characters that each talk pays for", "before", "now", "", "at most"), budgets),
                                f"The middle of {len(played)} rounds of each, in turns, on one computer ({platform.system()}, {os.cpu_count()} processors). Slower is what takes {MORE * 100:.0f} % and {LONGER * 1000:.0f} ms longer, and again in {AGAIN} more rounds."])


def texts(played):
    """Rows for what the tools cost before anything is done. What they may cost stands in the tests"""
    limits = (ROOT / "aurora_mcp/test_harness.py").read_text("utf-8")
    most = [int(re.search(rf"assertLess\({what}\(spent\.values\(\)\), ([\d_]+)", limits)[1].replace("_", "")) for what in ("sum", "max")]
    before, now = (played[0][side]["texts"] for side in ("before", "now"))
    largest = lambda those: max(those, key=those.get, default="")
    return [("The texts of all tools", f"{sum(before.values()):,}", f"{sum(now.values()):,}", f"{sum(now.values()) - sum(before.values()):+,}", f"{most[0]:,}"),
            (f"The longest one, {largest(now)}", f"{max(before.values(), default=0):,}", f"{max(now.values(), default=0):,}", f"{max(now.values(), default=0) - max(before.values(), default=0):+,}", f"{most[1]:,}")]


def takes_time(changed):
    """What of it is measured here: not the tests, the kept results and the guides"""
    return [path for path in changed if re.match(r"(aurora_mcp|vendor)/", path) and not re.search(r"/test_[^/]*\.py$|/kept/|\.md$", path)]


def compare(base, many=ROUNDS, out=None, say=print):
    import harness
    import tests_stay
    base = tests_stay.since(base)
    if not base:
        raise SystemExit("There is no commit to compare with")
    changed = what_changed.changes(base)
    if changed is not None and not takes_time(changed):
        answer = next(idle for job, _, idle in run_page.QUESTIONS if job == "speed")
        run_page.hand_over(answer=answer)
        say(answer)
        return True
    reasons = SAYS.findall(harness.git("log", "--format=%B", f"{base}..HEAD"))
    with harness.as_committed(base) as folder, tempfile.TemporaryDirectory(prefix="speed_") as place:
        game, sides = small_game(place), {"before": folder, "now": ROOT}
        say(f"The code of {base[:7]} and the one that lies here, {many} rounds each:")
        played = rounds(sides, game, many, say=say)
        slow, more = slower(played, SAID), []
        if slow:
            say(f"Once more, whether that is so: {', '.join(slow)}")
            more = rounds(sides, game, AGAIN, slow, say)
            slow = slower(more, slow)
    broken = {step: said for step, said in played[0]["now"]["failed"].items() if middle(played, "before", step) is not None}
    verdict = Verdict(slow, broken, reasons)
    answer, page = told(verdict, played, texts(played))
    if out:
        Path(out).write_text(json.dumps({"commit": harness.git("rev-parse", "HEAD"), "base": base, "when": time.strftime("%Y-%m-%d %H:%M"), "computer": f"{platform.system()}, {os.cpu_count()} processors", "rounds": played, "once more": more, "slow": slow}, indent=1), "utf-8")
    say(f"\n{page}\n\n{answer.replace('**', '')}")
    run_page.hand_over(answer=answer, page=page)
    run_page.point_out("notice", "; ".join(f"{step} {seconds(now)}, was {seconds(was)}" for step, (was, now) in both(played).items()), title="Speed")  # whoever has no key can read this, but no file
    red = bool(broken or slow and not reasons and not TOLD_ONLY)
    if red or slow:
        run_page.point_out("error" if red else "warning", answer.replace("**", ""), title="Is anything slower?")
    return not red


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("compare", "round"))
    parser.add_argument("what", nargs="*")
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--rounds", type=int, default=ROUNDS)
    parser.add_argument("--out")
    args = parser.parse_args()
    if args.do == "round":
        folder, game, *only = args.what
        found = measured(Path(folder).resolve(), game, only, float(os.environ.get("SPEED_BORN") or time.time()))
        print(json.dumps(found))
        return 0
    return 0 if compare(args.base, args.rounds, args.out) else 1


if __name__ == "__main__":
    sys.exit(main())
