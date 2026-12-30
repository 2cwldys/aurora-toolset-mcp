"""The words for a face of one's own: "a gaunt face with high cheekbones and thin lips" -> measures for visages.py. One more word is one more entry in WORDS. growths.py makes the head."""
import random
import re
from typing import NamedTuple

from visages import TRAITS, Face, varied


class Word(NamedTuple):
    says: str  # a pattern, small letters, hyphens are blanks
    sets: dict  # {measure of a Face: how much}
    title: str  # "gaunt", or with a noun: "high cheekbones"
    alone: bool = True  # False: it says so of a mood or a whole person, too, and counts only for a face that is described anyway


EYES, NOSE, FACE = r"(?: \w+)? eyes?(?:d)?", r"(?: \w+)? nose[ds]?", r"(?: \w+)? (?:faced?|features)"
WORDS = {
    "realistic": Word(rf"(?:realistic|lifelike|life like|true to life)(?: \w+){{0,2}}? (?:faced?|features|skin)", {}, "realistic"),
    "gaunt": Word(r"gaunt|haggard|bony|emaciated", {"hollow": 1, "soft": -0.4, "wide": -0.5}, "gaunt", False),
    "hollowcheeks": Word(r"(?:hollow|sunken) cheek(?:s|ed)", {"hollow": 1}, "hollow cheeks"),
    "narrow": Word(rf"(?:narrow|thin|slim|slender|lean){FACE}", {"wide": -0.9}, "narrow"),
    "broad": Word(rf"(?:broad|wide){FACE}", {"wide": 0.9}, "broad"),
    "round": Word(rf"round{FACE}|(?:round|full|chubby) cheek(?:s|ed)|(?:chubby|plump|baby|moon){FACE}", {"wide": 0.5, "soft": 1, "hollow": -0.9, "square": -0.1}, "round"),
    "long": Word(rf"long{FACE}", {"long": 1, "lower": 0.4}, "long"),
    "heart": Word(r"heart shaped", {"square": -0.9, "bones": 0.7, "jaw": -0.5}, "heart-shaped"),
    "cheekbones": Word(r"cheek ?bones?", {"bones": 1}, "high cheekbones"),
    "strongjaw": Word(r"(?:strong|square|broad|wide|heavy|massive|lantern|firm)(?: \w+)? jaw(?:s|ed|line)?", {"jaw": 0.7, "square": 0.7}, "a strong jaw"),
    "narrowjaw": Word(r"(?:weak|soft|narrow|small|slim|fine)(?: \w+)? jaw(?:s|ed|line)?", {"jaw": -0.9, "square": -0.3}, "a narrow jaw"),
    "pointedchin": Word(r"(?:pointed|pointy|sharp)(?: \w+)? chin", {"square": -1, "chin": 0.5}, "a pointed chin"),
    "strongchin": Word(r"(?:strong|jutting|big|prominent|broad|square|firm)(?: \w+)? chin", {"chin": 1, "square": 0.5}, "a strong chin"),
    "weakchin": Word(r"(?:weak|receding|small|soft)(?: \w+)? chin", {"chin": -1}, "a weak chin"),
    "deepeyes": Word(r"deep(?:ly)?(?: set)? eye[ds]?|sunken eye[ds]?|hollow eye[ds]?", {"deep": 1, "brow": 0.4}, "deep-set eyes"),
    "bigeyes": Word(rf"(?:big|large|huge|wide|round){EYES}(?! patch)", {"eyes": 1, "open": 0.7}, "big eyes"),
    "smalleyes": Word(rf"(?:small|little|tiny|beady){EYES}", {"eyes": -1}, "small eyes"),
    "narroweyes": Word(rf"(?:narrow|narrowed|squinting|hooded|sleepy|tired|half closed){EYES}", {"open": -1}, "narrow eyes"),
    "slantedeyes": Word(rf"(?:slanted|slanting|almond|almond shaped|upturned){EYES}", {"slant": 1}, "slanted eyes"),
    "wideset": Word(r"wide set eyes|eyes (?:set )?far apart", {"apart": 1}, "eyes far apart"),
    "closeset": Word(r"close set eyes|eyes (?:set )?close together", {"apart": -1}, "eyes close together"),
    "fulllips": Word(r"(?:full|fuller|thick|plump|big)(?: \w+)? lip(?:s|ped)", {"lips": 1}, "full lips"),
    "thinlips": Word(r"(?:thin|thinner|narrow)(?: \w+)? lip(?:s|ped)", {"lips": -1}, "thin lips"),
    "widemouth": Word(r"(?:wide|broad|big|large)(?: \w+)? mouth", {"mouth": 1}, "a wide mouth"),
    "smallmouth": Word(r"(?:small|little|tiny)(?: \w+)? mouth", {"mouth": -1}, "a small mouth"),
    "heavybrow": Word(r"(?:heavy|strong|low|jutting|prominent)(?: \w+)? brow(?:s|ed)?|beetle browed", {"brow": 1, "brows": 0.4}, "a heavy brow"),
    "thickbrows": Word(r"(?:bushy|thick)(?: \w+)? (?:eye ?)?brow(?:s|ed)?", {"brows": 1}, "thick eyebrows"),
    "thinbrows": Word(r"(?:thin|fine|plucked)(?: \w+)? (?:eye ?)?brow(?:s|ed)?", {"brows": -0.7}, "thin eyebrows"),
    "highforehead": Word(r"(?:high|tall|big|large)(?: \w+)? forehead", {"forehead": 1}, "a high forehead"),
    "lowforehead": Word(r"(?:low|short|small)(?: \w+)? forehead", {"forehead": -1}, "a low forehead"),
    "slopingforehead": Word(r"(?:sloping|receding|flat)(?: \w+)? forehead", {"slope": 1}, "a sloping forehead"),
    "bignose": Word(rf"(?:big|large|huge|long){NOSE}", {"nose": 1}, "a big nose", False),
    "hookednose": Word(rf"(?:hooked|aquiline|roman|eagle'?s?|hawk'?s?|crooked){NOSE}", {"bridge": 1, "nose": 0.5}, "a hooked nose", False),
    "snubnose": Word(rf"(?:snub|button|upturned|turned up|small|little|short){NOSE}", {"bridge": -1, "nose": -0.8}, "a small, turned-up nose"),
    "broadnose": Word(rf"(?:broad|wide|flat){NOSE}", {"nostrils": 1}, "a broad nose"),
    "narrownose": Word(rf"(?:narrow|thin|slim|fine|straight){NOSE}", {"nostrils": -0.9}, "a narrow nose"),
    "bigears": Word(r"(?:big|large|huge)(?: \w+)? ears?|ears that stand out", {"ears": 1}, "big ears", False),
    "pointedears": Word(r"(?:pointed|pointy|elf|elven|elvish)(?: \w+)? ears?", {"point": 1, "ears": 0.3}, "pointed ears", False),
    "freckles": Word(r"freckle[sd]?", {"freckles": 1}, "freckles"),
    "weathered": Word(r"weathered|weather beaten|rugged|leathery|craggy", {"rough": 1, "age": 0.3, "soft": -0.3}, "weathered", False),
    "chiseled": Word(rf"chisell?ed|(?:sharp|angular|hard|edged){FACE}", {"soft": -1, "square": 0.4, "bones": 0.5}, "sharp-edged", False),
    "delicate": Word(rf"(?:delicate|fine|noble|refined|soft|gentle){FACE}", {"nostrils": -0.5, "jaw": -0.4, "soft": 0.4, "brows": -0.3}, "delicate"),
    "wrinkled": Word(r"wrinkle[sd]?|furrowed|lined", {"age": 1}, "wrinkled", False),
    "stubble": Word(r"stubble|stubbled|unshaven", {"stubble": 0.9}, "stubble", False),
    "makeup": Word(r"make ?up|kohl|painted lips|painted eyelids", {"dark": 1}, "painted lips and eyelids"),
    "smiling": Word(r"smil(?:e|es|ing)|friendly|kind|cheerful|merry|warm|laughing", {"smile": 1, "frown": -0.6}, "friendly", False),
    "grim": Word(r"grim|stern|angry|scowl(?:s|ing)?|frown(?:s|ing)?|sour|fierce|cruel", {"smile": -0.9, "frown": 1, "open": -0.3}, "grim", False),
    "sad": Word(r"sad|mournful|melancholy|weary", {"smile": -0.7, "frown": -1, "open": -0.4}, "sad", False),
    "old": Word(r"old|aged|elderly|ancient|grandmother|grandfather|crone|hag", {"age": 0.9}, "", False),
    "young": Word(r"young|youthful|boyish|girlish", {"age": 0, "rough": 0}, "", False),
    "child": Word(r"(?!)", {"child": 1}, "child's", False),  # nobody says it, growths.py knows who is one
    "childelf": Word(r"(?!)", {"child": 1, "point": 1, "ears": 0.3, "slant": 0.45, "wide": -0.3}, "young elf's", False),
    "childhalfelf": Word(r"(?!)", {"child": 1, "point": 0.5, "slant": 0.25}, "young half-elf's", False),
    "childdwarf": Word(r"(?!)", {"child": 1, "wide": 0.8, "nose": 0.7, "nostrils": 0.7, "brows": 0.5, "freckles": 0.4}, "young dwarf's", False),
    "childgnome": Word(r"(?!)", {"child": 1, "nose": 1.1, "ears": 0.9, "point": 0.5, "eyes": 0.3}, "young gnome's", False),
    "childorc": Word(r"(?!)", {"child": 1, "wide": 0.5, "brow": 0.5, "nostrils": 1, "mouth": 0.7, "jaw": 0.5, "point": 0.6, "brows": 0.4}, "young half-orc's", False),
    "childhalfling": Word(r"(?!)", {"child": 1, "wide": 0.35, "ears": 0.4, "point": 0.5, "smile": 0.3}, "young halfling's", False),
}
CHILD_OF = {"Human": "child", "Elf": "childelf", "Half-Elf": "childhalfelf", "Dwarf": "childdwarf", "Gnome": "childgnome", "Half-Orc": "childorc", "Halfling": "childhalfling"}  # all have the head of a small body, so its words tell of whom it is
# Each measure by itself, for whoever wants to say how much: {measure of a Face: (its name, what it is at one end, at the other, the part of the face, words for it)}. In percent, 0 is in the middle
MEASURES = {
    "wide": ("width of the head", "narrow", "broad", "Head", r"head width|face width|width"), "long": ("length of the face", "short", "long", "Head", r"head length|face length|length"),
    "soft": ("roundness", "bony", "soft", "Head", r"roundness|softness"), "age": ("age", "young", "old", "Head", r"age"),
    "forehead": ("forehead", "low", "high", "Head", r"forehead"), "slope": ("slope of the forehead", "upright", "sloping", "Head", r"forehead slope|slope"),
    "eyes": ("size of the eyes", "small", "big", "Eyes", r"eye size|eyes"), "open": ("opening of the eyes", "narrow", "wide open", "Eyes", r"eye opening|eyelids"),
    "apart": ("distance of the eyes", "close together", "far apart", "Eyes", r"eye distance"), "slant": ("slant of the eyes", "hanging", "slanted up", "Eyes", r"eye slant|slant"),
    "deep": ("depth of the eyes", "shallow", "deep-set", "Eyes", r"eye depth"), "brow": ("ridge of the brow", "flat", "heavy", "Eyes", r"brow ridge|brow"),
    "brows": ("eyebrows", "thin", "bushy", "Eyes", r"eyebrows|brows"), "frown": ("tilt of the eyebrows", "worried", "frowning", "Eyes", r"brow tilt|frown"),
    "nose": ("length of the nose", "short", "long", "Nose", r"nose length|nose"), "bridge": ("bridge of the nose", "turned up", "hooked", "Nose", r"nose bridge|bridge"),
    "nostrils": ("width of the nose", "narrow", "broad", "Nose", r"nose width|nostrils"), "muzzle": ("snout", "none", "a muzzle", "Nose", r"snout|muzzle"),
    "mouth": ("width of the mouth", "small", "wide", "Mouth", r"mouth width|mouth"), "lips": ("lips", "thin", "full", "Mouth", r"lips"), "smile": ("corners of the mouth", "down", "up", "Mouth", r"mouth corners|smile"),
    "jaw": ("jaw", "narrow", "wide", "Jaw and cheeks", r"jaw width|jaw"), "square": ("shape of the chin", "pointed", "square", "Jaw and cheeks", r"chin shape"),
    "chin": ("chin", "receding", "jutting", "Jaw and cheeks", r"chin"), "lower": ("height of the chin", "short", "long", "Jaw and cheeks", r"chin height"),
    "bones": ("cheekbones", "flat", "high", "Jaw and cheeks", r"cheek ?bones"), "hollow": ("cheeks", "full", "hollow", "Jaw and cheeks", r"cheeks"),
    "ears": ("size of the ears", "small", "big", "Ears", r"ear size|ears"), "point": ("tips of the ears", "round", "pointed", "Ears", r"ear tips?"),
    "freckles": ("freckles", "none", "many", "Skin", r"freckles"), "rough": ("weathered skin", "smooth", "weathered", "Skin", r"roughness|weathering"),
    "stubble": ("stubble", "shaven", "three days", "Skin", r"stubble"), "dark": ("painted eyes and lips", "none", "strong", "Skin", r"make ?up"),
}
ONLY_MORE = {"age", "freckles", "rough", "stubble", "dark", "point", "muzzle"}  # these begin at nothing: 0 is none of it
EXACT = re.compile(r"([a-z]+)=(-?\d+)")                                          # as it stands among the words of a head: "gaunt jaw=70"
AMOUNT = r"(?: \w+)?? ?(?:=|at|of|to|by)? ?([+-]?\d{1,3}) ?(?:%|percent)"        # "jaw +70%", "a nose of -30 percent"
NUMBER = r"\bface (?:number|no\.?|nr\.?) ?(\d{1,3})\b"
MOST = 120                                                                       # percent. Beyond that no face holds together
OTHER = r"(?:own|new|another|different|unique|other)(?: \w+)? face|face of (?:his|her|its|their|\w+) own|face (?:that )?(?:nobody|no one)(?: \w+){0,3} seen|face like (?:nobody|no one)"  # another one, whatever it is like
SPLIT = r"\s*[,;.:]\s*|\s+(?:and|with|but|wearing|who)\s+"
# what is usual for a people. The rest differs from one to the other
PEOPLES = {"h": {}, "e": {"slant": 0.5, "bones": 0.5, "square": -0.5, "jaw": -0.3, "point": 1, "ears": 0.2, "wide": -0.3, "nostrils": -0.4}, "d": {"nose": 0.5, "nostrils": 0.8, "brow": 0.5, "wide": 0.7, "jaw": 0.3, "deep": 0.3, "rough": 0.3},
           "o": {"brow": 0.9, "jaw": 0.6, "square": 0.5, "nostrils": 1.0, "nose": -0.2, "slope": 0.7, "muzzle": 0.2, "soft": -0.4, "point": 0.4, "deep": 0.4}, "g": {"nose": 0.9, "ears": 0.5, "eyes": 0.4, "forehead": 0.4, "point": 0.3, "wide": 0.2},
           "a": {"eyes": 0.3, "soft": 0.4, "wide": 0.3, "ears": 0.3, "point": 0.4, "nose": -0.2}}
