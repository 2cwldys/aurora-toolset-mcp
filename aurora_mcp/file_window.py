"""Windows' own Open and Save windows. Always says which folder is meant. Part of the background mode."""
import ctypes
import re
from pathlib import Path

import win32gui

import allowed

LONGEST = 16  # letters in the name of a game resource; the toolset refuses more


def problem(name, saves, module=False):
    """Why the toolset would refuse this file name, or None."""
    stem = Path(name).stem
    if re.search(r'[<>:"/\\|?*]', name) or not stem:
        return "Give only the file's name, and the place as folder."
    if saves and not module and len(stem) > LONGEST:
        return f"{stem!r} has {len(stem)} letters. The toolset allows {LONGEST} at most, for example {stem[:LONGEST].rstrip('_- ')!r}."
    return None


class FileWindow:
    awaited = None  # (path, its old time) of a file that the toolset has yet to write

    def written(self):
        """Full path and size of the awaited file once it is really there, or ''."""
        if not self.awaited:
            return ""
        path, before = self.awaited
        if not path.exists() or path.stat().st_mtime_ns == before or not path.stat().st_size:
            return ""
        self.awaited = None
        return f"Saved to {path} ({path.stat().st_size:,} bytes). Tell the person this full path."

    def file_window(self):
        """{"hwnd", "box", "saves", "folder", "name", "kinds"} of an Open or Save window in front, or None."""
        from toolset_window import control_text
        form = self.form()
        if form["class"] != "#32770":
            return None
        inside = [(h, win32gui.GetClassName(h), win32gui.GetDlgCtrlID(h)) for h in self._children(form["hwnd"])]
        box = next((h for h, kind, number in inside if kind == "Edit" and number in (1001, 1148)), None)
        place = next((control_text(h) for h, kind, number in inside if kind == "ToolbarWindow32" and number == 1001), "")
        if not box or ": " not in place:
            return None
        texts = [control_text(h) for h, kind, _ in inside if kind == "ComboBox"]
        return {"hwnd": form["hwnd"], "box": box, "saves": any(kind == "Button" and "Save" in control_text(h).replace("&", "")
                                                               for h, kind, _ in inside),
                "folder": place.split(": ", 1)[1], "name": control_text(box), "kinds": next((t for t in texts if "*." in t), "")}

    def about_file_window(self):
        """What the agent should know when such a window is open, or ''."""
        found = self.file_window()
        if not found:
            return self.written()
        return (f"A FILE WINDOW IS OPEN: {'saves to' if found['saves'] else 'opens from'} the folder {found['folder']} "
                f"{found['kinds']}, name {found['name']!r}.\nUse choose_file. If the person named a place or a file name, use exactly "
                "that. If not, keep this folder, and tell them the full path afterwards.")

    def choose_file(self, name, folder=None, replace=False):
        """Finish an Open or Save window. -> full path"""
        from background import ask
        found = self.file_window()
        if not found:
            raise RuntimeError("No Open or Save window is in front")
        if why := problem(name, found["saves"], ".mod" in found["kinds"]):
            raise ValueError(why)
        kind = re.search(r"\*(\.\w+)", found["kinds"])
        if not Path(name).suffix and kind:
            name += kind[1]
        place = allowed.opened(folder or found["folder"], write=found["saves"])
        if not place.is_absolute():
            raise ValueError(f"Give the whole path of the folder, for example {found['folder']}")
        if not place.is_dir():
            raise ValueError(f"The folder {place} doesn't exist. Ask the person whether to make it, or use {found['folder']}.")
        path = place / name
        there = path.exists()
        if found["saves"] and there and not replace:
            raise ValueError(f"{path} exists already. Use another name, or replace=true if the person wants it replaced.")
        if not found["saves"] and not there:
            near = sorted(p.name for p in place.glob("*" + path.suffix))
            raise ValueError(f"{path} doesn't exist. There: {', '.join(near[:30]) or 'no such files'}")
        before = path.stat().st_mtime_ns if there else None
        text = ctypes.create_unicode_buffer(str(path))
        ask(found["box"], 0xC, 0, ctypes.addressof(text))
        self.awaited = (path, before) if found["saves"] else None
        self._press(found["hwnd"], "Save" if found["saves"] else "Open")
        for turn in range(40):
            self.panic.sleep(0.25)
            front = self.form()
            if front["hwnd"] == found["hwnd"]:
                continue
            if win32gui.IsWindow(found["hwnd"]) and win32gui.IsWindowVisible(found["hwnd"]):  # a question on top of it
                if replace and there and re.search("confirm", front["title"], re.I):
                    self.hotkey("alt", "y")
                    replace = False  # once is enough
                    continue
                return f"Not finished: {front['title']!r} is asking something. Meant file: {path}"
            if not found["saves"]:
                return f"Opened {path}"
            if done := self.written():
                return done
            if front["class"] != "TfrmFrame" and turn > 5:
                return f"Will save to {path}, but nothing is written yet: finish the window {front['title']!r} that is open now"
        self.awaited = None
        raise RuntimeError(f"No new file appeared at {path}. Look at the picture.")
