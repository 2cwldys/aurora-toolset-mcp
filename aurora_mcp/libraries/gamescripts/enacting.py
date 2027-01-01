"""Plays a compiled script without the game and says what happens, line by line: who speaks, who gets what, which door opens, after how many seconds. machine.py goes through its steps, and here is the world in which
that happens: the things of the module with their tags and variables, a player, and a clock.

What nobody can know here is asked: is it night, how strong is the player, what did the dice show? Each such question is answered with what is most usual, stands in the list, and can be answered otherwise. Then it is
played again. Nothing is changed in the module."""
import functools
import heapq
import itertools
import math
import random
import re
import zlib
from typing import NamedTuple

import gamerules
import machine
import scenes
from hakbox import apart
from machine import Later, Trouble
from module_check import LISTS, load_gff, variables_of
from palette import game_text, spoken
from playbase import NOBODY, Databases

LONG = 60.0  # seconds that are played. What comes later is only named
SOON = 3.0  # seconds that go by with one deed while something longer is going on, such as a voyage
MANY = 400  # things that happen, and lines
WAITING = 4000  # pieces that wait for their time: a camera that glides for twenty seconds has five hundred
CAMERA = "The camera moves"
OWN = ("X0_", "X2_")  # what the game's spells remember for themselves. Whoever casts one doesn't want to read that
MOST_ASKED = 40  # questions in the list. Others are answered with what is usual, and nobody is asked
DEEP = 8  # scripts that run one another
WHOM = re.compile(r"whoever|the player|every player|everyone|everything in|the dying|the dead|the killer|the attacker|the caster|the target of the (?:spell|item)")
KIND = {1: "creature", 2: "item", 4: "trigger", 8: "door", 16: "cloud", 32: "waypoint", 64: "placeable", 128: "store", 256: "encounter"}
NUMBER = {name: number for number, name in KIND.items()}
FAMILY = {"nSpell": "SPELL_", "nSpellID": "SPELL_", "nSpellId": "SPELL_", "nAnimation": "ANIMATION_", "nVisualEffectId": "VFX_", "nBeamVisualEffect": "VFX_", "nDamageType": "DAMAGE_TYPE_", "nSkill": "SKILL_", "nFeat": "FEAT_",
          "nModifyType": "AC_", "nSaveType": "SAVING_THROW_TYPE_", "nSave": "SAVING_THROW_", "nVoiceChatID": "VOICE_CHAT_", "nAlignment": "ALIGNMENT_", "nAbility": "ABILITY_", "nAbilityType": "ABILITY_", "nRacialType": "RACIAL_TYPE_", "nClass": "CLASS_TYPE_", "nClassType": "CLASS_TYPE_", "nActionMode": "ACTION_MODE_",
          "nStandardFaction": "STANDARD_FACTION_", "nInventorySlot": "INVENTORY_SLOT_", "nWeather": "WEATHER_", "nObjectType": "OBJECT_TYPE_", "nObjectFilter": "OBJECT_TYPE_"}
USUAL = {"GetIsDay": 1, "GetTimeHour": 12, "GetAbilityScore": 10, "GetHitDice": 1, "GetLevelByPosition": 1, "GetCurrentHitPoints": 10, "GetMaxHitPoints": 10, "GetCommandable": 1, "GetIsReactionTypeFriendly": 1, "GetCalendarYear": 1372,
         "GetCalendarMonth": 6, "GetCalendarDay": 1, "GetReputation": 50, "GetItemStackSize": 1, "GetIdentified": 1, "GetIsEncounterCreature": 0, "GetIsPlayableRacialType": 1, "GetRacialType": 6}
STANDS = {"GetLocked": "Locked", "GetIsOpen": "AnimationState", "GetIsTrapped": "TrapFlag", "GetPlotFlag": "Plot", "GetHasInventory": "HasInventory"}  # what the field of somebody or something in an area is called that answers it
DICE = {f"d{sides}": sides for sides in (2, 3, 4, 6, 8, 10, 12, 20, 100)}
SPEAKS = {"SpeakString": 0, "ActionSpeakString": 0, "FloatingTextStringOnCreature": 0, "SendMessageToPC": 1, "SendMessageToAllDMs": 0, "PrintString": 0, "WriteTimestampedLogEntry": 0, "PostString": 1}
LOUD = {1: "whispers", 2: "shouts"}
ON_OFF = {"SetPlotFlag": ("can't be destroyed any more", "can be destroyed again"), "SetImmortal": ("can't die any more", "can die again"), "SetLocked": ("is locked", "is unlocked"), "SetEncounterActive": ("is switched on", "is switched off")}


def key_of(words):
    """By what a question is answered"""
    return format(zlib.crc32(words.encode()) & 0xFFFFFF, "x")


HEARS = ("event", "given", "hung", "own")  # what a script can ask about why it runs, and what of it isn't played


class Thing:
    """Somebody or something in the module, or a player"""
    def __init__(self, number, kind, name="", tag="", resref="", area=None, at=(0.0, 0.0, 0.0), has=None, called=""):
        self.number, self.kind, self.name, self.tag, self.resref, self.area, self.at, self.has, self.called = number, kind, name, tag, resref, area, at, dict(has or {}), called
        self.items, self.gold, self.xp, self.facing, self.busy, self.gone = [], 0, 0, 0.0, 0.0, False
        self.bare = False  # whether what they wore was counted already among what they leave
        self.ends = None  # when a script takes them out of the world, and how many other things stood in the line before that
        self.struck, self.hurt, self.dead, self.stays, self.never, self.drops, self.harm = None, False, None, False, {}, True, 0  # in a fight, see fought.py. dead: None as the module has it, drops: of an item, whether the dead leave it behind

    def __str__(self):
        what = {"placeable": "thing"}.get(self.kind, self.kind)
        return self.called or (self.name if self.kind == "creature" and self.name else f'the {what} "{self.name or self.tag or self.resref}"' if self.name or self.tag or self.resref else f"a {what}")


class Place:
    """A location"""
    def __init__(self, area, at, facing=0.0, by=None):
        self.area, self.at, self.facing, self.by = area, at, facing, by

    def __str__(self):
        return f"where {self.by} {'are' if str(self.by) == 'you' else 'is'}" if self.by else f"{self.at[0]:g}, {self.at[1]:g}" + (f" in {self.area}" if self.area else "")


class Made:
    """An effect, an event, a property of an item: what made it, and with what"""
    def __init__(self, name="", given=(), of=()):
        self.name, self.given, self.of = name, given, of


