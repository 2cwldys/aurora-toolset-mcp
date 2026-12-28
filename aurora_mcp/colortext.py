"""Text in color. The game takes <c and three letters and >, up to </c>: the numbers of the three letters are red, green and blue. Nobody can write that by hand, some of those letters break the
text or get lost on the way, and to read it is no better. So everywhere in this server color is written in words, <red>Beware!</red>, <#ff8800>embers</#ff8800> or <emote>*laughs*</emote>, and it
becomes the game's signs when a file is written (gfftree.write, in_script). What the game's signs say is told in words again, see read.

On its way through the tools a color is neither of both but two marks that no letter is like, see marked: "<gold>Hilda</gold>, a smith" is about nobody in golden clothes, and the file is called hilda."""
import codecs
import re

# Light enough for the dark windows of the game: pure blue or a dark green can't be read there. A text as a player sees it, not the color of a thing, that is paintbox.py
NAMED = {"red": (254, 72, 72), "crimson": (224, 48, 72), "orange": (254, 160, 64), "gold": (240, 196, 88), "yellow": (254, 232, 96), "green": (104, 224, 104), "lime": (184, 254, 88),
         "teal": (72, 200, 184), "cyan": (104, 232, 254), "blue": (112, 164, 254), "purple": (184, 128, 254), "lavender": (204, 184, 254), "pink": (254, 164, 208), "brown": (196, 148, 100),
         "bronze": (208, 152, 88), "copper": (224, 136, 96), "silver": (204, 212, 224), "gray": (172, 172, 172), "white": (254, 254, 254), "black": (32, 32, 32)}
# What a text is, and not how it looks: whoever changes one here changes it everywhere
STYLES = {"emote": (212, 188, 254), "whisper": (164, 176, 196), "shout": (254, 176, 88), "thought": (176, 204, 216), "warning": (254, 96, 80), "hint": (152, 216, 254), "quest": (254, 224, 112),
          "place": (160, 224, 176), "person": (254, 208, 152), "item": (244, 204, 104), "magic": (176, 148, 254), "holy": (254, 244, 200), "fire": (254, 136, 56), "ice": (176, 232, 254),
          "poison": (168, 224, 72), "blood": (212, 40, 56)}
ALIKE = {"grey": "gray", "violet": "purple", "golden": "gold", "turquoise": "teal", "aqua": "cyan", "scarlet": "red", "rose": "pink", "amber": "gold"}
KNOWN = {**NAMED, **STYLES, **{other: NAMED[name] for other, name in ALIKE.items()}}
OF_THE_TOOLSET = {"startaction": "#40e040", "startcheck": "#fe4848", "starthighlight": "#5090fe"}  # its own three for a talk: what somebody does, a test of a skill, what matters. All end with </Start>

# The letters no color may have: below 32 they steer, 0, 9, 10, 12 and 13 even end the text. " and \\ end a text in a script, < and > the sign itself. 127, 160 and 173 can't be seen, and five more are no
# letters at all on Windows. 255 is left out as the game's own script does it, x3_inc_string
LOST = {34, 60, 62, 92, 127, 129, 141, 143, 144, 157, 160, 173}
LETTERS = [n for n in range(32, 255) if n not in LOST]
NEAREST = [min(LETTERS, key=lambda one: (abs(one - n), one)) for n in range(256)]

