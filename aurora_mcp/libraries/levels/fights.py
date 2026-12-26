"""Encounters for a level: whoever is too weak or too strong in the list makes room for others of the same kind. Who stands somewhere is only measured, never changed. Library "levels"."""
import collections
import functools
import math

from nwn import gff

import hoard
import palette
import yardstick
from module_check import load_gff, with_variables

MARK = "AU_FOES"
FEW, MANY = 2, 4  # different ones in a list: with fewer than two it gets others, up to four
LOW, HIGH = 5, 1  # so far below and above a fair fight of one, if three come at once: the game takes the weaker ones for a weak party


class Kind:
    """Who there is: the palette of the game, of its haks and of the module"""
    def __init__(self, files, haks, yard, rows=None):
        self.files, self.yard = files, yard
        self.rows = [row for row in (palette.rows("creature", files, haks) if rows is None else rows) if "cr" in row]
        self.of = {row["resref"].lower(): row for row in self.rows}

    @functools.cache
    def fields(self, code):
        data = self.files.get(f"{code}.utc") or self.yard.get(f"{code}.utc")
        return load_gff(data)[0] if data else None

    def cr(self, who):
        return self.of.get(who, {}).get("cr", 0)

    def others(self, names, low, high):
        """Of the same people or sort of animal as those, first from the same folder of the palette. What the game offers goes before the module's own, for those may be somebody in its story. Only such
        as fight players by themselves"""
        folders = {tuple(self.of[name]["path"][:-1]) for name in names if name in self.of}
        count = collections.Counter(int(fields.get("Race", -1)) for name in names if (fields := self.fields(name)))
        races = {race for race, many in count.items() if many == max(count.values())}  # one hell hound among dogs calls no demons
        some = []
        for row in self.rows:
            if low <= row["cr"] <= high and (code := row["resref"].lower()) not in names and (fields := self.fields(code)) and int(fields.get("FactionID", 0)) == 1 and int(fields.get("Race", -2)) in races:
                some.append((tuple(row["path"][:-1]) not in folders, row["tab"] != "Standard", row))
        best = min((one[:2] for one in some), default=None)
        return [row for *place, row in some if tuple(place) == best]


def fitted(root, level, party, kind, yard, hands):
    """-> ([(name, spot, what becomes of it)], whether something was changed). hands: yardstick.Hands"""
    rows, changed, fair = [], False, yard.fair(level, party)
    for one in root.get("Encounter List") or ():
        there, name, at, more = [*(one.get("CreatureList") or ())], yardstick.name_of(one), yardstick.spot(one), 2 * math.log2(yardstick.at_a_time(one) / 3)  # six at once have to be weaker than three
        low, high = max(0.0, fair - LOW - more), max(1.0, fair + HIGH - more)
        good = [who for who in there if low <= float(who.get("CR", 0)) <= high]
        if not there or len(good) == len(there):
            continue
        mine = hoard.variable(one, MARK)
        bad = [f"{who['ResRef']} {float(who.get('CR', 0)):g}" for who in there if who not in good]
        new = kind.others({str(who["ResRef"]).lower() for who in there}, low, high)
        if not good and not new:
            rows.append((name, at, f"stays, though it doesn't fit ({', '.join(bad)}): nobody of that kind has a challenge of {round(low, 1):g} to {round(high, 1):g}. find_blueprints shows others"))
            continue
        middle = (low + high) / 2 + 1
        chosen = sorted(sorted(new, key=lambda row: (abs(row["cr"] - middle), row["resref"]))[:MANY - len(good) if len(good) < FEW else 0], key=lambda row: row["cr"])
        told = f"{', '.join(bad)} out" + (f", {', '.join(f'{row['path'][-1]} {row['cr']:g}' for row in chosen)} in" if chosen else "")
        if why := hands.off(one, not mine):
            rows.append((name, at, f"stays, though it doesn't fit ({', '.join(bad)}): {why}"))
            continue
        hands.changed += [] if mine else [one]
        one["CreatureList"] = gff.List([*good, *(gff.Struct(0, Appearance=gff.Int(int(kind.fields(row["resref"].lower()).get("Appearance_Type", 0))), CR=gff.Float(row["cr"]), ResRef=gff.ResRef(row["resref"]),
                                                             SingleSpawn=gff.Byte(0)) for row in chosen)])
        with_variables(one, {MARK: level})
        rows.append((name, at, told))
        changed = True
    if wrong := [one for one in yardstick.fights(root, kind.files, yard) if not one.calls and not yardstick.WEAK < one.hard - fair <= yardstick.STRONG]:
        those = [f"{yardstick.told_fight(one, level, party)[0]} ({round(yardstick.rating(one.hard), 1):g})" for one in wrong]
        rows += [("Who stands there", wrong[0].where, f"isn't changed. Out of line with level {level}: {'; '.join(dict.fromkeys(those[:8]))}. edit_blueprint makes somebody stronger or weaker")]
    return rows, changed
