"""Skies of one's own in the module: a sentence becomes one picture for the time of the day that it names, or four for all of them, each on a dome of its own, and a row of skyboxes.2da. The row is called
like the words that the sky was made from, so one hears later what hangs there, and "with three moons", "darker" or "another one" go on from them. The area gets the light, the mist and the weather that
belong to such a sky"""
import hashlib
import io
import re
from collections import Counter
from typing import NamedTuple

from nwn import gff

import brush
import dome
import gamepictures
import gfftree
import hakbox
import heaven
import modelbox
import moods
import progress
import scenes
import stage
import viewpoint
import walk
from module_check import load_gff
from shelf import bench

LETTERS = {"dawn": "m", "day": "d", "dusk": "e", "night": "n"}  # what the names of its files end with: morning, day, evening, night
SIZE = 2048  # dots of a picture, as wide as high: with fewer the stars become spots
KEPT = 24  # pictures that stay on this computer, so that none is painted twice: each takes some four seconds, and has 2.8 MB
LONGEST = 200  # letters of the words that a row is called with
OURS = re.compile(r"sky_[0-9a-f]{6}_[mden]", re.I)
WEATHER = {"storm": {"ChanceRain": 100, "ChanceLightning": 50, "WindPower": 2}, "rain": {"ChanceRain": 100, "WindPower": 1}, "snow": {"ChanceSnow": 100, "WindPower": 1}}  # as the toolset's own light schemes have it
FALLS = ("ChanceRain", "ChanceSnow", "ChanceLightning", "WindPower")
# what stands on the horizon if the words don't say it: by the name of the area, else by its tileset. "snowy" before it: with snow
AROUND = ((r"deserts?|dunes?|sands?|oasis", "desert"), (r"winter\w*|snow\w*|frozen|ic[ey]|frost\w*|tundra", "snowy mountains"), (r"harbou?rs?|sea|seaside|coast\w*|beach|shore|islands?|docks?|port|pier|lighthouse", "sea"),
          (r"swamp\w*|marsh\w*|bogs?|moors?", "moor"), (r"forests?|woods?|jungle|grove", "forest"), (r"mountains?|highlands?|peaks?", "mountains"), (r"city|cities|town|streets?", "town"))
GAMES = re.compile(r"(?:back to )?(?:one of )?(?:the )?game'?s(?: own)?(?: (?:one|ones|sky|skies))?(?: again)?\b\s*,?\s*(.*)", re.I)
NONE = re.compile(r"(?:no|without (?:a|any|the)|(?:remove|take away) (?:its|the)) sky(?: at all)?|none", re.I)
BELONGS = {"light": ("AmbientColor", "DiffuseColor"), "mist": ("FogColor", "FogAmount"), "weather": FALLS}  # what comes with a sky, and how the fields of an area for it end
ONLY = re.compile(r"[,;]?\s*\b(?:but |and )?(?:(?:only|just|nothing but) the sky|(?:keep|leave) (?P<parts>(?:its|the) (?:light|weather|fog|mist)(?:,? (?:and |or )?(?:its |the )?(?:light|weather|fog|mist))*)(?: as (?:it is|they are))?)\b", re.I)
NUMBER = re.compile(r",?\s*\bsky (\d{1,3})\s*$", re.I)
ANOTHER = re.compile(r"(?:(?:and|now|then|please|make|paint|give (?:it|me|us))\s+)*(?:(?:(?:an)?other|a different|a new)(?: (?:one|sky|version|try)\b|$|(?=\s*[,;]))|something else|(?:paint )?it (?:again|anew|differently))", re.I)
CHANGE = re.compile(r"(?:(?:and|but|now|then|please|make it|make the sky|it (?:is|shall be|should be)|the sky (?:is|shall be|should be)|(?:just |exactly )?the same(?: (?:one|sky))?|a (?:bit|little)|much|even|only|just|also|still)\s*,?\s*)*"
                    r"(?:with|without|no|more|less|fewer|add|put|darker|dimmer|gloomier|brighter|lighter|redder|bluer|greener|pinker|yellower|gr[ae]yer|paler|bigger|larger|smaller|another|(?:one|two|three) more|"
                    r"the (?:moons?|suns?|planets?|comets?|stars|clouds?|castle|sea|town|village|horizon)|(?:by|at|in|during) (?:the )?(?:day|night|dawn|dusk|morning|evening|noon|midnight|sunrise|sunset))\b", re.I)
