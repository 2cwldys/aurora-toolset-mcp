"""New monsters: a model from Blender on the bones of a creature of the game, whose movements it takes over"""
import io
import math
import re
import struct
from collections import defaultdict

from nwn.gff import CExoLocString

import allowed
import gamesounds
import glb
import modelbook
import modelbox
import moves
import skeletons
from modelbox import FACING, game
from shelf import bench

UNSEEN = (0x17, 0x19, 0x1F)  # under the part of a portrait that the game shows: ours is known by that
LONG = ("WALKDIST", "RUNDIST", "PERSPACE", "CREPERSPACE", "HEIGHT", "HITDIST", "PREFATCKDIST")  # what grows with the creature in appearance.2da
# {what somebody may wish for: the creature of the game that is built like it}, for words that no creature of the game has in its name, or too many. One more is one more entry
BUILDS = {"serpent": "Snake_Cobra", "viper": "Snake_Cobra", "lizard": "Lizardfolk_A", "gremlin": "Goblin_A", "hound": "Dog_Hell_Hound", "fox": "Dog", "jackal": "Dog", "hyena": "Dog_Wolf", "tiger": "Cat_Cat_Dire",
          "horse": "Horse_Walnut", "pony": "Horse_Walnut", "unicorn": "Horse_Walnut", "elk": "Deer_Stag", "goat": "Deer", "sheep": "Deer", "bull": "Ox", "buffalo": "Ox", "pig": "Boar", "hog": "Boar", "owlbear": "Bear_Brown",
          "eagle": "Falcon", "hawk": "Falcon", "crow": "Raven", "wyrm": "Dragon_Red", "drake": "Wyvern_Adult", "griffon": "Manticore", "demon": "Balor", "fiend": "Vrock", "golem": "Golem_Stone", "colossus": "Golem_Stone",
          "statue": "Golem_Stone", "treant": "Golem_Stone", "automaton": "Golem_Iron", "yeti": "Troll", "ape": "Umberhulk", "gorilla": "Umberhulk", "cyclops": "Giant_Hill", "brute": "Ogre", "ghost": "Spectre", "spirit": "Spectre",
          "phantom": "Spectre", "scarab": "Beetle_Stag", "insect": "Beetle_Stag", "tarantula": "Spider_Giant", "crab": "Spider_Giant", "scorpion": "Stinger", "faun": "Satyr", "pixie": "Fairy", "sprite": "Fairy", "slime": "Gray_Ooze",
          "jelly": "Gray_Ooze", "flayer": "Mindflayer", "mimic": "animated_chest", "werebear": "Werewolf"}


def moved_by(spots, bones, near=6):
    """For each new corner {bone: how much}: as the nearest corners of the creature move"""
    skin, seen = defaultdict(list), set()
    size = 0.0
    for bone in bones:
        for spot, weights in zip(bone.spots, bone.weights):
            if (key := (tuple(round(v, 3) for v in spot), *sorted(weights.items()))) not in seen:
                seen.add(key)
                size = max(size, *map(abs, spot))
    step = max(size / 20, 0.01)
    cell = lambda spot: tuple(math.floor(v / step) for v in spot)
    for spot, *weights in seen:
        skin[cell(spot)].append((spot, weights))
    ready, out = {}, []
    for spot in spots:
        key = tuple(round(v, 4) for v in spot)
        if key not in ready:
            a, b, c = cell(spot)
            found, wide = [], 0
            while wide < 60:
                ring = [p for i in range(-wide, wide + 1) for j in range(-wide, wide + 1) for k in range(-wide, wide + 1) if max(abs(i), abs(j), abs(k)) == wide
                        for p in skin.get((a + i, b + j, c + k), ())]
                found += [(math.dist(spot, p), w) for p, w in ring]
                if len(found) >= near and sorted(found, key=lambda f: f[0])[near - 1][0] <= wide * step:  # nothing nearer can come
                    break
                wide += 1
            found, total = sorted(found, key=lambda f: f[0])[:near], defaultdict(float)
            first = found[0][0]
            for far, weights in found:
                for name, much in weights:
                    total[name] += much / (far + 0.15 * first + 0.003) ** 2
            ready[key] = four(total)
        out.append(ready[key])
    return out