_NAME = "|".join(sorted(KNOWN, key=len, reverse=True))
_VALUE = r"#(?:[0-9a-f]{6}|[0-9a-f]{3})"
_RGB = r"rgb\s*[(=: ]\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*\)?"
OPENS = re.compile(rf"<\s*(?:colou?r\s*[=: ]\s*[\"']?)?(?P<what>{_NAME}|{_VALUE}|{_RGB})[\"']?\s*>", re.I)
CLOSES = re.compile(rf"<\s*/\s*(?:{_NAME}|{_VALUE}|rgb|colou?r)?\s*>", re.I)
SIGN = re.compile(r"<c(.{3})>", re.S)
HALF = re.compile(r"</c>|<c.{3}>|<c(?!lass>)(?P<letters>[^<>]{0,3})>?", re.S)  # also what is left of a sign, but not <class>, which the game fills in
# The marks lie where Unicode leaves room for private use: red and the half of green, then the rest. A sign of others has marks of its own, for its letters stay as they are
FIRST, SECOND, STOP, THEIRS = 0xF0000, 0xF1000, "\U000F2000", 0x3000
ESCAPED = re.compile(r"\\U(000f[0-4][0-9a-f]{3})")  # how Python shows a mark in {words!r}
MARK = re.compile("[\U000F0000-\U000F0FFF][\U000F1000-\U000F1FFF]|[\U000F3000-\U000F3FFF][\U000F4000-\U000F4FFF]")
ANY = re.compile(rf"(?P<opens>{OPENS.pattern.replace('?P<what>', '?P<written>')})|(?P<closes>{CLOSES.pattern})|(?P<sign><c(?P<letters>.{{3}})>)|(?P<end></c>)|(?P<talk><(?P<which>Start(?:Action|Check|Highlight))>)|"
                 rf"(?P<talked></Start>)|(?P<mark>{MARK.pattern})|(?P<stop>{STOP})", re.I | re.S)
TEXT = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"', re.S)  # in a script: remarks first, for there may be a " in one


# ---- all letters of Windows ----------------------------------------------------------------------------------
WHOLE = "cp1252_whole"
_TABLE = "".join(bytes([n]).decode("cp1252", "ignore") or chr(n) for n in range(256))
_BACK = codecs.charmap_build(_TABLE)


def _whole(name):
    """cp1252 with all of its 256 letters. Python knows no letter for five of them and falls over, or writes "?". In colors that others have made they do occur, and the game takes them"""
    if name != WHOLE:
        return None
    return codecs.CodecInfo(lambda text, errors="strict": codecs.charmap_encode(text, errors, _BACK), lambda data, errors="strict": codecs.charmap_decode(data, errors, _TABLE), name=WHOLE)


codecs.register(_whole)


def writable(text):
    """The same text. A ValueError if it has letters that no table and no tileset of the game can hold: they came out as question marks, and the answer showed them whole"""
    if strange := "".join(dict.fromkeys(one for one in text if not one.encode(WHOLE, "ignore"))):
        raise ValueError(f"The game has no letters {', '.join(strange)}, so {text!r} can't be written like that. Nothing was changed.")
    return text


# ---- from words to the game's signs --------------------------------------------------------------------------
def rgb(what):
    """(red, green, blue) of "red", "#f80", "#ff8800", "rgb(255, 136, 0)" or "emote". None if it is no color"""
    what = str(what).strip().lower()
    if what in KNOWN:
        return KNOWN[what]
    if re.fullmatch(_VALUE, what):
        digits = what[1:] if len(what) == 7 else "".join(2 * one for one in what[1:])
        return tuple(int(digits[n:n + 2], 16) for n in (0, 2, 4))
    if re.fullmatch(_RGB, what):
        values = tuple(map(int, re.findall(r"\d+", what)))
        return values if max(values) < 256 else None
    return None


def sign(color):
    """The game's sign that begins this color: each number as the nearest letter that goes through everywhere"""
    return "<c" + "".join(_TABLE[NEAREST[n]] for n in color) + ">"


def marked(color, theirs=False):
    """A color as marks. theirs: its letters stay the same"""
    red, green, blue = color
    more = THEIRS if theirs else 0
    return chr(FIRST + more + (red << 4 | green >> 4)) + chr(SECOND + more + ((green & 15) << 8 | blue))


def of_mark(mark):
    """((red, green, blue), whether its letters stay)"""
    first, second = (ord(letter) & 0xFFF for letter in mark)
    return (first >> 4, (first & 15) << 4 | second >> 8, second & 255), ord(mark[0]) >= FIRST + THEIRS


def within(what):
    """A text, or everything that a tool was given, with each color as marks. What is no color stays, and so does a text without any"""
    if isinstance(what, dict):
        return {name: within(one) for name, one in what.items()}
    if type(what) in (list, tuple):
        return type(what)(map(within, what))
    if not isinstance(what, str) or "<" not in what or not (OPENS.search(what) or SIGN.search(what)):
        return what
    out, held, at = [], 0, 0
    for hit in ANY.finditer(what):
        color = rgb(hit["written"]) if hit["opens"] else tuple(map(number, hit["letters"])) if hit["sign"] else None
        ends = held and (hit["closes"] or hit["end"])
        if color or ends:
            out += [what[at:hit.start()], marked(color, bool(hit["sign"])) if color else STOP]
            at, held = hit.end(), held + (1 if color else -1)
    return "".join(out) + what[at:]


