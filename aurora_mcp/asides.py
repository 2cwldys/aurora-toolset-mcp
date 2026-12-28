"""What is only an aside in the answer of a tool: the numbers of the tiles, how to change it later, what else one could say. Asked for one thing, that is what somebody wants to know. With ten things
in one do_steps it is the same ten times over, and a small model has no room for it. asides.txt in the folder of the engine or of a library names those lines, so a new library brings its own along.
What nobody named stays, so nothing new is ever lost. Python 3 standard library only."""
import functools
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MATTERS = re.compile(r"\b(?:LOOK|NOT|WARNING|STOPPED|MOVED|MISSING|FAULT|LEFT OUT)\b")  # a line that says so is never touched
LEAST = 3  # so many tools at once, and the answers are short


@functools.cache
def known(home=HERE):
    """{tool: [what is left out of its answer]}"""
    out = {}
    for path in sorted((*home.glob("asides.txt"), *home.glob("libraries/*/asides.txt"))):
        tool = ""
        for line in path.read_text("utf-8").splitlines():
            if line.startswith("# "):
                tool = line[2:].strip()
            elif line.strip():
                out.setdefault(tool, []).append(re.compile(line.strip()))
    return out


def short(tool, text, home=HERE):
    """-> (the answer without its asides, whether there were some)"""
    those, out = (*known(home).get("every tool", ()), *known(home).get(tool, ())), []
    for line in text.split("\n"):
        left = line
        if not MATTERS.search(line):
            for one in those:
                left = one.sub("", left)
        if left == line or left.strip():
            out.append(left if left == line else re.sub(r" {2,}", " ", left).strip())
    said = "\n".join(out)
    return (said, True) if said != text and said.strip() else (text, False)
