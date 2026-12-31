"""What somebody does all day, chosen from a list by whoever has our own toolset before them: by day and at night, and where. What comes of it is the sentence that an agent would say to make_person, too, so
living.py does the rest. See shelf.Button. Another library can add deeds to the list, see MORE"""
import math
import re

import company
import doing
import furniture
import living
import palette
import shelf
from module_check import load_gff, variables_of
from shelf import Box, Button, Hook

MORE = Hook("chores.MORE", tools=False)  # (rows, base, calls) of a library that knows more deeds. rows(fields, haks) -> [(answer, title, heading)] for this one. base(answer) -> the word of doing.py by
# which they get their place, or None if the answer isn't its own. calls(answer, who, Chosen, ticked) -> the calls that come after that. An answer begins with a word of its own and a ":"
DEEDS = {"stand": ("Stand", "stands"), "sit": ("Sit", "sits"), "guard": ("Stand guard", "stands guard"), "patrol": ("Walk a round", "patrols"), "work": ("Work at something", "works"), "sweep": ("Sweep", "sweeps"),
         "talk": ("Talk", "talks"), "drink": ("Drink", "drinks"), "read": ("Read", "reads"), "play": ("Make music", "makes music"), "dance": ("Dance", "dances"), "spar": ("Fight for practice", "spars"), "cheer": ("Cheer", "cheers"),
         "laugh": ("Laugh", "laughs"), "beg": ("Beg", "begs"), "pray": ("Pray", "prays"), "worship": ("Worship", "worships"), "sway": ("Sway like a drunk", "sways"), "rest": ("Sit on the floor", "sits on the floor"), "sleep": ("Sleep", "sleeps"), "dead": ("Lie dead", "lies dead")}
GAME, HERE, REST, AWAY = "What the game can show", "At something here", "At something small, or at a wall", "In another area"
LITTLE = {"shield", "trophy", "painting", "banner", "great banner", "torch", "candle", "plate", "cup", "bottle", "food", "roast", "books", "open book", "maps", "meat", "rug", "round rug", "runner", "flowers", "plant", "glass", "cloth", "pots",
          "scroll", "urn", "orb", "globe", "wall map", "mirror", "skull pole", "wagon wheel", "log", "rock", "mushrooms", "birdcage", "scales"}  # roles of furniture.py that nobody names first
NEAR = 1.6  # m from a spot to the thing that it belongs to
MOST = 150  # things in the list


def name_of(entry):
    """What a thing is called in a sentence: "The Old Well" is "the old well" there"""
    return re.sub(r"^(?:the|an?)\s+(?=\w)", "", palette.spoken(entry.get("LocName") or entry.get("LocalizedName")).strip(), flags=re.I) or str(entry.get("Tag", ""))


def things_in(root):
    """[(what a sentence calls it, what one reads, its heading)] of what somebody could go to, one for all that have the same name"""
    out, little = {}, set()
    for rows in ("Placeable List", "Door List", "WaypointList"):
        for entry in root.get(rows, ()):
            name = name_of(entry).strip()
            if re.search(r"\w", name) and str(entry.get("TemplateResRef", "")).lower() != "plc_invisobj" and not re.match(r"(?:au_|(?:WP|WN)_\w+_\d\d$|(?:POST|NIGHT)_)", str(entry.get("Tag", ""))):
                out.setdefault(name.lower(), []).append(name)
                roles = furniture.ROLES_OF.get(str(entry.get("TemplateResRef", "")).lower(), ())
                little |= {name.lower()} if roles and set(roles) <= LITTLE else set()
    rows = [(name, those[0] + (f" ({len(those)} of them)" if len(those) > 1 else ""), REST if name in little else HERE) for name, those in sorted(out.items())]
    return sorted(rows, key=lambda row: row[2] == REST)


