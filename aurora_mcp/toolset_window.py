"""Eyes and hands: sees and drives nwtoolset.exe, and nothing else. Windows only.

Safety built in here:
  * screenshots black out every window that doesn't belong to the toolset
  * clicks are refused unless the toolset owns the pixel being clicked
  * typing is refused unless the toolset has keyboard focus
  * slamming the mouse into a screen corner stops the run (pyautogui fail-safe)
"""
import contextlib
import ctypes
import functools
import os
from pathlib import Path
import re
import subprocess
import threading
import time
from ctypes import wintypes

# Must happen before anything asks Windows for coordinates.
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except (AttributeError, OSError):
    ctypes.windll.user32.SetProcessDPIAware()

import pyautogui
import pyperclip
import win32api
import win32clipboard
import win32con
import win32gui
import win32process
from panic import watched
from PIL import Image, ImageChops, ImageGrab, ImageStat

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.05

EXE = "nwtoolset.exe"
MAX_W, MAX_H = 1600, 1000

KEYS = {
    "return": "enter", "backspace": "backspace", "escape": "esc", "page_up": "pageup",
    "page_down": "pagedown", "prior": "pageup", "next": "pagedown", "control": "ctrl",
    "control_l": "ctrl", "alt_l": "alt", "shift_l": "shift", "super": "win", "cmd": "win",
    "meta": "win", **{f"kp_{n}": f"num{n}" for n in range(10)},
    "numpad5": "num5", "plus": "+", "minus": "-", "del": "delete", "apps": "apps", "menu": "apps",
}
BLOCKED = [{"alt", "tab"}, {"alt", "f4"}, {"ctrl", "esc"}, {"ctrl", "alt", "delete"}, {"alt", "esc"}]

user32 = ctypes.windll.user32
WindowText = user32.SendMessageTimeoutW
WindowText.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPVOID,
                       wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t)]
WindowText.restype = wintypes.LPARAM


HELD = threading.Lock()
LOADING = 60  # seconds. So long at most a toolset is waited for that is loading something, beyond the time that was given


@contextlib.contextmanager
def attention(hwnd):
    """All questions to the toolset inside of this are answered in one go. It answers what waits for it, draws its view, and listens again only
    after that: one question in 1/60 second. While four helpers keep asking it something harmless, there is always a question waiting, and
    a hundred real ones go through before the next picture. For questions only: a click or key that is posted to it has to wait until this ends."""
    if not hwnd or not HELD.acquire(blocking=False):  # it listens already
        yield
        return
    going, out = [True], ctypes.c_size_t()

    def keep_asking():
        while going and WindowText(hwnd, 0, 0, None, win32con.SMTO_ABORTIFHUNG, 1000, ctypes.byref(out)):
            pass
    helpers = [threading.Thread(target=keep_asking, daemon=True) for _ in range(4)]
    try:
        for helper in helpers:
            helper.start()
        yield
    finally:
        going.clear()
        for helper in helpers:
            helper.join()
        HELD.release()


def in_one_go(work):
    """For a method that only reads from the toolset"""
    @functools.wraps(work)
    def reading(self, *args, **kwargs):
        with attention(self.main() if hasattr(self, "main") else None):
            return work(self, *args, **kwargs)
    return reading


def parse_keys(combo):
    keys = [KEYS.get(k.strip().lower(), k.strip().lower()) for k in combo.split("+") if k.strip()]
    # "altleft" and friends are the same keys, so they must meet the same blocks.
    keys = [re.sub(r"^(alt|ctrl|shift|win)(left|right)$", r"\1", k) for k in keys]
    if not keys:
        keys = ["+"]
    for key in keys:
        if key not in pyautogui.KEYBOARD_KEYS:
            raise ValueError(f"Unknown key {key!r}")
    if any(k.startswith("win") for k in keys) or any(b <= set(keys) for b in BLOCKED):
        raise ValueError(f"{combo} is blocked because it leaves or closes the toolset")
    return keys


def clipboard_contents():
    """Everything on the clipboard that is plain memory: text, files, pictures (as DIB), app formats."""
    saved = {}
    for _ in range(10):
        try:
            win32clipboard.OpenClipboard()
            break
        except Exception:
            time.sleep(0.05)
    else:
        return saved
    try:
        kind = win32clipboard.EnumClipboardFormats(0)
        while kind:
            # 2, 3, 9 and 14 are handles (bitmap, metafiles, palette), not memory. Windows rebuilds a bitmap from the DIB.
            if kind not in (2, 3, 9, 14):
                try:
                    saved[kind] = win32clipboard.GetClipboardData(kind)
                except Exception:
                    pass
            kind = win32clipboard.EnumClipboardFormats(kind)
    finally:
        win32clipboard.CloseClipboard()
    return saved


