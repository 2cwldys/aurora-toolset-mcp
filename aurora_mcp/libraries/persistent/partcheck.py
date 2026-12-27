"""What is wrong with ready parts that somebody has set up: what leads nowhere or gives nothing, two that take each other's things, a sign without its home, an area without the scripts that all others have. Such faults make no
noise: the module runs, and a player pays for a door that doesn't open"""
from collections import Counter
from types import SimpleNamespace
from typing import NamedTuple

import ownparts
import partsetup
import questing
import readyparts
from jobs import spot_of
from module_check import variables_of
from plans import Kept

MUST, ASKS, MAYBE, TOLD = 3, 2, 1, 0  # see tilesense.REMARKS


class Placed(NamedTuple):
    area: str
    part: ownparts.Part  # with the values of this one
    entry: dict

    @property
    def named(self):
        x, y = spot_of(self.entry)[:2]
        return f"{(ownparts.named(self.entry) or (self.part.tag,))[-1]} at ({x:g}, {y:g})"


def parts_placed(module):
    """[Placed] of everything placed that runs a script of the module and has settings or keeps something"""
    scripts, out = ownparts.scripts_of(module.files), []
    ends = {kind: end for end, kind in ownparts.KINDS.items()}
    for area, kind, entry in partsetup.everything(module, ("door", "placeable", "trigger")):
        part = ownparts.part_of(f"{str(entry.get('TemplateResRef') or '').lower()}.{ends[kind]}", entry, scripts)
        if part and part.events:
            out.append(Placed(area, part, entry))
    return out


def looked_over(module):
    """[(weight, area, what is wrong)]"""
    there, out = parts_placed(module), []
    if not there and not partsetup.usual(module):
        return []
    tags = Counter(str(entry.get("Tag") or "") for _, _, entry in partsetup.everything(module))
    for one in there:
        for setting in one.part.settings:
            if setting.role == "goal" and setting.sure:
                if partsetup.nothing(setting.value) or not tags.get(str(setting.value)):
                    out.append((MUST, one.area, f"{one.named} leads nowhere: nothing in the module has the tag {setting.value or '(empty)'} ({setting.name})"))
                elif tags[str(setting.value)] > 1:
                    out.append((ASKS, one.area, f"{one.named} leads to the tag {setting.value}, which {tags[str(setting.value)]} things have. The game takes any of them"))
            elif setting.role == "thing" and setting.sure and setting.value is not None and (partsetup.nothing(setting.value) or not partsetup.exists(module, setting.value)):
                out.append((MUST, one.area, f"{one.named} gives nothing: there is no blueprint {setting.value or '(empty)'} ({setting.name})"))
            elif setting.role == "price" and setting.value == 0:
                out.append((MAYBE, one.area, f"{one.named} costs nothing ({setting.name} is 0)"))
    same, shares = {}, {}
    for one in there:
        texts, numbers = readyparts.identity(one.part)
        if texts:
            same.setdefault((tuple(sorted(one.part.events.items())), tuple((s.name, s.value) for s in (*texts, *numbers))), []).append(one)
        elif "kept by its tag" in one.part.traits and "keeps things" in one.part.traits:
            shares.setdefault(str(one.entry.get("Tag") or ""), []).append(one)
    for (_, which), those in same.items():
        if len(those) > 1:
            out.append((ASKS, those[1].area, f"{' and '.join(f'{one.named} in {module.titles[one.area]}' for one in those[:3])} have the same number ({', '.join(f'{name} {value}' for name, value in which)}), so whoever rents one has all of them. "
                        "Two doors of one home are meant so, two homes are not"))
    for tag, those in shares.items():
        if len(those) > 1:
            out.append((ASKS, those[1].area, f"{' and '.join(f'{one.named} in {module.titles[one.area]}' for one in those[:3])} have the same tag {tag}, so they keep the same things, and one can overwrite the other"))
    kinds = [part for part in ownparts.parts_of(module.files).values() if readyparts.identity(part)[0]]
    mark = lambda one: frozenset((s.name, s.value) for those in readyparts.identity(one.part) for s in those)
    have = [(frozenset(one.part.events.values()), mark(one)) for one in there]
    for one in there:
        which = mark(one)
        others = {other.name for mine in kinds if mine.events == one.part.events for other in readyparts.partners(mine, {part.file: part for part in kinds})} if which else ()  # the sign of a home and that of a shop may run the same script
        if others and not any(its == which and events != frozenset(one.part.events.values()) for events, its in have):
            out.append((MUST, one.area, f"{one.named} stands alone: no {' or '.join(sorted(others))} has the same number ({', '.join(f'{name} {value}' for name, value in sorted(which))}), so nobody can rent it"))
    usual = partsetup.usual(module)
    for area in sorted(module.titles):
        if f"{area}.are" in module.files and (lacks := {event: script for event, script in usual.items() if not str(module.root(f"{area}.are").get(event) or "")}):
            out.append((ASKS, area, f"{module.titles[area]} doesn't run {' and '.join(f'{script} at {event}' for event, script in lacks.items())}, as the other areas do. use_ready_part(\"make the area {module.titles[area]} ready\") puts that right"))
    for kit in readyparts.kits_for(module.files):
        out += kit.checks(module, there) if kit.checks else []
    return sorted(set(out), key=lambda one: (-one[0], one[1], one[2]))


class Files:
    """What questing.Module needs, for whoever only looks at files"""
    def __init__(self, files):
        self.drv = SimpleNamespace(check=Kept(files))


def of_files(files, haks=()):
    """A questing.Module of files alone"""
    return partsetup.opened(questing.Module(Files(files), haks))
