"""What spells, feats, classes and races can do, in lists: words, numbers and pieces of script. Nothing here does anything: spellbook.py and callings.py work with it.
A new building block is one more entry."""
import functools
import re
from typing import NamedTuple

SCHOOLS = {"A": "Abjuration", "C": "Conjuration", "D": "Divination", "E": "Enchantment", "I": "Illusion", "N": "Necromancy", "V": "Evocation", "T": "Transmutation"}
RANGES = {"P": "Personal", "T": "Touch", "S": "Short", "M": "Medium", "L": "Long"}
SIZES = {"small": 1.67, "medium": 3.33, "large": 5.0, "huge": 6.67, "gargantuan": 8.33, "colossal": 10.0}
# damage: the constant, its save, ImmunityType in spells.2da
DAMAGE = {"fire": ("FIRE", "FIRE", "Fire"), "cold": ("COLD", "COLD", "Cold"), "electricity": ("ELECTRICAL", "ELECTRICITY", "Electricity"), "acid": ("ACID", "ACID", "Acid"), "sonic": ("SONIC", "SONIC", "Sonic"),
          "divine": ("DIVINE", "DIVINE", "Divine"), "negative": ("NEGATIVE", "NEGATIVE", "Negative"), "positive": ("POSITIVE", "POSITIVE", "Positive"), "magic": ("MAGICAL", "SPELL", None),
          "slashing": ("SLASHING", "NONE", None), "piercing": ("PIERCING", "NONE", None), "bludgeoning": ("BLUDGEONING", "NONE", None)}
KINDS_OF_DAMAGE = [(r"slash\w*|cutting|blades?", "slashing"), (r"pierc\w*|thorns?|spikes?", "piercing"), (r"bludgeon\w*|crush\w*|physical|impact", "bludgeoning"), (r"magic\w*|force|arcane", "magic"),
                   (r"holy|divine|radiant|sacred", "divine"), (r"thunder\w*|sonic|sound", "sonic"), (r"lightning|electric\w*|shock", "electricity"), (r"cold|frost|ice|freezing", "cold"), (r"fire|flame|burning|fiery", "fire"),
                   (r"acid\w*|corrosive", "acid"), (r"negative|necrotic|shadow|unholy|dark|death", "negative"), (r"positive|light", "positive")]
DEALS = {"nature": "acid", "mind": "magic", "positive": "divine"}  # what a power without damage of its own deals
UNITS = {"round": 6, "second": 1, "turn": 60, "minute": 60, "hour": 3600, "day": 86400}
ABILITIES = {"strength": "STRENGTH", "dexterity": "DEXTERITY", "constitution": "CONSTITUTION", "intelligence": "INTELLIGENCE", "wisdom": "WISDOM", "charisma": "CHARISMA"}


class Do(NamedTuple):
    """One thing a spell, a feat, a class or a race can do. A new one is one more entry in DOES, and nothing else"""
    words: str  # how people say it, with the number as n or a and its word as x
    harms: bool
    code: str  # NWScript for the effect: {n} its number, {x} its word, {own} the damage of the spell's power
    save: str  # Will, Fortitude, Reflex, or ""
    against: str  # SAVING_THROW_TYPE_
    seconds: int  # as long as it usually lasts, 0: at once and for good
    hit: int  # rows of visualeffects.2da: when it begins, and while it lasts
    stays: int
    worth: float  # the level of a spell that does this to one
    usual: int  # its number, if none is said
    says: str  # for the player
    school: str
    sign: str
    immunity: str | None = None  # ImmunityType of spells.2da
    most: int = 999  # the highest number the game takes
    weak: bool = False  # only a weakness, which can last a life
    names: dict | None = None  # {pattern: constant} for its word, else the word itself in capitals
    title: str = ""  # the first word of a spell that does nothing else
    gift: str = ""  # the last word of a feat that gives it
    guards: bool = False


TURNING = r"(?:turn|rebuk)(?:s|ed|ing|es)?(?: (?:them|it|away|back|off))*(?! (?:in)?to\b| in\b| on\b)"
N = r"(?:\s*(?:by|of|to|for|:|\+|with|is|gives?)?\s*[+-]?(?P<n>\d+)\s*%?)?"  # a number behind the words
UP, DOWN = r"(?:increas\w+|improv\w+|rais\w+|rais?es?|boosts?|better|more|bonus(?: to| on)?|strengthens?|\+\s?(?P<{0}>\d+)(?:%| points?)?(?: bonus)?(?: to| of| on)?)", r"(?:decreas\w+|reduc\w+|lowers?|weakens?|worse|less|penalty(?: to| on)?|drains?|saps?|-\s?(?P<{0}>\d+)(?:%| points?)?(?: penalty)?(?: to| of| on)?)"
WHOSE = r"(?:\s*(?:the|his|her|their|its|your|all|an?|target'?s?|enem(?:y|ies)'?s?))*\s*"


