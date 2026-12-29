"""An agent plays what it has built, in words: "play: talk to Hulda, 1, open the chest, take all, go to Smugglers Cave". Each step becomes a deed of playthrough.py, and what comes of it is told line by line. So an
agent finds out by itself whether a quest comes to its end, before a person walks into it. Nothing is written into the module, and no window is needed.

Whoever builds the module knows it by names, so names are enough: of a person, a thing, a tag, an area. A step that can't be done says why, and what there is instead."""
import re

import leadsto
import playthrough

NAME = "agent"  # its game goes on with "play on: ..."
BEGINS = re.compile(r"play( on)?\s*(?:[:>,]\s*|$)(.*)", re.I | re.S)
PARTS = re.compile(r"\s*(?:[;,\n]|->|>|\bthen\b)\s*", re.I)
THE = re.compile(r"^(?:the|a|an|my|his|her|their)\s+", re.I)
DEEDS = (  # what a step says -> what is done. The first that fits counts
    (r"with (\d+) gold", "gold"), (r"(?:begin|start|be|stand)? ?(?:in|at) (.+)", "begin"), (r"(?:talk|speak) (?:to|with) (.+)", "talk"), (r"(?:say |answer )?(\d+)", "number"), (r"(?:say|answer) (.+)", "say"),
    (r"(?:take|loot) (?:all|everything)(?: .+)?", "all"), (r"buy (.+)", "buy"), (r"(?:close|leave|end|bye|goodbye|say goodbye)(?: .+)?", "leave"), (r"(?:go|walk|travel) (?:to|into|in|through|down to|up to|back to) (.+)", "go"),
    (r"(?:step|walk|run) (?:on|onto|over) (.+)", "step"), (r"take (.+)", "take"), (r"(?:open|use|click|click on|pull|push|unlock|read|try|touch|pick up) (.+)", "use"))
KINDS = {"talk": ("creature",), "step": ("trigger", "encounter"), "use": ("placeable", "door", "creature", "item")}
AROUND = 12  # so many of what is there are named


class Undone(ValueError):
    """A step can't be done, and why"""


def split(words):
    return [one for part in PARTS.split(words) if (one := part.strip(" .!\"'"))]


def called(one):
    return one.name or one.tag or one.resref


