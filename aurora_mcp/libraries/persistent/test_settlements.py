"""Tests of settlements that players run: what a sentence says, what is written into the module, changed and taken off again, and whether it comes out so. The scripts of the finished module are played here with several players and a real
database, without the game, by the machine for scripts of the library "life". What the game itself does with it nobody knows from this"""
import functools
import hashlib
import io
import math
import re
import sqlite3
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), *(str(HERE.parent / name) for name in ("levels", "life", "shops", "encounters", "campaigns", "doors", "gamescripts", "persistent"))]
import test_harness as base  # noqa: E402, F401  (first: it keeps the tests away from the user's own files)
from nwn import gff  # noqa: E402
from nwn.types import FileMagic  # noqa: E402
from nwn.nwscript import Effect, Location, Object, Vector, langspec  # noqa: E402
from nwn.nwscript.comp import Compiler  # noqa: E402
from nwn.nwscript.vm import Script, VM  # noqa: E402

import demands  # noqa: E402
import dialogs  # noqa: E402
import module_check  # noqa: E402
import paper  # noqa: E402
import partcheck  # noqa: E402
import shelf  # noqa: E402
import test_scripts  # noqa: E402
import test_shops  # noqa: E402
import test_smallgame  # noqa: E402
import tilesense  # noqa: E402
import townasked  # noqa: E402
import towns  # noqa: E402
import townwords  # noqa: E402
from module_check import load_gff, packed, variables_of  # noqa: E402

if not shelf.SHELF:
    shelf.load()
SCRIPTS, NOBODY = HERE / "scripts", Object.INVALID
LOADS, ENTERS, LEAVES, AIMS, COMES, USED, KNOCKS, DIES = 3002, 3004, 3005, 3018, 4002, 9012, 10014, 9002
WEEK, DAY = 604800, 86400
MORE = """
void SetCustomToken(int n, string s); sqlquery SqlPrepareQueryCampaign(string a, string b); void SqlBindInt(sqlquery q, string a, int n); void SqlBindString(sqlquery q, string a, string b); void SqlBindObject(sqlquery q, string a, object o, int b=FALSE);
int SqlStep(sqlquery q); int SqlGetInt(sqlquery q, int n); string SqlGetString(sqlquery q, int n); string SqlGetError(sqlquery q); object SqlGetObject(sqlquery q, int n, location l, object o=OBJECT_INVALID, int b=FALSE);
void EnterTargetingMode(object o, int n=OBJECT_TYPE_ALL, int a=0, int b=0); object GetTargetingModeSelectedObject(); object GetLastPlayerToSelectTarget(); object GetPCSpeaker(); object GetClickingObject();
int EVENT_SCRIPT_MODULE_ON_MODULE_LOAD=3002; int EVENT_SCRIPT_MODULE_ON_PLAYER_TARGET=3018; int EVENT_SCRIPT_DOOR_ON_FAIL_TO_OPEN=10014; int SKILL_BLUFF=23; int SKILL_PERFORM=11; int DAMAGE_POWER_ENERGY=20;
"""


@functools.cache
def nwscript():
    """What the scripts call: the small game of the engine has most of it, the rest is said here"""
    text, more = test_smallgame.functions()["nwscript.nss"].decode(), []
    for line in re.findall(r"[^;]+;", MORE + EXTRA):
        name = re.search(r"(\w+)\s*(?:\(|=)", line)[1]
        if not re.search(rf"\b{name}\b\s*(?:\(|=)", text):
            more.append(line.strip())
    return (text + "\n" + "\n".join(more) + "\n").encode()


EXTRA = """
int GetIsDMPossessed(object o); int GetSkillRank(int n, object o=OBJECT_SELF, int b=FALSE); int d20(int n=1); void GiveGoldToCreature(object o, int n); int GetHasInventory(object o); int GetIdentified(object o); int GetGoldPieceValue(object o);
int GetItemCursedFlag(object o); int GetPlotFlag(object o=OBJECT_SELF); int GetItemPropertyType(itemproperty ip); int GetItemPropertySubType(itemproperty ip); int GetItemPropertyCostTable(itemproperty ip); int GetItemPropertyCostTableValue(itemproperty ip);
itemproperty GetFirstItemProperty(object o); itemproperty GetNextItemProperty(object o); int GetIsItemPropertyValid(itemproperty ip); string GetStringByStrRef(int n, int g=0); object GetFirstPC(int b=TRUE); object GetNextPC(int b=TRUE);
void ActionStartConversation(object o, string s="", int a=FALSE, int b=TRUE); string FloatToString(float f, int n=18, int d=9); int GetCalendarYear(); int GetCalendarMonth(); int GetCalendarDay(); void SetCalendar(int a, int b, int c);
void SetTime(int a, int b, int c, int d); string GetResRef(object o); object GetFirstArea(); object GetNextArea(); int GetCurrentHitPoints(object o=OBJECT_SELF); effect EffectDamage(int n, int a=8, int b=0); void SetLocked(object o, int b);
void ActionOpenDoor(object o, int b=FALSE); void DeleteLocalString(object o, string s); object GetWaypointByTag(string s); object GetItemPossessor(object o, int b=FALSE); object GetLastUsedBy(); object GetEnteringObject(); object GetExitingObject();
int GetObjectType(object o); int GetItemStackSize(object o); void TakeGoldFromCreature(int n, object o, int b=FALSE); int GetGold(object o=OBJECT_SELF); void SendMessageToPC(object o, string s); int FindSubString(string a, string b, int n=0);
int GetStringLength(string s); string GetStringLeft(string s, int n); string GetSubString(string s, int a, int b); float StringToFloat(string s); int StringToInt(string s); int GetIsDM(object o); object GetObjectByTag(string s, int n=0); object CreateArea(string a, string b="", string c="");
int DestroyArea(object o); object GetFirstObjectInArea(object o=OBJECT_INVALID, int n=-1); object GetNextObjectInArea(object o=OBJECT_INVALID, int n=-1); void SetPlotFlag(object o, int n); float GetGroundHeight(location l); void SetName(object o, string s="");
void SetItemStackSize(object o, int n); void WriteTimestampedLogEntry(string s); object GetLastKiller(); object CreateObject(int n, string s, location l, int b=FALSE, string t=""); float cos(float f); float sin(float f); float IntToFloat(int n);
int EVENT_SCRIPT_PLACEABLE_ON_DEATH=9002; string GetTag(object o); void SetLocalObject(object o, string s, object v); object GetLocalObject(object o, string s); void DeleteLocalObject(object o, string s);
"""


