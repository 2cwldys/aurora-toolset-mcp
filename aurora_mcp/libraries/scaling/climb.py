"""How far a module leads: what its fights are worth in experience, area by area, and which level a party has afterwards. Library "scaling".

The game's own way, as its players found it out by trying: xptable.2da has a row for the player's level and a column for the challenge of whoever is beaten, times the module's XP Scale in tenths, times
4 / (3 + everybody in the party), rounded down. Worked out like this, with each fight won once and what the quests give, the campaigns of the game lead one player with a companion from level 1 to 2, 8, 13,
15 and 16 at the ends of their chapters, those of the first expansion to 7, 10 and 13, and those of the second from 15 to 17, 22 and 26: as far as they are known to lead"""
import itertools
import math
import re
from typing import NamedTuple

import grading
import hakbox
import scope
import yardstick
from module_check import load_gff, variables_of

USUAL = 10  # the XP Scale of a new module: the table as it is
SCALES = 0, 200  # what the toolset takes
QUESTION = re.compile(r"\b(?:enough|last|lead|take|bring|get|go|reach|carry)s?\b[^.?!]*\blevels?\s*\d+|\bhow far\b|\b(?:what|which) level\b[^.?!]*\b(?:end|afterwards?|after (?:that|it|this|all)|then|reach|become|get)\b|\bhow much (?:experience|xp|exp)\b|"
                      r"\bhow many (?:more )?(?:fights|areas|enemies|monsters|quests)\b[^.?!]*\b(?:until|till|to|before|for|reach\w*|becom\w*)\b[^.?!]*\blevels?\s*\d+|\bhow many (?:more )?(?:fights|areas|dungeons|enemies|monsters|quests)\b[^.?!]*\blevels?\s*\d+\s*(?:to|-)\s*(?:level\s*)?\d+|\b(?:experience|xp|exp)\b[^.?!]*(?:\?|\benough\b)|\btoo (?:little|much|few|many) (?:experience|xp|exp)\b", re.I)
WHOLE = re.compile(r"\b(?:module|campaign|adventure|all (?:the |my |of the )?areas|everything|altogether|story|world)\b", re.I)
FROM = re.compile(r"\b(?:from|start(?:s|ing)?(?: out)?(?: at| with| from)?|begin(?:s|ning)?(?: at| with)?|are|is)\s+(?:a\s+)?(?:level|lvl)\s*(\d+)", re.I)
GIVES = re.compile(r"\b(?:GiveXPToCreature\s*\([^;]*?,|RewardPartyXP\s*\()\s*(\d+)\s*[,)]")


class Place(NamedTuple):
    code: str
    title: str
    level: int | None  # its fights are fair for that one. None: nobody fights there
    foes: tuple        # (their challenge, how many)
    fights: int
    again: int = 0     # encounters that come again and again


class Book:
    """The two tables, also those of the user's own haks"""
    def __init__(self, haks=()):
        rows, _ = hakbox.read_table("xptable", haks)
        first = [name.lower() for name in rows.columns].index("c0")
        self.gives = [[self.number(cell) for cell in row[len(row) - len(rows.columns) + first:]] for row in rows.rows]
        rows, _ = hakbox.read_table("exptable", haks)
        self.begins = [self.number(row[-1]) for row in rows.rows]

    @staticmethod
    def number(cell):
        try:
            return float(int(cell, 16) if str(cell).lower().startswith("0x") else cell)
        except (TypeError, ValueError):
            return 0.0

    def level(self, experience):
        """The one that somebody has with so much"""
        return max((n for n, begins in enumerate(self.begins[:yardstick.HIGHEST], 1) if begins <= experience), default=1)

    def need(self, level):
        """The experience that a level begins with"""
        return self.begins[level - 1] if 0 < level <= len(self.begins) else level * (level - 1) * 500

    def kill(self, level, challenge, party, scale):
        """What one of them gets for one enemy"""
        row = self.gives[min(max(level, 1), len(self.gives)) - 1]
        return int(row[min(len(row) - 1, round(challenge) if challenge >= 1 else 0)] * scale / USUAL * 4 / (3 + party) + 1e-6)

    def after(self, place, experience, party, scale):
        """The experience of each of them when they have beaten everybody there once, the weakest first"""
        for challenge, many in sorted(place.foes):
            experience += many * self.kill(self.level(experience), challenge, party, scale)
        return experience


