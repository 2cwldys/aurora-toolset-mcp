"""A property of the user's own for weapons, armor and other things, from a sentence: its row in itempropdef.2da, on which kinds of things it can be (itemprops.2da), its choices and strengths, its texts, and what it does.

The game does nothing for a property that it doesn't know: its own Material, Quality and Additional Property are such names without a deed. So each of ours brings along what the game does know. prop_parts.2da says for
every choice and strength which of the game's effects belong to it, and they stand on the thing beside it: itemeffects.py puts them there, or the script prop_put_on when a player puts on what got only the name of the
property, in the toolset or by a script. What no effect of the game can do happens on a hit, by a spell of its own in iprp_onhitspell.2da, the way the game's Flame Weapon burns. Both need nothing that runs all the time."""
import re
from typing import NamedTuple

import callings
import hakbox
import itemeffects
import ownskills
import palette
import reckoning
import rulebench
import rulelist
import spellbook
from callings import capital
from itemeffects import NONE, PARTS
from ownskills import listed
from reading import part
from rulebench import PUT_ON, label, short_code
from spellbook import Words
from switcher import Kind

FIRST = 88  # rows of itempropdef.2da below are the game's
WHAT = r"(?:propert(?:y|ies)|enchantments?)"
COLUMNS = {  # how people call the kinds of things, by the columns of itemprops.2da: the game knows no finer ones
    "0_Melee": (("melee weapons",), r"melee weapons?|(?:long|short|great|bastard)?swords?|blades?|(?:great|battle|hand)?axes?|(?:war)?hammers?|maces?|daggers?|flails?|spears?|scythes?|clubs?|halberds?"),
    "3_Staves": (("staves",), r"staffs?|staves|quarterstaffs?"), "2_Thrown": (("throwing weapons",), r"thrown weapons?|throwing (?:weapons?|axes?)|darts?|shurikens?"),
    "1_Ranged": (("bows", "slings"), r"ranged weapons?|(?:long|short|cross)?bows?|slings?"), "5_Ammo": (("ammunition",), r"ammunition|ammo|arrows?|bolts?|bullets?"),
    "21_Glove": (("gloves",), r"gloves?|gauntlets?"), "14_Claw": (("the claws of creatures",), r"claws?|bites?"), "6_Arm_Shld": (("armor", "shields"), r"armou?rs?|shields?|clothes|clothing|robes?"),
    "7_Helm": (("helmets",), r"helmets?|helms?|hats?|crowns?"), "16_Misc": (("rings", "amulets", "cloaks", "boots", "belts", "bracers"), r"rings?|amulets?|necklaces?|cloaks?|boots|belts?|bracers?|jewel(?:le)?ry|jewels?"),
    "13_Hide": (("their hides",), r"(?:creature )?(?:hides?|skins?)")}
WEAPONS = ("0_Melee", "3_Staves", "2_Thrown", "1_Ranged", "5_Ammo", "21_Glove", "14_Claw")
SOME = {r"weapons?": WEAPONS, r"items?|things?|everything|anything": tuple(COLUMNS), **{said: (column,) for column, (_, said) in COLUMNS.items()}}
THING = f"(?:{'|'.join(SOME)})"
HIT = r"(?:(?:on|with|at) (?:a|an|each|every|any) (?:successful )?(?:hit|strike|blow)|on[- ]hits?|(?:each|every|any) (?:hit|strike|blow)|(?:when(?:ever)?|if|each time|every time) (?:it|one|somebody|someone|the (?:wielder|wearer|weapon|blade|armou?r|foe|enemy|target)) " \
      r"(?:is |gets )?(?:hits?|strikes?|struck)(?: (?:somebody|someone|a foe|an enemy))?|(?:who(?:ever)?|those who|anyone who|foes who|enemies who) (?:strikes?|hits?|attacks?|is (?:hit|struck))(?: (?:it|the wearer|one|you))?)"
CHANCE = r"(?:with )?(?:a |an )?(?:chance of )?(?P<p>\d+) ?(?:%|percent)(?: (?:chance|of the time))?(?: (?:to|that|of|for))?"
HARD = r"(?:(?:against|at|with) (?:a )?)?(?:dc|difficulty)(?: of)?\s*=?\s*(?P<dc>\d+)"
KINDS = {"lightning": 9, "electricity": 9, "electric": 9, "shock": 9, "ice": 7, "frost": 7, "holy": 8, "magic": 5, "negative": 11, "positive": 12, "sound": 13, "flame": 10}  # besides what the tables call them
FOES = {"evil": 5, "good": 4, "lawful": 2, "chaotic": 3}  # rows of iprp_aligngrp.2da
SAFE = {"fear": 5, "poison": 3, "poisons": 3, "disease": 4, "diseases": 4, "sneak attacks": 0, "backstabs": 0, "critical hits": 8, "criticals": 8, "mind spells": 2, "mind-affecting spells": 2, "mind affecting spells": 2, "charm": 2,
        "paralysis": 7, "knockdown": 6, "death magic": 9, "level drain": 1, "ability drain": 1}  # rows of iprp_immunity.2da
