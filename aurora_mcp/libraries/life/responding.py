"""Lets people react: finds the places for what was said (inside, home, the long table at noon, the crypt somebody leads to), and writes all of it into the files of a plan. Whoever is there already
stays where they are and goes on with what they do. Part of the library "life": reacting.py understands the words, wiring.py knows the variables and scripts."""
import math
import re
from collections import Counter

import company
import dialogs
import doing
import furniture
import living
import reacting
import roomsense
import speaking
import whereto
import wiring
from jobs import made_as, names_of, spot_of
from module_check import load_gff, variables_of
from shelf import Wish

EVERYBODY, KEEPER, NOBODY = "everybody", "whoever keeps the shop", "nobody"  # titles of wishes that are about several, about a trader, or about somebody who wasn't named
CALLS = "Follow me, please.", "Come along, it isn't far.", "Here we are."
CHESTS = "chest", "coffer", "strongbox", "crate", "box"  # what a treasure or a safe lies in, if nothing is called so
SEES = 20  # meters: so far somebody of the game sees and hears, if nobody has given them other senses
SPOKEN = {n: word for word, n in reversed(reacting.NUMBERS.items()) if n < 13}


def open_from(hours):
    """The variables of whoever keeps a shop that is open in these hours only: "8-18" """
    first = int(hours.split("-")[0])
    return {"AU_OPEN": hours, "AU_CLOSED": f"We are closed. Come back at {SPOKEN.get(first % 12 or 12, first)}{' in the evening' * (first > 12)}."}


# ---- what the engine calls ------------------------------------------------------------------------------
def heard(lines, name, files, home, others, together=None):
    """shelf.Life.heard: like living.heard, with those lines that are about everybody, about the shop, or say only "she" """
    left, known, one = [], [], bool(name) and len(lines) == 1
    for line in lines:
        rest, reacts = reacting.opened(line)
        said = rest.strip(" .,:")
        title = "" if one or not reacts else EVERYBODY if re.fullmatch(reacting.EVERY, said, re.I) else said if said == KEEPER else "" if said else NOBODY
        if title:
            known.append((home, Wish(line, title=title)))
        else:
            left.append(line)
    out, lives, more = living.heard(left, name, files, home, others, together) if left else ([], {}, [])
    return out, lives, [*more, *known]  # those who are made in this call count for "everybody"


def lived(work, area, wishes):
    """shelf.Life.lived"""
    plan = work.plan()
    said = settle(plan, area, wishes)
    return said + work.brought(plan, area)


def settle(plan, area, wishes):
    """living.settle, and then how these people react -> [what is told]"""
    moves, targets, placed, names = [], [], {}, living.known_in(plan.drv.check.kept, area)
    for wish in sorted(wishes, key=lambda wish: wish.title == living.PLAYERS):  # living.settle counts without those
        _, does, reacts = reacting.read(wish.who, names)
        wish = wish._replace(leaves=leaves(reacts))
        does = does if reacts and wish.entries else None
        if wish.title not in (EVERYBODY, KEEPER, NOBODY) and (not does or does.day and does.day.do or does.night or does.also or does.says):
            moves.append(wish)
        if reacts:
            targets.append((wish, reacts, len(moves) - 1 if moves and moves[-1] is wish else None))
    told = living.settle(plan, area, moves, placed) if moves else []
    return told + Answers(plan, area).give([(wish, reacts, list(wish.entries) or placed.get(n, [])) for wish, reacts, n in targets]) if targets else told


def leaves(reacts):
    """Why somebody with such reactions has to be able to walk away, or "": see living.errand"""
    return f"they {reacts.does[0]} somebody" if reacts.does else "there are hours in which another place is theirs" if reacts.times or reacts.shop else \
        "they run away or follow somebody" if any(re.search(r"\| -> (?:runs|follows)\b", row) for row in reacts.rows) else ""