# One remembers somebody as "the gaunt one with the hawk's nose". Chance alone, measure for measure, makes people who all look like cousins: so each of them is one of these first, and differs from them then
SORTS = ({"wide": -0.7, "hollow": 0.9, "bones": 0.7, "nose": 0.6, "bridge": 0.9, "lips": -0.7, "deep": 0.6, "soft": -0.4},
         {"wide": 0.5, "soft": 0.6, "hollow": -0.5, "nose": -0.6, "bridge": -0.8, "lips": 0.5, "eyes": 0.4, "brows": -0.3},
         {"forehead": -0.8, "brow": 0.9, "deep": 0.8, "brows": 0.9, "jaw": 0.2, "apart": -0.5, "nostrils": 0.6, "square": 0.2},
         {"long": 0.9, "lower": 0.6, "nose": 0.8, "wide": -0.5, "mouth": -0.5, "forehead": 0.5, "slant": -0.5, "hollow": 0.3},
         {"apart": 0.8, "nose": -0.8, "bridge": -1.0, "mouth": 0.7, "lips": 0.4, "open": 0.5, "eyes": 0.6, "smile": 0.3, "brows": -0.3},
         {"chin": 0.9, "lower": 0.5, "square": 0.5, "bridge": 0.3, "soft": -0.9, "bones": 0.8, "jaw": 0.1, "lips": -0.2},
         {"forehead": 1.0, "slope": 0.6, "chin": -0.9, "nose": 0.6, "brows": -0.6, "eyes": -0.4, "jaw": -0.5, "lower": -0.4},
         {"square": -0.9, "bones": 1.0, "jaw": -0.7, "slant": 0.7, "eyes": 0.5, "lips": 0.7, "nostrils": -0.6, "hollow": 0.3},
         {"mouth": 0.9, "lips": 1.0, "nostrils": 1.0, "wide": 0.5, "bridge": -0.3, "soft": 0.3, "apart": 0.3, "brows": 0.4},
         {"slant": -0.8, "open": -0.8, "frown": -0.7, "smile": -0.3, "nose": 0.7, "ears": 0.7, "soft": 0.4, "lower": 0.3},
         {"wide": 0.7, "long": -0.8, "lower": -0.6, "jaw": 0.3, "nose": -0.3, "nostrils": 0.7, "eyes": -0.6, "frown": 0.6, "brows": 0.6},
         {"wide": -0.8, "long": -0.3, "eyes": 0.8, "open": 0.5, "nose": -0.3, "nostrils": -0.7, "mouth": -0.7, "chin": 0.3, "square": -0.5, "ears": 0.5})