@functools.lru_cache(4)
def language(source):
    """(functions, constants, {(family, number): name}) of a nwscript.nss"""
    source = source.decode("cp1252", "replace")
    known = machine.constants(source)
    names = {}
    for name, value in known.items():
        for family in {*FAMILY.values()}:
            if name.startswith(family) and isinstance(value, int):
                names.setdefault((family, value), name)
    return machine.functions(source), known, names


@functools.lru_cache(8)
def things_in(name, data):
    """[(kind, name, tag, blueprint, place, variables)] of an area"""
    out = []
    for title, kind in LISTS.items():
        for one in load_gff(data)[0].get(title, ()):
            first = str(spoken(one.get("LocName") or one.get("LocalizedName") or one.get("FirstName")) or "").strip()
            at = tuple(float(one.get(long, one.get(short, 0)) or 0) for long, short in (("XPosition", "X"), ("YPosition", "Y"), ("ZPosition", "Z")))
            out.append((kind, " ".join(part for part in (first, str(spoken(one.get("LastName")) or "").strip()) if part), str(one.get("Tag") or ""), str(one.get("TemplateResRef") or one.get("ResRef") or "").lower(), at, variables_of(one)))
    return out


@functools.lru_cache(256)
def rows_in(data):
    """{"creature/0": its fields} of all that stands in an area"""
    root = load_gff(data)[0]
    return {f"{kind}/{n}": one for title, kind in LISTS.items() for n, one in enumerate(root.get(title, ()))}


def seconds(at):
    return f"{at:g}"


