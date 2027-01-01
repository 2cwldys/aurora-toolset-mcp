"""What make_door does with its sentences: the door that is meant, its new look in the hak, as large as its doorway, and in the module its lock, its key, its trap and what it says"""
import functools
import re
from typing import NamedTuple

import colortext
import doorbox
import doorways
import doorwords
import footprint
import glb
import hakbox
import leaves
import modelbox
import moves
import naming
import paintbox
import walk
import worlds
from jobs import full_names
from module_check import load_gff, packed
from nwn import gff
from shelf import bench

MOST = 12  # doors in one call that get a look of their own
KIND = {"planks": "door", "panels": "door", "bars": "barred door", "portcullis": "portcullis", "iron": "door", "slab": "door", "round": "round door", "rolling": "rolling stone", "curtain": "curtain", "roots": "roots", "veil": "barrier",
        "web": "web", "hidden": ""}
OPENS = {"turn": "swings open to both sides", "aside": "slides aside", "down": "sinks into the ground", "up": "rises", "falls": "falls open like a drawbridge", "roll": "rolls aside", "part": "is drawn aside", "fade": "fades away"}
SECRET = re.compile(r"\b(?:secret|hidden|concealed)\s+(?:[\w-]+\s+){0,2}?(?:doors?|slab|curtain|passages?|entrances?|ways?|panels?)\b", re.I)


class Made(NamedTuple):
    """A door of one size. row: in genericdoors.2da"""
    code: str
    title: str
    sentence: str
    plan: leaves.Plan
    row: int
    size: doorbox.Fit
    parts: list
    bones: list
    shown: dict
    fresh: bool
    fades: list = []  # [doorbox.Wing] that are gone when it is open


# ---- its look --------------------------------------------------------------------------------------------------------------------------
def titled(plan):
    """What a door is called if nobody gave it a name"""
    kind = leaves.KINDS[plan.kind]
    main = plan.main or kind.main
    if plan.kind == "hidden":  # its name must not tell what it is
        return plan.thing.capitalize()
    if plan.kind in ("web", "roots"):
        return {"web": "Spider Web", "roots": "Thicket"}[plan.kind]
    bare = re.sub(r"\b(?:glowing|light|cloth)\b", " ", main) if plan.kind in ("veil", "curtain") else main
    bare = re.sub(r"\s+wood$", "", bare) if paintbox.only_color(bare.split()[0] if bare.split() else "") else "" if plan.kind == "rolling" and bare == "stone" else bare  # "green wood" is a green door
    return " ".join(word.capitalize() for word in (f"round {bare} door" if plan.kind == "round" else f"{bare} {KIND[plan.kind]}").split())


BESIDE = re.compile(r"^game:|#[0-9a-f]{6}")  # a wall that nobody named in words, see doorways.wall_beside


def in_words(plan):
    """The same for the answer: "of green oak with brass, round" """
    kind = leaves.KINDS[plan.kind]
    main, trim = plan.main or kind.main or "wood", plan.trim or kind.trim
    leaf = {"planks": "a door of planks", "panels": "a door with panels", "bars": "a door of bars", "iron": "a door of plates with rivets", "slab": "a slab", "round": "a round door in a wall", "rolling": "a round stone in a wall",
            "curtain": "a curtain", "roots": "a thicket", "veil": "a veil of light", "web": "a spider web", "portcullis": "a portcullis", "hidden": f"a {plan.thing} with a passage behind it"}[plan.kind]
    leaf += ("" if not leaf.endswith("in a wall") else " like the one beside it" if BESIDE.search(plan.wall) else f" of {plan.wall}" if plan.wall else "") + (f" in a frame of {plan.around}" if plan.around else "")
    more = [one for one in (*(p for p in plan.patterns if p not in ("bands", "planks", "panels")), *plan.more) if one != "studs" or plan.kind != "iron"]
    return (f"{leaf}{f', {main}' if plan.kind not in ('web', 'hidden', 'veil') or plan.main else ''}{f' and {trim}' if trim and trim not in main.split() and plan.kind not in ('hidden', 'veil', 'web') else ''}{f', with {', '.join(dict.fromkeys(more))}' if more else ''}"
            f"{f', with a sign: {plan.says!r}' if plan.says else ''}{', two leaves' if plan.leaves == 2 else ''}{', arched' if plan.arch else ''}. It {OPENS[plan.way]}")