SAVES = {"fear": 8, "poison": 13, "disease": 5, "death": 4, "mind": 11, "mind spells": 11, "divine": 6}  # and of iprp_saveelement.2da, besides the kinds of damage
STRIKES = {"sleep": 0, "asleep": 0, "stun": 1, "hold": 2, "paralyz": 2, "paralys": 2, "confus": 3, "daz": 5, "doom": 6, "fear": 7, "frighten": 7, "scare": 7, "slow": 9, "silenc": 14, "deaf": 15, "blind": 16}  # of iprp_onhit.2da: those that last
FLAGS = {r"hast(?:e|es|ed)": 35, r"(?:dark ?vision|sees? in the dark)": 26, r"true (?:see?ing|sight)": 71, r"(?:freedom(?: of movement)?|free movement)": 75, r"(?:keen(?: edge)?)": 43, r"improved evasion": 38, r"mind ?blank": 46, r"holy avenger": 36}
COLORS = {"blue": 0, "yellow": 1, "golden": 1, "purple": 2, "violet": 2, "red": 3, "green": 4, "orange": 5, "white": 6}
TIMES_A_DAY = {"once": 8, "1": 8, "twice": 9, "2": 9, "three": 10, "3": 10, "four": 11, "4": 11, "five": 12, "5": 12}
WHO = r"(?:(?:the|its|his|her|their|one's) )?(?:wielder|bearer|owner|wearer|user|holder)"
IDLE = {*("a an the it its that which who also and with gives give grants grant has have makes make lets does deals deal adds add more extra additional another bonus of to on in at is are for one when while worn held wielded put wears wear "
          "wielder bearer owner wearer user holder property properties enchantment enchantments so then too new own my called named only all any every each strong strength choice against foes enemies").split()}
SPELL = {"School": "V", "Range": "S", "VS": "-", "MetaMagic": "0x00", "TargetType": "0x7f", "Innate": "3", "ConjTime": "0", "ConjAnim": "hand", "CastAnim": "out", "CastTime": "1000", "Proj": "0", "ItemImmunity": "0", "UserType": "4",
         "UseConcentration": "0", "SpontaneouslyCast": "0", "HasProjectile": "0", "IconResRef": "IR_USE"}  # as the game's own row 700, by which a hit does what a script says


class NotSoMuch(ValueError):
    """The game has this effect, but not of that strength"""


class Part(NamedTuple):
    """An effect of the game that belongs to a property of ours: rows of itempropdef.2da and of the tables that it names"""
    gives: int
    about: int = 0
    much: int = 0
    more: int | None = None


def called(text, title=""):
    things = "|".join((THING, r"an?|the|my|our|new|own|custom|special|another|magic(?:al)?"))
    return ownskills.called(text, title, WHAT, things, "a weapon property called Frostbite: +1d6 cold damage, and on a hit a chance of 25 % to slow for 3 rounds")


def called_things(columns):
    return listed([name for c in columns for name in COLUMNS[c][0]] or ["nothing"])


def things_in(words):
    """Takes out for which things it is -> [column of itemprops.2da], [] if nobody said so"""
    out = []
    add = lambda said: out.extend(column for name in re.findall(THING, said) for pattern, columns in SOME.items() if re.fullmatch(pattern, name) for column in columns if column not in out)
    if hit := words.take(rf"(?:(?:an?|the|my|our|new|own|custom|special|magic(?:al)?)\s+)*({THING}\s+)?{WHAT}(?:\s+(?:that|which))?"):
        add(hit[1] or "")
    for hit in words.every(rf"(?:only )?(?:for|on|of) (?:(?:all|any|every|my|an?) )*({THING}(?:\s*(?:,|and|or|&)\s*(?:(?:and|or|all|any) )*{THING})*)(?! damage)(?: only)?"):
        add(hit[1])
    return out


