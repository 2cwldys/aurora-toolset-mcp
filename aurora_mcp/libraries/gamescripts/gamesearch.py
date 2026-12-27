"""From a sentence to the script of the game that does it. The sentence and all that is known about the scripts are read as ideas (gamewords.py); the one that shares most with the sentence comes first. What the
game has nothing for is known, too (gamebook/none.txt): it wins against a script that only sounds alike, so nobody gets a wrong promise."""
import re
from typing import NamedTuple

from gamewords import BEINGS, CLASSES, FILLER, IDEAS, IDLE, THINGS, WORDS, base, understood

SURE = 0.62      # so well a script has to fit to be named
MORE = 0.35      # so much counts what a script does besides what was asked for
CLASH = 0.55     # another number: 100 gold are not 500
ELSE_WHERE = 0.8  # what another sentence about the same script says
# What each place of a script says by itself
PLACES = {"OnUsed": "onuse", "OnEnter": "onenter", "OnExit": "onexit", "OnOpen": "onopen", "OnDeath": "ondeath", "OnDamaged": "onattack", "OnPhysicalAttacked": "onattack", "OnMeleeAttacked": "onattack",
          "OnSpellCastAt": "onspell", "OnPerception": "onsee", "OnPlayerRest": "onrest", "if": "intalk ask", "do": "intalk aftertalk", "end": "intalk aftertalk", "OnHeartbeat": "always onsee near", "OnModuleLoad": "onload",
          "OnClientEnter": "onjoin", "OnAcquireItem": "onacquire", "OnActivateItem": "onactivate", "OnPlayerEquipItem": "onequip", "OnSpawn": "start", "OnTrapTriggered": "onenter", "OnPlayerDeath": "ondeath",
          "OnPlayerRespawn": "ondeath", "OnFailToOpen": "onuse onopen", "OnAreaTransitionClick": "onenter onuse"}
UNSAID = ("onuse", "onenter", "always", "start", "onsee", "near")  # where a script hangs that somebody didn't say: he may mean another place
SILENT = 0.96
SAME = 0.04
BESIDES = {"intalk": 0.5, "aftertalk": 0.5, "onuse": 0.8, "onenter": 0.8, "always": 0.6, "start": 0.6, "ask": 0.8, "onsee": 0.8, "near": 0.8}  # what may be missing without much harm, and what it weighs
# Words that say much alone and little beside another deed: "gets another text", "takes his seat"
WEAK = {"take": 1.2, "give": 1.0, "say": 1.0, "open": 1.2, "close": 1.4, "leave": 1.4, "light": 1.6, "switch": 1.4, "appear": 1.4, "carry": 1.4, "die": 1.0, "timed": 1.6, "search": 1.4, "talk": 1.0, "meet": 1.4, "allow": 1.2,
        "burn": 1.6, "drink": 1.0, "cast": 1.4, "sound": 1.4, "time": 1.4, "price": 1.6, "build": 1.6, "shout": 1.4, "walk": 1.6, "drop": 1.6, "break": 1.6, "attack": 2.0, "count": 1.6, "size": 1.4, "quest": 1.6, "fake": 1.4,
        "map": 2.0, "duel": 1.4, "join": 2.0, "pay": 2.0, "rest": 2.4, "shoot": 2.0, "ambush": 1.6, "gas": 2.0, "steal": 2.4}
