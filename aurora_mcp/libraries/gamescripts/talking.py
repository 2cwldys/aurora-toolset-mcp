"""Plays a conversation without the game, with the scripts behind its lines: which line they say, which answers the player sees and which are hidden, and what happens when one of them is chosen. enacting.py plays the
scripts. The world is the same from the first line to the last, so gold that was paid is gone, and what somebody remembered is known two lines later.

Nothing is kept between two calls: whoever plays it says which answers were given so far, and it is played from its beginning. That takes a few thousandths of a second, and an answer to "What if?" counts from the start."""
import re

import colortext
import talkbook
from enacting import World, hangs_at, language
from machine import Trouble
from module_check import load_gff
from palette import spoken
from talkbook import ANSWERS, BELOW, SAID

MOST = 300  # answers in one talk. Whoever goes round in it that often has seen it
FIRST = "Random"  # the function with the number 0 in the list of the game
TRIED = 60  # ways through a talk that tour() goes
LOST = (IndexError, TypeError, ValueError, AttributeError, KeyError)  # as in enacting.played


class Scene:
    """One talk, played from its first line"""
    def __init__(self, name, files, find, answers=None, world=None, who=None):
        """world, who: it is a part of something longer that is played, see playthrough.py, and this one has begun it"""
        self.name, self.talk = name, talkbook.Talk(bytes(files[f"{name}.dlg"]))
        self.world, self.first = world or World(files, find, answers), self.talk.first()
        self.who = self.world.me = who or self.owner(files)
        self.wrong, self.says, self.open = "", None, []
        self.mark = None  # when they said it, and after how many other lines

    def owner(self, files):
        """Whoever has this talk: in an area, by its blueprint, or somebody made for it"""
        world, those = self.world, {"creature": "Creature List", "placeable": "Placeable List", "door": "Door List"}
        for file in sorted(name for name in files if name.endswith(".git")):
            root = load_gff(bytes(files[file]))[0]
            for kind, title in those.items():
                for one in root.get(title, ()):
                    if str(one.get("Conversation") or "").lower() == self.name:
                        tag, name = str(one.get("Tag") or ""), str(spoken(one.get("LocName") or one.get("FirstName")) or "").strip()
                        if found := next((there for there in world.everyone.values() if there.kind == kind and there.tag == tag and there.name.startswith(name)), None):
                            return found
        return next((one for one in hangs_at(world, self.name) if one.kind in those), None) or world.new("creature", called="whoever speaks")

    # ---- what stands behind a line -----------------------------------------------------------------------------
    @staticmethod
    def values(row, name):
        return {str(one.get("Key", "")): str(one.get("Value", "")) for one in row.get(name) or ()}

    def may(self, link):
        """Whether the line at the end of this way is said now"""
        script = str(link.get("Active") or "").lower()
        if not script:
            return True
        if not self.world.find(f"{script}.ncs"):
            return bool(self.world.ask(f'Does {script} say yes? It has no compiled script', 0, "yes"))
        self.world.given = self.values(link, "ConditionParams")
        said = self.world.runs(script, self.world.me)
        return bool(said and isinstance(said[-1], int) and said[-1])

    def does(self, line):
        """What it does when it is said"""
        if quest := str(line.get("Quest") or ""):
            self.world.journal(quest, int(line.get("QuestEntry", 0)), self.world.player)
        if script := str(line.get("Script") or "").lower():
            self.world.given = self.values(line, "ActionParams")
            self.world.play(script, self.world.me)

    def way(self, part, link):
        return self.first.get((part, int(link["Index"])), "")

    def words(self, line):
        return re.sub(r"<CUSTOM(\d+)>", lambda one: self.world.tokens.get(int(one[1]), one[0]), colortext.shown(talkbook.says(line)))

    # ---- step by step ------------------------------------------------------------------------------------------
    def speak(self, links):
        """They say the first of these that may be said, and the answers to it are found"""
        self.says, self.open, self.mark = None, [], (self.world.now, len(self.world.lines))
        link = next((one for one in links if self.may(one)), None)
        if link is None:
            return
        line = self.talk.line(link, SAID)
        self.says = {"way": self.way(SAID, link), "words": self.words(line), "who": str(line.get("Speaker") or "") or "", "sound": str(line.get("Sound") or "")}
        those = [(one, self.talk.line(one, ANSWERS)) for one in line.get(BELOW[SAID], ())]
        seen = [self.may(one) for one, _ in those]
        self.does(line)
        kept, asked = [*self.world.lines], {**self.world.asked}
        again = [self.may(one) for one, _ in those] if str(line.get("Script") or "") else seen
        self.world.lines, self.world.asked = kept, asked
        self.open = [{"way": self.way(ANSWERS, one), "words": self.words(its), "shown": now, "when": str(one.get("Active") or ""), "late": now != then, "line": its} for (one, its), now, then in zip(those, seen, again)]

    def left(self):
        """Whether whoever speaks is gone by now. Who goes in a while still says what they have to say"""
        return getattr(self.who, "gone", False) and not getattr(self.who, "later", False)

    def begin(self):
        self.world.lines = []
        self.speak(self.talk.root["StartingList"])

    def answer(self, way):
        """The player says this one. False: it can't be said here"""
        chosen = next((one for one in self.open if one["way"] == way and one["shown"]), None)
        if not chosen:
            return False
        self.world.lines, self.start, self.world.me = [], self.world.now, self.who
        self.does(chosen["line"])
        if self.left():
            self.says, self.open = None, []
            self.world.tell(f"the talk ends here, for {self.who} is gone", "note")
        else:
            self.speak(chosen["line"].get(BELOW[ANSWERS], ()))
        return True

    def tells(self):
        start = getattr(self, "start", 0.0)
        return sorted(([round(max(0.0, at - start), 2), words, kind] for at, words, kind in self.world.lines), key=lambda one: one[0])