class Reader:
    """What the game has an effect for, taken out of words. book: the tables as the module will have them"""
    def __init__(self, book, haks):
        self.book, self.effects = book, itemeffects.Effects({"BaseItem": 1}, book)
        self.skills = ownskills.rows_of(book.rules)
        named = lambda table, *columns: {name.lower(): n for n, row in enumerate(book.rows(table)) for column in columns if str(row.get(column)).isdigit() and (name := palette.text_of(int(row[column])).strip())}
        self.damage = {re.sub(" energy$", "", name): n for name, n in named("iprp_damagetype", "Name").items()} | KINDS
        self.races = {called: n for name, n in named("racialtypes", "Name", "NamePlural").items() if len(name) > 2 for called in (name, callings.many_of(name))}
        self.abilities, classes = named("iprp_abilities", "Name"), named("classes", "Name")
        self.classes = {called: n for name, n in classes.items() for called in (name, callings.many_of(name))}
        self.haks, self.notes = haks, []

    def one_of(self, names):
        return "|".join(sorted(map(re.escape, names), key=len, reverse=True)) or "-"

    def row(self, effect, said):
        """The row for so much of an effect: "1d6", "+2", "50%" """
        rows = self.effects.values(effect)
        if (found := next((n for n, name in rows.items() if re.match(rf"(?:DC=|Resist |Soak )?{re.escape(said)}(?![\dd])", name)), None)) is None:
            raise NotSoMuch(f"The game has no {self.name(effect)} of {said}. There is: {', '.join(rows.values())}. Nothing was made.")
        return found

    def name(self, effect):
        return itemeffects.names_in(self.book.rows("itempropdef")).get(effect, f"effect {effect}")

    def foe(self, hit):
        """-> (0 for all, 1 for a race, 2 for people of a kind of alignment; its row)"""
        said = (hit["foe"] or "").strip()
        return (0, 0) if not said else (2, FOES[said]) if said in FOES else (1, self.races[said])

    def plain(self, text):
        """-> ([Part], the words that are left) of something that the game itself can do"""
        words, out = Words(re.sub(r"(?<=\d)\s*/\s*(?=\+?\d)", "/", text)), []
        kind, foe = self.one_of(self.damage), rf"(?: (?:against|vs\.?|versus) (?:(?:all|an?|the) )*(?P<foe>{self.one_of([*FOES, *self.races])})(?: (?:creatures?|people|foes?|enemies|ones|beings))?)?"
        add = lambda *part: out.append(Part(*part))
        signed = lambda up, down, hit, about=0: add(down if hit["n"][0] == "-" else up, about, self.row(down if hit["n"][0] == "-" else up, hit["n"] if hit["n"][0] in "+-" else f"+{hit['n']}"))
        for hit in words.every(r"(?:damage reduction|reduces? (?:all )?damage)(?: (?:of|by))? (?P<soak>\d+)/\+?(?P<n>\d+)"):
            add(22, self.kind(22, f"+{hit['n']}"), self.row(22, hit["soak"]))
        for hit in words.every(r"\+?(?P<n>\d+d\d+|\d+)(?: (?:more|extra))?(?: points? of)?(?: damage)? (?:on|with|for) (?:an? |all )?critical(?: hit)?s?|massive criticals?(?: (?:of|for))? \+?(?P<n2>\d+d\d+|\d+)"):
            add(74, 0, self.row(74, hit["n"] or hit["n2"]))
        for hit in words.every(rf"(?:{HIT} )?\+?(?P<n>\d+d\d+|\d+)(?: (?:more|extra|additional))?(?: points? of)?(?: (?P<kind>{kind}))?(?: energy)? damage{foe}(?: {HIT})?"):
            what, row = self.foe(hit)
            if not hit["kind"]:
                self.notes.append("Nobody said which kind of damage, so it is magical. Fire, cold, acid, lightning, sonic, holy, negative, bludgeoning, piercing or slashing can be said")
            sort = self.damage[hit["kind"] or "magic"]
            add(*((16, sort, self.row(16, hit["n"])) if not what else (18 if what == 1 else 17, row, self.row(18, hit["n"]), sort)))
        for hit in words.every(rf"(?P<n>[+-]\d+)(?: bonus)?(?: (?:to|on))?(?: (?:all )?(?:attacks?(?: rolls?| bonus)?|to hit)){foe}"):
            what, row = self.foe(hit)
            signed((56, 58, 57)[what], 60, hit, row)
        for hit in words.every(rf"(?P<n>[+-]\d+) enhancement(?: bonus)?{foe}"):
            what, row = self.foe(hit)
            signed((6, 8, 7)[what], 10, hit, row)
        for hit in words.every(rf"(?P<n>[+-]\d+)(?: bonus)?(?: (?:to|on))? (?:ac|armou?r(?: class| bonus)?|defen[cs]e)\b{foe}"):
            what, row = self.foe(hit)
            signed((1, 4, 2)[what], 28, hit, row)
        for names, up, down in ((self.abilities, 0, 27), (self.skills, 52, 29)):
            one = self.one_of(names)
            for hit in words.every(rf"(?P<n>[+-]\d+)(?: bonus)?(?: (?:to|on|in))?(?: the)?(?: skills?)? (?P<x>(?:{one})(?:\s*(?:,|and|&)\s*(?:(?:and|to|on|in) )*(?:{one})(?![\w'-]))*)(?: skills?)?"):
                for name in re.findall(rf"(?<![\w'-])(?:{one})(?![\w'-])", hit["x"]):
                    signed(up, down, hit, names[name])
        for hit in words.every(r"(?P<n>[+-]\d+)(?: bonus)?(?: (?:to|on))?(?: all)? (?P<x>will|reflex|fort(?:itude)?)(?: sav(?:es?|ing throws?))?"):
            signed(41, 50, hit, {"f": 1, "w": 2, "r": 3}[hit["x"][0]])
        for hit in words.every(rf"(?P<n>[+-]\d+)(?: bonus)?(?: (?:to|on))?(?: all)? sav(?:es?|ing throws?)(?: (?:against|vs\.?) (?P<x>{self.one_of([*SAVES, *self.damage])}))?"):
            named = {name.lower(): n for n, name in self.effects.kinds(40).items()}
            about = SAVES.get(hit["x"]) or named.get({n: name.lower() for n, name in self.effects.kinds(16).items()}.get(self.damage.get(hit["x"])), 0) if hit["x"] else 0
            signed(40, 49, hit, about)
        for hit in words.every(rf"regenerat(?:es?|ion|ing)(?: of)? \+?(?P<n>\d+)(?!d)(?: (?:hit points?|hp))?(?: (?:each|every|per|a) round)?|heals?(?: {WHO})? \+?(?P<n2>\d+)(?!d)(?: (?:hit points?|hp))? (?:each|every|per|a) round"):
            add(51, 0, self.row(51, f"+{hit['n'] or hit['n2']}"))
        for hit in words.every(rf"(?:{HIT} )?(?:(?:it )?heals? {WHO}(?: (?:by|for))?(?: \+?(?P<n>\d+)(?!d))?|(?:vampiric(?: regeneration)?|(?:drinks?|drains?|steals?) (?:life|blood)|{WHO} (?:is healed|heals)(?: (?:by|for))?)(?: \+?(?P<n2>\d+)(?!d))?)(?: (?:hit points?|hp))?(?: {HIT})?"
                               r"(?! \d+d)"):
            if not (hit["n"] or hit["n2"]):
                self.notes.append("Nobody said how much of a hit heals, so it is 2. \"heals the wielder 5\" changes it")
            add(67, 0, self.row(67, f"+{hit['n'] or hit['n2'] or 2}"))
        for hit in words.every(rf"immun(?:e|ity) (?:to|against) (?P<x>(?:{self.one_of(SAFE)})(?:\s*(?:,|and|or)\s*(?:(?:and|or|to) )*(?:{self.one_of(SAFE)}))*)"):
            for name in re.findall(self.one_of(SAFE), hit["x"]):
                add(37, SAFE[name])
        for hit in words.every(rf"(?P<n>\d+) ?(?:%|percent) (?:immun(?:e|ity)|resist(?:s|ant|ance)?|protection) (?:to|against|from) (?P<x>{kind})(?: energy)?(?: damage)?"):
            add(20, self.damage[hit["x"]], self.row(20, f"{hit['n']}%"))
        for hit in words.every(rf"vulnerab(?:le|ility) to (?P<x>{kind})(?: by)?(?: (?P<n>\d+) ?(?:%|percent))?|(?P<n2>\d+) ?(?:%|percent) vulnerab(?:le|ility) to (?P<x2>{kind})"):
            add(24, self.damage[hit["x"] or hit["x2"]], self.row(24, f"{hit['n'] or hit['n2'] or 25}%"))
        for hit in words.every(rf"resist(?:s|ant|ance)?(?: (?:to|against))? (?P<x>{kind})(?: damage)?(?: (?:of|by))? (?P<n>\d+)|(?P<x2>{kind}) resist(?:ant|ance) (?P<n2>\d+)|resist(?:s|ance)? (?P<n3>\d+) (?:to |against )?(?P<x3>{kind})(?: damage)?"):
            add(23, self.damage[hit["x"] or hit["x2"] or hit["x3"]], self.row(23, hit["n"] or hit["n2"] or hit["n3"]))
        for hit in words.every(r"spell resistance(?: of)? (?P<n>\d+)|(?P<n2>\d+) spell resistance"):
            add(39, 0, self.row(39, hit["n"] or hit["n2"]))
        for said, effect in FLAGS.items():
            if words.take(said):
                add(effect)
        if hit := words.take(rf"(?:gives?|sheds?|casts?|shines?(?: with)?|glows?(?: with| in)?)(?: an?)?(?: (?P<how>dim|low|bright))?(?: (?P<x>{self.one_of(COLORS)}))?(?: light)?(?<! glows)|(?:an? )?(?P<how2>dim|low|bright)? ?(?P<x2>{self.one_of(COLORS)}) light"):
            if re.search("light|glow|shine", hit[0]) or hit["x"]:
                add(44, 0, {"dim": 1, "low": 2, "bright": 4}.get(hit["how"] or hit["how2"], 3), COLORS.get(hit["x"] or hit["x2"], 6))
        self.strikes(words, add)
        for hit in words.every(rf"only (?:(?:usable|useable|works?) )?(?:for|by) (?:(?:an?|the|people|those|who|are|of) )*(?:(?P<class>{self.one_of(self.classes)})|(?P<foe>{self.one_of([*FOES, *self.races])}))(?: (?:characters?|people|ones|creatures))?"):
            what, row = (3, self.classes[hit["class"]]) if hit["class"] else self.foe(hit)
            add({1: 64, 2: 62, 3: 63}[what], row)
        return out, [word for word in re.findall(r"[a-z][\w'-]*|[+-]?\d[\w+/%]*", words.text) if word not in IDLE]

    def kind(self, effect, name):
        found = next((n for n, one in self.effects.kinds(effect).items() if one.lower() == name.lower()), None)
        if found is None:
            raise ValueError(f"The game has no {self.name(effect)} for {name}. There is: {', '.join(self.effects.kinds(effect).values())}. Nothing was made.")
        return found

    def strikes(self, words, add):
        """On Hit, as the game has it: a few afflictions, each with a chance that goes with how long it lasts, and a difficulty in steps of two. What asks for another number is no work for it"""
        before = words.text
        long = {name: n for n, name in itemeffects.names_in(self.book.rows("iprp_onhitdur")).items()}
        some = self.one_of(STRIKES)
        lasts = r"(?: for (?P<rounds>\d+) rounds?)?"
        for hit in words.every(rf"(?:{HIT},? )?(?:{CHANCE} )?(?:(?:it|to|puts?|is|are|the (?:target|foe|enemy|victim)|them|whoever is hit) )*(?P<x>{some})(?:s|es|ed|ing|en|ens|ened|e|ion|ness)?"
                               rf"(?: (?:it|them|the (?:target|foe|enemy|victim)|to sleep))?{lasts}(?:,? {HARD})?(?: {HIT})?"):
            fits = [n for name, n in long.items() if (not hit["p"] or name.startswith(f"{hit['p']}%")) and (not hit["rounds"] or re.search(rf"\b{hit['rounds']} Round", name))]
            hard = next((n for n, name in self.effects.values(48).items() if name == f"DC={hit['dc'] or 14}"), None)
            if not fits or hard is None or not re.search(HIT, before):
                words.text = before
                return
            add(48, STRIKES[hit["x"]], hard, fits[len(fits) // 2] if not (hit["p"] or hit["rounds"]) else fits[0])


def clauses_of(text):
    return [part.strip(" ,") for part in re.split(r"\s*[.;:]\s+|\s*,\s*(?:and\s+)?|\s+and\s+(?=(?:it|the|who(?:ever)?|on|when(?:ever)?|with|gives?|heals?|also|has|makes?|is|drinks?)\b|[+-]?\d)", f"{text} ") if part.strip(" ,.;:")]


def parted(text, reader):
    """-> ([Part] of what the game can do, [clause of what happens on a hit], [clause of the rest])"""
    clauses, parts, hits, rest, n, hit = clauses_of(text), [], [], [], 0, False
    while n < len(clauses):
        more = hit and re.match(r"\d", clauses[n])  # "on a hit slow for 2 rounds, 2d6 fire damage": it belongs to what was said before
        for end in range(len(clauses), n, -1) if not more else ():
            said = ", ".join(clauses[n:end])
            kept = list(reader.notes)
            try:
                found, left = reader.plain(said)
            except NotSoMuch:
                if end > n + 1:
                    continue
                if not re.search(r"\d damage|\d \w+(?: energy)? damage", said) or re.search("against|critical", said):
                    raise
                found, left = [], ["damage"]  # so much of it no effect has: a script does it on a hit
                hit = True
            if found and not left:
                parts, n, hit = parts + found, end, False
                break
            reader.notes[:] = kept
        else:
            clause = clauses[n]
            hit = bool(more or hit and re.search(r"\d damage|\d \w+(?: energy)? damage", clause) or re.search(rf"\b{HIT}", clause) or hit and not re.match(r"(?:it )?(?:also|gives?|has)\b|\+", clause))
            (hits if hit else rest).append(clause)
            n += 1
    return parts, hits, rest


# ---- what happens on a hit --------------------------------------------------------------------------------------------------
def script_for(spells, name):
    """(the row of spells.2da that a hit of this name has already or None, the name of its script, which no other hit has)"""
    at, script = spells.column("Label"), spells.column("ImpactScript")
    row = next((n for n, one in enumerate(spells.rows) if str(one[at] or "") == name), None)
    if row is not None:
        return row, str(spells.rows[row][script]).lower()
    used, code = {str(one[script] or "").lower() for one in spells.rows}, f"hit_{short_code(name.removeprefix('OnHit_'), 8)}"
    return None, next(one for one in (code, *(f"{code}{n}" for n in range(2, 100))) if one not in used)


def on_a_hit(bench, name, clauses, k, worn=False):
    """Makes what only a script can do: a spell that comes with a hit -> ([its rows in iprp_onhitspell.2da], what it does, in words). k: which strength it is, 0 for the first, worn: it is on armor, and
    who strikes the wearer is the one it happens to"""
    text = " , ".join(clauses)
    words = Words(text)
    chance, hard = words.take(CHANCE), words.take(HARD)
    for _ in words.every(HIT):
        pass
    text = re.sub(rf"\b{WHO}\b", "the caster", words.text)
    text = re.sub(r"\b(?:the |its |an? )?(?:foe|enemy|victim|attacker|one (?:who is )?(?:struck|hit)|whoever is (?:struck|hit)|opponent|striker)\b", "the target", text)
    own = [" ".join(hit[0].split()) for hit in re.finditer(r"(?:heals? the caster|the caster (?:is healed|heals|gets|gains|becomes|is))[^,]*", text)]  # what the one gets who strikes, and what the one who is struck
    others = re.sub(r"(?:heals? the caster|the caster (?:is healed|heals|gets|gains|becomes|is))[^,]*", " ", text)
    out, said = [], []
    for sentence, mine in ((others, False), (", ".join(own), True)):
        if not re.search(r"\w", re.sub(r"\b(?:and|it|also|the|target)\b", "", sentence)):
            continue
        title = name + (" (oneself)" if mine else "")
        spell = spellbook.understood(f"{'self only, ' if mine else ''}{sentence.replace('heals the caster', 'heals').replace('the caster', '')}, wizard 5" if mine else f"{sentence}, wizard 5", title, bench.haks, bench.creatures, bench.sounds)
        lost = [word for word in spell.unused if word not in IDLE]
        if lost or spell.empty or not (spell.damage or spell.heal or spell.does or spell.cures):
            raise ValueError(f'"{", ".join(clauses)}": {"nothing here knows what " + listed(lost) + " is on a hit" if lost else "no word of it says what a hit does"}. What works: damage ("2d6 fire damage to all around"), heal, stun, slow, '
                             f'blind, sleep, fear, silence, knockdown-like effects that a spell of the user\'s own could have, see guide("spells"), and the game\'s own effects, see study_2da("itempropdef"). Nothing was made.')
        if not spell.radius and spell.way != "self":
            spell.way = "self" if not spell.harms and "target" not in sentence else "touch"
        spell.resist = spell.resist if "resistance" in sentence else False
        if spell.damage and not any(spellbook.DOES[key].harms for key, *_ in spell.does) and not hard and not re.search(r"\bsav(?:e|es|ing)\b|\bhal(?:f|ves)\b", sentence):
            spell.save, spell.half = "none", None  # who is hit is hit: no other harm of a weapon can be dodged either
        spell.sentence = " ".join(re.sub(r"[ ,]*,[ ,]*", ", ", sentence).split()).strip(" ,")
        spells, sign = bench.change("spells"), f"OnHit_{label(title)}"
        row, spell.code = script_for(spells, sign)
        row = hakbox.new_row(spells) if row is None else row
        scripts = spellbook.scripts(spell, row, spellbook.look_of(spell, bench.fx)[0], ("GetHitDice(oCaster)", "STRENGTH"))
        dc = int(hard["dc"]) if hard else 14 + 2 * k
        scripts = {file: re.sub(r"int nDC = [^;]*;", f"int nDC = {dc};", code_) for file, code_ in scripts.items()}
        if chance and int(chance["p"]) < 100:
            scripts[spell.code] = re.sub(r"(void main\(\)\n\{\n)", rf"\g<1>    if (Random(100) >= {int(chance['p'])})  // it has a chance of {int(chance['p'])} %\n        return;\n", scripts[spell.code])
        bench.scripts.update(scripts)
        old = dict(zip(spells.columns, spells.rows[row]))
        cells = {**SPELL, "Label": sign, "Name": bench.text(name, old.get("Name")), "ImpactScript": spell.code, "School": spell.school or "V", "HostileSetting": "1" if spell.harms else "0"}
        spells.rows[row] = [cells.get(c) for c in spells.columns]
        rows = bench.tables("iprp_onhitspell")
        was = next((dict(zip(rows.columns, one)) for one in rows.rows if str(one[rows.column("SpellIndex")]) == str(row)), {})
        out.append(bench.put("iprp_onhitspell", "SpellIndex", str(row), {c: v for c, v in {"Label": sign, "Name": bench.text(name, was.get("Name")), "SpellIndex": str(row), "Cost": "3"}.items() if c in rows.columns}, 1))
        does = re.sub(r"^[^.]*\. ", "", spellbook.story(spell))  # the first sentence tells how it is cast
        one = "wearer" if worn else "wielder"
        does = does.replace("The caster", f"The {one}").replace("the caster", f"the {one}").replace("The target", "Who strikes" if worn else "The target")
        said.append(does + (f" The difficulty of the save is {dc}." if spell.harms and spell.save not in ("", "none") else ""))
    if not out:
        raise ValueError(f'"{", ".join(clauses)}": no word of it says what a hit does. Such as "on a hit 2d6 fire damage to all around". Nothing was made.')
    return out, f"{'When somebody strikes the wearer' if worn else 'On a hit'}{f', with a chance of {chance['p']} %' if chance else ''}: {' '.join(said)}"


# ---- the property -----------------------------------------------------------------------------------------------------------
def the_property(bench, text, title=""):
    """Makes a property -> (spellbook.Made, a sentence for somebody who could have it)"""
    title, rest = called(text, title)
    if len(title) > 40:
        raise ValueError(f"{title!r} is too long for the name of a property: 40 letters at most. Nothing was made.")
    book = reckoning.Book(bench.haks)
    reader, words = Reader(book, bench.haks), Words(rest)
    wanted = things_in(words)
    table = bench.change("itempropdef")
    at, name = table.column("Label"), label(title)
    old = next((n for n, row in enumerate(table.rows) if n >= FIRST and str(row[at] or "").lower() == name.lower()), None)
    there = next((n for n, one in itemeffects.names_in([dict(zip(table.columns, row)) for row in table.rows]).items() if one.lower() == title.lower() and n != old), None)
    if there is not None:
        raise ValueError(f'{"The game" if there < FIRST else "One of the haks of the module"} has a property {title} already (row {there} of itempropdef.2da). Give yours another name. Nothing was made.')
    was = bench.cells("itempropdef", old) if old is not None else {}
    options = callings.options_in(words)
    sentence = re.sub(r"\s+,", ",", words.text).strip(" ,.:;")
    row = old if old is not None else max(len(table.rows), len(bench.tables("itemprops").rows), FIRST)
    numbers = [re.findall(r"[+-]?\d+(?:d\d+)?%?", step) for step in callings.steps_of(sentence)]
    strengths = [", ".join(dict.fromkeys(one[n] for n in range(len(one)) if len({row_[n] for row_ in numbers if n < len(row_)}) > 1)) or f"Step {k + 1}" for k, one in enumerate(numbers)] if len(numbers) > 1 else []
    code, made = short_code(title, 11), []
    for a, option in enumerate(options):
        spoken = sentence
        if option:
            spoken, typed = re.subn(r"(?<=\d) (?:points? of )?damage", f" {option} damage", sentence)
            spoken = re.sub(r"\s*(?:of )?\{of\}" if typed else r"\{of\}", "" if typed else option, spoken)
        steps = callings.steps_of(spoken)
        for k, step in enumerate(steps):
            parts, hits, others = parted(step, reader)
            if others or not (parts or hits):
                lost = ", ".join(others) or step
                raise ValueError(f'"{lost}": the game has no effect of a thing that does this. It has bonuses ("+1d6 fire damage against elves", "+2 armor", "+4 lore", "+1 will saves"), protection ("resist cold 10", "immune to fear", "50% immune to fire"), '
                                 f'"regenerates 1", "heals the wielder 3", "haste", "darkvision", "keen", "blue light", and what happens "on a hit". study_2da("itempropdef") lists all. For what a person can do make a feat. Nothing was made.')
            says = ""
            if hits:
                rows, says = on_a_hit(bench, " ".join(filter(None, [title, option.title(), strengths[k] if strengths else ""])), hits, k, bool(wanted) and {*wanted} <= {"6_Arm_Shld", "13_Hide"})
                parts = parts + [Part(82, one, 4) for one in rows]
            made.append((a, k, parts, says))
    many = len(strengths) or 1
    allowed = where(bench, [part for *_, parts, _ in made for part in parts], wanted, reader)
    # the rows and tables
    cells = {"Name": bench.text(title, was.get("Name")), "Label": name, "SubTypeResRef": None, "Cost": "0", "CostTableResRef": "0", "Param1ResRef": None, "GameStrRef": bench.text(f"{title}{': ' if len(options) > 1 or many > 1 else ' '}", was.get("GameStrRef"))}
    if len(options) > 1:
        cells["SubTypeResRef"] = f"ipx_{code}".upper()
        bench.files[f"ipx_{code}.2da"] = rulebench.table_of(["Name", "Label", "Cost"], [[bench.text(option.title()), label(option), "0"] for option in options])
    if many > 1:
        file = f"ipc_{code}"
        bench.files[f"{file}.2da"] = rulebench.table_of(["Name", "Label", "Cost"], [[None, "Random", "0"], *([bench.text(one), label(one) or f"Step_{k + 1}", "0"] for k, one in enumerate(strengths))])
        cells["CostTableResRef"] = str(bench.put("iprp_costtable", "Name", file.upper(), {"Name": file.upper(), "Label": name[:30], "ClientLoad": "0"}, 31))
    does = []
    for a, k, parts, says in made:
        lead = " ".join(filter(None, [options[a].title(), strengths[k] if many > 1 else ""]))
        does.append((f"{lead}: " if lead else "") + "; ".join([*(shown(part, reader) for part in parts if part.gives != 82 or not says), *([says] if says else [])]))
    about = f"{title}: " + "\n".join(does) if len(does) == 1 else f"{title}.\n" + "\n".join(does)
    cells["Description"] = bench.text(about, was.get("Description"))
    for one, those in ((table, cells), (bench.change("itemprops"), {**{column: "1" for column in allowed}, "StringRef": cells["Name"], "Label": name})):
        while len(one.rows) <= row:
            one.rows.append([None] * len(one.columns))
        one.rows[row] = [those.get(c) for c in one.columns]
    remembered(bench, row, title, made, len(options) > 1, many > 1)
    bench.scripts[PUT_ON] = SCRIPT
    notes, missing = list(dict.fromkeys(reader.notes)), [c for c in wanted if c not in allowed]
    if missing and len(wanted) < len(COLUMNS):
        notes.append(f"Not for {called_things(missing)}: the game doesn't have all of that there")
    if wanted == ["0_Melee"] and not re.search(r"(?i)melee", text):
        notes.append("The game only knows melee weapons as one kind: the toolset offers it for all of them")
    if not wanted:
        notes.append("Nobody said for which things it is. \"a weapon property\", \"for rings and amulets\" keeps it to them")
    first = f"{title}{f' > {options[0].title()}' if len(options) > 1 else ''}"
    call = f'effects=[{{"effect": "{first}"{f""", "value": "{strengths[0]}" """.rstrip() if many > 1 else ""}}}]'
    said = [f"{'Changed' if old is not None else 'Made'} the property {title}: row {row} of itempropdef.2da, for {called_things(allowed)}.", *does,
            f'Give it to a thing: edit_blueprint(kind="item", name=..., copy_of=..., {call}). All of it is on the thing then. In the toolset it stands in the list of properties of an item, and the script {PUT_ON} gives the rest when a player puts it on.', *(f"- {note}" for note in notes)]
    facts = [["For", called_things(allowed)], *([["Choice", ", ".join(option.title() for option in options)]] if len(options) > 1 else []), *([["Strength", ", ".join(strengths)]] if many > 1 else [])]
    looks = [look for look in dict.fromkeys(bench.fx.shown) if look[1] and look[0] != "ends"]
    return spellbook.Made(title, row, bench.files | bench.fx.written(), bench.scripts, looks, facts, does[0], "\n".join(said), None, "property"), "a human fighter"


def shown(part, reader):
    """A part as the toolset lists it: "Damage Bonus vs. Racial Group : Elf [1d6 Damage]" """
    return reader.effects.shown(reader.effects.entry(*part))


def where(bench, parts, wanted, reader):
    """The columns of itemprops.2da that allow all of these, of the ones that were wanted"""
    rows = bench.tables("itemprops")
    can = lambda part: {c for c in COLUMNS if c in rows.columns and str(rows.rows[part.gives][rows.column(c)]) == "1"}
    out = [c for c in wanted or COLUMNS if all(c in can(part) for part in parts)]
    if not out:
        part = next((part for part in parts if not can(part) & {*(wanted or COLUMNS)}), parts[0])
        raise ValueError(f"{reader.name(part.gives)} can't be on {called_things(wanted or COLUMNS)}{' together with the rest' if can(part) & {*(wanted or COLUMNS)} else ''}: the game has it for "
                         f"{called_things([c for c in COLUMNS if c in can(part)])}. Nothing was made.")
    return out


def remembered(bench, row, title, made, choices, strengths):
    """Writes into prop_parts.2da what belongs to each choice and strength of it. The lines of the others stay"""
    columns = ["Property", "Choice", "Strength", "Gives", "About", "Much", "More", "Label"]
    before = bench.find(f"{PARTS}.2da")
    kept = [one for one in hakbox.Table(before).rows if str(one[0]) != str(row)] if before else []
    new = [[row, a if choices else None, k + 1 if strengths else None, part.gives, part.about, part.much, part.more, label(title)] for a, k, parts, _ in made for part in parts]
    bench.files[f"{PARTS}.2da"] = rulebench.table_of(columns, [*kept, *new])


def check(number, tables, find, own=None):
    """What in the row of a property points to nothing -> [words]"""
    own, rows, out = own or {}, tables("itempropdef"), []
    row = dict(zip(rows.columns, rows.rows[number]))
    out += [f"{column}: there is no text {row[column]}" for column in ("Name", "GameStrRef", "Description") if not palette.text_of(int(row[column] or 0))]
    out += [f"there is no table {row['SubTypeResRef']}"] * bool(row["SubTypeResRef"] and find(f"{row['SubTypeResRef'].lower()}.2da") is None)
    costs = tables("iprp_costtable")
    name = costs.rows[int(row["CostTableResRef"] or 0)][costs.column("Name")]
    out += [f"there is no table {name}"] * (find(f"{str(name).lower()}.2da") is None)
    parts = [dict(zip(tables(PARTS).columns, one)) for one in tables(PARTS).rows if str(one[0]) == str(number)]
    for part in parts:
        if part["Gives"] == "82":
            hits, spells = tables("iprp_onhitspell"), tables("spells")
            script = str(spells.rows[int(hits.rows[int(part["About"])][hits.column("SpellIndex")])][spells.column("ImpactScript")]).lower()
            out += [f"the script {script} isn't there"] * (f"{script}.ncs" not in own and find(f"{script}.ncs") is None)
    return out + ["it does nothing: prop_parts.2da has no line for it"] * (not parts)


# ---- the list on the preview page ---------------------------------------------------------------------------------------------
def kinds_of(find, cells):
    """For which things it is, which stands in another table"""
    number = rulelist.table_of(find, "itempropdef").index(cells)
    rows = rulelist.table_of(find, "itemprops")
    return [c for c in COLUMNS if number < len(rows) and str(rows[number].get(c.upper())) == "1"]


def facts(find, cells):
    return [part(f"For {called_things(kinds_of(find, cells))}.")]


def many_said(find, cells):
    """How many strengths and choices it has: other ones are another page"""
    return repr([kinds_of(find, cells), rulelist.table_of(find, cells.get("SUBTYPERESREF")), [row for row in rulelist.table_of(find, PARTS) if row.get("LABEL") == cells["LABEL"]]])


KIND = Kind("property", rulelist.TAB, rulelist.NONE, rulelist.listed("itempropdef", "Label", lambda cells: "Property of things", many_said), drawable=False, text=rulelist.page("itempropdef", "Label", facts))


SCRIPT = '''// Gives a thing what its own properties do, as prop_parts.2da has it: the game itself does nothing for a property that it doesn't know. make_rule wrote it.
// OBJECT_SELF: the thing. It runs when a player puts something on, see prop_on_equip, and does nothing for what has all of it already, as everything that was made with edit_blueprint has

// nAbout, nMuch: -1 for any
int HasIt(int nWhat, int nAbout, int nMuch)
{
    itemproperty ip = GetFirstItemProperty(OBJECT_SELF);
    while (GetIsItemPropertyValid(ip))
    {
        if (GetItemPropertyType(ip) == nWhat && (nAbout < 0 || GetItemPropertySubType(ip) == nAbout) && (nMuch < 0 || GetItemPropertyCostTableValue(ip) == nMuch))
            return TRUE;
        ip = GetNextItemProperty(OBJECT_SELF);
    }
    return FALSE;
}

int Number(string sColumn, int nRow)
{
    string sCell = Get2DAString("prop_parts", sColumn, nRow);
    return sCell == "" ? -1 : StringToInt(sCell);
}

void main()
{
    int nRows = Get2DARowCount("prop_parts");
    int nRow;
    for (nRow = 0; nRow < nRows; nRow++)
    {
        if (HasIt(Number("Property", nRow), Number("Choice", nRow), Number("Strength", nRow)) && !HasIt(Number("Gives", nRow), Number("About", nRow), -1))
            AddItemProperty(DURATION_TYPE_PERMANENT, ItemPropertyCustom(Number("Gives", nRow), Number("About", nRow), Number("Much", nRow), Number("More", nRow)), OBJECT_SELF);
    }
}
'''
