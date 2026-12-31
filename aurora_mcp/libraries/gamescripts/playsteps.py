"""An agent plays what it has built, in words: "play: talk to Hulda, 1, open the chest, take all, go to Smugglers Cave". Each step becomes a deed of playthrough.py, and what comes of it is told line by line. So an
agent finds out by itself whether a quest comes to its end, before a person walks into it. Nothing is written into the module, and no window is needed.

Whoever builds the module knows it by names, so names are enough: of a person, a thing, a tag, an area. A step that can't be done says why, and what there is instead."""
import math
import re

import leadsto
import outlines
import playthrough
import ways

NAME = "agent"  # its game goes on with "play on: ..."
BEGINS = re.compile(r"play( on)?\s*(?:[:>,]\s*|$)(.*)", re.I | re.S)
PARTS = re.compile(r"\s*(?:[;,\n]|->|>|\bthen\b)\s*", re.I)
QUOTE = '"'
QUOTED = re.compile(r'"[^"]*"')
JOINED = 4  # so many parts can be one name: "Hulda, the Baker"
SPACE = 0.25  # meters between two looks at what lies on the way
THE = re.compile(r"^(?:the|a|an|my|his|her|their)\s+", re.I)
FIRST = ((r"with (\d+) gold", playthrough.PURSE_ASKED), (r"(?:with|at|on|of|as)? ?(?:a )?level (\d+)", playthrough.LEVEL_ASKED))  # what is said before the first step -> the question that it answers
BEGIN = r"(?:begin|start|be|stand)? ?(?:in|at) (.+)"
DEEDS = (  # what a step says -> what is done. The first that fits counts
    (r"(?:(?:wait|pause)(?: for)?|(?:let )?time pass(?:es)?(?: for)?)(?: (?:(?:about |another )?(\d+|an?|one|two|three|four|five|ten|half an?)?(?: more)? ?(seconds?|minutes?|s|min)?|a (?:while|moment|bit)|until .+))?", "wait"),
    (r"(?:leave|quit|exit) the game|log out", "quits"), (r"(whisper|shout) (.+)", "loud"), *((words, "gold") for words, _ in FIRST), (BEGIN, "begin"), (r"(?:talk|speak) (?:to|with) (.+)", "talk"), (r"(?:say |answer )?(\d+)", "number"), (r"(?:say|answer) (.+)", "say"),
    (r"(?:take|loot) (?:all|everything)(?: .+)?", "all"), (r"(?:put|lay|store|leave|place) (.+?) (?:in|into|inside|back into) (?:it|(?:the |a |my )?(.+))", "put"), (r"buy (.+)", "buy"), (r"(?:close|leave|end|bye|goodbye|say goodbye)(?: (?:it|now|the (?:(shop|store)|talk|conversation)))?", "leave"), (r"(?:close|shut) (.+)", "close"),
    (r"(?:go|walk|travel) (?:to|into|in|through|down to|up to|back to) (.+)", "go"), (r"(?:leave|exit) (.+)", "nowhere"),
    (r"(?:attack|fight|kill|slay|defeat|smash|bash|break|destroy) (?:with |against )?(.+)", "fight"), (r"(?:lose|die|fall) (?:the fight |a fight )?(?:to|against|with|by) (.+)", "lose"), (r"((?:sell|cast|rest|sleep|equip|wear|wield|drop|give|steal|pickpocket|disarm|sneak|jump|follow)\b.*)", "unplayed"),
    (r"(?:look at|examine|inspect) (.+)", "look"),
    (r"(?:get|find|fetch|collect|gather) (all |every |each |\d+ )?(.+)", "get"), (r"(?:step|walk|run) (?:on|onto|over) (.+)", "step"), (r"take (.+)", "take"), (r"loot (.+)", "loot"), (r"(?:open|search|look in|look into|use|click|click on|pull|push|unlock|read|try|touch|pick up) (.+)", "use"))
KINDS = {"talk": ("creature",), "step": ("trigger", "encounter"), "use": ("placeable", "door", "creature", "item"), "take": ("item",), "fight": ("creature", "placeable", "door")}
KINDS["lose"] = ("creature",)
KINDS["go"] = KINDS["use"] + KINDS["step"] + ("waypoint",)
AROUND = 12  # so many of what is there are named
ALL = re.compile(r"(?:everyone|everybody|(?:the )?(?:enemies|foes|monsters))|(?:all|every|each)(?: (?:of )?(?:the |these |those )?(?P<who>.+))?", re.I)
ENEMIES = re.compile(r"them|enem(?:y|ies)|foes?|monsters?", re.I)
MOST_TIMES = 30  # with one step


