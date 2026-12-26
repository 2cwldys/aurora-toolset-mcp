"""Checks what makes areas playable: transitions, loot, creature levels and gear. Reads the SAVED module only."""
import palette
import ratings
import whereto
from module_check import load_gff

SLOTS = {1: "head", 2: "chest", 4: "boots", 8: "arms", 16: "right hand", 32: "left hand", 64: "cloak",
         128: "left ring", 256: "right ring", 512: "neck", 1024: "belt", 2048: "arrows", 4096: "bullets", 8192: "bolts",
         16384: "creature weapon left", 32768: "creature weapon right", 65536: "creature bite", 131072: "creature hide"}
DIFFICULTY = ("very easy", "easy", "normal", "hard", "impossible")
TREASURE = ("nw_o2_", "x0_o2_")


def areas(files):
    return {n[:-4]: load_gff(d)[0] for n, d in files.items() if n.endswith(".git")}


def inside(x, y, trigger):
    """Is this spot within the trigger's outline?"""
    left, low = float(trigger.get("XPosition", 0)), float(trigger.get("YPosition", 0))
    points = [(left + float(p["PointX"]), low + float(p["PointY"])) for p in trigger.get("Geometry", [])]
    within = False
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            within = not within
    return within


def transitions(files):
    """-> (every door and trigger link, what is wrong with them)"""
    gits, targets, links, problems = areas(files), {}, [], []
    for area, git in gits.items():
        for kind, name in ((1, "Door List"), (2, "WaypointList")):
            for obj in git.get(name, []):
                targets.setdefault((kind, str(obj.get("Tag", "")).lower()), []).append((area, obj))
    for area, git in gits.items():
        for kind, name in (("door", "Door List"), ("trigger", "TriggerList")):
            for obj in git.get(name, []):
                goal, flag = str(obj.get("LinkedTo", "")), int(obj.get("LinkedToFlags", 0))
                is_link = bool(goal or flag) or kind == "trigger" and int(obj.get("Type", 0)) == 1
                if not is_link:
                    continue
                tag = str(obj.get("Tag", ""))
                here = f"{kind} {tag!r} in {area}"
                found = targets.get((flag, goal.lower()), []) if goal else []
                links.append({"from_area": area, "kind": kind, "tag": tag, "to_tag": goal,
                              "to_kind": {1: "door", 2: "waypoint"}.get(flag, "nothing"),
                              "to_area": found[0][0] if len(found) == 1 else None})
                if not goal or flag not in (1, 2):
                    problems.append(f"{here} has no complete destination")
                elif not found:
                    problems.append(f"{here} leads to {links[-1]['to_kind']} {goal!r}, which isn't in any saved area")
                elif len(found) > 1:
                    problems.append(f"{here} leads to {goal!r}, but {len(found)} objects have that tag")
                elif flag == 2:
                    there, spot = found[0]
                    x, y = float(spot.get("XPosition", 0)), float(spot.get("YPosition", 0))
                    for other in gits[there].get("TriggerList", []):
                        if (other.get("LinkedTo") or int(other.get("Type", 0)) == 1) and inside(x, y, other):
                            problems.append(f"waypoint {goal!r} in {there} stands inside the transition trigger "
                                            f"{str(other.get('Tag', ''))!r}, so players may be sent on at once: move it outside")
                elif flag == 1:
                    back = found[0][1]
                    if str(back.get("LinkedTo", "")).lower() != tag.lower() or int(back.get("LinkedToFlags", 0)) != 1:
                        problems.append(f"one way: {here} leads to door {goal!r}, which doesn't lead back to it")
    return links, problems


def containers(files, area):
    """Loot containers in one area, and why any of them wouldn't work."""
    out, problems = [], []
    for obj in git_of(files, area).get("Placeable List", []):
        if not int(obj.get("HasInventory", 0)):
            continue
        tag = str(obj.get("Tag", ""))
        items = [str(i.get("TemplateResRef") or i.get("InventoryRes") or i.get("Tag") or "?")
                 for i in obj.get("ItemList", [])]
        scripts = {e: str(obj.get(e, "")) for e in ("OnOpen", "OnDeath", "OnUsed") if str(obj.get(e, ""))}
        key = str(obj.get("KeyName", ""))
        locked, need_key = bool(obj.get("Locked", 0)), bool(obj.get("KeyRequired", 0))
        out.append({"tag": tag, "x": round(float(obj.get("X", 0)), 2), "y": round(float(obj.get("Y", 0)), 2),
                    "items": items, "scripts": scripts, "locked": locked, "open_lock_dc": int(obj.get("OpenLockDC", 0)),
                    "key_required": need_key, "key_tag": key, "trapped": bool(obj.get("TrapFlag", 0))})
        if int(obj.get("Static", 0)) or not int(obj.get("Useable", 0)):
            problems.append(f"{tag!r} can't be opened: it is static or not usable")
        if locked and need_key and not key:
            problems.append(f"{tag!r} needs a key but names no key tag")
        if not items and not scripts:
            problems.append(f"{tag!r} is empty and has no script that could fill it")
        opening = scripts.get("OnOpen", "").lower()
        if opening.startswith("x0_o2_") and scripts.get("OnDeath", "").lower() != opening:
            problems.append(f"{tag!r} makes treasure when opened but not when bashed open (OnDeath differs)")
    return out, problems


