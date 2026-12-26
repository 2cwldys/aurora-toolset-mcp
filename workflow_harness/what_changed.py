"""Which jobs of the workflows have something to do. Each job says in .github/workflows, right below its name, what it looks at, and one of which nothing has changed is skipped.

    look [--base COMMIT]    which jobs the changes since that commit take, and why. Otherwise since origin/main
    github                  the same for GitHub: into the outputs of the job "What changed", and onto the page of the run

What stands in a workflow:
    # everything when: .github/workflows workflow_harness     a change there takes all jobs
    # anything else: everything                               and so does a file that no job names
      windows:
        # covers: aurora_mcp *.cmd docs/make_wiki.py          a folder with all in it, a kind of file wherever it lies, a single file
        # covers: !aurora_mcp/*study/*.md                     but not these: nothing that this job does ever reads them
        # covers python: *.py                                 for one of several that a job does side by side (its matrix)
        # covers: everything                                  this one is never skipped

It compares with the newest commit that was green on GitHub as a whole: this very one, or one below it, which for a pull request is mostly the tip of the branch it goes to. So the same commit isn't looked
at twice. What was red, was stopped halfway or still runs counts for nothing: what it looked at is looked at again, whatever came after it. When in doubt, everything runs. Needs only Python and git."""
import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_page  # noqa: E402  (beside this file)

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ".github/workflows"
ALL = "everything"
FIRST = "changed"  # the job that asks this, before all others
FINE = ("success", "skipped")
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class Plan(NamedTuple):
    """What the comments of a workflow say"""
    covers: dict      # {a job, or one part of its matrix: [what it looks at]}
    all_when: tuple   # a change there takes everything
    strict: bool      # a file that nobody names takes everything, too


class Choice(NamedTuple):
    run: dict         # {a job that has something to do: why, in words}
    skip: tuple


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, creationflags=NO_WINDOW).stdout


# ---- what the workflows say --------------------------------------------------
def jobs_in(text):
    return f"\n{text}\n".partition("\njobs:\n")[2]


def plan(text):
    """What a workflow says about its jobs, but for the first one, which asks. A job that says nothing is always run"""
    covers, all_when, job, jobs = {}, [], "", jobs_in(text)
    for line in text.splitlines():
        if found := re.match(r"\s*# everything when: (.+)", line):
            all_when += found[1].split()
    for line in jobs.splitlines():
        if found := re.match(r"  ([\w-]+):\s*$", line):
            job = found[1]
            covers[job] = []
        elif job and (found := re.match(r"\s+# covers(?: ([\w-]+))?: (.+)", line)):
            if found[1]:
                covers.pop(job, None)
            covers.setdefault(found[1] or job, []).extend(found[2].split())
    if not {*covers} - {FIRST}:
        raise ValueError("No jobs were found below the line jobs: of this workflow. All of them would be skipped, and nobody would notice")
    return Plan({name: those or [ALL] for name, those in covers.items() if name != FIRST}, tuple(all_when), bool(re.search(r"^\s*# anything else: everything", text, re.M)))


def steps_of(text):
    """{job: the text of its steps}"""
    return {name: body.partition("    steps:\n")[2] for name, body in re.findall(r"^  ([\w-]+):\n((?:(?:    .*)?\n)+)", jobs_in(text), re.M)}


def run_by(text, file):
    """The jobs that run this file with tests: those whose steps name it, else those that go through the list of all of them. With an option behind it a step only does a part of it, and the job
    itself says what that looks at"""
    steps = {name: one.replace("\\", "/") for name, one in steps_of(text).items()}
    return tuple(name for name, one in steps.items() if re.search(rf"{re.escape(file)}(?! +--)", one)) or tuple(name for name, one in steps.items() if re.search(r"/test\.cmd\b|aurora\.sh test\b", one))


def covered(path, those):
    """Whether a file is one of these: a folder with all in it, a kind of file wherever it lies, or that file. What has a "!" before it is none of them, whatever else says so"""
    def fits(one):
        return path == one or path.startswith(f"{one}/") or "*" in one and fnmatch.fnmatchcase(path if "/" in one else path.rsplit("/", 1)[-1], one)
    return any(fits(one) for one in those if one[0] != "!") and not any(fits(one[1:]) for one in those if one[0] == "!")


def choose(plan, changed):
    """Which jobs have something to do. changed: the files, or None if nobody knows"""
    def why(files):
        return f"{files[0]}{f' and {len(files) - 1} more' if len(files) > 1 else ''}"
    reason = "nobody knows what changed" if changed is None else ""
    if changed and (those := [path for path in changed if covered(path, plan.all_when)]):
        reason = f"{why(those)} may change how anything here is checked"
    if changed and not reason and plan.strict and (those := [path for path in changed if not any(covered(path, some) for some in plan.covers.values() if ALL not in some)]):
        reason = f"no job says that it looks at {why(those)}"
    run = {}
    for name, those in plan.covers.items():
        if ALL in those:
            run[name] = "always"
        elif reason:
            run[name] = reason
        elif files := [path for path in changed if covered(path, those)]:
            run[name] = why(files)
    return Choice(run, tuple(name for name in plan.covers if name not in run))


