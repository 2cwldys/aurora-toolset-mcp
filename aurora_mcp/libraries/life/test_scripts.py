"""Tests of what the scripts of this library decide: they are compiled from their sources and run here, without the game, by the machine for compiled scripts that comes with the package nwn. The world is made
up: a few numbers for each creature, and a list of all that was said and done. What moves, sounds and fights look like only the game can show."""
import io
import re
import sys
import unittest
import zlib
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]  # the engine, and its library
import find_game  # noqa: F401  must come before nwn.environ is used
from nwn.nwscript import Object, VMType, langspec
from nwn.nwscript.asm import Auxcode, Opcode
from nwn.nwscript.comp import Compiler
from nwn.nwscript.vm import VM, Script
from nwn.nwscript.vm._stack import Stack
from nwn.types import Vector

import doing
import terrain
import test_smallgame

NOBODY = Object.INVALID
NOTICE, SPELL, ATTACKED, HURT, ROBBED, ROUND, TALK, BEAT, DIES, OPENED = 5001, 5002, 5003, 5004, 5005, 5006, 5007, 5000, 5010, 9008
built = {}


def source(name):
    file = doing.SCRIPTS / name
    return file.read_bytes().replace(b"\r\n", b"\n") if file.is_file() else test_smallgame.functions().get(name)


def compiled(name):
    if name not in built:
        built[name] = Compiler(source, debug_info=True).compile(f"{name}.nss")[:2]
    return built[name]


OWN_KINDS = {Auxcode[f"TYPE_ENGST{n}"]: VMType(kind) for n, kind in enumerate(("effect", "event", "location", "talent", "itemproperty", "sqlquery", "cassowary", "json"))}
known = VMType.python_type
VMType.python_type = lambda self: known(self) if self not in (VMType.ITEMPROPERTY, VMType.LOCATION, VMType.EVENT, VMType.TALENT, VMType.SQLQUERY, VMType.CASSOWARY, VMType.JSON) else object  # the package forgot what it takes for these


class Copies(Stack):
    """The package puts the same number into two places, and what is added to one is added to both then"""
    def assign(self, src, dst):
        super().assign(src, dst)
        one = self._stack[dst if dst < len(self._stack) else -1]
        self._stack[min(dst, len(self._stack) - 1)] = type(one)(one.type, one.value)


class Machine(VM):
    """The machine of the package, with what it lacks: a jump that is counted from the wrong place, vectors, and actions that are done later"""
    def __init__(self, name, world, me):
        ncs, ndb = compiled(name)
        super().__init__(Script(io.BytesIO(ncs), io.StringIO(ndb.decode() if isinstance(ndb, bytes) else ndb)), langspec.read(io.StringIO(source("nwscript.nss").decode())), world)
        self.object_self, self._stack, self.name, self.world = me, Copies(), name, world

    def _exec(self, i):
        here = self.ip - 2 - i.extra_len
        if i.op == Opcode.JNZ:
            if self._stack.pop_int() != 0:
                self.ip = here + i.extra[0]
        elif i.op == Opcode.RUNSTACK_ADD and i.aux in OWN_KINDS:  # room for one of the kinds that only the game knows
            self._stack.push_vmtype(OWN_KINDS[i.aux], None)
        elif i.op in (Opcode.ADD, Opcode.SUB) and i.aux == Auxcode.TYPETYPE_VECTOR_VECTOR:
            b, a = ([self._stack.pop_float() for _ in range(3)][::-1] for _ in range(2))
            for one, other in zip(a, b):
                self._stack.push_float(one + other if i.op == Opcode.ADD else one - other)
        elif i.op == Opcode.STORE_STATE:
            base, top = i.extra[0] // 4, i.extra[1] // 4
            kept = [[type(one)(one.type, one.value) for one in those] for those in (self._stack._stack[self._bp - base:self._bp], self._stack._stack[self.sp - top:self.sp])]  # as they are now: a loop counts on
            self.later = here + i.aux.value, *kept
        elif i.op == Opcode.EXECUTE_COMMAND:
            what, args = self._spec.functions[i.extra[0]], []
            for one in what.args:
                args.append(self.later if one.ty == VMType.ACTION else Vector(*[self._stack.pop_float() for _ in range(3)][::-1]) if one.ty == VMType.VECTOR else self._stack.pop_vmtype(one.ty))
            self.world.machine = self
            gives = getattr(self.world, what.name)(*args)
            for value in (gives or (0.0, 0.0, 0.0)) if what.return_type == VMType.VECTOR else ():
                self._stack.push_float(float(value))
            if what.return_type not in (VMType.VOID, VMType.VECTOR):
                self._stack.push_vmtype(what.return_type, gives)
        else:
            super()._exec(i)

    def go_on(self, later, me):
        """Does an action that was put off"""
        other = Machine(self.name, self.world, me)
        at, base, top = later
        for one in (*base, *top):
            other._stack.push(type(one)(one.type, one.value))
        other._bp, other.ip = len(base), at
        other.run(from_start=False)


