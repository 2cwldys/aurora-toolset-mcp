"""Which areas get a loading screen of their own, and how it comes into the module: the picture and a row of loadscreens.2da into the user's hak, its number into the file of the area. The comment of the area
keeps how it was wished and what it showed, so one hears later that the area looks different now"""
import functools
import hashlib
import re

from nwn import gff

import modelbox
import strips
from jobs import carried
from module_check import load_gff
from shelf import bench

MOST = 6  # areas at a time: each takes some seconds to draw, and players load three quarters of a megabyte for it
NOTE = re.compile(r"Loading screen: ([^\r\n]*?)(?: #([0-9a-f]{8}))?[ \t]*(?:\r?\n|\Z)")
EVERYWHERE = re.compile(r"(?:all|every|each)(?: (?:of them|(?:of )?(?:the |my )?(?:areas?|places?|one)))?|every(?:where|thing)|the whole module", re.I)
OWN_PICTURE = "a picture of the user's"
GAMES = "the game's"
LOOKS = ("Appearance", "BodyPart_", "ArmorPart_", "Color_", "Gender", "Phenotype", "Wings", "Tail")
AIR = re.compile(r"(?:Sun|Moon)\w+(?:Color|Amount)|SkyBox|DayNightCycle|IsNight")
KINDS = ("Creature List", "Placeable List", "Door List")
TAKEN = {}  # {what was to be seen: its picture}: what the user has seen is what is made
FEW = 12  # pictures that are kept in mind


def named(words):
    """The areas that are meant by "Castle Hall, the crypt" or "everywhere": [file name]"""
    work = bench.jobs()
    if EVERYWHERE.fullmatch(words.strip(" .!")):
        return [name[:-4] for name in sorted(bench.own_files()) if name.endswith(".are")]
    try:
        return [work.area(words)]
    except ValueError:
        parts = [one for one in re.split(r"\s*[,;\n]\s*(?:and\s+)?|\s+and\s+", words) if one.strip()]
        if len(parts) < 2:
            raise
        return list(dict.fromkeys(work.area(re.sub(r"^the\s+", "", one, flags=re.I)) for one in parts))


def enemies(own):
    """The numbers of the factions that are hostile to players: that of the game, and those of the user's that were made from it"""
    rows = load_gff(own["repute.fac"])[0].get("FactionList", ()) if "repute.fac" in own else ()
    return {1, *(n for n, one in enumerate(rows) if int(one.get("FactionParentID", 0)) == 1)}


def mark(are, git):
    """What of an area can be seen, as a short mark: its ground, its light, and who and what stands where. A 0 counts like a field that isn't there: the toolset adds those when it saves"""
    told = lambda some, of: sorted((key, str(value)) for key, value in some.items() if of(key) and value)
    ground = [tuple(int(tile.get(key, 0)) for key in ("Tile_ID", "Tile_Orientation", "Tile_Height", "Tile_MainLight1", "Tile_MainLight2")) for tile in are.get("Tile_List", ())]
    air = told(are, AIR.fullmatch)
    place = lambda one: [round(float(one.get(key, one.get(f"{key}Position", 0))) * 2) for key in "XY"]
    things = sorted(repr((kind, place(one), told(one, lambda key: key.startswith(LOOKS)), sorted(carried(one).items()))) for kind in KINDS for one in git.get(kind, ()))
    return hashlib.sha1(repr((ground, air, things)).encode()).hexdigest()[:8]


def noted(are):
    """(how the loading screen of this area was wished, the mark of what it shows), or None"""
    hit = NOTE.search(str(are.get("Comments", "")))
    return (hit[1], hit[2] or "") if hit else None


def note(are, words, seen=""):
    """Writes down how it was wished"""
    rest = NOTE.sub("", str(are.get("Comments", "")), count=1)
    are["Comments"] = gff.CExoString(f"Loading screen: {words}{f' #{seen}' if seen else ''}\r\n{rest}" if words else rest)


def code_of(area):
    """The name of its picture, at most 16 letters"""
    return f"ls_{area}" if len(area) < 14 else f"ls_{area[:9]}{hashlib.sha1(area.encode()).hexdigest()[:4]}"


def one_of_the_game(words, table):
    """The row of loadscreens.2da that is meant by "Castle03", "castle 3" or "ls_tic_03", or None"""
    bare = lambda text: re.sub(r"[\W_]|\b0+(?=\d)", "", re.sub(r"(?<=\D)0+(?=\d)", "", str(text or "").lower()))
    label, picture, wish = table.column("Label"), table.column("BMPResRef"), bare(re.sub(r"\b(?:the )?game'?s?\b", "", words, flags=re.I))
    return next((n for n, row in enumerate(table.rows) if row[picture] and wish and wish in (bare(row[label]), bare(row[picture]))), None)