# And children: what differs in them is small, and none of it is a bone
CHILDREN = ({"wide": 0.5, "nose": -0.3, "smile": 0.6}, {"wide": -0.4, "eyes": 0.35, "freckles": 0.7, "bridge": -0.8}, {"apart": 0.5, "mouth": 0.6, "smile": 0.7, "ears": 0.6},
            {"slant": 0.5, "lips": 0.4, "square": -0.6, "brows": -0.3}, {"wide": 0.3, "ears": 0.9, "brows": 0.5, "nostrils": 0.4, "open": 0.3}, {"eyes": 0.5, "open": 0.4, "lips": 0.5, "nose": -0.6, "mouth": -0.3})
NO_CHILD = {"brow": -0.2, "jaw": 0.1, "hollow": -0.4, "bones": 0.1, "slope": 0.0, "deep": 0.0, "chin": 0.1, "long": 0.2, "lower": 0.1, "nose": 0.2, "bridge": 0.1, "square": 0.0, "frown": -0.1, "age": 0.0, "rough": 0.0, "stubble": 0.0, "dark": 0.0}  # no more than that, whatever is said
GENTLE = {"jaw", "brow", "square", "nose", "nostrils", "chin", "slope", "frown", "deep"}  # a woman has less of these


def sort_of(body, seed):
    """Which of SORTS somebody is: twelve in a row are twelve sorts"""
    return SORTS[(seed * 5 + 7 * (body[1] == "f") + 3 * [*PEOPLES].index(body[2] if body[2] in PEOPLES else "h")) % len(SORTS)]


