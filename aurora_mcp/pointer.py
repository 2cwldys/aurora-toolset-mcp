"""Shows the agent's own cursor over the toolset. It can't be clicked, never takes focus, and isn't your pointer."""
import ctypes
import queue
import threading
import time
from ctypes import wintypes

import win32api
import win32con
import win32gui

SHAPE = [(0, 0), (0, 21), (5, 16), (9, 25), (13, 23), (9, 15), (16, 15)]
KEY_COLOR = 0xFF00FF


class Pointer:
    def __init__(self, owner):
        """owner() gives the toolset's front window, so the cursor stays just above it and below your other windows."""
        self.owner, self.jobs, self.hwnd = owner, queue.Queue(), None
        threading.Thread(target=self._run, daemon=True).start()

    def show(self, x, y, pressed=False):
        self.jobs.put((x, y, pressed))

    def _run(self):
        try:
            kind = win32gui.WNDCLASS()
            kind.lpszClassName, kind.lpfnWndProc = f"AuroraAgentCursor{id(self)}", self._message
            win32gui.RegisterClass(kind)
            style = (win32con.WS_EX_LAYERED | win32con.WS_EX_TRANSPARENT | win32con.WS_EX_TOOLWINDOW
                     | win32con.WS_EX_NOACTIVATE)
            self.pressed = False
            self.hwnd = win32gui.CreateWindowEx(style, kind.lpszClassName, "Aurora agent cursor", win32con.WS_POPUP,
                                                0, 0, 34, 34, 0, 0, 0, None)
            win32gui.SetLayeredWindowAttributes(self.hwnd, KEY_COLOR, 0, win32con.LWA_COLORKEY)
            while True:
                try:
                    x, y, pressed = self.jobs.get(timeout=0.05)
                    self._move(x, y, pressed)
                except queue.Empty:
                    pass
                win32gui.PumpWaitingMessages()
        except Exception:
            self.hwnd = None  # only a picture: never let it get in the way of the work

    def _move(self, x, y, pressed):
        owner = self.owner()
        if not owner:
            win32gui.ShowWindow(self.hwnd, win32con.SW_HIDE)
            return
        above = win32gui.GetWindow(owner, win32con.GW_HWNDPREV)
        if above == self.hwnd:
            above = win32gui.GetWindow(self.hwnd, win32con.GW_HWNDPREV)
        # Going in "after" the window above the toolset puts it directly on top of the toolset.
        flags = win32con.SWP_NOACTIVATE | win32con.SWP_SHOWWINDOW
        win32gui.SetWindowPos(self.hwnd, above or win32con.HWND_TOP, x - 4, y - 4, 34, 34, flags)
        self.pressed = pressed
        win32gui.InvalidateRect(self.hwnd, None, True)

    def _message(self, hwnd, message, first, second):
        if message == win32con.WM_PAINT:
            dc, paint = win32gui.BeginPaint(hwnd)
            back = win32gui.CreateSolidBrush(KEY_COLOR)
            win32gui.FillRect(dc, (0, 0, 34, 34), back)
            fill = win32gui.CreateSolidBrush(win32api.RGB(255, 120, 0) if self.pressed else win32api.RGB(0, 170, 255))
            pen = win32gui.CreatePen(win32con.PS_SOLID, 2, win32api.RGB(255, 255, 255))
            old = win32gui.SelectObject(dc, fill), win32gui.SelectObject(dc, pen)
            win32gui.Polygon(dc, [(a + 4, b + 4) for a, b in SHAPE])
            for item in old:
                win32gui.SelectObject(dc, item)
            for item in (back, fill, pen):
                win32gui.DeleteObject(item)
            win32gui.EndPaint(hwnd, paint)
            return 0
        return win32gui.DefWindowProc(hwnd, message, first, second)