# ---- names -----------------------------------------------------------------------------------------------------
called = {}  # the name as anybody reads it -> the same with its color as marks. The tools only see the first: they look for it, make a file's name of it and find out by it who is a woman
MOST = 500
QUOTED = re.compile(r"\"[^\"]*\"|\u201c[^\u201d]*\u201d")
PIECE = re.compile(f"(?:{MARK.pattern})([^{STOP}]*){STOP}")
PLAIN = re.compile(r"<plain>(.*?)</plain>", re.I | re.S)  # what shall have no color any more


def named(what, by=""):
    """What a tool was given, with each name without its color. That is kept in called and comes back where the name is written, see in_tree. A name is all of "name", and in a sentence what begins with
    a capital letter and isn't said by anybody. -> (what, [the names])"""
    names = []
    if isinstance(what, dict):
        out = {}
        for key, one in what.items():
            out[key], more = named(one, key)
            names += more
        return out, names
    if type(what) in (list, tuple):
        rows = [named(one, by) for one in what]
        return type(what)(one for one, _ in rows), [name for _, more in rows for name in more]
    if isinstance(what, str) and by != "code" and "<" in what:
        what = PLAIN.sub(lambda hit: (called.update({plain(hit[1]).strip(): plain(hit[1]).strip()}), plain(hit[1]))[1], what)
    if not isinstance(what, str) or by not in ("name", "title", "called", "who", "what") or not MARK.search(what):
        return what, names

    def keep(name, colored):
        called.pop(name, None)
        called[name] = colored
        while len(called) > MOST:
            del called[next(iter(called))]
        names.append(name)
        return name
    if by not in ("who", "what"):
        return keep(plain(what).strip(), what.strip()), names
    said = [hit.span() for hit in QUOTED.finditer(what)]
    return PIECE.sub(lambda hit: keep(hit[1], hit[0]) if hit[1][:1].isupper() and not any(a < hit.start() < b for a, b in said) else hit[0], what), names


def colored(name):
    """A name with the color that somebody has given it, or as it is"""
    return called.get(name, name)


def pieces(text):
    """[(a piece of it, its color as (red, green, blue) or None)]: whichever way the color is written. Colors in colors come one after the other, as a reader sees them"""
    out, held, at = [], [], 0
    for hit in ANY.finditer(text):
        color = None
        if hit["opens"]:
            color = rgb(hit["written"])
            if not color:  # rgb(300, 0, 0)
                continue
        elif hit["sign"]:
            color = tuple(map(number, hit["letters"]))
        elif hit["mark"]:
            color = of_mark(hit["mark"])[0]
        elif hit["talk"]:
            color = rgb(OF_THE_TOOLSET[hit["which"].lower()])
        elif not held:  # an end of nothing
            if hit["closes"] == "</>":
                continue
        out.append((text[at:hit.start()], held[-1] if held else None))
        at = hit.end()
        if color:
            held.append(color)
        elif held:
            held.pop()
    out.append((text[at:], held[-1] if held else None))
    return [one for one in out if one[0]]


def number(letter):
    """Which number a letter stands for"""
    return _BACK_OF.get(letter, 63)


_BACK_OF = {letter: n for n, letter in enumerate(_TABLE)}


def is_written(text):
    """Whether there is color in it that isn't in the game's signs yet"""
    return "<" in text and bool(OPENS.search(text)) or not text.isascii() and bool(MARK.search(text))


