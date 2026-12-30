"""The heads and portraits of the game in words, as somebody describes them who has looked at each one, and its voices, which name themselves.
So "a bald dwarf with a red beard" gets a fitting head, picture and voice."""
import functools
import re
import zlib

import hakbox
from palette import text_of

# {body: "number words|number words"}. Half-elves have the heads of humans, and large people those of slim ones
HEADS = {
    "pmh0": "1 short stubble|2 hood|3 hat moustache goatee|4 short sideburns|5 long receding stubble|6 short beard headband|7 short moustache|8 spiky goatee|9 long messy stubble|10 long receding|"
            "11 turban moustache beard|12 bald topknot|13 short shaven|14 turban moustache|15 medium moustache|16 ponytail shaven|17 bald shaven brutish|18 short beard|19 long slicked fangs|20 horns long ears|"
            "21 long straight shaven|22 receding old|23 receding beard|24 short eyepatch scar|25 bald topknot|26 mohawk piercings|27 bald tattoo|28 medium curly|29 dreadlocks beard|30 bald beard|"
            "31 bowl shaven|32 short old|33 orcish topknot|34 orcish long|140 long slicked fangs|141 horns long ears|142 long straight shaven|143 veil|144 helmet|155 ponytail stubble",
    "pfh0": "1 short|2 long straight|3 short headband|4 long earrings|5 short slicked|6 hat|7 short messy|8 ponytail messy|9 bob|10 bun|11 tiara ponytail|12 hood|13 bob|14 horns long ears|16 short old|17 ponytail|"
            "18 bob scar|19 short tattoo|20 medium tattoo|21 ponytail|22 long curly|23 dreadlocks|24 slicked bun|25 ponytail old scar|26 undead long|27 undead topknot|140 bob|141 horns long ears|143 veil|"
            "144 helmet|155 short earrings",
    "pmd0": "1 bald shaven|2 long sideburns|3 short moustache|4 receding long moustache goatee braids|5 receding beard|6 bald sideburns|7 short shaven|8 bald moustache goatee|9 bald moustache|10 short beard|"
            "11 bald beard braids|12 bald eyepatch|13 bald beard",
    "pfd0": "1 bun|2 bun headband|3 bun tiara|4 ponytail|5 ponytail earrings|6 bun earrings|7 spiky messy earrings|8 bun braids|9 ponytail|10 spiky headband|11 dreadlocks beard braids|12 long straight",
    "pme0": "1 short|2 hat|3 hat tiara|4 medium|5 short headband|6 ponytail|7 short spiky|8 mohawk|9 helmet|10 spiky messy horns|11 ponytail sideburns|12 medium bob|13 long straight|14 long slicked|15 hood veil|"
            "16 long moustache goatee|17 mohawk piercings|18 medium slicked",
    "pfe0": "1 short tiara|2 hat tiara|3 hat|4 helmet|5 hat braids|6 medium|7 short feathers|8 medium|9 bob|10 bun|11 ponytail headband|12 long slicked|13 long curly|14 hood veil|15 long braids evil|16 short piercings evil",
    "pmg0": "1 bald moustache|2 hat moustache|3 hat moustache|4 hat moustache|5 hat moustache goatee|6 hat moustache goatee|7 hat feathers goatee|8 hat shaven|9 hat shaven|10 hat sideburns|11 bald moustache goatee beard|"
            "12 bald shaven|13 short shaven",
    "pfg0": "1 hat|2 headband feathers|3 hat feathers|4 hat|5 hood|6 hat feathers|7 ponytail|8 hat feathers|9 medium",
    "pma0": "1 short moustache|2 ponytail sideburns|3 short messy spiky|4 ponytail moustache|5 bald headband|6 short moustache goatee beard|7 bald beard|8 short glasses|9 hood veil|10 medium bowl",
    "pfa0": "1 short|2 hood|3 hood veil|4 hood|5 long ponytail tiara|6 hat|7 short hat|8 bun|9 hood|10 hood veil|11 ponytail",
    "pmo0": "1 long sideburns|2 bald moustache goatee beard|3 receding|4 short|5 short topknot sideburns|6 long sideburns|7 topknot beard|8 receding long sideburns|9 receding long beard|10 short beard|11 bald sideburns|"
            "12 long straight shaven|13 bald shaven",
    "pfo0": "1 bun|2 bald headband|3 ponytail headband|4 topknot headband|5 short headband|6 bun tiara|7 ponytail tiara|8 short tiara|9 short|10 short bun|11 bald tiara|12 long straight"}
