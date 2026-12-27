"""Drives the toolset with window messages, so it has a pointer of its own and yours stays free.

The toolset can sit behind other windows. Pictures come from the toolset itself, not from the screen.
"""
import contextlib
import ctypes
import math
import re
import struct
import subprocess
import threading
import time
from ctypes import wintypes

import win32api
import win32con
import win32gui
import win32process
from PIL import Image, ImageChops

import colortext
import panic
import pitfalls
from forms import Forms
from pointer import Pointer, Ring
from file_window import FileWindow
from shield import Pace, Pasteboard, shield
from tables import Tables
from toolset_window import (Busy, Gone, WindowText, ToolsetWindow, control_text, in_one_go, ours, parse_keys, pid_of, post, user32)

gdi32 = ctypes.WinDLL("gdi32")
gdi32.CreateDIBSection.restype = gdi32.SelectObject.restype = ctypes.c_void_p

MODIFIERS = {"shift": (0x10, 0xA0), "ctrl": (0x11, 0xA2), "alt": (0x12, 0xA4)}
BUTTONS = {"left": (0x201, 0x202, 0x203, 1), "right": (0x204, 0x205, 0x206, 2), "middle": (0x207, 0x208, 0x209, 16)}
CODES = {"enter": 13, "esc": 27, "tab": 9, "space": 32, "backspace": 8, "delete": 46, "insert": 45, "home": 36, "end": 35,
         "pageup": 33, "pagedown": 34, "left": 37, "up": 38, "right": 39, "down": 40, "apps": 93,
         **{f"f{n}": 111 + n for n in range(1, 13)}, **{f"num{n}": 96 + n for n in range(10)}}
EXTENDED = {33, 34, 35, 36, 37, 38, 39, 40, 45, 46, 93}
# Buttons under the area view, left to right. Three more act on the selected object.
CAMERA = ("left", "right", "up", "down", "rotate_left", "rotate_right", "tilt_down", "tilt_up", "zoom_in", "zoom_out")
KEYPAD = {"reset": 0x65, "left": 0x64, "right": 0x66, "up": 0x68, "down": 0x62, "zoom_in": 0x6B, "zoom_out": 0x6D}  # the same on the number pad
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.VirtualAllocEx.restype = ctypes.c_void_p
kernel32.VirtualAllocEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
kernel32.VirtualFreeEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD]
for _call in (kernel32.ReadProcessMemory, kernel32.WriteProcessMemory):
    _call.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                      ctypes.POINTER(ctypes.c_size_t)]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


class GuiThreadInfo(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("flags", wintypes.DWORD), ("active", wintypes.HWND),
                ("focus", wintypes.HWND), ("capture", wintypes.HWND), ("menu", wintypes.HWND),
                ("moving", wintypes.HWND), ("caret", wintypes.HWND), ("caret_at", wintypes.RECT)]


def words_of(name):
    """A row of a list as people read it, in small letters. The toolset shows the signs of a color there, <c...>Chest of Embers</c>, and hardly anybody looks for it with them"""
    return colortext.plain(name).strip().lower()


class Scratch:
    """A small buffer inside the toolset, for lists that only answer through memory. Its own data is never touched."""
    def __init__(self, pid, size=4096):
        self.handle = kernel32.OpenProcess(0x38, False, pid)
        self.at = kernel32.VirtualAllocEx(self.handle, None, size, 0x3000, 4) if self.handle else None
        if not self.at:
            raise RuntimeError("Windows doesn't allow reading the toolset's lists. Is it running as administrator?")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        kernel32.VirtualFreeEx(self.handle, self.at, 0, 0x8000)
        kernel32.CloseHandle(self.handle)

    def write(self, data, offset=0):
        kernel32.WriteProcessMemory(self.handle, self.at + offset, data, len(data), None)

    def read(self, size, offset=0):
        buf = ctypes.create_string_buffer(size)
        kernel32.ReadProcessMemory(self.handle, self.at + offset, buf, size, None)
        return buf.raw

    def text(self, offset=0):
        return self.read(500, offset).decode("utf-16le", "replace").split("\0")[0]


# The agent works in its own copy only: these would open another module, or write over one.
LOCKED = {"fileopen", "filesaveas", "fileclose", "fileexit"}
PANELS = {"modulecontents", "palette"}  # these menu commands show or hide a panel, and the toolset remembers it


PATIENCE = 25  # seconds. After something was brought in, for example, it answers nothing for a while, and that is no fault


def ask(hwnd, message, first=0, second=0, patience=PATIENCE):
    """Send a message and get its answer. If the toolset is busy it is waited for, so many seconds at most."""
    out, end = ctypes.c_size_t(), time.time() + patience
    while not WindowText(ours(hwnd), message, first, second, win32con.SMTO_ABORTIFHUNG, 3000, ctypes.byref(out)):
        if not win32gui.IsWindow(hwnd):
            raise Gone("That window has just closed. Look what is in front now.")
        while time.time() < end and not WindowText(hwnd, 0, 0, None, win32con.SMTO_ABORTIFHUNG, 1000, ctypes.byref(out)):  # asked again only when it listens
            panic.rest(0.1)
        if time.time() >= end:
            raise Busy("The toolset isn't answering. It may be busy: wait, then look.")
    return out.value


