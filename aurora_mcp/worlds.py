"""The world of a module: what its user said about its kind and theme, how its areas shall be, about light, looks, people, monsters and level, and what never belongs there. That is its palette. The tools
take from it what a wish leaves open, so that the tenth house still belongs to the first, and whoever goes on next week, Claude or a local model, knows it as well.

It is a text file for each module, workspace/worlds/NAME.txt, one line for each thing, which the user may change by hand. Engine: a library asks now(name of the area) for the lines that matter to it, and
says with took(line, for what) what it used. What the user says about one thing always counts more than what stands here."""
import os
import re
from pathlib import Path
from typing import NamedTuple

import allowed
from moods import COLORS
from naming import singular

PARTS = {  # part: what it is taken for
    "kind": "the tileset of new areas, and how things are meant",
    "areas": "the tileset, size and ground of new areas",
    "light": "light, weather and sounds of new areas",
    "looks": "furniture, and what things are made of",
    "people": "who lives there, what they wear and how they talk",
    "monsters": "who is hostile there",
    "level": "how strong they are, and what can be found",
    "never": "what doesn't belong there: a tool says so if a wish has it",
}
CALLED = {"kind": r"kinds?|themes?|worlds?|settings?|genres?|stories|story|moods?|ideas?", "areas": r"areas?|lands?|maps?|places?|geography", "light": r"lights?|lighting|weather|climate|sky|sounds?|music|atmosphere",
          "looks": r"looks?|styles?|colou?rs?|materials?|buildings?|architecture|furniture", "people": r"people|folk|npcs?|races?|inhabitants|clothes|clothing|characters|speech|language|dialogues?|dialogs?",
          "monsters": r"monsters?|enem(?:y|ies)|creatures|foes|encounters?", "level": r"levels?|loot|magic|difficulty|party|treasures?", "never": r"never|not|no|nothing|avoid|without|forbidden"}
PERSON = r"wears?|wearing|dress(?:es|ed)?|clothes|clothing|uniforms?|speaks?|talks?|says?|carr(?:y|ies)|greets?|names?|named"
SOMEBODY = (r"people|persons?|folk|villagers?|townsfolk|citizens?|inhabitants|nobles?|guards?|soldiers?|knights?|servants?|kings?|queens?|priests?|merchants?|peasants?|farmers?|sailors?|children|halflings?|"
            r"dwar(?:f|ves)|el(?:f|ves)|humans?|gnomes?|everybody|everyone")
# How a line without a part finds its own: the first that fits
SORTED = (("never", r"^(?:no|never|without|nothing|avoid|none|don'?t|do not|not)\b"),
          ("kind", rf"^(?!.*\b(?:{PERSON})\b).*\b(?:worlds?|kingdoms?|empires?|realms?|setting|theme|campaign|(?:dark|middle|golden|stone|bronze|iron|ice) ages?|era|fantasy|horror|gothic|steampunk|fairy ?tales?|mythic\w*|medieval|vikings?|"
                   r"nordic|norse|oriental|arabian|pirates?|post-?apocal\w*|grim\w*|gritty|whimsical|epic|mystery|mysteries|spooky|creepy|eerie|cheerful|romantic|comic|after (?:the|a|an) \w+|inspired by|like in)\b"),
          ("people", rf"\b(?:{PERSON})\b|^(?:(?:all|most|the|our|my) )*(?:\w+ )?(?:{SOMEBODY})\b"),
          ("level", r"\blevels?\b|\bparty\b|\bplayers?\b|\bloot\b|\btreasures?\b|\brewards?\b|\bmagic(?:al)? items?\b|\b(?:low|high|rare|much|little) magic\b|\bdifficult\w*|\bchallenging\b"),
          ("monsters", r"\b(?:monsters?|enem(?:y|ies)|foes|hostile|roam\w*|lurk\w*|haunt\w*|attack\w*|undead|bandits?)\b"),
          ("looks", r"\b(?:colou?r(?:s|ed)?|materials?|made of|furniture|roofs?|walls|floors?|banners?|carpets?|buildings?|architecture|style|styled|looks?)\b"),
          ("areas", r"\b(?:areas?|maps?|roads?|paths?|rivers?|lakes?|trees?|forests?|woods|mountains?|hills?|villages?|towns?|cit(?:y|ies)|winding)\b"),
          ("looks", r"\b(?:stone|wood|wooden|oak|pine|iron|steel|gold|golden|silver|marble|bronze|brass|copper|bricks?)\b"),
          ("light", r"\b(?:light|lit|dark|dim|bright|gloomy|fogs?|foggy|mist\w*|nights?|dusk|dawn|twilight|sunset|rain\w*|snow(?:s|ing|storms?)|storm\w*|weather|sky|skies|music|sounds?|sun\w*|moon\w*|candle\w*)\b"),
          ("areas", r"\b(?:caves?|small|large|size)\b"), ("people", rf"\b(?:{SOMEBODY})\b"))
