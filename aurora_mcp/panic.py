"""The panic key: Ctrl+Alt+End stops all control of the toolset, from any program, even halfway through an action."""
import ctypes
import threading
import time
from ctypes import wintypes

KEY = "Ctrl+Alt+End"
VK_CONTROL, VK_ALT, VK_END = 0x11, 0x12, 0x23


class PanicStop(Exception):
    pass


WATCHED = []  # the key of this program, for helpers that don't have it at hand


def rest(seconds):
    """Like time.sleep, but the panic key ends it at once."""
    WATCHED[-1].sleep(seconds) if WATCHED else time.sleep(seconds)


class PanicKey:
    """Watches in two ways, since each has a gap: a registered hotkey belongs to one program at a time, and polling
    can't see keys typed into programs that run as administrator."""
    def __init__(self):
        self.pressed = threading.Event()

    def start(self):
        WATCHED.append(self)
        for job in (self._hotkey, self._poll):
            threading.Thread(target=job, daemon=True).start()
        return self

    def stop_now(self):
        if not self.pressed.is_set():
            self.pressed.set()
            ctypes.windll.user32.MessageBeep(0x10)  # so the user hears that it worked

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
        state = ctypes.windll.user32.GetAsyncKeyState
        state.restype = ctypes.c_short
        while True:
            if all(state(key) < 0 for key in (VK_CONTROL, VK_ALT, VK_END)):
                self.stop_now()
            time.sleep(0.02)
