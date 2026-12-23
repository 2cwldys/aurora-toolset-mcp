"""Shows the agent's own cursor over the toolset. It can't be clicked, never takes focus, and isn't your pointer."""
import queue
import threading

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
