"""What the agent needs of whatever shows its talk: the terminal, the window, or a trial. What all of them do alike is done here. What a screen can't show it leaves out,
so the agent never asks which one it has."""
import asyncio
import threading

YES_NO = (("yes", "Yes"), ("no", "No"))


class Screen:
    real = True  # a person sits before it, who can answer
    beside = "  Your browser shows it, and follows what is built."  # said when the preview opens
    chooses = False  # whether another model can be chosen in it

    def __init__(self):
        self.lines, self.arrived, self.lock = [], threading.Event(), threading.RLock()
        self.doing, self.since, self.last_key, self.closed = "", 0.0, 0.0, False
        self.part = ""  # how far that is: "3 of 12, two guards at the gate"
        self.on_escape = lambda: None  # stops what is in work
        self.on_leave = lambda: None  # also ends an open question, for nobody is there any more

    microphone = False  # whether it has a microphone of its own beside the box. Else the key of Hex does it, and one line says so

    # ---- what the user says ------------------------------------------------
    def enter(self, line):
        """A line that counts as typed"""
        with self.lock:
            self.lines.append(line)
        self.arrived.set()

    def heard(self, shown, line):
        """They said it on the preview page. shown: how it looks in the talk"""
        self.enter(line)

    def said(self):
        """What was typed since last time."""
        with self.lock:
            lines, self.lines = self.lines, []
            self.arrived.clear()
        return lines

    async def next(self):
        while not self.lines:
            await asyncio.sleep(0.05)
        with self.lock:
            return self.lines.pop(0)

    # ---- what the talk shows -------------------------------------------------
    def asks(self, question, choices=YES_NO, other=""):
        """A question with its answers: [(what is typed, its name)], and what else they may say"""
        typed = [one for one, _ in choices]
        self.answer(f"{question} ({', '.join([*typed, other])})" if other else f"{question} ({' / '.join(typed)})" if not typed[0].isdigit() else
                    f"{question}\n" + ", ".join(f"{one} {name}" for one, name in choices))

    # ---- what not every screen has a place for -----------------------------------
    def hello(self, model):
        """The program begins, with this model"""

    def earlier(self, began, ago):
        """There is a talk to go on with"""

    def ready(self):
        """The model is loaded"""

    def rests(self, talks):
        """Nothing is in work, and the next wish is awaited"""

    def fresh(self, told=(), words=""):
        """Another talk. told: what was said in it before, as [(you, answer, step or did, the words)]. words: how to say it where nothing else shows it"""
        if words:
            self.note(words)

    def far(self, words, done=0, total=0):
        """How far the step is that runs now: "two guards at the gate", the third of twelve"""
        self.part = f"{done} of {total}, {words}" if total else words

    def did(self, fine, text):
        """What came of the last step"""

    def picture(self, data, about):
        """What the agent sees of its work, as base64"""

    def now(self, what, **how):
        """How something is at the moment: the open module, fast mode"""
