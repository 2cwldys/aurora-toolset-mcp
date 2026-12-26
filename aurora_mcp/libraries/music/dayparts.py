"""Which words are for the day, for the night and for fights: "by day a merry dance with a fiddle, a quiet lute by night, and war drums in a fight" is three tunes"""
import re

import styles

ENDS = r"\.(?:mp3|wav|bmu|ogg|m4a|wma|flac|aac)"
# what stands in quotes, a whole path, or a name alone, of which only the last word is sure here: see playing.file_in
FILE = re.compile(rf"[\"'](?P<said>[^\"'\n<>|*?]+{ENDS})[\"']|(?<![^\s\"'(,;:])(?P<path>(?:[A-Za-z]:[\\/]|[\\/~]|\.\.?[\\/])[^\"'\n<>|*?]*?{ENDS}|(?P<name>[^\s\"'<>|*?,;:]+{ENDS}))(?=$|[\s,;.\"'])", re.I)
FIRST = re.compile(r"\s*(?:(?:music|tune|song)\s+)?(?:(?:by|at|for the|in the|during the|when it is|in|for|during|when they|if they)\s+)?(day|night|dark|battles?|fights?|combat)(?:\s*time)?(?:\s+music)?\s*:\s*", re.I)  # "night: a quiet lute"
BOTH = re.compile(r"\b(?:by |at )?(?:day and (?:by |at )?night|night and (?:by |at )?day)\b(?! and\b)", re.I)
CUTS = re.compile(r"(\s*[,;\n]\s*(?:(?:and|but|then)\s+)?|\s+(?:and|but)\s+)", re.I)
SAYS, ONLY = ({name: re.compile(rf"\b(?:{words[n]})(?![\w'’-])", re.I) for name, words in styles.WHEN.items()} for n in (0, 1))  # "battle music" stays with its tune, "by night" goes
FILLER = re.compile(r"\A\s*(?:(?:and|but|then|it|there|one|we|you|i|is|are|shall|should|be|hears?|plays?|wants?)\s+)+", re.I)  # "and by night there is a lute"
TAIL = re.compile(r"\s+(?:plays?|sounds?|is played|(?:is|can be) heard)\s*\Z", re.I)  # "by night sad harp music plays"
LABEL = re.compile(r"\s*(?:(?:with|an?|its|their|the|some|own|new)\s+)*(?:music|tunes?|songs?)(?:\s+of (?:its|their) own)?\s*:\s*", re.I)  # "its own music: by day a merry dance"
NOTHING = re.compile(rf"(?:(?:an?|the|some|{styles.MUSIC})\s*)*", re.I)
MORE = re.compile(r"\s*(?:with|without|no|played|for|in|of|like|as|on)\b", re.I)
ANEW = re.compile(r"\s*(?:an?|the|some|something|music)\b", re.I)
KIND, WHO = (re.compile(rf"(?<![\w'’-])(?:{'|'.join(pattern for pattern, *_ in rows)})(?![\w'’-])", re.I) for rows in (styles.STYLES, styles.PLAYERS))


class Part:
    """What stands between two commas. joint: what is before it. times: those that it names. at: whether they are its "only" words, "first", "last" or "within" the others, "" for none"""
    def __init__(self, joint, text):
        self.joint, self.times, self.at, self.words = joint, set(), "", text
        if hit := FIRST.match(text):
            self.times, self.at, self.words = {{"day": "day", "night": "night", "dark": "night"}.get(hit[1].lower(), "battle")}, "first", text[hit.end():]
        elif spans := sorted((*hit.span(), name) for name, pattern in ONLY.items() for hit in pattern.finditer(text)):
            self.times = {name for *_, name in spans}
            for start, end, _ in reversed(spans):
                self.words = f"{self.words[:start].rstrip()} {self.words[end:].lstrip()}".strip()
            said = lambda words: FILLER.sub("", f"{words} ").strip(" .")
            self.at = "only" if not said(self.words) else "first" if not said(text[:spans[0][0]]) else "within" if text[spans[-1][1]:].strip(" .") else "last"
            if self.at != "only" and NOTHING.fullmatch(self.words):  # "music by night": there is no more to say than that
                self.words = text
        if said := {name for name, pattern in SAYS.items() if pattern.search(text)}:
            self.times, self.at = self.times | said, "first"


