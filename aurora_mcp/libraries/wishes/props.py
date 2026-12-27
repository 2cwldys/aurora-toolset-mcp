"""What somebody in a wish sits at, works at or lies on, and that is named nowhere else: "a smith works at an anvil", "two sit at a table with a map". It has to stand there before they come, or else they take
what they find far away, or stand. For demands.PLACED."""
import math
import re

import demands
import furniture
from demands import MISSING, THERE, Demand

SEATS = {"table": "chairs", "desk": "chairs"}
AT = re.compile(r"\b(?:at|on|in|around|beside|behind|over|before)\s+(?P<what>(?:an?|some|\w+ (?=\w+s\b))?\s*(?:(?:big|small|long|round|large|wooden|iron|old|low|simple)\s+)*(?P<noun>tables?|desks?|anvils?|forges?|bedrolls?|cages?|bench(?:es)?|stools?|chairs?|beds?|logs?|"
                r"altars?|bars?|counters?|thrones?|cauldrons?|looms?|pillor(?:y|ies)))(?P<with>\s+with\s+(?:an?\s+)?(?:maps?|candles?|food|books?|papers?))?(?![\w'-])", re.I)
# what one stands at that has no seat: "under an arch of roses", "around the fountain", "next to seven fresh graves"
LANDMARK = re.compile(rf"\b(?:at|around|round|under|underneath|beneath|before|beside|next to|near|behind|in front of|into)\s+(?P<what>(?P<first>the|an?|{demands.NUMBER.pattern})\s+(?:(?!of\b)[\w-]+\s+){{0,2}}?"
                      r"(?P<noun>arch(?:es)?|fountains?|statues?|graves?|gravestones?|tombstones?|furnaces?|forges?|pyres?|bonfires?|obelisks?|shrines?)(?:\s+of\s+(?:(?:the|an?)\s+)?[\w-]+)?)(?![\w'-])", re.I)
BURNS = re.compile(r"\b(?P<what>(?:an?|the)\s+(?:(?:big|great|huge|large|small|warm|roaring|bright|blazing)\s+)*(?P<noun>fire|bonfire|pyre))\s+(?:burns?|blazes?|roars?|crackles?)\b|\b(?:burns?|blazes?|roars?|crackles?)\s+(?P<what2>an?\s+(?:(?:big|great|huge|large|small|warm|roaring)\s+)*(?P<noun2>fire|bonfire|pyre))\b", re.I)
MOST = 8
BESIDE = 2.6  # meters from the middle of a table to a seat at it


def landmarks(wish, some):
    """What somebody stands at, and the fires that burn, as far as nobody has heard of them yet"""
    folk = sorted((one for one in some if one.kind == "person" and one.many), key=lambda one: one.start)
    for hit in (*LANDMARK.finditer(wish), *BURNS.finditer(wish)):
        has = hit.groupdict()
        part = "what2" if has.get("what2") else "what"
        words, (start, end), noun = has[part], hit.span(part), furniture.one_of((has.get("noun2") or has["noun"]).lower())
        fire = hit.re is BURNS
        near = next((one for one in reversed(folk) if one.start < start), None) or next((one for one in some if one.place and one.start <= start), None)
        here = next((one.place for one in sorted(some, key=lambda one: -one.start) if one.place and one.start < start and not re.search(r"[.;!?\n]", wish[one.start:start])), "") or (near.place if near else "")
        if not near and not fire or any(one.kind in ("thing", "room", "area") and one.many and (one.start < end and start < one.end or re.search(rf"\b{noun}", one.words, re.I) and one.place == here) for one in some):
            continue
        many = max(1, demands.number(words, noun))
        made = f'make_thing(what="{words}", area="AREA")'
        inside = fire and noun == "fire" and re.search(r"\b(?:hall|kitchen|parlou?r|living room|common room|chimney|hearth)\b", re.split(r"[.;!?\n]", wish[:start])[-1] + wish[end:end + 60], re.I)
        how = 'furnish(area="AREA", what="a fireplace")' if inside else made if noun in ("fire", "arch", "grave", "gravestone", "tombstone", "obelisk") else f'furnish(area="AREA", what="{words}")\n{made}'
        some.append(Demand(words, "thing", many, start=start, place=here, how=how))


