"""What something is called: its title in a sentence, a short name for its files, and whether it is something new or what is there already"""
import re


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
    bits = [re.sub(r"[^a-z0-9]", "", w) for w in title.lower().split()]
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
