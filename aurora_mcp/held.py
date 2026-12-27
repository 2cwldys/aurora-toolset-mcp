"""The user's word holds, whatever an agent makes of it. Engine.

After the stop key nothing goes on until the user themself has said how: go on, something else, or the last step back. And with "yes: button" in settings.txt only their own click makes anything.
Their own word is a button or a line on the preview page, the question that their program shows them (elicitation), tell.cmd, and what the program of a local agent sends along because they typed it.
What an agent says that they said counts as long as "yes: chat" stands there, but never if it comes sooner than anybody can read and answer. This holds against an agent that is in a hurry or
misunderstands. It is no wall against a program that attacks: whoever may write any file here can change settings.txt as well."""
import contextlib
import json
import os
import re
import shutil
import threading
import time
from pathlib import Path
from typing import Literal, NamedTuple

from pydantic import BaseModel, Field

import settings
import turns

SHOWN = 5  # steps that are named if several go back at once
STILL = {"resume", "guide", "look_up"}  # what may be called while everything is stopped: it only reads
SOON = {"stop": 6.0, "yes": 4.0}  # seconds in which nobody has read what an agent told them, thought about it, answered, and been read by the agent. Tests and trials set it to nothing
TRIES = 3  # so often an agent may bring words too soon. After that only the user's own click counts for this question
WAITS = 50  # seconds that a tool waits for a click. Some programs give a tool a minute
PAUSE = 240  # seconds: so long a click counts for work by hand that goes on
WORK = 900  # and no longer than this in all: after that it is another wish, or one that nobody looks at any more
UNTOLD = 60, 300  # seconds: the same two where the user's program doesn't tell what they wish, as Claude's. There another wish may begin at any moment
LATE = 20  # seconds: a program that waited so long for resume may have given up, and then its answer went to nobody
DAY = 86400  # seconds: so long a stop waits for its answer, also if the program that heard it has ended meanwhile
AGO = 600  # seconds: whoever begins so long after a stop is likely a new talk, and the user has said in it what they want before anybody heard of the stop
ANSWERS = {"on": "Go on", "back": "Take the last step back", "other": "Something else"}
FREE = {"resume", "fast_mode", "mobile_mode", "look", "list_controls", "wait", "scroll", "move_camera", "fit_view", "calibrate_view", "read_script", "read_lists", "read_form", "read_table",
        "read_choices", "save_preview", "clear_previews", "start_recording", "stop_recording", "save_module", "verify_script", "verify_custom_content", "list_custom_content", "check_haks",
        "preview", "model_for_blender", "save_skill", "world", "prefer", "save_note"}  # they change nothing of what the user has made. A tool that nobody sorted needs a click: see test_held.py
EACH = {"open_module", "close_toolset", "update_original", "triage"}  # what may throw something away or replaces the user's own: each time a click of its own
# What the user's words mean after a stop. Only the beginning of what they say counts, for "the player shall bring it back" and "a curse that the priest can undo" are wishes, and take nothing back
OPENS = re.compile(r"(?:\W*(?:please|no+|nope|stop|wait|hey|hm+|oh|ok(?:ay)?|well|then|now|just|so|but|and|better|rather|actually|sorry|yes|first|i (?:want|would like|'?d like) (?:you )?to|i want(?= (?:it|that|this|everything|all)\b)|"
                   r"(?:can|could|would|will) you|you (?:can|should|must|have to)|let'?s|let us)\b)*\W*", re.I)  # before what they really say
THE_BACK = r"\b(?:the|his|her|its|their|my|your|a|\w+'s) back\b"  # "put a chest in the back" takes nothing back
AWAY = r"\b(?:on|in|at|to|for|with|from|behind|under|by|into|onto|nothing|none)\b"  # neither does "put a saddle on its back"
ELSEWHERE = r" (?:to|into|in|at|on|onto|from|under|behind|with)\b(?! (?:how|what|before|the way|where|as)\b)"  # nor "bring the crate back to the harbor"
BACK = re.compile(rf"(?:(?:take|put|bring|give|turn|roll)\b(?:(?!{THE_BACK}|{AWAY}).){{0,30}}\bback\b(?! ?(?:room|door|wall|yard|row|side)s?\b)(?!{ELSEWHERE})|undo\b|revert\b|reverse (?:it|that|the)\b|"
                  r"(?:(?:go|it|that|this|all|everything) ){0,2}back to (?:how|what|the way) it was\b)", re.I)