def settles(wish, some):
    some = list(some)
    landmarks(wish, some)
    folk = sorted((one for one in some if one.kind == "person" and one.many), key=lambda one: one.start)
    for hit in AT.finditer(wish):
        if re.match(r"(?:the|his|her|their|its|that|this|each|every|all)\b", hit["what"], re.I):
            continue  # one that is known
        start, end = hit.span("what")
        who = next((one for one in reversed(folk) if one.start < hit.start()), None)
        noun = furniture.one_of(hit["noun"].lower())
        if not who or any(one.kind in ("thing", "room") and one.many and (one.start < end and start < one.end and one.words != "a map" or re.search(rf"\b{noun}", one.words, re.I) and one.place == who.place) for one in some):
            continue
        few = re.search(rf"(?:^|[.;!?,]\s*|\band\s+)(?P<many>{demands.NUMBER.pattern})\s+(?:of them\s+)?(?:sits?|plays?|works?|eats?|drinks?|sleeps?|talks?|reads?)\b[^.;!?,]*$", wish[:hit.start()], re.I)  # "two play cards" of those who were named before
        near = [one for one in folk if not re.search(r"[.;!?\n]", wish[one.start:hit.start()] if one.start < hit.start() else ".")]
        sit = min(MOST, demands.number(few["many"], "x") if few else who.many if near and re.search(r"\b(?:sits?|sitting|plays?|eats?|drinks?|dines?)\b", wish[near[0].start:hit.start()], re.I) else 0)
        many = sit if noun == "desk" and hit["noun"].lower().endswith("s") and sit else 2 if hit["noun"].lower().endswith("s") else 1
        noun = f"round {noun}" if re.search(r"\bround\b", hit["what"], re.I) and noun == "table" else noun
        words = f"{many} {furniture.some_of(noun)}" if many > 1 else f"a {noun}" if noun[0] not in "aeiou" else f"an {noun}"
        nouns = "|".join(dict.fromkeys(re.escape(one.words.lower().split()[-1]) for one in some if one.kind == "room" and one.words.split() and one.words.lower().split()[-1] not in who.place.lower()))
        room = nouns and re.search(rf"\b(?:in|inside)\s+(?P<room>(?:the|his|her|an?)\s+(?:{nouns}))\b", re.split(r"[.;!?\n]", wish[:hit.start()])[-1], re.I)
        where = f', where="{re.sub(r"^(?:his|her|an?)\b", "the", room["room"], flags=re.I)}"' if room else ""
        chairs = f" and {max(2, sit)} chairs" if noun.split()[-1] in SEATS and sit else ""
        with_ = (hit["with"] or "").strip()
        some[:] = [one for one in some if not (with_ and one.kind == "thing" and hit.start("with") <= one.start < hit.end())]
        some.append(Demand(wish[start:hit.end("noun")], "thing", many, start=start, place=who.place, how=f'furnish(area="AREA", what="{words}{chairs}"{where})'))
        if with_:
            on = re.sub(r"^with\s+", "", with_, flags=re.I)
            some.append(Demand(on, "thing", 1, start=hit.end() - len(on), place=who.place, how=f'furnish(area="AREA", what="{on} on the {noun}")\nmake_thing(what="{on}", area="AREA", next_to="{noun}")'))
    return some


def checks(demand, files, areas):
    """demands.CHECKS: a table for four is one with four chairs around it, and the small one at the wall of a store is none"""
    hit = re.match(r'furnish\(area="AREA", what="(?:an?|\d+) (?P<noun>(?:[\w]+ )?(?:table|desk))s? and (?P<chairs>\d+) chairs', demand.how) if demand.kind == "thing" else None
    if not hit:
        return None
    noun = hit["noun"].split()[-1]
    tables = [(area, *demands.spot(one)[:2]) for area, one in demands.meant(noun, files, areas)]
    seats = [(area, *demands.spot(one)[:2]) for word in ("chair", "stool", "bench") for area, one in demands.meant(word, files, areas)]
    many = len({seat for seat in seats if any(seat[0] == table[0] and math.dist(seat[1:], table[1:]) < BESIDE for table in tables)})
    if len(tables) >= demand.many and many >= int(hit["chairs"]):
        return THERE, ""
    return MISSING, f"{many} of {hit['chairs']} seats are at a {noun}", True
