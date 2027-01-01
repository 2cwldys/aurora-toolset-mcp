"""Which words of a wish are about a door that make_door makes, and whether that door hangs there: for shelf.Tool.takes, demands.WHOLE and demands.CHECKS. "A door" alone is none: each building has some"""
import re

import demands
import doorwords
import hakbox
from demands import MISSING, THERE, Demand
from module_check import variables_of

DOOR = re.compile(rf"\b{doorwords.DOOR}\b|\b(?:draw ?bridges?|rolling (?:stones?|boulders?)|(?:red|blue|green|black|white|heavy|velvet|silk) (?:[\w-]+ )?curtains? (?=(?:instead of|for|as) (?:an?|the) door))", re.I)
ELSE = r"(?:door ?(?:way|step|man|men|keeper|bell|mat)s?|gate ?(?:house|keeper|way)s?)"
REFERS = re.compile(r"\b(?:before|behind|beside|near|next to|by|at|on|under|over|around|facing|through|from|guards?|guarding|watch(?:es|ing)?|opens?|knocks? (?:at|on))\s+(?:(?:the|an?|his|her|its|their|each|every)\s+)?(?:[\w-]+\s+){0,2}$", re.I)  # "sits by the door" is about somebody
STAND_THERE = r"(?:guards?|guardsm[ae]n|sentr(?:y|ies)|soldiers?|knights?|orcs?|goblins?|ogres?|trolls?|skeletons?|zombies|golems?|beggars?|priests?|monks?|statues?|torches|braziers?|lanterns|banners)\b(?!\s+(?:heads?|faces?|knockers?|handles?))"  # "a palace gate with two guards": they are no part of it
# what goes on about the same door behind it: "an oak door, locked, and the innkeeper has the key"
MORE = re.compile(rf"""\s*(?:,|;|\band\b|\bbut\b|,\s*(?:and|but))?\s*(?:
    (?:is\s+|are\s+)?(?:always\s+|firmly\s+)?(?:un)?(?:locked|barred|bolted|sealed|trapped)\b(?:\s+with\s+(?:an?\s+)?[\w-]+(?:\s+trap)?)?
  | (?:that|which)\s+(?:is|are|leads?|opens?|slides?|sinks?|rises?|falls?|says?|has|looks?|can|nobody|no\s+one|stands?)\b[^,.;!?\n]*?(?=\s*(?:,|\band\b|[.;!?\n]|$))
  | (?:to|of|into|at|between|in)\s+(?:the|an?|its)\s+[\w'-]+(?:\s+(?!(?:is|are|with|and|has|that|which|locked|in|on|at|of|an?|the|leads?|opens?)\b)[\w'-]+){{0,2}}
  | (?:is|are|becomes?|made)\s+(?:made\s+)?(?:of\s+|from\s+)?(?:an?\s+)?[^,.;!?\n]*?(?=\s*(?:,|\band\b|[.;!?\n]|$))
  | (?<![,;]\s)(?<![,;])(?:with|of)\s+(?!{demands.FIRST}\s+(?:[\w-]+\s+){{0,2}}?{STAND_THERE})[^,.;!?\n]*?(?=\s*(?:,|\band\b|[.;!?\n]|$))
  | (?!(?:an?|two|three|some)\s){doorwords.WHO}\s+(?:has|have|holds?|carr(?:y|ies)|keeps?|owns?)\s+(?:(?:the|a|its|their)\s+)?(?:[\w-]+\s+){{0,2}}keys?\b(?:\s+(?:to|for)\s+(?:it|this|that))?
  | (?:its|the)\s+key\s+(?:is|lies|hangs)\s+[^,.;!?\n]*
  | (?:only\s+)?(?:its|the|an?)\s+(?:[\w-]+\s+){{0,2}}key\s+(?:opens|fits)\s+it
  | (?:dc|difficulty)\s*\d+
  | (?:it\s+)?says?\s+['"“‘][^'"”’]*['"”’](?:\s+(?:when|if|while)\b[^,.;!?\n]*)?
  )""", re.I | re.X)
