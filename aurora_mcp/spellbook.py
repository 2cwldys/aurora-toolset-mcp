"""Own spells from a sentence: "a ball of blue fire, wizard 3, 5d6 cold damage in a small circle, reflex half, leaves frost on the ground". The words become a Spell, and that becomes
all that the game needs: the row in spells.2da, the ones for scrolls, wands and potions, the text the player reads, icons, a scroll, and the script, put together from building blocks
and written so that people can read it. How it looks and sounds is in spellfx.py."""
import dataclasses
import io
import re
from typing import NamedTuple

from nwn import gff

import hakbox
import modelbox
import palette
import spellfx
from levels import Rules

MARK = "make_rule: "  # stands in the script of a spell made here, before its sentence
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
    """One thing a spell does. code: NWScript for the effect, {n} its number, {x} its word; says: for the player"""
    words: str
    harms: bool
    code: str
    save: str  # Will, Fortitude, Reflex, or ""
    against: str  # SAVING_THROW_TYPE_
    seconds: int  # as long as it usually lasts, 0: at once and for good
    hit: int  # rows of visualeffects.2da: when it begins, and while it lasts
    stays: int
    worth: float  # the level of a spell that does this to one
    usual: int  # its number, if none is said
    says: str
    school: str
    sign: str
    immunity: str | None = None


N = r"(?:\s*(?:by|of|to|for|:|\+|with|is|gives?)?\s*[+-]?(?P<n>\d+)\s*%?)?"  # a number behind the words
UP, DOWN = r"(?:increas\w+|improv\w+|rais\w+|rais?es?|boosts?|better|more|bonus(?: to| on)?|strengthens?|\+\s?(?P<{0}>\d+)(?:%| points?)?(?: bonus)?(?: to| of| on)?)", r"(?:decreas\w+|reduc\w+|lowers?|weakens?|worse|less|penalty(?: to| on)?|drains?|saps?|-\s?(?P<{0}>\d+)(?:%| points?)?(?: penalty)?(?: to| of| on)?)"
WHOSE = r"(?:\s*(?:the|his|her|their|its|your|all|an?|target'?s?|enem(?:y|ies)'?s?))*\s*"


def up(words, down=False):
    return "(?:" + (DOWN if down else UP).format("a") + WHOSE + "(?:" + words + ")" + N + ")"


def apart(pattern):
    """The same with other names for its groups: a name may stand only once in a pattern"""
    count = iter(range(99))
    return re.sub(r"\(\?P<(\w)>", lambda hit: f"(?P<{hit[1]}{next(count)}>", pattern)


DOES = {
    "invisibility": Do(r"invisib\w+|unseen|vanish\w*", False, "EffectInvisibility(INVISIBILITY_TYPE_NORMAL)", "", "", 120, 204, 6, 2, 0, "becomes invisible until it attacks or casts a spell", "I", "eye"),
    "trueseeing": Do(r"true (?:sight|seeing)|sees? (?:the )?(?:invisible|hidden|everything)", False, "EffectTrueSeeing()", "", "", 600, 141, 229, 4, 0, "sees through every illusion and invisibility", "D", "eye"),
    "ultravision": Do(r"(?:sees?|vision|sight) in (?:the )?dark\w*|dark ?vision|ultravision|night ?vision", False, "EffectUltravision()", "", "", 3600, 141, 229, 1, 0, "can see in the dark", "D", "eye"),
    "resist": Do(rf"(?:resist\w*|protect\w*)(?: it| him| them| you)?(?:\s*(?:to|against|from))?\s+(?P<x>fire|cold|frost|acid|electricity|lightning|sonic|thunder|negative|divine|magic\w*)(?: damage| energy)?{N}", False,
                 "EffectDamageResistance(DAMAGE_TYPE_{x}, {n})", "", "", 600, 152, 224, 2, 20, "takes {n} points less from every hit of {x} damage", "A", "shield"),
    "immune": Do(r"immun\w+\s+(?:to|against|from)\s+(?P<x>fear|poison|disease|sleep|charm|paralysis|death|slow|stun|knockdown|mind\w*(?: spells?| effects?)?|critical hits?|sneak attacks?)", False, "EffectImmunity(IMMUNITY_TYPE_{x})", "",
                 "", 600, 149, 249, 3, 0, "is immune to {x}", "A", "shield"),
    "spellres": Do(rf"(?:gives?|grants?|gains?|raises?) (?:\w+ )?(?:spell|magic) resistance{N}|(?:spell|magic) resistance (?:of )?\+?(?P<n>\d+)", False, "EffectSpellResistanceIncrease({n})", "", "", 60, 250, 249, 5, 18, "gains a spell resistance of {n}", "A", "shield"),
    "toughness": Do(rf"stone ?skin|iron skin|damage reduction{N}|(?:hard|tough)\w* skin|absorbs? (?P<a>\d+)?(?: points of)? damage", False, "EffectDamageReduction({n}, DAMAGE_POWER_PLUS_THREE)", "", "", 600, 0, 15, 4, 10,
                    "takes {n} points less from every weapon below +3", "A", "shield"),
    "tempo": Do(rf"(?P<a>\d+)?\s*(?:temporary|extra|additional|bonus) (?:hit points?|hp|life|health){N}", False, "EffectTemporaryHitpoints({n})", "", "", 600, 71, 206, 1.5, 10, "gains {n} temporary hit points", "N", "cross"),
    "regeneration": Do(rf"regenerat\w+{N}|heals? (?P<a>\d+)(?: hit points?| hp)? (?:each|every|per|a) round", False, "EffectRegenerate({n}, 6.0)", "", "", 60, 221, 206, 3, 2, "regains {n} hit points every round", "C", "cross"),
    "damageshield": Do(rf"(?:burns?|hurts?|harms?|damages?|strikes?) (?:those|attackers|everyone|anyone|all|enemies) (?:who|that) (?:hits?|attacks?|strikes?|touch\w*)(?: it| him| you| the \w+)?{N}", False,
                       "EffectDamageShield({n}, DAMAGE_BONUS_1d6, DAMAGE_TYPE_{own})", "", "", 60, 0, 147, 3.5, 2, "hurts everyone who strikes it in melee for 1d6+{n} points", "V", "shield"),
    "haste": Do(r"hastes?|hasten\w*|(?:makes? \w+|moves?|be) (?:much )?(?:faster|quicker)|speeds? up", False, "EffectHaste()", "", "", 60, 65, 206, 3, 0, "is hasted: it moves faster, with an additional action each round and +4 to armor class", "T", "up"),
    "speed": Do(up(r"speed|movement|pace"), False, "EffectMovementSpeedIncrease({n})", "", "", 60, 65, 206, 1.5, 50, "moves {n}% faster", "T", "up"),
    "concealment": Do(rf"(?P<a>\d+)?\s*%?\s*conceal\w*{N}|blurr?(?:s|ed|y)?|hard to (?:see|hit)", False, "EffectConcealment({n})", "", "", 60, 204, 0, 2, 20, "is missed by {n}% of all attacks", "I", "eye"),
    "attack": Do(up(r"attacks?(?: rolls?| bonus)?|to hit|accuracy"), False, "EffectAttackIncrease({n})", "", "", 60, 139, 206, 1.5, 2, "gains +{n} on attack rolls", "E", "sword"),
    "armor": Do(up(r"armou?r(?: class)?|ac|defen[cs]es?|deflection") + r"|(?:magic|arcane|spectral|mage) armou?r", False, "EffectACIncrease({n}, AC_DEFLECTION_BONUS)", "", "", 600, 42, 206, 1, 4, "gains +{n} to armor class", "A", "shield"),
    "saves": Do(up(r"sav(?:es?|ing throws?)"), False, "EffectSavingThrowIncrease(SAVING_THROW_ALL, {n})", "", "", 60, 149, 206, 1.5, 2, "gains +{n} on all saving throws", "A", "shield"),
    "ability": Do(up(r"(?P<x>" + "|".join(ABILITIES) + ")") + r"|(?:stronger)(?P<s>)", False, "EffectAbilityIncrease(ABILITY_{x}, {n})", "", "", 3600, 139, 206, 2, 4, "gains +{n} {x}", "T", "up"),
    "harder": Do(up(r"(?:(?:weapon|melee|fire|cold|electric(?:al|ity)|lightning|acid|sonic|holy|divine|magical|negative) )?damage(?: rolls?| with weapons?)?"), False, "EffectDamageIncrease({bonus}, DAMAGE_TYPE_{own})", "", "", 60, 139, 206, 2, 2, "deals {n} more points of damage with every hit", "E", "sword"),
    "shines": Do(r"(?:gives?|sheds?|makes?|spreads?|creates?) (?:\w+ )?light|lights? up|illuminat\w*|glows? in the dark", False, "EffectVisualEffect({light})", "", "", 3600, 0, 0, 0, 0, "shines and lights up the dark", "V", "sun"),
    # what harms
    "slow": Do(r"slow(?:s|ed|ing|ness)?(?: down)?", True, "EffectSlow()", "Will", "NONE", 60, 95, 207, 3, 0, "is slowed: it moves at half its speed, with one attack less and penalties to armor class, attacks and reflexes", "T", "spiral"),
    "hold": Do(r"paraly[sz]\w*|holds?|held|freez\w+ (?:in place|solid|the target|enemies|them)", True, "EffectParalyze()", "Will", "MIND_SPELLS", 24, 0, 82, 3, 0, "is paralyzed", "E", "chain", "Mind_Affecting"),
    "root": Do(r"entangl\w*|roots?(?: (?:it|them|enemies|the target)| in place|ed)|snar\w+|binds?|ensnar\w*|immobili[sz]\w*|traps?", True, "EffectEntangle()", "Reflex", "NONE", 24, 0, 2, 1.5, 0, "is held to the spot by vines", "C", "leaf"),
    "stun": Do(r"stun(?:s|ned|ning)?", True, "EffectStunned()", "Will", "MIND_SPELLS", 18, 97, 208, 4, 0, "is stunned", "E", "spiral", "Mind_Affecting"),
    "daze": Do(r"daz(?:e|es|ed|ing)", True, "EffectDazed()", "Will", "MIND_SPELLS", 18, 49, 208, 1, 0, "is dazed and can only walk", "E", "spiral", "Mind_Affecting"),
    "confuse": Do(r"confus(?:es?|ed|ing|ion)|insan\w+|madness", True, "EffectConfused()", "Will", "MIND_SPELLS", 30, 48, 208, 4, 0, "is confused and acts at random", "E", "spiral", "Mind_Affecting"),
    "charm": Do(r"charm(?:s|ed|ing)?|befriend\w*", True, "EffectCharmed()", "Will", "MIND_SPELLS", 60, 140, 208, 2, 0, "takes the caster for a friend", "E", "eye", "Mind_Affecting"),
    "dominate": Do(r"dominat\w+|(?:takes?|gains?) control(?: of| over)?|controls?|enslav\w+", True, "EffectDominated()", "Will", "MIND_SPELLS", 30, 56, 209, 5, 0, "obeys the caster", "E", "eye", "Mind_Affecting"),
    "fear": Do(r"fears?|frighten\w*|terrif\w+|scar(?:es?|ed|ing)|flees?|panic\w*|terror", True, "EffectFrightened()", "Will", "FEAR", 30, 0, 218, 3, 0, "flees in fear", "N", "skull", "Fear"),
    "sleep": Do(r"sleeps?|asleep|slumber\w*", True, "EffectSleep()", "Will", "MIND_SPELLS", 30, 94, 208, 1, 0, "falls asleep", "E", "eye", "Mind_Affecting"),
    "blind": Do(r"blind(?:s|ed|ing|ness)?", True, "EffectBlindness()", "Fortitude", "NONE", 60, 46, 207, 2.5, 0, "is blinded", "N", "eye"),
    "deaf": Do(r"deaf(?:ens?|ened|ening|ness)?", True, "EffectDeaf()", "Fortitude", "NONE", 60, 46, 207, 1.5, 0, "is deafened", "N", "rings"),
    "silence": Do(r"silenc\w+|mut(?:es?|ed)", True, "EffectSilence()", "Will", "NONE", 60, 93, 207, 2.5, 0, "is silenced and can't cast most spells", "I", "rings"),
    "knockdown": Do(r"knock(?:s|ed|ing)?(?: \w+)? (?:down|back|over|prone)|knockdown|throws?(?: \w+)? to the ground|topples?", True, "EffectKnockdown()", "Reflex", "NONE", 6, 0, 0, 2, 0, "is knocked down", "V", "down"),
    "petrify": Do(r"petrif\w+|turns?(?: \w+){0,2} (?:in)?to stone", True, "EffectPetrify()", "Fortitude", "SPELL", 0, 0, 0, 6, 0, "turns to stone", "T", "skull"),
    "poison": Do(r"(?<!of )poison(?:s|ed|ing|ous)?(?! smoke| cloud| gas| mist| fog)|venom(?:ous)?", True, "EffectPoison({poison})", "Fortitude", "POISON", 0, 84, 0, 3, 0, "is poisoned", "N", "drop", "Poison"),
    "disease": Do(r"diseas\w+|plagues?|sickness|sickens?|infect\w*", True, "EffectDisease(DISEASE_SLIMY_DOOM)", "Fortitude", "DISEASE", 0, 51, 0, 3, 0, "falls ill with slimy doom", "N", "skull", "Disease"),
    "kill": Do(r"kills?|slays?|dies?|instant death|death or", True, "EffectDeath()", "Fortitude", "DEATH", 0, 50, 0, 7, 0, "dies", "N", "skull", "Death"),
    "leveldrain": Do(rf"(?:drains?|takes?|steals?) (?P<a>\d+)?(?:an?)? ?levels?|level drain{N}|negative levels?{N}|energy drain", True, "EffectNegativeLevel({n})", "Fortitude", "NEGATIVE", 3600, 81, 207, 4, 1, "loses {n} level(s)", "N", "skull",
                     "Negative"),
    "slowfeet": Do(up(r"speed|movement|pace", True), True, "EffectMovementSpeedDecrease({n})", "Will", "NONE", 60, 95, 207, 1, 30, "moves {n}% slower", "T", "down"),
    "weakability": Do(up(r"(?P<x>" + "|".join(ABILITIES) + ")", True) + r"|weaker(?P<s>)", True, "EffectAbilityDecrease(ABILITY_{x}, {n})", "Fortitude", "NEGATIVE", 60, 91, 207, 2, 4, "loses {n} {x}", "N", "down"),
    "badattack": Do(up(r"attacks?(?: rolls?| bonus)?|to hit|accuracy", True), True, "EffectAttackDecrease({n})", "Will", "NONE", 60, 91, 207, 1, 2, "takes a penalty of {n} on attack rolls", "N", "down"),
    "badarmor": Do(up(r"armou?r(?: class)?|ac|defen[cs]es?", True), True, "EffectACDecrease({n})", "Will", "NONE", 60, 91, 207, 1.5, 2, "loses {n} points of armor class", "T", "down"),
    "badsaves": Do(up(r"sav(?:es?|ing throws?)", True), True, "EffectSavingThrowDecrease(SAVING_THROW_ALL, {n})", "Will", "NONE", 60, 91, 207, 1.5, 2, "takes a penalty of {n} on all saving throws", "N", "down"),
    "vulnerable": Do(r"vulnerab\w+(?: to (?P<x>fire|cold|acid|electricity|lightning|sonic|negative|divine|magic\w*))?", True, "EffectDamageImmunityDecrease(DAMAGE_TYPE_{x}, {n})", "Will", "NONE", 60, 91, 207, 2, 25, "takes {n}% more {x} damage", "N", "down"),
    "curse": Do(r"curs(?:es?|ed|ing)", True, "EffectCurse(2, 2, 2, 2, 2, 2)", "Will", "NEGATIVE", 0, 57, 0, 3, 0, "is cursed: all abilities fall by 2, until the curse is lifted", "N", "skull"),
}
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


