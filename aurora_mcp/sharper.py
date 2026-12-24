"""Larger, sharper textures for anything: models, weapons, armor, creatures and tilesets of the game, and what was made here. See upscaler/README.md"""
import fnmatch
import hashlib
import io
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops

import hakbox
import modelbox
import monsters
from modelbox import game
from tilemix import dds, meshes, read_picture
from tilesets import NO_WINDOW

FOLDER = Path(__file__).resolve().parent.parent / "upscaler"
KEPT = Path(__file__).resolve().parent / "agent_data" / "sharper"  # what is done already, so that a long job can go on where it stopped
PICTURES = ("dds", "tga", "plt")
ICONS = re.compile(r"(po_|iw|ia[a-z]|ip[mf]_|ihelm|ichelm|icloak|iit_|is_|ife_|ir_|isk_|gui_)")  # drawn dot by dot on the screen: larger ones don't fit


def names_for(wanted, haks):
    """What somebody calls it -> [names of pictures]: a picture, a model, a creature, a placeable, "tileset:tcn01", "hak:my_things", or a pattern such as wswls_*"""
    there, out = monsters.Files(haks), []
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
            models = sorted({m.lower() for m in re.findall(r"(?mi)^\s*Model\s*=\s*(\S+)", text.decode("latin1"))})
            found = sorted({p for m in models for p in of_model(m)})
        elif name.startswith("hak:"):
            found = sorted({f[:-4].lower() for f in hakbox.files_of(hakbox.hak_path(name[4:].strip())) if f[-3:].lower() in PICTURES and not ICONS.match(f.lower())})
        elif "*" in name:
            found = sorted({f[:-4] for f in game() if f[-3:] in PICTURES and fnmatch.fnmatch(f[:-4], name) and not ICONS.match(f)})
            if len(found) > 400:
                raise ValueError(f"{what!r} fits {len(found)} pictures. Take a narrower one")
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
                    raise ValueError(f"Nothing is called {what!r}: no picture, model, placeable or creature. {error}") from None
            found = of_model(model.lower())
        if not found:
            raise ValueError(f"{what!r} has no pictures of its own")
        out += [f for f in found if f not in out]
    return out, there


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


def sharpen(names, there, times=4, most=2048, seconds=55, look=4, as_png=False):
    """as_png: to paint on, not for the game. -> ({file: bytes} that are ready, [names that are left], what to say, a picture before and after)"""
    if not (FOLDER / "model").is_dir() or not (FOLDER / "packages").is_dir():
        raise ValueError(f"The texture upscaler isn't here yet. It is downloaded once, about 90 MB: ask the user if they want it, then run {FOLDER / 'setup.cmd'} --quiet")
    KEPT.mkdir(parents=True, exist_ok=True)
    jobs, large, plain = {}, [], []
    for name in names:
        ending = next(e for e in PICTURES if there.get(f"{name}.{e}"))
        data = there.get(f"{name}.{ending}")
        if ending == "plt":
            light, numbers, seen = read_plt(data)
            picture = Image.merge("RGBA", (light, light, light, Image.new("L", light.size, 255)))
        else:
            picture = read_picture(data, f"{name}.{ending}")
        if min(picture.size) < 32 or all(low == high for low, high in picture.getextrema()):
            plain.append(name)
            continue
        if max(picture.size) * 2 > most:
            large.append(name)
            continue
        key = hashlib.sha256(data + f"{times} {most} 1".encode()).hexdigest()[:32]
        jobs[name] = ending, data, picture, KEPT / f"{key}.png"
    todo = [n for n, job in jobs.items() if not job[3].is_file()]
    notes = {}
    if todo:
        for name in todo:
            jobs[name][2].save(jobs[name][3].with_suffix(".old.png"))
        order = KEPT / "job.json"
        order.write_text(json.dumps({"seconds": seconds, "times": times, "most": most, "pictures": [[str(jobs[n][3].with_suffix(".old.png")), str(jobs[n][3])] for n in todo]}), "utf-8")
        ran = subprocess.run([sys.executable, str(FOLDER / "upscale.py"), "--job", str(order)], capture_output=True, text=True, encoding="utf-8", errors="replace",
                             stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
        for name in todo:
            jobs[name][3].with_suffix(".old.png").unlink(missing_ok=True)
        if ran.returncode:
            raise ValueError(f"The upscaler stopped: {(ran.stderr or ran.stdout).strip()[-600:]}")
        notes = {line["done"]: line for line in map(json.loads, ran.stdout.splitlines()) if "done" in line}
    files, pairs = {}, []
    done = [n for n, job in jobs.items() if job[3].is_file()]
    for name in done:
        ending, data, old, path = jobs[name]
        with Image.open(path) as file:
            new = file.convert("RGBA")
        if as_png:
            out = io.BytesIO()
            new.save(out, "PNG")
            files[f"{name}.png"] = out.getvalue()
        elif ending == "plt":
            _, numbers, seen = read_plt(data)
            files[f"{name}.plt"] = modelbox.plt(new.convert("L"), larger_numbers(numbers, new.size), seen.resize(new.size, Image.Resampling.NEAREST))
        else:
            files[f"{name}.dds"] = dds(new)  # what is in a hak goes before the game's, also before its .tga
        if len(pairs) < look:
            pairs.append((name, old, new))
    left = [n for n in jobs if n not in done]
    mixed = [n for n in done if notes.get(str(jobs[n][3]), {}).get("share", 1) < 1]
    said = [f"{len(done)} of {len(jobs)} pictures are ready" + (f": {', '.join(f'{n} {o.width} -> {w.width}' for n, o, w in pairs)}" + (" ..." if len(done) > len(pairs) else "") if pairs else "") + "."]
    if large:
        said.append(f"Large enough already: {', '.join(large[:12])}{' ...' if len(large) > 12 else ''}.")
    if plain:
        said.append(f"Only a color, so nothing to sharpen: {', '.join(plain[:12])}{' ...' if len(plain) > 12 else ''}.")
    if mixed:
        said.append(f"The model wanted to invent too much in {', '.join(mixed[:8])}, so these are milder. Look at them.")
    return files, left, said, sheet(pairs) if pairs else None


def sheet(pairs, side=300):
    """Old and new: the whole picture, and a piece of it from near"""
    page = Image.new("RGB", (side * 4, side * len(pairs)), "#20242e")
    for y, (_, old, new) in enumerate(pairs):
        for x, picture in enumerate((old, new)):
            picture = picture.convert("RGB")
            page.paste(picture.resize((side - 4, side - 4), Image.Resampling.LANCZOS), (x * side + 2, y * side + 2))
            box = [round(v * s) for v, s in zip((0.35, 0.35, 0.65, 0.65), picture.size * 2)]
            page.paste(picture.crop(box).resize((side - 4, side - 4), Image.Resampling.BICUBIC), ((x + 2) * side + 2, y * side + 2))
    return page