PEOPLE = {"male": 0.4, "female": 0.4, "commoner": 0.8}  # "the old woman sits": who it is, not a question about it
PAIRS = [("burn", "light"), ("die", "ondeath"), ("attack", "onattack"), ("attack", "combat"), ("talk", "intalk"), ("say", "talk"), ("say", "intalk"), ("leave", "flee"), ("follow", "join"), ("dismiss", "leave"), ("heal", "health"), ("open", "onopen"),
         ("rest", "onrest"), ("steal", "take"), ("gold", "loot"), ("wound", "health"), ("die", "respawn"), ("ondeath", "respawn"), ("hidden", "search"), ("near", "onsee"), ("near", "onenter"), ("corpse", "ondeath"), ("corpse", "die"), ("break", "ondeath"),
         ("trapdoor", "cellar"), ("portal", "teleport"), ("passage", "teleport"), ("lamp", "light"), ("fireplace", "burn"), ("drink", "drunk"), ("chatter", "talk"), ("gesture", "chatter"), ("merchant", "trade"), ("walk", "wander"), ("smith", "swing"),
         ("anvil", "swing"), ("barmaid", "serve"), ("trap", "onenter"), ("switch", "onuse"), ("lever", "onuse"), ("awake", "transform"), ("awake", "appear"), ("raise", "respawn"), ("appraise", "price"), ("bones", "skeleton"), ("coffin", "undead"),
         ("cloud", "gas"), ("gas", "poison"), ("explode", "break"), ("gohome", "night"), ("once", "meet"), ("male", "ask"), ("female", "ask"), ("priest", "heal"), ("priest", "temple"), ("tavern", "drink"), ("identify", "lore"), ("drop", "loot"), ("give", "loot"),
         ("ambush", "attack"), ("combat", "onattack"), ("archer", "shoot"), ("weapon", "attack"), ("guard", "archer"), ("innkeeper", "rest"), ("innkeeper", "tavern"), ("ladder", "climb"), ("afford", "pay"), ("afford", "gold"), ("stinkcloud", "gas"), ("stinkcloud", "stink"), ("holdspell", "stun"), ("missile", "shoot"), ("lightningbolt", "shock"), ("fireball", "burn"), ("webspell", "tangle"), ("wallfire", "burn"), ("faction", "attack"), ("prisoner", "jail"), ("gohome", "leave"), ("refill", "loot"), ("letter", "item"), ("key", "item"), ("ladder", "trapdoor"), ("archer", "ranged"), ("shoot", "ranged"), ("shoot", "target"), ("rich", "boss"), ("fitlevel", "loot"), ("reading", "book"), ("party", "henchman"), ("level", "allow")]
NEAR = {}
for _one, _other in PAIRS:
    NEAR.setdefault(_one, set()).add(_other)
    NEAR.setdefault(_other, set()).add(_one)
for _name, _idea in IDEAS.items():
    _over = _idea.over
    while _over:
        NEAR.setdefault(_name, set()).add(_over)
        NEAR.setdefault(_over, set()).add(_name)
        _over = IDEAS[_over].over
KIN = 0.6   # a skeleton is a kind of undead
LOST = 2.0  # a word nobody here knows: "when does the next bus leave" isn't about somebody who leaves
OTHER = 1.0  # one that only the script has
DENIED = 0.8  # "this npc must never die": a script that lets him die is something else
NOT = re.compile(r"\b(?:not(?! (?:to|too|so|very|only|just)\b)|never|nobody|no one|(?:do|does|did|ca|wo|should|would|could|must|is|are|was|were|has|have|had)n['’]?t|cannot|stop (?:\w+ ){1,3}from|prevent|keep (?:\w+ ){1,3}from)\b", re.I)


def groups_of(said):
    """[(ideas, whether they only go along)] of a sentence. The storm in the name of a spell isn't about the weather"""
    magic = any(name in ("cast", "trap") for names, _ in said.groups for name in names)
    return [(names, aside) for names, aside in said.groups if not magic or names != ("rain",)]


def words_in(text):
    """The words themselves, without endings and without those that say nothing, and "not" if the sentence denies something"""
    return frozenset(base(word) for word in WORDS.findall(text.lower()) if word not in FILLER) - IDLE | ({"not"} if NOT.search(text) else frozenset())


class Entry(NamedTuple):
    """One sentence about something that can be found: a script, or that there is none"""
    key: int           # which record
    ideas: dict        # {idea: what it weighs here}
    numbers: tuple
    extra: float       # what all of its ideas weigh
    lost: frozenset    # words that are no idea: "fireball"
    trust: float       # a sentence of a note counts more than one that was made by a rule
    words: frozenset   # its words: of two that say the same, the one with the words of the question comes first


class Known(NamedTuple):
    """All that can be found"""
    entries: list
    whole: dict     # {key: all ideas of all its sentences}
    asks: frozenset  # the keys of conditions
    places: dict    # {key: what its place says}
    wheres: dict    # {key: "creature"}