THEN = re.compile(r"\b(?:\d{1,2}[:.]\d\d|(?:\d+|an?|half an|some|few|two|three|five|ten|twenty|thirty) (?:seconds?|minutes?|hours?|days?)|yesterday|this morning|o'?clock)\b", re.I)  # that is further back than one step
NO_BACK = re.compile(r"(?:no|not|without|never)(?: an?| any)? (?:undo(?:ing)?|revert(?:ing)?|(?:going|taking) (?:it |that |anything )?back)(?: please)?\W*$", re.I)  # "no undo", but not "no undo it"
WISH = re.compile(r"(?:add|make|build|create|put|place|give|let|change|write|turn|move|set|remove|delete|draw|show|try|use|start|finish|leave|keep|replace|forget|i (?:want|need|would like|'?d like))\b", re.I)
GO = r"(?:go on|continue|carry on|keep going|proceed|resume|go ahead|as before)\b"
ON = re.compile(rf"\s*(?:ok(?:ay)?|yes|yep|sure|fine|please|now|alright|go|carry|keep|just|you|may|can|\W)*\b{GO}(?:\W*(?:please|now|then|thanks|thank you|again|with (?:it|that|this|the rest|everything)|(?:from )?there|"
                r"(?:from )?where you (?:were|stopped)|(?:just )?(?:as|like) (?:before|planned|that|you were)|(?:it(?:'s| is)|that(?:'s| is)|everything is|all is) (?:fine|ok(?:ay)?|good)|all good|good|fine|ok(?:ay)?|yes)\b)*\W*$",
                re.I)  # nothing else may stand behind it: "go on, not the cellar" is another wish
LATER = re.compile(rf"(?:\W*(?:ok(?:ay)?|yes|sure|fine|please|you|may|can|but|only|just|and|then)\b)*\W*{GO}(?:\W*(?:but|only|just|and|please|maybe|perhaps)\b)*\W*(?:when|whenever|once|later|tomorrow|tonight|until|till|after|if|"
                   r"unless|as soon as|soon|not (?:now|yet|before|until|till)|in (?:an?|one|some|two|five|ten|half|\d+)\b|at \d)", re.I)  # they will say when
MOMENT = r"(?:just )?(?:(?:an?|one|some|two|five|ten|\d+) )?(?:moment|minutes?|mins?|seconds?|secs?|hours?|bit|while)"
STAYS = re.compile(rf"(?:(?:no|not|without) (?:undo(?:ing)?|revert(?:ing)?|(?:going|taking) (?:it |that |anything )?back)|no more|no,? (?:thanks|thank you|thx)|no+|nope|nah|not (?:yet|now|sure|so fast)|too fast|slow down|"
                   r"(?:do not|don'?t|never) (?:go on|continue|proceed|resume|move|start|do anything|(?:do|make|build|touch|change) (?:it|that|this|anything|(?:any ?)?more))|do not|don'?t|never|pause|later|cancel|abort|quit|"
                   rf"(?:(?:that|it)(?:'s| is) )?enough|hang on(?: {MOMENT})?|whoa|oops|hey|hello|hi|stop(?: (?:it|that|everything|all of it|all|now|here|there|right there)\b)*|halt|(?:wait|hold (?:on|it))(?: {MOMENT})?|{MOMENT}|brb|afk|"
                   r"be right back|(?:(?:stay|keep|remain)|leave (?:it|that|everything|all)) (?:stopped|there|put|still|quiet)|stand still|do nothing|nothing(?: (?:more|else))?)\b", re.I)  # nothing shall go on. The longer before the shorter
SMALL = re.compile(r"(?:(?:until|till)\b.*|please|yet|again|any ?more|for now|now|first|ok(?:ay)?|just|oh|ugh|sorry|but|and|so|well)\b", re.I)  # what may stand around it