def places(files, haks=(), only="", players=yardstick.PARTY):
    """[Place], the easiest first, those without a fight last. only: the file of one area"""
    yard, out = yardstick.Yard(haks), []
    for name in sorted(files):
        if not name.endswith(".git") or only and name != f"{only}.git" or f"{name[:-4]}.are" not in files:
            continue
        root, foes, again = load_gff(files[name])[0], [], 0
        fights = [one for one in yardstick.fights(root, files, yard) if one.hard > -float("inf")]
        for one in fights:
            for caller in one.calls:
                some, own = [float(who.get("CR", 0)) for who in caller.get("CreatureList") or ()], variables_of(caller)
                foes += [(sum(some) / len(some), yardstick.at_a_time(caller))] if some else scope.brought(caller, files, yard) or [(yardstick.rating(one.hard), 1)]  # one as hard as all of them together
                again += bool(int(caller.get("Reset", 0)) and int(caller.get("Respawns", 0)) or own.get("AU_AGAIN") or own.get("AU_EVERY"))
            if not one.calls:
                foes += [(challenge, 1) for _, challenge in one.foes]
        hard = yardstick.hardest(fights)
        title = yardstick.store.spoken(load_gff(files[f"{name[:-4]}.are"])[0].get("Name")) or name[:-4]
        out.append(Place(name[:-4], str(title), None if hard is None else yardstick.Yard.meant_for(hard, players), tuple(foes), len(fights), again))
    return sorted(out, key=lambda place: (place.level or 99, place.title.lower()))


def quests(files):
    """-> (what the journal says its quests are worth, what scripts hand out as a number)"""
    book = load_gff(files["module.jrl"])[0].get("Categories") or () if "module.jrl" in files else ()
    return sum(int(one.get("XP", 0)) for one in book), sum(int(n) for name, data in files.items() if name.endswith(".nss") for n in GIVES.findall(data.decode("cp1252", "replace")))


class Way(NamedTuple):
    """How a party goes through all of it"""
    steps: tuple  # (Place, its level when they come there, what each of them gets there)
    ends: float   # the experience of each at the end


def way(book, those, start, party, scale):
    have, steps = book.need(start), []
    for place in those:
        after = book.after(place, have, party, scale)
        steps.append((place, book.level(have), after - have))
        have = after
    return Way(tuple(steps), have)


def scale_for(book, those, start, goal, party, more=0):
    """The smallest XP Scale that leads to that level, or None"""
    low, high = 1, SCALES[1]
    if way(book, those, start, party, high).ends + more < book.need(goal):
        return None
    while low < high:
        middle = (low + high) // 2
        low, high = (low, middle) if way(book, those, start, party, middle).ends + more >= book.need(goal) else (middle + 1, high)
    return low if low <= USUAL else math.ceil(low / 5) * 5  # 70, not 69


WITH = re.compile(r"\b(?:with )?(?:an? |the |his |her |their |one )?(?:henchm[ae]n|companions?|hirelings?|familiars?)\b", re.I)


class Asked(NamedTuple):
    start: int   # 0: not said
    goal: int    # 0: not said
    players: int
    others: int  # companions: the experience is divided by them, too


def understood(what):
    ranges = next((sorted(int(n) for n in hit.groups()[:2]) for hit in yardstick.A_LEVEL.finditer(what) if hit[1] and hit[2]), None)
    start = int(hit[1]) if (hit := FROM.search(what)) else 0
    rest = [n for n in yardstick.levels_in(what)]
    if start in rest and not ranges:
        rest.remove(start)
    start, goal = ranges or (start, max(rest, default=0))
    for level in filter(None, (start, goal)):
        if level > yardstick.HIGHEST:
            raise ValueError(f"Levels go from 1 to {yardstick.HIGHEST}, not {level}.")
    return Asked(start, goal, grading.party_in(what), len(WITH.findall(what)))


def means(area, what):
    """Whether somebody asks how far fights and quests lead. "Is it large enough for level 5?" has nothing to do with experience"""
    return bool(QUESTION.search(what)) and not scope.is_size(what)


def named(area, files):
    try:
        return grading.area_called(area, files)[0]
    except ValueError:
        return ""


def many(number, word):
    return f"{number:,} {word}{'' if number == 1 else 's'}"