SAME = re.compile(r"(?:(?:and|but|now|then|please)\s+)*(?:just |exactly )?the same(?: (?:one|sky))?\b\s*,?\s*(?:but|and|only)?\s*", re.I)


class Order(NamedTuple):
    """What is wished. number: which of the many skies from the same words, row: one of the game's instead, 0 for none. stays: what of BELONGS the area keeps as it is"""
    words: str
    number: int = 1
    row: int | None = None
    stays: tuple = ()


class Wish(NamedTuple):
    """An order with all that it takes. sky: heaven.Heaven or None for one of the game's, code: how its files begin, codes: the areas, ares: their fields"""
    order: Order
    sky: heaven.Heaven | None
    code: str
    codes: list
    ares: dict
    table: object
    said: list

    def names(self):
        """{time of the day: its model, and its picture}"""
        return {time: f"{self.code}_{LETTERS[time]}" for time in self.sky.faces}


# ---- what is wished -------------------------------------------------------------------------------------------------------
def own_ones(table):
    """{the number of a row: the words that its sky was made from}: those that were painted here"""
    name, title = table.column("DAY"), table.column("LABEL")
    return {n: str(row[title] or "") for n, row in enumerate(table.rows) if OURS.fullmatch(str(row[name] or ""))}


def titled(order):
    """What its row is called: what it was made from"""
    return f"{order.words[:LONGEST - 9]}, sky {order.number}" if order.number > 1 else order.words[:LONGEST]


def numbered(words):
    """"two moons over the sea, sky 3" -> ("two moons over the sea", 3)"""
    hit = NUMBER.search(words)
    return (words[:hit.start()].strip(" ,;"), int(hit[1])) if hit else (words, 1)


def goes_on(words):
    """Whether they only change a sky that is there. "By day .., by night .." says all of it anew"""
    return bool(ANOTHER.match(words) or SAME.match(words) or CHANGE.match(words) and len(heaven.parted(words, 2)) < 2)


def kept_out(line):
    """"a green sky, keep the light" -> (("light",), "a green sky"). "Only the sky" keeps all of it"""
    words = " ".join(hit["parts"] or " ".join(BELONGS) for hit in ONLY.finditer(line)).lower().replace("fog", "mist")
    return tuple(part for part in BELONGS if part in words), ONLY.sub("", line).strip(" ,;.!")


def read(what, had="", land="hills"):
    """-> Order. had: what the sky that is there was made from, for "with three moons" or "another one". land: what is around the area, for the game's own"""
    stays, line = kept_out(" ".join(str(what).split()).strip(" ,;.!"))
    if NONE.fullmatch(line):
        return Order("", 1, 0, stays)
    if hit := GAMES.fullmatch(line):
        usual = {"desert": 3, "snowy mountains": 4}.get(land, 1)
        return Order(hit[1] if moods.known(hit[1]) else "clear", 1, next((row for pattern, row in moods.SKIES if re.search(rf"\b(?:{pattern})\b", hit[1], re.I)), usual), stays)
    (before, count), (line, number), kept, more = numbered(had), numbered(line), [], 0
    for piece in filter(None, (one.strip(" ,.!") for one in line.split(";"))):
        if hit := ANOTHER.match(piece):
            more, piece = more + 1, re.sub(r"^(?:and|but)\s+", "", piece[hit.end():].strip(" ,"), flags=re.I)
        kept += [piece] * bool(piece)
    if had and (goes_on(line) or not line):
        kept[:1] = [one for one in (SAME.sub("", one, count=1).strip(" ,") for one in kept[:1]) if one]
        return Order("; ".join([before, *kept]), max(number, count) + more, None, stays)
    if ANOTHER.match(line):
        raise ValueError("Which sky? There is none of its own yet. Say what it shall look like, such as \"a red evening sky with two moons\". Nothing was changed.")
    if not kept:
        raise ValueError("Say what the sky shall look like, such as \"a red evening sky with two moons\". Nothing was changed.")
    return Order("; ".join(kept), number + more, None, stays)


def onward(had, given):
    """shelf.Tool.onward: "with three moons" goes on from the sky that is only shown so far, which may itself have been said as a change of the one before"""
    line = " ".join(str(given["what"]).split()).strip(" ,;.!")
    if not (goes_on(bare := kept_out(line)[1]) or not bare) or GAMES.fullmatch(had["what"]) or NONE.fullmatch(had["what"]):
        return given
    words, number = numbered(" ".join(str(had["what"]).split()).strip(" ,;.!"))
    return {**given, "what": f"{words}; {line}" + f", sky {number}" * (number > 1)}