VERB = r"(?:always |usually |mostly |often |all |only )?(?:wears?|(?:are |is |be )?(?:always )?dress(?:es|ed)?(?: in)?|come(?:s)? in|speaks?|talks?|says?|carr(?:y|ies)|live(?:s)?|looks?|has|have|are|is)"
SENTENCE = re.compile(rf"^(?:all |every |each |most |the |our |my |its? )*(?P<who>[\w' -]{{2,40}}?) (?:(?:shall|should|must|will|always|usually|mostly) )*(?P<does>{VERB})\b\s*(?P<what>.+)$", re.I)
ALIKE = ("wear", "dress", "come"), ("are", "is", "be"), ("have", "has"), ("speak", "talk", "say"), ("carr",), ("live",), ("look",)
EVERYBODY = re.compile(r"^(?:people|persons?|folk|everybody|everyone|all|they|inhabitants?|citizens?|npcs?|characters?)$", re.I)
# What a wish for one thing begins with. It isn't for the whole world
ORDER = re.compile(r"^(?:please )?(?:make|build|create|add|put|place|open|write|furnish|give)\b(?! (?:everything|everybody|everyone|all|every|each)\b)", re.I)
ASIDE = re.compile(r"^(?:(?:please|also|and|remember|note|keep in mind|the user (?:wants|says|likes)|i (?:want|like|would like|'d like)|we (?:want|like)|from now on|in (?:my|our|this|the) (?:world|module|game|campaign|setting)|"
                   r"that|there (?:is|are|shall be|should be)|(?:it|this)(?: is|'s| shall be| should be)|(?:my|our|this|the) (?:world|module|game|campaign|setting|theme|story)(?: (?:is|shall be|should be|has|plays in|takes place in|is set in))?)"
                   r"\b[\s,:]*)+", re.I)
FORGET = re.compile(r"^(?:please )?(?:forget|remove|drop|delete|no longer|not any ?more)\b[\s:,]*(?:about |the line about |that |the )*(.*)$", re.I)
ALL = re.compile(r"^(?:it all|all(?: of it)?|everything|the (?:whole )?palette|the (?:whole )?world)$", re.I)
SMALL = {"a", "an", "the", "of", "in", "on", "and", "or", "with", "to", "for", "is", "are", "be", "it", "its", "that", "this", "any", "all", "every", "only", "always", "there", "at", "by", "from", "but", "as", "very", "some", "shall", "should",
         "no", "not", "never", "without", "nothing", "none", "avoid", "don't", "do", "use", "i", "we", "my", "our", "here"}
# The climate that words speak of, and the word for it that tilesets know. What is special stands first
CLIMATES = (("desert", r"deserts?|dunes?|oasis|oases|sands?|sandy|arabian?|egypt\w*|persian?|bedouins?|arid"), ("frozen", r"frozen|glaciers?|arctic|tundra|eternal (?:ice|winter)|ice ages?"),
            ("tropical", r"jungles?|tropic\w*|pirates?|caribbean|palms?|aztecs?|mayan?"), ("snow", r"snow\w*|winter\w*|wintry|icy|north(?:ern)?|nordic|norse|vikings?|cold(?!-)|frost\w*"))