def source(name):
    file = SCRIPTS / name
    return file.read_bytes().replace(b"\r\n", b"\n") if file.is_file() else nwscript() if name == "nwscript.nss" else None


@functools.cache
def built(name):
    ncs, ndb = Compiler(source, debug_info=True).compile(f"{name}.nss")[:2]
    return ncs, ndb.decode() if isinstance(ndb, bytes) else ndb


@functools.cache
def known():
    return langspec.read(io.StringIO(nwscript().decode()))


class Machine(test_scripts.Machine):
    """The machine of the library life, with these scripts and what they call"""
    def __init__(self, name, world, me):
        ncs, ndb = built(name)
        VM.__init__(self, Script(io.BytesIO(ncs), io.StringIO(ndb)), known(), world)
        self.object_self, self._stack, self.name, self.world = me, test_scripts.Copies(), name, world

    def go_on(self, later, me):
        other = Machine(self.name, self.world, me)
        at, first, top = later
        for one in (*first, *top):
            other._stack.push(type(one)(one.type, one.value))
        other._bp, other.ip = len(first), at
        other.run(from_start=False)


class Question:
    """A query of the game, as sqlite has it"""
    def __init__(self, base_, sql):
        self.base, self.sql, self.given, self.rows, self.row, self.wrong = base_, sql, {}, None, None, ""


