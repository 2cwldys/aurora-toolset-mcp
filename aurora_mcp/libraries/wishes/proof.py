"""Whether those who are asked for stand there, for demands.CHECKS: their number, race and sex, and whether what they wear, hold and look like is what was said. It reads the files of the module or
of a preview, never what somebody says about them. Where the files can't tell, such as whether somebody is loyal, it says so and doesn't count it as seen"""
import collections
import re

import asked, colors, creatures, demands, doing, faces, footprint, furniture, groups, growths, hakbox, nearest, people, riding, wardrobe
from demands import MISSING, THERE, WRONG
from shelf import bench

NUMBERS = {"Dwarf": 0, "Elf": 1, "Gnome": 2, "Halfling": 3, "Half-Elf": 4, "Half-Orc": 5, "Human": 6}  # as racialtypes.2da counts them
ANYBODY = re.compile(r"(?:people|folk|towns\w+|villagers?|locals?|citizens?|crowds?|person)$", re.I)
WOMAN = re.compile(r"(?:\w*wom[ae]n|\w*ess(?:es)?|queens?|lad(?:y|ies)|maids?|girls?|mothers?|daughters?|sisters?|wi(?:fe|ves)|widows?|brides?|nuns?|barmaids?)$", re.I)
MAN = re.compile(r"(?:m[ae]n|kings?|lords?|boys?|fathers?|sons?|brothers?|husbands?|grooms?)$", re.I)
ONLY_ONE = re.compile(r"(?:king|queen|emperor|empress|bride|groom)$", re.I)
# Who else is meant by a word. What stands here has another name in the module and is no less asked for
MEANS = {"guard": "guard(?:sman|swoman)?|watch(?:man|woman)|sentry|sentinel", "guest": "guest|noble(?:man|woman)?|lord|lady|patron|visitor|duke|duchess|baron(?:ess)?|count(?:ess)?|ambassador", "soldier": "soldier|guard|knight|pikeman|footman",
         "servant": "servant|maid|butler|waiter|waitress|cook|steward|page|footman|cupbearer|chamberlain", "child": "child|boy|girl|kid|orphan", "smith": r"\w*smith", "blacksmith": r"\w*smith", "priest": "priest(?:ess)?|cleric",
         "priestess": "priest(?:ess)?|cleric", "fisherman": "fisher(?:man|woman)?", "merchant": r"merchant|trader|\w*monger|peddler|seller|vendor", "innkeeper": "innkeeper|barkeep(?:er)?|landlord|landlady|tavern ?keeper"}
FAMILY = {"red": "red|dark orange", "crimson": "red", "scarlet": "red", "blue": "blue|turquoise", "green": "green|olive", "white": "white|light gray|beige", "black": "black|dark gray", "brown": "brown|tan|olive|orange",
          "gold": "gold|yellow|orange", "golden": "gold|yellow|orange", "silver": "gray|white", "purple": "purple|magenta", "violet": "purple|magenta", "yellow": "yellow|gold", "gray": "gray", "grey": "gray", "orange": "orange",
          "pink": "pink|magenta"}
DYES = (("Cloth1Color", "Cloth 1"), ("Leather1Color", "Leather 1"), ("Metal1Color", "Metal 1"))
# where something is worn: (the words of the wish, the numbers of the slots, how the thing is called there, or "" if any one will do)
OF_THE_HEAD = {"turban": r"turbans?", "headband": r"head ?bands?", "veil": r"veils?"}  # nothing that one puts on: the game has heads with them
PLACES = (("crowns?|circlets?", (1,), "crown|circlet|diadem|tiara"), ("helmets?|helms?|hats?|caps?|masks?", (1,), ""), ("cloaks?|capes?", (64,), ""), ("boots|shoes", (4,), ""), ("gloves|gauntlets|bracers", (8,), ""), ("belts?", (1024,), ""),
          ("amulets?|necklaces?|brooch(?:es)?|pendants?|medallions?|lockets?|chains? of office", (512,), ""), ("belts?|sash(?:es)?|girdles?", (1024,), ""), ("rings?", (128, 256), ""), ("(?:chain ?mail|plate(?: mail)?|armou?r)", (2,), "plate|mail|armou?r|chain|half plate|breastplate|cuirass"),
          ("clothe?s|clothing|outfits?|rags|dress(?:es)?|gowns?|robes?|uniforms?|tunics?|tabards?|coats?|aprons?|leathers?|furs?|silks?", (2,), ""))
