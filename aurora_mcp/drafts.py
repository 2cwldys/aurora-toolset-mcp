"""Helpers: others who work on a wish beside the user's agent, through the same server, such as a local model that does a part of it. Whatever a helper makes is a draft. It is only shown, and joins the
wish that is open, so it needs no window of the toolset and is in nobody's way. The agent looks at it, and the user says yes to all of it together.

    helper = drafts.Helper("helper 1", module, areas=["The Rusty Anchor"], ways="helper(1) waits for it")
    with helper.at_work():   # in a thread of its own: each call that a client makes from in here counts as the helper's
        ...

What a helper may do stands in aurora_mcp.py: what is new is drafted there, and tools that only look are free. All else is the agent's."""
import contextlib
import threading
import time
from contextvars import ContextVar

who = ContextVar("who", default=None)  # the Helper whose call runs now. None: the user's agent
busy = []  # the helpers that are at work


class Helper:
    def __init__(self, name, module, areas=(), ways=""):
        """areas: the only ones it may change, by the names people see. None are given: any. ways: what the agent can do as long as it is at work"""
        self.name, self.module, self.areas, self.ways = name, module, [*areas], ways
        self.made = []  # what each of its steps was called with: the very objects that stand in the steps of the wish
        self.stop = threading.Event()  # it shall end

    @contextlib.contextmanager
    def at_work(self):
        before = who.set(self)
        busy.append(self)
        try:
            yield self
        finally:
            busy.remove(self)
            who.reset(before)

    def steps(self, wish):
        """The numbers of its steps in what is only shown so far"""
        return [n for n, (_, given) in enumerate(wish.steps, 1) if any(given is one for one in self.made)] if wish else []

    def new_in(self, wish, before):
        """What a call of it added to a wish. before: the steps that were there"""
        self.made += [given for _, given in wish.steps if not any(given is had for _, had in before)] if wish else []


def in_words(numbers):
    """[4, 5, 6, 9] -> "4-6, 9", as preview takes them to drop"""
    runs = []
    for n in sorted(numbers):
        if runs and n == runs[-1][1] + 1:
            runs[-1][1] = n
        else:
            runs.append([n, n])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in runs)


class Gate:
    """One call at a time works with the module. A helper lets those of the agent go first, but doesn't wait for ever"""
    PATIENCE = 20  # seconds

    def __init__(self):
        self.lock, self.count, self.first = threading.Lock(), threading.Lock(), 0  # first: how many calls of the agent wait
        self.locked = self.lock.locked

    def __enter__(self):
        if who.get():
            until = time.monotonic() + self.PATIENCE
            while self.first and time.monotonic() < until:
                time.sleep(0.02)
            return self.lock.acquire()
        with self.count:
            self.first += 1
        try:
            return self.lock.acquire()
        finally:
            with self.count:
                self.first -= 1

    def __exit__(self, *_):
        self.lock.release()

    @contextlib.contextmanager
    def if_free(self):
        """-> whether it is ours now. Nobody waits"""
        ours = self.lock.acquire(blocking=False)
        try:
            yield ours
        finally:
            if ours:
                self.lock.release()
