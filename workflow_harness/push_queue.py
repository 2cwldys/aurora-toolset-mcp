#!/usr/bin/env python3
"""push_queue.py -- pushes that wait in a line and go out by themselves, one after the other, also when whoever put them there is gone.

    push_queue.py add BRANCH [--straight]   puts a branch at the end of the line. It goes out as "harness.py ship" does: checked here, tried on GitHub, then main and the wiki.
                                            --straight: checked here and then to main without the trial, for something small that is waited for
    push_queue.py list                      what waits, what is out, and what was held back and why
    push_queue.py out BRANCH                takes it out of the line again
    push_queue.py run                       works through the line until nothing waits

It waits for its turn on this computer, as every check does (aurora_mcp/turns.py), and for the line to the internet: without one it asks again each minute, and that counts as no try. If main has moved on,
it is merged into the branch first. What is red twice or can't be merged is held back with its reason, and the next one goes. If only a server of somebody else had trouble, such as the one with Ubuntu's packages,
that is no try either, four times at most. If that happens on main, the same goes there once more, so that main ends green. The hook before a push is never gone around.
The line lies beside git's own files, so all worktrees share it and it outlives a restart: "run" goes on where it was. Only one can run at a time. Python 3 standard library only.
"""
import argparse
import contextlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(os.environ.get("PUSH_QUEUE_ROOT") or Path(__file__).resolve().parent.parent)  # a copy of this file that lies elsewhere is told where the project is
TRIES = 2
OUTSIDE = 75  # what harness.py ends with if only a server of somebody else had trouble, as in harness.py
PATIENCE = 4  # so often such a server may have trouble before somebody has to look
TRIAL = "try/next"  # as in harness.py
AGAIN = 60  # seconds until it is asked anew whether there is internet
SILENT = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}


class Held(Exception):
    """Somebody has to look at it"""


def git(*what, folder=ROOT, may_fail=False):
    got = subprocess.run(["git", "-C", str(folder), *what], capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, **SILENT)
    if got.returncode and not may_fail:
        raise Held(f"git {what[0]}: {(got.stderr or got.stdout).strip()[-400:]}")
    return got.returncode == 0 if may_fail else got.stdout.strip()


class Line:
    """The line, in a file: {"branch", "straight", "state": "waits" | "out" | "held", "said", "tries"} each"""
    def __init__(self, file=None):
        self.file = Path(file or Path(git("rev-parse", "--path-format=absolute", "--git-common-dir")) / "workflow_harness_queue.json")

    def rows(self):
        try:
            return json.loads(self.file.read_text("utf-8"))
        except (OSError, ValueError):
            return []

    def write(self, rows):
        new = self.file.with_suffix(f".{os.getpid()}.new")
        new.write_text(json.dumps(rows, indent=1), "utf-8")
        os.replace(new, self.file)

    def add(self, branch, straight=False):
        self.write([row for row in self.rows() if row["branch"] != branch] + [{"branch": branch, "straight": straight, "state": "waits", "said": "", "tries": 0}])

    def out(self, branch):
        self.write([row for row in self.rows() if row["branch"] != branch])

    def note(self, branch, **more):
        """Read anew each time: another program may have added something meanwhile"""
        self.write([row | more if row["branch"] == branch else row for row in self.rows()])

    def next(self):
        return next((row for row in self.rows() if row["state"] == "waits"), None)

    @contextlib.contextmanager
    def alone(self):
        """-> whether nobody else works through the line. The system lets go of it when a program ends, however that happens"""
        with self.file.with_suffix(".lock").open("a+b") as file:
            try:
                file.seek(0)
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                yield False
                return
            yield True


def online():
    return git("ls-remote", "--exit-code", "origin", "refs/heads/main", may_fail=True)


