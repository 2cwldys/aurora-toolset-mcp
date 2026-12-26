"""The panic key: Ctrl+Alt+End stops all control of the toolset, from any program, even halfway through an action."""
import contextlib
import ctypes
import threading
import time
from ctypes import wintypes

KEY = "Ctrl+Alt+End"
VK_CONTROL, VK_ALT, VK_END = 0x11, 0x12, 0x23


class PanicStop(Exception):
    pass


WATCHED = []  # the key of this program, for helpers that don't have it at hand
HEARS = []  # each is called at once when it is pressed, whatever is at work -> False if nothing had to be stopped
SAME = 0.5  # seconds: two ways watch the key, and both hear of one press


def watched():
    """The key of this program. There is one for all windows, so no stop is lost between two of them"""
    return WATCHED[-1] if WATCHED else PanicKey().start(alone=False)


def tone():
    """So the user hears that it worked. The tests replace it: they press this key again and again, beside somebody who sits at this computer"""
    ctypes.windll.user32.MessageBeep(0x10)


def rest(seconds):
    """Like time.sleep, but the panic key ends it at once."""
    WATCHED[-1].sleep(seconds) if WATCHED else time.sleep(seconds)


class PanicKey:
    """Watches in two ways, since each has a gap: a registered hotkey belongs to one program at a time, and polling
    can't see keys typed into programs that run as administrator."""
    def __init__(self):
        self.pressed, self.jobs, self.last, self.turn = threading.Event(), set(), float("-inf"), threading.Lock()

    def start(self, alone=True):
        """alone: also takes the key for this program, as long as it runs. Before the toolset is open it only looks: other programs may have a use for this key, too"""
        if self not in WATCHED:
            WATCHED.append(self)
        for job in (self._poll, *((self._hotkey,) if alone else ())):
            if job.__name__ not in self.jobs:
                self.jobs.add(job.__name__)
                threading.Thread(target=job, daemon=True).start()
        return self

    def stop_now(self):
        """Each press counts, also one while everything stands still: whoever has said "go on" and presses once more has thought better of it. The tone says that it stopped something, so a program that rests
        makes none"""
        with self.turn:
            now, before = time.monotonic(), self.last
            if self.pressed.is_set() and now - before < SAME:
                return
            self.last = now
            self.pressed.set()
        heard = []
        for hear in HEARS:
            with contextlib.suppress(Exception):  # it is stopped, whoever hears of it
                heard.append(hear())
        if not heard or any(one is not False for one in heard):
            tone()

    def check(self):
        if self.pressed.is_set():
            raise PanicStop(f"The user pressed the panic key ({KEY}).")

    def sleep(self, seconds):
        """Like time.sleep, but the panic key ends it at once."""
        self.pressed.wait(seconds)
        self.check()

    def clear(self):
        self.pressed.clear()

    def _hotkey(self):
        user32 = ctypes.windll.user32
        if not user32.RegisterHotKey(None, 1, 0x4003, VK_END):  # Ctrl + Alt, no repeat
            return  # another session has it; polling still works
        message = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            if message.message == 0x312:
                self.stop_now()

    def _poll(self):
        state, down = ctypes.windll.user32.GetAsyncKeyState, False
        state.restype = ctypes.c_short
        while True:
            was, down = down, all(state(key) < 0 for key in (VK_CONTROL, VK_ALT, VK_END))
            if down and not was:  # not once more for as long as it is held
                self.stop_now()
            time.sleep(0.02)
