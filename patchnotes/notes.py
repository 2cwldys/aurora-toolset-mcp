#!/usr/bin/env python3
"""The chain of patch notes: one numbered file for each thing that was made, and each names the one before it and its own commits.

    runtime\\python.exe patchnotes\\notes.py new "Short title" [COMMIT ...]   start the next note, with these commits in it, or all that are in no note yet. Then fill it in
    runtime\\python.exe patchnotes\\notes.py add NUMBER [COMMIT ...]          more commits for a note that is there
    runtime\\python.exe patchnotes\\notes.py look                           which commit is in which note, and which is in none
    runtime\\python.exe patchnotes\\notes.py index                          write the list in patchnotes\\README.md again
    runtime\\python.exe patchnotes\\notes.py check [--base REV]             is the chain whole, and is every change of the code in it? --base: also since that commit

A COMMIT is the start of its number, or a word of its title. The check holds the notes against git's history from both sides:
- each commit that changes code is named in exactly one note, by its title, also if it came with a merge. A note in the same commit as its code needs no name for it;
- each commit that a note names is there, and each note names one;
- one note tells of one thing: commits of two libraries are two notes. If they do belong together, the note says so on a line of its own:  <!-- together: the reason -->
GitHub runs it on every push, and git runs it before one after  git config core.hooksPath .githooks
A change that nobody will notice (a comment, a test) can say why in its commit message instead, on a line of its own:  Patch-Notes: skip <the reason>
Python 3 standard library only.
"""
import argparse
import datetime
import html
import re
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NAME = re.compile(r"(\d{4})-[a-z0-9-]+\.md")
PARTS = ("## What changed", "## What it does for you")
LOCAL, SINCE = "- **Local agents** ", 56  # each note says how local agents use what is new. The older ones were written before that rule
MENDED, WRITTEN = "- **Pitfalls** ", 215  # from this note on each one says which mended fault was written down, so that nobody falls into it again, or "none: " and why
PITFALLS = ROOT / "docs" / "PITFALLS.md"
EXPLAINED, SHOWN = "- **Wiki** ", 295  # from this note on each one says on which page of the wiki its news is explained, and that page changes with it
SORTS = "small", "feature", "system", "journey", "contribute", "lesson"  # a small thing is a line on the page of its area, all others are a page: see aurora_mcp/study.py
STUDY = re.compile(r"\]\((?:\.\./)?((?:aurora_mcp/study|aurora_mcp/libraries/[^/)]+/study)/[\w-]+\.md)")
LISTS = re.compile(r"docs/PITFALLS\.md$|aurora_mcp/(pitfalls\.py|guides/pitfalls\.md)$|workflow_harness/causes\.py$|aurora_mcp/libraries/[^/]+/(library\.py|guides/[^/]+\.md)$")  # where that is
# A change to one of these needs a note, unless it only touches tests
CODE = re.compile(r"(aurora_mcp|local_agent|tools|toolset|window|linux|nwntilemaker/tools|nwntilemaker/tilesets|previewer|upscaler|workflow_harness|\.githooks|\.github)/|submodules/[^/]+$|[^/]+\.(cmd|sh|ps1|py|ini)$|patchnotes/[^/]+\.py$|nwntilemaker/[^/]+\.(cmd|ps1|json)$")
TESTS = re.compile(r"(^|/)(test|tests)/|(^|/)test[_a-z]*\.(py|cjs|cmd)$|/submodules/README")
NEWER = re.compile(r"^(?:[\w ()-]+: )?[Bb]ump submodules/\S+ from \S+ to \S+(?: \(#\d+\))?\s*$", re.M)  # how dependabot calls it: somebody else's project in its newest state. It is only read here, so nothing has to be told
BLOCKS = re.compile(r"^(?:[\w ()-]+: )?[Bb]ump [\w.-]+/[\w./-]+ from v?\d[\w.-]* to v?\d[\w.-]*(?: \(#\d+\))?\s*$(?=.*^Signed-off-by: dependabot\[bot\] )", re.M | re.S)  # the same for a building block of GitHub that our checks use, such as actions/checkout
START = "<!-- list -->"
COMMITS, NAMED = "## Commits in it", 61  # from this note on each one names its commits. The older ones were written before that rule
TOGETHER = re.compile(r"^<!-- together: \S.*-->$", re.M)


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
        if number >= WRITTEN and not re.search(rf"^{re.escape(MENDED)}(?!none[\s.:]*$)\S", text, re.M):
            wrong.append(f"{path.name}: no line begins with '{MENDED}'. Say which mended fault is written down now, in docs/PITFALLS.md or where agents read it, or 'none: ' and why")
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