@dataclasses.dataclass
class Dice:
    many: int
    sides: int
    plus: int = 0
    each: bool = False  # this many for every caster level
    most: int = 0  # dice at most then
    plus_each: bool = False
    plus_most: int = 0

    def usual(self, level):
        """What it makes at the caster level at which one gets the spell"""
        caster = max(1, 2 * level - 1)
        dice = min(self.many * caster, self.most or 99) if self.each else self.many
        return dice * (self.sides + 1) / 2 + (min(caster * self.plus, self.plus_most or 99) if self.plus_each else self.plus)

    def words(self):
        if self.sides == 1:
            return f"{self.many}" + (" per caster level" + (f", {self.most} at most" if self.most else "") if self.each else "")
        text = f"{self.many}d{self.sides}" + (f" per caster level{f', to a maximum of {self.most}d{self.sides}' if self.most else ''}" if self.each else "")
        return text + (f", +{self.plus} per caster level{f' (to a maximum of +{self.plus_most})' if self.plus_most else ''}" if self.plus_each else f"+{self.plus}" if self.plus else "")


@dataclasses.dataclass
class Spell:
    title: str = ""
    sentence: str = ""
    levels: dict = dataclasses.field(default_factory=dict)  # {column of spells.2da: level}
    level: int = -1
    school: str = ""
    range: str = ""
    way: str = ""
    radius: float = 0.0
    save: str = ""
    half: bool | None = None
    resist: bool | None = None
    damage: list = dataclasses.field(default_factory=list)  # [(Dice, kind)]
    heal: Dice | None = None
    drains: bool = False
    does: list = dataclasses.field(default_factory=list)  # [(key of DOES, number, word)]
    cures: list = dataclasses.field(default_factory=list)  # [(key of CURES, its words)]
    seconds: tuple | None = None  # (how long, whether for every caster level), (0, False): for good
    who: str = ""  # enemies, all, friends, self
    leaves: str = ""  # the power that stays on the ground
    leaves_for: tuple | None = None
    summons: str = ""
    teleports: bool = False
    power: str = ""
    color: tuple | None = None
    tone: str = ""
    smoke: bool = False
    voice: str = ""
    noise: str = ""  # the words for it
    copy_of: int = -1  # row of a spell of the game that is only changed
    code: str = ""
    notes: list = dataclasses.field(default_factory=list)
    unused: list = dataclasses.field(default_factory=list)

    @property
    def harms(self):
        return bool(self.damage or any(DOES[key].harms for key, *_ in self.does) or any(key == "dispel" for key, _ in self.cures))

    @property
    def lasting(self):
        return [one for one in self.does if DOES[one[0]].seconds]


# ---- the sentence ------------------------------------------------------------------------------------------------------
class Words:
    """A sentence from which is taken what was understood"""
    def __init__(self, text):
        self.text = " " + " ".join(str(text).lower().replace("\u2019", "'").split()) + " "

    def take(self, pattern, gap=" "):
        hit = re.search(rf"(?<![\w']){'(?:' + pattern + ')'}(?!\w)", self.text)
        if hit:
            self.text = self.text[:hit.start()] + gap + self.text[hit.end():]
        return hit

    def every(self, pattern):
        while hit := self.take(pattern, " , "):
            yield hit


NUMBERS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "half": 0.5, "twenty": 20}
COUNT = r"(\d+|" + "|".join(NUMBERS) + ")"
LONG = rf"(?:(?:lasts?|lasting|holds?|stays?|remains?|for|during)\s+)+(?:about |up to )?(?:the )?(?:{COUNT}\s+)?(?:an? )?(round|turn|minute|hour|second|day)s?((?:\s*(?:per|/|for each|for every|each|a)\s*(?:caster )?level)?)|" \
       rf"{COUNT}\s+(round|turn|minute|hour)s?(\s*(?:per|/|for each|for every|each)\s*(?:caster )?level)|{COUNT}[- ](round|turn|minute|hour|second)s?(?: long| duration)?()"
IDLE = set("""a an the of that which who whom it its this and or with without for in on at to from by as is are be spell spells magic magical make makes made making deals deal dealing does do doing damage damages hurts harms hits hit
strikes strike target targets targeted enemy enemies foe foes creature creatures everyone everybody all any one single them him her his their someone somebody caster level levels class own new like but also then when while has have
having gives give grants grant causes cause creates create sends send shoots shoot throws throw hurls hurl fires launches launch calls call uses use small big large area radius circle around inside within near ground floor air
effect effects lasting lasts short long strong powerful weak light bright color colored colour coloured can could will would if save saves you your me my i want please should shall so very little some more much bit look looks
looking sound sounds sounding leaves leaving leave behind sudden slowly up out into over per each every time than not only just points point hit same instead now becomes shield ward barrier aura gas beings becoming wreathed dead turns turn wizard's people person living lets let being
friend friends ally allies party friendly hostile through across against between simple nice cool beautiful comes come made put puts together wounds wound bolt
touched covers cover covered fills fill filled makes them no able get gets gains gain grows takes take""".split())


def seconds_of(hit):
    groups = [g for g in (hit.groups()[:3], hit.groups()[3:6], hit.groups()[6:9]) if g[1]][0]
    many = float(NUMBERS.get(groups[0], groups[0] or 1))
    return max(1, round(many * UNITS[groups[1]])), bool(groups[2].strip())


def caster_classes(rules):
    """{word: column of spells.2da} for every class that casts, own ones too"""
    out = {"wizard": "Wiz_Sorc", "sorcerer": "Wiz_Sorc", "mage": "Wiz_Sorc", "sorceress": "Wiz_Sorc", "priest": "Cleric"}
    for n, row in enumerate(rules.rows("classes")):
        if row.get("SpellTableColumn") and row.get("PlayerClass") == "1" and row.get("SpellGainTable"):
            for word in {row["Label"].lower().replace("_", " "), rules.name(n).lower()}:
                out[word] = row["SpellTableColumn"]
    return out


def dice_in(words):
    """Takes the next dice from the words -> (Dice, what stands around them) or None"""
    each = r"(?:\s*(?:(?:\w+\s+){0,3}?)(?:per|for each|for every|each|every|/)\s*(?:caster )?level)"
    hit = words.take(r"(?P<many>\d+)d(?P<sides>\d+)(?:\s*\+\s*(?P<plus>\d+)(?!d)(?P<pluseach>\s*(?:points? )?(?:per|/|for each|for every)\s*(?:caster )?level)?)?")
    if not hit:
        return None
    dice, at = Dice(int(hit["many"]), int(hit["sides"]), int(hit["plus"] or 0), plus_each=bool(hit["pluseach"])), hit.start()
    if not 1 <= dice.many <= 100 or not 2 <= dice.sides <= 100:
        raise ValueError(f"{hit[0]}: dice have 2 to 100 sides, and a spell throws 1 to 100 of them. Nothing was made.")
    rest = words.text[at:]
    if not dice.plus_each and (per := re.match(rf"((?:\s*\w+){{0,3}}?){each}", rest)) and not re.search(r"\d+d\d+", per[0]):
        dice.each, rest = True, per[1] + rest[per.end():]
    if dice.each or dice.plus_each:
        if most := re.match(r"((?:\s*\w+){0,2}?)[\s,(]*(?:up to|to a maximum of|max(?:imum)?(?: of)?|at most|not more than)\s*\+?(\d+)(d\d+)?\)?", rest):
            dice.most, dice.plus_most = (int(most[2]), 0) if dice.each else (0, int(most[2]))
            rest = most[1] + rest[most.end():]
        elif dice.each:
            dice.most = 10 * dice.many
    words.text = words.text[:at] + rest
    return dice, at


def kind_after(words, at):
    """The kind of damage that is said right behind the dice"""
    rest = words.text[at:]
    for pattern, kind in KINDS_OF_DAMAGE:
        if hit := re.match(rf"\s*(?:points? of |of )?(?:\w+ )?(?:{pattern})\s*(?:damage|energy|hurt|harm)?\b", rest):
            if re.match(r"\s*(?:points? of |of )?damage\b", rest):
                break
            words.text = words.text[:at] + " " + rest[hit.end():]
            return kind
    if hit := re.match(r"\s*(?:points? of )?(damage|hit points?|hp)\b", rest):
        words.text = words.text[:at] + " " + rest[hit.end():]
    return ""


def names_of_spells(haks=()):
    """{name: row of spells.2da}, the ones people cast first"""
    out = {}
    for n, row in sorted(enumerate(Rules(haks).rows("spells")), key=lambda one: one[1].get("UserType") != "1"):
        if str(row.get("Name")).isdigit() and (name := palette.text_of(int(row["Name"]))):
            out.setdefault(name.strip().lower(), n)
    return out


def name_in(text):
    """The name that somebody gives to what they want -> (name or "", the rest): "Ice Burst: a ball of ice", "a ball of ice called Ice Burst" """
    if named := re.match(r"\s*[\"“]?([A-Z][\w' -]{1,38}?)[\"”]?\s*:\s+(?=\S)", text):
        return named[1].strip(), text[named.end():]
    if named := re.search(r"(?:,?\s*(?:called|named)\s+)[\"“']?([A-Z][\w']*(?:[ -](?:of|the|and|[A-Z][\w']*))*)[\"”']?", text):
        return named[1].strip(), text[:named.start()] + " " + text[named.end():]
    return "", text


def is_spell(text, haks=()):
    """Whether a sentence is about a spell, and not about a person, a weapon or a thing"""
    low = name_in(str(text))[1].lower()
    if re.search(r"\b(?:swords?|\w*axes?|\w*bows?|maces?|hammers?|daggers?|staff|spears?|rings? of|amulets?|scrolls?|potions?|wands?|helmets?|cloaks?|traps?)\b(?! of (?:light|fire|ice))", re.sub(r"\b(?:of|like) .*", "", low)):
        return False
    if hit := re.match(r"\s*(?:a spell |something |one )?(?:like|similar to|a copy of|same as)\s+(?:the spell |a |the )?(.+)", low):
        return any(re.match(rf"{re.escape(name)}(?!\w)", hit[1]) for name in names_of_spells(haks))
    if re.search(r"\b(?:knows?|casts?|casting|wearing|holding)\b", low):
        return False
    dice, works = re.search(r"\d+d\d+", low), re.search(r"\b(?:damage|heals?|per (?:caster )?level|reflex|will (?:save|half|negates)|fortitude|cone|ball|bolt|ray)\b", low)
    return bool(re.search(r"\b(?:spell|cantrip|incantation)s?\b", low) or dice and works or re.search(r"\b(?:reflex|will|fortitude)\b.{0,12}\b(?:half|negates?|saves?)\b", low)
                or re.search(r"^\s*(?:an? |the )?(?:\w+ )?(?:curse|blessing|enchantment)\b(?! (?:man|woman|knight|chest))", low))