def creature(obj):
    gear = {}
    for item in obj.get("Equip_ItemList", []):
        name = item.get("EquippedRes") or item.get("TemplateResRef") or item.get("Tag") or "?"
        gear[SLOTS.get(item.struct_id, f"slot {item.struct_id}")] = str(name)
    classes = [{"class_id": int(c["Class"]), "level": int(c["ClassLevel"])} for c in obj.get("ClassList", [])]
    return {"tag": str(obj.get("Tag", "")), "resref": str(obj.get("TemplateResRef", "")),
            "level": sum(c["level"] for c in classes), "classes": classes,
            "challenge_rating": round(float(obj.get("ChallengeRating", 0)), 2),
            "max_hp": int(obj.get("MaxHitPoints", 0)), "faction_id": int(obj.get("FactionID", 0)), "equipped": gear,
            "carried": [str(i.get("InventoryRes") or i.get("TemplateResRef") or "?") for i in obj.get("ItemList", [])]}


def git_of(files, area):
    name = area.lower().removesuffix(".git") + ".git"
    if name not in files:
        raise ValueError(whereto.no_area(area, {name[:-4]: str(palette.spoken(load_gff(data)[0].get("Name"))) for name, data in files.items() if name.endswith(".are")}))
    return load_gff(files[name])[0]


def monsters(files, area):
    """Placed creatures and encounters of one area."""
    git = git_of(files, area)
    encounters = []
    for enc in git.get("Encounter List", []):
        index = int(enc.get("DifficultyIndex", 2))
        encounters.append({
            "tag": str(enc.get("Tag", "")), "active": bool(enc.get("Active", 0)),
            "difficulty": DIFFICULTY[index] if 0 <= index < len(DIFFICULTY) else index,
            "min": int(enc.get("RecCreatures", 0)), "max": int(enc.get("MaxCreatures", 0)),
            "creatures": [{"resref": str(c.get("ResRef", "")), "challenge_rating": round(float(c.get("CR", 0)), 2)}
                          for c in enc.get("CreatureList", [])],
            "spawn_points": len(enc.get("SpawnPointList", [])), "corners": len(enc.get("Geometry", []))})
    return {"creatures": [creature(c) for c in git.get("Creature List", [])], "encounters": encounters}


def verify_creature(files, area, match, level=None, low=None, high=None, equipped=None, haks=()):
    hits = [c for c in monsters(files, area)["creatures"] if match.lower() in (c["tag"].lower(), c["resref"].lower())]
    if not hits:
        return False, f"No creature with tag or resref {match!r} in {area}."
    problems, rate = [], ratings.of(haks)
    if level is not None:  # who asks for a level wants what comes with it
        problems += [line for one in git_of(files, area).get("Creature List", []) if match.lower() in (str(one.get("Tag", "")).lower(), str(one.get("TemplateResRef", "")).lower()) and (line := rate.too_few(one))]
    for c in hits:
        if level is not None and c["level"] != level:
            problems.append(f"level is {c['level']}, not {level}")
        if low is not None and c["challenge_rating"] < low or high is not None and c["challenge_rating"] > high:
            problems.append(f"challenge rating is {c['challenge_rating']}")
        for slot, item in (equipped or {}).items():
            if slot.lower() not in SLOTS.values():
                raise ValueError(f"No slot {slot!r}. Slots: {', '.join(SLOTS.values())}")
            got = c["equipped"].get(slot.lower(), "nothing")
            if got.lower() != item.lower():
                problems.append(f"{slot} holds {got}, not {item}")
    return not problems, "; ".join(dict.fromkeys(problems)) or f"{len(hits)} matching: {hits[:5]}"