def at_now(tag, one, files):
    """Which row of the list is meant by the tag of a seat, a bed or a spot that they have: "" for none, and the tag itself for a seat, for there may be ten chairs"""
    if not tag:
        return ""
    for area in dict.fromkeys([one.area, *living.titles(files)]):
        root = load_gff(files[f"{area}.git"])[0]
        for entry in (*root.get("Placeable List", ()), *root.get("WaypointList", ())):
            if str(entry.get("Tag", "")) == tag:
                if area != one.area:
                    return f"in {area}"
                if tag.startswith(living.SEAT) and str(entry.get("TemplateResRef", "")).lower() != "plc_invisobj":
                    return tag
                far, name = min(((math.dist(living.spot_of(entry), (x, y)), name) for name, _, x, y in every_thing(root)), default=(NEAR, ""))
                return name if far < NEAR else ""
    return ""


def every_thing(root):
    return [(name_of(entry).lower(), "", *living.spot_of(entry)) for entry in root.get("Placeable List", ()) if str(entry.get("TemplateResRef", "")).lower() != "plc_invisobj"]


def now(one, files, haks):
    """{name of a box: what they do now}"""
    has, tag = {name: str(value) for name, value in variables_of(one.fields).items()}, str(one.fields.get("Tag", ""))
    tags = {str(entry.get("Tag", "")) for entry in load_gff(files[f"{one.area}.git"])[0].get("WaypointList", ())}
    walks = {part: "patrol" if f"{way}_{tag}_01" in tags else "guard" if f"{post}_{tag}" in tags else "" for part, way, post in (("day", "WP", "POST"), ("night", "WN", "NIGHT"))}
    own = doing.own_movement(has.get("AU_DO"))
    day = next((answer for rows, _, _ in MORE for answer, *_ in rows(one.fields, haks) if own and answer.partition(":")[2] == own[1].partition(" ")[0]), "") or has.get("AU_DO") or walks["day"]
    return {"day": day if day in DEEDS or ":" in day else "", "seat": at_now(has.get("AU_AT"), one, files) if day == "sit" else "", "night": night if (night := has.get("AU_DO_N") or walks["night"]) in DEEDS else "", "bed": at_now(has.get("AU_AT_N"), one, files)}


def asks(one, files, haks):
    """The boxes of the window, see shelf.Button"""
    has, names = now(one, files, haks), living.titles(files)
    things = things_in(load_gff(files[f"{one.area}.git"])[0])[:MOST]
    deeds = [(word, title, GAME) for word, (title, _) in DEEDS.items()]
    more = [row for rows, _, _ in MORE for row in rows(one.fields, haks)]
    here = [("", "Where they are now", ""), *things]
    away = [("", "Where there is room", ""), *things, *((f"in {area}", title, AWAY) for area, title in names.items() if area != one.area)][:2 * MOST]
    still = tuple(word for word in DEEDS if word != "patrol") + tuple(answer for answer, *_ in more)
    sits = [("", "On a seat that is free", ""), *([(has["seat"], "On the seat they have now", "")] if has["seat"].startswith(living.SEAT) else []), *things]
    out = [Box("day", "By day they", has["day"], tuple([*([] if has["day"] else [("", "do nothing yet", "")]), *deeds, *more])),
           Box("place", "Where", "", tuple(here), only=("day", tuple(word for word in still if word != "sit"))),
           Box("seat", "Where", has["seat"], tuple(sits), only=("day", ("sit",))),
           Box("from", "From", "", (("", "All around here", ""), *things), only=("day", ("patrol",))),
           Box("to", "To", "", (("", "And back again", ""), *things), only=("day", ("patrol",))),
           Box("night", "At night they", has["night"], (("", "do the same", ""), *(row for row in deeds if row[0] != "dead"))),
           Box("bed", "Where", has["bed"], tuple(away), only=("night", tuple(word for word in DEEDS if word not in ("patrol", "dead"))))]
    return out + ([Box("gives", "Put into their hand what belongs there, if it is empty", "yes", tick=True, only=("day", tuple(answer for answer, *_ in more)))] if more else [])


