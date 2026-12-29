"""Where people go when the day ends, for whoever plays in our own toolset (toolset/page/rounds.js): the same places that scripts/au_life.nss sends them to in the game. Rain and single hours aren't known there"""
import contextlib
import math

import demands
import hakbox
import living
import ratings
import terrain
from module_check import variables_of

WALKS = "", "guard", "patrol", "follow", "lead"  # then they are where the game's own walk leads them, or somebody else does
ON_IT = "sit", "sleep"  # whoever does it is on the thing itself and not before it


def place(root, who, does, at):
    """[x, y, turn from north or None, {"does": movement, "on": whether they are on the spot itself, "up": meters above the floor}] of what somebody does, or None if it is in another area"""
    spot = lambda one: tuple(float(one.get(long, one.get(long[0], 0)) or 0) for long in ("XPosition", "YPosition"))
    looks = lambda one: math.degrees(math.atan2(float(one.get("YOrientation", 1)), float(one.get("XOrientation", 0)))) - 90
    has, turn, goal = variables_of(who), looks(who), who
    if at:
        those = [(math.dist(spot(one), spot(who)), kind, one) for kind in ("WaypointList", "Placeable List") for one in root.get(kind) or () if str(one.get("Tag", "")) == at]
        if not those:
            return None
        _, kind, goal = min(those, key=lambda one: one[0])
        turn = looks(goal) if kind == "WaypointList" else math.degrees(float(goal.get("Bearing", 0) or 0)) + 180 if does == "sit" else None  # before a thing they look at it
    up = float(has.get("AU_UP", 0) or 0) if does == "sleep" else 0.0
    return [*(round(value, 2) for value in spot(goal)), None if turn is None else round((turn + 180) % 360 - 180, 1), {"does": living.POSES.get(does, ""), "on": does in ON_IT and bool(at), "up": round(up, 2)}]


def evenings(files, area, haks=()):
    """For ways.WALKERS: who does something else at night than by day, and where. What the day of a guard looks like the patrols know"""
    data = files[f"{area}.git"]
    if b"AU_DO_N" not in data:
        return {}

    def table(name):
        with contextlib.suppress(ValueError, KeyError, OSError):
            return hakbox.Table(files.get(f"{name}.2da") or terrain.found_file(f"{name}.2da", haks)[0])

    root, rated, out = demands.opened(data), ratings.Ratings(table), {}
    for n, who in enumerate(root.get("Creature List") or ()):
        has = {name: str(value) for name, value in variables_of(who).items()}
        if str(who.get("ScriptHeartbeat", "")).lower() != "au_life" or not has.get("AU_DO_N") or int(who.get("IsDead", 0) or 0) or not (pace := rated.meters(who)):
            continue
        its = {"pace": round(pace, 2)}
        for when, end in (("day", ""), ("night", "_N")):
            if (does := has.get(f"AU_DO{end}", "")) not in WALKS and (spot := place(root, who, does, has.get(f"AU_AT{end}", ""))):
                its[when] = [spot]
        if "night" in its or "day" in its:
            out[f"creature/{n}"] = its
    return out
