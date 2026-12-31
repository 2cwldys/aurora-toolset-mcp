"""What a shop can sell: kinds of goods in everyday words, and the things of the game and of the haks that belong to them. The palette sorts them already, in folders such as "Weapons > Bladed > Daggers",
so what a hak brings along is found as well, and a kind here is only a line for a word that people use and the palette doesn't. How dear a thing may be for a level the library "levels" knows. Library "shops"."""
import collections
import functools
import random
import re
from typing import NamedTuple

import hoard
import homemade
import naming
import palette
import yardstick
from module_check import load_gff


class Ware(NamedTuple):
    code: str    # its blueprint
    name: str
    lies: str    # its folders in the palette: "Weapons > Bladed > Daggers"
    price: int
    magic: bool  # it has powers
    kind: int    # its row in baseitems.2da
    own: bool = False  # it was made for this module, and is sold only by its name

    @property
    def path(self):
        return f"{self.lies} > {self.name}"


class Kind(NamedTuple):
    title: str         # as an answer names them
    said: str          # a pattern for what people say
    lies: str = ""     # a pattern for "Weapons > Axes > Great > Greataxe +1": folders and name
    parts: tuple = ()  # or a bit of each of these kinds


SMALL = re.compile(r"> (?:Potions|Scrolls|Kit|Throwing|Ammunition) >|Other > (?:Fish|Meat|Garlic|Belladonna|Torch|Thieves' Tools \+\d)$")  # used up when used, so a shop has more than enough of them
ROUNDS = (20, 25, 27, 31, 59, 63)  # arrows, bolts, bullets, darts, shuriken, throwing axes: the plain ones cost less than a coin
KINDS = tuple(Kind(*row) for row in (
    ("weapons", r"weapons?|arms|weaponry", r"^Weapons > (?!Mage-Specific|Throwing|Ammunition)|Ammunition > \w+ > (?:Arrow|Bolt|Bullet)$"),
    ("swords", r"swords?|blades?", r"> Bladed > (?!Daggers)"),
    ("daggers", r"daggers?|kni(?:fe|ves)", r"> Bladed > Daggers >"),
    ("shields", r"shields?", r"^Armor > Shields >"),
    ("bows", r"bows?", r"> (?:Long|Short|Cross)bows >"),
    ("ammunition", r"ammunition|ammo|missiles", r"> Ammunition >"),
    ("things to throw", r"throwing weapons?|things to throw", r"> Throwing >"),
    ("flasks", r"(?:alchemist'?s? )?(?:flasks?|bombs?|grenades?)|alchemist'?s? fires?", r"> Throwing > (?:Alchemist's Fire|Acid Flask|Holy Water|Choking Powder|Thunderstone|Tanglefoot Bag|Caltrops)$"),
    ("holy water", r"holy water", r"> Throwing > Holy Water$"),
    ("armor", r"armou?rs?|suits? of armou?r|mail", r"^Armor > (?!Clothing|NPC)"),
    ("heavy armor", r"heavy armou?rs?|plate(?: ?mail| armou?r)?", r"^Armor > Heavy >"),
    ("light armor", r"light armou?rs?", r"^Armor > Light >"),
    ("helmets", r"helmets?|helms?|hats?", r"^Armor > Helmets >"),
    ("clothes", r"cloth(?:es|ing)|garments?|dress(?:es)?|robes?|outfits?|finery", r"^Armor > Clothing >"),
    ("gloves", r"gloves?|gauntlets?", r"> Gauntlet >"),
    ("necklaces", r"necklaces?|pendants?|amulets?", r"> Amulets >"),
    ("jewelry", r"jewel(?:le)?ry|jewels?|trinkets?", "", ("rings", "necklaces", "gems")),
    ("rings", r"rings?", r"> Rings >"),
    ("gems", r"gems?|gem ?stones?|precious stones?|crystals?", r"> Gems >"),
    ("potions", r"potions?|elixirs?|draughts?|tonics?|brews?", r"> Potions > (?!Ale$|Wine$|Spirits$)"),
    ("healing potions", r"(?:healing|curing) (?:potions?|draughts?|elixirs?)|potions? of healing", r"> Potions > Potion of (?:Cure|Heal)"),
    ("antidotes", r"antidotes?", r"> Potions > Potion of (?:Antidote|Lesser Restoration)$"),
    ("healing kits", r"heal(?:ing|er'?s?'?) kits?|bandages?|med(?:ical |-)?kits?", r"> Kit > Healer's Kit"),
    ("medicine", r"medicines?|remed(?:y|ies)|cures?|healing", "", ("healing potions", "antidotes", "healing kits")),
    ("scrolls", r"(?:magic(?:al)? |spell ?)?scrolls?|spells?", r"> Scrolls >"),
    ("magic staves", r"(?:magic(?:al)? |wizards'? |wizard's )sta(?:ff|ffs|ves)|sta(?:ffs|ves)", r"> Mage-Specific > Staves >"),
    ("wands", r"(?:magic(?:al)? )?wands?", r"> Mage-Specific > Wands >"),
    ("rods", r"(?:magic(?:al)? )?rods?", r"> Mage-Specific > Rods >"),
    ("drinks", r"drinks?|beverages?|booze|alcohol", r"> Potions > (?:Ale|Wine|Spirits)$"),
    ("ale", r"ales?|beers?", r"> Potions > Ale$"),
    ("wine", r"wines?", r"> Potions > Wine$"),
    ("spirits", r"spirits?|brandy|rum|whisk(?:e)?y|liquor|schnapps", r"> Potions > Spirits$"),
    ("food", r"food|meals?|groceries|provisions|victuals", rf"> Other > (?:Fish|Meat|Garlic)$|^{homemade.FOLDER} > (?:bread|cheese|cakes|pies|fruit|sausages) >"),
    ("herbs", r"herbs?|plants?", r"> Other > (?:Garlic|Belladonna)$"),
    ("tools for locks", r"(?:thie(?:f|ves)'?s?'? )?tools?(?: for (?:locks?|thieves))?|lock ?picks?|picks?", r"> Other > Thieves' Tools"),
    ("traps", r"traps?(?: kits?)?", r"> Kit > .*Trap Kit$"),
    ("bags", r"bags?|pouch(?:es)?|sacks?|backpacks?|containers?", r"> Other > (?:.*Magic Bag|Bag of Holding|Magic Pouch|Large Box)$"),
    ("torches", r"torch(?:es)?|lights?", r"> Other > Torch$"),
    ("instruments", r"(?:musical )?instruments?|lutes?|harps?", r"> Other > .*\b(?:Harp|Lute|Lyre|Mandolin|Bandore|Cithern|Instrument of the Winds)$"),
    ("magic things", r"magic(?:al)?(?: (?:items?|things?|goods|wares|gear))?|(?:enchanted|charmed) (?:items?|things?|goods|wares)|relics?|artifacts?|curios(?:ities)?", "", ("rings", "necklaces", "cloaks", "boots", "gloves", "belts", "wands", "rods")),
    ("goods for every day", r"(?:general |everyday |ordinary |adventuring )?(?:goods|wares|supplies|equipment|gear|stuff|items|things|merchandise|necessities)|everything|anything|a (?:bit|little) of everything|odds and ends", "",
     ("torches", "healing kits", "tools for locks", "bags", "drinks", "food", "healing potions", "ammunition", "daggers", "light armor")),
    ("cloaks", r"cloaks?|capes?|mantles?", r"> Cloaks >"),
    ("boots", r"boots?|shoes?|sandals?", r"> Boots >"),
    ("belts", r"belts?|sashes|girdles?", r"> Belts >"),
    *homemade.kinds(),
    ("cakes and pies", r"cakes and pies|pies and cakes|past(?:ry|ries)", "", ("cakes", "pies")),
))
KNOWN = {kind.title: kind for kind in KINDS}
# What somebody sells who only has a trade: "a shop with a blacksmith". The first that fits counts
TRADES = tuple((re.compile(rf"\b(?:{said})\b", re.I), goods) for said, goods in (
    (r"weapon ?smiths?|sword ?smiths?|blade ?smiths?|weapons? dealers?|weapons? (?:shops?|stores?)", ("weapons",)), (r"armou?r(?:er|ers| ?smiths?)|armou?r(?:er'?s)? (?:shops?|stores?)", ("armor",)),
    (r"black ?smiths?|smiths?|smith(?:y|ies)|forges?", ("weapons", "armor")), (r"fletchers?|bowyers?", ("bows", "ammunition")),
    (r"alchemists?|apothecar(?:y|ies)|potion (?:shops?|stores?|sellers?|brewers?)", ("potions", "flasks", "healing kits")), (r"herbalists?|healers?|druids?|medics?|doctors?", ("medicine", "herbs")),
    (r"jewell?ers?|gold ?smiths?|silver ?smiths?", ("jewelry",)), (r"tailors?|seamstress(?:es)?|weavers?|clothiers?|drapers?", ("clothes", "cloaks", "gloves")), (r"cobblers?|shoe ?makers?", ("boots",)),
    (r"tanners?|leather ?workers?|furriers?", ("light armor", "boots", "belts", "gloves")), (r"book ?sellers?|librarians?|scribes?|book ?(?:shops?|stores?)", ("books", "scrolls")),
    (r"wizards?|mages?|enchant(?:er|ress)(?:e?s)?|sorcer(?:er|ess)(?:e?s)?|witch(?:es)?|magic (?:shops?|stores?)", ("scrolls", "wands", "magic things")), (r"priests?|priestess(?:es)?|clerics?|monks?|acolytes?", ("healing potions", "healing kits", "holy water", "scrolls")),
    (r"inn ?keepers?|bar ?keep(?:er)?s?|bar ?tenders?|tavern ?keepers?|bar ?maids?|landlords?|landlad(?:y|ies)|brewers?|vintners?|taverns?|inns?", ("drinks", "food")), (r"fish ?mongers?|fisher(?:m[ae]n|wom[ae]n)", ("fish",)), (r"butchers?", ("meat",)),
    (r"bakers?|baker(?:y|ies)|confectioners?|pastry ?cooks?", ("bread", "cakes and pies", "sweets")), (r"grocers?|green ?grocers?|farmers?|market women", ("vegetables", "fruit", "eggs", "cheese", "butter", "milk", "honey", "flour")),
    (r"cooks?|chefs?", ("food",)), (r"bee ?keepers?", ("honey", "candles", "mead")), (r"(?:candle ?makers?|chandlers?)", ("candles", "lanterns", "ropes")), (r"toy ?makers?", ("toys",)), (r"potters?", ("pottery",)), (r"florists?|flower (?:girls?|sellers?|women)", ("flowers",)),
    (r"spice (?:merchants?|traders?|sellers?)", ("spices", "salt", "sugar", "tea")), (r"(?:cloth|silk|wool) (?:merchants?|traders?|sellers?)", ("cloth", "wool", "linen", "silk")), (r"(?:carpet|rug) (?:merchants?|traders?|sellers?)", ("carpets",)), (r"wood ?cutters?|lumberjacks?", ("firewood",)), (r"miners?", ("coal", "iron")), (r"fences?|smugglers?|thie(?:f|ves)|black ?market(?:eer)?s?|crooks?", ("tools for locks", "traps", "daggers", "magic things")),
    (r"hunters?|trappers?|rangers?", ("bows", "ammunition", "traps", "light armor")), (r"bards?|minstrels?|musicians?", ("instruments",)), (r"merchants?|traders?|peddlers?|(?:shop|store) ?keepers?|vendors?|sellers?|quartermasters?|(?:general )?(?:shops?|stores?)", ("goods for every day",))))