def folder_of(branch):
    """The worktree in which a branch is open"""
    folder = ""
    for line in git("worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            folder = line.removeprefix("worktree ")
        elif line == f"branch refs/heads/{branch}" and Path(folder).is_dir():
            return Path(folder)
    return None


def on_top(branch, folder):
    """Main comes into the branch, if it has moved on"""
    if git("merge-base", "--is-ancestor", "origin/main", branch, may_fail=True):
        return
    if folder is None:
        raise Held("main has moved on, and the branch is open in no folder in which it could be merged")
    if git("status", "--porcelain", "--untracked-files=no", "--ignore-submodules=all", folder=folder):  # a worktree has the folders of the submodules only if somebody fetched them
        raise Held(f"main has moved on, and in {folder} something isn't committed yet")
    if not git("merge", "-q", "--no-edit", "origin/main", folder=folder, may_fail=True):
        git("merge", "--abort", folder=folder, may_fail=True)
        raise Held("main has moved on and doesn't fit together with it by itself")


def once_more(branch, folder, there=TRIAL):
    """GitHub remembers what it found of a commit, so a second try of the same one only read the red of the first again. With an empty commit on top its jobs really run once more"""
    tried = git("ls-remote", "origin", f"refs/heads/{there}").split("\t")[0]
    if not folder or tried != git("rev-parse", branch) or git("status", "--porcelain", "--untracked-files=no", folder=folder):
        return False
    git("commit", "-q", "--allow-empty", "-m", "Once more at GitHub, with nothing changed", "-m", "Patch-Notes: skip nothing has changed", "-m", "Tests: none, because nothing has changed", folder=folder)
    return True


def python_of(folder):
    """The Python of the folder that is looked at. Each one takes modules from the project it belongs to: another one mixes those of two states, and nobody can read what comes out"""
    own = Path(folder) / "runtime" / "python.exe"
    return str(own) if own.is_file() else sys.executable


def send(branch, straight, folder):
    """-> 0 if it went through, OUTSIDE if nothing of the project was at fault, else something else. What it says goes to whoever looks"""
    if straight:
        command = ["git", "-C", str(folder or ROOT), "push", "origin", f"{branch}:main"]
    elif folder is None:
        raise Held("the branch is open in no folder, so it can't be tried there")
    else:
        command = [python_of(folder), "-u", "-X", "utf8", str(folder / "workflow_harness" / "harness.py"), "ship"]
    return subprocess.run(command, cwd=folder or ROOT, stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONUNBUFFERED": "1"}, **SILENT).returncode


def is_out(branch):
    git("fetch", "-q", "origin", "main")
    return git("merge-base", "--is-ancestor", branch, "origin/main", may_fail=True)


def settled():
    """After a push without a trial: another one now would stop GitHub in the middle. -> what became of main"""
    sys.path.insert(0, str(ROOT / "workflow_harness"))
    import harness
    try:
        return harness.verdict(harness.wait_for(git("rev-parse", "origin/main"), "main"))
    except (harness.Limit, OSError):
        return "not looked at: GitHub gave no answer"


def one(line, row, say):
    """Tries the first of the line once"""
    branch = row["branch"]
    if not git("rev-parse", "-q", "--verify", f"refs/heads/{branch}", may_fail=True):
        raise Held("there is no such branch")
    if is_out(branch):
        return line.note(branch, state="out", said="it is on main")
    folder = folder_of(branch)
    on_top(branch, folder)
    others = row.get("others", 0)
    anew = (row["tries"] or others) and not row["straight"] and once_more(branch, folder)
    say(f"{time.strftime('%H:%M')} {branch}: try {row['tries'] + 1} of {TRIES}{', all jobs of GitHub run anew' if anew else ''}")
    code = send(branch, row["straight"], folder)
    if not online():  # it says nothing about the work, and the start of the next round waits
        return None
    if is_out(branch):
        if code == OUTSIDE and others + 1 < PATIENCE and once_more(branch, folder, "main"):
            say(f"{time.strftime('%H:%M')} {branch}: it is on main, and a server of somebody else had trouble there. Once more, for nothing of it is at fault")
            return line.note(branch, others=others + 1)
        said = "it is on main" + (f", which is {settled()}" if row["straight"] else "" if not code else ", but not all is green there")
        say(f"{time.strftime('%H:%M')} {branch}: {said}")
        return line.note(branch, state="out", said=said)
    if code == OUTSIDE:
        if others + 1 >= PATIENCE:
            raise Held(f"servers of somebody else had trouble {PATIENCE} times, see above. Nothing of it is at fault")
        say(f"{time.strftime('%H:%M')} {branch}: a server of somebody else had trouble, so that was no try")
        return line.note(branch, others=others + 1)
    if row["tries"] + 1 >= TRIES:
        raise Held(f"red {TRIES} times, the reason stands above")
    return line.note(branch, tries=row["tries"] + 1)


def run(line, say=print, wait=time.sleep):
    """-> whether everything went out"""
    with line.alone() as alone:
        if not alone:
            say("Somebody works through the line already.")
            return True
        told = False
        while row := line.next():
            if not online():
                if not told:
                    say(f"{time.strftime('%H:%M')} No internet, or GitHub doesn't answer. It goes on by itself.")
                told = True
                wait(AGAIN)
                continue
            told = False
            try:
                one(line, row, say)
            except Held as err:
                line.note(row["branch"], state="held", said=str(err))
                say(f"{time.strftime('%H:%M')} {row['branch']} is held back: {err}")
    return not any(row["state"] == "held" for row in line.rows())


def main():
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_PREFIX"):
        os.environ.pop(name, None)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("add", "list", "out", "run"))
    parser.add_argument("branch", nargs="?")
    parser.add_argument("--straight", action="store_true", help="to main without the trial on GitHub")
    args, line = parser.parse_args(), Line()
    if args.do in ("add", "out"):
        if not args.branch:
            parser.error("which branch?")
        line.add(args.branch, args.straight) if args.do == "add" else line.out(args.branch)
    if args.do == "run":
        return not run(line, say=lambda words: print(words, flush=True))
    for row in line.rows():
        print(f"{row['state']:<6} {row['branch']}{' (straight to main)' if row['straight'] else ''}{': ' + row['said'] if row['said'] else ''}")
    return False


if __name__ == "__main__":
    sys.exit(main())