def written(text):
    """The text as the game wants it. What has no color in words stays as it is, to the letter: also colors that somebody else has made, <CUSTOM100> and <FirstName>"""
    if not is_written(text):
        return text
    out, held, at = [], [], 0  # held: [(how it begins, how it ends)]
    for hit in ANY.finditer(text):
        begins = ends = ""
        if hit["opens"]:
            if not (color := rgb(hit["written"])):
                continue
            begins, ends = sign(color), "</c>"
        elif hit["mark"]:
            color, theirs = of_mark(hit["mark"])
            begins, ends = f"<c{''.join(_TABLE[n] for n in color)}>" if theirs else sign(color), "</c>"
        elif hit["sign"]:
            begins, ends = hit["sign"], "</c>"
        elif hit["talk"]:
            begins, ends = hit["talk"], "</Start>"
        out.append(text[at:hit.start()])
        at = hit.end()
        if begins:  # one color in another: the outer one ends, and begins again after it
            out.append((held[-1][1] if held else "") + begins)
            held.append((begins, ends))
        elif held:
            out.append(held.pop()[1] + (held[-1][0] if held else ""))
        elif not (hit["closes"] or hit["stop"]):  # the end of nothing: of ours it goes, of others it stays
            out.append(hit[0])
    out.append(text[at:] + (held[-1][1] if held else ""))
    whole = "".join(out)
    return re.sub(r"<c[^>]{3}></c>", "", whole, flags=re.S)


def in_script(code):
    """The same in all texts of a script. What else is < there, and what stands in remarks, stays"""
    if not is_written(code):
        return code
    return TEXT.sub(lambda hit: written(hit[0]) if hit[0].startswith('"') else read(hit[0]) if MARK.search(hit[0]) else hit[0], code)


def script_file(code):
    """The bytes of a script's file"""
    return in_script(code).encode(WHOLE, "replace")


# ---- and back ------------------------------------------------------------------------------------------------
_NAME_OF = {tuple(NEAREST[n] for n in color): name for name, color in reversed([*NAMED.items(), *STYLES.items()])}


def read(text):
    """The text with its colors in words, as it can be written again: <red>Beware!</red>, or <#a0b4c8>Beware!</#a0b4c8> for a color without a name. A sign of others with letters that we wouldn't
    take stays as it is, so that nothing changes when the text is written once more"""
    text = ESCAPED.sub(lambda hit: chr(int(hit[1], 16)), text)
    if MARK.search(text):
        text = written(text)
    if not SIGN.search(text):
        return text
    held = []

    def told(hit):
        if hit["sign"]:
            color = tuple(map(number, hit["letters"]))
            held.append((_NAME_OF.get(color) or "#%02x%02x%02x" % color) if sign(color) == hit[0] else "")
            return f"<{held[-1]}>" if held[-1] else hit[0]
        if hit["end"] and held and (name := held.pop()):
            return f"</{name}>"
        return hit[0]
    return ANY.sub(told, text)


def plain(text):
    """Only the words, for a file's name, for a search and for whoever reads it aloud. What stands in a file goes through title()"""
    return "".join(piece for piece, _ in pieces(text)) if "<" in text or MARK.search(text) else text


def same(wanted, there):
    """Whether what stands in a file is what was asked for, in whichever way each of the two says its colors"""
    return wanted == there or isinstance(wanted, str) and isinstance(there, str) and written(wanted) == written(there)


def own_words(value):
    """The text that a field of a file has of its own, or "": the English one if somebody wrote it in several languages, else the first. value: the field, in the game's own form. Its keys are numbered as in the
    game, English is 0, male, and 1, female"""
    entries = value.entries
    return next((text for key, text in entries.items() if len(entries) > 1 and text and int(getattr(key, "lang", 1)) == 0), "") or next(filter(None, entries.values()), "")


def title(value, otherwise=""):
    """What something in a file is called, without its color: for whoever looks for it, compares it or makes a file's name of it. value: its field, in the game's own form"""
    return plain(own_words(value)) or otherwise


def shown(what):
    """The same for the preview page, in a text or in all texts of a scene: <#ff4848>Beware!</>, which previewer/page/colored.js puts in color"""
    if isinstance(what, str):
        what = colored(what)
        if "<" not in what and not MARK.search(what) or len(told := pieces(what)) == 1 and told[0] == (what, None):
            return what
        return "".join(piece if color is None else "<#%02x%02x%02x>%s</>" % (*color, piece) for piece, color in told)
    if isinstance(what, dict):
        return {name: shown(one) for name, one in what.items()}
    return [*map(shown, what)] if isinstance(what, (list, tuple)) else what


