"""The local model of this computer, the one that agent.cmd uses. It is loaded while somebody needs it and a while after that, so the next one needn't wait. Never beside a game."""
import contextlib
import copy
import os
import sys
import threading
import time
from pathlib import Path

import progress
import settings
import turns

ROOT = Path(__file__).resolve().parents[3]
IDLE = 600  # seconds that it stays loaded while nobody needs it
ITS = "AURORA_ITS_MODEL"  # "NAME ADDRESS": a local agent uses this server itself, and this is the model it thinks with
ASK = ("The user hasn't said yet that you may use the local model on their computer. Ask them once, in your own words: it costs no credits and uses their graphics card, and you look at all it makes. "
       "Yes, for this talk: call this again with user_said=\"their words\". Yes, for always: prefer(\"helper\", \"on\"). No: do it yourself, and don't ask again.")
GAME = "A game is running ({game}), and it needs the graphics card. Do this part yourself, or try again when it is closed."
agreed = []  # what the user said to it in this talk


def program():
    """The local agent's own code. It is only opened when it is needed: most servers never do"""
    if (folder := str(ROOT / "local_agent")) not in sys.path:
        sys.path.append(folder)
    import agent
    return agent


def its_own():
    """Whether a local agent is the one who uses this server"""
    return bool(os.environ.get(ITS))


def wished():
    """Whether the user said once for all that an agent may use it"""
    return settings.of("helper") == "on" and not its_own()


def may(user_said):
    """The user decides whether their graphics card works for this. A local agent works there anyway"""
    if user_said.strip():
        agreed.append(user_said.strip())
    if not (agreed or wished() or its_own()):
        raise ValueError(ASK)


def free():
    """A game that runs needs the graphics card: then a Problem says so"""
    if game := turns.game():
        raise program().Problem(GAME.replace("{game}", game))


class AGame:
    """What stops the model in the middle of its thoughts"""
    @staticmethod
    def is_set():
        return bool(turns.game())


class Loan:
    """One model for all who need it here"""
    def __init__(self):
        self.lock, self.opened, self.model, self.users, self.last = threading.RLock(), None, None, 0, 0.0
        self.own = False  # it runs in an Ollama that was started for it
        self.on_card = 1.0  # how much of it found room in the graphics card

    def wanted(self):
        """-> (its name or None for the chosen one, where Ollama answers or None to start our own)"""
        name, _, host = os.environ.get(ITS, "").partition(" ")
        return name or os.environ.get("AURORA_MODEL") or None, host or os.environ.get("AURORA_OLLAMA") or program().engine.address() or None

    @contextlib.contextmanager
    def lent(self):
        """The model, for as long as this lasts. A Problem says what the user can do about it if there is none"""
        with self.lock:
            free()
            if self.model and not self.users and not self.answers():
                self.given_back()
            if not self.model:
                progress.say("The local model is loaded")
                opened = program().ready(*(wanted := self.wanted()))
                self.model, self.opened, self.own = opened.__enter__(), opened, not wanted[1]
                threading.Thread(target=self.watch, daemon=True).start()
            self.users += 1
            mine = copy.copy(self.model)  # it counts its own tokens
        mine.wrote = mine.read = 0
        try:
            yield mine
        finally:
            with self.lock:
                self.users, self.last = self.users - 1, time.monotonic()

    def answers(self):
        """Whether it is still there. It may have been that of a local agent, whose window is closed by now"""
        with contextlib.suppress(Exception):
            self.model.ask("/api/version", timeout=5)
            return True
        return False

    def twice(self):
        """Whether a local agent has loaded one, too, since ours is there. Then the next one here shares that: two would need twice the room in the graphics card"""
        with contextlib.suppress(OSError):
            return self.own and (program().engine.HOME / "address").read_text("utf-8").strip() != self.model.host
        return False

    def watch(self):
        """Gives it back when nobody needed it for a while, a game starts, or a local agent has one, too"""
        while True:
            time.sleep(1)
            with self.lock:
                if not self.model:
                    return
                if not self.users and (time.monotonic() - self.last > IDLE or turns.game() or self.twice()):
                    return self.given_back()

    def given_back(self):
        with self.lock:
            opened, self.opened, self.model = self.opened, None, None
        if opened:
            with contextlib.suppress(Exception):
                opened.__exit__(None, None, None)

    def fits(self, model):
        """How much of the loaded model lies in the graphics card, 0 to 1. The rest makes it slow"""
        with contextlib.suppress(Exception):
            for one in model.ask("/api/ps", timeout=5).get("models", ()):
                if one.get("name") == model.name and one.get("size"):
                    self.on_card = one.get("size_vram", 0) / one["size"]
        return self.on_card


loan = Loan()