def those_in(hak, own):
    """{code: (title, the sentence it was made from, its size in the comment)} of the doors whose shape is in this hak"""
    out, shapes = {}, hakbox.all_names(hak)
    for file, data in {**hakbox.all_files(hak, like=r".*\.utd$"), **{file: own[file] for file in own if file.endswith(".utd") and f"{file[:-4]}.mdl" in shapes}}.items():
        fields = load_gff(data)[0]
        out[file[:-4]] = colortext.title(fields.get("LocName")), footprint.wish_in(fields.get("Comment", ""))
    return out


def bare(plan):
    """Whether a part of the doorway is left free, and nobody said what fills it: then the wall beside it goes on there"""
    return not plan.wall and (plan.kind in leaves.WALLED or plan.arch and not plan.around)


def built(plan, size, wall, title, sentence, hak, haks, tables, there, names, own):
    """wall: what is beside the doorway, see doorways.wall_beside -> ({file: bytes}, Made)"""
    kind, plan = leaves.KINDS[plan.kind], plan._replace(wall=wall) if wall else plan
    if not plan.leaves:
        plan = plan._replace(leaves=2 if size.wide > 2.6 and not kind.whole else 1)
    if not (plan.main or plan.trim or plan.light) and (world := worlds.now()):  # nobody said what it is of
        main, trim = world.made_of(*(paintbox.stuff(one).kind if one else "" for one in (kind.main, kind.trim)))
        plan = plan._replace(main=main or "", trim=trim or "") if plan.kind not in ("veil", "web", "hidden") else plan
    wish = f"{sentence} [{size.wide:g} x {size.high:g}{f' x {size.side:g}' if size.side < size.high else ''}{f' at {size.x:g}, {size.y:g}' if size.x or size.y else ''}{f', {wall}' if wall else ''}]"  # the same words for another doorway are another model
    called, suffix = title or titled(plan), wish[len(sentence):]
    if title and (same := next((code for code, (old, before) in there.items() if re.fullmatch(rf"{re.escape(title)}(?: \d+)?", old, re.I) and before.endswith(suffix)), None)):  # the same name again changes that door
        code, shown = same, there[same][0]
    else:
        code, shown = naming.named(called, wish, False, there, names)
    parts, wings = leaves.built(plan, size, code, sum(map(ord, sentence)) % 97)
    before = modelbox.made_before(hak, code, own, "utd") if code in there else None
    sound = kind.aside if plan.way == "aside" and kind.aside else kind.sound
    values = {"HP": gff.Short(kind.strong[0]), "CurrentHP": gff.Short(kind.strong[0]), "Hardness": gff.Byte(kind.strong[1]), "OpenLockDC": gff.Byte(kind.strong[2]), "CloseLockDC": gff.Byte(kind.strong[2])}
    files, row, parts, bones, shown_ = doorbox.built(code, shown, parts, wings, size, kind.clear, sound, haks, tables("genericdoors"), tables("placeableobjsnds"), "", wish, before, values)
    fresh = code not in there
    there[code] = shown, wish
    return files, Made(code, called, sentence, plan, row, size, parts, bones, shown_, fresh, [wing for wing in wings if not wing.seen])


# ---- all of it ---------------------------------------------------------------------------------------------------------------------------
class Order(NamedTuple):
    title: str
    sentence: str
    wish: doorwords.Wish
    spots: list      # [doorways.Spot]
    fits: list       # of each spot (doorbox.Fit, the wall beside it if that has to go on around the door)
    made: dict       # {one of fits: Made}


