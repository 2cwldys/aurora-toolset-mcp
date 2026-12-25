"""The workflow error harness: finds here what would turn GitHub's checks red, and explains what did.

    check [COMMIT]  every check of the workflows on this computer, at the same time, as GitHub sees the project: only what is committed, and without the game. About a minute
    check --here    the same with the files as they lie here, also those that aren't committed yet
    look [BRANCH]   every job of the newest commit there: what failed first, what that means, and what helps
    try             check, then push to try/next, and wait until every job there has ended
    ship            try, then the same commit goes to main, and its jobs are waited for as well

It is one of the big tasks of limits.ini: it waits for its turn, and uses no more of the processor than that file says. Nothing goes to main unless every job was green, also the experimental one. Needs only Python and git. GITHUB_TOKEN, if it is set, is used for asking GitHub, and for nothing else."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from causes import explained  # noqa: E402  (beside this file)

sys.path.append(str(ROOT / "aurora_mcp"))
import turns  # noqa: E402  (who may work now)

TRIAL = "try/next"
API = "https://api.github.com"
LONG = "aurora_mcp/test_harness.py"  # it is run in parts
PARTS = 5
MOST = 300  # seconds for one check
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
FAILED = re.compile(r"^(?:FAIL|ERROR): .+", re.M)


def git(*args, folder=ROOT):
    return subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, creationflags=NO_WINDOW).stdout.strip()


# ---- here -------------------------------------------------------------------
class Check(NamedTuple):
    name: str
    command: list
    folder: Path


@contextmanager
def as_committed(commit="HEAD"):
    """A copy with only what is in that commit, as GitHub gets it. It goes away again"""
    folder = Path(tempfile.mkdtemp(prefix="as_github_"))
    try:
        git("worktree", "add", "--detach", "--force", str(folder / "copy"), commit)
        yield folder / "copy"
    finally:
        try:
            git("worktree", "remove", "--force", str(folder / "copy"))
        except subprocess.CalledProcessError:
            pass
        shutil.rmtree(folder, ignore_errors=True)


def test_files(folder):
    """All files with tests, as FOLDER/test_x.py"""
    return sorted(path.relative_to(folder).as_posix() for part in ("aurora_mcp", "local_agent", "workflow_harness") for path in (folder / part).rglob("test_*.py") if "agent_data" not in path.parts)


def tests_in(folder, file):
    """The names of all tests in a file, read without running it"""
    import ast
    return [f"{one.name}.{part.name}" for one in ast.parse((folder / file).read_text("utf-8")).body if isinstance(one, ast.ClassDef)
            for part in one.body if isinstance(part, ast.FunctionDef) and part.name.startswith("test")]


def checks(folder, base="origin/main"):
    """Everything the workflows do that can be done here"""
    python, out = [sys.executable, "-X", "utf8", "-W", "ignore"], []
    github = lambda system, file, *names: [*python, str(HERE / "as_github.py"), str(folder), system, file, *names]
    names = tests_in(folder, LONG)
    for system in ("windows", "linux"):
        out += [Check(f"{Path(LONG).stem} {n + 1}/{PARTS}{' as on Linux' if system == 'linux' else ''}", github(system, LONG, *names[n::PARTS]), folder) for n in range(PARTS)]
    out += [Check(file, github("windows", file), folder) for file in test_files(folder) if file != LONG]
    out += [Check("compile", [*python, "-m", "compileall", "-q", "-f", "aurora_mcp", "local_agent", "docs", "vendor", "workflow_harness"], folder),
            Check("docs and wiki", [*python, "docs/make_wiki.py", "--check"], folder), Check("cards", [*python, "docs/make_cards.py", "--check"], folder),
            Check("patch notes", [*python, "patchnotes/notes.py", "check", "--base", base], folder)]
    if bash := shutil.which("bash"):
        scripts = sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*.sh") if not {"node_modules", "submodules", "runtime", "ollama"} & {*path.parts})
        out += [Check(f"bash -n {file}", [bash, "-n", file], folder) for file in scripts]
        if shellcheck := shutil.which("shellcheck"):
            out.append(Check("shellcheck", [shellcheck, "linux/aurora.sh"], folder))
    node, tiles = shutil.which("node"), ROOT / "nwntilemaker"  # its packages are only in the folder where it was set up
    if node and (tiles / "node_modules").is_dir() and git("diff", "--name-only", base, "HEAD", "--", "nwntilemaker"):
        out += [Check("tile maker", [node, "--test", "tools/test/*.test.js"], tiles), Check("tile maker's examples", [node, "tools/tileforge.js", "list"], tiles)]
    return out


def left_out(folder):
    """What no program finds: tests that nobody runs, and packages whose checksum isn't the locked one"""
    text = (folder / "test.cmd").read_text("utf-8").replace("\\", "/")
    loops = [found.replace("%%L", "*") for found in re.findall(r"for %%T in \((\S+)\)", text)]
    folders = re.findall(r"for /d %%L in \((\S+)\)", text)
    run = {file for file in test_files(folder) if file in text or any(Path(file).match(f"{where}/{Path(name).name}") for where, name in zip(folders, loops))}
    out = [f"{file} is run by nobody: test.cmd and linux/aurora.sh don't name it" for file in test_files(folder) if file not in run]
    lock = folder / "vendor/requirements.lock"
    known = lock.read_text("utf-8") if lock.is_file() else ""
    return out + [f"{path.name} isn't in requirements.lock" for path in sorted((folder / "vendor/wheels").glob("*.whl")) if not path.name.startswith("pip-") and hashlib.sha256(path.read_bytes()).hexdigest() not in known]