class World(Databases):
    """files: {name: bytes} of the module, find(name) -> bytes of a file of the module, its haks or the game, or None. answers: {the key of a question: what somebody has answered}"""
    def __init__(self, files, find, answers=None):
        self.files, self.find, self.answers = files, find, answers or {}
        source = find("nwscript.nss")
        if not source:
            raise Trouble("The game's own nwscript.nss wasn't found, and only it says what a script can call")
        self.functions, self.known, self.names = language(bytes(source))
        self.everyone, self.lines, self.asked, self.base = {}, [], {}, {}
        self.now, self.order, self.waits, self.deep, self.dice = 0.0, itertools.count(), [], 0, random.Random(7)
        self.spell = None  # a Spell, while one is cast
        self.given, self.tokens = {}, {}  # what a line of a talk gives to its script, and what SetCustomToken has put into the words
        self.places = {}  # {"area/kind/number": it}, as our own toolset calls what stands in an area
        self.module = self.new("module", called="the module", has=variables_of(load_gff(files["module.ifo"])[0]) if "module.ifo" in files else {})
        self.player = self.new("creature", called="the player", tag="")
        for area in sorted(name[:-4] for name in files if name.endswith(".git")):
            fields = load_gff(files[f"{area}.are"])[0] if f"{area}.are" in files else {}
            home = self.new("area", str(spoken(fields.get("Name")) or area), str(fields.get("Tag") or ""), area, has=variables_of(load_gff(files[f"{area}.git"])[0]))
            counts = {}
            for kind, name, tag, resref, at, has in things_in(area, bytes(files[f"{area}.git"])):
                n = counts[kind] = counts.get(kind, -1) + 1
                self.places[f"{area}/{kind}/{n}"] = self.new(kind, name, tag, resref, area=home, at=at, has={**has})
        self.me = self.player

    def new(self, kind, name="", tag="", resref="", **more):
        number = len(self.everyone) + 100
        self.everyone[number] = Thing(number, kind, name, tag, resref, **more)
        return self.everyone[number]

    # ---- what is told ----------------------------------------------------------------------------------------
    def tell(self, words, kind="does", at=None):
        if len(self.lines) >= MANY:
            raise Trouble(f"It does more than {MANY} things, so the rest isn't shown")
        at = self.now if at is None else at
        words = words[:1].upper() + words[1:]
        if self.lines and self.lines[-1][0] == at and self.lines[-1][1].split(" (")[0] == words and kind == self.lines[-1][2]:
            times = int((re.search(r" \((\d+) times\)$", self.lines[-1][1]) or [0, 1])[1]) + 1
            self.lines[-1] = at, f"{words} ({times} times)", kind
        else:
            self.lines.append((at, words, kind))

    def ask(self, words, usual, kind):
        """What nobody can know here. The same question gets the same answer"""
        key = key_of(words)
        now = self.answers.get(key, usual)
        if kind in ("yes", "number"):
            now = int(float(now or 0))
        elif kind == "part":
            now = float(now or 0)
        if len(self.asked) < MOST_ASKED:
            self.asked.setdefault(key, {"key": key, "words": words, "kind": kind, "now": now, "usual": usual})
        return now

    def who(self, number):
        one = self.everyone.get(number)
        return str(one) if one else "nobody"

    def foe(self, number):
        """While a spell is cast: whether it is an enemy of whoever casts it"""
        return number == self.spell.target.number and self.spell.target is not self.player and self.ask(f"Is {self.who(number)} an enemy of whoever casts it?", int(self.spell.hostile), "yes")

    def words(self, value, kind="", name=""):
        """What a function was given, as people would say it"""
        if kind == "object":
            return self.who(value)
        if isinstance(value, str):
            return f'"{value}"' if not re.fullmatch(r"\w{1,32}", value) else value
        if isinstance(value, float):
            return f"{value:g}"
        if isinstance(value, tuple):
            return ", ".join(f"{one:g}" for one in value)
        if isinstance(value, Made):
            return gamerules.said(re.sub(r"(?<=[a-z])(?=[A-Z])", "_", value.name)) or "nothing"
        if isinstance(value, int) and (called := self.names.get((FAMILY.get(name, ""), value))):
            return gamerules.said(called, FAMILY[name], "LOOPING_", "FIREFORGET_", "PLACEABLE_", "DOOR_")
        return str(value) if value is not None else "nothing"

    # ---- time and turns --------------------------------------------------------------------------------------
    def at_place(self, place):
        """What stands in an area by the name that our own toolset has for it, or the area itself, or None"""
        return self.places.get(place) or next((one for one in self.everyone.values() if one.kind == "area" and one.resref == place), None) if place else None

    def nothing(self, kind):
        return {3: 0, 4: 0.0, 5: "", 6: NOBODY}.get(kind, None) if kind < 0x10 else Made()

    def someone(self, number):
        return self.me.number if number == 0 else NOBODY

    def wait(self, wait, later, me, player):
        if not isinstance(later, Later) and not callable(later):
            return
        if len(self.waits) >= WAITING:
            raise Trouble("It puts off more and more, without an end")
        heapq.heappush(self.waits, (self.now + max(0.0, wait), next(self.order), later, me, player, [getattr(self, one) for one in HEARS]))

    def soon(self, one, does):
        """What happens to somebody or something because of a script: as soon as that script is through, and not in the middle of it"""
        self.events += 1
        if self.events > MANY:
            raise Trouble("One script begins another one again and again, without an end")
        self.wait(0.0, does, one, getattr(self, "machine", None))

    def runs(self, script, me):
        """Another script, or this one, from its beginning"""
        code = self.find(f"{script.lower()}.ncs")
        if not code:
            self.tell(f'the script "{script}" isn\'t there, so nothing happens', "note")
            return None
        if self.deep >= DEEP:
            raise Trouble(f"More than {DEEP} scripts run one another. The game stops that, too")
        self.deep, before, self.me = self.deep + 1, self.me, me
        old, self.machine = getattr(self, "machine", None), machine.Machine(bytes(code), self.functions, self.call, self.nothing, self.someone)
        try:
            return self.machine.run()
        finally:
            self.deep, self.me = self.deep - 1, before
            self.machine = old or self.machine

    long = LONG  # so far what comes later is played, too
    lingers, goes_on, until = False, False, 0.0  # for somebody who plays: whether what comes still later waits for them, whether it does so now, and up to when time has gone by. See Game.flows
    slain = None  # by whom a script has killed the player, until the module has said what happens then, see fought.py
    events = 0  # how many scripts have begun because of others, with one deed

    def play(self, script, me=None):
        """-> what a condition answers, or None"""
        left = self.runs(script, me or self.me)
        self.rest()
        return left[-1] if left and isinstance(left[-1], int) else None

    def rest(self):
        """What was put off, in its order"""
        began, hears = self.now, [getattr(self, one) for one in HEARS]
        mine = getattr(self, "machine", None)  # none if the script isn't there
        while self.waits and not self.slain:  # whoever is dead by now dies first, and the rest goes on after it
            at = self.waits[0][0]
            if at > began + self.long and self.long < LONG or self.goes_on and at > self.until:
                break  # it comes with what happens next
            if at > began + LONG and self.lingers and not self.goes_on:
                self.goes_on, self.until = True, began + LONG
                break
            if at > began + LONG and not self.goes_on:
                self.tell(f"more is to come later, the next at {at - began:g} seconds. That isn't played here", "note")
                heapq.heappop(self.waits)
                break
            here = self.player.area
            at, order, later, who, runs, heard = heapq.heappop(self.waits)
            self.now, self.me, self.machine = at, who, runs or mine
            for name, value in zip(HEARS, heard):  # what was so when it was put off
                setattr(self, name, value)
            if not who.gone or who.ends and (at, order) < who.ends:  # what stood before their end in the line of what happens
                was, who.gone = who.gone, False
                self.machine.run(later) if isinstance(later, Later) else later()
                who.gone = who.gone or was
            if self.lingers and self.player.area is not here:  # they are somewhere else now: what is there comes first, and what is to come later finds them there
                if not self.goes_on and self.long >= LONG and any(one[0] > self.now + SOON for one in self.waits):
                    self.goes_on, self.until = True, self.now + SOON
                if self.goes_on:
                    break
        self.now = max(self.now, began)  # what was put off before may have been due while something else took its time, and no clock goes back
        for name, value in zip(HEARS, hears):
            setattr(self, name, value)

    # ---- what the functions of the game do -------------------------------------------------------------------
    def call(self, its, given):
        name = its.name
        if self.spell and name in CAST:
            return CAST[name](self, *given)
        if do := getattr(self, f"_{name}", None) or PLAIN.get(name):
            return do(*given) if name in PLAIN else do(its, *given)
        words = [self.words(value, kind, called) for value, (kind, called, _) in zip(given, its.takes)][:self.written(its, given)]
        if name in SPEAKS:
            return self.speaks(name, given)
        if name in DICE:
            return self.ask(f"The dice of {name}{f', {given[0]} of them' if given[0] != 1 else ''}", sum(self.dice.randint(1, DICE[name]) for _ in range(max(0, min(given[0], 100)))), "number")
        if its.gives != machine.VOID:
            return self.answer(its, given, words)
        if name.startswith("Json") or name in ("NuiSetBind", "NuiSetBindWatch", "NuiSetUserData"):  # what a window will show is put together, and nobody sees it yet
            return None
        rule = gamerules.DOES.get(name)
        by, at = self.me, None
        if name.startswith("Action"):  # these stand in line behind one another
            at = max(self.now, by.busy)
        if name in ON_OFF and len(given) > 1 and given[0] in self.everyone:
            return self.tell(f"{self.who(given[0])} {ON_OFF[name][not given[1]]}")
        if rule and rule[0]:
            whom = next((value for value, (kind, *_), n in zip(given, its.takes, range(9)) if kind == "object" and f"{{{n}}}" in rule[1] and value not in self.everyone), None)
            if whom is not None:
                return self.tell(f"nothing happens: {name} is given somebody or something that isn't there", "wrong", at)
            form = rule[1].removeprefix("{by} ") if given and rule[1].startswith("{by} {0}") else rule[1]
            if given and given[0] == self.me.number and re.fullmatch(r"\{by\} \w+ \{0\}", form):  # a door that is told to open itself
                form = form.removesuffix(" {0}")
            return self.tell(form.format(*(words + ["it"] * 6), by=by).strip(), at=at)
        if rule:
            return None
        self.tell(f"{name}({', '.join(words)})", "call", at)

    def written(self, its, given):
        """How many of the values somebody wrote down: those at the end that are as the game would take them anyway say nothing"""
        usual, many = {"FALSE": 0, "TRUE": 1, "OBJECT_SELF": self.me.number}, min(len(given), len(its.takes))
        while many and (least := its.takes[many - 1][2]) is not None:
            if given[many - 1] not in (usual.get(least, self.known.get(least, least)), number_in(least, float) if re.match(r"-?\d", least) else least):
                break
            many -= 1
        return many

    def as_it_stands(self, name, given):
        """What the module itself says of a door, a chest or somebody who stands in an area, such as whether they are locked. That is how a script finds them. None: it says nothing"""
        place = next((place for place, one in self.places.items() if given and one.number == given[0]), "") if name in STANDS else ""
        area, _, rest = place.partition("/")
        value = rows_in(bytes(self.files[f"{area}.git"])).get(rest, {}).get(STANDS[name]) if rest else None
        return None if value is None or name == "GetIsOpen" and not rest.startswith("door/") else int(int(value) > 0)

    def answer(self, its, given, words):
        """A function that gives something back: known, or asked"""
        name, gives = its.name, its.gives
        usual = USUAL.get(name, 0) if (stands := self.as_it_stands(name, given)) is None else stands
        if gives in ("effect", "event", "talent", "itemproperty", "sqlquery", "cassowary", "json"):
            many = self.written(its, given)
            return Made(name, given[:many], [(kind, called) for kind, called, _ in its.takes[:many]])
        if gives == "location":
            return Place(None, (0.0, 0.0, 0.0))
        if gives == "vector":
            return 0.0, 0.0, 0.0
        if gives == "object":
            who = gamerules.WHO.get(name, "")
            if name.startswith("GetNext") or not who and name.startswith("GetFirst"):
                return NOBODY
            if who in ("the item",):
                self.item = getattr(self, "item", None) or self.new("item", called="the item")
                return self.item.number
            if WHOM.match(who):
                return self.player.number
            return self.maybe(who or f"{gamerules.said(self.spaced(name.removeprefix('Get')))}{self.of(words)}")
        said = gamerules.STATES.get(name) or (f"it is {name[5:].lower()}" if name in gamerules.MODES else "")
        if said:
            return self.ask(self.asks(said.format(*(words + ["it"] * 4))), usual, "yes")
        if gives == "int" and re.match(r"GetIs|GetHas|Is[A-Z]|Has[A-Z]", name):
            return self.ask(f"{self.spaced(name.removeprefix('Get'))}{self.of(words)}?", USUAL.get(name, 0), "yes")
        return self.ask(f"{self.spaced(name.removeprefix('Get'))}{self.of(words)}", {"int": USUAL.get(name, 0), "float": 0.0}.get(gives, ""), {"int": "number", "float": "part"}.get(gives, "text"))

    @staticmethod
    def spaced(name):
        out = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name)
        return out[:1] + out[1:].lower()

    @staticmethod
    def of(words):
        return f" ({', '.join(words)})" if words else ""

    @staticmethod
    def asks(said):
        """it is night -> Is it night?"""
        first = re.match(r"(.+?) (is|can't|has|sneaks|listens|rests)\b ?(.*)", said)
        if said.startswith("it is "):
            return f"Is it {said[6:]}?"
        return f"{first[1][:1].upper()}{first[1][1:]} {first[2]} {first[3]}".strip() + "?" if first else f"{said[:1].upper()}{said[1:]}?"

    def maybe(self, who):
        """Somebody who may be there or not"""
        if not self.ask(f"Is there {who}?", 0, "yes"):
            return NOBODY
        found = next((one for one in self.everyone.values() if one.called == who), None) or self.new("creature", called=who, area=self.me.area)
        return found.number

    def speaks(self, name, given):
        text = str(given[SPEAKS[name]])
        text = re.sub(r"<c...>|</c>", "", text, flags=re.S)
        if name in ("SpeakString", "ActionSpeakString"):
            return self.tell(f'{self.me} {LOUD.get(given[1] if len(given) > 1 else 0, "says")}: {text}', "says", max(self.now, self.me.busy) if name[0] == "A" else None)
        if name == "FloatingTextStringOnCreature":
            return self.tell(f"Over {self.who(given[1])} floats: {text}", "says")
        if name in ("PrintString", "WriteTimestampedLogEntry"):
            return self.tell(f"Into the log: {text}", "note")
        return self.tell(f"{self.who(given[0]) if SPEAKS[name] else 'The dungeon masters'} {'reads' if SPEAKS[name] else 'read'}: {text}", "says")

    # who runs what, and when
    event, hung, own = 0, False, False  # which one has brought the script about, if anything has. hung: whether it hangs at something, and is no line of a talk. own: whether the game's own scripts are left out

    def _SetCameraFacing(self, its, *_):
        """A camera that glides is one thing, and not twenty-five in each second"""
        last = next((at for at, words, _ in reversed(self.lines[-6:]) if words == CAMERA), None)
        if last is None or self.now - last > getattr(self, "glides", 0.0) + 0.5:
            self.tell(CAMERA)
            self.glides = 0.0
        else:
            self.glides = self.now - last
    _SetCameraHeight = _SetCutsceneCameraMoveRate = _AttachCamera = _StoreCameraFacing = _RestoreCameraFacing = lambda self, *_: None

    def _SetCutsceneMode(self, its, who, on=1, *_):
        self.tell(f"A cutscene begins for {self.who(who)}" if on else f"The cutscene is over for {self.who(who)}")

    def _PostString(self, its, who, text, *more):
        """A text on the screen. The same one again at the same place only makes it brighter or darker"""
        number, font = more[-2:] if len(more) > 7 else (0, "")
        read = next((said for one in scenes.LETTERS if (said := one(font, text)) is not None), text)
        shown = self.__dict__.setdefault("shown", {})
        if read.strip() and shown.get((who, number)) != text:
            self.tell(f"{self.who(who)} reads: {re.sub(r'<c...>|</c>', '', read, flags=re.S)}", "says")
        shown[who, number] = text

    def _GetCurrentlyRunningEvent(self, its, *_):
        return self.event

    def _DelayCommand(self, its, wait, later):
        self.wait(wait, later, self.me, self.machine)

    def _AssignCommand(self, its, who, later):
        if one := self.everyone.get(who):
            self.wait(0.0, later, one, self.machine)
        else:
            self.tell("somebody who isn't there is told to do something, so nothing happens", "note")

    def _ActionDoCommand(self, its, later):
        self.wait(max(0.0, self.me.busy - self.now), later, self.me, self.machine)

    def _ActionWait(self, its, wait):
        self.me.busy = max(self.now, self.me.busy) + wait

    def _ActionPlayAnimation(self, its, movement, speed=1.0, long=0.0):
        self.tell(f"{self.me} makes the movement: {self.words(movement, 'int', 'nAnimation')}", at=max(self.now, self.me.busy))
        self._ActionWait(its, max(0.0, long))

    def _ClearAllActions(self, its, *_):
        self.me.busy = self.now

    def _ExecuteScript(self, its, script, who=0, *_):
        if one := self.everyone.get(who):
            if not (self.spell and script.upper().startswith(OWN)):
                self.tell(f"{script} runs for {one}", "note")
            self.runs(script, one)

    # what is remembered
    def kept(self, who, name, usual, kind):
        one = self.everyone.get(who)
        if not one:
            return usual
        if name in one.has:
            return one.has[name]
        if self.spell and name.startswith(OWN):
            return usual
        return self.ask(f'The variable "{name}" of {one}', usual, kind)

    def keeps(self, who, name, value):
        if one := self.everyone.get(who):
            one.has[name] = value
            if self.spell and name.startswith(OWN):
                return
            self.tell(f"{one} remembers {name} = {self.words(value) if not isinstance(value, int) else value}", "note")
        else:
            self.tell(f"{name} is remembered by nobody: whoever shall keep it isn't there", "note")

    def _GetLocalInt(self, its, who, name):
        return int(self.kept(who, name, 0, "number") or 0)

    def _GetLocalFloat(self, its, who, name):
        return float(self.kept(who, name, 0.0, "part") or 0)

    def _GetLocalString(self, its, who, name):
        return str(self.kept(who, name, "", "text"))

    def _GetLocalObject(self, its, who, name):
        one = self.everyone.get(who)
        return one.has.get(name, NOBODY) if one else NOBODY

    def _GetLocalLocation(self, its, who, name):
        one = self.everyone.get(who)
        return one.has.get(name) if one and isinstance(one.has.get(name), Place) else Place(None, (0.0, 0.0, 0.0))

    def _SetLocalInt(self, its, who, name, value):
        self.keeps(who, name, value)
    _SetLocalFloat = _SetLocalString = _SetLocalLocation = _SetLocalInt

    def _SetLocalObject(self, its, who, name, value):
        if one := self.everyone.get(who):
            one.has[name] = value
            self.tell(f"{one} remembers {name} = {self.who(value)}", "note")

    def _DeleteLocalInt(self, its, who, name):
        if one := self.everyone.get(who):
            one.has[name] = {"Int": 0, "Float": 0.0, "String": ""}.get(its.name[11:], NOBODY)
            if not (self.spell and name.startswith(OWN)):
                self.tell(f"{one} forgets {name}", "note")
    _DeleteLocalFloat = _DeleteLocalString = _DeleteLocalObject = _DeleteLocalInt

    def _GetCampaignInt(self, its, base, name, *_):
        return int(self.base[base, name] if (base, name) in self.base else self.ask(f'"{name}" in the database {base}', 0, "number"))

    def _GetCampaignString(self, its, base, name, *_):
        return str(self.base[base, name] if (base, name) in self.base else self.ask(f'"{name}" in the database {base}', "", "text"))

    def _SetCampaignInt(self, its, base, name, value, *_):
        self.base[base, name] = value
        self.tell(f"the database {base} remembers {name} = {value}", "note")
    _SetCampaignString = _SetCampaignFloat = _SetCampaignInt

    # talks and the journal
    def _GetScriptParam(self, its, name):
        return self.given.get(name, "")

    def _SetCustomToken(self, its, number, words):
        self.tokens[number] = words

    def journal(self, quest, entry, who, back=False):
        """The game remembers the entry in a variable, too, and conditions ask for that"""
        name = f"NW_JOURNAL_ENTRY{quest}"
        if back or entry > int(who.has.get(name, 0) or 0):
            who.has[name] = entry
            self.tell(f"{who} reads in the journal: {quest}, entry {entry}")

    def _AddJournalQuestEntry(self, its, quest, entry, who, party=1, everyone=0, back=0):
        if one := self.everyone.get(who):
            self.journal(quest, entry, one, back)
        else:
            self.tell(f"nobody reads {quest} in the journal: whoever shall read it isn't there", "wrong")

    def _RemoveJournalQuestEntry(self, its, quest, who, *_):
        if one := self.everyone.get(who):
            one.has[f"NW_JOURNAL_ENTRY{quest}"] = 0
            self.tell(f"{quest} is gone from the journal of {one}")

    # who and where
    def near(self, tag, kinds=None):
        those = [one for one in self.everyone.values() if one.tag == tag and not one.gone and one is not self.me and (kinds is None or one.kind in kinds)]
        return those

    def tagged(self, tag, n, kinds, near=None):
        those = self.near(tag, kinds)
        if near and near.area:
            those = sorted((one for one in those if one.area is near.area), key=lambda one: math.dist(one.at, near.at))
        if 0 <= n < len(those):
            return those[n].number
        if n <= 0 and tag:
            self.tell(f'nothing with the tag "{tag}" is there', "note")
        return NOBODY

    def _GetObjectByTag(self, its, tag, n=0):
        return self.me.number if n == 0 and tag and self.me.tag == tag else self.tagged(tag, n, None)

    def _GetNearestObject(self, its, kinds=32767, who=0, n=1, *_):
        near = self.everyone.get(who) or self.me
        those = sorted((one for one in self.everyone.values() if near.area and one.area is near.area and one is not near and not one.gone and NUMBER.get(one.kind, 0) & kinds), key=lambda one: math.dist(one.at, near.at))
        return those[n - 1].number if 0 < n <= len(those) else NOBODY

    def listed(self, what, those):
        """The first one of a list that a script goes through, and then the next"""
        self.lists = getattr(self, "lists", {}) | {what: iter([one.number for one in those])}
        return next(self.lists[what], NOBODY)

    def _GetFirstObjectInArea(self, its, area=NOBODY, kinds=32767):
        home = self.everyone.get(area) or self.me.area or (self.me if self.me.kind == "area" else None)
        return self.listed("area", [one for one in self.everyone.values() if home and one.area is home and not one.gone and NUMBER.get(one.kind, 0) & kinds])

    def _GetNextObjectInArea(self, its, *_):
        return next(getattr(self, "lists", {}).get("area", iter(())), NOBODY)

    def _GetFirstArea(self, its):
        return self.listed("areas", [one for one in self.everyone.values() if one.kind == "area"])

    def _GetNextArea(self, its):
        return next(getattr(self, "lists", {}).get("areas", iter(())), NOBODY)

    def _CreateArea(self, its, resref, *_):
        self.tell(f"the game makes a second area like {resref} here, and removes it when it isn't needed any more. Here only the one that was built is played", "note")
        return NOBODY

    def _GetNearestCreature(self, its, first, value, who=0, n=1, *_):
        if n > 1:
            return NOBODY
        if first == self.known.get("CREATURE_TYPE_PLAYER_CHAR") and value:
            return self.player.number
        return self.maybe("another creature near it")

    def _GetDistanceBetween(self, its, first, second):
        one, other = self.everyone.get(first), self.everyone.get(second)
        return math.dist(one.at, other.at) if one and other and one.area and one.area is other.area else self.ask(f"How many meters are between {self.who(first)} and {self.who(second)}?", 2.0, "part") if one and other else 0.0

    def _GetDistanceToObject(self, its, who, *_):
        return self._GetDistanceBetween(its, self.me.number, who)

    def _GetDistanceBetweenLocations(self, its, first, second):
        return math.dist(first.at, second.at) if isinstance(first, Place) and isinstance(second, Place) else 0.0

    def _GetWaypointByTag(self, its, tag):
        return self.tagged(tag, 0, ("waypoint",))

    def _GetNearestObjectByTag(self, its, tag, who=0, n=1):
        return self.tagged(tag, n - 1, None, self.everyone.get(who))

    def _GetIsObjectValid(self, its, who):
        return int(who in self.everyone and not self.everyone[who].gone)

    def _GetModule(self, its):
        return self.module.number

    def _GetArea(self, its, who):
        one = self.everyone.get(who)
        home = one and (one if one.kind == "area" else one.area or (self.me.area if one is self.player else None))
        return home.number if home else NOBODY

    def _GetObjectType(self, its, who):
        return NUMBER.get(self.everyone[who].kind, 0) if who in self.everyone else 0

    def _GetIsPC(self, its, who):
        return int(who == self.player.number)


    def _GetTag(self, its, who):
        return self.everyone[who].tag if who in self.everyone else ""

    def _GetResRef(self, its, who):
        return self.everyone[who].resref if who in self.everyone else ""

    def _GetName(self, its, who, *_):
        one = self.everyone.get(who)
        return "" if not one else "PLAYER" if one is self.player else one.name

    def _SetName(self, its, who, name="", *_):
        if one := self.everyone.get(who):
            self.tell(f"{one} is called {name or 'as before'} now")
            one.name = name or one.name

    def _GetPosition(self, its, who):
        return tuple(self.everyone[who].at) if who in self.everyone else (0.0, 0.0, 0.0)

    def _GetLocation(self, its, who):
        one = self.everyone.get(who)
        return Place(one.area, one.at, one.facing, one) if one else Place(None, (0.0, 0.0, 0.0))

    def _GetObjectUUID(self, its, who):
        """Another one for each, and each time the same"""
        return f"{who:08x}-0000-0000-0000-{who:012x}" if who in self.everyone else ""

    def _Location(self, its, area, at, facing):
        return Place(self.everyone.get(area), at, facing)

    def _GetPositionFromLocation(self, its, place):
        return tuple(place.at) if isinstance(place, Place) else (0.0, 0.0, 0.0)

    def _GetAreaFromLocation(self, its, place):
        return place.area.number if isinstance(place, Place) and place.area else NOBODY

    def _GetFacing(self, its, who):
        return self.everyone[who].facing if who in self.everyone else 0.0

    def _GetFacingFromLocation(self, its, place):
        return place.facing if isinstance(place, Place) else 0.0

    # what comes, goes, and is given
    def _CreateObject(self, its, kind, blueprint, place, *_):
        what, tag = KIND.get(kind, "thing"), next((one for one in _ if isinstance(one, str)), "")
        ending = {"creature": "utc", "item": "uti", "placeable": "utp", "store": "utm", "waypoint": "utw"}.get(what)
        if ending and not self.find(f"{blueprint.lower()}.{ending}"):
            self.tell(f'nothing appears: there is no blueprint "{blueprint}" of the kind {what}', "wrong")
            return NOBODY
        fields = load_gff(bytes(self.find(f"{blueprint.lower()}.{ending}")))[0] if ending else {}
        name = " ".join(part for part in (str(spoken(fields.get(one)) or "").strip() for one in ("FirstName", "LastName", "LocName", "LocalizedName")) if part)
        new = self.new(what, name, tag or str(fields.get("Tag") or ""), blueprint.lower(), area=getattr(place, "area", None), at=getattr(place, "at", (0.0, 0.0, 0.0)), has=variables_of(fields))
        self.tell(f"{new} appears{f' {place}' if getattr(place, 'by', None) else f' at {place}'}")
        return new.number

    def _CreateItemOnObject(self, its, blueprint, who=0, many=1, tag="", *_):
        one = self.everyone.get(who)
        fields = self.find(f"{blueprint.lower()}.uti")
        if not fields or not one:
            self.tell(f'nobody gets an item: {f"there is no item {chr(34)}{blueprint}{chr(34)}" if not fields else "whoever shall have it is not there"}', "wrong")
            return NOBODY
        fields = load_gff(bytes(fields))[0]
        new = self.new("item", str(spoken(fields.get("LocalizedName")) or blueprint), tag or str(fields.get("Tag") or ""), blueprint.lower(), has=variables_of(fields))
        one.items.append(new)
        self.tell(f"{one} gets {f'{many} times ' if many > 1 else ''}{new}")
        return new.number

    def _GetItemPossessedBy(self, its, who, tag):
        one = self.everyone.get(who)
        if not one:
            return NOBODY
        if found := next((item for item in one.items if item.tag == tag and not item.gone), None):
            return found.number
        if not self.ask(f'Does {one} have the item "{tag}"?', 0, "yes"):
            return NOBODY
        one.items.append(self.new("item", tag=tag))
        return one.items[-1].number

    def _GetFirstItemInInventory(self, its, who=0):
        self.turn = iter([item for item in self.everyone[who].items if not item.gone] if who in self.everyone else ())
        return self._GetNextItemInInventory(its)

    def _GetNextItemInInventory(self, its, who=0):
        return next((item.number for item in getattr(self, "turn", iter(()))), NOBODY)

    def _DestroyObject(self, its, who, wait=0.0, *_):
        if one := self.everyone.get(who):
            holder = next((other for other in self.everyone.values() if one in other.items), None)
            self.tell(f"{f'{holder} loses {one}' if holder else f'{one} is gone'}", at=self.now + max(0.0, wait))
            one.gone = one is not self.me  # its own script is still played to the end
            its_end = self.now + max(0.0, wait), next(self.order)
            one.ends = min(one.ends or its_end, its_end)

    def _GetGold(self, its, who=0):
        one = self.everyone.get(who)
        return max(0, one.gold + self.ask(f"The gold of {one}", 100, "number")) if one else 0

    def _GiveGoldToCreature(self, its, who, much):
        if one := self.everyone.get(who):
            one.gold += much
            self.tell(f"{one} gets {much} gold")

    def _TakeGoldFromCreature(self, its, much, who, gone=0):
        if one := self.everyone.get(who):
            had = self._GetGold(its, who)
            one.gold -= min(much, had)
            self.tell(f"{one} loses {min(much, had)} gold" + (f", for more isn't there. {much} were asked" if much > had else "") + ("" if gone or one is self.me else f", and {self.me} has it now"))

    def _GetXP(self, its, who):
        one = self.everyone.get(who)
        return max(0, one.xp + self.ask(f"The experience of {one}", 0, "number")) if one else 0

    def _GiveXPToCreature(self, its, who, much):
        if one := self.everyone.get(who):
            one.xp += much
            self.tell(f"{one} gets {much} experience")

    def _SetXP(self, its, who, much):
        if one := self.everyone.get(who):
            one.xp += much - self._GetXP(its, who)
            self.tell(f"{one} has {much} experience now")

    # magic
    def _ApplyEffectToObject(self, its, lasts, effect, who, long=0.0):
        self.magic(effect, self.who(who), f" for {long:g} seconds" if lasts == 1 else "")

    def _ApplyEffectAtLocation(self, its, lasts, effect, place, long=0.0):
        self.magic(effect, f"the place {place}" if not getattr(place, "by", None) else str(place.by), f" for {long:g} seconds" if lasts == 1 else "")

    def magic(self, effect, whom, long):
        while isinstance(effect, Made) and effect.name in ("ExtraordinaryEffect", "SupernaturalEffect", "MagicalEffect", "UnyieldingEffect", "TagEffect", "HideEffectIcon", "VersusAlignmentEffect", "VersusRacialTypeEffect"):
            effect = effect.given[0]
        if not isinstance(effect, Made) or not effect.name:
            return self.tell(f"an effect that is none is put on {whom}, so nothing happens", "wrong")
        if effect.name == "EffectLinkEffects":
            for one in reversed(effect.given[:2]):
                self.magic(one, whom, long)
            return None
        words = [self.words(value, kind, called) for value, (kind, called) in zip(effect.given, effect.of)]
        if effect.name in ("EffectVisualEffect", "EffectBeam"):
            return self.tell(f"a light is seen at {whom}: {words[0]}{long}", "light")
        if effect.name == "EffectDamage":
            return self.tell(f"{whom} loses {words[0]} hit points: {words[1] if len(words) > 1 else 'magical'} damage")
        if effect.name == "EffectHeal":
            return self.tell(f"{whom} is healed by {words[0]} hit points")
        rule = gamerules.EFFECTS.get(effect.name)
        return self.tell((rule[1].format(whom, harm="") if rule else f"{gamerules.said(self.spaced(effect.name.removeprefix('Effect')))} for {whom}") + (f" ({', '.join(words[:3])})" if words else "") + long)

    # chance, texts of the game
    def _Random(self, its, most):
        return self.ask(f"A number by chance, from 0 to {max(most - 1, 0)}", self.dice.randrange(most) if most > 0 else 0, "number") if most > 0 else 0

    def _GetStringByStrRef(self, its, number, *_):
        return game_text(number) or f"(text {number} of the game)"

    def _Get2DAString(self, its, table, column, row, *_):
        data = self.find(f"{table.lower()}.2da")
        if not data or row < 0:
            return ""
        rows = apart(bytes(data))
        try:
            value = rows.rows[row][rows.column(column)]
        except (IndexError, KeyError, ValueError):
            return ""
        return "" if value in ("****", None) else str(value)


