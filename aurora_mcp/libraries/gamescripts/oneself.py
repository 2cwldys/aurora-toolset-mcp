"""Inside AssignCommand(oOther, ...) OBJECT_SELF is oOther by the time the command runs, and not whoever runs the script. Builders and small models forget that again and again, and the compiler says nothing. A hint on every
OBJECT_SELF there would be wrong too often: a guard who is told to cast at OBJECT_SELF is meant to heal themselves. So only those are told that make no sense for anybody: nobody walks to themselves, attacks themselves
or gives themselves what they hold, and a module stands nowhere."""
import re

from nssreader import NOTES, SELF, TOKEN, Reader

DIRECTIVE = re.compile(r"^[ \t]*#[^\n]*", re.M)
LONG = 110  # letters of a command that are repeated
# What nobody does with themselves: {function: (at which place whoever is meant stands, what it would be)}
WITH_ONESELF = {
    **dict.fromkeys(("ActionMoveToObject", "ActionForceMoveToObject"), (0, "walk to themselves")), "ActionMoveAwayFromObject": (0, "run away from themselves"), "ActionForceFollowObject": (0, "follow themselves"),
    **dict.fromkeys(("JumpToObject", "ActionJumpToObject"), (0, "jump to where they are")), "ActionAttack": (0, "attack themselves"), "ActionGiveItem": (1, "give it to themselves"),
    "ActionTakeItem": (1, "take it from themselves"), "TakeGoldFromCreature": (1, "take the gold from themselves"), "ActionStartConversation": (0, "talk to themselves"), "ActionSit": (0, "sit on themselves"),
    "ActionPickUpItem": (0, "pick themselves up")}
# The same with the place where they stand, or the way they look
WITH_THEIR_PLACE = {
    **dict.fromkeys(("ActionMoveToLocation", "ActionForceMoveToLocation"), "walk to where they are"), "ActionMoveAwayFromLocation": "run away from where they are",
    **dict.fromkeys(("JumpToLocation", "ActionJumpToLocation"), "jump to where they are"), "SetFacingPoint": "turn to where they are", "SetFacing": "look where they look already"}
PLACES = ("GetLocation", "GetPosition", "GetFacing", "GetPositionFromLocation", "GetFacingFromLocation")
MEANT = {"TakeGoldFromCreature": 2, "ActionStartConversation": 1}  # with something at this place it is meant: gold that is gone for good, and a talk with oneself that has a name, as items have it
# What a module can't be asked: {function: at which place the object stands. It may be left out, and is OBJECT_SELF then}
NOT_A_MODULE = {**dict.fromkeys(("GetResRef", "GetLocation", "GetPosition", "GetFacing", "GetArea", "DestroyObject", "GetMaster"), 0), "GetNearestObject": 1, "GetNearestObjectByTag": 1, "GetNearestCreature": 2}


def blank(hit):
    """A remark is no code, and the lines behind it keep their numbers"""
    return hit[0] if hit[0][0] == '"' else re.sub(r"[^\n]", " ", hit[0])


def calls_in(one):
    """Every call in an expression. What another AssignCommand inside it is given has somebody else for OBJECT_SELF, and is looked at by itself"""
    if one[0] == "call":
        yield one
        inside = one[2][:1] if one[1] == "AssignCommand" else one[2]
    else:
        inside = [part for part in one[1:] if isinstance(part, tuple)]
    for part in inside:
        yield from calls_in(part)


def own_place(one):
    return one[0] == "call" and one[1] in PLACES and len(one[2]) == 1 and (one[2][0] == SELF or own_place(one[2][0]))


def nonsense(call):
    """What it would be if whoever gets the command does it with themselves, or nothing"""
    name, given = call[1], call[2]
    if name in WITH_THEIR_PLACE:
        return WITH_THEIR_PLACE[name] if given and own_place(given[0]) else ""
    at, words = WITH_ONESELF.get(name, (99, ""))
    if at >= len(given) or given[at] != SELF:
        return ""
    more = given[MEANT[name]] if name in MEANT and len(given) > MEANT[name] else ("number", 0)
    return words if more in (("number", 0), ("text", "")) else ""


def asks_module(call):
    at = NOT_A_MODULE.get(call[1])
    return at is not None and (len(call[2]) <= at and at > 0 or len(call[2]) > at and call[2][at] == SELF)


def found(code):
    """[(line, the command as it stands there, who gets it, what it comes to)]"""
    text = DIRECTIVE.sub(blank_line, NOTES.sub(blank, code))
    hits = list(TOKEN.finditer(text))
    tokens, out = [hit[0] for hit in hits], []
    modules = {tokens[n - 2] for n in range(2, len(tokens) - 3) if tokens[n - 1:n + 3] == ["=", "GetModule", "(", ")"]}
    for n, token in enumerate(tokens[:-1]):
        if token != "AssignCommand" or tokens[n + 1] != "(":
            continue
        reader = Reader(tokens[n:n + 400])
        try:
            call = reader.one()
        except (ValueError, IndexError, RecursionError):  # what isn't understood is no reason to say something
            continue
        if len(call[2]) != 2 or call[2][0] == SELF:
            continue
        who = call[2][0]
        module = who == ("call", "GetModule", ()) or who[0] == "word" and who[1] in modules
        said = next(filter(None, map(nonsense, calls_in(call[2][1]))), "")
        said = f"they would {said}" if said else "the module is asked for what only somebody in an area has" if module and any(map(asks_module, calls_in(call[2][1]))) else ""
        if said:
            ends = hits[n + reader.n - 1].end()
            comma = next(k for k in range(n + 2, n + reader.n) if tokens[k] == "," and tokens[n + 2:k].count("(") == tokens[n + 2:k].count(")"))
            out.append((text.count("\n", 0, hits[n].start()) + 1, " ".join(text[hits[n].start():ends].split()), " ".join(text[hits[n + 2].start():hits[comma].start()].split()), said))
    return out


def blank_line(hit):
    return " " * len(hit[0])


def told(code, before=""):
    """For compiler.READS. before: what stood there already, for that isn't theirs who write now"""
    old = {what for _, what, *_ in found(before)} if before.strip() else ()
    new = [one for one in found(code) if one[1] not in old]
    if not new:
        return []
    line, what, who, comes_to = new[0]
    also = f" The same in line{'s' * (len(new) > 2)} {', '.join(str(one[0]) for one in new[1:9])}." if new[1:] else ""
    return [f"Line {line}: {what if len(what) <= LONG else what[:LONG] + '...'}: inside AssignCommand OBJECT_SELF is {who} by the time it runs, so {comes_to}. If whoever runs this script is meant: "
            f"object oMe = OBJECT_SELF; in a line before it, and oMe in it.{also}"]