def up(words, down=False):
    return "(?:" + (DOWN if down else UP).format("a") + WHOSE + "(?:" + words + ")" + N + ")"


def apart(pattern):
    """The same with other names for its groups: a name may stand only once in a pattern"""
    count = iter(range(99))
    return re.sub(r"\(\?P<(\w)>", lambda hit: f"(?P<{hit[1]}{next(count)}>", pattern)


SKILLS = {"animal empathy": "", "concentration": "", "disable traps?": "DISABLE_TRAP", "discipline": "", "heal(?:ing)?": "HEAL", "hid(?:e|ing)": "HIDE", "listen(?:ing)?": "LISTEN", "lore": "", "mov(?:e|ing) silently|sneaking|stealth": "MOVE_SILENTLY",
          "(?:open|pick) locks?": "OPEN_LOCK", "parry": "", "perform": "", "persuade|persuasion": "PERSUADE", "pick ?pockets?": "PICK_POCKET", "search(?:ing)?": "SEARCH", "set traps?": "SET_TRAP", "spellcraft": "", "spot(?:ting)?": "SPOT", "taunt": "",
          "use magic device": "", "appraise": "", "tumble|tumbling": "TUMBLE", "craft traps?": "CRAFT_TRAP", "bluff": "", "intimidat(?:e|ion)": "INTIMIDATE", "craft armou?r": "CRAFT_ARMOR", "craft weapons?": "CRAFT_WEAPON", "rid(?:e|ing)": "RIDE",
          "(?:all )?skills": "ALL_SKILLS"}
AGAINST = {"mind": "MIND_SPELLS", "spell": "SPELL", "trap": "TRAP", "poison": "POISON", "disease": "DISEASE", "fear": "FEAR", "death": "DEATH", "paralysis": "PARALYSIS", "good": "GOOD", "evil": "EVIL", "chaos": "CHAOS", "law": "LAW",
           "magic": "SPELL", **{word: kind for word, kind in (("fire", "FIRE"), ("cold", "COLD"), ("acid", "ACID"), ("electricity", "ELECTRICITY"), ("lightning", "ELECTRICITY"), ("sonic", "SONIC"), ("negative", "NEGATIVE"), ("divine", "DIVINE"))}}