def number_in(text, kind):
    found = re.match(r"\s*[+-]?\d+(\.\d+)?" if kind is float else r"\s*(?:0x[\da-fA-F]+|[+-]?\d+)", text)
    return kind(found[0]) if found and kind is float else int(found[0], 0) if found and "0x" in found[0] else int(found[0]) if found else kind(0)


def fixed(value, wide=18, digits=9):
    return f"{value:{max(0, min(wide, 18))}.{max(0, min(digits, 9))}f}"


class Spell(NamedTuple):
    row: int        # in spells.2da
    name: str
    script: str
    hostile: bool
    level: int      # the innate one
    target: object  # a Thing


def spells(find):
    """[Spell] of spells.2da, with those of the module's haks, by their names. What has no script can't be cast here"""
    data = find("spells.2da")
    if not data:
        return []
    table, out = apart(bytes(data)), []
    at = {name: table.column(name) for name in ("Label", "Name", "ImpactScript", "HostileSetting", "Innate")}
    for n, cells in enumerate(table.rows):
        cell = lambda name, cells=cells: "" if cells[at[name]] in ("****", None) else str(cells[at[name]])  # noqa: E731
        if script := cell("ImpactScript"):
            called = (game_text(int(cell("Name"))) if cell("Name").isdigit() else "") or cell("Label").replace("_", " ")
            out.append(Spell(n, called, script.lower(), cell("HostileSetting") == "1", number_in(cell("Innate"), int), None))
    return sorted(out, key=lambda one: (one.name.lower(), one.row))


