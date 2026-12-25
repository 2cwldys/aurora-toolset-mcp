"""How far a step is that takes longer. Claude's window shows it under the tool that runs, the local agent's window beside the step, so nobody waits in the dark.

    progress.say("two guards at the gate", 3, 12)     the third of twelve
    progress.say("The toolset starts")

The server says for each call who hears it. If nobody listens, nothing happens, and the work never waits for it."""
import contextlib
from contextvars import ContextVar

LONG = 120  # characters: it is one line in a window
hears = ContextVar("hears", default=None)  # hears(words, done, total) of the call that runs now


def say(words, done=0, total=0):
    if hear := hears.get():
        with contextlib.suppress(Exception):  # nobody is there any more: the work goes on
            hear(words if len(words := " ".join(str(words).split())) <= LONG else f"{words[:LONG - 3]}...", done, total)


@contextlib.contextmanager
def told_to(hear):
    """Meanwhile this function hears how far it is. None: nobody"""
    before = hears.set(hear)
    try:
        yield
    finally:
        hears.reset(before)


def rising(send):
    """The numbers of one call may only grow, or a client takes them for a mistake. send(number, total or None, words) -> what told_to takes"""
    last = [0.0, 0]

    def hear(words, done, total):
        last[:] = max(done, last[0] + 0.001), total or last[1]
        send(last[0], last[1] or None, words)
    return hear
