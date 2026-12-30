"""Conversations: read as small models and people write them, saved in one go as the toolset saves them, compared, and made from what somebody says in a sentence:
"a guard who says 'Halt!'"."""
import base64
import hashlib
import io
import re
from typing import NamedTuple

from nwn import gff

import colortext
import gfftree
from creatures import text
from meant import file_name
from module_check import load_gff, packed

TALK = {"text", "replies", "if", "if_values", "do", "do_values", "animation", "quest", "quest_entry", "sound"}
# what models write instead
ALSO = {**dict.fromkeys(("say", "says", "said", "line", "speech", "npc", "npc_text", "player", "player_text", "message", "content", "dialogue", "dialog"), "text"),
        **dict.fromkeys(("answers", "answer", "options", "choices", "responses", "response", "reply", "children", "next", "then", "follow_up", "player_replies", "npc_reply"), "replies"),
        **dict.fromkeys(("condition", "conditions", "when"), "if"), **dict.fromkeys(("action", "actions", "script"), "do"), "gesture": "animation"}
WHO = ("speaker", "who", "role", "from")
PLAYER = re.compile(r"\W*(?:the )?(?:player\w*|pc|you|user|hero|adventurer)\W*", re.I)
# The numbers behind the toolset's names for gestures, read from a conversation that it saved, and a few words for the same
ANIMATIONS = {"": 0, "default": 0, "noanimation": 88, "taunt": 28, "greeting": 29, "listen": 30, "worship": 33, "salute": 34, "bow": 35, "steal": 37, "talknormal": 38, "talkpleading": 39, "talkforceful": 40,
              "talklaughing": 41, "victory1": 44, "victory2": 45, "victory3": 46, "lookfar": 48, "drink": 70, "read": 71}
ANIMATIONS |= {word: ANIMATIONS[same] for word, same in (("none", "noanimation"), ("greet", "greeting"), ("wave", "greeting"), ("pray", "worship"), ("bows", "bow"), ("talk", "talknormal"), ("plead", "talkpleading"),
                                                         ("beg", "talkpleading"), ("forceful", "talkforceful"), ("angry", "talkforceful"), ("laugh", "talklaughing"), ("laughing", "talklaughing"), ("cheer", "victory1"))}
SOUND = re.compile(r"\w{1,16}", re.A)  # the name of a file in the game
ENDS = "nw_walk_wp"  # what the toolset sets for the end: they go on with their way


# ---- reading ------------------------------------------------------------------------------------
def line_of(line, depth=0):
    """A line of a conversation as it should be, or what is wrong with it"""
    line = {"text": line} if isinstance(line, str) else {ALSO.get(str(key).lower(), str(key).lower()): value for key, value in dict(line).items() if str(key).lower() not in WHO}
    who = "player" if depth % 2 else "NPC"
    if unknown := set(line) - TALK:
        raise ValueError(f"A line has {', '.join(sorted(TALK))}, not {', '.join(sorted(unknown))}. Nothing was written.")
    line["text"] = " ".join(str(line.get("text") or "").split())
    if not line["text"] and who == "NPC" and not line.get("replies"):
        raise ValueError("An NPC line needs a text. Nothing was written.")
    if "sound" in line:
        line["sound"] = str(line["sound"] or "").strip().lower().removesuffix(".wav")
        if line["sound"] and not SOUND.fullmatch(line["sound"]):
            raise ValueError(f"{line['sound']!r} can't be the sound of a line: it is the name of a .wav, up to 16 letters, digits and _. Nothing was written.")
    replies = line.get("replies") or []
    line["replies"] = [line_of(reply, depth + 1) for reply in ([replies] if isinstance(replies, (str, dict)) else replies)]
    return line