def around(name, tileset):
    """What stands on the horizon of an area: see AROUND"""
    return next((land for text in (name, tileset) for pattern, land in AROUND if re.search(rf"\b(?:{pattern})\b", text, re.I)), "hills")


def planned(what, area, hak):
    """-> Wish"""
    work, table = bench.jobs() if area else None, bench.table_for(hak, "skyboxes")
    codes, said = work.several(area) if area else [], []
    if area and not codes:
        raise ValueError("The module has no area yet. Nothing was changed.")
    own = bench.own_files()
    ares, found = {code: load_gff(own[f"{code}.are"])[0] for code in codes}, {code: work.tileset(code) for code in codes}
    if inside := [code for code in codes if found[code].interior or int(ares[code].get("Flags", 0)) & 3]:
        names = ", ".join(work.shown(code) for code in inside)
        if len(inside) == len(codes):
            raise ValueError(f"{names}: nobody sees a sky in there. Nothing was changed.")
        said.append(f"Without a sky, for they are inside: {names}.")
        codes = [code for code in codes if code not in inside]
    land = Counter(around(work.shown(code), f"{found[code].name} {found[code].title}") for code in codes).most_common(1)[0][0] if codes else "hills"
    order = read(what, own_ones(table).get(int(ares[codes[0]].get("SkyBox", 0)), "") if codes else "", land)
    if order.row is not None:
        if not codes:
            raise ValueError("For which area? Say it in area. Nothing was changed.")
        if order.row >= len(table.rows):
            raise ValueError("This game has no such sky. Nothing was changed.")
        return Wish(order, None, "", codes, ares, table, said)
    sky = heaven.understood(order.words, land, order.number)
    if not sky.known:
        raise ValueError(f"{order.words!r} says nothing about a sky that is known here. Words such as: red, stormy, starry, clouds, evening, two moons, a planet with rings, northern lights, a castle on the horizon. Nothing was changed.")
    always = {("" if int(ares[code].get("DayNightCycle", 0)) else "night" if int(ares[code].get("IsNight", 0)) else "day") for code in codes}
    if not sky.timed and len(always) == 1 and (time := always.pop()):  # there it is never any other time
        sky = heaven.kept_at(sky, time)
    mark = hashlib.sha1(repr((brush.DRAWN, order.words.lower(), order.number, land, sky.always)).encode()).hexdigest()[:6]
    said += [f"Not used: {', '.join(sky.unused)}."] if sky.unused else []
    said += [f"So high up that players hardly see it, for they look no higher than straight ahead: {', '.join(sky.high)}. \"low\" brings it down."] if sky.high else []
    return Wish(order, sky, f"sky_{mark}", codes, ares, table, said)


# ---- the sky itself -------------------------------------------------------------------------------------------------------
def painted(wish, there=()):
    """-> {file: bytes}: the pictures and the domes that the hak doesn't have yet. there: the names of those that it has"""
    (folder := bench.data / "skies").mkdir(parents=True, exist_ok=True)
    out, todo = {}, [(time, name) for time, name in wish.names().items() if not {f"{name}.mdl", f"{name}.dds"} <= {*there}]
    for n, (time, name) in enumerate(todo):
        path, face = folder / f"{name}.dds", wish.sky.faces[time]
        if path.is_file():
            data = path.read_bytes()
            path.touch()
        else:
            progress.say(f"Paints the sky {heaven.WHEN[time]}", n, len(todo))
            data = gamepictures.dds(brush.painted(face, time, SIZE)[0], soft=True)
            stage.keep(path, data)
            for old in sorted(folder.glob("*.dds"), key=lambda one: one.stat().st_mtime)[:-KEPT]:
                old.unlink(missing_ok=True)
        out |= {f"{name}.dds": data, f"{name}.mdl": dome.model(name, titled(wish.order), face.best(time))}
    return out


def row_of(wish):
    """Puts the sky into the table -> its number"""
    names = wish.names()
    first = names[wish.sky.always or "day"]
    return modelbox.put_row(wish.table, "DAY", first, {"LABEL": titled(wish.order).replace('"', "'"), "CYCLICAL": int(not wish.sky.always), **{time.upper(): names.get(time, first) for time in LETTERS}})


def weather(sky):
    """{field: how much} of what falls from it, or None if the words don't say what it is like, or not the same for each hour: an area has one weather for all of them"""
    kinds = {face.clouds if face.clouds in WEATHER else "" for face in sky.faces.values()}
    if not sky.weather or len(kinds) > 1:
        return None
    flash = next(iter(sky.faces.values())).lightning
    return {**dict.fromkeys(FALLS, 0), **WEATHER.get(kinds.pop(), {}), **({"ChanceLightning": 50 * flash} if flash is not None else {})}


