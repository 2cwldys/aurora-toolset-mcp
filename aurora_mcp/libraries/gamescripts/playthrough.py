"""Somebody plays the module inside our own toolset while it is still being built. The page moves them over the ground, and here is what comes of it: they step on a trigger, open a door or a chest, talk to somebody, buy
something, go to the next area. enacting.py plays the scripts, talking.py the talks. All of it happens in one world, so what somebody remembers, owns or has done is still true ten minutes later.

The deeds of the player are a list, and that list is what is kept. When the module is changed meanwhile, by hand or by an agent, it is played again from the first deed on in the module as it is now: that takes a few
hundredths of a second, and whoever plays stands where they stood, in a module that is newer. Nothing of it is written into the module, and what the game would only do in a fight isn't played."""
import functools
import math
import re
from typing import NamedTuple

import talkbook
from enacting import NOBODY, World, key_of
from machine import Trouble
from module_check import LISTS, load_gff
from palette import spoken
from reading import quests_in
from talking import LOST, Scene

MOST = 2000  # deeds of one who plays
GAMES = {}  # {the name that the page has given it: Kept}
FEW = 4  # of them that are kept: a second window plays its own
PURSE_ASKED = "With how much gold do you begin?"
PURSE = 100  # gold with which one begins, unless "What if?" says otherwise
KNOWN = {"is": "are", "has": "have", "does": "do", "goes": "go", "was": "were"}
COINS = "nw_it_gold001"  # a pile of these is gold as soon as somebody has it
DEEDS = ("begins", "steps", "leaves", "uses", "closes", "takes", "buys", "says", "ends")  # what a player can do
HAVE = ("nw_", "x0_", "x1_", "x2_", "x3_")  # how the game's own scripts begin


@functools.lru_cache(256)
def rows_in(data):
    """{"creature/0": its fields} of all that stands in an area"""
    root = load_gff(data)[0]
    return {f"{kind}/{n}": one for title, kind in LISTS.items() for n, one in enumerate(root.get(title, ()))}


@functools.lru_cache(256)
def fields_in(data):
    return load_gff(data)[0]


def named(row):
    """What the one is called that these fields belong to"""
    return " ".join(part for part in (str(spoken(row.get(one)) or "").strip() for one in ("FirstName", "LastName", "LocName", "LocalizedName")) if part)