METAL = re.compile("plate|mail|steel|armou?r|chain|helm", re.I)
_last = [None, None]


def folk(files, areas):
    """[(their names and what they were made from, their fields, {slot: (the name of what they wear there, its fields)}, the area)]"""
    haks = tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ()
    key = areas, haks, [files.get(f"{area}.git") for area in areas], {name: data for name, data in files.items() if name.endswith((".utc", ".uti"))}
    if _last[0] == key:
        return _last[1]
    out = []
    for area in areas:
        for one in demands.opened(files[f"{area}.git"]).get("Creature List", ()) if f"{area}.git" in files else ():
            code = str(one.get("TemplateResRef", "")).lower()
            own = demands.opened(files[f"{code}.utc"]) if f"{code}.utc" in files else {}
            remark = re.sub(r"^make_\w+: ", "", footprint.own_words(own.get("Comment", "")))
            name, _, rest = remark.partition(": ") if re.match(r"[^,.;]{1,40}: ", remark) else ("", "", remark)
            made_from = asked.STOP.split(rest)[0]  # "a maid who serves the king" is no king
            out.append((" . ".join((creatures.called(one), str(one.get("Tag", "")), name, made_from)).lower().replace("_", " "), one, worn(one, files, haks), area))
    _last[:] = key, out
    return out


def worn(one, files, haks):
    out = {}
    for item in one.get("Equip_ItemList", ()):
        try:
            fields = item if "BaseItem" in item else wardrobe.blueprint(str(item.get("EquippedRes") or item.get("TemplateResRef") or ""), files, haks)
        except ValueError:
            fields = item  # its file is gone: something is worn there all the same
        out[int(item.struct_id)] = creatures.called(fields).lower(), fields
    return out


def meant(words):
    """What must be true of somebody who is asked for: ([patterns for the name], race or None, sex or None, fat, [what no file can tell])"""
    words = asked.NONE.sub("", words)  # "no guards" speaks of guards
    spots = asked.somebodies(words, asked.rows())
    noun = " ".join(what for _, what in spots) or words
    names, race, sex = [], None, None
    states = re.match(r"(?:(?:drunk|wounded|injured|sick)\s+)+(?=\w)", noun, re.I)  # a drunk is somebody, but a drunk dwarf is called Dwarf
    for word in noun[states.end() if states else 0:].lower().split():
        one = "child" if word == "children" else furniture.one_of(word)
        if its := next((name for name, pattern in people.RACES.items() if re.fullmatch(pattern, word, re.I)), None):
            race = its
        elif re.fullmatch(r"wom[ae]n|m[ae]n", word):
            pass  # only the sex
        elif not ANYBODY.match(one) and not ANYBODY.match(word):
            names.append(MEANS.get(one, re.escape(one)))
        sex = 1 if WOMAN.match(word) else 0 if MAN.match(word) else sex
    before = words[:spots[0][0]] + (states[0] if states else "") if spots else ""
    left = [word for word in re.findall(r"[a-z'’-]+", demands.NUMBER.sub(" ", before.lower())) if not re.fullmatch(demands.FIRST + r"|fat|stout|mounted|groups?|bands?|gangs?|of", word)]
    return names, race, sex, bool(re.search(r"\b(?:fat|stout)\b", before, re.I)), left


def unlike(its, race, sex, fat, called=""):
    """[what is wrong with somebody] who should be of this race and sex, and fat or not"""
    why = []
    if race and int(its.get("Race", 6)) != NUMBERS[race] and not (int(its.get("Race", 6)) > 6 and race.lower() in called):
        why.append(f"no {race.lower()}")
    if sex is not None and int(its.get("Gender", 0)) != sex and int(its.get("Race", 6)) <= 6:
        why.append("a man" if sex else "a woman")
    if fat and int(its.get("Phenotype", 0)) not in (2, 5, 8):
        why.append("not fat")
    return why