def air(wish, are):
    """{field: value} of an area under this sky: the time, the light, the mist and the weather that belong to it"""
    sky, out, stays = wish.sky, {}, wish.order.stays
    changes = lambda fields: {name: value for name, value in fields.items() if name != "SkyBox" and not name.endswith(tuple(end for part in stays for end in BELONGS[part]))}
    if len(stays) == len(BELONGS) or wish.order.row == 0:
        return out
    if sky is None:  # one of the game's again: a red light without a red sky would look wrong
        return changes(moods.mood(wish.order.words, True, are, tuple(bench.jobs().haks())).fields)
    if sky.always or sky.timed:
        out |= {"DayNightCycle": int(not sky.always), "IsNight": int(sky.always == "night")}
    for name, time in (("Sun", sky.always or "day"), ("Moon", sky.always or "night")):
        now = brush.colored(sky.faces[time], time)
        out |= {f"{name}AmbientColor": moods.packed(now.around), f"{name}DiffuseColor": moods.packed(now.light), f"{name}FogColor": moods.packed(now.mist)}
        if sky.faces[time].foggy:
            out[f"{name}FogAmount"] = max(12, int(are.get(f"{name}FogAmount", 0)))
    return changes(out | (weather(sky) or {}))


def hung(wish, row, files):
    """The areas with it -> {file: bytes}. files: as they are"""
    out = {}
    for code in wish.codes:
        are, form = load_gff(files[f"{code}.are"])
        for name, value in {"SkyBox": row, **air(wish, are)}.items():
            are[name] = gff.Float(value) if name == "FogClipDist" else gff.Dword(value) if name.endswith(("Color", "ShadowOpacity")) else gff.Int(value) if name in FALLS else gff.Byte(value)
        file = io.BytesIO()
        gfftree.write(file, are, form)
        out[f"{code}.are"] = file.getvalue()
    return out


# ---- into the module ------------------------------------------------------------------------------------------------------
CHANGES = "\"another one\" paints another sky from the same words, and \"with three moons\", \"darker\" or \"by night with northern lights\" changes this one."


def given(what, area="", hak="my_things"):
    """The tool -> what to say"""
    wish = planned(what, area, hak)
    said, row = [], wish.order.row
    if row is None:
        files, known = painted(wish, hakbox.all_names(hak)), {*own_ones(wish.table)}
        row = row_of(wish)
        text = bench.brought_in(hak, files | {"skyboxes.2da": wish.table.data()}) if files or row not in known else ""
        said.append(f"{titled(wish.order)}: {'; '.join(wish.sky.told)}. In {hak} as {wish.code}{f', {sum(map(len, files.values())) / 1e6:.1f} MB' if files else ''}.")
    if wish.codes:
        work, had = bench.jobs(), own_ones(wish.table)
        plan = work.plan()
        gone = {int(are.get("SkyBox", 0)) for are in wish.ares.values()} & {*had} - {row}
        plan.drv.check.kept |= hung(wish, row, plan.drv.check.kept)
        still = {int(load_gff(data)[0].get("SkyBox", 0)) for name, data in plan.drv.check.kept.items() if name.endswith(".are")} if gone else {}
        work.brought(plan)
        said += told(wish, row)
        said += [f"No longer over any area here: {', '.join(repr(had[n]) for n in sorted(lost))}. It stays in {hak}, for another module may have it."] if (lost := gone - {*still}) else []
        if bench.trying() is not None:  # it joins a wish that is only shown so far: from above one sees no sky
            bench.open_now().pages.append(page(wish, bench.stage_for(), bench.own_files())[::-1])
            said += [CHANGES] * bool(wish.sky)
    else:
        said.append("No area has it yet: the same call with area, or \"everywhere\", hangs it up.")
    return "\n".join([*said, *wish.said, *([text] if wish.sky and text else [])])


def named(parts):
    """("light", "mist") -> "the light and the mist\""""
    parts = [f"the {part}" for part in parts]
    return " and ".join([", ".join(parts[:-1]), parts[-1]] if len(parts) > 1 else parts)


