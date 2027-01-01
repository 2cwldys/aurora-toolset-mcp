"""Texts for the screen in a wish, and whether an area shows them: for demands.WHOLE and demands.CHECKS. What the words mean notices.py reads, here as in screen_text. Nobody else hears these words: the chest in
"when they open the chest: 'The lid creaks'" is not a second one, and nobody says that line. Library "messages"."""
import json
import re

import demands
import notices
import posting
from demands import MISSING, THERE, WRONG, Demand
from notices import HOLE, WHENEVER

_ITS = r"(?:the|their|his|her|its|a|your|everybody's|the\s+(?:player|hero|character)(?:'s|s'?)?)"
SCREEN = re.compile(rf"\bon\s+{_ITS}\s+screen\b|\bpop-?\s?ups?\b|\bpops?\s+up\b|\bfloating\s+(?:text|words|message)|\b(?:above|over)\s+{_ITS}\s+(?:own\s+)?heads?\b|\b(?:above|over)\s+(?:the\s+head\s+of\s+|(?:[\w-]+\s+){{0,4}}?[\w-]+(?:['’]s|(?<=s)['’])\s+heads?\b)|\bblack\s+screen\b|\bscreen\s+(?:goes|turns|fades)\b|\btitle\s+card\b|\b(?:screen|server)\s+(?:text|message)s?\b"
                    rf"|\b(?:texts?|messages?|notices?|words|lines?)\s+(?:that\s+|then\s+|briefly\s+|should\s+)*(?:appears?|shows?(?:\s+up)?|comes?\s+up|flash(?:es)?|floats?|fades?\s+in)\b", re.I)
A_TEXT = re.compile(rf"\b(?:show|shows|display|displays|flash|flashes|a\s+(?:short\s+)?(?:text|message|notice)|the\s+(?:text|message|notice)|they\s+(?:read|see)|players?\s+(?:read|see)s?|appears?|(?:text|message)\s*:)(?=[^{HOLE}]{{0,40}}{HOLE})|{HOLE}(?=\W{{0,3}}\s*(?:appears?|is\s+shown|shows\s+up|floats?|flashes)\b)", re.I)
SOMEBODY_SAYS = re.compile(rf"\b(?:says?|said|saying|shouts?|whispers?|greets?|greeting|calls?|asks?|answers?|mutters?|yells?|sings?|tells?|signs?|letters?|books?|plaques?|inscriptions?|posters?|notes?|named|called)\b[^{HOLE}]{{0,40}}{HOLE}", re.I)
BEGINS = re.compile(rf"\b(?:{WHENEVER})\b", re.I)
JOINT = re.compile(r"^(?:\s|,|and\b|then\b|also\b|but\b|with\b|where\b|-|\*)+", re.I)


def sentences(wish):
    """(where it begins, the sentence, the same with each letter of a text as a hole), for what stands in quotes ends no sentence"""
    masked = notices.QUOTE.sub(lambda hit: HOLE * len(hit[0]), wish)
    begin = 0
    for end in [*(hit.end() for hit in re.finditer(rf"[.;!?\n]+(?=\s|$)|(?<={HOLE})\s+(?=[A-Z])", masked)), len(wish)]:
        if wish[begin:end].strip():
            yield begin, wish[begin:end], masked[begin:end]
        begin = end


def about_text(masked):
    """Whether a sentence asks for a text that appears: it names the screen, or it says when a text comes. What somebody says, and what stands on a sign, are no such texts"""
    if HOLE not in masked:
        return False
    if SCREEN.search(masked):
        return True
    return bool(A_TEXT.search(masked) and BEGINS.search(masked)) and not SOMEBODY_SAYS.search(masked)


def hears(wish, so_far=()):
    out = []
    for begin, words, masked in sentences(wish):
        if not about_text(masked):
            continue
        hole = masked.index(HOLE)
        whens = [hit.start() for hit in BEGINS.finditer(masked[:hole])]
        mark = min([hit.start() for hit in SCREEN.finditer(masked)] + [hole])
        start = whens[0] if whens else max((hit.end() for hit in re.finditer(r"[,:]|\b(?:and|where)\b", masked[:mark])), default=0)
        start += len(JOINT.match(words[start:])[0]) if JOINT.match(words[start:]) else 0
        end = len(words.rstrip().rstrip(".;"))
        for hit in SOMEBODY_SAYS.finditer(masked, masked.rfind(HOLE, 0, max(mark, hole) + 1) + 1):  # "..., and a guard shouts 'Halt!'": that is somebody else's
            if cuts := [one.start() for one in re.finditer(r",?\s*\b(?:and|while|but)\b|,", masked[:hit.start()]) if one.start() > hole]:
                end = min(end, cuts[-1])
        many = len([one for one in notices.read(words[start:end]) if one.text])
        out.append(Demand(words[start:end], "text", max(1, many), start=begin + start, how=f"screen_text(area=\"AREA\", what={json.dumps(words[start:end], ensure_ascii=False)})"))
    return out


def checks(demand, files, areas):
    if demand.kind != "text" or demand.about:  # what a letter tells, see written.py
        return None
    there = []
    for area in areas:
        if {f"{area}.are", f"{area}.git"} <= {*files}:
            there += posting.everything(demands.opened(files[f"{area}.are"]), demands.opened(files[f"{area}.git"]))
    wanted = [one for one in notices.read(demand.words) if one.text]
    for one in wanted:
        holder, had = next(((holder, had) for holder, had in there if posting.same_words(had.text, one.text)), (None, None))
        if not had:
            return MISSING, f"nothing shows \"{notices.short(one.text, 40)}\""
        whole, maybe = notices.whole(had), one.over.startswith("?") and len(one.over) > 1
        if one.over.strip("?") and not maybe and not had.over:
            return WRONG, f"\"{notices.short(one.text, 40)}\" does not stand over {one.over}", False, f"screen_text(area=\"AREA\", what={json.dumps(demand.words, ensure_ascii=False)})"
        for name in ("when", "how", "at", "color", "fades", "seconds", "often", "who", "only"):
            value = getattr(one, name)
            if name == "how" and maybe and not had.over or name in ("who", "chat") and had.over:
                continue  # over the bridge: that is a place, and what somebody says is read by all who are near
            if name == "when" and value and holder.kind in ("thing", "door", "somebody"):
                value = posting.fitting(value, holder)
            if value and value != getattr(whole, name) and not (name in ("at", "color", "fades") and whole.how not in ("screen", "black")):
                return WRONG, f"\"{notices.short(one.text, 40)}\" {told(name, getattr(whole, name))}", False, f"screen_text(area=\"AREA\", what={json.dumps(demand.words, ensure_ascii=False)})"
    return THERE, ""


def told(name, value):
    """What is different: "stays 4 seconds" """
    if name == "seconds":
        return f"stays {notices.number_text(value)} seconds"
    if name in ("color", "fades"):
        return f"{'has' if name == 'color' else 'turns into'} the color #{value}" if value else "keeps its color"
    return {"when": f"comes at another moment ({value})", "how": f"is shown another way ({value})", "at": f"stands somewhere else ({value})", "often": f"comes {value}", "who": f"is for {value}", "only": f"comes {'only at ' + value if value else 'at any hour'}"}[name]