class Steps:
    """One who plays from words. way(area, from, to): whether one can walk there, or None if nobody can tell"""
    def __init__(self, files, find, way=None):
        self.files, self.find, self.way, self.now = files, find, way, None
        self.answers, self.lines = {}, []

    # ---- where all of it stands ----------------------------------------------------------------------------------
    def kept(self):
        return playthrough.GAMES.get(NAME)

    @property
    def world(self):
        return self.kept().game.world

    def deed(self, *what):
        """Does it -> what the page would get"""
        kept = self.kept()
        self.now = playthrough.played(self.files, self.find, {"id": NAME, "at": len(kept.deeds) if kept else 0, "deeds": [list(what)] if what else [], "what if": self.answers})
        return self.now

    def begins(self, area=""):
        """At the start of the module, or in this area: before one of its doors"""
        root = playthrough.fields_in(bytes(self.files["module.ifo"])) if "module.ifo" in self.files else {}
        first = str(root.get("Mod_Entry_Area") or "").lower()
        place, turn = [float(root.get(f"Mod_Entry_{axis}", 0) or 0) for axis in "XYZ"], 0.0
        code = self.area(area) if area else first if f"{first}.git" in self.files else next((name[:-4] for name in sorted(self.files) if name.endswith(".git")), "")
        if not code:
            raise Undone("the module has no area yet")
        if code != first:
            rows = playthrough.rows_in(bytes(self.files[f"{code}.git"]))
            one = next((row for kind in ("waypoint", "door", "creature", "placeable") for key, row in rows.items() if key.startswith(kind)), {})
            place = [float(one.get(f"{axis}Position", one.get(axis, 0)) or 0) for axis in "XYZ"]
        playthrough.GAMES.pop(NAME, None)
        self.deed("begins", code, *place, turn)

    def area(self, words):
        words = plain(words)
        titles = {name[:-4]: str(playthrough.spoken(playthrough.fields_in(bytes(self.files[name])).get("Name")) or "") for name in sorted(self.files) if name.endswith(".are")}
        for fits in (lambda one: one == words, lambda one: words in one):
            if found := [code for code, title in titles.items() if fits(plain(title)) or fits(code)]:
                return found[0]
        raise Undone(f'there is no area "{words}". There are: {", ".join(title or code for code, title in titles.items())}')

    # ---- who is meant --------------------------------------------------------------------------------------------
    def those(self, kinds):
        """[(how far, its key, one)] of what is there and not gone, the nearest first"""
        world, you = self.world, self.world.player
        every = [*((key, one) for key, one in world.places.items()), *((world.key(one), one) for one in world.came)]
        return sorted((((one.at[0] - you.at[0]) ** 2 + (one.at[1] - you.at[1]) ** 2) ** 0.5, key, one) for key, one in every if one.area is you.area and one.kind in kinds and not one.gone and not isinstance(one.at, str))

    def one(self, words, kinds):
        """Who is called so: by the whole name before a part of it, and the nearest of several -> its key"""
        said, there = plain(words), self.those(kinds)
        for fits in (lambda name: name == said, lambda name: re.search(rf"\b{re.escape(said)}\b", name), lambda name: said in name):
            if found := [(key, one) for _, key, one in there if any(fits(name) for name in {plain(one.name), one.tag.lower(), one.resref.lower()} if name)]:
                break
        else:
            raise Undone(f'nobody and nothing here is called "{words}". {self.around(kinds)}')
        if len({called(one) for _, one in found}) < len(found):
            self.lines.append(f"  (the nearest of {len(found)})")
        return found[0]

    def around(self, kinds=("creature", "door", "placeable", "item", "trigger")):
        usable = [one for _, _, one in self.those(kinds) if one.kind != "placeable" or int(self.world.row(one).get("Useable", 0) or 0)]
        names = [*dict.fromkeys(f"{called(one)} ({one.kind})" for one in usable)]
        more = f" and {len(names) - AROUND} more" if len(names) > AROUND else ""
        return f"There is: {', '.join(names[:AROUND])}{more}" if names else "There is nobody and nothing of that kind here"

    def reach(self, key, one):
        """Goes there, if a way leads there"""
        you = self.world.player
        if self.way and one.area and self.way(one.area.resref, tuple(you.at[:2]), tuple(one.at[:2])) is False:
            raise Undone(f"no way leads from {you.at[0]:.0f}, {you.at[1]:.0f} to {called(one)} at {one.at[0]:.0f}, {one.at[1]:.0f}. area_map shows the walls")
        return [float(value) for value in one.at]

    def on(self, deed, key, one):
        self.deed(deed, key, *self.reach(key, one))

    # ---- the steps -----------------------------------------------------------------------------------------------
    def talk(self, words):
        self.on("uses", *self.one(words, KINDS["talk"]))

    def use(self, words):
        self.on("uses", *self.one(words, KINDS["use"]))

    def step(self, words):
        self.on("steps", *self.one(words, KINDS["step"]))

    def number(self, words):
        shown = (self.now.get("talk") or {}).get("open", [])
        if self.now.get("shop"):
            return self.deed("buys", int(words) - 1)
        if not self.now.get("talk"):
            raise Undone(f"nobody is asking anything, so there is no answer {words}")
        if not 0 < int(words) <= len(shown):
            raise Undone(f"there is no answer {words}, only {len(shown)}")
        self.deed("says", shown[int(words) - 1]["way"])

    def say(self, words):
        shown, said = (self.now.get("talk") or {}).get("open", []), plain(words)
        for fits in (lambda one: one == said, lambda one: said in one):
            if found := [one for one in shown if fits(plain(one["words"]))]:
                return self.deed("says", found[0]["way"])
        raise Undone(f'"{words}" is none of the answers that one can give now')

    def answers_or_uses(self, words):
        """A step that says nothing of what is done: an answer if somebody waits for one, else the name of something"""
        said = plain(words)
        if any(said in plain(one["words"]) for one in (self.now.get("talk") or {}).get("open", [])):
            return self.say(words)
        return self.use(words)

    def all(self, *_):
        if not self.now.get("holds"):
            raise Undone("nothing is open from which one could take something")
        self.deed("takes", None)

    def take(self, words):
        holds, said = self.now.get("holds"), plain(words)
        if not holds:
            return self.on("uses", *self.one(words, ("item",)))
        n = next((n for n, (name, _) in enumerate(holds["items"]) if said in plain(name)), None)
        if n is None:
            raise Undone(f'there is no "{words}" in it, only: {", ".join(name for name, _ in holds["items"]) or "nothing"}')
        self.deed("takes", n)

    def buy(self, words):
        shop, said = self.now.get("shop"), plain(words)
        if not shop:
            raise Undone("no shop is open")
        n = int(said) - 1 if said.isdigit() else next((n for n, (name, _) in enumerate(shop["goods"]) if said in plain(name)), None)
        if n is None or not 0 <= n < len(shop["goods"]):
            raise Undone(f'the shop has no "{words}", only: {", ".join(name for name, _ in shop["goods"]) or "nothing"}')
        self.deed("buys", n)

    def leave(self, *_):
        self.deed("ends" if self.now.get("talk") else "closes")

    def go(self, words):
        """Into another area, through as many doors as it takes, or to somebody or something here"""
        try:
            goal = self.area(words)
        except Undone:
            key, one = self.one(words, KINDS["use"] + KINDS["step"] + ("waypoint",))
            if one.kind in ("door", "trigger"):
                return self.on("steps" if one.kind == "trigger" else "uses", key, one)
            self.world.player.at = tuple(self.reach(key, one))
            return None
        here = self.world.player.area.resref
        if goal == here:
            self.lines.append("  (they are there already)")
            return None
        there, ways, todo = leadsto.places(self.files), {here: []}, [here]
        for area in todo:
            for key, (its, _, kind, _) in there.items():
                if its == area and kind != "waypoint" and (leads := leadsto.other_side(key, there)) and (next_ := there[leads[0]][0]) not in ways:
                    ways[next_] = [*ways[area], (key, next_)]
                    todo.append(next_)
        if goal not in ways:
            raise Undone(f'no door and no way out leads there from here. From here one comes to: {", ".join(dict.fromkeys(title for area, title, _, _ in there.values() if area in ways and area != here)) or "nowhere"}')
        for key, next_ in ways[goal]:
            one = self.world.places[key]
            self.on("steps" if one.kind == "trigger" else "uses", key, one)
            if self.now["area"] != next_:
                self.told()
                raise Undone(f"{called(one)} doesn't lead there now")
            if next_ != goal:
                self.told()
        return None

    # ---- telling -------------------------------------------------------------------------------------------------
    def told(self):
        """What came of the last deed"""
        now = self.now
        for at, words, kind in now["lines"]:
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
        if asked:
            out.append("Taken for granted: " + "; ".join(f"{one['words']} {({0: 'no', 1: 'yes'}.get(one['now'], one['now'])) if one['kind'] == 'yes' else one['now']}" for one in asked[:10]) + ".")
        return out