HARM = {pattern: DAMAGE[kind][0] for pattern, kind in KINDS_OF_DAMAGE}
SAVE = {"fort.*": "FORT", "reflex.*": "REFLEX", "will": "WILL"}
PLUS = dict(zip("12345", ("ONE", "TWO", "THREE", "FOUR", "FIVE")))
IMMUNITY = {"mind.*": "MIND_SPELLS", "daze": "DAZED", "confusion": "CONFUSED", "traps?": "TRAP", "level drain": "NEGATIVE_LEVEL", "critical.*": "CRITICAL_HIT", "sneak.*": "SNEAK_ATTACK"}
_skill, _save = f"(?P<x>{'|'.join(SKILLS)})", "(?P<x>fortitude|fort|reflex(?:es)?|will)(?: sav(?:es?|ing throws?))?"
_against = rf"sav(?:es?|ing throws?) (?:against|versus|vs\.?|from) (?P<x>{'|'.join(AGAINST)})s?(?: magic| spells?| effects?)?"
_harm = r"(?P<x>fire|cold|frost|acid|electricity|lightning|sonic|negative(?: energy)?|divine|magical|slashing|piercing|bludgeoning)(?: damage| energy)?"
# finer gifts, for feats, races and classes above all. They are looked for first: "+2 will saves" is no save of a spell
FINE = {
    "skill": Do(up(_skill), False, "EffectSkillIncrease(SKILL_{x}, {n})", "", "", 600, 139, 206, 0.7, 2, "gains +{n} on {x}", "T", "up", most=50, names=SKILLS, gift="Knack"),
    "lessskill": Do(up(_skill, True), True, "EffectSkillDecrease(SKILL_{x}, {n})", "Will", "NONE", 60, 91, 207, 0.7, 2, "takes a penalty of {n} on {x}", "T", "down", weak=True, names=SKILLS, gift="Clumsiness"),
    "saveagainst": Do(up(_against), False, "EffectSavingThrowIncrease(SAVING_THROW_ALL, {n}, SAVING_THROW_TYPE_{x})", "", "", 60, 149, 206, 0.7, 2, "gains +{n} on saving throws against {x}", "A", "shield", names=AGAINST, gift="Mettle"),
    "onesave": Do(up(_save), False, "EffectSavingThrowIncrease(SAVING_THROW_{x}, {n})", "", "", 60, 149, 206, 0.8, 2, "gains +{n} on {x} saves", "A", "shield", names=SAVE, gift="Mettle"),
    "lesssave": Do(up(_save, True), True, "EffectSavingThrowDecrease(SAVING_THROW_{x}, {n})", "Will", "NONE", 60, 91, 207, 0.8, 2, "takes a penalty of {n} on {x} saves", "N", "down", weak=True, names=SAVE, gift="Weakness"),
    "skin": Do(up(r"natural armou?r(?: class| bonus)?"), False, "EffectACIncrease({n}, AC_NATURAL_BONUS)", "", "", 600, 0, 206, 1, 2, "has a skin that gives +{n} to armor class", "A", "shield", most=20, gift="Hide"),
    "dodge": Do(up(r"dodge(?: bonus)?(?: to armou?r class| ac)?"), False, "EffectACIncrease({n}, AC_DODGE_BONUS)", "", "", 60, 0, 206, 1, 2, "dodges better: +{n} to armor class", "A", "shield", most=20),
    "reduction": Do(r"damage reduction (?:of )?(?P<n>\d+)\s?/\s?\+?(?P<x>[1-5])", False, "EffectDamageReduction({n}, DAMAGE_POWER_PLUS_{x})", "", "", 600, 0, 15, 4, 5, "takes {n} points less from every weapon below +{x}", "A", "shield", names=PLUS, gift="Toughness"),
    "damageimmune": Do(rf"(?:(?P<n>\d+)\s?% )?immun\w+ (?:to|against|from) {_harm}", False, "EffectDamageImmunityIncrease(DAMAGE_TYPE_{x}, {n})", "", "", 600, 149, 224, 3, 100, "takes {n}% less {x} damage", "A", "shield", most=100, names=HARM, gift="Blood"),
    "swings": Do(r"(?:(?P<n>[1-5])|an?|one) (?:extra|additional|more) attacks?(?: (?:per|each|every|a) round)?", False, "EffectModifyAttacks({n})", "", "", 60, 139, 206, 4, 1, "has {n} more attacks each round", "E", "sword", most=5, gift="Fury"),
}


@functools.cache
def fine_gifts(skills=()):
    """FINE, that knows these skills as well: patterns of their names"""
    return FINE | {key: FINE[key]._replace(words=up(f"(?P<x>{'|'.join([*SKILLS, *skills])})", key == "lessskill")) for key in ("skill", "lessskill") if skills}


