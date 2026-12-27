"""Who would come when a player walks in, and where: the preview shows them pale, for nobody is there yet. It is read from the area as it is saved, so the encounters that somebody made in the toolset are shown, too.
Library "encounters"."""
import collections
import math

import ambushes
import waves
import yardstick
from module_check import variables_of

BEFORE = 1.4  # meters: who comes later to the same spot is shown so far before who comes first


def would_come(git):
    """scenes.COMES -> [(blueprint, x, y, z, the way they look to, "Ambush 1, at once")]. Our own go first and those that are switched off last, for not all of a crowded area are drawn"""
    out, shown, numbers = [], collections.Counter(), {id(one): old.number for old in waves.ours(git).values() for one in old.those}

    def come(who, spots, words):
        for n, code in enumerate(who):
            x, y, z, turn = spots[n % len(spots)]
            ahead, way = BEFORE * shown[x, y], math.radians(turn)
            shown[x, y] += 1
            out.append((code, x - math.sin(way) * ahead, y + math.cos(way) * ahead, z, turn, words))

    encounters, marks = [(one, int(one.get("Active", 1))) for one in git.get("Encounter List") or () if one.get("CreatureList")], collections.defaultdict(list)
    for one, _ in encounters:
        if id(one) in numbers:
            come(kinds(one)[:1] * most(one), spawns(one), f"Ambush {numbers[id(one)]}, at once")
    for one in git.get("WaypointList") or ():
        marks[str(one.get("Tag", ""))].append((*(float(one.get(f"{axis}Position", 0)) for axis in "XYZ"), math.degrees(math.atan2(float(one.get("YOrientation", 1)), float(one.get("XOrientation", 0)))) - 90))
    for one in git.get("TriggerList") or ():
        own, words = variables_of(one), ""
        for n in range(1, int(own.get("AU_GROUPS", 0)) + 1 if id(one) in numbers else 1):
            who = [code for code, _, many in (part.partition("*") for part in str(own.get(f"AU_WHO_{n}", "")).split()) for _ in range(int(many or 1))]
            if n == 1 or own.get(f"AU_WHEN_{n}"):  # the others come with those before them
                words = f"Ambush {numbers[id(one)]}, {times(git, one, own, n)}"
            if spots := marks[str(own.get(f"AU_FROM_{n}", ""))]:
                come(who, spots, words)
    for one, on in sorted(encounters, key=lambda row: not row[1]):
        if id(one) not in numbers:  # the game draws by lot who of them comes and where, so each kind and each place is there once
            points, some = one.get("SpawnPointList"), kinds(one)  # without a spawn point it looks for one itself: then they are shown where it begins
            words = ", ".join([yardstick.name_of(one), f"up to {most(one)}", *([] if points else ["from somewhere out of sight"]), *([] if on else ["switched off so far"]), "such as"])
            come([some[n % len(some)] for n in range(min(most(one), max(len(points or ()), len(some))))], spawns(one), words)
    return out


def kinds(encounter):
    return [str(who.get("ResRef", "")).lower() for who in encounter["CreatureList"]]


def most(encounter):
    return max(1, int(encounter.get("MaxCreatures", 1)))


def spawns(encounter):
    """[(x, y, z, the way they look to)]"""
    return [(*(float(point.get(axis, 0)) for axis in "XYZ"), math.degrees(float(point.get("Orientation", 0)))) for point in encounter.get("SpawnPointList") or ()] or [(*yardstick.spot(encounter), float(encounter.get("ZPosition", 0)), 0.0)]


def times(git, trigger, own, n):
    """When a group of a trigger comes, in words, from what stands in its variables: "at once and every 10 seconds, only at night" """
    kind, _, more = str(own.get(f"AU_WHEN_{n}", "")).partition(" ")
    what, things = "", waves.things_of(git)
    if kind == "dies":
        what = next((f"the {yardstick.name_of(one)}" for one in things if str(one.get("Tag")) == more), more)
    if kind == "rung":
        kind, what = next(((called(one), f"the {yardstick.name_of(one)}") for one in things if f"{trigger['Tag']} {n}" in rings(one)), ("used", "what calls them"))
    words = waves.when_of(ambushes.Group(when=kind, seconds=int(more) if more.isdigit() else 0, what=what), n - 1, n > 1)
    if n == 1 and (every := int(own.get("AU_EVERY", 0))):
        words += f" and every {waves.span(every)}"
    return words + (f", only {waves.times(str(own['AU_ONLY']))}" if n == 1 and own.get("AU_ONLY") else "")


def rings(thing):
    """{"AU_AMBUSH_1 2"}: which groups of which ambushes a thing calls"""
    words = str(variables_of(thing).get("AU_RINGS", "")).split()
    return {" ".join(pair) for pair in zip(words[::2], words[1::2])}


def called(thing):
    """What has to happen to a thing that calls them: "opens", "used", "gone" """
    return next((how for how, (field, _) in waves.EVENTS.items() if str(thing.get(field) or "") == waves.SCRIPT), "used")