class World:
    """All that a script can ask for. beings: {number: {what is known of it}}. did: what was done, in order"""
    def __init__(self, me, *others, **more):
        self.beings = {Object(n): {"name": "Somebody", "tag": f"T{n}", "is": {}, "x": 0.0, "area": Object(900), "items": [], "slots": {}, **one} for n, one in enumerate((me, *others), 1)}
        self.beings[Object(900)] = {"name": "Hall", "tag": "HALL", "is": {}}
        self.me, self.did, self.waits, self.now, self.event = Object(1), [], [], 0.0, {}
        self.vars, self.kept = {(Object(1), key): value for key, value in me.get("vars", {}).items()}, {}
        self.links = {}
        self.about = {"hour": 12, "rain": 0, "night": 0, **more}

    def happens(self, event, script="au_react", **about):
        """Runs the script for an event -> what was done"""
        self.event, begun = {"event": event, **about}, len(self.did)
        Machine(script, self, self.me).run()
        return self.did[begun:]

    def passes(self, seconds):
        """Time goes by, and what was put off is done -> what was done"""
        end, begun = self.now + seconds, len(self.did)
        while due := sorted((one for one in self.waits if one[0] <= end), key=lambda one: one[0])[:1]:
            self.waits.remove(due[0])
            self.now = due[0][0]
            due[0][1]()
        self.now = end
        return self.did[begun:]

    def __getattr__(self, name):
        """What nobody asks about here is only written down"""
        if name.startswith("_"):
            raise AttributeError(name)
        return lambda *args: self.did.append((name, *args))

    def one(self, who):
        return self.beings.get(who, {})

    # ---- what it is asked -----------------------------------------------------------------------------------
    GetCurrentlyRunningEvent = lambda self, _: self.event["event"]
    GetLastOpenedBy = GetLastPerceived = GetLastSpellCaster = GetLastAttacker = GetLastDamager = GetLastDisturbed = GetLastSpeaker = GetLastKiller = lambda self, *_: self.event.get("who", NOBODY)
    GetLastPerceptionSeen = lambda self: int(not self.event.get("gone"))
    GetLastPerceptionVanished = lambda self: int(bool(self.event.get("gone")))
    GetLastSpellHarmful = lambda self: int(bool(self.event.get("harm")))
    GetInventoryDisturbType = lambda self, _: 0 if self.event.get("gives") else 2
    GetInventoryDisturbItem = lambda self, _: self.event.get("gives", NOBODY)
    GetListenPatternNumber = lambda self: -1
    GetMaster = lambda self, who: self.one(who).get("master", NOBODY)
    GetIsObjectValid = lambda self, who: int(who in self.beings)
    GetIsPC = lambda self, who: int(bool(self.one(who).get("pc")))
    GetIsDM = GetIsInCombat = IsInConversation = GetPlotFlag = GetCurrentAction = lambda self, *_: 0
    GetIsDead = lambda self, who: int(bool(self.one(who).get("dead")))
    GetIsEnemy = lambda self, who, _: int(bool(self.one(who).get("enemy")))
    GetIsFriend = lambda self, who, _: int(bool(self.one(who).get("friend")))
    GetCommandable = GetObjectType = lambda self, *_: 1
    GetObjectSeen = GetObjectHeard = lambda self, *_: int(not self.about.get("hides"))
    GetName = lambda self, who, _: self.one(who).get("name", "")
    GetTag = lambda self, who: self.one(who).get("tag", "")
    GetArea = lambda self, who: self.one(who).get("area", NOBODY)
    GetGender = lambda self, who: self.one(who).get("gender", 0)
    GetRacialType = lambda self, who: self.one(who).get("race", 6)
    GetSubRace = lambda self, who: self.one(who).get("subrace", "")
    GetHitDice = lambda self, who: self.one(who).get("level", 1)
    GetAlignmentGoodEvil = lambda self, who: self.one(who).get("good", 1)
    GetAlignmentLawChaos = lambda self, who: self.one(who).get("law", 1)
    GetLevelByClass = lambda self, kind, who: self.one(who).get("classes", {}).get(kind, 0)
    GetItemInSlot = lambda self, slot, who: self.one(who).get("slots", {}).get(slot, NOBODY)
    GetBaseItemType = lambda self, item: self.one(item).get("kind", 1)
    GetItemStackSize = lambda self, item: 1
    GetObjectUUID = lambda self, who: f"{who.id:08x}-0000-0000-0000-{who.id:012x}"
    GetClassByPosition = lambda self, n, who: ([*self.one(who).get("classes", {})] + [255] * 8)[n - 1]
    Get2DAString = lambda self, table, column, row: ""
    GetTimeHour = lambda self: self.about["hour"]
    GetTimeMinute = lambda self: int(self.now) // 60
    GetTimeSecond = lambda self: int(self.now) % 60
    GetCalendarDay = lambda self: 1
    HoursToSeconds = lambda self, hours: hours * 3600.0
    GetWeather = lambda self, area: self.about["rain"]
    GetIsNight = lambda self: self.about["night"]
    GetIsDusk = lambda self: 0
    Random = lambda self, most: 0
    GetPosition = lambda self, who: (self.one(who).get("x", 0.0), 0.0, 0.0)
    GetDistanceToObject = lambda self, who, me: self.GetDistanceBetween(who, me)

    def GetDistanceBetween(self, a, b):
        return abs(self.beings[a]["x"] - self.beings[b]["x"]) if a in self.beings and b in self.beings else -1.0

    def GetFirstItemInInventory(self, who):
        self.left = list(self.one(who).get("items", ()))
        return self.GetNextItemInInventory(who)

    def GetNextItemInInventory(self, who):
        return self.left.pop(0) if self.left else NOBODY

    def near(self, those, me, n):
        found = sorted((who for who in self.beings if who != me and those(self.beings[who]) and "x" in self.beings[who]), key=lambda who: self.GetDistanceBetween(who, me))
        return found[n - 1] if len(found) >= n else NOBODY

    def GetNearestCreature(self, kind, value, me, n, *_):
        return self.near(lambda one: one.get("pc") if kind == 1 else not one.get("dead") and not one.get("door"), me, n)

    def GetNearestObject(self, kind, me, n):
        return self.near(lambda one: one.get("door"), me, n) if kind == 8 else NOBODY

    def GetNearestObjectByTag(self, tag, me, n):
        return self.near(lambda one: one["tag"] == tag, me, n)

    # ---- texts, numbers, and what is remembered ---------------------------------------------------------------
    GetStringLowerCase = lambda self, text: text.lower()
    GetStringLeft = lambda self, text, n: text[:n]
    GetStringRight = lambda self, text, n: text[-n:] if n else ""
    GetSubString = lambda self, text, at, n: text[at:at + n]
    GetStringLength = lambda self, text: len(text)
    FindSubString = lambda self, text, part, at: text.find(part, at)
    IntToString = lambda self, n: str(n)
    IntToHexString = lambda self, n: f"0x{n & 0xFFFFFFFF:08x}"
    StringToInt = lambda self, text: int((re.match(r"\s*-?\d+", text) or [0])[0])
    IntToFloat = lambda self, n: float(n)
    FloatToInt = lambda self, n: int(n)
    HashString = lambda self, text: zlib.crc32(text.encode())
    ObjectToString = lambda self, who: f"{who.id:x}"
    GetLocalInt = lambda self, who, name: int(self.vars.get((who, name), 0))
    GetLocalString = lambda self, who, name: str(self.vars.get((who, name), ""))
    GetLocalObject = lambda self, who, name: self.links.get((who, name), NOBODY)  # a number and an object of the same name are two in the game, too
    SetLocalObject = lambda self, who, name, value: self.links.__setitem__((who, name), value)
    DeleteLocalObject = lambda self, who, name: self.links.pop((who, name), None) and None
    GetCampaignInt = lambda self, base, name, _: self.kept.get(name, 0)
    SetLocalInt = SetLocalString = lambda self, who, name, value: self.vars.__setitem__((who, name), value)
    DeleteLocalInt = lambda self, who, name: self.vars.pop((who, name), None) and None
    SetCampaignInt = lambda self, base, name, value, _: self.kept.__setitem__(name, value)
    ExecuteScript = lambda self, name, who: self.did.append(("script", name))
    SpeakString = lambda self, text, volume: self.did.append(("says", text))
    ActionAttack = lambda self, who, _: self.did.append(("attacks", self.machine.object_self, who))
    ActionPlayAnimation = PlaySound = PlayVoiceChat = SetFacingPoint = ClearAllActions = lambda self, *_: None

    def DelayCommand(self, seconds, later):
        machine, me = self.machine, self.machine.object_self
        self.waits.append((self.now + seconds, lambda: machine.go_on(later, me)))

    def AssignCommand(self, who, later):
        self.machine.go_on(later, who)


