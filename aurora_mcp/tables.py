"""Tables in dialogs: skills, feats, spells, variables, portraits, load screens, faction feelings. Part of the background mode."""
import ctypes
import struct
from concurrent.futures import ThreadPoolExecutor

import win32gui

from toolset_window import post

KINDS = ("TStringGrid", "TListView")


class Tables:
    def inside(self):
        from delphi import Inside
        from shield import Memory
        return Inside(Memory(self.pid))

    def tables(self):
        """[(hwnd, class, name)] of the tables in the front window."""
        with self.inside() as toolset:
            return [(h, win32gui.GetClassName(h), toolset.name(toolset.object(h)))
                    for h in self._children(self.form()["hwnd"]) if win32gui.GetClassName(h) in KINDS]

    def table(self, name=None):
        found = [t for t in self.tables() if not name or t[2].lower() == name.lower()]
        if len(found) != 1:
            raise ValueError(f"{len(found)} tables here. Name one of: {', '.join(t[2] for t in self.tables()) or 'none'}")
        return found[0]

    def table_rows(self, hwnd, only=None):
        """(column names, {row number: [texts]}). only: the one row that is needed."""
        if win32gui.GetClassName(hwnd) == "TStringGrid":
            with self.inside() as toolset:
                rows = toolset.cells(hwnd, None if only is None else [0, only])
                feats = toolset.name(toolset.object(hwnd)) == "sgFeatsTable" and self._feats(toolset)
            heads = rows.pop(0)
            if feats is not False:  # the table itself doesn't notice its ticks
                for cells in rows.values():
                    cells[2] = "1" if cells[0] in feats else "0"
            return heads, rows
        from background import Scratch, ask
        self.end_edit(hwnd)
        head = ask(hwnd, 0x101F)
        columns = max(1, ask(head, 0x1200) if head else 1)
        head_item = lambda at, c: struct.pack("<IiiIiiii", 4, 0, 0, at, 450, 0, 0, 0)
        row_item = lambda at, c: struct.pack("<IiiIIIiiiiiiiii", 1, 0, c, 0, 0, at, 450, *[0] * 8)

        def read(jobs):
            """[(message, row, column, layout)] -> texts"""
            with Scratch(self.pid) as memory:
                texts = []
                for message, row, column, layout in jobs:
                    memory.write(b"\0" * 1000, 100)
                    memory.write(layout(memory.at + 100, column))
                    ask(hwnd, message, row, memory.at)
                    texts.append(memory.text(100).strip())
                return texts
        names = read([(0x105F, c, c, head_item) for c in range(columns)])
        wanted = [only] if only is not None else list(range(min(ask(hwnd, 0x1004), 3000)))
        # Some pages answer one message per drawn picture. Questions that come together are answered together.
        jobs = [(0x1073, r, c, row_item) for r in wanted for c in range(columns)]
        lanes = min(16, len(jobs)) or 1
        with ThreadPoolExecutor(lanes) as pool:
            parts = list(pool.map(read, [jobs[lane::lanes] for lane in range(lanes)]))
        texts = [parts[at % lanes][at // lanes] for at in range(len(jobs))]
        return names, {r: texts[n * columns:(n + 1) * columns] for n, r in enumerate(wanted)}

    def table_size(self, hwnd):
        """(rows, column names), quicker than reading it all"""
        from background import ask
        if win32gui.GetClassName(hwnd) == "TListView":
            count = ask(hwnd, 0x1004)
            return count, self.table_rows(hwnd, 0)[0]
        with self.inside() as toolset:
            return toolset.grid(hwnd)["rows"] - 1, toolset.cells(hwnd, [0])[0]

    def _feats(self, toolset):
        """Names in the summary box under the feats, which has the real list."""
        from toolset_window import control_text
        for box in self._children(self.form()["hwnd"]):
            if toolset.name(toolset.object(box)) == "meFeatsSummary":
                return {line.strip() for line in control_text(box, 60000).splitlines() if line.startswith(" ")}
        return False

    def end_edit(self, hwnd):
        """A clicked list row may open a small box to type in. The toolset is very slow until that is closed."""
        from background import ask
        if box := ask(hwnd, 0x1018):
            post(box, 0x100, 13, 0x1C0001)
            for _ in range(20):
                self.panic.sleep(0.05)
                if not ask(hwnd, 0x1018):
                    return

    def cell_spot(self, hwnd, row, column):
        """Brings a cell into view and gives its middle on the screen."""
        from background import Scratch, ask
        width, height = win32gui.GetClientRect(hwnd)[2:]
        if win32gui.GetClassName(hwnd) == "TListView":
            ask(hwnd, 0x1013, row, 0)
            with Scratch(self.pid) as memory:
                memory.write(struct.pack("<4i", 2 if column == 0 else 0, column, 0, 0))
                ask(hwnd, 0x1038 if column else 0x100E, row, memory.at)
                left, top, right, bottom = struct.unpack("<4i", memory.read(16))
            return win32gui.ClientToScreen(hwnd, (min((left + right) // 2, left + 40), (top + bottom) // 2))
        with self.inside() as toolset:
            def shape(): return toolset.grid(hwnd)
            high = shape()["high"]  # with the line under it
            fits = max(1, height // high - 1)
            now = shape()
            if not now["top"] <= row < now["top"] + fits:
                last = max(1, now["rows"] - fits)
                target, reach = max(1, min(row - fits // 2, last)), win32gui.GetScrollInfo(hwnd, 1)[2] or 127
                ask(hwnd, 0x115, 5 | min(reach, round(target / last * reach)) << 16)
                for _ in range(200):
                    self.panic.check()
                    top = shape()["top"]
                    if top <= row < top + fits:
                        break
                    ask(hwnd, 0x115, int(top <= row))  # one line down, or up
                now = shape()
                if not now["top"] <= row < now["top"] + fits:
                    raise RuntimeError("That row couldn't be brought into view")
            widths = now["widths"] or [width // now["columns"]] * now["columns"]
            still = 0 if win32gui.GetClassName(hwnd) == "TValueListEditor" or toolset.cells(hwnd, [0])[0][0] else 1  # a first column without a name holds names and doesn't scroll
            for _ in range(2 * now["columns"]):
                left = max(still, now["left"])
                shown = [*range(still), *range(left, now["columns"])]
                x = sum(widths[c] + 1 for c in shown if c < column) + 11  # ticks are drawn at the left of their cell
                if column in shown and x < width - 4:
                    break
                ask(hwnd, 0x114, int(column in shown))  # one column to the right, or to the left
                now = shape()
            else:
                raise RuntimeError("That column couldn't be brought into view")
        return win32gui.ClientToScreen(hwnd, (x, (row - now["top"] + 1) * high + high // 2))

    def set_parameters(self, values):
        """Fill the Name and Value table under a conversation's script with exactly these. -> what it holds afterwards"""
        from background import ask
        from toolset_window import control_text
        shown = [h for h in self._children(self.form()["hwnd"]) if win32gui.GetClassName(h) == "TValueListEditor"]
        if len(shown) != 1:
            raise RuntimeError("Select a line of the conversation, then the tab 'Text Appears When ...' or 'Actions Taken'.")
        for name, value in values.items():
            if not str(name).strip() or "=" in str(name) or "\n" in f"{name}{value}":
                raise ValueError(f"Not a parameter name and value: {name!r}, {value!r}")
        grid = shown[0]
        with self.inside() as toolset:
            kind = "Condition" if "Condition" in toolset.name(toolset.object(grid)) else "Action"

        def rows():
            with self.inside() as toolset:
                return toolset.grid(grid)["rows"] - 1

        def cell(row, column, new=None):
            self.click(self.cell_spot(grid, row, column))
            for _ in range(20):  # the box to type in follows the click
                self.rest(0.05)
                if box := next((h for h in self._children(grid) if "Inplace" in win32gui.GetClassName(h)), None):
                    break
            else:
                raise RuntimeError(f"No box to type in opened. Is a script chosen for this {kind.lower()}?")
            if new is not None:
                ask(box, 0xB1, 0, -1)
                self._letters(box, str(new) or "\b")
                self.rest(0.15)
            return control_text(box)

        for _ in range(100):
            if rows() == 1 and not cell(1, 0) and not cell(1, 1):
                break
            cell(1, 0)
            self.press_button(f"bRemove{kind}Parameter")
        else:
            raise RuntimeError("The old parameters couldn't be removed")
        for row, (name, value) in enumerate(values.items(), 1):
            if row > 1:
                self.press_button(f"bAdd{kind}Parameter")
            cell(row, 0, name)
            cell(row, 1, value)
        got = {cell(row, 0): cell(row, 1) for row in range(1, len(values) + 1)}
        if got != {str(n): str(v) for n, v in values.items()}:
            raise RuntimeError(f"The table now holds {got}, not {values}")
        return got

    def pick_color(self, part, number):
        """A square of the chart for skin, hair, tattoo, leather, cloth and metal: 16 in a row, counted from 0 at the top left."""
        if self.form()["class"] != "TColorPicker":
            raise RuntimeError("Open the color chart first, with the button 'Color ...'")
        fields = self.fields()
        layer = next(f for f in fields if f.get("part") == "TexLayerList")
        if not 0 <= number < 176:
            raise ValueError("The chart has the colors 0 to 175")
        self.set_field(layer["id"], part)
        with self.inside() as toolset:
            left, top, right, bottom = max((box for h in [self.form()["hwnd"], *self._children(self.form()["hwnd"])]
                                            for kind, *_, box in toolset.drawn(h) if kind == "TImage"),
                                           key=lambda b: (b[2] - b[0]) * (b[3] - b[1]))
        size = (right - left) / 16
        self.click((round(left + (number % 16 + 0.5) * size), round(top + (number // 16 + 0.5) * size)))

    def choose_cell(self, row, column=None, value=None, table=None, button="left", count=1, number=None):
        """Click a cell, found by the texts in its row and its column's name. With a value: make it hold that. number: which of several rows that fit"""
        hwnd, kind, _ = self.table(table)
        names, rows = self.table_rows(hwnd)
        plain = lambda text: str(text).strip().lower()
        parts = [plain(part) for part in str(row).split("|")]
        hits = [r for r, cells in rows.items() if all(part in map(plain, cells) for part in parts)]
        if number and number <= len(hits):
            hits = [hits[number - 1]]
        if len(hits) != 1:
            near = [" | ".join(c) for c in rows.values() if any(plain(row) in plain(t) for t in c)]
            raise ValueError(f"{len(hits)} rows have a cell {row!r}. Close to it: {'; '.join(near[:15]) or 'nothing'}")
        if column is None:
            at = [plain(t) for t in rows[hits[0]]].index(parts[0])
        elif plain(column) in map(plain, names):
            at = list(map(plain, names)).index(plain(column))
        else:
            raise ValueError(f"No column {column!r}. Columns: {', '.join(names)}")

        def now():
            return self.table_rows(hwnd, hits[0])[1][hits[0]][at]
        if value is None:
            self.click(self.cell_spot(hwnd, hits[0], at), button, count)
            return
        wanted = {"true": "1", "yes": "1", "false": "0", "no": "0"}.get(plain(value), str(value))
        if (had := now()) == wanted:
            return had
        self.click(self.cell_spot(hwnd, hits[0], at))
        self.panic.sleep(0.3)
        if kind == "TListView":
            from background import ask
            if at or not (box := ask(hwnd, 0x1018)):
                raise ValueError(f"Only the column {names[0]!r} can be typed in, and only if the toolset opens a box there")
            text = ctypes.create_unicode_buffer(wanted)
            ask(box, 0xC, 0, ctypes.addressof(text))
            self.end_edit(hwnd)
        elif plain(value) not in ("true", "false", "yes", "no") and now() != wanted:
            self._letters(hwnd, wanted)
            self.panic.sleep(0.15)
            self.hotkey("enter")
        self.panic.sleep(0.2)
        if (got := now()) != wanted:
            raise RuntimeError(f"The cell holds {got!r}, not {wanted!r}. Look at the picture: it may be read-only.")
        return wanted