def shown_where(number, text, commits):
    """What is wrong with the line "Wiki" of a note -> [lines]. commits: those that it tells of"""
    found = re.search(rf"(?m)^{re.escape(EXPLAINED)}(.*)", text)
    line, sort = found[1].strip() if found else "", found[1].partition(":")[0].strip().lower() if found else ""
    if sort == "none" and len(line.split()) > 3:
        return []
    if sort not in SORTS:
        return [f"Update {number}: no line begins with '{EXPLAINED}SORT: [its page](../aurora_mcp/study/NAME.md)'. What sort of thing was made? {', '.join(SORTS)}, or 'none: ' and why. "
                "A small thing gets a line on the page of its area, everything else a page: aurora_mcp/study.py says what belongs on it"]
    if not (pages := STUDY.findall(line)):
        return [f"Update {number}: its line '{EXPLAINED}' leads to no study page. Write ({'../aurora_mcp/study/NAME.md'})"]
    out = [f"Update {number}: there is no {page}" for page in pages if not (ROOT / page).is_file()]
    kinds = {page: (re.search(r"<!--\s*study:\s*([a-z]+)", (ROOT / page).read_text("utf-8")) or ["", ""])[1] for page in pages if (ROOT / page).is_file()}
    if sort != "small" and kinds and sort not in kinds.values():
        out.append(f"Update {number} calls it a {sort}, but {next(iter(kinds))} is a page of the kind {next(iter(kinds.values()))!r}")
    changed = {name for one in commits for name in one.files}
    if commits and (same := [page for page in pages if page not in changed]) and len(same) == len(pages):
        out.append(f"Update {number}: none of its commits changes {same[0]}. What is new has to stand there, in the same update")
    return out


def unexplained(changed, messages):
    """The files that changed without a note. Empty if there is a note, or a reason to leave it out."""
    if any(name.startswith("patchnotes/") and NAME.fullmatch(name.split("/")[-1]) for name in changed):
        return []
    if re.search(r"^Patch-Notes: skip \S", messages, re.M) or any(said.search(messages) and all(name.startswith(where) for name in changed) for said, where in ((NEWER, "submodules/"), (BLOCKS, ".github/workflows/"))):
        return []
    return [name for name in changed if CODE.match(name) and not TESTS.search(name)]


class Commit(NamedTuple):
    id: str
    parents: tuple
    message: str
    files: tuple  # names of the changed ones
    added: tuple  # and of those that are new

    @property
    def title(self):
        return self.message.strip().splitlines()[0].strip() if self.message.strip() else self.id[:7]


def history():
    """Every commit that this one is made of. Those of a merge only say what they join: what they bring is there by itself"""
    out = []
    for row in git("-c", "core.quotepath=off", "log", "--topo-order", "--no-renames", "--name-status", "--format=%x00%H%x02%P%x02%B%x01").split("\0")[1:]:
        about, _, files = row.partition("\1")
        one, parents, message = about.split("\2")
        changed = [line.split("\t") for line in files.split("\n") if "\t" in line]
        out.append(Commit(one, tuple(parents.split()), message, tuple(name for _, name in changed), tuple(name for state, name in changed if state == "A")))
    return out


def number_of(name):
    """The number of the note with this file name, or 0"""
    found = NAME.fullmatch(name.removeprefix("patchnotes/")) if name.startswith("patchnotes/") else None
    return int(found[1]) if found else 0