def stays(part):
    """Whether this says only that nothing shall go on, also three times over: "no no no". One piece after another, for one expression for all of it takes minutes for a long line"""
    at, some = 0, False
    while at < len(part):
        hit = STAYS.match(part, at)
        some = some or bool(hit)
        if not (hit := hit or SMALL.match(part, at)):
            return False
        at = hit.end() + (part[hit.end():hit.end() + 1] == " ")
    return some


MINE = re.compile(r"(?:i(?:'m| am| need|'ll| will| have to)\b|let me\b|until\b|till\b|give me\b).*", re.I)  # why, or how long
BUSY = re.compile(r"(?:i(?:'m| am) (?:not (?:sure|done|ready|finished)|looking|thinking|reading|checking|busy|away|coming|still|on the phone)\b|i(?:'ll| will) (?:look|think|check|be|tell|let you|come|read)\b|"
                  r"i (?:need|have|want) to (?:look|think|check|read|go|leave|sleep|eat|ask)\b|i (?:need|want) (?:an? |some |more |a bit more )?(?:break|pause|moment|minute|time)(?: please| first| now)*$|"
                  r"let me (?:look|see|think|check|read|try|ask|finish)\b|i (?:do not|don'?t) know\b|"
                  r"give me (?:an?|one|some|two|five|ten|\d+) ?(?:moment|minutes?|mins?|seconds?|secs?|hours?|bit|break)\b|give me (?:some )?time\b).*", re.I)  # the same, and nothing before it. "I need a cellar" is a wish
ASKS = re.compile(r"(?:what(?! (?:about an?|if)\b)|why(?! (?:not|don'?t)\b)|how(?! about\b)|where|when|who|which|whose|did|do|does|is|are|was|were|has|have|had|tell me|explain|(?:can|could|would|will) you (?:please )?(?:tell|explain|show me (?:what|which|where|how|why)))\b", re.I)
DOES = r"(?:did|do|does|am|is|are|was|were|has|have|had)"
WONDERS = re.compile(rf"(?:(?:what|why|how|where|when|who|which)(?: (?:{DOES}|happened|went|the (?:hell|heck)|on earth|now|next|else)\b.*)?|why(?! (?:not|don'?t)\b)\b.*|who (?:made|put|told|said|built|placed|changed|deleted|removed|wrote|asked)\b.*|how (?:come|much|many|far|long|often|big|large)\b.*|what'?s\b.*|huh|eh|hm+|wtf|"
                     rf"(?:what|which)(?! (?:i|we|you|they|he|she|it)\b)(?: \w+){{1,2}} {DOES}\b.*|"  # "which step was that". "What I want is a mill" is none
                     r"(?:did|have|are|were) you\b.*|(?:tell|show) me (?:what|why|how|where|who|which)\b.*|explain\b.*)", re.I)  # who asks in a hurry leaves the ? out
FINE = re.compile(r"(?:all(?: is|'s)? (?:good|fine|ok(?:ay)?|well|right)|(?:(?:it|that|this|everything|all) )?(?:looks?|is|seems?|was) (?:all )?(?:good|fine|ok(?:ay)?|right|great|nice|perfect)(?: (?:to me|now|so far|like that))*|"
                  r"(?:it|that)'s (?:all )?(?:good|fine|ok(?:ay)?|right|great|nice|perfect)|(?:oh |oops |ah )?sorry|oops|whoops|my (?:mistake|bad|fault)|false alarm|never ?mind|good|great|nice|perfect|cool|lovely|thanks|thank you|yes|yep|ok(?:ay)?|alright|"
                  r"i(?:'ve| have)? (?:looked|checked|seen|saw|read)(?: at)?(?: it| that| everything| all)*|i was wrong|wrong (?:key|keys|button)|(?:that was )?(?:an accident|by accident|a mistake|me)|no (?:problem|worries)|nothing(?: is| was)? wrong)", re.I)  # before "go on", and no wish
