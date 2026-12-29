"""Fights of somebody who plays in our own toolset, see playthrough.py. Nobody throws dice: whether the player wins is a question of "What if?". What matters to whoever builds is what hangs at a fight, and that happens:
the scripts of whoever is attacked, hurt and killed, what they leave behind, and what the module does when a player dies. An enemy waits until the player attacks, so that one can look around"""
import contextlib

from enacting import NOBODY, Made

HAVE = ("nw_", "x0_", "x1_", "x2_", "x3_")  # how the game's own scripts begin
WIN = "Do you win your fights?"
TEMPLE = "nw_death_temple"  # the waypoint to which the game's own script brings whoever died, if there is one
HITS = {"creature": ("ScriptAttacked", "ScriptDamaged", "ScriptDeath"), "placeable": ("OnMeleeAttacked", "OnDamaged", "OnDeath"), "door": ("OnMeleeAttacked", "OnDamaged", "OnDeath")}  # what runs, one after the other
BLOWS, DOWN = 2.4, 3.0  # seconds: so long a fight takes in the picture, and so long whoever has lost lies there
CRIES, DIES = 11, 18  # places in a voice set: VOICE_CHAT_GATTACK1, VOICE_CHAT_DEATH
NEVER = {"Plot": "can't be hurt: Plot is on", "IsImmortal": "can't die: Immortal is on"}


def holds(effect, name):
    """The effect of this name that is in another one, or None"""
    if not isinstance(effect, Made) or effect.name == name:
        return effect if isinstance(effect, Made) else None
    return next((found for part in effect.given if (found := holds(part, name))), None)