def in_turn(lines):
    """[{"speaker": "King", "text": ..}, {"speaker": "Player", "text": ..}], one after the other: each line follows on the one before it"""
    if not all(isinstance(line, dict) and next((line[key] for key in line if str(key).lower() in WHO), None) for line in lines) or len(lines) < 2:
        return lines
    is_player = [bool(PLAYER.fullmatch(str(next(line[key] for key in line if str(key).lower() in WHO)))) for line in lines]
    if True not in is_player:
        return lines
    out, last = [], {True: None, False: None}  # the last line of the player, and of the NPC
    for line, player in zip(lines, is_player):
        line = {**line}
        key = next((key for key in line if ALSO.get(str(key).lower(), str(key).lower()) == "replies"), "replies")
        line["replies"] = [line.pop(key)] if isinstance(line.get(key), (str, dict)) else list(line.pop(key, None) or [])
        before = last[not player]
        (before["replies"] if before else out).append(line if before or not player else {"text": "", "replies": [line]})
        last[player] = line
        if not player:
            last[True] = None  # what the player says now answers this one
    return out


def understood(lines):
    """-> (the lines as they shall be saved, [what to say about them])"""
    lines = [lines] if isinstance(lines, (str, dict)) else list(lines or ())
    lines = [line_of(line) for line in in_turn(lines)]
    if not lines:
        raise ValueError("Give at least one line")
    out, told = [], []
    for n, line in enumerate(lines):  # the first one without a condition is always said, so none after it would ever be heard
        before = out[-1] if out and not out[-1].get("if") else None
        if before is None:
            out.append(line)
            continue
        ends = [reply for reply in before["replies"] if not reply["replies"]]
        if before["replies"] and not ends:
            ends = [{"text": "Go on.", "replies": []}]
            before["replies"] += ends
        for reply in ends:
            reply["replies"] = [line]
        if not ends:
            before["replies"] = [{"text": "", "replies": [line]}]
        out[-1:] = [before]
        told = ["Only the first line without a condition is ever said at the start, so the others follow on it"]
        # the next one goes on from this line
        rest, tail = lines[n + 1:], line
        for later in rest:
            ends = [reply for reply in tail["replies"] if not reply["replies"]] or [{"text": "" if not tail["replies"] else "Go on.", "replies": []}]
            tail["replies"] = tail["replies"] or ends
            for reply in ends:
                reply["replies"] = [later]
                if reply not in tail["replies"]:
                    tail["replies"].append(reply)
            tail = later
        break
    return out, told


def every(lines):
    for line in lines:
        yield line
        yield from every(line["replies"])


# ---- what a saved one says -------------------------------------------------------------------------
def lines_in(data):
    """The lines of a saved conversation, in the same form"""
    root = load_gff(data)[0]
    entries, answers = root.get("EntryList", []), root.get("ReplyList", [])

    def values(entry, field):
        return {str(p["Key"]): str(p["Value"]) for p in entry.get(field, [])}

    def read(links, npc, depth):
        out = []
        for link in links:
            line = (entries if npc else answers)[int(link["Index"])]
            out.append({"text": next(iter(line["Text"].entries.values()), ""), "if": str(link.get("Active", "")), "do": str(line.get("Script", "")),
                        "if_values": values(link, "ConditionParams"), "do_values": values(line, "ActionParams"), "quest": str(line.get("Quest", "")), "quest_entry": int(line.get("QuestEntry", 0)), "sound": str(line.get("Sound", "")).lower(), "at": (npc, int(link["Index"])),
                        "replies": [] if int(link.get("IsChild", 0)) or depth > 60 else read(
                            line.get("RepliesList" if npc else "EntriesList", []), not npc, depth + 1)})
        return out
    return read(root.get("StartingList", []), True, 0)


