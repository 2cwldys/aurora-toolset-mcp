"""Larger, sharper textures for anything: models, weapons, armor, creatures and tilesets of the game, and what was made here. See upscaler/README.md"""
import fnmatch
import functools
import hashlib
import io
import json
import re
import struct
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

import hakbox
import modelbox
import monsters
import outside
from modelbox import game
from tilemix import dds, meshes, read_picture
from tilesets import NO_WINDOW

FOLDER = Path(__file__).resolve().parent.parent / "upscaler"
LINUX = FOLDER / "linux" / "bin" / "python"  # what upscaler/setup.sh makes
KEPT = Path(__file__).resolve().parent / "agent_data" / "sharper"  # what is done already, so that a long job can go on where it stopped
PICTURES = ("dds", "tga", "plt")
ICONS = re.compile(r"(po_|iw|ia[a-z]|ip[mf]_|ihelm|ichelm|icloak|iit_|is_|ife_|ir_|isk_|gui_)")  # drawn dot by dot on the screen: larger ones don't fit
WORD = re.compile(rb"[A-Za-z0-9_]{3,16}")
MODELS = re.compile(r"(?mi)^\s*Model\s*=\s*(\S+)")  # in a tileset
GROUPS = {  # what people call many things at once: the names of their models, or where these are listed
    "faces": (r"faces?|heads?", r"p[mf][a-z]\d_head\d+"),
    "armor": (r"armou?rs?|clothes|clothing|outfits?", r"p[mf][a-z]\d_(?!head)[a-z]+\d+|(helm|cloak)_\d+"),
    "helmets": (r"helmets?|helms?", r"helm_\d+"), "cloaks": (r"cloaks?|capes?", r"cloak_\d+"), "robes": (r"robes?", r"p[mf][a-z]\d_robe\d+"),
    "weapons": (r"weapons?", r"w[a-z]{4}_[a-z]_\d+"), "shields": (r"shields?", r"ash[a-z]{2}_\d+"),
    "monsters": (r"monsters?|creatures?|animals?|npcs?", None), "placeables": (r"placeables?|props|furniture", None),
    "tilesets": (r"tilesets?|tiles|world|buildings?|landscapes?|areas?", None)}
WHOLE = ("faces", "armor", "weapons", "shields", "monsters", "placeables", "tilesets")
LONG = 45  # seconds for one call


@functools.lru_cache
def pictures_there():
    """Names of all pictures of the game that are laid on models"""
    return frozenset(f[:-4] for f in game() if f[-3:] in PICTURES and not ICONS.match(f))


def on_models(names):
    """The pictures on models of the game. Their names stand in the model as text, which is found much quicker than read in order"""
    out, there = set(), game()
    for name in names:
        if data := there.get(f"{name}.mdl"):
            if data[:4] == b"\0\0\0\0":  # behind it are only the corners
                data = data[12:12 + struct.unpack_from("<I", data, 4)[0]]
            out |= {word.decode().lower() for word in WORD.findall(data)}
    return sorted((out | set(names)) & pictures_there())


@functools.lru_cache
def group(name):
    """All pictures of one of GROUPS"""
    if pattern := GROUPS[name][1]:
        fits = re.compile(pattern).fullmatch
        return sorted({*on_models([f[:-4] for f in game() if f.endswith(".mdl") and fits(f[:-4])]), *filter(fits, pictures_there())})
    if name == "monsters":
        return on_models(sorted({model for _, model in monsters.looks(hakbox.read_table("appearance", ())[0]).values()}))
    if name == "placeables":
        table = hakbox.read_table("placeables", ())[0]
        return on_models(sorted({(row[table.column("ModelName")] or "").lower() for row in table.rows}))
    return on_models(sorted({m.lower() for f, data in ((f, game()[f]) for f in game() if f.endswith(".set")) for m in MODELS.findall(data.decode("latin1"))}))


def groups_in(text):
    """The groups that somebody means, such as "all faces" or "everything"; [] if none"""
    text = re.sub(r"\s+(of|in|from) (the )?(original |base )?(game|nwn|neverwinter( nights)?)$", "", text)
    text = re.sub(r"^((all|every|whole|the|of|original|base|game's)\s+)+(?=\w)", "", text)
    if re.fullmatch(r"everything|all|game|the game", text):
        return list(WHOLE)
    return [name for name, (words, _) in GROUPS.items() if re.fullmatch(words, text)]