def understood(sentence, title="", haks=(), creatures=(), sounds=None, before=None):
    """-> Spell. creatures: rows of the palette, for what it summons. sounds: words -> file of a sound or "". before: the spell that is changed"""
    text, rules = str(sentence).strip(), Rules(haks)
    title, text = (title, text) if title else name_in(text)
    title = re.sub(r"[\"“”:]", "", title).strip()
    if len(title) > 40:
        raise ValueError(f"{title!r} is too long for the name of a spell: 40 letters at most. Nothing was made.")
    spell = dataclasses.replace(before) if before else Spell()
    spell.notes, spell.unused, spell.title, spell.sentence = [], [], title or spell.title, f"{before.sentence}; {text}" if before else text
    words = Words(text)
    if like := re.search(r"\b(?:like|similar to|a copy of|same as|based on)\s+(?:the spell |a |an |the )?(.+)", words.text):
        names = names_of_spells(haks)
        hit = max((name for name in names if re.match(rf"{re.escape(name)}(?!\w)", like[1])), key=len, default="")
        if hit:
            words.text = words.text[:like.start()] + " " + like[1][len(hit):]
            if hit in LIKE:
                base = understood(LIKE[hit], haks=haks)
                spell = dataclasses.replace(base, title=spell.title, sentence=spell.sentence, notes=[], unused=[])
            else:
                spell.copy_of = names[hit]
        elif re.match(r"[a-z' ]+?(?:,| but )", like[1]):
            raise ValueError(f"No spell of the game is called {re.split(r',| but ', like[1])[0].strip()!r}. study_2da(\"spells\", \"part of its name\") looks for one. Nothing was made.")
    # who casts it, and at which level
    classes, found = caster_classes(rules), {}
    listed = "|".join(sorted(map(re.escape, classes), key=len, reverse=True))
    one = rf"(?:{listed})s?"
    for hit in words.every(rf"(?:(?:for|by|of|an?|the)\s+)*(?P<who>{one}(?:\s*(?:,|and|or|&|/)\s*{one})*)\s*(?:of |at |spells? of |spells? )?(?:levels?|lvl)?\s*(?P<n>\d)(?:st|nd|rd|th)?(?!\d|d\d)(?: levels?)?(?: spells?)?|"
                           rf"(?P<m>\d)(?:st|nd|rd|th)?[- ]levels?\s+(?:for\s+)?(?P<whom>{one}(?:\s*(?:,|and|or|&|/)\s*{one})*)(?: spells?)?|levels? (?P<k>\d)(?:\s+(?:spells?\s+)?for)?\s+(?:the )?(?P<whose>{one}(?:\s*(?:,|and|or|&|/)\s*{one})*)"):
        for name in re.findall(listed, hit["who"] or hit["whom"] or hit["whose"]):
            found[classes[name]] = int(hit["n"] or hit["m"] or hit["k"])
    told = words.take(r"(?:of )?(?:spell )?(?:levels?|lvl) (\d)(?: spells?)?|(\d)(?:st|nd|rd|th)[- ]level(?: spells?)?")
    if told:
        spell.level = int(told[1] or told[2])
    open_classes = {classes[name] for hit in words.every(rf"(?:for |by )?(?:the )?({one})(?: spells?)?") for name in re.findall(listed, hit[1])}
    if found or open_classes:
        spell.levels = found | {column: spell.level if told else -1 for column in open_classes if column not in found}
    elif told:
        spell.levels = {column: spell.level for column in spell.levels}
    # what stays behind
    if hit := words.take(rf"(?:and )?(?:leav(?:es?|ing)|leaves behind)\s+(?:behind\s+)?(.*?)\s*(?:on the (?:ground|floor)|behind|on the spot|where it (?:hits|lands)|(?=,|;|\.|$))(?:\s*(?:for\s+{COUNT}\s+(round|turn|minute|second)s?))?"):
        spell.leaves = power_in(hit[1]) or ("smoke" if re.search(spellfx.SMOKE, hit[1]) else "") or "same"
        spell.leaves_for = (round(NUMBERS.get(hit[2], int(hit[2]) if hit[2].isdigit() else 1) * UNITS[hit[3]]), False) if hit[2] else None
    # saves, resistance, length
    if words.take(r"no sav(?:e|ing throw)s?(?: allowed)?|without (?:a )?sav(?:e|ing throw)s?|nobody can (?:resist|avoid|dodge) it"):
        spell.save, spell.half = "none", False
    elif hit := words.take(r"(reflex(?:es)?|will|fort(?:itude)?)(?: sav(?:es?|ing throws?))?(?:\s*(?:for|to|:|is|does|takes?)?\s*(half|1/2|halves|negates?|avoids?|none|nothing|resists?|ends?|partial)(?: (?:damage|it|of it|the damage))*)?"):
        spell.save = {"r": "Reflex", "w": "Will", "f": "Fortitude"}[hit[1][0]]
        spell.half = {"h": True, "1": True, "p": True}.get((hit[2] or " ")[0], False if hit[2] else None)
    if words.take(r"(?:no|without|ignor\w+|through|passes|not stopped by) (?:any )?(?:spell|magic) resistance"):
        spell.resist = False
    elif words.take(r"(?:with |allows? )?spell resistance(?: applies| counts|: yes)"):
        spell.resist = True
    if words.take(r"permanent(?:ly)?|for ?ever|for good|until (?:it is )?dispelled"):
        spell.seconds = (0, False)
    elif hit := words.take(LONG):
        spell.seconds = seconds_of(hit)
    # range and size
    if hit := words.take(r"(?:at |over |with )?(?:an? )?(long|medium|middle|short|close) (?:range|distance)|range:? (long|medium|short|touch|personal|self)|from (?:very )?(far)(?: away)?"):
        spell.range = {"l": "L", "m": "M", "s": "S", "c": "S", "f": "L", "t": "T", "p": "P"}[next(g for g in hit.groups() if g)[0]] if "self" not in hit[0] else "P"
    NOUN = r"(?:circle|area|radius|sphere|ring|range|spot|burst|blast|explosion|place|cloud|field|zone|pool|patch|ball|fog|wall)"
    if hit := words.take(rf"(?:in |within |over |with )?(?:an? |the )?(?:(\d+(?:\.\d+)?)[- ]?(m|meters?|metres?|ft|feet|foot|')\b(?: (?:wide|large|big|long))?(?: {NOUN})?|(?:area|radius|circle)(?: of)? (\d+(?:\.\d+)?) ?(m|meters?|metres?|ft|feet|foot)?)"):
        much = float(hit[1] or hit[3]) * (0.3048 if (hit[2] or hit[4] or "m")[0] in "f'" else 1)
        spell.radius = min(20.0, round(much / (2 if "wide" in hit[0] else 1), 2))
        if spell.radius < 0.5:
            raise ValueError(f"{hit[0].strip()} is too small for an area. Nothing was made.")
    elif hit := words.take(rf"(?:in |within |over |of |with )?(?:an? |the )?(tiny|small|little|medium|big|large|wide|great|huge|enormous|gargantuan|colossal|gigantic)(?:[- ]sized)? {NOUN}(?!s? of)"):
        spell.radius = SIZES.get(hit[1]) or {"tiny": 1.67, "little": 1.67, "big": 5.0, "wide": 5.0, "great": 5.0, "enormous": 8.33, "gigantic": 10.0}[hit[1]]
    elif hit := words.take(rf"(?:in |within |over )(?:an? |the )?(?:circle|area|radius)|everyone near(?:by)?|(?:all|everyone|everybody|enemies|foes|friends|allies) (?:around|near|within|in the area)"):
        spell.radius = 5.0
    # whom
    if words.take(r"(?:only |all |the )?(?:his |her |my |your |the caster's )?(?:friends|allies|party|companions|comrades)|friendly creatures|(?:one|an?) (?:friend|ally|companion)(?P<one>)"):
        spell.who = "friends"
        spell.radius = spell.radius or (0 if re.search(r"\b(?:an?|one) (?:friend|ally|companion)\b", text.lower()) else 10.0)
    elif words.take(r"(?:only |just )(?:enemies|foes|hostile creatures|the enemy)|(?:doesn't|does not|never|not) (?:hurt|harm|touch) (?:friends|allies|the party)|spares? (?:friends|allies)|enemies only"):
        spell.who = "enemies"
    elif words.take(r"(?:on|of|to|for) (?:the caster|oneself|yourself|himself|herself|myself|me)|(?:the |its )?caster(?: only| himself| herself)?(?= (?:gains?|becomes?|gets?|is|moves?|can|regenerat\w+|sees?|turns?))|self only|personal"):
        spell.who = "self"
    if words.take(r"teleports?|blinks?|jumps? to|steps? through (?:the )?shadows?|dimension door"):
        spell.teleports, spell.way = True, "self"
    if hit := words.take(r"(?:summons?|conjures?(?: up)?|calls? (?:up |forth |for )?)\s*(?:an? |the |some )?((?:[a-z'-]+ ){0,3}?[a-z'-]+)(?=\s*(?:,|;|\.|for\b|that\b|who\b|which\b|to\b|with\b|$))"):
        spell.summons, spell.way = whom(hit[1].strip(), creatures), "summon"
    if words.take(r"(?:drains?|steals?|sucks?|absorbs?) (?:the |its |their )?(?:life|blood|health|hit points)|vampiric|heals the caster(?: by \w+)*|life ?steal(?:s|ing)?"):
        spell.drains, spell.power = True, spell.power or "negative"
    # dice
    healing = r"heal(?:s|ing)?|cures?|restores?|mends?"
    fresh = []
    while got := dice_in(words):
        dice, at = got
        before_it = re.split(r"[,;.]", words.text[:at])[-1]
        if re.search(rf"\b(?:{healing})\b", before_it) and not re.search(r"\b(?:deals?|damage|hurts?)\b", before_it):
            spell.heal = dice
            kind_after(words, at)
        elif hp := re.match(r"\s*temporary (?:hit points|hp)", words.text[at:]):
            words.text = words.text[:at] + f" {round(dice.usual(3))}" + words.text[at:]
        else:
            fresh.append((dice, kind_after(words, at)))
    if hit := words.take(rf"(?:{healing})(?: \w+)? (?:for |by )?(?:(\d+)(?: hit points| points| hp)?|(completely|fully|all (?:wounds|damage|hit points)))"):
        spell.heal = Dice(int(hit[1] or 250), 1)
    if hit := words.take(r"(?<!\+)(?<!\+ )(\d+)(?: points? of)? (?:(\w+) )?damage"):
        kind = next((kind for pattern, kind in KINDS_OF_DAMAGE if re.fullmatch(pattern, hit[2] or "")), "")
        fresh.append((Dice(int(hit[1]), 1), kind))
    # how long, for this one after what stays on the ground; then what it does
    does, taken = [], set()
    if spell.copy_of < 0:
        for key, (pattern, *_) in CURES.items():
            if hit := words.take(pattern):
                spell.cures = [c for c in spell.cures if c[0] != key] + [(key, (hit.groupdict().get("x") or "").strip(" ,&"))]
        for key, do in DOES.items():
            if key == "curse":
                continue
            for hit in words.every(apart(do.words)):
                parts = {k[0]: v for k, v in hit.groupdict().items() if v is not None}
                number = int(parts.get("n") or parts.get("a") or do.usual)
                word = parts.get("x") or ("strength" if "s" in parts else "")
                if (key, word) not in taken:
                    taken.add((key, word))
                    does.append((key, number, word))
        cursed = words.take(r"(?:an? )?curs(?:es?|ed|ing)")
        if cursed and not (does or fresh or spell.heal or spell.cures):
            does.append(("curse", 0, ""))
        if cursed:
            spell.power, spell.school = spell.power or "negative", spell.school or "N"
        if hit := words.take(r"bless(?:es|ed|ing)?"):
            spell.power = spell.power or "divine"
            if not (does or fresh or spell.heal or spell.cures or spell.does):
                does += [("attack", 1, ""), ("saves", 1, "")]
    does = [one for one in does if not (one[0] in ("resist",) and one[2] in ("spell", "magic") and "resistance" in text)]
    spell.does = [one for one in spell.does if one[0] not in {d[0] for d in does}] + does
    # the look
    if hit := words.take(rf"(?:and )?(?:with|and) (?:the )?(?:sounds? of |noise of )?(?:an? |the )?(?P<of>[a-z ]*?(?:thunder|bells?|scream\w*|roar\w*|howl\w*|whisper\w*|laugh\w*|drums?|choir|wind))(?: sounds?| noise)?|sounds? (?:like|of) (?:an? |the )?(?P<like>[a-z ]+?)(?=,|;|\.| and |$)"):
        spell.noise = (hit["of"] or hit["like"]).strip()
        spell.voice = (sounds(spell.noise) if sounds else "") or ""
        if not spell.voice:
            spell.notes.append(f"No sound of the game fits {spell.noise!r}: find_sounds shows what there is")
    SHADE = "|".join(sorted([*spellfx.colors.SHADES, *spellfx.colors.ISH], key=len, reverse=True))
    COLOR = "|".join(sorted({*spellfx.colors.NAMED} - {"ice", "fire", "flame", "acid", "blood"}, key=len, reverse=True)) + "|grey|golden|silvery|bloody"
    if hit := words.take(rf"(?:(?:{SHADE})\s+)*(?:(?:{COLOR}|#[0-9a-f]{{6}})(?:\s+and\s+|[ -]))*(?:{COLOR}|#[0-9a-f]{{6}})"):
        spell.tone, spell.color = hit[0].strip(), spellfx.light(hit[0])
        if spell.color == (70, 20, 110):
            spell.notes.append("Light can't be black in the game, so it is a very dark violet")
    for school, name in SCHOOLS.items():
        if words.take(rf"(?:school(?: of)? )?{name.lower()[:-3]}\w*(?: school| spells?)?"):
            spell.school = school
    seen = power_in(words.text)
    if re.search(rf"\b(?:{spellfx.SMOKE})\b", words.text):
        spell.smoke = True
    if words.take(r"around (?:the caster|me|you|oneself|himself|herself)"):
        spell.way = "wave"
    for way, pattern in WAYS if spell.way != "wave" else [("wave", "|".join(p for w, p in WAYS if w in ("wave", "ball", "rain", "field")))]:
        if hit := words.take(pattern):
            if way == "bolt" and re.search(rf"\b(?:{spellfx.POWERS['electricity'].words})\b", text.lower()) and hit[0].strip().startswith("bolt"):
                way = "line"
            if way != "touch" or not spell.way:
                spell.way = way if spell.way not in ("summon",) else spell.way
            spell.range = "T" if way == "touch" and not spell.range else spell.range
            seen = seen or power_in(hit[0])
            break
    words.take(spellfx.SMOKE)
    if re.search(r"\bfireballs?\b", text.lower()) and not like:
        seen = "fire"
    spell.power = seen or spell.power
    for power in spellfx.POWERS.values():
        for _ in words.every(power.words):
            pass
    if fresh:
        own = DEALS.get(spell.power, spell.power) if spell.power in DAMAGE or spell.power in DEALS else ""
        first = next((kind for _, kind in fresh if kind), "") or (spell.damage[0][1] if before and not seen and spell.damage else "") or own or (spell.damage[0][1] if spell.damage else "magic")
        spell.damage = [(dice, kind or first) for dice, kind in fresh]
    elif before and seen and spell.damage:
        spell.damage = [(dice, seen if seen in DAMAGE else kind) for dice, kind in spell.damage[:1]] + spell.damage[1:]
    elif spell.copy_of < 0 and not (spell.heal or spell.does or spell.cures or spell.summons or spell.teleports or spell.damage):
        spell.guess = True
    left = [w for w in re.findall(r"[a-z][a-z'-]+", words.text) if w not in IDLE]
    spell.unused = list(dict.fromkeys(left))
    return completed(spell, rules)