class Ring:
    """An orange frame around each window of the toolset while the agent has it. Clicks go through it, and it never takes focus."""
    WIDTH, OUTSIDE, COLOR = 6, 1, win32api.RGB(255, 120, 0)  # mostly on the window: beside it, a taskbar may cover it
    PASSING = {"#32768", "THintWindow", "TComboLBox", "ComboLBox", "tooltips_class32"}  # menus, hints and lists that drop down

    def __init__(self, windows, lit):
        """windows() gives the toolset's windows, lit() whether the agent is in control."""
        self.windows, self.lit, self.frames = windows, lit, {}  # {window: (its frame, where the frame is)}
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        try:
            kind = win32gui.WNDCLASS()
            kind.lpszClassName, kind.lpfnWndProc = f"AuroraAgentRing{id(self)}", win32gui.DefWindowProc
            self.brush = win32gui.CreateSolidBrush(self.COLOR)  # kept, or Python deletes it and nothing is drawn
            kind.hbrBackground, self.kind = self.brush, kind.lpszClassName
            win32gui.RegisterClass(kind)
            while True:
                try:
                    self.follow()
                except win32gui.error:
                    pass  # a window is just opening or closing
                win32gui.PumpWaitingMessages()
                time.sleep(0.1)
        except Exception:
            self.frames = {}  # only a sign: never let it get in the way of the work

    def _frame(self):
        style = (win32con.WS_EX_LAYERED | win32con.WS_EX_TRANSPARENT | win32con.WS_EX_TOOLWINDOW | win32con.WS_EX_NOACTIVATE)
        hwnd = win32gui.CreateWindowEx(style, self.kind, "Aurora agent at work", win32con.WS_POPUP, 0, 0, 9, 9, 0, 0, 0, None)
        win32gui.SetLayeredWindowAttributes(hwnd, 0, 235, win32con.LWA_ALPHA)
        return hwnd

    def follow(self):
        here = [w["hwnd"] for w in self.windows() if w["class"] not in self.PASSING] if self.lit() else []
        for window in set(self.frames) - set(here):
            win32gui.DestroyWindow(self.frames.pop(window)[0])
        for window in here:
            if window not in self.frames:
                self.frames[window] = self._frame(), None
            self._put(window)

    def _put(self, window):
        """Right on its own window, so that whatever is in front of that covers the frame as well."""
        (hwnd, was), box, edge, out = self.frames[window], frame_of(window), self.WIDTH, self.OUTSIDE
        wide, high = box[2] - box[0] + 2 * out, box[3] - box[1] + 2 * out
        if not was or (was[2] - was[0], was[3] - was[1]) != (box[2] - box[0], box[3] - box[1]):
            ring = win32gui.CreateRectRgnIndirect((0, 0, wide, high))
            hole = win32gui.CreateRectRgnIndirect((edge, edge, wide - edge, high - edge))
            win32gui.CombineRgn(ring, ring, hole, win32con.RGN_DIFF)
            win32gui.SetWindowRgn(hwnd, ring.Detach(), True)  # Windows owns the region now, so Python must not delete it
        above = win32gui.GetWindow(window, win32con.GW_HWNDPREV)
        near = {above, win32gui.GetWindow(above, win32con.GW_HWNDPREV) if above else 0}  # the cursor may be in between
        if was != box or hwnd not in near:
            win32gui.SetWindowPos(hwnd, above if above and above != hwnd else win32con.HWND_TOP, box[0] - out, box[1] - out, wide, high,
                                  win32con.SWP_NOACTIVATE | win32con.SWP_SHOWWINDOW)
            self.frames[window] = hwnd, box


def frame_of(hwnd):
    """The visible edge of a window. Windows counts an invisible border to it too."""
    box = wintypes.RECT()
    if ctypes.windll.dwmapi.DwmGetWindowAttribute(wintypes.HWND(hwnd), 9, ctypes.byref(box), ctypes.sizeof(box)):
        return win32gui.GetWindowRect(hwnd)
    return box.left, box.top, box.right, box.bottom