def names_for(wanted, haks):
    """What somebody calls it -> [names of pictures]: a picture, a model, a creature, a placeable, "tileset:tcn01", "hak:my_things", a pattern such as wswls_*,
    or many at once: "all faces", see GROUPS"""
    there, out = monsters.Files(haks), {}
    has = lambda name: next((e for e in PICTURES if there.get(f"{name}.{e}")), None)

    def of_model(name):
        data = there.get(f"{name}.mdl")
        used = {p for p, _ in meshes(data)} if data else set()
        return sorted({p for p in (*used, name) if p not in ("", "null") and has(p)})
    for what in wanted:
        name = str(what).lower().strip()
        name = re.sub(r"\.(mdl|dds|tga|plt)$", "", name)
        if name.startswith("tileset:"):
            text = there.get(f"{name[8:].strip()}.set")
            if not text:
                raise ValueError(f"There is no tileset {name[8:]!r}. describe_tileset names them")
            found = sorted({p for m in {m.lower() for m in MODELS.findall(text.decode("latin1"))} for p in of_model(m)})
        elif name.startswith("hak:"):
            found = sorted({f[:-4].lower() for f in hakbox.files_of(hakbox.hak_path(name[4:].strip())) if f[-3:].lower() in PICTURES and not ICONS.match(f.lower())})
        elif "*" in name:
            fits = re.compile(fnmatch.translate(name)).match
            found = sorted({*filter(fits, pictures_there()), *on_models([f[:-4] for f in game() if f.endswith(".mdl") and fits(f[:-4])])})
        elif many := groups_in(name):
            found = [picture for one in many for picture in group(one)]
        elif re.fullmatch(r"\w+", name) and there.get(f"{name}.mdl"):
            found = of_model(name)
        elif re.fullmatch(r"\w+", name) and has(name):
            found = [name]
        else:
            things = hakbox.read_table("placeables", haks)[0]
            model = next((r[things.column("ModelName")] for r in things.rows if (r[things.column("Label")] or "").lower() == name and r[things.column("ModelName")]), None)
            if not model:
                table = hakbox.read_table("appearance", haks)[0]
                try:
                    model = monsters.looks(table)[monsters.found(table, what)][1]
                except ValueError as error:
                    raise ValueError(f"Nothing is called {what!r}: no picture, model, placeable or creature. {error}. Many at once: "
                                     f"{', '.join(f'all {one}' for one in GROUPS)}") from None
            found = of_model(model.lower())
        if not found:
            raise ValueError(f"{what!r} has no pictures of its own")
        out.update(dict.fromkeys(found))
    return list(out), there


def read_plt(data):
    """-> (light and dark, the number of the color, where something is)"""
    size = struct.unpack_from("<2I", data, 16)
    light, numbers = (Image.frombytes("L", size, data[24 + n:24 + n + 2 * size[0] * size[1]:2]).transpose(Image.Transpose.FLIP_TOP_BOTTOM) for n in (0, 1))
    return light, numbers, light.point(lambda v: 0 if v == 255 else 1)


def larger_numbers(numbers, size):
    """Which color where, with round edges instead of steps: each color for itself, and the strongest wins"""
    best, out = Image.new("L", size, 0), Image.new("L", size, 0)
    for number in sorted({v for _, v in numbers.getcolors(256)}):
        own = numbers.point(lambda v, n=number: 255 if v == n else 0).resize(size, Image.Resampling.BICUBIC)
        wins = ImageChops.subtract(own, best).point(lambda v: 255 if v > 0 else 0)
        out.paste(number, (0, 0, *size), wins)
        best = ImageChops.lighter(best, own)
    return out


def dots(data, ending):
    """How large a picture is, without reading all of it"""
    if ending == "plt":
        return struct.unpack_from("<2I", data, 16)
    if ending == "tga":
        return struct.unpack_from("<2H", data, 12)
    return struct.unpack_from("<2I", data, 12)[::-1] if data[:4] == b"DDS " else struct.unpack_from("<2I", data)


def opened(data, ending):
    """A picture as the upscaler gets it: of one with dye colors only its light and dark"""
    if ending != "plt":
        return read_picture(data, f".{ending}")
    light = read_plt(data)[0]
    return Image.merge("RGBA", (light, light, light, Image.new("L", light.size, 255)))