def power_in(words):
    """The power that is said first in the words"""
    hits = [(hit.start(), name) for name, power in spellfx.POWERS.items() if (hit := re.search(rf"\b(?:{power.words})\b", words))]
    return min(hits)[1] if hits else ""


def whom(words, creatures):
    """The file name of the creature that is meant"""
    words = re.sub(r"^(?:an?|the|one|some)\s+", "", words)
    names = {}
    for row in creatures:
        names.setdefault(row["path"][-1].lower(), row["resref"])
    single = words.removesuffix("s")
    fits = [n for n in (words, single) if n in names] or sorted((n for n in names if re.search(rf"\b{re.escape(single)}s?\b", n)), key=len) or sorted((n for n in names if re.search(rf"\b{re.escape(single.split()[-1])}\b", n)), key=len)
    if not fits:
        raise ValueError(f"Which creature shall come? No creature is called {words!r}: find_blueprints(\"creature\", \"...\") shows them, and make_person makes a new one. Nothing was made.")
    return f"{names[fits[0]]}={fits[0]}"


def completed(spell, rules):
    """Fills in what wasn't said with what fits"""
    note, damage = spell.notes.append, spell.damage
    if spell.copy_of >= 0:
        row = rules.rows("spells")[spell.copy_of]
        spell.levels = spell.levels or {c: int(row[c]) for c in ("Bard", "Cleric", "Druid", "Paladin", "Ranger", "Wiz_Sorc") if row.get(c)}
        spell.level = max(spell.levels.values(), default=int(float(row.get("Innate") or 1)))
        spell.school, spell.range = row["School"], row["Range"]
        spell.power = spell.power or next((n for n, p in spellfx.POWERS.items() if any(p.ending in str(row.get(c) or "").lower() for c in ("ConjHandVisual", "ConjHeadVisual", "ConjGrndVisual"))), "magic")
        spell.title = spell.title or titled(spell, palette.text_of(int(row["Name"])))
        spell.code = code_of(spell.title)
        spell.levels = {c: max(0, level if level >= 0 else spell.level) for c, level in spell.levels.items()}
        return spell
    spell.power = spell.power or (damage[0][1] if damage and damage[0][1] in spellfx.POWERS else "") or ("positive" if spell.heal or spell.cures else "") or (
        {"E": "mind", "N": "negative", "I": "mind"}.get(DOES[spell.does[0][0]].school, "magic") if spell.does else "magic")
    if getattr(spell, "guess", False):
        dice = Dice(1, 6, 0, True, 10) if spell.level < 0 or spell.level > 2 else Dice(max(1, 2 * spell.level), 6)
        spell.damage = damage = [(dice, DEALS.get(spell.power, spell.power))]
        note(f"What it does wasn't said, so it deals {dice.words()} {damage[0][1]} damage")
    harms = spell.harms
    if not spell.who:
        spell.who = "all" if harms else "friends"
    if not harms and spell.who in ("all", "enemies"):
        spell.who = "friends"
    if harms and spell.who == "friends":
        spell.who = "enemies"
    if not spell.way:
        spell.way = "self" if spell.who == "self" else "ball" if harms and spell.radius and damage else "wave" if not harms and spell.radius else "burst" if spell.radius else "bolt" if damage else "touch" if not harms else "aim"
    if spell.way in ("bolt", "beam", "touch") and spell.radius and harms:
        spell.way = "ball" if spell.way == "bolt" else spell.way
    if spell.way in ("ball", "rain", "burst", "field", "wave") and not spell.radius:
        burst = re.search(r"\b(?:explo\w+|bursts?|blasts?|area|circle)\b", spell.sentence.lower())
        spell.radius = 0.0 if spell.way == "ball" and not burst and spell.damage and not spell.leaves else 5.0
        if spell.radius:
            note("It reaches 5 m around the spot")
        elif spell.way == "ball":
            note("It hits one target; say \"in a small circle\" for an explosion")
    if not harms and spell.way in ("ball", "bolt", "beam", "cone", "line", "rain") and not spell.summons:
        spell.way = "touch" if not spell.radius else "wave"
    # its level: from what it does, if it wasn't said
    strong = strength(spell)
    if not spell.levels:
        level = spell.level if spell.level >= 0 else strong
        healer = spell.heal or spell.cures or spell.power in ("divine", "positive")
        spell.levels = {"Cleric": level} if healer else {"Druid": level} if spell.power == "nature" else {"Wiz_Sorc": level}
        note(f"For {in_words(spell.levels, rules)}, " + ("as the level was said" if spell.level >= 0 else "which fits its strength"))
    elif min(spell.levels.values()) < 0:
        spell.levels = {column: level if level >= 0 else strong for column, level in spell.levels.items()}
        note(f"For {in_words(spell.levels, rules)}, which fits its strength")
    if spell.level < 0 or spell.level not in spell.levels.values():
        spell.level = spell.levels.get("Wiz_Sorc", min(spell.levels.values()))
    strong = strength(spell)
    if strong > spell.level + 1:
        note(f"STRONG: as much as the game's spells of about level {strong} do, not {spell.level}")
    elif strong < spell.level - 2 and (damage or spell.heal):
        note(f"Weak: about as much as the game's spells of level {strong} do")
    first = DOES[spell.does[0][0]] if spell.does else None
    spell.school = spell.school or ("C" if spell.summons or spell.heal or spell.teleports else "N" if spell.power == "negative" else "V" if damage else first.school if first else "A" if spell.cures else "C")
    spell.range = spell.range or ("P" if spell.way in ("self", "wave") else "T" if spell.way == "touch" else "S" if spell.way in ("cone", "summon") else "L" if spell.way in ("ball", "rain", "burst") and spell.radius else "M")
    if spell.who == "self":
        spell.way, spell.range, spell.radius = "self", "P", 0.0
    if spell.teleports:
        spell.range = "M" if spell.range == "P" else spell.range
    # saves
    if harms and not spell.save:
        spell.save = "none" if spell.way in ("beam", "bolt") and damage and not spell.does else "Reflex" if damage else first.save if first else "none"
        if spell.save != "none":
            note(f"Save: {spell.save} {'halves' if damage else 'negates'}")
    if spell.save not in ("", "none") and spell.half is None:
        spell.half = bool(damage)
    if spell.half and not damage:
        spell.half = False
    if not harms:
        spell.save, spell.half = "", False
    if spell.resist is None:
        spell.resist = harms
    # length
    if spell.lasting and spell.seconds is None:
        usual = min(DOES[key].seconds for key, *_ in spell.lasting)
        spell.seconds = (6, True) if usual <= 60 and spell.level > 1 and harms and usual > 6 else (usual, False) if usual <= 60 else (60, True) if usual <= 600 else (3600, True)
        note(f"It lasts {time_in_words(spell.seconds)}")
    if spell.way == "field":
        spell.seconds = spell.seconds or (6, True)
    if spell.summons:
        spell.seconds = spell.seconds or (3600 * 24, False)
    if spell.leaves:
        spell.leaves = spell.power if spell.leaves in ("same", "smoke") else spell.leaves
        spell.leaves_for = spell.leaves_for or (18, False)
    spell.title = spell.title or titled(spell)
    spell.code = code_of(spell.title)
    return spell


def strength(spell):
    """The level at which the game has something as strong"""
    level = max(spell.levels.values(), default=-1)
    area = bool(spell.radius or spell.way in ("cone", "line", "wave", "field")) and spell.way != "touch"
    worth = [DOES[key].worth + (1 if area and DOES[key].harms else 0.5 if area else 0) + max(0, (n - DOES[key].usual) / max(4, DOES[key].usual) if DOES[key].usual else 0) for key, n, _ in spell.does]
    for dice in [Dice(sum(d.many * (d.sides + 1) / 2 for d, _ in spell.damage if not d.each), 1)] * bool(spell.damage) + [d for d, _ in spell.damage if d.each] + [spell.heal] * bool(spell.heal):
        if dice.each:
            worth.append(min(9, (dice.most or 10) * dice.many * (dice.sides + 1) / 2 / 11.7 / dice.many + (0 if area else -0.7)))
        else:
            much = dice.usual(max(1, level))
            worth.append(much / 6.5 + (0.6 if area else 0) if much < 40 else min(9, 5 + much / 40))
    worth += [CURES[key][4] for key, _ in spell.cures] + [2.5] * bool(spell.summons) + [3.5] * spell.teleports
    return max(0, min(9, int(max(worth, default=1) + 0.3 * (len(worth) - 1) + spell.drains + 0.25)))


ADJECTIVES = dict(slow="Slowing", hold="Binding", root="Grasping", stun="Stunning", daze="Dazing", confuse="Maddening", charm="Charming", dominate="Commanding", fear="Dreadful", sleep="Drowsy", blind="Blinding", deaf="Deafening",
                  silence="Silencing", knockdown="Toppling", petrify="Stone", poison="Poison", disease="Plague", kill="Deadly", leveldrain="Draining", haste="Swift", speed="Swift", invisibility="Unseen", ability="Mighty",
                  regeneration="Renewing", trueseeing="Seeing", ultravision="Night", toughness="Stone", concealment="Blurred")