def differs(want, have, where="start"):
    if len(want) != len(have):
        return [f"{len(have)} instead of {len(want)} lines after {where}"]
    out = []
    for a, b in zip(want, have):
        out += [f"{key} of {a['text'][:40]!r} is {b[key]!r}" for key in ("text", "if", "do", "if_values", "do_values")
                if (str(a.get(key) or "").lower() if key in ("if", "do") else {str(k): str(v) for k, v in (a.get(key) or {}).items()}
                    if "_" in key else a[key]) != b[key] and not (key == "text" and colortext.same(a[key], b[key]))]
        out += [f"the sound of {a['text'][:40]!r} is {b['sound']!r}"] if a.get("sound", b["sound"]) != b["sound"] else []
        out += [f"{a['text'][:40]!r} has no journal entry"] if a.get("quest") and not b["quest"] else []
        out += [f"the journal entry of {a['text'][:40]!r} is {b['quest']} {b['quest_entry']}"] if a.get("quest") and b["quest"] and (a["quest"], int(a["quest_entry"])) != (b["quest"], b["quest_entry"]) else []
        out += differs(a["replies"], b["replies"], repr(a["text"][:40]))
    return out


# ---- how it sounds ----------------------------------------------------------------------------------
class Said(NamedTuple):
    number: int  # among the lines of the NPC
    speaker: str  # the tag of who says it, "" for whoever has this conversation
    text: str
    sound: str  # the .wav that is played with it, without its ending
    note: str  # its comment, which only the makers of the module see


def said_in(data):
    """All that others than the player say in a saved conversation"""
    return [Said(n, str(line.get("Speaker") or ""), next(iter(line["Text"].entries.values()), "") if "Text" in line else "", str(line.get("Sound") or "").lower(), str(line.get("Comment") or ""))
            for n, line in enumerate(load_gff(data)[0].get("EntryList", ()))]


def sounding(data, sounds, notes=None):
    """The same conversation with other sounds, and nothing else in it is touched. sounds: {the number of a line of the NPC: the name of a .wav, or "" for none}, notes: {its number: its comment}"""
    fields, kind = load_gff(data)
    for number, name in sounds.items():
        fields["EntryList"][number]["Sound"] = gff.ResRef(name)
    for number, note in (notes or {}).items():
        fields["EntryList"][number]["Comment"] = gff.CExoString(note)
    return packed(fields, kind)


def sounds_of(lines, data):
    """What sounding() needs for these lines, saved by the toolset in the same order"""
    return {number: want["sound"] for want, have in zip(every(lines), every(lines_in(data))) if want.get("sound") for npc, number in [have["at"]] if npc}


def carried(lines, data):
    """Whoever is written anew keeps the voice: a line that was said in data word for word, and says nothing about its sound, gets the one it had there"""
    had = {}
    for line in every(lines_in(data)):
        if line["sound"]:
            had.setdefault((line["at"][0], line["text"]), line["sound"])

    def keep(some, npc):
        for line in some:
            if "sound" not in line and (sound := had.get((npc, line["text"]))):
                line["sound"] = sound
            keep(line["replies"], not npc)
    keep(lines, True)
    return lines


def sound_name(talk, *what):
    """The name of the .wav for a line of this conversation. what: all that makes it sound as it does, its words, who speaks and how. So the same line has the same name each time, one that was changed
    gets another, and nobody has to remember which of them are done"""
    return f"{talk.lower()[:7]}_{base64.b32encode(hashlib.sha1(repr(what).encode()).digest())[:8].decode().lower()}"


def is_spoken(name, talk):
    """Whether sound_name has given this name: any other belongs to the user, and stays as it is"""
    return bool(re.fullmatch(rf"{re.escape(talk.lower()[:7])}_[a-z2-7]{{8}}", name.lower()))


# ---- writing ---------------------------------------------------------------------------------------
def plain(name):
    return re.sub(r"\W", "", str(name or "")).lower()


def writable(lines):
    """Whether all of it can be written here. A gesture that nobody here knows may still be in the toolset's list"""
    return not strange(lines) and all(isinstance(line.get("quest_entry"), int) for line in every(lines) if line.get("quest"))


def strange(lines):
    """The gestures that nobody here knows"""
    return [str(line["animation"]) for line in every(lines) if plain(line.get("animation")) not in ANIMATIONS]


