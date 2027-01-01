"""What a Dungeon Master wants done, in plain words, as actions of nwn-dm-mcp: "say Welcome, travelers! Then spawn three goblins by the old gate and give the mayor a healing potion". People and things are called as in the
module that is open: their names lead to the tag or the blueprint that the server knows them by.

The actions that begin with dm_ are those of nwn-dm-mcp. Those that begin with au_, and speak, are only there while the module itself takes the orders, see dmlive.py."""
import re

import naming

PLEASE = r"^(?:please\s+)?(?:now\s+)?"
EVERYBODY = r"(?:everyone|everybody|all(?:\s+(?:of\s+them|(?:the\s+)?players))?|the\s+(?:players|group|party))"
SAY = re.compile(rf"{PLEASE}(?:say|announce|shout|tell (?:everyone|everybody|all|the players|them))(?:\s+to (?:everyone|everybody|all|the players))?\s*[:,]?\s+(?:that\s+)?(?P<text>.+)$", re.I | re.S)
GREET = re.compile(rf"{PLEASE}(?:greet|welcome)\s+(?:everyone|everybody|all|them|the players|the group)\b", re.I)
CHAT = re.compile(r"\b(?:read|show|check)\b.*\bchat\b|\bwhat (?:did|do|have) (?:they|the players|people|everyone|somebody) (?:say|said|write|written)|\bwhat was said\b", re.I)
WHO = re.compile(r"\bwho(?:'s| is| are)? (?:there|here|online|on the server|playing)\b|\bis (?:anybody|anyone|somebody|someone) (?:there|here|online|playing)\b|\b(?:list|show) (?:the )?players\b|\bwhere (?:are|is) (?:the players|everyone|everybody|they)\b", re.I)
LISTEN = re.compile(rf"{PLEASE}(?:listen|wait|watch)(?:\s+(?:until|till)\s+.+|\s+(?:for\s+)?(?:up\s+to\s+)?(?P<long>\w+)\s+(?P<unit>second|minute)s?|\s+(?:to|for)\s+(?:the\s+)?(?:players|them|what.+))?$|^what(?:'s|\s+is|\s+has)?\s+(?:new|happen(?:s|ed|ing))\b.*$", re.I)
SPAWN = re.compile(rf"{PLEASE}(?:spawn|summon|create|make|bring in|let|have|put|place|add)\s+(?P<what>.+?)(?:\s+(?:appear|come))?(?:\s+(?:at|by|near|beside|next to|close to|before|in front of|around|to|on|in)\s+(?P<where>.+))?$", re.I)
GIVE = re.compile(rf"{PLEASE}(?:give|hand)\s+(?:(?P<what2>.+?)\s+to\s+(?P<to2>.+)|(?P<to>.+?)\s+(?P<what>(?:an?|some|the|[\d,]+|two|three|four|five|ten)\s+.+))$", re.I)
REWARD = re.compile(rf"{PLEASE}reward\s+(?P<to>.+?)\s+with\s+(?P<what>.+)$", re.I)
COINS = re.compile(r"^(?P<many>\d[\d,]*)\s+(?:(?P<gold>(?:pieces\s+of\s+)?gold(?:\s+(?:pieces|coins))?|gp)|(?:points\s+of\s+)?(?:experience(?:\s+points)?|xp))$", re.I)
GO = re.compile(rf"{PLEASE}(?:go|jump|teleport|move|walk)\s+(?:over\s+)?(?:to|beside|near)\s+(?P<to>.+)$", re.I)
BRING = re.compile(rf"{PLEASE}(?P<how>bring|teleport|jump|take|send|move|walk)\s+(?P<who>.+?)\s+(?:over\s+|back\s+)?(?:to|into|beside|near|next to)\s+(?P<to>.+)$", re.I)
FREEZE = re.compile(rf"{PLEASE}(?:freeze|hold|stop)\s+(?P<to>.+?)(?:\s+for\s+(?P<long>.+?)\s+(?P<unit>second|minute)s?)?$", re.I)
RELEASE = re.compile(rf"{PLEASE}(?:unfreeze|release)\s+(?P<to>.+)$", re.I)
HEAL = re.compile(rf"{PLEASE}(?:heal|raise|revive|resurrect)\s+(?P<to>.+?)(?:\s+(?:completely|fully|up))?$", re.I)
PLACE = r"(?:\s+(?P<all>everywhere|outside)|\s+(?:in|at|on|by|around|over|near|to)\s+(?P<where>.+))?$"
WEATHER = [re.compile(PLEASE + one + PLACE, re.I) for one in (
    r"(?:(?:let|make|have)\s+)?(?:it\s+|there\s+be\s+)?(?:(?:starts?|begins?)\s+(?:to\s+|the\s+)?|bring\s+(?:the\s+)?)?(?P<kind>rain|snow)(?:s|ing)?",
    r"(?:(?:let|make|have|turn)\s+)?(?:the\s+)?(?:weather|sky)\s+(?:be\s+|becomes?\s+|is\s+|turns?\s+)?(?P<kind>clear|usual|normal|rainy?|snowy?)(?:\s+up)?",
    r"(?P<stop>(?:stop|end|clear)\s+(?:up\s+)?(?:the\s+)?(?:rain|snow|weather|sky)|(?:(?:let|make|have)\s+)?(?:the\s+)?(?:rain|snow|it)\s+(?:stop|end)s?(?:\s+(?:raining|snowing))?)")]