def saved(kind):
    return lambda world, who, *_: world.ask(f"Does {world.who(who)} make the {kind} save?", 0, "yes")


def round_it(world, *_):
    """Everybody near the target: nobody but the target is known to stand there"""
    world.near_it = iter([world.spell.target.number])
    return next(world.near_it)


CAST = {  # what a script asks while a spell is cast, by the one who casts it at somebody
    "SignalEvent": lambda *_: None, "GetSpellId": lambda world: world.spell.row, "GetSpellTargetObject": lambda world: world.spell.target.number, "GetLastSpellCaster": lambda world: world.player.number,
    "GetSpellTargetLocation": lambda world: Place(world.spell.target.area, world.spell.target.at, 0.0, world.spell.target), "GetSpellCastItem": lambda world: NOBODY, "GetMetaMagicFeat": lambda world: 0,
    "GetCasterLevel": lambda world, *_: world.ask("The level of whoever casts it", 10, "number"), "GetLastSpellCastClass": lambda world: 10, "GetSpellSaveDC": lambda world: 10 + world.spell.level + 4,
    "FortitudeSave": saved("Fortitude"), "ReflexSave": saved("Reflex"), "WillSave": saved("Will"),
    "GetReflexAdjustedDamage": lambda world, much, who, *_: much // 2 if saved("Reflex")(world, who) else much,
    **{name: lambda world, who, *_: world.ask(f"Does it hit {world.who(who)}? 0: no, 1: yes, 2: critically", 1, "number") for name in ("TouchAttackRanged", "TouchAttackMelee")},
    "ResistSpell": lambda world, by, who: world.ask(f"Does {world.who(who)} resist it by spell resistance?", 0, "yes"),
    "GetFirstObjectInShape": round_it, "GetNextObjectInShape": lambda world, *_: next(getattr(world, "near_it", iter(())), NOBODY),
    **{name: lambda world, who, *_: int(world.foe(who)) for name in ("GetIsEnemy", "GetIsReactionTypeHostile")}, **{name: lambda world, who, *_: int(not world.foe(who)) for name in ("GetIsFriend", "GetFactionEqual", "GetIsReactionTypeFriendly", "GetIsNeutral")},
}