def restore_clipboard(saved):
    try:
        win32clipboard.OpenClipboard()
    except Exception:
        return
    try:
        win32clipboard.EmptyClipboard()
        for kind, data in saved.items():
            if kind == win32con.CF_HDROP:
                continue  # a file list can't be put back from its names alone
            try:
                win32clipboard.SetClipboardData(kind, data)
            except Exception:
                pass
    finally:
        win32clipboard.CloseClipboard()


class Busy(RuntimeError):
    """The toolset doesn't answer"""


class Gone(Busy):
    """A window that was there a moment ago"""


def pid_of(hwnd):
    thread, pid = win32process.GetWindowThreadProcessId(hwnd)
    return pid if thread else 0  # of a window that has just closed Windows names anybody as the owner


def names_module(titles, stem):
    """Whether a toolset title names exactly this module ('x' must not pass for 'x_agent')."""
    name = re.compile(rf"(?<![\w-]){re.escape(stem)}(?:\.mod)?(?![\w-])", re.I)
    return any(name.search(title) for title in titles)


OURS = set()  # the toolset this server works with, as Windows numbers its programs


def ours(hwnd):
    """The window, if it is the toolset's. Nothing is ever sent to a window of another program, or read from one"""
    if OURS and (owner := pid_of(hwnd)) and owner not in OURS:
        raise RuntimeError("That window belongs to another program. Nothing was done: only the toolset's own windows, popups and menus may be used.")
    return hwnd


def post(hwnd, message, first, second):
    try:
        win32gui.PostMessage(ours(hwnd), message, first, second)
    except win32gui.error:
        if win32gui.IsWindow(hwnd):
            raise
        raise Gone("That window has just closed. Look what is in front now.") from None


def exe_of(pid):
    try:
        handle = win32api.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION
    except Exception:
        return ""
    try:
        size = wintypes.DWORD(1024)
        buf = ctypes.create_unicode_buffer(1024)
        ctypes.windll.kernel32.QueryFullProcessImageNameW(
            wintypes.HANDLE(int(handle)), 0, buf, ctypes.byref(size))
        return buf.value.replace("/", "\\").rsplit("\\", 1)[-1].lower()
    finally:
        handle.Close()


def see_through(hwnd):
    """Hidden store apps and click-through overlays that don't really cover anything."""
    cloaked = wintypes.DWORD()
    ctypes.windll.dwmapi.DwmGetWindowAttribute(
        wintypes.HWND(hwnd), 14, ctypes.byref(cloaked), ctypes.sizeof(cloaked))
    style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
    return bool(cloaked.value) or bool(style & win32con.WS_EX_TRANSPARENT)


CAPTIONED = {"TButton", "TBitBtn", "TPanel", "TStaticText", "Static", "TCheckBox", "TRadioButton", "TGroupButton"}


def control_text(hwnd, limit=400):
    buf, got = ctypes.create_unicode_buffer(limit), ctypes.c_size_t()
    ours(hwnd)
    if win32gui.GetClassName(hwnd) in CAPTIONED:  # Windows keeps these itself. Asking the toolset waits until it has drawn its window
        user32.InternalGetWindowText(wintypes.HWND(hwnd), buf, limit)
        return buf.value
    WindowText(hwnd, win32con.WM_GETTEXT, limit, ctypes.cast(buf, wintypes.LPVOID),
               win32con.SMTO_ABORTIFHUNG, 500, ctypes.byref(got))
    return buf.value