LOOKS = re.compile(r"\s*(?:,\s*)?(?:and|with)\s+(?:an?\s+)?(?:[\w-]+\s+){0,2}(?:knockers?|bands?|studs?|rivets?|runes?|windows?|locks?|rings?|knobs?|handles?|trim|signs?|frames?)\b", re.I)
BEFORE = re.compile(r"[,.;:!?\n]|\b(?:and|with|in|at|by|on|for|where|who|to|has|have|behind|of|the|an?|is|are|make|build|through)\b", re.I)


def spans(wish):
    """[(start, end)] of what this wish says about doors, each door by itself"""
    out, at = [], 0
    while hit := DOOR.search(wish, at):
        at = hit.end()
        if re.match(ELSE, wish[hit.start():], re.I) or re.match(r"['’-]?(?:s\b|\w)", wish[hit.end():]):
            continue
        start = demands.whole(wish, hit.start())
        if start == hit.start() and len((clause := BEFORE.split(wish[:start])[-1]).split()) < 5:  # "with barred doors"
            start -= len(clause.lstrip())
        if REFERS.search(wish[:hit.start()]) and not re.match(r"an?\b", wish[start:], re.I):  # "behind a slab of stone" there is one to be made, and "at the iron door" stands somebody
            continue
        while more := MORE.match(wish, at) or LOOKS.match(wish, at):
            if more.end() == at:
                break
            at = more.end()
        if out and wish[start:].lower().startswith("a") and wish[out[-1][0]:].lower().startswith("the ") and not wish[out[-1][1]:start].strip():  # "make the door to the cellar an iron door"
            start = out.pop()[0]
        out.append((start, at))
    return out


def is_own(words):
    """Whether they say more of a door than that there is one. "A palace gate" says only whose it is: that one is built with its wall, as the gate of a castle or a city"""
    if re.fullmatch(r"\s*(?:(?:an?|the|one)\s+)?palace\s+gates?\s*", words, re.I):
        return False
    try:
        wish = doorwords.read(words)
    except ValueError:
        return False
    return bool(wish.plan or wish.lock.locked is not None or wish.trap or wish.text or wish.firm)


def heard(pieces, where):
    """shelf.Tool.takes: "a round green door with a brass knob" in the words for a new area"""
    bare = [re.sub(r"^\s*(?:(?:with|and|has|have|it has|give it|there (?:is|are))\s+)+", "", piece, flags=re.I).strip() for piece in pieces]
    whole = lambda piece: (some := spans(piece)) and is_own(piece) and sum(b - a for a, b in some) > 0.85 * len(piece)
    if where.get("area") and all(whole(piece) for piece in bare):
        return {"what": "\n".join(bare), "area": where["area"]}


HIDES = re.compile(r"\b(?:the|an?|his|her|their)\s+(?P<room>(?:[\w'’-]+\s+){0,2}?[\w'’-]+)\s+(?:lies|is|stands|waits|is hidden|can be found)\s+behind\s+$", re.I)  # "the treasury lies behind a locked iron door"
HIDDEN = re.compile(r"\s+(?:lies|is|waits)\s+(?:the|an?|his|her|their)\s+(?P<room>(?:[\w'’-]+\s+){0,2}?[\w'’-]+)(?=\s*(?:[,.;:!?\n]|$|\b(?:with|and|where)\b))", re.I)  # "behind a locked iron door lies the treasury"
TRAPS = re.compile(rf"\b(?P<many>{demands.NUMBER.pattern})\s+(?P<kind>(?:[\w-]+\s+){{0,2}})traps\b", re.I)