def finished(data, ending, new, as_png):
    """The new picture as the file that takes the old one's place"""
    if as_png:
        out = io.BytesIO()
        new.save(out, "PNG")
        return out.getvalue()
    if ending == "plt":
        _, numbers, seen = read_plt(data)
        return modelbox.plt(new.convert("L"), larger_numbers(numbers, new.size), seen.resize(new.size, Image.Resampling.NEAREST))
    return dds(new)  # what is in a hak goes before the game's, also before its .tga


def sharpen(names, there, times=4, most=2048, seconds=LONG, look=4, as_png=False):
    """What is done stays in KEPT, so that a long job goes on where it stopped. as_png: to paint on, not for the game.
    -> ({file name: path} of all that are ready, [names that are left], what to say, a picture before and after)"""
    linux = LINUX.parent.is_dir() and outside.here()  # its own Python: one through Wine doesn't reach the graphics card
    if not (FOLDER / "model").is_dir() or not (linux or (FOLDER / "packages").is_dir()):
        raise ValueError(f"The texture upscaler isn't here yet. It is downloaded once, about {'100 MB, or 1.2 GB with an NVIDIA card' if outside.here() else '90 MB'}: "
                         f"ask the user if they want it, then run {outside.script('upscaler/setup')} --quiet")
    KEPT.mkdir(parents=True, exist_ok=True)
    jobs, large, plain = {}, [], []
    for name in names:
        ending = next(e for e in PICTURES if there.get(f"{name}.{e}", False))
        data = there.get(f"{name}.{ending}", False)
        wide, high = dots(data, ending)
        if max(wide, high) * 2 > most:
            large.append(name)
            continue
        key = hashlib.sha256(data + f"{times} {most} 2".encode()).hexdigest()[:32]
        made = KEPT / f"{key}.{'png' if as_png else 'plt' if ending == 'plt' else 'dds'}"
        if min(wide, high) < 32 or made.with_suffix(".plain").is_file():
            plain.append(name)
            continue
        jobs[name] = ending, made, (wide, high)
    tidy({made for _, made, _ in jobs.values()})
    pieces = lambda size: -(-size[0] // 256) * -(-size[1] // 256)  # the upscaler works on one after the other
    ready = lambda: [n for n, (_, made, _) in jobs.items() if made.is_file()]
    todo, asked, begun = [n for n, (_, made, _) in jobs.items() if not made.is_file()], {}, time.time()
    for name in todo:  # as many as fit into the time
        if len(asked) >= 5 * seconds or time.time() - begun > seconds / 4:
            break
        ending, made, _ = jobs[name]
        picture = opened(there.get(f"{name}.{ending}", False), ending)
        if all(low == high for low, high in picture.getextrema()):
            made.with_suffix(".plain").touch()
            plain.append(name)
            del jobs[name]
            continue
        asked[name] = made.with_suffix(".old.png"), made.with_suffix(".new.png")
        picture.save(asked[name][0], compress_level=1)
    pairs, mixed, speed = [], [], 0
    if asked:
        order, name_of = KEPT / "job.json", outside.name_of if linux else str
        order.write_text(json.dumps({"seconds": seconds, "times": times, "most": most, "pictures": [[name_of(p) for p in both] for both in asked.values()]}), "utf-8")
        ran = outside.run([outside.name_of(LINUX.parent) + "/python", outside.name_of(FOLDER / "upscale.py"), "--job", outside.name_of(order)], seconds + 600, FOLDER) if linux else subprocess.run([sys.executable, str(FOLDER / "upscale.py"), "--job", str(order)], capture_output=True, text=True, encoding="utf-8", errors="replace",
                             stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
        notes = {line["done"]: line for line in map(json.loads, ran.stdout.splitlines()) if "done" in line}
        for name, (old, new) in asked.items():
            ending, made, _ = jobs[name]
            if new.is_file():
                with Image.open(new) as file:
                    sharp = file.convert("RGBA")
                partial = made.with_suffix(".partial")
                partial.write_bytes(finished(there.get(f"{name}.{ending}", False), ending, sharp, as_png))
                partial.replace(made)
                if len(pairs) < look:
                    with Image.open(old) as file:
                        pairs.append((name, file.convert("RGBA"), sharp))
                if notes.get(name_of(new), {}).get("share", 1) < 1:
                    mixed.append(name)
                new.unlink()
            old.unlink(missing_ok=True)
        if ran.returncode:
            raise ValueError(f"The upscaler stopped: {(ran.stderr or ran.stdout).strip()[-600:]}")
        speed = (time.time() - begun) / max(1, sum(pieces(jobs[n][2]) for n in asked if jobs[n][1].is_file()))
    done, left = ready(), [n for n, (_, made, _) in jobs.items() if not made.is_file()]
    for name in done[:look - len(pairs)] if not asked else ():  # all were there already
        ending, made, _ = jobs[name]
        new = opened(made.read_bytes(), "png" if as_png else made.suffix[1:])
        pairs.append((name, opened(there.get(f"{name}.{ending}", False), ending), new))
    said = [f"{len(done):,} of {len(jobs):,} pictures are ready" + (f": {', '.join(f'{n} {o.width} -> {w.width}' for n, o, w in pairs)}" + (" ..." if len(done) > len(pairs) else "") if pairs else "") + "."]
    if left:
        size, all_dots = sum(jobs[n][1].stat().st_size for n in done), lambda names: sum(jobs[n][2][0] * jobs[n][2][1] for n in names) or 1
        minutes = speed * sum(pieces(jobs[n][2]) for n in left) / 60
        said.append(f"The other {len(left):,} take about {max(1, round(minutes))} minutes, and all of them together have about {size * all_dots(jobs) / all_dots(done) / 1e6:,.0f} MB. "
                    "Tell the user both. Call it again the same way: it goes on where it stopped, and writes them when all are ready. To stop earlier, ask for less.")
    if large:
        said.append(f"Large enough already: {', '.join(large[:12])}{' ...' if len(large) > 12 else ''}.")
    if plain:
        said.append(f"Only a color, so nothing to sharpen: {', '.join(plain[:12])}{' ...' if len(plain) > 12 else ''}.")
    if mixed:
        said.append(f"The model wanted to invent too much in {', '.join(mixed[:8])}, so these are milder. Look at them.")
    return {f"{n}{jobs[n][1].suffix}": jobs[n][1] for n in done}, left, said, sheet(pairs) if pairs else None


def shared_out(files, most=700e6):
    """{file: path} in as many parts as haks are needed: the toolset and small computers have trouble with very large ones"""
    out, much = [{}], 0
    for file, path in files.items():
        size = path.stat().st_size
        if much + size > most and out[-1]:
            out.append({})
            much = 0
        out[-1][file] = path
        much += size
    return out


def tidy(needed, most=1e9):
    """What was made longest ago goes, if it is too much. The haks have their own"""
    rows = sorted((p for p in KEPT.iterdir() if p.is_file() and p not in needed), key=lambda p: p.stat().st_mtime)
    much = sum(p.stat().st_size for p in rows)
    for path in rows:
        if much <= most:
            break
        much -= path.stat().st_size
        path.unlink()


def busiest(picture, share=0.3):
    """(x, y, x, y) from 0 to 1: the piece with the most to see in it, such as the eye of a face"""
    steps = 9
    edges = picture.convert("L").resize((90, 90), Image.Resampling.BOX).filter(ImageFilter.FIND_EDGES).crop((2, 2, 88, 88))
    seen = edges.resize((86, 86)).filter(ImageFilter.BoxBlur(86 * share / 2))
    spots = [(seen.getpixel((round(86 * x), round(86 * y))), x, y) for x in (share / 2 + n * (1 - share) / steps for n in range(steps + 1)) for y in
             (share / 2 + n * (1 - share) / steps for n in range(steps + 1))]
    _, x, y = max(spots)
    return x - share / 2, y - share / 2, x + share / 2, y + share / 2


def sheet(pairs, side=300):
    """Old and new: the whole picture, and a piece of it from near"""
    page = Image.new("RGB", (side * 4, side * len(pairs)), "#20242e")
    for y, (_, old, new) in enumerate(pairs):
        near = busiest(new)
        for x, picture in enumerate((old, new)):
            picture = picture.convert("RGB")
            page.paste(picture.resize((side - 4, side - 4), Image.Resampling.LANCZOS), (x * side + 2, y * side + 2))
            box = [round(v * s) for v, s in zip(near, picture.size * 2)]
            page.paste(picture.crop(box).resize((side - 4, side - 4), Image.Resampling.BICUBIC), ((x + 2) * side + 2, y * side + 2))
    return page