class Want(NamedTuple):
    """One idea of the question, or several of which any will do"""
    names: tuple
    near: frozenset
    full: float     # what it weighs when it is met word for word
    lacking: float  # and else
    deed: bool      # it has to be met
    anyone: dict    # {where a script hangs: what it weighs there}: any creature can be one that walks around


ANYONE = {"being": {"creature": 0.4, "talk": 0.4, "trigger": 0.8, "encounter": 0.4, "thing": 0.8, "area": 0.8, "module": 0.8}, "thing": {"thing": 1.0, "trigger": 1.0}}
KINDS = {name: kind for kind, words in (("being", BEINGS), ("being", CLASSES), ("thing", THINGS)) for name in re.findall(r"^(\w+):", words, re.M)}
kind = KINDS.get


def weighed(names, every, aside=False):
    """What a group of ideas weighs among the others of its sentence"""
    weight = max(IDEAS[name].weight for name in names)
    others = [name for group in every if group != names for name in group]
    if weight == 3.0 and all(name in WEAK or IDEAS[name].weight < 3.0 for name in names):
        mine = max(WEAK.get(name, 0.0) for name in names)
        if "ask" in others or any(IDEAS[name].weight == 3.0 and WEAK.get(name, 3.0) > mine for name in others):
            weight = mine
    if names[0] in PEOPLE and "ask" not in others and any(IDEAS[name].weight == 3.0 for name in others):
        weight = PEOPLE[names[0]]
    return min(weight * (0.4 if aside else 1), max(BESIDES.get(name, weight) for name in names))


def known(records):
    """records: [(sentences, where, event, trust)] -> Known. Their place in the list is the key"""
    entries = []
    for key, (sentences, _, _, trust) in enumerate(records):
        for sentence in sentences:
            said = understood(sentence, True)
            groups, ideas, extra = [names for names, _ in groups_of(said)], {}, 0.0
            for names in groups:
                weight = 0.0 if BESIDES.keys() & set(names) else weighed(names, groups)
                extra += weight
                for name in names:
                    ideas[name] = max(weight, ideas.get(name, 0.0))
            entries.append(Entry(key, ideas, said.numbers, extra, frozenset(said.lost), trust, words_in(sentence)))
    return from_entries(entries, [(where, event) for _, where, event, _ in records])


def from_entries(entries, spots):
    """spots: [(where, event)] of each record"""
    whole = {}
    for one in entries:
        whole.setdefault(one.key, set()).update(one.ideas)
    places = {event: frozenset(idea for one in event.split(" + ") for idea in PLACES.get(one, "").split()) for event in {event for _, event in spots}}
    return Known(entries, {key: frozenset(whole.get(key, ())) for key in range(len(spots))}, frozenset(key for key, (_, event) in enumerate(spots) if event == "if"),
                 {key: places[event] for key, (_, event) in enumerate(spots)}, {key: where for key, (where, _) in enumerate(spots)})


def packed(known):
    """The entries as they are kept in a file: reading the sentences again would take longer"""
    return [[one.key, one.ideas, one.numbers, round(one.extra, 2), sorted(one.lost), one.trust, sorted(one.words)] for one in known.entries]


def unpacked(rows, after=0):
    """after: so many records come before them"""
    return [Entry(key + after, ideas, tuple(numbers), extra, frozenset(lost), trust, frozenset(words)) for key, ideas, numbers, extra, lost, trust, words in rows]


def wanted(said):
    all_of_them, out = groups_of(said), []
    groups = [names for names, _ in all_of_them]
    given = {name for names in groups for name in names}
    only_asked = "ask" in given and all(IDEAS[name].weight < 3.0 or name in ("say", "talk") for name in given)  # "only a familiar says this": who it is, is the whole question
    for names, aside in all_of_them:
        if only_asked and {*names} <= {"say", "talk", "intalk"}:  # every condition is about a line that is said
            continue
        lacking = weighed(names, groups, aside)
        out.append(Want(names, frozenset().union(*(NEAR.get(name, ()) for name in names)), max(BESIDES.get(name, IDEAS[name].weight) for name in names), lacking, lacking == 3.0, {} if only_asked else ANYONE.get(kind(names[0]), {})))
    return out