def titled(spell, of=""):
    """A name for a spell that got none"""
    tone = spell.tone.split()[-1].title() if spell.tone else ""
    tone = {"Grey": "Gray"}.get(tone, tone)
    if of:
        return f"{tone or 'Other'} {of}"[:40]
    power = {"fire": "Fire", "cold": "Frost", "electricity": "Lightning", "acid": "Acid", "sonic": "Thunder", "divine": "Holy", "negative": "Shadow", "mind": "Mind", "nature": "Thorn", "positive": "Healing", "magic": "Arcane"}[spell.power]
    first = spell.does[0][0] if spell.does else ""
    power = ADJECTIVES.get(first, power) if not spell.damage and not spell.heal else power
    what = {"burst": "Burst", "ball": "Ball" if not spell.radius else "Burst", "bolt": "Bolt", "beam": "Ray", "cone": "Cone", "line": "Lance", "rain": "Storm", "field": "Cloud", "wave": "Wave", "summon": "Call"}.get(spell.way) or (
        "Light" if spell.heal else "Curse" if spell.harms else "Shield" if first in ("armor", "resist", "toughness", "spellres", "immune", "damageshield") else "Step" if spell.teleports else "Blessing" if spell.does else {"raise": "Return", "dispel": "Breaking"}.get(spell.cures[0][0], "Relief") if spell.cures else "Light")
    return " ".join(w for w in (tone, power, what) if w)


