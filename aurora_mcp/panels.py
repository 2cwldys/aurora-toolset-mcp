"""What a window shows in which a person works on a module themselves: the modules of the game, all that is in the open one, how a place or a thing looks, and what there is to read. The toolset of our own is
drawn from it (toolset/), and anybody's could be. It is given as MCP resources in JSON, for those cost no tool any room.

    aurora://modules        the modules in the game's folder
    aurora://module         the open one as a tree: areas with all that stands there, blueprints, talks, scripts, quests and factions
    aurora://now            what can be undone in it, and whether another program has written it since
    aurora://look/KEY       how an area or a blueprint looks: a scene, as the preview page draws it, and what of an area has no model
    aurora://heard/KEY      how something sounds, as files that a page plays, see hearing.py
    aurora://page/KEY       a talk, a script, a quest, a shop or an encounter, to be read
    aurora://settings/KEY   all that is set in one of them, by the names that the toolset gives it, and the tool that changes it, see asking.py
    aurora://choices/NAME   a long list for such a setting, or a chart of colors

A KEY says what is meant: "area:harbor", "thing:harbor/placeable/12", which is the number in its list in the file of the area, "blueprint:osric.utc", "talk:osric.dlg", "script:au_gate.nss", "quest:RATS", "faction:1".
Here nothing is ever changed: that is done with the same tools that an agent calls. Engine."""
import functools
import json
import math
from pathlib import Path

import barelooks
import creatures
import following
import ownsets
import palette
import plans
import reading
import scenes
import switcher
import tilebook
import tilesense
import tryout
from module_check import LISTS, load_gff

ROWS = {kind: name for name, kind in LISTS.items()}  # "placeable": "Placeable List"
BLUEPRINTS = {ending: kind for kind, ending in switcher.ENDINGS.items()}  # "utp": "placeable"
UNSEEN = ("waypoint", "sound", "store", "trigger", "encounter", "item")  # what the preview has no model for, and a builder wants to find all the same


def modules(folder):
    """[{name, file, changed, size}] of a folder, the newest first. The copy in which the agent and this window work is no module of its own: "copy" says when it was changed"""
    found = {}
    for file in Path(folder).glob("*.mod"):
        about = file.stat()
        found[file.stem] = {"name": file.stem, "file": str(file), "changed": round(about.st_mtime), "size": about.st_size}
    for name in [name for name in found if name.endswith("_agent") and name.removesuffix("_agent") in found]:
        found[name.removesuffix("_agent")]["copy"] = found.pop(name)["changed"]
    return sorted(found.values(), key=lambda one: -max(one["changed"], one.get("copy", 0)))


# ---- the module as a tree ----------------------------------------------------------------------------------------------------
def spot(entry):
    return [round(float(entry.get(f"{side}Position", entry.get(side, 0)) or 0), 3) for side in "XYZ"]


@functools.lru_cache(maxsize=600)
def standing(git):
    """((kind, number in its list, name, tag, blueprint, x, y), ...) of all that stands in an area. git: the bytes of its file"""
    root = load_gff(git)[0]
    return tuple((kind, n, creatures.called(one) or str(one.get("Tag") or "") or code, str(one.get("Tag") or ""), code, *spot(one)[:2])
                 for name, kind in LISTS.items() for n, one in enumerate(root.get(name, ())) for code in (str(one.get("TemplateResRef") or one.get("ResRef") or "").lower(),))


@functools.lru_cache(maxsize=4000)
def named(data):
    """(name, tag) of a blueprint"""
    fields = load_gff(data)[0]
    return creatures.called(fields), str(fields.get("Tag") or "")


def now(session):
    """The words of the step that undo and redo are about, None if there is none, and whether the file isn't the one any more that was read. Only what works on files alone knows that.
    others: what an agent has done to it meanwhile, which the next call takes in by itself. elsewhere: somebody wrote it of whom nobody knows what they did"""
    can, others = getattr(session, "can", lambda way: None), getattr(session, "others", lambda: [])()
    return {"undo": can("undo"), "redo": can("redo"), "elsewhere": others is None, "others": others or []}


def tree(session, about):
    """All that is in the module that is open. about: a switcher.About, which remembers what it has read"""
    files = session.check.files()
    info = load_gff(files["module.ifo"])[0] if "module.ifo" in files else {}
    ties = reading.Ties(files, about.of)
    rows = {}
    for kind, code, title, said, _ in reading.rows(files, ties, {}):
        if kind in ("talk", "script", "quest"):
            rows.setdefault(kind, []).append([code, title, said])
    blueprints = {}
    for name in sorted(files):
        if kind := BLUEPRINTS.get(name.rpartition(".")[2]):
            title, tag = named(files[name])
            blueprints.setdefault(kind, []).append([name, title or name[:-4], tag])
    areas = []
    for code in sorted(name[:-4] for name in files if name.endswith(".are")):
        said = about.of(f"{code}.are", files[f"{code}.are"])
        areas.append({"code": code, "title": said.get("title") or code, "size": said.get("size", [0, 0]), "things": standing(files[f"{code}.git"]) if f"{code}.git" in files else ()})
    about.path.parent.mkdir(parents=True, exist_ok=True)  # the first time
    about.keep()
    start = [str(info.get("Mod_Entry_Area") or "").lower(), *(round(float(info.get(f"Mod_Entry_{side}", 0) or 0), 2) for side in ("X", "Y", "Z", "Dir_X", "Dir_Y"))]
    return {**now(session), "file": session.module.name, "name": session.module.stem.removesuffix("_agent"), "copy": session.module.stem.endswith("_agent"), "title": palette.spoken(info.get("Mod_Name")),
            "start": start if start[0] else None, "areas": sorted(areas, key=lambda one: palette.in_order(one["title"])), "blueprints": blueprints,
            "talks": rows.get("talk", []), "scripts": rows.get("script", []), "quests": rows.get("quest", []), "factions": creatures.factions(files)}