def run_all(every, most, say=print):
    """[(check, what it said)] of those that failed. The long ones first, a few at the same time"""
    waiting, running, bad = sorted(every, key=lambda one: not one.name.startswith("test_harness")), {}, []
    env = {**turns.inside(), "AURORA_PREVIEW": "address", "PYTHONDONTWRITEBYTECODE": "1"}
    with tempfile.TemporaryDirectory(prefix="harness_", ignore_cleanup_errors=True) as notes:
        while waiting or running:
            while waiting and len(running) < most:
                one = waiting.pop(0)
                path = Path(notes) / f"{len(waiting)}.txt"
                with path.open("wb") as file:
                    running[path] = one, subprocess.Popen(one.command, cwd=one.folder, stdout=file, stderr=file, stdin=subprocess.DEVNULL, creationflags=NO_WINDOW, env=env), time.time()
            time.sleep(0.1)
            for path, (one, process, began) in [*running.items()]:
                late = process.poll() is None and time.time() - began > MOST
                if late:
                    process.kill()
                    process.wait()
                if process.poll() is None:
                    continue
                del running[path]
                text = path.read_text("utf-8", "replace") + (f"\ntimed out after {MOST} seconds" if late else "")
                if process.returncode:
                    bad.append((one, text))
                say(f"  {'RED  ' if process.returncode else 'green'} {time.time() - began:3.0f} s  {one.name}")
    return bad



def first_of(text, most=24):
    """The first test that failed, with its message, or the last lines"""
    found = FAILED.search(text)
    lines = text[found.start():].splitlines() if found else text.strip().splitlines()[-most:]
    end = next((n for n, line in enumerate(lines[3:], 3) if line.startswith("=====") or FAILED.match(line)), len(lines))
    lines = lines[:end]
    return "\n".join(lines if len(lines) <= most else [*lines[:4], "  ...", *lines[4 - most:]])


def told(name, text):
    names = [found[0].split(" (")[0] for found in FAILED.finditer(text)]
    first = first_of(text)
    return "\n".join([f"\n== {name}" + (f": {len(names)} failed: {', '.join(dict.fromkeys(names))}" if len(names) > 1 else ""), *(f"   {line[:220]}" for line in first.splitlines()),
                      f"=> {explained(first if FAILED.search(text) else text)}"])