NAMED = re.compile(r"\b(?:named|called)\s+(?P<name>[A-ZÀ-Þ][\w'’-]+(?:\s+[A-ZÀ-Þ][\w'’-]+)*)")


def those(words, files, areas):
    """(who is called so, [who of them is also as it was said], [what is wrong with the others], [what no file can tell])"""
    names, race, sex, fat, left = meant(words)
    there = folk(files, areas)
    if names and (its := NAMED.search(words) or demands.with_name(words)) and not any(all(re.search(rf"\b(?:{name})(?:s|es)?\b(?!['’]s)", one[0]) for name in names) for one in there):
        names = [re.escape((its["name"] if isinstance(its, re.Match) else its[1]).lower())]  # "the accused, a thin boy named Wick": whoever is called Wick is meant, whatever else stands in the words
    called = [one for one in there if all(re.search(rf"\b(?:{name})(?:s|es)?\b(?!['’]s)", one[0]) for name in names) and (names or int(one[1].get("Race", 6)) <= 6)]
    good, wrong = [], []
    for one in called:
        its, why = one[1], unlike(one[1], race, sex, fat, one[0]) + ["on foot"] * bool(riding.MOUNTED.search(words) and not riding.rides(one[1]))
        (wrong if why else good).append(f"{creatures.called(its) or its.get('Tag')} is {' and '.join(why)}" if why else one)
    return called, good, wrong, left


def members(words):
    """Who "a patrol", "a noble family" or "a caravan" are, as make_person makes them: ["two merchants", "two guards", ..], or [] if these words mean no group"""
    told = groups.told_apart(words, people.beings(), people.WOMAN, people.MAN, people.plain) if asked.TOGETHER.search(words) else []
    parts = [part for one in told for part in re.split(r"\s*,\s*|\s+and\s+", one)]
    return parts if parts != [words] else []


def meant_by(words, files, areas):
    """demands.MEANT: who is called so, whether or not they look as it was said"""
    if parts := members(words):
        found = [one for part in parts for one in meant_by(part, files, areas)]
        return [one for n, one in enumerate(found) if not any(one[1] is other[1] for other in found[:n])]
    noun = asked.somebodies(asked.NONE.sub("", words), asked.rows())
    if not noun:  # "Grumm" alone says nothing of a troll, but somebody is called so
        return [(one[3], one[1]) for one in folk(files, areas) if creatures.called(one[1]).lower() == words.strip().lower()]
    found = [(one[3], one[1]) for one in those(words, files, areas)[0]]
    if (named := noun[-1][1].split()[-1].lower()) and re.fullmatch(r"\w*(?:people|folk|men|women|guests)", named):  # "townspeople" may be anybody, but not where some are called so
        found = [one for one in found if creatures.called(one[1]).lower() in (named, furniture.one_of(named))] or found
    if doing.is_beast(named) and not all(own := [creatures.called(one[1]).lower().split()[-1:] == [furniture.one_of(named)] for one in found]):  # the camel merchant and the camel driver are no camels
        found = [one for one, is_one in zip(found, own) if is_one] or found
    return found or [(one[3], one[1]) for one in folk(files, areas) if (name := creatures.called(one[1]))[:1].isupper() and re.search(rf"(?<![\w'’-]){re.escape(name)}(?![\w'’-])", words)]  # "Berta, a baker" stands there as Berta


TITLES = re.compile(r'(?:who="|\\n)([A-Z][\w\'’ -]*):')  # "Baker: a man in an apron\\nTailor: .."
OF_THEIRS = re.compile(r'who="(?:(?:his|her|their|my|our)\s+(?:[\w-]+\s+){1,2}?(?P<son>[A-Z][\w-]+)|(?P<name>[A-Z][\w\'’-]+):)')


