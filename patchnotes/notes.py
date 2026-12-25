#!/usr/bin/env python3
"""The chain of patch notes: one numbered file for each update, and each names the one before it.

    runtime\\python.exe patchnotes\\notes.py new "Short title"     start the next note, then fill it in
    runtime\\python.exe patchnotes\\notes.py index                 write the list in patchnotes\\README.md again
    runtime\\python.exe patchnotes\\notes.py check [--base REV]    is the chain whole, and is every change of the code in it? --base: also since that commit

Code that is committed after the newest note is in no note, so the check fails: commit the note last, or together with the code. GitHub runs it on
every push, and git runs it before one after  git config core.hooksPath .githooks
A change that nobody will notice (a comment, a test) can say why in its commit message instead, on a line of its own:  Patch-Notes: skip <the reason>
Python 3 standard library only.
"""
import argparse
import datetime
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NAME = re.compile(r"(\d{4})-[a-z0-9-]+\.md")
PARTS = ("## What changed", "## What it does for you")
LOCAL, SINCE = "- **Local agents** ", 56  # each note says how local agents use what is new. The older ones were written before that rule
# A change to one of these needs a note, unless it only touches tests
CODE = re.compile(r"(aurora_mcp|local_agent|linux|nwntilemaker/tools|nwntilemaker/tilesets|previewer|upscaler)/|submodules/[^/]+$|[^/]+\.(cmd|ps1|py)$|nwntilemaker/[^/]+\.(cmd|ps1|json)$")
TESTS = re.compile(r"(^|/)(test|tests)/|(^|/)test[_a-z]*\.(py|cmd)$|/submodules/README")
START = "<!-- list -->"


def notes():
    """[(number, file)], oldest first"""
    return sorted((int(m[1]), path) for path in HERE.glob("*.md") if (m := NAME.fullmatch(path.name)))


def head(path):
    """-> (title, date) of a note"""
    text = path.read_text("utf-8")
    title = re.match(r"# Update (\d+): (.+)", text)
    date = re.search(r"^(\d{4}-\d\d-\d\d)", text, re.M)
    return (title[2].strip() if title else "", date[1] if date else "")


def index():
    rows = [f"| {number} | {head(path)[1]} | [{head(path)[0]}]({path.name}) |" for number, path in reversed(notes())]
    return "\n".join([START, "", "| Update | Date | What it brought |", "|---|---|---|", *rows, ""])


def readme(write=False):
    """Is the list in README.md up to date?"""
    path = HERE / "README.md"
    text = path.read_text("utf-8")
    wanted = text[:text.index(START)] + index()
    if write:
        path.write_text(wanted, "utf-8", newline="\n")
    return text == wanted


def chain():
    """What is wrong with the notes themselves"""
    wrong, before = [], None
    for place, (number, path) in enumerate(notes(), 1):
        text = path.read_text("utf-8")
        if number != place:
            wrong.append(f"{path.name}: number {place:04} was expected here. The chain has a gap or a number twice.")
        if not text.startswith(f"# Update {number}: ") or not all(head(path)):
            wrong.append(f"{path.name}: it starts with '# Update {number}: TITLE', and has a line with its date, such as 2026-12-23")
        for part in PARTS:
            if not re.search(re.escape(part) + r"\s+[^\s#]", text):
                wrong.append(f"{path.name}: nothing is under '{part}'")
        if number >= SINCE and not re.search(rf"^{re.escape(LOCAL)}\S", text, re.M):
            wrong.append(f"{path.name}: no line begins with '{LOCAL}'. Say how they use what is new, or why it doesn't concern them")
        if before and f"]({before.name})" not in text:
            wrong.append(f"{path.name}: it doesn't link to the update before it, {before.name}")
        before = path
    if not before:
        wrong.append("There are no notes")
    if not readme():
        wrong.append("README.md: its list is old. Run: python patchnotes/notes.py index")
    return wrong


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def since(base):
    """The commit to compare with, or None. Nobody has the one that a branch had before it was replaced by force: then what the main branch has counts"""
    if not base.strip("0"):  # only zeros: a new branch, nothing to compare with
        return None
    for name in (base, "origin/main", "main"):
        try:
            return git("rev-parse", "--verify", "--quiet", f"{name}^{{commit}}").strip()
        except subprocess.CalledProcessError:
            print(f"{name} is not in this copy")
    return None


def unexplained(changed, messages):
    """The files that changed without a note. Empty if there is a note, or a reason to leave it out."""
    if any(name.startswith("patchnotes/") and NAME.fullmatch(name.split("/")[-1]) for name in changed):
        return []
    if re.search(r"^Patch-Notes: skip \S", messages, re.M):
        return []
    return [name for name in changed if CODE.match(name) and not TESTS.search(name)]


def commits():
    """[(message, [files])], the newest first. Merges are left out: what they bring is there by itself"""
    rows = git("log", "-n", "400", "--no-merges", "--name-only", "--format=%x00%B%x01").split("\0")[1:]
    return [(message, [name for name in files.split("\n") if name]) for message, files in (row.split("\1") for row in rows)]


def late(commits, newest):
    """The code that changed after the newest note was written: no note tells about it"""
    files = []
    for message, changed in commits:
        if newest in changed:
            break
        files += unexplained([name for name in changed if not name.startswith("patchnotes/")], message)
    return list(dict.fromkeys(files))


def new(title):
    last, slug = notes()[-1], re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:50].strip("-")
    path = HERE / f"{last[0] + 1:04}-{slug}.md"
    path.write_text(f"# Update {last[0] + 1}: {title}\n\n{datetime.date.today()} · follows [update {last[0]}]({last[1].name})\n\n{PARTS[0]}\n\n\n{PARTS[1]}\n\n\n## Good to know\n\n{LOCAL}\n", "utf-8", newline="\n")
    readme(write=True)
    return path


def main():
    parser = argparse.ArgumentParser(description="The chain of patch notes")
    parser.add_argument("do", choices=("new", "index", "check"))
    parser.add_argument("title", nargs="?")
    parser.add_argument("--base", help="check the changes since this commit")
    args = parser.parse_args()
    if args.do == "new":
        if not args.title:
            parser.error('give a title: new "Short title"')
        print(f"Fill in {new(args.title)}")
        return 0
    if args.do == "index":
        readme(write=True)
        return 0
    wrong = chain()
    try:
        rows = commits()
        there = {name for _, files in rows for name in files}
        newest = next((path for _, path in reversed(notes()) if path.relative_to(ROOT).as_posix() in there), None)
        if newest and (files := late(rows, newest.relative_to(ROOT).as_posix())):
            wrong.append(f"Code changed after the newest note that is committed, {newest.name}: " + ", ".join(files[:12]) + '\nStart a note for it, and commit it: '
                         'python patchnotes/notes.py new "Short title"')
    except (OSError, subprocess.CalledProcessError) as err:
        if args.base:
            raise
        print(f"Without git, only the notes themselves are checked ({type(err).__name__})")
    if base := since(args.base or ""):
        files = unexplained(git("diff", "--name-only", f"{base}...HEAD").split("\n"), git("log", "--format=%B", f"{base}..HEAD"))
        if files:
            wrong.append("Code changed without a patch note: " + ", ".join(files[:12]) + '\nRun: python patchnotes/notes.py new "Short title"')
    print("\n".join(wrong) or f"{len(notes())} patch notes, all in order")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
