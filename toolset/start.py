"""Opens the toolset of our own: toolset.cmd calls this. The toolset itself runs with Node.js (main.mjs). The one that is installed is taken, or the one in tools/node; else it is said once how large it is
and where it comes from, and after a yes it is fetched into that folder alone (tools/extras.py).

What it says when something goes wrong stands in this window, and what Node.js itself has said last in aurora_mcp/agent_data/toolset.log."""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "aurora_mcp" / "agent_data" / "toolset.log"
LEAST = 22  # the first version that has all that toolset/ and previewer/ use
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def new_enough(program):
    try:
        said = subprocess.run([program, "--version"], capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW).stdout
    except (OSError, subprocess.TimeoutExpired):
        return False
    return int((re.match(r"v(\d+)\.", said) or [0, 0])[1]) >= LEAST


def places():
    """Where Node.js may be: installed, or fetched for this project alone"""
    return [*filter(None, [shutil.which("node")]), *map(str, sorted(Path(os.environ.get("AURORA_NODE_HOME") or ROOT / "tools" / "node").rglob("node.exe")))]


def node():
    return next(filter(new_enough, places()), None)


def begun(program, given=()):
    """Starts it without a window of its own -> the address of its page. It goes on when this program ends"""
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "w", encoding="utf-8") as log:
        process = subprocess.Popen([program, str(ROOT / "toolset" / "main.mjs"), *given], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=log, text=True, creationflags=NO_WINDOW)
    try:
        return json.loads(process.stdout.readline())["ready"]
    except ValueError:
        process.wait(10)
        raise RuntimeError(f"The toolset didn't start. Node.js says: {LOG.read_text('utf-8').strip()[-600:] or 'nothing'}") from None


def search_index():
    """The list of pages for the search bar of the window, see aurora_mcp/findindex.py"""
    sys.path.append(str(ROOT / "aurora_mcp"))
    import findindex
    findindex.write(Path(os.environ.get("TOOLSET_DATA") or ROOT / "aurora_mcp" / "agent_data") / "stage" / "find")


def main():
    if not (program := node()):
        old = places()
        print(f"  The toolset runs with Node.js {LEAST} or newer, and {'the one here is older' if old else 'there is none on this computer'}.")
        sys.path.append(str(ROOT / "tools"))
        import extras
        if extras.main(["node"]) or not (program := node()):
            print(f"  Without it this window doesn't open. All the rest works without Node.js. You can also install it yourself: https://nodejs.org (version {LEAST} or newer).")
            return 1
    search_index()
    try:
        address = begun(program)
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as err:
        print(f"  {err}")
        return 1
    print(f"  The toolset opens in a window of its own. If you don't see it, open this address in a browser: {address}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
