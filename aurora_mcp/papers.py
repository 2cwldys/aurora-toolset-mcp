"""What others wrote down in .md files, for look_up: a part of them for each heading, and the parts that answer a question best. The files lie in submodules/ if somebody has fetched them, and are only read"""
import functools
import re
from pathlib import Path

import lookup
import reference

MOST = 2400  # letters of one part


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


def parts(folder, files):
    """All parts of these files of one submodule, or [] if nobody has fetched it"""
    return [one for path in (reference.HOME / folder / file for file in files) if path.is_file() for one in read(str(path), path.stat().st_mtime_ns)]


def cut(text, most=MOST):
    return text if len(text) <= most else text[:most].rsplit(" ", 1)[0] + " ..."


def fitting(question, some, most=3, least=lookup.ENOUGH):
    """The parts that answer it, or the one that is called so"""
    asked = question.strip().replace('"', "'").lower()
    if called := [one for one in some if one[0].replace('"', "'").lower() == asked]:
        return called
    rows = [lookup.Find(one[0], str(n), f"{one[1]} {one[2]}", one[0]) for n, one in enumerate(some)]
    search = lookup.Search(rows)
    if least < lookup.ENOUGH:  # somebody has said whose papers are meant: a word that stands nowhere in them makes no other part fit less
        question = " ".join(word for word in lookup.telling(question) if lookup.stem(word) in search.known) or question
    return [some[int(find.call)] for part, find in search.best(question) if part >= least][:most]


def missing(what, folder, size):
    return ValueError(f"{what} isn't here. It is optional: in the project's folder, the user can run 'git submodule update --init --depth 1 submodules/{folder}', about {size}.")


def said(best, thanks):
    return "\n\n".join([*(f"## {head}\n{cut(text)}" + (f"\nHow it was checked: {checked}" if checked else "") for head, text, checked in best), thanks])