def plain(words):
    """As one compares names: without color, capitals and what stands before them"""
    return THE.sub("", re.sub(r"<[^<>]*>", "", str(words or ""))).strip(" .!?\"'").lower()


def told(files, find, words, way=None):
    """For compiler.PLAYS. words: "play: talk to Hulda, 1", or "play on: ..." for more steps in the same game -> what happens, line by line"""
    asked = BEGINS.fullmatch(words.strip())
    steps, me = split(asked[2]), Steps(files, find, way)
    try:
        while steps and (hit := re.fullmatch(DEEDS[0][0], steps[0], re.I)):
            me.answers[playthrough.key_of(playthrough.PURSE_ASKED)] = int(hit[1])
            steps.pop(0)
        if asked[1]:
            if not me.kept():
                return 'NOT DONE: no game is going on. Begin with "play: ..."'
            me.answers = me.answers or me.kept().answers
            me.deed()
        else:
            hit = steps and re.fullmatch(DEEDS[1][0], steps[0], re.I)
            me.begins(hit[1] if hit else "")
            steps = steps[1:] if hit else steps
            me.lines.append(f"Begins in {me.now['title'] or me.now['area']}")
            me.told()
        if not steps:
            me.lines.append(me.around() + '. Say what they do: "play: talk to NAME, 1, open NAME, take all, go to AREA"')
    except Undone as err:
        return f"NOT DONE: {err}"
    for n, step in enumerate(steps, 1):
        me.lines.append(f"{n}. {step}")
        does, given = next(((does, hit.groups()) for words_, does in DEEDS if does not in ("gold", "begin") and (hit := re.fullmatch(words_, step, re.I))), ("answers_or_uses", (step,)))
        try:
            got = me.now
            getattr(me, does)(*given)
            if me.now is not got:
                me.told()
        except Undone as err:
            return "\n".join([f"NOT DONE, step {n} of {len(steps)}: {err}.", *me.lines, *me.stands()])
    wrong = sum("WRONG: " in line for line in me.lines)
    return "\n".join([f"PLAYED{f', all {len(steps)} steps' if len(steps) > 1 else ''}" + (f", but look at the {'line' if wrong == 1 else f'{wrong} lines'} with WRONG" if wrong else "") + ".", *me.lines, *me.stands()])
