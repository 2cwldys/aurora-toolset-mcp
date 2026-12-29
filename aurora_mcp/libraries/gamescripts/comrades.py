"""Who comes along with somebody who plays, see playthrough.py: whom a script has made a henchman, such as a daughter whom one brings home. They stay close, go on into the next area, and stay behind when a script sends
them away"""
import math

from enacting import NOBODY

HENCHMAN = 1  # ASSOCIATE_TYPE_HENCHMAN
BEHIND = 1.4  # meters behind the player, and each further one so much more
ROOM = 1  # so many come along at once, unless a script allows more


class Comrades:
    """along: those who come along by now, in this order. room: how many may"""
    room = ROOM

    def _AddHenchman(self, its, master, who=0):
        one = self.everyone.get(who)
        if not one or self.everyone.get(master) is not self.player:
            return self.tell(f"{one or 'nobody'} joins {self.who(master)}", "note")
        if one in self.along:
            return None
        if len(self.along) >= self.room:
            return self.tell(f"{one} can't come along: no more than {self.room} at a time, and SetMaxHenchmen allows more", "wrong")
        self.along.append(one)
        return self.tell(f"{one} comes along with you", "good")

    def _RemoveHenchman(self, its, master, who=0):
        if (one := self.everyone.get(who)) in self.along:
            self.along.remove(one)
            self.becomes(one, at=[round(float(value), 2) for value in one.at], turn=one.facing, area=one.area.resref)
            self.tell(f"{one} stays here")

    def _GetMaster(self, its, who=0):
        return self.player.number if self.everyone.get(who) in self.along else NOBODY

    def _GetHenchman(self, its, master=0, n=1):
        return self.along[n - 1].number if self.everyone.get(master) is self.player and 0 < n <= len(self.along) else NOBODY

    def _GetFactionEqual(self, its, who, other=0):
        """Whoever comes along belongs to the player's side"""
        with_you = [self.everyone.get(one) in (self.player, *self.along) for one in (who, other)]
        return int(all(with_you)) if any(with_you) else self.answer(its, (who, other), [self.who(who), self.who(other)])

    def _GetAssociate(self, its, kind, master=0, n=1):
        return self._GetHenchman(its, master, n) if kind == HENCHMAN else NOBODY

    def _GetAssociateType(self, its, who):
        return HENCHMAN if self.everyone.get(who) in self.along else 0

    def _GetMaxHenchmen(self, its):
        return self.room

    def _SetMaxHenchmen(self, its, many):
        self.room = max(0, many)

    def keep_up(self):
        """They are where the player is"""
        you = self.player
        self.along[:] = [one for one in self.along if not one.gone and not one.dead]
        for n, one in enumerate(self.along, 1):
            back, moved = math.radians(you.facing) + math.pi, one.area is not you.area
            one.area, one.at = you.area, (you.at[0] + math.cos(back) * BEHIND * n, you.at[1] + math.sin(back) * BEHIND * n, you.at[2])
            if moved:
                self.becomes(one, at=[round(float(value), 2) for value in one.at], turn=round(you.facing, 1), area=you.area.resref)