def code_of(title):
    """Its script; icons and scroll begin with other letters"""
    return "sp_" + (re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", title.lower())).strip("_")[:11].strip("_") or "own")


# ---- words for people -------------------------------------------------------------------------------------------------------
def time_in_words(seconds):
    much, each = seconds
    if not much:
        return "for good"
    for unit, size in (("hour", 3600), ("turn", 60), ("round", 6), ("second", 1)):
        if much % size == 0:
            return f"{much // size} {unit}{'s' * (much // size != 1)}" + (" per caster level" if each else "")


def in_words(levels, rules=None):
    names = {"Wiz_Sorc": "Wizard / Sorcerer"}
    return ", ".join(f"{names.get(column, column.replace('_', ' '))} {level}" for column, level in sorted(levels.items()))


def sized(radius):
    return next((name.title() for name, much in SIZES.items() if abs(much - radius) < 0.02), f"{radius:g} m radius")


def fine(text):
    return text[:1].upper() + text[1:]


def says(spell, one):
    key, number, word = one
    return DOES[key].says.format(n=number, x=word)


def described(spell, rules=None):
    """What the player reads, in the way of the game's own spells"""
    kinds = {"magic": "Force"}
    area = "Caster" if spell.way in ("self",) else "Spell Cone" if spell.way == "cone" else "Line, 30 m" if spell.way == "line" else "Point" if spell.summons else sized(spell.radius) if spell.radius else "Single"
    immunity = [kinds.get(kind, kind.title()) for _, kind in spell.damage] + [DOES[key].immunity.replace("_", "-") for key, *_ in spell.does if DOES[key].immunity]
    lasts = "24 Hours" if spell.summons and spell.seconds[0] == 86400 else fine(time_in_words(spell.seconds)).replace("For good", "Permanent").replace(" per caster level", " / Level") if spell.seconds and (spell.lasting or spell.way == "field" or spell.summons) else "Permanent" if any(key in ("petrify", "curse") for key, *_ in spell.does) else "Instant"
    save = "Harmless" if not spell.harms else "None" if spell.save in ("", "none") else f"{spell.save} {'1/2' if spell.half else 'Negates'}"
    head = [f"Caster Level(s): {in_words(spell.levels)}", f"Innate Level: {spell.level}", f"School: {SCHOOLS.get(spell.school, spell.school)}", f"Descriptor(s): {', '.join(dict.fromkeys(immunity))}".rstrip(), "Component(s): Verbal, Somatic",
            f"Range: {RANGES[spell.range]}", f"Area of Effect / Target: {area}", f"Duration: {lasts}", "Additional Counter Spells:", f"Save: {save}", f"Spell Resistance: {'Yes' if spell.resist else 'No'}"]
    return "\n".join(head) + "\n\n" + story(spell)


def story(spell):
    tone, powers = f"{spell.tone} " if spell.tone else "", {"electricity": "lightning", "divine": "holy light", "negative": "shadow", "mind": "strange light", "nature": "the wild", "positive": "healing light", "magic": "magic", "sonic": "thunder"}
    of = tone + ("smoke" if spell.smoke else powers.get(spell.power, spell.power))
    whom = "Everyone" if spell.who == "all" else "Every enemy" if spell.who == "enemies" else "Every friend"
    begins = {"ball": f"The caster hurls a ball of {of}" + (" that explodes where it lands." if spell.radius else " at the target."), "bolt": f"A bolt of {of} flies from the caster's hand.", "beam": f"A ray of {of} strikes the target.",
              "cone": f"A cone of {of} shoots forth from the caster's hands.", "line": f"A lance of {of} runs through all that stand in its way.", "rain": f"{fine(of)} comes down from above.", "field": f"{fine(of)} fills the place and stays there.",
              "wave": f"A wave of {of} spreads from the caster.", "touch": f"The caster's hands are wreathed in {of}.", "self": f"The caster is wreathed in {of}.", "burst": f"{fine(of)} bursts forth at the chosen spot.", "aim": f"{fine(of)} takes hold of the target.", "summon": ""}[spell.way]
    out, who = [begins] if begins else [], ("The caster" if spell.way == "self" else f"{whom} in the area" if spell.radius or spell.way in ("cone", "line") else "The target")
    if spell.damage:
        parts = [f"{dice.words()} points of {'magical' if kind == 'magic' else kind} damage" for dice, kind in spell.damage]
        out.append(f"{who} takes {' and '.join(parts)}" + (f"; a successful {spell.save} save halves this" if spell.half else "") + ".")
    if spell.drains:
        out.append("The caster is healed by half of it.")
    if spell.heal:
        out.append(f"{who} is healed for {spell.heal.words() if spell.heal.many < 250 else 'all'} points of damage." + (" The undead are harmed instead." if not spell.radius else ""))
    if spell.does:
        doing = " and ".join(says(spell, one) for one in spell.does)
        out.append(f"{who} {doing}" + (f", unless a {spell.save} save succeeds" if spell.save not in ("", "none") else "") + "." + (f" This lasts {time_in_words(spell.seconds)}." if spell.lasting and spell.seconds and spell.way != "field" else ""))
    out += [f"{who} {CURES[key][2].format(x=word)}." for key, word in spell.cures]
    if spell.summons:
        out.append(f"A {spell.summons.split('=')[1]} comes and serves the caster.")
    if spell.teleports:
        out.append("The caster vanishes and appears at the chosen spot.")
    if spell.leaves:
        out.append(f"What stays on the ground {STAYS[left_kind(spell.leaves)][1]}, for {time_in_words(spell.leaves_for)}.")
    return " ".join(out)


# ---- the script --------------------------------------------------------------------------------------------------------------
STAYS = {  # what a power does that stays on the ground: (statements for one who stands in it, for people)
    "fire": ("EffectDamage(Dice(1, 6, nMeta), DAMAGE_TYPE_FIRE)", "burns for 1d6 points of fire damage each round"), "acid": ("EffectDamage(Dice(1, 6, nMeta), DAMAGE_TYPE_ACID)", "burns for 1d6 points of acid damage each round"),
    "electricity": ("EffectDamage(Dice(1, 6, nMeta), DAMAGE_TYPE_ELECTRICAL)", "strikes for 1d6 points of electricity damage each round"), "cold": ("EffectMovementSpeedDecrease(40)", "is slippery and slows by 40%"),
    "negative": ("EffectDamage(Dice(1, 4, nMeta), DAMAGE_TYPE_NEGATIVE)", "drains 1d4 points of life each round"), "divine": ("EffectDamage(Dice(1, 4, nMeta), DAMAGE_TYPE_DIVINE)", "burns for 1d4 points of divine damage each round"),
    "nature": ("EffectMovementSpeedDecrease(40)", "clings to the feet and slows by 40%"), "other": ("EffectAttackDecrease(2)", "confuses the eye: -2 on attack rolls"),
}


def left_kind(power):
    return power if power in STAYS else "other"


HEAD = '''// {title}
// {mark}{sentence}
//
{about}

#include "x2_inc_spellhook"
#include "x0_i0_spells"

const int THIS_SPELL = {row};  // its row in spells.2da
'''
DICE = '''
// Throws dice, with the metamagic feats Maximize and Empower
int Dice(int nDice, int nSides, int nMeta)
{
    int nSum = 0;
    int n;
    for (n = 0; n < nDice; n++)
        nSum += nMeta == METAMAGIC_MAXIMIZE ? nSides : Random(nSides) + 1;
    return nMeta == METAMAGIC_EMPOWER ? nSum + nSum / 2 : nSum;
}
'''


def lasts(seconds, meta=True):
    much, each = seconds
    unit, size = next((u, s) for u, s in (("HoursToSeconds", 3600), ("TurnsToSeconds", 60), ("RoundsToSeconds", 6), ("", 1)) if much % s == 0)
    many = f"{much // size}" + (" * nLevel" if each else "")
    many = "nLevel" if many == "1 * nLevel" else many
    return f"{unit}({many})" if unit else f"IntToFloat({many})"


def rolled(dice):
    """The dice as script, and the lines that come before it"""
    many = f"{dice.many}" if not dice.each else f"{f'{dice.many} * ' if dice.many > 1 else ''}nLevel"
    if dice.each and dice.most:
        many = f"(nLevel > {dice.most // dice.many} ? {dice.most // dice.many * dice.many} : {many})"
    text = many if dice.sides == 1 else f"Dice({many.strip('()') if many.startswith('(') else many}, {dice.sides}, nMeta)"
    if dice.plus_each:
        many = f"nLevel * {dice.plus}" if dice.plus > 1 else "nLevel"
        text += f" + (nLevel > {dice.plus_most // dice.plus} ? {dice.plus_most} : {many})" if dice.plus_most else f" + {many}"
    elif dice.plus:
        text += f" + {dice.plus}"
    return text


def effect_code(spell, one):
    key, number, word = one
    own = DAMAGE.get(DEALS.get(spell.power, spell.power), DAMAGE["magic"])[0]
    told = next((kind for pattern, kind in KINDS_OF_DAMAGE if re.fullmatch(pattern, word or "")), "magic")
    x = word.upper().replace(" ", "_") if key != "immune" else {"mind": "MIND_SPELLS", "critical": "CRITICAL_HIT", "sneak": "SNEAK_ATTACK"}.get(word.split()[0], word.upper())
    x = DAMAGE[told][0] if key in ("resist", "vulnerable") else x
    light = {"blue": 154, "yellow": 158, "purple": 162, "red": 166, "orange": 170, "green": 178}
    near = min(light, key=lambda c: spellfx.math.dist(spellfx._lab(spellfx.light(c)), spellfx._lab(tuple(spell.color)))) if spell.color and max(spell.color) - min(spell.color) > 60 else ""
    poison = ("POISON_TINY_SPIDER_VENOM", "POISON_SMALL_SPIDER_VENOM", "POISON_MEDIUM_SPIDER_VENOM", "POISON_LARGE_SCORPION_VENOM", "POISON_LARGE_SPIDER_VENOM", "POISON_WYVERN_POISON", "POISON_HUGE_SPIDER_VENOM", "POISON_PURPLE_WORM_POISON",
              "POISON_BEBILITH_VENOM", "POISON_PIT_FIEND_ICHOR")[max(0, spell.level)]
    n = min(number, {"harder": 20, "ability": 12, "speed": 99, "slowfeet": 99, "concealment": 100, "vulnerable": 100, "armor": 20, "attack": 20, "saves": 20}.get(key, 999))
    return DOES[key].code.format(n=n, x=x, own=own, bonus=f"DAMAGE_BONUS_{max(1, n)}", light=light.get(near, 176), poison=poison)


def strike(spell, fx, name="Strike", stays=False):
    """The function for what happens to one target"""
    against = next((DOES[key].against for key, *_ in spell.does if DOES[key].against), "") if not spell.damage else DAMAGE[spell.damage[0][1]][1]
    save = f"MySavingThrow(SAVING_THROW_{ {'Reflex': 'REFLEX', 'Will': 'WILL', 'Fortitude': 'FORT'}.get(spell.save, '') }, oTarget, nDC, SAVING_THROW_TYPE_{against or 'NONE'}, oCaster, fDelay)".replace("_ ", "_")
    saves, hits, lines = spell.save not in ("", "none"), "nHit", []
    add = lambda text, deep=1: lines.append("    " * deep + text if text else "")
    add(f"SignalEvent(oTarget, EventSpellCastAt(oCaster, THIS_SPELL, {'TRUE' if spell.harms else 'FALSE'}));")
    if spell.resist and spell.harms:
        add("if (MyResistSpell(oCaster, oTarget, fDelay) > 0)")
        add("return;", 2)
    if saves and not spell.half:
        add(f"if ({save} != 0)")
        add("return;", 2)
    if spell.damage:
        for n, (dice, kind) in enumerate(spell.damage):
            add(f"int nDamage{n or ''} = {rolled(dice)};")
        if spell.half and spell.save == "Reflex":
            if spell.does or len(spell.damage) > 1:
                add("int nFull = nDamage;")
            for n, _ in enumerate(spell.damage):
                add(f"nDamage{n or ''} = GetReflexAdjustedDamage(nDamage{n or ''}, oTarget, nDC, SAVING_THROW_TYPE_{against or 'NONE'}, oCaster);" if not n else f"nDamage{n} = nFull > 0 ? nDamage{n} * nDamage / nFull : 0;")
            if spell.does:
                add("int bSaved = nDamage < nFull;")
        elif spell.half:
            add(f"int bSaved = {save};")
            add("if (bSaved == 2)  // immune to it")
            add("return;", 2)
            add("if (bSaved)")
            add("{")
            for n, _ in enumerate(spell.damage):
                add(f"nDamage{n or ''} = nDamage{n or ''} / 2;", 2)
            add("}")
        for n, (dice, kind) in enumerate(spell.damage):
            add(f"if (nDamage{n or ''} > 0)")
            add("{")
            add(f"DelayCommand(fDelay, ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectDamage(nDamage{n or ''}, DAMAGE_TYPE_{DAMAGE[kind][0]}), oTarget));", 2)
            if not n:
                add(f"DelayCommand(fDelay, ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectVisualEffect({fx['hit']}), oTarget));", 2)
                if spell.drains:
                    add("ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectHeal(nDamage / 2), oCaster);", 2)
                    add("ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectVisualEffect(VFX_IMP_HEALING_S), oCaster);", 2)
            add("}")
        if spell.half and spell.does:
            add("if (bSaved)")
            add("return;", 2)
    if spell.heal:
        add(f"int nHeal = {rolled(spell.heal)};")
        add("if (GetRacialType(oTarget) == RACIAL_TYPE_UNDEAD)  // what heals the living harms them")
        add("{")
        add("if (!GetIsReactionTypeFriendly(oTarget, oCaster) && MyResistSpell(oCaster, oTarget, fDelay) <= 0)", 2)
        add("{", 2)
        add("if (MySavingThrow(SAVING_THROW_WILL, oTarget, nDC, SAVING_THROW_TYPE_POSITIVE, oCaster, fDelay))", 3)
        add("nHeal = nHeal / 2;", 4)
        add("DelayCommand(fDelay, ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectDamage(nHeal, DAMAGE_TYPE_POSITIVE), oTarget));", 3)
        add("DelayCommand(fDelay, ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectVisualEffect(VFX_IMP_SUNSTRIKE), oTarget));", 3)
        add("}", 2)
        add("return;", 2)
        add("}")
        add("DelayCommand(fDelay, ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectHeal(nHeal), oTarget));")
        add(f"DelayCommand(fDelay, ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectVisualEffect({fx['hit']}), oTarget));")
    for key, word in spell.cures:
        if CURES[key][1] == "raise":
            add("if (GetIsDead(oTarget))")
            add("ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectResurrection(), oTarget);", 2)
        elif key == "dispel":
            add("spellsDispelMagic(oTarget, nLevel > 10 ? 10 : nLevel, EffectVisualEffect(VFX_IMP_DISPEL), EffectVisualEffect(VFX_FNF_DISPEL));")
        else:
            for bad in re.split(r"\s*(?:,|\band\b|\bor\b|&)\s*", word):
                if bad:
                    kind = GONE.get(bad) or GONE.get(bad.removesuffix("s")) or "CURSE"
                    add(f"RemoveSpecificEffect(EFFECT_TYPE_{kind}, oTarget);")
        if key != "dispel" and not spell.heal:
            add(f"ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectVisualEffect({fx['hit']}), oTarget);")
    longer, once = [d for d in spell.does if DOES[d[0]].seconds], [d for d in spell.does if not DOES[d[0]].seconds]
    for one in once:
        kind = "DURATION_TYPE_INSTANT" if one[0] == "kill" else "DURATION_TYPE_PERMANENT"
        made = effect_code(spell, one)
        add(f"DelayCommand(fDelay, ApplyEffectToObject({kind}, {f'SupernaturalEffect({made})' if one[0] == 'curse' else made}, oTarget));")
    if longer:
        add(f"effect eLasting = {effect_code(spell, longer[0])};")
        for one in longer[1:]:
            add(f"eLasting = EffectLinkEffects(eLasting, {effect_code(spell, one)});")
        for row in fx["stays"]:
            add(f"eLasting = EffectLinkEffects(eLasting, EffectVisualEffect({row}));")
        good = bool(spell.seconds[0])
        if stays:
            add("float fSeconds = RoundsToSeconds(1) + 1.0;  // as long as it stands there")
        elif good:
            add(f"float fSeconds = {lasts(spell.seconds)};")
            add("if (nMeta == METAMAGIC_EXTEND)")
            add("fSeconds = fSeconds * 2.0;", 2)
        add("RemoveSpellEffects(THIS_SPELL, oCaster, oTarget);  // it doesn't add up")
        if spell.harms and not stays and good and any(DOES[k].against in ("MIND_SPELLS", "FEAR") for k, *_ in longer):
            add("fSeconds = RoundsToSeconds(GetScaledDuration(FloatToInt(fSeconds / 6.0), oTarget));  // shorter for players on easy settings")
        add(f"DelayCommand(fDelay, ApplyEffectToObject(DURATION_TYPE_{'TEMPORARY' if good or stays else 'PERMANENT'}, eLasting, oTarget{', fSeconds' if good or stays else ''}));")
    if spell.does and not spell.damage and not spell.heal and fx["hit"]:
        add(f"DelayCommand(fDelay, ApplyEffectToObject(DURATION_TYPE_INSTANT, EffectVisualEffect({fx['hit']}), oTarget));")
    return f"\n// What happens to one target\nvoid {name}(object oCaster, object oTarget, int nLevel, int nMeta, int nDC, float fDelay)\n{{\n" + "\n".join(lines) + "\n}\n"


def is_meant(spell):
    if spell.harms:
        return f"spellsIsTarget(oTarget, SPELL_TARGET_{'SELECTIVEHOSTILE' if spell.who == 'enemies' else 'STANDARDHOSTILE'}, oCaster)" + (" && oTarget != oCaster" if spell.way in ("cone", "line", "wave") else "")
    return "(oTarget == oCaster || spellsIsTarget(oTarget, SPELL_TARGET_ALLALLIES, oCaster))"


def needs_dice(*texts):
    return DICE if any("Dice(" in text for text in texts) else ""


def scripts(spell, row, fx, feat=None):
    """{name of a script: its text}. fx: rows of the tables: hit, stays, burst, beam, field. feat: (its level as script, the ability it goes by), if it isn't cast but used"""
    level = feat[0] if feat else "GetCasterLevel(oCaster)"
    hard = f"10 + nLevel / 2 + GetAbilityModifier(ABILITY_{feat[1]}, oCaster)" if feat else "GetSpellSaveDC()"
    meta = "METAMAGIC_NONE" if feat else "GetMetaMagicFeat()"
    head = lambda more="": HEAD.format(title=spell.title + more, mark=MARK, sentence=" ".join(spell.sentence.split()), about="\n".join(f"// {line}".rstrip() for line in wrapped(story(spell))), row=row)
    out, lines = {}, []
    add = lambda text="", deep=1: lines.append("    " * deep + text if text else "")
    if not feat:
        add("if (!X2PreSpellCastCode())  // the module may forbid it, or do something of its own")
        add("return;", 2)
        add()
    add("object oCaster = OBJECT_SELF;")
    add(f"int nLevel = {level};")
    add(f"int nMeta = {meta};")
    add(f"int nDC = {hard};")
    types = "OBJECT_TYPE_CREATURE" + (" | OBJECT_TYPE_DOOR | OBJECT_TYPE_PLACEABLE" if spell.damage else "")
    around = spell.way == "wave"
    if spell.way == "field":
        pass
    elif spell.radius or spell.way in ("cone", "line"):
        add(f"location lTarget = {'GetLocation(oCaster)' if around else 'GetSpellTargetLocation()'};")
        if fx.get("burst"):
            add(f"ApplyEffectAtLocation(DURATION_TYPE_INSTANT, EffectVisualEffect({fx['burst']}), lTarget);")
        shape = {"cone": "SHAPE_SPELLCONE, 11.0", "line": "SHAPE_SPELLCYLINDER, 30.0"}.get(spell.way, f"SHAPE_SPHERE, {spell.radius:.2f}")
        origin = ", GetPosition(oCaster)" if spell.way in ("cone", "line") else ""
        loop = f"ObjectInShape({shape}, lTarget, TRUE, {types}{origin});"
        add()
        add(f"object oTarget = GetFirst{loop}")
        add("while (GetIsObjectValid(oTarget))")
        add("{")
        add(f"if ({is_meant(spell)})", 2)
        add("{", 2)
        add(f"float fDelay = GetDistanceBetweenLocations({'GetLocation(oCaster)' if origin else 'lTarget'}, GetLocation(oTarget)) / 20.0;  // it spreads", 3)
        if spell.way == "line" and fx.get("beam"):
            add(f"ApplyEffectToObject(DURATION_TYPE_TEMPORARY, EffectBeam({fx['beam']}, oCaster, BODY_NODE_HAND), oTarget, 1.0);", 3)
        add("Strike(oCaster, oTarget, nLevel, nMeta, nDC, fDelay);", 3)
        add("}", 2)
        add(f"oTarget = GetNext{loop}", 2)
        add("}")
    elif spell.damage or spell.heal or spell.does or spell.cures:
        add(f"object oTarget = {'oCaster' if spell.way == 'self' else 'GetSpellTargetObject()'};")
        if fx.get("beam"):
            add(f"ApplyEffectToObject(DURATION_TYPE_TEMPORARY, EffectBeam({fx['beam']}, oCaster, BODY_NODE_HAND), oTarget, 1.7);")
        if spell.harms:
            add("if (!GetIsReactionTypeFriendly(oTarget, oCaster))")
            add(f"Strike(oCaster, oTarget, nLevel, nMeta, nDC, {'0.3' if fx.get('beam') else '0.0'});", 2)
        else:
            add("Strike(oCaster, oTarget, nLevel, nMeta, nDC, 0.0);")
        if fx.get("burst"):
            add(f"ApplyEffectAtLocation(DURATION_TYPE_INSTANT, EffectVisualEffect({fx['burst']}), GetLocation(oTarget));")
    if spell.summons:
        code, name = spell.summons.split("=")
        add(f'effect eSummon = EffectSummonCreature("{code}", {fx["burst"]}, 1.0);  // {name}')
        add(f"float fSeconds = {lasts(spell.seconds)};")
        add("if (nMeta == METAMAGIC_EXTEND)")
        add("fSeconds = fSeconds * 2.0;", 2)
        add("ApplyEffectAtLocation(DURATION_TYPE_TEMPORARY, eSummon, GetSpellTargetLocation(), fSeconds);")
    if spell.teleports:
        add("location lThere = GetSpellTargetLocation();")
        add(f"ApplyEffectAtLocation(DURATION_TYPE_INSTANT, EffectVisualEffect({fx['hit']}), GetLocation(oCaster));")
        add("DelayCommand(0.5, AssignCommand(oCaster, ClearAllActions()));")
        add("DelayCommand(0.6, AssignCommand(oCaster, JumpToLocation(lThere)));")
        add(f"DelayCommand(0.8, ApplyEffectAtLocation(DURATION_TYPE_INSTANT, EffectVisualEffect({fx['hit']}), lThere));")
    does = strike(spell, fx) if spell.damage or spell.heal or spell.does or spell.cures else ""
    own = spell.way == "field"
    if own or spell.leaves:
        length = spell.seconds if own else spell.leaves_for
        add()
        add(f'effect eField = EffectAreaOfEffect({fx["field"]}, "{spell.code}_a", "{spell.code}_b");  // the scripts for who comes in, and for each round')
        add(f"float fField = {lasts(length)};")
        add("if (nMeta == METAMAGIC_EXTEND)")
        add("fField = fField * 2.0;", 2)
        add(f"ApplyEffectAtLocation(DURATION_TYPE_TEMPORARY, eField, {'GetSpellTargetLocation()' if own or not (spell.radius or spell.way in ('cone', 'line')) else 'lTarget'}, fField);")
        if own:
            body, does = strike(spell, fx, stays=True), ""
            call = "Strike(oCaster, oTarget, nLevel, nMeta, nDC, 0.0);"
        else:
            made, _ = STAYS[left_kind(spell.leaves)]
            hurts, lines_ = "EffectDamage" in made, ["    SignalEvent(oTarget, EventSpellCastAt(oCaster, THIS_SPELL, TRUE));"]
            if spell.resist:
                lines_ += ["    if (MyResistSpell(oCaster, oTarget) > 0)", "        return;"]
            lines_ += [f"    ApplyEffectToObject(DURATION_TYPE_{'INSTANT' if hurts else 'TEMPORARY'}, {made}, oTarget{'' if hurts else ', RoundsToSeconds(1) + 1.0'});"]
            body = "\n// What happens to one who stands in it\nvoid Touch(object oCaster, object oTarget, int nMeta)\n{\n" + "\n".join(lines_) + "\n}\n"
            call = "Touch(oCaster, oTarget, nMeta);"
        meant = is_meant(spell) if spell.harms or not own else "spellsIsTarget(oTarget, SPELL_TARGET_ALLALLIES, oCaster)"
        begin = ["    object oCaster = GetAreaOfEffectCreator();", "    if (!GetIsObjectValid(oCaster))", "        return;", *([f"    int nLevel = {level};", f"    int nDC = {hard};"] if own else []), f"    int nMeta = {meta};"]
        out[f"{spell.code}_a"] = head(": who comes in") + needs_dice(body) + body + "\nvoid main()\n{\n" + "\n".join([*begin, "    object oTarget = GetEnteringObject();", f"    if ({meant})", f"        {call}"]) + "\n}\n"
        out[f"{spell.code}_b"] = head(": each round") + needs_dice(body) + body + "\nvoid main()\n{\n" + "\n".join([
            "    if (!GetIsObjectValid(GetAreaOfEffectCreator()))  // whoever cast it is gone", "    {", "        DestroyObject(OBJECT_SELF);", "        return;", "    }", begin[0], *begin[3:], "    object oTarget = GetFirstInPersistentObject();",
            "    while (GetIsObjectValid(oTarget))", "    {", f"        if ({meant})", f"            {call}", "        oTarget = GetNextInPersistentObject();", "    }"]) + "\n}\n"
    return {spell.code: head() + needs_dice(does) + does + "\nvoid main()\n{\n" + "\n".join(lines) + "\n}\n", **out}


def wrapped(text, wide=130):
    import textwrap
    return textwrap.wrap(text, wide) or [""]


def sentence_in(script):
    """The sentence a spell was made from, out of its script"""
    hit = re.search(rf"(?m)^// {re.escape(MARK)}(.*)$", script or "")
    return hit[1].strip() if hit else ""


# ---- all of it ---------------------------------------------------------------------------------------------------------------
class Made(NamedTuple):
    title: str
    row: int
    files: dict  # for the hak
    scripts: dict  # {name: text} for the module
    looks: list  # [(moment, model)]
    facts: list  # [[what, how]] for the page
    story: str
    told: str
    spell: Spell
    kind: str = "spell"


def look_of(spell, fx):
    """The rows of the effects a script names, and the columns for casting and flight"""
    power, color = spellfx.POWERS[spell.power], spell.color
    area = bool(spell.radius)
    way = {"line": "beam", "aim": "touch", "burst": "rain"}.get(spell.way, spell.way)
    way = "touch" if way == "touch" else way
    columns = spellfx.casting(fx, spell.power, color, spell.level, spell.school, way)
    own_light = color or (spellfx.light("#" + power.color))
    does = [DOES[key] for key, *_ in spell.does]
    out = {"stays": [], "hit": 0}
    if spell.damage or spell.heal or not does or not any(d.hit for d in does):
        hit = {"heal": 69 if spell.heal and spell.heal.usual(spell.level) < 9 else 68}.get("heal") if spell.heal else CURES[spell.cures[0][0]][3] if spell.cures else power.hits[spell.level > 4]
    else:
        hit = next(d.hit for d in does if d.hit)
    if spell.smoke and not area and spell.harms:
        out["hit"] = fx.effect(263, own_light, True, sound=spell.voice if not area else None)
    else:
        out["hit"] = fx.effect(hit, color, sound=spell.voice if spell.voice and not area and not spell.summons else None)
    for do in does:
        if do.stays and do.seconds:
            out["stays"].append(fx.effect(do.stays, color if do.stays not in (6,) else None, moment="ends" if do.stays in (206, 207) else "stays"))
    if does and color and any(d.seconds for d in does) and not any(d.stays == 6 for d in does):
        out["stays"].append(spellfx.aura(color))
    out["stays"] = list(dict.fromkeys(out["stays"]))
    if spell.summons:
        out["burst"] = fx.effect(33 if spell.level < 4 else 34 if spell.level < 7 else 35, color, sound=spell.voice or None)
    elif area and spell.way != "field":
        if spell.smoke:
            row, tone = 263, own_light
        elif spell.way == "rain":
            row, tone = {"fire": 23, "cold": 231}.get(spell.power, 231), color if spell.power in ("fire", "cold") else own_light
        elif spell.way == "wave":
            row, tone = (86, 87, 88, 89, 266)[["cold", "fire", "divine", "negative", "nature"].index(spell.power)] if spell.power in ("cold", "fire", "divine", "negative", "nature") else 88, color
            tone = tone or (own_light if row == 88 and spell.power != "divine" else None)
        elif not spell.harms:
            row, tone = 189, color or (None if spell.power == "divine" else own_light)
        else:
            row = power.burst or spellfx.FALLBACK["burst"]
            tone = color or (None if power.burst else own_light)
        out["burst"] = fx.effect(row, tone, spell.smoke, sound=spell.voice or None)
    if spell.way in ("beam", "line"):
        out["beam"] = fx.beam(power.beam, color or (own_light if spell.power in ("sonic", "nature") else None))
    if spell.way == "field" or spell.leaves:
        kind = spellfx.POWERS[spell.leaves or spell.power]
        natural = kind.field is not None and (not color or spell.leaves and spell.leaves != spell.power)
        out["field"] = fx.field(kind.field if natural else spellfx.FALLBACK["field"], None if natural else color if color and not (spell.leaves and spell.leaves != spell.power) else spellfx.light("#" + kind.color), spell.radius or 3.33)
    return out, columns


def row_of(spell, number, columns, talk_name, talk_text, old):
    """All cells of its row in spells.2da"""
    harms, area, mind = spell.harms, bool(spell.radius), next((DOES[k].immunity for k, *_ in spell.does if DOES[k].immunity), None)
    first = spell.does[0][0] if spell.does else ""
    guards = first in ("armor", "resist", "toughness", "spellres", "immune", "damageshield", "saves")
    if spell.summons:
        target, category = "0x2C", 15
    elif spell.way == "self":
        target, category = ("0x2D", 10) if spell.teleports else ("0x09", 12 if guards else 10)
    elif spell.way == "field":
        target, category = "0x2E", 16 if harms else 8
    elif spell.way == "wave":
        target, category = "0x09", (11 if spell.who == "all" else 1) if harms else 4 if spell.heal else 14 if guards else 8
    elif area or spell.way in ("cone", "line"):
        target, category = "0x3E" if spell.damage else "0x2E", (1 if spell.who == "enemies" else 11) if harms else 4 if spell.heal else 14 if guards else 8
    elif harms:
        target, category = "0x3A" if spell.damage else "0x2A", 23 if any(k == "dispel" for k, _ in spell.cures) else 3 if spell.way == "touch" else 2
    else:
        target, category = "0x2B", 5 if spell.heal else 7 if spell.cures else 13 if guards else 9
    shape = {"cone": ("cone", "11", None, "19"), "line": ("rectangle", "30", "3", "19")}.get(spell.way) or (("sphere", f"{spell.radius:g}", None, "17" if spell.way == "wave" and harms else "20" if spell.way == "wave" else "4" if not harms else "1" if spell.who == "enemies" else "3")
                                                                                                         if area else (None,) * 4)
    dice, long = bool(spell.damage or spell.heal), bool(spell.lasting and spell.seconds and spell.seconds[0]) or spell.way == "field" or bool(spell.summons or spell.leaves)
    levels = {column: str(level) for column, level in spell.levels.items()}
    kind = next((DAMAGE[k][2] for _, k in spell.damage if DAMAGE[k][2]), None) or mind or ("Positive" if spell.heal else None)
    return {**{c: None for c in old}, "Label": re.sub(r"\W+", "_", spell.title).strip("_"), "Name": str(talk_name), "IconResRef": f"is_{spell.code[3:]}", "School": spell.school, "Range": spell.range, "VS": "vs",
            "MetaMagic": f"0x{0x38 | (0x05 if dice else 0) | (0x02 if long else 0):02x}", "TargetType": target, "ImpactScript": spell.code, "Innate": str(spell.level), **levels, **columns, "ImmunityType": kind,
            "ItemImmunity": "1" if harms and spell.resist else "0", "Category": str(category), "UserType": "1", "SpellDesc": str(talk_text), "UseConcentration": "1", "SpontaneouslyCast": "0", "HostileSetting": "1" if harms else "0",
            "TargetShape": shape[0], "TargetSizeX": shape[1], "TargetSizeY": shape[2], "TargetFlags": shape[3]}


def sign_of(spell):
    if spell.summons:
        return "paw"
    if spell.damage or spell.copy_of >= 0:
        if spell.way == "ball" and spell.power != "cold":
            return "ball"
        return {"fire": "flame", "cold": "flake", "electricity": "bolt", "acid": "drop", "sonic": "rings", "divine": "sun", "negative": "skull", "mind": "spiral", "nature": "leaf", "positive": "sun", "magic": "sun"}[spell.power]
    if spell.smoke and spell.way == "field":
        return "cloud"
    return "cross" if spell.heal or spell.cures else DOES[spell.does[0][0]].sign if spell.does else "up"


def made(sentence, title, tables, talk, find, haks=(), creatures=(), sounds=None, own=None):
    """A spell from a sentence -> Made. tables: name -> hakbox.Table, the same one each time; they are changed. talk: owntext.Talk. find: file -> bytes or None. own: the files of the module,
    for a spell that is there already"""
    before, own, haks = None, own or {}, tuple(haks)
    title = title or name_in(str(sentence))[0]
    given, sentence, names = bool(title), name_in(str(sentence))[1] if title and title == name_in(str(sentence))[0] else sentence, names_of_spells(haks)
    code_at = lambda n: str(tables("spells").rows[n][tables("spells").column("ImpactScript")] or "").lower()
    # made here for another module: the hak has it, but its script stayed there. Then it is made anew in its row
    lost = lambda n: code_at(n) == code_of(palette.text_of(int(tables("spells").rows[n][tables("spells").column("Name")] or 0)) or "-") and not any(f"{code_at(n)}.{e}" in own or find(f"{code_at(n)}.{e}") for e in ("nss", "ncs"))
    ours = lambda n: MARK in own.get(f"{code_at(n)}.nss", b"").decode("cp1252", "replace") or lost(n)
    if given and (n := names.get(title.lower())) is not None and not ours(n):
        raise ValueError(f"The game has a spell called {title} already (row {n}). Give yours another name, or say \"like {title}, but ...\". Nothing was made.")
    if title and (script := own.get(f"{code_of(title)}.nss")) and (old := sentence_in(script.decode("cp1252", "replace"))):
        for part in old.split("; "):
            before = understood(part, title, haks, creatures, sounds, before)
    spell = understood(sentence, title, haks, creatures, sounds, before)
    table = tables("spells")
    if not given:  # it got its name here: not one that there is
        there = lambda name: name.lower() in names and not lost(names[name.lower()]) and not (ours(names[name.lower()]) and sentence_in(own[f"{code_of(name)}.nss"].decode("cp1252", "replace") if f"{code_of(name)}.nss" in own else "") == " ".join(spell.sentence.split()))
        spell.title = next(name for name in (spell.title, f"Wild {spell.title}", *(f"{spell.title} {n}" for n in range(2, 99))) if not there(name))
        spell.code = code_of(spell.title)
    label = re.sub(r"\W+", "_", spell.title).strip("_")
    at = {name: table.column(name) for name in ("Label", "ImpactScript", "Name", "SpellDesc")}
    row = next((n for n, cells in enumerate(table.rows) if str(cells[at["ImpactScript"]] or "").lower() == spell.code and str(cells[at["Label"]] or "").lower() == label.lower()), None)
    if row is None and any(str(cells[at["ImpactScript"]] or "").lower() == spell.code for cells in table.rows) or f"{spell.code}.nss" in own and row is None and not sentence_in(own[f"{spell.code}.nss"].decode("cp1252", "replace")):
        spell.code = next(code for n in range(2, 99) if f"{(code := f'{spell.code[:12]}{n}')}.nss" not in own and not any(str(cells[at["ImpactScript"]] or "").lower() == code for cells in table.rows))
    fresh = row is None
    if fresh:
        row = hakbox.new_row(table)
    fx = spellfx.Effects(tables, find)
    if spell.copy_of >= 0:
        cells, script, text = changed_copy(spell, tables, fx, row)
    else:
        rows, columns = look_of(spell, fx)
        script, text = scripts(spell, row, rows), described(spell)
        cells = None
    old = dict(zip(table.columns, table.rows[row]))
    number = lambda key: int(old[key]) if not fresh and str(old.get(key) or "").isdigit() else None
    name_no, text_no = talk.add(spell.title, number("Name")), talk.add(text, number("SpellDesc"))
    if cells is None:
        cells = row_of(spell, row, columns, name_no, text_no, table.columns)
    else:
        cells |= {"Name": str(name_no), "SpellDesc": str(text_no)}
    for column in cells:
        if column not in table.columns:
            raise ValueError(f"spells.2da has no column {column} for this class. Nothing was made.")
    table.rows[row] = [cells.get(c) for c in table.columns]
    fx.changed.add("spells.2da")
    scroll = on_items(spell, row, tables, talk, text, fx, fresh)
    color = spell.color or spellfx.light("#" + spellfx.POWERS[spell.power].color)
    icon = spellfx.icon(sign_of(spell), color)
    files = fx.written() | {f"is_{spell.code[3:]}.tga": modelbox.tga(icon), f"iss_{spell.code[3:]}.tga": modelbox.tga(spellfx.icon(sign_of(spell), color, True)), **scroll}
    head, _, tale = text.partition("\n\n")
    facts = [[what, how.strip()] for what, how in (line.split(":", 1) for line in head.splitlines() if ":" in line) if how.strip()]
    return Made(spell.title, row, files, script, [one for one in dict.fromkeys(fx.shown) if one[1] and one[0] != "ends"], facts, tale or text, told_of(spell, row, text, fresh), spell)


def changed_copy(spell, tables, fx, row):
    """A spell of the game in other colors: it does the same, with its own script, in which only the numbers of the effects are others"""
    table = tables("spells")
    cells = dict(zip(table.columns, table.rows[spell.copy_of]))
    for c in ("ConjHeadVisual", "ConjHandVisual", "ConjGrndVisual", "CastHeadVisual", "CastHandVisual", "CastGrndVisual", "ProjModel"):
        if cells.get(c):
            cells[c] = fx.model(cells[c], spell.color)
            fx.shown.append(("flies" if c == "ProjModel" else "cast", cells[c]))
    name = str(cells["ImpactScript"] or "").lower()
    if not (data := fx.find(f"{name}.nss")):
        raise ValueError(f"The script of that spell, {name}, can't be read, so it can't be changed. Say what the new spell does instead. Nothing was made.")
    script, rows = data.decode("cp1252", "replace").replace("\r\n", "\n"), tables("visualeffects")
    known = {str(r[0] or "").upper(): n for n, r in enumerate(rows.rows) if r[0]}
    if spell.color or spell.voice:
        for effect in dict.fromkeys(re.findall(r"EffectVisualEffect\(\s*(VFX_\w+)", script)):
            if (n := known.get(effect.upper())) is not None and (new := fx.effect(n, spell.color, sound=spell.voice if "FNF" in effect or "IMP" in effect else None)) != n:
                script = re.sub(rf"\b{effect}\b", f"{new}/*{effect}*/", script)
        for beam in dict.fromkeys(re.findall(r"EffectBeam\(\s*(VFX_BEAM_\w+)", script)):
            if (n := known.get(beam)) is not None and spell.color:
                script = re.sub(rf"\b{beam}\b", f"{fx.beam(n, spell.color)}/*{beam}*/", script)
    script = re.sub(r"\bGetSpellId\(\)", f"{spell.copy_of}", script)
    about = palette.text_of(int(cells["SpellDesc"] or 0))
    for column in ("Bard", "Cleric", "Druid", "Paladin", "Ranger", "Wiz_Sorc"):
        cells[column] = str(spell.levels[column]) if column in spell.levels else None
    cells |= {column: str(level) for column, level in spell.levels.items()}
    cells |= {"Label": re.sub(r"\W+", "_", spell.title).strip("_"), "IconResRef": f"is_{spell.code[3:]}", "ImpactScript": spell.code, "Innate": str(spell.level), "FeatID": None, "Master": None, **{f"SubRadSpell{n}": None for n in range(1, 6)}}
    text = re.sub(r"(?m)^Caster Level\(s\):.*$", f"Caster Level(s): {in_words(spell.levels)}", re.sub(r"(?m)^Innate Level:.*$", f"Innate Level: {spell.level}", about))
    head = f"// {spell.title}: as {name}, in other colors\n// {MARK}{' '.join(spell.sentence.split())}\n\n"
    return cells, {spell.code: head + script}, text


def on_items(spell, row, tables, talk, text, fx, fresh):
    """Its row for scrolls, wands and potions, the scroll, and which scroll a wizard writes -> {file: bytes}"""
    table, label = tables("iprp_spells"), re.sub(r"\W+", "_", spell.title).strip("_")
    at = table.column("SpellIndex")
    there = next((n for n, cells in enumerate(table.rows) if cells[at] == str(row)), None)
    n = there if there is not None else hakbox.new_row(table)
    caster, mild = max(1, 2 * spell.level - 1), not spell.harms and not spell.summons and not spell.teleports and not (spell.radius and spell.way != "wave") and spell.copy_of < 0
    old = dict(zip(table.columns, table.rows[n]))
    cells = {"Label": label, "Name": str(talk.add(f"{spell.title} ({caster})", int(old["Name"]) if there is not None and str(old["Name"]).isdigit() else None)), "CasterLvl": str(caster), "InnateLvl": str(spell.level or 0.5),
             "Cost": str(round(caster * (spell.level or 0.13) * 750)), "SpellIndex": str(row), "PotionUse": str(int(mild and spell.level < 4)), "WandUse": str(int(spell.level < 5)), "GeneralUse": "1", "Icon": f"iss_{spell.code[3:]}"}
    table.rows[n] = [cells.get(c) for c in table.columns]
    fx.changed.add("iprp_spells.2da")
    code, crafts = f"sc_{spell.code[3:]}", tables("des_crft_scroll")
    while len(crafts.rows) <= row:
        crafts.rows.append([None] * len(crafts.columns))
    crafts.rows[row] = [label.upper() if c == "Label" else code.upper() if c in spell.levels else None for c in crafts.columns]
    fx.changed.add("des_crft_scroll.2da")
    like = fx.find("nw_it_sparscr309.uti")
    if not like:
        return {}
    fields, kind = gff.read(io.BytesIO(like))
    classes, sure = {"Bard": (1,), "Cleric": (2,), "Druid": (3,), "Paladin": (6,), "Ranger": (7,), "Wiz_Sorc": (9, 10)}, []
    for column in spell.levels:
        sure += classes.get(column, ())
    props = [gff.Struct(0, PropertyName=gff.Word(15), Subtype=gff.Word(n), CostTable=gff.Byte(3), CostValue=gff.Word(1), Param1=gff.Byte(255), Param1Value=gff.Byte(0), ChanceAppear=gff.Byte(100))]
    props += [gff.Struct(0, PropertyName=gff.Word(63), Subtype=gff.Word(c), CostTable=gff.Byte(0), CostValue=gff.Word(0), Param1=gff.Byte(255), Param1Value=gff.Byte(255), ChanceAppear=gff.Byte(100)) for c in sure]
    say = lambda words: gff.CExoLocString(0xFFFFFFFF, {modelbox.GenderedLanguage(modelbox.Language.ENGLISH, modelbox.Gender.MALE): words})
    fields |= {"TemplateResRef": gff.ResRef(code), "Tag": gff.CExoString(code.upper()), "LocalizedName": say(f"Scroll of {spell.title}"), "DescIdentified": say(text), "PropertiesList": gff.List(props), "Comment": gff.CExoString(MARK + spell.title),
               "Cost": gff.Dword(max(25, caster * max(1, spell.level) * 25)), "AddCost": gff.Dword(0)}
    return {f"{code}.uti": packed(fields, kind)}


def told_of(spell, row, text, fresh):
    """What was made, for the answer"""
    head = f"{'Made' if fresh else 'Changed'} the spell {spell.title}: row {row} of spells.2da, script {spell.code}, scroll sc_{spell.code[3:]}."
    return "\n".join([head, text, *(f"- {note}" for note in spell.notes), *([f"- Not used: {', '.join(spell.unused)}. Say them another way if they matter"] if spell.unused else [])])


# ---- who can cast it ---------------------------------------------------------------------------------------------------------------
def known_in(sentence, haks=()):
    """Spells that somebody shall know: "a frost mage who knows Ice Burst and Haste" -> (the sentence without that, [(row, name)])"""
    if not (hit := re.search(r"[,;]?\s*(?:\b(?:who|and|that|which)\s+)?\b(?:knows?|knowing|can cast|casts|casting|with the spells?|has the spells?|memoriz\w+)\s+(?:the spells?\s+|how to cast\s+)?(.+)", sentence, re.I)):
        return sentence, []
    names, rest, found = names_of_spells(haks), hit[1], []
    listed = sorted(names, key=len, reverse=True)
    while True:
        plain = re.sub(r"^(?:\s*,\s*|\s+)?(?:and\s+)?", "", rest)
        name = next((n for n in listed if plain.lower().startswith(n) and not re.match(r"[\w']", plain[len(n):] or " ")), None)
        if not name:
            break
        found.append((names[name], palette.text_of(int(Rules(haks).rows("spells")[names[name]]["Name"]))))
        rest = plain[len(name):]
    return (sentence[:hit.start()] + rest, found) if found else (sentence, [])


def known_by(lines, haks=()):
    """The same for each line about people -> (the lines without that, [their spells])"""
    pairs = [known_in(line, haks) for line in lines]
    return [line for line, _ in pairs], [some for _, some in pairs]


def packed(fields, kind):
    out = io.BytesIO()
    gff.write(out, fields, kind)
    return out.getvalue()


def taught(fields, spells, haks=(), uses=2):
    """Writes spells into the fields of a creature: among those it has memorized or knows, else as something it can do some times a day -> [what to say]"""
    rules, said, new = Rules(haks), [], {}
    rows = rules.rows("spells")
    for number, name in spells:
        for k, one in enumerate(fields.get("ClassList", [])):
            n, level = int(one["Class"]), int(one["ClassLevel"])
            about = rules.about(n)
            at = rows[number].get(about.get("SpellTableColumn") or "")
            if at is not None and rules.magic(n, level) >= int(at):
                new.setdefault((k, at), []).append((number, name))
                break
        else:
            has = [entry for entry in fields.get("SpecAbilityList", []) if int(entry["Spell"]) != number]
            level = sum(int(c["ClassLevel"]) for c in fields.get("ClassList", [])) or 1
            fields["SpecAbilityList"] = gff.List([*has, *(gff.Struct(4, Spell=gff.Word(number), SpellFlags=gff.Byte(1), SpellCasterLevel=gff.Byte(min(level, 60))) for _ in range(uses))])
            said.append(f"can use {name} {uses} times a day, as a special ability: none of its classes casts it at that level")
    for (k, at), some in new.items():  # all of one level together, or the second would push out the first
        one = fields["ClassList"][k]
        n, level = int(one["Class"]), int(one["ClassLevel"])
        learns = rules.about(n).get("MemorizesSpells") == "1"
        key = f"{'Memorized' if learns else 'Known'}List{at}"
        has = [entry for entry in one.get(key, []) if int(entry["Spell"]) not in {number for number, _ in some}]
        slots = max(len(some), int(rules.rows(rules.about(n)["SpellGainTable"])[level - 1].get(f"SpellLevel{at}") or 1)) if learns else 0
        times = [min(uses, slots // len(some) + (j < slots % len(some))) if learns else 1 for j in range(len(some))]
        has = has[:max(0, slots - sum(times))] if learns else has
        one[key] = gff.List([*has, *(gff.Struct(3, Spell=gff.Word(number), SpellMetaMagic=gff.Byte(0), SpellFlags=gff.Byte(1)) for (number, _), often in zip(some, times) for _ in range(often))])
        said += [f"knows {name} as {rules.name(n)}, level {at}" + (f", {often} times a day" if often > 1 else "") for (_, name), often in zip(some, times)]
    return said


# ---- does everything lead somewhere -----------------------------------------------------------------------------------------------------
def check(number, tables, find, own=None):
    """What in the row of a spell points to nothing -> [words]"""
    own, row = own or {}, dict(zip(tables("spells").columns, tables("spells").rows[number]))
    there = lambda name, *endings: any(f"{str(name).lower()}.{e}" in own or find(f"{str(name).lower()}.{e}") is not None for e in endings)
    out = []
    for column, endings in {"IconResRef": ("tga", "dds"), "ImpactScript": ("ncs", "nss"), **{f"{a}{b}Visual": ("mdl",) for a in ("Conj", "Cast") for b in ("Head", "Hand", "Grnd")}, "ProjModel": ("mdl",),
                            **{c: ("wav", "bmu") for c in ("ConjSoundVFX", "ConjSoundMale", "ConjSoundFemale", "CastSound", "ProjSound")}}.items():
        if row.get(column) and not there(row[column], *endings):
            out.append(f"{column}: there is no {row[column]}")
    if row.get("ImpactScript") and own and f"{row['ImpactScript'].lower()}.nss" in own and f"{row['ImpactScript'].lower()}.ncs" not in own:
        out.append(f"the script {row['ImpactScript']} isn't compiled")
    script = own.get(f"{str(row.get('ImpactScript')).lower()}.nss", b"").decode("cp1252", "replace")
    if (said := re.search(r"THIS_SPELL = (\d+)", script)) and int(said[1]) != number:
        out.append(f"its script takes it for row {said[1]}, but it is {number}")
    for name in ("Name", "SpellDesc"):
        if not palette.text_of(int(row.get(name) or 0)):
            out.append(f"{name}: there is no text {row.get(name)}")
    if not any(row.get(c) for c in ("Bard", "Cleric", "Druid", "Paladin", "Ranger", "Wiz_Sorc")) and not row.get("UserType") == "1" and not any(row.get(c) for c in tables("spells").columns[tables("spells").columns.index("TargetFlags") + 1:]):
        out.append("no class can cast it")
    if not any(r[tables("iprp_spells").column("SpellIndex")] == str(number) for r in tables("iprp_spells").rows):
        out.append("no row of iprp_spells.2da has it, so there are no scrolls of it")
    return out