def measures(words):
    out = {}
    for key in words.split():
        for name, much in WORDS[key].sets.items() if key in WORDS else ():
            out[name] = out.get(name, 0) + much
    return out | {hit[1]: int(hit[2]) / 100 for key in words.split() if (hit := EXACT.fullmatch(key)) and hit[1] in MEASURES}  # who says how much means just that


def number_for(words, body, taken):
    """The seed for a new face: whoever is called gaunt is no sort with round cheeks. Chosen once and kept with the head, so that other lips later don't make another person. taken: the numbers of those who are there"""
    asked = measures(words)
    fits = lambda sort: sum(much * asked.get(name, 0) for name, much in sort.items())
    some = sorted((sort for sort in SORTS if fits(sort) > 0.1), key=fits, reverse=True)[:4] or SORTS
    return next(n for n in range(1, len(taken) + 1000) if n not in taken and sort_of(body, n) in some)


def marks(chance, woman):
    """What life leaves in a face, if it isn't said"""
    some = lambda share, low, high: chance.uniform(low, high) if chance.random() < share else 0.0
    its = {"age": some(0.5, 0.15, 0.55), "freckles": some(0.2, 0.4, 0.8), "rough": some(0.25 if woman else 0.5, 0.2, 0.8), "stubble": some(0 if woman else 0.4, 0.4, 0.9), "dark": some(0.35 if woman else 0, 0.4, 0.8)}
    return {name: round(much * (0.6 if woman and name in ("age", "rough") else 1), 2) for name, much in its.items() if much}