MAGIC, PLAIN = r"magic(?:al)?|enchanted|\+\d|bewitched|blessed", r"ordinary|plain|simple|common|mundane|normal|basic|everyday|honest|cheap|used|old|rusty"
FINE = r"fine|finer|finest|best|better|rare|precious|masterwork|excellent|expensive|exquisite|powerful|exotic|valuable|legendary"
SOME_OF = r"all (?:kinds|sorts|manner|types) of|every (?:kind|sort) of|an? (?:(?:good|nice|big|large|small|little|wide|great|huge|rich|poor|fine) )*(?:selection|range|variety|choice|lot|bit|assortment|collection|stock|supply|mix|mixture|load|pile|heap) of|lots of|plenty of"
NOTHING = SOME_OF + r"|many|much|various|different|assorted|sundry|some|several|a few|few|his|her|its|their|own|the|good|nice|fresh|new|other|more|just|only|all|any|both|also"
# Goods that people like to name, and neither the game has any nor homemade.py: said of a shop they are goods all the same, and the answer says that nobody can buy them yet
NOT_THERE = r"coffee|pipes?|furniture|horses?|cattle|pigs?|chickens?|hens?|dogs?|nails|bricks?|paintings?|poisons?|souvenirs?|soap"
A_NUMBER = re.compile(rf"(?:(?:exactly|only|just)\s+)?(\d+|{'|'.join(sorted((word for word in naming.MORE if word not in ('the', 'some', 'several', 'a pair of', 'pair of')), key=len, reverse=True))})(?:\s+(?:pairs?|sets?|bottles?|flasks?|bundles?|pieces?|quivers?)\s+of)?\s+(?=\S)", re.I)