def at(do, thing, root):
    """" on the chair", " at the anvil": how a sentence says it"""
    if not thing:
        return ""
    those = [entry for entry in root.get("Placeable List", ()) if name_of(entry).lower() == thing]
    roles = {role for entry in those for role in furniture.ROLES_OF.get(str(entry.get("TemplateResRef", "")).lower(), ())} | {role for role, called in furniture.CALLED.items() if re.fullmatch(called, thing)}
    how = "on" if do == "sit" and (roles & set(company.SOFT) or thing.startswith(living.SEAT)) else "in" if do in ("sleep", "dead") and roles & set(company.SAME["bed"]) else "at"
    return f" {how} the {thing}"


def alone(one, files):
    """Their name, or a tag, by which nobody else in the module is meant -> (that, whether it is a new tag)"""
    tag, roots = str(one.fields.get("Tag", "")), {area: load_gff(files[f"{area}.git"])[0] for area in living.titles(files)}
    meant = lambda said: [(area, n) for area, root in roots.items() for n in living.those_called(root, said)]
    name = palette.spoken(one.fields.get("FirstName")).strip()
    for said, fits in ((name, r"[A-Z][a-z]+(?: [A-Z][a-z]+)?"), (tag, r"[A-Za-z]\w*")):
        if re.fullmatch(fits, said) and doing.understood(said)[0] == said and meant(said) == [(one.area, one.number)]:
            return said, False
    base = re.sub(r"\W", "_", tag or name).strip("_")[:24] or "SOMEBODY"
    base = base if base[0].isalpha() else f"WHO_{base}"
    return next(new for n in range(1, 10 ** 6) if not meant(new := f"{base}_{n}")), True


def calls(one, files, haks, answers):
    """shelf.Button.calls"""
    day, night, root = answers.get("day", ""), "" if answers.get("day") == "dead" else answers.get("night", ""), load_gff(files[f"{one.area}.git"])[0]
    if not day and not night:
        raise ValueError("Choose what they do by day or at night. Nothing was changed.")
    own = next(((base, more) for _, base, more in MORE if base(day)), None)
    does = own[0](day) if own else day or "stand"
    if does not in DEEDS or night and night not in DEEDS:
        raise ValueError(f"Nobody here can do {day if does not in DEEDS else night!r}. Nothing was changed.")
    ways = [answers.get(name, "") for name in ("from", "to")]
    if does == "patrol" and any(ways) and (not all(ways) or ways[0] == ways[1]):
        raise ValueError("A round needs two places, from one to another. Or leave both empty, and it goes all around. Nothing was changed.")
    where = answers.get("seat" if day == "sit" else "place", "")
    said = f"walks from the {ways[0]} to the {ways[1]}" if does == "patrol" and any(ways) else DEEDS[does][1] + ("" if does == "patrol" else at(does, where, root) or ("" if does == "sit" else " where they are"))
    if night:
        bed = answers.get("bed", "")
        name = living.titles(files).get(bed[3:], "") if bed.startswith("in ") else ""
        said += f", at night {DEEDS[night][1]}" + ("" if night == "patrol" else f" in {name}" if name else at(night, bed, root))
    tag, new = alone(one, files)
    steps = [{"tool": "set_properties", "what": f"{one.area} > {one.kind}/{one.number}", "values": {"Tag": tag}}] if new else []
    steps.append({"tool": "make_person", "name": tag, "who": said, "area": one.area})
    title = lambda answer: DEEDS[answer][0].lower() if answer in DEEDS else next((title.partition(" (")[0].lower() for rows, _, _ in MORE for its, title, _ in rows(one.fields, haks) if its == answer), answer)
    return steps + (own[1](day, tag, one, answers.get("gives")) if own else []), f"{title(day or 'stand')} by day" + (f", {title(night)} at night" if night else "")


BUTTON = Button("doing", "creature", "What they do", "Sit, sweep, stand guard, sleep: what they do by day and at night, and where", lambda fields, haks: True, asks, calls)