class Played(World):
    """The world of somebody who plays. What hasn't happened yet has not happened, so nobody is asked for it. What scripts do with doors, talks, shops and places is kept, so that the page can show it"""
    def __init__(self, files, find, answers=None):
        super().__init__(files, find, answers)
        self.player.called = "you"
        self.keys = {one.number: place for place, one in self.places.items()}
        self.states, self.changes, self.came = {}, [], []  # {key: {"open": .., "locked": .., "gone": ..}}, [[when, key, the same]] since the last deed, [who was made by a script]
        self.begun = self.shop = self.went = None  # what a script has opened: (who speaks, the talk), a store, another place
        self.stocked, self.targets = set(), {}

    def row(self, one):
        """The fields of something that stands in an area, {} for what came later"""
        area, _, rest = self.keys.get(one.number, "").partition("/")
        return rows_in(bytes(self.files[f"{area}.git"])).get(rest, {}) if rest else getattr(one, "fields", {})

    def is_so(self, one, what):
        """Whether a door or a chest is "open" or "locked" now"""
        key = self.key(one)
        if what in (now := self.states.get(key, {})):
            return now[what]
        row = self.row(one)
        return bool(int(row.get("Locked", 0) or 0)) if what == "locked" else one.kind == "door" and int(row.get("AnimationState", 0) or 0) > 0

    def key(self, one):
        return self.keys.get(one.number) or f"new/{one.number}"

    def becomes(self, one, **what):
        key = self.key(one)
        self.states.setdefault(key, {}).update(what)
        self.changes.append([self.now, key, what])

    def stock(self, one):
        """What lies in a chest or is carried from the beginning"""
        if one.number in self.stocked:
            return one.items
        self.stocked.add(one.number)
        for row in self.row(one).get("ItemList", ()):
            code = str(row.get("TemplateResRef") or row.get("InventoryRes") or "").lower()
            fields = fields_in(bytes(data)) if (data := self.find(f"{code}.uti")) else {}
            item = self.new("item", named(row) or named(fields) or code, str(row.get("Tag") or fields.get("Tag") or ""), code)
            item.many, item.fields = int(row.get("StackSize", fields.get("StackSize", 1)) or 1), {**fields, **row}
            one.items.append(item)
        return one.items

    # ---- what is known because it is played -------------------------------------------------------------------
    def kept(self, who, name, usual, kind):
        one = self.everyone.get(who)
        return one.has.get(name, usual) if one else usual

    def _GetGold(self, its, who=0):
        one = self.everyone.get(who)
        return max(0, one.gold + self.ask(PURSE_ASKED, PURSE, "number")) if one is self.player else super()._GetGold(its, who)

    def _GetXP(self, its, who):
        one = self.everyone.get(who)
        return max(0, one.xp + self.ask("With how much experience do you begin?", 0, "number")) if one is self.player else super()._GetXP(its, who)

    def _GetCampaignInt(self, its, base, name, *_):
        return int(self.base.get((base, name), 0))

    def _GetCampaignString(self, its, base, name, *_):
        return str(self.base.get((base, name), ""))

    def _GetItemPossessedBy(self, its, who, tag):
        one = self.everyone.get(who)
        return next((item.number for item in self.stock(one) if item.tag == tag and not item.gone), NOBODY) if one else NOBODY

    def _GetFirstItemInInventory(self, its, who=0):
        if who in self.everyone:
            self.stock(self.everyone[who])
        return super()._GetFirstItemInInventory(its, who)

    def _CreateItemOnObject(self, its, blueprint, who=0, *rest):
        """What comes into a chest is seen when it is open"""
        had, number = len(self.lines), super()._CreateItemOnObject(its, blueprint, who, *rest)
        if number == NOBODY:
            return number
        self.everyone[number].many = max(1, int(rest[0])) if rest else 1
        if self.everyone.get(who) is self.player:
            if self.purses(self.everyone[number]):
                self.lines[had:] = [(self.now, f"You get {self.everyone[number].many} gold", "good")]
        else:
            self.stock(self.everyone[who])
            self.lines[had:] = [(at, words, "note") for at, words, _ in self.lines[had:]]
        return number

    def purses(self, item):
        """Whether it was gold: then it is no item any more"""
        if item.resref != COINS:
            return False
        self.player.gold += item.many
        if item in self.player.items:
            self.player.items.remove(item)
        item.gone = True
        return True

    def answer(self, its, given, words):
        """Who plays here comes in plain clothes, and nobody has to be asked for each slot"""
        return NOBODY if its.name == "GetItemInSlot" and self.everyone.get(given[1]) is self.player else super().answer(its, given, words)

    def journal(self, quest, entry, who, back=False):
        had = len(self.lines)
        super().journal(quest, entry, who, back)
        if len(self.lines) > had and who is self.player:
            its = quests_in(bytes(self.files["module.jrl"])).get(quest) if "module.jrl" in self.files else None
            self.lines[had:] = [(self.now, f"New in your journal: {str(spoken(its.get('Name')) or quest) if its else quest}", "good") if its else (self.now, f"The journal of the module has no quest {quest}", "wrong")]

    # ---- talks, shops, doors and places ------------------------------------------------------------------------
    def begins(self, one, talk):
        self.begun = one, (talk or str(self.row(one).get("Conversation") or "")).lower()

    def _BeginConversation(self, its, talk="", *_):
        self.begins(self.me, talk)

    def _ActionStartConversation(self, its, whom, talk="", *_):
        other = self.everyone.get(whom)
        self.begins(other if self.me is self.player and other else self.me, talk)

    def _SpeakOneLinerConversation(self, its, talk="", *_):
        one, talk = self.me, (talk or str(self.row(self.me).get("Conversation") or "")).lower()
        if f"{talk}.dlg" in self.files:
            scene = Scene(talk, self.files, self.find, world=self, who=one)
            scene.speak(scene.talk.root["StartingList"])
            if scene.says:
                self.tell(f"{one} says: {scene.says['words']}", "says")

    def _OpenStore(self, its, store, who, dearer=0, cheaper=0):
        one = self.everyone.get(store)
        if not one:
            return self.tell("no shop opens: the shop isn't there", "wrong")
        self.shop = one, dearer, cheaper
        self.tell(f"the shop {one.name or one.tag} opens", "note")

    def moves(self, one, area, at, facing=None):
        if not area:
            return self.tell(f"{one} stays: the place to jump to isn't there", "wrong")
        one.area, one.at = area, tuple(at)
        one.facing = one.facing if facing is None else facing
        if one is self.player:
            self.went = self.now
        else:
            self.becomes(one, at=[*one.at], turn=one.facing, area=area.resref)

    def _JumpToLocation(self, its, place, *_):
        self.moves(self.me, getattr(place, "area", None), getattr(place, "at", (0, 0, 0)), getattr(place, "facing", None))
    _ActionJumpToLocation = _JumpToLocation

    def _JumpToObject(self, its, who, *_):
        one = self.everyone.get(who)
        self.moves(self.me, one and one.area, one.at if one else (0, 0, 0))
    _ActionJumpToObject = _JumpToObject

    def _GetIsOpen(self, its, who):
        return int(who in self.everyone and self.is_so(self.everyone[who], "open"))

    def _GetLocked(self, its, who):
        return int(who in self.everyone and self.is_so(self.everyone[who], "locked"))

    def _SetLocked(self, its, who, on):
        if one := self.everyone.get(who):
            self.becomes(one, locked=bool(on))
            self.tell(f"{one} is {'locked' if on else 'unlocked'}")

    def _ActionOpenDoor(self, its, who, *_):
        if one := self.everyone.get(who):
            self.becomes(one, open=True)
            self.tell(f"{one} opens")

    def _ActionCloseDoor(self, its, who, *_):
        if one := self.everyone.get(who):
            self.becomes(one, open=False)
            self.tell(f"{one} closes")

    def _SetTransitionTarget(self, its, who, target):
        self.targets[who] = target

    def _CreateObject(self, its, kind, blueprint, place, *rest):
        number = super()._CreateObject(its, kind, blueprint, place, *rest)
        if number != NOBODY:
            one = self.everyone[number]
            one.facing, one.since = getattr(place, "facing", 0.0), self.now
            endings = {"creature": "utc", "placeable": "utp", "item": "uti", "store": "utm"}
            one.fields = fields_in(bytes(data)) if one.kind in endings and (data := self.find(f"{one.resref}.{endings[one.kind]}")) else {}
            self.came.append(one)
        return number

    def _DestroyObject(self, its, who, wait=0.0, *rest):
        super()._DestroyObject(its, who, wait, *rest)
        if (one := self.everyone.get(who)) and one.kind != "item":
            one.gone = True
            self.states.setdefault(self.key(one), {})["gone"] = True
            self.changes.append([self.now + max(0.0, wait), self.key(one), {"gone": True}])


