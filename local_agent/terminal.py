"""The chat window in the terminal. You can type at any time: answers appear above the line you are typing."""
import os
import re
import shutil
import sys
import threading
import time
import unicodedata

from screen import Screen

GOLD, GREEN, BLUE, RED, DIM, BOLD, PLAIN = ("\x1b[38;5;179m", "\x1b[38;5;78m", "\x1b[38;5;75m", "\x1b[38;5;203m", "\x1b[90m",
                                            "\x1b[1m", "\x1b[0m")
SPIN = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
CODES = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
UNSAFE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")


def safe(text):
    """Text from a model or a module must not be able to steer the terminal."""
    return UNSAFE.sub("", CODES.sub("", text))


def width_of(text):
    return sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def wrapped(text, width):
    """Lines of at most this width, broken at spaces."""
    out = []
    for line in text.split("\n"):
        lead = re.match(r"\s*(?:[-*•]\s+|\d+[.)]\s+)?", line)[0]
        now = lead
        for word in line[len(lead):].split(" "):
            while width_of(word) > width - len(lead) > 0:
                room = width - len(lead)
                if now.strip():
                    out.append(now.rstrip())
                out.append(" " * len(lead) + word[:room])
                word, now = word[room:], " " * len(lead)
            if width_of(now + word) > width and now.strip():
                out.append(now.rstrip())
                now = " " * len(lead)
            now += word + " "
        out.append(now.rstrip())
    return out


