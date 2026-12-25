"""How much room the tools take in every talk. A client reads the texts and arguments of all tools again each time, so the engine has a budget for its own and all libraries share a second
one, however many there are. While theirs is too full, the longest texts are sent short: what the tool is for, what it must be given, and where the rest is. Nothing is lost: guide(NAME) has the
whole text, the first wrong call is answered with it, and a local agent gets it along with the tool, because it only has a few of them in front."""
import json
import re

ENGINE, LIBRARIES = 48_000, 8_000  # characters, together what a talk may cost before anything is done
MOST = 170  # so long is the beginning of a short text


def cost(tool):
    """The characters of a tool in every talk"""
    return len(tool.description) + len(json.dumps(tool.parameters, separators=(",", ":")))


def first_of(text):
    """What it is for: its first sentence, or as much of that as fits, up to the end of a thought"""
    text = " ".join(text.split())
    apart = [hit.span() for hit in re.finditer(r'"[^"]*"|\([^()]*\)', text)]  # examples aren't cut in two
    ends = [(hit.start(), hit[0]) for hit in re.finditer(r"[.;:,](?= |$)", text) if not any(a <= hit.start() < b for a, b in apart)]
    whole = next((at for at, sign in ends if sign == "."), len(text))
    if whole > MOST:
        whole = next((at for signs in (";:", ",") for at, sign in reversed(ends) if sign in signs and 30 < at <= MOST), None) or text[:MOST].rfind(" ")
    return text[:whole].rstrip(" .,;:") + "."


def brief(tool):
    """The short text"""
    needs = tool.parameters.get("required") or ()
    return " ".join(filter(None, (first_of(tool.description), f"Needs {', '.join(needs)}." if needs else "", f"guide('{tool.name}') has the rest.")))


def fitted(tools, last=(), room=LIBRARIES):
    """Shortens texts of these tools, the longest first, until all fit into the room -> {name: its text before}. last: names of those whose turn comes after the others"""
    before, spent = {}, sum(map(cost, tools))
    for tool in sorted(tools, key=lambda one: (one.name in last, -len(one.description), one.name)):
        if spent <= room:
            break
        if len(short := brief(tool)) < len(tool.description):
            spent -= len(tool.description) - len(short)
            before[tool.name], tool.description = tool.description, short
    return before