WITHIN = r"(?:inside|indoors|interiors?|insides|within (?:houses|buildings)|(?:in|of) (?:all )?(?:the )?(?:houses|buildings|rooms|inns|taverns|halls|castles|caves|dungeons)|houses|taverns|caves|dungeons)"
WEATHER = r"fogs?|foggy|mist\w*|rain\w*|snow\w*|storms?|stormy|thunder\w*|lightning|wind\w*|sun\w*|moon\w*|stars?|starry|sky|skies|weather|nights?|days?|dusk|dawn|twilight|noon|clouds?|cloudy|overcast"
CLOTH = r"\b(?:banners?|carpets?|rugs?|cloths?|fabrics?|curtains?|flags?|tapestr(?:y|ies)|sails?|awnings?|cushions?)\b"
# Where a sentence may begin to tell of something else, and what can't be worn, so that it doesn't go on with somebody's clothes
NEXT = re.compile(rf"(,\s+(?:(?:and|but)\s+)?|\s+(?:and|but|while)\s+(?=(?:(?:all|the|our|most)\s+)*(?:\w+\s+)?(?:{SOMEBODY})\s+{VERB}\b))", re.I)
FIXED = r"\b(?:stone|wood|wooden|oak|pine|marble|bricks?|roofs?|walls|floors?|furniture|buildings?|architecture|banners?|carpets?|materials?)\b"
SHADES = {"dark", "light", "bright", "pale", "deep"}
MOST, LONG = 60, 240  # lines in a palette, and characters in one: more is no palette any more


class Line(NamedTuple):
    part: str
    text: str
    region: str = ""  # "" is everywhere, else the areas with this word in their name


