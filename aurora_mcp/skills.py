"""Learning: notes about the interface, and click sequences that can be replayed."""
import json
import re
import time
from pathlib import Path

from shelf import Hook


def fill(value, args):
    if isinstance(value, str):
        return re.sub(r"\{\{(\w+)\}\}", lambda m: str(args[m.group(1)]), value)
    if isinstance(value, dict):
        return {k: fill(v, args) for k, v in value.items()}
    if isinstance(value, list):
        return [fill(v, args) for v in value]
    return value


def blank(value, params):
    """Swap example values for {{placeholders}}, longest first."""
    if isinstance(value, str):
        # One pass, so a value can't match inside a placeholder already added.
        by_value = {v: k for k, v in params.items()}
        pattern = "|".join(re.escape(v) for v in sorted(by_value, key=len, reverse=True))
        return re.sub(pattern, lambda m: "{{" + by_value[m.group(0)] + "}}", value) if pattern else value
    if isinstance(value, dict):
        return {k: blank(v, params) for k, v in value.items()}
    return value


KEEPERS = Hook("skills.KEEPERS")  # libraries that keep a note of their own kind: keep(text, data) -> what was done, or None


class Memory:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.notes_file = self.folder / "notes.md"
        self.skills_file = self.folder / "skills.json"
        self.skills = json.loads(self.skills_file.read_text("utf-8")) if self.skills_file.exists() else {}
        self.recorded = []       # every action this session
        self.verified_at = 0     # len(recorded) when a file check last passed

    def record(self, step):
        self.recorded.append(step)
        return len(self.recorded)

    def mark_verified(self):
        self.verified_at = len(self.recorded)

    def notes(self):
        return self.notes_file.read_text("utf-8") if self.notes_file.exists() else ""

    def add_note(self, text):
        with self.notes_file.open("a", encoding="utf-8") as handle:
            handle.write("- " + " ".join(text.split()) + "\n")
        return "Noted."

    def save_skill(self, name, description, first, last, params):
        if not re.fullmatch(r"[a-z][a-z0-9_]{2,40}", name):
            raise ValueError("Use a short snake_case name")
        if not 1 <= first <= last <= len(self.recorded):
            raise ValueError(f"Action numbers must be between 1 and {len(self.recorded)}")
        if any(not str(v) for v in params.values()):
            raise ValueError("Example values can't be empty")
        params = {k: str(v) for k, v in params.items()}
        steps = [dict(s, input=blank(s["input"], params)) for s in self.recorded[first - 1:last]]
        text = json.dumps([s["input"] for s in steps])
        unused = [k for k in params if "{{" + k + "}}" not in text]
        if unused:
            raise ValueError(f"These example values were never typed in those actions: {unused}")
        verified = self.verified_at >= last
        self.skills[name] = {"description": description, "params": sorted(params), "steps": steps,
                             "verified": verified, "runs": 0, "failures": 0}
        self._write()
        return f"Saved {name} with {len(steps)} steps ({'checked against the module file' if verified else 'NOT yet verified'})."

    def _write(self):
        temp = self.skills_file.with_suffix(".tmp")
        temp.write_text(json.dumps(self.skills, indent=1), "utf-8")
        temp.replace(self.skills_file)

    def catalog(self):
        return "\n".join(
            f"- {n}({', '.join(s['params'])}): {s['description']} "
            f"[{'verified' if s['verified'] else 'unverified'}, {s['runs']} runs, {s['failures']} failed]"
            for n, s in self.skills.items()) or "(none yet)"

    def run_skill(self, name, args, perform, desktop, pause=0.4):
        """Replay a skill. Stops at the first surprise instead of clicking blindly."""
        if name not in self.skills:
            raise ValueError(f"No skill called {name}")
        skill = self.skills[name]
        if set(args) != set(skill["params"]):
            raise ValueError(f"{name} needs exactly these arguments: {skill['params']}")
        skill["runs"] += 1
        try:
            for number, step in enumerate(skill["steps"], 1):
                try:
                    data = fill(step["input"], args)
                    if step.get("points"):
                        points = [locate(p, desktop) for p in step["points"]]
                    else:
                        points = []
                    if step.get("front"):
                        wait_for_front(step["front"], desktop)
                    perform(step["name"], data, points)
                except Exception as err:
                    if type(err).__name__ in ("FailSafeException", "PanicStop", "Halted"):
                        raise
                    skill["failures"] += 1
                    raise RuntimeError(f"{name} stopped at step {number} of {len(skill['steps'])}: {err}") from err
                desktop.panic.sleep(pause)
        finally:
            self._write()
        return f"Replayed all {len(skill['steps'])} steps. Look at the screen to confirm the result."


def wait_for_front(wanted, desktop, timeout=5):
    """Don't type until the window that was typed into before is in front again."""
    deadline = time.time() + timeout
    while desktop.front() != wanted:
        if time.time() >= deadline:
            raise RuntimeError(f"expected to type into a {wanted} window, but {desktop.front()} is in front")
        time.sleep(0.2)


def anchor(point, window):
    left, top, right, bottom = window["rect"]
    return {"class": window["class"], "title": window["title"], "size": [right - left, bottom - top],
            "offset": [point[0] - left, point[1] - top]}


def locate(saved, desktop, timeout=5):
    """Find where a recorded click belongs now, relative to the same window."""
    deadline = time.time() + timeout
    while True:
        same = [w for w in desktop.windows() if w["class"] == saved["class"]]
        exact = [w for w in same if w["title"] == saved["title"]]
        for win in exact or same:
            left, top, right, bottom = win["rect"]
            if abs(right - left - saved["size"][0]) <= 4 and abs(bottom - top - saved["size"][1]) <= 4:
                return left + saved["offset"][0], top + saved["offset"][1]
        if time.time() >= deadline:
            if same:
                raise RuntimeError(f"the {saved['class']} window is a different size from when this was learned")
            raise RuntimeError(f"the {saved['class']} window ({saved['title']!r}) never appeared")
        time.sleep(0.2)
