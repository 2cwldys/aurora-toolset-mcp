"""Fights of somebody who plays in our own toolset, see playthrough.py. Nobody throws dice: whether the player wins is a question of "What if?". What matters to whoever builds is what hangs at a fight, and that happens:
the scripts of whoever is attacked, hurt and killed, what they leave behind, and what the module does when a player dies. An enemy waits until the player attacks, so that one can look around"""
import contextlib

from enacting import SOON, NOBODY, Made

HAVE = ("nw_", "x0_", "x1_", "x2_", "x3_")  # how the game's own scripts begin
FLAGS = "NW_GENERIC_MASTER"  # the variable in which SetSpawnInCondition of the game keeps what a creature does besides
THEIRS = {"nw_c2_default5": (0x400, 1005), "nw_c2_default6": (0x800, 1006), "nw_c2_default7": (0x20000, 1007)}  # what the game's own script at an attack, a wound, a death tells OnUserDefined, and with which flag
THEIRS |= {"x2_def_attacked": THEIRS["nw_c2_default5"], "x2_def_ondamage": THEIRS["nw_c2_default6"], "x2_def_ondeath": THEIRS["nw_c2_default7"]}
SAYS = {"creature": "ScriptUserDefine", "trigger": "ScriptUserDefine", "module": "Mod_OnUsrDefined", **dict.fromkeys(("placeable", "door", "area", "encounter"), "OnUserDefined")}
TEMPLE = "nw_death_temple"  # the waypoint to which the game's own script brings whoever died, if there is one
HITS = {"creature": ("ScriptAttacked", "ScriptDamaged", "ScriptDeath"), "placeable": ("OnMeleeAttacked", "OnDamaged", "OnDeath"), "door": ("OnMeleeAttacked", "OnDamaged", "OnDeath")}  # what runs, one after the other
FIRST_HITS, MORE_HITS = 10, 7  # what somebody has who begins, and with each level: about as a fighter or a cleric
BLOWS, DOWN = 2.4, 3.0  # seconds: so long a fight takes in the picture, and so long whoever has lost lies there
CRIES, DIES = 11, 18  # places in a voice set: VOICE_CHAT_GATTACK1, VOICE_CHAT_DEATH
NEVER = {"Plot": "can't be hurt: Plot is on", "IsImmortal": "can't die: Immortal is on"}


def holds(effect, name):
    """The effect of this name that is in another one, or None"""
    if not isinstance(effect, Made) or effect.name == name:
        return effect if isinstance(effect, Made) else None
    return next((found for part in effect.given if (found := holds(part, name))), None)


