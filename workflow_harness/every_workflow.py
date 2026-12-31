"""What the workflows do beside the checks that harness.py has a line for: it reads each file in .github/workflows, also one that somebody adds tomorrow, and nobody has to tell the harness.
A step that only calls a program of this project, in a job that may only read, is tried here like all others. What only GitHub can do, such as an action of others, is named in the answer. It turns nothing red.

What makes a step one that can be tried here:
    it calls  python3 FILE.py ..., runtime\\python.exe FILE.py ..., node FILE.js ..., node --test ..., bash -n FILE  and FILE is in this project. Several with && between them, or one below the other, are fine
    its job, or the whole workflow, says  permissions: contents: read  and nothing else: what may write on GitHub may publish something from here, too
    the workflow runs with a push or a pull request. What the calendar starts has nothing to do with a push"""
import re
import shlex
import shutil
import sys
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import what_changed  # noqa: E402  (beside this file)

MAIN = "checks.yml"
KNOWN = {  # the steps of checks.yml for which harness.checks has a line of its own, and those that only get GitHub's computer ready
    "Which jobs have something to do", "The version before and this one, measured in turns", "The engine works without any library, and each library is whole", "Compile all Python files", "Tests",
    "Links in the docs, and the wiki", "Cards, buttons and flow charts, and each page of the wiki", "Shell scripts", "Bundled packages match their checksums", "The chain is whole, and changed code has its note",
    "Old wishes come out as they did, and what was tested before still is", "No key, no address and no private name, in the files and in the commits", "Every example is a valid design",
    "It shows this computer only, and a page in it has no rights", "What others make, in the state that this project names, for the next step reads it", "Set up from the bundled files, as a user would",
    "Get Electron, as a click in the window does", "Packages, exactly the locked ones", "Which system this is", "Install Wine", "Set up", "The page of this run, with the answers at its top", "All numbers, so that they can be compared later"}
QUIET = re.compile(r"actions/[\w-]+@")  # GitHub's own ones only fetch, keep and set up
GETS_READY = re.compile(r"(?:call )?(?:\./)?(?:setup\.cmd|linux/aurora\.sh setup)\b|npm (?:ci|install)\b|(?:sudo )?apt(?:-get)? |(?:python3?|runtime/python\.exe) -m pip |pip3? install ")
HELPS = re.compile(r"workflow_harness/(?:what_changed\.py github|run_page\.py)\b")  # they only speak with GitHub
ONCE = {("workflow_harness/leaks.py", "history"): ("workflow_harness/leaks.py", "workflow_harness/public_on_purpose.txt")}  # {what looks at all that ever was: what it goes by}. It takes minutes, and as long as that stays
#                                                      it finds what it found the last time. What is new since then is looked at by a check of its own, "nothing secret". GitHub looks at all of it each time
PYTHON, BEFORE = re.compile(r"python3?|runtime/python\.exe"), re.compile(r"base\.sha|event\.before")
SHELL = re.compile(r"[|;<>`{}]|\$\(|(?<!&)&(?!&)")  # more than a call of a program


class Step(NamedTuple):
    file: str        # security.yml
    job: str
    title: str       # what GitHub calls the job
    name: str        # of the step, or "" if it has none
    uses: str        # the action, or ""
    run: tuple       # its lines
    folder: str      # working-directory
    env: dict        # its own, and those of its job


class Found(NamedTuple):
    file: str
    title: str
    why: str         # it can't be tried here
    command: tuple = ()  # or this is how it is: its programs, each a list of words
    name: str = ""
    job: str = ""
    folder: str = "."


# ---- reading ---------------------------------------------------------------------------------------------------------------------
def deep(line):
    return len(line) - len(line.lstrip())


def bare(value):
    """A value without its quotes, or without the remark behind it"""
    value = value.strip()
    if value[:1] in "\"'" and value[:1]:
        return value[1:value.find(value[0], 1)] if value.find(value[0], 1) > 0 else value[1:]
    return re.sub(r"\s+#.*$", "", value)


def below(lines, at):
    """The lines that belong to the one at this place: those further in, and what is empty between them. A list may stand as far in as its name"""
    out, item = [], lambda line: line.lstrip()[:2] == "- "
    for line in lines[at + 1:]:
        if line.strip() and deep(line) <= deep(lines[at]) and not (deep(line) == deep(lines[at]) and item(line) and not item(lines[at])):
            break
        out.append(line)
    return out


