"""How much room the tools take in every talk. A client reads the texts and arguments of all tools again each time, so the engine has a budget for its own and all libraries share a second
one, however many there are. While theirs is too full, the longest texts are sent short: what the tool is for, what it must be given, and where the rest is. If that isn't enough, they are cut
closer, one step after the other, the longest first. Nothing is lost: guide(NAME) has the whole text, the first wrong call is answered with it, and a local agent gets it along with the tool, because
it only has a few of them in front."""
import json
import re

ENGINE, LIBRARIES = 48_000, 8_000  # characters, together what a talk may cost before anything is done
MOST = 170  # so long is the beginning of a short text
CLOSER = (MOST, 130, 100, 75, 60)  # and so long while there are too many tools even for that
UNSAID = ("hak", "code", "title", "repair", "keep_all", "foundation", "movements_file", "wide", "front", "behind", "folder")  # when even that is too much, these go out of the arguments of a tool that works without them: in which hak it lands, under which code. guide(NAME) tells of them, and they are heeded as before
BARE = 0  # the last step cuts no words any more. A tool only stops saying its own name once more behind them, and what it needs, which its arguments say as well: a third of what is left


def cost(tool):
    """The characters of a tool in every talk"""
    return len(tool.description) + len(json.dumps(tool.parameters, separators=(",", ":")))


def named(guides):
    """The characters that the names of these guides take among the topics of guide(). Those of libraries count as theirs: a new one with a guide shall not fill the engine's room"""
    return sum(len(name) + 3 for name in guides)


def first_of(text, most=MOST):
    """What it is for: its first sentence, or as much of that as fits, up to the end of a thought"""
    text = " ".join(text.split())
    apart = [hit.span() for hit in re.finditer(r'"[^"]*"|\([^()]*\)', text)]  # examples aren't cut in two
    ends = [(hit.start(), hit[0]) for hit in re.finditer(r"[.;:,](?= |$)", text) if not any(a <= hit.start() < b for a, b in apart)]
    whole = next((at for at, sign in ends if sign == "."), len(text))
    if whole > most:
        whole = next((at for signs in (";:", ",") for at, sign in reversed(ends) if sign in signs and 30 < at <= most), None) or text[:most].rfind(" ")
        whole = next((a for a, b in apart if a < whole < b), 0) or whole  # rather without an example than with half of it
    return text[:whole].rstrip(" .,;:") + "."


def brief(tool, most=MOST, text=""):
    """The short text. A single argument isn't named: the tool's own form asks for it. text: the whole one, if the tool has a short one already"""
    needs = tool.parameters.get("required") or ()
    rest = "See guide." if most == BARE else f"Rest: guide('{tool.name}')."
    return " ".join(filter(None, (first_of(text or tool.description, most or CLOSER[-1]), f"Needs {', '.join(needs)}." if len(needs) > 1 and most != BARE else "", rest)))


def bare(form):
    """The arguments of a tool without what each is if nobody says it: that they needn't be said stands there anyway, for only the others are "required". Nor what may stand in an object whose names are free, such as {"art/house.glb":
    "house.glb"}: that it is one says "object". The whole text of the tool tells both"""
    return {**form, "properties": {name: free({key: value for key, value in one.items() if key != "default"}) for name, one in form["properties"].items()}} if "properties" in form else form


def free(one):
    """An argument, and all that lies in it, without what the values of free names are"""
    if isinstance(one, list):
        return [free(each) for each in one]
    if not isinstance(one, dict):
        return one
    one = together(one)
    names = one.get("properties")
    return {key: {name: free(each) for name, each in names.items()} if value is names else free(value) for key, value in one.items() if key != "additionalProperties" or not isinstance(value, dict)}


def together(one):
    """An argument that may be of several kinds, such as text or number, with all of them in one list: the same in a third fewer characters. Only where what else is said about each speaks of its own kind"""
    kinds, more = one.get("anyOf") or (), [key for each in one.get("anyOf") or () for key in each if key != "type"]
    if len(kinds) < 2 or not all(isinstance(each.get("type"), str) for each in kinds) or {*more} - {"items", "properties", "required", "additionalProperties"} or len({*more}) < len(more):
        return one
    return {**{key: value for key, value in one.items() if key != "anyOf"}, **{key: value for each in kinds for key, value in each.items()}, "type": [each["type"] for each in kinds]}


def fitted(tools, last=(), room=LIBRARIES, taken=0):
    """Shortens texts of these tools, the longest first, until all fit into the room, and closer in each round -> {name: its text before}. last: names of those whose turn comes after the others,
    taken: characters of the room that are used already"""
    before, spent = {}, taken + sum(map(cost, tools))
    for most in (*CLOSER, BARE):
        for tool in sorted(tools, key=lambda one: (one.name in last, -len(one.description), one.name)):
            if spent <= room:
                return before
            if len(short := brief(tool, most, before.get(tool.name, ""))) < len(tool.description):
                spent -= len(tool.description) - len(short)
                before.setdefault(tool.name, tool.description)
                tool.description = short
    for tool in sorted(tools, key=lambda one: (one.name in last, -cost(one), one.name)):  # the very last step
        if spent <= room:
            break
        spent -= cost(tool)
        tool.parameters = bare(tool.parameters)
        spent += cost(tool)
    for tool in sorted(tools, key=lambda one: (one.name in last, -cost(one), one.name)):
        if spent <= room:
            break
        spent -= cost(tool)
        tool.parameters, silent[tool.name] = without(tool.parameters)
        spent += cost(tool)
    return before


silent = {}  # {tool: [arguments that it takes and that are not among those it names]}


def without(form):
    """(the arguments without those in UNSAID that needn't be said, their names)"""
    out = [name for name in UNSAID if name in form.get("properties", {}) and name not in (form.get("required") or ())]
    return ({**form, "properties": {name: one for name, one in form["properties"].items() if name not in out}}, out) if out else (form, [])