class Game:
    """One who plays, from the first deed on"""
    def __init__(self, files, find, answers=None):
        self.world = Played(files, find, answers)
        self.files, self.find = files, find
        self.scene = self.held = self.shop = None  # the talk, the chest and the shop that are open
        self.wrong, self.start, self.been = "", 0.0, set()
        self.heard = {"lines": [], "changes": [], "went": None, "wrong": ""}  # what the page wasn't told yet

    # ---- finding -------------------------------------------------------------------------------------------------
    def mark(self, deed):
        """By what somebody is known again after the module was changed, for then another one may have their number"""
        one = self.world.places.get(deed[1]) if len(deed) > 1 and isinstance(deed[1], str) else None
        return (one.tag, one.name, one.resref) if one else None

    def again(self, deed, mark):
        """The same deed in the module as it is now, or None if whoever it was about is gone"""
        if not mark or self.mark(deed) == mark:
            return deed
        area, kind = deed[1].split("/")[:2]
        those = [key for key in self.world.places if key.startswith(f"{area}/{kind}/")]
        same = next((key for key in those if self.mark([0, key]) == mark), None) or next((key for key in those if self.mark([0, key])[0] == mark[0] and mark[0]), None)
        return [deed[0], same, *deed[2:]] if same else None

    # ---- doing ---------------------------------------------------------------------------------------------------
    def do(self, deed):
        world = self.world
        world.lines, world.changes, world.begun, world.shop, world.went, self.start, self.wrong = [], [], None, None, None, world.now, ""
        if deed[0] not in DEEDS:
            raise Trouble(f"{deed[0]} is nothing that a player does")
        if deed[0] in ("steps", "leaves", "uses") and "/" in (key := str(deed[1])) and not key.startswith("new/") and world.player.area and key.split("/")[0] != world.player.area.resref:
            return  # they have gone on meanwhile, through a door that was still opening
        try:
            getattr(self, f"_{deed[0]}")(*deed[1:])
            self.opens()
        except Trouble as err:
            self.wrong = str(err)
        except LOST as err:
            self.wrong = f"A script loses track of its own values here ({type(err).__name__})"
        since, heard = self.start, self.heard
        heard["lines"] += sorted(([round(max(0.0, at - since), 2), plainly(words), kind] for at, words, kind in world.lines), key=lambda one: one[0])
        heard["changes"] += [[round(max(0.0, at - since), 2), key, what] for at, key, what in world.changes]
        heard["went"] = heard["went"] if world.went is None else round(max(0.0, world.went - since), 2)
        heard["wrong"] = self.wrong or heard["wrong"]

    def silence(self):
        """What was told before isn't told again"""
        self.heard = {"lines": [], "changes": [], "went": None, "wrong": ""}

    def opens(self):
        """What a script has begun"""
        world = self.world
        if world.begun:
            (one, talk), world.begun = world.begun, None
            self.talks(one, talk)
        if world.shop:
            self.shop, world.shop = world.shop, None
            self.scene = None

    def run(self, script, me, own=False):
        """A script that hangs somewhere. own: only if the module brings it along, for what the game's own do there changes nothing that is played here -> whether it was there"""
        script = str(script or "").lower()
        if not script or own and f"{script}.ncs" not in self.files and script.startswith(HAVE):
            return False
        self.world.play(script, me)
        return True

    def one(self, key):
        thing = self.world.places.get(key) if not key.startswith("new/") else self.world.everyone.get(int(key[4:]))
        if not thing or thing.gone:
            raise Trouble("That isn't there any more")
        return thing, self.world.row(thing)

    def stands(self, x=None, y=None, z=0.0):
        if x is not None:
            self.world.player.at = float(x), float(y), float(z)

    def _begins(self, area, x, y, z=0.0, turn=0.0):
        """turn: as the game counts it, in degrees counterclockwise from the east"""
        world = self.world
        home = world.at_place(area)
        if not home:
            raise Trouble("That area isn't there any more")
        world.player.area, world.player.at, world.player.facing = home, (float(x), float(y), float(z)), float(turn)
        root = fields_in(bytes(self.files["module.ifo"])) if "module.ifo" in self.files else {}
        for name in ("Mod_OnModLoad", "Mod_OnClientEntr"):
            self.run(root.get(name), world.module, own=True)
        self.comes(home)

    def comes(self, home):
        """The player is in this area now"""
        world = self.world
        if home.resref not in self.been:
            self.been.add(home.resref)
            for key, one in [*world.places.items()]:
                if one.area is home and one.kind == "creature" and str(script := world.row(one).get("ScriptSpawn") or "").lower() and f"{str(script).lower()}.ncs" in self.files:
                    self.run(script, one)
        self.run(fields_in(bytes(self.files[f"{home.resref}.are"])).get("OnEnter") if f"{home.resref}.are" in self.files else "", home)

    def _steps(self, key, *at):
        """Into a trigger, or into the ground of an encounter"""
        one, row = self.one(key)
        self.stands(*at)
        if one.kind == "encounter":
            return self.met(one, row)
        self.run(row.get("ScriptOnEnter"), one)
        if int(row.get("Type", 0) or 0) == 2 and int(row.get("TrapFlag", 0) or 0):
            self.world.tell(f"the trap {one.name or one.tag} goes off", "wrong")
            self.run(row.get("OnTrapTriggered"), one)
        elif int(row.get("Type", 0) or 0) == 1 and not self.world.went:
            self.goes(one, row)

    def _leaves(self, key, *at):
        one, row = self.one(key)
        self.stands(*at)
        self.run(row.get("ScriptOnExit"), one)

    def met(self, one, row):
        """An encounter: how many come is a matter of the player's level, and here come as many as it brings at least"""
        if self.world.states.get(self.world.key(one), {}).get("met") or not int(row.get("Active", 1) or 0):
            return
        self.world.becomes(one, met=True)
        self.run(row.get("OnEntered"), one)
        beasts = [str(beast.get("ResRef") or "").lower() for beast in row.get("CreatureList", ())]
        many = max(1, int(row.get("RecCreatures", 1) or 1)) if beasts else 0
        spots = [(float(spot.get("X", 0)), float(spot.get("Y", 0)), float(spot.get("Z", 0))) for spot in row.get("SpawnPointList", ())] or [self.world.player.at]
        for n in range(min(many, 8)):
            x, y, z = spots[n % len(spots)]
            aside = n // len(spots)
            place = type("Spot", (), {"area": one.area, "at": (x + 1.2 * aside, y, z), "facing": math.degrees(math.atan2(self.world.player.at[1] - y, self.world.player.at[0] - x)), "by": None})()
            self.world._CreateObject(None, 1, beasts[n % len(beasts)], place)
        if many:
            self.world.tell("in the game a fight would begin here. Fights aren't played", "note")

    def goes(self, one, row):
        """Through a door or a transition to where it leads"""
        world, tag, kinds = self.world, str(row.get("LinkedTo") or ""), {1: ("door",), 2: ("waypoint",)}.get(int(row.get("LinkedToFlags", 0) or 0), ("waypoint", "door"))
        other = world.everyone.get(world.targets.get(one.number)) or next((there for there in world.everyone.values() if tag and there.kind in kinds and there.tag.lower() == tag.lower() and there is not one), None)
        if not other or not other.area:
            return world.tell(f'{one} leads nowhere: there is no {" or ".join(kinds)} with the tag "{tag}"' if tag else f"{one} leads nowhere yet", "wrong")
        old, its = world.player.area, world.row(other)
        turn = math.degrees(math.atan2(float(its.get("YOrientation", 0)), float(its.get("XOrientation", 1) or 1e-9))) if other.kind == "waypoint" else math.degrees(float(its.get("Bearing", 0))) - 90
        world.moves(world.player, other.area, other.at, turn)
        if other.area is not old:
            self.run(fields_in(bytes(self.files[f"{old.resref}.are"])).get("OnExit") if old and f"{old.resref}.are" in self.files else "", old)
            world.tell(f"you come to {other.area.name}", "good")
            self.comes(other.area)

    def shut(self, one, row):
        """Whether it stays locked: a key opens it, if one has it"""
        world = self.world
        if not world.is_so(one, "locked"):
            return False
        tag = str(row.get("KeyName") or "")
        if key := next((item for item in world.player.items if tag and item.tag == tag and not item.gone), None):
            world.becomes(one, locked=False)
            world.tell(f"{key} unlocks {one}", "good")
            if int(row.get("AutoRemoveKey", 0) or 0):
                key.gone = True
            self.run(row.get("OnUnlock"), one)
            return False
        missing = tag and not self.has_key(tag)
        world.tell(f"{one} is locked" + (f'. The key has the tag "{tag}"' if tag else "") + (", and no item of the module has it" if missing else ""), "wrong" if missing else "no")
        if one.kind == "door":
            self.run(row.get("OnFailToOpen"), one)
        return True

    def has_key(self, tag):
        """Whether the module has such an item, lying about or as a blueprint"""
        return any(one.tag == tag for one in self.world.everyone.values() if one.kind == "item") or any(str(fields_in(bytes(data)).get("Tag") or "") == tag for name, data in self.files.items() if name.endswith(".uti"))

    def _uses(self, key, *at):
        """A click on it"""
        one, row = self.one(key)
        self.stands(*at)
        self.held = self.shop = self.scene = None
        getattr(self, f"use_{one.kind}", lambda *_: self.world.tell(f"nothing happens with {one}", "note"))(one, row)

    def use_creature(self, one, row):
        world, script, talk = self.world, str(row.get("ScriptDialogue") or "").lower(), str(row.get("Conversation") or "").lower()
        if script and f"{script}.ncs" in self.files:
            had = len(world.lines)
            self.run(script, one)
            if world.begun or len(world.lines) > had:
                return
        elif script and script.startswith(HAVE) and "default" not in script and not talk:
            self.run(script, one)
            return
        if talk:
            world.begins(one, talk)
        elif not world.begun:
            world.tell(f"{one} has nothing to say", "note")

    def use_door(self, one, row):
        world = self.world
        if self.shut(one, row):
            return
        leads = row.get("LinkedTo") or one.number in world.targets
        if not world.is_so(one, "open"):
            world.becomes(one, open=True)
            world.tell(f"you open {one}")
            self.run(row.get("OnOpen"), one)
        elif not leads:
            world.becomes(one, open=False)
            world.tell(f"you close {one}")
            self.run(row.get("OnClosed"), one)
        if leads and not world.went and not (self.run(row.get("OnClick"), one, own=True) and world.went):
            self.goes(one, row)

    def use_placeable(self, one, row):
        world, chest = self.world, bool(int(row.get("HasInventory", 0) or 0))
        if int(row.get("Static", 0) or 0) or not int(row.get("Useable", 0) or 0):
            return world.tell(f"{one} can't be used: Useable is off", "note")
        if self.shut(one, row):
            return
        if chest:
            world.becomes(one, open=True)
            self.held = one
            world.stock(one)
            self.run(row.get("OnOpen"), one)
        used = self.run(row.get("OnUsed"), one)
        if not used and not chest and row.get("Conversation"):
            world.tell(f"{one} has a conversation, and nothing begins it. Its OnUsed needs nw_g0_convplac", "wrong")
        elif not used and not chest:
            world.tell(f"nothing happens with {one}: no script hangs at OnUsed", "note")

    def use_item(self, one, row):
        if not hasattr(one, "many"):
            one.many, one.fields = int(row.get("StackSize", 1) or 1), row
        self.world.player.items.append(one)
        self.world.states.setdefault(self.world.key(one), {})["gone"] = True
        self.world.changes.append([self.world.now, self.world.key(one), {"gone": True}])
        self.world.tell(f"you take {one.name or one.tag}", "good")

    def _closes(self, *_):
        """The chest or the shop"""
        one, self.held, self.shop = self.held, None, None
        if one:
            self.world.becomes(one, open=False)
            self.run(self.world.row(one).get("OnClosed"), one)

    def _takes(self, n):
        items = [item for item in (self.held.items if self.held else ()) if not item.gone]
        for item in items if n is None else items[n:n + 1]:
            self.held.items.remove(item)
            if self.world.purses(item):
                self.world.tell(f"you take {item.many} gold", "good")
                item.gone = True
                continue
            self.world.player.items.append(item)
            self.world.tell(f"you take {item.name or item.tag}", "good")

    # ---- shops ---------------------------------------------------------------------------------------------------
    def goods(self):
        """[(its blueprint, what it is called, the price)] of the open shop"""
        if not self.shop:
            return []
        store, dearer, _ = self.shop
        row, out = self.world.row(store), []
        more = int(row.get("MarkUp", 100) or 100) + dearer
        for page in row.get("StoreList", ()):
            for one in page.get("ItemList", ()):
                code = str(one.get("InventoryRes") or one.get("TemplateResRef") or "").lower()
                fields = {**(fields_in(bytes(data)) if (data := self.find(f"{code}.uti")) else {}), **one}
                out.append((code, named(fields) or code, max(1, (int(fields.get("Cost", 0) or 0) + int(fields.get("AddCost", 0) or 0)) * more // 100)))
        return out

    def _buys(self, n):
        world, those = self.world, self.goods()
        if not 0 <= n < len(those):
            return
        code, name, price = those[n]
        if self.gold() < price:
            return world.tell(f"{name} costs {price} gold, and you have {self.gold()}", "no")
        fields = fields_in(bytes(data)) if (data := self.find(f"{code}.uti")) else {}
        item = world.new("item", name, str(fields.get("Tag") or ""), code)
        item.fields = fields
        world.player.items.append(item)
        world.player.gold -= price
        world.tell(f"you buy {name} for {price} gold", "good")

    # ---- talks ---------------------------------------------------------------------------------------------------
    def talks(self, one, talk):
        if f"{talk}.dlg" not in self.files:
            return self.world.tell(f'{one} would say something, but there is no conversation "{talk}"' if talk else f"{one} has no conversation", "wrong")
        self.scene, self.held, self.shop = Scene(talk, self.files, self.find, world=self.world, who=one), None, None
        self.scene.speak(self.scene.talk.root["StartingList"])
        if not self.scene.says:
            self.scene = None
            self.world.tell(f"{one} has nothing to say now: every first line has a condition, and none is true", "wrong")
        self.over()

    def over(self):
        """Whether the talk has come to its end. A line without an answer stays until somebody clicks"""
        if self.scene and not self.scene.says:
            talk, one, self.scene = self.scene.talk, self.scene.world.me, None
            self.run(talk.root.get("EndConversation"), one, own=True)

    def _says(self, way):
        if self.scene:
            before = [*self.world.lines]
            self.scene.answer(way)
            self.world.lines = before + self.world.lines
            self.over()

    def _ends(self, *_):
        if self.scene:
            talk, one, whole, self.scene = self.scene.talk, self.scene.world.me, not any(answer["shown"] for answer in self.scene.open), None
            self.run(talk.root.get("EndConversation" if whole else "EndConverAbort"), one, own=True)

    # ---- where all of it stands ----------------------------------------------------------------------------------
    def gold(self):
        return self.world._GetGold(None, self.world.player.number)

    def quests(self):
        """[[its name, what stands there, whether it is over]] of the journal, the newest last"""
        book, out = quests_in(bytes(self.files["module.jrl"])) if "module.jrl" in self.files else {}, []
        for name, entry in self.world.player.has.items():
            if name.startswith("NW_JOURNAL_ENTRY") and entry:
                tag = name[16:]
                quest = book.get(tag) or {}
                found = next((one for one in quest.get("EntryList", ()) if int(one.get("ID", -1)) == entry), None)
                out.append([str(spoken(quest.get("Name")) or tag), str(spoken(found.get("Text")) or "") if found else f"There is no entry {entry} in the journal of the module", bool(found and int(found.get("End", 0) or 0))])
        return out

    def tells(self):
        """All that the page has to show"""
        world, you, gold = self.world, self.world.player, self.gold()  # which is one of the questions
        here = you.area.resref if you.area else ""
        scene, store = self.scene, self.shop
        return {"area": here, "title": you.area.name if you.area else "", "at": [round(v, 2) for v in you.at], "turn": round(you.facing, 1), **self.heard, "asked": [*world.asked.values()], "gold": gold, "xp": you.xp, "items": [[item.name or item.tag or item.resref, getattr(item, "many", 1)] for item in you.items if not item.gone],
                "quests": self.quests(),
                "talk": {"file": scene.name, "key": world.key(scene.who), "who": str(scene.who), "says": scene.says, "open": [{"way": one["way"], "words": one["words"]} for one in scene.open if one["shown"]],
                         "hidden": sum(not one["shown"] for one in scene.open)} if scene else None,
                "holds": {"key": world.key(self.held), "name": self.held.name or self.held.tag, "items": [[item.name or item.tag or item.resref, getattr(item, "many", 1)] for item in self.held.items if not item.gone]} if self.held else None,
                "shop": {"key": world.key(store[0]), "name": store[0].name or store[0].tag, "goods": [[name, price] for _, name, price in self.goods()]} if store else None,
                "things": {key: what for key, what in world.states.items() if key.startswith((f"{here}/", "new/")) or what.get("area") == here},
                "came": [{"key": f"new/{one.number}", "kind": one.kind, "code": one.resref, "name": one.name, "at": [round(float(v), 2) for v in one.at], "turn": round(one.facing, 1), "since": round(max(0.0, one.since - self.start), 2)}
                         for one in world.came if one.area and one.area.resref == here and not one.gone]}


def plainly(words):
    """You gets -> You get"""
    def one(hit):
        does = hit[1]
        return "You " + (KNOWN.get(does) or (does if does.endswith("ss") else f"{does[:-3]}y" if does.endswith("ies") else does[:-2] if re.search(r"(?:x|sh|ch|ss|o)es$", does) else does[:-1]))
    words = re.sub(r"\b(?:the|a) (?:item|thing|door|shop|store|trigger|waypoint) \"([^\"]+)\"", r"\1", words, flags=re.I)
    return re.sub(r"^You (\w+s)\b", one, words)


class Kept(NamedTuple):
    """A game that goes on. marks: by what those are known again whom the deeds are about"""
    files: dict
    answers: dict
    deeds: list
    marks: list
    game: Game


def played(files, find, given):
    """For compiler.PLAYS. given: {"id": what the page calls this game, "at": how many deeds the page has told before, "deeds": [the new ones, such as ["uses", "hall/creature/0", x, y]], "what if": {the key of a
    question: the answer}} -> see Game.tells, with "deeds": how many there are, "anew": whether it was played from the beginning. {"lost": n} if only n of the earlier ones are known here: then the page tells all from there on"""
    name, at, new, answers = str(given.get("id", "")), int(given.get("at", 0)), [*given.get("deeds", ())][:MOST], given.get("what if") or {}
    its = GAMES.pop(name, None)
    known = len(its.deeds) if its else 0
    if at > known:
        if its:
            GAMES[name] = its
        return {"lost": known}
    try:
        if its and at == known and its.answers == answers and its.files == files:
            game, deeds, marks, todo, anew = its.game, its.deeds, its.marks, new, False
        else:
            game, anew = Game(files, find, answers), True
            deeds, marks, todo = [], [], [*(its.deeds[:at] if its else ()), *new]
        before = its.marks[:at] if its else []
        game.silence()
        for n, deed in enumerate(todo):
            if n == len(todo) - len(new):
                game.silence()
            old = before[n] if anew and n < len(before) else None
            now = game.again(deed, old) if old else deed
            marks.append(old or game.mark(deed))
            deeds.append(deed)
            if now:
                game.do(now)
        if not new:  # it only wants to know how all stands
            game.silence()
    except Trouble as err:
        return {"wrong": str(err), "deeds": 0, "area": ""}
    GAMES[name] = Kept({**files}, answers, deeds, marks, game)
    while len(GAMES) > FEW:
        del GAMES[next(iter(GAMES))]
    return {**game.tells(), "deeds": len(deeds), "anew": anew}
