"""What something is called: its title in a sentence, a short name for its files, and whether it is something new or what is there already"""
import re

import colortext

MATERIAL = re.compile(r"(?<![\w'’-])(?:stone|rock|crystal|hay|straw|log|coal|bone|ice)\s*$", re.I)
NO_NOUN = (r"(?:with|without|and|or|of|in|on|at|by|to|for|from|under|over|above|before|behind|beside|between|near|next|around|along|against|through|across|inside|outside|nearby|there|here|then|now|that|which|who|where|as|is|are|was|were|has|had|have"
           r"|stands?|stood|lies?|lay|hangs?|hung|leans?|floats?|rests?|sits?|sat|fell|rolled|big|large|small|high|tall|deep|wide|long|broad|thick|heavy|full|half|upright|alone|again|too|also|[a-z]+(?:ly|ed|ing))\b")
A_NOUN = re.compile(rf"\s*(?P<noun>(?!{NO_NOUN})[a-z][a-z'’-]*[a-z])(?=\s*(?:[.,;:!?)\n]|$)|\s+(?:{NO_NOUN}|[a-z]+s\b))", re.I)
ONE_OF_IT = re.compile(r"(?:^|[^\w'’-])(?:an?|one|another|each|every|this|that)\s+(?:[\w'’-]+\s+){0,3}$", re.I)


def made_of_it(text, start, end):
    """Where the thing ends that is made of what stands at this place, or loaded with it: "a black stone obelisk" of "a black stone". 0 if the stone itself is meant: "a stone lies there", "a stone marks the grave" """
    if not MATERIAL.search(text[start:end]) or not (hit := A_NOUN.match(text, end)) or not text[end - 1:end + 1].count(" "):
        return 0
    does = re.search(r"(?<!s)s$", hit["noun"]) and ONE_OF_IT.search(text[:MATERIAL.search(text[:end]).start()])  # one stone "marks", and some stone "benches" stand
    return 0 if does else hit.end("noun")


def lines_of(what):
    """[(name or "", sentence)] of a text with one thing in each line, or with semicolons between them. "Old Chest: a mossy oak chest" gives it a name"""
    out = []
    for line in re.split(r"[\n;]+", str(what)):
        line, name = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", line).strip(), ""
        if (named := re.match(r"[\"“']?([^:\"“”]{2,40}?)[\"”']?\s*:\s+(\S.{2,})$", line)) and not re.search(r"^an? |^i |\b(says?|reads?|saying|reading|words?|text|with)$", named[1], re.I):
            name, line = named[1], named[2]
        elif named := re.search(r",?\s*(?:(?:that|which) is |it is |it's )?\b(?:called|named)\s+(?:it\s+)?(?:[\"“']([^\"“”]+?)[\"”']|((?:the )?[^,.;]+?))\s*(?=[,.;!]|$)", line, re.I):
            name, line = named[1] or named[2], (line[:named.start()] + line[named.end():]).strip(" ,.")
        if line:
            out.append((name.strip(), line))
    return out


def code_of(title, most=13):
    """A short file name: black_metal_box is too long, so metal_box"""
    bits = [re.sub(r"[^a-z0-9]", "", w) for w in colortext.plain(title).lower().split()]
    bits = [w for w in bits if w and w not in ("the", "a", "an", "of", "and", "with")] or ["thing"]
    while len("_".join(bits)) > most and len(bits) > 1 and not bits[1][0].isdigit():
        bits = bits[1:]
    if bits[0][0].isdigit():
        bits.insert(0, "my")
    if len(whole := "_".join(bits)) <= most:
        return whole if len(whole) > 1 else whole + "_1"
    while sum(map(len, bits)) > most:
        longest = max(range(len(bits)), key=lambda n: (len(bits[n]), -n))
        bits[longest] = bits[longest][:-1]
        bits = [w for w in bits if w]
    return "".join(bits)


def named(title, sentence, given, there, names, coded=code_of):
    """(its code, its title): a name somebody gave, or the same sentence again, means the same thing; everything else gets a name of its own"""
    if given:
        if same := next((code for code, (old, _) in there.items() if old.lower() == title.lower()), None):
            return same, title
    elif same := next((code for code, (_, before) in there.items() if before.strip().lower() == sentence.lower()), None):
        return same, there[same][0]
    taken, first, n = {old.lower() for old, _ in there.values()}, title, 1
    while title.lower() in taken:
        n += 1
        title = f"{first} {n}"
    base, n = coded(title), 1
    code = base
    while code in there or any(f"{code}{more}.{ending}" in names for more in ("", "_1") for ending in ("mdl", "utp", "uti", "utc", "uts", "tga", "dds", "pwk", "wav")):
        n += 1
        code = f"{base[:13 - len(str(n))]}{n}"
    return code, title