def planned(what, area, hak):
    """-> ([Order], the area, {file: bytes} for the hak, [what to say]). Nothing is written yet"""
    rows = [(title, part) for title, sentence in naming.lines_of(what) for part in ([sentence] if title else doorwords.apart(sentence))]
    if not rows:
        raise ValueError('what: say how the door shall be, such as "a heavy oak door with iron bands, locked". Nothing was changed.')
    work = bench.jobs() if area else None
    code, out, files, said = work.area(area) if area else "", [], {}, []
    own, haks = bench.own_files(), tuple(bench.module_haks())
    there, names, tables = those_in(hak, own), modelbox.taken(hak, haks), functools.cache(functools.partial(bench.table_for, hak))
    for title, sentence in rows:
        wish = doorwords.read(sentence)
        if not code and wish.plan is None:
            raise ValueError(f"In which area? {sentence!r} is about a door that hangs somewhere: say it in area. Nothing was changed.")
        spots, more = doorways.which(work, code, wish) if code else ([], [])
        said += more
        spots = doorways.from_before(work, code, spots) if code and wish.plan and SECRET.search(sentence) and any(how == "to" for how, _ in wish.which) else spots
        fits = [(size := doorbox.fits(one.kind, haks), doorways.wall_beside(work, code, one, size.wide, haks) if wish.plan and bare(wish.plan) else "") for one in spots] or [(doorbox.Fit(), "")]
        made = dict.fromkeys(fits)
        if wish.plan:
            if len(made) > MOST:
                raise ValueError(f"These doorways have {len(made)} sizes or walls, and {MOST} in one call are the most: name fewer of them. Nothing was changed.")
            for size, wall in made:
                new, made[size, wall] = built(wish.plan, size, wall, title, sentence, hak, haks, tables, there, names, own)
                files |= new
        out.append(Order(title, sentence, wish, spots, fits, made if wish.plan else {}))
        if wish.unused:
            said.append(f"Not used: {wish.unused}.")
    return out, code, files, said


def hung(plan, area, orders, haks):
    """Changes the doors of an area in a plan -> [what is told of each]"""
    out, kept = [], plan.drv.check.kept
    for order in orders:
        wish, key, lines = order.wish, None, []
        if wish.lock.key:
            first = order.spots[0]
            if wish.lock.key == "key" and first.door and str(first.door.get("KeyName") or ""):  # its own one
                key = str(first.door["KeyName"]), next((file[:-4] for file, data in kept.items() if file.endswith(".uti") and str(load_gff(data)[0].get("Tag", "")).lower() == str(first.door["KeyName"]).lower()), ""), "its key", None
            else:
                place = plan.shown(first.leads) if first.leads else next(iter(words for how, words in wish.which if how in ("to", "of", "for", "into")), "")
                key = doorways.key_of(kept, wish.lock.key, re.sub(r"^the ", "", place, flags=re.I))
            if key[3] is not None:
                kept[f"{key[1]}.uti"] = packed(key[3], b"UTI ")
        for one, fit in zip(order.spots, order.fits):
            made = order.made.get(fit)
            if not one.door:
                fields = load_gff(kept[f"{made.code}.utd"])[0]
                plan.add(area, "door", fields, (one.x, one.y, one.z), one.facing)
            root, form = load_gff(kept[f"{area}.git"])
            door = doorways.at_spot(root, one)
            kind, barred = leaves.KINDS[made.plan.kind] if made else None, "AU_BARRED" in doorways.variables_of(door)
            if made:
                was = kept.get(f"{str(door['TemplateResRef']).lower()}.utd")
                doorways.looked(door, made.row, made.code, kind, made.title, doorways.names_of(load_gff(was)[0]) if was else ())
            told = [f"{in_words(made.plan)}, {made.size.wide:g} x {made.size.high:g} m" if made else "", doorways.locked(door, wish.lock, key and key[0], kind.strong[2] if kind else 20), doorways.armed(door, wish.trap, wish.disarmed, haks), doorways.spoken(door, wish.text)]
            if wish.text and str(door.get("OnFailToOpen") or "").lower() == "au_barred":
                kept |= doorways.scripts()
            if wish.firm:
                door["Plot"] = gff.Byte(1)
                told.append("Nobody can break it")
            if wish.hits:
                door["HP"] = door["CurrentHP"] = gff.Short(min(wish.hits, 32767))
                told.append(f"{min(wish.hits, 32767)} hit points")
            if wish.open:
                door["AnimationState"] = gff.Byte(1)
                told.append("It stands open")
            plan.kept(f"{area}.git", root, form)
            if not one.leads and (wish.behind or wish.open or barred and "AU_BARRED" not in doorways.variables_of(door)):  # somebody can go through it from now on
                spot = f"{plan.shown(area)} > {door['Tag']} at {one.x:g}, {one.y:g}"
                told.append(f"It leads nowhere yet: new_area(name=\"{titled_place(wish.behind)}\", inside_of=\"{spot}\"{f', rooms=\"{wish.behind}\"' if wish.behind else ''}) builds what is behind it")
            lines.append((doorways.told(plan, one._replace(door=door)), tuple(filter(None, told))))
        out += told_of(lines)
        if key:
            who = doorways.handed(plan, [area, *(other for other in plan.drv.areas() if other != area)], wish.lock.who, key[1]) if wish.lock.who and key[1] else ""
            out.append(f"{key[2]} (item {key[1] or key[0]}) opens {'them' if len(order.spots) > 1 else 'it'}" + (f", and {who}." if who else f". NOBODY HAS IT: {wish.lock.who!r} is not there. set_properties(\"AREA > NAME\", {{\"Add Items\": \"{key[1] or key[0]}\"}}) gives it to somebody."
                       if wish.lock.who else f". Nobody has it yet: say who, such as \"the innkeeper has the key\", or set_properties(\"AREA > NAME\", {{\"Add Items\": \"{key[1] or key[0]}\"}})."))
    return out