PLAIN = {"ask", "player", "say", "talk", "intalk"}  # so much is in every question of a talk


def best(question, known, most=3, least=0.0):
    """[(how well it fits: 0 to 1, key)], the best first, each key once"""
    said = understood(question)
    wants, lost, numbers, found, words = wanted(said), set(said.lost), set(said.numbers), {}, words_in(question)
    if not lost and all({*one.names} <= {"ask", "player"} for one in wants):  # nothing, or only that it is about the player: "do it for every player"
        return []
    must, asked, places_said = any(one.deed for one in wants), any("ask" in one.names for one in wants), {name for one in wants for name in one.names}
    what = asked and any(not {*one.names} <= PLAIN for one in wants)  # what is asked for: that has to be in it, not only that something is
    for one in known.entries:
        mine, every, place, where = one.ideas, known.whole[one.key], known.places[one.key], known.wheres[one.key]
        has = whole = shared = 0.0
        met = about = False
        for names, near, full, lacking, deed, anyone in wants:
            hit = next((name for name in names if name in mine), None)
            if hit or not place.isdisjoint(names):
                has += full
                whole += full
                shared += mine[hit] if hit else 0.0
                met = met or deed and bool(hit)
                about = about or not {*names} <= PLAIN
                continue
            fits = KIN if not near.isdisjoint(mine) else ELSE_WHERE if not every.isdisjoint(names) else 0.5 * KIN if not near.isdisjoint(every) or not near.isdisjoint(place) else 0.0
            has += lacking * fits
            whole += lacking if fits else min(lacking, anyone.get(where, lacking))
            met = met or deed and fits > 0.5
            about = about or fits > 0.5 and not {*names} <= PLAIN
        for word in lost:
            whole += LOST
            has += LOST * (word in one.lost)
        if not has:
            continue
        if numbers:
            whole += 1.5
            has += 1.5 * (not numbers.isdisjoint(one.numbers))
        fit = has / (whole + MORE * (max(0.0, one.extra - shared) + OTHER * len(one.lost - lost)))
        if any(name in UNSAID and name not in places_said for name in mine):
            fit *= SILENT
        if must and not met or what and not about:
            fit *= 0.6
        if "not" in words and "not" not in one.words:
            fit *= DENIED
        if numbers and one.numbers and numbers.isdisjoint(one.numbers):
            fit *= CLASH
        if asked != (one.key in known.asks) and (asked or "intalk" in place):  # a question of a talk, and what is none
            fit *= 0.85 if asked else 0.75
        fit = fit * one.trust + SAME * len(words & one.words) / max(1, len(words))
        if fit > least and fit > found.get(one.key, 0):
            found[one.key] = fit
    return [(fit, key) for key, fit in sorted(found.items(), key=lambda item: (-round(item[1], 3), item[0]))[:most]]


PARTS = re.compile(r"\s*(?:[;.!?]|,? and (?:then|also|when|if)\b|,? (?:and|but|then) |, (?=(?:the|he|she|it|they|i|if|when|only|a|an|give|make|take|open|let|then)\b)|,? (?=only (?:if|when|for|to)\b)|"
                   r",? (?=if (?:i|he|she|you|they|(?:the|a) (?:player|pc|hero|speaker|character))(?:'m|'s|'re| am| is| are| has| have)\b))\s*", re.I)


SAID_FIRST = re.compile(r"\b((?:only )?if (?:i|he|she|you|they|(?:the|a) (?:player|pc|hero|speaker|character))(?:'m|'s|'re| am| is| are) (?:an? )?[\w-]+),? (?=(?:then|he|she|it|they|the|a|an|my)\b)", re.I)  # "if I am evil he attacks me"
PRICE = re.compile(r"\bfor (?=\d+ (?:gold|gp|coins?|pieces)\b)", re.I)  # "he heals me for 50 gold"


def parts(question):
    """Two wishes in one: "he only says this once and gives me 100 gold", "the merchant opens his shop only for dwarves" """
    return [part for part in PARTS.split(PRICE.sub("; i pay him ", SAID_FIRST.sub(r"\1; ", question.strip()))) if part and len(part.split()) > 1]