WEATHER.append(re.compile(rf"{PLEASE}(?:change|set|turn|switch)\s+(?:the\s+)?weather(?:\s+(?:in|at|on|over)\s+(?P<where>.+?))?\s+(?:to|into)\s+(?P<kind>clear|usual|normal|rainy?|snowy?)$", re.I))
PEACE = re.compile(rf"{PLEASE}(?:(?:stop|end|halt|break\s+up)\s+(?:the\s+|all\s+|this\s+)?(?:fight(?:s|ing)?|battle|combat)|(?:(?:let|make|have)\s+)?(?:(?:the\s+)?(?:fight(?:ing)?|battle|combat)\s+(?:stop|end)s?|(?:{EVERYBODY}|them|they)\s+stops?\s+fighting)){PLACE}", re.I)
TAKE = re.compile(rf"{PLEASE}(?:take|remove)\s+(?P<what>.+?)\s+(?:away\s+)?from\s+(?P<to>.+)$", re.I)
NEW = re.compile(r"(?:an?|some|another|\d+|two|three|four|five|six|seven|eight|nine|ten|twelve|twenty)\s", re.I)  # "the wolves" are those who are there
AWAY = re.compile(rf"{PLEASE}(?:(?:remove|unsummon|dismiss|take\s+away|send\s+away)\s+(?P<to>.+)|(?:take|send)\s+(?P<to2>.+?)\s+away(?:\s+again)?)$", re.I)
DOOR = re.compile(rf"{PLEASE}(?P<do>open|close|shut|lock|unlock)\s+(?P<to>.+)$", re.I)
SIDE = re.compile(rf"{PLEASE}(?:(?:make|turn|let)\s+(?P<to>.+?)\s+(?:be\s+|become\s+)?|(?P<to2>.+?)\s+(?:becomes?|turns?|is|are)\s+)(?P<side>hostile|friendly|neutral|peaceful|enem(?:y|ies)|friends?)$", re.I)
LETS = r"(?:(?:let|have|make)\s+)?"
SPEAK = re.compile(rf"{PLEASE}(?:(?:let|have|make)\s+(?P<who>[^\"“:]+?)\s+(?:say|shout|answer|reply|whisper)|(?P<who2>[^\"“:]+?)\s+(?:says|shouts|answers|replies|whispers))\s*[:,]?\s+(?:that\s+)?(?P<text>.+)$", re.I | re.S)
TELL = re.compile(rf"{PLEASE}(?:tell|whisper\s+to)\s+(?P<rest>.+)$", re.I | re.S)
ATTACK = re.compile(rf"{PLEASE}{LETS}(?P<who>.+?)\s+(?:attack|kill|fight)s?\s+(?P<to>.+)$", re.I)
FOLLOW = re.compile(rf"{PLEASE}{LETS}(?P<who>.+?)\s+follows?\s+(?P<to>.+)$", re.I)
WALK = re.compile(rf"{PLEASE}{LETS}(?P<who>.+?)\s+(?:goes|go|walks?|runs?|moves?|comes?)\s+(?:over\s+)?to\s+(?P<to>.+)$", re.I)
LOOK = re.compile(rf"{PLEASE}(?:look at|inspect|examine|(?:how|where) (?:is|are))\s+(?P<to>.+)$", re.I)
AROUND = re.compile(rf"{PLEASE}(?:(?:what|who) (?:is|are|stands|lies) (?:around|near|beside|by|in the area of|in|on|at)|look around(?:\s+(?:at|near))?)\s+(?P<to>.+)$", re.I)
NAMED = re.compile(r'(?P<who>[^\s"“:][^"“:]{0,40}?)\s*:\s*(?P<text>["“].+["”])$', re.S)  # Marta: "Welcome!"
TO_ALL = re.compile(rf'^(["“][^"“”]*["”])\s+to\s+{EVERYBODY}[.!]?$', re.I)  # say "Night falls" to everyone
QUOTED = re.compile(r'"[^"]*"|“[^”]*”')
VERBS = r"(?:say|announce|shout|tell|greet|welcome|spawn|summon|create|bring|give|hand|reward|go|jump|teleport|move|walk|send|freeze|unfreeze|release|hold|heal|raise|revive|remove|unsummon|dismiss|unlock|lock|close|open|look|inspect|read|show|check|listen|wait|let|have|make|take|turn)"
DOES = r"[^\0.;:!?]{1,40}?\s+(?:attacks?|follows?|says|goes|walks|runs|becomes)\b"  # "Marta follows Anna"
NEXT = re.compile(rf"(\s*(?:[;\n]+|(?<=[.!?])\s+(?=\w)|,?\s*\b(?:and then|then)\b|,?\s*\band\b(?=\s+{VERBS}\b)|,(?=\s*{VERBS}\b)|,?\s*\band\b(?=\s+{DOES}))\s*,?\s*)", re.I)
VERB = re.compile(rf"^(?:please\s+)?(?:{VERBS}|stop|examine|what|who|where|list|how)\b|^(?:please\s+)?(?:clear\s+(?:up\s+)?the|it\s+(?:rain|snow)s)\b|^[^\0]{{2,40}}?\s+(?:says|shouts|answers|replies|whispers)\s*[:,]?\s*\0", re.I)
SHE = r"he|she|him|her|it|them|they"
MOST, STACK = 20, 100  # so many are spawned with one sentence, and so many of one item are given at once: nwn-dm-mcp takes no more
SIDES = {"peaceful": "neutral", "enemy": "hostile", "enemies": "hostile", "friend": "friendly", "friends": "friendly"}
CAN = "say, tell somebody, let somebody say, listen, read the chat, who is there, spawn, give, take something from somebody, bring somebody to, let somebody go to, follow or attack, stop the fight, make somebody hostile or friendly, freeze, release, heal, take away, open, close, lock, look at, what is around, let it rain or snow, clear the sky"