class Good(NamedTuple):
    said: str             # the user's words: "three healing potions"
    title: str            # "healing potions"
    lies: str = ""        # a pattern for the path of a ware
    many: int = 0         # so many and no more. 0: nobody said how many
    magic: bool | None = None  # True: only what has powers, False: only what has none
    fine: bool = False    # the dear ones
    codes: tuple = ()     # things that were called by their name
    parts: tuple = ()     # or a bit of each of these kinds
    lost: str = ""        # words of it that say nothing here: "elven" of "elven swords"




def _ware(one):
    return Ware(one.code, one.name, f"{homemade.FOLDER} > {one.kind}", one.price, False, one.base)


HOMEMADE = tuple(_ware(one) for one in homemade.THINGS)  # what the game has none of: a shop makes it when it sells it


def also(one):
    """Another library has something that shops can sell from now on, a homemade.Plain with a blueprint of its own: a stake against undead"""
    global KINDS, HOMEMADE
    if all(one.code != other.code for other in homemade.THINGS):
        homemade.THINGS += one,
        KINDS += Kind(one.kind, one.said, rf"^{homemade.FOLDER} > {re.escape(one.kind)} >"),
        KNOWN[one.kind] = KINDS[-1]
        HOMEMADE += _ware(one),


@functools.lru_cache(maxsize=4)
def of_the_game(haks):
    """[Ware] of all that the game and these haks have in their palette for anybody, the cheap ones first"""
    yard, out = yardstick.Yard(haks), {}
    for row in palette.rows("item", {}, haks):
        code = row["resref"].lower()
        if row["tab"] == "Standard" and not any(hoard.APART.search(part) for part in row["path"][:-1]) and (data := yard.get(f"{code}.uti")):
            fields = load_gff(data)[0]
            price, kind = int(fields.get("Cost", 0)) + int(fields.get("AddCost", 0)), int(fields.get("BaseItem", 0))
            if (price or kind in ROUNDS) and not any(int(fields.get(bad, 0)) for bad in ("Plot", "Cursed", "Stolen")):
                out[code] = Ware(code, row["path"][-1], " > ".join(row["path"][:-1]), price, bool(fields.get("PropertiesList")), kind)
    return tuple(sorted(out.values(), key=lambda one: (one.price, one.code)))


