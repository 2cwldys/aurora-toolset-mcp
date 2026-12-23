"""Reads the toolset's own list of its controls, for everything that Windows doesn't know about.

Labels, toolbar icons, portraits and inventory slots are only drawn by the window they are in. The running toolset keeps an
object for each, with name, position, hint and color. The offsets below are those of its Delphi version and were found on the
real toolset; every read is checked, and a wrong one gives nothing instead of nonsense. Nothing is ever written.
"""
import ctypes
import re
import struct
from ctypes import wintypes

import win32gui
import win32process

user32, kernel32 = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
user32.GetPropW.argtypes, user32.GetPropW.restype = [wintypes.HWND, ctypes.c_void_p], ctypes.c_void_p
kernel32.GlobalFindAtomW.argtypes, kernel32.GlobalFindAtomW.restype = [wintypes.LPCWSTR], wintypes.ATOM

NAME, BOUNDS, VISIBLE, ENABLED, COLOR, HINT, CAPTION, DRAWN = 0x08, 0x50, 0x69, 0x6A, 0x7C, 0x90, 0x184, 0x200
COLUMNS, CURRENT, HIGH, ROWS, LEFT, TOP, WIDTHS, CELLS = 0x2B4, 0x2B8, 0x2C4, 0x2F0, 0x2F8, 0x2FC, 0x330, 0x3B8


class Inside:
    """memory is a shield.Memory on the toolset."""
    def __init__(self, memory, base=0x400000):
        self.memory, self.base = memory, base

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.memory.close()

    def read(self, at, size):
        try:
            return self.memory.read(at, size)
        except (RuntimeError, OSError):
            return b"\0" * size

    def number(self, at, kind="<I"):
        return struct.unpack(kind, self.read(at, struct.calcsize(kind)))[0]

    def text(self, at, limit=2000):
        size = self.number(at - 4) if at > 0x10000 else 0
        return self.read(at, size * 2).decode("utf-16-le", "replace") if 0 < size <= limit else ""

    def object(self, hwnd):
        thread = win32process.GetWindowThreadProcessId(hwnd)[0]
        atom = kernel32.GlobalFindAtomW(f"ControlOfs{self.base:08X}{thread:08X}")
        return user32.GetPropW(hwnd, atom) or 0 if atom else 0

    def kind(self, thing):
        """Class name of an object, or ''."""
        about = self.number(thing) if thing > 0x10000 else 0
        at = self.number(about - 56) if self.base < about < self.base + 0x2000000 else 0
        raw = self.read(at, 64) if at else b"\0"
        name = raw[1:1 + raw[0]].decode("latin1") if 0 < raw[0] < 60 else ""
        return name if re.fullmatch(r"\w+", name) else ""

    def name(self, thing):
        name = self.text(self.number(thing + NAME), 128) if thing else ""
        return name if re.fullmatch(r"\w+", name) else ""

    def hint(self, thing):
        return self.text(self.number(thing + HINT), 300).split("|")[0].strip()

    def caption(self, thing):
        """Words of a drawn label."""
        at = self.number(thing + CAPTION)
        raw = b""
        while at > 0x10000 and len(raw) < 4000:  # in small steps: what follows the text may not be readable
            raw += self.read(at + len(raw), 64)
            words = raw.decode("utf-16-le", "replace")
            if "\0" in words:
                return words.split("\0")[0].replace("&", "").strip()
        return ""

    def color(self, thing):
        value = self.number(thing + COLOR)
        return f"#{value & 255:02X}{value >> 8 & 255:02X}{value >> 16 & 255:02X}" if value < 0x1000000 else ""

    def drawn(self, hwnd):
        """[(class, name, hint or words of a label, usable, (left, top, right, bottom) on screen)] of what this window only draws."""
        thing, out = self.object(hwnd), []
        holder = self.number(thing + DRAWN) if thing else 0
        if self.kind(holder) != "TList":
            return out
        items = self.number(holder + 4)
        for index in range(min(self.number(holder + 8), 500)):
            part = self.number(items + 4 * index)
            kind = self.kind(part)
            state = self.read(part + VISIBLE, 2) if kind else b"\0\0"
            left, top, width, height = struct.unpack("<4i", self.read(part + BOUNDS, 16))
            if state[0] and 0 < width < 5000 and 0 < height < 5000:
                x, y = win32gui.ClientToScreen(hwnd, (left, top))
                out.append((kind, self.name(part), self.caption(part) if kind == "TLabel" else self.hint(part), bool(state[1]), (x, y, x + width, y + height)))
        return out

    # ---- trees ---------------------------------------------------------
    def rows_from(self, row):
        """[(name, handle)] of a tree row and those after it on the same level. Asking the toolset takes two questions for each, and
        every question waits until it has drawn its window. None if anything doesn't fit: then ask."""
        out = []
        while row:
            after, node = self.number(row + 4), self.number(row + 20)
            if len(out) >= 5000 or self.kind(node) != "TTreeNode" or self.number(node + 16) != row:  # the node names its row
                return None
            words = self.number(node + 8)
            name = self.text(words)
            if words and not name:
                return None
            out.append((name.strip(), row))
            row = after
        return out

    def rows_under(self, row):
        """The same for the rows directly under one. None if that row can't be read."""
        node = self.number(row + 20)
        if self.kind(node) != "TTreeNode" or self.number(node + 16) != row:
            return None
        return self.rows_from(self.number(row + 8))

    # ---- grids ---------------------------------------------------------
    def _slot(self, holder, index):
        """Entry of Delphi's sparse list: a list of pages that are only there if used."""
        pages = self.number(holder + 4)
        if self.kind(holder) != "TSparseList" or self.kind(pages) != "TSparsePointerArray":
            return 0
        first, count = self.number(pages + 4), self.number(pages + 8, "<H")
        mask, shift = struct.unpack("<HH", self.read(pages + 12, 4))
        page = self.number(first + 4 * (index >> shift)) if first and shift < 16 and index >> shift < count else 0
        return self.number(page + 4 * (index & mask)) if page else 0

    def grid(self, hwnd):
        """{"columns", "rows", "current", "left", "top", "high", "widths"} of a text grid."""
        thing = self.object(hwnd)
        columns, rows = self.number(thing + COLUMNS), self.number(thing + ROWS)
        if not 0 < columns < 100 or not 0 < rows < 20000:
            raise RuntimeError("This grid can't be read. Use the picture.")
        widths = self.number(thing + WIDTHS)
        known = widths and self.number(widths) == columns
        return {"columns": columns, "rows": rows, "current": struct.unpack("<2i", self.read(thing + CURRENT, 8)),
                "left": self.number(thing + LEFT), "top": self.number(thing + TOP), "high": self.number(thing + HIGH) + 1, "widths": list(struct.unpack(f"<{columns}i", self.read(widths + 4, 4 * columns)))
                if known else None}

    def cells(self, hwnd, rows=None):
        """{row: [text of each column]}"""
        thing, shape = self.object(hwnd), self.grid(hwnd)
        data, out = self.number(thing + CELLS), {}
        for row in range(shape["rows"]) if rows is None else rows:
            line = self._slot(data, row)
            inner = self.number(line + 0x20) if line else 0
            slots = [self._slot(inner, column) if inner else 0 for column in range(shape["columns"])]
            out[row] = [self.text(self.number(slot + 4)).strip() if slot else "" for slot in slots]
        return out