def reacts(*rows, **more):
    return {"AU_REACTS": len(rows), **{f"AU_REACT_{n}": row for n, row in enumerate(rows, 1)}, **more}


def player(**more):
    return {"name": "Hero", "tag": "", "pc": True, "x": 5.0, **more}


HERO = Object(2)
says = lambda did: [one[1] for one in did if one[0] == "says"]


class React(unittest.TestCase):
    def meets(self, rows, **hero):
        """What somebody with these reactions says to such a player"""
        world = World({"name": "Guard", "vars": reacts(*rows)}, player(**hero))
        return says(world.happens(NOTICE, who=HERO))

    def test_who_is_meant_by_each_word(self):
        """The table of all words: somebody of whom it is true, and somebody of whom it isn't"""
        item = Object(3)
        races = {word: {"race": n} for n, word in enumerate(("dwarf", "elf", "gnome", "halfling", "half-elf", "half-orc", "human"))}
        classes = {word: {"classes": {n: 1}} for n, word in enumerate(("barbarian", "bard", "cleric", "druid", "fighter", "monk", "paladin", "ranger", "rogue", "sorcerer", "wizard"))}
        higher = {word: {"classes": {n: 1}} for n, word in enumerate(("shadowdancer", "harper", "archer", "assassin", "blackguard", "champion", "weaponmaster", "palemaster", "shifter", "defender", "disciple"), 27)}
        for words, yes, no in ((races, None, None), (classes, None, None), (higher, None, None), *(({word: fits}, fits, other) for word, fits, other in (
                ("woman", {"gender": 1}, {"gender": 0}), ("man", {"gender": 0}, {"gender": 1}), ("good", {"good": 4}, {"good": 5}), ("evil", {"good": 5}, {"good": 1}), ("lawful", {"law": 2}, {"law": 3}), ("chaotic", {"law": 3}, {"law": 2}),
                ("enemy", {"enemy": 1}, {}), ("friend", {"friend": 1}, {}), ("level10+", {"level": 10}, {"level": 9}), ("level5-", {"level": 5}, {"level": 6}), ("kin:drow", {"subrace": "Drow"}, {"subrace": "Elf"}), ("not:elf", {"race": 0}, {"race": 1}),
                ("elf woman", {"race": 1, "gender": 1}, {"race": 1})))):
            for word, fits in words.items():
                with self.subTest(word):
                    self.assertEqual(self.meets([f"sees {word} | Yes."], **fits), ["Yes."])
                    for other in [no] if yes else [about for name, about in words.items() if name != word]:
                        self.assertEqual(self.meets([f"sees {word} | Yes."], **other), [])
        for word, slots, items, meant in (("armed", {4: item}, [], True), ("armed", {}, [item], False), ("wears:red_cloak", {6: item}, [], True), ("wears:red_cloak", {}, [item], False), ("has:red_cloak", {}, [item], True), ("member:red", {}, [item], True)):
            world = World({"name": "Guard", "vars": reacts(f"sees {word} | Yes.")}, player(slots=slots, items=items), {"name": "Red Cloak", "x": 50.0})
            self.assertEqual(says(world.happens(NOTICE, who=HERO)), ["Yes."] * meant, word)
        world = World({"name": "Guard", "vars": reacts("sees member:thieves_guild | Yes.")}, player())
        world.vars[HERO, "thieves_guild"] = 1  # as a quest sets it
        self.assertEqual(says(world.happens(NOTICE, who=HERO)), ["Yes."])
        world = World({"name": "Guard", "vars": reacts("sees armed | Yes.")}, player(slots={4: item}), {"name": "Torch", "kind": 15, "x": 50.0})
        self.assertEqual(says(world.happens(NOTICE, who=HERO)), [])

    def test_the_first_that_fits_is_done(self):
        rows = ["sees dwarf woman | My lady.", "sees dwarf | Cousin!", "sees | Move along."]
        self.assertEqual([self.meets(rows, **hero) for hero in ({"race": 0, "gender": 1}, {"race": 0}, {"race": 1})], [["My lady."], ["Cousin!"], ["Move along."]])

    def test_a_visit_counts_once_and_the_second_time_is_known(self):
        world = World({"name": "Marta", "vars": reacts("sees time3 | Three!", "sees again | You again!", "sees new | Hello!")}, player())
        self.assertEqual(says(world.happens(NOTICE, who=HERO)), ["Hello!"])
        world.passes(20)
        self.assertEqual(says(world.happens(NOTICE, who=HERO)), [])
        for line in ("You again!", "Three!", "You again!"):
            world.passes(200)
            self.assertEqual(says(world.happens(NOTICE, who=HERO)), [line])

    def test_from_far_away_it_waits_until_they_are_near(self):
        world = World({"name": "Guard", "vars": reacts("sees | Halt!")}, player(x=25.0))
        self.assertEqual(says(world.happens(NOTICE, who=HERO)), [])
        self.assertEqual(says(world.passes(6)), [])
        world.beings[HERO]["x"] = 6.0
        self.assertEqual(says(world.passes(4)), ["Halt!"])

    def test_who_stole_and_who_fought_is_remembered(self):
        for event, more, word in ((ROBBED, {}, "thief"), (ATTACKED, {}, "attacker"), (SPELL, {"harm": True}, "attacker")):
            world = World({"name": "Marta", "vars": reacts(f"sees {word} | Out!", AU_KEEP=1)}, player())
            self.assertEqual(says(world.happens(NOTICE, who=HERO)), [])
            world.happens(event, who=HERO, **more)
            self.assertEqual(len(world.kept), 2)  # how often they met, and that: in the campaign, for ever
            self.assertTrue(all(len(name) <= 32 and "Hero" not in name for name in world.kept), world.kept)
            world.passes(200)
            self.assertEqual(says(world.happens(NOTICE, who=HERO)), ["Out!"])

    def test_what_a_called_wolf_does_is_remembered_of_whoever_called_it(self):
        """The player let a wolf bite the guard, sent it away and was greeted like a friend"""
        for event, more, word in ((ATTACKED, {}, "attacker"), (HURT, {}, "attacker"), (SPELL, {"harm": True}, "attacker"), (ROBBED, {}, "thief")):
            world = World({"name": "Marta", "vars": reacts(f"sees {word} | Out!")}, player(), {"name": "Wolf", "master": Object(4)}, {"name": "Hired Sword", "master": HERO})
            self.assertEqual(says(world.happens(NOTICE, who=HERO)), [])
            world.happens(event, who=Object(3), **more)  # the wolf of a hired sword of the player
            world.passes(200)
            self.assertEqual(says(world.happens(NOTICE, who=HERO)), ["Out!"], word)

    def test_who_let_somebody_be_killed_is_the_killer(self):
        world = World({"name": "Marta", "vars": reacts("dies | Avenge me! | -> calls guard")}, player(), {"name": "Wolf", "master": HERO, "x": 3.0}, {"name": "City Guard", "x": 12.0})
        did = world.happens(DIES, who=Object(3))
        self.assertEqual((says(did), [one for one in did if one[0] == "attacks"]), (["Avenge me!"], [("attacks", Object(4), HERO)]))

    def test_a_drawn_weapon_has_ten_seconds(self):
        sword = Object(3)
        for puts_away in (False, True):
            world = World({"name": "Guard", "vars": reacts("weapon | Put that away! | -> attacks after 10")}, player(slots={4: sword}), {"name": "Sword", "x": 5.0})
            self.assertEqual(says(world.happens(BEAT)), ["Put that away!"])
            self.assertEqual(world.happens(BEAT), [])  # said once
            self.assertEqual([one for one in world.passes(9) if one[0] == "attacks"], [])
            if puts_away:
                world.beings[HERO]["slots"] = {}
            self.assertEqual([one for one in world.passes(3) if one[0] == "attacks"], [] if puts_away else [("attacks", Object(1), HERO)])

    def test_who_is_attacked_calls_the_guards_and_runs(self):
        rows = reacts("attacked or robbed | Help! | -> calls guard | -> runs away", AU_NEXT_ATTACKED="nw_c2_default5", AU_NEXT_HURT="my_hurt", AU_NEXT_ROBBED="x2_def_ondisturb")
        world = World({"name": "Baker", "vars": rows}, player(), {"name": "City Guard", "x": 12.0}, {"name": "Cook", "x": 3.0}, {"name": "Guard far away", "x": 60.0})
        did = world.happens(ATTACKED, who=HERO)
        self.assertEqual([one for one in did if one[0] == "attacks"], [("attacks", Object(3), HERO)])
        self.assertIn(("ActionMoveToObject", Object(3), 1, 2.0), did)
        self.assertNotIn(("script", "nw_c2_default5"), did)  # that one would let her fight
        self.assertEqual(says(did), ["NW_I_WAS_ATTACKED", "Help!"])  # silently, so that others hear of it as ever
        self.assertEqual(says(world.happens(HURT, who=HERO)), [])  # no cry with every blow
        self.assertIn(("script", "my_hurt"), world.did)
        alone = World({"name": "Baker", "vars": rows}, player(), {"name": "Door", "x": -8.0, "door": True})
        self.assertIn(("ActionMoveToObject", Object(3), 1, 1.0), alone.happens(ROBBED, who=HERO))
        nowhere = World({"name": "Baker", "vars": rows}, player())
        self.assertIn(("ActionMoveAwayFromObject", HERO, 1, 30.0), nowhere.happens(ATTACKED, who=HERO))

    def test_an_opened_chest_tells_who_watches_it(self):
        for hides in (0, 1):
            world = World({"name": "Chest", "tag": "CHEST", "vars": {"AU_WATCH_1": "BAKER", "AU_WATCH_2": "COOK", "AU_NEXT_OPENED": "my_open"}}, player(), {"name": "Baker", "tag": "BAKER", "x": 3.0}, {"name": "City Guard", "x": 12.0},
                          {"name": "Cook", "tag": "COOK", "x": 2.0}, {"name": "Baker far away", "tag": "BAKER", "x": 60.0}, hides=hides)
            for number, rows in ((3, ("opened | Thief! | -> calls guard", "robbed | My purse!")), (5, ("robbed | My purse!",)), (6, ("opened | Me, too!",))):
                world.vars |= {(Object(number), key): value for key, value in reacts(*rows).items()}
            did = world.happens(OPENED, who=HERO)
            self.assertEqual(did[0], ("script", "my_open"))
            self.assertEqual((says(did), [one for one in did if one[0] == "attacks"]), ([], []) if hides else (["Thief!"], [("attacks", Object(4), HERO)]))
            self.assertEqual(says(world.happens(OPENED, who=HERO)), [])  # open and shut, and it isn't said each time

    def test_two_scripts_in_a_circle_come_to_an_end(self):
        world = World({"name": "Chest", "tag": "CHEST", "vars": {"AU_WATCH_1": "BAKER", "AU_NEXT_OPENED": "au_ambush"}}, player(), {"name": "Baker", "tag": "BAKER", "x": 3.0})
        world.vars |= {(Object(3), key): value for key, value in reacts("opened | Thief!").items()}
        world.ExecuteScript = lambda name, who: (world.did.append(("script", name)), Machine("au_react", world, who).run()) and None  # that one runs this one first
        self.assertEqual(world.happens(OPENED, who=HERO), [("script", "au_ambush"), ("says", "Thief!")])

    def test_the_script_before_runs_first(self):
        world = World({"name": "Guard", "vars": reacts("sees | Hello!", AU_NEXT_SEES="my_sees")}, player())
        self.assertEqual(world.happens(NOTICE, who=HERO)[:2], [("script", "my_sees"), ("says", "Hello!")])

    def test_people_of_the_place_are_only_met_by_name(self):
        world = World({"name": "Page", "vars": reacts("sees @king | *bows*", "sees | Hello!")}, {"name": "The King", "x": 4.0}, {"name": "Cook", "x": 4.0})
        self.assertEqual((says(world.happens(NOTICE, who=Object(2))), says(world.happens(NOTICE, who=Object(3)))), (["*bows*"], []))

    def test_of_two_guards_one_speaks(self):
        world = World({"name": "Guard", "vars": reacts("sees | Halt!")}, player(), {"name": "Guard", "x": 1.0})
        for key, value in reacts("sees | Halt!").items():
            world.vars[Object(3), key] = value
        first = says(world.happens(NOTICE, who=HERO))
        world.me = Object(3)
        self.assertEqual((first, says(world.happens(NOTICE, who=HERO))), (["Halt!"], []))

    def test_who_goes_is_seen_off_once(self):
        world = World({"name": "Marta", "vars": reacts("leaves | Bye.")}, player())
        self.assertEqual(says(world.happens(NOTICE, who=HERO, gone=True)), [])  # never met
        world.happens(NOTICE, who=HERO)
        world.passes(10)
        self.assertEqual([says(world.happens(NOTICE, who=HERO, gone=True)) for _ in range(2)], [["Bye."], []])

    def test_the_dog_eats_and_follows(self):
        meat = Object(3)
        world = World({"name": "Dog", "vars": reacts("fed | *wags* | -> follows", AU_NEXT_TALK="nw_c2_default4")}, player(items=[meat]), {"name": "Some Meat", "x": 5.0})
        self.assertEqual(world.happens(TALK, who=HERO)[:2], [("DestroyObject", meat, 0.0), ("says", "*wags*")])
        self.assertEqual(world.links[Object(1), "AU_LEADER"], HERO)
        self.assertIn(("ActionForceFollowObject", HERO, 2.5), world.happens(BEAT))
        world.beings[HERO]["items"] = []
        self.assertEqual(world.happens(TALK, who=HERO), [("script", "nw_c2_default4")])

    def test_the_shop_and_its_hours(self):
        for hours, open_at in (("8-18", {8, 12, 17}), ("20-4", {20, 23, 0, 3})):
            for hour in (0, 3, 4, 7, 8, 12, 17, 18, 20, 23):
                world = World({"name": "Trader", "vars": {"AU_OPEN": hours, "AU_CLOSED": "We are closed.", "AU_SHOP": "BREAD", "AU_NEXT_TALK": "nw_c2_default4"}}, player(), {"tag": "BREAD", "x": 1.0}, hour=hour)
                self.assertEqual(world.happens(TALK, who=HERO), [("OpenStore", Object(3), HERO, 0, 0), ("SpeakOneLinerConversation", "", HERO)] if hour in open_at else [("says", "We are closed.")], (hours, hour))
        world = World({"name": "Trader", "vars": {"AU_OPEN": "8-18", "AU_NEXT_TALK": "nw_c2_default4"}}, player())  # without a store its conversation begins as ever
        self.assertEqual(world.happens(TALK, who=HERO), [("script", "nw_c2_default4")])

    def test_rain_and_hours_are_said_once_and_only_to_somebody(self):
        world = World({"name": "Maid", "vars": reacts("rain | Oh no!", "hour13 | Lunch!")}, player())
        self.assertEqual(says(world.happens(BEAT)), [])
        world.about["rain"] = 1
        self.assertEqual([says(world.happens(BEAT)) for _ in range(2)], [["Oh no!"], []])
        world.about["hour"] = 13
        self.assertEqual([says(world.happens(BEAT)) for _ in range(2)], [["Lunch!"], []])
        world = World({"name": "Maid", "vars": reacts("rain | Oh no!")}, player(x=80.0), rain=1)
        self.assertEqual(says(world.happens(BEAT)), [])