REMOVES = re.compile(r"(?:remove|delete|get rid of|throw away) (?:that|it|this|them|all of (?:that|it))(?: again| at once| now)*", re.I)  # with "take it back" behind it. Alone it is a wish
YES = re.compile(r"\W*(?:(?:y|yes|yep|yeah|yup|sure|ok|okay|fine|please|do (?:it|that|so)|right|correct|exactly)\b\W*)+$", re.I)  # to what an agent asked them, and only that agent knows what it was


class Now(BaseModel):
    """What the user's program asks them after a stop"""
    answer: Literal["Go on", "Take the last step back", "Something else"] = Field(title="What now?")
    words: str = Field(default="", title="What shall be different? (if you like)")


class Yes(BaseModel):
    """What it asks them when only their own click counts"""
    answer: Literal["Yes", "No"] = Field(title="May it?")


class Word(NamedTuple):
    """What the user said after a stop"""
    choice: str  # on, back or other. And what is no answer, so everything stays stopped: wait, or ask for a question of theirs
    words: str = ""

    @property
    def ends(self):
        """Whether it says how it goes on"""
        return self.choice in ANSWERS


def only_click():
    """Whether only the user's own click counts as a yes"""
    return settings.of("yes") == "button"


def meant(words):
    """What somebody wants who writes this after a stop -> Word. In doubt it is something else, for the agent to read: nothing is taken back that nobody wanted back, and "wait" lets nothing go on"""
    said = " ".join(str(words).split())
    if not said:  # tags of the preview page can come without a word
        return Word("wait", said)
    if ON.match(said):
        return Word("on", said)
    if LATER.match(said):
        return Word("wait", said)
    parts = [part.strip() for part in re.split(r"[.!?;:]+(?=\s|$)|,|\s[-\u2013\u2014]\s", said) if re.search(r"\w", part)]
    if not parts:  # only "?" or "..."
        return Word("ask" if "?" in said else "wait", said)
    if any(on := [bool(ON.match(part)) for part in parts]) and all(one or FINE.fullmatch(part) for one, part in zip(on, parts)):
        return Word("on", said)
    bare = [part[OPENS.match(part).end():] or part for part in parts]
    waits = [bool(stays(part) or BUSY.fullmatch(part) or OPENS.fullmatch(part)) for part in parts]
    if all(waits[:-1]) and (WONDERS.fullmatch(bare[-1]) or said.rstrip(" !.").endswith("?") and ASKS.match(bare[-1])) or all(one or bool(WONDERS.fullmatch(part)) for one, part in zip(waits, bare)) and not all(waits):
        return Word("ask", said)
    if any(stays(part) or BUSY.fullmatch(part) for part in parts) and all(one or MINE.fullmatch(part) for one, part in zip(waits, parts)):
        return Word("wait", said)
    for part, still in zip(parts, waits) if not THEN.search(said) else ():
        if still or NO_BACK.match(part) or REMOVES.fullmatch(part):
            continue
        part = part[OPENS.match(part).end():]
        if BACK.match(part):
            return Word("back", said)
        if WISH.match(part):  # what comes behind belongs to it: "add a quest: the ring is gone, bring it back"
            break
    return Word("other", said)


def both(old, new, own=True):
    """Somebody has said something, and now something else, before anybody heard the first -> the Word that counts. The more careful one does: who goes on by mistake ruins more than who waits. None: they
    are asked again. own: it is the user's own word. What an agent says that they said changes no button that they pressed, except to more care"""
    if not old or not new:
        one = new or old
        return one if one and one.ends else None
    words = " ".join(dict.fromkeys(filter(None, (old.words, new.words))))
    if not new.ends:  # "wait", or a question: they have thought better of it, whatever it was
        return None if own or old.choice == "on" else old
    if old.choice == "back" and own and new.words and (new.choice == "on" or KEEPS.search(new.words)):  # "no, keep it! I was wrong". A mere button is that of a second page, which still showed the question
        return new
    if "back" in (old.choice, new.choice):
        return Word("back", words)
    return Word("other", words) if "other" in (old.choice, new.choice) else old


KEEPS = re.compile(r"\b(?:keep|leave|stay|stays|never ?mind|i was wrong|my mistake|(?:it|that)(?:'s| is| was) (?:fine|ok(?:ay)?|good|right)|(?:do not|don'?t|not|no need to|no) (?:take|undo|revert|put|go))\b", re.I)  # of what they wanted taken back


