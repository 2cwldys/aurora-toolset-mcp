"""What the user wants to say while the agent is working. tell.cmd puts it here; the next answer to the agent carries it.

    python inbox.py some words     leave one message
    python inbox.py                ask for messages until an empty line
"""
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


def waiting(folder=None):
    return any((folder or FOLDER).glob("*.txt"))


def take(folder=None, since=0):
    """All messages, oldest first. Each is given once. since: only those that were left after this moment of the clock, the others stay"""
    said = []
    for path in sorted((folder or FOLDER).glob("*.txt")):
        if since and path.stem.isdigit() and int(path.stem) < since * 10**9:
            continue
        try:
            text, fresh = path.read_text("utf-8"), time.time() - path.stat().st_mtime < TOO_OLD
            path.unlink()
        except OSError:
            continue  # another session got it
        if text and fresh:
            said.append(text)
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