class Undone(ValueError):
    """A step can't be done, and why"""


def parts(words):
    """[(where a step begins, where it ends)]. What stands in quotes is one"""
    masked, out, at = QUOTED.sub(lambda hit: "_" * len(hit[0]), words), [], 0
    for hit in PARTS.finditer(masked):
        out.append((at, hit.start()))
        at = hit.end()
    return [(begin, end) for begin, end in (*out, (at, len(words))) if words[begin:end].strip(" .!\"'")]


def bare(words):
    """A step without what stands around it. Quotes stay if they belong to it"""
    words = words.strip(" .!")
    return words if QUOTED.search(words) else words.strip("\"'")


def unquoted(words):
    return words.strip().strip(QUOTE).strip()


def understood(step):
    """-> (what is done, [the words that it is about])"""
    return next(((does, [*hit.groups()]) for words, does in DEEDS if does != "begin" and (hit := re.fullmatch(words, step, re.I | re.S))), ("answers_or_uses", [step]))


def fitting(words, names):
    """Which of these names is meant: the whole of one before whole words in one -> its place, or None. "no" is no part of "I know" """
    said, names = plain(words), [plain(one) for one in names]
    if not said:
        return None
    if said in names:
        return names.index(said)
    return next((n for n, one in enumerate(names) if re.search(rf"(?<!\w){re.escape(said)}(?!\w)", one)), None)


def meant(words, one):
    """Whether somebody or something is called so, or one of several: "goblins", "wolf pelts" """
    return any(fitting(said, [one.name, one.tag]) is not None for said in dict.fromkeys((words, re.sub(r"ves$", "f", plain(words)), re.sub(r"(?<=[^s])s$", "", plain(words)))))


def along(way):
    """The spots on a way, every SPACE meters from its beginning"""
    yield way[0][:2]
    for (x1, y1), (x2, y2) in zip(way, way[1:]):
        many = max(1, math.ceil(math.dist((x1, y1), (x2, y2)) / SPACE))
        for n in range(1, many + 1):
            yield x1 + (x2 - x1) * n / many, y1 + (y2 - y1) * n / many


def called(one):
    return one.name or one.tag or one.resref