def named(text):
    """The titles of the commits that a note names"""
    part = text.partition(f"\n{COMMITS}\n")[2].partition("\n## ")[0]
    return [html.unescape(line[2:].strip()) for line in part.splitlines() if line.startswith("- ")]


def to_tell(commits):
    """The commits that change code and came after the last note without names, each with the note that came with it, or 0. None if git doesn't know that far back"""
    parents, start = {one.id: one.parents for one in commits}, next((one.id for one in commits if NAMED - 1 in map(number_of, one.added)), None)
    if not start:
        return None
    old, way = set(), [start]
    while way:
        if (one := way.pop()) not in old:
            old.add(one)
            way += parents.get(one, ())
    return [(one, max(map(number_of, one.added), default=0)) for one in commits if one.id not in old and unexplained([name for name in one.files if not number_of(name)], one.message)]


def library(commit):
    """The library that this commit is about, or "": a change to several at once is about the engine"""
    there = {found[1] for name in commit.files if (found := re.match(r"aurora_mcp/libraries/([^/]+)/", name))}
    return there.pop() if len(there) == 1 else ""


def ledger(commits, texts):
    """Notes and commits held against each other. texts: {number: text} of the notes. -> ({number: [commits]}, those in no note, what is wrong)"""
    code, titles = to_tell(commits) or [], {one.title for one in commits}
    names = {number: named(text) for number, text in texts.items() if number >= NAMED}
    rows, missing, wrong = {number: [] for number in names}, [], []
    for one, came_with in reversed(code):
        notes = sorted({came_with} - {0} | {number for number, there in names.items() if one.title in there})
        if not notes:
            missing.append(one)
        elif len(notes) > 1:
            wrong.append(f"'{one.title}' is in the notes {' and '.join(map(str, notes))}. It belongs into one")
        for number in notes[:1]:
            rows.setdefault(number, []).append(one)
    if missing:
        wrong.append("No note tells about these commits:\n" + "\n".join(f"  {one.id[:7]} {one.title}" for one in missing) + '\nOne note for each thing that was made: python patchnotes/notes.py new "Short title" COMMIT ... '
                     "Or put them into one that is there: python patchnotes/notes.py add NUMBER COMMIT ... Then commit it")
    for number, there in names.items():
        gone = [title for title in there if title not in titles]
        wrong += [f"Update {number} names a commit that isn't there: '{title}'. Was its title changed?" for title in gone]
        if not there and not rows[number]:
            wrong.append(f"Update {number} names no commit under '{COMMITS}'. What was made for it?")
        mended = re.search(rf"^{re.escape(MENDED)}(.*)", texts[number], re.M) if number >= WRITTEN else None
        if mended and rows[number] and not mended[1].lower().startswith("none") and not any(LISTS.match(name) for one in rows[number] for name in one.files):
            wrong.append(f"Update {number} tells of a pitfall, but none of its commits writes one down: a line in docs/PITFALLS.md, in the same commit as the mend, says what one sees, where, why, and what keeps it away")
        if number >= SHOWN:
            wrong += shown_where(number, texts[number], rows[number])
        about = sorted({library(one) for one in rows[number]} - {""})
        if len(about) > 1 and not TOGETHER.search(texts[number]):
            wrong.append(f"Update {number} tells about {len(about)} libraries at once: {', '.join(about)}. Each gets a note of its own. If they belong together, add the line <!-- together: the reason -->")
    return rows, missing, wrong


def chosen(missing, words):
    """The commits in no note that these words mean, all without words"""
    if not words:
        return missing
    out = []
    for word in words:
        found = [one for one in missing if one.id.startswith(word.lower())] or [one for one in missing if word.lower() in one.title.lower()]
        if not found:
            raise SystemExit(f"No commit without a note is called '{word}'. There are:\n" + "\n".join(f"  {one.id[:7]} {one.title}" for one in missing))
        out += [one for one in found if one not in out]
    return out


