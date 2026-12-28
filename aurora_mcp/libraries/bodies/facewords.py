"""The words for a face of one's own: "a gaunt face with high cheekbones and thin lips" -> measures for visages.py. One more word is one more entry in WORDS. growths.py makes the head."""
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
}
OTHER = r"(?:own|new|another|different|unique|other)(?: \w+)? face|face of (?:his|her|its|their|\w+) own|face (?:that )?(?:nobody|no one)(?: \w+){0,3} seen|face like (?:nobody|no one)"  # another one, whatever it is like
SPLIT = r"\s*[,;.:]\s*|\s+(?:and|with|but|wearing|who)\s+"
# what is usual for a people. The rest differs from one to the other
PEOPLES = {"h": {}, "e": {"slant": 0.5, "bones": 0.5, "square": -0.5, "jaw": -0.3, "point": 1, "ears": 0.2, "wide": -0.3, "nostrils": -0.4}, "d": {"nose": 0.5, "nostrils": 0.8, "brow": 0.5, "wide": 0.7, "jaw": 0.3, "deep": 0.3, "rough": 0.3},
           "o": {"brow": 0.9, "jaw": 0.6, "square": 0.5, "nostrils": 1.0, "nose": -0.2, "slope": 0.7, "muzzle": 0.2, "soft": -0.4, "point": 0.4, "deep": 0.4}, "g": {"nose": 0.9, "ears": 0.5, "eyes": 0.4, "forehead": 0.4, "point": 0.3, "wide": 0.2},
           "a": {"eyes": 0.3, "soft": 0.4, "wide": 0.3, "ears": 0.3, "point": 0.4, "nose": -0.2}}
HAIR = {"m": ("cropped", "cropped", "long", "ponytail", "cropped", "wavy"), "f": ("long", "bun", "ponytail", "braid", "wavy", "twin braids"), "o": ("topknot", "mohawk", "cropped", "ponytail"), "e": ("long", "braid", "wavy", "ponytail")}  # without a word


def heard(text):
    """-> (the keys of WORDS as one text, the pieces they were in), or None if nothing is said that only a face of one's own can have. "own": another one than before"""
    pieces = re.split(SPLIT, text.lower().replace("-", " "))
    found, used, sure = [], [], False
    for piece in pieces:
        face = re.search(r"\b(?:faced?|features)\b", piece)
        its = [key for key, word in WORDS.items() if re.search(rf"\b(?:{word.says})\b", piece)]
        if other := re.search(rf"\b(?:{OTHER})\b", piece):
            its.append("own")
        if not its:
            continue
        sure = sure or bool(other) or any(WORDS[key].alone or face and key != "old" for key in its if key != "own")
        found += [key for key in its if key not in found]
        used.append(piece)
    return (" ".join(found), used) if sure else None


def joined(old, new):
    """The words for somebody who has such a face already and gets other lips: -> (words, whether it stays the same person)"""
    new_ones = new.split()
    changed = {name for key in new_ones if key != "own" for name in WORDS[key].sets}
    kept = [key for key in old.split() if key in WORDS and key not in new_ones and not changed & set(WORDS[key].sets)]
    return " ".join([*kept, *(key for key in new_ones if key != "own")]), "own" not in new_ones


def face_of(words, body, seed):
    """The Face for the keys in words. body: such as "pfe0"; seed: which one of all that look like this"""
    asked, usual = {}, {"woman": 1.0} if body[1] == "f" else {}
    usual |= PEOPLES.get(body[2], {})
    for key in words.split():
        for name, much in WORDS[key].sets.items() if key in WORDS else ():
            asked[name] = asked.get(name, 0) + much
    return varied(Face(**usual), seed, 0.85, {name: max(-1.2, min(1.2, much)) for name, much in asked.items()})


def hair_for(body, seed):
    """A hairstyle for whom nothing is said about it, for such a head has none of its own"""
    some = HAIR.get(body[2]) or HAIR[body[1]]
    return some[(seed * 7 + 3) % len(some)]


def told_of(words):
    """"a gaunt face of its own with thin lips" """
    its = [WORDS[key].title for key in words.split() if key in WORDS and WORDS[key].title]
    nouns = [one for key, one in ((key, WORDS[key].title) for key in words.split() if key in WORDS) if re.match(r"an? ", one) or key[-1] == "s" and one != "gaunt" or key in ("stubble", "makeup", "wideset", "closeset")]
    how = [one for one in its if one not in nouns]
    return f"a {', '.join([*how, ''])[:-2] + ' ' if how else ''}face of its own" + (f" with {', '.join(nouns[:-1])}{' and ' if nouns[1:] else ''}{nouns[-1]}" if nouns else "")
