"""Tests stay. The more there is, the more a new thing can break, so nothing that is tested today loses its test unseen.

    check [--base COMMIT]   red if a test of the base is gone, checks less than it did, or is skipped now, and no commit says why.
                            Red also if two tests of one class have the same name, for the first one never runs, or if a commit changes code and no test, and doesn't say why
    count [--write]         how many tests and checks there are, for each part. --write: puts the sum into docs/QUALITY.md, for whoever reads it there

What to write in a commit message, on a line of its own:
    Tests: test_old_name is gone, because ...       (also "test_old_* are gone", "test_old_name is test_new_name now", "test_name checks less, because ...")
    Tests: none, because ...                        code that was changed without a test
    Tests: none for 1a2b3c4, because ...            the same for an earlier commit, such as one that came in with a merge

A test may move to another file or class. A kept result, such as rules/ice_burst, is a test, too. Needs only Python and git."""
import argparse
import ast
import fnmatch
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent
PARTS = ("aurora_mcp/", "local_agent/", "tools/", "toolset/", "window/", "workflow_harness/", "patchnotes/", "nwntilemaker/tools/")
SELF = "workflow_harness/tests_stay.py"
SAYS = re.compile(r"^Tests:\s*(\S.*)$", re.M | re.I)
PAGE, COUNTED = "docs/QUALITY.md", re.compile(r"(?<=-->\n)[^<]*(?=<!-- /counted -->)")


class Test(NamedTuple):
    name: str
    file: str
    checks: int
    skipped: bool
    hidden: bool = False  # a later one of the same class has its name, so it never runs


def git(*args, given=None):
    return subprocess.run(["git", "-C", str(ROOT), *args], input=given, capture_output=True, check=True).stdout


def is_test(path):
    return path.startswith(PARTS) and bool(re.search(r"(^|/)test_\w+\.(py|cjs)$|\.test\.js$|/kept/", path))


def is_code(path):
    return path.startswith(PARTS) and path.endswith((".py", ".js", ".mjs", ".cjs")) and not is_test(path) and "/archive/" not in path


def in_python(text, file):
    """Every test of a file, read without running it"""
    def says(node, *words):
        name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
        return name.startswith(words)
    for group in ast.parse(text).body:
        last = {one.name: one for one in group.body if isinstance(one, ast.FunctionDef)} if isinstance(group, ast.ClassDef) else {}
        for one in group.body if isinstance(group, ast.ClassDef) else ():
            if not isinstance(one, ast.FunctionDef) or not one.name.startswith("test"):
                continue
            calls = [node for node in ast.walk(one) if isinstance(node, ast.Call)]
            marks = [ast.unparse(mark) for mark in (*one.decorator_list, *group.decorator_list)]
            yield Test(one.name, file, sum(says(call, "assert", "fail") for call in calls), any("skip" in mark or "expectedFailure" in mark for mark in marks) or any(says(call, "skipTest") for call in calls), one is not last[one.name])


def in_script(text, file):
    """The same for the tile maker: test("what it shows", ...)"""
    begins = [*re.finditer(r"^\s*(?:test|it)(\.skip)?\(\s*(['\"`])(.+?)\2", text, re.M)]
    for one, following in zip(begins, [*(b.start() for b in begins[1:]), len(text)]):
        yield Test(one[3], file, len(re.findall(r"\bassert\b", text[one.start():following])), bool(one[1]))


def in_case(text, file):
    """A kept result (aurora_mcp/kept.py) is a test, too: rules/ice_burst checks each call, how each preview looks if that is kept, and each part of a library that it shows"""
    head, (*_, before, folder, name) = text.partition("\n---\n")[0], file.split("/")
    library = folder if folder != "kept" else "engine" if before == "aurora_mcp" else before
    yield Test(f"{library}/{name.removesuffix('.txt')}", file, len(re.findall(r"^(?:call|drawn): ", head, re.M)) + sum(len(row.split(", ")) for row in re.findall(r"^shows: (.+)", head, re.M)), False)


def tests_of(commit):
    """[Test] of everything in a commit"""
    files = [file for file in git("ls-tree", "-r", "--name-only", "-z", commit).decode().split("\0") if is_test(file) and (file.endswith((".py", ".js")) or re.search(r"/kept/.*\.txt$", file))]
    every, at, out = git("cat-file", "--batch", given="".join(f"{commit}:{file}\n" for file in files).encode()), 0, []
    for file in files:
        begin = every.index(b"\n", at) + 1
        at = begin + int(every[at:begin].split()[-1]) + 1  # see blobs in leaks.py: never a new text of all the rest
        text = every[begin:at - 1].decode("utf-8")
        out += (in_python if file.endswith(".py") else in_case if file.endswith(".txt") else in_script)(text, file)
    return out