def fair_fights(book, have, goal, party, scale):
    """How many fair fights lead on to that level, 999 at most"""
    fights = 0
    while have < book.need(goal) and fights < 999:
        level = book.level(have)
        have += max(book.kill(level, yardstick.rating(yardstick.Yard.fair(level, party)), party, scale), 0)
        fights += 1
    return fights


def answer(area, what, files, haks):
    """What a module or one of its areas is worth -> lines"""
    asked, book, module = understood(what), Book(haks), load_gff(files["module.ifo"])[0]
    title = str(yardstick.store.spoken(module.get("Mod_Name")) or "The module")
    whole = not area.strip() or bool(WHOLE.search(what)) or area.strip().lower() == title.lower() or bool(WHOLE.search(area)) and not named(area, files)
    scale, party = int(module.get("Mod_XPScale", USUAL)), asked.players + asked.others  # a companion fights, too, and takes a share
    those = places(files, haks, "" if whole else grading.area_called(area, files)[0], party)
    fights, quiet = [place for place in those if place.level], [place for place in those if not place.level]
    who = f"{'One player' if asked.players == 1 else f'{asked.players} players'}{f' with {many(asked.others, 'companion')}' if asked.others else ''}"
    if not whole:
        return one_place(those[0], asked, book, scale, party, who)
    if asked.goal and (not fights or PLANS.search(what)):
        return takes(book, asked.start or 1, asked, scale, party, who)
    if not fights:
        return [f"{title}: nobody fights the player in any of its {many(len(those), 'area')}, so there is no experience for fights. Ask what shall wait there: make_encounter, or place with monsters."]
    start = asked.start or (fights[0].level if fights[0].level > BEGINS else 1)
    trip = way(book, fights, start, party, scale)
    lines = [f"{title}: {who} from level {start}, every fight won once, the easiest area first. XP Scale of the module: {scale}{' (the usual one)' if scale == USUAL else f' ({USUAL} is the usual one)'}.", *stages(trip)]
    if not asked.start and start > 1:
        lines.append(f'Nobody said with which level they begin, so it is the one of the easiest fights. Say it: "from level {start + 2}".')
    journal, handed = quests(files)
    more, ends = max(journal, handed), book.level(trip.ends)
    lines.append(f"At the end each has {round(trip.ends):,} experience: level {ends}." + (f" Quests and scripts can give {more:,} more: level {book.level(trip.ends + more)}. The journal only names what a quest is worth, a script has to give it." if more else ""))
    lines += reached(book, fights, trip, asked, start, party, scale, more) if asked.goal else []
    far = lambda out: [f"{place.title} is for level {place.level}, and they come with {level}" for place, level, _ in trip.steps if out(place.level - level)]
    lines += [f"{word} on the way: {'; '.join(some[:3])}{f'; and {len(some) - 3} more' if len(some) > 3 else ''}." for word, some in (
        ("Too hard", far(lambda away: away >= yardstick.STRONG)), ("Too easy", far(lambda away: away <= yardstick.WEAK))) if some]
    if party > 1 and (alone := book.level(way(book, fights, start, 1, scale).ends + more)) != book.level(trip.ends + more):
        lines.append(f"One player alone would be level {alone} at the end, for experience is divided.")
    if again := sum(place.again for place in fights):
        lines.append(f"{many(again, 'encounter')} {'comes' if again == 1 else 'come'} again and again: whoever waits there gets more.")
    return lines + ([f"No fight in {', '.join(place.title for place in quiet)}." if len(quiet) < 7 else f"{len(quiet)} areas have no fight."] if quiet else [])


MOST = 8  # areas that are told one by one, else by their level
BEGINS = 5  # an adventure whose easiest fights are for a higher level doesn't begin with level 1


def stages(trip):
    """What each area gives, or in a large module those for each level"""
    if len(trip.steps) <= MOST:
        return [f"- {place.title} (for level {place.level}): {many(place.fights, 'fight')}, {round(gets):,} experience each. They come with level {level}" for place, level, gets in trip.steps]
    lines = []
    for made_for, some in itertools.groupby(trip.steps, lambda step: step[0].level):
        some = [*some]
        names = list(dict.fromkeys(place.title for place, *_ in sorted(some, key=lambda step: -step[2])))
        lines.append(f"- For level {made_for}, they come with {some[0][1]}: {many(sum(place.fights for place, *_ in some), 'fight')}, {round(sum(gets for *_, gets in some)):,} experience each, in {', '.join(names[:3])}"
                     + (f" and {len(some) - 3} more" if len(some) > 3 else ""))
    return lines