class Hurry:
    """Whether the words that an agent brings can be the user's: nobody answers faster than they read. kind: of SOON"""
    def __init__(self, kind):
        self.kind, self.since, self.tries = kind, time.monotonic(), 0

    def heard(self):
        """The agent has only now heard that it has to ask"""
        self.since = time.monotonic()

    @property
    def lost(self):
        """Whether an agent has made up words so often that only a click counts here"""
        return self.tries >= TRIES

    def says(self):
        """The agent brings words of the user -> "" if that can be, or why they don't count"""
        since, need = time.monotonic() - self.since, SOON[self.kind] * (1 + self.tries)  # longer each time, and short enough for somebody who only writes: go on
        if self.lost:
            return f"You brought words {self.tries} times before anybody could have said them. Only the user's own click counts here now."
        if since < need:
            self.tries, self.since = self.tries + 1, time.monotonic()
            return f"That came {since:.1f} seconds after {'you heard of the stop' if self.kind == 'stop' else 'it was shown'}. Nobody reads it, thinks about it and answers in that time."
        return ""


class Stop:
    """Whether the user has stopped everything, and what they said since. home: is called for the folder where it is written down, or None. For a program may end before they have answered, and the next
    one would know nothing of it"""
    def __init__(self, home=None, module=lambda: ""):
        """module: is called for the name of the module that this program has open, "" for none"""
        self.on, self.during, self.word, self.hurry, self.told, self.came = False, "", None, Hurry("stop"), False, threading.Event()
        self.when, self.aside, self.before = 0.0, [], False  # when: of the clock. aside: what they wrote since that says nothing about how it goes on. before: another program heard the key
        self.home, self.kept, self.began, self.looked, self.taken = home, None, time.time(), set(), set()  # looked: for which modules it need not look any more. taken: names of files whose stop is its own now
        self.lent = []  # files that lie there still, for the one that opens their module, until the user has answered here
        self.open, self.module = module, ""  # module: the one that was open when everything was stopped
        self.hears = []  # each is called when it begins, and when the user has said how it goes on: hears(self)

    def begin(self, during="", again=False):
        """The key was pressed, or the mouse was pushed into a corner. during: what was at work. again: the key was pressed, whatever stood still already: what they had said until then counts no longer"""
        if self.on and not again:
            self.during = self.during or during
            return
        self.module = str(self.open() or "") or (self.module if self.on else "")
        self.on, self.during, self.word, self.hurry, self.told = True, during or (self.during if self.on else ""), None, Hurry("stop"), False
        self.when, self.aside, self.before = time.time(), [], False
        self.came.clear()
        self.write()
        self.tell()

    def answered(self, choice, words=""):
        """The user's own word, from a button or a line of theirs -> whether it changes how it goes on"""
        said = " ".join(str(words).split())
        if not self.on or not said and choice not in ANSWERS:
            return False
        word = meant(said)
        if choice in ANSWERS and not (choice == "other" and said and not word.ends):  # Enter in the line of the card is "something else", also for "wait" and "what did you do?"
            word = Word(choice, said)
        before, self.word = self.word, both(self.word, word if word.ends or self.word else None)
        if not self.word:  # they are asked again, and nothing that they wrote until then is lost
            self.aside += [one for one in dict.fromkeys((before.words if before else "", said)) if one]
        if self.word == before and word.ends:
            return False
        (self.came.set if self.word else self.came.clear)()
        self.tell()
        return bool(self.word) or not word.ends

    def says(self, words):
        """What an agent says that the user said -> "" if it counts, or why it doesn't"""
        if only_click():
            return "Only the user's own click counts here, for so they want it (yes: button, in settings.txt)."
        word = meant(words)
        if not (self.before and time.time() - self.when > AGO) and (why := self.hurry.says()):
            if self.word and self.word.choice == "on" != word.choice:  # they pressed "Go on", and this says otherwise: whether it is theirs or not, better nothing goes on
                self.word = None
                self.came.clear()
            return why
        self.word = both(self.word, word, own=False)
        return "" if self.word else (f"{word.words!r}: they ask you something. Answer that in words first." if word.choice == "ask" else
                                     f"{word.words!r} doesn't say how it goes on." if word.choice == "wait" else "They said go on first, and now they don't.")

    def refusal(self, tool=""):
        """What an agent hears that calls something else meanwhile"""
        if not self.told:
            self.told = True
            self.hurry.heard()
        where = f"{f', in {self.module}' if self.module and self.before else ''}{f', in the middle of {self.during}' if self.during else ''}"
        since = f" at {time.strftime('%H:%M', time.localtime(self.when))}, before this program began" if self.before else ""
        return (f"STOPPED: the user stopped you{since}{where}. "
                f"{f'{tool} was not done, and nothing' if tool else 'Nothing'} else is, by no other way either, until they "
                "have said how it goes on. Tell them in one or two sentences what is done and what isn't. Then call resume: it asks them, and waits for their own answer."
                + (" Have they written to you since then? resume(user_said=\"their words, letter by letter\")." if self.before and not only_click() else ""))

    def over(self):
        """It goes on -> what they said"""
        word, self.on, self.word, self.during, self.aside, self.before = self.word, False, None, "", [], False
        self.came.clear()
        self.forget()
        self.tell()
        return word

    def tell(self):
        for hear in self.hears:
            with contextlib.suppress(Exception):  # a page that can't be reached undoes no stop
                hear(self)

    # ---- on the disk: a file for each program that stands still, and its lock says whether that one still runs ----------
    def write(self):
        self.forget()
        if not self.home:
            return
        with contextlib.suppress(OSError):
            (folder := Path(self.home())).mkdir(parents=True, exist_ok=True)
            file = (folder / f"{os.getpid()}-{time.time_ns()}.json").open("w+", encoding="utf-8")
            file.write(json.dumps({"when": self.when, "during": self.during, "module": self.module}))
            file.flush()
            turns.lock(file)
            self.kept = file

    def forget(self):
        (file, self.kept), (lent, self.lent) = (self.kept, None), (self.lent, [])
        for path in lent:
            with contextlib.suppress(OSError):
                path.unlink(missing_ok=True)
        if file:
            with contextlib.suppress(OSError):
                file.close()
            with contextlib.suppress(OSError):
                Path(file.name).unlink(missing_ok=True)

    def look(self, opens=""):
        """Another program stood still and has ended before the user answered: this one takes its place, so it stands still, too, if it is about the same module. Asked for when it begins, and for a while
        after that, for the other one may only just be ending. What was stopped after this one began isn't its matter: it heard the key itself. opens: the module that this call opens"""
        mine = str(opens or self.open() or "")
        if self.on or mine in self.looked or not self.home:
            return
        found, sure = [], True
        with contextlib.suppress(OSError):
            for path in sorted(Path(self.home()).glob("*.json")):
                try:
                    left = None if path.name in self.taken else left_by(path)
                except OSError:  # somebody looks through all files just now: the next call sees what is in it
                    sure = False
                    continue
                if left and left[0] <= self.began and (time.time() - left[0] >= DAY or not (left[2] and mine) or left[2] == mine):
                    found.append((*left, path))
        if sure and time.time() - self.began > 60:
            self.looked.add(mine)
        waits = [one for one in found if time.time() - one[0] < DAY]  # nobody waits for an older one any more
        if waits:
            when, during, module, _ = max(waits)
            self.on, self.during, self.word, self.hurry, self.told, self.aside = True, during, None, Hurry("stop"), False, []
            self.when, self.module, self.before = when, module or mine, True
            self.came.clear()
            self.write()  # first of all, or a stop would be lost if this one ended right now
        for when, _, module, path in found:
            self.taken.add(path.name)
            if module and not mine and time.time() - when < DAY:  # no module is open here, so nobody knows whether this is the agent that was meant. Whoever opens that one hears of it as well
                self.lent.append(path)
                continue
            with contextlib.suppress(OSError):
                path.unlink(missing_ok=True)
        if waits:
            self.tell()