class Wounded:
    """What scripts learn of it. struck: who has hurt somebody last, harm: so many hit points they have lost, hurt: whether they are almost dead, dead: whether they are, never: what a script has said of NEVER"""
    dying = False  # whether the player lies there and can still be healed
    died = False  # whether they have fallen already with this deed. Who is killed again falls with the next one
    unsaid = False  # whether nobody was told yet that they die
    opener = None  # who opens a door, if it isn't the player
    dealt = None  # {kind of damage: points} of the wound that a script has made, None for one of the player's
    signal = None  # the number of the event that a script has signaled, while OnUserDefined runs

    def _ExecuteScript(self, its, script, who=0, *rest):
        if not (self.own and script.lower().startswith(HAVE) and f"{script.lower()}.ncs" not in self.files):
            super()._ExecuteScript(its, script, who, *rest)
        elif one := self.everyone.get(who):
            self.left_out(script, one)

    def left_out(self, script, one):
        """A script of the game isn't played, but it would have told OnUserDefined of it, and many a module counts its dead there -> whether it does"""
        flag, number = THEIRS.get(script.lower(), (0, 0))
        told = bool(flag & int(one.has.get(FLAGS, 0) or 0))
        if told:
            self.soon(one, lambda: self.signals(one, number))
        return told

    def signals(self, one, number):
        script = str(self.settings(one).get(SAYS.get(one.kind)) or "").lower()
        if f"{script}.ncs" not in self.files:
            return
        before, self.signal = self.signal, number
        try:
            with self.at_event(one, "USERDEFINED" if one.kind == "door" else "USER_DEFINED_EVENT", own=True):
                self.runs(script, one)
        finally:
            self.signal = before

    def _SignalEvent(self, its, who, event):
        one = self.everyone.get(who)
        if one and not one.gone and isinstance(event, Made) and event.name == "EventUserDefined":
            self.soon(one, lambda: self.signals(one, event.given[0]))

    def _GetUserDefinedEventNumber(self, its):
        return self.answer(its, (), []) if self.signal is None else self.signal

    def _GetLastOpenedBy(self, its, *_):
        return (self.opener or self.player).number

    def _SetDroppableFlag(self, its, item, on):
        if one := self.everyone.get(item):
            one.drops = bool(on)

    def _GetDroppableFlag(self, its, item):
        return int(bool((one := self.everyone.get(item)) and one.drops))

    def _GetPCSpeaker(self, its):
        return NOBODY if self.hung else self.player.number

    @contextlib.contextmanager
    def at_event(self, one, what, own=False):
        """While it runs, a script that asks for the event hears this one. what: how its constant ends. Nobody talks then, and the values of a line belong to that line. own: what the game's own scripts do here is left out, also those that a script of the
        module goes on to"""
        before = self.event, self.hung, self.given, self.own
        self.event, self.hung, self.given, self.own = self.known.get(f"EVENT_SCRIPT_{one.kind.upper()}_ON_{what}", 0), True, {}, own
        try:
            yield
        finally:
            self.event, self.hung, self.given, self.own = before

    def row_says(self, one, name):
        return bool(int(self.row(one).get(name, 0) or 0))

    def is_dead(self, one):
        return self.row_says(one, "IsDead") if one.dead is None else one.dead

    def spared(self, one):
        """Why nobody can kill them, or nothing"""
        return next((words for name, words in NEVER.items() if one.never.get(name, self.row_says(one, name))), "")

    def dies(self, one, by):
        """Somebody or something is dead, whoever did it. What they carry and may drop stays"""
        one.struck, one.dead, one.hurt, one.harm = by, True, False, 0
        self.stock(one)
        for row in () if one.bare else self.row(one).get("Equip_ItemList", ()):
            if int(row.get("Dropable", 0) or 0):
                one.items.append(self.item_of(row, row.get("EquippedRes")))
        one.bare = True
        one.items[:] = [item for item in one.items if item.drops and not item.gone]
        self.becomes(one, dead=True, **({"open": True, "locked": False} if one.kind == "door" else {}))
        if one.kind == "creature":
            self.voiced(one, DIES)

    def killed(self, one, by):
        """The same by a script. What hangs at OnDeath runs as soon as that one is through"""
        if one.kind not in HITS or self.is_dead(one) or one.gone:
            return
        if spared := self.spared(one):
            return self.tell(f"{one} {spared}", "no")
        if one is self.player:
            one.dead, self.slain, self.unsaid = True, by, self.died
            return None if self.died else self.tell("you die")
        self.dies(one, by)
        self.tell(f"{one} dies")
        self.undergoes(one, -1, "DEATH")

    def undergoes(self, one, which, what):
        """A script of the module that hangs at something that another script has done to them. which: of HITS, what: how the constant of the event ends"""
        script = self.script_at(one, HITS[one.kind][which]) if one.kind in HITS and one is not self.player else ""

        def runs():
            with self.at_event(one, what, own=True):
                self.runs(script, one)
        if f"{script}.ncs" in self.files:
            self.soon(one, runs)
        else:
            self.left_out(script, one)

    def _ApplyEffectToObject(self, its, lasts, effect, who, long=0.0):
        super()._ApplyEffectToObject(its, lasts, effect, who, long)
        one = self.everyone.get(who)
        if not one or one.gone or one.kind not in HITS:
            return
        if holds(effect, "EffectResurrection") and self.is_dead(one):
            one.dead, one.harm = False, 0
            if one is not self.player:
                self.becomes(one, dead=False)
        points = lambda name: given if (its := holds(effect, name)) and its.given and isinstance(given := its.given[0], int) else 0
        if heals := points("EffectHeal"):
            one.harm, one.hurt = max(0, one.harm - heals), False
            one.dead = False if one is self.player and self.dying else one.dead  # who is dead stays dead
        if holds(effect, "EffectDeath"):
            return self.killed(one, self.me)
        harm, plot = points("EffectDamage"), one.never.get("Plot", self.row_says(one, "Plot"))
        if harm and plot:
            return self.tell(f"{one} {NEVER['Plot']}", "no")
        if harm and (left := self._GetCurrentHitPoints(its, who)) > 0:
            one.harm += harm
            if harm >= left:
                return self.killed(one, self.me)
            one.struck = self.me
            said = holds(effect, "EffectDamage").given
            self.dealt = {said[1] if len(said) > 1 else self.known.get("DAMAGE_TYPE_MAGICAL", 8): harm}
            self.undergoes(one, 1, "DAMAGED")

    def last(self, who):
        one = self.everyone.get(who)
        return one.struck.number if one and one.struck else NOBODY

    def _GetLastAttacker(self, its, who=0):
        return self.last(who)
    _GetLastDamager = _GetLastHostileActor = _GetLastAttacker

    def _GetLastKiller(self, its):
        return self.last(self.me.number)

    def _GetIsDead(self, its, who, *_):
        return int(bool((one := self.everyone.get(who)) and self.is_dead(one)))

    def _GetMaxHitPoints(self, its, who=0):
        one = self.everyone.get(who)
        if one is self.player:
            return self.ask("How many hit points do you have?", FIRST_HITS + MORE_HITS * (self.level(asks=False) - 1), "number")
        row = self.row(one) if one else {}
        return max(1, int(row.get("MaxHitPoints", row.get("HP", 1)) or 1)) if one else 0

    def _GetCurrentHitPoints(self, its, who=0):
        """Whoever is hurt in a fight has one left, so that those who give up do it"""
        one = self.everyone.get(who)
        return 0 if not one or self.is_dead(one) else 1 if one.hurt else max(1, self._GetMaxHitPoints(its, who) - one.harm)

    def _GetDamageDealtByType(self, its, kind):
        """A script says itself what it deals. What the weapon of the player does besides is asked: with a holy sword another thing happens than with a rusty one"""
        if self.dealt is not None:
            return self.dealt.get(kind, -1)
        name = self.names.get(("DAMAGE_TYPE_", kind), "").removeprefix("DAMAGE_TYPE_").lower().replace("_", " ")
        if name in ("bludgeoning", "piercing", "slashing", "base weapon", ""):
            return 5 if name else -1
        return 5 if self.ask(f"Does your weapon deal {name} damage?", 0, "yes") else -1

    def _SetIsDestroyable(self, its, goes, rises=1, chosen=0, who=0, *_):
        one = self.everyone.get(who) if who else self.me
        if one and one.stays == bool(goes):
            one.stays = not goes
            self.becomes(one, stays=one.stays)
            self.tell(f"the dead body of {one} {'goes' if goes else 'stays'}", "note")

    def _SetPlotFlag(self, its, who, on):
        self.spares(who, "Plot", on, "be hurt")

    def _SetImmortal(self, its, who, on):
        self.spares(who, "IsImmortal", on, "die")

    def spares(self, who, name, on, what):
        if one := self.everyone.get(who):
            one.never = {**one.never, name: bool(on)}
            self.tell(f"{one} can{chr(39) + 't' if on else ''} {what} from now on")