def titled_place(words):
    """What an area behind a door is called: "a wine cellar with barrels" -> "Wine Cellar" """
    return " ".join(word.capitalize() for word in re.sub(r"^(?:an?|another|the|two|three|several)\s+", "", re.split(r"[,;:]|\b(?:with|where|full|that|which|in|of)\b", words, maxsplit=1)[0].strip(), flags=re.I).split()) or "..."


def told_of(lines):
    """[(which door, what is told of it)]: what counts for several is said once"""
    alike = {}
    for head, told in lines:
        alike.setdefault(told, []).append(head)
    return [f"{'; '.join(heads[:8])}{f' and {len(heads) - 8} more' if len(heads) > 8 else ''}{', each of them' if len(heads) > 1 and told else ''}{': ' if told else ' stays as it is'}{'. '.join(told)}." for told, heads in alike.items()]


def given(what, area="", hak="my_things"):
    """The tool -> [the answer, a picture of what is new]"""
    orders, code, files, said = planned(what, area, hak)
    prints = {file: files.pop(file) for file in [*files] if file.endswith(".utd")}
    every = [made for order in orders for made in order.made.values()]
    text = []
    if not code:
        text += [f"{'Made' if made.fresh else 'Changed'} {made.title!r}, blueprint {made.code}: {in_words(made.plan)}, {made.size.wide:g} x {made.size.high:g} m." for made in every]
        text.append(bench.brought_in(hak, files, prints))
        text.append("It hangs nowhere yet: the same call with area, and with the door that is meant, such as \"for the front door\", hangs it, as large as that doorway.")
        lost = [name for order in orders for name, value in (("lock", order.wish.lock.locked), ("trap", order.wish.trap), ("what it says", order.wish.text)) if value]
        if lost:
            text.append(f"Not set yet, for that belongs to a door that hangs: {', '.join(dict.fromkeys(lost))}.")
    else:
        if files:
            text.append(bench.brought_in(hak, files, prints))
        work = bench.jobs()
        plan = work.plan()
        plan.drv.check.kept |= prints
        told = hung(plan, code, orders, tuple(plan.haks()))
        said += work.brought(plan, code)
        text = told + text
    return ["\n".join(filter(None, [*text, *said])), *([bench.picture(film(every))] if every and bench.trying() is None else [])]