def of_the_module(files):
    """[Ware] of the things that were made for this module"""
    out = []
    for name in sorted(files):
        if name.endswith(".uti"):
            fields = load_gff(files[name])[0]
            title = yardstick.store.spoken(fields.get("LocalizedName")) or str(fields.get("Tag") or name[:-4])
            if any(ware.code == name[:-4] and ware.name == title for ware in HOMEMADE):  # a shop made it, and there is more than one of it
                continue
            out.append(Ware(name[:-4], title, "", int(fields.get("Cost", 0)) + int(fields.get("AddCost", 0)), bool(fields.get("PropertiesList")), int(fields.get("BaseItem", 0)), True))
    return out


WORD, NO_S = re.compile(r"[a-z0-9+]+"), re.compile(r"['’]s?\b")


def plain(text):
    """Words to compare: small, single, without signs"""
    return " ".join(naming.singular(word) if len(word) > 3 else word for word in WORD.findall(NO_S.sub("", str(text).lower())))


@functools.lru_cache(maxsize=4)
def folders(wares):
    """{"dagger": a pattern for all in the folder "Daggers"}: also of a hak's own folders, whatever they are called"""
    out = {}
    for lies in sorted({ware.lies for ware in wares}):
        parts = lies.split(" > ")
        for n, part in enumerate(parts):
            out.setdefault(plain(part), set()).add(" > ".join(parts[:n + 1]))
    return {name: "|".join(rf"^{re.escape(one)} >" for one in sorted(those)) for name, those in out.items() if name not in ("miscellaneous", "other")}