def length(v):
    return math.sqrt(sum(one * one for one in v))


def safe(do):
    """What the game answers with 0 instead of an error"""
    def run(*given):
        try:
            return float(do(*given))
        except (ValueError, OverflowError, ZeroDivisionError):
            return 0.0
    return run


PLAIN = {  # they only reckon, and nothing happens in the world
    "IntToString": str, "FloatToString": fixed, "IntToFloat": float, "FloatToInt": lambda one: machine.whole(int(one)), "StringToInt": lambda one: machine.whole(number_in(one, int)), "StringToFloat": lambda one: number_in(one, float),
    "IntToHexString": lambda one: f"0x{one % machine.WIDE:08x}", "ObjectToString": lambda one: f"{one:x}", "GetStringLength": len, "GetStringUpperCase": str.upper, "GetStringLowerCase": str.lower,
    "GetStringLeft": lambda text, many: text[:max(many, 0)], "GetStringRight": lambda text, many: text[-many:] if many > 0 else "", "GetSubString": lambda text, at, many=0: "" if at < 0 else text[at:] if many < 0 else text[at:at + many],
    "FindSubString": lambda text, what, at=0: text.find(what, max(at, 0)), "InsertString": lambda text, what, at: text[:at] + what + text[at:], "abs": lambda one: machine.whole(abs(one)), "fabs": abs,
    "sqrt": safe(math.sqrt), "pow": safe(math.pow), "log": safe(math.log), "cos": safe(lambda one: math.cos(math.radians(one))), "sin": safe(lambda one: math.sin(math.radians(one))), "tan": safe(lambda one: math.tan(math.radians(one))),
    "acos": safe(lambda one: math.degrees(math.acos(one))), "asin": safe(lambda one: math.degrees(math.asin(one))), "atan": safe(lambda one: math.degrees(math.atan(one))),
    "Vector": lambda x=0.0, y=0.0, z=0.0: (x, y, z), "VectorMagnitude": length, "VectorNormalize": lambda v: tuple(one / (length(v) or 1) for one in v), "VectorToAngle": lambda v: math.degrees(math.atan2(v[1], v[0])) % 360,
    "AngleToVector": lambda one: (math.cos(math.radians(one)), math.sin(math.radians(one)), 0.0), "RoundsToSeconds": lambda one: 6.0 * one, "TurnsToSeconds": lambda one: 60.0 * one, "HoursToSeconds": lambda one: 120.0 * one,
    "FeetToMeters": lambda one: one * 0.3048, "YardsToMeters": lambda one: one * 0.9144,
}