def claims(name, sentence, own):
    """shelf.Maker.claims: "an oak door with iron bands", but no cabinet with a red door"""
    return bool(re.search(r"\b(?:trap ?)?(?:doors?|portcullis(?:es)?)$", re.split(r"[,;:.]|\b(?:with|that|which|of|made|for|to|in|at)\b", sentence.strip(), maxsplit=1)[0].strip(), re.I))


def elsewhere(rows, tools):
    """shelf.Maker.made: make_thing makes what stands somewhere, and a door hangs in a doorway"""
    raise ValueError(f"A door isn't placed like a thing, it hangs in a doorway: make_door(what=\"{rows[0][1]}\", area=\"AREA\") makes it as large as that and hangs it there. In what say which one is meant, such as \"for the front door\". Nothing was changed.")


def seen(what, area="", hak="my_things"):
    """shelf.Tool.sees: a new door beside somebody, and one that hangs as they see it who stand before it"""
    orders, code, files, said = planned(what, area, hak)
    every, own = [made for order in orders for made in order.made.values()], bench.own_files()
    if not code:
        on = bench.stage_for(files, own, hak)
        pieces = [on.door(load_gff(files[f"{made.code}.utd"])[0], made.title) for made in every]
        title = ", ".join(made.title for made in every)
        return on.together("make_door", title, pieces, said="How it opens", state="preview", number=bench.next_preview(), person=on.person()), title, [f"{made.title}: {in_words(made.plan)}." for made in every] + said
    plan = bench.jobs().plan()
    plan.drv.check.kept |= {file: data for file, data in files.items() if file.endswith(".utd")}
    told = hung(plan, code, orders, tuple(plan.haks()))
    kept, one = plan.drv.check.kept, orders[0].spots[0]
    on, ground = bench.stage_for(files, own | kept, hak), walk.Walk(kept[f"{code}.are"], plan.tileset(code), plan.haks())
    are, git = (load_gff(kept[f"{code}.{kind}"])[0] for kind in ("are", "git"))
    title = f"{next(iter(full_names(doorways.at_spot(git, one))), '') or 'A door'} in {plan.shown(code)}"
    more = {"facts": [["How it opens", "", "", on.flat(film(every)), "wide"]]} if every else {}
    return on.area(code, title, are, git, plan.tileset(code), doorways.before(ground, one), 14, behind=3.5, state="preview", number=bench.next_preview(), **more), title, told + said


def film(every, side=230):
    """A row of pictures for each new door: closed, half open, open, and open to the other side if it swings"""
    from PIL import Image, ImageDraw
    rows = []
    for made in every[:4]:
        view, swings = glb.angle(35, 10), made.plan.way == "turn"
        half = [part for part in made.parts if not doorbox.wing_of(part.name, made.fades)]
        frames = [("closed", made.parts, "closed", 0.0), ("" if made.fades else "half open", half if made.fades else made.parts, "opening1", 0.55), ("open", half if made.fades else made.parts, "opened1", 0.0), *([("from the other side", made.parts, "opened2", 0.0)] if swings else [])]
        frames = [frame for frame in frames if frame[0]]
        posed = [(name, moves.posed(parts, made.bones, made.shown[move], when * made.shown[move].long)) for name, parts, move, when in frames]
        spots = [view(p) for _, now in posed for part in now for p in part.spots[::3]]
        frame = min(p[0] for p in spots), max(p[0] for p in spots), min(p[1] for p in spots), max(p[1] for p in spots)
        rows.append([(name if n else f"{made.title}: {name}", glb.draw(now, (side - 6, side - 6), view, back="#343a48", frame=frame) if now else Image.new("RGB", (side - 6, side - 6), "#343a48")) for n, (name, now) in enumerate(posed)])
    out = Image.new("RGB", (side * max(map(len, rows)), (side + 14) * len(rows)), "#20242e")
    pen = ImageDraw.Draw(out)
    for y, row in enumerate(rows):
        for x, (name, picture) in enumerate(row):
            out.paste(picture, (x * side + 3, y * (side + 14) + 16))
            pen.text((x * side + 6, y * (side + 14) + 3), name, fill="#ffffff")
    return out
