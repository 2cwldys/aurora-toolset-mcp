"""Editor windows by name: tabs, text boxes, drop-downs, check boxes and buttons. Used by the background mode."""
import ctypes
import re
import struct
import time

import win32con
import win32gui

import colortext
from toolset_window import in_one_go, pid_of, post

BOXES = ("TEdit", "TMemo", "TRichEdit", "TAuroraEdit", "TSpinEdit", "TMaskEdit", "TLabeledEdit")


class Forms:
    """Mixed into BackgroundWindow."""

    def form(self):
        """The window that is waiting for input now."""
        front = self.until(lambda: next((w for w in self.windows() if win32gui.IsWindowEnabled(w["hwnd"])), None) or self.put_back(), 10)  # while a window opens, none takes input for a moment
        if not front:
            raise RuntimeError("No toolset window takes input. It is busy: wait, then look.")
        return front

    def put_back(self):
        """Somebody minimized the toolset: then all its windows are hidden, and none ever takes input. They come back behind all others -> None, for whoever waits looks again.
        Only what it owns is shown, and it stays minimized itself: brought back whole, the toolset takes the focus from whoever is typing"""
        for hwnd in self._top_level(minimized=True):
            if pid_of(hwnd) == self.pid and win32gui.IsIconic(hwnd):
                ctypes.windll.user32.ShowOwnedPopups(hwnd, True)
                for one in self.windows():
                    win32gui.SetWindowPos(one["hwnd"], win32con.HWND_BOTTOM, 0, 0, 0, 0, win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_NOACTIVATE)

    def figure(self):
        """The creature as its window shows it, or None"""
        form = self.form()["hwnd"]
        box = next((win32gui.GetWindowRect(h) for h in self._children(form) if win32gui.GetClassName(h) == "TAuroraPanel"), None)
        if not box:
            return None
        left, top = self.origin
        return self.screenshot().crop((box[0] - left, box[1] - top, box[2] - left, box[3] - top))

    def in_front(self):
        """What to do about a dialog that keeps the main window waiting, or None"""
        front = self.form()
        return None if front["class"] == "TfrmFrame" else f"The window {front['title']!r} is in front and has to be finished first: press_button(\"Cancel\") closes it, press_button(\"OK\") takes what stands in it."

    @in_one_go
    def tabs(self):
        """[(tab control, [names], which is in front)] in the front window."""
        from background import Scratch, ask
        out, form = [], self.form()
        steady = "Properties" in form["title"]  # its tabs stay as they are. Elsewhere they are open files, and change
        kept = getattr(self, "_tabs", {}) if steady else {}
        for hwnd in self._children(form["hwnd"]):
            if win32gui.GetClassName(hwnd) not in ("TPageControl", "TTabControl"):
                continue
            if names := kept.get((form["hwnd"], form["title"], hwnd)):
                out.append((hwnd, names, ask(hwnd, 0x130B)))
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
        if steady:
            self._tabs = {(form["hwnd"], form["title"], hwnd): names for hwnd, names, _ in out}
        return out

    def area_tabs(self, areas):
        """([open areas], the one in front or None). areas: the file names of the module's areas."""
        for _, names, front in self.tabs():
            names = [n.strip(" *").lower() for n in names]
            if any(n in areas for n in names):
                return [n for n in names if n in areas], names[front] if 0 <= front < len(names) and names[front] in areas else None
        return [], None

    def choose_tab(self, name, then=None):
        """then: what to choose from its right-click menu, such as Close"""
        from background import Scratch, ask
        wanted = name.strip(" *").lower()
        for attempt in range(12):  # a window that is still opening gets its tabs a moment later
            if attempt:
                self.panic.sleep(0.25)
            found = self.tabs()
            if any(wanted == n.strip(" *").lower() for _, names, _ in found for n in names):
                break
        for hwnd, names, _ in found:
            index = next((i for i, n in enumerate(names) if n.strip(" *").lower() == wanted), None)  # * is unsaved
            if index is None:
                continue
            def place():
                with Scratch(self.pid) as memory:
                    ask(hwnd, 0x130A, index, memory.at)
                    return struct.unpack("<iiii", memory.read(16))
            left, top, right, bottom = place()
            # More tabs than fit: two small arrows at the end of the row scroll it.
            arrows = next((h for h in self._children(hwnd) if win32gui.GetClassName(h) == "msctls_updown32"
                           and win32gui.GetParent(h) == hwnd), None)
            if arrows:
                end = win32gui.ScreenToClient(hwnd, win32gui.GetWindowRect(arrows)[:2])[0]
                for first in range(index, -1, -1):
                    if left >= 0 and right <= end:
                        break
                    ask(hwnd, 0x114, 4 | first << 16, arrows)
                    self.panic.sleep(0.05)
                    left, top, right, bottom = place()
                    if left >= 0:  # as far to the left as it can be, so it is in view
                        right = min(right, end)
                        break
            spot = win32gui.ClientToScreen(hwnd, ((left + right) // 2, (top + bottom) // 2))
            self.click(spot)
            self.until(lambda: ask(hwnd, 0x130B) == index, 1)
            self.rest(0.2)
            if ask(hwnd, 0x130B) != index:
                raise RuntimeError(f"The {name} tab didn't open. Something may be waiting for an answer: look at the picture.")
            return self.choose_at(spot, then) if then else None
        raise ValueError(f"No tab {name!r}. Tabs: {'; '.join(', '.join(names) for _, names, _ in found) or 'none'}")

    def parts(self, form):
        """({box: internal name}, {name: label}, {box: color}, [what is only drawn]) of a window. Empty if it can't be read."""
        from background import exe_path
        from labels import Labels
        try:
            if not getattr(self, "labels", None):
                self.labels = Labels(exe_path(self.pid))
            boxes = self._children(form["hwnd"])
            with self.inside() as toolset:
                things = {h: toolset.object(h) for h in boxes}
                names = {h: name for h, thing in things.items() if (name := toolset.name(thing))}
                colors = {h: toolset.color(things[h]) for h, name in names.items() if re.fullmatch(r"p\w*(Color|Light\d)|Panel\d+", name)}
                drawn = [part for h in [form["hwnd"], *boxes] for part in toolset.drawn(h)
                         if part[0] in ("TSpeedButton", "TToolButton", "TImage", "TLabel") and "eparator" not in part[1]]
            return names, self.labels.of(form["class"]), colors, drawn
        except Exception:  # names are a help, never a reason to fail
            return {}, {}, {}, []

    def fields(self, values=True):
        """Boxes of the front window: [{id, kind, value, box, ...}]. id is only valid until the window changes. values: True, or the id of
        the only box whose value matters, or False: each value is a question to the toolset."""
        form = self.form()
        return self._fields(form, self.parts(form), values)

    @in_one_go
    def _fields(self, form, parts, values):
        from background import ask
        from labels import spoken
        from toolset_window import control_text
        out, labels, (names, known, colors, drawn) = [], [], parts
        for hwnd in self._children(form["hwnd"]):
            if win32gui.GetClassName(hwnd) in ("TStaticText", "TPanel", "Static") and (words := control_text(hwnd).replace("&", "").strip()):
                at = win32gui.GetWindowRect(hwnd)
                if win32gui.IsWindowVisible(hwnd) and at[3] - at[1] < 40:  # not a big panel with a forgotten text
                    labels.append((words, at))
        labels += [(words, box) for kind, _, words, _, box in drawn if kind == "TLabel" and words]
        for hwnd in self._children(form["hwnd"]):
            kind, usable, part = win32gui.GetClassName(hwnd), win32gui.IsWindowEnabled(hwnd), names.get(hwnd, "")
            entry = {"id": hwnd, "box": self._box(win32gui.GetWindowRect(hwnd))}
            if part:
                entry["part"] = part
            asked = values is True or values == hwnd and values is not False
            if kind in BOXES or kind.endswith("Edit") and kind != "TSEdit" and kind != "Edit":
                entry.update(kind="text", **({"value": control_text(hwnd, 2000)} if asked else {}))
            elif "ComboBox" in kind:
                entry.update(kind="choice", **({"value": control_text(hwnd), "choices": ask(hwnd, 0x146)} if asked else {}))
            elif "CheckBox" in kind or "RadioButton" in kind or kind == "TGroupButton":
                entry.update(kind="tick", name=control_text(hwnd).replace("&", ""), **({"value": bool(ask(hwnd, 0xF0))} if asked else {}))
            elif kind == "TTrackBar":
                entry.update(kind="slider", **({"value": ask(hwnd, 0x400), "range": (ask(hwnd, 0x401), ask(hwnd, 0x402))} if asked else {}))
            elif hwnd in colors and (not part.startswith("Panel") or entry["box"][2] - entry["box"][0] < 80):
                entry.update({"kind": "color", "value": colors[hwnd]} if not part.startswith("Panel") else
                             {"kind": "button", "name": part, "value": colors[hwnd]})
            elif ("utton" in kind or kind == "TBitBtn") and not kind.startswith("TSpin"):  # a TBitBtn has a picture and often no text
                entry.update(kind="button", name=control_text(hwnd).replace("&", "") or (spoken(part) if part and kind == "TBitBtn" else ""))
            else:
                continue
            if not usable:
                entry["disabled"] = True
            left, top, _, bottom = win32gui.GetWindowRect(hwnd)
            beside = [(at[2], words.rstrip(":")) for words, at in labels if words not in ("Min", "Max") and at[2] <= left + 30 and at[1] <= (top + bottom) / 2 <= at[3]]
            if entry.get("name"):
                pass  # it says itself what it is
            elif beside:  # text that is really there, the nearest one to the left
                entry["label"] = max(beside)[1]
            elif part and entry["kind"] in ("text", "choice", "slider", "color"):
                entry["label"] = known.get(part) or spoken(part)
            elif part and entry["kind"] == "tick" and not entry["name"]:
                entry["label"] = spoken(part)
            out.append(entry)
        for kind, part, hint, usable, box in drawn:
            if kind == "TLabel":
                continue
            entry = {"id": 0, "kind": "button", "name": hint or spoken(part), "part": part, "drawn": True, "box": self._box(box),
                     "spot": ((box[0] + box[2]) // 2, (box[1] + box[3]) // 2)}
            out.append(entry if usable else {**entry, "disabled": True})
        return sorted(out, key=lambda e: (e["box"][1] // 12, e["box"][0]))

    @in_one_go
    def choices(self, hwnd, begins=None):
        from background import ask
        out, rows = [], range(ask(hwnd, 0x146))
        if len(rows) > 400:
            if not begins:
                raise ValueError(f"This box has {len(rows)} choices. Say how the name begins.")
            rows, at = [], -1
            while len(rows) < 100 and (at := self.find_choice(hwnd, begins, at, whole=False)) is not None and at not in rows:
                rows.append(at)
        for index in rows:
            buf = ctypes.create_unicode_buffer(500)
            ask(hwnd, 0x148, index, ctypes.cast(buf, ctypes.c_void_p).value)
            out.append(buf.value)
        return out

    def drawn_spot(self, name):
        """Where the middle of a picture is that the front window only draws, such as a slot of the inventory, by the toolset's own name for it"""
        window = self.form()["hwnd"]
        with self.inside() as toolset:
            for hwnd in [window, *self._children(window)]:
                if not win32gui.IsWindowVisible(hwnd):
                    continue
                for _, called, _, _, box in toolset.drawn(hwnd):
                    if called.lower() == name.lower():
                        left, top, right, bottom = win32gui.GetWindowRect(hwnd)  # the picture can be larger than the part of it that is shown
                        return (max(left, box[0]) + min(right, box[2])) // 2, (max(top, box[1]) + min(bottom, box[3])) // 2
        raise ValueError(f"The window in front has no {name}. Look.")

    def field_hits(self, name):
        """The boxes of the front window with this label or internal name. A few labels are wrong: the box for the perception range is called "Challenge Rating". So "Perception Range"
        also finds cbPerceptionRange, if nothing else is called so"""
        plain = lambda text: text.replace(" ", "").strip(":.").lower()
        boxes = [f for f in self.fields(False) if f["kind"] != "button"]
        return ([f["id"] for f in boxes if plain(str(name)) in [plain(f.get(k) or "") for k in ("name", "label", "part")]]
                or [f["id"] for f in boxes if plain(str(name)) and plain(str(name)) == plain(re.sub(r"^(?:e|m|cb|xb|rb|tb)(?=[A-Z])", "", f.get("part") or ""))])

    def field_id(self, name):
        """The number of a box, from its number, its label or its internal name."""
        if str(name).isdigit():
            return int(name)
        for attempt in range(12):  # a window that is still opening gets its fields a moment later
            if attempt:
                self.panic.sleep(0.25)
            if hits := self.field_hits(name):
                break
        if len(hits) != 1:
            fields = [f for f in self.fields() if f["kind"] != "button"]
            names = sorted({f.get("name") or f.get("label", "") for f in fields} - {""})
            raise ValueError(f"{len(hits)} fields are called {name!r}. Named here: {', '.join(names)}. It may be on another "
                             "tab. For equal names use the word in brackets or the id from read_form.")
        return hits[0]

    def find_choice(self, hwnd, name, after=-1, whole=True):
        """Where a name is in a choice box, or None. Windows does the search: script boxes hold thousands of names."""
        from background import ask
        text = ctypes.create_unicode_buffer(name)
        at = ask(hwnd, 0x158 if whole else 0x14C, after & 0xFFFFFFFF, ctypes.addressof(text)) & 0xFFFFFFFF
        return None if at == 0xFFFFFFFF else at

    @in_one_go
    def choice_rows(self, hwnd, indexes):
        """The row of a game table that the toolset keeps with each of these choices"""
        from background import ask
        return [ask(hwnd, 0x150, n) for n in indexes]

    def set_field(self, hwnd, value):
        """Fill in one box the way a person would, and read it back."""
        value = colortext.written(value) if isinstance(value, str) else value
        from background import ask
        from toolset_window import control_text
        known = {f["id"]: f for f in self.fields(hwnd)}
        if hwnd not in known:
            raise ValueError("That box isn't in the front window any more. Use read_form again.")
        field = known[hwnd]
        if field.get("disabled"):
            raise ValueError("That box is greyed out")
        if field["kind"] == "tick":
            wanted = str(value).strip().lower() in ("true", "yes", "on", "1")
            if field["value"] != wanted:
                post(hwnd, 0xF5, 0, 0)
            if not self.until(lambda: bool(ask(hwnd, 0xF0)) == wanted, 1):
                raise RuntimeError("The tick didn't change")
            return str(wanted)
        if field["kind"] == "slider":
            low, high = field["range"]
            wanted = int(value)
            if not low <= wanted <= high:
                raise ValueError(f"The slider goes from {low} to {high}")
            ask(hwnd, 0x405, 1, wanted)
            for note in (5 | wanted << 16, 8):  # moved, and let go
                ask(win32gui.GetParent(hwnd), 0x114, note, hwnd)
            return str(ask(hwnd, 0x400))
        if field["kind"] == "color":
            return self._set_color(field, str(value))
        if field["kind"] == "choice":
            index = self.find_choice(hwnd, str(value))
            if index is not None:  # two tails are called Devil: a devil's, and a whole devil to ride on. The older row is meant
                same = [index]
                while (again := self.find_choice(hwnd, str(value), same[-1])) is not None and again not in same:
                    same.append(again)
                if len(same) > 1:
                    index = min(zip(self.choice_rows(hwnd, same), same))[1]
            elif re.fullmatch(r"(?:row )?\d{1,5}", str(value).strip().lower()):  # "Head": 5
                wanted, count = int(str(value).lower().replace("row", "")), ask(hwnd, 0x146)
                index = next((n for n, row in enumerate(self.choice_rows(hwnd, range(count))) if row == wanted), None)
            if index is None and re.fullmatch(r"Part \d{3}", str(value)):  # a piece of armor: "014 (Part 005)"
                index = next((n for n, text in enumerate(self.choices(hwnd)) if text.endswith(f"({value})")), None)
            if index is None:
                inner = next((h for h in self._children(hwnd) if win32gui.GetClassName(h) == "Edit"), None)
                if inner:  # this kind can also be typed into
                    return self._fill(inner, str(value))
                near = [] if ask(hwnd, 0x146) > 400 else self.choices(hwnd)
                near = [n for n in near if str(value).strip().lower() in n.lower()] or near
                raise ValueError(f"No choice {value!r}. Choices: {', '.join(near[:60]) or 'see read_choices'}")
            ask(hwnd, 0x14E, index)
            parent, number = win32gui.GetParent(hwnd), win32gui.GetDlgCtrlID(hwnd) & 0xFFFF
            for note in (1, 9):  # selection changed, and confirmed
                post(parent, 0x111, note << 16 | number, hwnd)
            self.rest(0.25)
            return control_text(hwnd)
        if field["kind"] == "text":
            got = self._fill(hwnd, str(value))
            if got != str(value) and re.fullmatch(r"-?0*[.,]0+", str(value).strip()):
                got = self._fill(hwnd, "0")  # boxes for numbers drop 0.00 without a word, but take 0
            return got
        raise ValueError("That is a button: use press_button")

    def _set_color(self, field, value):
        """Through the color window that the toolset opens. value is #RRGGBB."""
        from background import ask
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ValueError("Give the color as #RRGGBB")
        left, top, right, bottom = win32gui.GetWindowRect(field["id"])
        before = self.form()["hwnd"]
        self.click(((left + right) // 2, (top + bottom) // 2))

        def opened():
            window = self.form()
            return window if window["hwnd"] != before and window["class"] in ("#32770", "TdlgColorSelection") else None
        if not (window := self.until(opened, 3)):
            raise RuntimeError("No color window opened. Look at the picture.")

        def closed():
            if not self.until(lambda: self.form()["hwnd"] == before, 2):
                raise RuntimeError("The color window didn't close. Look at the picture.")
            return self._now_color(field, value)
        if window["class"] == "TdlgColorSelection":  # lights of a tile: 32 fixed colors
            chart = {f["value"].upper(): f["name"] for f in self.fields() if f.get("part", "").startswith("Panel")}
            self.press_button(chart.get(value.upper(), "Cancel"))
            if value.upper() not in chart:
                raise ValueError(f"This light can only be: {', '.join(chart)}")
            self.caught_up(2)
            self.press_button("OK")
            return closed()
        boxes = lambda: {win32gui.GetDlgCtrlID(h): h for h in self._children(window["hwnd"])}
        if 706 not in boxes():
            post(boxes()[719], 0xF5, 0, 0)  # Define Custom Colors
            self.until(lambda: {706, 707, 708} <= boxes().keys(), 2)
        for number, at in ((706, 1), (707, 3), (708, 5)):  # red, green, blue
            text = ctypes.create_unicode_buffer(str(int(value[at:at + 2], 16)))
            ask(boxes()[number], 0xC, 0, ctypes.addressof(text))
        post(boxes()[1], 0xF5, 0, 0)
        return closed()

    def _now_color(self, field, value):
        now = lambda: next((f["value"] for f in self.fields(False) if f["id"] == field["id"]), "")
        if not self.until(lambda: now().lower() == value.lower(), 1):  # the window paints it a moment later
            raise RuntimeError(f"The color is now {now()}, not {value}")
        return now()

    def _fill(self, hwnd, text):
        from background import ask
        from toolset_window import control_text
        left, top, right, bottom = win32gui.GetClientRect(hwnd)
        self.click(win32gui.ClientToScreen(hwnd, (min(6, right - 1), min(8, bottom - 1))))
        ask(hwnd, 0xB1, 0, 0xFFFFFFFF)  # select everything
        if text:
            self.clicked = hwnd
            for count, letter in enumerate(text.replace("\r\n", "\n").replace("\n", "\r"), 1):
                self.panic.check()
                post(hwnd, 0x102, ord(letter), 1)
                if not self.fast:
                    time.sleep(0.004)
                elif not count % 200:
                    self.rest(0)
        else:
            post(hwnd, 0x100, 0x2E, 1)
        self.rest(0.15)
        got = self._arrived(hwnd, text)
        if text and len(got) > len(text) and got.lower().startswith(text.lower()):  # boxes for file names complete "goblin" to "goblin_death", a name used before
            post(hwnd, 0x100, 0x2E, 1)  # what they added is selected
            self.rest(0.15)
            got = control_text(hwnd, len(text) + 200)
        self.hotkey("tab")  # leaving the box is what makes some editors accept the value
        self.rest(0.15)
        if got.replace("\r\n", "\n") != text.replace("\r\n", "\n"):
            raise RuntimeError(f"The box now holds {got[:100]!r}. It may have a limit or accept only numbers.")
        return control_text(hwnd, len(text) + 200) if win32gui.IsWindow(hwnd) else got

    def _arrived(self, hwnd, text):
        """What stands in a box once all letters are there. A busy toolset takes them later, and half a word is no limit of the box as long as it still grows"""
        from toolset_window import control_text
        plain = lambda said: said.replace("\r\n", "\n")
        got, since = control_text(hwnd, len(text) + 200), time.monotonic()
        while len(plain(got)) < len(plain(text)) and plain(text).startswith(plain(got)) and time.monotonic() - since < 1:
            self.rest(0.05)
            if (now := control_text(hwnd, len(text) + 200)) != got:
                got, since = now, time.monotonic()
        return got

    def press_button(self, name, number=1):
        """Press a button of the front window by its text. number picks one of several with the same text."""
        for _ in range(12):  # a window that is still opening gets its buttons a moment later
            hits = [f for f in self.fields(False) if f["kind"] == "button"
                    and name.strip(" .<>").lower() in (f["name"].strip(" .<>").lower(), f.get("part", "").lower())]
            if len(hits) >= number and not hits[number - 1].get("disabled"):
                break
            self.panic.sleep(0.25)
        if len(hits) < number:
            raise ValueError("Buttons here: " + ", ".join(f["name"].strip(" .") or f.get("part") or "(no text)" for f in self.fields()
                                                          if f["kind"] == "button"))
        if hits[number - 1].get("disabled"):
            raise ValueError(f"{name} is greyed out")
        self.panic.check()
        hit = hits[number - 1]
        if hit.get("drawn") or "value" in hit:  # not a real button to Windows
            left, top, right, bottom = win32gui.GetWindowRect(hit["id"]) if hit["id"] else (0, 0, 0, 0)
            self.click(hit.get("spot") or ((left + right) // 2, (top + bottom) // 2))
            return
        left, top, right, bottom = win32gui.GetWindowRect(hit["id"])
        self.point_at(((left + right) // 2, (top + bottom) // 2), pressed=True)
        post(hits[number - 1]["id"], 0xF5, 0, 0)
        self.rest(0.4)