def hangs_at(world, script):
    """Who has this script -> the first of them, and all their names"""
    out = []
    for one in world.everyone.values():
        if one.kind == "area" or one.resref:
            ending = {"creature": "utc", "placeable": "utp", "door": "utd", "trigger": "utt", "area": "are", "encounter": "ute", "store": "utm"}.get(one.kind)
            data = world.files.get(f"{one.resref}.{ending}")
            if data and script in {str(value).lower() for value in load_gff(bytes(data))[0].values() if isinstance(value, str)}:
                out.append(one)
    return out


def short(done):
    """The same in a few words, for whoever wrote the script and has no window"""
    said = f"It answers {'TRUE' if done['says'] else 'FALSE'}" if done["says"] is not None else ""
    seen, out = [words + (f" (after {at:g} s)" if at else "") for at, words, kind in done["lines"] if kind != "light"], []
    while seen and sum(map(len, out)) < 420 and len(out) < 9:
        out.append(seen.pop(0))
    out += [f"and {len(seen)} more"] * bool(seen)
    asked = [f"{one['words']} {({0: 'no', 1: 'yes'}.get(one['now'], one['now']) if one['kind'] == 'yes' else one['now'])!s}".strip() for one in done["asked"]]
    if done["wrong"]:
        out.append(f"LOOK, then it stops: {done['wrong']}")
    if not (out or said):
        return "Played without the game: nothing happens." + (f" Taken for granted: {'; '.join(asked[:6])}." if asked else "")
    return "Played without the game: " + "; ".join([said] * bool(said) + out) + "." + (f" Taken for granted: {'; '.join(asked[:6])}{f' and {len(asked) - 6} more' if len(asked) > 6 else ''}." if asked else "")