def lost(before, now):
    """What was tested before and isn't any more -> [(name, sentence)]"""
    def by_name(tests):
        out = {}
        for test in tests:
            out.setdefault(test.name, []).append(test)
        return out
    old, new = by_name(before), by_name(now)
    for name, tests in old.items():
        there, file = new.get(name, []), tests[0].file
        if len(there) < len(tests):
            yield name, f"{name} ({file}) is gone"
        elif (less := sum(t.checks for t in there)) < (more := sum(t.checks for t in tests)):
            yield name, f"{name} ({there[0].file}) checks {less} things, and {more} before"
        elif sum(not t.skipped for t in there) < sum(not t.skipped for t in tests):  # one more of that name that can be skipped takes nothing away
            yield name, f"{name} ({there[0].file}) can be skipped now"


def explained(name, reasons):
    """Whether a commit says something about that test. A star stands for the rest of a name"""
    return any(name in reason or any(fnmatch.fnmatch(name, word) for word in re.findall(r"[\w*]*\*[\w*]*", reason) if len(word) > 5) for reason in reasons)


def untested(base, head="HEAD", reasons=()):
    """Commits that change code, neither with a test nor with a reason -> ["1a2b3c4 title"]. Only those that were made when this rule was there already"""
    named = tuple(re.findall(r"\bnone for ([0-9a-f]{7,40})\b", " ".join(reasons), re.I))
    for entry in git("log", "--no-merges", "--reverse", "--format=%x01%H%x02%s%x02%B%x02", "--name-only", f"{base}..{head}").decode("utf-8", "replace").split("\x01")[1:]:
        commit, title, message, files = entry.split("\x02")
        files = files.split()
        if any(map(is_code, files)) and not any(map(is_test, files)) and not SAYS.search(message) and not (named and commit.startswith(named)) \
                and not subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", f"{commit}^:{SELF}"], capture_output=True).returncode:
            yield f"{commit[:7]} {title}"


def since(base):
    """The commit to compare with, or None. A branch that is new has none (only zeros), and one that was replaced by force is unknown: then what the main branch has counts"""
    for name in (base, "origin/main", "main"):
        if name.strip("0") and not subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", f"{name}^{{commit}}"], capture_output=True).returncode:
            return git("merge-base", name, "HEAD").decode().strip()
    return None


def look(base):
    """-> (the tests of today, how many there were, [what lost its test], [the commits that changed code without one])"""
    now, base = tests_of("HEAD"), since(base or "")
    reasons = SAYS.findall(git("log", "--format=%B", f"{base}..HEAD").decode("utf-8", "replace")) if base else []
    before = tests_of(base) if base else []
    gone = [sentence for name, sentence in lost(before, now) if not explained(name, reasons)]
    return now, len(before), gone, [*untested(base, reasons=reasons)] if base else []


def check(base, say=print):
    now, before, gone, bare = look(base)
    if gone:
        say("What works already loses its test:", *gone, 'Put it back, or say in a commit message why: "Tests: test_name is gone, because ..."', sep="\n  ")
    twice = [f"{test.name} ({test.file})" for test in now if test.hidden]
    if twice:
        say("Two tests of one class have the same name, and Python runs only the last one:", *twice, "Give the new one a name of its own", sep="\n  ")
    if bare:
        say("Code was changed without a test:", *bare, 'Add one that fails without the change, or say in the commit message why there is none: "Tests: none, because ..."',
            'For a commit that is merged already, a later one can say it: "Tests: none for 1a2b3c4, because ..."', sep="\n  ")
    say(f"{len(now)} tests with {sum(t.checks for t in now)} checks, {before} tests before" + ("" if gone or bare or twice else ". Nothing that was tested has lost its test"))
    return not gone and not bare and not twice


def counted(tests, page):
    """The page with the sum of today between its two marks. It says when that was, so it stays true"""
    kept, notes = sum("/kept/" in test.file for test in tests), [int(path.name[:4]) for path in (ROOT / "patchnotes").glob("[0-9][0-9][0-9][0-9]-*.md")]
    text = f"On {time.strftime('%Y-%m-%d')}, after update {max(notes, default=0)}, there were **{len(tests) - kept:,} tests** that look at {sum(t.checks for t in tests if '/kept/' not in t.file):,} things, and **{kept} kept results**.\n"
    if not COUNTED.search(page):
        raise SystemExit(f"{PAGE} has no place for it any more: <!-- counted: ... --> and <!-- /counted --> below each other")
    return COUNTED.sub(lambda _: text, page)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("check", "count"))
    parser.add_argument("--base", default="", help="the commit to compare with. Otherwise the main branch")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.what == "check":
        return 0 if check(args.base) else 1
    parts, tests = {}, tests_of("HEAD")
    if args.write:
        page = ROOT / PAGE
        page.write_text(counted(tests, page.read_text("utf-8")), "utf-8", newline="\n")
    for test in tests:
        group = parts.setdefault(re.sub(r"/[^/]+$", "", test.file), [0, 0])
        group[0], group[1] = group[0] + 1, group[1] + test.checks
    for part, (tests, checks) in sorted(parts.items()):
        print(f"{tests:4} tests, {checks:5} checks  {part}")
    print(f"{sum(t for t, _ in parts.values()):4} tests, {sum(c for _, c in parts.values()):5} checks  together")
    return 0


if __name__ == "__main__":
    sys.exit(main())