def part(lines, key):
    """-> (what stands behind "key:", the lines below it), of those that are not further in than the first, or None"""
    first = next((deep(line) for line in lines if line.strip() and line.lstrip()[0] != "#"), 0)
    for n, line in enumerate(lines):
        if deep(line) == first and (hit := re.match(rf"\s*[\"']?{re.escape(key)}[\"']?:(?:\s+(.*))?$", line)):
            return (hit[1] or "").strip(), below(lines, n)
    return None


def text_of(found):
    """The lines of a step's run:, which stand behind it or below it"""
    if not found:
        return ()
    value, more = found
    if re.match(r"[|>]", value) or not value:
        lines = [line.strip() for line in more if line.strip() and line.lstrip()[0] != "#"]
        return tuple(" ".join(lines).splitlines() if value[:1] == ">" else lines)
    return (bare(value),)


def pairs(found):
    if found and found[0][:1] == "{":  # {contents: read, actions: read}
        return {name: bare(value) for name, value in re.findall(r"([\w.-]+):\s*([^,}]+)", found[0])}
    return {hit[1]: bare(hit[2]) for line in (found or ("", ()))[1] if (hit := re.match(r"\s*([\w.-]+):\s*(.*)$", line))}


def jobs_of(text):
    """{job: its lines}, however far in they stand"""
    inside = (part(text.splitlines(), "jobs") or ("", []))[1]
    first = next((deep(line) for line in inside if line.strip() and line.lstrip()[0] != "#"), 0)
    return {hit[1]: below(inside, n) for n, line in enumerate(inside) if deep(line) == first and (hit := re.match(r"\s*[\"']?([\w-]+)[\"']?:\s*(?:#.*)?$", line))}


def steps_of(file, text):
    """[Step] of a workflow"""
    out = []
    for job, lines in jobs_of(text).items():
        title, mine = bare((part(lines, "name") or (job,))[0]), pairs(part(lines, "env"))
        steps = (part(lines, "steps") or ("", []))[1]
        begins = [n for n, line in enumerate(steps) if line.lstrip()[:2] == "- "]
        begins = [n for n in begins if deep(steps[n]) == deep(steps[begins[0]])]
        for at, end in zip(begins, [*begins[1:], len(steps)]):
            its = [steps[at].replace("- ", "  ", 1), *steps[at + 1:end]]
            get = lambda key: bare((part(its, key) or ("",))[0])
            out.append(Step(file, job, title, get("name"), get("uses"), text_of(part(its, "run")), get("working-directory"), mine | pairs(part(its, "env"))))
    return out


def events(text):
    value, more = part(text.splitlines(), "on") or ("", [])
    names = re.findall(r"[\w-]+", value) or [hit[1] for line in more if (hit := re.match(r"\s*(?:- )?[\"']?([\w-]+)", line)) and deep(line) == deep(next(one for one in more if one.strip() and one.lstrip()[0] != "#"))]
    return {*names}


def with_a_push(text, job=()):
    """Whether a push or a pull request starts it. A job may say itself that it is not for one of them: "if: github.event_name != 'push'" """
    own = bare((part(job, "if") or ("",))[0])
    not_for = {*re.findall(r"github\.event_name\s*!=\s*'(\w+)'", own)} if "||" not in own else set()
    return bool({"push", "pull_request"} & events(text) - not_for)


def only_reads(text, job):
    """Whether a job says that it may read the project, and may write nothing"""
    said = part(job, "permissions") or part(text.splitlines(), "permissions")
    if not said:
        return False
    rights = pairs(said)
    return said[0] == "read-all" or rights.get("contents") == "read" and not {*rights.values()} - {"read", "none"}


