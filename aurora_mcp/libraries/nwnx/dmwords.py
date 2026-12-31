"""What a Dungeon Master wants done, in plain words, as actions of nwn-dm-mcp: "say Welcome, travelers! Then spawn three goblins by the old gate and give the mayor a healing potion". People and things are called as in the
module that is open: their names lead to the tag or the blueprint that the server knows them by."""
import re

import naming

SAY = re.compile(r"^(?:please\s+)?(?:say|announce|shout|tell (?:everyone|everybody|all|the players|them))(?:\s+to (?:everyone|everybody|all|the players))?\s*[:,]?\s+(?:that\s+)?(?P<text>.+)$", re.I | re.S)
GREET = re.compile(r"^(?:please\s+)?(?:greet|welcome)\s+(?:everyone|everybody|all|them|the players|the group)\b", re.I)
CHAT = re.compile(r"\b(?:read|show|check)\b.*\bchat\b|\bwhat (?:did|do|have) (?:they|the players|people|everyone|somebody) (?:say|said|write|written)|\bwhat was said\b", re.I)
WHO = re.compile(r"\bwho(?:'s| is| are)? (?:there|here|online|on the server|playing)\b|\b(?:list|show) (?:the )?players\b", re.I)
SPAWN = re.compile(r"^(?:please\s+)?(?:spawn|summon|create|make|bring in|let)\s+(?P<what>.+?)(?:\s+(?:appear|come))?(?:\s+(?:at|by|near|beside|next to|before|in front of|around|to)\s+(?P<where>.+))?$", re.I)
GIVE = re.compile(r"^(?:please\s+)?(?:give|hand)\s+(?:(?P<what2>.+?)\s+to\s+(?P<to2>.+)|(?P<to>.+?)\s+(?P<what>(?:an?|some|the|\d+|two|three|four|five|ten)\s+.+))$", re.I)
GO = re.compile(r"^(?:please\s+)?(?:go|jump|teleport|move|walk)\s+(?:over\s+)?(?:to|beside|near)\s+(?P<to>.+)$", re.I)
FREEZE = re.compile(r"^(?:please\s+)?(?:freeze|hold|stop)\s+(?P<to>.+?)(?:\s+for\s+(?P<long>.+?)\s+(?P<unit>second|minute)s?)?$", re.I)
RELEASE = re.compile(r"^(?:please\s+)?(?:unfreeze|release)\s+(?P<to>.+)$", re.I)
LOOK = re.compile(r"^(?:please\s+)?(?:look at|inspect|examine|how is)\s+(?P<to>.+)$", re.I)
AROUND = re.compile(r"^(?:please\s+)?(?:what|who) (?:is|stands|lies) (?:around|near|beside|by|in the area of)\s+(?P<to>.+)$", re.I)
QUOTED = re.compile(r'"[^"]*"|“[^”]*”')
NEXT = re.compile(r"(\s*(?:[;\n]+|(?<=[.!?])\s+(?=\w)|,?\s*\b(?:and then|then)\b|,?\s*\band\b(?=\s+(?:say|announce|shout|tell|greet|welcome|spawn|summon|create|bring|give|hand|go|jump|teleport|move|walk|freeze|unfreeze|release|hold|look|inspect|read|show|check)\b)|,(?=\s*(?:say|announce|shout|tell|greet|welcome|spawn|summon|create|bring|give|hand|go|jump|teleport|move|walk|freeze|unfreeze|release|hold|look|inspect|read|show|check)\b))\s*,?\s*)", re.I)
VERB = re.compile(r"^(?:please\s+)?(?:say|announce|shout|tell|greet|welcome|spawn|summon|create|make|bring|let|give|hand|go|jump|teleport|move|walk|freeze|unfreeze|release|hold|stop|look|inspect|examine|read|show|check|what|who|list|how)\b", re.I)
MOST, STACK = 20, 100  # so many are spawned with one sentence, and so many of one item are given at once: nwn-dm-mcp takes no more


def parts(words):
    """One thing to do in each. What stands in quotes is not cut, and what follows a "say" without a verb of its own belongs to what is said"""
    held = []
    text = QUOTED.sub(lambda hit: held.append(hit[0]) or f"\0{len(held) - 1}\0", words.strip())
    out, between = [], ""
    for n, one in enumerate(NEXT.split(text)):
        if n % 2:
            between += one
        elif one.strip():
            if out and SAY.match(out[-1]) and not out[-1].endswith("\0") and (not VERB.match(one.strip()) or between.strip() == ","):
                out[-1] += between + one
            else:
                out.append(one.strip())
            between = ""
    return [re.sub(r"\0(\d+)\0", lambda hit: held[int(hit[1])], one) for one in out]


def bare(name):
    return re.sub(r"^(?:the|an?|some|my|our)\s+", "", name.strip().strip(".,!?\"“”").strip(), flags=re.I)