YOUNG = {"pma0": (10,), "pfa0": (1, 8)}  # of halflings: a child has their body, and on the others it looks like a grown man or woman
# what somebody only gets if it was asked for
STRIKING = {"hood", "hat", "turban", "headband", "tiara", "helmet", "veil", "glasses", "eyepatch", "feathers", "horns", "ears", "fangs", "scar", "tattoo", "piercings", "old", "undead", "orcish", "mohawk", "brutish", "evil",
            "beggar", "gladiator", "drow", "duergar", "dark", "mask", "child"}
BEARDS = {"beard", "moustache", "goatee", "sideburns", "stubble"}
SHAPES = {"long", "ponytail", "topknot", "bun", "braids", "dreadlocks", "curly"}  # hair that one misses if the head has none of it
STYLES = {"short", "medium", "long", "ponytail", "topknot", "bun", "braids", "dreadlocks", "curly", "spiky", "messy", "bob", "slicked", "receding", "bowl", "straight", "mohawk"}

SHADES = {"blond", "gray", "white", "red", "black", "brown", "purple"}  # of hair

# {race and sex: "name in portraits.2da without them: words|..."}; roles first, then how they look
PORTRAITS = {
    "hu_m": "01 guard knight fighter helmet gray|02 noble bard merchant young brown|03 fighter ranger old gray long|04 ranger archer brown|05 cleric monk commoner old bald|06 rogue noble moustache goatee black|"
            "07 blackguard evil helmet|08 fighter commoner young brown|09 paladin fighter long blond|10 fighter barbarian smith beard brown|11 monk bald topknot|12 guard fighter helmet|13 paladin knight brown|"
            "14 ranger archer black|15 paladin fighter bald topknot dark|16 barbarian bald|17 cleric wizard hood old beard white|18 fighter barbarian long beard black dark|19 sorcerer wizard black|"
            "20 druid ranger beard brown|21 paladin knight blond|22 commoner merchant monk bald|23 wizard cleric old beard gray glasses|25 rogue ranger archer black|26 assassin rogue monk mask black|"
            "27 rogue merchant hood dark|28 commoner innkeeper sailor stubble brown|29 commoner innkeeper old bald|30 noble rogue sorcerer evil goatee gray|31 gladiator fighter dark black|32 assassin barbarian bald tattoo|"
            "33 noble old moustache gray|34 bard noble ears brown|35 fighter knight old gray|36 wizard old beard white hat|37 merchant ranger turban beard dark|38 blackguard horns helmet evil|"
            "39 barbarian druid dreadlocks long black|40 fighter bald|41 fighter knight beard brown|42 barbarian monk bald beard|43 knight fighter helmet|44 commoner smith farmer brown|45 guard fighter short black|"
            "46 bard sorcerer tattoo purple|47 commoner farmer druid cleric old gray|48 commoner fighter receding brown|49 beggar cleric commoner long goatee brown|50 wizard sorcerer hat black|"
            "51 commoner young blond|52 commoner fighter young brown|53 rogue commoner stubble black",
    "hu_f": "01 guard knight fighter helmet|02 commoner druid young long blond|03 commoner old gray|04 sorcerer wizard brown|05 ranger monk barbarian ponytail brown|06 paladin fighter braids blond|07 rogue cleric hood red|"
            "08 ranger rogue hood red|09 bard hat curly red|10 noble sorcerer ponytail black|11 paladin barbarian helmet braids blond|12 assassin rogue mask|13 rogue sorcerer long brown|14 rogue ranger black|"
            "15 monk sorcerer tattoo purple|16 fighter ranger red|17 cleric hood|18 farmer commoner ranger old hat|19 fighter rogue commoner short brown|20 innkeeper commoner bard ponytail red|21 druid ranger black|"
            "22 sorcerer wizard bob purple|23 cleric bard druid braids black dark|26 paladin knight blond|27 ranger archer red|28 assassin cleric blackguard evil black|29 sorcerer wizard long white|30 ranger rogue archer black|"
            "31 barbarian fighter blackguard horns red|32 cleric commoner short black|33 rogue sailor barbarian dreadlocks brown|34 noble commoner long brown|35 fighter commoner short blond|36 commoner brown",
    "dw_m": "01 barbarian black|02 fighter guard beard black|03 fighter guard helmet beard horns|04 cleric sorcerer wizard hood beard white|05 fighter barbarian beard brown|06 commoner innkeeper fighter beard red|"
            "07 paladin noble fighter brown|08 innkeeper merchant commoner smith bald beard gray|10 smith wizard merchant commoner old bald beard white glasses|11 paladin cleric fighter beard red",
    "dw_f": "01 fighter commoner braids blond|02 rogue ranger black|03 commoner noble bard brown|04 fighter bob red|05 barbarian ranger dark|06 commoner innkeeper merchant curly brown|07 druid noble commoner long brown|"
            "08 cleric hat|09 rogue sailor headband brown|10 cleric ranger commoner long gray",
    "el_m": "01 noble wizard bard blond|02 ranger short brown|03 wizard cleric noble old long white|04 rogue bard purple|05 rogue ranger commoner brown|06 wizard sorcerer cleric black|07 fighter guard short brown|"
            "08 barbarian mohawk brown|09 sorcerer monk bald tattoo|10 ranger archer helmet|11 noble cleric old gray|12 fighter long black|13 fighter paladin knight old white|14 commoner fighter blond",
    "el_f": "01 commoner druid ranger headband dark|02 sorcerer cleric tattoo black|03 noble sorcerer red|04 rogue ranger blond|05 barbarian druid dreadlocks dark black|06 commoner bard short headband brown|"
            "07 fighter ranger long black|08 rogue assassin black|09 rogue monk black|10 noble bard wizard short blond|14 cleric noble brown|15 commoner rogue short black|16 cleric wizard druid long white|"
            "17 fighter barbarian long white|18 commoner cleric noble blond|19 fighter rogue slicked black",
    "gn_m": "01 smith rogue wizard goatee black glasses|02 commoner fighter old gray|03 fighter paladin guard helmet|04 rogue commoner brown|05 bard commoner rogue young black|06 wizard black|07 sorcerer bard cleric brown|"
            "08 merchant commoner innkeeper bald goatee gray",
    "gn_f": "01 druid commoner long blond|02 fighter rogue blond|03 rogue assassin hood|04 noble merchant bard innkeeper blond|05 fighter ranger braids brown|06 wizard sorcerer white|07 fighter cleric guard helmet",
    "ha_m": "01 ranger rogue brown|02 ranger archer black|03 cleric wizard sorcerer brown|04 druid barbarian bard dreadlocks black dark|05 rogue assassin black|06 commoner fighter innkeeper short brown|07 bard ranger noble brown",
    "ha_f": "01 rogue commoner bob brown|02 noble cleric sorcerer commoner long brown|03 fighter rogue short brown|04 noble bard short red|05 cleric noble hat|06 assassin rogue bob black|07 innkeeper commoner merchant curly black|"
            "08 druid ranger ponytail brown",
    "or_m": "01 noble commoner innkeeper hat|02 guard fighter black|03 rogue commoner fighter brown|04 barbarian helmet horns|05 fighter barbarian helmet horns|07 noble sorcerer cleric black|08 commoner fighter bald",
    "or_f": "01 barbarian fighter long brown|02 druid cleric barbarian horns|03 rogue commoner black|04 fighter ranger commoner brown|05 sorcerer bard druid red"}