def painted(area, how, own):
    """The strip of an area as it is now. What was drawn once for the same view stays in mind"""
    are, git = (load_gff(own[f"{area}.{kind}"])[0] for kind in ("are", "git"))
    hostile, seen = enemies(own), mark(are, git)
    key = area, seen, how._replace(tone="", bright=1.0, near=False, frame=True, name=False)
    if key not in TAKEN:
        people = {"all": True, "none": False}.get(how.folk, lambda one: int(one.get("FactionID", 0)) not in hostile)
        left, top, right, bottom = strips.loadpane.PANE
        while len(TAKEN) >= FEW:
            TAKEN.pop(next(iter(TAKEN)))
        TAKEN[key] = bench.photographed(area, ((right - left) * strips.FINE, (bottom - top) * strips.FINE), of=how.of, light=how.light, people=people)
    return TAKEN[key], seen


def planned(area, how="", picture="", hak="my_things"):
    """What a call would do -> ([(area, the name people see, its row or None, the strip or None, what the note says, its mark)], {file: bytes} for the hak, the table, [what to say])"""
    codes, own, (wish, unused) = named(area), bench.own_files(), strips.how_of(how)
    if not codes:
        raise ValueError("The module has no area yet. Nothing was changed.")
    words, on, table = " ".join(how.split()), bench.stage_for(), bench.table_for(hak, "loadscreens")
    names, picture = {code: bench.jobs().shown(code) for code in codes}, picture.strip().strip("\"'")
    said = [f"Not used in how: {', '.join(unused)}."] if unused else []
    if wish.game and not picture:
        return [(code, names[code], 0, None, "", "") for code in codes], {}, table, said
    if (row := one_of_the_game(picture, table) if picture else None) is not None:
        name = str(table.rows[row][table.column("BMPResRef")]).lower()
        return [(code, names[code], row, strips.of_the_game(name, on.pictures.find), f"{GAMES} {table.rows[row][table.column('Label')]}", "") for code in codes], {}, table, said
    if len(codes) > MOST:
        said.append(f"Only the first {MOST} of {len(codes)}: each takes some seconds, and players load three quarters of a megabyte for it. Ask again for {', '.join(names[code] for code in codes[MOST:][:20])}.")
    files, out, given = {}, [], strips.cut(picture) if picture else None
    for code in codes[:MOST]:
        page, seen = (given, "") if picture else painted(code, wish, own)
        strip, name = strips.finished(page, wish, names[code], on.pictures.find), code_of(code)
        files[f"{name}.tga"] = modelbox.tga(strips.loadpane.folded(strip))
        number = modelbox.put_row(table, "BMPResRef", name, {"Label": re.sub(r"\W+", "", names[code]) or code, "ScriptingName": f"AREA_TRANSITION_{code.upper()}", "BMPResRef": name})  # without a tileset: else it
        out.append((code, names[code], number, strip, OWN_PICTURE if picture else words or "as it is", seen))  # would come up in other areas of that tileset, too
    return out, files, table, said


def given(area, how="", picture="", hak="my_things"):
    """Does it -> ([what to say], [(the name of the area, its strip)])"""
    rows, files, table, said = planned(area, how, picture, hak)
    text = bench.brought_in(hak, files | {"loadscreens.2da": table.data()}) if files else ""
    work = bench.jobs()
    plan = work.plan()
    kept = plan.drv.check.kept
    for code, _, row, _, words, seen in rows:
        are, form = load_gff(kept[f"{code}.are"])
        are["LoadScreenID"] = gff.Word(row)
        note(are, words, seen)
        plan.kept(f"{code}.are", are, form)
    work.brought(plan)
    who = ", ".join(name for _, name, *_ in rows)
    if not rows[0][2]:
        said.insert(0, f"{who}: players see one of the game's own pictures again while it loads.")
    else:
        what = "your picture" if rows[0][4] == OWN_PICTURE else f"the picture {rows[0][4].removeprefix(GAMES).strip()} of the game" if not files else "a picture of its own"
        said.insert(0, f"{who}: players see {what} while {'they load' if len(rows) > 1 else 'it loads'}.")
    return [*said, *([text] if text else [])], [(name, strip) for _, name, _, strip, *_ in rows if strip]


def seen(area, how="", picture="", hak="my_things"):
    """shelf.Tool.sees: the strips themselves, as the game would show them"""
    rows, _, _, said = planned(area, how, picture, hak)
    on, names = bench.stage_for(), ", ".join(name for _, name, *_ in rows)
    title = f"Loading screen of {names if len(names) < 60 else f'{len(rows)} areas'}"
    parts = [{"by": name, "picture": on.flat(strip)} if strip else {"by": name, "text": "One of the game's own again, any that fits this kind of place."} for _, name, _, strip, *_ in rows]
    said.append("This is what players see while the area loads.")
    return on.written("loading_screen", {"title": title, "said": " ".join(how.split()), "read": parts, "state": "preview", "number": bench.next_preview()}), title, said


def loose(files):
    """shelf.LOOSE: areas that look different now than on their loading screen"""
    out = []
    for name in sorted(files):
        if name.endswith(".are") and b"Loading screen: " in files[name] and f"{name[:-4]}.git" in files:
            are, git = (load_gff(files[f"{name[:-4]}.{kind}"])[0] for kind in ("are", "git"))
            if (had := noted(are)) and had[1] and had[1] != mark(are, git):
                again = "" if had[0] == "as it is" else f', how="{had[0]}"'
                out.append(f'{are.get("Name")} looks different now than on its loading screen: loading_screen("{are.get("Name")}"{again}) paints it anew')
    return out
