"""Small jobs that the user's agent gives to the local model of this computer, while it goes on with its own part. One after the other, for there is one graphics card. What such a job makes is a draft
in the open preview: the agent looks at it, and the user says yes to all of it together."""
import re
import threading
import time

import drafts
import progress
import rehearsal
from shelf import bench

WAIT = 170    # seconds that one call waits for a helper
OFTEN = 25    # seconds between two lines about it at the end of other answers
KEPT = 12     # so many jobs are remembered
LONG = 2500   # characters of what it says
REASON = 250  # and of why a call was in vain
NAMED, SHORT = 8, 60  # so many of its steps are named, each with so many characters
WORKS = "waits", "works"
WANTED = ("THE USER WANTS their local model to do small jobs for you, which costs no credits: give them away with `helper` while you do the bigger part, ask `think_tank` for ideas, and look at what comes of it. "
          "guide('helper') first")
CHARS = 4     # of a token, roughly, in tool answers
NOT_DONE = re.compile(r"^NOT [A-Z]{4,}: (?!NOT\b)(.+)$", re.M)  # NOT PLACED: 'Dragon'. ...

jobs, line = [], threading.RLock()  # jobs: the oldest first. line: whoever changes them
clock = time.monotonic
at_work = None  # the thread that does them


def counted(calls):
    return f"{calls} call{'s' * (calls != 1)}"


class Job:
    def __init__(self, number, task, areas, module):
        self.number, self.task, self.areas, self.words = number, task, areas, [task]  # words: what it still has to do
        self.helper = drafts.Helper(f"helper {number}", module, areas, f"helper({number}) waits for it, helper({number}, stop=true) ends it")
        self.state = "waits"  # works, done, stopped, failed
        self.steps, self.failed, self.now = 0, [], ""  # how many calls, what those in vain said, and what it does at the moment
        self.said, self.trouble, self.unused, self.left, self.faults = [], "", [], [], []  # left: what its calls could not do, in their own words
        self.passed, self.wrote, self.before = 0, 0, []  # characters that went through its talk, tokens that it wrote itself, and its steps that were there before the last words to it
        self.took, self.began, self.on_card, self.late = 0.0, 0.0, 1.0, False
        self.hand, self.heard = None, True  # heard: the agent knows how it ended

    def given(self, words):
        """More words for it, also while it works"""
        self.task = words
        if self.state == "works" and self.hand:
            self.hand.screen.enter(words)
            return
        self.helper.stop.clear()
        self.before = [step for _, step in self.mine()]
        self.words, self.state, self.steps, self.failed, self.now = [*self.words, words], "waits", 0, [], ""
        self.said, self.trouble, self.unused, self.left, self.faults, self.passed, self.wrote, self.took, self.late = [], "", [], [], [], 0, 0, 0.0, False
        go()

    def answered(self, text, unused):
        """What one of its calls did, unused: words of it that nothing came of. What was not done may be done by a later call"""
        fine = "\n".join(line for line in text.splitlines() if line.startswith("OK"))
        self.left = [one for one in self.left if not any(name in fine for name in re.findall(r"'([^']+)'", one))] + NOT_DONE.findall(text)
        self.unused += unused

    def seconds(self):
        return self.took + (clock() - self.began if self.state == "works" else 0)

    def in_short(self):
        """One line, for lists and for who waits"""
        what = self.task if len(self.task) <= 60 else self.task[:57] + "..."
        if self.state == "waits":
            return f"helper {self.number} waits for its turn: {what}"
        if self.state == "works":
            return f"helper {self.number}, {self.seconds():.0f} s, call {max(self.steps, 1)}: {self.now or 'begins'}"
        return f"helper {self.number} {'has ended' if self.state != 'done' else 'is done'}, {self.seconds():.0f} s, {counted(self.steps)}: {what}"

    def worked_on(self):
        """The areas that its steps are about"""
        steps = self.mine()
        return [area for _, (tool, given) in steps if (area := given.get("name") if tool == "new_area" else given.get("area"))]

    def mine(self):
        """[(number, step)] of the open preview that it made"""
        wish = bench.open_wish()
        return [(n, wish.steps[n - 1]) for n in self.helper.steps(wish)]


def go():
    """Somebody has to do them"""
    global at_work
    with line:
        if not at_work or not at_work.is_alive():
            at_work = threading.Thread(target=one_by_one, daemon=True)
            at_work.start()


def one_by_one():
    while True:
        with line:
            job = next((one for one in jobs if one.state == "waits"), None)
            if not job:
                return
            job.state, job.began, job.heard = "works", clock(), False
        try:
            import hand
            hand.do(job)
            ended = "stopped" if job.helper.stop.is_set() and not job.late else "done"
        except Exception as err:  # it is only a helper: the agent hears why, and does it itself
            while isinstance(err, BaseExceptionGroup):  # so a client packs what went wrong inside of it
                err = err.exceptions[0]
            job.trouble, ended = f"{'' if type(err).__name__ in ('Problem', 'NotThere') else type(err).__name__ + ': '}{err}", "failed"
        with line:
            job.took += clock() - job.began
            if ended == "done" and job.hand and (more := job.hand.screen.said()):  # they came in its last moment
                job.words, ended = [*job.words, *more], "waits"
            job.state = ended


