"""What is going on in a place, said in one word: "a wedding in a cathedral", "a tavern with a feast". Nobody needs to name the bride: whoever belongs to it comes along, and only those who are not told of in the wish"""
import json
import re

import demands
import proof
import trimmings
from demands import MISSING, THERE, Demand

KINDS = {"wedding": r"weddings?|marriages?|wedding\s+ceremon(?:y|ies)", "funeral": r"funerals?|burials?|wakes?", "coronation": r"coronations?", "trial": r"trials?", "ball": r"(?:masked\s+)?balls?|dances?|masquerades?", "feast": r"feasts?|banquets?", "mass": r"mass|sermons?|church\s+services?"}
SAID = (rf"(?P<all>(?:an?|the)\s+(?:(?!(?:and|with|on|in|at|who|that|which|of|for)\b)[\w'’-]+\s+){{0,2}}?(?:{'|'.join(f'(?P<{name}>{said})' for name, said in KINDS.items())}))"
        r"(?=\s+(?:in|at|on|inside|takes?\s+place|is\s+(?:being\s+)?held|is\s+going\s+on)\b|\s*[,.!\n]|\s*$)")  # and no wedding dress, no trial of strength
HELD = re.compile(rf"(?:^|(?<=[.!?;:\n]))\s*(?:(?:there\s+is|make|build|create|i\s+(?:want|need))\s+)?{SAID}", re.I)
WITH = re.compile(rf"\b(?:with|during|hosts?|holds?)\s+{SAID}", re.I)  # "a tavern with a feast"
ONLY = re.compile(rf"(?:(?:an?|the)\s+)?(?:[\w'’-]+\s+){{0,2}}?(?:{'|'.join(f'(?P<{name}>{said})' for name, said in KINDS.items())})", re.I)
BUILT = re.compile(r"\b(?:build|mak|roll)(?:e?s|ing|e)?\s+(?P<what>(?:an?|the|another)\s+(?:big\s+|small\s+|huge\s+|little\s+)*(?:snow ?m[ae]n|snow ?wom[ae]n|raft|sand ?castle|scarecrow|barricade))\b"
                   r"|\b(?:stud(?:y|ies|ying)|examin(?:es?|ing)|inspect(?:s|ing)?|admir(?:es?|ing))\s+(?P<seen>(?:an?|another)\s+(?:(?:old|ancient|strange|huge|large|golden|broken|marble|stone)\s+)*(?:statue|altar|mural|painting|portrait|tapestry|sarcophagus|skeleton|machine|globe|telescope))\b"
                   r"|\b(?:guard|watch)(?:e?s|ing)?\s+(?P<shut>an?\s+(?:(?:iron|big|large|wooden)\s+)*cage)\b"
                   r"|\b(?:tend|water|weed|plant|dig)(?:s|ing)?\s+(?P<grown>(?:(?:an?|the|some|his|her|their|two|three|four|five|six)\s+)?(?:raised\s+)?(?:herb|vegetable|garden|cabbage|flower|rose)\s+(?:beds?|patch(?:es)?))\b", re.I)  # children build a snowman: he stands there, too