class Wounded:
    """What scripts learn of it. struck: who has hurt somebody last, hurt: whether they are almost dead, dead: whether they are, never: what a script has said of NEVER"""
    hung = own = False  # whether what runs hangs at something, and is no line of a talk; whether the game's own scripts are left out

    def _ExecuteScript(self, its, script, *rest):
        if not (self.own and script.lower().startswith(HAVE) and f"{script.lower()}.ncs" not in self.files):
            super()._ExecuteScript(its, script, *rest)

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
        one.struck, one.dead, one.hurt = by, True, False
        if one is self.player:
            return
        self.stock(one)
        for row in self.row(one).get("Equip_ItemList", ()):
            if int(row.get("Dropable", 0) or 0):
                one.items.append(self.item_of(row, row.get("EquippedRes")))
        one.items[:] = [item for item in one.items if item.drops and not item.gone]
        self.becomes(one, dead=True)
        if one.kind == "creature":
            self.voiced(one, DIES)

    def killed(self, one, by):
        """The same by a script: what hangs at OnDeath runs at once"""
        if one.kind not in HITS or self.is_dead(one) or one.gone:
            return
        if spared := self.spared(one):
            return self.tell(f"{one} {spared}", "no")
        self.dies(one, by)
        self.tell(f"{one} dies")
        script = str(self.row(one).get(HITS[one.kind][-1]) or "").lower()
        if f"{script}.ncs" in self.files:
            with self.at_event(one, "DEATH", own=True):
                self.runs(script, one)

    def _ApplyEffectToObject(self, its, lasts, effect, who, long=0.0):
        super()._ApplyEffectToObject(its, lasts, effect, who, long)
        one = self.everyone.get(who)
        if not one:
            return
        if holds(effect, "EffectResurrection"):
            one.dead = False
        harm = holds(effect, "EffectDamage")
        if holds(effect, "EffectDeath") or harm and one is not self.player and isinstance(harm.given[0], int) and harm.given[0] >= self._GetCurrentHitPoints(its, who) > 0:
            self.killed(one, self.me)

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
            return self.ask("How many hit points do you have?", 10, "number")
        row = self.row(one) if one else {}
        return max(1, int(row.get("MaxHitPoints", row.get("HP", 1)) or 1)) if one else 0

    def _GetCurrentHitPoints(self, its, who=0):
        """Whoever is hurt has one left, so that those who give up do it"""
        one = self.everyone.get(who)
        return 0 if not one or self.is_dead(one) else 1 if one.hurt else self._GetMaxHitPoints(its, who)

    def _SetIsDestroyable(self, its, goes, *_):
        self.me.stays = not goes
        self.becomes(self.me, stays=self.me.stays)
        self.tell(f"the dead body of {self.me} {'goes' if goes else 'stays'}", "note")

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

    def _fights(self, key, x=None, y=None, z=0.0, won=None):
        """won: how it ends, or None as "What if?" says"""
        one, row = self.one(key)
        world, own = self.world, {"own": True}  # what the game's own scripts do in a fight is for a real one
        self.stands(x, y, z)
        self.leaves_it()
        if one.kind not in HITS or world.is_dead(one):
            return world.tell(f"{one} is dead already" if one.kind in HITS else f"nobody can fight {one}", "no")
        if spared := world.spared(one):
            return world.tell(f"{one} {spared}", "no")
        foe = one.kind == "creature" and world.is_foe(one)
        if one.kind == "creature" and not foe:
            world.tell(f"{one} was no enemy. In the game all of the same faction turn on you", "note")
        attacked, damaged, death = HITS[one.kind]
        one.struck, self.fight = world.player, {"key": key, "won": None, "at": 0.0, "over": 0.0}
        world.tell(f"you attack {one}")
        if one.kind == "creature":
            world.voiced(one, CRIES)
        self.hangs(one, attacked, **own)
        self.lasts("at", BLOWS)
        if won is None:
            won = bool(world.ask(WIN, 1, "yes"))
        if won or one.kind != "creature":
            one.hurt = True
            self.hangs(one, damaged, **own)
            if one.gone or foe and not world.is_foe(one):
                one.hurt = False
                return None if one.gone else world.tell(f"{one} gives up", "good")
            if spared := world.spared(one):  # a script has just said so
                one.hurt = False
                return world.tell(f"{one} {spared}", "no")
            self.fight["won"] = True
            world.dies(one, world.player)
            world.tell(f"{one} is {'dead' if one.kind == 'creature' else 'broken'}" + (". Something is left to take" if one.items else ""), "good")
            if rating := float(row.get("ChallengeRating", 0) or 0):
                world.tell(f"in the game it is a challenge of {rating:g}, and you get experience for it", "note")
            return self.hangs(one, death, **own)
        self.fight["won"] = False
        return self.falls(one)

    def falls(self, by):
        """The player dies. What the module does then happens, and they get up again"""
        world, you = self.world, self.world.player
        world.dies(you, by)
        world.tell(f"{by} defeats you, and you die")
        world.long = DOWN  # a script that looks every few seconds whether they still lie there would go on for a minute
        try:
            for name in ("Mod_OnPlrDying", "Mod_OnPlrDeath"):
                self.hangs(world.module, name, own=True)
        finally:
            world.long = type(world).long
        if you.dead:
            self.lasts("", DOWN)
            world.tell("you press Respawn", "note")
            if not self.hangs(world.module, "Mod_OnSpawnBtnDn", own=True) and (temple := next((one for one in world.everyone.values() if one.kind == "waypoint" and one.tag.lower() == TEMPLE), None)):
                world.moves(you, temple.area, temple.at)
        if you.dead:  # and no script has said so already
            world.tell("you are alive again")
        you.dead, you.struck = False, None

    def searches(self, one):
        """What a dead one has left behind"""
        if not any(not item.gone for item in one.items):
            return self.world.tell(f"{one} is dead", "no")
        self.held = one
        return None

    def fades(self):
        """The dead are gone for scripts a few seconds later, unless one of them has said that the body stays. What they left can still be taken"""
        for one in self.world.everyone.values():
            if one.dead and not one.stays and one is not self.world.player:
                one.gone = True

    def foes(self):
        """The keys of those here whom one attacks"""
        world = self.world
        return [world.key(one) for one in world.everyone.values() if one.kind == "creature" and one is not world.player and one.area is world.player.area and not one.gone and not world.is_dead(one) and world.is_foe(one)]

    def left(self):
        """The keys of the dead who have something left"""
        world = self.world
        return [world.key(one) for one in world.everyone.values() if one.dead and one.area is world.player.area and any(not item.gone for item in one.items) and one is not world.player]
