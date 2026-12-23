"""Names for the boxes in the toolset's windows.

Most labels in its dialogs are only drawn, so Windows can't say what a box is for. Two sources fix that, both only read:
the running toolset knows each box by its internal name (eTag, cbFaction), and nwtoolset.exe holds the layout of every
dialog with its label texts.
"""
import ctypes
import re
import struct
from ctypes import wintypes

import win32api
import win32process

user32, kernel32 = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
user32.GetPropW.argtypes, user32.GetPropW.restype = [wintypes.HWND, ctypes.c_void_p], ctypes.c_void_p
kernel32.GlobalFindAtomW.argtypes, kernel32.GlobalFindAtomW.restype = [wintypes.LPCWSTR], wintypes.ATOM
PREFIX = re.compile(r"^(?:lbl|cmb|chk|spn|edt|txt|btn|me|mm|lb|cb|xb|rb|se|sg|gb|ud|l|e|m|b|p)(?=[A-Z])")
SIZED = {2: "<b", 3: "<h", 4: "<i", 15: "<f", 16: "<q", 17: "<d", 19: "<q"}
COUNTED = {10: None, 12: "cp1252", 18: "utf-16-le", 20: "utf-8"}


def component(hwnd, memory, base=0x400000):
    """The internal name of a box in the running toolset, or ''. memory is a shield.Memory on it."""
    atom = kernel32.GlobalFindAtomW(f"ControlOfs{base:08X}{win32process.GetWindowThreadProcessId(hwnd)[0]:08X}")
    thing = user32.GetPropW(hwnd, atom) if atom else None
    if not thing:
        return ""
    try:
        at = struct.unpack("<I", memory.read(thing + 8, 4))[0]
        length = struct.unpack("<I", memory.read(at - 4, 4))[0] if at else 0
        name = memory.read(at, length * 2).decode("utf-16-le", "replace") if 0 < length < 128 else ""
    except (RuntimeError, OSError):
        return ""
    return name if re.fullmatch(r"\w+", name) else ""


class Stored:
    """Reads one dialog as Delphi stores it: {"class", "name", "props", "kids"}."""
    def __init__(self, data):
        if data[:4] != b"TPF0":
            raise ValueError("not a stored dialog")
        self.data, self.at = data, 4

    def take(self, size):
        self.at += size
        return self.data[self.at - size:self.at]

    def more(self):
        """Is there another entry? Steps over the end mark if not."""
        if self.data[self.at]:
            return True
        self.at += 1
        return False

    def word(self):
        return self.take(self.take(1)[0]).decode("cp1252", "replace")

    def props(self):
        out = {}
        while self.more():
            name = self.word()
            out[name] = self.value()
        return out

    def value(self):
        kind = self.take(1)[0]
        if kind in SIZED:
            return struct.unpack(SIZED[kind], self.take(struct.calcsize(SIZED[kind])))[0]
        if kind in COUNTED:
            size = struct.unpack("<I", self.take(4))[0] * (2 if kind == 18 else 1)
            return self.take(size).decode(COUNTED[kind], "replace") if COUNTED[kind] else self.take(size)
        if kind in (6, 7):
            return self.word()
        if kind in (8, 9):
            return kind == 9
        if kind in (0, 13):
            return None
        if kind == 5:
            return self.take(10)
        out = []
        if kind == 1:
            while self.more():
                out.append(self.value())
        elif kind == 11:
            while word := self.word():
                out.append(word)
        elif kind == 14:
            while self.more():
                if self.data[self.at] in (2, 3, 4):
                    self.value()
                self.take(1)
                out.append(self.props())
        else:
            raise ValueError(f"unknown value kind {kind}")
        return out

    def read(self):
        if self.data[self.at] & 0xF0 == 0xF0:
            if self.take(1)[0] & 2:
                self.value()
        out = {"class": self.word(), "name": self.word(), "props": self.props(), "kids": []}
        while self.more():
            out["kids"].append(self.read())
        return out


def merged(part, forms):
    """A part with everything its shared frame defines, changed as this dialog says."""
    kids = {k["name"]: k for k in part["kids"]}
    base = forms.get(part["class"].lower())
    if base and base is not part:
        base = merged(base, forms)
        both = [{"class": b["class"], "name": b["name"], "props": {**b["props"], **kids[b["name"]]["props"]},
                 "kids": merged_kids(b, kids[b["name"]])} if b["name"] in kids else b for b in base["kids"]]
        have = {b["name"] for b in both}
        return {**part, "props": {**base["props"], **part["props"]},
                "kids": both + [merged(k, forms) for n, k in kids.items() if n not in have]}
    return {**part, "kids": [merged(k, forms) for k in part["kids"]]}


def merged_kids(base, part):
    new = {k["name"]: k for k in part["kids"]}
    return [{**b, "props": {**b["props"], **new[b["name"]]["props"]}, "kids": merged_kids(b, new[b["name"]])}
            if b["name"] in new else b for b in base["kids"]] + \
        [k for n, k in new.items() if n not in {b["name"] for b in base["kids"]}]


def spoken(name):
    """'eSecretDoorDC' -> 'Secret Door DC'"""
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", PREFIX.sub("", name))


def label_boxes(part, out):
    """Fills out[name] with the label that belongs to each box, going by the dialog's own hints, then by position."""
    def box(k):
        p = k["props"]
        return p.get("Left") or 0, p.get("Top") or 0, p.get("Width") or 0, p.get("Height") or 13

    texts = [(k, (k["props"].get("Caption") or "").replace("&", "").strip(" :")) for k in part["kids"]
             if k["class"] in ("TLabel", "TStaticText", "TPanel")]
    texts = [(k, t) for k, t in texts if re.search(r"\w", t) and not t.startswith(k["name"])]
    for kid in part["kids"]:
        label_boxes(kid, out)
        name = kid["name"]
        if not name or kid["class"] in ("TLabel", "TStaticText", "TPanel", "TTabSheet") or "utton" in kid["class"] \
                or "CheckBox" in kid["class"]:
            continue
        left, top, _, high = box(kid)
        found = next((t for k, t in texts if k["props"].get("FocusControl") == name), None) or \
            next((t for k, t in texts if PREFIX.sub("", k["name"]) == PREFIX.sub("", name)), None)
        if not found:
            beside = [(box(k)[0], t) for k, t in texts
                      if box(k)[0] < left and abs(box(k)[1] + box(k)[3] / 2 - top - high / 2) <= 9]
            above = [(box(k)[1], t) for k, t in texts if 0 < top - box(k)[1] <= 20 and abs(box(k)[0] - left) < 12]
            found = max(beside)[1] if beside else max(above)[1] if above else spoken(name)
        out.setdefault(name, set()).add(found)
    return out


class Labels:
    def __init__(self, exe):
        module, self.forms, self.known = win32api.LoadLibraryEx(str(exe), 0, 2), {}, {}
        try:
            for name in win32api.EnumResourceNames(module, 10):
                data = win32api.LoadResource(module, 10, name)
                if data[:4] == b"TPF0":
                    form = Stored(data).read()
                    self.forms[form["class"].lower()] = form
        finally:
            win32api.FreeLibrary(module)

    def of(self, form_class):
        """{internal name: label} for a dialog."""
        key = form_class.lower()
        if key not in self.known:
            form = self.forms.get(key)
            found = label_boxes(merged(form, self.forms), {}) if form else {}
            self.known[key] = {n: next(iter(t)) if len(t) == 1 else spoken(n) for n, t in found.items()}
        return self.known[key]