def played(name, files, find, answers=None, path=()):
    """For compiler.TALKS: where a talk of the module stands after these answers of the player (their ways) -> {"says": {"way", "words", "who", "sound"} or None if it has ended, "lines": [[seconds, words, kind]] of what
    has happened since the last answer, "open": [{"way", "words", "shown", "when", "late"}] what the player can say, "asked": [question], "wrong": "" or why it stopped, "by": who speaks, "path": the answers that could be given}"""
    try:
        scene = Scene(name, files, find, answers)
    except Trouble as err:
        return {"says": None, "lines": [], "open": [], "asked": [], "wrong": str(err), "by": "", "path": []}
    gone = []
    try:
        scene.begin()
        for way in [*path][:MOST]:
            if not scene.answer(way):
                break  # another answer to "What if?" has closed this way
            gone.append(way)
    except Trouble as err:
        scene.wrong = str(err)
    except LOST as err:
        scene.wrong = f"A script behind this line loses track of its own values ({type(err).__name__})"
    return {"says": scene.says, "lines": scene.tells(), "open": [{key: value for key, value in one.items() if key != "line"} for one in scene.open], "asked": [*scene.world.asked.values()], "wrong": scene.wrong,
            "by": str(scene.world.me), "path": gone}


def tour(name, files, find):
    """Goes through a talk by every answer -> what it does, in a few words, for whoever wrote it and has no window. "" if no script stands behind any line"""
    talk = talkbook.Talk(bytes(files[f"{name}.dlg"]))
    walked = [*talk.walk()]
    if not any(str(link.get("Active") or "") or str(line.get("Script") or "") for _, link, _, line, _ in walked):
        return ""
    source = find("nwscript.nss")
    if not source or language(bytes(source))[0][0].name != FIRST:
        return ""  # a compiled script calls functions by their numbers, and by another list each of them is something else
    ways, seen, told, asked = [()], set(), {}, {}
    for path in ways:  # it grows while it is gone through
        done = played(name, files, find, None, path)
        asked.update({one["key"]: one for one in done["asked"]})
        if done["wrong"] and not done["says"] and not done["by"]:
            return ""
        at = path[-1] if path else done["says"]["way"] if done["says"] else ""
        seen.update([*path, *([done["says"]["way"]] if done["says"] else [])])
        if done["lines"] or done["wrong"]:
            told.setdefault(at, "; ".join([words + (f" (after {when:g} s)" if when else "") for when, words, kind in done["lines"] if kind not in ("light",)][:4] + [f"LOOK, then it stops: {done['wrong']}"] * bool(done["wrong"])))
        for one in done["open"]:
            if one["late"]:
                told.setdefault(f"{one['way']} LOOK", f"whether it can be said depends on what the line before it does, and the game may ask it before that is done. Let {one['when']} ask for something that is known by then")
            if one["shown"] and one["way"] not in seen and len(ways) < TRIED:
                seen.add(one["way"])
                ways.append((*path, one["way"]))
    hidden = [way for way, _, _, _, leads in walked if way not in seen and not leads and (way.rpartition(".")[0] in seen or "." not in way)]
    out = [f"{way}: {words}" for way, words in [*told.items()][:8]] + [f"and {len(told) - 8} more"] * (len(told) > 8)
    if hidden and len(ways) < TRIED:
        out.append(f"not said as things usually are, for their conditions say no or another line comes first: {', '.join(hidden[:8])}{' and more' if len(hidden) > 8 else ''}")
    if not out:
        return ""
    return "Played without the game, by the numbers of the lines: " + ". ".join(out) + "." + (f" Taken for granted: {'; '.join(one['words'] + ' ' + str({0: 'no', 1: 'yes'}.get(one['now'], one['now']) if one['kind'] == 'yes' else one['now']) for one in [*asked.values()][:6])}." if asked else "")