def begun(task, areas):
    module = bench.its_module()
    if not module:
        raise ValueError("No module is open. open_module opens one, then a helper can work in it.")
    with line:
        if taken := next((one for one in jobs if one.state in WORKS and {*map(str.lower, one.areas)} & {*map(str.lower, areas)}), None):
            raise ValueError(f"helper {taken.number} works on {' and '.join(taken.areas)} already. Two never change the same area: helper({taken.number}, task=\"...\") tells it more, or give this one another area.")
        job = Job(len(jobs) + 1, task, areas, module)
        jobs.append(job)
        for old in jobs[:-KEPT]:
            old.hand = None  # its whole talk
    go()
    return job


def named(number):
    if not 0 < number <= len(jobs):
        raise ValueError(f"There is no helper {number}." + (f" There are: {'; '.join(one.in_short() for one in jobs[-5:])}" if jobs else " None was asked yet."))
    return jobs[number - 1]


def waited(job, most=None):
    """Stays until the job is done, but not for ever. Whoever waits sees what it does"""
    until, told = time.monotonic() + (WAIT if most is None else most), ""
    while job.state in WORKS and time.monotonic() < until:
        if (now := job.in_short()) != told:
            progress.say(told := now)
        time.sleep(0.2)
    return job.state not in WORKS


def steps_told(steps):
    """[(number, step)] in short. All areas of it stand in the job's task already"""
    out = []
    for n, step in steps[:NAMED]:
        what = rehearsal.in_short(*step)
        what = what.rpartition(" (")[0] or what
        out.append(f"{n}. {what if len(what) <= SHORT else what[:SHORT - 3] + '...'}")
    return "; ".join(out) + (f"; and {len(steps) - NAMED} more" if len(steps) > NAMED else "")


def told(job):
    """What became of it, for the agent that has to judge it"""
    job.heard = True
    how = {"done": "is done", "stopped": "was stopped", "failed": "could not do it"}[job.state]
    out = [f"helper {job.number} {how}, after {job.seconds():.0f} s and {counted(job.steps)}. Its task: {job.task}"]
    if job.trouble:
        out.append(f"What stopped it: {job.trouble}")
    if said := "\n".join(job.said).strip():
        out.append(f"It says: {said[:LONG]}")
    if mine := job.mine():
        wish = bench.open_wish()
        new = [(n, step) for n, step in mine if not any(step is one for one in job.before)]
        numbers, earlier = drafts.in_words([n for n, _ in new or mine]), drafts.in_words([n for n, step in mine if any(step is one for one in job.before)])
        out.append((f"It made step{'s' if len(new) > 1 else ''} {numbers} of preview {wish.number}, shown only: {steps_told(new)}" if new else "It made nothing new") + (f". Its earlier ones: {earlier}" if earlier else ""))
        areas = [*dict.fromkeys(job.worked_on())]
        out += [f"Still wrong there: {fault}" for fault in job.faults]
        out.append("Look at it before you go on: " + (f'preview(area="{areas[0]}")' if areas else "preview()") + f'. Not good: helper({job.number}, task="what shall be different"), and after the second time do it yourself. Take it out: '
                   f'preview({wish.number}, drop="{numbers}").')
    elif job.state == "done" and not job.said:
        out.append("It made nothing and said nothing. Do it yourself.")
    if job.failed:
        out.append(f"{len(job.failed)} of its calls in vain, the last one: {' '.join(job.failed[-1].split())[:REASON]}")
    if job.left:
        out.append(f"Not done: {' | '.join(one[:REASON] for one in dict.fromkeys(job.left))}")
    if unused := [*dict.fromkeys(job.unused)][:8]:
        out.append(f"Nothing came of these words: {', '.join(unused)}")
    if job.on_card < 0.9:
        out.append(f"Only {job.on_card:.0%} of the model fit into the graphics card, so it was slow. Tell the user: other programs take that memory.")
    kept = max(job.passed // CHARS - sum(map(len, out)) // CHARS, 0)
    if job.wrote:
        out.append(f"The local model wrote {job.wrote:,} tokens for it, on this computer." + (f" About {round(kept, -2):,} tokens of calls and answers stayed out of this talk." if kept >= 100 else ""))
    return "\n".join(out)


def listed():
    if not jobs:
        return "No helper was asked yet. helper(task=\"...\", area=\"...\") gives a small job to the local model of this computer."
    return "\n".join(one.in_short() for one in jobs[-KEPT:])


said_at = 0.0


def news():
    """For shelf.NEWS: what goes on, now and then, and once in any case when one is done"""
    global said_at
    now = time.monotonic()
    if ended := [one for one in jobs if one.state not in WORKS and not one.heard]:
        for one in ended:
            one.heard = True
        return " ".join(f"({one.in_short()}. helper({one.number}) tells what came of it.)" for one in ended)
    if now - said_at < OFTEN or not (busy := next((one for one in jobs if one.state == "works"), None)):
        return ""
    said_at = now
    return f"({busy.in_short()})"