NAMED = {"drow m": "drowmale_", "drow f": "drowfem_", "duergar m": "duergmale_", "duergar f": "duergfem_", "beggar f": "villager4_", "ghost m": "drowghost_", "innkeeper m human": "durnan_", "knight m human": "truesilver_", "jester m": "jester_"}
OF_RACE = {"human": "hu", "elf": "el", "half-elf": "hu", "dwarf": "dw", "gnome": "gn", "halfling": "ha", "half-orc": "or"}
# which words of the game's list of voices fit a role, the best first
SPEAKS = {"guard": "guard officer", "fighter": "fighter warrior guard veteran joe", "knight": "paladin officer guard", "gladiator": "warrior fighter", "blackguard": "blackguard villain fighter", "paladin": "paladin guard",
          "barbarian": "barbarian warrior chieftain", "ranger": "ranger stoic brooding", "archer": "ranger", "rogue": "rogue scumbag sly bully thug", "bandit": "scumbag villain bully thug", "assassin": "assassin sly villain cold",
          "sailor": "scumbag drunk warrior", "monk": "stoic slight sensible", "cleric": "cleric melancholy sensible", "fanatic": "fanatic", "wizard": "wizard arrogant", "sorcerer": "wizard arrogant sensible", "druid": "druid hermit typical",
          "bard": "young lilting pleasant slight", "jester": "prophet lilting", "noble": "noble upper-class snobbish", "merchant": "shopkeep pleasant commoner", "innkeeper": "barmaid shopkeep world-weary pleasant", "smith": "adventurer uneducated veteran",
          "farmer": "farmer uneducated commoner", "beggar": "beggar slave prophet hermit", "drunk": "drunk", "commoner": "commoner pleasant typical", "child": "child", "young": "young teen", "old": "older old", "evil": "evil villain"}
