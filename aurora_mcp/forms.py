"""Editor windows by name: tabs, text boxes, drop-downs, check boxes and buttons. Used by the background mode."""
import ctypes
import struct
import time

import win32gui

BOXES = ("TEdit", "TMemo", "TRichEdit", "TAuroraEdit", "TSpinEdit", "TMaskEdit", "TLabeledEdit")


class Forms:
    """Mixed into BackgroundWindow."""

    def form(self):
        """The window that is waiting for input now."""
        return next(w for w in self.windows() if win32gui.IsWindowEnabled(w["hwnd"]))

    def tabs(self):
        """[(tab control, [names], which is in front)] in the front window."""
        from background import Scratch, ask
        out = []
        for hwnd in self._children(self.form()["hwnd"]):
            if win32gui.GetClassName(hwnd) not in ("TPageControl", "TTabControl"):
                continue
            names = []
            with Scratch(self.pid) as memory:
                for index in range(ask(hwnd, 0x1304)):
                    memory.write(b"\0" * 300, 100)
                    memory.write(struct.pack("<IIIIiiI", 1, 0, 0, memory.at + 100, 120, 0, 0))
                    ask(hwnd, 0x133C, index, memory.at)
                    names.append(memory.text(100))
            if any(names):
                out.append((hwnd, names, ask(hwnd, 0x130B)))
        return out

    def choose_tab(self, name):
        from background import Scratch, ask
        found = self.tabs()
        for hwnd, names, _ in found:
            index = next((i for i, n in enumerate(names) if n.strip().lower() == name.strip().lower()), None)
            if index is None:
                continue
            with Scratch(self.pid) as memory:
                ask(hwnd, 0x130A, index, memory.at)
                left, top, right, bottom = struct.unpack("<iiii", memory.read(16))
            self.click(win32gui.ClientToScreen(hwnd, ((left + right) // 2, (top + bottom) // 2)))
            time.sleep(0.25)
            if ask(hwnd, 0x130B) not in range(len(names)):
                raise RuntimeError(f"The {name} tab didn't open")
            return
        raise ValueError(f"No tab {name!r}. Tabs: {'; '.join(', '.join(names) for _, names, _ in found) or 'none'}")

    def fields(self):
        """Boxes of the front window: [{id, kind, value, box, ...}]. id is only valid until the window changes."""
        from background import ask
        from toolset_window import control_text
        out = []
        for hwnd in self._children(self.form()["hwnd"]):
            kind, usable = win32gui.GetClassName(hwnd), win32gui.IsWindowEnabled(hwnd)
            entry = {"id": hwnd, "box": self._box(win32gui.GetWindowRect(hwnd))}
            if kind in BOXES or kind.endswith("Edit") and kind != "TSEdit" and kind != "Edit":
                entry.update(kind="text", value=control_text(hwnd, 2000))
            elif "ComboBox" in kind:
                entry.update(kind="choice", value=control_text(hwnd), choices=ask(hwnd, 0x146))
            elif "CheckBox" in kind or "RadioButton" in kind:
                entry.update(kind="tick", name=control_text(hwnd), value=bool(ask(hwnd, 0xF0)))
            elif "utton" in kind and not kind.startswith("TSpin"):
                entry.update(kind="button", name=control_text(hwnd).replace("&", ""))
            else:
                continue
            if not usable:
                entry["disabled"] = True
            out.append(entry)
        return sorted(out, key=lambda e: (e["box"][1] // 12, e["box"][0]))

    def choices(self, hwnd):
        from background import ask
        out = []
        for index in range(ask(hwnd, 0x146)):
            buf = ctypes.create_unicode_buffer(500)
            ask(hwnd, 0x148, index, ctypes.cast(buf, ctypes.c_void_p).value)
            out.append(buf.value)
        return out

    def set_field(self, hwnd, value):
        """Fill in one box the way a person would, and read it back."""
        from background import ask
        from toolset_window import control_text
        known = {f["id"]: f for f in self.fields()}
        if hwnd not in known:
            raise ValueError("That box isn't in the front window any more. Use read_form again.")
        field = known[hwnd]
        if field.get("disabled"):
            raise ValueError("That box is greyed out")
        if field["kind"] == "tick":
            wanted = str(value).strip().lower() in ("true", "yes", "on", "1")
            if field["value"] != wanted:
                win32gui.PostMessage(hwnd, 0xF5, 0, 0)
                self.panic.sleep(0.25)
            got = bool(ask(hwnd, 0xF0))
            if got != wanted:
                raise RuntimeError("The tick didn't change")
            return str(got)
        if field["kind"] == "choice":
            names = self.choices(hwnd)
            index = next((i for i, n in enumerate(names) if n.strip().lower() == str(value).strip().lower()), None)
            if index is None:
                near = [n for n in names if str(value).strip().lower() in n.lower()] or names
                inner = next((h for h in self._children(hwnd) if win32gui.GetClassName(h) == "Edit"), None)
                if inner:  # this kind can also be typed into
                    return self._fill(inner, str(value))
                raise ValueError(f"No choice {value!r}. Choices: {', '.join(near[:60])}")
            ask(hwnd, 0x14E, index)
            parent, number = win32gui.GetParent(hwnd), win32gui.GetDlgCtrlID(hwnd) & 0xFFFF
            for note in (1, 9):  # selection changed, and confirmed
                win32gui.PostMessage(parent, 0x111, note << 16 | number, hwnd)
            self.panic.sleep(0.25)
            return control_text(hwnd)
        if field["kind"] == "text":
            return self._fill(hwnd, str(value))
        raise ValueError("That is a button: use press_button")

    def _fill(self, hwnd, text):
        from background import ask
        from toolset_window import control_text
        left, top, right, bottom = win32gui.GetClientRect(hwnd)
        self.click(win32gui.ClientToScreen(hwnd, (min(6, right - 1), min(8, bottom - 1))))
        ask(hwnd, 0xB1, 0, 0xFFFFFFFF)  # select everything
        if text:
            self.clicked = hwnd
            for letter in text.replace("\r\n", "\n").replace("\n", "\r"):
                self.panic.check()
                win32gui.PostMessage(hwnd, 0x102, ord(letter), 1)
                time.sleep(0.004)
        else:
            win32gui.PostMessage(hwnd, 0x100, 0x2E, 1)
        time.sleep(0.15)
        got = control_text(hwnd, len(text) + 200)
        self.hotkey("tab")  # leaving the box is what makes some editors accept the value
        time.sleep(0.15)
        if got.replace("\r\n", "\n") != text.replace("\r\n", "\n"):
            raise RuntimeError(f"The box now holds {got[:100]!r}. It may have a limit or accept only numbers.")
        return control_text(hwnd, len(text) + 200) if win32gui.IsWindow(hwnd) else got

    def press_button(self, name, number=1):
        """Press a button of the front window by its text. number picks one of several with the same text."""
        hits = [f for f in self.fields() if f["kind"] == "button"
                and f["name"].strip(" .").lower() == name.strip(" .").lower()]
        if len(hits) < number:
            raise ValueError("Buttons here: " + ", ".join(f["name"] or "(no text)" for f in self.fields()
                                                          if f["kind"] == "button"))
        if hits[number - 1].get("disabled"):
            raise ValueError(f"{name} is greyed out")
        self.panic.check()
        left, top, right, bottom = win32gui.GetWindowRect(hits[number - 1]["id"])
        self.point_at(((left + right) // 2, (top + bottom) // 2), pressed=True)
        win32gui.PostMessage(hits[number - 1]["id"], 0xF5, 0, 0)
        time.sleep(0.4)