def fitting(name, known):
    """known: {name: what the server calls it} -> that, or None if nobody or several are called so"""
    asked = bare(name).lower()
    low = {one.lower(): code for one, code in known.items()}
    head, of, rest = asked.partition(" of ")
    for look in (asked, naming.singular(asked), naming.singular(head) + of + rest):  # potions of cure light wounds
        if look in low:
            return low[look]
    some = {code for one, code in low.items() if re.search(rf"\b{re.escape(naming.singular(asked))}\b", one)} if asked else set()
    return some.pop() if len(some) == 1 else None


def counted(text):
    """"99 arrows" -> (99, "arrows"), "two torches" -> (2, "torches")"""
    hit = re.match(r"\s*(\d{1,6})\s+(.+)$", text, re.S)
    return (int(hit[1]), hit[2]) if hit else naming.how_many(text)


def several(what, known):
    """"a torch and 5 potions" -> [(1, "a torch"), (5, "potions")], but a name with "and" in it stays whole"""
    if fitting(counted(what)[1], known) is not None:
        return [counted(what)]
    return [counted(one) for one in re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", what) if one.strip()]


def heard(words, tags, creatures, items, areas=None):
    """tags, creatures, items: {name: tag or blueprint}, areas: {name or tag of a person or a thing, or name of an area: the tag of that area} -> ([(action, its values)], [what was not understood and why]).
    What each value means is said in docs/dm-action-consumer-design.md of nwn-dm-mcp. The tag of a new creature is target_tag there, and the one at whose feet it appears is actor_tag"""
    out, left, last = [], [], {}  # last: whom "her" means, by what is looked for

    def the(name, known, kind, also=True):
        """also: a tag or a blueprint that nobody knows here may be right on the server"""
        code = last.get("who") if known is tags and re.fullmatch(r"him|her|it", bare(name), re.I) else fitting(name, known)
        if code is None and also and re.fullmatch(r"\w*[_\d]\w*", bare(name)):
            code = bare(name)
        if code is not None:
            last.update({"who": code} if known is tags else {})
            return code
        near = [one for one in known if naming.singular(bare(name).lower()).split(" ")[-1] in one.lower()][:5]
        left.append(f"{bare(name)!r} is no {kind} known here" + (f". Is it one of these? {', '.join(near)}" if near else ""))
        return None
    for one in parts(words):
        clean = one.strip().rstrip(".")
        if hit := SAY.match(one.strip()):
            out.append(("dm_say", {"text": hit["text"].strip().strip('"“”')}))
        elif GREET.match(clean):
            out.append(("dm_say", {"text": "Welcome, everyone!"}))
        elif CHAT.search(clean):
            out.append(("dm_chat", {}))
        elif WHO.search(clean):
            out.append(("dm_roster", {}))
        elif hit := AROUND.match(clean):
            if tag := the(hit["to"], areas or {}, "person, thing or area", also=False):
                out.append(("dm_area_objects", {"target_tag": tag}))
        elif hit := GIVE.match(clean):
            tag = the(hit["to"] or hit["to2"], tags, "person")
            for many, what in several(hit["what"] or hit["what2"], items):
                if many > STACK:
                    left.append(f"{many} of one item are too many: at most {STACK}")
                elif (code := the(what, items, "item")) and tag:
                    out.append(("dm_give", {"resref": code, "target_tag": tag, **({"stack": many} if many > 1 else {})}))
        elif hit := GO.match(clean):
            if tag := the(hit["to"], tags, "person or thing"):
                out.append(("dm_jump", {"target_tag": tag}))
        elif hit := FREEZE.match(clean):
            if tag := the(hit["to"], tags, "person"):
                long = counted(f"{hit['long']} {hit['unit']}s")[0] if hit["long"] else 0
                if hit["long"] and (not long or long == 1 and not re.fullmatch(r"an?|one|1", hit["long"], re.I)):
                    left.append(f"how long is {hit['long']} {hit['unit']}s? A number, as in \"for 30 seconds\"")
                    continue
                long *= 60 if (hit["unit"] or "").lower() == "minute" else 1
                out.append(("dm_freeze", {"target_tag": tag, **({"param": str(long)} if long else {})}))  # in seconds. Without them: until somebody releases them
        elif hit := RELEASE.match(clean):
            if tag := the(hit["to"], tags, "person"):
                out.append(("dm_freeze", {"target_tag": tag, "param": "0"}))
        elif hit := LOOK.match(clean):
            if tag := the(hit["to"], tags, "person or thing"):
                out.append(("dm_inspect", {"target_tag": tag}))
        elif hit := SPAWN.match(clean):
            where, those = the(hit["where"], tags, "person or thing") if hit["where"] else "", several(hit["what"], creatures)
            if (all_of := sum(many for many, _ in those)) > MOST:
                left.append(f"{all_of} at once are too many: at most {MOST}")
                continue
            for many, what in those:
                if (code := the(what, creatures, "creature")) and where is not None:
                    out += [("dm_spawn", {"resref": code, **({"actor_tag": where} if where else {})})] * many
        else:
            left.append(f"{one!r}: say, read the chat, who is there, spawn, give, go to, freeze, release, look at, what is around")
    return out, left