class Steps:
    """One who plays from words. way(area, from, to): the spots at which one turns on the way there, nothing if no way leads there, or None if nobody can tell. name: of the game, for several can go on side by side"""
    def __init__(self, files, find, way=None, name=NAME):
        self.files, self.find, self.way, self.name, self.now = files, find, way, name, None
        self.answers, self.lines, self.known, self.vain, self.said = {}, [], {}, False, ""

    # ---- where all of it stands ----------------------------------------------------------------------------------
    def kept(self):
        return playthrough.GAMES.get(self.name)

    @property
    def world(self):
        return self.kept().game.world

    def deed(self, *what):
        """Does it -> what the page would get"""
        kept = self.kept()
        self.now = playthrough.played(self.files, self.find, {"id": self.name, "at": len(kept.deeds) if kept else 0, "deeds": [list(what)] if what else [], "what if": self.answers})
        return self.now

    def begins(self, area=""):
        """At the start of the module, or in this area: before one of its doors"""
        root = playthrough.fields_in(bytes(self.files["module.ifo"])) if "module.ifo" in self.files else {}
        first = str(root.get("Mod_Entry_Area") or "").lower()
        place, turn = [float(root.get(f"Mod_Entry_{axis}", 0) or 0) for axis in "XYZ"], 0.0
        code = self.areas(area)[0] if area else first if f"{first}.git" in self.files else next((name[:-4] for name in sorted(self.files) if name.endswith(".git")), "")
        if not code:
            raise Undone("the module has no area yet")
        if not area and code != first:
            self.lines.append(f"  WRONG: {f'players begin in the area {first}, and that is not there' if first else 'nothing says where players begin'}, so in the game nobody gets into this module. Here it begins in {self.titles()[code]}")
        if code != first:
            rows = playthrough.rows_in(bytes(self.files[f"{code}.git"]))
            one = next((row for kind in ("waypoint", "door", "creature", "placeable") for key, row in rows.items() if key.startswith(kind)), {})
            place = [float(one.get(f"{axis}Position", one.get(axis, 0)) or 0) for axis in "XYZ"]
        playthrough.GAMES.pop(self.name, None)
        self.deed("begins", code, *place, turn)

    def titles(self):
        return {name[:-4]: str(playthrough.spoken(playthrough.fields_in(bytes(self.files[name])).get("Name")) or "") or name[:-4] for name in sorted(self.files) if name.endswith(".are")}

    def areas(self, words, whole=False):
        """The codes of all areas that are called so. whole: only by the whole name"""
        said, titles = plain(words), self.titles()
        found = [code for code, title in titles.items() if said in (plain(title), code)]
        found = found or [] if whole else found or [code for code, title in titles.items() if fitting(said, [title, code]) is not None]
        if not found and not whole:
            raise Undone(f'there is no area "{said}". There are: {", ".join(titles.values())}')
        return found

    # ---- who is meant --------------------------------------------------------------------------------------------
    def those(self, kinds, dead=None):
        """[(how far, its key, one)] of what is there and not gone, the nearest first. dead: only those who are, or only those who aren't"""
        world, you = self.world, self.world.player
        every = [*((key, one) for key, one in world.places.items()), *((world.key(one), one) for one in world.came)]
        return sorted((((one.at[0] - you.at[0]) ** 2 + (one.at[1] - you.at[1]) ** 2) ** 0.5, key, one) for key, one in every if one.area is you.area and one.kind in kinds and (not one.gone or one.dead and one.items) and dead in (None, bool(one.dead)) and not isinstance(one.at, str))

    def named(self, words, kinds, whole=False, dead=None):
        """[(key, one)] of all here that are called so: by the whole name before a part of it, the nearest first"""
        said, there = plain(words), self.those(kinds, dead)
        for fits in (lambda name: name == said, *(() if whole else (lambda name: fitting(said, [name]) is not None, lambda name: said in name))):
            if said and (found := [(key, one) for _, key, one in there if any(fits(name) for name in {plain(one.name), one.tag.lower(), one.resref.lower()} if name)]):
                return found
        return []

    def one(self, words, kinds, dead=None):
        """Who is meant -> (its key, it, where one stands before it): of several with one name the nearest to which a way leads"""
        found = self.named(words, kinds, dead=dead)
        if not found:
            if any(fitting(words, [item.name, item.tag]) is not None for item in self.world.player.items if not item.gone):
                raise Undone(f'"{plain(words)}" is in the bag, and that can only be done with what is here')
            raise Undone(f'nobody and nothing here is called "{words.strip(QUOTE)}". {self.around(kinds)}')
        why = ""
        for key, one in found:
            try:
                self.reach(key, one)
            except Undone as err:
                why = why or str(err)
                continue
            others = [other for _, other in found if other is not one and called(other) == called(one)]
            if others:
                tags = [*dict.fromkeys(other.tag for other in others if other.tag and other.tag != one.tag)]
                self.lines.append(f"  (one of {len(others) + 1}, the nearest to which a way leads{f'. The tags of the others: {', '.join(tags[:6])}' if tags else ''})")
            return key, one
        raise Undone(why)

    def around(self, kinds=("creature", "door", "placeable", "item", "trigger")):
        usable = [one for _, _, one in self.those(kinds) if one.kind != "placeable" or int(self.world.row(one).get("Useable", 0) or 0)]
        names = [*dict.fromkeys(f"{called(one)} ({one.kind})" for one in usable)]
        more = f" and {len(names) - AROUND} more" if len(names) > AROUND else ""
        return f"There is: {', '.join(names[:AROUND])}{more}" if names else "There is nobody and nothing of that kind here"

    def place(self, one):
        """Where somebody stands who is there. A trigger is meant in its middle"""
        corners = outlines.of(self.world.row(one)) if one.kind in KINDS["step"] else []
        return (*outlines.middle(corners), one.at[2]) if len(corners) > 2 else tuple(float(value) for value in one.at)

    def reach(self, key, one):
        """-> the spots on the way there, [] if nobody can tell. Undone if no way leads there"""
        you, goal = self.world.player, self.place(one)
        shut = tuple((float(its.at[0]), float(its.at[1])) for its in self.locked(key, one))
        way = self.asked(one, you.at, goal, shut)
        if way is not None and not way:
            if shut and (free := self.asked(one, you.at, goal, ())):  # the way is there, and a locked door stands in it
                door = min(self.locked(key, one), key=lambda its: min(math.dist(spot, its.at[:2]) for spot in along(free)))
                raise Undone(f"{called(door)} is locked, and the way to {called(one)} leads through it")
            raise Undone(f"no way leads from {you.at[0]:.0f}, {you.at[1]:.0f} to {called(one)} at {goal[0]:.0f}, {goal[1]:.0f}. area_map shows the walls")
        return way if isinstance(way, list) else []

    def locked(self, key, one):
        """The locked doors of its area, but for the one that they go to"""
        return [its for place, its in self.world.places.items() if its.area is one.area and its.kind == "door" and place != key and not its.gone and self.world.is_so(its, "locked")]

    def asked(self, one, start, goal, shut):
        """What self.way says, each question once: whoever is chosen from several was asked for before. None if nobody can tell"""
        asks = (one.area.resref, tuple(start[:2]), goal[:2]) if self.way and one.area else None
        if not asks:
            return None
        if (kept := (*asks, shut)) not in self.known:
            self.known[kept] = self.way(*asks, *((shut,) if shut else ()))
        return self.known[kept]

    def walks(self, key, one):
        """Goes there. Whatever they step on happens on the way, as it does to a player"""
        world, area = self.world, self.world.player.area
        way = self.reach(key, one)
        grounds = [(its, there, corners) for its, there in world.places.items() if there.area is area and there.kind in KINDS["step"] and its != key and len(corners := outlines.of(world.row(there))) > 2] if len(way) > 1 else []
        within = {its for its, _, corners in grounds if outlines.holds(corners, *way[0][:2])}
        for (x1, y1), (x2, y2) in zip(way, way[1:]):
            many = max(1, math.ceil(math.dist((x1, y1), (x2, y2)) / SPACE))
            for n in range(1, many + 1):
                x, y = x1 + (x2 - x1) * n / many, y1 + (y2 - y1) * n / many
                for its, there, corners in grounds:
                    if bool(outlines.holds(corners, x, y)) == (its in within) or there.gone:
                        continue
                    within ^= {its}
                    if its not in within and there.kind != "trigger":
                        continue
                    self.deed("steps" if its in within else "leaves", its, x, y, 0.0)
                    if its in within or self.now["lines"]:
                        self.lines.append(f"  (on the way {'onto' if its in within else 'off'} {called(there)}, at {x:.0f}, {y:.0f})")
                        self.told()
                    if self.now["area"] != area.resref or self.now["went"] is not None:
                        raise Undone(f"on the way to {called(one)} one steps on {called(there)}, and that leads to {self.now['title']}, {self.now['at'][0]:.0f}, {self.now['at'][1]:.0f}")
                    if self.now["talk"]:
                        raise Undone(f"on the way to {called(one)} one steps on {called(there)}, and {self.now['talk']['who']} begins to talk. Answer, and go on from there")
        if len(way) > 1 and one.kind == "door" and self.world.is_so(one, "locked") and (before := [spot for spot in along(way) if math.dist(spot, one.at[:2]) > ways.DOORWAY_SHUT]):
            return [*before[-1], one.at[2]]  # in front of it: in the doorway nobody could tell on which side they are
        return [*self.place(one)]

    def on(self, deed, key, one, **more):
        self.deed(deed, key, *self.walks(key, one), *more.values())

    # ---- the steps -----------------------------------------------------------------------------------------------
    def talk(self, words):
        """To somebody, or to a thing that has something to say, such as a sign"""
        if not self.named(words, KINDS["talk"]) and self.named(words, ("placeable", "door")):
            return self.use(words)
        self.on("uses", *self.one(words, KINDS["talk"]))

    def carried(self, words):
        """The place of what is called so in the bag, or None"""
        return fitting(words, [name for name, _ in self.now["items"]])

    def look(self, words):
        """What stands on something: in the bag, or here"""
        n = self.carried(words)
        about = self.now["uses"][n][1] if n is not None else self.world.about(self.one(words, KINDS["use"])[1])
        self.lines.append(f"  It says: {' '.join(about.split())}" if about.strip() else "  Nothing stands on it.")

    def use(self, words):
        """Something here, or else something of the bag, on themselves or on somebody"""
        here = self.named(words, KINDS["use"])
        for what, on in [] if here else [(words, "")] + [(words[:hit.start()], words[hit.end():]) for hit in re.finditer(r"\s+(?:on|at|with)\s+", words, re.I)]:
            if (n := self.carried(what)) is None:
                continue
            if not on or self.now["uses"][n][0] != "other":
                return self.deed("employs", n)
            if re.fullmatch(r"(?:the |this )?(?:ground|floor|spot|place)|here", on, re.I):
                return self.deed("employs", n)
            if re.fullmatch(r"(?:my|your|them|one)sel(?:f|ves)|me", on, re.I):
                return self.deed("employs", n, playthrough.YOURSELF)
            key, one = self.one(on, KINDS["use"])
            self.walks(key, one)
            return self.deed("employs", n, key)
        return self.touch(*self.one(words, KINDS["use"]))

    def touch(self, key, one):
        if one.kind == "placeable" and (int((row := self.world.row(one)).get("Static", 0) or 0) or not int(row.get("Useable", 0) or 0)):
            raise Undone(f"{called(one)} can't be used: {'it is Static' if int(row.get('Static', 0) or 0) else 'its Useable is off'}")
        self.on("uses", key, one)

    def fight(self, words):
        """They win. With words such as "all enemies" one after the other, the nearest first"""
        if self.answers_now(self.said):
            return self.say(self.said)
        every, area = ALL.fullmatch(words), self.world.player.area
        if not every or self.named(words, KINDS["fight"], whole=True):
            return self.on("fights", *self.one(words, KINDS["fight"], dead=False), won=True)
        who = "" if ENEMIES.fullmatch(every["who"] or "them") else every["who"]
        foes = [row for row in self.those(("creature",), dead=False) if (meant(who, row[2]) if who else row[1] in self.kept().game.foes())]
        if not foes:
            raise Undone(f"""{f'nobody here is called "{who}"' if who else 'nobody here is an enemy'}. {self.around(('creature',))}""")
        for _, key, one in foes[:MOST_TIMES]:
            if one.gone or one.dead or self.world.player.area is not area:
                continue
            self.on("fights", key, one, won=True)
            self.told()
        return None

    def lose(self, words):
        """They die, and what the module does then happens"""
        if self.answers_now(self.said):
            return self.say(self.said)
        return self.on("fights", *self.one(words, KINDS["lose"], dead=False), won=False)

    def answers_now(self, words):
        """Whether these words are one of the answers that they can give just now"""
        return plain(words) in [plain(one["words"]) for one in (self.now.get("talk") or {}).get("open", [])]

    def loot(self, words):
        """Opens it and takes all that is in it. Of several with one name a dead one is meant"""
        dead = [one for one in self.world.everyone.values() if one.dead and one.area is self.world.player.area and fitting(plain(words), [one.name, one.tag]) is not None]
        if left := next(((self.world.key(one), one) for one in dead if any(not item.gone for item in one.items)), None):
            self.on("uses", *left)
        elif dead and not self.named(words, KINDS["use"], dead=False):
            raise Undone(f"{called(dead[0])} has left nothing behind. What the dead carried stays only if it is droppable")
        else:
            self.use(words)
        if (self.now.get("holds") or {}).get("items"):
            self.told()
            self.all()

    def get(self, every, words):
        """Wherever it is here: on the ground, in a chest, or with an enemy, whom they beat for it. every: all of these that there are, or so many"""
        if self.answers_now(self.said):
            return self.say(self.said)
        many = 1 if not every else int(every) if every.strip().isdigit() else None
        area, got = self.world.player.area, 0  # what they have taken, and not what they hold: a script of the module may take it away at once
        for _ in range(MOST_TIMES):
            why, some = self.gets(words, many and many - got)
            got += some
            if why and not got:
                raise Undone(why)
            self.told()
            if why or many and got >= many or not some or self.now["talk"] or self.world.player.area is not area:
                break
        if many and got < many:
            self.lines.append(f"  (there are only {got} of them here)")
        return None

    def gets(self, words, most=None):
        """Some of them, where the nearest are. most: no more than so many -> why not, or nothing, and how many were taken"""
        why = f'nothing here is called "{plain(words)}", and nobody here has such a thing'
        for _, key, one in self.those(("item", "placeable", "creature")):
            if not (meant(words, one) if one.kind == "item" else any(meant(words, item) and not item.gone for item in self.world.stock(one))):
                continue
            if one.kind == "creature" and not one.dead and not self.world.is_foe(one):
                why = f"{called(one)} has it, and is no enemy"
                continue
            try:
                if one.kind == "creature" and not one.dead:
                    self.on("fights", key, one, won=True)
                    self.told()
                    if one.gone or not one.dead:
                        why = f"{called(one)} has it, and isn't dead"
                        continue
                    if not any(meant(words, item) and not item.gone for item in one.items):
                        why = f"{called(one)} had it, and the dead keep what isn't droppable"
                        continue
                self.touch(key, one)
            except Undone as err:
                why = str(err)
                continue
            if one.kind == "item":
                return "", 0 if one.area else getattr(one, "many", 1)
            if not self.now["holds"]:
                self.told()
                why = f"{called(one)} has it, and doesn't open"
                continue
            self.told()
            many, some = [(n, item) for n, item in enumerate(item for item in one.items if not item.gone) if meant(words, item)][:most], 0
            for n, item in reversed(many):
                self.deed("takes", n)
                self.told()
                some += 0 if item in one.items else getattr(item, "many", 1)
            return "", some
        return why, 0

    def close(self, words):
        """A door, or what is open just now"""
        doors = self.named(words, ("door",))
        if not doors or self.now.get("holds") and fitting(words, [self.now["holds"]["name"]]) is not None:
            return self.leave() if self.now.get("holds") or self.now.get("shop") else self.lines.append("  (that wasn't open)")
        key, one = self.one(words, ("door",))
        if not self.world.is_so(one, "open"):
            return self.lines.append("  (it is closed already)")
        self.on("uses", key, one)

    def nowhere(self, words):
        raise Undone(f'say where to: "go to AREA". To leave {plain(words)} is no place')

    def unplayed(self, words):
        if self.named(words, KINDS["use"], whole=True):  # a door that is called "Rest room"
            return self.use(words)
        raise Undone(f'"{words.split()[0].lower()}" isn\'t played here, only talks, scripts, doors, chests, shops and ways. For the rest the game is there')

    def gold(self, *_):
        raise Undone('the gold or the level with which one begins is said first: "play: at level 5, with 500 gold, ..."')

    def step(self, words):
        self.on("steps", *self.one(words, KINDS["step"]))

    def number(self, words):
        shown = (self.now.get("talk") or {}).get("open", [])
        if not self.now.get("talk"):
            raise Undone(f"nobody is asking anything, so there is no answer {words}" + (f'. The shop is open: "buy {words}" buys what stands there at this place' if self.now.get("shop") else ""))
        if not 0 < int(words) <= len(shown):
            raise Undone(f"there is no answer {words}, only {len(shown)}")
        self.deed("says", shown[int(words) - 1]["way"])

    def quits(self):
        self.deed("quits")

    def loud(self, how, words):
        self.deed("chats", unquoted(words), how.upper())

    def say(self, words):
        """An answer where somebody waits for one. Else it is typed for all to read, if the module has a script that hears it"""
        if not self.now.get("talk") and str(playthrough.fields_in(bytes(self.files["module.ifo"])).get("Mod_OnPlrChat") or "" if "module.ifo" in self.files else ""):
            return self.deed("chats", unquoted(words))
        shown = (self.now.get("talk") or {}).get("open", [])
        n = fitting(words, [one["words"] for one in shown])
        if n is None:
            raise Undone(f'"{plain(words)}" is none of the answers that one can give now')
        if plain(shown[n]["words"]) != plain(words):
            self.lines.append(f"  (the answer: {shown[n]['words']})")
        self.deed("says", shown[n]["way"])

    def answers_or_uses(self, words):
        """A step that says nothing of what is done: an answer if somebody waits for one, else the name of something"""
        if fitting(words, [one["words"] for one in (self.now.get("talk") or {}).get("open", [])]) is not None:
            return self.say(words)
        return self.use(words)

    def all(self, *_):
        if not self.now.get("holds"):
            raise Undone("nothing is open from which one could take something")
        self.deed("takes", None)

    def take(self, words):
        holds = self.now.get("holds")
        if not holds or fitting(words, [name for name, _ in holds["items"]]) is None and self.named(words, KINDS["take"]):
            return self.on("uses", *self.one(words, KINDS["take"]))
        n = fitting(words, [name for name, _ in holds["items"]])
        if n is None:
            raise Undone(f'there is no "{plain(words)}" in it, only: {", ".join(name for name, _ in holds["items"]) or "nothing"}')
        self.deed("takes", n)

    def put(self, words, into=None):
        """A thing of the bag into the chest that is open, or into one that is opened for it"""
        if into and not (self.now.get("holds") and fitting(into, [self.now["holds"]["name"]]) is not None):
            self.use(into)
        holds, bag = self.now.get("holds"), [name for name, *_ in self.now["items"]]
        if not holds or not holds["takes"]:
            raise Undone("no chest is open into which one could put something")
        if (n := self.carried(words)) is None:
            raise Undone(f'there is no "{plain(words)}" in the bag, only: {", ".join(bag) or "nothing"}')
        self.deed("puts", n)

    def buy(self, words):
        shop, said = self.now.get("shop"), plain(words)
        if not shop:
            raise Undone("no shop is open")
        n = int(said) - 1 if said.isdigit() else fitting(words, [name for name, _ in shop["goods"]])
        if n is None or not 0 <= n < len(shop["goods"]):
            raise Undone(f'the shop has no "{said}", only: {", ".join(name for name, _ in shop["goods"]) or "nothing"}')
        self.deed("buys", n)

    def wait(self, many=None, of=None):
        """Time goes by, and what scripts have put off happens"""
        size = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "ten": 10, "half a": 0.5, "half an": 0.5}.get((many or "").lower()) or float(many or 0)
        self.deed("waits", size * (60 if (of or "").lower().startswith("m") else 1) if size else 60)

    def leave(self, shop=None):
        """shop: the word for it, if that is what they leave. A talk beside it goes on then"""
        if not any(self.now.get(one) for one in ("talk", "holds", "shop")):
            return self.lines.append("  (nothing was open, and nobody was talking any more)")
        if shop and self.now.get("shop"):
            return self.deed("closes")
        self.deed("ends" if self.now.get("talk") else "closes")

    def go(self, words):
        """Into another area, through as many doors as it takes, or to somebody or something here. A whole name counts before a part of one"""
        areas = self.areas(words, whole=True)
        if not areas and not self.named(words, KINDS["go"], whole=True):
            try:
                areas = self.areas(words)
            except Undone:
                pass
        if areas:
            return self.travels(areas)
        key, one = self.one(words, KINDS["go"])
        if one.kind in ("door", "trigger"):
            return self.on("steps" if one.kind == "trigger" else "uses", key, one)
        self.world.player.at = tuple(self.walks(key, one))
        return None

    def ways(self):
        """({area: [(a door or a way out in it, the area behind it)]}, {area: the areas through which one comes there}) from where they are"""
        world, there, leads = self.world, leadsto.places(self.files), {}
        for key, (area, _, kind, _) in there.items():
            one = world.places.get(key)
            goal = world.everyone.get(world.targets.get(one.number)) if one else None  # a script has given it another one
            others = [goal.area.resref] if goal and goal.area else [there[other][0] for other in leadsto.other_side(key, there)[:1]] if kind != "waypoint" else []
            leads.setdefault(area, []).extend((key, other) for other in others if other != area)
        out, todo = {world.player.area.resref: []}, [world.player.area.resref]
        for area in todo:
            for _, other in leads.get(area, ()):
                if other not in out:
                    out[other] = [*out[area], other]
                    todo.append(other)
        return leads, out

    def travels(self, areas):
        """areas: the codes of all that are meant, of which it takes the nearest"""
        titles, (leads, comes) = self.titles(), self.ways()
        goal = min((one for one in areas if one in comes), key=lambda one: len(comes[one]), default=None)
        if goal is None:
            raise Undone(f'no door and no way out leads to {" or to ".join(titles[one] for one in areas[:4])} from here. From here one comes to: {", ".join(titles.get(one, one) for one in comes if comes[one]) or "nowhere"}')
        if len(areas) > 1:
            self.lines.append(f"  (to {titles[goal]}, the nearest of {len(areas)} areas with these words)")
        if not comes[goal]:
            self.lines.append("  (they are there already)")
        for next_ in comes[goal]:
            here, why = self.world.player.area.resref, []
            for key in [key for key, other in leads[here] if other == next_]:
                one = self.world.places[key]
                try:
                    self.on("steps" if one.kind == "trigger" else "uses", key, one)
                except Undone as err:
                    if self.world.player.area.resref != here:
                        raise
                    why.append(str(err))
                    continue
                if self.now["area"] != here:
                    break
                self.told()
                why.append(f"{called(one)} doesn't lead there now")
            self.vain = False  # another door has led them there
            if self.now["area"] != next_:
                raise Undone("; ".join(why) if self.now["area"] == here else f"one comes to {self.now['title']} instead")
            if next_ != goal:
                self.told()

    def belongs(self, text, todo):
        """How many of the parts are one step, for a name or an answer can have a comma in it. Most often one"""
        for many in range(min(JOINED, len(todo)), 1, -1):
            does, given = understood(bare(text[todo[0][0]:todo[many - 1][1]]))
            names = [one["words"] for one in (self.now.get("talk") or {}).get("open", [])] if does in ("say", "answers_or_uses") else []
            names += [name for what, its in (("take", "holds"), ("buy", "shop")) if does == what and self.now.get(its) for name, _ in self.now[its].get("items") or self.now[its].get("goods") or ()]
            if plain(given[0] if given else "") in map(plain, names) or does == "go" and self.areas(given[0], whole=True):
                return many
            if does in ("talk", "use", "step", "take", "loot", "go", "close", "answers_or_uses") and self.named(given[0], KINDS.get(does, KINDS["use"]), whole=True):
                return many
        return 1

    # ---- telling -------------------------------------------------------------------------------------------------
    def told(self):
        """What came of the last deed, once"""
        now = self.now
        if now.get("told"):
            return
        now["told"] = True
        self.vain = self.vain or any(kind == "no" for _, _, kind in now["lines"])
        blow = (now["fight"] or {}).get("at", 0)  # how long it takes in the picture is nothing to tell
        for at, words, kind in now["lines"]:
            at = at - blow if at >= blow else at
            self.lines.append(f"  {'WRONG: ' if kind == 'wrong' else '(unseen) ' if kind in ('note', 'call', 'light') else ''}{f'after {at:g} s: ' if at >= 0.1 else ''}{words}")
        if now["wrong"]:
            self.lines.append(f"  WRONG: {now['wrong']}")
        if talk := now["talk"]:
            self.lines.append(f"  {(talk['says'] or {}).get('who') or talk['who']}: {(talk['says'] or {}).get('words') or '...'}")
            self.lines += [f"    {n} {one['words'] or 'Continue'}" for n, one in enumerate(talk["open"], 1)]
            self.lines += [f"    (hidden: \"{one['words']}\", for {one['when']} says no)" for one in self.kept().game.scene.open if not one["shown"]]
        for what, name in (("holds", "In it"), ("shop", "For sale")):
            if its := now[what]:
                rows = its.get("items") or its.get("goods") or []
                self.lines.append(f"  {name}: {', '.join(f'{one} for {many} gold' if what == 'shop' else f'{one} ({many})' if many > 1 else one for one, many in rows) or 'nothing'}")

    def stands(self):
        now, asked = self.now, [one for one in self.now["asked"]]
        out = [f"Now: in {now['title'] or now['area']} with {now['gold']} gold" + (f" and {now['xp']} experience" if now["xp"] else "") + f". Bag: {', '.join(f'{name} ({many})' if many > 1 else name for name, many in now['items']) or 'empty'}."]
        out += [f"Journal: {name}{' (done)' if over else ''}: {words}" for name, words, over in now["quests"]]
        if now.get("more") is not None:
            out.append(f"More comes, the next in {now['more']:g} s: \"play on: wait 30 seconds\", or let them do something meanwhile.")
        if asked:
            out.append("Taken for granted: " + "; ".join(f"{one['words']} {({0: 'no', 1: 'yes'}.get(one['now'], one['now'])) if one['kind'] == 'yes' else one['now']}" for one in asked[:10]) + ".")
        return out


