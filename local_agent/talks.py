"""What the local agent keeps on this computer: its talks, without pictures. Old ones remove themselves."""
import json
import time
import uuid
from pathlib import Path

MOST, DAYS, BYTES = 10, 30, 20_000_000


def ago(when, now=None):
    """How long ago that was, in words. when: seconds, as time.time() tells them"""
    hours = ((now or time.time()) - when) / 3600
    return "just now" if hours < 1 else "an hour ago" if hours < 1.5 else f"{hours:.0f} hours ago" if hours < 48 else f"{hours / 24:.0f} days ago"


class Talks:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.tidy()
        self.new()

    def new(self):
        self.path = self.folder / f"{time.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}.json"

    def files(self):
        """Newest first."""
        return sorted(self.folder.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)

    def tidy(self, now=None):
        """Only files this program makes are ever removed."""
        for old in self.folder.glob("*.partial"):
            old.unlink(missing_ok=True)
        used = 0
        for number, path in enumerate(self.files()):
            about = path.stat()
            used += about.st_size
            if number >= MOST or used > BYTES or (now or time.time()) - about.st_mtime > DAYS * 86400:
                path.unlink(missing_ok=True)

    def save(self, messages):
        """messages without the rules at the top."""
        kept = [{k: v for k, v in m.items() if k != "images"} for m in messages if not m.get("images")]
        if not kept:
            return
        self.folder.mkdir(parents=True, exist_ok=True)
        part = self.path.with_suffix(".partial")
        part.write_text(json.dumps(kept, ensure_ascii=False), "utf-8")
        part.replace(self.path)

    def all(self):
        """[(its name, how it began, how long ago in words, messages)], newest first, without those that can't be read"""
        found = []
        for path in self.files():
            try:
                messages = json.loads(path.read_text("utf-8"))
                began, when = next(m["content"] for m in messages if m["role"] == "user"), path.stat().st_mtime
            except (OSError, ValueError, KeyError, StopIteration, TypeError):
                continue
            found.append((path.stem, began, ago(when), messages))
        return found

    def last(self, name=""):
        """(how it began, how long ago in words, messages) of the newest talk, or of the one with this name. None if there is none. It goes on in the same file"""
        for one, *about in self.all():
            if name in ("", one):
                self.path = self.folder / f"{one}.json"
                return tuple(about)
        return None

    def forget(self):
        gone = self.files()
        for path in gone:
            path.unlink(missing_ok=True)
        self.new()
        return len(gone)