def written(lines, ends=ENDS):
    """The file, with every field as the toolset writes it. lines: see understood. Their "quest" is the tag of one and their "quest_entry" the number of its entry, see books.entry_of"""
    said, answers = [], []

    def params(values):
        return gff.List([gff.Struct(n, Key=gff.CExoString(str(key)), Value=gff.CExoString(str(value))) for n, (key, value) in enumerate((values or {}).items())])

    def link(n, line, npc):
        return gff.Struct(n, Index=gff.Dword(add(line, npc)), Active=gff.ResRef(str(line.get("if") or "").lower()), ConditionParams=params(line.get("if_values")))

    def add(line, npc):
        """-> its number among the lines of the NPC or among those of the player"""
        rows = said if npc else answers
        number = len(rows)
        entry = gff.Struct(number)
        rows.append(entry)
        if npc:
            entry["Speaker"] = gff.CExoString("")
        entry |= {"Animation": gff.Dword(ANIMATIONS[plain(line.get("animation"))]), "AnimLoop": gff.Byte(1), "Text": text(line["text"]),
                  "Script": gff.ResRef(str(line.get("do") or "").lower()), "ActionParams": params(line.get("do_values")), "Delay": gff.Dword(0xFFFFFFFF), "Comment": gff.CExoString(""),
                  "Sound": gff.ResRef(line.get("sound") or ""), "Quest": gff.CExoString(str(line.get("quest") or "")), **({"QuestEntry": gff.Dword(int(line["quest_entry"]))} if line.get("quest") else {})}
        links = gff.List()
        entry["RepliesList" if npc else "EntriesList"] = links
        for n, reply in enumerate(line["replies"]):
            one = link(n, reply, not npc)
            one["IsChild"] = gff.Byte(0)
            links.append(one)
        return number
    start = gff.List([link(n, line, True) for n, line in enumerate(lines)])
    root = gff.Struct(0xFFFFFFFF, DelayEntry=gff.Dword(0), DelayReply=gff.Dword(0), NumWords=gff.Dword(sum(len(line["text"].split()) for line in every(lines))),
                      EndConversation=gff.ResRef(ends), EndConverAbort=gff.ResRef(ends), PreventZoomIn=gff.Byte(0),
                      EntryList=gff.List(said), ReplyList=gff.List(answers), StartingList=start)
    out = io.BytesIO()
    gfftree.write(out, root, b"DLG ")
    return out.getvalue()


# ---- from a sentence -----------------------------------------------------------------------------------
QUOTED = r"\"([^\"]+)\"|“([^”“]+)[”“]|„([^“”]+)[“”]|«([^»]+)»|(?<![\w])['‘]((?:[^'’‘\n]|(?<=\w)['’](?=\w))+)['’](?!\w)"
HEAR = r"(?:to )?(?:you|me|us|him|her|them|players?|the players?|everybody|everyone|all|visitors?|strangers?|guests?|passers-?by|customers?|anybody|anyone)"
VERBS = r"(?:say(?:s|ing)?|said|asks?|asking|shout(?:s|ing)?|yell(?:s|ing)?|whisper(?:s|ing)?|mutter(?:s|ing)?|mumbl(?:es?|ing)|greet(?:s|ing)?|cr(?:y|ies|ying)(?: out)?|sing(?:s|ing)?|tell(?:s|ing)?|answer(?:s|ing)?"\
        r"|call(?:s|ing)?(?: out)?|announc(?:es?|ing)|exclaim(?:s|ing)?|growl(?:s|ing)?|grunt(?:s|ing)?|repl(?:y|ies|ying)|speak(?:s|ing)?|talk(?:s|ing)?|bark(?:s|ing)?|warn(?:s|ing)?|offer(?:s|ing)?|declar(?:es?|ing))"