def check(here=False, most=0, base="origin/main", say=print, commit="HEAD"):
    """Whether everything is green here"""
    with turns.turn(turns.BIG, "workflow harness", say):
        share = turns.limits(turns.BIG).percent
        turns.cap(None, share)
        return check_now(here, most or max(2, min(8, round((os.cpu_count() or 4) * (share or 50) / 100))), base, say, commit)


def check_now(here, most, base, say, commit):
    began = time.time()
    if not here and (open_ones := git("status", "--porcelain", "--untracked-files=normal")):
        say(f"Not committed, so not looked at (check --here takes it along):\n{open_ones}\n")

    def go(folder):
        missing = left_out(folder)
        bad = run_all(checks(folder, base), most, say)
        for one, text in bad:
            say(told(one.name, text))
        for line in missing:
            say(f"\n== {line}")
        return not bad and not missing
    if here:
        good = go(ROOT)
    else:
        with as_committed(commit) as folder:
            good = go(folder)
    say(f"\n=> {'GREEN: nothing here speaks against a push' if good else 'RED: mend this first, GitHub would say the same'} ({time.time() - began:.0f} s)")
    return good


# ---- on GitHub --------------------------------------------------------------
class Limit(Exception):
    """GitHub's questions for this hour are used up"""
    def __init__(self, until):
        super().__init__(f"GitHub's limit is used up until {time.strftime('%H:%M', time.localtime(until))}")
        self.until = until


left = {"questions": 60, "until": 0}  # as GitHub said last


def ask(path):
    key = os.environ.get("GITHUB_TOKEN")
    asked = urllib.request.Request(f"{API}{path}", headers={"User-Agent": "workflow-harness", "Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {key}"} if key else {})})
    try:
        with urllib.request.urlopen(asked, timeout=30) as answer:
            left.update(questions=int(answer.headers.get("X-RateLimit-Remaining", 60)), until=int(answer.headers.get("X-RateLimit-Reset", 0)))
            return json.load(answer)
    except urllib.error.HTTPError as err:
        if err.code in (403, 429) and err.headers.get("X-RateLimit-Remaining") == "0":
            raise Limit(int(err.headers.get("X-RateLimit-Reset") or time.time() + 3600)) from None
        raise


def repository():
    found = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?$", git("remote", "get-url", "origin"))
    if not found:
        raise SystemExit("origin is no repository on GitHub")
    return found[1]


class Job(NamedTuple):
    workflow: str
    name: str
    state: str    # green, waiting, RED
    said: str     # what a failed one said
    page: str


def jobs_of(commit, branch):
    """Every job that GitHub has for this commit on this branch"""
    out, home = [], f"/repos/{repository()}/actions"
    for run in ask(f"{home}/runs?head_sha={commit}&branch={branch}&per_page=20")["workflow_runs"]:
        for job in ask(f"{home}/runs/{run['id']}/jobs?per_page=50")["jobs"]:
            state = "waiting" if job["status"] != "completed" else "green" if job["conclusion"] in ("success", "skipped") else "RED"
            said = "\n".join(f"{one['message']}" for one in ask(f"/repos/{repository()}/check-runs/{job['id']}/annotations") if one["annotation_level"] == "failure") if state == "RED" else ""
            out.append(Job(run["name"], job["name"], state, said or job["conclusion"] or "", job["html_url"]))
    return out


def verdict(jobs):
    """RED as soon as one failed, waiting while one runs or none has begun, else green"""
    states = {job.state for job in jobs}
    return "RED" if "RED" in states else "waiting" if "waiting" in states or not states else "green"


def show(jobs, say=print):
    for job in jobs:
        say(f"  {job.state:7} {job.workflow}: {job.name}")
    for job in jobs:
        if job.state == "RED":
            say(told(f"{job.workflow}: {job.name}  {job.page}", job.said))


