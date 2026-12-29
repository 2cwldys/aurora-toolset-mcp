"""Does it keep the rule? The engine works without any library, and each library is whole, in a folder of its own. "Engine and libraries" in docs/DEVELOPING.md says why.

    check [--base COMMIT]   each fault: in which file, what is wrong, and what to do. Red if there is one
                            With a base it also says whose the files are that changed since then, and what would be better in a pull request of its own. That is only advice, and never red

The rule itself stands in aurora_mcp/shelving.py. The tests ask the same, and so does `shelf.py check NAME`, which tells you before you send anything. On GitHub a fault stands at its file, too."""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "aurora_mcp")]
import run_page  # noqa: E402
import tests_stay  # noqa: E402

TEMPLATE = ".github/pull_request_template.md"
MOST = 40  # files in the table


class Fault(NamedTuple):
    file: str
    owner: str  # the engine, or the library lanterns
    says: str   # what is wrong, and what to do


def whose(path):
    """"the engine", "the library NAME", or "" for what is neither"""
    if found := re.match(r"aurora_mcp/libraries/([^/]+)/.", path):
        return f"the library {found[1]}"
    return "the engine" if path.startswith("aurora_mcp/") else ""


# ---- the rule --------------------------------------------------------------------
def faults(ask=None):
    """-> (how many libraries there are, [Fault]). ask: who works it out, shelving.every if nobody is named"""
    import shelving
    out, every = [], (ask or shelving.every)()
    for name, wrong in every.items():
        home = f"aurora_mcp/libraries/{name}" if name else "aurora_mcp"
        for one in wrong:
            word = one.split(" ", 1)[0]  # mostly the file that it is about. Else it is about the library as a whole
            file = next((path for path in (f"{home}/{word}", f"aurora_mcp/{word}") if (ROOT / path).is_file()), f"{home}/library.py")
            out.append(Fault(file, f"the library {name}" if name else "the engine", one))
    return len(every) - 1, sorted(out, key=lambda one: whose(one.file) != "the engine")  # what everybody stands on comes first


# ---- advice ----------------------------------------------------------------------
def changed_since(base):
    """[(A for a new file, M for one that is another now, D for one that is gone; its path)]"""
    parts = subprocess.run(["git", "-C", str(ROOT), "diff", "--name-status", "--no-renames", "-z", base, "HEAD"], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.split("\0")
    return [*zip(parts[::2], parts[1::2])]


def the_line_of_the_template():
    """What everybody reads who opens a pull request. It stands there, and nowhere else"""
    found = re.search(r"\*\*Library or engine\?\*\* (.+)", (ROOT / TEMPLATE).read_text("utf-8"))
    if not found:
        raise ValueError(f"{TEMPLATE} has no line **Library or engine?** any more. This check quotes it")
    return found[1].replace("`", "")


def advice(changed):
    """[(file, what would be better)]. Tests and kept results don't count: whoever changes a library may well add one to the engine"""
    out, code = [], [(how, path) for how, path in changed if whose(path) and not re.search(r"/test_[^/]*\.py$|/kept/", path)]
    engine, libraries = [path for _, path in code if whose(path) == "the engine"], sorted({whose(path).split()[-1] for _, path in code if whose(path) != "the engine"})
    if engine and libraries:
        names = [path.rpartition("/")[2] for path in engine]
        theirs = f"the libraries {', '.join(libraries[:-1])} and {libraries[-1]}" if len(libraries) > 1 else f"the library {libraries[0]}"
        out.append((engine[0], f"This changes the engine ({', '.join(names[:3])}{f' and {len(names) - 3} more' if len(names) > 3 else ''}) and {theirs} at once. {the_line_of_the_template()}"))
    return out + [(path, f"{path.rpartition('/')[2]} is new in the engine. Is it for one theme, world or project? Then move it into aurora_mcp/libraries/NAME/ (shelf.py new NAME makes that folder). "
                         "Does every library gain from it? Then it is right there") for how, path in code if how == "A" and re.fullmatch(r"aurora_mcp/\w+\.py", path)]


# ---- telling it ------------------------------------------------------------------
def told(count, wrong, better, changed):
    """-> (the answer in one line, the rest for the page of the run)"""
    said = [(run_page.clean(one.file), run_page.clean(f"{one.owner}: {one.says}")) for one in wrong]
    answer = f"**No.** {said[0][1]}" + (f" (and {len(said) - 1} more, see below)" if len(said) > 1 else "") if said else f"**Yes.** The engine works without any library, and each of the {count} libraries is whole"
    owners = [whose(path) for _, path in changed]
    order = lambda owner: (owner != "the engine", owner == "", owner)
    rows = sorted(((run_page.clean(path), owner) for (_, path), owner in zip(changed, owners) if owner), key=lambda row: (order(row[1]), row[0]))
    parts = ["### Engine and libraries", *([run_page.table(("File", "What is wrong, and what to do"), said)] if said else ()), *(f"- {run_page.clean(one)}" for _, one in better)]
    if owners:
        parts.append("What changed belongs to " + ", ".join(f"{owner or 'neither'} ({owners.count(owner)})" for owner in sorted({*owners}, key=order)) + ".")
    if rows:
        parts.append(run_page.table(("File", "Belongs to"), rows[:MOST] + [(f"{len(rows) - MOST} more", "")] * (len(rows) > MOST)))
    return answer, "\n\n".join(parts)


def check(base="", say=print, ask=None):
    count, wrong = faults(ask)
    base = tests_stay.since(base) if base else None
    changed = changed_since(base) if base else []
    better = advice(changed)
    for one in wrong:
        say(f"FAIL: {one.file}\n  {one.owner}: {one.says}")
        run_page.point_out("error", f"{one.owner}: {one.says}", one.file, "The rule of engine and libraries")
    for file, one in better:
        say(f"Better: {one}")
        if os.environ.get("GITHUB_EVENT_NAME") == "pull_request":  # whoever merges several has both in one push
            run_page.point_out("warning", one, file, "Library or engine?")
    answer, rest = told(count, wrong, better, changed)
    run_page.hand_over(answer=answer, page=rest)
    say(answer.replace("**", ""))
    return not wrong


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("check",))
    parser.add_argument("--base", default="", help="the commit to compare with")
    base = parser.parse_args().base
    import shelving
    return 0 if check(base, ask=shelving.once) else 1  # in a full check test_layers.py asks the same


if __name__ == "__main__":
    sys.exit(main())
