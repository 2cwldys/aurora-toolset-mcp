"""Whom a statue shows. The game has a dragon, a wyvern, a sphinx, a gargoyle and more of stone, and its plain statue is a man with a shield. That one stood wherever somebody wanted the statue of an eagle, with a
name that said eagle"""
import re

import demands
import furniture
from rooms import wanted

STATUES = ("statue", "great statue")
SHOWS = (  # (the blueprint, whom it shows besides what its name says)
    ("x2_plc_statu_dra", r"dragons?|wyrms?|drakes?"),
    ("x3_plc_statuew", r"wyverns?|dragons?|wyrms?|drakes?"),  # that of the dragon is 13 x 10 m, and this one stands in a hall, too
    ("x0_sphinxstatue", r"sphinx(?:es)?"),
    ("tm_pl_batstatue", r"bats?"),
    ("tm_pl_skullstat", r"skulls?"),
    ("nw_stat_garg", r"gargoyles?"),
    ("x2_plc_statue_mo", r"demons?|devils?|fiends?|monsters?|minotaurs?"),
    ("tm_pl_statdwarfl@0.7", r"dwar(?:f|fs|ves|ven)(?: (?:kings?|lords?|warriors?|fighters?|heroe?s?|thanes?|smiths?|gods?|chiefs?|guards?))?"),
    ("x2_plc_statue_f", r"(?:female |woman |women |lady )(?:knights?|warriors?|fighters?|soldiers?|paladins?)|shieldmaidens?|amazons?|valkyries?"),
    ("x3_plc_gg001", r"(?:arch)?(?:wizards?|mages?|necromancers?|warlocks?|sorcerers?|priests?|scholars?|alchemists?)"),
    ("x2_plc_statue_la", r"lathander|(?:god of the sun|sun gods?)|god of the dawn"),
    ("x3_plc_statuec", r"cyric|knights?|warriors?|soldiers?|guards?|guardians?|paladins?|swordsm[ae]n"),
    ("plc_statue1", r"knights?|warriors?|soldiers?|guards?|guardians?|paladins?"),
    ("nw_plc_seaidol", r"fish(?:es)?|whales?"))
NEAREST = (  # (what nobody has of stone, what comes near it)
    (r"eagles?|falcons?|hawks?|ravens?|crows?|owls?|swans?|vultures?|phoenix(?:es)?|birds?|roosters?|cocks?|geese|goose", "bat"),
    (r"wolf|wolves|bears?|boars?|dogs?|hounds?|cats?|panthers?|tigers?|leopards?|lynx(?:es)?|fox(?:es)?|badgers?|direwol(?:f|ves)|elephants?|mammoths?|rats?", "lion"),
    (r"stags?|deer|bulls?|rams?|goats?|oxen|ox|cows?|donkeys?|mules?|pon(?:y|ies)|camels?|pegas(?:us|i)|centaurs?|elks?|sheep", "horse"),
    (r"griffins?|griffons?|gryphons?|manticores?|chimeras?|hippogriffs?", "sphinx"),
    (r"snakes?|serpents?|cobras?|lizards?|crocodiles?|hydras?|basilisks?|scorpions?|spiders?|insects?|beetles?|frogs?|toads?|turtles?|tortoises?|lizardm[ae]n|lizardfolk|kobolds?", "wyvern"),
    (r"sharks?|seals?|octopus(?:es)?|krakens?|seahorses?|mermaids?|merm[ae]n|merfolk", "dolphin"),
    (r"orcs?|half-?orcs?|ogres?|trolls?|giants?|goblins?|hobgoblins?|bugbears?|golems?|ettins?|cyclops(?:es)?|titans?|imps?|vampires?", "demon"),
    (r"skeletons?|lich(?:es)?|ghouls?|zombies?", "skull"),
    (r"elf|elves|half-?el(?:f|ves)|drow|dryads?|fair(?:y|ies)|pixies?", "woman"),
    (r"halflings?|gnomes?|child|children|boys?", "knight"))
OF = re.compile(r"\b(?:statues?|sculptures?|monuments?)\s+(?:of|to|showing|depicting)\s+", re.I)
CALLED = re.compile(r"\b(?:statue|of|the|a|an|large|small|huge|defaced|flaming|broken)\b|[^a-z' ]", re.I)
MANY = r"(?:an?|the|one|two|three|four|five|six|some|several|\d+|our|their|his|her)"
PIECES = {code.partition("@")[0] for role in STATUES for codes in furniture.ROLES[role].values() for code in codes} | {code.partition("@")[0] for code, _ in SHOWS}  # what the game has, whatever name one got


def whom(words):
    """"roaring dragon" of "a statue of two roaring dragons" or of these words alone, without what stands before it"""
    hit = OF.search(words)
    said = " ".join(re.sub(r"[_-]", " ", (words[hit.end():] if hit else words).lower()).split())
    said = re.sub(rf"^(?:{MANY}\s+)+", "", re.split(r"\s+(?:with|on|in|and|that|which|who|from|at|by|holding|riding)\b|[,.;:]", said)[0])
    return re.sub(r"(?:^| )statues?$", "", said).strip()