class Fights:
    """What the player does and what comes of it"""
    fight = None  # {"key": with whom, "won": whether, None if it ended otherwise, "at": after how many seconds, "over": and after how many the player can walk again} of a deed

    def lasts(self, name, seconds):
        """The fight goes on for so long before the next thing happens"""
        self.world.now = max(self.world.now, self.start + self.fight["at"] + seconds)
        self.fight |= {"over": round(self.world.now - self.start, 2)} | ({name: round(self.world.now - self.start, 2)} if name else {})

    def _fights(self, key, x=None, y=None, z=0.0, won=True, *there):
        """won: how it ends. there: where they stand by now, if they have walked about, and whether they have begun it"""
        there, theirs = there[:2], len(there) > 2 and bool(there[2])
        one, row = self.one(key)
        if len(there) == 2 and one.kind == "creature":
            one.at = (*map(float, there), one.at[2])
        world, own = self.world, {"own": True}  # what the game's own scripts do in a fight is for a real one
        self.stands(x, y, z)
        self.leaves_it()
        if one.kind not in HITS or world.is_dead(one):
            return world.tell(f"{one} is {'dead' if one.kind == 'creature' else 'broken'} already" if one.kind in HITS else f"nobody can fight {one}", "no")
        if spared := world.spared(one):
            return world.tell(f"{one} {spared}", "no")
        foe = one.kind == "creature" and world.is_foe(one)
        if one.kind == "creature" and not foe:
            world.tell(f"{one} was no enemy. In the game all of the same faction turn on you", "note")
            one.hostile = True
        attacked, damaged, death = HITS[one.kind]
        world.beats()  # one goes by before anybody has reached them
        one.struck, self.fight = world.player, {"key": key, "won": None, "at": 0.0, "over": 0.0}
        world.tell(f"{one} attacks you" if theirs else f"you attack {one}")
        if one.kind == "creature":
            world.voiced(one, CRIES)
        world.dealt = None
        self.hangs(one, attacked, **own)
        self.lasts("at", BLOWS)
        if one.gone or one.dead or world.slain:  # their own script has ended it
            return None
        if won or one.kind != "creature":
            one.hurt = True
            self.hangs(one, damaged, **own)
            if one.gone or one.dead or world.slain or foe and not world.is_foe(one):
                one.hurt = False
                return None if one.gone or one.dead or world.slain else world.tell(f"{one} gives up", "good")
            if spared := world.spared(one):  # a script has just said so
                one.hurt = False
                return world.tell(f"{one} {spared}", "no")
            self.fight["won"] = True
            world.dies(one, world.player)
            world.tell(f"{one} is {'dead' if one.kind == 'creature' else 'broken'}" + (". Something is left to take" if one.items else ""), "good")
            if rating := float(row.get("ChallengeRating", 0) or 0):
                world.tell(f"in the game it is a challenge of {rating:g}, and you get experience for it", "note")
            if one.stays and not world.goes_on:  # something may still happen to it: whoever would rise again in ten seconds can be kept from it until then
                world.goes_on, world.until = True, world.now + SOON
            return self.hangs(one, death, **own)
        self.fight["won"] = False
        world.tell(f"{one} defeats you, and you die")
        return self.falls(one)

    def slays(self):
        """A script has killed the player, and by now it has come to its end"""
        world = self.world
        if world.slain and not world.died:
            if world.unsaid:
                world.tell("you die")
            by, world.slain, world.unsaid = world.slain, None, False
            at = round(world.now - self.start, 2)
            self.fight = {"key": self.fight["key"] if self.fight else "", "won": False, "at": at, "over": at}
            self.falls(by)

    def falls(self, by):
        """The player dies. What the module does then happens, and they get up again"""
        world, you = self.world, self.world.player
        you.struck, you.dead, you.harm, world.slain, world.begun, world.died = by, True, 0, None, None, True
        if self.scene and self.scene.open:
            self.scene.open = []
            world.tell("the talk ends here, for you are dead", "note")
        world.long = DOWN  # a script that looks every few seconds whether they still lie there would go on for a minute
        try:
            world.dying = True
            self.hangs(world.module, "Mod_OnPlrDying", own=True)
            world.dying = False
            if not you.dead:
                you.struck = None
                return world.tell("you were only dying, and are on your feet again", "good")
            self.hangs(world.module, "Mod_OnPlrDeath", own=True)
        finally:
            world.long, world.dying, world.slain = type(world).long, False, None
        if you.dead:
            self.lasts("", DOWN)
            world.tell("you press Respawn", "note")
            if not self.hangs(world.module, "Mod_OnSpawnBtnDn", own=True) and (temple := next((one for one in world.everyone.values() if one.kind == "waypoint" and one.tag.lower() == TEMPLE), None)):
                world.moves(you, temple.area, temple.at)
        if you.dead:  # and no script has said so already
            world.tell("you are alive again")
        you.dead, you.struck, world.slain = False, None, None
        world.long = DOWN  # what the script that killed them has put off. What is later than that comes with what the player does next
        try:
            world.rest()
        finally:
            world.long = type(world).long
        return None

    def searches(self, one):
        """What a dead one has left behind"""
        if not any(not item.gone for item in one.items):
            return self.world.tell(f"{one} is dead", "no")
        self.held = one
        return None

    def fades(self):
        """The dead are gone for scripts a few seconds later, unless one of them has said that the body stays. What they left can still be taken, and through a broken door one can go"""
        for one in self.world.everyone.values():
            if one.dead and not one.stays and one is not self.world.player and one.kind != "door":
                one.gone = True

    def foes(self):
        """The keys of those here whom one attacks"""
        world = self.world
        return [world.key(one) for one in world.everyone.values() if one.kind == "creature" and one is not world.player and one.area is world.player.area and not one.gone and not world.is_dead(one) and world.is_foe(one)]

    def left(self):
        """The keys of the dead who have something left"""
        world = self.world
        return [world.key(one) for one in world.everyone.values() if one.dead and one.area is world.player.area and any(not item.gone for item in one.items) and one is not world.player]