def together(demand, files, areas):
    """Whether those of "a choir of four" or "a noble family" are there, who make_person makes of these words. None if they are no group"""
    parts = members(demand.words) if demand.many else []
    if not parts:
        return None
    exact = demand.many > 1 or len(parts) > 1  # nobody said how many a choir are
    return min((person(demand._replace(words=part, many=demands.number(part, part.split()[-1]) if exact else 2, how=""), files, areas) for part in parts), key=lambda state: (MISSING, WRONG, THERE).index(state[0]))


def person(demand, files, areas):
    if its := together(demand, files, areas):
        return its
    demand = demand._replace(words=nearest.said_plainly(demand.words))
    if re.search(r"\bone$|^another$", demand.words, re.I) and (kind := re.search(r'who="(?:[^":]*:\s*)?(?:an?|another)\s+([\w-]+)', demand.how)):  # "three wolves and a bigger one": a second kind of them
        kinds = {str(one.get("TemplateResRef", "")).lower() for words, one, *_ in folk(files, areas) if re.search(rf"\b{re.escape(kind[1].lower())}", words)}
        return (THERE, "") if len(kinds) > 1 or kinds and demand.words.lower().startswith("another") else (MISSING, f"only one kind of {kind[1]} is there")
    if demand.many > 1 and len(titles := TITLES.findall(demand.how)) >= demand.many:  # "eight stalls, each with somebody behind it": the call says who they are
        lost = [*(collections.Counter(titles) - collections.Counter(creatures.called(one[1]) for one in folk(files, areas))).elements()]
        return (THERE, "") if len(titles) - len(lost) >= demand.many else (MISSING, f"{', '.join(lost)}: nobody there is called so")
    more = re.search(r"\b(?:more|others)$", demand.words, re.I) and re.search(r'who="[\w-]+\s+(?:[\w-]+\s+)??(\w+s|\w*(?:men|women|children|folk))\b', demand.how)  # "ten more", of those who were told before: the call says who that is
    called, good, wrong, left = those(more[1] if more else demand.words, files, areas)
    if demand.many == 0:
        return (WRONG, f"{len(good)} still there") if good else (THERE, "")
    if not called and (name := OF_THEIRS.search(demand.how)):  # "her son Pim": he stands there as Pim, and whose son he is no file tells
        called, good, wrong, left = those(name["son"] or name["name"], files, areas)
    if not called:
        return MISSING, "nobody there is called so"
    if len(good) < demand.many:
        return (WRONG, "; ".join(wrong[:3])) if wrong else (MISSING, f"only {len(good)} of {demand.many}")
    if demand.many == 1 and len(good) > 1 and ONLY_ONE.search(demand.words):
        return WRONG, f"{len(good)} of them are there"
    return THERE, f"no file tells whether they are {' and '.join(left)}" if left else ""


def in_color(fields, name, color, haks):
    """Whether a thing has this color, by its name or by its main dyes. None if it has neither"""
    if re.search(rf"\b{color}", name):
        return True
    dyes = [(field, layer) for field, layer in DYES if field in fields and (layer != "Metal 1" or METAL.search(name))]
    return any(re.search(FAMILY[color], colors.called(colors.seen(layer, haks)[int(fields[field])])) for field, layer in dyes) if dyes else None


def head_words(fields):
    """What is known of the head somebody has: {"beard", "old", "eyepatch"}, or nothing for one whole model"""
    race = next((name for name, number in NUMBERS.items() if number == int(fields.get("Race", 6))), None)
    return faces.words_of(f"p{'f' if int(fields.get('Gender', 0)) else 'm'}{people.LETTER[race]}0", int(fields.get("xAppearance_Head") or fields.get("Appearance_Head") or 0)) if race else ()