def colorless(text):
    """The same without its colors, but with what else the toolset has for a talk: <StartAction>[Bows]</Start> is no color to who reads it aloud"""
    if "<" not in text and not MARK.search(text):
        return text
    return ANY.sub(lambda hit: hit[0] if hit["talk"] or hit["talked"] or hit["opens"] and not rgb(hit["written"]) else "", text)


def kept(new, old):
    """A thing is made again under the name it has, and nobody says a word about its color: then it keeps that. new, old: the fields of its file. -> whether anything was changed"""
    found = False
    for name in ("Name", "LocName", "LocalizedName", "FirstName", "LastName"):
        mine, before = (one.get(name) for one in (new, old))
        if not hasattr(mine, "entries") or not hasattr(before, "entries") or not (called_now := title(mine)) or called_now in called or called_now != title(before):
            continue
        for language, text in mine.entries.items():
            if text == called_now and SIGN.search(was := next(iter(before.entries.values()))):
                mine.entries[language], found = was, True
    return found


# ---- signs that are broken -----------------------------------------------------------------------------------
def healed(text):
    """The same with whole signs only: a color that never ends gets its end, one that lacks its > gets that, and what is left of a sign with fewer than three letters goes, and its end with it.
    Words in brackets, <coughs>, are no sign, unless there is an end that belongs to them. An end too many stays"""
    if "<c" not in text:
        return text
    spare = text.count("</c>") > len(SIGN.findall(text))
    out, held, at = [], [], 0  # held: for each sign that is open whether it stays
    for hit in HALF.finditer(text):
        sign, letters = hit[0], hit["letters"]
        if sign == "</c>":
            sign = sign if not held or held.pop() else ""
        elif letters is None:
            held.append(True)
        elif spare or any(not 31 < ord(letter) < 127 for letter in letters) or text.endswith("<c") and hit.end() == len(text):
            held.append(len(letters) == 3 and hit.end() < len(text))
            sign = f"<c{letters}>" if held[-1] else ""
        out += text[at:hit.start()], sign
        at = hit.end()
    return "".join(out) + text[at:] + "</c>" * sum(held)


def halves(fields):
    """{(a field, its language): the text as it should be}, where a sign of a color is broken or never ends. fields: one part of a file of the game's"""
    texts = {(name, language): text for name, value in fields.items() if hasattr(value, "entries") for language, text in value.entries.items()}
    out = {place: right for place, text in texts.items() if (right := healed(text)) != text}
    for place in [("FirstName", language) for name, language in out if name == "FirstName"]:  # it may end in the last name
        both = f"{texts[place]} {texts.get(('LastName', place[1]), '')}"
        if healed(both) == both:
            del out[place]
    return out


# ---- in a whole file -----------------------------------------------------------------------------------------
def in_tree(value):
    """The same in all texts of a file of the game's. value: what nwn.gff has read, and it is changed. -> whether there was any"""
    from nwn import gff
    found = False
    if isinstance(value, gff.CExoLocString):
        for language, text in value.entries.items():
            text = colored(text)
            if is_written(text):
                value.entries[language], found = written(text), True
    elif isinstance(value, (list, tuple)):
        for one in value:
            found |= in_tree(one)
    elif isinstance(value, dict):
        first, last = (one.entries if isinstance(one := value.get(name), gff.CExoLocString) else {} for name in ("FirstName", "LastName"))
        for language in first:  # "<gold>Hilda Ironbrow</gold>" stands in two fields
            if last.get(language) and (both := PIECE.fullmatch(called.get(f"{first[language]} {last[language]}", ""))):
                begins = both[0][:2]
                first[language], last[language] = f"{begins}{first[language]}{STOP}", f"{begins}{last[language]}{STOP}"
        for name, one in value.items():
            if type(one) is gff.CExoString:
                if is_written(one):  # a tag is what scripts and doors look for
                    value[name], found = gff.CExoString(plain(one) if name == "Tag" else written(one)), True
            elif isinstance(one, (gff.CExoLocString, dict, list)):
                found |= in_tree(one)
    return found