DOES = FINE | {
    "invisibility": Do(r"invisib\w+|unseen|vanish\w*", False, "EffectInvisibility(INVISIBILITY_TYPE_NORMAL)", "", "", 120, 204, 6, 2, 0, "becomes invisible until it attacks or casts a spell", "I", "eye", title="Unseen"),
    "trueseeing": Do(r"true (?:sight|seeing)|sees? (?:the )?(?:invisible|hidden|everything)", False, "EffectTrueSeeing()", "", "", 600, 141, 229, 4, 0, "sees through every illusion and invisibility", "D", "eye", title="Seeing"),
    "ultravision": Do(r"(?:sees?|vision|sight) in (?:the )?dark\w*|dark ?vision|ultravision|night ?vision", False, "EffectUltravision()", "", "", 3600, 141, 229, 1, 0, "can see in the dark", "D", "eye", title="Night"),
    "resist": Do(rf"(?:resist\w*|protect\w*)(?: it| him| them| you)?(?:\s*(?:to|against|from))?\s+(?P<x>fire|cold|frost|acid|electricity|lightning|sonic|thunder|negative|divine|magic\w*)(?: damage| energy)?{N}", False,
                 "EffectDamageResistance(DAMAGE_TYPE_{x}, {n})", "", "", 600, 152, 224, 2, 20, "takes {n} points less from every hit of {x} damage", "A", "shield", names=HARM, gift="Blood", guards=True),
    "immune": Do(r"immun\w+\s+(?:to|against|from)\s+(?P<x>fear|poison|disease|sleep|charm|paralysis|death|slow|stun|knockdown|blindness|deafness|silence|entangle|daze|confusion|traps?|level drain|mind\w*(?: spells?| effects?)?|critical hits?|sneak attacks?)", False, "EffectImmunity(IMMUNITY_TYPE_{x})", "",
                 "", 600, 149, 249, 3, 0, "is immune to {x}", "A", "shield", names=IMMUNITY, gift="Mind", guards=True),
    "spellres": Do(rf"(?:gives?|grants?|gains?|raises?) (?:\w+ )?(?:spell|magic) resistance{N}|(?:spell|magic) resistance (?:of )?\+?(?P<n>\d+)", False, "EffectSpellResistanceIncrease({n})", "", "", 60, 250, 249, 5, 18, "gains a spell resistance of {n}", "A", "shield", gift="Ward", guards=True),
    "toughness": Do(rf"stone ?skin|iron skin|damage reduction{N}|(?:hard|tough)\w* skin|absorbs? (?P<a>\d+)?(?: points of)? damage", False, "EffectDamageReduction({n}, DAMAGE_POWER_PLUS_THREE)", "", "", 600, 0, 15, 4, 10,
                    "takes {n} points less from every weapon below +3", "A", "shield", title="Stone", gift="Toughness", guards=True),
    "tempo": Do(rf"(?P<a>\d+)?\s*(?:temporary|extra|additional|bonus) (?:hit points?|hp|life|health){N}", False, "EffectTemporaryHitpoints({n})", "", "", 600, 71, 206, 1.5, 10, "gains {n} temporary hit points", "N", "cross", gift="Vigor"),
    "regeneration": Do(rf"regenerat\w+{N}|heals? (?P<a>\d+)(?: hit points?| hp)? (?:each|every|per|a) round", False, "EffectRegenerate({n}, 6.0)", "", "", 60, 221, 206, 3, 2, "regains {n} hit points every round", "C", "cross", title="Renewing", gift="Vigor"),
    "damageshield": Do(rf"(?:burns?|hurts?|harms?|damages?|strikes?) (?:those|attackers|everyone|anyone|all|enemies) (?:who|that) (?:hits?|attacks?|strikes?|touch\w*)(?: it| him| you| the \w+)?{N}", False,
                       "EffectDamageShield({n}, DAMAGE_BONUS_1d6, DAMAGE_TYPE_{own})", "", "", 60, 0, 147, 3.5, 2, "hurts everyone who strikes it in melee for 1d6+{n} points", "V", "shield", guards=True),
    "haste": Do(r"hastes?|hasten\w*|(?:makes? \w+|moves?|be) (?:much )?(?:faster|quicker)|speeds? up", False, "EffectHaste()", "", "", 60, 65, 206, 3, 0, "is hasted: it moves faster, with an additional action each round and +4 to armor class", "T", "up", title="Swift"),
    "speed": Do(up(r"speed|movement|pace") + r"|(?P<a>\d+)\s?% (?:faster|quicker)|(?:faster|quicker) by (?P<n>\d+)\s?%", False, "EffectMovementSpeedIncrease({n})", "", "", 60, 65, 206, 1.5, 50, "moves {n}% faster", "T", "up", most=99, title="Swift", gift="Stride"),
    "concealment": Do(rf"(?P<a>\d+)?\s*%?\s*conceal\w*{N}|blurr?(?:s|ed|y)?|hard to (?:see|hit)", False, "EffectConcealment({n})", "", "", 60, 204, 0, 2, 20, "is missed by {n}% of all attacks", "I", "eye", most=100, title="Blurred"),
    "attack": Do(up(r"attacks?(?: rolls?| bonus)?|to hit|accuracy"), False, "EffectAttackIncrease({n})", "", "", 60, 139, 206, 1.5, 2, "gains +{n} on attack rolls", "E", "sword", most=20, gift="Aim"),
    "armor": Do(up(r"armou?r(?: class)?|ac|defen[cs]es?|deflection") + r"|(?:magic|arcane|spectral|mage) armou?r", False, "EffectACIncrease({n}, AC_DEFLECTION_BONUS)", "", "", 600, 42, 206, 1, 4, "gains +{n} to armor class", "A", "shield", most=20, guards=True),
    "saves": Do(up(r"sav(?:es?|ing throws?)"), False, "EffectSavingThrowIncrease(SAVING_THROW_ALL, {n})", "", "", 60, 149, 206, 1.5, 2, "gains +{n} on all saving throws", "A", "shield", most=20, gift="Mettle", guards=True),
    "ability": Do(up(r"(?P<x>" + "|".join(ABILITIES) + ")") + r"|(?:stronger)(?P<s>)", False, "EffectAbilityIncrease(ABILITY_{x}, {n})", "", "", 3600, 139, 206, 2, 4, "gains +{n} {x}", "T", "up", most=12, title="Mighty"),
    "harder": Do(up(r"(?:(?:weapon|melee|(?P<x>fire|cold|electric(?:al|ity)|lightning|acid|sonic|holy|divine|magical|negative)) )?damage(?: rolls?| with weapons?)?"), False, "EffectDamageIncrease({bonus}, DAMAGE_TYPE_{x})", "", "", 60, 139, 206, 2, 2, "deals {n} more points of {x} damage with every hit", "E", "sword", most=20, names=HARM),
    "shines": Do(r"(?:gives?|sheds?|makes?|spreads?|creates?) (?:\w+ )?light|lights? up|illuminat\w*|glows? in the dark", False, "EffectVisualEffect({light})", "", "", 3600, 0, 0, 0, 0, "shines and lights up the dark", "V", "sun"),
    # what harms
    "slow": Do(r"slow(?:s|ed|ing|ness)?(?: down)?", True, "EffectSlow()", "Will", "NONE", 60, 95, 207, 3, 0, "is slowed: it moves at half its speed, with one attack less and penalties to armor class, attacks and reflexes", "T", "spiral", title="Slowing"),
    "hold": Do(r"paraly[sz]\w*|holds?|held|freez\w+ (?:in place|solid|the target|enemies|them)", True, "EffectParalyze()", "Will", "MIND_SPELLS", 24, 0, 82, 3, 0, "is paralyzed", "E", "chain", "Mind_Affecting", title="Binding"),
    "root": Do(r"entangl\w*|roots?(?: (?:it|them|enemies|the target)| in place|ed)|snar\w+|binds?|ensnar\w*|immobili[sz]\w*|traps?", True, "EffectEntangle()", "Reflex", "NONE", 24, 0, 2, 1.5, 0, "is held to the spot by vines", "C", "leaf", title="Grasping"),
    "stun": Do(r"stun(?:s|ned|ning)?", True, "EffectStunned()", "Will", "MIND_SPELLS", 18, 97, 208, 4, 0, "is stunned", "E", "spiral", "Mind_Affecting", title="Stunning"),
    "daze": Do(r"daz(?:e|es|ed|ing)", True, "EffectDazed()", "Will", "MIND_SPELLS", 18, 49, 208, 1, 0, "is dazed and can only walk", "E", "spiral", "Mind_Affecting", title="Dazing"),
    "confuse": Do(r"confus(?:es?|ed|ing|ion)|insan\w+|madness", True, "EffectConfused()", "Will", "MIND_SPELLS", 30, 48, 208, 4, 0, "is confused and acts at random", "E", "spiral", "Mind_Affecting", title="Maddening"),
    "charm": Do(r"charm(?:s|ed|ing)?|befriend\w*", True, "EffectCharmed()", "Will", "MIND_SPELLS", 60, 140, 208, 2, 0, "takes the caster for a friend", "E", "eye", "Mind_Affecting", title="Charming"),
    "dominate": Do(r"dominat\w+|(?:takes?|gains?) control(?: of| over)?|controls?|enslav\w+", True, "EffectDominated()", "Will", "MIND_SPELLS", 30, 56, 209, 5, 0, "obeys the caster", "E", "eye", "Mind_Affecting", title="Commanding"),
    "fear": Do(r"fears?|frighten\w*|terrif\w+|scar(?:es?|ed|ing)|flees?|panic\w*|terror", True, "EffectFrightened()", "Will", "FEAR", 30, 0, 218, 3, 0, "flees in fear", "N", "skull", "Fear", title="Dreadful"),
    "sleep": Do(r"sleeps?|asleep|slumber\w*", True, "EffectSleep()", "Will", "MIND_SPELLS", 30, 94, 208, 1, 0, "falls asleep", "E", "eye", "Mind_Affecting", title="Drowsy"),
    "blind": Do(r"blind(?:s|ed|ing|ness)?", True, "EffectBlindness()", "Fortitude", "NONE", 60, 46, 207, 2.5, 0, "is blinded", "N", "eye", title="Blinding"),
    "deaf": Do(r"deaf(?:ens?|ened|ening|ness)?", True, "EffectDeaf()", "Fortitude", "NONE", 60, 46, 207, 1.5, 0, "is deafened", "N", "rings", title="Deafening"),
    "silence": Do(r"silenc\w+|mut(?:es?|ed)", True, "EffectSilence()", "Will", "NONE", 60, 93, 207, 2.5, 0, "is silenced and can't cast most spells", "I", "rings", title="Silencing"),
    "knockdown": Do(r"knock(?:s|ed|ing)?(?: \w+)? (?:down|back|over|prone)|knockdown|throws?(?: \w+)? to the ground|topples?", True, "EffectKnockdown()", "Reflex", "NONE", 6, 0, 0, 2, 0, "is knocked down", "V", "down", title="Toppling"),
    "petrify": Do(r"petrif\w+|turns?(?: \w+){0,2} (?:in)?to stone", True, "EffectPetrify()", "Fortitude", "SPELL", 0, 0, 0, 6, 0, "turns to stone", "T", "skull", title="Stone"),
    "poison": Do(r"(?<!of )poison(?:s|ed|ing|ous)?(?! smoke| cloud| gas| mist| fog)|venom(?:ous)?", True, "EffectPoison({poison})", "Fortitude", "POISON", 0, 84, 0, 3, 0, "is poisoned", "N", "drop", "Poison", title="Poison"),
    "disease": Do(r"diseas\w+|plagues?|sickness|sickens?|infect\w*", True, "EffectDisease(DISEASE_SLIMY_DOOM)", "Fortitude", "DISEASE", 0, 51, 0, 3, 0, "falls ill with slimy doom", "N", "skull", "Disease", title="Plague"),
    "kill": Do(r"kills?|slays?|dies?|instant death|death or", True, "EffectDeath()", "Fortitude", "DEATH", 0, 50, 0, 7, 0, "dies", "N", "skull", "Death", title="Deadly"),
    "leveldrain": Do(rf"(?:drains?|takes?|steals?) (?P<a>\d+)?(?:an?)? ?levels?|level drain{N}|negative levels?{N}|energy drain", True, "EffectNegativeLevel({n})", "Fortitude", "NEGATIVE", 3600, 81, 207, 4, 1, "loses {n} level(s)", "N", "skull",
                     "Negative", title="Draining"),
    "slowfeet": Do(up(r"speed|movement|pace", True) + r"|(?P<a>\d+)\s?% slower|slower by (?P<n>\d+)\s?%", True, "EffectMovementSpeedDecrease({n})", "Will", "NONE", 60, 95, 207, 1, 30, "moves {n}% slower", "T", "down", most=99, weak=True, gift="Slowness"),
    "weakability": Do(up(r"(?P<x>" + "|".join(ABILITIES) + ")", True) + r"|weaker(?P<s>)", True, "EffectAbilityDecrease(ABILITY_{x}, {n})", "Fortitude", "NEGATIVE", 60, 91, 207, 2, 4, "loses {n} {x}", "N", "down", weak=True),
    "badattack": Do(up(r"attacks?(?: rolls?| bonus)?|to hit|accuracy", True), True, "EffectAttackDecrease({n})", "Will", "NONE", 60, 91, 207, 1, 2, "takes a penalty of {n} on attack rolls", "N", "down", weak=True, gift="Clumsiness"),
    "badarmor": Do(up(r"armou?r(?: class)?|ac|defen[cs]es?", True), True, "EffectACDecrease({n})", "Will", "NONE", 60, 91, 207, 1.5, 2, "loses {n} points of armor class", "T", "down", weak=True, gift="Weakness"),
    "badsaves": Do(up(r"sav(?:es?|ing throws?)", True), True, "EffectSavingThrowDecrease(SAVING_THROW_ALL, {n})", "Will", "NONE", 60, 91, 207, 1.5, 2, "takes a penalty of {n} on all saving throws", "N", "down", weak=True, gift="Weakness"),
    "turn": Do(TURNING, True, "EffectTurned()", "Will", "DIVINE", 60, 98, 218, 2.5, 0, "is turned: it flees and can't fight", "A", "sun", title="Turning"),
    "vulnerable": Do(r"vulnerab\w+(?: to (?P<x>fire|cold|acid|electricity|lightning|sonic|negative|divine|magic\w*))?", True, "EffectDamageImmunityDecrease(DAMAGE_TYPE_{x}, {n})", "Will", "NONE", 60, 91, 207, 2, 25, "takes {n}% more {x} damage", "N", "down", most=100, weak=True, names=HARM, gift="Weakness"),
    "curse": Do(r"curs(?:es?|ed|ing)", True, "EffectCurse(2, 2, 2, 2, 2, 2)", "Will", "NEGATIVE", 0, 57, 0, 3, 0, "is cursed: all abilities fall by 2, until the curse is lifted", "N", "skull"),
}
# whom alone a spell touches: {how the player reads it: (its words, RACIAL_TYPE_ of each)}
ONLY = {
    "undead": (r"undead(?: creatures?| beings?)?", ("UNDEAD",)), "living": (r"living(?: creatures?| beings?| things?)?", ()),  # who is neither dead nor a thing that was built
    "demons and devils": (r"demons?|devils?|fiends?|outsiders?", ("OUTSIDER",)), "animals": (r"(?:wild )?(?:animals?|beasts?)", ("ANIMAL", "BEAST", "MAGICAL_BEAST")), "dragons": (r"dragons?", ("DRAGON",)),
    "giants": (r"giants?|ogres?|trolls?", ("GIANT",)), "constructs": (r"constructs?|golems?", ("CONSTRUCT",)), "elementals": (r"elementals?", ("ELEMENTAL",)), "vermin": (r"vermin|insects?|spiders?", ("VERMIN",)),
    "orcs": (r"orcs?", ("HUMANOID_ORC", "HALFORC")), "goblins": (r"goblins?|goblinoids?", ("HUMANOID_GOBLINOID",)), "elves": (r"elves|elf", ("ELF", "HALFELF")), "dwarves": (r"dwar(?:f|ves|fs)", ("DWARF",)),
}
SHIELDS = {"1d4": 2.5, "1d6": 3.5, "1d8": 4.5, "2d4": 5, "1d10": 5.5, "1d12": 6.5, "2d6": 7, "2d8": 9, "2d10": 11, "2d12": 13}  # dice that a shield can throw at who strikes it: the game has DAMAGE_BONUS_ for these
SKINS = {"ice": 465, "bark": 11}  # rows of visualeffects.2da: how somebody looks who is covered with it
# at once, on a friend: words, statements, what it says, visual, level, school, sign
CURES = {
    "raise": (r"rais(?:es?|ing) (?:the )?dead|resurrect\w*|reviv\w+|brings? (?:\w+ )?back to life", "raise", "is called back to life", 90, 5),
    "cure": (r"(?:cures?|removes?|ends?|heals?|lifts?|cleans\w+)(?: of)? (?P<x>(?:(?:poisons?|diseases?|blindness|deafness|curses?|fear|paralysis|slow(?:ness)?|confusion|charms?|level drain|ability drain|petrification|stun)(?:\s*(?:,|and|or|&)\s*)?)+)",
             "cure", "is freed from {x}", 92, 3),
    "dispel": (r"dispels?(?: magic)?|(?:removes?|ends?|strips?|breaks?) (?:all )?(?:magic\w*|spells?|enchantments?|buffs?)", "dispel", "loses the magic on it, if the caster is strong enough", 52, 3),
}
GONE = {"poison": "POISON", "disease": "DISEASE", "blindness": "BLINDNESS", "deafness": "DEAF", "curse": "CURSE", "fear": "FRIGHTENED", "paralysis": "PARALYZE", "slow": "SLOW", "slowness": "SLOW", "confusion": "CONFUSED",
        "charm": "CHARMED", "level drain": "NEGATIVELEVEL", "ability drain": "ABILITY_DECREASE", "petrification": "PETRIFY", "stun": "STUNNED"}
