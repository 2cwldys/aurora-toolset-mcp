"""What the user wants to say while the agent is working. tell.cmd puts it here; the next answer to the agent carries it.

    python inbox.py some words     leave one message
    python inbox.py                ask for messages until an empty line

Some agents have a box of their own, a folder in this one: present.py. What was said to several of them at once lies in each box as {"text", "id", "first", "later"}: whoever takes it first does it, and the others
hear that, so nothing is made twice.
"""
import json
import sys
import time
from pathlib import Path

FOLDER = Path(__file__).resolve().parent / "agent_data" / "inbox"
TOO_OLD = 3600  # seconds: a message nobody fetched is about work that is long over


def leave(text, folder=None):
    folder = folder or FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    name = str(time.time_ns())
    part = folder / f"{name}.partial"
    part.write_text(text.strip()[:4000], "utf-8")
    part.rename(folder / f"{name}.txt")  # so a half-written one is never read


def written(folder):
    """The messages of a box, oldest first"""
    return sorted((path for path in folder.glob("*.*") if path.suffix in (".txt", ".json")), key=lambda path: path.name)


def waiting(folder=None):
    return bool(written(folder or FOLDER))


def is_first(box, number):
    """Whether nobody else has taken what was said to several. box: who takes it"""
    shared = box.parent / "shared"
    shared.mkdir(parents=True, exist_ok=True)
    for old in shared.iterdir():
        try:
            if time.time() - old.stat().st_mtime > TOO_OLD:
                old.unlink()
        except OSError:
            pass  # another one did
    try:
        with (shared / number).open("x", encoding="utf-8") as file:
            file.write(box.name)
        return True
    except FileExistsError:
        return False


def in_full(path, text):
    if path.suffix != ".json":
        return text
    said = json.loads(text)
    return f"{said['text']}\n{said['first' if is_first(path.parent, Path(said['id']).name) else 'later']}"


def take(folder=None, since=0):
    """All messages, oldest first. Each is given once. since: only those that were left after this moment of the clock, the others stay"""
    said = []
    for path in written(folder or FOLDER):
        if since and path.stem.isdigit() and int(path.stem) < since * 10**9:
            continue
        try:
            text, fresh = path.read_text("utf-8"), time.time() - path.stat().st_mtime < TOO_OLD
            path.unlink()
        except OSError:
            continue  # another session got it
        if text and fresh:
            try:
                said.append(in_full(path, text))
            except (ValueError, KeyError, TypeError, OSError):
                continue  # nobody of us has written that
    return said


def main():
    if words := " ".join(sys.argv[1:]).strip(' "'):
        leave(words)
        print("  Claude gets this after the step it is doing now.")
        return
    print("  Type what Claude should know or change, then Enter. An empty line closes this.\n")
    while words := input("  > ").strip():
        leave(words)
        print("    Passed on: Claude gets it after the step it is doing now.")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        pass