def left_by(path):
    """What a program that has ended left in its file -> (when it was stopped, what was at work, in which module), None if it still runs. OSError if nobody can tell just now"""
    runs, trouble = False, None
    for _ in range(5):
        try:
            with path.open("r+", encoding="utf-8", errors="replace") as file:  # after a power cut anything may stand in it
                runs = True
                turns.lock(file)  # an error: its program still runs, and waits for its own answer. Or another one that begins looks at it at this very moment
                file.seek(0)
                text, when = file.read(), path.stat().st_mtime
                break
        except FileNotFoundError:
            return None
        except OSError as err:
            trouble = err
        time.sleep(0.01)
    else:
        if runs:
            return None
        raise trouble
    try:
        what = json.loads(text)
        return float(what["when"]), str(what["during"]), str(what.get("module", ""))
    except (ValueError, KeyError, TypeError):  # it was cut off while it wrote: stopped is stopped
        return when, "", ""


class Step(NamedTuple):
    """A step that may have changed the module"""
    module: Path
    stamp: tuple  # of the file before it
    what: str     # in words for people
    number: int   # of the preview that was made with it, or 0
    when: float   # when the module had been saved like that
    steps: tuple = ()  # all since then, if nothing was saved in between, the newest last
    many: int = 1      # how many those are. steps names the last SHOWN of them
    theirs: bool = False  # whether the user had done something in the toolset themself, and not saved it: that goes back with it

    @property
    def told(self):
        """All that goes back with it, in words"""
        return (self.what if len(self.steps) < 2 else f"{self.many} steps that were saved together, {'the last of them ' if self.many > len(self.steps) else ''}{', '.join(self.steps)}") + (
            ", and what you had done yourself in the toolset and not saved" if self.theirs else "")