class Tune:
    """What becomes one tune. whole: nothing more belongs to it, for its time stands behind it"""
    def __init__(self, part):
        self.parts, self.times, self.whole = [part], set(part.times), part.at == "last"

    @property
    def words(self):
        return self.parts[0].words + "".join(part.joint + part.words for part in self.parts[1:])

    def add(self, *parts):
        for part in parts:
            self.parts, self.times, self.whole = [*self.parts, part], self.times | part.times, part.at == "last"

    def takes(self, part):
        """Whether the next words belong to this one, too"""
        if part.at == "first":
            return False
        if not part.at:
            return not self.whole or bool(MORE.match(part.words)) or not (KIND.search(part.words) or WHO.search(part.words) or ANEW.match(part.words))  # "a harp by night, without a pause"
        if self.times:
            return False
        last = self.parts[-1].words
        if not KIND.search(self.words) and not WHO.search(self.words):  # "slow and sad by day"
            return True
        return player(part.words) and bool(len(self.parts) > 1 and player(last) if re.search("[,;]", part.joint) else WHO.search(last))  # "with a fiddle and a drum by day", but not "a dance, a lute by night"


def player(words):
    """Whether they only name who plays"""
    return bool(WHO.search(words)) and not KIND.search(words)


def apart(line):
    """-> [(times, words)], a time is one of styles.WHEN. What stands behind a time belongs to it up to the next one, and a time behind the words to the words before it. A line for one tune stays as it is,
    but for the words that only say when"""
    files = []
    text = FILE.sub(lambda hit: files.append(hit[0]) or f"\0{len(files) - 1}\0", line)  # "Day and Night.mp3" says no time
    text = BOTH.sub("by day and by night", text[label.end():] if (label := LABEL.match(text)) else text)
    pieces = CUTS.split(text)
    parts = [Part(joint, words) for joint, words in zip(["", *pieces[1::2]], pieces[::2])]
    behind = next((one.at == "last" for one in parts if one.at not in ("", "only")), len(parts) > 1 and parts[-1].at == "only")  # whether times stand behind their words here
    tunes, waiting = [], set()
    for part, after in zip(parts, [*parts[1:], None]):
        if waiting:
            part.times, part.at, waiting = part.times | waiting, part.at if part.at == "only" else "first", set()
        if part.at != "only":
            if tunes and tunes[-1].takes(part):
                tunes[-1].add(part)
            else:
                tunes.append(Tune(part))
        elif after and (not tunes or after.at == "only" or not after.at and (not behind or re.search(r"[,;].*\w", part.joint)) or after.at == "first" and not behind):  # "by day and by night a dance"
            waiting = part.times
        elif tunes:  # "a dance, by night"
            tunes[-1].times |= part.times
            tunes[-1].whole = True
        else:
            part.words = ""
            tunes.append(Tune(part))
    named, out = set().union(*(tune.times for tune in tunes)), []
    for tune in tunes:
        if out and not out[-1].times and {"day", "night"} <= named:  # nothing is left for that one: "a dance with a fiddle, a drum by day, a lute by night"
            out[-1].add(*tune.parts)
            out[-1].times |= tune.times
        else:
            out.append(tune)
    return [(tuple(name for name in ("day", "night", "battle") if name in tune.times),
             re.sub("\0(\\d+)\0", lambda hit: files[int(hit[1])], TAIL.sub("", FILLER.sub("", tune.words)) if tune.times else tune.words).strip(" ,.")) for tune in out]
