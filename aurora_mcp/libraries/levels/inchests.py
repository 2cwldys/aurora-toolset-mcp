"""Small things that lie in a chest or a barrel because somebody said so: "three wolf hides and a knife", "a loaf of bread", "two healing potions", "twenty arrows". What the game has is taken as it is, and all else gets
the name from the wish and the picture of what comes closest. stash.py hears the chests and puts these into them. Library "levels"."""
import re

from nwn import gff

import creatures
import demands
import hoard
import naming
import yardstick
from meant import file_name
from module_check import load_gff

MOST = 12  # of one kind as things of their own, each of which takes a place in the chest
PILE = 99
# (what it is called, one and several of it; the blueprint of the game whose picture it gets). The first that fits counts
LOOKS = (
    (r"(?:hide|pelt|fur|skin|leather)s?", "x2_it_cmat_leath"), (r"rags?", "nw_it_msmlmisc21"),
    (r"cloths?|silks?|linen|wool|velvet|blankets?|sheets?|ropes?|nets?|threads?|yarn|ribbons?|bandages?|scar(?:f|ves)|towels?|flags?|banners?", "x2_it_cmat_cloth"),
    (r"(?:gold|silver|steel|copper|bronze|mithral) (?:bar|ingot|nugget)s?", "x2_it_cmat_steel"), (r"ingots?|nuggets?|ores?|iron bars?|horse ?shoes?|nails?|chains?|shackles|tools?|hammers? and nails|spoons?|forks?|pans?", "x2_it_cmat_iron"),
    (r"planks?|logs?|firewood|sticks?|branch(?:es)?|wood", "x2_it_cmat_oakw"), (r"skulls?", "nw_it_msmlmisc14"), (r"t(?:oo|ee)th|fangs?|claws?|tusks?", "nw_it_msmlmisc06"), (r"finger ?bones?|knuckles?", "nw_it_msmlmisc13"),
    (r"bones?|antlers?|horns?|ribs?", "x2_it_cmat_bone"), (r"feathers?|quills?|plumes?", "nw_it_creitem201"), (r"fish(?:es)?|herrings?|trouts?|eels?|salmons?|crabs?|oysters?", "nw_it_msmlmisc20"),
    (r"meat|hams?|sausages?|bacon|venison|steaks?|jerky|lo(?:af|aves)|bread|cheeses?|cakes?|pies?|biscuits?|rations?|provisions|food", "nw_it_mmidmisc05"), (r"garlic|onions?|turnips?|carrots?|potato(?:es)?|cabbages?|beets?|vegetables?", "nw_it_msmlmisc24"),
    (r"herbs?|flowers?|roots?|mushrooms?|moss|ros(?:e|es)|seeds?|leaf|leaves|petals?|thistles?|weeds?", "nw_it_msmlmisc23"), (r"berr(?:y|ies)|[a-z]+berr(?:y|ies)|apples?|pears?|plums?|cherr(?:y|ies)|grapes?|fruits?|nuts?|eggs?|figs?|dates|oranges?|lemons?|acorns?", "nw_it_msmlmisc12"),
    (r"bottles? of (?:red |white |old |good |fine )?wine|wine", "nw_it_mpotion023"), (r"(?:bottles? of )?(?:ale|beer|mead|cider)", "nw_it_mpotion021"), (r"(?:bottles? of )?(?:brandy|rum|whisk(?:e)?y|spirits|liquor|vodka|gin)", "nw_it_mpotion022"),
    (r"holy water", "x1_wmgrenade005"), (r"acid|flasks? of acid", "x1_wmgrenade001"), (r"alchemist['’]?s? fire", "x1_wmgrenade002"), (r"tanglefoot bags?", "x1_wmgrenade006"),
    (r"bottles?|flasks?|vials?|jars?|jugs?|phials?", "nw_it_thnmisc001"), (r"mugs?|tankards?|steins?|cups?|goblets?|chalices?|plates?|bowls?|pots?|kettles?", "nw_it_thnmisc002"), (r"torch(?:es)?|lanterns?|lamps?|candles?|candle ?sticks?", "nw_it_torch001"),
    (r"blank scrolls?|parchments?|papers?|letters|maps|notes|deeds", "x2_it_cfm_bscrl"), (r"books?|tomes?|diaries|journals|ledgers", "nw_it_book001"), (r"crystals?|shards?|prisms?|mirrors?|lens(?:es)?|spectacles", "nw_it_msmlmisc11"), (r"stones?|pebbles?|rocks?|shells?|corals?|beads?|pearls?", "nw_it_gem001"),
    (r"dust|powders?|ash(?:es)?|salt|sugar|flour|spices?|sand|tobacco|tea|pepper|soot|incense", "nw_it_msmlmisc19"), (r"blood|ink|oil|venom|honey|tar|wax|glue", "nw_it_msmlmisc17"), (r"(?:thieves['’]? |lock ?)(?:tools|picks?)", "nw_it_picks001"),
    (r"(?:healing|healer['’]?s?) kits?", "nw_it_medkit001"), (r"tops?|(?:toy )(?:horses?|soldiers?|swords?|ships?|animals?|bears?)|toys?|dolls?|marbles?|dice|playing cards|combs?|brush(?:es)?|pipes?|whistles?|buttons?|trinkets?|charms?|figurines?|statuettes?|idols?|masks?|medals?|badges?|seals?", "nw_it_msmlmisc22"))