class Now(unittest.TestCase):
    """What au_life does at which hour"""
    def test_rain_goes_before_the_hour_and_the_hour_before_the_night(self):
        own = {"AU_DO": "work", "AU_DO_N": "sleep", "AU_DO_R": "stand", "AU_HOURS_1": "12-14", "AU_HOURS_2": "22-2"}
        for hour, rain, night, wanted in ((9, 0, 0, ""), (12, 0, 0, "_H1"), (14, 0, 0, ""), (12, 1, 0, "_R"), (12, 2, 0, "_R"), (3, 0, 1, "_N"), (3, 1, 1, "_N"), (23, 0, 1, "_H2"), (1, 0, 1, "_H2"), (2, 0, 1, "_N")):
            world = World({"vars": own}, hour=hour, rain=rain, night=night)
            world.GetLocalLocation = world.GetAreaFromLocation = lambda *_: None
            self.assertEqual(self.now(world), wanted, (hour, rain, night))
        self.assertEqual(self.now(World({"vars": {"AU_DO": "work"}}, hour=12, rain=1, night=1)), "")

    @staticmethod
    def now(world):
        class Placeless(Machine):
            """Now() asks for the weather of a location, which this machine has no kind of value for"""
            def _exec(self, i):
                if i.op == Opcode.EXECUTE_COMMAND and self._spec.functions[i.extra[0]].name in ("GetLocalLocation", "GetAreaFromLocation"):
                    if self._spec.functions[i.extra[0]].name == "GetAreaFromLocation":
                        self._stack.push_object(Object(900))
                    else:
                        self._stack.pop_object()
                        self._stack.pop_string()
                else:
                    super()._exec(i)
        return Placeless("au_life", world, Object(1)).call("Now")