def with_all(words, wish, start, end):
    """The call for a door, with the room that lies behind it, and with the traps for which it has no room: a door holds one"""
    room = HIDES.search(wish[:start]) or re.search(r"\bbehind\s+$", wish[:start], re.I) and HIDDEN.match(wish, end)
    to = f" to the {room['room'].lower()}" if room and not re.search(r"\bto (?:the|an?)\b", words, re.I) else ""
    traps = TRAPS.search(words)
    more = demands.number(traps["many"], "x") - doorwords.read(words).many if traps else 0  # each door has one
    said = words[:traps.start()] + f"a {traps['kind']}trap" + words[traps.end():] if traps else words
    level = next((hit[1] for hit in [re.search(r"\blevel\s+(\d+)", wish, re.I)] if hit), "3")
    at = f"on the way{to}" if to else "on the way to the last room"
    call = f'make_door(what="{said}{to}", area="AREA")'
    return call + (f', then grade(area="AREA", what="{"a" if more == 1 else more} {traps["kind"]}trap{"s" * (more > 1)} {at}, for level {level}")' if more > 0 else "")


OF_A_ROOM = re.compile(r'make_door\(what="(the door to the [^"]* is a secret [^"]*)"')  # as hiddenways.py says it


def hears(wish, so_far=()):
    """The guard whom one hears of in "and the guard has the key" is none to be made here, and iron bands are no thing that stands in a room"""
    taken = [(one.start, one.end) for one in so_far if one.kind in ("person", "looks", "doing", "talk") or OF_A_ROOM.match(one.how)]  # not every door: in a second round this one itself is among them
    out = []
    for start, end in spans(wish):
        if re.search(r"\bbehind\s+$", wish[:start], re.I) and (lies := next((hit for hit in HIDDEN.finditer(wish, start, len(wish)) if start < hit.start() < end), None)):
            end = lies.start()  # "behind a locked iron door lies the treasury": what lies there is said of the room
        words = wish[start:end]
        if is_own(words) and all(end <= a or start >= b for a, b in taken):
            out.append(Demand(words, "thing", doorwords.read(words).many, start=start, how=with_all(words, wish, start, end)))
    return out


def is_new(door):
    """Whether it has a look that the game doesn't know"""
    table, row = hakbox.read_table("genericdoors", ())[0], int(door.get("GenericType_New") or 0)  # the game's has 3200 rows, nearly all of them free
    return int(door.get("Appearance") or 0) == 0 and (row >= len(table.rows) or not table.rows[row][table.column("ModelName")])


def doors_in(files, areas=None):
    """The fields of all doors in these areas, or in all"""
    return [door for name, data in files.items() if name.endswith(".git") and (areas is None or name[:-4] in areas) for door in demands.opened(data).get("Door List", ())]


def checks(demand, files, areas):
    """A door that looks as they said is one of our own, and one of them alone has to be all that they said"""
    if demand.kind != "thing" or not demand.how.startswith("make_door"):
        return None
    secret = OF_A_ROOM.match(demand.how)  # "behind the bookcase is" says nothing of a door, see hiddenways.py
    wish, doors = doorwords.read(secret[1] if secret else demand.words), doors_in(files, areas)
    if not doors:
        return MISSING, "no door hangs there"
    said = [(wish.plan, is_new, "no door there has a look of its own"),
            (wish.lock.locked, lambda door: int(door.get("Locked") or 0), "none of the doors with that look is locked"), (wish.lock.locked is False, lambda door: not int(door.get("Locked") or 0), "it is locked"),
            (wish.trap, lambda door: int(door.get("TrapFlag") or 0), "it has no trap"), (wish.text, lambda door: str(variables_of(door).get("AU_TEXT") or "") == wish.text, "it says nothing like that")]
    for wanted, fits, why in said:
        if wanted and not (doors := [door for door in doors if fits(door)]):
            return MISSING, why
    if len(doors) < demand.many:
        return MISSING, f"{len(doors)} of {demand.many}"
    return THERE, ""