CHILDS_HAIR = {"m": ("tousled", "parted", "bob", "tousled", "parted"), "f": ("twin braids", "bob", "fringe", "ponytail", "long", "braid")}  # combed back, a high forehead looks bald
OF_ELVES = {"m": ("parted", "tousled", "ponytail"), "f": ("twin braids", "ponytail", "braid")}  # one shall see their ears
HAIR = {"m": ("cropped", "cropped", "long", "ponytail", "cropped", "wavy"), "f": ("long", "bun", "ponytail", "braid", "wavy", "twin braids"), "o": ("topknot", "mohawk", "cropped", "ponytail"), "e": ("long", "braid", "wavy", "ponytail")}  # without a word


def heard(text):
    """-> (the keys of WORDS as one text, the pieces they were in), or None if nothing is said that only a face of one's own can have. "own": another one than before"""
    pieces = re.split(SPLIT, re.sub(r"-(?!\d)", " ", text.lower()))
    found, used, sure = [], [], False
    for piece in pieces:
        face, whole = re.search(r"\b(?:faced?|features)\b", piece), piece
        exact = [f"{hit[0]}={max(0 if hit[0] in ONLY_MORE else -MOST, min(MOST, int(hit[1])))}" for hit in amounts(piece)]
        if exact:
            piece, sure = re.sub(rf"\w+{AMOUNT}", " ", piece), True
        its = [key for key, word in WORDS.items() if re.search(rf"\b(?:{word.says})\b", piece)]
        if other := re.search(rf"\b(?:{OTHER})\b", piece):
            its.append("own")
        if number := re.search(NUMBER, piece):  # one certain person, whom somebody has seen elsewhere
            its, sure = [*its, f"number={number[1]}"], True
        its += exact
        if not its:
            continue
        sure = sure or bool(other) or any(WORDS[key].alone or face and key != "old" for key in its if key in WORDS)
        found += [key for key in its if key not in found]
        used.append(whole)
    return (" ".join(found), used) if sure else None