CHURCH = re.compile(r"\b(?:cathedrals?|temples?|church(?:es)?|chapels?|shrines?|abbeys?|monaster(?:y|ies))\b", re.I)
OUTSIDE = re.compile(r"\b(?:on|at|in)\s+(?:the|an?)\s+(?:[\w-]+\s+){0,2}?(?:green|square|common|meadow|market ?place|field|graveyard|cemetery|churchyard|beach|orchard|garden|forest|woods)\b", re.I)
OPEN = (("in the middle of the room", "in the middle"), ("the benches", "benches"), ('furnish(area="AREA", what="vases with flowers")', 'make_thing(what="an arch of flowers", area="AREA")'), ("a bride and a groom stand in the middle", "a bride and a groom stand in front of the arch"))  # under the open sky
HALL = re.compile(r"\b(?:castles?|palaces?|\w*halls?|keeps?|fortress(?:es)?)\b", re.I)  # a castle has long tables of its own, and of a tavern's no one seats eight
# who belongs to it: what the wish calls them if it tells of them itself, and the sentence for make_person, in a church and elsewhere
CAST = {
    "wedding": (("bride|groom|couple", "a bride and a groom stand before the altar", "a bride and a groom stand in the middle of the room"),
                ("priest|bishop|cleric|monk|marries", "a priest stands at the altar and gives a sermon", "a priest stands before the bride and gives a sermon"),
                ("guests?|family|families|friends|crowd", "eight wedding guests sit in the pews", "six wedding guests stand around the bride and watch")),
    "funeral": (("priest|bishop|cleric|monk", "a priest stands at the altar and prays", "a priest stands before the coffin and prays"),
                ("mourners?|guests?|family|families|friends|crowd", "six mourners in black sit in the pews", "six mourners in black stand around the coffin"),
                ("widow(?:er)?", "a widow in black kneels before the coffin and weeps", "a widow in black kneels before the coffin and weeps")),
    "coronation": (("king|queen|prince(?:ss)?|emperor|empress", "a king kneels before the altar", "a king sits on the throne"), ("priest|bishop|cleric", "a bishop stands at the altar and prays", "a bishop stands beside the king and prays"),
                   ("guards?|knights?", "two guards stand beside the king", "two guards stand beside the throne"), ("nobles?|guests?|crowd|lords?", "eight nobles sit in the pews", "eight nobles stand before the throne and watch")),
    "trial": (("judge|magistrate", *["a judge sits at the desk"] * 2), ("prisoner|accused|thief|murderer|witch|culprit", *["a prisoner stands before the judge"] * 2), ("guards?", *["two guards stand beside the prisoner"] * 2),
              ("onlookers?|crowd|audience|jur(?:y|ors?)", *["six onlookers sit on the benches"] * 2)),
    "ball": (("couples?|dancers?|nobles?|guests?|dance", *["three noble couples dance"] * 2), ("musicians?|bards?|band|orchestra|minstrels?", *["a band of three musicians plays"] * 2), ("servants?|waiters?", *["a servant serves wine"] * 2)),
    "feast": (("lord|king|queen|host|lady|chieftain|baron|duke", "a lord sits at the table and eats", "a lord sits at the long table and eats"), ("guests?|nobles?|knights?|warriors?|villagers?|feasters?", "eight guests sit at the table and eat", "eight guests sit at the long table and eat"),
              ("servants?|maids?|waiters?|barmaids?", *["two servants bring wine"] * 2), ("bards?|musicians?|minstrels?|band", *["a bard plays the lute"] * 2)),
    "mass": (("priest|bishop|cleric|preacher|monk", "a priest stands at the altar and gives a sermon", "a priest stands in the middle of the room and gives a sermon"),
             ("congregation|villagers?|believers?|people|guests?|faithful|crowd", "eight villagers sit in the pews", "eight villagers stand before the priest and listen"))}
# and what stands there for it
BRINGS = {"wedding": ("flowers?|roses|garlands?", "vases with flowers"), "funeral": ("coffins?|caskets?|bier|urns?", "an oak coffin in front of the altar", "an oak coffin in the middle of the room"), "feast": ("food|dish(?:es)?|roasts?|meat|ham|chicken|long table|table, (?:large|long)", "food on the tables", "a long table with ten chairs")}


def brings(kind, wish):
    """The call for what stands there for it. Of furniture the game has enough, but no plain coffin"""
    what = suits(BRINGS[kind], wish, kind)
    return f'make_thing(what="{what}", area="AREA")' if kind == "funeral" else f'furnish(area="AREA", what="{what}")'


def told(row, wish):
    return bool(re.search(rf"\b(?:{row[0]})\b", wish, re.I))


def suits(row, wish, kind):
    """The sentence for a church, or of a feast for a hall, and the one for elsewhere"""
    return row[1] if len(row) < 3 or (HALL if kind == "feast" else CHURCH).search(wish) else row[2]


def number(words):
    """How many of it: "herb beds" are two at least"""
    return max(1 + bool(re.search(r"(?:beds|patches)$", words, re.I)), demands.number(words, words.split()[-1].lower()))