SPEAKS = re.compile(rf"[\s,]*(?:\b(?:and|who|that|which|he|she|it|they|always|often|only|just|then|with the words)\s+)*\b(?:{VERBS}|with the words)\b(?:\s+{HEAR})?(?:\s+(?:with|that|when\s+\w+\s+\w+))?\s*[:,]?\s*"
                    rf"((?:{QUOTED})(?:\s*(?:,\s*(?:and|or|then)?|and|or|then)?\s*(?:{QUOTED}))*)", re.I)
GREETS = r"(?:hello|hi|hey|welcome|greetings|good (?:day|morning|evening|night|afternoon)|halt|stop|goodbye|farewell|go away|well met|thank you|thanks|yes|no|ahoy|hail)"
BARE = re.compile(rf"[\s,]*(?:\b(?:and|who|that|which|he|she|it|they|always|often|only|just)\s+)*\b(?:(?:say(?:s|ing)?|shout(?:s|ing)?|yell(?:s|ing)?|whisper(?:s|ing)?|mutter(?:s|ing)?)\s+({GREETS}\b(?:\s+(?:there|friends?|strangers?|travell?ers?|sir|my \w+"
                  rf"|everybody|everyone|all|again|and welcome))*)(?:\s+{HEAR})?|say(?:s|ing)?\s+(?:that\s+)?((?!nothing\b|something\b|a word\b|no\b|so\b|it\b|(?:to|at|for|in|on|with|about|by|of|from)\b)[^,;.\"“”]+))", re.I)
FIRST = 0xE000  # these stand for what was said, while the rest of the sentence is read
MARK = r"[\ue000-\uf8ff]"  # no file and no page can hold one, so whoever keeps words of a sentence gets it without them, see apart


def spoken(sentence, said):
    """The sentence with a mark in place of what somebody says in it, so that "says 'Come in, a bed is by the fire'" isn't read as a place or a thing. said: the list that gets it"""
    def mark(hit, texts, at):
        said.append(texts)
        one = re.search(r"\b(?:he|she)\b", hit.string[hit.start():hit.start(at)], re.I)  # "She says ..." stays, for that is all there is to know that Bess is a woman
        joint = "" if not one or hit.string[:hit.start()].rstrip()[-1:] in ("", ".", ";", "!", "?", "\n") else ","
        return f"{joint} {one[0].lower() + ' ' if one else ''}{chr(FIRST + len(said) - 1)} "
    out = SPEAKS.sub(lambda hit: mark(hit, [whole(next(filter(None, one))) for one in re.findall(QUOTED, hit[1])], 1), str(sentence))
    return out if out != sentence else BARE.sub(lambda hit: mark(hit, [whole(hit[1] or hit[2], bool(hit[1]))], 1 if hit[1] else 2), out, count=1)


def quiet(text):
    """The same text, as long as before, in which nothing that is said ends a sentence or a part of one: "shouts 'Halt! Who goes there?' and waits" """
    return re.sub(QUOTED, lambda hit: hit[0][0] + re.sub(r"[.,;:!?\n]", "_", hit[0][1:-1]) + hit[0][-1], str(text))


def sentence_ends(text):
    """[(start, end)] of what ends a sentence there. Behind "'Halt!'" one ends as well if the next one begins with a capital letter, and there is no sign for it"""
    said = [hit.end() for hit in re.finditer(QUOTED, text) if hit[0][-2] in ".!?" and re.match(r"\s+[A-ZÀ-Þ]|\s*$", text[hit.end():])]
    return sorted([*(hit.span() for hit in re.finditer(r"[.;!?\n]", quiet(text))), *((at, at) for at in said)])


def whole(said, greeting=False):
    """What was said, as a line of its own: "hello" is "Hello!" """
    said = " ".join(str(said).split()).strip(" ,;")
    return said[:1].upper() + said[1:] + ("" if re.search(r"[.!?…*]['\")]?$", said) else "!" if greeting or re.match(rf"{GREETS}\b", said, re.I) and len(said.split()) < 4 else ".")