class Moves(unittest.TestCase):
    """AU_DO names a movement that a hak brought along, see the library animations"""
    class Stage(World):
        """Where somebody stands who was never moved"""
        GetAttackTarget = GetSittingCreature = lambda self, *_: NOBODY
        GetLocation = GetLocalLocation = lambda self, *_: None
        GetDistanceBetweenLocations = GetLocalFloat = lambda self, *_: 0.0
        StringToFloat = lambda self, text: float((re.match(r"\s*\d+(?:\.\d+)?", text) or [0])[0])
        turns = 0

        def Random(self, most):
            self.turns += 1
            return self.turns % most

        def ActionPlayAnimation(self, number, speed=1.0, seconds=0.0):
            self.did.append(("plays", number, round(seconds, 1)))

    def plays(self, does, beats, **player_):
        world = self.Stage({"name": "Smith", "vars": {"AU_DO": does}}, player(**player_))
        return [one for _ in range(beats) for one in [*world.happens(BEAT, "au_life"), *world.passes(6)] if one[0] == "plays"]

    def test_who_fights_for_practice_strikes_with_what_they_hold(self):
        """ "Three orcs fight each other": they only stood there. No function shows a stroke, so it takes the place of the taunt for as long as it lasts"""
        class Yard(self.Stage):
            Random = lambda self, most, *_: 2 % most
            GetNearestCreature = lambda self, _, value, who, n=1, *more: Object(n + 1) if n < 3 else NOBODY
            GetDistanceToObject = lambda self, who, *_: 1.5 if who != NOBODY else -1.0
            GetItemInSlot = lambda self, slot, who=0: self.holds
            GetIsObjectValid = lambda self, who, *_: who != NOBODY
            GetBaseItemType = lambda self, item, *_: 28 if item != NOBODY else 256
            PlaySound = lambda self, name, *_: self.did.append(("sounds", name[:-1]))
            PlayAnimation = lambda self, number, *_: self.did.append(("shows", number))
        for holds, stroke, sound in ((NOBODY, "nwslasho", "cb_ht_fleshleth"), (Object(700), "1hslasho", "cb_ht_bladeplat")):
            world = Yard({"name": "Orc", "vars": {"AU_DO": "spar"}}, player(x=3.0), {"name": "Orc", "tag": "FOE"})
            world.holds, world.vars[Object(3), "AU_DO"] = holds, "spar"
            did = [*world.happens(BEAT, "au_life"), *world.passes(6)]
            self.assertEqual([one[2:] for one in did if one[0] == "ReplaceObjectAnimation"], [("taunt", stroke)] * 3 + [("taunt", "")])
            self.assertEqual([one for one in did if one[0] in ("shows", "sounds")][:2], [("shows", 108), ("sounds", sound)] if sound else [])
    def test_one_goes_on_all_the_time(self):
        self.assertEqual(self.plays("move63 hammer", 4, x=3.0), [("plays", 63, 36000.0)])

    def test_who_is_on_a_stage_stays_as_high_as_it_is(self):
        """After a long movement or a fight somebody was put back to the ground, in the middle of the boards"""
        class High(self.Stage):
            GetLocalFloat = lambda self, _, name: 0.72 if name == "AU_HIGH" else 0.0
        world = High({"name": "Bard", "vars": {"AU_DO": "move63 lute", "AU_STILL": 1}}, player(x=3.0))
        self.assertEqual([round(one[3], 2) for one in world.happens(BEAT, "au_life") if one[0] == "SetObjectVisualTransform"], [0.72])

    def test_an_animal_does_not_snore_like_a_man(self):
        """A cat that slept by the fire snored with the voice of a man"""
        class Loud(self.Stage):
            PlaySound = lambda self, name: self.did.append(("sounds", name))
            EffectVisualEffect = ApplyEffectToObject = lambda self, *_: None
            Random = lambda self, most: 0
        for race, sounds in ((6, ["as_pl_snoringm1"]), (8, [])):
            world = Loud({"name": "Sleeper", "race": race, "vars": {"AU_DO": "sleep"}}, player(x=3.0))
            did = [one for _ in range(2) for one in [*world.happens(BEAT, "au_life"), *world.passes(6)]]  # it lies down, and then it sleeps
            self.assertEqual([one[1] for one in did if one[0] == "sounds"], sounds)

    def test_it_goes_on_also_if_nobody_sees_it(self):
        self.assertEqual(self.plays("move63 hammer", 2, x=80.0), [("plays", 63, 36000.0)])

    def test_another_comes_now_and_then_for_as_long_as_it_takes(self):
        self.assertEqual({*self.plays("move64 3.4 yawn", 40, x=3.0)}, {("plays", 64, 3.4)})
        self.assertLess(len(self.plays("move64 3.4 yawn", 40, x=3.0)), 40)