def four(weights):
    """The four strongest, together 1"""
    best = sorted(weights.items(), key=lambda w: -w[1])[:4]
    whole = sum(w for _, w in best)
    best = [(n, w / whole) for n, w in best if w / whole > 0.03]
    whole = sum(w for _, w in best)
    return {n: w / whole for n, w in best}


def repainted(material, wish):
    """A picture of the donor in other colors, or another picture in its place. wish: a file, or a color such as #3050a0"""
    from PIL import Image, ImageOps
    if re.fullmatch(r"#[0-9a-fA-F]{6}", wish.strip()):
        old = material.picture or Image.new("RGBA", (16, 16), (150, 150, 150, 255))
        color = tuple(int(wish.strip()[n:n + 2], 16) for n in (1, 3, 5))
        new = ImageOps.colorize(ImageOps.autocontrast(old.convert("L"), 1), (0, 0, 0), tuple(255 - (255 - c) // 3 for c in color), color).convert("RGBA")
        new.putalpha(old.getchannel("A"))
    elif allowed.file(wish):
        new = Image.open(allowed.opened(wish)).convert("RGBA")
    else:
        raise ValueError(f"{wish!r} is no picture and no color such as #3050a0")
    return glb.Material(material.name, (1, 1, 1, 1), new, False)


def donor(bones, textures):
    """The creature itself as [Part] with its bones, in the game's directions, with other pictures on it"""
    parts, known = skeletons.as_parts(bones), {}
    wishes = {k.lower(): v for k, v in (textures or {}).items()}
    names = list(dict.fromkeys(p.material.name for p in parts))
    if strange := [k for k in wishes if k not in (*names, "all")]:
        raise ValueError(f"It has no picture {', '.join(strange)}. Its pictures: {', '.join(names)}; or all")
    for part, bone in zip(parts, (b for b in bones if b.faces)):
        name = part.material.name
        if name not in known:
            known[name] = repainted(part.material, wish) if (wish := wishes.get(name) or wishes.get("all")) else part.material
        part.material, part.links = known[name], bone.weights
    return [p.moved(FACING, FACING) for p in parts], names


def movements(base, bones, wanted, path, code, size):
    """{the game's name: Move} that are new. wanted {"walk": {...}}: the donor's, changed; in the file: animations of the bone_ empties from Blender"""
    out, said = {}, []
    drawn = moves.of_file(path, bones) if path else {}
    for name, spec in [*drawn.items(), *(wanted or {}).items()]:
        targets = moves.NAMES.get(name.lower().strip()) or ((name.lower().strip(),))
        old = moves.of_donor(base, set(targets))
        if not old and (short := re.sub(r"[._ ]?\d+$", "", name.lower().strip())) in moves.NAMES:  # Blender adds .001 to a name it has already
            old = moves.of_donor(base, set(moves.NAMES[short]))
        if not old:
            raise ValueError(f"No movement {name!r}. There are: {', '.join(n for n, all_of in moves.NAMES.items() if any(a in moves.of_donor(base) for a in all_of))}, or the game's own names: {', '.join(sorted(moves.of_donor(base)))}")
        for target, before in old.items():
            if isinstance(spec, moves.Move):
                pace = spec.long / before.long if before.long else 1
                rest = [{b: [(t * pace, v) for t, v in keys] for b, keys in kept.items()} for kept in (before.turns, before.places)]  # what was not keyframed
                out[target] = moves.Move(target, spec.long, before.blend, {**rest[0], **spec.turns}, {**rest[1], **spec.places}, [(t * pace, e) for t, e in before.events])
            else:
                out[target] = moves.changed(before, bones, spec)
            said += moves.fit(out[target], before)
        said.append(f"{name} ({', '.join(old)})")
    return out, said


def alike(title, about, table):
    """(The creature of the game whose bones fit a new one, what to say about it), from its name, else from its description"""
    every = skeletons.looks(table)
    near = next((some for wish in (title, about) if wish and (some := modelbook.creature(wish, every, BUILDS))), [])
    if not near:
        raise ValueError(f"No creature of the game is called like {title!r}, so nothing was made. Say which one it is built like: moves_like=\"Troll\" (two legs, long arms), \"Dog_Wolf\" (four legs), "
                         "\"Spider_Giant\", \"Snake_Cobra\", \"Dragon_Red\" or another one")
    return str(near[0][0]), f"{near[0][1]} is the creature of the game that comes nearest to it." + (f" Also near: {', '.join(label for _, label, _ in near[1:5])}." if near[1:] else "") + " Another one: moves_like."


def monster(code, title, path, like, size=1.0, about=None, cells=None, tables=None, blueprint=None, textures=None, wanted=None, sounds=None, anim=None, repair=True, was=None, face=b""):
    """anim: a .glb with movements from Blender, else they are looked for in path. path: a .glb, or None for the body of the creature itself. was: the fields of the blueprint that has this name already, face: its portrait. -> ({file: bytes}, [what to say], [parts], its portrait, a picture of its new movements)"""
    code = modelbox.short(code, 11)  # po_CODE_h is a file, too
    if not 0.2 <= size <= 5:
        raise ValueError("size is 0.2 to 5: how many times as large as it was modeled")
    table = tables("appearance")
    like, chosen = (like, "") if str(like or "").strip() else alike(title, about, table)
    row = skeletons.found(table, like)
    label, base = skeletons.looks(table)[row]
    bones, over, scale = skeletons.skeleton(base)
    names = {b.name for b in bones}
    if path and textures:
        raise ValueError("textures repaint the creature itself. A model of your own has its pictures from Blender")
    if path:
        whole, said = modelbox.sized(*modelbox.pieces_of(path, repair, ("base_", "bone_"), below=True))
        whole = [p.moved(FACING, FACING) for p in whole]
    else:
        whole, names_of = donor(bones, textures)
        said = [f"The body of {label} itself. Its pictures: {', '.join(names_of)}." + (" Its flames, lights and smoke are left out." if effects(base) else "")]
    said += [chosen] if chosen else []
    skin = [spot for b in bones for spot in b.spots]
    if not skin:
        raise ValueError(f"{label} has no body to take the movements from")
    for part in whole if path else ():
        start = re.sub(r"\.\d+$", "", part.name.lower())
        fixed = next((n for n in sorted(names, key=len, reverse=True) if start == n or start.startswith(n) and not start[len(n)].isalnum()), None)
        part.links = [{fixed: 1.0}] * len(part.spots) if fixed else moved_by(part.spots, bones)
    tall, usual = (high[2] for _, high in (glb.box(whole), (None, [max(p[i] for p in skin) for i in range(3)])))
    if not 0.7 < tall / usual < 1.45:
        said.append(f"CHECK: it is {tall:.2f} m tall and {label} {usual:.2f} m. Its bones are then in the wrong places: model it around model_for_blender({label!r}), and use size to make it larger.")
    root = bones[0].name
    for part in whole:
        part.links = [{code if n == root else n: w for n, w in links.items()} for links in part.links]
    grown = [p.moved(lambda q: tuple(v * size for v in q)) for p in modelbox.together(whole)]
    pictures, files = modelbox.pictures(grown, code)
    nodes = []
    for bone in bones[1:]:
        x, y, z, w = bone.turn
        long = math.sqrt(x * x + y * y + z * z)
        turn = (x / long, y / long, z / long, 2 * math.atan2(long, w)) if long > 1e-7 else (0, 0, 0, 0)
        nodes.append(f"node dummy {bone.name}\n  parent {code if bone.above.name == root else bone.above.name}\n  position " + " ".join(f"{v * size:.5f}" for v in bone.here)
                     + "\n  orientation " + " ".join(f"{v:.6f}" for v in turn) + "\nendnode")
    for n, (part, picture) in enumerate(zip(grown, pictures)):
        nodes += flesh(part, n, picture, code, bones, size)
    new, told = movements(base, bones, wanted, anim or path, code, size)
    files[f"{code}.mdl"] = modelbox.model(code, nodes, over=over, scale=scale * size, moves=[moves.as_text(move, bones, code, size) for move in new.values()])
    many, own = moves.compatible(files[f"{code}.mdl"].decode("ascii"), code, bones, base, size)
    said.append(f"Compatible: the same {len(bones)} bones as {label}, all {many} movements there" + (f", {own} of them its own." if own else "."))
    if told:
        said.append(f"Its own movements: {'; '.join(told)}. All others are those of {label}.")
    old, strides = dict(zip(table.columns, table.rows[row])), {}
    for name, move in new.items():
        checks, stride = moves.judged(bones, move, moves.of_donor(base)[name], tall)
        said += checks
        if stride and (column := {"cwalk": "WALKDIST", "walk": "WALKDIST", "crun": "RUNDIST", "run": "RUNDIST"}.get(name)):
            strides[column] = stride
    grows = {c: f"{float(old[c]) * size * strides.get(c, 1):.3f}" for c in LONG if (size != 1 or c in strides) and re.fullmatch(r"[\d.]+", old.get(c) or "")}
    said += [f"{c} is {grows[c]} m: so far its feet push back in one round, or it would slide over the ground." for c in strides if c in grows]
    number = modelbox.put_row(table, "RACE", code, {**old, **grows, "LABEL": title.replace('"', "'").replace(" ", "_"), "STRING_REF": None, "NAME": code, "RACE": code,
                                                    "ENVMAP": None, "PORTRAIT": f"po_{code}_", **(cells or {})})
    files["appearance.2da"] = table.data()
    head = [p for part in grown if part.links for f in part.faces for p, l in ((part.spots[c], part.links[c]) for c in f)
            if any(re.search("head|face|jaw|skull|neck", n) and w > 0.5 for n, w in l.items())]
    shown, painting = portraits(code, [p.moved(FACING, FACING) for p in grown], [FACING(p) for p in head])
    was = was if was and int(was.get("Appearance_Type", -1)) == number else None  # somebody else of that name isn't the one who is made once more
    if was and (theirs := painted(face)):
        shown, painting = {}, theirs
        said.append("Its portrait stays: somebody gave it one of its own.")
    files |= shown
    portrait = tables("portraits")
    files_row = modelbox.put_row(portrait, "BaseResRef", f"{code}_", {"BaseResRef": f"{code}_", "Sex": 4, "Race": old.get("RACIALTYPE"), "Plot": 0})
    files["portraits.2da"] = portrait.data()
    plain = blueprint or skeletons.blueprints().get(row) or "nw_ogre01"
    values = {"Appearance_Type": number, **({} if was else {"PortraitId": files_row})}
    if sounds:
        voice, values["SoundSetFile"], told = gamesounds.of_creature(code, title, plain, dict(sounds), size, tables("soundset"))
        files |= voice
        said.append(told)
    files[f"{code}.utc"] = modelbox.blueprint("utc", code, title, values, plain, "FirstName", about, was, {"LastName": CExoLocString(0xFFFFFFFF, {})})
    said += [f"It moves like {label} ({len(bones)} bones), appearance.2da row {number}" + (f", {size:g} times as large as modeled: {tall * size:.2f} m." if size != 1 else "."),
             f"Blueprint {code}: " + ("all but its look and its name stays as it was, also abilities, attacks and hit points" if was else f"abilities, attacks and hit points are those of {plain}") + ". Change them with edit_blueprint."]
    film = moves.film(whole, bones, new, {code: bones[0].name}, FACING) if new and not bench.hurried() else None
    return files, said, [p.moved(FACING, FACING) for p in grown], painting, film


def effects(base):
    """Whether a model has flames, lights or the like"""
    data = game()[f"{base}.mdl"]
    if data[:4] != b"\0\0\0\0":
        return bool(re.search(rb"(?mi)^\s*node\s+(emitter|light)\s", data))
    u32 = lambda at: struct.unpack_from("<I", data, 12 + at)[0]

    def there(node):
        return bool(u32(node + 108) & 6) or any(there(u32(u32(node + 72) + 4 * n)) for n in range(u32(node + 76)))
    return there(u32(72))


def flesh(part, number, picture, code, bones, size):
    """The nodes of one material: what moves with one bone as a hard piece of it, the rest as a skin. A skin has no shadow in this game, so hard
    pieces that nobody sees throw it."""
    by_name, hard, soft = {code if b is bones[0] else b.name: b for b in bones}, defaultdict(list), defaultdict(list)
    for face in part.faces:
        links = [part.links[c] for c in face]
        together = defaultdict(float)
        for link in links:
            for name, much in link.items():
                together[name] += much
        (hard if len(together) == 1 else soft)[max(together, key=together.get)].append(face)

    def piece(faces, name=None):
        used = {c: n for n, c in enumerate(dict.fromkeys(c for f in faces for c in f))}
        new = glb.Part(part.material, [part.spots[c] for c in used], [part.normals[c] for c in used], [part.laid[c] for c in used], [tuple(used[c] for c in f) for f in faces])
        if name is None:
            new.links = [part.links[c] for c in used]
            return new
        start = by_name[name].inside((0, 0, 0), size)
        return new.moved(lambda p: by_name[name].inside(p, size), lambda v: tuple(a - b for a, b in zip(by_name[name].inside(v, size), start)))
    nodes = [modelbox.mesh(piece(faces, name), f"{code}_h{number}_{n}", name, picture) for n, (name, faces) in enumerate(hard.items())]
    if soft:
        nodes.append(modelbox.mesh(piece([f for faces in soft.values() for f in faces]), f"{code}_s{number}", code, picture))
        nodes += [modelbox.mesh(piece(faces, name), f"{code}_d{number}_{n}", name, picture, seen=False) for n, (name, faces) in enumerate(soft.items())]
    return nodes


def painted(data):
    """The portrait in this file as the answer shows it, if somebody else made it than we, or None"""
    from PIL import Image
    page = Image.open(io.BytesIO(data)).convert("RGB") if data else None
    return page.crop((0, 0, page.width, page.height * 25 // 32)).resize((64, 100)).convert("RGBA") if page and page.getpixel((0, page.height - 1)) != UNSEEN else None


def portraits(code, parts, head):
    """Its picture in the five sizes of the game -> ({file: bytes}, the middle one)"""
    from PIL import Image
    view, files = glb.angle(28, 8), {}
    if head:
        seen = [view(p) for p in head]
        (left, right), (low, high) = ((min(p[i] for p in seen), max(p[i] for p in seen)) for i in range(2))
        middle, wide = ((left + right) / 2, (low + high) / 2), max(right - left, (high - low) * 0.625) * 1.35
        tall = wide * 1.6
        frame = middle[0] - wide / 2, middle[0] + wide / 2, middle[1] - tall * 0.6, middle[1] + tall * 0.4
    else:
        frame = None
    page = Image.new("RGB", (256, 512), UNSEEN)
    page.paste(glb.draw(parts, (256, 400), view, margin=0.0 if frame else 0.05, back="#2b2f3a", frame=frame), (0, 0))
    for letter, width in zip("hlmst", (256, 128, 64, 32, 16)):
        files[f"po_{code}_{letter}.tga"] = modelbox.tga(page.resize((width, width * 2), Image.Resampling.LANCZOS))
    return files, page.crop((0, 0, 256, 400)).resize((64, 100)).convert("RGBA")