def told(wish, row):
    """What the areas have now"""
    names, many, sky = ", ".join(bench.jobs().shown(code) for code in wish.codes), len(wish.codes) > 1, wish.sky
    has, stays = "have" if many else "has", wish.order.stays if row else tuple(BELONGS)
    kept = f" {named(stays).capitalize()} {'stay as they were' if len(stays) > 1 else 'stays as it was'}." if stays else ""
    comes = [part for part in BELONGS if part not in stays and (sky is None or part != "weather")]  # that of a painted one is told below
    if sky is None:
        what = f"the sky {wish.table.rows[row][wish.table.column('LABEL')]} of the game" if row else "no sky"
        return [f"{names} {has} {what} now{f', with {named(comes)} of {wish.order.words!r}' if comes else ''}.{kept}"]
    fits = f", with {named(comes)} that {'belong' if len(comes) > 1 else 'belongs'} to it" if comes else ""
    hour = f", and there it is always {heaven.ALWAYS[sky.always]}" if sky.always and sky.timed and len(stays) < len(BELONGS) else ""
    out = [f"{names} {has} it now{fits}{hour}.{kept}"]
    if "weather" in stays:
        return out
    falls = [f"{name.removeprefix('Chance').lower()} {value} %" for name, value in (weather(wish.sky) or {}).items() if name.startswith("Chance") and value]
    if falls:
        out.append(f"Weather: {', '.join(falls)}.")
    elif weather(wish.sky) is None:
        wet = [bench.jobs().shown(code) for code, are in wish.ares.items() if code in wish.codes and any(int(are.get(name, 0)) for name in FALLS[:2])]
        out += [f"It still rains or snows in {', '.join(wet)}: \"with rain clouds\" or \"without rain\" makes the sky fit."] if wet and not any(face.clouds in WEATHER for face in wish.sky.faces.values()) else []
        out += ["The weather stays as it was, for an area has the same at every hour."] if wish.sky.weather else []
    return out


def page(wish, on, own):
    """-> (its scene, its title): the area as somebody sees it who looks up, and what there is around them at each time of the day"""
    title, more = f"Sky of {bench.jobs().shown(wish.codes[0])}" if wish.codes else "A sky of one's own", {"state": "preview", "number": bench.next_preview()}
    if wish.sky:
        names, first = wish.names(), wish.sky.always or heaven.finest(wish.sky)
        pictures = {time: gamepictures.read_picture(on.data_of(f"{name}.dds"), f"{name}.dds").convert("RGB") for time, name in names.items()}
        more |= {"said": titled(wish.order), "facts": [[heaven.WHEN[time].capitalize() if len(names) > 1 else "All around", "", "", on.flat(dome.panorama(picture, wish.sky.faces[time].best(time))), "wide"] for time, picture in pictures.items()]}
        more |= {} if wish.sky.always else {"begin": first}
    if wish.codes:
        code, work = wish.codes[0], bench.jobs()
        found, (are, git) = work.tileset(code), (load_gff(own[f"{code}.{kind}"])[0] for kind in ("are", "git"))
        its = names[first] if wish.sky else next(iter(on.skies(are).values()), "")
        stands = viewpoint.skyward(walk.Walk(own[f"{code}.are"], found, work.haks()), on.data_of(f"{its}.mdl"))
        return on.area(code, title, are, git, found, stands, viewpoint.SKYWARD, behind=viewpoint.BACK, **more), title
    way = -wish.sky.faces[first].best(first) % 360
    lights, fixed = scenes.lights_of({"SkyBox": 1, "FogClipDist": 45, "DayNightCycle": int(not wish.sky.always), "IsNight": int(wish.sky.always == "night"), **air(wish, {})}, None)
    for time in lights:
        lights[time] |= {"dome": on.model(names.get(wish.sky.always or time), still=True)[0]}
    return on.written("make_sky", {"title": title, "things": [on.somebody().thing | {"at": [0, 0, 0], "turn": way, "name": ""}], "light": lights, "fixed": fixed, "eye": [0, 0, 0, way, viewpoint.SKYWARD, viewpoint.BACK], "shot": [960, 600], **more}), title


def seen(what, area="", hak="my_things"):
    """shelf.Tool.sees: the area under its new sky"""
    wish = planned(what, area, hak)
    own, files, row = bench.own_files(), {}, wish.order.row
    if wish.sky:
        files, row = painted(wish, hakbox.all_names(hak)), row_of(wish)
        files["skyboxes.2da"] = wish.table.data()
    own |= hung(wish, row, own)
    return *page(wish, bench.stage_for(files, own, hak), own), [*([f"{titled(wish.order)}: {'; '.join(wish.sky.told)}."] if wish.sky else []), *(told(wish, row) if wish.codes else []), *wish.said, *[CHANGES] * bool(wish.sky)]