class Town(test_scripts.World):
    """The finished module on a server, with players. The same database goes on when the server starts again"""
    def __init__(self, files, base=None, now=1_800_000_000):
        super().__init__({"name": "Module", "tag": "MODULE"})
        self.module, self.next, self.files, self.root, self.clock = Object(1), 900, files, load_gff(files["module.ifo"])[0], now
        self.base = base or sqlite3.connect(":memory:", isolation_level=None)
        self.base.create_function("strftime", 2, lambda form, when: str(self.clock))
        self.beings = {self.module: {"name": "Module", "tag": "MODULE", "items": []}}
        self.vars, self.tokens, self.date, self.talks, self.said_with = {(self.module, name): value for name, value in variables_of(self.root).items()}, {}, [1372, 1, 1, 8], None, {}
        self.areas = {}
        for name in sorted(files):
            if name.endswith(".git"):
                self.areas[name[:-4]] = self.opens(name[:-4], name[:-4].upper(), name[:-4])

    def opens(self, code, tag, title):
        """An area of the module, or one more copy of it"""
        root = load_gff(self.files[f"{code}.git"])[0]
        area = self.new(name=title, tag=tag, code=code, fields=load_gff(self.files[f"{code}.are"])[0])
        self.vars |= {(area, key): value for key, value in variables_of(root).items()}
        for kind in ("Creature List", "Placeable List", "WaypointList", "Door List"):
            for one in root.get(kind) or ():
                who = self.new(name=towns.questing.name_of(one), tag=str(one.get("Tag", "")), at=spot(area), fields=one, area=area, kind=kind)
                self.vars |= {(who, key): value for key, value in variables_of(one).items()}
        return area

    def new(self, **about):
        self.next += 1
        self.beings[who := Object(self.next)] = {"items": [], **about}
        return who

    # ---- what happens
    def runs(self, event, me=None, **about):
        fields = {LOADS: "Mod_OnModLoad", ENTERS: "Mod_OnClientEntr", LEAVES: "Mod_OnClientLeav", AIMS: "Mod_OnPlrTarget", COMES: "OnEnter", USED: "OnUsed", KNOCKS: "OnFailToOpen", DIES: "OnDeath"}
        script, begun = str((self.beings[me]["fields"] if me else self.root).get(fields[event]) or ""), len(self.did)
        assert script == "au_town", (event, script)
        self.script("au_town", me or self.module, event=event, **about)
        return self.did[begun:]

    def script(self, name, me, **event):
        before, self.event = self.event, {"event": 0, **event}
        machine = Machine(name, self, me)
        machine.run()
        self.event = before
        return machine

    def player(self, name, key="", gold=1000, area="millbrook", **more):
        """Somebody comes into the game"""
        who = self.new(name=name, tag="", pc=True, uuid=f"u-{name}", key=key or f"k-{name}", gold=gold, hp=30, area=self.areas[area], at=spot(self.areas[area]), **more)
        self.runs(ENTERS, who=who)
        if str(self.beings[self.areas[area]]["fields"].get("OnEnter") or ""):  # an area without a settlement asks nobody
            self.runs(COMES, me=self.areas[area], who=who)
        self.passes(3)
        return who

    def goes(self, who, area):
        self.beings[who] |= {"area": self.areas[area], "at": spot(self.areas[area])}
        self.runs(COMES, me=self.areas[area], who=who)
        self.passes(3)

    def item(self, who, name, worth, **more):
        self.beings[who]["items"].append(it := self.new(name=name, tag=name.upper(), worth=worth, item=True, **more))
        return it

    def later(self, days):
        self.clock += round(days * DAY)

    # ---- the talk, as the game leads it: the line, those answers whose script says yes, and what the chosen one does
    def says(self, who, to, **params):
        params = params or {"begins": "1"}
        self.said_with, self.speaker = params, who
        if not run_question(Machine("au_town_if", self, to)):
            self.talks, self.said_with = None, {}
            return None
        answers = []
        for n in range(towns.SLOTS):
            self.said_with = {"answer": str(n)}
            if not run_question(Machine("au_town_if", self, to)):
                break
            answers.append(self.tokens[towns.TOKEN + 1 + n])
        self.talks = who, to, answers
        self.said_with = {}
        return self.tokens[towns.TOKEN - 1] + self.tokens[towns.TOKEN]

    def talk(self, who, to, *path):
        """-> (what is said at last, the answers one can give then). path: what the player chooses, by its first words"""
        said = self.says(who, to)
        for words in path:
            assert self.talks, f"nobody listens to {words!r}"
            n = next((n for n, one in enumerate(self.talks[2]) if one.startswith(words)), None)
            assert n is not None, f"nobody can say {words!r}: {said!r} {self.talks[2]}"
            self.said_with, self.speaker = {"answer": str(n)}, who
            self.script("au_town", to)
            said = self.says(who, to, nothing="1")
        return said, self.talks[2] if self.talks else []

    def clicks(self, who, at):
        """In the way in which one clicks on something with the cursor for it"""
        self.runs(AIMS, who=who, at=at)
        self.passes(1)

    def told(self, who):
        return [one[2] for one in self.did if one[0] == "told" and one[1] == who]

    def thing(self, front, n=0, area=None):
        return [who for who, one in self.beings.items() if self.vars.get((who, "AU_FRONT")) == front and (area is None or one["area"] == self.areas[area])][n]

    def clerk(self, town="MILLBROOK"):
        return next(who for who, one in self.beings.items() if one.get("kind") == "Creature List" and self.vars.get((who, "AU_TOWN")) == town)

    def sql(self, sql, *given):
        row = self.base.execute(sql, given).fetchone()
        return row[0] if row and len(row) == 1 else row

    # ---- the database
    SqlPrepareQueryCampaign = lambda self, name, sql: Question(name, sql)
    SqlGetError = lambda self, q: q.wrong
    SqlGetInt = lambda self, q, n: int(q.row[n] or 0)
    SqlGetString = lambda self, q, n: "" if q.row[n] is None else str(q.row[n])

    def SqlBindString(self, q, name, value):
        q.given[name[1:]] = value

    SqlBindInt = SqlBindString

    def SqlBindObject(self, q, name, item, state):
        assert state
        q.given[name[1:]] = repr({key: value for key, value in self.beings[item].items()} | {"vars": {key: value for (who, key), value in self.vars.items() if who == item}}).encode()

    def SqlStep(self, q):
        if q.rows is None:
            missing = set(re.findall(r"@(\w+)", q.sql)) ^ set(q.given)
            assert not missing, (q.sql, missing)  # the game calls that a fault, too
            q.rows = self.base.execute(q.sql, q.given)  # what is wrong with it is seen here: the game would only write it into its log
        q.row = q.rows.fetchone()
        return int(q.row is not None)

    def SqlGetObject(self, q, n, where, who, state):
        one = eval(q.row[n].decode())
        its = one.pop("vars")
        self.beings[who]["items"].append(it := self.new(**one))
        self.vars |= {(it, key): value for key, value in its.items()}
        return it

    # ---- what the scripts ask for
    GetScriptParam = lambda self, name: self.said_with.get(name, "")
    GetPCSpeaker = lambda self: self.speaker
    SetCustomToken = lambda self, n, text: self.tokens.__setitem__(n, text)
    GetLastKiller = GetLastPlayerToSelectTarget = GetEnteringObject = GetExitingObject = GetClickingObject = GetLastUsedBy = lambda self: self.event["who"]
    GetTargetingModeSelectedObject = lambda self: self.event["at"]
    GetModule = lambda self: self.module
    GetIsDM = lambda self, who: int(bool(self.one(who).get("dm")))
    GetIsDMPossessed = GetItemCursedFlag = GetHasInventory = lambda self, who: 0
    GetPlotFlag = lambda self, who: int(bool(self.one(who).get("plot")))
    SetPlotFlag = lambda self, who, on: self.beings[who].__setitem__("plot", bool(on))
    SetName = lambda self, who, name="": self.beings[who].__setitem__("name", name)
    SetItemStackSize = lambda self, it, n: self.beings[it].update(worth=self.beings[it]["worth"] * n // self.beings[it].get("stack", 1), stack=n)
    GetItemStackSize = lambda self, it: self.beings[it].get("stack", 1)
    GetGroundHeight = lambda self, where: 0.0
    WriteTimestampedLogEntry = lambda self, text: self.did.append(("log", text))
    IntToFloat = lambda self, n: float(n)
    cos, sin = (lambda self, f: math.cos(math.radians(f))), (lambda self, f: math.sin(math.radians(f)))
    GetIdentified = lambda self, it: int(not self.one(it).get("unknown"))
    GetGoldPieceValue = lambda self, it: self.beings[it]["worth"]
    GetItemPossessor = lambda self, it, *_: next((who for who, one in self.beings.items() if it in one["items"]), NOBODY)
    GetObjectType = lambda self, who: 2 if self.one(who).get("item") else 1
    GetFirstItemProperty = GetNextItemProperty = lambda self, it: None
    GetIsItemPropertyValid = lambda self, ip: 0
    GetPCPublicCDKey = lambda self, who, single: self.beings[who]["key"]
    GetObjectUUID = lambda self, who: self.beings[who].get("uuid", f"x{who.id}")
    GetArea = lambda self, who: self.one(who).get("area", NOBODY)
    GetGold = lambda self, who: self.beings[who]["gold"]
    GetResRef = lambda self, who: self.beings[who]["code"]
    GetLocation = lambda self, who: self.beings[who]["at"]
    GetPosition = lambda self, who: tuple(self.beings[who]["at"].position)
    GetFacing = lambda self, who: self.beings[who]["at"].orientation
    GetCurrentHitPoints = lambda self, who: self.beings[who]["hp"]
    GetSkillRank = lambda self, skill, who, _: self.beings[who].get("skill", 0)
    d20 = lambda self, n: 10
    GetWaypointByTag = lambda self, tag: next((who for who, one in self.beings.items() if one["tag"] == tag), NOBODY)
    GiveGoldToCreature = lambda self, who, n: self.beings[who].__setitem__("gold", self.beings[who]["gold"] + n)
    TakeGoldFromCreature = lambda self, n, who, _: self.beings[who].__setitem__("gold", self.beings[who]["gold"] - n)
    SendMessageToPC = lambda self, who, text: self.did.append(("told", who, text))
    DeleteLocalString = lambda self, who, name: self.vars.pop((who, name), None) and None
    FloatToString = lambda self, f, *_: f"{f:18.9f}"
    StringToFloat = lambda self, text: float(text or 0)
    GetStringLeft = lambda self, text, n: text[:n]
    Location = lambda self, area, at, facing: Location(Vector(*at), facing, area)
    Vector = lambda self, x, y, z: (x, y, z)
    GetCalendarYear, GetCalendarMonth, GetCalendarDay, GetTimeHour = (lambda self, n=n: self.date[n] for n in range(4))
    SetCalendar = lambda self, *date: self.date.__setitem__(slice(0, 3), date)
    SetTime = lambda self, hour, *_: self.date.__setitem__(3, hour)
    SetLocked = lambda self, door, on: self.beings[door].__setitem__("locked", bool(on))
    ActionOpenDoor = lambda self, door, _: self.beings[door].__setitem__("open", True)
    ActionCloseDoor = lambda self, door, _=0: self.beings[door].__setitem__("open", False)
    EffectDamage = lambda self, n, *_: Effect(n)
    ApplyEffectToObject = lambda self, how, effect, who, *_: self.beings[who].__setitem__("hp", self.beings[who]["hp"] - effect.type)
    DestroyObject = lambda self, it, *_: self.waits.append((self.now, lambda: self.destroyed(it)))

    def GetObjectByTag(self, tag, n=0):
        those = [who for who, one in self.beings.items() if one["tag"] == tag]
        return those[n] if n < len(those) else NOBODY

    def CreateObject(self, kind, code, where, _, tag):
        fields = load_gff(self.files[f"{code}.utp"])[0]  # what isn't in the module can't be put there
        return self.new(name=towns.questing.name_of(fields), tag=tag or str(fields["Tag"]), at=where, area=where.area, fields=fields, kind="Placeable List", plot=bool(fields["Plot"]), row=int(fields["Appearance"]))

    def CreateArea(self, code, tag, title):
        return self.opens(code, tag, title) if f"{code}.git" in self.files else NOBODY

    def DestroyArea(self, area):
        if any(one.get("pc") and one.get("area") == area for one in self.beings.values()):
            return -2
        for who in [who for who, one in self.beings.items() if one.get("area") == area]:
            self.beings.pop(who)
        self.beings.pop(area, None)
        return 1

    def GetFirstObjectInArea(self, area, *_):
        self.inside = [who for who, one in self.beings.items() if one.get("area") == area]
        return self.GetNextObjectInArea(area)

    def GetNextObjectInArea(self, *_):
        return self.inside.pop(0) if self.inside else NOBODY

    def destroyed(self, it):
        for one in self.beings.values():
            one["items"] = [other for other in one["items"] if other != it]
        self.beings.pop(it, None)

    def GetFirstPC(self, *_):
        self.players = [who for who, one in self.beings.items() if one.get("pc")]
        return self.GetNextPC()

    def GetNextPC(self, *_):
        return self.players.pop(0) if self.players else NOBODY

    def GetFirstArea(self):
        self.some = list(self.areas.values())
        return self.GetNextArea()

    def GetNextArea(self):
        return self.some.pop(0) if self.some else NOBODY

    def JumpToObject(self, at, *_):
        self.beings[self.machine.object_self] |= {"at": self.beings[at]["at"], "area": self.beings[at]["area"]}

    def JumpToLocation(self, where):
        self.beings[self.machine.object_self] |= {"at": where, "area": where.area}


def run_question(machine):
    """A script that answers yes or no: the game leaves room for the answer on the stack, and so does this"""
    machine.run()
    return bool(machine._stack.pop_int(0)) if len(machine._stack._stack) else False


def spot(area, x=5.0):
    return Location(Vector(float(x), 0.0, 0.0), 0.0, area)


def made(*sentences, areas=("Millbrook", "Old Road"), before=()):
    """The files of a module with these areas and what came of each sentence -> files, answers"""
    with paper.opened(small_world()) as module:
        for name in areas:
            module.call("new_area", name=name, tileset="tvill", rooms="a hall")
        for tool, given in before:
            module.call(tool, **given)
        told = [said(module.call(one[0], **one[1]) if isinstance(one, tuple) else module.call("use_ready_part", **({"what": one} if isinstance(one, str) else one))) for one in sentences]
        return dict(module.files()), told


def small_world():
    """The small game, and its keep once more as a tileset under the open sky"""
    world = test_shops.world()
    keep = {name: data for name, data in world.files.items() if name in ("tkeep.set", "tkeeppalstd.itp")}
    return world.with_files({name.replace("tkeep", "tvill"): data.replace(b"Interior=1", b"Interior=0").replace(b"TKEEP", b"TVILL") if name.endswith(".set") else data for name, data in keep.items()})


def said(result):
    return result if isinstance(result, str) else "\n".join(map(str, result))


FIRST = "Millbrook becomes a settlement: a mayor, 10 % tax, two store fronts for 50 gold a week"
KEPT = {}


def village(*sentences, **more):
    """made(), once for all tests that want the same"""
    key = repr((sentences, sorted(more.items())))
    if key not in KEPT:
        KEPT[key] = made(*sentences, **more)
    return dict(KEPT[key][0]), KEPT[key][1]


class Sentences(unittest.TestCase):
    def rules(self, words):
        order = townwords.read(words)
        self.assertEqual(order.lost, (), words)
        return dict(order.rules)

    def test_what_a_new_one_has(self):
        order = townwords.read(FIRST)
        self.assertEqual((order.name, order.found, order.stalls, dict(order.rent)), ("Millbrook", True, 2, {"stall": 50}))
        self.assertEqual({key: value for key, value in dict(order.rules).items() if key in ("leader", "seats", "tax")}, {"leader": "Mayor", "seats": 1, "tax": 10} | {key: value for key, value in dict(order.rules).items() if key == "seats"})

    def test_changes(self):
        for words, field, value in (("the tax is now 15 %", "tax", 15), ("a council of three leads the town", "seats", 3), ("no banishment any more", "bans", -1), ("a vote lasts 5 days", "days", 5),
                                    ("it costs 250 gold to become a citizen", "fee", 250), ("only citizens can rent", "own", 1)):
            with self.subTest(words):
                self.assertEqual(self.rules(words).get(field), value)

    def test_more_is_added_and_a_number_is_a_number(self):
        order = townwords.read("two more store fronts and one storage")
        self.assertEqual((order.stalls, order.more), (2, ("stalls",)))

    def test_a_price_says_nothing_about_how_many(self):
        for words, kind in (("a store front costs 80 gold a week", "stall"), ("store fronts cost 80 gold a week", "stall"), ("the rent of a store front is 80 gold a week", "stall"), ("a home for rent costs 80 gold a week", "home")):
            with self.subTest(words):
                order = townwords.read(words)
                self.assertEqual((order.stalls, order.homes, order.rent, order.lost), (-1, (), ((kind, 80),), ()))

    def test_what_is_not_understood_is_said(self):
        self.assertTrue(townwords.read("the tax is 5 % and the houses can fly").lost)


class InAWish(unittest.TestCase):
    def how(self, wish):
        return [one.how for one in demands.heard(wish) if one.how.startswith("use_ready_part(")]

    def test_a_persistent_world_with_a_quest_giver_and_a_settlement(self):
        self.assertEqual(len(self.how("Let's set up a persistent world with a quest giver, and a starting settlement.")), 1)
        self.assertIn("5 % tax", self.how("Make a village by a river. It is a settlement with a mayor and 5 % tax.")[0])

    def test_only_what_is_about_it_goes_along(self):
        for wish, words in (("Millbrook is a starting settlement with a mayor, 5 % tax and three store fronts, and a dragon in a cave.", "Millbrook is a starting settlement with a mayor, 5 % tax and three store fronts"),
                            ("Make a village with a smith. It is run by the players, with a council of three. Nobody can be banished.", "It is run by the players, with a council of three. Nobody can be banished")):
            with self.subTest(wish):
                self.assertEqual([one.words for one in townasked.hears(wish)], [words])
                self.assertEqual(townwords.read(words).lost, ())
                self.assertTrue(townwords.read(words).found)

    def test_a_place_is_only_a_place(self):
        for wish in ("A goblin settlement in the hills", "An abandoned settlement with a well", "Make a small settlement by the sea with five houses"):
            with self.subTest(wish):
                self.assertEqual(townasked.hears(wish), [])


class InTheModule(unittest.TestCase):
    def test_the_whole_of_it(self):
        files, (told,) = village(FIRST)
        root = load_gff(files["module.ifo"])[0]
        own = variables_of(root)
        self.assertEqual((own["AU_TOWNS"], own["AU_TOWN_MILLBROOK"], own["AU_TOWN_MILLBROOK_TAX"]), ("MILLBROOK", "Millbrook", 10))
        self.assertTrue(all(str(root[event]) == "au_town" for event in ("Mod_OnModLoad", "Mod_OnClientEntr", "Mod_OnClientLeav", "Mod_OnPlrTarget")))
        things = [variables_of(one).get("AU_FRONT") for one in load_gff(files["millbrook.git"])[0]["Placeable List"]]
        self.assertEqual([things.count(kind) for kind in ("stall", "vault", "board", "market", "home")], [2, 1, 1, 0, 0])
        self.assertIn("nobody said", told)
        self.assertNotIn("nobody said a tax", told)

    def test_nothing_stands_in_another(self):
        files, _ = village(FIRST)
        spots = [(one["X"], one["Y"]) for one in load_gff(files["millbrook.git"])[0]["Placeable List"] if variables_of(one).get("AU_FRONT")]
        self.assertTrue(all(abs(a[0] - b[0]) + abs(a[1] - b[1]) > 2 for n, a in enumerate(spots) for b in spots[:n]), spots)

    def test_what_stood_at_the_events_runs_first_and_is_back_afterwards(self):
        before = made(before=())[0]
        files, _ = village(FIRST, "the tax is 15 %", "take the settlement off")
        old, new = load_gff(before["module.ifo"])[0], load_gff(files["module.ifo"])[0]
        for event in ("Mod_OnModLoad", "Mod_OnClientEntr", "Mod_OnClientLeav", "Mod_OnPlrTarget"):
            self.assertEqual(str(old.get(event) or ""), str(new.get(event) or ""), event)
        self.assertFalse([name for name in variables_of(new) if name.startswith("AU_TOWN") or name.startswith("AU_NEXT_TOWN")])
        self.assertFalse([one for one in load_gff(files["millbrook.git"])[0].get("Placeable List") or () if variables_of(one).get("AU_FRONT")])
        self.assertNotIn("AU_TOWN", variables_of(load_gff(files["millbrook.git"])[0]))

    def test_a_quest_giver_who_is_the_clerk_keeps_the_quest(self):
        """Once the quest was gone: the talk of the town took the place of it. Whichever comes first, and also when the settlement is taken off"""
        quest, clerk, change, off = ("make_quest", {"what": "Marta has lost her ring in Old Road, for 200 gold"}), "Marta is the clerk of Millbrook", "the tax is 5 %", "take the settlement off"
        person = ("make_person", {"who": "Marta: a miller", "area": "Millbrook"})
        for sentences, before in (((FIRST, clerk, change), (person, quest)), ((FIRST, clerk, quest, change), (person,)), ((FIRST, clerk, quest, change, off), (person,)), ((FIRST, clerk, change, off), (person, quest))):
            with self.subTest(sentences=len(sentences), first=len(before)):
                files, _ = village(*sentences, before=before)
                marta = next(one for one in load_gff(files["millbrook.git"])[0]["Creature List"] if towns.questing.name_of(one) == "Marta")
                answers = [reply["text"] for line in dialogs.lines_in(files[f"{str(marta['Conversation']).lower()}.dlg"]) for reply in line["replies"]]
                self.assertTrue(any(one in ("I will do it.", "Can I help you with anything?") for one in answers), answers)
                self.assertEqual("About the town." in answers, off not in sentences)

    def test_a_home_is_an_ordinary_door_again(self):
        house = {"before": (("new_area", {"name": "Small House", "tileset": "tkeep", "rooms": "a hall", "inside_of": "Millbrook > Exit 1"}),)}
        old, there, gone = (load_gff(village(*words, **house)[0]["millbrook.git"])[0]["Door List"][0] for words in ((), (FIRST, "one home for rent for 30 gold a week"), (FIRST, "one home for rent for 30 gold a week", "no homes for rent")))
        self.assertEqual((there["Locked"], str(there["OnFailToOpen"])), (1, "au_town"))
        for field in ("Locked", "Lockable", "KeyRequired", "Plot", "OpenLockDC", "OnFailToOpen"):
            self.assertEqual(str(old.get(field)), str(gone.get(field)), field)
        self.assertEqual(variables_of(old), variables_of(gone))

    def test_whoever_looks_the_area_over_hears_what_is_broken(self):
        files, _ = village(FIRST)
        self.assertEqual(towns.looked_over(partcheck.of_files(files)), [])
        root = load_gff(files["millbrook.git"])[0]
        root["Creature List"] = type(root["Creature List"])([one for one in root["Creature List"] if "AU_TOWN" not in variables_of(one)])
        found = towns.looked_over(partcheck.of_files(files | {"millbrook.git": packed(root, FileMagic(b"GIT "))}))
        self.assertTrue(any("clerk" in what or "office" in what for _, what in found), found)

    def test_an_area_alone_has_nothing_to_say_about_towns(self):
        """A plan that only shows an area comes without the settings of the module, and every preview of furniture broke off there"""
        files = {name: data for name, data in village(FIRST)[0].items() if name != towns.FILE}
        mine = [ask for ask in (*tilesense.REMARKS, *shelf.LOOSE) if ask.__name__ in ("town_remarks", "town_loose")]
        self.assertEqual([ask(files, *((), "millbrook", "") if ask.__name__ == "town_remarks" else ()) for ask in mine], [[], []])

    def test_changes_leave_the_rest(self):
        files, told = village(FIRST, "the tax is 15 % and a council of three leads it", "two more store fronts, a market for goods, no storage", "a store front costs 80 gold a week")
        own = variables_of(load_gff(files["module.ifo"])[0])
        self.assertEqual((own["AU_TOWN_MILLBROOK_TAX"], own["AU_TOWN_MILLBROOK_SEATS"], own["AU_TOWN_MILLBROOK_FEE"]), (15, 3, 100))
        fronts = [variables_of(one) for one in load_gff(files["millbrook.git"])[0]["Placeable List"] if variables_of(one).get("AU_FRONT")]
        self.assertEqual({kind: sum(one["AU_FRONT"] == kind for one in fronts) for kind in ("stall", "vault", "market", "board")}, {"stall": 4, "vault": 0, "market": 1, "board": 1})
        self.assertEqual({one["AU_RENT"] for one in fronts if one["AU_FRONT"] == "stall"}, {80})
        self.assertEqual(len({one["AU_FRONT_KEY"] for one in fronts if one["AU_FRONT"] == "stall"}), 4)

    def test_the_area_may_be_said_before(self):
        """So a whole wish names it, in which the settlement itself has no name"""
        files, _ = village("In Old Road: a starting settlement. It is persistent")
        own = variables_of(load_gff(files["module.ifo"])[0])
        self.assertEqual((own["AU_TOWN_OLDROAD"], own["AU_TOWN_KEEPS"]), ("Old Road", 1))

    def test_wrong_words_change_nothing(self):
        with paper.opened(small_world()) as module:
            for name in ("Millbrook", "Old Road"):
                module.call("new_area", name=name, tileset="tvill", rooms="a hall")
            for words in ("the tax is 5 %", "a settlement with 5 % tax"):
                with self.subTest(words), self.assertRaises(Exception):
                    module.call("use_ready_part", what=words)
            module.call("use_ready_part", what=FIRST)
            before = dict(module.files())
            for words in ("Millbrook shall fly", "the tax in Bendir is 5 %"):
                with self.subTest(words), self.assertRaises(Exception):
                    module.call("use_ready_part", what=words)
            self.assertIn("10 %", said(module.call("use_ready_part", what="how is it?")))
            self.assertEqual(before, dict(module.files()))

    def test_the_compiled_scripts_are_those_of_the_sources(self):
        shared = b"".join(source(f"{name}.nss") for name in ("au_town_inc", "au_build_inc", "au_build_do_inc", "au_build_if_inc", "au_found_do_inc", "au_found_if_inc"))
        for line in (SCRIPTS / "compiled.txt").read_text().splitlines():
            if line.strip() and not line.startswith("#"):
                name, given = line.split()[:2]
                self.assertEqual(hashlib.sha256(source(f"{name}.nss") + shared).hexdigest(), given, f"{name}.nss was changed and not compiled again")
                self.assertTrue((SCRIPTS / f"{name}.ncs").read_bytes().startswith(b"NCS V1.0"))


class Played(unittest.TestCase):
    """The finished module on a server"""
    def start(self, *more, **how):
        self.town = Town(village(FIRST, *more, **how)[0])
        self.town.runs(LOADS)
        self.clerk = self.town.clerk() if len(self.town.sql("SELECT group_concat(key) FROM town").split(",")) == 1 else None
        return self.town

    def citizens(self, *names):
        out = []
        for name in names:
            out.append(self.town.player(name))
            self.town.talk(out[-1], self.clerk, "I want to be a citizen")
        return out

    def leader(self, *names):
        """The first ones are voted for by all others"""
        those = self.citizens(*names)
        self.town.later(0.01)
        self.town.talk(those[0], self.clerk, "I call the citizens")
        self.town.talk(those[0], self.clerk, "About the vote", "I want to be")
        for one in those[1:]:
            self.town.talk(one, self.clerk, "About the vote", names[0])
        self.town.later(3.1)
        self.town.talk(those[0], self.clerk)
        return those

    def test_the_clerk_opens_the_talk_of_the_town(self):
        town = self.start()
        ann = town.player("Ann")
        talk = str(town.beings[self.clerk]["fields"]["Conversation"]).lower()
        does = [(str(one["Script"]), {str(each["Key"]): str(each["Value"]) for each in one["ActionParams"]}) for one in load_gff(town.files[f"{talk}.dlg"])[0]["ReplyList"]]
        self.assertEqual(does, [("au_town", {"opens": "1"})])
        town.said_with, town.speaker = {"opens": "1"}, ann
        town.script("au_town", self.clerk)
        town.passes(1)
        self.assertTrue(any({"ActionStartConversation", "au_town"} <= {*map(str, one)} for one in town.did), town.did)

    def test_joining_costs_and_fills_the_treasury(self):
        town = self.start()
        ann = town.player("Ann")
        said_, answers = town.talk(ann, self.clerk, "I want to be a citizen")
        self.assertIn("You are a citizen of Millbrook", said_)
        self.assertFalse([one for one in answers if one.startswith("I want to be a citizen")])
        self.assertEqual((town.beings[ann]["gold"], town.sql("SELECT gold FROM town")), (900, 1100))
        poor = town.player("Bert", gold=5)
        self.assertIn("You don't have 100 gold", town.talk(poor, self.clerk, "I want to be a citizen")[0])
        self.assertEqual(town.sql("SELECT town FROM folk WHERE name='Bert'"), "")

    def test_a_vote(self):
        town = self.start()
        ann, bert, cara = self.leader("Ann", "Bert", "Cara")
        self.assertIn("Mayor: Ann", town.talk(bert, self.clerk)[0])
        self.assertIn("To the affairs", " ".join(town.talk(ann, self.clerk)[1]))
        self.assertNotIn("To the affairs", " ".join(town.talk(bert, self.clerk)[1]))
        self.assertNotIn("I call the citizens", " ".join(town.talk(bert, self.clerk)[1]))
        town.later(31)
        self.assertIn("I call the citizens", " ".join(town.talk(bert, self.clerk)[1]))

    def test_one_vote_for_each_player(self):
        town = self.start()
        ann, bert = self.citizens("Ann", "Bert")
        other = town.player("Berta", key="k-Bert")
        town.talk(other, self.clerk, "I want to be a citizen")
        town.later(0.01)
        town.talk(ann, self.clerk, "I call the citizens")
        town.talk(ann, self.clerk, "About the vote", "I want to be")
        town.talk(bert, self.clerk, "About the vote", "Ann")
        town.talk(other, self.clerk, "About the vote", "Ann")
        self.assertEqual(town.sql("SELECT COUNT(*) FROM folk WHERE vote<>''"), 1)
        self.assertIn("Nobody votes for themselves", town.talk(ann, self.clerk, "About the vote", "Ann")[0])
        late = town.player("Late")
        town.later(0.01)
        town.talk(late, self.clerk, "I want to be a citizen")
        self.assertIn("Only those can vote", town.talk(late, self.clerk, "About the vote", "Ann")[0])

    def test_a_store_front(self):
        town = self.start()
        ann, bert = town.player("Ann"), town.player("Bert")
        front = town.thing("stall")
        self.assertIn("It is yours for a week", town.talk(ann, front, "I rent it, for 50 gold")[0])
        self.assertEqual((town.beings[ann]["gold"], town.sql("SELECT gold FROM town")), (950, 1050))
        sword = town.item(ann, "Fine Sword", 200)
        self.assertIsNone(town.talk(ann, front, "I have something to sell")[0])
        town.clicks(ann, sword)
        self.assertEqual(town.beings[ann]["items"], [])
        self.assertIn("is for sale now, for 200 gold", town.told(ann)[-1])
        town.clicks(ann, NOBODY)
        self.assertIn("Fine Sword, 200 gold", " ".join(town.talk(bert, front, "What is there?")[1]))
        town.talk(bert, front, "What is there?", "Fine Sword", "I take it")
        self.assertEqual([town.beings[one]["name"] for one in town.beings[bert]["items"]], ["Fine Sword"])
        self.assertEqual((town.beings[bert]["gold"], town.sql("SELECT purse FROM folk WHERE name='Ann'"), town.sql("SELECT gold FROM town")), (800, 180, 1070))
        self.assertEqual(town.sql("SELECT COUNT(*) FROM goods"), 0)
        town.talk(ann, front, "Give me my gold")
        self.assertEqual((town.beings[ann]["gold"], town.sql("SELECT purse FROM folk WHERE name='Ann'")), (1130, 0))
        self.assertIn("One for each is enough", town.talk(ann, town.thing("stall", 1), "I rent it")[0])

    def test_nobody_sells_what_is_not_theirs(self):
        town = self.start()
        ann, bert = town.player("Ann"), town.player("Bert")
        front = town.thing("stall")
        town.talk(ann, front, "I rent it")
        theirs, plot, unknown = town.item(bert, "Ring", 10), town.item(ann, "Key", 1, plot=True), town.item(ann, "Orb", 900, unknown=True)
        town.talk(ann, front, "I have something to sell")
        for thing, why in ((theirs, "in your own bag"), (plot, "can't be given away"), (unknown, "Nobody knows yet")):
            town.clicks(ann, thing)
            self.assertIn(why, town.told(ann)[-1])
        self.assertEqual(town.sql("SELECT COUNT(*) FROM goods"), 0)

    def test_whoever_does_not_pay_loses_it_but_not_the_goods(self):
        town = self.start()
        ann = town.player("Ann")
        front = town.thing("stall")
        town.talk(ann, front, "I rent it")
        sword = town.item(ann, "Fine Sword", 200)
        town.talk(ann, front, "I have something to sell")
        town.clicks(ann, sword)
        town.later(7.1)
        self.assertIn("This store front is free", town.talk(ann, front)[0])
        self.assertIn("Fine Sword", " ".join(town.talk(ann, town.thing("vault"), "What lies here?")[1]))
        town.talk(ann, town.thing("vault"), "What lies here?", "Fine Sword")
        self.assertEqual(len(town.beings[ann]["items"]), 1)

    def test_the_bank(self):
        town = self.start()
        ann, vault = town.player("Ann"), town.thing("vault")
        town.talk(ann, vault, "100 gold for you")
        self.assertEqual(town.beings[ann]["gold"], 900)
        town.talk(ann, vault, "Give me 1000 gold")
        self.assertEqual((town.beings[ann]["gold"], town.sql("SELECT purse FROM folk")), (1000, 0))

    def test_the_leader_decides(self):
        town = self.start()
        ann, bert, cara = self.leader("Ann", "Bert", "Cara")
        town.talk(ann, self.clerk, "To the affairs", "The tax", "20 %")
        self.assertEqual(town.sql("SELECT tax FROM town"), 20)
        town.talk(ann, self.clerk, "To the affairs", "Pay somebody", "Bert", "500 gold")
        self.assertEqual(town.sql("SELECT purse FROM folk WHERE name='Bert'"), 500)
        self.assertIn("No more than 1000 gold", town.talk(ann, self.clerk, "To the affairs", "Pay somebody", "Bert", "1000 gold")[0])
        town.talk(ann, self.clerk, "To the affairs", "Who helps us", "Cara", "Who is banished")
        self.assertIn("Banish somebody.", town.talk(cara, self.clerk, "To the affairs")[1])
        self.assertNotIn("The tax.", town.talk(cara, self.clerk, "To the affairs")[1])

    def test_what_the_module_says_counts_once(self):
        """The leaders set another tax: the next start of the server doesn't take it back, a new sentence does"""
        town = self.start()
        ann, *_ = self.leader("Ann", "Bert")
        town.talk(ann, self.clerk, "To the affairs", "The tax", "20 %")
        again = Town(town.files, town.base, town.clock)
        again.runs(LOADS)
        self.assertEqual(again.sql("SELECT tax FROM town"), 20)
        changed = Town(village(FIRST, "the tax is 15 %")[0], town.base, town.clock)
        changed.runs(LOADS)
        self.assertEqual(changed.sql("SELECT tax FROM town"), 15)

    def test_banished(self):
        town = self.start()
        ann, bert, cara = self.leader("Ann", "Bert", "Cara")
        town.talk(ann, self.clerk, "To the affairs", "Banish somebody", "Bert", "Yes")
        town.passes(3)
        self.assertEqual(town.beings[bert]["area"], town.areas["oldroad"])
        self.assertEqual(town.sql("SELECT town FROM folk WHERE name='Bert'"), "")
        town.goes(bert, "millbrook")
        self.assertEqual(town.beings[bert]["area"], town.areas["oldroad"])
        town.beings[bert]["area"] = town.areas["millbrook"]
        said_, answers = town.talk(bert, town.thing("stall"))
        self.assertIn("You are banished from Millbrook", said_)
        self.assertEqual(answers, [])
        town.talk(ann, self.clerk, "To the affairs", "Let somebody in", "Bert")
        town.goes(bert, "millbrook")
        self.assertEqual(town.beings[bert]["area"], town.areas["millbrook"])

    def test_nobody_is_banished_where_that_is_not_wanted(self):
        self.start("no banishment")
        ann, *_ = self.leader("Ann", "Bert")
        self.assertNotIn("Banish somebody.", self.town.talk(ann, self.clerk, "To the affairs")[1])

    def test_a_council(self):
        town = self.start("a council of three leads it")
        those = self.citizens("Ann", "Bert", "Cara", "Dora")
        town.later(0.01)
        town.talk(those[0], self.clerk, "I call the citizens")
        for one in those[:3]:
            town.talk(one, self.clerk, "About the vote", "I want to be")
        for one, other in zip(those, ("Bert", "Cara", "Ann", "Ann"), strict=True):
            town.talk(one, self.clerk, "About the vote", other)
        town.later(3.1)
        town.talk(those[3], self.clerk)
        self.assertEqual(town.sql("SELECT COUNT(*) FROM folk WHERE leads=1"), 3)
        self.assertIn("1 more of you has to sign", town.talk(those[0], self.clerk, "To the affairs", "The tax", "20 %")[0])
        self.assertEqual(town.sql("SELECT tax FROM town"), 10)
        town.talk(those[1], self.clerk, "To the affairs", "What has to be signed?", "The tax is 20 %")
        self.assertEqual((town.sql("SELECT tax FROM town"), town.sql("SELECT COUNT(*) FROM motion")), (20, 0))

    def test_goods(self):
        town = self.start("it has a market for goods and uses up 100 gold worth of goods a week")
        ann = town.player("Ann", gold=0)
        market = town.thing("market")
        bread, stone = town.item(ann, "Loaf of Bread", 40), town.item(ann, "Harp", 40)
        town.talk(ann, market, "I sell goods, for 50 %")
        town.clicks(ann, bread)
        self.assertEqual((town.beings[ann]["gold"], town.sql("SELECT kind FROM goods")), (20, "FOOD"))
        town.clicks(ann, stone)
        self.assertIn("no use for Harp", town.told(ann)[-1])
        town.clicks(ann, NOBODY)
        town.later(7.1)
        town.talk(ann, market)
        self.assertEqual((town.sql("SELECT COUNT(*) FROM goods"), town.sql("SELECT gold FROM town")), (0, 980 - 90 - 4 * 150))
        town.later(7)
        town.talk(ann, market)
        self.assertGreater(town.sql("SELECT decay FROM town"), 0)

    def test_two_towns(self):
        town = self.start({"what": "Old Road is a settlement with a mayor and 5 % tax"})
        mill, road = town.clerk("MILLBROOK"), town.clerk("OLD_ROAD") if any(town.vars.get((who, "AU_TOWN")) == "OLD_ROAD" for who in town.beings) else town.clerk("OLDROAD")
        self.clerk = mill
        ann, bert = self.leader("Ann", "Bert")
        cara = town.player("Cara", area="oldroad")
        town.talk(cara, road, "I want to be a citizen")
        town.goes(cara, "millbrook")
        self.assertEqual(town.beings[cara]["area"], town.areas["millbrook"])
        town.talk(ann, mill, "To the affairs", "Our neighbors", "Old Road", "They may trade")
        self.assertEqual(town.sql("SELECT kind FROM tie"), "trade")
        town.goes(bert, "oldroad")
        town.talk(ann, mill, "To the affairs", "Our neighbors", "Old Road", "War!", "War!")
        town.passes(3)
        self.assertIn("at war with Old Road", " ".join(town.told(cara)))
        self.assertIn("at war with Millbrook", " ".join(town.told(bert)))

    def test_a_home(self):
        town = self.start("one home for rent for 30 gold a week", before=(("new_area", {"name": "Small House", "tileset": "tkeep", "rooms": "a hall", "inside_of": "Millbrook > Exit 1"}),))
        ann, bert = town.player("Ann"), town.player("Bert")
        door = next(who for who, one in town.beings.items() if one.get("kind") == "Door List" and town.vars.get((who, "AU_FRONT_KEY")))
        town.runs(KNOCKS, me=door, who=ann)
        self.assertIn("This is for rent", town.told(ann)[-1])
        sign = town.thing("home")
        town.talk(ann, sign, "I rent it, for 30 gold")
        town.runs(KNOCKS, me=door, who=ann)
        self.assertTrue(town.beings[door]["open"])
        town.passes(20)
        self.assertTrue(town.beings[door]["locked"])
        town.beings[door]["open"] = False
        town.runs(KNOCKS, me=door, who=bert)
        self.assertIn("Here lives Ann", town.told(bert)[-1])
        self.assertFalse(town.beings[door]["open"])
        town.talk(ann, sign, "Somebody may come in")
        town.clicks(ann, bert)
        town.runs(KNOCKS, me=door, who=bert)
        self.assertTrue(town.beings[door]["open"])

    def test_after_a_restart(self):
        town = self.start("keep where players stand after a restart")
        ann, *_ = self.leader("Ann", "Bert")
        town.beings[ann] |= {"at": spot(town.areas["oldroad"], 12.5), "area": town.areas["oldroad"], "hp": 11}
        town.date[:] = [1372, 6, 3, 22]
        town.runs(LEAVES, who=ann)
        again = Town(town.files, town.base, town.clock)
        again.runs(LOADS)
        self.assertEqual(again.date, [1372, 6, 3, 22])
        ann = again.player("Ann")
        self.assertEqual((again.beings[ann]["area"], again.beings[ann]["hp"]), (again.areas["oldroad"], 11))
        self.assertAlmostEqual(again.beings[ann]["at"].position.x, 12.5)
        self.assertIn("Mayor: Ann", again.talk(ann, again.clerk())[0])

    def test_a_dungeon_master(self):
        town = self.start()
        bert, = self.citizens("Bert")
        master = town.player("Master", dm=True)
        town.talk(master, self.clerk, "To the affairs", "Name a Mayor", "Bert", "Into office")
        self.assertIn("Mayor: Bert", town.talk(bert, self.clerk)[0])


if __name__ == "__main__":
    unittest.main()