class Compiled(unittest.TestCase):
    def test_the_files_are_what_the_sources_say(self):
        """With the real nwscript.nss: the compiler of the package gives the same bytes as the toolset does"""
        try:
            nwscript = terrain.found_file("nwscript.nss")[0]
        except (ValueError, OSError):  # GitHub has no game
            self.skipTest("needs the installed game")
        find = lambda name: nwscript if name == "nwscript.nss" else source(name)
        for name in (file.stem for file in doing.SCRIPTS.glob("*.nss")):
            self.assertEqual(Compiler(find, debug_info=False).compile(f"{name}.nss")[0], (doing.SCRIPTS / f"{name}.ncs").read_bytes(), name)

    def test_every_script_of_ours_calls_the_functions_of_the_game(self):
        """A compiled script calls a function by its number in nwscript.nss. The short list for tests has other numbers, and whatever is compiled with it does something else in the game"""
        try:
            nwscript = terrain.found_file("nwscript.nss")[0]
        except (ValueError, OSError):  # GitHub has no game
            self.skipTest("needs the installed game")
        engine = Path(terrain.__file__).resolve().parent
        own = {file.name: file for file in engine.rglob("au_*.nss")}
        find = lambda name: nwscript if name == "nwscript.nss" else own[name].read_bytes().replace(b"\r\n", b"\n") if name in own else terrain.found_file(name)[0]
        those = [file for file in engine.rglob("au_*.ncs") if f"{file.stem}.nss" in own]
        self.assertGreater(len(those), 30)
        for file in those:
            with self.subTest(file.stem):
                self.assertIn(file.read_bytes(), [Compiler(find, debug_info=more).compile(f"{file.stem}.nss")[0] for more in (True, False)])


if __name__ == "__main__":
    unittest.main()