SHY = r"courtesan|gigolo|flirty|seducti|obvious|slave|drunk|teen|child|beggar"  # only for whom it is said


def pick(marks, seed):
    """The choice with the most points, and among equals always the same one for the same words. "the words\n2" gives the second after that one, for whoever else is made from these words"""
    top, (words, _, nth) = sorted(key for key, points in marks.items() if points >= max(marks.values()) - 0.01), seed.partition("\n")
    return top[(zlib.crc32(words.encode()) + int(nth or 0)) % len(top)] if top else None


def points(words, wanted, freely=()):
    """How well what is there fits what is wanted: {word: weight}"""
    total = sum(weight if word in words else -0.6 * weight for word, weight in wanted.items())
    return total - sum(2.6 for word in words if word in STRIKING and word not in wanted and word not in freely)


@functools.cache
def table_of(text):
    return {number: frozenset(words.split()) for number, _, words in (entry.partition(" ") for entry in text.split("|"))}


def words_of(body, number):
    """How a head looks: {"horns", "long"}"""
    return table_of(HEADS.get(f"{body[:3]}0", "")).get(str(number), frozenset())


def head(body, wanted, seed="", there=None):
    """The number of the head that fits best. body: such as "pmh0", wanted: {"beard", "bald"}, there: the numbers that exist"""
    known = {int(n): words for n, words in table_of(HEADS.get(f"{body[:3]}0", "1 short")).items() if not there or int(n) in there}
    wishes = {word: 3.0 if word == "old" else 5.0 if word in STRIKING or word in BEARDS else 4.0 for word in wanted if word != "shaven"}
    marks = {}
    for number, words in known.items():
        marks[number] = points(words, wishes)
        if "bald" in words and "bald" not in wanted:
            marks[number] -= 6.0 if wanted & STYLES or "hair" in wanted else 1.2
        if words & BEARDS and "shaven" in wanted:
            marks[number] -= 6.0
        elif not wanted & BEARDS:
            marks[number] -= 0.7 * len(words & {"moustache", "goatee"})
        if "beard" in wanted and "goatee" in words and "beard" not in words:
            marks[number] += 3.0
    return pick(marks, seed)


@functools.lru_cache(maxsize=8)
def portraits(haks=()):
    """{name: its number in portraits.2da}"""
    table = hakbox.read_table("portraits", haks)[0]
    return {str(row[table.column("BaseResRef")] or "").lower(): n for n, row in enumerate(table.rows)}


def forget(path=None):
    """After a hak was written: it may have brought heads, portraits and voices"""
    voices.cache_clear()
    portraits.cache_clear()


