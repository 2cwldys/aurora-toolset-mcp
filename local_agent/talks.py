"""What the local agent keeps on this computer: its talks, without pictures. Old ones remove themselves."""
import json
import time
import uuid
from pathlib import Path

MOST, DAYS, BYTES = 10, 30, 20_000_000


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

    def last(self):
        """(how it began, how long ago in words, messages) of the newest talk, or None."""
        for path in self.files():
            try:
                messages = json.loads(path.read_text("utf-8"))
                began = next(m["content"] for m in messages if m["role"] == "user")
            except (OSError, ValueError, KeyError, StopIteration, TypeError):
                continue
            hours = (time.time() - path.stat().st_mtime) / 3600
            ago = "just now" if hours < 1 else f"{hours:.0f} hours ago" if hours < 48 else f"{hours / 24:.0f} days ago"
            self.path = path  # it goes on in the same file
            return began, ago, messages
        return None

    def forget(self):
        gone = self.files()
        for path in gone:
            path.unlink(missing_ok=True)
        self.new()
        return len(gone)