def looks_so(words, one, haks):
    """Whether somebody looks as it was said: "a white beard", "red robes", "halberds" -> (True, False or None if nobody can tell, what they have instead)"""
    low, fields, wears = re.sub(r"\b(?:wigs?|(?<!of )(?<!in )(?:braids|plaits|pig ?tails|pony ?tails?|curls|locks|dreadlocks|mane|bun|top ?knot)$)", "hair", words.lower().strip()), one[1], one[2]  # the game has no wig: it is their hair. "Gray braids" are gray hair
    if ride := riding.asked(words):
        table = hakbox.read_table("tailmodel", haks)[0]
        row = int(fields.get("Tail_New", 0) or 0)
        why = riding.unlike(ride, fields, table.rows[row][table.column("LABEL")] if riding.rides(fields) and row < len(table.rows) else "")
        return not why, why
    if re.search(r"\b(?:one|single|blind|missing) eye\b|\bone-eyed\b|\beye ?patch", low):
        if "eye" in growths.on_a_head(fields, haks):  # a patch of ours
            return True, ""
        if int(fields.get("Race", 6)) <= 6 < int(fields.get("Appearance_Type", 6)):  # such as the children of the game
            return False, "a body in one piece, with two eyes"
        has = head_words(fields)
        return ("eyepatch" in has, "a head with two eyes") if has else (None, "")
    if re.search(r"\b(?:scar(?:f|ves)|shawls?|kerchiefs?)$", low) and not re.search(r"\bface scarf$", low):  # a yellow dress is no yellow scarf
        return any(re.search(r"\b(?:scarf|shawl|kerchief)\b", name) for name, _ in wears.values()), "wears none, and the game has none"
    shades = re.findall(rf"\b{demands.SHADES}\b", low)
    if hit := re.search(rf"\b{asked.BODY}\b", low):
        what = hit[0]
        if re.match("wing|tail", what):
            return bool(int(fields.get("Wings_New" if what.startswith("wing") else "Tail_New", 0))), f"no {what}"
        tone = next(iter(sorted((name for name in (colors.SKIN if what == "skin" else colors.HAIR) if name not in shades and re.search(rf"(?<!\w){re.escape(name)}(?!\w)", low)), key=len, reverse=True)), "") if what in ("skin", "hair") else ""
        if tone and not (shades and len(tone.split()) < 2):  # "straw-blond hair", "chestnut hair"
            layer, table = ("Skin", colors.SKIN) if what == "skin" else ("Hair", colors.HAIR)
            row = min(int(fields.get(f"Color_{layer}", 0)), colors.MOST)
            alike = {number for name, number in table.items() if name.split()[-1] == tone.split()[-1]}
            return (True, "") if row in alike else (False, f"{layer.lower()} is {colors.called(colors.seen(layer, haks)[row])}")
        if re.match("skin|hair|beard|m", what) and shades:
            layer = "Skin" if what == "skin" else "Hair"
            row = min(int(fields.get(f"Color_{layer}", 0)), colors.MOST)
            its = colors.called(colors.seen(layer, haks)[row])
            chosen = {(colors.SKIN if layer == "Skin" else colors.HAIR).get(shade) for shade in shades}  # what "red hair" gets is a reddish brown on the game's chart, and nobody's hair is redder
            if row not in chosen and not re.search("|".join(FAMILY[shade] for shade in shades), its):
                return False, f"{layer.lower()} is {its}"
        if re.match("beard|m|bald", what):
            has = head_words(fields)
            return (bool(has & (faces.BEARDS if what != "bald" else {"bald"})), f"a head without {what}" if what != "bald" else "not bald") if has else (None, "")
        return (True, "") if what in ("skin", "hair") and shades else (None, "")
    if hit := re.search(rf"\b{asked.HELD}\b", low):
        kind, held = furniture.one_of(hit[0].split()[-1]), [wears[slot] for slot in (16, 32) if slot in wears]
        base = lambda its: str(wardrobe.base_items(haks).get(int(its.get("BaseItem", -1)), {}).get("label") or "").lower()
        has = [f"{name} {base(its)}" for name, its in held]
        kinds = ("torch", "lantern", "lamp") if kind in ("torch", "lantern", "lamp") else (kind, *([wardrobe.COMMON[kind].lower()] if kind in wardrobe.COMMON else ()))  # the game has no lantern for a hand, and a shepherd's crook is a quarterstaff
        return bool(held) if kind == "weapon" else any(one in text for text in has for one in kinds), f"holds {', '.join(name or 'something' for name, _ in held) or 'nothing'}"
    if on := next((name for name, said in OF_THE_HEAD.items() if re.search(rf"\b(?:{said})\b", low)), None):
        has, race = head_words(fields), next((name for name, number in NUMBERS.items() if number == int(fields.get("Race", 6))), None)
        if on in has:
            return (None, "") if shades else (True, "")  # its color is painted on the head
        body = f"p{'f' if int(fields.get('Gender', 0)) else 'm'}{people.LETTER[race]}0" if race and has else ""
        return (False, f"has no {on} on") if any(on in words for words in faces.table_of(faces.HEADS.get(body, "0 -")).values()) else (None, "")  # no woman's head of the game has a turban
    pattern, slots, called = next((place for place in PLACES if re.search(rf"\b(?:{place[0]})\b", low)), ("", (2, 64), ""))
    has = [wears[slot] for slot in slots if slot in wears]
    if not has and re.search(r"\b(?:hats?|caps?|hoods?)\b", low) and (race := next((name for name, number in NUMBERS.items() if number == int(fields.get("Race", 6))), None)):  # it belongs to the head
        head = faces.words_of(f"p{'f' if int(fields.get('Gender', 0)) else 'm'}{people.LETTER[race]}0", int(fields.get("xAppearance_Head") or fields.get("Appearance_Head") or 0))
        if head & {"hat", "hood"}:
            return True, ""
    if not has and re.search(rf"\b(?:{growths.NOUNS['crown']})\b", low) and "crown" in growths.on_a_head(fields, haks):
        return True, ""  # one of our own sits on a head of its own, for as a helmet it would take the hair away
    if not has:
        return False, "wears none" if pattern else "wears nothing of that color"
    if called and not any(re.search(called, name) for name, _ in has):
        return False, f"wears {has[0][0]}"
    if pattern == PLACES[-1][0] and METAL.search(has[0][0]) and not re.search("clothe?s|clothing|outfit|uniform|leather", low):
        return False, f"wears {has[0][0]}"
    seen = [in_color(its, name, shade, haks) for shade in shades for name, its in has]
    if shades and True not in seen:
        return (None, "") if None in seen else (False, f"{has[0][0]} isn't {' and '.join(shades)}")
    return True, ""


