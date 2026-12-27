"""Does everything old still come out as it did? The results of fixed wishes are made anew, and whatever was tested before must still be tested.

    check [--base COMMIT]   each old wish that turns out differently now, in words, and each test that is gone since that commit. Red if there is one
                            It also names what somebody wanted to be different, with the reason: whoever reads a pull request sees it at once
    part 1/4 --out FILE     what check starts, as often as the computer has processors: every fourth old wish, and what is different in each, for check to read

Both have a program of their own that does it on your computer, too: aurora_mcp/kept.py and workflow_harness/tests_stay.py. This one asks them for the page of a run on GitHub, and lets each
fault stand at its file. What needs the installed game is left out there, and made by the harness before a push."""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "aurora_mcp")]
import run_page  # noqa: E402
import tests_stay  # noqa: E402

TITLE = "Nothing old breaks"
FEW = 3  # so many differences of one wish stand on the page. The rest is in the log
KEPT = r"runtime\python.exe -X utf8 aurora_mcp\kept.py"


class Other(NamedTuple):
    """An old wish that turns out differently"""
    name: str     # helper/a_well
    words: str    # what it is, for people
    file: str
    apart: list   # what is different, in words


class Wishes(NamedTuple):
    """The kept results of today"""
    made: int     # how many could be made here
    other: list   # [Other]
    left: int     # how many need the installed game
    looks: str = ""  # what was done about how their previews look, in a sentence