def amounts(piece):
    """[(measure, percent)] in "jaw +70%". The longest name counts: "nose width 40%" is not the nose"""
    names = sorted(((says, name) for name, (*_, words) in MEASURES.items() for says in words.split("|")), key=lambda one: -len(one[0]))
    hit = re.search("|".join(rf"\b(?:{says}){AMOUNT}" for says, _ in names), piece)
    return [(names[hit.lastindex - 1][1], hit[hit.lastindex])] if hit else []


def joined(old, new):
    """The words for somebody who has such a face already and gets other lips: -> (words, whether it stays the same person)"""
    new_ones = new.split()
    changed = {name for key in new_ones if key in WORDS for name in WORDS[key].sets}
    exact = {hit[1] for key in new_ones if (hit := EXACT.fullmatch(key))}
    kept = [key for key in old.split() if key.startswith("child") or key in WORDS and key not in new_ones and not changed & set(WORDS[key].sets) or (hit := EXACT.fullmatch(key)) and hit[1] in MEASURES and hit[1] not in changed | exact]
    return " ".join([*kept, *(key for key in new_ones if key != "own")]), "own" not in new_ones


def face_of(words, body, seed):
    """The Face for the keys in words. body: such as "pfe0"; seed: which one of all that look like this"""
    asked, woman, body = measures(words), body[1] == "f", f"{body[:3]}0"  # slim or heavy, it is the same person
    if "child" in asked:
        its = varied(Face(woman=0.45 * woman, **{"soft": 0.8, "hollow": -0.5, "frown": -0.3, "smile": 0.4, "bridge": -0.5} | CHILDREN[seed % len(CHILDREN)]), f"{body} {seed}", 0.2, {name: max(-1.2, min(1.2, much)) for name, much in asked.items()})
        return its._replace(**{name: min(most, getattr(its, name)) for name, most in (NO_CHILD | {name: max(NO_CHILD[name], much) for key in words.split() if key.startswith("child") for name, much in WORDS[key].sets.items() if name in NO_CHILD}).items()})
    usual = ({"woman": 1.0} if woman else {}) | PEOPLES.get(body[2], {})
    for name, much in sort_of(body, seed).items():
        usual[name] = usual.get(name, 0) + much * (0.5 if woman and name in GENTLE else 0.95)
    usual = marks(random.Random(f"marks {body} {seed}"), woman) | {name: max(-1.2, min(1.2, much)) for name, much in usual.items()}
    return varied(Face(**usual), f"{body} {seed}", 0.4, {name: max(-1.2, min(1.2, much)) for name, much in asked.items()})


def hair_for(body, seed, child=""):
    """A hairstyle for whom nothing is said about it, for such a head has none of its own. child: its word of CHILD_OF"""
    some = (OF_ELVES if child.endswith("elf") else CHILDS_HAIR)[body[1]] if child else HAIR.get(body[2]) or HAIR[body[1]]
    return some[(seed * 7 + 3) % len(some)]


def told_of(words):
    """"a gaunt face of its own with thin lips" """
    its = [WORDS[key].title for key in words.split() if key in WORDS and WORDS[key].title]
    nouns = [one for key, one in ((key, WORDS[key].title) for key in words.split() if key in WORDS) if re.match(r"an? ", one) or key[-1] == "s" and one != "gaunt" or key in ("stubble", "makeup", "wideset", "closeset")]
    how = [one for one in its if one not in nouns]
    nouns += [f"{MEASURES[hit[1]][0]} {int(hit[2]):+} %" for key in words.split() if (hit := EXACT.fullmatch(key)) and hit[1] in MEASURES]
    return f"a {', '.join([*how, ''])[:-2] + ' ' if how else ''}face of its own" + (f" with {', '.join(nouns[:-1])}{' and ' if nouns[1:] else ''}{nouns[-1]}" if nouns else "")