def add(number, commits):
    """Names these commits in the note"""
    path = dict(notes())[number]
    text = path.read_text("utf-8").rstrip("\n")
    if f"\n{COMMITS}\n" not in text:
        text += f"\n\n{COMMITS}\n"
    lines = "".join(f"\n- {html.escape(one.title, quote=False)}" for one in commits if one.title not in named(text))
    path.write_text(f"{text}{lines}\n".replace(f"{COMMITS}\n\n\n", f"{COMMITS}\n\n"), "utf-8", newline="\n")
    return path


def texts():
    return {number: path.read_text("utf-8") for number, path in notes()}


def pitfalls(files):
    """What went wrong before in one of these files: those entries of docs/PITFALLS.md that name it"""
    names = {name.replace("\\", "/").rsplit("/", 1)[-1] for name in files}
    return [entry for entry in re.findall(r"(?m)^- .+(?:\n  .+)*", PITFALLS.read_text("utf-8")) if names & set(re.findall(r"`([\w-]+\.\w+)`", entry))]


def look():
    rows, missing, wrong = ledger(history(), texts())
    for number, commits in rows.items():
        print(f"\nUpdate {number}: {head(dict(notes())[number])[0]}")
        print("\n".join(f"  {one.id[:7]} {one.title}" for one in commits) or "  no commit")
        if len(commits) > 8:
            print(f"  {len(commits)} commits: is that one thing?")
    print("\nIn no note yet:\n" + "\n".join(f"  {one.id[:7]} {one.title}" for one in missing) if missing else "\nEvery change of the code is in a note")
    return wrong


def new(title, commits=()):
    last, slug = notes()[-1], re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:50].strip("-")
    path = HERE / f"{last[0] + 1:04}-{slug}.md"
    path.write_text(f"# Update {last[0] + 1}: {title}\n\n{datetime.date.today()} · follows [update {last[0]}]({last[1].name})\n\n{PARTS[0]}\n\n\n{PARTS[1]}\n\n\n## Good to know\n\n{LOCAL}\n{MENDED}\n{EXPLAINED}\n", "utf-8", newline="\n")
    readme(write=True)
    return add(last[0] + 1, commits)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("new", "add", "look", "index", "check", "pitfalls"))
    parser.add_argument("what", nargs="*", help="new: the title, then commits. add: the number, then commits. pitfalls: files, without any those that you have changed")
    parser.add_argument("--base", help="check the changes since this commit")
    args = parser.parse_args()
    if args.do == "new":
        if not args.what or NAME.fullmatch(args.what[0]):
            parser.error('give a title: new "Short title"')
        print(f"Fill in {new(args.what[0], chosen(ledger(history(), texts())[1], args.what[1:]))}")
        return 0
    if args.do == "add":
        if not args.what or not args.what[0].isdigit() or int(args.what[0]) not in dict(notes()):
            parser.error("give the number of a note that is there: add 61")
        print(f"Look at {add(int(args.what[0]), chosen(ledger(history(), texts())[1], args.what[1:]))}")
        return 0
    if args.do == "pitfalls":
        base = since("origin/main") if not args.what else None
        print("\n".join(pitfalls(args.what or (git("diff", "--name-only", base) if base else "").split())) or "Nothing is known about these files")
        return 0
    if args.do == "look":
        return 1 if look() else 0
    if args.do == "index":
        readme(write=True)
        return 0
    wrong = chain()
    try:
        commits = history()
        if to_tell(commits) is None:
            print(f"Git doesn't know update {NAMED - 1} here, so only the notes themselves are checked")
        else:
            wrong += ledger(commits, texts())[2]
    except (OSError, subprocess.CalledProcessError) as err:
        if args.base:
            raise
        print(f"Without git, only the notes themselves are checked ({type(err).__name__})")
    if base := since(args.base or ""):
        files = unexplained(git("diff", "--name-only", f"{base}...HEAD").splitlines(), git("log", "--format=%B", f"{base}..HEAD"))
        if files:
            wrong.append("Code changed without a patch note: " + ", ".join(files[:12]) + '\nRun: python patchnotes/notes.py new "Short title"')
    print("\n".join(wrong) or f"{len(notes())} patch notes, all in order")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