def pause(cost):
    """Seconds until the next look: often enough, and so that the questions last until there are new ones"""
    span = max(0, left["until"] - time.time())
    return max(45, min(600, span * cost / max(1, left["questions"] - 5))) if left["questions"] < 1000 else 20


def wait_for(commit, branch, say=print, most=60 * 60):
    """The jobs, once all have ended or one has failed"""
    began, before = time.time(), None
    while time.time() - began < most:
        try:
            jobs = jobs_of(commit, branch)
            now = [(job.name, job.state) for job in jobs]
            if now != before:
                say(f"  {time.strftime('%H:%M')}  " + (", ".join(f"{name}: {state}" for name, state in now) or "not begun yet"))
            before = now
            if verdict(jobs) != "waiting":
                return jobs
            time.sleep(pause(2 + len({job.workflow for job in jobs})))
        except Limit as limit:
            say(f"  {limit}. Waiting for that.")
            time.sleep(max(5, limit.until - time.time() + 5))
        except (OSError, ValueError) as err:  # no internet for a moment, or half an answer
            say(f"  GitHub didn't answer: {err}")
            time.sleep(60)
    raise SystemExit(f"Still not done after {most // 60} minutes: https://github.com/{repository()}/actions")


def look(branch):
    commit = git("ls-remote", "origin", f"refs/heads/{branch}").split("\t")[0]
    if not commit:
        raise SystemExit(f"GitHub has no branch {branch}")
    jobs = jobs_of(commit, branch)
    print(f"{branch} at {commit[:7]}")
    show(jobs)
    print(f"\n=> {verdict(jobs)}")
    return verdict(jobs)


def tried(commit):
    """Whether each job was green for this commit on the trial branch"""
    git("push", "--force-with-lease", "origin", f"{commit}:refs/heads/{TRIAL}")
    print(f"\n{commit[:7]} is on {TRIAL}. Waiting for its jobs:")
    jobs = wait_for(commit, TRIAL)
    show(jobs)
    print(f"\n=> {verdict(jobs)}")
    return verdict(jobs) == "green"


def ship(commit):
    git("push", "origin", f"{commit}:refs/heads/main")
    print(f"\n{commit[:7]} is on main. Waiting for its jobs:")
    jobs = wait_for(commit, "main")
    show(jobs)
    print(f"\n=> main is {verdict(jobs)}")
    if git("ls-remote", "origin", f"refs/heads/{TRIAL}").startswith(commit):  # nobody tries something newer there
        git("push", "origin", "--delete", TRIAL)
    return verdict(jobs) == "green"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("check", "look", "try", "ship"))
    parser.add_argument("what", nargs="?", help="a commit for check, a branch for look")
    parser.add_argument("--here", action="store_true")
    parser.add_argument("--at-once", type=int, default=0, help="how many checks run at the same time")
    args = parser.parse_args()
    try:
        if args.do == "look":
            return look(args.what or "main") == "RED"
        if args.do == "check":
            return not check(args.here, args.at_once, commit=args.what or "HEAD")
        commit = git("rev-parse", "HEAD")
        git("fetch", "-q", "origin", "main")
        if args.do == "ship" and git("merge-base", "origin/main", commit) != git("rev-parse", "origin/main"):
            print("main on GitHub has commits that aren't here. Merge origin/main first.")
            return True
        return not (check(most=args.at_once) and tried(commit) and (args.do == "try" or ship(commit)))
    except Limit as limit:
        print(f"{limit}. Until then the page shows it: https://github.com/{repository()}/actions")
        return True
    except subprocess.CalledProcessError as err:
        print(f"git {' '.join(err.cmd[3:])}\n{err.stderr.strip()}")
        return True


if __name__ == "__main__":
    sys.exit(int(bool(main())))