# ---- what can be done here --------------------------------------------------------------------------------------------------------
def commands(step, folder, base):
    """-> ([the words of each program that a step starts], "") or ([], why that can't be done here)"""
    out = []
    for line in (one.strip() for lines in step.run for one in lines.split("&&")):
        if "secrets." in line or any(re.search(r"secrets\.|github\.token", value) and re.search(rf"\$(?:env:|\{{)?{name}\b", line) for name, value in step.env.items()):
            return [], "it needs a key that only GitHub has"
        for name, value in step.env.items():
            if BEFORE.search(value):  # what a push or a pull request is compared with
                line = re.sub(rf"\$(?:env:|\{{)?{name}\b\}}?", base, line)
        line = line.replace("runtime\\python.exe", "runtime/python.exe")
        if SHELL.search(re.sub(r'"[^"$`]*"|\'[^\']*\'', "", line)) or "$" in line:
            return [], f"it is more than the call of a program: {line[:70]}"
        words = shlex.split(line.replace("\\", "/"))
        while words[1:2] and PYTHON.fullmatch(words[0]) and words[1] in ("-X", "-W"):
            words[1:3] = []
        first, at = words[0] if words else "", folder / (step.folder or ".")
        its = next((word for word in words[1:] if word[0] != "-"), "")
        there = (at / its).is_file() if its and "*" not in its else bool(its and [*at.glob(its)])
        if PYTHON.fullmatch(first) and there and its.endswith(".py"):
            out.append([sys.executable, "-X", "utf8", "-W", "ignore", *words[1:]])
        elif first == "node" and there and shutil.which("node"):
            out.append([shutil.which("node"), *words[1:]])
        elif first == "bash" and words[1:2] == ["-n"] and there and shutil.which("bash"):
            out.append([shutil.which("bash"), *words[1:]])
        else:
            return [], f"this computer has no {first}" if first in ("node", "bash") and there else f"it starts something that isn't in this project: {line[:70]}"
    return out, ""


def tail(words):
    """A command by what it does: its program and what that is told, without the Python that runs it and what it compares with"""
    words = [str(word).replace("\\", "/") for word in words]
    at = next((n for n, word in enumerate(words) if re.search(r"\.(?:py|js|mjs|sh)$", word) and "as_github.py" not in word), len(words))
    after = words[at + 1:]
    return (words[at] if at < len(words) else " ".join(words[1:]), *(word for n, word in enumerate(after) if word != "--base" and (not n or after[n - 1] != "--base")))


def found(folder, known, tests=(), base="origin/main"):
    """[Found] of all workflows: what the harness doesn't do yet, and could, and what only GitHub can. known: the commands of the checks that it has, tests: the files with tests, each of which it runs anyway"""
    out, had = [], {tail(command) for command in known}
    for path in sorted((folder / what_changed.WORKFLOWS).glob("*.y*ml")):
        text, file = path.read_text("utf-8"), path.name
        jobs, steps = jobs_of(text), steps_of(file, text)
        if not steps:
            out.append(Found(file, "all of it", "nobody here understands how it is written"))
            continue
        for job, lines in jobs.items():
            title = next((step.title for step in steps if step.job == job), job)
            why, here = [], []
            for step in (one for one in steps if one.job == job and not (file == MAIN and one.name in KNOWN)):
                run = " ".join(step.run).replace("\\", "/")
                if step.uses:
                    why += [f"the action {step.uses.partition('@')[0]}"] if not QUIET.match(step.uses) else []
                elif run and not GETS_READY.match(run) and not HELPS.search(run):
                    those, no = commands(step, folder, base)
                    those = [one for one in those if tail(one) not in had and tail(one)[0] not in tests]
                    if no or those:
                        why.append(no) if no else here.append((step, those))
            if (here or why) and not with_a_push(text, lines):
                here, why = [], ["it doesn't run with a push"]
            elif here and not only_reads(text, lines):
                here, why = [], [*why, "it doesn't say \"permissions: contents: read\" and nothing else, so it may publish something"]
            for step, those in here:
                had |= {*map(tail, those)}
                out.append(Found(file, title, "", tuple(map(tuple, those)), step.name or " ".join(step.run)[:60], job, step.folder or "."))
            if why:
                out.append(Found(file, title if "${{" not in title else job, "; ".join(dict.fromkeys(why))))
    return out


def touched(folder, changed):
    """The jobs of all workflows but checks.yml that have something to do, as "security.yml: ours". changed: as in what_changed.choose. A job of which the list says nothing always has"""
    out = set()
    for path in (folder / what_changed.WORKFLOWS).glob("*.y*ml"):
        if path.name != MAIN:
            text = path.read_text("utf-8")
            try:
                plan = what_changed.plan(text)
            except ValueError:
                plan = what_changed.Plan({}, (), False)
            steps = steps_of(path.name, text)
            for job in {*what_changed.choose(plan, changed).run, *(jobs_of(text).keys() - plan.covers.keys())}:
                those = {tail(words) for step in steps if step.job == job for words in commands(step, folder, "")[0]}
                if changed is None or not those or those - ONCE.keys() or any(file in ONCE[one] for one in those for file in changed):
                    out.add(f"{path.name}: {job}")
    return out


def told(those):
    """[lines] about what only GitHub can do"""
    return ["Not tried here, for only GitHub can. harness.py look tells how it went there:", *(f"  {one.file}, {one.title}: {one.why}" for one in those if one.why)] if any(one.why for one in those) else []