def apart(some, draws, side):
    """[what is different in each of these]. side: so many programs share them, and each does one after the other. One program used only one of the four processors at GitHub, for six minutes"""
    import kept
    if side < 2:
        yield from (kept.compared(case, draws=draws) for case in some)
        return
    with tempfile.TemporaryDirectory(prefix="wishes_", ignore_cleanup_errors=True) as folder:
        files = [Path(folder) / f"{n}.json" for n in range(side)]
        started = [subprocess.Popen([sys.executable, "-X", "utf8", __file__, "part", f"{n + 1}/{side}", "--out", str(file)], stdin=subprocess.DEVNULL, stdout=log, stderr=log, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                   for n, file in enumerate(files) for log in [file.with_suffix(".txt").open("wb")]]
        ends = [one.wait() for one in started]
        found = {}
        for file, end in zip(files, ends, strict=True):
            if end or not file.is_file():
                raise RuntimeError(f"A part of the old wishes could not be made:\n{file.with_suffix('.txt').read_text('utf-8', 'replace')[-3000:]}")
            found |= json.loads(file.read_text("utf-8"))
        yield from (found[case.name] for case in some)  # one that nobody made is an error, too


def part(which, out):
    """What one of these programs does"""
    import kept
    import looks
    (n, many), draws = map(int, which.split("/")), looks.can_be_drawn()
    some = kept.chosen(only="without")[0][n - 1::many]
    Path(out).write_text(json.dumps(dict(zip([case.name for case in some], apart(some, draws, 1), strict=True))), "utf-8")
    return True


def wishes(say=print, side=1):
    """Makes them anew, as kept.py check does"""
    import kept
    import looks
    some, _ = kept.chosen(only="without")
    out, draws, previews = [], looks.can_be_drawn(), sum(len(case.drawn) for case in some)
    for case, words in zip(some, apart(some, draws, min(side, len(some))), strict=True):
        say(f"  {'RED  ' if words else 'green'} {case.name}")
        if words:
            out.append(Other(case.name, case.words, case.path.relative_to(ROOT).as_posix(), words))
            say(kept.red(case, words))
    return Wishes(len(some), out, sum(case.world == kept.INSTALLED for case in kept.cases()), "" if not previews else f"How {previews} of their previews look was measured, too." if draws else
                  f"How {previews} of their previews look was left out: no browser here draws unseen.")


def wanted(base):
    """[(name, what it is, why)] of the old wishes that turn out differently since that commit because somebody wanted it"""
    out, result = [], lambda text: (re.findall(r"^drawn: (.+)$", text.partition("\n---\n")[0], re.M), text.partition("\n---\n")[2])
    git = lambda *args: tests_stay.git(*args).decode("utf-8", "replace")
    for path in filter(None, git("diff", "--name-only", "--no-renames", "--diff-filter=M", "-z", base, "HEAD").split("\0")):
        if re.search(r"^aurora_mcp/.*/?kept/.*\.txt$", path):
            now, before = (git("show", f"{commit}:{path}") for commit in ("HEAD", base))
            if result(now) != result(before) and (why := re.findall(r"^accepted: [^:]+: (.+)$", now, re.M)):
                out.append((next(tests_stay.in_case(now, path)).name, " ".join(re.findall(r"^# *(.+)$", now.partition("\n---\n")[0], re.M)), why[-1]))
    return out


def told(made, liked, now, before, gone, bare):
    """-> (the answer in one line, the rest for the page of the run)"""
    clean, count = run_page.clean, lambda many, one, more: f"{many:,} {one if many == 1 else more}"
    red = [f'"{one.words}" turns out differently now' for one in made.other] + gone + [f"{one} changes code without a test" for one in bare]
    good = f"{count(made.made, 'old wish comes', 'old wishes come')} out as before, and {count(before, 'test is', 'tests are')} still there"
    if red:
        answer = f"**No.** {clean(red[0])}" + (f" (and {len(red) - 1} more, see below)" if len(red) > 1 else "")
    elif liked:
        answer = f"**Yes, except for what somebody wanted.** {clean(f'"{liked[0][1]}" is another one now: {liked[0][2]}')}" + (f" (and {len(liked) - 1} more, see below)" if len(liked) > 1 else "")
    else:
        answer = f"**Yes.** {good}"
    parts = [f"### {TITLE}"]
    if made.other:
        parts += [run_page.table(("Old wish", "What is different now"), [(f"{clean(one.words)}<br>({clean(one.name)})", "<br>".join([*map(clean, one.apart[:FEW]), *([f"and {len(one.apart) - FEW} more"] if len(one.apart) > FEW else [])]))
                                                                         for one in made.other]),
                  "Nobody wanted that? Then your change does more than it should: mend it. **Is it wanted?** On your computer, the first line shows both side by side, and the second keeps the new one, with your reason. "
                  "Then commit the file that it changes, too.",
                  "\n".join(["```", *(line for one in made.other for line in (f"{KEPT} look {clean(one.name)}", f'{KEPT} accept {clean(one.name)} "why it is right like this"')), "```"])]
    if liked:
        parts.append(run_page.table(("Old wish that is another one now", "Because"), [(f"{clean(words)}<br>({clean(name)})", clean(why)) for name, words, why in liked]))
    if gone:
        parts += ["\n".join(["What works already loses its test:", "", *(f"- {clean(one)}" for one in gone)]), "Put it back, or say in a commit message why, on a line of its own: `Tests: test_name is gone, because ...`"]
    if bare:
        parts += ["\n".join(["Code was changed without a test:", "", *(f"- {clean(one)}" for one in bare)]), "Add one that fails without the change, or say why there is none: `Tests: none, because ...`"]
    parts.append(f"{count(made.made, 'old wish was', 'old wishes were')} made anew. {f'{made.looks} ' if made.looks else ''}{count(len(now), 'test', 'tests')} now, {before:,} before."
                 + (f" {count(made.left, 'more wish needs', 'more wishes need')} the installed game: before each push, a computer that has it makes them." if made.left else ""))
    return answer, "\n\n".join(parts)


def check(base="", say=print):
    made = wishes(say, os.cpu_count() or 1 if os.environ.get("GITHUB_ACTIONS") else 1)  # elsewhere somebody works at the computer
    now, before, gone, bare = tests_stay.look(base)
    since = tests_stay.since(base)
    answer, page = told(made, wanted(since) if since else [], now, before, gone, bare)
    for one in made.other:
        run_page.point_out("error", "\n".join([f'"{one.words}" turns out differently now:', *one.apart[:12], f'Nobody wanted that? Mend it. It is wanted? {KEPT} accept {one.name} "why it is right like this"']), one.file, TITLE)
    for one in gone:
        run_page.point_out("error", f"{one}. Put it back, or say in a commit message why: Tests: test_name is gone, because ...", re.search(r"\((.+?)\)", one)[1], TITLE)
    for one in bare:
        run_page.point_out("error", f"{one} changes code without a test. Add one, or say why there is none: Tests: none, because ...", title=TITLE)
    run_page.hand_over(answer=answer, page=page)
    say(f"\n{answer.replace('**', '')}")
    return not (made.other or gone or bare)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("check", "part"))
    parser.add_argument("which", nargs="?", default="1/1")
    parser.add_argument("--out", default="")
    parser.add_argument("--base", default="", help="the commit to compare with")
    args = parser.parse_args()
    return 0 if (part(args.which, args.out) if args.what == "part" else check(args.base)) else 1


if __name__ == "__main__":
    sys.exit(main())