def kin(race, female):
    """How the names of their portraits begin"""
    return f"{OF_RACE.get(race, 'hu')}_{'f' if female else 'm'}"


def shown(number, haks=()):
    """("dw_m", the words for it: {"smith", "bald", "beard", "gray"}) of a portrait of the game. None: it is no such one, so somebody has painted it or brought it along"""
    name = next((name for name, n in portraits(tuple(haks)).items() if n == number), "")
    start, _, key = name.strip("_").rpartition("_")
    return (start, words) if start in PORTRAITS and (words := table_of(PORTRAITS[start]).get(key)) else None


def portrait(race, female, wanted, seed="", haks=(), said=()):
    """(number, name) in portraits.2da of the picture that fits best. race: such as "human" or "drow", wanted: {word: weight}. said: how somebody shall look, such as {"red", "beard"}. That is
    seen first, so it weighs more than a trade, and a picture with hair of another color shows somebody else"""
    said, wanted = set(said), {**wanted, **dict.fromkeys(said, 3.0)}
    others = SHADES - said - ({"gray", "white"} if said & {"gray", "white"} else set()) if said & SHADES else set()  # a white beard is nearer to a gray one than none
    names = portraits(tuple(haks))
    sex = "f" if female else "m"
    for word in sorted(wanted, key=wanted.get, reverse=True):
        if (name := NAMED.get(f"{word} {sex} {race}") or NAMED.get(f"{word} {sex}")) in names:
            return names[name], name
    start = kin(race, female)
    marks = {f"{start}_{key}_": points(words, wanted, ("ears",) if race == "half-elf" else ()) - 4.0 * len(words & others)
             - 3.0 * ({"wizard", "hat"} <= words and "wizard" not in wanted) for key, words in table_of(PORTRAITS[start]).items()}  # no king with stars on a pointed hat
    name = pick({key: mark for key, mark in marks.items() if key in names}, seed)
    return (names[name], name) if name else (None, "")


def voice(race, female, roles, seed="", haks=()):
    """(number, name) in soundset.2da of the voice that fits best. It says of itself who speaks: "Human, Male, Guard, Gruff" """
    found, marks = voices(race, female, tuple(roles), tuple(haks))
    best = pick(marks, seed)
    return (best, found[best]) if best is not None else (None, "")


@functools.lru_cache(maxsize=64)
def voices(race, female, roles, haks=()):
    """({number: name}, {number: how well it fits}): for a crowd it is asked once and not for each of them"""
    table = hakbox.read_table("soundset", haks)[0]
    cell = lambda row, name: str(row[table.column(name)] or "")
    race, found, marks = race.replace("half-elf", "elf"), {}, {}
    for n, row in enumerate(table.rows):
        if cell(row, "TYPE") != "3" or not cell(row, "STRREF").isdigit():
            continue
        text = text_of(int(cell(row, "STRREF")))
        words = [w.strip() for w in re.split(r"[,\s]+", text.lower())]
        if "," not in text or words[0] not in ("human", "elf", "dwarf", "gnome", "halfling", "half-orc", "child"):
            continue  # one of the persons of its story
        if bool(female) != next((word == "female" for word in words if word in ("female", "male")), cell(row, "GENDER") == "1"):  # "Halfling, Female, Typical" has the number of the men in the game's own table
            continue
        found[n], marks[n] = text, (9.0 if words[0] == race else 0.0 if words[0] == "human" else -6.0) - (8.0 if re.search(SHY, text, re.I) and not {"beggar", "drunk", "child"} & set(roles) else 0.0)
        for place, role in enumerate(roles):
            fits = SPEAKS.get(role, "").split()
            marks[n] += next(((5.0 - 0.5 * k) / (1 + 0.6 * place) for k, word in enumerate(fits) if word in words), 0.0)
        marks[n] -= sum(2.0 for word, role in (("evil", "evil"), ("older", "old"), ("old", "old"), ("noble", "noble")) if word in words and role not in roles) + (4.0 if "old" in roles and "young" in words else 0.0)
    return found, marks