def apart(sentence):
    """-> (the sentence without the marks, the marks). f"{sentence} {marks}" puts them back: where in it something was said makes no difference"""
    marks = "".join(re.findall(MARK, str(sentence)))
    return re.sub(r"\s+([,.;])", r"\1", re.sub(rf"\s*{MARK}\s*", " ", str(sentence))).strip(" ,") if marks else str(sentence), marks


def taken(sentence, said):
    """-> (the sentence without the marks, what its person says)"""
    rest, marks = apart(sentence)
    return rest if marks else re.sub(r"\s+([,.;])", r"\1", rest).strip(" ,"), [line for mark in marks for line in said[ord(mark) - FIRST]]


def of_words(texts):
    """The lines for what somebody says, one after the other"""
    lines = []
    for one in reversed(texts):
        lines = [{"text": one, "replies": [{"text": "", "replies": lines}] if lines else []}]
    return lines


def whose(texts, talks, files):
    """Which of those who look alike says this. talks: {who: the name of their conversation} -> who says just that or begins with it, else who says nothing yet, else "": whoever says
    something else is somebody else. Without texts the first one"""
    has = {who: lines_in(files[f"{name}.dlg"]) for who, name in talks.items() if texts and f"{name}.dlg" in files}
    says = [who for who, lines in has.items() if begins(texts, lines)]
    return next(iter([*says, *(who for who in talks if who not in has)]), "")


def begins(texts, lines):
    """Whether somebody with these lines says that already, also if more comes behind it"""
    return not differs(of_words(texts), lines) or bool(texts and lines) and lines[0]["text"] == texts[0] and len(texts) == 1


def at_work(talk):
    """Whether something happens in a conversation, or it asks for something: a quest, a shop, a script"""
    return any(line["if"] or line["do"] or line["quest"] or at_work(line["replies"]) for line in talk)


def said_first(texts, data):
    """The same conversation, whose greeting begins with these words now, and nothing else of it is touched. None if it has no greeting that anybody hears"""
    root, kind = load_gff(data)
    link = next((one for one in reversed(root.get("StartingList", ())) if not str(one.get("Active", ""))), None)
    if link is None:
        return None
    line, out = root["EntryList"][int(link["Index"])], io.BytesIO()
    was, words = next(iter(line["Text"].entries.values()), ""), " ".join(texts)
    if words not in was:
        line["Text"], line["Sound"] = text(f"{words} {was}".strip()), gff.ResRef("")
    gfftree.write(out, root, kind)
    return out.getvalue()


def file_for(title, texts, files, now="", shared=False):
    """The conversation of somebody who says this -> (its name, {file name: bytes}, empty if it is there like that). now: the one they have, which is written anew if it only
    held such lines and nobody else has it (shared); any other stays as it is, and stays theirs if it begins with these words. One with a quest or a shop in it is never lost: they say this first in it"""
    lines, now = of_words(texts), now.lower()
    has = lambda name: lines_in(files[f"{name}.dlg"])
    plain_talk = lambda talk: all(not reply["text"] and not reply["do"] and plain_talk(reply["replies"]) for line in talk for reply in line["replies"]) and not any(line["if"] or line["do"] for line in talk) and len(talk) == 1
    wanted = file_name(title)
    for name in dict.fromkeys((now, wanted)):
        if f"{name}.dlg" in files and (begins(texts, has(name)) if name == now else not differs(lines, has(name))):
            return name, {}
    if f"{now}.dlg" in files and at_work(has(now)) and (data := said_first(texts, files[f"{now}.dlg"])):
        name = file_name(title, {name[:-4] for name in files if name.endswith(".dlg")}) if shared else now
        return name, {} if data == files.get(f"{name}.dlg") else {f"{name}.dlg": data}
    name = now if f"{now}.dlg" in files and not shared and plain_talk(has(now)) else file_name(title, {name[:-4] for name in files if name.endswith(".dlg")})
    return name, {f"{name}.dlg": written(carried(lines, files[f"{name}.dlg"]) if f"{name}.dlg" in files else lines)}
