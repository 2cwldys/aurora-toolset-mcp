"""What the makers of Moonglow found out about the game and the Aurora toolset, for look_up. Moonglow is another toolset for the same modules, free like this project (GPLv3):
https://github.com/jadzziaa/moonglow-toolset. It lies in submodules/moonglow-toolset if somebody has fetched it, and is only read: nothing of it is copied.

Each of their findings says how it was checked: in the game itself, against the Aurora toolset, or with other tools. An answer passes that on."""
import lookup
import papers
import reference
from papers import plain, read  # noqa: F401  # others know them from here
from shelf import Place

FOLDER, WHERE = "moonglow-toolset", "moonglow"
FILES = ("docs/findings.md", "docs/manual/14-coming-from-aurora.md")
THANKS = "Found out by the makers of Moonglow: https://github.com/jadzziaa/moonglow-toolset (GPLv3)"


def findings():
    """All that they wrote down, or [] if nobody has fetched it"""
    return papers.parts(FOLDER, FILES)


def finds(haks, data):
    """For a look_up everywhere"""
    return [lookup.Find(f"Moonglow, {head}", f'look_up("{head.replace(chr(34), chr(39))}", where="{WHERE}")', text, head) for head, text, _ in findings()]


def answer(question, haks, notes, data):
    """For a look_up only there: the findings that fit best, whole"""
    if not (some := findings()):
        raise papers.missing("Moonglow", FOLDER, "60 MB")
    if not (best := papers.fitting(question, some)):
        return f"The makers of Moonglow wrote nothing down about {question!r}."
    return papers.said(best, THANKS)


reference.PLACES[WHERE] = Place(FOLDER, "docs", ".md", "what the makers of the Moonglow toolset found out about the game and the Aurora toolset, by plain words", answer)
lookup.FINDS.append(lookup.Steady(finds, lambda haks, data: [reference.HOME / FOLDER / file for file in FILES], guest=True))
