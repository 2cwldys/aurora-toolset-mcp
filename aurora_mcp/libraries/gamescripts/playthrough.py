"""Somebody plays the module inside our own toolset while it is still being built. The page moves them over the ground, and here is what comes of it: they step on a trigger, open a door or a chest, talk to somebody, buy
something, go to the next area. enacting.py plays the scripts, talking.py the talks. All of it happens in one world, so what somebody remembers, owns or has done is still true ten minutes later.

The deeds of the player are a list, and that list is what is kept. When the module is changed meanwhile, by hand or by an agent, it is played again from the first deed on in the module as it is now: that takes a few
hundredths of a second, and whoever plays stands where they stood, in a module that is newer. Nothing of it is written into the module."""
import functools
import math
import re
from typing import NamedTuple

import gamesounds
import talkbook
from comrades import Comrades
from enacting import SOON, NOBODY, Place, World, key_of
from fought import HAVE, Fights, Wounded
from machine import Trouble
from module_check import LISTS, load_gff, variables_of
from palette import spoken
from reading import quests_in
from talking import LOST, Scene

MOST = 2000  # deeds of one who plays
GAMES = {}  # {the name that the page has given it: Kept}
FEW = 4  # of them that are kept: a second window plays its own
PURSE_ASKED = "With how much gold do you begin?"
LEVEL_ASKED = "Which level do you have?"
PURSE = 100  # gold with which one begins, unless "What if?" says otherwise
KNOWN = {"is": "are", "has": "have", "does": "do", "goes": "go", "was": "were", "dies": "die", "lies": "lie"}
COINS = "nw_it_gold001"  # a pile of these is gold as soon as somebody has it
DEEDS = ("begins", "steps", "leaves", "uses", "closes", "takes", "puts", "buys", "says", "ends", "employs", "fights", "opens", "waits", "chats", "quits")  # what a player can do, and last what somebody else does on their way
HELLO = 34  # the place of the greeting in the voice set of a creature, as VOICE_CHAT_HELLO
SILENT = (3, 4)  # TALKVOLUME_SILENT_TALK, TALKVOLUME_SILENT_SHOUT
NOISES = {"gold": "it_coins", "item": "it_pickup", "journal": "gui_journaladd", "done": "gui_quest_done"}  # files of the game that tell a player of it
MOST_HEARD = 12  # sounds that one deed brings
JUMPS = 6  # areas through which scripts lead somebody with one deed, and so many times things that were got bring others
EVENTS = {  # what hangs where, and how the constants for GetCurrentlyRunningEvent() end
    "module": {"Mod_OnModLoad": "MODULE_LOAD", "Mod_OnHeartbeat": "HEARTBEAT", "Mod_OnClientEntr": "CLIENT_ENTER", "Mod_OnAcquirItem": "ACQUIRE_ITEM", "Mod_OnActvtItem": "ACTIVATE_ITEM", "Mod_OnPlrChat": "PLAYER_CHAT", "Mod_OnClientLeav": "CLIENT_EXIT", "Mod_OnPlrDying": "PLAYER_DYING", "Mod_OnPlrDeath": "PLAYER_DEATH", "Mod_OnSpawnBtnDn": "RESPAWN_BUTTON_PRESSED"},
    "area": {"OnEnter": "ENTER", "OnExit": "EXIT"}, "store": {"OnOpenStore": "OPEN", "OnStoreClosed": "CLOSE"}, "encounter": {"OnEntered": "OBJECT_ENTER"},
    "trigger": {"ScriptOnEnter": "OBJECT_ENTER", "ScriptOnExit": "OBJECT_EXIT", "ScriptHeartbeat": "HEARTBEAT", "OnClick": "CLICKED", "OnTrapTriggered": "TRAPTRIGGERED"},
    "creature": {"ScriptSpawn": "SPAWN_IN", "ScriptDialogue": "DIALOGUE", "ScriptAttacked": "MELEE_ATTACKED", "ScriptDamaged": "DAMAGED", "ScriptDeath": "DEATH"},
    "placeable": {"OnOpen": "OPEN", "OnClosed": "CLOSED", "OnUsed": "USED", "OnUnlock": "UNLOCK", "OnInvDisturbed": "INVENTORYDISTURBED", "OnTrapTriggered": "TRAPTRIGGERED", "OnMeleeAttacked": "MELEEATTACKED", "OnDamaged": "DAMAGED", "OnDeath": "DEATH"},
    "door": {"OnOpen": "OPEN", "OnClosed": "CLOSE", "OnUnlock": "UNLOCK", "OnFailToOpen": "FAIL_TO_OPEN", "OnClick": "CLICKED", "OnTrapTriggered": "TRAPTRIGGERED", "OnMeleeAttacked": "MELEE_ATTACKED", "OnDamaged": "DAMAGE", "OnDeath": "DEATH"}}
CASTS, ONCE = 15, 1  # itempropdef.2da: Cast Spell. iprp_chargecost.2da: a single time
YOURSELF = "yourself"  # stands for the key of whoever plays, where a thing of the bag is used on somebody
ON_THEMSELVES, ON_OTHERS = (335, 359), (329, 344, 513, 537)  # iprp_spells.2da: what only tells the module that the thing is used, at whoever has it or at something that they choose
TURNS, PATIENT = 60, 600.0  # so often time is stopped with one deed because they are somewhere else, and so many seconds they wait at most
VEILS = {"FadeToBlack": True, "BlackScreen": True, "FadeFromBlack": False, "StopFade": False}  # {what a script calls: whether the screen of the player is dark then}
LATER = 1.0  # seconds: who is gone only then still says the next line
LEADS_TO = {None: ("waypoint", "door"), 1: ("door",), 2: ("waypoint",)}  # LinkedToFlags: what is meant by LinkedTo
BEAT = 6.0  # seconds from one heartbeat of the module to the next
HOSTILE = 1  # the faction of the enemies in each module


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