@functools.lru_cache(maxsize=4)
def words_of(wares):
    """[(code, the words that say what it is, all that its name and folders say)]: a "Ring of Protection" is a ring, and "Necklace of Fireballs" is nothing that somebody means who says "fireballs" """
    return [(ware.code, {*plain(re.split(r"\s+(?:of|for|vs\.?)\s+", ware.name)[0]).split(), *plain(ware.lies.replace(" > ", " ")).split()}, {*plain(ware.path).split()}) for ware in wares]


def by_words(phrase, wares):
    """The codes of all whose name or folder has each of these words: "tower shields", "scrolls of fireball" """
    head = plain(re.split(r"\s+of\s+", phrase)[0]).split()
    said = {*plain(phrase).split()} - {"of", "the", "a", "an"}
    return tuple(code for code, what, all_ in words_of(wares) if said <= all_ and head[-1] in what) if head and len(plain(phrase)) > 3 else ()


@functools.lru_cache(maxsize=8)
def names_in(wares):
    """{"potion of heal": (the codes of all that are called so)}"""
    out = {}
    for ware in wares:
        for name in {plain(ware.name), plain(re.sub(r"^(?:the|an?)\s+(?=\S)", "", ware.name, flags=re.I))}:  # who asks for "The Star in the Pond" had its "The" taken for an article
            out.setdefault(name, []).append(ware.code)
    return {name: tuple(codes) for name, codes in out.items()}


def called(words, wares, surely=False):
    """The codes of what is called so: "Potion of Heal", "Frostbite". surely: not of "longswords", which are all of them and not only the one that is called Longsword"""
    codes = names_in(tuple(wares)).get(plain(words), ())
    return codes if not surely or any(ware.code in codes and ware.name.lower() == words.lower() for ware in wares) or plain(words) == " ".join(WORD.findall(NO_S.sub("", words.lower()))) else ()


def is_name(phrase, wares=(), own=()):
    """Whether all of these words together are some goods, also with an "and", a "for" or a "from" in them: "Gloves of Fire and Ice", "tools for locks" """
    words = re.sub(rf"^(?:{SOME_OF}|an?|the)\s+", "", A_NUMBER.sub("", phrase, count=1) if A_NUMBER.match(phrase) else phrase, flags=re.I)
    return bool(called(words, own) or called(words, wares, surely=True) or any(re.fullmatch(kind.said, words, re.I) for kind in KINDS) or re.match(r"[\w']+ of\s", words) and by_words(words, wares))