WAYS = [("cone", r"cones?|breath(?:es)?|sprays?"), ("line", r"(?:in )?(?:a )?(?:straight )?lines?|lightning bolts?|bolts? of lightning"), ("beam", r"rays?|beams?|lash(?:es)?|lasers?"),
        ("field", r"(?:lasting |standing )?(?:clouds?|fogs?|walls?|pools?|fields?|patch(?:es)?|zones?|puddles?|swamps?)"), ("rain", r"rains?|storms?|hail|showers?|pillars?|columns?|meteors?|falls? from (?:the )?(?:sky|heavens?)|from above|blizzards?"),
        ("ball", r"(?:fire)?balls?|orbs?|globes?|spheres?|comets?|explod\w*|explosions?|blasts?|bursts?"), ("bolt", r"bolts?|arrows?|darts?|missiles?|shards?|spears?|lances?|projectiles?|bullets?|skulls?"),
        ("wave", r"waves?|novas?|pulses?|rings?|shock ?waves?|around (?:the caster|me|you|oneself|himself|herself)"), ("touch", r"touch(?:es)?|lay(?:s|ing)? on hands")]
LIKE = {
    "fireball": "ball of fire, 1d6 fire damage per level up to 10d6, huge circle, reflex half, long range, wizard 3", "burning hands": "cone of fire, 1d4 fire damage per level up to 5d4, reflex half, wizard 1",
    "cone of cold": "cone of cold, 1d6 cold damage per level up to 15d6, reflex half, wizard 5", "lightning bolt": "line of lightning, 1d6 electricity damage per level up to 10d6, reflex half, wizard 3",
    "ray of frost": "ray of frost, 1d4+1 cold damage, no save, wizard 0", "ice storm": "ice rain, 3d6 bludgeoning and 2d6 cold damage, huge circle, no save, long range, wizard 4, druid 5, bard 6",
    "slow": "slows enemies, colossal circle, will negates, 1 round per level, wizard 3, bard 3", "haste": "hastes one friend, 1 round per level, wizard 3, bard 3",
    "bless": "blesses all friends in a colossal circle, +1 attack, +1 saves, 1 turn per level, cleric 1, paladin 1", "hold person": "holds one, will negates, 1 round per level, wizard 3, cleric 2, bard 2",
    "cure light wounds": "heals 1d8+1 per level up to 5, touch, cleric 1, bard 1, druid 1, paladin 1, ranger 1", "cure moderate wounds": "heals 2d8+1 per level up to 10, touch, cleric 2, bard 2, druid 3, paladin 3, ranger 3",
    "cure serious wounds": "heals 3d8+1 per level up to 15, touch, cleric 3, bard 3, druid 4, paladin 4, ranger 4", "blindness and deafness": "blinds and deafens one, fortitude negates, 1 round per level, wizard 2, cleric 3, bard 2",
    "fear": "frightens enemies in a large circle, will negates, 1 round per level, wizard 4, bard 3", "entangle": "entangles all in a large circle, reflex negates, 1 round per level, long range, druid 1, ranger 1",
    "stoneskin": "stone skin, damage reduction 10, 1 hour per level, touch, wizard 4, druid 5", "invisibility": "invisible, 1 turn per level, touch, wizard 2, bard 2",
    "bestow curse": "curses one, touch, will negates, wizard 4, cleric 3, bard 3", "sleep": "puts all to sleep in a huge circle, will negates, 1 round per level, wizard 1, bard 1",
}
STAYS = {  # what a power does that stays on the ground: (statements for one who stands in it, for people)
    "fire": ("EffectDamage(Dice(1, 6, nMeta), DAMAGE_TYPE_FIRE)", "burns for 1d6 points of fire damage each round"), "acid": ("EffectDamage(Dice(1, 6, nMeta), DAMAGE_TYPE_ACID)", "burns for 1d6 points of acid damage each round"),
    "electricity": ("EffectDamage(Dice(1, 6, nMeta), DAMAGE_TYPE_ELECTRICAL)", "strikes for 1d6 points of electricity damage each round"), "cold": ("EffectMovementSpeedDecrease(40)", "is slippery and slows by 40%"),
    "negative": ("EffectDamage(Dice(1, 4, nMeta), DAMAGE_TYPE_NEGATIVE)", "drains 1d4 points of life each round"), "divine": ("EffectDamage(Dice(1, 4, nMeta), DAMAGE_TYPE_DIVINE)", "burns for 1d4 points of divine damage each round"),
    "nature": ("EffectMovementSpeedDecrease(40)", "clings to the feet and slows by 40%"), "other": ("EffectAttackDecrease(2)", "confuses the eye: -2 on attack rolls"),
}