# (what it is called; the folder of the palette; the word in it): the cheapest there, with the name of the wish
MADE = ((r"kni(?:fe|ves)|daggers?", "Daggers", "dagger"), (r"arrows?", "Arrows", ""), (r"(?:crossbow )?bolts?", "Bolts", ""), (r"bullets?|sling ?stones?", "Bullets", ""), (r"short ?swords?", "Short Swords", ""), (r"great ?swords?", "Great Swords", ""),
        (r"(?:long)?swords?|blades?|sabers?", "Longswords", ""), (r"axes?|hatchets?", "Axes", ""), (r"hammers?", "Hammers", ""), (r"mac(?:e|es)", "Maces", ""), (r"cudgels?|clubs?", "Clubs", ""), (r"spears?|lances?", "", "spear"), (r"sickles?|scythes?", "", "sickle"),
        (r"(?:long|short)?bows?", "", "bow"), (r"rings?", "Rings", ""), (r"amulets?|necklaces?|pendants?|lockets?|medallions?", "Amulets", ""), (r"boots?|shoes?|sandals?|slippers?", "Boots", ""), (r"gloves?|mittens?", "Gauntlet", "gloves"), (r"belts?|sash(?:es)?", "Belts", ""),
        (r"(?:cloak|cape|mantle)s?", "Cloaks", ""), (r"helmets?|helms?|hats?|hoods?|caps?", "Helmets", ""), (r"robes?|dress(?:es)?|gowns?|shirts?|tunics?|clothes|clothing|coats?|aprons?|uniforms?", "Clothing", ""), (r"shields?|bucklers?", "Shields", ""))