def good(phrase, wares=(), own=()):
    """What some words of a sentence mean as goods, or None if they are none: "three fine swords", "ale", "Frostbite". wares: see of_the_game, own: see of_the_module"""
    said = rest = " ".join(phrase.replace("’", "'").split()).strip(" ,.;:!?")
    many, magic, fine, lost = 0, None, False, []
    if those := called(re.sub(r"^(?:the|an?)\s+", "", rest, flags=re.I), own):  # one of the user's own things: there is only one of it
        return Good(said, rest, codes=those[:1], many=1)
    if hit := re.match(rf"(?:{SOME_OF})\s+(?=\S)", rest, re.I):  # "a selection of swords" is more than one
        rest = rest[hit.end():]
    elif hit := A_NUMBER.match(rest):
        many, rest = int(hit[1]) if hit[1].isdigit() else naming.MORE[hit[1].lower()], rest[hit.end():]
        if those := called(rest, own):
            return Good(said, rest, codes=those[:1], many=many)
    while rest:
        if hit := re.match(rf"(?:{NOTHING})\s+(?=\S)", rest, re.I):
            rest = rest[hit.end():]
            continue
        if kind := next((kind for kind in KINDS if re.fullmatch(kind.said, rest, re.I)), None):
            return Good(said, kind.title, kind.lies, many, magic, fine, parts=kind.parts, lost=" ".join(lost))
        if those := called(rest, wares, surely=True):
            return Good(said, rest, codes=those, many=many, lost=" ".join(lost))
        if lies := folders(wares).get(plain(rest)) if wares else None:
            return Good(said, rest.lower(), lies, many, magic, fine, lost=" ".join(lost))
        word, _, after = rest.partition(" ")
        if after and re.fullmatch(MAGIC, word, re.I):
            magic, rest = True, after
        elif after and re.fullmatch(PLAIN, word, re.I):
            magic, rest = False, after
        elif after and re.fullmatch(FINE, word, re.I):
            fine, rest = True, after
        elif re.fullmatch(NOT_THERE, rest, re.I):  # before the names that only have the word in them: horses are no Horse Hair Helmet
            return Good(said, "", lost=" ".join([*lost, rest]))
        elif wares and (those := by_words(rest, wares)):
            return Good(said, rest.lower(), codes=those, many=many, magic=magic, fine=fine, lost=" ".join(lost))
        elif (hit := re.match(r"(.+?)\s+((?:of|against|with|for)\s+.+)", rest)) and (kind := next((kind for kind in KINDS if re.fullmatch(kind.said, hit[1], re.I)), None)):  # "scrolls of something": other scrolls are better than none
            return Good(said, kind.title, kind.lies, many, magic, fine, parts=kind.parts, lost=" ".join([*lost, hit[2]]))
        else:
            lost, rest = [*lost, word], after
    return None


def of_trade(words):
    """What somebody sells by what they are: "a stout blacksmith" -> [Good], or [] """
    kinds = next((goods for said, goods in TRADES if said.search(words)), ())
    return [good(kind) or Good(kind, kind, rf"> {kind.capitalize()}(?:$| >)") for kind in kinds]


# ---- which of them -------------------------------------------------------------------------------------------
PLAINLY, BETTER = 40, 18  # so many of each kind at most without powers, and so many of all with them
DEAR = 2000       # a thing without powers is for everybody who has the gold: full plate costs 1500, whatever the level
A_SIP = 8         # what is used up at once may cost this part of what a level can afford


def those_of(one, wares):
    """The wares that belong to a Good"""
    if one.codes:
        some = [ware for ware in wares if ware.code in {*one.codes}]
    else:
        some = [ware for ware in wares if one.lies and re.search(one.lies, ware.path)]
    return [ware for ware in some if one.magic is None or ware.magic == one.magic] if len(one.codes) != 1 else some


class Stock(NamedTuple):
    wares: tuple       # ((Ware, how many, 0: it never runs out), ...)
    told: tuple = ()   # what the user should know of it