class World:
    def __init__(self, name, lines=()):
        self.name, self.lines = name, list(lines)

    def __bool__(self):
        return bool(self.lines)

    def of(self, *parts):
        """The texts of these parts, those of a region first"""
        return [line.text for line in sorted(self.lines, key=lambda line: not line.region) if line.part in parts]

    def at(self, area):
        """What counts in the area with this name: the lines for everywhere, and those of its region"""
        name = " " + re.sub(r"[\W_]+", " ", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", str(area))).lower() + " "
        return World(self.name, [line for line in self.lines if not line.region or any(f" {singular(word)}" in name for word in regions(line.region))])

    def climate(self):
        """"snow", "frozen", "desert", "tropical" or "", as the tilesets call it"""
        for text in self.of("kind", "areas", "light"):
            if hit := climate_of(text):
                return took(text, "the climate", hit)
        return ""

    def light(self, inside):
        """The words for light and weather of a new area, or "". inside: it has a roof"""
        out = []
        for text in self.of("light"):
            within, weather = re.search(rf"\b{WITHIN}\b", text, re.I), re.search(rf"\b(?:{WEATHER})\b", text, re.I)
            if inside and (within or not weather) or not inside and not within:
                out.append(took(text, "the light", re.sub(rf"\b{WITHIN}\b[\s,:]*|\b(?:is|are|has|have|always|mostly|usually)\b(?! (?:night|day))", " ", text, flags=re.I)))
        return " ".join(", ".join(out).split())

    def size(self):
        """How large its areas shall be: "tiny", "small", "large", "huge" or "" """
        for text in self.of("areas"):
            if (hit := re.search(r"\b(tiny|small|little|large|big|wide|huge|vast|giant)\b", text, re.I)) and re.search(r"\b(?:areas?|maps?)\b", text, re.I):
                return took(text, "the size", hit[1].lower())
        return ""

    def style(self, style_of):
        """The style of furniture that its words ask for, or "". style_of: tells it from words, "plain" if they say none. A kingdom alone makes no throne room of each cottage"""
        for part in ("looks", "kind", "people"):
            for text in self.of(part):
                those = SENTENCE.match(text) if part == "people" else None
                if part == "people" and not (those and EVERYBODY.match(those["who"].strip()) and deed(those["does"]) == "are"):
                    continue
                style = style_of(text)
                if style != "plain" and (part == "looks" or style not in ("royal", "rich")):
                    return took(text, "the furniture", style)
        return ""

    def made_of(self, *kinds):
        """[a material for each of these kinds, "wood", "metal", "stone", "polished", "cloth" or "leather", or ""] from the lines about looks: "dark oak, black iron, deep red banners" """
        import paintbox  # with numpy: only when something is made
        have = {}
        for text in self.of("looks"):
            for piece in re.split(r",|;|\band\b|\bwith\b", text.lower()):
                found = paintbox.materials_in(piece)
                color = "" if found else paintbox.only_color(piece)
                for kind, words in [(paintbox.stuff(words).kind, words) for *_, words in found] or [("cloth", f"{color} cloth")] * bool(color and re.search(CLOTH, piece)):
                    have.setdefault(kind, (words, text))
        return [took(have[kind][1], "what it is made of", have[kind][0]) if kind in have else "" for kind in kinds]

    def sentences(self, *parts):
        """[(who or what, "wear", what is said of it, the line)] of the lines that speak of somebody or something: "guards wear black and silver" """
        return [(one["who"].strip(), deed(one["does"]), one["what"].strip(" ."), text) for text in self.of(*parts) if (one := SENTENCE.match(text))]

    def against(self, words):
        """[(what never belongs there, the words of the wish that are it)]. words: the wish"""
        words, out = str(words).lower().replace("_", " "), []
        for text in self.of("never"):
            for thing in re.split(r",|;|\bor\b|\band\b", text):
                if (hits := [re.search(rf"\b{akin(word)}\b", words) for word in contents(thing)]) and all(hits):
                    out.append((text, " ".join(hit[0] for hit in sorted(hits, key=lambda hit: hit.start()))))
        return out

    def written(self):
        """As it stands in the file, and as it is told"""
        out = []
        for region in dict.fromkeys(["", *(line.region for line in self.lines)]):
            those = [f"{line.part}: {line.text}" for part in PARTS for line in self.lines if (line.region, line.part) == (region, part)]
            out += [*([f"[{region}]"] if region and those else []), *those]
        return "\n".join(out)

    def short(self, most=700):
        """The same in few characters, for the beginning of a talk"""
        text = self.written()
        return text if len(text) <= most else text[:most].rsplit("\n", 1)[0] + f"\n... world() tells all {len(self.lines)} lines"


# ---- what is open, and what was taken from it ----------------------------------------------------------------------------------
named = [lambda: ""]  # the server puts in what tells the name of the module that is open
where = [lambda: ""]  # and in which area the work goes on
taken = {}            # {line: [what for]} of the work that goes on, for its answer


def now(area=""):
    """The World of the module that is open, as it counts in the area with this name, or in the one that is worked on. Without a module it is empty, and False"""
    name = named[-1]()
    if not name:
        return World("")
    whole = read(name)
    return whole.at(area or where[-1]()) if any(line.region for line in whole.lines) else whole


def begin(place):
    """A tool begins its work. place(): the area it is for"""
    where[-1] = place
    taken.clear()


def took(line, what, value=None):
    """Notes that this line decided something, so that the answer can say it -> value, or the line"""
    if what not in taken.setdefault(line, []):
        taken[line].append(what)
    return line if value is None else value


def told():
    """What the answer says about that, once -> "" or one line"""
    out = "; ".join(f"{' and '.join(what)} from {line!r}" for line, what in taken.items())
    taken.clear()
    return f"The wish left this open, so it comes from the palette of the user's world: {out}. What a wish says itself counts more." if out else ""


# ---- words --------------------------------------------------------------------------------------------------------------
def contents(text):
    """The words that say something, each as if there were only one of it"""
    return {singular(word) for word in re.findall(r"[a-z][a-z'-]+|\d+", str(text).lower().replace("_", " ")) if word not in SMALL}


def akin(word):
    """A pattern for a word and those made from it: "elf" is also in elven, "magic" in magical"""
    stem = re.escape(word[:-1]) + "[fv]" if word.endswith("f") else re.escape(word[:-1]) + "(?:y|i)" if word.endswith("y") else re.escape(word)
    return rf"{stem}\w{{0,{4 if len(word) > 4 or word.endswith('f') else 2}}}"


def regions(text):
    return [word for word in re.split(r"[\s,]+", re.sub(r"\b(?:the|and|area|areas|of)\b", " ", str(text).lower())) if word]


def deed(verb):
    """ "wear" for "are always dressed in" """
    word = next((w for w in reversed(verb.lower().split()) if w not in ("in", "always")), "")
    return next((those[0] for those in ALIKE if word.startswith(those)), word)


def climate_of(text):
    return next((name for name, words in CLIMATES if re.search(rf"\b(?:{words})\b", str(text), re.I)), "")


def is_color(word):
    return word.lower() in COLORS


def part_of(text):
    return next((part for part, words in SORTED if re.search(words, text, re.I)), "kind")


def about(words):
    """The part that these words are about by themselves, or "" if they only go on with those before them: "afraid of the forest" says nothing about forests"""
    first = re.split(r"\b(?:of|in|with|from|at|by|for|to|after|like|near|below|under|behind)\b", words, flags=re.I)[0]
    return next((part for part, those in SORTED if re.search(those, words if part in ("never", "level") else first, re.I)), "")


def called(text):
    """The part that stands before a colon, or "", and the text without it"""
    named_ = re.match(r"([A-Za-z]+)\s*:\s*(.+)$", text)
    part = next((one for one, words in CALLED.items() if re.fullmatch(words, named_[1], re.I)), "") if named_ else ""
    return part, named_[2] if part else text


def matters(text):
    """A sentence that tells of several things at once, as one text for each: "a cold kingdom, guards wear black and silver, no elves" are three. What only goes on stays with the words before it:
    "guards wear black, silver and red" is one"""
    first, *more = NEXT.split(text)
    out, part, whole, fixed = [first], called(first)[0] or about(first) or part_of(first), bool(SENTENCE.match(first)), bool(called(first)[0])  # of the last one: what it is about, if it is a whole sentence, if the user named its part
    for link, piece in zip(more[::2], more[1::2]):
        said, those, own = called(piece)[0], about(piece), SENTENCE.match(piece)
        own = bool(own) and not re.search(r"\b(?:and|or|but|which|that|who|it|they|he|she)$", own["who"], re.I)  # "tall and has red hair" goes on
        worn = part == "people" and whole and (those == "looks" and not re.search(FIXED, piece, re.I) or all(is_color(word) or word in SHADES for word in contents(piece)))
        listed = part == "never" and those in ("looks", "areas", "monsters")  # "no elves, guns or bright colors"
        if said or ORDER.match(piece) or those == "never" != part or not fixed and (own or those and those != part and not worn and not listed):
            out.append(piece)
            part, whole, fixed = said or those or part_of(piece), own, bool(said)
        else:
            out[-1] += link + piece
    return out


def lines_in(says, region=""):
    """[Line] or what shall be forgotten, a text, for each thing that was said"""
    out, pieces = [], []
    for text in re.split(r"[\n;]+|(?<=[a-z)\"])\.\s+(?=[A-Z])", str(says)):
        text = " ".join(re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", text).split()).strip(" .")
        if not text or text.startswith("#"):
            continue
        if FORGET.match(text):
            pieces.append((region, text))
            continue
        there, text = region, ASIDE.sub("", text) or text
        if (placed := re.match(r"(?:in|at|around) (?:the |our |my )?([\w' -]{3,30}?)[:,] (?=\w)", text, re.I)) and not region and not re.search(r"world|module|game|campaign|setting", placed[1], re.I):  # "in the harbor, roofs are blue"
            there, text = placed[1].lower(), text[placed.end():]
        pieces += [(there, piece) for piece in matters(text)]
    for there, text in pieces:
        if gone := FORGET.match(text):
            out.append(gone[1].strip())
            continue
        part, text = called(ASIDE.sub("", text) or text)
        part = part or part_of(text)
        if part == "never":
            text = re.sub(r"^(?:(?:no|never|without|nothing|avoid|none|don'?t|do not|not)\b\s*)(?:(?:use|any|have|of|with)\b\s*)*", "", text, flags=re.I) or text
            out += [Line(part, one[:LONG], " ".join(str(there).lower().split())) for one in re.split(r",\s*(?:(?:and|or)\s+)?(?:no|never|nor)\s+|,\s*(?:and|or)\s+(?:no\s+)?|,\s+|\s+n?or\s+(?:no\s+)?|\s+and\s+(?:no|never)\s+", text) if one.strip()]
            continue
        out.append(Line(part, text[:LONG], " ".join(str(there).lower().split())))
    return out


def same_matter(one, other):
    """Whether two lines say something else about the same: "guards wear red" and "the guards wear blue" """
    if (one.part, one.region) != (other.part, other.region):
        return False
    if contents(one.text) == contents(other.text):
        return True
    if one.part == "level":
        about = [{word for word in ("level", "loot", "treasure", "magic", "gold") if re.search(rf"\b{word}s?\b", line.text, re.I)} or {"level"} for line in (one, other)]
        return about[0] == about[1]
    first, second = (SENTENCE.match(line.text) for line in (one, other))
    return bool(first and second) and contents(first["who"]) == contents(second["who"]) != set() and deed(first["does"]) == deed(second["does"])


# ---- its file -------------------------------------------------------------------------------------------------------------------
def path_of(name):
    return allowed.WORKSPACE / "worlds" / f"{re.sub(r'[^A-Za-z0-9 _.-]', '_', Path(str(name)).name.removesuffix('.mod').removesuffix('_agent'))}.txt"


def read(name):
    """The World of the module with this name, empty if nobody said anything yet. What was changed by hand is taken as it stands"""
    path, lines, region = path_of(name), [], ""
    try:
        text = path.read_text("utf-8-sig", errors="replace")
    except OSError:
        return World(path.stem)
    for one in text.splitlines():
        one = one.strip()
        if head := re.fullmatch(r"\[(.*)\]", one):
            region = " ".join(head[1].lower().split())
        elif one and not one.startswith("#"):
            word, _, rest = one.partition(":")
            part = next((part for part, words in CALLED.items() if rest.strip() and re.fullmatch(words, word.strip(), re.I)), "")
            lines.append(Line(part or part_of(one), (rest if part else one).strip()[:LONG], region))
    return World(path.stem, lines[:MOST])


def write(world):
    path = path_of(world.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f"{path.name}.{os.getpid()}.partial")
    part.write_text(f"# The world of {path.stem}: tools take from it what a wish leaves open. Change it here by hand, or say it to the agent. One line for each thing.\n"
                    f"# Parts: {', '.join(PARTS)}. Lines below [harbor] only count for areas with that word in their name.\n{world.written()}\n", "utf-8")
    part.replace(path)
    return path


def change(name, says, region=""):
    """Puts what was said into the palette of a module -> (World, [what became of it])"""
    world, out = read(name), []
    said = lines_in(says, region)
    if wrong := [line.text for line in said if isinstance(line, Line) and ORDER.search(line.text)]:
        raise ValueError(f"{wrong[0]!r} is a wish for one thing, not for the whole world. Make it with the tool for it. Here belongs what shall be so everywhere, such as \"guards wear black and silver\". Nothing was kept.")
    for line in said:
        if isinstance(line, str):
            want = contents(line)
            gone = world.lines if ALL.match(line) else [one for one in world.lines if want and want <= contents(f"{one.text} {one.part}") and (not region or one.region == region.lower())]
            if not gone:
                out.append(f"Nothing about {line!r} stood there, so nothing went")
            world.lines, gone = [one for one in world.lines if one not in gone], [*gone]
            out += [f"Gone: {one.part}: {one.text}" for one in gone]
            continue
        for old in [one for one in world.lines if same_matter(one, line)]:
            world.lines.remove(old)
            out += [f"Gone for the new one: {old.part}: {old.text}"] if old.text.lower() != line.text.lower() else []
        world.lines.append(line)
    if len(world.lines) > MOST:
        raise ValueError(f"A palette has {MOST} lines at most, and this would make {len(world.lines)}. Forget some first, or put several into one line. Nothing was kept.")
    kinds = {hit: line.text for line in world.lines if not line.region and line.part in ("kind", "areas") and (hit := climate_of(line.text))}
    if len(kinds) > 1:
        out.append(f"NOTE: {' and '.join(map(repr, kinds.values()))} don't have the same climate. The first one counts. Ask the user, or keep one of them for a region")
    write(world)
    return world, out