class Player(str):
    """The name of somebody who plays: the server knows no tag of theirs"""


class Fresh(str):
    """Somebody whom an order of the same words brings in. Which tag they get is known as soon as that order is written down. order: its place among all orders"""
    order = 0


def only_names(words):
    """"let two goblins" and "let Marta": what they shall do comes later"""
    return re.match(rf"{PLEASE}(?:let|have|make)\s", words, re.I) and not re.search(r"\s(?:appear|come)$", words, re.I) and not any(one.match(words) for one in (SPEAK, ATTACK, FOLLOW, WALK, SIDE, PEACE, *WEATHER))


def parts(words):
    """One thing to do in each. What stands in quotes is not cut, and what follows a "say" without a verb of its own belongs to what is said"""
    held = []
    text = QUOTED.sub(lambda hit: held.append(hit[0]) or f"\0{len(held) - 1}\0", words.strip())
    out, between = [], ""
    for n, one in enumerate(NEXT.split(text)):
        if n % 2:
            between += one
        elif one.strip():
            if out and (SAY.match(out[-1]) or SPEAK.match(out[-1]) or TELL.match(out[-1])) and not out[-1].endswith("\0") and (not VERB.match(one.strip()) or between.strip() == ","):
                out[-1] += between + one
            elif out and between.strip().lower() == "and" and (only_names(out[-1]) or not VERB.match(out[-1]) and not re.match(DOES, out[-1], re.I)):  # "Marta and the guard attack Anna"
                out[-1] += between + one
            else:
                out.append(one.strip())
            between = ""
    return [re.sub(r"\0(\d+)\0", lambda hit: held[int(hit[1])], one) for one in out]