def stock(one, wares, yard, level, draw, share=BETTER):
    """What stands on the shelf for one Good. level: for whom, share: how many things with powers at most, draw: a random.Random, always with the same seed for the same shop"""
    if one.parts:
        kinds = [good(part) or Good(part, part, rf"> {part.capitalize()} >") for part in one.parts]
        some = [stock(kind._replace(magic=one.magic if kind.magic is None else kind.magic, fine=one.fine), wares, yard, level, draw, max(2, share // len(kinds))) for kind in kinds]
        out = [row for part in some for row in part.wares]
        if one.many:
            out = counted([ware for ware, _ in out], one.many, draw)
        elif one.title == "goods for every day":  # a bit of each: nobody looks for forty daggers there
            out = [row for part in some for row in part.wares[:6]]
        return Stock(tuple(out))
    those, most = those_of(one, wares), yard.dearest(level)
    if not those:
        return Stock((), (f"the game has nothing for {one.said!r}",))
    if len(one.codes) == 1 or one.codes and len({ware.name for ware in those}) == 1:
        ware = those[0]
        told = (f"{ware.name} is worth {ware.price:,} gold, more than somebody of level {level} can use: {most:,}",) if ware.price > most and ware.magic else ()
        return Stock(((ware, one.many),), told)
    limit = lambda ware: max(DEAR, most) if not ware.magic else most // A_SIP if SMALL.search(ware.path) and not one.codes else most  # "scrolls of fireball" are wanted for themselves
    here = [ware for ware in those if ware.price <= limit(ware)]
    if not here:  # what somebody asks for is there, also when it is too dear: two of them, and the user hears it
        here = sorted(those, key=lambda ware: ware.price)[:one.many or 2]
        return Stock(tuple(counted(here, one.many, draw) if one.many else [(ware, 1) for ware in here]),
                     (f"nothing of {one.said!r} is worth {max(map(limit, those)):,} gold or less, which is the most for level {level}, so these are the cheapest: {', '.join(f'{ware.name} ({ware.price:,})' for ware in here[:2])}",))
    small, common, better = [ware for ware in here if SMALL.search(ware.path)], [], []
    for ware in here:
        if not SMALL.search(ware.path):
            (better if ware.magic else common).append(ware)
    better = the_better(better, yard, level, one.fine, share if not one.magic else share * 3 // 2, draw)
    if one.fine:
        common, small = [] if better else common[-PLAINLY // 4:], small[len(small) // 2:]
    if one.many:
        return Stock(tuple(counted(better if one.fine or one.magic else common or small or better, one.many, draw)))
    rows = [(ware, 0) for ware in mixed(common, PLAINLY, draw)] + [(ware, 0) for ware in mixed(small, PLAINLY, draw)] + [(ware, 1) for ware in better]
    return Stock(tuple(rows))


def the_better(some, yard, level, fine, share, draw):
    """Of the things with powers those that somebody of that level wants: nothing that they left behind three levels ago, as long as there is enough of the rest"""
    if len(some) <= share:
        return some
    low = yard.dearest(level - 1 if fine else level - 4)
    dear = [ware for ware in some if ware.price > low]
    if len(dear) < share:
        dear = sorted(some, key=lambda ware: ware.price)[-share:]
    return mixed(dear, share, draw)


def mixed(some, most, draw):
    """So many of them at most, from each folder about as many as from the others, in the order of the palette"""
    if len(some) <= most:
        return sorted(some, key=lambda ware: (ware.lies, ware.price))
    heaps = collections.defaultdict(list)
    for ware in some:
        heaps[ware.lies].append(ware)
    for heap in heaps.values():
        draw.shuffle(heap)
    names, out = sorted(heaps), []
    draw.shuffle(names)
    while len(out) < most and any(heaps.values()):
        out += [heaps[name].pop() for name in names if heaps[name]]
    return sorted(out[:most], key=lambda ware: (ware.lies, ware.price))


def counted(some, many, draw):
    """Exactly so many: of each about as many as of the others, the dear ones first"""
    some = sorted(some, key=lambda ware: -ware.price)
    if len(some) > many:
        some = sorted(draw.sample(some, many), key=lambda ware: -ware.price)
    share, rest = divmod(many, len(some)) if some else (0, 0)
    return [(ware, share + (n < rest)) for n, ware in enumerate(some) if share + (n < rest)]


def seeded(*words):
    """The same shop has the same things each time it is made"""
    return random.Random(" ".join(map(str, words)))