class Terminal(Screen):
    def __init__(self, keys=None, out=None):
        super().__init__()
        self.out = out or sys.stdout
        self.real = bool(keys) or (sys.stdin.isatty() and self.out.isatty())
        self.typed, self.at, self.past, self.back, self.drawn = "", 0, [], 0, 0
        if self.real:
            if os.name == "nt":
                os.system("")  # switches on colors in the Windows console
            for stream in (sys.stdout, sys.stdin):
                if hasattr(stream, "reconfigure"):
                    stream.reconfigure(encoding="utf-8", errors="replace")
        self.key = keys or (self._console_key if self.real else None)

    def start(self):
        threading.Thread(target=self._type if self.real else self._read, daemon=True).start()
        if self.real:
            threading.Thread(target=self._tick, daemon=True).start()
        return self

    # ---- showing ---------------------------------------------------------
    def _wide(self):
        return max(30, min(shutil.get_terminal_size((100, 30)).columns, 120)) - 1

    def _wipe(self):
        """Takes the status and typing lines away, leaving the cursor where they began."""
        if self.drawn:
            self.out.write("\r\x1b[2K" + "\x1b[1A\x1b[2K" * (self.drawn - 1))
        self.drawn = 0

    def _draw(self):
        if not self.real or self.closed:
            return
        wide = self._wide()
        rows = []
        if self.doing:
            spent = int(time.time() - self.since)
            left = f"{SPIN[int(time.time() * 10) % len(SPIN)]} {self.doing}{f': {self.part}' if self.part else ''}"[:max(10, wide - 48)]
            rows.append(f"{GREEN}{left}{DIM}  {spent}s · Esc or Ctrl+Alt+End stops{PLAIN}")
        room = wide - 3
        start = 0
        while width_of(self.typed[start:self.at]) > room - 1:
            start += 1
        view = self.typed[start:]
        while width_of(view) > room:
            view = view[:-1]
        hint = "" if self.typed else DIM + ("Type to add or change something" if self.doing else "What shall I build?")[:room] + PLAIN
        rows.append(f"{GOLD}❯{PLAIN} {view}{hint}")
        self.out.write("\n".join(rows) + f"\r\x1b[{2 + width_of(self.typed[start:self.at])}C")
        self.drawn = len(rows)

    def redraw(self):
        with self.lock:
            if self.real and not self.closed:
                self.out.write("\x1b[?25l")
                self._wipe()
                self._draw()
                self.out.write("\x1b[?25h")
                self.out.flush()

    def show(self, text, color="", mark="", mark_color=""):
        """Print above the typing line."""
        text = safe(text)
        with self.lock:
            self._wipe()
            pad = " " * width_of(mark)
            for number, line in enumerate(wrapped(text, self._wide() - len(pad))):
                head = f"{mark_color if self.real else ''}{mark}{PLAIN if self.real else ''}" if not number and mark else pad
                self.out.write(head + (f"{color}{line}{PLAIN}" if color and self.real else line) + "\n")
            self._draw()
            self.out.flush()

    def answer(self, text):
        self.show(text, mark="● ", mark_color=GOLD)

    def more(self, text):
        self.show(text, mark="  ")

    def step(self, text):
        self.show(text, DIM, "  › ", BLUE)

    def trouble(self, text):
        self.show(text, RED, "  ! ", RED)

    def note(self, text):
        self.show(text, DIM, "  ")

    def hello(self, model):
        print(f"\n  {GOLD}Aurora toolset agent{PLAIN}  {DIM}{model}, on this computer only{PLAIN}\n"
              f"  {DIM}Type at any time. Esc or Ctrl+Alt+End stops, /help shows more.{PLAIN}\n")

    def earlier(self, began, ago):
        self.note(f"Last talk, {ago}: \"{began[:60]}\". /resume goes on with it.")

    def ready(self):
        self.note("Ready.")

    def heard(self, shown, line):
        self.show(shown, BOLD, "❯ ", GOLD)
        self.enter(line)

    def status(self, doing=""):
        with self.lock:
            if doing != self.doing:
                self.doing, self.since, self.part = doing, time.time(), ""
        self.redraw()

    def _tick(self):
        while not self.closed:
            time.sleep(0.12)
            if self.doing:
                self.redraw()

    # ---- typing ----------------------------------------------------------
    @staticmethod
    def _console_key():
        """One key: a letter, or a name such as 'left'."""
        import msvcrt
        key = msvcrt.getwch()
        if key in "\x00\xe0":
            return {"H": "up", "P": "down", "K": "left", "M": "right", "G": "home", "O": "end", "S": "delete"}.get(msvcrt.getwch(), "other")
        return " " if key in "\r\n" and msvcrt.kbhit() else key  # more is waiting already: this is the middle of something that was spoken or pasted, and nobody has pressed Enter

    def press(self, key):
        """What a key does to the typing line."""
        self.last_key = time.time()
        with self.lock:
            if key in ("\r", "\n"):
                line = self.typed.strip()
                self.typed, self.at, self.back = "", 0, 0
                if line:
                    self.past.append(line)
                    self.show(line, BOLD, "❯ ", GOLD)
                    self.enter(line)
            elif key == "\x1b":
                if self.typed:
                    self.typed, self.at = "", 0
                else:
                    self.on_escape()
            elif key == "\x03":
                if self.doing:
                    self.on_escape()
                else:
                    self.enter("/quit")
            elif key == "\x16":  # most terminals paste by themselves. This one hands the keys on, and what was spoken with Hex would be missed without a word
                self.note("This terminal doesn't paste with Ctrl+V. Click into it with the right mouse button instead.")
            elif key == "\x08":
                if self.at:
                    self.typed, self.at = self.typed[:self.at - 1] + self.typed[self.at:], self.at - 1
            elif key == "delete":
                self.typed = self.typed[:self.at] + self.typed[self.at + 1:]
            elif key in ("up", "down"):
                self.back = max(0, min(len(self.past), self.back + (1 if key == "up" else -1)))
                self.typed = self.past[-self.back] if self.back else ""
                self.at = len(self.typed)
            elif key in ("left", "right", "home", "end"):
                self.at = {"left": max(0, self.at - 1), "right": min(len(self.typed), self.at + 1), "home": 0,
                           "end": len(self.typed)}[key]
            elif len(key) == 1 and key.isprintable():
                self.typed, self.at = self.typed[:self.at] + key + self.typed[self.at:], self.at + 1
        self.redraw()

    def _type(self):
        while not self.closed:
            key = self.key()
            if key is None:
                return
            self.press(key)

    def _read(self):
        """Input that comes from a file or another program."""
        for line in sys.stdin:
            if line.strip():
                self.enter(line.strip())
        self.enter("/quit")

    def typing(self, patience=20):
        """Is the user in the middle of a line?"""
        return bool(self.typed.strip()) and not self.typed.startswith("/") and time.time() - self.last_key < patience

    def close(self):
        with self.lock:
            self._wipe()
            self.closed = True
            self.out.flush()