def many(words):
    """ "the herb beds" -> "2 herb beds", as a tool takes it"""
    return re.sub(r"^(?:(?:the|some|his|her|their)\s+)?", f"{number(words)} ", words, flags=re.I) if number(words) > 1 and not re.match(rf"(?:{demands.NUMBER.pattern})\s", words, re.I) else words


def hears(wish, so_far=()):
    """A thing for what stands there for it, and those who belong to it, all in one call"""
    out = [Demand(hit[name], "thing", number(hit[name]), start=hit.start(name), how=f'furnish(area="AREA", what="{hit[name]}")' if name in ("seen", "shut") else f'make_thing(what="{many(hit[name])}", area="AREA")') for hit in BUILT.finditer(wish) for name in (hit.lastgroup,) if any(one.kind == "person" and one.start < hit.start() for one in so_far)]
    for hit in [*HELD.finditer(wish), *WITH.finditer(wish)]:
        begin = max((stop.end() for stop in re.finditer(r"[.;!?\n]", wish[:hit.start("all")])), default=0)
        if any(begin <= one.start < hit.start("all") for one in so_far if one.kind in ("person", "talk", "quest")):
            continue  # a lady who comes home with a feast in her basket holds none
        kind = next(name for name in KINDS if hit[name])
        rest = wish[:hit.start(kind)] + " " * len(hit[kind]) + wish[hit.end(kind):]
        if kind in BRINGS and not told(BRINGS[kind], rest):
            out.append(Demand(hit[kind], "thing", start=hit.start(kind), how=brings(kind, rest)))
        lines = [suits(row, rest, kind) for row in CAST[kind] if not told(row, rest)]
        if lines and OUTSIDE.match(wish[hit.end("all"):].lstrip()):  # the land has the name of the feast, so all of it comes in one call
            first = f"{out.pop().how}, then " if out and out[-1].start == hit.start(kind) else ""
            how = f'{first}make_person(area="AREA", who={json.dumps(chr(10).join(lines))})'
            for inside, open_ in OPEN:
                how = how.replace(inside, open_)
            if grave := re.match(r"\W*(?:on|at|in)\s+(?:the|an?)\s+(?:[\w-]+\s+){0,2}?(graveyard|cemetery|churchyard)\b", wish[hit.end("all"):], re.I):  # and not somewhere in the meadow behind the trees
                how = "\n".join((how.replace('coffin in the middle", area="AREA"', 'coffin", area="AREA", next_to="the graveyard"'), how))
            out.append(Demand(hit["all"], "mood", start=hit.start("all"), how=how))
            continue
        out.append(Demand(hit["all"], "mood", start=hit.start("all"), how=f'make_person(area="AREA", who={json.dumps(chr(10).join(lines))})' if lines else brings(kind, rest) if kind in BRINGS else 'furnish(area="AREA", what="candles")'))
    return out


def checks(demand, files, areas):
    """Whether what belongs to it stands there, or somebody of those who do"""
    if demand.kind not in ("mood", "thing") or not (hit := ONLY.fullmatch(demand.words)):
        return None
    kind = next(name for name in KINDS if hit[name])
    if demand.kind == "thing":
        if kind not in BRINGS:
            return None
        names = " ".join(trimmings.label(one) for area in areas if f"{area}.git" in files for one in demands.opened(files[f"{area}.git"]).get("Placeable List", ()))
        there = told(BRINGS[kind], names) or kind == "funeral" and bool(demands.meant("the coffin", files, areas))  # it may be called Sarcophagus. Of a long table that says too little: any round one is a table
        return (THERE, "") if there else (MISSING, f"there is none of what belongs to it: {BRINGS[kind][1]}")
    lacks = [suits(row, "", kind) for row in CAST[kind] if suits(row, "", kind) in demand.how or row[1] in demand.how if not any(told(row, one[0]) for one in proof.folk(files, areas))]
    return (MISSING, f"these belong to it and are not there: {'; '.join(lacks)}") if lacks else (THERE, "")
