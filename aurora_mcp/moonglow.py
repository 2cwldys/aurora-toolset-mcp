"""What the makers of Moonglow found out about the game and the Aurora toolset, for look_up. Moonglow is another toolset for the same modules, free like this project (GPLv3):
https://github.com/jadzziaa/moonglow-toolset. It lies in submodules/moonglow-toolset if somebody has fetched it, and is only read: nothing of it is copied.

Each of their findings says how it was checked: in the game itself, against the Aurora toolset, or with other tools. An answer passes that on."""
import functools
import re
from pathlib import Path

import lookup
import reference
from shelf import Place

FOLDER, WHERE = "moonglow-toolset", "moonglow"
FILES = ("docs/findings.md", "docs/manual/14-coming-from-aurora.md")
THANKS = "Found out by the makers of Moonglow: https://github.com/jadzziaa/moonglow-toolset (GPLv3)"
MOST = 2400  # letters of one finding


def plain(text):
    """Without what only a browser needs: a link is its words, and lines are only broken where something new begins"""
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    return "\n".join(re.sub(r"\s*\n\s*(?![-*|]|\d+\. )", " ", part).strip() for part in re.split(r"\n\s*\n", text) if part.strip())


@functools.lru_cache(8)
def read(path, _):
    """[(what it is about, what was found, how it was checked)] of one file"""
    parts, code = [["", []]], False
    for line in re.sub(r"\A---\n.*?\n---\n", "", Path(path).read_text("utf-8").replace("\r\n", "\n"), flags=re.S).split("\n"):
        code ^= line.startswith("```")
        if not code and (head := re.match(r"#{2,4} +(.+)", line)):
            parts.append([plain(head[1]), []])
        else:
            parts[-1][1].append(line)
    out = []
    for head, lines in parts:
        text = "\n".join(lines)
        checked = re.search(r"(?m)^- \*\*Checked:?\*\*:? *(.+(?:\n +.+)*)", text)
        text = plain(re.sub(r"(?m)^- \*\*(?:Checked|Moonglow):?\*\*:? *.+(?:\n +.+)*\n?", "", text))
        if head and text:
            out.append((head, text, plain(checked[1]) if checked else ""))
    return tuple(out)


def findings():
    """All that they wrote down, or [] if nobody has fetched it"""
    return [one for path in (reference.HOME / FOLDER / file for file in FILES) if path.is_file() for one in read(str(path), path.stat().st_mtime_ns)]


def finds(haks, data):
    """For a look_up everywhere"""
    return [lookup.Find(f"Moonglow, {head}", f'look_up("{head.replace(chr(34), chr(39))}", where="{WHERE}")', text, head) for head, text, _ in findings()]


def answer(question, haks, notes, data):
    """For a look_up only there: the findings that fit best, whole"""
    if not (some := findings()):
        raise ValueError(f"Moonglow isn't here. It is optional: in the project's folder, the user can run 'git submodule update --init --depth 1 submodules/{FOLDER}', about 60 MB.")
    asked = question.strip().replace('"', "'").lower()
    best = [one for one in some if one[0].replace('"', "'").lower() == asked]
    if not best:
        rows = [lookup.Find(one[0], str(n), f"{one[1]} {one[2]}", one[0]) for n, one in enumerate(some)]
        best = [some[int(find.call)] for part, find in lookup.Search(rows).best(question) if part >= lookup.ENOUGH][:3]
    if not best:
        return f"The makers of Moonglow wrote nothing down about {question!r}."
    cut = lambda text: text if len(text) <= MOST else text[:MOST].rsplit(" ", 1)[0] + " ..."
    return "\n\n".join([*(f"## {head}\n{cut(text)}" + (f"\nHow it was checked: {checked}" if checked else "") for head, text, checked in best), THANKS])


reference.PLACES[WHERE] = Place(FOLDER, "docs", ".md", "what the makers of the Moonglow toolset found out about the game and the Aurora toolset, by plain words", answer)
lookup.FINDS.append(lookup.Steady(finds, lambda haks, data: [reference.HOME / FOLDER / file for file in FILES], guest=True))