# ---- how many ------------------------------------------------------------------------------------------------
def with_more(sentence, material="", more=()):
    """A sentence with what was given beside it, each where it is understood: the material right behind the thing itself, since at the end it would belong to whatever was named last. "a longsword with blue runes" and black steel:
    "a longsword of black steel with blue runes", and no runes of black steel"""
    name, said = re.match(r"\s*([^:]{2,60}:\s+)?(.*)$", sentence, re.S).groups(default="")
    head, *rest = re.split(r"(?=\s*[,;.]|\s(?:with|of|in|made|that|which|and|on|from|whose|has|have|having|covered|carved|engraved|featuring)\b)", f" {said}", maxsplit=1)
    return " ".join(f"{name}{head.strip()}{material and f' of {material}'}{''.join(rest)}{''.join(f' with {one}' for one in more if one)}".split())


MANY = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "some": 3, "several": 4, "pair of": 2, "a pair of": 2, "the": 1}
MORE = MANY | {"seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "a dozen": 12, "a couple of": 2, "a few": 3, "a group of": 4, "a stack of": 1, "a pile of": 1}
ONE = r"m\b|cm\b|ft\b|x\b|by\b|%|met(?:er|re)|foot|feet|inch|times\b|(?:legged|poster|handed|sided|headed|armed|stor(?:e?y|ied)|wheeled|step|seat|door|drawer|panel|part|piece|pronged|tier|level|crossed|colou?red|tone)"


def singular(words):
    """"guards" is a guard, "thieves" a thief, "benches" a bench, "zombies" a zombie"""
    for many, one in ((r"(child)ren$", r"\1"), (r"\b(m|l)ice$", r"\1ouse"), (r"(g)eese$", r"\1oose"), (r"(m)en$", r"\1an"), (r"(kni|wi)ves$", r"\1fe"), (r"(thie|shea|loa|[eo]l|hal|cal|dwar|scar|whar|hoo|\blea)ves$", r"\1f"), (r"(sta)ves$", r"\1ff"), (r"(ss|\wch|sh|[^a\W]x)es$", r"\1"),
                      (r"(zomb|pix|gen|aer|brown|cook)ies$", r"\1ie"), (r"([^aeiou\W])ies$", r"\1y"), (r"([^s\W])s$", r"\1")):
        if re.search(many, words, re.I):
            return re.sub(many, one, words, flags=re.I)
    return words


def each_of(title, many):
    """Each of several "Oak Chairs" is an Oak Chair"""
    return " ".join([*title.split()[:-1], singular(title.split()[-1])]) if many > 1 and title.strip() else title


def how_many(sentence, whole=lambda sentence: False):
    """(how many copies, the words about one of them) of "two oak barrels". A "three legged stool" is one, and so are "three candles on a table" and "a pair of boots".
    whole(sentence): whether it is one thing with others on it, from whoever knows such things"""
    names = "|".join(sorted(MORE, key=len, reverse=True))
    found = re.match(rf"\s*(?:(?:please |now |then )?(?:make|build|place|put|add|create|set|give|i want|i need) (?:me |us |down |up )?)?({names}|\d{{1,2}})\s+(?!{ONE})(.+)$", sentence, re.I | re.S)
    if not found or whole(sentence):
        return 1, sentence
    count, rest = found[1].lower(), found[2]
    many = int(count) if count.isdigit() else MORE[count]
    head = re.split(r"\b(?:with|of|on|in|that|which|and|for|from|made)\b|[,.;]", rest.lower())[0]
    if many < 2 or many > 40 or "pair" in count and re.search(r"boots|shoes|gloves|glasses|scissors|scales|tongs|bellows|trousers|pants|stocks|shears", head) \
            or count in ("some", "several", "a few", "a couple of", "a group of") and not re.search(r"(?:[^s'\s]s|men|people|mice|sheep|oxen|geese)\s*$", head):
        return 1, sentence
    return many, rest