class ToolsetWindow:
    """Uses the real mouse and keyboard. See background.py for the mode that leaves them free."""
    takes_mouse, fast = True, False
    origin = (0, 0)  # where the pictured monitor starts

    def __init__(self, exe=None, module=None, attach=False, wait=90):
        self.panic = watched().start()  # the same key as for the whole program: what was stopped before this window opened stays stopped
        self.pid = self._find_pid()
        if self.pid and not attach:
            raise RuntimeError("The toolset is already open. Close it first so the agent's own copy of the "
                               "module can be opened, or use attach if that copy is already open.")
        if not self.pid:
            if attach:
                raise RuntimeError("The toolset isn't running, so there is nothing to attach to.")
            if not exe:
                raise RuntimeError("The toolset isn't running.")
            self.exe = Path(exe)
            self._launch([str(exe)] + ([str(module)] if module else []), os.path.dirname(str(exe)))
            deadline = time.time() + wait
            while not self.pid and time.time() < deadline:
                time.sleep(1)
                self.pid = self._find_pid()
            if not self.pid:
                raise RuntimeError("The toolset didn't open a window in time.")
        OURS.clear()
        OURS.add(self.pid)
        self._measure((user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)))

    process = exe = None

    def _launch(self, command, folder):
        self.process = subprocess.Popen(command, cwd=folder)

    def stop(self):
        """Ends the toolset without saving, if it was started here. One that somebody else has opened is never touched"""
        if not self.process or self.process.pid != self.pid:
            raise RuntimeError("This toolset was not started by the agent, so it is left alone. Ask the user to close it")
        self.process.kill()
        self.process.wait(10)

    def ended(self):
        """None while the toolset runs, else how it ended: its exit code, or -1 if that isn't known"""
        if exe_of(self.pid) == EXE:
            return None
        code = self.process.poll() if self.process and self.process.pid == self.pid else None
        return -1 if code is None else code & 0xFFFFFFFF

    def _measure(self, screen):
        self.screen = screen
        self.scale = min(1.0, MAX_W / self.screen[0], MAX_H / self.screen[1])
        self.size = (round(self.screen[0] * self.scale), round(self.screen[1] * self.scale))

    # ---- windows -------------------------------------------------------
    @staticmethod
    def _top_level(minimized=False):
        found = []
        win32gui.EnumWindows(lambda h, _: found.append(h) or True, None)
        return [h for h in found if win32gui.IsWindowVisible(h) and (minimized or not win32gui.IsIconic(h))]

    @classmethod
    def _find_pid(cls):
        for hwnd in cls._top_level(minimized=True):
            if exe_of(pid_of(hwnd)) == EXE:
                return pid_of(hwnd)
        return None

    @classmethod
    def holds(cls, stem):
        """Whether a toolset that runs has this module open, whoever started it"""
        return names_module([win32gui.GetWindowText(hwnd) for hwnd in cls._top_level(minimized=True) if exe_of(pid_of(hwnd)) == EXE], stem)

    def windows(self):
        """Toolset windows, front to back."""
        out = []
        for hwnd in self._top_level():
            try:
                left, top, right, bottom = win32gui.GetWindowRect(hwnd)
                if pid_of(hwnd) == self.pid and right - left > 1 and bottom - top > 1:
                    out.append({"hwnd": hwnd, "class": win32gui.GetClassName(hwnd),
                                "title": win32gui.GetWindowText(hwnd),
                                "rect": (left, top, right, bottom)})
            except win32gui.error:
                continue  # it closed just now
        return out

    def rest(self, seconds):
        """A pause that gives the toolset, and whoever watches, a moment. Fast mode only waits until the toolset has handled everything."""
        if self.fast and hasattr(self, "caught_up"):
            self.caught_up(2)
            self.panic.check()
        else:
            self.panic.sleep(seconds)

    def listens(self):
        """Whether the toolset hears what it is told at this moment. While it loads something, it doesn't"""
        try:
            main = self.main() if hasattr(self, "main") else None
        except RuntimeError:  # it has been closed, and that is no work to wait for
            return True
        return not main or bool(WindowText(main, 0, 0, None, win32con.SMTO_ABORTIFHUNG, 100, ctypes.byref(ctypes.c_size_t())))

    def until(self, ready, seconds=5):
        """Waits until ready() answers something. -> that answer, or the last empty one when the time is over.
        3 seconds or more are for something that has to come, such as a window. That time stands still while the toolset is loading and hears nothing, for a minute at most."""
        end = time.time() + seconds
        most, look = end + (LOADING if seconds >= 3 else 0), time.time() + 0.5
        while True:
            try:
                got = ready()
            except Gone:  # a window closed while it was asked
                got = None
            if not got and most > end and time.time() >= min(look, end):
                look = time.time() + 0.5
                if not self.listens():
                    end = min(most, max(end, time.time() + 3))  # when it is back it still has 3 seconds to show what was asked for
            if got or time.time() >= end:
                return got
            self.panic.sleep(0.004 if self.fast else 0.03)

    def titles(self):
        return [win32gui.GetWindowText(h) for h in self._top_level(minimized=True) if pid_of(h) == self.pid]

    def shows_module(self, stem):
        return names_module(self.titles(), stem)

    def focus(self):
        front = win32gui.GetForegroundWindow()
        if front and pid_of(front) == self.pid:
            return
        for win in self.windows():
            if win32gui.IsWindowEnabled(win["hwnd"]):
                try:
                    # Windows only lets a process take focus after recent input; a zero-distance move counts.
                    win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, 0, 0, 0, 0)
                    win32gui.SetForegroundWindow(win["hwnd"])
                except Exception:
                    pass
                time.sleep(0.2)
                break
        front = win32gui.GetForegroundWindow()
        if not front or pid_of(front) != self.pid:
            raise RuntimeError("The toolset doesn't have keyboard focus and couldn't be brought to the front. "
                               "It may be closed or minimized, or running as administrator.")

    def front(self):
        """Class of the toolset window that has the keyboard."""
        self.focus()
        return win32gui.GetClassName(win32gui.GetForegroundWindow())

    # ---- seeing --------------------------------------------------------
    def _grab(self):
        self.focus()
        time.sleep(0.05)
        shot = ImageGrab.grab(bbox=(0, 0, *self.screen)).convert("RGB")
        clean = Image.new("RGB", self.screen)
        for hwnd in reversed(self._top_level()):  # back to front
            mine = pid_of(hwnd) == self.pid
            if not mine and see_through(hwnd):
                continue
            left, top, right, bottom = win32gui.GetWindowRect(hwnd)
            box = (max(0, left), max(0, top), min(self.screen[0], right), min(self.screen[1], bottom))
            if box[2] <= box[0] or box[3] <= box[1]:
                continue
            if mine:
                clean.paste(shot.crop(box), box[:2])
            else:
                clean.paste((0, 0, 0), box)
        return clean

    def screenshot(self):
        image = self._grab()
        return image if self.scale == 1 else image.resize(self.size, Image.LANCZOS)

    def zoom(self, region):
        x0, y0 = self.to_screen(region[:2])
        x1, y1 = self.to_screen((min(region[2], self.size[0] - 1), min(region[3], self.size[1] - 1)))
        if x1 <= x0 or y1 <= y0:
            raise ValueError("zoom region is empty")
        crop = self._grab().crop((x0, y0, x1, y1))
        grow = min(MAX_W / crop.width, MAX_H / crop.height, 4)
        return crop.resize((max(1, int(crop.width * grow)), max(1, int(crop.height * grow))), Image.LANCZOS)

    def controls(self):
        """Buttons, boxes and lists that Windows itself can name, in screenshot pixels."""
        lines = []
        for win in self.windows():
            lines.append(f"WINDOW {win['class']} {win['title']!r} at {self._box(win['rect'])}")
            children = []
            try:
                win32gui.EnumChildWindows(win["hwnd"], lambda h, _: children.append(h) or True, None)
            except Exception:
                pass  # windows with no children raise here
            for hwnd in children:
                if not win32gui.IsWindow(hwnd) or not win32gui.IsWindowVisible(hwnd):
                    continue
                state = "" if win32gui.IsWindowEnabled(hwnd) else " (disabled)"
                text = control_text(hwnd).replace("\r", "").replace("\n", " / ")[:80]
                lines.append(f"  {win32gui.GetClassName(hwnd)} {text!r} at "
                             f"{self._box(win32gui.GetWindowRect(hwnd))}{state}")
        return "\n".join(lines[:300])

    def _box(self, rect):
        return [round(v * self.scale) for v in rect]

    # ---- pointing ------------------------------------------------------
    def to_screen(self, point):
        x, y = point
        if not (0 <= x < self.size[0] and 0 <= y < self.size[1]):
            raise ValueError(f"({x}, {y}) is outside the {self.size[0]}x{self.size[1]} screenshot")
        return round(x / self.scale), round(y / self.scale)

    def window_at(self, point):
        """The toolset window that owns this pixel, or an error."""
        root = user32.GetAncestor
        root.restype, root.argtypes = wintypes.HWND, [wintypes.HWND, wintypes.UINT]
        hwnd = root(win32gui.WindowFromPoint(point), 2)
        if not hwnd or pid_of(hwnd) != self.pid:
            raise RuntimeError("That spot isn't part of the toolset, so the click was refused")
        return {"hwnd": hwnd, "class": win32gui.GetClassName(hwnd),
                "title": win32gui.GetWindowText(hwnd), "rect": win32gui.GetWindowRect(hwnd)}

    # ---- noticing that the area view changed ---------------------------
    def view_mark(self, points):
        """What the area view looks like now: the control under each corner, and a small picture around it."""
        controls = self._controls_under(points)
        image = self._grab()
        ox, oy = self.origin
        return {"points": points, "controls": [(h, win32gui.GetWindowRect(h)) for h in controls],
                "patches": [image.crop((x - ox - 24, y - oy - 24, x - ox + 24, y - oy + 24)) for x, y in points]}

    def _controls_under(self, points):
        return [win32gui.WindowFromPoint(p) for p in points]

    def view_moved(self, mark):
        now = self.view_mark(mark["points"])
        if now["controls"] != mark["controls"]:
            return True
        return any(max(ImageStat.Stat(ImageChops.difference(a, b)).mean) > 12
                   for a, b in zip(mark["patches"], now["patches"]))

    # ---- acting. All points here are real screen pixels. ---------------
    def click(self, point, button="left", count=1, held=None, then=None):
        """then: more places to click without letting go of the keys"""
        self.panic.check()
        places = [point, *(then or ())]
        for place in places:
            self.window_at(place)
        keys = parse_keys(held) if held else []
        self._with_keys(keys, lambda: [pyautogui.click(*place, clicks=count, interval=0.08, button=button) for place in places])

    def drag(self, start, end, held=None, button="left"):
        self.panic.check()
        self.window_at(start)
        self.window_at(end)

        def go():
            pyautogui.moveTo(*start)
            pyautogui.mouseDown(button=button)
            try:
                pyautogui.moveTo(*end, duration=0.4)
            finally:
                pyautogui.mouseUp(button=button)
        self._with_keys(parse_keys(held) if held else [], go)

    def move(self, point):
        self.window_at(point)
        pyautogui.moveTo(*point)

    def scroll(self, point, direction, amount, held=None):
        self.panic.check()
        self.move(point)
        step = 120 * int(amount)

        def go():
            if direction in ("up", "down"):
                pyautogui.scroll(step if direction == "up" else -step)
            else:
                win32api.mouse_event(0x1000, 0, 0, step if direction == "right" else -step, 0)
        self._with_keys(parse_keys(held) if held else [], go)

    def _with_keys(self, keys, action):
        if keys:
            self.focus()
        try:
            for key in keys:
                pyautogui.keyDown(key)
            action()
        finally:
            for key in reversed(keys):
                pyautogui.keyUp(key)

    def press(self, combo, repeat=1, hold=0):
        keys = parse_keys(combo)
        self.focus()
        for _ in range(int(repeat)):
            self.panic.check()
            if hold:
                self._with_keys(keys, lambda: time.sleep(min(float(hold), 10)))
            else:
                self.hotkey(*keys)

    def hotkey(self, *keys):
        pyautogui.hotkey(*keys)

    def save(self):
        self.press("ctrl+s")

    def type(self, text):
        self.focus()
        if len(text) > 40 or not text.isascii():
            self._paste(text)
        else:
            for letter in text:
                self.panic.check()
                pyautogui.write(letter)

    def _paste(self, text):
        old = clipboard_contents()
        try:
            pyperclip.copy(text.replace("\r\n", "\n").replace("\n", "\r\n"))
            time.sleep(0.1)
            self.hotkey("ctrl", "v")
            time.sleep(0.4)
        finally:
            restore_clipboard(old)

    def replace_editor_text(self, code):
        """Replace everything in the focused editor, then copy it back out to compare."""
        self.panic.check()
        self.focus()
        self.hotkey("ctrl", "a")
        self._paste(code)
        old, marker = clipboard_contents(), "aurora-agent-nothing-copied"
        try:
            pyperclip.copy(marker)
            self.hotkey("ctrl", "a")
            self.hotkey("ctrl", "c")
            time.sleep(0.4)
            got = pyperclip.paste()
        finally:
            restore_clipboard(old)
        self.hotkey("ctrl", "home")
        return "" if got == marker else got