def codes_of(words, rows=()):
    """The blueprints that show this one, such as "tm_pl_statdwarfl@0.7". rows: of the palette, whose names count, too: a "Bat Statue", or an "Eagle Statue" of a hak"""
    its = whom(words)
    if not its:
        return []
    own, there = furniture.one_of(its.split()[-1]), {str(row["resref"]).lower() for row in rows}
    named = [str(row["resref"]).lower() for row in rows if re.search(r"\bstatue\b", name := str(row["path"][-1]).lower()) and (kinds := CALLED.sub(" ", name).split()) and own == furniture.one_of(kinds[-1])]
    return list(dict.fromkeys([*named, *(code for code, said in SHOWS if re.search(rf"(?:^|\s)(?:{said})$", its) and (not rows or code.partition("@")[0] in there))]))


def nearest(words):
    """What comes near a figure that nobody has of stone: "bat" for "eagle", or "" if nobody can tell how it should look, as of a founder or a saint"""
    its = whom(words)
    return next((near for said, near in NEAREST if re.search(rf"(?:^|\s)(?:{said})$", its)), "")


def ours(words):
    """Whether make_thing has a shape for it"""
    return any(one(f"a statue of a {whom(words)}") is not None for one in demands.STATUES)


def looks_so(code, words):
    """Whether the game's own statue with this blueprint shows this one. True if nobody knows how that should look, and for all that is no statue of the game's: a made one was made for it"""
    code = code.lower()
    return code not in PIECES or code in {one.partition("@")[0] for one in codes_of(words)} or not (codes_of(words) or nearest(words) or ours(words))


def only_by_name(entry, words):
    """Whether what is placed there is a statue of the game that shows somebody else than these words say: "a statue of an eagle", "a dragon statue" """
    return any(role in STATUES for _, _, role in furniture.spans(words.lower())) and not looks_so(str(entry.get("TemplateResRef", "")), words)


def shown(words):
    """The same as furniture.shown, and "a dragon statue" is that of a dragon, too"""
    out = furniture.shown(words)
    for ask in furniture.asked(words):
        its = ask.before.split()[-1:]
        if ask.role in STATUES and its and not any(one == ask for one, _ in out) and (codes_of(its[0]) or nearest(its[0]) or ours(its[0])):
            out.append((ask, f"{its[0].capitalize()} Statue"))
    return out


def picked(asks, those, rows, tries=0):
    """The same asks for furniture, with the blueprint that shows whom a statue shall show: ("statue=x2_plc_statu_dra", 1, "middle"), and the same those with that role. those: of shown. tries: so many times
    there was no room for it, and the next one that shows it may be smaller"""
    asks, out = list(asks), []
    for ask, name in those:
        n = next((n for n, (role, many, where) in enumerate(asks) if role == ask.role and many and where == ask.where), None)
        if ask.role not in STATUES or n is None or not (codes := codes_of(name, rows)):
            out.append((ask, name))
            continue
        role, many, where = asks[n]
        its, one = min(many, wanted(ask)), f"{role}={codes[min(tries, len(codes) - 1)]}"
        asks[n:n + 1] = [(one, type(many)(its), where), *([(role, type(many)(many - its), where)] if many > its else [])]
        out.append((ask._replace(role=one), name))
    return asks, out


def fitting(asks, those, rows, furnish):
    """furnish(asks) with the statues that show whom they shall show -> (what it gave, those with their roles). Once more with a smaller one if the first found no room"""
    if not any(ask.role in STATUES for ask, _ in those):
        return furnish(asks), those
    made, seen = None, []
    for tries in range(3):
        some, named = picked(asks, those, rows, tries)
        if some in seen:
            break
        seen.append(some)
        again = furnish(some)
        if made is None or again and len(again.missing) < len(made[0].missing if made[0] else again.missing):
            made = again, named
        if not again or not any(role.partition("=")[0] in STATUES and "=" in role for role, *_ in again.missing):
            break
    return made


def too_large(those, missing, store):
    """How much room a statue of the game takes for which there was none -> [a line]"""
    out = []
    for role in dict.fromkeys(role for role, *_ in missing if "=" in role and role.partition("=")[0] in STATUES):
        its = store(*furniture.pick(role, "", None))
        name = next((name for ask, name in those if ask.role == role), "Statue").lower()
        out.append(f"The {name} that the game has takes {its.wide:.0f} x {its.deep:.0f} m: a larger room or a place outside has room for it" + (f", and sculpt(\"a {name}\") makes a smaller one" if " of " in name else ""))
    return out


def told(those, area, puts, missing, store):
    """What to say of statues that only bear the name of what they should show, and of those that are too large -> [a line]. puts: as housing.with_names gives them"""
    out = too_large(those, missing, store)
    for name in dict.fromkeys(name for ask, name in those if ask.role in STATUES):
        if all(looks_so(one["what"], name) for one in puts if one.get("called") == name):
            continue
        its = whom(name)
        one = f"a statue of {name.split(' of ', 1)[1]}" if " of " in name else f"a statue of {'an' if its[0] in 'aeiou' else 'a'} {its}"
        if ours(name):
            out.append(f"NOT as said: it only bears the name of {one.removeprefix('a statue of ')}, and shows somebody else. make_thing(what=\"{one}\", area=\"{area}\") makes one that looks so")
        else:
            out.append(f"NOT as said: nobody has {one}, so what stands there only bears the name and shows somebody else. The nearest there is: \"a statue of a {nearest(name)}\". sculpt(\"{one}\") makes one of its own")
    return out