POTION = r"potions?|elixirs?"
NOUN = rf"(?:{'|'.join(said for said, _ in LOOKS)}|{'|'.join(said for said, *_ in MADE)}|{POTION})"
MANY = r"(?:(?:a|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|some|several|a few|a couple of|a dozen|half a dozen|\d{1,2})\s+)?(?:(?:pairs?|bundles?|bunch(?:es)?|heaps?|piles?|bags?|sacks?|pouch(?:es)?|piec(?:e|es)|rolls?|bolts?|coils?|strings?|lo(?:af|aves)|stacks?)\s+of\s+)?"
_NO = r"(?!(?:and|or|in|on|at|with|that|which|who|is|are|lies?|lay|holds?)\b)"
OF = rf"(?:(?<=otion)\s+of\s+[a-z'’]+(?:\s+{_NO}[a-z'’]+){{0,2}}|(?<=otions)\s+of\s+[a-z'’]+(?:\s+{_NO}[a-z'’]+){{0,2}}|\s+of\s+(?:(?:the|an?|his|her|my|our|its)\s+)?(?:(?:old|dead|young|late|lost|first|last|great|red|white|black|holy)\s+)?{_NO}[a-z'’-]+)?"  # the sword of the dead king, a vial of poison
# "a chest with a rose on its lid" and "a chest with iron hinges" tell how it looks
MASS = "leather fur cloth silk linen wool velvet thread yarn ore iron wood firewood fish meat bacon venison jerky bread food garlic moss fruit wine ale beer mead cider brandy rum whisky liquor water acid fire paper dust powder ash salt sugar flour sand tobacco tea pepper soot incense blood ink oil venom honey tar wax glue clothing"
BARE = "|".join(["(?<=s)", *(rf"(?<=\b{one})" for one in MASS.split())])  # "apples" and "salt" need no article, and "sword" alone is a part of "a sword"
SAID = (rf"(?<![\w'’-])(?:(?=(?:an?|the|one)\s|{demands.NUMBER.pattern}|some\s|several\s|half\s)(?:(?:an?|the|one)\s+)?{MANY}|(?=(?:[a-z'’-]+\s+){{0,2}}?{NOUN}(?![\w'’-])(?:{BARE})))(?:(?!(?:and|or|with|of|in|on|at|by|from|for|that|which|who|called|named|magic|magical)\b)[a-z'’-]+\s+){{0,2}}?{NOUN}(?![\w'’-]){OF}"
        rf"(?!\s+{NOUN}(?![\w'’-]))"  # a velvet robe is no velvet
        r"(?!\s+(?:on|carved|painted|engraved|burnt|inlaid|around|as)\b|\s+(?:called|named)\s)")
OTHER_BOX = r"(?:(?:old|big|large|small|heavy|wooden|open|stone)\s+)*(?:barrels?|crates?|box(?:es)?|sacks?|baskets?|cupboards?|wardrobes?|desks?|drawers?|book ?(?:shel(?:f|ves)|cases?)|coffins?|sarcophag(?:us|i)|urns?|cabinets?|dressers?|bags?|trunks?)"
SUMS = {"dozen": 12, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "few": 3, "couple": 2, "some": 3, "several": 3}


def looks_of(low):
    """The row of LOOKS for what these words end with, or None"""
    return next((row for row in LOOKS if re.search(rf"(?<![\w'’-])(?:{row[0]})$", low)), None)


def how_many(words):
    """3 of "three wolf hides", 20 of "twenty arrows", 1 of "a loaf of bread" """
    low = re.sub(r"^(?:the|an)\s+", "", words.lower())
    if low.startswith("half a dozen"):
        return 6
    first = re.match(r"(?:a\s+)?([a-z]+|\d+)\b", low)[1]
    if first in SUMS or first.isdigit():
        return SUMS.get(first) or max(1, int(first))
    noun = low.split()[-1]
    return 1 if re.match(r"an?\s", low) else max(1, demands.number(low, noun) if re.match(demands.NUMBER.pattern, low, re.I) else 3 if several(low) else 1)


def several(low):
    """Whether it is more than one without a number: "apples", and neither "clothes" nor "boots" """
    return bool(naming.singular(low) != low and not re.search(r"(?:clothes|boots|shoes|gloves|mittens|sandals|slippers|dice|provisions|tools|shackles|spirits|ashes|spectacles|glass|moss)$", low))


def title_of(words):
    """"Wolf Hide" of "three old wolf hides" """
    low = re.sub(rf"^(?:the|an)\s+|^{MANY}", "", words.lower().strip())
    low = re.sub(r"^(?:the|an?|one|some|several)\s+", "", low)
    kept = naming.singular(low) if several(low) else low
    return re.sub(r"(?<!^)\b(?:Of|The|And)\b", lambda hit: hit[0].lower(), re.sub(r"(?<![\w'’])[a-z]", lambda hit: hit[0].upper(), kept))