# ---- since when --------------------------------------------------------------
def changes(base, head="HEAD"):
    """The files that are different between two commits, or None if one of them isn't there"""
    try:
        return [path for path in git("diff", "--name-only", "--no-renames", "-z", base, head).split("\0") if path]
    except (OSError, subprocess.CalledProcessError):
        return None


def below(commit, head="HEAD"):
    """Whether this one is, or is built on, that commit"""
    try:
        git("merge-base", "--is-ancestor", commit, head)
        return True
    except (OSError, subprocess.CalledProcessError):
        return False


def ask(path):
    """GitHub about the runs of this repository, with the key that it gives to each job for an hour"""
    asked = urllib.request.Request(f"{os.environ.get('GITHUB_API_URL', 'https://api.github.com')}/repos/{os.environ['GITHUB_REPOSITORY']}/actions/{path}",
                                   headers={"User-Agent": "what-changed", "Accept": "application/vnd.github+json", "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"})
    with urllib.request.urlopen(asked, timeout=30) as answer:
        return json.load(answer)


def green(run):
    """Whether a run has ended and all of its jobs were green, also those that may fail without turning it red. One that was skipped in it was green for a commit further below, and nothing that it
    looks at has changed since. So a skipped job always stands for one that ran"""
    ended = {job["conclusion"] for job in ask(f"runs/{run['id']}/jobs?per_page=100")["jobs"]} if run["conclusion"] == "success" else set()
    return "success" in ended and ended <= {*FINE}


def green_one(workflow, branch=""):
    """The newest commit, this one or one below it, that was pushed, and all of whose runs of this workflow were green -> (commit, the page of one), or None. branch: only what ran there"""
    only, runs = f"&branch={urllib.parse.quote(branch, safe='')}" if branch else "", {}
    for run in ask(f"workflows/{workflow}/runs?event=push&per_page=100{only}")["workflow_runs"]:
        if str(run["id"]) != os.environ.get("GITHUB_RUN_ID"):  # that is this one
            runs.setdefault(run["head_sha"], []).append(run)
    for commit, those in runs.items():
        if re.fullmatch(r"[0-9a-f]{40}", commit) and below(commit) and all(map(green, those)):
            return commit, those[0]["html_url"]
    return None


def on_github(workflow):
    """-> (the files that changed or None, since when, in words)"""
    if os.environ.get("GITHUB_EVENT_NAME") not in ("push", "pull_request") or os.environ.get("GITHUB_RUN_ATTEMPT", "1") != "1":
        return None, "nothing: somebody or the calendar started it, and wants everything"
    # CodeQL shows on its page what it found on this very branch, so only a run there counts for it
    found = green_one(workflow, os.environ.get("ONLY_BRANCH", ""))
    if not found:
        return None, "nothing: no commit below it was green yet"
    if found[0] == git("rev-parse", "HEAD").strip():
        return [], f"this very commit, which was green already: {found[1]}"
    return changes(found[0]), f"{found[0][:7]}, the newest one below it that was green: {found[1]}"


# ---- telling it --------------------------------------------------------------
def told(choice, since):
    """For the page of the run"""
    rows = [(name, "runs", run_page.clean(why)) for name, why in choice.run.items()] + [(name, "skipped", "nothing of it changed") for name in choice.skip]
    return f"### What changed\nCompared with {run_page.clean(since)}.\n\n{run_page.table(('Job', '', 'Why'), rows)}\n"


def github(say=print):
    workflow = (re.search(r"/([\w.-]+\.ya?ml)@", os.environ.get("GITHUB_WORKFLOW_REF", "")) or ["", "checks.yml"])[1]
    text = (ROOT / WORKFLOWS / workflow).read_text("utf-8")
    known = plan(text)
    try:
        changed, since = on_github(workflow)
    except Exception as err:  # GitHub didn't answer, or answered something else: then everything is looked at
        changed, since = None, f"nothing: {type(err).__name__} while looking for a green one"
    choice = choose(known, changed)
    say(told(choice, since))
    run_page.hand_over(jobs=json.dumps([*choice.run]), page=told(choice, since))
    if "workflow_harness/run_page.py" not in text:  # nobody writes the page of this one later
        run_page.write(told(choice, since))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("look", "github"))
    parser.add_argument("--base", default="origin/main")
    args = parser.parse_args()
    if args.what == "github":
        return github()
    for path in sorted((ROOT / WORKFLOWS).glob("*.yml")):
        choice = choose(plan(path.read_text("utf-8")), changes(args.base))
        print(f"{path.stem}\n  " + "\n  ".join([*(f"{name}: {why}" for name, why in choice.run.items()), *(f"{name}: skipped, nothing of it changed" for name in choice.skip)]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