PLANS = re.compile(r"\bhow many\s+(?!more\b)(?:fights|areas|dungeons|enemies|monsters|quests)\b", re.I)  # nothing has to be there yet
AN_AREA = "below"  # its fights are those of a usual place that one fights through
LINES = 8


def takes(book, start, asked, scale, party, who):
    """What it takes to come from one level to another, whatever the module has -> lines"""
    if asked.goal <= start:
        return [f"From level {start} to {asked.goal} there is nothing to climb. Say both: \"how many areas do I need for levels 1 to 5?\""]
    if not scale:
        return ['The XP Scale of the module is 0, so fights give no experience at all: set_properties("module", {"XP Scale": 10}).']
    lines, areas, fights, step = [f"{who} from level {start} to {asked.goal} with XP Scale {scale}{' (the usual one)' if scale == USUAL else ''}, if each fight is fair for them and won once:"], 0, 0, math.ceil((asked.goal - start) / LINES)
    for level in range(start, asked.goal, step):
        upto = min(level + step, asked.goal)
        some = [(fair_fights(book, book.need(one), one + 1, party, scale), scope.usual(AN_AREA, one)["fights"][1]) for one in range(level, upto)]
        fights += (its := sum(number for number, _ in some))
        areas += (floors := sum(number / each for number, each in some))
        lines.append(f"- Level {level} to {upto}: {book.need(upto) - book.need(level):,.0f} experience each, about {many(its, 'fight')} in {many(math.ceil(floors), 'area')}")
    lines.append(f"Altogether about {many(fights, 'fight')} in {many(math.ceil(areas), 'area')}, with {scope.usual(AN_AREA, 1)['fights'][1]} fights in each up to level {scope.EARLY} and {scope.usual(AN_AREA, scope.EARLY + 1)['fights'][1]} above, as the game's own campaigns have them.")
    if (fits := min(SCALES[1], round(scale * areas / (2 * (asked.goal - start)) / 5) * 5)) > 1.4 * scale:
        lines.append(f'That is much work. With XP Scale {fits} about two areas for each level are enough: set_properties("module", {{"XP Scale": {fits}}}). Quests that give experience help, too.')
    return lines


def reached(book, fights, trip, asked, start, party, scale, more):
    """Whether it is enough for the level they shall have, and what would make it so"""
    has, needs = trip.ends + more, book.need(asked.goal)
    fits = scale_for(book, fights, start, asked.goal, party, more)
    if has >= needs:
        above = book.level(has) - asked.goal
        return [f"That is enough for level {asked.goal}, which begins with {needs:,.0f}." + (f" They end {many(above, 'level')} above it: XP Scale {fits} would be enough." if above > 1 and fits and fits < scale else "")]
    fair = fair_fights(book, has, asked.goal, party, scale)
    ways = [*([f'XP Scale {fits} instead of {scale}: set_properties("module", {{"XP Scale": {fits}}})'] if fits else []), f"quests that give each of them {needs - has:,.0f} more",
            *([f"about {fair} more fights that are fair for them"] if 0 < fair < 999 else [])]
    return [f"NOT ENOUGH for level {asked.goal}: that begins with {needs:,.0f}, and {needs - has:,.0f} are missing. Any of these brings them there, or some of each: {'; '.join(ways)}."]


def one_place(place, asked, book, scale, party, who):
    if not place.level:
        return [f"{place.title}: nobody fights the player there, so it gives no experience for fights."]
    level = asked.start or asked.goal or place.level
    gets, step = book.after(place, book.need(level), party, scale) - book.need(level), book.need(level + 1) - book.need(level)
    enemies = round(sum(number for _, number in place.foes))
    return [f"{place.title} (its fights are fair for level {place.level}): {many(place.fights, 'fight')} with about {many(enemies, 'enem' + ('y' if enemies == 1 else 'ie'))}, each won once, XP Scale {scale}.",
            f"{who} of level {level}: {round(gets):,} experience each, {100 * gets / step:.0f} % of the way from level {level} to {level + 1}."
            + (f" About {max(2, round(step / gets))} areas like this one for a level." if 0 < gets < 0.7 * step else "")]