def things(words, haks, level, draw):
    """-> ([(blueprint, its fields or None for one that the game has)], what to say), or None for what nobody knows here"""
    yard, low, many, title = yardstick.Yard(haks), words.lower().strip(), how_many(words), title_of(words)
    head = low if looks_of(low) else re.sub(r"(?<!^a)(?<!^an)\s+of\s.*", "", low)  # a vial of poison looks like a vial
    if re.search(rf"\b(?:{POTION})\b", low):
        return potions(low, many, yard, haks, level, draw)
    row = looks_of(head)
    base = row and next((code for code in (row[1], "nw_it_thnmisc001") if yard.get(f"{code}.uti")), "")
    if not base and (row := next((row for row in MADE if re.search(rf"(?<![\w'’-])(?:{row[0]})$", head)), None)):
        fits = [one for one in hoard.of_the_palette(haks) if row[1].lower() in one[2].lower() and row[2] in f"{one[1]} {one[2]}".lower() and "creature" not in one[2].lower()]
        base = min(fits, key=lambda one: (one[4], one[3]))[0] if fits else ""  # a plain one
    if not base:
        return None
    fields = load_gff(yard.get(f"{base}.uti"))[0]
    its = yardstick.name_of(fields) or base
    piled = re.search(r"\b(?:arrow|bolt|bullet)", low) is not None
    if its.lower() != title.lower():
        ref = file_name(title)[:16]
        fields["LocalizedName"], fields["Tag"], fields["TemplateResRef"], fields["Identified"] = creatures.text(title), gff.CExoString(ref.upper()), gff.ResRef(ref), gff.Byte(1)
        fields["Description"] = fields["DescIdentified"] = creatures.text(f"{title}.")
        fields["PropertiesList"], fields["AddCost"], fields["Cost"] = gff.List(), gff.Dword(0), gff.Dword(min(5, int(fields.get("Cost", 0) or 0)))  # an old boot that looks like those of the Winterlands does nothing
    elif piled:
        ref = file_name(f"{title} {many}")[:16]
        fields["TemplateResRef"] = gff.ResRef(ref)
    else:
        return [(base, None)] * min(many, MOST), f"{f'{min(many, MOST)} x ' if many > 1 else ''}{its}"
    if piled:
        fields["StackSize"] = gff.Word(min(many, PILE))
    here = 1 if piled else min(many, MOST)
    return [(ref, fields)] * here, f"{f'{min(many, PILE) if piled else here} x ' if many > 1 else ''}{title}" + (f", which looks like: {its}" if its.lower() != title.lower() else "")


def potions(low, many, yard, haks, level, draw):
    """Those of the palette: "two healing potions", "a potion of speed". Without a name each is another one"""
    rows = [row for row in hoard.of_the_palette(haks) if re.search(r"potions?$", row[2], re.I) and "potion" in row[1].lower()]
    asked = set(re.findall(r"[a-z]{4,}", re.sub(r"\b(?:potions?|elixirs?|some|several|couple)\b", "", re.sub(demands.NUMBER.pattern, "", low))))
    if re.search(r"\b(?:healing|health|cure|cures)\b", low):
        rows = [row for row in rows if "cure" in row[1].lower()]
        rows = rows[:max(1, min(len(rows), 1 + level // 4))][-1:]
    elif named := [row for row in rows if asked & set(re.findall(r"[a-z]{4,}", row[1].lower()))]:
        rows = named[:1]
    else:
        rows = [row for row in rows if row[3] <= yard.dearest(level)] or rows[:1]
    if not rows:
        return None
    some = [rows[0]] * min(many, MOST) if len(rows) == 1 else draw.sample(rows, min(many, len(rows)))
    names = [row[1] for row in some]
    return [(row[0], None) for row in some], f"{len(names)} x {names[0]}" if len({*names}) == 1 < len(names) else ", ".join(names)


def lacks(words, lying):
    """What of this is in none of these names, in small letters, or "" """
    low = words.lower()
    want = re.findall(r"[a-z'’]{3,}", title_of(words).lower())
    if re.search(rf"\b(?:{POTION})\b", low):
        return "" if sum("potion" in text for text in lying) >= how_many(words) else "potion"
    return "" if any(all(word in text for word in want) for text in lying) else title_of(words).lower()