def plain(words):
    """As one compares names: without color, capitals and what stands before them"""
    return THE.sub("", re.sub(r"<[^<>]*>", "", str(words or ""))).strip(" .!?\"'").lower()


def told(files, find, words, way=None, name=NAME):
    """For compiler.PLAYS. words: "play: talk to Hulda, 1", or "play on: ..." for more steps in the same game -> what happens, line by line"""
    asked = BEGINS.fullmatch(words.strip())
    text, me = asked[2], Steps(files, find, way, name)
    todo = parts(text)
    first = lambda: bare(text[slice(*todo[0])]) if todo else ""
    try:
        if asked[1]:
            if not me.kept():
                return 'NOT DONE: no game is going on. Begin with "play: ..."'
            me.answers = me.kept().answers
            me.deed()
        else:
            where = None
            while todo:
                if said := next(((int(hit[1]), asked) for form, asked in FIRST if (hit := re.fullmatch(form, first(), re.I))), None):
                    me.answers[playthrough.key_of(said[1])] = said[0]
                elif where is None and (hit := re.fullmatch(BEGIN, first(), re.I)):  # "in the hall, with 500 gold"
                    where = hit[1]
                else:
                    break
                todo.pop(0)
            me.begins(where or "")
            me.lines.insert(0, f"Begins in {me.now['title'] or me.now['area']}")
            me.told()
        if not todo:
            me.lines.append(me.around() + '. Say what they do: "play: talk to NAME, 1, open NAME, take all, go to AREA"')
    except Undone as err:
        return f"NOT DONE: {err}"
    n, vain = 0, []
    while todo:
        many = me.belongs(text, todo)
        step, n = bare(text[todo[0][0]:todo[many - 1][1]]), n + 1
        del todo[:many]
        me.lines.append(f"{n}. {step}")
        does, given = understood(step)
        me.vain, me.said = False, step
        try:
            got = me.now
            getattr(me, does)(*given)
            if me.now is not got:
                me.told()
        except Undone as err:
            return "\n".join([f"NOT DONE, step {n} of {n + len(todo)}: {err}.", *me.lines, *me.stands()])
        vain += [str(n)] if me.vain else []
    wrong = sum("WRONG: " in line for line in me.lines)
    these = "it" if n == 1 else f"step {vain[0]}" if len(vain) == 1 else f"the steps {', '.join(vain[:-1])} and {vain[-1]}" if vain else ""
    but = [f"{these} came to nothing"] if vain else []
    but += [f"look at the {'line' if wrong == 1 else f'{wrong} lines'} with WRONG"] if wrong else []
    return "\n".join([f"PLAYED{f', all {n} steps' if n > 1 else ''}{', but ' if but else ''}{', and '.join(but)}.", *me.lines, *me.stands()])