def asked_for(fields, more):
    """What a shop asks for a thing, with its MarkUp in percent. Cost has the additional cost in it already"""
    return max(1, (int(fields.get("Cost", 0) or 0) or int(fields.get("AddCost", 0) or 0)) * more // 100)


class Played(Wounded, Comrades, World):
    """The world of somebody who plays. What hasn't happened yet has not happened, so nobody is asked for it. What scripts do with doors, talks, shops and places is kept, so that the page can show it"""
    def __init__(self, files, find, answers=None):
        super().__init__(files, find, answers)
        self.player.called = "you"
        self.keys = {one.number: place for place, one in self.places.items()}
        self.states, self.changes, self.came = {}, [], []  # {key: {"open": .., "locked": .., "gone": ..}}, [[when, key, the same]] since the last deed, [who was made by a script]
        self.along = []
        self.lingers = True
        self.begun = self.shop = self.went = None  # what a script has opened: (who speaks, the talk), a store, another place
        self.veils = []  # [[when, whether the screen gets dark, how many seconds that takes]] since the last deed
        self.sounds, self.greets = [], True  # [[when, the key of what is heard as hearing.py knows it, where or None, the area of that place or ""]] since the last deed, whether the talk that begins has a greeting before it
        self.stocked, self.targets = set(), {}
        self.purse, self.rung = (0, 0), set()  # what the player had at the last look, and what of it was heard since the last deed
        self.put_in = False  # whether that came into the chest, and not out of it
        self.got = self.taken = None  # the item of which the module's OnAcquireItem or the OnDisturbed of a chest is told: (it, from whom)
        self.hooks = {}  # {(number of the one, number of the event): the script that another script has put there}
        self.typed = "", 0  # what the player has typed for all to read, of which the module's OnPlayerChat is told, and how loud it is
        self.used = None  # the item of which the module's OnActivateItem is told: (it, at whom or None)

    def row(self, one):
        """The fields of something that stands in an area, {} for what came later"""
        area, _, rest = self.keys.get(one.number, "").partition("/")
        return rows_in(bytes(self.files[f"{area}.git"])).get(rest, {}) if rest else getattr(one, "fields", {})

    def settings(self, one):
        """The same of the module itself or of an area, too, with the names of its scripts"""
        file = {"module": "module.ifo", "area": f"{one.resref}.are"}.get(one.kind)
        return self.row(one) if not file else fields_in(bytes(self.files[file])) if file in self.files else {}

    def number_of(self, one, field):
        """The number that a script knows for what happens at this field, 0 if it has none"""
        return self.known.get(f"EVENT_SCRIPT_{one.kind.upper()}_ON_{EVENTS.get(one.kind, {}).get(field, '')}", 0)

    def script_at(self, one, field):
        """The script that hangs in this field now: what the module has there, unless a script has changed it meanwhile"""
        return str(self.hooks.get((one.number, self.number_of(one, field)), self.settings(one).get(field)) or "").lower()

    def _SetEventScript(self, its, who, event, script):
        if not (one := self.everyone.get(who)):
            return 0
        self.hooks[one.number, event] = script
        return 1

    def _GetEventScript(self, its, who, event):
        if not (one := self.everyone.get(who)):
            return ""
        field = next((field for field in EVENTS.get(one.kind, {}) if self.number_of(one, field) == event), "")
        return self.hooks.get((one.number, event), str(self.settings(one).get(field) or "") if field else "")

    def beats(self):
        """The heartbeat of the module, if it has one of its own, and those of the triggers where they are: by them enemies come in waves"""
        ground = [one for one in self.places.values() if one.kind == "trigger" and one.area is self.player.area and not one.gone]
        for one, field in ((self.module, "Mod_OnHeartbeat"), *((one, "ScriptHeartbeat") for one in ground)):
            script = self.script_at(one, field)
            if f"{script}.ncs" in self.files:
                with self.at_event(one, "HEARTBEAT", own=True):
                    self.runs(script, one)

    def is_so(self, one, what):
        """Whether a door or a chest is "open" or "locked" now"""
        key = self.key(one)
        if what in (now := self.states.get(key, {})):
            return now[what]
        row = self.row(one)
        return bool(int(row.get("Locked", 0) or 0)) if what == "locked" else one.kind == "door" and int(row.get("AnimationState", 0) or 0) > 0

    def key(self, one):
        return self.keys.get(one.number) or f"new/{one.number}"

    def hears(self, key, one=None):
        """Something is heard once. key: as in hearing.py, one: where, or it is in the ear of the player -> whether they are near enough to hear it at all"""
        if self.elsewhere(one):
            return False
        if len(self.sounds) < MOST_HEARD:
            placed = one and one.at and one is not self.player
            self.sounds.append([self.now, key, [round(float(v), 2) for v in one.at] if placed else None, one.area.resref if placed and one.area else ""])
        return True

    def elsewhere(self, one):
        """Whether somebody is in another area than the player"""
        return bool(one and one is not self.player and one.area and self.player.area and one.area is not self.player.area)

    def rings(self):
        """Coins and things are heard at the moment in which they come or go, each kind once with a deed"""
        had, self.purse = self.purse, (self.player.gold, len(self.player.items))
        for what, new in (("gold", had[0] != self.purse[0]), ("item", self.purse[1] > had[1])):
            if new and what not in self.rung:
                self.rung.add(what)
                self.hears(f"file:{NOISES[what]}.wav")

    def call(self, its, given):
        had = len(self.lines)
        out = super().call(its, given)
        if its.name in VEILS and given and given[0] == self.player.number:
            self.lines[had:] = [(at, "The screen gets dark" if VEILS[its.name] else "The screen gets bright again", kind) for at, _, kind in self.lines[had:]]
            self.veils.append([self.now, VEILS[its.name], round(min(6.0, 1 / 60 / max(0.001, given[1])), 1) if len(given) > 1 else 0.0])  # so much of it with each picture
        self.rings()
        return out

    def speaks(self, name, given):
        """What somebody says in another area reaches nobody here, unless they shout"""
        had = len(self.lines)
        super().speaks(name, given)
        if name.endswith("SpeakString") and len(given) > 1 and given[1] in SILENT:
            self.lines[had:] = [(at, f"{words} (silently: other scripts hear it, and no player)", "note") for at, words, _ in self.lines[had:]]
        if name.endswith("SpeakString") and self.elsewhere(self.me) and not (len(given) > 1 and given[1] == self.known.get("TALKVOLUME_SHOUT", 2)):
            self.lines[had:] = [(at, f"{words} (in {self.me.area.name}, where you don't hear it)", "note") for at, words, _ in self.lines[had:]]

    def voiced(self, one, which):
        """A door or a chest "opens", or somebody says what stands at this place of their voice set"""
        place, ending = self.keys.get(one.number), {"creature": "utc", "placeable": "utp"}.get(one.kind)
        if place or ending and one.resref:
            self.hears(f"thing:{place}~{which}" if place else f"blueprint:{one.resref}.{ending}~{which}", one)

    def _PlaySound(self, its, name):
        if name and (self.find(f"{name.lower()}.wav") or gamesounds.data_of(name)):
            near = self.hears(f"file:{name.lower()}.wav", self.me)
            return self.tell("a sound is heard" + ("" if near else f" in {self.me.area.name}, where you don't hear it"), "does" if near else "note")
        self.tell(f'no sound is heard: there is no "{name}"', "wrong")

    def _PlayVoiceChat(self, its, which, who=0):
        one = self.everyone.get(who)
        if not one:
            return self.tell("nobody calls out: PlayVoiceChat is given somebody who isn't there", "wrong")
        far = self.elsewhere(one)
        self.tell(f"{one} calls out: {self.words(which, 'int', its.takes[0][1])}" + (f" (in {one.area.name}, where you don't hear it)" if far else ""), "note" if far else "does")
        self.voiced(one, int(which))

    def becomes(self, one, **what):
        key = self.key(one)
        if one.kind in ("door", "placeable") and "open" in what and what["open"] != self.is_so(one, "open"):
            self.voiced(one, "opens" if what["open"] else "closes")
        self.states.setdefault(key, {}).update(what)
        self.changes.append([self.now, key, what])

    def stock(self, one):
        """What lies in a chest or is carried from the beginning"""
        if one.number in self.stocked:
            return one.items
        self.stocked.add(one.number)
        for row in self.row(one).get("ItemList", ()):
            item = self.item_of(row, row.get("TemplateResRef") or row.get("InventoryRes"))
            item.drops = one.kind != "creature" or bool(int(row.get("Dropable", 0) or 0))
            one.items.append(item)
        return one.items

    def item_of(self, row, code):
        """An item that somebody has from the beginning, by its entry in the list and by its blueprint"""
        code = str(code or "").lower()
        fields = fields_in(bytes(data)) if (data := self.find(f"{code}.uti")) else {}
        item = self.new("item", named(row) or named(fields) or code, str(row.get("Tag") or fields.get("Tag") or ""), code, has=variables_of(fields) | variables_of(row))
        item.many, item.fields = int(row.get("StackSize", fields.get("StackSize", 1)) or 1), {**fields, **row}
        return item

    # ---- what is known because it is played -------------------------------------------------------------------
    def kept(self, who, name, usual, kind):
        one = self.everyone.get(who)
        return one.has.get(name, usual) if one else usual

    def _GetGold(self, its, who=0):
        one = self.everyone.get(who)
        return max(0, one.gold + self.ask(PURSE_ASKED, PURSE, "number")) if one is self.player else super()._GetGold(its, who)

    def level(self, asks=True):
        """Of whoever plays. asks: whether it stands among the questions then"""
        return max(1, self.ask(LEVEL_ASKED, 1, "number") if asks else int(float(self.answers.get(key_of(LEVEL_ASKED)) or 1)))

    def _GetHitDice(self, its, who):
        return self.level() if who in self.everyone and self.everyone[who] is self.player else self.answer(its, (who,), [self.who(who)])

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

    def _GetItemStackSize(self, its, item):
        return getattr(self.everyone[item], "many", 1) if item in self.everyone else 0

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
        self.everyone[number].fields = fields_in(bytes(self.find(f"{blueprint.lower()}.uti")))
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

    def _GetModuleItemAcquired(self, its):
        return self.got[0].number if self.got else NOBODY

    def _GetModuleItemAcquiredBy(self, its):
        return self.player.number if self.got else NOBODY

    def _GetModuleItemAcquiredFrom(self, its):
        return self.got[1].number if self.got and self.got[1] else NOBODY

    def _GetModuleItemAcquiredStackSize(self, its):
        return getattr(self.got[0], "many", 1) if self.got else 0

    def _GetPCChatSpeaker(self, its):
        return self.player.number if self.typed[0] else NOBODY

    def _GetPCChatMessage(self, its):
        return self.typed[0]

    def _GetPCChatVolume(self, its):
        return self.typed[1]

    def _SetPCChatMessage(self, its, words="", *_):
        self.typed = words, self.typed[1]

    def _SetPCChatVolume(self, its, loud=0, *_):
        self.typed = self.typed[0], loud

    def _GetItemActivated(self, its):
        return self.used[0].number if self.used else NOBODY

    def _GetItemActivator(self, its):
        return self.player.number if self.used else NOBODY

    def _GetItemActivatedTarget(self, its):
        return self.used[1].number if self.used and self.used[1] else NOBODY

    def _GetItemActivatedTargetLocation(self, its):
        one = self.used and self.used[1] or self.player
        return Place(one.area, tuple(one.at), one.facing)

    def _GetItemPossessor(self, its, item, *_):
        """Whoever has it, and nobody if it lies on the ground"""
        return next((one.number for one in self.everyone.values() if any(other.number == item and not other.gone for other in one.items)), NOBODY)

    def about(self, one):
        """What stands there when somebody examines it"""
        said = getattr(one, "about", None)
        row = self.row(one)
        return said if said is not None else str(spoken(row.get("DescIdentified")) or spoken(row.get("Description")) or "")

    def _GetDescription(self, its, who, first=0, *_):
        one = self.everyone.get(who)
        row = self.row(one) if one else {}
        return "" if not one else str(spoken(row.get("DescIdentified")) or spoken(row.get("Description")) or "") if first else self.about(one)

    def _SetDescription(self, its, who, words="", *_):
        if one := self.everyone.get(who):
            one.about = words or None

    def _GetInventoryDisturbItem(self, its, *_):
        return self.taken[0].number if self.taken else NOBODY

    def _GetInventoryDisturbType(self, its, *_):
        return self.known.get("INVENTORY_DISTURB_TYPE_ADDED", 0) if self.put_in else self.known.get("INVENTORY_DISTURB_TYPE_REMOVED", 1)

    def _GetLastDisturbed(self, its, *_):
        return self.player.number

    def _ActionGiveItem(self, its, item, to):
        """Into the hands of somebody else, out of the bag or the chest where it is"""
        item, to = self.everyone.get(item), self.everyone.get(to)
        holder = next((other for other in self.everyone.values() if item and item in other.items), None)
        if holder and to and holder is not to:
            holder.items.remove(item)
            to.items.append(item)
            self.tell(f"{to} gets {item}")

    def _ActionTakeItem(self, its, item, of):
        self._ActionGiveItem(its, item, self.me.number)

    def _ChangeToStandardFaction(self, its, who, faction):
        if one := self.everyone.get(who):
            one.hostile = faction == self.known.get("STANDARD_FACTION_HOSTILE", 0)
            self.tell(f"{one} changes to the faction {self.words(faction, 'int', its.takes[1][1])}")

    def _ChangeFaction(self, its, who, other):
        one, member = self.everyone.get(who), self.everyone.get(other)
        if one and member:
            one.hostile = member is not self.player and self.is_foe(member)
            self.tell(f"{one} changes to the faction of {member}")

    def is_foe(self, one):
        """Whether players are its enemies: by what a script made of it, else by its faction. Whoever comes along is none, whatever they were before"""
        if one in self.along:
            return False
        if hasattr(one, "hostile"):
            return one.hostile
        rows = fields_in(bytes(self.files["repute.fac"])).get("RepList", ()) if "repute.fac" in self.files else ()
        side = int(self.row(one).get("FactionID", 2) or 0)
        return next((int(row.get("FactionRep", 100)) <= 10 for row in rows if int(row.get("FactionID1", -1)) == 0 and int(row.get("FactionID2", -1)) == side), side == HOSTILE)

    def _GetRacialType(self, its, who):
        one = self.everyone.get(who)
        return int(self.row(one).get("Race", 6) or 0) if one and one.kind == "creature" and one is not self.player else self.known.get("RACIAL_TYPE_HUMAN", 6) if one is self.player else self.known.get("RACIAL_TYPE_INVALID", 28)

    def _GetListenPatternNumber(self, its):
        """A player who clicks on somebody says no word that they listen for: -1, and by that a script tells a click from what is spoken aloud"""
        return -1

    def _GetAppearanceType(self, its, who):
        one = self.everyone.get(who)
        return int(self.row(one).get("Appearance_Type", 6) or 0) if one and one.kind == "creature" and one is not self.player else self.known.get("APPEARANCE_TYPE_HUMAN", 6) if one is self.player else self.known.get("APPEARANCE_TYPE_INVALID", -1)

    def _GetSubRace(self, its, who):
        one = self.everyone.get(who)
        return str(self.row(one).get("Subrace") or "") if one and one.kind == "creature" and one is not self.player else ""

    def _GetNearestCreature(self, its, first, value, who=0, n=1, *more):
        """Who stands there is known here, and so are their race and whose enemies they are. Whoever is dead doesn't count, unless a script asks for them"""
        wants = {what: how for what, how in zip((first, *more[::2]), (value, *more[1::2])) if what != -1}
        race, player, side, alive, sees = (self.known.get(f"CREATURE_TYPE_{name}", -9 - n) for n, name in enumerate(("RACIAL_TYPE", "PLAYER_CHAR", "REPUTATION", "IS_ALIVE", "PERCEPTION")))
        near = self.everyone.get(who) or self.me
        if {*wants} - {race, player, side, alive, sees} or not near.area or player in wants and n == 1:
            return super()._GetNearestCreature(its, first, value, who, n, *more)

        def fits(one):
            if player in wants and (one is self.player) != bool(wants[player]) or race in wants and self._GetRacialType(its, one.number) != wants[race]:
                return False
            if side in wants and (self.is_foe(one) != self.is_foe(near)) != (wants[side] == self.known.get("REPUTATION_TYPE_ENEMY", 1)):
                return False
            return wants.get(alive, 1) not in (0, 1) or self.is_dead(one) != bool(wants.get(alive, 1))
        those = sorted((one for one in self.everyone.values() if one.kind == "creature" and one is not near and not one.gone and one.area is near.area and fits(one)), key=lambda one: math.dist(one.at, near.at))
        return those[n - 1].number if 0 < n <= len(those) else NOBODY

    def answer(self, its, given, words):
        """Who plays here comes in plain clothes, and nobody has to be asked for each slot"""
        return NOBODY if its.name == "GetItemInSlot" and self.everyone.get(given[1]) is self.player else super().answer(its, given, words)

    def journal(self, quest, entry, who, back=False):
        had = len(self.lines)
        super().journal(quest, entry, who, back)
        if len(self.lines) > had and who is self.player:
            its = quests_in(bytes(self.files["module.jrl"])).get(quest) if "module.jrl" in self.files else None
            self.lines[had:] = [(self.now, f"New in your journal: {str(spoken(its.get('Name')) or quest) if its else quest}", "good") if its else (self.now, f"The journal of the module has no quest {quest}", "wrong")]
            if its:
                over = any(int(one.get("ID", -1)) == entry and int(one.get("End", 0) or 0) for one in its.get("EntryList", ()))
                self.hears(f"file:{NOISES['done' if over else 'journal']}.wav")

    # ---- talks, shops, doors and places ------------------------------------------------------------------------
    def begins(self, one, talk):
        self.begun = one, (talk or str(self.row(one).get("Conversation") or "")).lower()

    def _BeginConversation(self, its, talk="", *_):
        self.begins(self.me, talk)

    def _ActionStartConversation(self, its, whom, talk="", alone=0, greets=1, *_):
        other, self.greets = self.everyone.get(whom), bool(greets)
        self.begins(other if self.me is self.player and other else self.me, talk)

    def _SpeakOneLinerConversation(self, its, talk="", *_):
        one, talk = self.me, (talk or str(self.row(self.me).get("Conversation") or "")).lower()
        if f"{talk}.dlg" in self.files:
            scene = Scene(talk, self.files, self.find, world=self, who=one)
            scene.speak(scene.talk.root["StartingList"])
            if scene.says:
                self.tell(f"{one} says: {scene.says['words']}", "says")
                self.spoken(scene)

    def spoken(self, scene, first=False):
        """The line that somebody says is heard if it has a sound. Else they greet whoever comes to them"""
        if scene.says and scene.says["sound"]:
            self.hears(f"file:{scene.says['sound'].lower()}.wav", scene.who)
        elif scene.says and first and self.greets:
            self.voiced(scene.who, HELLO)
        self.greets = True

    in_talk = staticmethod(lambda: None)  # who speaks with the player just now, see Game

    def _IsInConversation(self, its, who):
        """Whoever speaks with the player, and the player. What others say to one another isn't played"""
        other = self.begun[0] if self.begun else self.in_talk()
        return int(bool(other) and who in (other.number, self.player.number))

    def _OpenStore(self, its, store, who, dearer=0, cheaper=0):
        one = self.everyone.get(store)
        if not one:
            return self.tell("no shop opens: the shop isn't there", "wrong")
        self.shop = one, dearer, cheaper
        self.tell(f"the shop {one.name or one.tag} opens", "note")

    def moves(self, one, area, at, facing=None):
        if not area:
            return self.tell(f"{one} stays: the place to jump to isn't there" + (". In AssignCommand, OBJECT_SELF is whoever gets the command: a variable before it keeps the place" if one is self.player else ""), "wrong")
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

    def _GetStartingLocation(self, its):
        """Where players begin in the module"""
        fields = fields_in(bytes(self.files["module.ifo"])) if "module.ifo" in self.files else {}
        east, north = (float(fields.get(f"Mod_Entry_Dir_{axis}", 0) or 0) for axis in "XY")
        return Place(self.at_place(str(fields.get("Mod_Entry_Area") or "").lower()), tuple(float(fields.get(f"Mod_Entry_{axis}", 0) or 0) for axis in "XYZ"), math.degrees(math.atan2(north, east)))

    def _SetTransitionTarget(self, its, who, target):
        self.targets[who] = target

    def beyond(self, one):
        """What is on the other side of a door or a way out: what a script has said, else what the module says"""
        row = self.row(one)
        tag, kinds = str(row.get("LinkedTo") or "").lower(), LEADS_TO.get(int(row.get("LinkedToFlags", 0) or 0), LEADS_TO[None])
        return self.everyone.get(self.targets.get(one.number)) or next((there for there in self.everyone.values() if tag and there.kind in kinds and there.tag.lower() == tag and there is not one), None)

    def _GetTransitionTarget(self, its, who):
        other = self.beyond(one) if (one := self.everyone.get(who)) else None
        return other.number if other else NOBODY

    def _CreateObject(self, its, kind, blueprint, place, *rest):
        number = super()._CreateObject(its, kind, blueprint, place, *rest)
        if number != NOBODY:
            one = self.everyone[number]
            one.facing, one.since = getattr(place, "facing", 0.0), self.now
            endings = {"creature": "utc", "placeable": "utp", "item": "uti", "store": "utm"}
            one.fields = fields_in(bytes(data)) if one.kind in endings and (data := self.find(f"{one.resref}.{endings[one.kind]}")) else {}
            self.came.append(one)
            if one.kind == "creature" and f"{str(one.fields.get('ScriptSpawn') or '').lower()}.ncs" in self.files:
                self.soon(one, lambda: self.awakes(one))
        return number

    def awakes(self, one):
        """What hangs at the OnSpawn of somebody whom a script or an encounter has brought"""
        with self.at_event(one, "SPAWN_IN", own=True):
            self.runs(str(one.fields["ScriptSpawn"]), one)

    def _DestroyObject(self, its, who, wait=0.0, *rest):
        super()._DestroyObject(its, who, wait, *rest)
        if (one := self.everyone.get(who)) and one.kind != "item":
            one.gone, one.later = True, wait >= LATER
            self.states.setdefault(self.key(one), {})["gone"] = True
            self.changes.append([self.now + max(0.0, wait), self.key(one), {"gone": True}])


class Game(Fights):
    """One who plays, from the first deed on"""
    def __init__(self, files, find, answers=None):
        self.world = Played(files, find, answers)
        self.files, self.find = files, find
        self.scene = self.held = self.shop = None  # the talk, the chest and the shop that are open
        self.world.in_talk = lambda: self.scene and self.scene.who
        self.wrong, self.start, self.been = "", 0.0, set()
        self.untold = False  # whether it was said that nothing is done when an item is lost
        self.place, self.had = None, set()  # the area whose OnEnter has run, the numbers of the items whose OnAcquireItem has run
        self.silence()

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
        world.lines, world.changes, world.sounds, world.veils, world.begun, world.shop, world.went, self.start, self.wrong = [], [], [], [], None, None, None, world.now, ""
        world.events, world.died = 0, False
        if self.scene:
            self.scene.mark = None  # what they said last stands in the window by now
        carried = [item for item in world.player.items if not item.gone]
        world.purse, world.rung = (world.player.gold, len(world.player.items)), set()
        if deed[0] not in DEEDS:
            raise Trouble(f"{deed[0]} is nothing that a player does")
        self.fight = None
        self.fades()
        try:
            source = self.held or self.shop and self.shop[0]
            if world.goes_on:
                world.goes_on, world.until = bool(world.waits), world.now
            self.catches_up()
            if world.goes_on:
                world.until = world.now + SOON
            if not (deed[0] in ("steps", "leaves", "uses", "fights", "opens") and world.player.area and (one := world.places.get(str(deed[1]))) and one.area is not world.player.area):  # else they have gone on meanwhile, through a door that was still opening
                getattr(self, f"_{deed[0]}")(*deed[1:])
            self.settles()
            self.gains(source)
            for _ in range(JUMPS):
                self.opens()
                self.gains()
                self.settles()  # the first line of a talk can kill, too, or lead away. And there somebody else may begin to talk
                if not world.begun and not world.shop:
                    break
            if world.goes_on:
                self.flows()
            if self.scene and (self.scene.left() or self.scene.who.dead) and self.scene.open:
                self.scene.open = []
                world.tell(f"the talk ends here, for {self.scene.who} is gone", "note")
        except Trouble as err:
            self.wrong = str(err)
        except LOST as err:
            self.wrong = f"A script loses track of its own values here ({type(err).__name__})"
        if world.unsaid:
            world.tell("you are killed once more by then. That comes with what you do next", "note")
        self.loses(carried)
        since, heard = self.start, self.heard
        heard["fight"] = self.fight or heard["fight"]
        heard["sounds"] += [[round(max(0.0, at - since), 2), *more] for at, *more in world.sounds]
        heard["lines"] += sorted(([round(max(0.0, at - since), 2), plainly(words), kind] for at, words, kind in world.lines), key=lambda one: one[0])
        heard["changes"] += [[round(max(0.0, at - since), 2), key, what] for at, key, what in world.changes]
        heard["went"] = heard["went"] if world.went is None else round(max(0.0, world.went - since), 2)
        heard["veils"] += [[round(max(0.0, at - since), 2), *more] for at, *more in world.veils]
        heard["wrong"] = self.wrong or heard["wrong"]

    def catches_up(self):
        """What was put off before, and is due by now. It may have killed them or led them away, and what they do begins only after it"""
        self.world.rest()
        self.settles()
        self.start = self.world.now
        if self.fight:
            self.fight["at"] = self.fight["over"] = 0.0

    def flows(self):
        """While something longer is going on: what is due until then happens, and after each way into another area first what waits there"""
        world = self.world
        for _ in range(TURNS):
            world.rest()
            self.settles()
            self.opens()
            if not world.goes_on or not world.waits or world.waits[0][0] > world.until:
                break
        if world.goes_on:
            world.now = max(world.now, world.until)

    def _chats(self, words, loud="TALK"):
        """They type something that others can read. loud: how the constant for it ends. A script can change it before anybody reads it, or take it away"""
        world = self.world
        world.typed = str(words), world.known.get(f"TALKVOLUME_{loud}", 0)
        self.hangs(world.module, "Mod_OnPlrChat", own=True)
        world.lines.insert(0, (world.now, f"you say: {world.typed[0]}" if world.typed[0] else "nobody reads what you say, for a script takes it away", "says" if world.typed[0] else "note"))
        world.typed = "", 0

    def _quits(self):
        """They leave the game"""
        self.hangs(self.world.module, "Mod_OnClientLeav", own=True)
        self.world.tell("you leave the game", "note")

    def _waits(self, long=60.0):
        """They do nothing for so many seconds"""
        world = self.world
        world.goes_on, world.until = True, world.now + max(0.0, min(float(long), PATIENT))
        for n in range(1, int((world.until - world.now) / BEAT) + 1):
            world.wait(n * BEAT, world.beats, world.module, None)
        self.flows()
        world.goes_on = bool(world.waits)

    def silence(self):
        """What was told before isn't told again"""
        self.heard = {"lines": [], "changes": [], "sounds": [], "veils": [], "went": None, "door": False, "wrong": "", "fight": None}  # what the page wasn't told yet

    def opens(self):
        """What a script has begun"""
        world = self.world
        if world.begun:
            (one, talk), world.begun = world.begun, None
            self.talks(one, talk)
        if world.shop:  # a talk goes on beside it
            self.shop, world.shop = world.shop, None
            self.hangs(self.shop[0], "OnOpenStore")

    def settles(self):
        """Whoever was killed by a script dies, and whoever was led away arrives. Behind the door may lie a trap. Who is killed a second time dies when the player does something next: a script that hurts them every
        few seconds would go on without an end"""
        for _ in range(JUMPS):
            self.slays()
            self.arrives()
            if not self.world.slain or self.world.died:
                return

    def unread(self):
        """What somebody has said just now, in a talk that is over before anybody sees its window"""
        if self.scene and self.scene.mark and self.scene.says:
            at, n = self.scene.mark
            self.world.lines.insert(n, (at, f"{self.scene.who} says: {self.scene.says['words']}", "says"))
            self.scene.mark = None

    def arrives(self):
        """They are in another area by now, through a door or because a script says so: what hangs at leaving the one and at coming into the other happens"""
        world, you = self.world, self.world.player
        for _ in range(JUMPS):
            if you.area is self.place:
                return
            old, self.place = self.place, you.area
            if self.scene and self.scene.who.area is not you.area:
                self.unread()
                self._ends()
            if self.held or self.shop:
                self._closes()
            self.hangs(old, "OnExit")
            world.keep_up()
            if you.area is self.place:
                world.tell(f"you come to {you.area.name}", "good")
                self.comes(you.area)

    def gains(self, source=None):
        """The module's OnAcquireItem, for each item that is new in their bag. source: the chest or the shop from which it is"""
        world = self.world
        for _ in range(JUMPS):
            new = [item for item in world.player.items if item.number not in self.had and not item.gone]
            if not new:
                return
            self.had |= {item.number for item in new}
            for item in new:
                world.got = item, source
                self.hangs(world.module, "Mod_OnAcquirItem", own=True)
                world.got = None

    def loses(self, carried):
        """What hangs at OnUnAcquireItem isn't run, for it isn't known for which of all these ways the game does it. That is said once"""
        script = str(fields_in(bytes(self.files["module.ifo"])).get("Mod_OnUnAqreItem") or "").lower() if "module.ifo" in self.files else ""
        if f"{script}.ncs" in self.files and not self.untold and any(item.gone or item not in self.world.player.items for item in carried):
            self.untold = True
            self.world.tell(f'"{script}", which the module has at OnUnAcquireItem, isn\'t played here', "note")

    def hangs(self, one, name, own=False):
        """What the module has in this field of somebody, of a thing, of an area or of itself. A script can ask which event it is, and many of ours do: one script for all that happens to somebody"""
        with self.world.at_event(one, EVENTS[one.kind][name], own):
            return self.run(self.world.script_at(one, name), one, own)

    def run(self, script, me, own=False):
        """A script that hangs somewhere. own: only if the module brings it along, for what the game's own do there changes nothing that is played here -> whether it was there"""
        script = str(script or "").lower()
        if not script or own and f"{script}.ncs" not in self.files and script.startswith(HAVE):
            if self.world.left_out(script, me):
                self.world.rest()
            return False
        if not script.startswith(HAVE) and not self.find(f"{script}.ncs"):
            self.world.tell(f'the script "{script}" ' + ("isn't compiled" if f"{script}.nss" in self.files else "isn't there") + ", so nothing happens", "wrong")
            return True
        self.world.play(script, me)
        return True

    def one(self, key):
        thing = self.world.places.get(key) if not key.startswith("new/") else self.world.everyone.get(int(key[4:]))
        if not thing or thing.gone and not (thing.dead and thing.items) or self.world.states.get(key, {}).get("gone"):
            raise Trouble("That isn't there any more")
        return thing, self.world.row(thing)

    def stands(self, x=None, y=None, z=0.0):
        if x is not None:
            self.world.player.at = float(x), float(y), float(z)
            self.world.keep_up()

    def _begins(self, area, x, y, z=0.0, turn=0.0):
        """turn: as the game counts it, in degrees counterclockwise from the east"""
        world = self.world
        home = world.at_place(area)
        if not home:
            raise Trouble("That area isn't there any more")
        world.player.area, world.player.at, world.player.facing = home, (float(x), float(y), float(z)), float(turn)
        for name in ("Mod_OnModLoad", "Mod_OnClientEntr"):
            self.hangs(world.module, name, own=True)
        self.place = home
        self.comes(home)

    def comes(self, home):
        """The player is in this area now"""
        world = self.world
        if home.resref not in self.been:
            self.been.add(home.resref)
            for key, one in [*world.places.items()]:
                if one.area is home and one.kind == "creature" and f"{str(world.row(one).get('ScriptSpawn') or '').lower()}.ncs" in self.files:
                    self.hangs(one, "ScriptSpawn")
        self.hangs(home, "OnEnter")

    def _steps(self, key, *at):
        """Into a trigger, or into the ground of an encounter"""
        one, row = self.one(key)
        self.stands(*at)
        self.leaves_it()
        if one.kind == "encounter":
            return self.met(one, row)
        self.hangs(one, "ScriptOnEnter")
        if int(row.get("Type", 0) or 0) == 2:
            self.trapped(one, row)
        elif int(row.get("Type", 0) or 0) == 1 and not self.world.went and not self.hangs(one, "OnClick", own=True):  # a script there takes the place of the way out
            self.goes(one, row)

    def trapped(self, one, row):
        """A trap goes off. Most are gone after that"""
        world = self.world
        if not int(row.get("TrapFlag", 0) or 0) or world.states.get(world.key(one), {}).get("sprung"):
            return
        if int(row.get("TrapOneShot", 1) or 0):
            world.becomes(one, sprung=True)
        world.tell(f"the trap {one.name or one.tag} goes off" if one.kind == "trigger" else f"the trap of {one} goes off")
        if not self.hangs(one, "OnTrapTriggered"):
            world.tell("what it does to whoever steps into it isn't played", "note")

    def leaves_it(self):
        """Whoever goes on to something else closes the chest and the shop, and ends the talk"""
        if self.held or self.shop:
            self._closes()
        if self.scene:
            self._ends()

    def _leaves(self, key, *at):
        one, row = self.one(key)
        self.stands(*at)
        self.hangs(one, "ScriptOnExit")

    def met(self, one, row):
        """An encounter: how many come is a matter of the player's level, and here come as many as it brings at least"""
        if self.world.states.get(self.world.key(one), {}).get("met") or not int(row.get("Active", 1) or 0):
            return
        self.world.becomes(one, met=True)
        self.hangs(one, "OnEntered")
        beasts = [str(beast.get("ResRef") or "").lower() for beast in row.get("CreatureList", ())]
        many = max(1, int(row.get("RecCreatures", 1) or 1)) if beasts else 0
        spots = [(float(spot.get("X", 0)), float(spot.get("Y", 0)), float(spot.get("Z", 0))) for spot in row.get("SpawnPointList", ())] or [self.world.player.at]
        for n in range(min(many, 8)):
            x, y, z = spots[n % len(spots)]
            aside = n // len(spots)
            place = Place(one.area, (x + 1.2 * aside, y, z), math.degrees(math.atan2(self.world.player.at[1] - y, self.world.player.at[0] - x)))
            self.world._CreateObject(None, 1, beasts[n % len(beasts)], place)
        self.world.rest()
        if many:
            self.world.tell("in the game they attack at once. Here they wait until you do", "note")

    def goes(self, one, row):
        """Through a door or a transition to where it leads"""
        world, tag, kinds = self.world, str(row.get("LinkedTo") or ""), LEADS_TO.get(int(row.get("LinkedToFlags", 0) or 0), LEADS_TO[None])
        other = world.beyond(one)
        if not other or not other.area:
            return world.tell(f'{one} leads nowhere: there is no {" or ".join(kinds)} with the tag "{tag}"' if tag else f"{one} leads nowhere yet", "wrong")
        its = world.row(other)
        turn = math.degrees(math.atan2(float(its.get("YOrientation", 0)), float(its.get("XOrientation", 1) or 1e-9))) if other.kind == "waypoint" else math.degrees(float(its.get("Bearing", 0))) - 90
        world.moves(world.player, other.area, other.at, turn)
        self.heard["door"] = other.kind == "door"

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
            self.hangs(one, "OnUnlock")
            return False
        missing = tag and not self.has_key(tag)
        world.tell(f"{one} is locked" + (f'. The key has the tag "{tag}"' if tag else "") + (", and no item of the module has it" if missing else ""), "wrong" if missing else "no")
        world.voiced(one, "locked")
        if one.kind == "door":
            self.hangs(one, "OnFailToOpen")
        return True

    def has_key(self, tag):
        """Whether anybody can ever have an item with this tag: one lies about, in a chest, in a shop or with somebody, there is a blueprint, or a script knows the tag"""
        def lies(rows):
            for row in rows:
                code = str(row.get("InventoryRes") or row.get("TemplateResRef") or "").lower()
                if str(row.get("Tag") or "") == tag or code and (data := self.find(f"{code}.uti")) and str(fields_in(bytes(data)).get("Tag") or "") == tag:
                    return True
                if any(lies(row.get(name) or ()) for name in ("ItemList", "StoreList", "Equip_ItemList")):
                    return True
            return False
        if any(one.tag == tag for one in self.world.everyone.values() if one.kind == "item"):
            return True
        for name, data in self.files.items():
            if name.endswith(".uti") and str(fields_in(bytes(data)).get("Tag") or "") == tag or name.endswith(".ncs") and tag.encode("cp1252", "replace") in bytes(data):
                return True
            if name.endswith(".git") and any(lies([row]) for row in rows_in(bytes(data)).values()) or name.endswith((".utc", ".utp", ".utm")) and lies([fields_in(bytes(data))]):
                return True
        return False

    def _uses(self, key, *at):
        """A click on it"""
        one, row = self.one(key)
        self.stands(*at)
        self.leaves_it()
        getattr(self, f"use_{one.kind}", lambda *_: self.world.tell(f"nothing happens with {one}", "note"))(one, row)

    def use_creature(self, one, row):
        world, script, talk = self.world, str(row.get("ScriptDialogue") or "").lower(), str(row.get("Conversation") or "").lower()
        if world.is_dead(one):
            return self.searches(one)
        if world.is_foe(one):
            return world.tell(f"{one} is an enemy and doesn't talk, but fights", "no")
        if script and f"{script}.ncs" in self.files:
            had = len(world.lines)
            self.hangs(one, "ScriptDialogue")
            if world.begun or len(world.lines) > had:
                return
        elif script and script.startswith(HAVE) and "default" not in script and not talk:
            self.hangs(one, "ScriptDialogue")
            return
        if talk:
            world.begins(one, talk)
        elif not world.begun:
            world.tell(f"{one} has nothing to say", "no")  # whoever clicked waits for something

    def use_door(self, one, row):
        world = self.world
        if self.shut(one, row):
            return
        self.trapped(one, row)
        leads = row.get("LinkedTo") or one.number in world.targets
        if not world.is_so(one, "open"):
            world.becomes(one, open=True)
            world.tell(f"you open {one}")
            self.hangs(one, "OnOpen")
        elif not leads and one.dead:
            world.tell(f"{one} is broken and stays open", "no")
        elif not leads:
            world.becomes(one, open=False)
            world.tell(f"you close {one}")
            self.hangs(one, "OnClosed")
        if (leads or row.get("OnClick")) and not world.went and not self.hangs(one, "OnClick", own=True) and leads:  # a script there takes the place of the way through
            self.goes(one, row)

    def _opens(self, key, who):
        """Somebody who walks about opens a door that is in their way. One that is locked stays shut"""
        one, row = self.one(key)
        world = self.world
        if one.kind != "door" or world.is_so(one, "open") or world.is_so(one, "locked"):
            return
        world.becomes(one, open=True)
        world.opener = world.places.get(who)
        world.tell(f"{world.opener or 'somebody'} opens {one}", "note")
        self.hangs(one, "OnOpen")
        world.opener = None

    def use_placeable(self, one, row):
        world, chest = self.world, bool(int(row.get("HasInventory", 0) or 0))
        if int(row.get("Static", 0) or 0) or not int(row.get("Useable", 0) or 0):
            return world.tell(f"{one} can't be used: Useable is off", "note")
        if self.shut(one, row):
            return
        self.trapped(one, row)
        if chest:
            world.becomes(one, open=True)
            self.held = one
            world.stock(one)
            self.hangs(one, "OnOpen")
        used = self.hangs(one, "OnUsed")
        if not chest:
            world.voiced(one, "used")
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
        one.area = None  # it lies nowhere any more
        self.world.rings()
        self.world.tell(f"you take {one.name or one.tag}", "good")

    def of_use(self, item):
        """How an item can be used: "self", or "other" at something that is chosen, or "" if it tells no script of it"""
        casts = [int(one.get("Subtype", -1)) for one in self.world.row(item).get("PropertiesList") or () if int(one.get("PropertyName", -1)) == CASTS]
        return next((how for how, those in (("self", ON_THEMSELVES), ("other", ON_OTHERS)) if any(one in those for one in casts)), "")

    def _employs(self, n, key=""):
        """Uses something of the bag, on themselves or on what has this key. What it does stands in the module's OnActivateItem"""
        world = self.world
        those = [item for item in world.player.items if not item.gone]
        if not 0 <= n < len(those):
            return
        item, how = those[n], self.of_use(those[n])
        name = item.name or item.tag
        if not how:
            return world.tell(f"{name} can't be used: it has no property that tells a script of it, such as Unique Power Self Only", "note")
        at = world.player if how == "self" or key == YOURSELF else self.one(key)[0] if key else None  # none: on the ground before them
        world.tell(f"you use {name}{f' on {at}' if at and at is not world.player else ' on yourself' if key == YOURSELF else ' on the ground' if how == 'other' and not at else ''}", "note")
        world.used = item, at
        if not self.hangs(world.module, "Mod_OnActvtItem", own=True):
            world.tell(f"nothing happens with {name}: no script of the module hangs at OnActivateItem", "note")
        world.used = None
        if not item.gone and any(int(one.get("CostValue", 0)) == ONCE for one in world.row(item).get("PropertiesList") or () if int(one.get("PropertyName", -1)) == CASTS):
            item.many = getattr(item, "many", 1) - 1
            item.gone = item.many < 1

    def _closes(self, *_):
        """The chest or the shop"""
        one, shop, self.held, self.shop = self.held, self.shop, None, None
        if one and one.kind == "placeable":  # a dead one is only searched
            self.world.becomes(one, open=False)
            self.hangs(one, "OnClosed")
        if shop:
            self.hangs(shop[0], "OnStoreClosed")

    def _takes(self, n):
        world, chest = self.world, self.held
        items = [item for item in (chest.items if chest else ()) if not item.gone]
        for item in items if n is None else items[n:n + 1]:
            if item not in chest.items:
                continue  # a script has taken it away meanwhile
            chest.items.remove(item)
            if world.purses(item):
                world.tell(f"you take {item.many} gold", "good")
            else:
                world.player.items.append(item)
                world.tell(f"you take {item.name or item.tag}", "good")
            world.rings()
            world.taken = item, chest
            if chest.kind == "placeable":  # and not a dead one
                self.hangs(chest, "OnInvDisturbed")
            world.taken = None
            self.gains(chest)

    def _puts(self, n):
        """A thing of the bag into the chest that is open"""
        world, chest = self.world, self.held
        those = [item for item in world.player.items if not item.gone]
        if not chest or chest.kind != "placeable" or not 0 <= n < len(those):
            return
        item = those[n]
        world.player.items.remove(item)
        chest.items.append(item)
        world.tell(f"you put {item.name or item.tag} into {chest}", "good")
        world.rings()
        world.taken, world.put_in = (item, chest), True
        self.hangs(chest, "OnInvDisturbed")
        world.taken, world.put_in = None, False

    # ---- shops ---------------------------------------------------------------------------------------------------
    def wares(self, store):
        """What a shop has: [its blueprint, its fields, its name, whether there is always one more, the item if a script has put it there]. What it has only once is gone when it is sold"""
        if not hasattr(store, "wares"):
            store.wares = []
            for page in self.world.row(store).get("StoreList", ()):
                for one in page.get("ItemList", ()):
                    code = str(one.get("InventoryRes") or one.get("TemplateResRef") or "").lower()
                    fields = {**(fields_in(bytes(data)) if (data := self.find(f"{code}.uti")) else {}), **one}
                    store.wares.append((code, fields, named(fields) or code, bool(int(one.get("Infinite", 0) or 0)), None))
        come = [(item.resref, fields_in(bytes(data)) if (data := self.find(f"{item.resref}.uti")) else {}, item.name or item.tag, False, item) for item in store.items if not item.gone]
        return [*store.wares, *come]

    def goods(self):
        """[(its blueprint, what it is called, the price)] of the open shop"""
        if not self.shop:
            return []
        store, dearer, _ = self.shop
        more = int(self.world.row(store).get("MarkUp", 100) or 100) + dearer
        return [(code, name, asked_for(fields, more)) for code, fields, name, _, _ in self.wares(store)]

    def _buys(self, n):
        world, those = self.world, self.goods()
        if not 0 <= n < len(those):
            return
        code, name, price = those[n]
        if self.gold() < price:
            return world.tell(f"{name} costs {price} gold, and you have {self.gold()}", "no")
        store = self.shop[0]
        its = self.wares(store)[n]
        _, fields, _, always, item = its
        if item:
            store.items.remove(item)
        else:
            item = world.new("item", name, str(fields.get("Tag") or ""), code, has=variables_of(fields))
            item.fields = fields
            if not always:
                store.wares.remove(its)
        world.player.items.append(item)
        world.player.gold -= price
        world.rings()
        world.tell(f"you buy {name} for {price} gold", "good")

    # ---- talks ---------------------------------------------------------------------------------------------------
    def talks(self, one, talk):
        if f"{talk}.dlg" not in self.files:
            return self.world.tell(f'{one} would say something, but there is no conversation "{talk}"' if talk else f"{one} has no conversation", "wrong")
        self.unread()
        self.leaves_it()
        self.scene = Scene(talk, self.files, self.find, world=self.world, who=one)
        self.scene.speak(self.scene.talk.root["StartingList"])
        if not self.scene.says:
            self.scene = None
            self.world.tell(f"{one} has nothing to say now: every first line has a condition, and none is true", "wrong")
        else:
            self.world.spoken(self.scene, first=True)
        self.over()

    def over(self):
        """Whether the talk has come to its end. A line without an answer stays until somebody clicks"""
        if self.scene and not self.scene.says:
            talk, one, self.scene = self.scene.talk, self.scene.world.me, None
            self.run(talk.root.get("EndConversation"), one, own=True)

    def _says(self, way):
        if self.scene:
            before = [*self.world.lines]
            said = self.scene.answer(way)
            self.world.lines = before + self.world.lines if said else before
            if said:
                self.scene.mark = self.scene.mark and (self.scene.mark[0], self.scene.mark[1] + len(before))
                self.world.spoken(self.scene)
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
        return {"area": here, "title": you.area.name if you.area else "", "at": [round(v, 2) for v in you.at], "turn": round(you.facing, 1), **self.heard, "asked": [*world.asked.values()], "foes": self.foes(), "left": self.left(), "lasted": round(world.now - self.start, 2), **({"more": round(max(0.0, world.waits[0][0] - world.now), 2)} if world.goes_on and world.waits else {}), "along": [world.key(one) for one in world.along], "gold": gold, "xp": you.xp, "items": [[item.name or item.tag or item.resref, getattr(item, "many", 1)] for item in you.items if not item.gone],
                "uses": [[self.of_use(item), world.about(item)] for item in you.items if not item.gone],  # in the same order: how it is used, and what stands on it
                "quests": self.quests(),
                "talk": {"file": scene.name, "key": world.key(scene.who), "who": str(scene.who), "says": scene.says, "open": [{"way": one["way"], "words": one["words"]} for one in scene.open if one["shown"]],
                         "hidden": sum(not one["shown"] for one in scene.open)} if scene else None,
                "holds": {"key": world.key(self.held), "name": self.held.name or self.held.tag, "items": [[item.name or item.tag or item.resref, getattr(item, "many", 1)] for item in self.held.items if not item.gone], "takes": self.held.kind == "placeable"} if self.held else None,
                "shop": {"key": world.key(store[0]), "name": store[0].name or store[0].tag, "goods": [[name, price] for _, name, price in self.goods()]} if store else None,
                "things": {key: what for key, what in world.states.items() if key.startswith((f"{here}/", "new/")) or what.get("area") == here},
                "came": [{"key": world.key(one), "kind": one.kind, "code": one.resref, "name": one.name, "at": [round(float(v), 2) for v in one.at], "turn": round(one.facing, 1), "since": round(max(0.0, getattr(one, "since", 0.0) - self.start), 2)}
                         for one in (*world.came, *(world.places[key] for key, what in world.states.items() if what.get("area", here) != key.split("/")[0] and key in world.places)) if one.area and one.area.resref == here and (one.dead or not one.gone)]}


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