def looks(demand, files, areas):
    haks = tuple(bench.module_haks()) if hasattr(bench, "module_haks") else ()
    everybody = demand.about == "everybody"
    who = [one for one in folk(files, areas) if int(one[1].get("Race", 6)) <= 6] if everybody else those(demand.about, files, areas)[0]
    if not who:
        return MISSING, "nobody is there who could have it"
    spots = asked.somebodies(demand.about, asked.rows())
    many = len(who) if everybody else demands.number(demand.about, spots[-1][1].lower()) if spots else 1
    if part := asked.ONE_OF_THEM.match(demand.words):  # "one of them wears a red cloak"
        many = demands.number(part["who"].split()[0], "x") if not part["who"].lower().startswith("one") else 1
    if asked.IS_ONE.search(demand.words):  # "a nervous old man" of the harbor master
        _, race, sex, fat, left = meant(demand.words)
        wrong = [f"{creatures.called(one[1])} is {' and '.join(why)}" for one in who if (why := unlike(one[1], race, sex, fat, one[0]))]
        return (WRONG, "; ".join(wrong[:3])) if len(wrong) == len(who) else (THERE, f"no file tells whether they are {' and '.join(left)}" if left else "")
    seen = [(looks_so(demand.words, one, haks), creatures.called(one[1])) for one in who]
    if sum(its is True for (its, _), _ in seen) >= min(many, len(who)):  # that somebody is missing altogether is told once, with them
        return THERE, ""
    wrong = [f"{name}: {why}" for (its, why), name in seen if its is False]
    return (WRONG, "; ".join(wrong[:3])) if wrong else None


def checks(demand, files, areas):
    """(state, why), or None for what isn't about people or can't be told from files"""
    return person(demand, files, areas) if demand.kind == "person" else looks(demand, files, areas) if demand.kind == "looks" and demand.about else None