# ---- how something looks ---------------------------------------------------------------------------------------------------------
def marks(git):
    """What stands in an area and has no model: {kind, n, name, at, turn, round: its corners, spots: where creatures appear}, for whoever draws a sign there"""
    out = []
    for kind in UNSEEN:
        for n, one in enumerate(git.get(ROWS[kind], ())):
            at = spot(one)
            mark = {"kind": kind, "n": n, "name": creatures.called(one) or str(one.get("Tag") or ""), "at": at}
            if "XOrientation" in one:
                mark["turn"] = round(math.degrees(math.atan2(float(one.get("YOrientation", 1)), float(one["XOrientation"]))) - 90, 1)
            if corners := one.get("Geometry"):  # counted from the thing itself
                mark["round"] = [[round(base + float(corner.get(side, corner.get(f"Point{side}", 0)) or 0), 2) for side, base in zip("XYZ", at)] for corner in corners]
            if kind == "encounter":  # and where its creatures appear, counted from the corner of the area
                mark["spots"] = [[round(float(place.get(side, 0)), 2) for side in "XYZ"] for place in one.get("SpawnPointList", ())]
            if kind == "sound" and int(one.get("Positional", 1)):
                mark["far"] = round(float(one.get("MaxDistance", 0)), 1)
            out.append(mark)
    return out


def whose(things, git):
    """[[number among the things of a scene, kind, number in its list]]. A scene leaves out what can't be drawn, and has flames besides"""
    out, at = [], 0
    counted = {}
    for kind, entry in scenes.placed(git):
        n = counted[kind] = counted.get(kind, -1) + 1
        its = [kind, str(entry.get("TemplateResRef") or "").lower(), str(entry.get("Tag") or "")]
        if (hit := next((m for m in range(at, len(things)) if things[m].get("is") == its), None)) is not None:
            out.append([hit, kind, n])
            at = hit + 1
    return out


def scene_in(folder, code):
    return json.loads((folder / "scenes" / f"{code}.json").read_text("utf-8"))


class Looks:
    """Draws for the window, into the same folder as for the preview page, so each model is only converted once. It remembers which scene shows what, for most changes are none to look at"""
    def __init__(self, folder):
        self.folder, self.last = Path(folder), {}  # {key: (what it looks like, the id of its scene)}

    def of(self, key, session, haks):
        """-> {"scene": its id, "folder": where it and its models lie, ...}"""
        kind, _, code = key.partition(":")
        files = session.check.files()
        on = scenes.Stage(self.folder, haks, None, files)
        if kind == "area" and f"{code}.are" in files:
            return self.area(on, code, session.module.name)
        if kind == "ground" and code.count("/") > 1:  # what a palette has for the ground of an area, see asking.ground
            name, do, what = code.split("/", 2)
            its = tilebook.load(name, list(haks))
            return self.kept(key, on, on.lying(what, its, tilesense.sample(its, do, what)))
        if kind == "blueprint" and code[-3:] in switcher.LOOKED_AT and (fields := on.fields(code) or barelooks.fields(code, haks)):
            title = scenes.palette_name(fields)
            return self.kept(key, on, on.together(code[:-4].replace(":", "_"), title, tryout.pieces(on, code[-3:], fields, title, both=True), state="saved"))
        if kind == "file":  # any model or picture that there is, see allfiles.py
            return self.kept(key, on, on.together("one_file", code, [on.any(code[:-4], code) if code.endswith(".mdl") else on.picture(code)], state="saved"))
        if kind == "set":
            its, are, git = ownsets.opened(code)
            on = scenes.Stage(self.folder, haks, None, its)
            plan = plans.Plan(on.own, on.haks)
            return self.kept(key, on, on.area(ownsets.AREA, code, are, git, plan.tileset(ownsets.AREA), state="saved", where=""))
        raise ValueError(f"There is nothing to see of {key}")

    def area(self, on, code, where):
        plan = plans.Plan(on.own, on.haks)
        found, (are, git) = plan.tileset(code), (load_gff(on.own[f"{code}.{ending}"])[0] for ending in ("are", "git"))
        rooms = {"rooms": following.rooms_of(plan, code)} if found.interior else {}
        made = on.area(code, plan.shown(code), are, git, found, state="saved", where=where, **rooms)
        things = scene_in(on.folder, made).get("things", ())
        return {**self.kept(f"area:{code}", on, made), "things": whose(things, git), "marks": marks(git)}

    def kept(self, key, on, made):
        """If it looks as before, the page has nothing to do"""
        file = lambda scene: on.folder / "scenes" / f"{scene}.json"
        look = {name: value for name, value in scene_in(on.folder, made).items() if name != "id"}
        before, had = self.last.get(key, (None, ""))
        same = before == look and file(had).is_file()
        if had:
            file(made if same else had).unlink(missing_ok=True)
        made = had if same else made
        self.last[key] = look, made
        return {"scene": made, "folder": str(on.folder)}


def page(key, session, haks, about, folder):
    """What is read of a talk, a script, a quest, a shop or an encounter -> {title, parts}, for reading.js of the preview page"""
    kind, _, code = key.partition(":")
    files = session.check.files()
    on = scenes.Stage(folder, haks, None, files)
    if kind == "blueprint":
        kind = {"utm": "shop", "ute": "encounter"}.get(code[-3:], kind)
    if kind not in reading.PAGE or kind != "quest" and on.data_of(code) is None:
        raise ValueError(f"There is nothing to read of {key}")
    return {"title": code.rpartition(".")[0] or code, "parts": reading.PAGE[kind](on, code, reading.Ties(files, about.of))}