def stamp(file):
    about = file.stat()
    return about.st_mtime_ns, about.st_size


class Before:
    """How the module was before the last step that changed it, for a user who takes it back. One file beside its backups. folder: is called for where they are"""
    def __init__(self, folder):
        self.folder, self.next, self.last, self.seen = folder, None, None, None  # seen: (the module, its stamp) after our last call
        self.going = None  # the step that the user wants back, until that is done: the toolset may be closed already, and then nobody could tell any more which one it was

    def file(self, module, ending="mod"):
        return Path(self.folder()) / f"{Path(module).stem}_before.{ending}"

    def goes_on(self, module):
        """Whether steps of ours may still be waiting to be saved"""
        with contextlib.suppress(OSError):
            return bool(self.next and self.next[:2] == (module, stamp(module)))
        return False

    def begins(self, module, what, number=0, theirs=False):
        """A step begins that may change the module. theirs: something is not saved that isn't ours"""
        now, self.going = stamp(module), None
        if self.seen != (module, now):  # another one is open, or somebody else has saved it, such as the user themself: nothing of theirs is ever taken back
            self.last = self.next = None
        same = self.next and self.next[:2] == (module, now)  # not saved since the last step: then that one goes back, too, and is named
        if not same or not self.file(module, "new").is_file():
            self.file(module).parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copyfile(module, self.file(module, "new"))
            except OSError:  # no room: what is kept is from further back, and must not be called the last step
                self.last = self.next = None
                raise
        before, many = (self.next.steps, self.next.many) if same else ((), 0)
        steps = (*(one for one in before if one != what), what)
        self.next = Step(module, now, what, number, module.stat().st_mtime, steps[-SHOWN:], many + (what not in before), theirs or bool(same and self.next.theirs))
        self.seen = module, now

    def ended(self, module):
        """A call is over, whether it worked or not. If the module is another by now, this was the last step"""
        now = stamp(module)
        if self.next and self.next.module == module and self.next.stamp != now:
            self.file(module, "new").replace(self.file(module))
            self.last, self.next = self.next, None
        self.seen = module, now

    def there(self, module):
        """The step that can be taken back, or None"""
        with contextlib.suppress(OSError):
            if self.going and self.file(self.going.module).is_file():
                return self.going
            if self.last and self.last.module == module and self.file(module).is_file() and self.seen == (module, stamp(module)):
                return self.last
        return None

    def taken(self):
        """It was taken back: there is none before it"""
        self.last = self.next = self.seen = self.going = None