def cast(number, files, find, answers=None, at=None):
    """The player casts the spell of this row of spells.2da at somebody of the module, "area/kind/number", or at a stranger -> as in played, with "spell": its name"""
    spell = next((one for one in spells(find) if one.row == int(number)), None)
    if not spell:
        return {"lines": [], "asked": [], "says": None, "wrong": f"There is no spell {number} with a script", "by": "", "short": "", "spell": ""}
    def ready(world):
        world.me = world.player
        world.spell = spell._replace(target=world.at_place(at) or world.new("creature", called="the target"))
    return played(spell.script, files, find, answers, ready=ready) | {"spell": spell.name}


def played(script, files, find, answers=None, me=None, ready=None):
    """For compiler.TRIES: {"short": all of it in a few words, "lines": [[seconds, words, kind]], "asked": [question], "says": what a condition answers or None, "wrong": "" or why it stopped, "by": who has it} of a script of the module"""
    script = script.lower()
    try:
        world = World(files, find, answers)
    except Trouble as err:
        return {"lines": [], "asked": [], "says": None, "wrong": str(err), "by": "", "short": ""}
    world.me = me and (world.at_place(me) or next((one for one in world.everyone.values() if me in (one.tag, one.name)), None)) or next(iter(hangs_at(world, script)), None) or world.new("creature", called="whoever has this script")
    says, wrong = None, ""
    if ready:
        ready(world)
    try:
        says = world.play(script)
    except Trouble as err:
        wrong = str(err)
    except (IndexError, TypeError, ValueError, AttributeError, KeyError) as err:
        wrong = f"It loses track of its own values here ({type(err).__name__}). Often a variable is declared inside of a case, and another case jumps past it: put {{ }} around what belongs to each case"
    done = {"lines": sorted(([round(at, 2), words, kind] for at, words, kind in world.lines), key=lambda one: one[0]), "asked": [*world.asked.values()], "says": says, "wrong": wrong, "by": str(world.me)}
    return done | {"short": short(done)}