# ---- one area -----------------------------------------------------------------------------------------
class Answers:
    def __init__(self, plan, area):
        self.plan, self.area, self.writer, self.notes, self.told = plan, area, living.Writer(plan, area), [], []
        self.root = self.writer.git(area)
        self.those = self.root["Creature List"]
        self.held = {}  # {number: the variables they shall have}
        self.before = {}  # {number: how they reacted until now, in words}
        self.times = []
        self.proper = {}  # {the word of a row: the name}, for those who are meant by what they are

    def give(self, targets):
        """targets: [(Wish, Reacts, [numbers in the Creature List])] -> [what is told]"""
        for n, (wish, reacts, numbers) in enumerate(targets):
            numbers = self.everybody() if wish.title == EVERYBODY else self.keeper() if wish.title == KEEPER else numbers
            if not numbers:
                self.notes.append({EVERYBODY: "nobody stands there yet", KEEPER: "no trader stands there, so nobody opens and closes the shop. make_person(\"a trader ..., open from eight to six\")",
                                   NOBODY: "it isn't said who that is. Say the name: make_person(\"...\", name=\"Marta\")"}.get(wish.title, f"{wish.title or 'somebody'} stands nowhere, so nobody reacts"))
            targets[n] = wish, reacts._replace(rows=tuple(one for row in reacts.rows for one in self.by_name(row, numbers))), numbers
        for number in dict.fromkeys(number for *_, numbers in targets for number in numbers):
            self.before[number] = wiring.tells(self.those[number])
            self.held[number] = wiring.off(self.those[number])
        for wish, reacts, numbers in targets:
            for number in numbers:
                self.rows(number, reacts)
            if numbers and reacts.shop:
                reacts = reacts._replace(times=(*reacts.times, *self.shop(numbers, reacts.shop)))
            if numbers and reacts.does:
                self.leads(wish, numbers, reacts.does) if reacts.does[0] == "lead" else self.follows(numbers, reacts.does[2])
            if numbers and reacts.watch:
                self.watches(numbers, reacts.watch)
            self.times += [(numbers, *one) for one in reacts.times if numbers]
            if reacts.lost:
                self.told.append(f"Not used: {', '.join(repr(one) for one in reacts.lost)}. How people can react: guide('life').")
        for number, why in {number: leaves(reacts) for _, reacts, numbers in targets if leaves(reacts) for number in numbers}.items():
            self.comes_down(number, why)
        self.at_times(self.times)
        for number, values in self.held.items():
            wiring.on(self.those[number], values)
            self.writer.needs |= wiring.scripts(self.those[number])
        self.unwatched()
        self.writer.done()
        for title, numbers in {self.title(wish, numbers): numbers for wish, _, numbers in targets if numbers}.items():
            now = [(number, one) for number in numbers for one in wiring.tells(self.those[number])]
            its = Counter(one for number, one in now if one not in self.before[number])
            if says := [f"{self.properly(': '.join(one))}{f' ({many} of them)' * (many < len(numbers))}" for one, many in its.items()]:
                more = len({one for number, one in now if one in self.before[number]})
                self.told.append(f"{title} react{'s' * (len(numbers) == 1)}: {'; '.join(says)}{f'; and {more} more, as before' * bool(more)}")
            stay, anew = {one for _, one in now}, {when for _, (when, _) in now}
            if gone := list(dict.fromkeys(f"{when}: {what}" for number in numbers for when, what in self.before[number] if when not in anew)):
                self.told.append(f"{title} no longer: {'; '.join(gone)}{'' if stay else '; no reactions are left'}")
        self.look(targets)
        return self.told + [f"NOT as said: {note}" for note in dict.fromkeys(self.notes)] + self.writer.notes

    # ---- who ----------------------------------------------------------------------------------------------
    def name(self, number):
        entry = self.those[number]
        return next((name for name in names_of(entry)), "") or str(entry.get("Tag", ""))

    def who(self, number):
        """The name as it is told to people: "Berta", and no "berta" """
        return " ".join(word[:1].upper() + word[1:] for word in self.name(number).split())

    def title(self, wish, numbers):
        names = list(dict.fromkeys(self.name(number).title() for number in numbers))
        return f"All {len(numbers)}" if wish.title == EVERYBODY and len(numbers) > 1 else f"{names[0]}{f' ({len(numbers)})' * (len(numbers) > 1)}" if len(names) == 1 else ", ".join(names[:4])

    def everybody(self):
        """All who can go to a table: no animals, and nobody who attacks at once"""
        return [n for n, one in enumerate(self.those) if int(one.get("Race", 6)) not in speaking.MUTE and int(one.get("FactionID", 2)) != speaking.HOSTILE]

    def keeper(self):
        """The trader: who has a shop already, else who has the trade for it. Of several the one next to a store"""
        shops = [spot_of(one) for one in self.root.get("StoreList", ())]
        had = [n for n, one in enumerate(self.those) if {"AU_SHOP", "AU_OPEN"} & variables_of(one).keys()]
        by = lambda words: [n for n in range(len(self.those)) if any(doing.trade_of(name) in reacting.KEEPS for name in words(n))]
        those = had or by(self.names) or by(self.made_as)
        return sorted(those, key=lambda n: min((math.dist(spot_of(self.those[n]), spot) for spot in shops), default=0))[:1]

    def names(self, number):
        entry = self.those[number]
        return [*names_of(entry), str(entry.get("Tag", "")).replace("_", " ")]

    def made_as(self, number):
        return made_as(self.plan.drv.check.kept, self.those[number])

    def there(self, word):
        """Whether the script finds somebody by this word of a row: it looks at names and tags"""
        return any(word.replace("_", " ") in name.lower() or word in name.lower() for one in self.those for name in (*names_of(one), str(one.get("Tag", ""))))

    def by_name(self, row, numbers):
        """[the row, for each who is meant]: "-> calls guard" is "-> calls rolf" if nobody here is called so, but Rolf was made as a guard. numbers: those who react, who don't call themselves"""
        def its(word):
            those = [] if self.there(word) else living.those_called(self.root, word.replace("_", " "), self.plan.drv.check.kept)
            names = {re.sub(r"[^a-z0-9]+", "_", self.name(n).lower()).strip("_"): self.name(n).title() for n in those if n not in numbers}
            self.proper |= names
            return [*names] or [word]
        head, *does = row.split(" | ")
        does = [each for one in does for each in ([f"-> calls {name}" for name in its(one.removeprefix("-> calls "))] if one.startswith("-> calls ") else [one])]
        who = re.search(r"@(\S+)", head)
        return [" | ".join([head.replace(who[0], f"@{name}") if who else head, *does]) for name in (its(who[1]) if who else [""])]

    def properly(self, text):
        for word, name in self.proper.items():
            text = re.sub(rf"\b(?:the )?{word.replace('_', '[_ ]')}\b", name, text)
        return text

    # ---- what ---------------------------------------------------------------------------------------------
    def rows(self, number, reacts):
        held = self.held[number]
        self.held[number] = wiring.without_rows(held) | wiring.numbered(reacting.joined(wiring.rows_of(held), reacts.rows, reacts.stops))
        if reacts.keeps == "ever":
            self.held[number]["AU_KEEP"] = 1
        if reacts.keeps and not re.search(r"\b(?:again|new|time\d|thief|attacker)\b", " ".join(wiring.rows_of(self.held[number]))):
            self.notes.append(f"{self.who(number)} remembers players, but nothing was said that they do then: \"the second time she says 'You again!'\"")

    def comes_down(self, number, why):
        """Whoever stands on a stage and has to walk from now on stands before it"""
        entry = self.those[number]
        if not living.variables_of(entry).get("AU_HIGH"):
            return
        act = doing.Act("stand", "before", "stage")
        (places, *_), _ = living.located(self.plan, self.area, [self.part(Wish("", "", 1, self.name(number)), [number], act)], [act], [number])
        if places and (place := places[0]):
            living.stood(entry, place.x, place.y, living.walk.Walk(self.plan.drv.check.kept[f"{self.area}.are"], self.plan.tileset(self.area), self.plan.haks()).up(place.x, place.y) or 0.0, place.turn)
            living.lifted(entry, 0)
            self.notes.append(f"{self.who(number)} stands before the stage and no longer on it, because {why}: nobody gets down from there")

    def follows(self, numbers, whom):
        leaders = [n for n in living.those_called(self.root, whom, self.plan.drv.check.kept) if n not in numbers]
        if not leaders:
            self.notes.append(f"nobody there is called {whom!r}, so {self.who(numbers[0])} follows nobody")
            return
        for number in numbers:
            leader = self.those[min(leaders, key=lambda n: math.dist(spot_of(self.those[n]), spot_of(self.those[number])))]
            self.does(number, "follow", self.writer.own_tag(leader) if str(leader.get("Tag", "")) in ("", str(self.those[number].get("Tag", ""))) else str(leader["Tag"]), f"the {whom}" if whom == whom.lower() else whom)

    def does(self, number, do, at, where):
        """By day it does this from now on, and no longer what it did"""
        entry = self.those[number]
        self.writer.cleared(entry)
        had = str(entry.get("ScriptHeartbeat") or "").lower()
        living.with_variables(entry, {"AU_DO": do, "AU_AT": at, **({"AU_NEXT": had} if had not in (*wiring.USUAL, "au_life") else {})})
        entry["ScriptHeartbeat"] = living.gff.ResRef("au_life")
        self.held[number]["AU_WHERE"] = where

    def leads(self, wish, numbers, does):
        """The goal is a spot in this area, or before the door that leads to where it is"""
        what = does[2]
        if not self.known(what) and (door := self.way_to(what)):
            spots = (door[:2],)
        elif self.known(what):
            spots = ()
        else:
            self.notes.append(f"nothing here is called {what!r}, and no door leads to such a place: {self.who(numbers[0])} leads nobody. Name an area or a waypoint so, then say it again")
            return
        act = doing.Act("stand") if spots else doing.Act("stand", "near", what)
        (places, *_), notes = living.located(self.plan, self.area, [self.part(wish, numbers[:1], act)._replace(wish=Wish("", "", 1, what, spots))], [act], numbers[:1])
        self.notes += notes
        if not places or not places[0]:
            return
        tag = self.writer.goal(self.area, places[0], self.those[numbers[0]], act, False)[0]
        for number in numbers:
            self.does(number, "lead", tag, f"the {what}")
            self.held[number] |= dict(zip(("AU_GO", "AU_WAIT", "AU_THERE"), CALLS))
        self.told.append(f"{self.who(numbers[0])} says {CALLS[0]!r}, {CALLS[1]!r} and {CALLS[2]!r} on the way: the variables AU_GO, AU_WAIT and AU_THERE")

    def shop(self, numbers, hours):
        """Opens and closes -> what they do while it is closed, if they have a home: ((hours, do, how, what),)"""
        first, last = hours.split("-")
        for number in numbers:
            entry, stores = self.those[number], sorted(self.root.get("StoreList", ()), key=lambda one: math.dist(spot_of(one), spot_of(self.those[number])))
            self.held[number] |= open_from(hours)
            talk = f"{str(entry.get('Conversation') or '').lower()}.dlg"
            lines = dialogs.lines_in(self.plan.drv.check.kept[talk]) if talk in self.plan.drv.check.kept else []
            if stores and (talk == ".dlg" or len(lines) == 1 and not lines[0]["replies"]):  # a whole conversation opens the store by itself
                self.held[number]["AU_SHOP"] = str(stores[0].get("Tag", ""))
            elif not stores:
                self.notes.append(f"no store stands there, so {self.who(number)} has nothing to sell yet. Say what they sell, \"{self.who(number)} sells ale and wine\", or place a store beside them")
        homes = [n for n in numbers if self.home(n) and "AU_DO_N" not in variables_of(self.those[n])]
        return ((f"{last}-{first}", "stand", "in", "home"),) if homes and homes == list(numbers) else ()

    # ---- a chest that nobody may open -----------------------------------------------------------------------
    def watches(self, numbers, what):
        """The chest beside them tells these, by their tags, who opens it"""
        opens = [one for one in self.root.get("Placeable List", ()) if int(one.get("HasInventory", 0))]
        called = lambda word: [one for one in opens if any(whereto.fits(word, name) or word in name.lower().split() for name in (*names_of(one), str(one.get("Tag", ""))))]
        word = furniture.one_of(re.sub(r"^(?:one|any) of (?:the|his|her|its|their)\s+", "", what))
        bare, away = re.sub(r"^.*['’]s?\s+", "", word), lambda one: min(math.dist(spot_of(one), spot_of(self.those[number])) for number in numbers)
        near = sorted(called(word) or called(bare) or next(filter(None, map(called, CHESTS)), []), key=lambda one: math.dist(spot_of(one), spot_of(self.those[numbers[0]])))
        if not near:
            return self.notes.append(f"no {bare} stands there that can be opened, so {self.who(numbers[0])} has none to watch yet. Place one beside them, then say this once more")
        whose = re.sub(r"['’]s?\s.*$", "", word)
        said = f"{self.who(numbers[0])}'s {bare}" if whose != word and whose in self.name(numbers[0]).lower().split() and not doing.trade_of(whose) else f"the {word}"
        shown = lambda one: f"the {next(iter(names_of(one)), word).title()} at ({spot_of(one)[0]:.0f}, {spot_of(one)[1]:.0f})"
        every = bool(re.match(r"(?:one|any) of", what)) or word != what
        if not every and away(near[0]) > SEES and (seen := min((one for one in opens if away(one) <= SEES), key=lambda one: (not any(one in called(name) for name in (bare, *CHESTS)), away(one)), default=None)):
            self.notes.append(f"{shown(near[0])} is {away(near[0]):.0f} m away from {self.who(numbers[0])}, too far to see it, so {said} is {shown(seen)}")
            near = [seen]
        for one in near if every else near[:1]:
            values = variables_of(one)
            tags = dict.fromkeys([str(values[name]) for name in sorted(values) if re.fullmatch(r"AU_WATCH_\d+", name)] + [str(self.those[number].get("Tag", "")) for number in numbers])
            wiring.watched(one, list(tags))
            self.told.append(f"{self.name(numbers[0]).title()}{' and the others' * (len(tags) > 1)} watch{'es' * (len(tags) == 1)} {shown(one)}: whoever opens it unseen gets away with it")
            if away(one) > SEES:
                self.notes.append(f"{said} is {math.ceil(away(one))} m away from {self.who(numbers[0])}, and nobody sees farther than {SEES} m. Place one nearer, or whoever watches it")

    def unwatched(self):
        """A chest is let go by those who don't react to it any more"""
        care = {str(one.get("Tag", "")) for one in self.those if any("opened" in row.split(" | ")[0].split() for row in wiring.rows_of(variables_of(one)))}
        for one in self.root.get("Placeable List", ()):
            tags = [str(value) for name, value in sorted(variables_of(one).items()) if re.fullmatch(r"AU_WATCH_\d+", name)]
            if set(tags) - care:
                wiring.watched(one, [tag for tag in tags if tag in care])

    # ---- where ----------------------------------------------------------------------------------------------
    def known(self, what):
        return any(whereto.fits(what, name) for name, *_ in living.names_in(self.root)) or bool(roomsense.numbers(what))

    def ways(self):
        """[(x, y, the area behind it)] of the doors and transitions of this area"""
        kept, goals, out = self.plan.drv.check.kept, {}, []
        for area in self.plan.drv.areas():
            for key in ("Door List", "WaypointList", "TriggerList"):
                for one in load_gff(kept[f"{area}.git"])[0].get(key, ()):
                    goals.setdefault(str(one.get("Tag", "")), area)
        for key in ("Door List", "TriggerList"):
            for one in self.root.get(key, ()):
                if (other := goals.get(str(one.get("LinkedTo") or ""))) and other != self.area:
                    out.append((*spot_of(one), other))
        return out

    def way_to(self, what):
        words = re.sub(r"(?<=[^s])s$", "", what)
        return next((way for way in self.ways() if re.search(rf"\b{re.escape(words)}", str(self.plan.shown(way[2])).lower())), None)

    def inside(self, numbers):
        """The area behind the nearest door that has a roof"""
        x, y = spot_of(self.those[numbers[0]])
        return next((area for *_, area in sorted(self.ways(), key=lambda way: math.dist(way[:2], (x, y))) if self.plan.land(area).set.interior), None)

    def home(self, number):
        """An area that is called after them: "Marta's House", "Smith's Home" """
        words = {word for name in (self.name(number), *names_of(self.those[number])) for word in re.findall(r"[a-z]{3,}", name.lower())} - {"the", "old", "young"}
        for area in self.plan.drv.areas():
            shown = str(self.plan.shown(area)).lower()
            if area != self.area and re.search(r"\b(?:house|home|hut|cottage|room|farm|cabin)\b", shown) and words & {re.sub(r"['’]?s$", "", word) for word in re.findall(r"[a-z'’]+", shown)} | words & set(re.findall(r"[a-z]+", shown)):
                return area
        return None

    # ---- when it rains, and at hours --------------------------------------------------------------------------
    @staticmethod
    def part(wish, numbers, act):
        rest = reacting.opened(wish.who)[0]
        return living.Part(Wish(rest, "", len(numbers), wish.title, (), tuple(numbers)), rest, doing.Doing(act), "", wish.title or rest)

    def at_times(self, times):
        """times: [(numbers, hours or "rain", do, how, what)]. All who go somewhere at the same time are placed together, so that nobody stands in somebody else"""
        groups = {}
        for numbers, hours, do, how, what in times:
            act, each = doing.Act(do, how, what), {}
            if what == reacting.SWAP:
                self.changes(numbers, hours)
                continue
            for number in numbers:
                if what == "inside":
                    area = self.area if self.plan.land(self.area).set.interior else self.inside(numbers)
                elif what == "home":
                    area = self.home(number)
                else:
                    area = living.elsewhere(self.plan, self.area, act) or self.area
                each.setdefault(area, []).append(number)
            for area, some in each.items():
                if area is None:
                    self.notes.append(f"no door here leads into a house, so nobody can go inside while it rains. new_area(inside_of=...) builds one" if what == "inside" else
                                      f"no area is called after {self.who(some[0])}, so they have no home to go to. An area named \"{self.who(some[0])}'s House\" is one")
                elif what == "inside" and area == self.area:
                    self.notes.append("they are inside already, and it never rains there")
                else:
                    groups.setdefault((hours, area), []).append((some, act))
        for (hours, area), those in groups.items():
            self.at_time(hours, area, those)

    def at_time(self, hours, area, those):
        moving = [number for numbers, _ in those for number in numbers]
        acts = [act._replace(how="", what="") if area != self.area or act.what in ("inside", "home") else act for _, act in those]
        called = lambda numbers: self.name(numbers[0]) if len(numbers) == 1 else f"some of the {len(numbers)}"
        parts = [self.part(Wish(called(numbers), title=called(numbers)), numbers, act) for (numbers, _), act in zip(those, acts)]
        root = self.root if area == self.area else self.writer.git(area)
        seated = {str(value) for n, one in enumerate(self.those) if n not in moving for name, value in (variables_of(one) | self.held.get(n, {})).items() if re.match(r"AU_AT", name)}
        taken = [spot_of(one) for one in root.get("Placeable List", ()) if str(one.get("Tag", "")) in seated]
        found, notes = living.located(self.plan, area, parts, acts, moving if area == self.area else (), taken)
        self.notes += notes
        for (numbers, said), act, places in zip(those, acts, found):
            for number, place in zip(numbers, places):
                if place:
                    self.goes(number, hours, area, act._replace(do="stand") if act.do == "sit" and not place.seat else act, place, wiring.where(said.how, f"{said.what}" if area == self.area or said.what in ("inside", "home") else said.what))

    def changes(self, numbers, hours):
        """In these hours each stands where the next one stands by day. Two change places, and of more everybody moves on by one"""
        if len(numbers) < 2:
            return self.notes.append(f"{self.who(numbers[0])} is alone there, so there is nobody to change places with")
        for number, other in zip(numbers, [*numbers[1:], numbers[0]]):
            entry, had = self.those[other], variables_of(self.those[other])
            place = company.Place(*spot_of(entry), math.degrees(math.atan2(-float(entry.get("XOrientation", 0)), float(entry.get("YOrientation", 1)))))
            sits = had.get("AU_DO") == "sit" and had.get("AU_AT")
            self.goes(number, hours, self.area, doing.Act("sit" if sits else "stand"), place, f"in {reacting.SWAP}", str(had["AU_AT"]) if sits else "")

    def goes(self, number, hours, area, act, place, where, at=""):
        """at: the tag of what is there already"""
        held = self.held[number]
        if hours == "rain":
            end = "R"
        else:
            n = next(n for n in range(1, 99) if held.get(f"AU_HOURS_{n}") in (None, hours))
            end = f"H{n}"
            held[f"AU_HOURS_{n}"] = hours
        self.unmark(held.get(f"AU_AT_{end}"))
        tag = at or self.writer.goal(area, place, self.those[number], act, False)[0]
        shown = f" ({self.plan.shown(area)})" if area != self.area else ""
        held |= {f"AU_DO_{end}": act.do, f"AU_AT_{end}": tag, f"AU_WHERE_{end}": f"{where}{shown}"}

    def unmark(self, tag):
        """Takes away the spot that an earlier call made for this hour"""
        if tag and str(tag).startswith(living.SPOT):
            for area in self.plan.drv.areas():
                if any(str(one.get("Tag", "")) == tag for one in load_gff(self.plan.drv.check.kept[f"{area}.git"])[0].get("WaypointList", ())):
                    root = self.writer.git(area)
                    root["WaypointList"] = living.gff.List([one for one in root["WaypointList"] if str(one["Tag"]) != tag])

    # ---- what the answer has to say besides ---------------------------------------------------------------------
    def look(self, targets):
        """Whom they call or bow to has to be there, and some words need something of the module's builder"""
        for wish, reacts, numbers in targets:
            for row in reacts.rows if numbers else ():
                head, *does = row.split(" | ")
                for word in re.findall(r"@(\S+)", head):
                    if not self.there(word):
                        self.notes.append(f"nobody there is called {word.replace('_', ' ')!r} yet, so {self.title(wish, numbers)} waits for them")
                for whom in (one.removeprefix("-> calls ") for one in does if one.startswith("-> calls ")):
                    if not self.there(whom):
                        self.notes.append(f"nobody there is called {whom!r}, so nobody comes when {self.title(wish, numbers)} calls{': then it runs to the door' if '-> runs away' in does else ''}")
                for group in re.findall(r"member:(\S+)", head):
                    self.told.append(f"Who is of the {group.replace('_', ' ')}: whoever has the local variable {group} = 1, which a quest or a conversation sets, or wears or carries something with that in its name")
                if {"robbed", "thief"} & set(head.split()) and not any("opened" in one.split(" | ")[0].split() for number in numbers for one in wiring.rows_of(self.held[number])):
                    self.told.append("Stealing is what a player takes out of their own pockets. A chest is watched if you say so: \"when somebody opens her chest, she calls the guards\"")
        self.told = list(dict.fromkeys(self.told))
