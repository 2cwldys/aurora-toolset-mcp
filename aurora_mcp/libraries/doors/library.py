"""Doors from a sentence: what this library brings along. doorwords.py reads the sentence, doorways.py finds the door that is meant and changes it in its area, making.py puts both together, leaves.py
builds what a door looks like, and doorheard.py hears of doors in a wish. The engine's doorbox.py makes a door of it that the game opens"""
import demands
import doorheard
import hiddenways
import making
from shelf import MAKERS, Library, Maker

OF = r"(?:round|double|heavy|oak|oaken|wooden|iron|steel|stone|marble|glass|secret|hidden|trapped|locked|barred|arched|sliding|rolling|cell|vault|own|new|red|green|blue|black|white|golden|old|carved)"
# a door that somebody wants to look or behave in some way. "close the door", "the door leads nowhere" and "the script of the door" are about something else
WORDS = (rf"\b(?:portcullis(?:es)?|drawbridges?|secret passages?|keyholes?|{OF},? (?:[\w-]+ ){{0,3}}(?:doors?|gates?)|(?:doors?|gates?) of {OF}|(?:lock|unlock|bar|trap)(?:s|ed)? (?:up )?(?:the|this|that|every|all|both|its) (?:[\w-]+ ){{0,3}}(?:doors?|gates?)|"
         rf"(?:doors?|gates?)\b[^.\n]{{0,60}}?\b(?:becomes?|(?:is|are|shall be|should be|made|opens?|looks?)(?= (?:of|an?|{OF}|like|only|unlocked)\b)|locked|unlocked|trapped|keys?))\b")
here = Library(__file__, "1.0", "doors from a sentence: how they look and open, lock, key, trap, and what somebody reads who can't open them", needs=("things", "life", "levels"),
               words=WORDS,
               parts=[["a door", r"\b(?:doors?|portcullis|drawbridge)\b", "make_door, the area"]],
               alive=["a door", "make_door"],
               tries=[("a tavern with a fat innkeeper behind the bar. The front door is a round green door with a brass knob, locked, and the innkeeper has the key", {
                   "the innkeeper": lambda old, new: bool(new.who(".*innkeeper")),
                   "a round green door": lambda old, new: any(doorheard.is_new(door) for door in doorheard.doors_in(new.files)),
                   "it is locked": lambda old, new: any(doorheard.is_new(door) and int(door.get("Locked") or 0) for door in doorheard.doors_in(new.files))})])


@here.tool(doing="Makes a door: {what}", whole=True, sees=making.seen, takes=doorheard.heard)
def make_door(what: str, area: str = "", hak: str = "my_things"):
    """Doors from a sentence: "the front door becomes a round green door with a brass knob", "the door to the cellar is locked, and the innkeeper has the key".

    Which one: "the door to ..", "of the mill", "the north door", "all doors"; without that the one by which players come in. Looks: planks, panels, bars, portcullis, iron, a slab of stone, round, rolling stone,
    curtain, roots, web, veil of light, a bookcase that hides a passage; of what, with runes, window, knocker, sign; double; it slides, sinks, rises, falls open. Unsaid, it keeps its look.
    "locked, DC 25", "only the brass key opens it", "unlocked", "trapped with fire", "it says 'Go away' when it is locked", "nobody can break it".
    A line for each. "Old Gate: .." names one. area: where it hangs; without it only its look is made."""
    return making.given(what, area, hak)


MAKERS.append(Maker(making.claims, making.elsewhere))
demands.WHOLE += [hiddenways.hears, doorheard.hears]
demands.PLACED.append(hiddenways.settles)
demands.CHECKS.append(doorheard.checks)