class PointerGuard:
    """The toolset sometimes throws the real pointer to the middle of the main screen. This puts it back."""
    def __init__(self, seconds=1.5):
        self.seconds, self.middle = seconds, (user32.GetSystemMetrics(0) // 2, user32.GetSystemMetrics(1) // 2)
        self.until = None

    def __enter__(self):
        self.thread = threading.Thread(target=self._watch, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.until = time.time() + self.seconds  # it can happen a moment after the action

    def _watch(self):
        last = self.middle
        while self.until is None or time.time() < self.until:
            try:
                here = win32api.GetCursorPos()
                far = abs(here[0] - last[0]) + abs(here[1] - last[1]) > 60
                if here == self.middle and far:
                    win32api.SetCursorPos(last)
                else:
                    last = here
            except Exception:
                pass  # the lock screen has no pointer
            time.sleep(0.004)


ROW_WAITS = 43  # the clock of a tree of Windows: half a second after a click it brings that row into view again, whatever was done since. Told now, it is over
BUSY = re.compile(r"Toolset: |^(Loading|Saving|Closing)\b", re.I)  # titles of its progress windows


class GuiThread(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("flags", wintypes.DWORD), *[(n, wintypes.HWND) for n in
                ("active", "focus", "capture", "menu", "moving", "caret")], ("box", wintypes.RECT)]


def mouse_holder(thread):
    """The window that has captured the mouse in that thread, or None."""
    info = GuiThread(size=ctypes.sizeof(GuiThread))
    return info.capture if ctypes.windll.user32.GetGUIThreadInfo(thread, ctypes.byref(info)) else None


class BackgroundWindow(Forms, Tables, FileWindow, ToolsetWindow):
    takes_mouse = False
    pace, hurried = None, 0  # see hurry()

    def __init__(self, *args, **kwargs):
        self.at, self.camera_eye, self._rows, self.faults = None, None, {}, []  # faults: of the toolset itself, closed by heal() and not told yet
        self.origin, self.clicked, self.shielded, self.own = (0, 0), None, False, None
        super().__init__(*args, **kwargs)
        self._shield(self.pid)  # does nothing new if the toolset was started here
        self._place()
        front = lambda: next((w["hwnd"] for w in self.windows()), None)
        self.pointer, self.ring = Pointer(front), Ring(self.windows, lambda: not self.panic.pressed.is_set())

    def _launch(self, command, folder):
        info = subprocess.STARTUPINFO()
        info.dwFlags, info.wShowWindow = subprocess.STARTF_USESHOWWINDOW, win32con.SW_SHOWNOACTIVATE
        self.process = subprocess.Popen(command, cwd=folder, startupinfo=info)
        self._shield(self.process.pid)

    def _shield(self, pid):
        """Without it the work still goes on: the pointer guard then puts your pointer back after a jump."""
        if not self.shielded:
            try:
                calls, self.own = shield(pid)
                self.shielded = "SetCursorPos" in calls
            except (RuntimeError, OSError):
                self.shielded = False

    def hurry(self):
        """In fast mode the toolset doesn't wait for the screen for the next seconds. calm() ends it"""
        if self.fast and time.time() > self.hurried:
            self.hurried = time.time() + 1
            try:
                self.pace = self.pace or Pace(self.pid)
                self.pace.hurry(3)
            except (RuntimeError, OSError, struct.error):  # it works without it, only not as fast
                self.hurried = math.inf

    def calm(self):
        if self.pace and self.hurried < math.inf:
            self.hurried = 0
            try:
                self.pace.hurry(0)
            except (RuntimeError, OSError):
                pass  # the toolset is closed

    # ---- windows -------------------------------------------------------
    def main(self):
        for hwnd in self._top_level(minimized=True):
            if pid_of(hwnd) == self.pid and win32gui.GetClassName(hwnd) == "TfrmFrame":
                return hwnd
        return None

    def _place(self):
        """Pictures cover the toolset's windows and nothing else."""
        for hwnd in self._top_level(minimized=True):
            if pid_of(hwnd) == self.pid and win32gui.IsIconic(hwnd):
                win32gui.ShowWindow(hwnd, win32con.SW_SHOWNOACTIVATE)
        main = self.main()
        if main:
            left, top, right, bottom = win32gui.GetWindowRect(main)
            if right - left < 1200 or bottom - top < 800:
                area = win32api.GetMonitorInfo(win32api.MonitorFromWindow(main, 2))["Work"]
                win32gui.SetWindowPos(main, 0, area[0] + 20, area[1] + 20, min(1600, area[2] - area[0] - 40),
                                      min(960, area[3] - area[1] - 40), win32con.SWP_NOACTIVATE | win32con.SWP_NOZORDER)
            boxes = [w["rect"] for w in self.windows()] or [win32gui.GetWindowRect(main)]
            box = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
            self.origin = tuple(box[:2])
            self._measure((box[2] - box[0], box[3] - box[1]))

    def focus(self):
        """Nothing to do: messages reach the toolset wherever it is."""
        if not self.windows():
            raise RuntimeError("The toolset has no open window. It may have been closed.")

    def front(self):
        return self.form()["class"]

    def to_screen(self, point):
        x, y = super().to_screen(point)
        return x + self.origin[0], y + self.origin[1]

    def _box(self, rect):
        ox, oy = self.origin
        return [round(v * self.scale) for v in (rect[0] - ox, rect[1] - oy, rect[2] - ox, rect[3] - oy)]

    def window_at(self, point):
        for win in self.windows():
            left, top, right, bottom = win["rect"]
            if left <= point[0] < right and top <= point[1] < bottom:
                if not win32gui.IsWindowEnabled(win["hwnd"]):
                    raise pitfalls.Covered("That window is waiting for a dialog. Look, and answer the dialog first.")
                return win
        raise RuntimeError("That spot isn't part of the toolset, so the click was refused")

    def control_at(self, point):
        """The innermost control under a point, and the point inside it."""
        hwnd = self.window_at(point)["hwnd"]
        while True:
            inside = win32gui.ScreenToClient(hwnd, point)
            child = win32gui.ChildWindowFromPointEx(hwnd, inside, 1)  # skip hidden ones
            if not child or child == hwnd:
                break
            hwnd = child
        if not win32gui.IsWindowEnabled(hwnd):
            raise RuntimeError("That control is greyed out, so nothing was clicked")
        left, top, right, bottom = win32gui.GetClientRect(hwnd)
        if not (left <= inside[0] < right and top <= inside[1] < bottom):
            raise RuntimeError("That spot is a scroll bar, menu bar or border, which can't be clicked in the background. "
                               "Use scroll, choose_menu or choose_item instead.")
        return hwnd, inside

    # ---- seeing --------------------------------------------------------
    def _grab(self):
        self._place()
        clean = Image.new("RGB", self.screen)
        for win in reversed(self.windows()):  # back to front
            try:
                image, (left, top) = self._picture_of(win)
            except (win32gui.error, RuntimeError):
                if win32gui.IsWindow(win["hwnd"]):
                    raise
                continue  # it closed just now, such as the loading picture
            clean.paste(image, (left - self.origin[0], top - self.origin[1]))
        return clean

    def _view(self):
        """The 3D view of the open area, if there is one."""
        main = self.main()
        viewer = main and next((h for h in self._children(main) if win32gui.GetClassName(h) == "TfrmViewerArea"), None)
        return viewer and next((h for h in self._children(viewer) if win32gui.GetClassName(h) == "TScrollBox"), None)

    def _picture_of(self, win):
        if win["class"] != "#32768":  # Windows doesn't offer its menus for capture
            try:
                from capture import Camera  # Wine lacks what this needs
                if self.camera_eye is None:
                    self.camera_eye = Camera()
                return self.camera_eye.picture(win["hwnd"])
            except (RuntimeError, OSError, ImportError):
                pass
        return self._printed(win)

    @staticmethod
    def _printed(win):
        """The older way: asks the window to draw itself, which can flicker."""
        left, top, right, bottom = win["rect"]
        (width, height), hwnd = (right - left, bottom - top), win["hwnd"]
        # 32 bits a pixel, first row at the top. Without win32ui, which needs files that Wine doesn't have.
        head = struct.pack("<IiiHHIIiiII", 40, width, -height, 1, 32, 0, 0, 0, 0, 0, 0)
        window_dc, bits = win32gui.GetWindowDC(hwnd), ctypes.c_void_p()
        target = win32gui.CreateCompatibleDC(window_dc)
        bitmap = gdi32.CreateDIBSection(wintypes.HDC(target), head, 0, ctypes.byref(bits), None, 0)
        try:
            if not bitmap:
                raise RuntimeError("Windows gave no memory for a picture")
            before = gdi32.SelectObject(wintypes.HDC(target), wintypes.HGDIOBJ(bitmap))
            user32.PrintWindow(wintypes.HWND(hwnd), wintypes.HDC(target), 2)
            gdi32.GdiFlush()
            data = ctypes.string_at(bits, width * height * 4)
            gdi32.SelectObject(wintypes.HDC(target), wintypes.HGDIOBJ(before))
            return Image.frombuffer("RGB", (width, height), data, "raw", "BGRX", 0, 1), (left, top)
        finally:
            gdi32.DeleteObject(wintypes.HGDIOBJ(bitmap))
            win32gui.DeleteDC(target)
            win32gui.ReleaseDC(hwnd, window_dc)

    def _controls_under(self, points):
        return [self.control_at(p)[0] for p in points]

    # ---- pointing ------------------------------------------------------
    @staticmethod
    def _held(held):
        keys = parse_keys(held) if held else []
        if set(keys) - set(MODIFIERS):
            raise ValueError("In the background only shift, ctrl and alt can be held. Use move_camera for the camera.")
        return keys

    def point_at(self, point, pressed=False):
        """Move the agent's own cursor: the one the toolset believes in, and the picture of it that the user sees."""
        if self.own:
            try:
                self.own.set(*point, self._under(tuple(point)))
            except (RuntimeError, OSError):
                self.own = None
        self.at = tuple(point)
        self.pointer.show(*point, pressed=pressed)

    def _under(self, point):
        """The toolset's control at a point, or 0."""
        try:
            return self.control_at(point)[0]
        except (RuntimeError, ValueError, win32gui.error):
            return 0

    def frame(self):
        """A picture and where the agent's cursor is in it."""
        image = self._grab()
        return image, (self.at[0] - self.origin[0], self.at[1] - self.origin[1]) if self.at else None

    def _post(self, hwnd, message, flags, at):
        post(hwnd, message, flags, win32api.MAKELONG(at[0] & 0xFFFF, at[1] & 0xFFFF))

    def click(self, point, button="left", count=1, held=None, times=1, then=None):
        """count 2 is a double click. times: that many single ones, one after the other, with the keys held all the while. then: more places to
        click with what is on the brush. The toolset keeps it there while shift is held, and has to see that key itself go down."""
        self.panic.check()
        keys, (hwnd, at) = self._held(held), self.control_at(point)
        down, up, double, flag = BUTTONS[button]
        extra = (4 if "shift" in keys else 0) | (8 if "ctrl" in keys else 0)

        def go():
            self.point_at(point)
            self._post(hwnd, 0x200, extra, at)
            time.sleep(0 if self.fast else 0.05)
            self.point_at(point, pressed=True)
            for number in range(count * times):
                self._post(hwnd, double if number == 1 and count == 2 else down, flag | extra, at)
                time.sleep(0 if self.fast else 0.04)
                self._post(hwnd, up, extra, at)
                time.sleep(0 if self.fast else 0.05)

        def go_on():
            nonlocal point, hwnd, at
            if then is not None:
                post(hwnd, 0x100, 0x10, 0x2A0001)
            go()
            for point in then or ():
                self.rest(0.15)
                hwnd, at = self.control_at(point)
                go()
            if then is not None:
                self.rest(0.15)
                post(hwnd, 0x101, 0x10, 0xC02A0001 - (1 << 32))
        with PointerGuard():
            self._with_keys(keys, go_on, hwnd)
        if win32gui.IsWindow(hwnd) and win32gui.GetClassName(hwnd) == "TTreeView":
            post(hwnd, 0x113, ROW_WAITS, 0)
        self.pointer.show(*point)
        self.clicked = hwnd

    def drag(self, start, end, held=None, button="left", quick=False):
        """quick: only a few steps on the way, for selecting tiles"""
        self.panic.check()
        keys, (hwnd, at) = self._held(held), self.control_at(start)
        self.control_at(end)  # refuses a spot outside the toolset
        down, up, _, flag = BUTTONS[button]
        extra = (4 if "shift" in keys else 0) | (8 if "ctrl" in keys else 0)

        def go():
            self._post(hwnd, 0x200, extra, at)
            self._post(hwnd, down, flag | extra, at)
            # Once an item is picked up, a hidden window of the toolset takes the mouse, so ask each time who has it.
            thread = win32process.GetWindowThreadProcessId(hwnd)[0]
            def holder():
                return mouse_holder(thread) or hwnd
            try:
                steps = 3 if quick else 12
                for step in range(1, steps + 3):
                    self.panic.sleep(0.02 if quick else 0.04)
                    spot = [round(a + (b - a) * min(step, steps) / steps) for a, b in zip(start, end)]
                    self.point_at(spot, pressed=True)
                    to = holder()
                    self._post(to, 0x200, flag | extra, win32gui.ScreenToClient(to, tuple(spot)))
            finally:
                to = holder()
                self._post(to, up, extra, win32gui.ScreenToClient(to, tuple(end)))
        with PointerGuard():
            self._with_keys(keys, go, hwnd)

    def scroll(self, point, direction, amount, held=None):
        self.panic.check()
        keys, (hwnd, _) = self._held(held), self.control_at(point)
        sideways = direction in ("left", "right")
        step = 120 if direction in ("up", "right") else -120
        extra = (4 if "shift" in keys else 0) | (8 if "ctrl" in keys else 0)
        self.point_at(point)
        for _ in range(int(amount)):
            self.panic.check()
            post(hwnd, 0x20E if sideways else 0x20A, win32api.MAKELONG(extra, step & 0xFFFF),
                                 win32api.MAKELONG(point[0] & 0xFFFF, point[1] & 0xFFFF))
            time.sleep(0.03)

    # ---- keys ----------------------------------------------------------
    def target(self):
        """The control that would get typing."""
        info = GuiThreadInfo(size=ctypes.sizeof(GuiThreadInfo))
        front = self.form()["hwnd"]
        user32.GetGUIThreadInfo(win32process.GetWindowThreadProcessId(front)[0], ctypes.byref(info))
        for hwnd in (info.focus, self.clicked):
            if hwnd and win32gui.IsWindow(hwnd) and user32.GetAncestor(hwnd, 2) == front:
                return hwnd
        return front

    def caught_up(self, seconds=15):
        """Wait until the toolset has handled everything posted to it so far. -> did it?
        A posted message can't be watched, so a harmless one that leaves a trace follows it: a tree's scroll time."""
        self.hurry()
        tree = next((h for h in self._children(self.main()) if win32gui.GetClassName(h) == "TTreeView"), None)
        if not tree:
            time.sleep(0.3)
            return True
        self.token = 200 + (getattr(self, "token", 200) - 199) % 100
        post(tree, 0x1121, self.token, 0)
        end = time.time() + seconds
        while time.time() < end:
            try:
                if ask(tree, 0x1122, patience=0) == self.token:
                    return True
            except RuntimeError:
                pass  # too busy to answer yet
            self.panic.sleep(0.001 if self.fast else 0.01)
        return False

    def _with_keys(self, keys, action, hwnd=None):
        """Hold modifiers for the toolset only, by lending its thread our key state for a moment."""
        if not keys:
            try:
                if self.own:
                    self.own.hold(())  # the user may be holding shift in another window
                action()
                return self.caught_up()
            finally:
                if self.own:
                    self.own.hold(None)
        if not self.caught_up():
            raise RuntimeError("The toolset is busy, so nothing was pressed. Wait and look.")
        mine, theirs = win32api.GetCurrentThreadId(), win32process.GetWindowThreadProcessId(hwnd or self.target())[0]
        if not user32.AttachThreadInput(mine, theirs, True):
            raise RuntimeError("Windows refused to hold that key for the toolset")
        before = (ctypes.c_ubyte * 256)()
        user32.GetKeyboardState(before)
        held = (ctypes.c_ubyte * 256).from_buffer_copy(before)
        for key in keys:
            for code in MODIFIERS[key]:
                held[code] = 0x80
        try:
            if self.own:
                self.own.hold(keys)
            user32.SetKeyboardState(held)
            action()
            self.caught_up()  # let go only when the toolset has read the keys, or Ctrl+S types an s
        finally:
            if self.own:
                self.own.hold(None)
            user32.SetKeyboardState(before)
            user32.AttachThreadInput(mine, theirs, False)

    def hotkey(self, *keys):
        self.panic.check()
        held, rest, hwnd = [k for k in keys if k in MODIFIERS], [k for k in keys if k not in MODIFIERS], self.target()
        if len(rest) != 1:
            raise ValueError("Give one key, with shift, ctrl or alt if needed")
        code = CODES.get(rest[0])
        if code is None:
            if len(rest[0]) != 1:
                raise ValueError(f"{rest[0]!r} can't be pressed in the background")
            code = user32.VkKeyScanW(ord(rest[0])) & 0xFF
        scan = user32.MapVirtualKeyW(code, 0) << 16 | (1 << 24 if code in EXTENDED else 0) | 1
        alt = "alt" in held and "ctrl" not in held
        first, second = (0x104, 0x105) if alt else (0x100, 0x101)

        def go():
            post(hwnd, first, code, scan | (1 << 29 if alt else 0))
            time.sleep(0 if self.fast else 0.05)
            if win32gui.IsWindow(hwnd):
                post(hwnd, second, code, scan - (1 << 30))  # bits 30 and 31 set, as a signed number
        with PointerGuard():
            if held and not alt:
                self._with_keys(held, lambda: self._hand_over(hwnd, code, scan, held, rest[0]), hwnd)
            else:
                self._with_keys(held, go, hwnd)

    def _hand_over(self, hwnd, code, scan, held, key):
        """Give a ctrl or shift combination straight to the control, in the steps Delphi itself uses: shortcut first,
        then the key, then its character. A posted key gets its character from Windows, which types a plain letter
        when anything resets the held keys in between (Ctrl+A typed an a)."""
        def send(message, first, data):
            """-> the answer, or None when it opened a window that is waiting"""
            answer = ctypes.c_size_t()
            done = WindowText(hwnd, message, first, data & 0xFFFFFFFF, 0, 4000, ctypes.byref(answer))
            return answer.value if done else None
        if send(0xBC00 + 0x100, code, scan) != 0:  # CN_KEYDOWN: it was a shortcut
            return
        if send(0x100, code, scan) is None or not win32gui.IsWindow(hwnd):
            return
        character = 0
        if len(key) == 1 and key.isascii() and key.isalpha():
            character = ord(key.upper()) - (64 if "ctrl" in held else 0)
        if character and send(0x102, character, scan) is None or not win32gui.IsWindow(hwnd):
            return
        send(0x101, code, scan - (1 << 30))

    def type(self, text):
        if self.popup()[0]:
            raise RuntimeError("A menu is open, so the text would go into it. Choose from it, or press escape.")
        self._letters(self.target(), text)

    def _letters(self, hwnd, text, pause=0.008):
        """The user's clipboard is never used: they may be copying something themselves."""
        text = text.replace("\r\n", "\n").replace("\n", "\r")
        for start in range(0, len(text), 100):
            self.panic.check()
            for letter in text[start:start + 100]:
                for unit in struct.unpack(f"<{len(letter.encode('utf-16le')) // 2}H", letter.encode("utf-16le")):
                    user32.PostMessageW(wintypes.HWND(ours(hwnd)), 0x102, unit, 1)
                if pause and len(text) < 200 and not self.fast:
                    time.sleep(pause)
            if not self.caught_up():
                raise RuntimeError("The toolset stopped answering while text went in. Look at how far it got.")

    def code_box(self):
        """The script editor's code area."""
        def area(hwnd):
            left, top, right, bottom = win32gui.GetWindowRect(hwnd)
            return (right - left) * (bottom - top)

        def boxes():
            window = self.form()
            if window["class"] not in ("TfrmFrame", "TdlgScriptEditor"):
                raise RuntimeError(f"The script editor isn't in front, {window['title']!r} is. Close that first.")
            return window["class"] == "TdlgScriptEditor" and [h for h in self._children(window["hwnd"]) if win32gui.GetClassName(h) == "TSEdit" and win32gui.IsWindowVisible(h)]
        if not (found := self.until(boxes, 3)):  # it takes a moment to open
            raise RuntimeError("The script editor isn't in front. Open it with choose_menu 'script editor'.")
        return max(found, key=area)

    def paste(self, text):
        """Puts a text where the caret is, all at once. The user's clipboard isn't used: only the toolset sees this one. -> whether it took it"""
        if getattr(self, "board", None) is None:
            try:
                self.board = Pasteboard(self.pid)
            except (OSError, RuntimeError, struct.error):  # another toolset, or Wine: then it is typed
                self.board = False
        if not self.board:
            return False
        data = text.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-16le") + b"\0\0"
        with Scratch(self.pid, len(data) + 16) as memory:
            memory.write(data, 16)
            self.board.lend(memory.at + 16, 10)
            try:
                self.hotkey("ctrl", "v")
                self.pasted = bool(self.until(lambda: any(memory.read(4, 12)), 5))
                return self.pasted
            finally:
                self.board.lend(0, 0)
                self.caught_up(30)  # it reads there no more

    def replace_editor_text(self, code):
        """In fast mode pasted, else typed from the last line to the first, each on an empty first line: the editor copies the indent of the line
        above, and there is none. The text can't be read back here, so it is compared after saving."""
        left, top, right, bottom = win32gui.GetWindowRect(self.code_box())
        self.click(((left + right) // 2, (top + bottom) // 2))
        self.hotkey("ctrl", "a")
        self.hotkey("delete")
        self.pasted = False
        if self.fast and self.paste(code):
            return code
        box, scan = self.target(), user32.MapVirtualKeyW(36, 0) << 16 | 1 << 24 | 1

        def to_start():
            self._with_keys(["ctrl"], lambda: self._hand_over(box, 36, scan, ["ctrl"], "home"), box)
        for number, line in enumerate(reversed(code.replace("\r\n", "\n").rstrip("\n").split("\n"))):
            if number:
                to_start()
                self._with_keys((), lambda: self._hand_over(box, 13, 0x1C0001, (), "enter"))  # it ignores a typed one
                to_start()
            self._letters(box, line, 0)
        return code

    # ---- things only this mode can do ----------------------------------
    @in_one_go
    def status(self):
        """The status bar: map position under the pointer (when known) and the current mode, such as Paint."""
        bar = next((h for h in self._children(self.main()) if win32gui.GetClassName(h) == "TStatusBar"), None)
        if not bar:
            return ""
        with Scratch(self.pid) as memory:
            parts = []
            for index in range(ask(bar, 0x406)):
                memory.write(b"\0" * 600)
                ask(bar, 0x40D, index, memory.at)
                parts.append(memory.text())
        return " | ".join(p for p in parts if p)

    def _children(self, hwnd):
        found = []
        try:
            win32gui.EnumChildWindows(hwnd, lambda h, _: found.append(h) or True, None)
        except Exception:
            pass  # windows with no children raise here
        return [h for h in found if win32gui.IsWindowVisible(h)]

    def menu_items(self, fresh=False):
        """{menu name: command number}. The menu draws itself, so the names come from the program file. It grows when an area
        is opened: ask for it fresh when something is missing."""
        main = self.main()
        if fresh or not hasattr(self, "_menu"):
            self._menu = read_menu(main, exe_path(self.pid))
        return self._menu

    def choose_menu(self, name, anyway=False):
        self.panic.check()
        main, wanted = self.main(), re.sub(r"[^a-z0-9]", "", name.lower())
        for _ in range(20):  # a window that is just closing still blocks it for a moment
            if win32gui.IsWindowEnabled(main):
                break
            self.panic.sleep(0.1)
        else:
            raise pitfalls.Covered(f"{self.in_front() or 'The main window is waiting for a dialog.'} Nothing was done.")
        wanted = {"moduleproperties": "viewproperties", "conversationeditor": "conveditor"}.get(wanted, wanted)  # its odd name inside the program
        for fresh in (False, True):
            items = self.menu_items(fresh)
            alike = [n for n in items if wanted and wanted in n]
            if wanted not in items and len(alike) == 1:
                wanted = alike[0]
            if wanted in items:
                break
        else:
            raise ValueError(f"No menu command {name!r}. Some only appear while an area is open. Commands: {', '.join(items)}")
        if wanted in PANELS and not anyway:
            raise ValueError(f"{name} would hide a panel that is needed here. read_lists reads the module's list and the palette.")
        if wanted in LOCKED and not anyway:
            raise ValueError(f"{name} is locked: it could change another module. open_module opens modules, save_module saves, "
                             "close_toolset closes. For an area, use fit_view.")
        with PointerGuard(4):
            post(main, 0x111, items[wanted], 0)

    def close(self, keep):
        """Leave through File > Exit and answer every question about changes the same way."""
        asked, stuck = [], 0
        editors, sent = {"TdlgScriptEditor": "Exit", "TdlgConversationEditor": "Done"}, False
        while self.windows() and stuck < 40:
            self.panic.sleep(0.25)
            if self.heal():
                stuck = max(stuck, 32)  # after a fault while it closes it mostly hangs
            front = next((w for w in self.windows() if win32gui.IsWindowEnabled(w["hwnd"])), None)
            if front is None:
                stuck += 1
            elif BUSY.search(front["title"]):
                self.settle()
            elif front["class"] in editors:
                stuck += 1
                try:
                    self._press(front["hwnd"], editors[front["class"]])
                except RuntimeError as error:  # half closed already, or still opening
                    if stuck > 20:
                        raise RuntimeError(f"{front['title']!r} won't close: {error}")
                self.panic.sleep(0.6)
            elif front["class"] == "TfrmFrame":
                stuck += 1
                if not sent:
                    self.choose_menu("file exit", anyway=True)
                    sent = True
            else:
                words = self.message(front["hwnd"])
                if not words and front["title"] == "Confirm":
                    words = "(a yes or no question whose text can't be read)"
                elif not re.search(r"modified|save|changes", words, re.I) or len(asked) > 20:
                    raise RuntimeError(f"A window is in the way: {front['title']!r} {words!r}. Look, and deal with it first.")
                if len(asked) > 20:
                    raise RuntimeError(f"It keeps asking: {asked[-1]}")
                asked.append(words)
                self._press(front["hwnd"], "Yes" if keep else "No")
                time.sleep(0.6)
                stuck = 0
        if self.windows():
            raise RuntimeError(f"The toolset is still open. Answered so far: {asked}")
        return asked

    def stuck_objects(self, wait=0):
        """After refusing to save, the toolset lists what stands where nobody can walk: [names of the creatures]. The list is closed, as it
        lies over the area and takes its clicks."""
        end = time.time() + wait
        while True:
            window = next((w["hwnd"] for w in self.windows() if w["class"] == "TfrmObjectList"), None)
            if window or time.time() > end:
                break
            self.panic.sleep(0.05)
        if not window:
            return []
        tree = next(h for h in self._children(window) if win32gui.GetClassName(h) == "TTreeView")
        names = [words_of(name) for name, _ in self.branch_rows(tree, ["Creatures"])]
        post(window, win32con.WM_CLOSE, 0, 0)
        for _ in range(40):
            if not win32gui.IsWindow(window) or not win32gui.IsWindowVisible(window):
                break
            self.panic.sleep(0.05)
        return names

    def message(self, window):
        """What a question or error window says."""
        words = [control_text(h) for h in self._children(window) if win32gui.GetClassName(h) == "Static"]
        if not any(words):  # the toolset's own windows only draw their words
            with self.inside() as toolset:
                words = [words for h in [window, *self._children(window)] for kind, _, words, *_ in toolset.drawn(h) if kind == "TLabel"]
        return " ".join(words).strip()

    def question(self):
        """(title, words, [buttons]) of a question or error window that waits for an answer, or None."""
        window = next((w for w in self.windows() if win32gui.IsWindowEnabled(w["hwnd"])), None)
        if not window or window["class"] in ("TfrmFrame", "TdlgScriptEditor", "TdlgConversationEditor",
                                                "TdlgColorSelection", "TColorPicker") or "Wizard" in window["class"] or BUSY.search(window["title"]):
            return None
        kinds = [(win32gui.GetClassName(h), h) for h in self._children(window["hwnd"]) if win32gui.IsWindowVisible(h)]
        if any(re.search("edit|memo|combo|tree|list|tab|page", kind, re.I) for kind, _ in kinds):
            return None  # a normal form
        if sum("check" in kind.lower() or "radio" in kind.lower() for kind, _ in kinds) > 1:  # one can be "never warn again"
            return None
        buttons = [control_text(h).replace("&", "") for kind, h in kinds if "button" in kind.lower()]
        if not 1 <= len([b for b in buttons if b]) <= 5:
            return None
        words = self.message(window["hwnd"]) or " ".join(control_text(h) for kind, h in kinds if kind == "TStaticText")
        return window["title"], words.strip(), [b for b in buttons if b]

    def heal(self):
        """Closes the boxes in which the toolset tells of a fault of its own, however many come one after the other, and the progress window that stays behind when that
        happened while it was loading. -> the faults there were. They stay in self.faults until somebody has taken note of them"""
        found = []
        while (asked := self.question()) and (fault := pitfalls.read(asked[1])):
            found.append(fault)
            self.faults.append(fault)
            if len(found) > 25:
                raise RuntimeError(f"The toolset says the same again and again: {fault.words} Don't save. close_toolset(keep_changes=false), then open_module")
            self.answer(asked[2][0])
        if found:
            self.cut_off()
        return found

    def answer(self, button):
        """Presses this button of the question that is in front, and waits until its window is gone"""
        box = next(w["hwnd"] for w in self.windows() if win32gui.IsWindowEnabled(w["hwnd"]))
        self._press(box, button)
        self.until(lambda: not win32gui.IsWindow(box) or not win32gui.IsWindowVisible(box), 3)
        self.panic.sleep(0.05)

    def cut_off(self):
        """What a fault has cut off never ends: its progress window stays, and all wait for it. It is closed as soon as nothing moves in it any more"""
        for window in [w["hwnd"] for w in self.windows() if BUSY.search(w["title"])]:
            last, still = None, 0
            while still < 4 and win32gui.IsWindow(window) and win32gui.IsWindowVisible(window):
                self.panic.sleep(0.15)
                try:
                    now = [ask(h, 0x408, patience=0) for h in self._children(window) if "rogress" in win32gui.GetClassName(h)]  # how far its bars are
                except (Busy, Gone):  # it works after all
                    last, still = None, 0
                    continue
                last, still = now, still + 1 if now == last else 0
            if win32gui.IsWindow(window) and win32gui.IsWindowVisible(window) and not self.question():
                post(window, win32con.WM_CLOSE, 0, 0)
                self.until(lambda: not win32gui.IsWindow(window) or not win32gui.IsWindowVisible(window), 3)

    def _press(self, window, text):
        for hwnd in self._children(window):
            if control_text(hwnd).replace("&", "") == text and "utton" in win32gui.GetClassName(hwnd):
                post(hwnd, 0xF5, 0, 0)
                return
        raise RuntimeError(f"There is no {text} button")

    def popup(self):
        """The open right-click menu: (window, [(name, position)])."""
        window = next((w["hwnd"] for w in self.windows() if w["class"] == "#32768"), None)
        if not window:
            return None, []
        try:
            menu, rows = ask(window, 0x1E1), []  # MN_GETHMENU
            many = win32gui.GetMenuItemCount(menu)
        except (Gone, win32gui.error):
            if win32gui.IsWindow(window):
                raise
            return None, []  # it closed just now
        for index in range(many):
            buf = ctypes.create_unicode_buffer(200)
            user32.GetMenuStringW(wintypes.HMENU(menu), index, buf, 200, 0x400)
            label = buf.value.replace("&", "").split("\t")[0]
            if not label and user32.GetMenuState(wintypes.HMENU(menu), index, 0x400) & 0x100:  # it draws its own text
                label = f"#{index + 1}"
            rows.append((label, index))
        return window, rows

    def choose_popup(self, name):
        """Pick from the open right-click menu with its own keys, which don't depend on any pointer."""
        window, rows = self.popup()
        if not window:
            raise RuntimeError("No right-click menu is open. Right-click something first.")
        index = next((i for label, i in rows if label.lower() == name.strip().lower()), None)
        if index is None:
            raise ValueError(f"The menu has: {', '.join(label for label, _ in rows if label)}. (#1, #2 ... are entries whose text is "
                             "only in the picture: right-click by position with click, look, then use the number.)")
        self.panic.check()
        with PointerGuard(3):
            for _ in range(4):
                post(window, 0x1E5, index, 0)  # MN_SELECTITEM
                self.panic.sleep(0.03 if self.fast else 0.15)
                if self.popup()[0] == window:
                    with contextlib.suppress(Gone):  # then it has reacted
                        post(window, 0x100, CODES["enter"], 1)
                if self.until(lambda: self.popup()[0] != window, 1):  # now and then the menu misses it
                    break
            else:
                self.press("escape")
                raise RuntimeError(f"The menu didn't react to {name!r}. It may be greyed out. Nothing was chosen.")
            self.rest(0.3)

    def right_click_choose(self, path, command, number=None):
        """Open a row's right-click menu and pick from it in one go, before anything can close it."""
        return self.choose_at(self.row_spot(path, number), command)

    def choose_at(self, spot, command):
        self.click(spot, "right")
        if not self.until(lambda: self.popup()[0], 2):
            raise RuntimeError("No right-click menu opened")
        try:
            return self.choose_popup(command)
        except ValueError:
            self.press("escape")
            raise

    def save(self):
        self.choose_menu("file save")

    def in_progress(self):
        """Whether it shows its bar for saving or loading"""
        return any(w["class"] == "TdlgProgress" for w in self.windows())

    def settle(self, seconds=90):
        """Wait while the toolset shows a progress window, such as Loading Area."""
        self.hurry()
        end = time.time() + seconds
        while any(BUSY.search(w["title"]) for w in self.windows()):
            if self.heal():  # it stands in front of the progress window, and nothing goes on until it is closed
                continue
            if time.time() > end:
                raise RuntimeError(f"The toolset is still loading after {seconds} seconds. Wait and look.")
            self.panic.sleep(0.2)

    def at_rest(self, seconds=30):
        """Waits until it has done what it was told, so that a picture shows the result: a click is only put into its queue, and an area takes a moment to load."""
        end = time.time() + seconds
        for _ in range(2):
            while time.time() < end:
                try:
                    ask(self.main(), 0, patience=0)  # an empty message: it answers between two pieces of work
                    break
                except Busy:
                    self.panic.sleep(0.1)
            self.settle(seconds)
            self.panic.sleep(0.05)

    def view_box(self):
        """Where the open area is in the picture. None if there is none."""
        view = self._view()
        return view and tuple(self._box(win32gui.GetWindowRect(view)))

    @in_one_go
    def output(self):
        """The toolset's own messages under the area view."""
        return " ".join(control_text(h) for h in self._children(self.main()) if win32gui.GetClassName(h) == "TMemo").strip()

    def lists(self):
        """Every tree and list box on screen: [(control, class, box)]."""
        return [(h, win32gui.GetClassName(h), win32gui.GetWindowRect(h)) for w in self.windows()
                if win32gui.IsWindowEnabled(w["hwnd"]) for h in self._children(w["hwnd"])
                if win32gui.GetClassName(h) in ("TTreeView", "TListBox", "TCheckListBox")]

    def children_of(self, hwnd, item, memory):
        """[(name, handle)] directly under a tree row. item 0 is the top level."""
        row = ask(hwnd, 0x110A) if not item else None
        with self.inside() as toolset:
            quick = toolset.rows_from(row) if row else toolset.rows_under(item)
        if quick is not None:
            return quick
        out, row = [], row if row is not None else ask(hwnd, 0x110A, 4, item)
        while row and len(out) < 2000:
            memory.write(struct.pack("<IIIIIiiiII", 1, row, 0, 0, memory.at + 100, 240, 0, 0, 0, 0))
            ask(hwnd, 0x113E, 0, memory.at)
            out.append((memory.text(100).strip(), row))
            row = ask(hwnd, 0x110A, 1, row)
        return out

    @in_one_go
    def follow(self, hwnd, path):
        """Rows reached by a full path from the top. Only opens the branches on the way, so it is quick in big palettes."""
        with Scratch(self.pid) as memory:
            level = [([], 0)]
            for name in path:
                rows = [(names + [n], row) for names, item in level for n, row in self.children_of(hwnd, item, memory)]
                level = [(names, row) for names, row in rows if (n := names[-1]).lower() == name.strip().lower()
                         or n.lower().removesuffix("[end dialogue]") == name.strip().lower().removesuffix("[end dialogue]")
                         or name.endswith("*") and n.lower().startswith(name[:-1].lower())]
                level = level or [(names, row) for names, row in rows if words_of(names[-1]) == words_of(name)]
                if not level:
                    return []
            return level

    @in_one_go
    def branch(self, hwnd, path):
        """The rows directly under a full path, or the top level."""
        spots = self.follow(hwnd, path) if path else [([], 0)]
        with Scratch(self.pid) as memory:
            return [names + [n] for names, item in spots for n, _ in self.children_of(hwnd, item, memory)]

    @in_one_go
    def branch_rows(self, hwnd, path):
        """[(name, handle)] directly under a full path. A handle stays with its row, so equal names can be told apart."""
        with Scratch(self.pid) as memory:
            return [row for _, item in self.follow(hwnd, path) for row in self.children_of(hwnd, item, memory)]

    @in_one_go
    def rows_below(self, hwnd, item):
        """The same for a row of which the handle is known."""
        with Scratch(self.pid) as memory:
            return self.children_of(hwnd, item, memory)

    @in_one_go
    def list_rows(self, hwnd):
        """[(path, handle or index)] of a tree or list box, including rows that are scrolled away or folded."""
        rows = []
        if win32gui.GetClassName(hwnd).endswith("ListBox"):
            for index in range(ask(hwnd, 0x18B)):
                buf = ctypes.create_unicode_buffer(500)
                ask(hwnd, 0x189, index, ctypes.cast(buf, ctypes.c_void_p).value)
                rows.append(([buf.value.strip()], index))
            return rows
        # Big palettes take seconds to read, so keep them until the number of rows or the first one changes.
        stamp = (ask(hwnd, 0x1105), ask(hwnd, 0x110A))
        if hwnd in self._rows and self._rows[hwnd][0] == stamp:
            return self._rows[hwnd][1]
        with Scratch(self.pid) as memory:
            def walk(item, path):
                for name, row in self.children_of(hwnd, item, memory):
                    if len(rows) < 5000:
                        rows.append((path + [name], row))
                        walk(row, path + [name])
            walk(0, [])
        self._rows[hwnd] = (stamp, rows)
        return rows

    @in_one_go
    def lines_with(self, hwnd, text):
        """The numbers of the rows of a list box that say exactly this, found by the list itself"""
        found, at = [], -1
        words = ctypes.create_unicode_buffer(text.strip())
        while len(found) < 50:
            at = ctypes.c_int(ask(hwnd, 0x1A2, at & 0xFFFFFFFF, ctypes.cast(words, ctypes.c_void_p).value) & 0xFFFFFFFF).value
            if at < 0 or at in found:
                break
            found.append(at)
        return found

    def row_spot(self, path, number=None):
        """Bring a row into view and return its screen position. path is its names from the top, or just the last ones."""
        wanted, hits, lists = [p.strip().lower() for p in path], [], self.lists()
        for hwnd, kind, _ in lists:
            if kind == "TTreeView":
                hits += [(hwnd, kind, names, item) for names, item in self.follow(hwnd, path)]
        for keep in range(len(path) - 1, 0, -1) if not hits else ():  # a wrong name further down: say what is there
            for hwnd, kind, _ in lists:
                if kind == "TTreeView" and self.follow(hwnd, path[:keep]):
                    names = [row[-1] for row in self.branch(hwnd, path[:keep])]
                    raise ValueError(f"{' > '.join(path[:keep])} has no {path[keep]!r}. It has: "
                                     + (", ".join(names[:60]) or "nothing"))
        for hwnd, kind, _ in [] if hits else lists:
            if kind.endswith("ListBox") and len(path) == 1 and (at := self.lines_with(hwnd, path[0])):  # the list of voices has 5000 rows
                hits += [(hwnd, kind, [path[0]], index) for index in at]
                continue
            rows = self.list_rows(hwnd)
            hits += ([(hwnd, kind, names, item) for names, item in rows if [n.lower() for n in names][-len(wanted):] == wanted]
                     or [(hwnd, kind, names, item) for names, item in rows if [words_of(n) for n in names[-len(wanted):]] == [words_of(n) for n in path]])
        whole = [h for h in hits if len(h[2]) == len(wanted)]
        hits = whole or hits
        if not hits:
            raise ValueError(f"No list on screen has {' > '.join(path)}. {self.in_front() or 'Use read_lists to see what there is.'}")
        if number:
            if number > len(hits):
                raise ValueError(f"Only {len(hits)} rows match")
            hits = [hits[number - 1]]
        if len(hits) > 1:
            raise ValueError("More than one row matches. Give the full path from the top, and number for equal names: "
                             + "; ".join(" > ".join(h[2]) for h in hits[:10]))
        hwnd, kind, _, item = hits[0]
        if kind.endswith("ListBox"):
            top = ask(hwnd, 0x18E)
            high = ask(hwnd, 0x1A1)
            fits = max(1, win32gui.GetClientRect(hwnd)[3] // high)
            if not top <= item < top + fits:
                ask(hwnd, 0x197, max(0, item - fits // 2))
                top = ask(hwnd, 0x18E)
            return win32gui.ClientToScreen(hwnd, (7 if kind == "TCheckListBox" else 12, (item - top) * high + high // 2))
        ask(hwnd, 0x1114, 0, item)
        self.rest(0.15)

        def place():
            with Scratch(self.pid) as memory:
                memory.write(struct.pack("<Iiii", item, 0, 0, 0))
                if ask(hwnd, 0x1104, 1, memory.at):
                    box = struct.unpack("<iiii", memory.read(16))
                    if box[1] >= 0 and box[3] <= max(win32gui.GetClientRect(hwnd)[3], box[3] - box[1]):
                        return box
                ask(hwnd, 0x1114, 0, item)  # the list was just being filled anew, or moved by itself
        if not (box := self.until(place, 2)):
            raise RuntimeError(f"{' > '.join(path)} couldn't be brought into view. Look.")
        return win32gui.ClientToScreen(hwnd, (max(box[0] + 6, 2), (box[1] + box[3]) // 2))

    def camera(self, move, amount, fine=False):
        """Press one of the camera buttons under the area view, or look straight down again. fine: by the keys of the number pad instead, 1.25 m or 5 % each. The buttons
        only count while they are held for a moment, but of the keys any number can be sent at once."""
        viewer = next((h for h in self._children(self.main()) if win32gui.GetClassName(h) == "TfrmViewerArea"), None)
        if not viewer:
            raise RuntimeError("No area is open")
        kids = self._children(viewer)
        if move == "reset" or fine:
            view, key = next(h for h in kids if win32gui.GetClassName(h) == "TScrollBox"), KEYPAD[move]
            scan = user32.MapVirtualKeyW(key, 0) << 16 | 1
            for _ in range(amount if fine else 1):
                post(view, 0x100, key, scan)
                time.sleep(0 if fine else 0.05)
                post(view, 0x101, key, scan - (1 << 30))
            if fine:
                self.caught_up()
            return
        buttons = sorted((h for h in kids if win32gui.GetClassName(h) == "TBitBtn"),
                         key=lambda h: win32gui.GetWindowRect(h)[0])
        if len(buttons) < len(CAMERA):
            raise RuntimeError("The camera buttons are hidden. Turn on View > Controls > Camera.")
        for _ in range(amount):
            self.panic.check()
            self._post(buttons[CAMERA.index(move)], 0x201, 1, (12, 12))
            time.sleep(0.05)
            self._post(buttons[CAMERA.index(move)], 0x202, 0, (12, 12))
            time.sleep(0.07)

    def ground_at(self, point):
        """(x, y) in meters of the ground under a spot of the area view, as the toolset itself says in its status bar. None if it is none."""
        hwnd, at = self.control_at(point)
        self.point_at(point)
        self._post(hwnd, 0x200, 0, at)
        self.caught_up(2)
        found = re.search(r"Mouse\(x:(-?\d+) y:(-?\d+)\)", self.status())
        return (int(found[1]), int(found[2])) if found else None

    def tile_at(self, point):
        """The model name of the tile under a spot of the area view, from the status bar."""
        self.ground_at(point)
        found = re.search(r"Tile\((\w+)\)", self.status())
        return found[1].lower() if found else None

    def view_mark(self, points):
        """Where the view is: the toolset says itself which ground lies under two spots. Unlike a picture of them, that doesn't change
        with flowing water or with a building on the brush."""
        (west, south), (east, north) = (tuple(f(p[i] for p in points) for i in (0, 1)) for f in (min, max))
        spots = [(round(west + (east - west) * part), round(south + (north - south) * part)) for part in (0.3, 0.7)]
        self.ground_at(spots[0])  # right after a move of the camera, the first answer may still be the old one
        return {"points": points, "controls": [(h, win32gui.GetWindowRect(h)) for h in self._controls_under(points)],
                "ground": [self.ground_at(s) for s in spots]}

    def view_moved(self, mark):
        now = self.view_mark(mark["points"])
        same = lambda a, b: a == b or bool(a and b) and max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= 1
        return now["controls"] != mark["controls"] or not all(map(same, now["ground"], mark["ground"]))

    def camera_above(self):
        """(x, y) in meters of the ground in the middle of the view. None while the area is still loading."""
        view = self._view()
        left, top = win32gui.ClientToScreen(view, (0, 0))
        width, height = win32gui.GetClientRect(view)[2:]
        spot = round(left + width / 2), round(top + height / 2)
        self.ground_at(spot)  # right after a move of the camera, the first answer may still be the old one
        return self.ground_at(spot)

    def ground_beside(self):
        """Whether there is ground up and right of the middle of the view, and none down and left of it: then the camera is above the southwest corner."""
        view = self._view()
        left, top = win32gui.ClientToScreen(view, (0, 0))  # on the screen, as ground_at counts: view_box counts in the picture
        width, height = win32gui.GetClientRect(view)[2:]
        spots = [(round(left + width * x), round(top + height * y)) for x, y in ((0.8, 0.2), (0.2, 0.8))]
        self.ground_at(spots[0])  # the first answer may still be the old one
        return bool(self.ground_at(spots[0])) and not self.ground_at(spots[1])

    def find_ground(self, tiles, land, above=None):
        """Like find_grid, but exact when the edge of the area is raised, and without any grid or outline to see. Looking straight down
        after a reset, the camera is above the middle of the area, so one scale is all there is to find. land: the saved ground. above: where in
        meters the camera is, if it isn't the middle."""
        size = tiles[0] * 10, tiles[1] * 10
        half = above or (size[0] / 2, size[1] / 2)  # what is west and south of the camera
        rest = size[0] - half[0], size[1] - half[1]
        view = self._view()
        left, top = win32gui.ClientToScreen(view, (0, 0))
        width, height = win32gui.GetClientRect(view)[2:]
        middle, focus = (left + width / 2, top + height / 2), height / 2 / math.tan(math.radians(22.5))  # its camera sees 45 degrees
        self.lens = (*middle, focus)

        def corners(scale):
            west, south, east, north = middle[0] - half[0] * scale, middle[1] + half[1] * scale, middle[0] + rest[0] * scale, middle[1] - rest[1] * scale
            return [(round(x), round(y)) for x, y in ((west, south), (east, south), (east, north), (west, north))]

        def off(scale):
            """How many meters the toolset disagrees, at four spots."""
            worst, seen = 0, 0
            for dx, dy in ((-0.6, -0.6), (0.6, 0.6), (0.6, -0.6), (-0.6, 0.6)):
                x, y = size[0] / 2 * (1 + dx), size[1] / 2 * (1 + dy)
                away = focus / scale
                grow = scale * away / (away - land.high_at(x, y) * land.set.step)
                spot = round(middle[0] + (x - half[0]) * grow), round(middle[1] - (y - half[1]) * grow)
                if not (left < spot[0] < left + width and top < spot[1] < top + height) or not (real := self.ground_at(spot)):
                    continue
                seen += 1
                worst = max(worst, abs(real[0] - x), abs(real[1] - y))
            return worst if seen > 1 else 99
        try:
            (west, south), _, (east, north), _ = self.find_grid(tiles)
        except GridCut:
            west = None
        self.lens = (*middle, focus)
        if west is not None:
            rim = lambda spots: max(land.corner[s][1] for s in spots) * land.set.step
            columns, rows = range(tiles[0] + 1), range(tiles[1] + 1)
            sides = [(middle[0] - west, half[0], rim((0, y) for y in rows)), (east - middle[0], rest[0], rim((tiles[0], y) for y in rows)),
                     (middle[1] - north, rest[1], rim((x, tiles[1]) for x in columns)), (south - middle[1], half[1], rim((x, 0) for x in columns))]
            scales = sorted(seen * focus / (meters * focus + seen * up) for seen, meters, up in sides)
            scale = (scales[1] + scales[2]) / 2
            if off(scale) < 3:
                return corners(scale)
        # Ask at two spots far apart. The farther, the more exact, but both must be on the ground.
        for part in (0.42, 0.3, 0.2, 0.1):
            a, b = (self.ground_at((round(middle[0] + side * part * width), round(middle[1]))) for side in (-1, 1))
            if a and b and b[0] - a[0] > 15 and a[0] > 0 and b[0] < tiles[0] * 10:
                scale = 2 * part * width / (b[0] - a[0])
                if max(half[1], rest[1]) * scale < height / 2 and max(half[0], rest[0]) * scale < width / 2 and off(scale) < 4:
                    return corners(scale)
                break
        raise GridCut("The whole area isn't in view")

    def find_grid(self, tiles):
        """Screen position of the area's corners (SW, SE, NE, NW), from its red outline while looking straight down.
        tiles is its width and height: when terrain or objects hide one side of the outline, the shape gives it back."""
        view = self._view()
        if not view:
            raise RuntimeError("No area is open")
        left, top = win32gui.ClientToScreen(view, (0, 0))
        width, height = win32gui.GetClientRect(view)[2:]
        image = self._grab().crop((left - self.origin[0], top - self.origin[1], left - self.origin[0] + width,
                                   top - self.origin[1] + height))
        try:
            west, north, east, south = outline_in(image, tiles)
        except GridCut:
            west, north, east, south = block_in(image, tiles)
        self.lens = left + width / 2, top + height / 2, height / 2 / math.tan(math.radians(22.5))  # its camera sees 45 degrees
        west, east, north, south = left + west, left + east, top + north, top + south
        return [(west, south), (east, south), (east, north), (west, north)]


def block_in(image, tiles):
    """(west, north, east, south) of the area as one block on the flat grey around it. For interiors, whose black walls
    cover the outline. Only trusted when the whole block is in view and has the area's proportions."""
    width, height = image.size
    away = ImageChops.difference(image, Image.new("RGB", image.size, (192, 192, 192)))
    r, g, b = away.point([255 if v > 14 else 0 for v in range(256)] * 3).split()
    mask = ImageChops.lighter(r, ImageChops.lighter(g, b))
    xs = [x for x in range(width) if mask.crop((x, 0, x + 1, height)).histogram()[255] > 0]
    if xs:
        columns = [mask.crop((x, 0, x + 1, height)).histogram()[255] for x in xs]
        xs = [x for x, n in zip(xs, columns) if n > max(columns) * 0.5]
        rows = [mask.crop((0, y, width, y + 1)).histogram()[255] for y in range(height)]
        ys = [y for y, n in enumerate(rows) if n > max(rows) * 0.5]
        west, east, north, south = xs[0], xs[-1] + 1, ys[0], ys[-1] + 1
        tile = (east - west) / tiles[0], (south - north) / tiles[1]
        if (min(tile) > 10 and abs(tile[0] - tile[1]) < 0.03 * max(tile)
                and west > 2 and north > 2 and east < width - 3 and south < height - 3):
            return west, north, east, south
    raise GridCut("The whole area isn't in view")


def outline_in(image, tiles):
    """(west, north, east, south) of the area's red outline in the picture."""
    width, height = image.size
    red = image.point([255 if v > 150 else 0 for v in range(256)] + [255 if v < 75 else 0 for v in range(256)] * 2)
    r, g, b = red.split()
    mask = ImageChops.darker(r, ImageChops.darker(g, b))
    columns = [mask.crop((x, 0, x + 1, height)).histogram()[255] for x in range(width)]
    rows = [mask.crop((0, y, width, y + 1)).histogram()[255] for y in range(height)]
    # A line down or across the whole area is far longer than any red thing standing in it.
    xs = [x for x, n in enumerate(columns) if n > max(columns) * 0.5]
    ys = [y for y, n in enumerate(rows) if n > max(rows) * 0.5]
    if not xs or not ys or xs[-1] - xs[0] < 40 or ys[-1] - ys[0] < 40:
        raise GridCut("The area's outline wasn't found")  # often just too close, or a blurred frame
    def empty(points):
        """The flat grey that the toolset draws where there is no area."""
        seen = [image.getpixel(p) for p in points if 0 <= p[0] < width and 0 <= p[1] < height]
        grey = [p for p in seen if max(p) - min(p) < 6 and 150 < p[0] < 230]
        return len(seen) > 10 and len(grey) > 0.6 * len(seen)
    tile = max((xs[-1] - xs[0]) / tiles[0], (ys[-1] - ys[0]) / tiles[1])
    def spans(lines, count):
        """The seen lines, or if they are too short: the full length from either end."""
        size = round(tile * count)
        if abs(lines[-1] - lines[0] - size) <= 0.03 * size:
            return [(lines[0], lines[-1])]
        return [(lines[0], lines[0] + size), (lines[-1] - size, lines[-1])]
    for west, east in spans(xs, tiles[0]):
        for north, south in spans(ys, tiles[1]):
            across, down = range(west + 5, east - 5, 7), range(north + 5, south - 5, 7)
            edges = ([(west - 5, y) for y in down], [(east + 5, y) for y in down],
                     [(x, north - 5) for x in across], [(x, south + 5) for x in across])
            if west > 2 and north > 2 and east < width - 3 and south < height - 3 and all(map(empty, edges)):
                return west, north, east, south
    raise GridCut("The whole area isn't in view")


class GridCut(RuntimeError):
    pass


def exe_path(pid):
    handle = win32api.OpenProcess(0x1000, False, pid)
    try:
        size, buf = wintypes.DWORD(1024), ctypes.create_unicode_buffer(1024)
        ctypes.windll.kernel32.QueryFullProcessImageNameW(wintypes.HANDLE(int(handle)), 0, buf, ctypes.byref(size))
        return buf.value
    finally:
        handle.Close()


def menu_names(form):
    """[(name, depth)] of the menu entries in the main form's stored description, in order."""
    found = []
    for hit in re.finditer(rb"\x09TMenuItem", form):
        size = form[hit.end()]
        found.append(form[hit.end() + 1:hit.end() + 1 + size].decode("latin1"))
    return found


def read_menu(main, exe):
    module = win32api.LoadLibraryEx(exe, 0, 2)
    try:
        names = menu_names(win32api.LoadResource(module, 10, "TFRMFRAME"))
    finally:
        win32api.FreeLibrary(module)
    # Delphi numbers entries in the order they are stored, so one known pair fixes the rest.
    present = set()

    def walk(menu):
        for index in range(win32gui.GetMenuItemCount(menu)):
            sub = win32gui.GetSubMenu(menu, index)
            if sub:
                walk(sub)
            else:
                present.add(win32gui.GetMenuItemID(menu, index))
    walk(win32gui.GetMenu(main))
    start = min(present) - names.index("miFileNew")
    out = {}
    for index, name in enumerate(names):
        if start + index in present and not re.fullmatch(r"N\d+|.*Separator\d*", name):
            short = re.sub(r"^(mi|act)", "", name)
            out[re.sub(r"[^a-z0-9]", "", short.lower())] = start + index
    for needed in ("filesave", "areawizard", "scripteditor"):
        if needed not in out:
            raise RuntimeError("This toolset version has a different menu, so menu commands can't be used safely")
    return out