def bare(name):
    return re.sub(r"^(?:the|an?|some|my|our)\s+", "", name.strip().strip(".,!?\"“”").strip(), flags=re.I)


def unquoted(text):
    return text.strip().strip('"“”').strip()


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


def seconds(long, unit):
    """"ten", "minute" -> 600, or None where that is no number"""
    many = counted(f"{long} {unit}s")[0]
    if not many or many == 1 and not re.fullmatch(r"an?|one|1", long, re.I):
        return None
    return many * (60 if unit.lower() == "minute" else 1)


def heard(words, tags, creatures, items, areas=None, live=False):
    """tags, creatures, items: {name: tag or blueprint}, areas: {name or tag of a person or a thing, or name of an area: the tag of that area} -> ([(action, its values)], [what was not understood and why]).
    What each value means is said in docs/dm-action-consumer-design.md of nwn-dm-mcp. The tag of a new creature is target_tag there, and the one at whose feet it appears is actor_tag.
    live: the module itself takes the orders. Then players are among the tags, each as a Player, whoever was brought in just now can be meant, and a list in tags means all of them"""
    out, left, last, tags = [], [], {}, dict(tags)  # last: whom "her" means

    def those(name, kind, also=True):
        """[all that this name means], [] if that was told. also: a tag that nobody knows here may be right on the server"""
        said = bare(name)
        if live and re.fullmatch(EVERYBODY, name.strip(" .!?"), re.I):
            found = [*dict.fromkeys(code for code in tags.values() if isinstance(code, Player))]
            if not found:
                left.append("nobody is in the game now")
            return found
        if re.fullmatch(r"it|them|they", said, re.I) and last.get("new"):
            return last["new"]
        code = last.get("who") if re.fullmatch(SHE, said, re.I) else fitting(name, tags)
        if code is None and " and " in said:
            return [code for part in re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", said) if part for code in those(part, kind, also)]
        if code is None and also and re.fullmatch(r"\w*[_\d]\w*", said):
            code = said
        if code is None:
            near = [one for one in tags if naming.singular(said.lower()).split(" ")[-1] in one.lower()][:5]
            left.append(f"{said!r} is no {kind} known here" + (f". Is it one of these? {', '.join(near)}" if near else ""))
            return []
        found = [*code] if isinstance(code, list) else [code]
        if len(found) > 1 and naming.singular(said.lower()) == said.lower():
            found = found[-1:]  # "the goblin" is the one who came last, "the goblins" are all of them
        last["who"] = found[-1]
        return found

    def the(name, kind, also=True):
        return next(iter(those(name, kind, also)[-1:]), None)

    def blueprint(name, known, kind):
        code = fitting(name, known)
        if code is None and re.fullmatch(r"\w*[_\d]\w*", bare(name)):
            code = bare(name)
        if code is None:
            near = [one for one in known if naming.singular(bare(name).lower()).split(" ")[-1] in one.lower()][:5]
            left.append(f"{bare(name)!r} is no {kind} known here" + (f". Is it one of these? {', '.join(near)}" if near else ""))
        return code

    def place(name):
        """Somebody or something to stand at. The name of an area leads to somebody or something that stands in it"""
        if fitting(name, tags) is None and (area := fitting(name, areas or {})) is not None:
            if at := next((code for code in tags.values() if isinstance(code, str) and not isinstance(code, Player) and (areas or {}).get(code) == area), None):
                return at
        return the(name, "person, thing or area")

    def area_of(name):
        """An area itself, or somebody or something: then the area around them is meant"""
        return fitting(name, areas or {}) or the(name, "person, thing or area")

    def brought(kinds, where, spare=False):
        """Spawns them -> [those who are new]. where: None if that place is unknown, and that was told. spare: not if so many stand there already and do nothing, see dmlive.spared"""
        if (all_of := sum(many for many, _ in kinds)) > MOST:
            left.append(f"{all_of} at once are too many: at most {MOST}")
            return []
        new = []
        for many, what in kinds:
            if (code := blueprint(what, creatures, "creature")) and where is not None:
                for _ in range(many):
                    new.append(Fresh(code))
                    new[-1].order = len(out)
                    out.append(("dm_spawn", {"resref": code, **({"actor_tag": where} if where else {}), **({"spare": True} if spare else {})}))
                if live:
                    tags[next((name for name, its in creatures.items() if its == code), code)] = new[-many:]
        if live and new:
            last["new"] = new
        return new

    def spoken(rest):
        """"Anna that the gate is closed" -> (whom, what is told)"""
        for hit in (re.match(r"(.+?)\s*[:,]\s*(.+)$", rest, re.S), re.match(r'(.+?)\s+(["“].+)$', rest, re.S), re.match(r"(.+?)\s+(?:that|of|about)\s+(.+)$", rest, re.S | re.I)):
            if hit and fitting(hit[1], tags) is not None:
                return hit[1], unquoted(hit[2])
        cut = rest.split(" ")
        n = next((n for n in range(min(4, len(cut) - 1), 0, -1) if fitting(" ".join(cut[:n]), tags) is not None), 1)
        return " ".join(cut[:n]), unquoted(re.sub(r"^that\s+", "", " ".join(cut[n:]), flags=re.I))
    for one in parts(words):
        clean = re.sub(r"\s+again$", "", one.strip().rstrip("."), flags=re.I)
        if hit := SAY.match(one.strip()):
            out.append(("dm_say", {"text": unquoted(TO_ALL.sub(r"\1", hit["text"].strip()))}))
        elif GREET.match(clean):
            out.append(("dm_say", {"text": "Welcome, everyone!"}))
        elif CHAT.search(clean):
            out.append(("dm_chat", {}))
        elif WHO.search(clean):
            out.append(("dm_roster", {}))
        elif hit := LISTEN.match(clean.rstrip("?")):
            out.append(("au_listen", {"seconds": seconds(hit["long"], hit["unit"]) or 40} if hit["long"] else {}))
        elif hit := next(filter(None, (sky.match(clean) for sky in WEATHER)), None):  # before all that begins with "let"
            kind = hit.groupdict().get("kind", "clear").lower().removesuffix("y")
            to = area_of(hit["where"]) if hit["where"] else ""
            if to is not None:
                out.append(("au_weather", {"target_tag": to, "param": {"normal": "usual"}.get(kind, kind)}))
        elif hit := SPEAK.match(one.strip()) or not TELL.match(one.strip()) and NAMED.match(one.strip()):
            for who in those(hit["who"] or hit.groupdict().get("who2"), "person"):
                if isinstance(who, Player):
                    left.append(f"{who} is a player, and nobody else speaks for them")
                else:
                    out.append(("speak", {"actor_tag": who, "message": unquoted(hit["text"])}))
        elif hit := TELL.match(one.strip()):
            name, text = spoken(hit["rest"])
            for who in those(name, "player", also=False):
                if live and not isinstance(who, Player):
                    left.append(f"{bare(name)!r} is no player. Whoever is not can be made to speak: \"let {bare(name)} say ...\"")
                elif text:
                    out.append(("au_tell", {"target_tag": who, "message": text}))
                else:
                    left.append(f"what is {bare(name)!r} to be told?")
        elif hit := AROUND.match(clean.rstrip("?")):
            if live and fitting(hit["to"], tags) is not None:
                out += [("au_look", {"target_tag": who}) for who in those(hit["to"], "person or thing")]
            elif live and re.fullmatch(EVERYBODY, hit["to"].strip(), re.I):
                out += [("au_look", {"target_tag": who}) for who in those(hit["to"], "player")]
            elif tag := fitting(hit["to"], areas or {}):
                out.append(("dm_area_objects", {"target_tag": tag}))
            else:
                left.append(f"{bare(hit['to'])!r} is no person, thing or area known here")
        elif hit := REWARD.match(clean) or GIVE.match(clean):
            what = hit["what"] or hit["what2"]
            to = those(hit["to"] or hit["to2"], "person")
            if coins := COINS.match(bare(what)):
                many = coins["many"].replace(",", "")
                for who in to:
                    if live and not isinstance(who, Player):
                        left.append(f"only players get gold and experience, and {bare(hit['to'] or hit['to2'])!r} is none")
                    else:
                        out.append(("au_reward", {"target_tag": who, "param": "gold" if coins["gold"] else "xp", "message": many}))
                continue
            for many, what in several(what, items):
                if many > STACK:
                    left.append(f"{many} of one item are too many: at most {STACK}")
                elif code := blueprint(what, items, "item"):
                    out += [("dm_give", {"resref": code, "target_tag": who, **({"stack": many} if many > 1 else {})}) for who in to]
        elif hit := GO.match(clean):
            if tag := the(hit["to"], "person or thing"):
                out.append(("dm_jump", {"target_tag": tag}))
        elif live and (hit := PEACE.match(clean)):  # before "stop Anna"
            if (to := area_of(hit["where"]) if hit["where"] else "") is not None:
                out.append(("au_peace", {"target_tag": to}))
        elif live and (hit := TAKE.match(clean)):
            to, coins = those(hit["to"], "person or chest"), COINS.match(bare(hit["what"]))
            if coins and not coins["gold"]:
                left.append("experience can't be taken away")
                continue
            for many, what in [(int(coins["many"].replace(",", "")), "")] if coins else several(hit["what"], items):
                if code := "gold" if coins else blueprint(what, items, "item"):
                    out += [("au_take", {"target_tag": who, "param": code, "message": str(many)}) for who in to]
        elif hit := FREEZE.match(clean):
            long = seconds(hit["long"], hit["unit"]) if hit["long"] else 0
            if long is None:
                left.append(f"how long is {hit['long']} {hit['unit']}s? A number, as in \"for 30 seconds\"")
                continue
            out += [("dm_freeze", {"target_tag": tag, **({"param": str(long)} if long else {})}) for tag in those(hit["to"], "person")]  # in seconds. Without them: until somebody releases them
        elif hit := RELEASE.match(clean):
            out += [("dm_freeze", {"target_tag": tag, "param": "0"}) for tag in those(hit["to"], "person")]
        elif hit := HEAL.match(clean):
            out += [("au_heal", {"target_tag": tag}) for tag in those(hit["to"], "person")]
        elif hit := AWAY.match(clean):
            out += [("au_remove", {"target_tag": tag}) for tag in those(hit["to"] or hit["to2"], "person")]
        elif hit := SIDE.match(clean):
            side = SIDES.get(hit["side"].lower(), hit["side"].lower())
            out += [("au_side", {"target_tag": tag, "param": side}) for tag in those(hit["to"] or hit["to2"], "person")]
        elif hit := DOOR.match(clean):
            if tag := the(hit["to"], "door or chest"):
                out.append(("au_door", {"target_tag": tag, "param": "close" if hit["do"].lower() == "shut" else hit["do"].lower()}))
        elif (hit := BRING.match(clean)) and not re.match(rf"{PLEASE}(?:bring\s+in|make)\b", clean, re.I):
            who, to = those(hit["who"], "person"), place(hit["to"])
            walks = hit["how"].lower() in ("send", "move", "walk")
            for tag in who if to else ():
                out.append(("au_go", {"actor_tag": tag, "target_tag": to, "param": "move"}) if walks and not isinstance(tag, Player) else ("au_bring", {"target_tag": tag, "param": to}))
        elif (hit := ATTACK.match(clean)) or FOLLOW.match(clean) or WALK.match(clean):
            how = "attack" if hit else "follow" if (hit := FOLLOW.match(clean)) else "move"
            hit = hit or WALK.match(clean)
            if live and how == "attack" and NEW.match(hit["who"]) and all(fitting(what, creatures) for _, what in several(hit["who"], creatures)):  # they come, if they are not there yet
                if to := the(hit["to"], "person"):
                    out += [("au_go", {"actor_tag": one, "target_tag": to, "param": how}) for one in brought(several(hit["who"], creatures), to, spare=True)]
                continue
            who = those(hit["who"], "person")
            to = place(hit["to"]) if how == "move" else the(hit["to"], "person")
            for tag in who if to else ():
                if isinstance(tag, Player):
                    left.append(f"{tag} is a player, and goes where they want. \"Bring {tag} to ...\" takes them there")
                else:
                    out.append(("au_go", {"actor_tag": tag, "target_tag": to, "param": how}))
        elif hit := LOOK.match(clean):
            if tag := the(hit["to"], "person or thing"):
                out.append(("dm_inspect", {"target_tag": tag}))
        elif hit := SPAWN.match(clean):
            where, kinds = place(hit["where"]) if hit["where"] else "", several(hit["what"], creatures)
            brought(kinds, where)
        else:
            left.append(f"{one!r}: {CAN}")
    return out, left
