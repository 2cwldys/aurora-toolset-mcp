"""What files are, in a short text that a person reads and a program compares: of an area its ground, its buildings and what stands where, of a person what they are and wear, of a model its triangles,
size and pictures, of a table the rows that aren't the game's. A hash would only say that something changed, this says what: "412 triangles, was 398; leather 2 is gone".

    key: fact, fact     what belongs to it stands two spaces further in
    - words             what is told, in this order
    | 12/1 13/0         what counts in its order, line by line and cell by cell

Everything is sorted, and rounded so far that a real change shows and another computer doesn't: in a comparison a number with decimals may differ by one in its last place, degrees by one, #colors by
some steps, and "~100" by a little. Nothing of the game comes into it: names of files, numbers, and words that are ours or the user's. Engine."""
import difflib
import io
import itertools
import json
import math
import re
import struct
import zlib
from collections import Counter
from os.path import commonprefix
from pathlib import Path
from typing import NamedTuple

from nwn import gff, tlk

import dialogs
import footprint
import gamepictures
import gamesounds
import hakbox
import modeltext
import owntext
import palette
import scenes
import terrain
import tilebook
import walk
import wavebox
import whole
from module_check import LISTS, load_gff, without_comments
from terrain import Tileset, buildings, found_file

HERE = Path(__file__).resolve().parent
LONG = 40  # letters: a passage of this length that stands in the game's own texts is the game's
FEW = 12   # so many facts stand in one line, more are parted by the beginning of their names
MANY = 3   # so many files that say the same but for their size are told as one
NUMBERS = re.compile(r"^\s*[-\d.]+(?:\s+[-\d.]+)*$")
STEPS = 6  # of 255 that a color may differ
# what no digest tells, and why
LEFT_OUT = {".itp": "the palettes of blueprints list only those, and they are told", ".gic": "only the notes of the maker", ".ncs": "the compiled script follows from its code", ".ndb": "only for the debugger"}
FIELDS_LEFT = {"Comment", "Comments", "Mod_ID", "TemplateResRef", "ResRef", "Tile_List", "Mod_Area_list"}  # notes, which say when and by which version it was made; and what the name or other lines say
PLACES = {"X", "Y", "Z", "XPosition", "YPosition", "ZPosition", "Bearing", "XOrientation", "YOrientation"}
BLUEPRINT = {"creature": "utc", "placeable": "utp", "door": "utd", "waypoint": "utw", "sound": "uts", "store": "utm", "trigger": "utt", "encounter": "ute", "item": "uti"}
BY_PLACE = {"SkillList"}  # the first entry is for the first skill
LAYERS = ("skin", "hair", "metal 1", "metal 2", "cloth 1", "cloth 2", "leather 1", "leather 2", "tattoo 1", "tattoo 2")
SIZE = re.compile(r"\d+\.\d\d x \d+\.\d\d x \d+\.\d\d m")
WORDS = (".txt", ".txi", ".mtr", ".shd", ".json", ".xml", ".yml", ".yaml", ".sh", ".env", ".ini", ".cfg", ".md", ".html", ".jui")


def deeper(lines):
    return [f"  {line}" for line in lines]


def quoted(text):
    return json.dumps(str(text), ensure_ascii=False)


def line(key, facts=()):
    return f"{key}: {', '.join(facts)}" if (facts := [*facts]) else str(key)


def checksum(data):
    return f"{zlib.crc32(data):08x}"


def bare(code):
    """The lines of a script without its comments: those say when it was made, too"""
    return [row.rstrip() for row in without_comments(code).replace("\r", "").expandtabs(4).split("\n") if row.strip()]


# ---- telling ---------------------------------------------------------------------------------
class Teller:
    """files: those of the module, for what an object in an area is a copy of. haks: its haks, the first wins. before: {name: bytes} as it was at the beginning, which isn't told"""
    def __init__(self, files=None, haks=(), before=None):
        self.files, self.haks, self.before, self.talk, self.scripts = files or {}, tuple(haks), before or {}, None, {}
        self.find = whole.finder(self.files, self.haks)

    # ---- words and fields ---------------------------------------------------------------
    def own(self, text):
        """A text, but of a passage that stands in the game's own ones only its first words, for that belongs to the game"""
        if len(text) < LONG:
            return text
        if self.talk is None:
            try:
                self.talk = path.read_bytes() if (path := palette.talk_table()) else b""
            except OSError:  # there is no game here
                self.talk = b""

        def told(piece):
            data = piece.strip().encode("cp1252", "replace")
            return f"[{' '.join(piece.split()[:3])} ... {len(data)} letters of the game, {checksum(data)}] " if len(data) >= LONG and data in self.talk else piece
        return "".join(map(told, re.split(r"(?<=[.!?\n])", text))) if self.talk else text

    def value(self, value, name=""):
        """A value in words, "" for one that says nothing"""
        if isinstance(value, gff.CExoLocString):
            own, number = next(iter(value.entries.values()), ""), int(value.strref)
            return quoted(self.own(own)) if own else self.number(number) if number not in (-1, 0xFFFFFFFF) else ""
        if isinstance(value, bytes):
            return checksum(value) if value else ""
        if isinstance(value, float):
            return f"{value:.2f}" if abs(value) >= 0.005 else ""
        if isinstance(value, int):
            return "" if not value else f"x{int(value):06x}" if name.endswith("Color") and value > 255 else "none" if value == 0xFFFFFFFF else str(int(value))
        return "" if not str(value) else str(value) if re.fullmatch(r"[\w.:+/-]+", str(value)) else quoted(self.own(str(value)))

    def number(self, number):
        """The number of a text: one of ours in its first words, for the .tlk tells all of it, one of the game as its number"""
        if number < owntext.FIRST:
            return f"text {number}"
        said = self.own(palette.text_of(number)) or f"no text {number - owntext.FIRST}"
        return quoted(said if len(said) <= LONG else f"{said[:LONG]} ...")

    def struct(self, key, fields, usual=None, leave=(), head=()):
        """The lines of a structure. usual: what isn't worth a word. leave: names of fields that others tell. head: what is told of it first"""
        simple, nested, usual = {}, [], usual or {}
        for name, value in sorted(fields.items()):
            if name in FIELDS_LEFT or name in leave or name in usual and usual[name] == value or name[0] == "x" and fields.get(name[1:]) == value:  # the newest game writes the parts of a body twice
                continue
            if isinstance(value, dict):
                inside = self.struct(name, value, usual.get(name))
                nested += inside if inside != [name] else []
            elif name == "VisTransformList" and (words := self.adjusted(value)):
                head = [*head, *words]
            elif isinstance(value, list):
                nested += self.list(name, value) if value or not usual.get(name) else [f"{name}: empty"]
            elif (words := self.value(value, name)) or name in usual:
                simple[name] = words or "none"
        if len(simple) <= FEW:
            return [line(key, [*head, *(f"{name} {words}" for name, words in simple.items())]), *deeper(nested)]
        return [line(key, head), *deeper([*parted(simple), *nested])]

    def list(self, name, entries):
        if not entries:
            return []
        if name == "VarTable":
            entries = [one for one in entries if not str(one.get("Value", "")).startswith(footprint.SIGN.decode())]  # the module names in there which version made it, and when: no part of what was wished for
            return [line(name, sorted(f"{one.get('Name')} {self.value(one.get('Value', '')) or '0'}" for one in entries))] if entries else []
        if all(len(one) == 1 and not isinstance(next(iter(one.values())), (dict, list)) for one in entries):
            values = [self.value(next(iter(one.values()))) for one in entries]
            return [line(name, [f"{n} is {value}" for n, value in enumerate(values) if value] if name in BY_PLACE else [value or "0" for value in values])]
        numbers = [one.struct_id for one in entries]
        numbers = numbers if len({*numbers}) == len(numbers) > 1 or any(numbers) and len(numbers) == 1 else range(1, len(entries) + 1)
        return [each for n, one in zip(numbers, entries) for each in self.struct(f"{name} {n}", one)]

    def adjusted(self, entries):
        """How large, tilted and moved something stands, in a few words, or [] if its entry isn't just what the toolset writes for that: then each of its fields is told"""
        said = scenes.adjusted({"VisTransformList": entries})
        times, tilt, off = said.get("scale", [1])[0], said.get("tilt"), said.get("off")
        if not entries or self.list("", entries) != self.list("", scenes.sized(tilt or [0] * 3, off or [0] * 3, times)):
            return []
        words = lambda numbers: " ".join(f"{one:.2f}" for one in numbers)
        return [*([f"{times:.2f} times as large"] if times != 1 or not (tilt or off) else []), *([f"tilted {words(tilt)}"] if tilt else []), *([f"moved {words(off)}"] if off else [])]

    def blueprint(self, kind, code):
        """The fields of what an object in an area is a copy of, {} if nobody has it"""
        name = f"{code.lower()}.{BLUEPRINT[kind]}"
        try:
            return load_gff(self.files.get(name) or found_file(name, self.haks)[0])[0]
        except ValueError:
            return {}

    # ---- the kinds of files ----------------------------------------------------------------
    def file(self, name, data):
        """[line] of a file, [] if nothing is to be told"""
        ending = f".{name.rsplit('.', 1)[-1]}".lower()
        if name.lower().removesuffix("palstd.itp") not in (name.lower(), *palette.FILES.values()):
            return self.offered(name, data)
        if ending in LEFT_OUT or footprint.same(self.before.get(name), data):  # that line alone is no result
            return []
        tell = {".are": self.area, ".git": self.things, ".dlg": self.talking, ".2da": self.table, ".nss": self.code, ".mdl": self.model, ".set": self.tileset, ".tlk": self.texts, ".plt": self.layers,
                ".wav": self.sound, ".ssf": self.voice, **dict.fromkeys((".tga", ".dds", ".png", ".jpg", ".jpeg"), self.picture), **dict.fromkeys((".wok", ".pwk", ".dwk"), self.walk_map), **dict.fromkeys(WORDS, self.words)}.get(ending)
        try:
            if tell:
                return tell(name, data)
            if data[4:8] == b"V3.2":
                old = self.before.get(name)
                return self.struct(name, load_gff(data)[0], load_gff(old)[0] if old else None, () if old else ("Tag",) if str(load_gff(data)[0].get("Tag", "")).lower() == name[:-4] else ())
        except (ValueError, KeyError, IndexError, struct.error, OSError) as err:
            return [f"{name}: {len(data)} bytes, {checksum(data)}, can't be read ({type(err).__name__})"]
        return [f"{name}: {len(data)} bytes, {checksum(data)}"]

    def area(self, name, data):
        root = load_gff(data)[0]
        wide, high, tiles = int(root["Width"]), int(root["Height"]), root["Tile_List"]
        out = self.struct(name, root, whole.ARE, ("Name", "Tag", "Tileset", "Width", "Height"), [self.value(root.get("Name")) or '""', f"tileset {root['Tileset']}", f"{wide} x {high} tiles"])
        try:
            stand = buildings(data, tilebook.load(str(root["Tileset"]), self.haks))
            out += deeper(["buildings", *deeper(sorted(f"{one['name']}: at {one['tile'][0]} {one['tile'][1]}, turned {one['turns']}" for one in stand))]) if stand else []
        except ValueError:  # nobody has that tileset
            pass
        cell = lambda tile: f"{int(tile['Tile_ID'])}/{int(tile['Tile_Orientation']) % 4}" + (f"^{int(tile['Tile_Height'])}" if tile.get("Tile_Height") else "")
        rows = lambda say: [f"| {' '.join(say(tiles[y * wide + x]) for x in range(wide))}" for y in reversed(range(high))]
        lit = lambda tile: tuple(int(tile.get(f"Tile_{part}", 0)) for part in ("MainLight1", "MainLight2", "SrcLight1", "SrcLight2"))
        kinds = {light: "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"[n % 52] for n, light in enumerate(sorted({lit(tile) for tile in tiles}))}
        lights = [line("lights", [f"{letter} is {' '.join(map(str, light))}" for light, letter in kinds.items()])]
        return [*out, *deeper(["tiles, north on top: number/turns^height", *deeper(rows(cell)), *lights, *(deeper(rows(lambda tile: kinds[lit(tile)])) if len(kinds) > 1 else [])])]

    def things(self, name, data):
        """What stands in an area, and only what each has for itself"""
        root, out = load_gff(data)[0], []
        for key, kind in LISTS.items():
            for one in root.get(key, []):
                code, usual = str(one.get("TemplateResRef") or one.get("ResRef") or one.get("Tag") or ""), {}
                print_ = whole.as_saved(kind, gff.Struct(0, **its), self.find) if (its := self.blueprint(kind, code)) else {}
                for field, value in one.items():  # what its blueprint says, or the toolset for what an older blueprint doesn't
                    known = print_.get(field, whole.KINDS.get(key, {}).get(field))
                    if known is None and not isinstance(value, (dict, list)) and not self.value(value) or known is not None and (known == value or self.same_list(known, value)):
                        usual[field] = value
                x, y, z = (float(next((one[f] for f in fields if f in one), 0)) for fields in (("XPosition", "X"), ("YPosition", "Y"), ("ZPosition", "Z")))
                turn = math.degrees(float(one["Bearing"]) if "Bearing" in one else math.atan2(-float(one.get("XOrientation", 0)), float(one.get("YOrientation", 1)))) % 360
                looks = [] if kind in ("sound", "trigger", "encounter", "item") else [f"{round(turn) % 360}°"]
                out.append(((kind, code, round(x), round(y)), self.struct(f"{kind} {code}", one, usual, PLACES, [f"at {x:.1f} {y:.1f}", *([f"{z:.1f} up"] if abs(z) >= 0.05 else []), *looks])
                            + deeper(row for field, value in usual.items() if field == "Equip_ItemList" for row in self.worn_otherwise(value))))
        around = self.struct("sounds and music", root.get("AreaProperties", {}), whole.SOUND)
        inside = [*(around if around != ["sounds and music"] else []), *(each for _, lines in sorted(out, key=lambda one: one[0]) for each in lines)]
        return [name, *deeper(inside)] if inside else [f"{name}: empty"]

    def same_list(self, one, other):
        """What somebody carries, by the names of the things: a copy in an area holds them whole, its blueprint only their names"""
        if not (isinstance(one, list) and isinstance(other, list) and len(one) == len(other)):
            return False
        names = lambda rows: [(row.struct_id, str(row.get("EquippedRes") or row.get("InventoryRes") or row.get("TemplateResRef") or "").lower()) for row in rows]
        return all(code for _, code in names(one)) and names(one) == names(other)

    def worn_otherwise(self, things):
        """What a copy wears that has the name of an item and looks other than it: of a crowd each has the same coat in colors of their own"""
        for one in things:
            code = str(one.get("EquippedRes") or one.get("TemplateResRef") or "").lower()
            item = self.blueprint("item", code) if len(one) > 2 else {}
            look = {field: value for field, value in one.items() if re.match(r"(?:ArmorPart_|ModelPart|LocalizedName$)|(?!x).*Color$", field) and self.value(value, field) != self.value(item.get(field, 0), field)} if item else {}
            yield from self.struct(f"wears {code} as", look) if look else ()

    def talking(self, name, data):
        def told(lines, depth):
            for one in lines:
                more = [f"{key} {one[key]}" + "".join(f" {k}={v}" for k, v in sorted(one[f"{key}_values"].items())) for key in ("if", "do") if one[key]] + ([f"quest {one['quest']}"] if one["quest"] else []) + ([f"sound {one['sound']}"] if one["sound"] else [])
                yield f"| {'  ' * depth}{'you: ' if depth % 2 else ''}{self.own(one['text']) or '...'}" + (f" ({', '.join(more)})" if more else "")
                yield from told(one["replies"], depth + 1)
        return [name, *deeper(told(dialogs.lines_in(data), 0))]

    def table(self, name, data):
        """The rows that aren't as in the game's own table"""
        ours = hakbox.Table(data)
        try:
            game = hakbox.read_table(name)[0]
        except ValueError:
            return self.new_table(name, ours)
        out, columns, empty = [], {column: game.columns.index(column) for column in ours.columns if column in game.columns}, 0
        for n, row in enumerate(ours.rows):
            old = game.rows[n] if n < len(game.rows) else None
            told = {column: self.cell(cell) for column, cell in zip(ours.columns, row) if (cell is not None if old is None else cell != (old[columns[column]] if column in columns else None))}
            empty += old is None and not told
            out += self.row(f"row {n}, {'new' if old is None else 'changed'}", told) if told else []
        return [line(name, [f"{len(ours.rows)} rows", *([f"{empty} new ones empty"] if empty else []), *(f"without {column}" for column in game.columns if column not in ours.columns)]), *deeper(out)]

    def new_table(self, name, ours):
        """One that the game doesn't have. Most are begun from one of its own, whose rows aren't told again"""
        most, like, theirs = 0, "", Counter()
        for other in sorted(one for one in terrain.game_files() if one.endswith(".2da") and "_" in name and one.startswith(name.rsplit("_", 1)[0] + "_")):
            table = hakbox.read_table(other)[0]
            if table.columns == ours.columns and (many := sum((Counter(map(tuple, table.rows)) & Counter(map(tuple, ours.rows))).values())) > max(most, len(ours.rows) / 2):
                most, like, theirs = many, other, Counter(map(tuple, table.rows))
        if len(ours.columns) <= 4 and len(ours.rows) > FEW:  # rather a list for each column: what stands where counts
            cells = [[(self.cell(cell) or "none").replace(" ", "_") for cell in column] for column in zip(*ours.rows)]
            return [line(name, [f"{len(ours.rows)} rows", "a new table"]), *deeper(each for column, row in zip(ours.columns, cells) for each in (column, *(f"  | {' '.join(row[n:n + 20])}" for n in range(0, len(row), 20))))]
        out = []
        for n, row in enumerate(ours.rows):
            if theirs[tuple(row)] > 0:
                theirs[tuple(row)] -= 1
            else:
                out += self.row(f"row {n}", {column: self.cell(cell) for column, cell in zip(ours.columns, row) if cell is not None})
        return [line(name, [f"{len(ours.rows)} rows", "a new table", *([f"{most} of them as in {like}"] if like else [])]), *deeper(out)]

    def cell(self, cell):
        return "none" if cell is None else self.number(int(cell)) if re.fullmatch(r"\d{8,9}", cell) and int(cell) >= owntext.FIRST else self.value(cell)

    @staticmethod
    def row(key, told):
        return [line(key, (f"{column} {words}" for column, words in told.items()))] if len(told) <= FEW else [key, *deeper(parted(told))]

    def code(self, name, data):
        """The code of a script without its comments, or which one of ours it is. Of one that is much like one before only what is different"""
        rows = bare(data.decode("cp1252", "replace"))
        for folder in (HERE / "scripts", *sorted(HERE.glob("libraries/*/scripts"))):
            if (ours := folder / name).is_file() and bare(ours.read_bytes().decode("cp1252", "replace")) == rows:
                return [f"{name}: as in {folder.relative_to(HERE).as_posix()}"]
        common = {other: sum((Counter(rows) & Counter(those)).values()) for other, those in self.scripts.items()}
        like = max(common, key=lambda other: (common[other], other), default=None)
        self.scripts[name] = rows
        if like is None or common[like] < max(FEW, len(rows) / 2):
            return [f"{name}: {len(rows)} lines", *deeper(f"| {row}" for row in rows)]
        other = self.scripts[like]
        own = [row for kind, _, _, k, l in difflib.SequenceMatcher(None, other, rows, False).get_opcodes() if kind in ("replace", "insert") for row in rows[k:l]]
        return [line(name, [f"{len(rows)} lines", f"like {like}", f"without {len(other) - (len(rows) - len(own))} of its {len(other)} lines", "and with"]), *deeper(f"| {row}" for row in own)]

    def words(self, name, data):
        rows = [row.rstrip() for row in data.decode("utf-8", "replace").replace("\r", "").split("\n") if row.strip()]
        out = []
        for numbers, those in itertools.groupby(rows, key=lambda row: bool(NUMBERS.match(row))):
            those = [*those]
            if numbers and len(those) > LONG:  # the corners of all letters of a font, say
                out.append(f"| {len(those)} rows of numbers, {zlib.crc32(' '.join(those).encode()):08x}")
            else:
                out += [f"| {self.own(row)}" for row in those]
        return [f"{name}: {len(rows)} lines", *deeper(out)]

    def texts(self, name, data):
        """The texts of a .tlk of ours, by their numbers"""
        every = [str(one) for one in tlk.read(io.BytesIO(data))[0]]
        return [f"{name}: {len(every)} texts", *deeper(f"{n}: {quoted(self.own(text))}" for n, text in enumerate(every) if text.strip() and text != owntext.MARK)]

    def model(self, name, data):
        made = modeltext.read(data)
        ways, meshes = made.ways(), [node for node in made.nodes if node.tables.get("faces") and node.kind != "aabb"]
        many = Counter()
        for node in meshes:
            many[str((node.values.get("bitmap") or ["none"])[0]).lower()] += len(node.tables["faces"])
        kinds = Counter(node.kind for node in made.nodes)
        out = [line("pictures", sorted(f"{picture} {n} triangles" for picture, n in many.items()))] if many else []
        out += [line("besides", [f"{kinds[kind]} {words}" for kind, words in (("light", "lights"), ("emitter", "emitters"), ("aabb", "walk maps"), ("danglymesh", "loose parts"), ("skin", "skins")) if kinds[kind]])]
        if len(made.moves) > FEW:  # whoever moves like the game's people has a hundred, most of the same length
            out += [line(f"movements of {length:.2f} s", sorted(move.name for move in made.moves if round(move.length, 2) == length)) for length in sorted({round(move.length, 2) for move in made.moves})]
        else:
            out += [line("movements", sorted(f"{move.name} {move.length:.2f} s" for move in made.moves))] if made.moves else []
        head = [f"{sum(many.values())} triangles", *([size(ways[node](tuple(float(v) for v in spot[:3])) for node in meshes for spot in node.tables["verts"])] if meshes else []),
                *([f"moves like {made.over.lower()}"] if made.over.lower() != "null" else [])]
        return [line(name, head), *deeper(one for one in out if one != "besides")]

    def walk_map(self, name, data):
        faces = walk.triangles(data.decode("latin1"))
        kinds = Counter(int(kind) for _, kind in faces)
        return [line(name, [f"{len(faces)} triangles", *([size(spot for corners, _ in faces for spot in corners)] if faces else []), *(f"ground {kind} {n} triangles" for kind, n in sorted(kinds.items()))])]

    def tileset(self, name, data):
        made = Tileset(data)
        out = [line("terrains", sorted(made.terrains)), line("crossers", sorted(made.crossers)), line("buildings", [f"{one['name']} {one['columns']} x {one['rows']}" for one in made.groups])]
        return [line(name, [f"{len(made.tiles)} tiles", "inside" if made.interior else "outside", f"step {made.step:.2f}"]), *deeper(one for one in out if ":" in one)]

    def offered(self, name, data):
        """The palette of a tileset: what the toolset shows to build with. A name from the texts of the game is only counted"""
        folders = {}

        def look(rows, path):
            for row in rows:
                own = palette.plain(row.get("NAME", ""))
                if "RESREF" in row:
                    folders.setdefault(" > ".join(path), []).append(own)
                look(row.get("LIST", []), [*path, own or palette.text_of(int(row.get("STRREF", 0xFFFFFFFF)))])
        look(load_gff(data)[0].get("MAIN", []), [])
        return [line(name), *deeper(line(folder or "in no folder", [*sorted(filter(None, its)), *([f"{its.count('')} of the game"] if "" in its else [])]) for folder, its in sorted(folders.items()))]

    def picture(self, name, data):
        return seen(name, gamepictures.read_picture(data, f".{name.rsplit('.', 1)[-1].lower()}"))

    def layers(self, name, data):
        """A picture that is dyed: how much of it each color takes"""
        wide, high = struct.unpack_from("<2I", data, 16)
        many = Counter(number for value, number in zip(data[24::2], data[25::2]) if value != 255 or number)
        return [line(name, [f"{wide} x {high}", *(f"{LAYERS[n] if n < len(LAYERS) else n} ~{100 * count / (wide * high):.0f} %" for n, count in sorted(many.items()))])]

    def sound(self, name, data):
        heard = wavebox.read(data)
        loud = wavebox.louder(heard)
        return [line(name, [f"{wavebox.seconds(heard):.2f} s", f"loudest {max(loud):.2f}", wavebox.about(heard).split(", ", 1)[-1]])]

    def voice(self, name, data):
        """What is heard of a creature, and when"""
        there = gamesounds.read_set(data)
        return [line(name, [f"{when} {', '.join(files)}" for when, numbers in gamesounds.KINDS.items() if (files := dict.fromkeys(there[n][0] for n in numbers if there.get(n, ("",))[0]))])]

    # ---- all of them ------------------------------------------------------------------------
    def files_told(self, files):
        """The lines of all these files that are new or changed since the beginning, and what is gone"""
        out = together({name: told for name, data in sorted(files.items()) if (told := self.file(name, data))})
        return out + [f"{name}: gone" for name in sorted(self.before) if name not in files]


def on_page(scene):
    """[line] for a scene of the preview's page: how much there is of everything, who is there, with which movement one sees them, and what the page says about it"""
    things = scene.get("things", ())
    many = Counter((thing.get("is") or ["other thing"])[0] for thing in things)
    later = many.pop("coming", 0)
    return [line(scene["title"], [*(f"{n} {kind}{'s' if n > 1 else ''}" for kind, n in sorted(many.items())), *([f"{later} who will come"] if later else []), *([f"{len(scene['lamps'])} lamps"] if scene.get("lamps") else [])]),
            *(line(f"  {thing.get('name')}", [f"{thing.get('start') or 'still'} at {thing['at'][0]:.1f} {thing['at'][1]:.1f}", f"looks to {thing.get('looks', 0)}°"]) for thing in things if (thing.get("is") or [""])[0] == "creature"),
            *(line(f"  {thing.get('name')}, {thing['comes']}", [f"at {thing['at'][0]:.1f} {thing['at'][1]:.1f}", f"looks to {thing.get('looks', 0)}°"]) for thing in things if thing.get("comes")),
            *([line(f"  {plan['title']}", [*(f"{one['name']} {one['what']}{'' if one.get('picture') else ' without a picture'}" for one in plan["places"] if one.get("what")),
                                             f"nothing in {len([one for one in plan['places'] if not one.get('what')])} other places"])] if (plan := scene.get("plan")) else []),
            *(f"  told of {name}: {words}" for name, words in scene.get("tells", ())), *(f"  told there: {note}" for note in scene.get("notes", ()))]


def together(told):
    """The lines of all files, {name: its lines}. Those of one kind that say the same but for their size are told once: a suit of armor has each part for every body"""
    alike, out = {}, []
    for name, lines in told.items():
        head = lines[0].removeprefix(name)
        alike.setdefault((Path(name).suffix, SIZE.sub("SIZE", head), *lines[1:]), []).append((name, " ".join(SIZE.findall(head))))
    for (_, head, *inside), some in alike.items():
        names = [name for name, _ in some]
        if len(some) < MANY or not told[names[0]][0].startswith(names[0]):
            out += [(name, told[name]) for name in names]
            continue
        first, last = commonprefix(names).rpartition("_"), re.sub(r"^[^_.]*", "", commonprefix([name[::-1] for name in names])[::-1])
        short = [f"{name[len(first[0] + first[1]):len(name) - len(last)]} {size}".strip() for name, size in some]
        facts = [f"{len(some)} files", *(fact for fact in facts_of(head.removeprefix(": ")) if fact != "SIZE")]
        out.append((names[0], [line(f"{names[0]} and its like", facts), *inside, *deeper([line("each", short)])]))
    return [row for _, lines in sorted(out, key=lambda one: one[0]) for row in lines]


def parted(simple):
    """{"BodyPart_Head": "3", ..} -> ["BodyPart: Head 3, ..", "fields: .."]: names with the same beginning stand in one line"""
    stem = lambda name: name.split("_")[0] if "_" in name else re.match(r"[A-Z]?[a-z]+|.*", name)[0]  # RACE and RUNDIST have no such beginning
    many = Counter(map(stem, simple))
    groups = {}
    for name, words in simple.items():
        key = stem(name) if many[stem(name)] > 2 and stem(name) != name else "fields"
        groups.setdefault(key, []).append(f"{name.removeprefix(key).lstrip('_') if key != 'fields' else name} {words}")
    return [line(key, some) for key, some in sorted(groups.items(), key=lambda one: (one[0] != "fields", one[0]))]


def size(spots):
    spots = [*spots]
    return " x ".join(f"{max(spot[k] for spot in spots) - min(spot[k] for spot in spots):.2f}" for k in range(3)) + " m"


def seen(name, image):
    """The lines of a picture: how large it is, how much of it is see-through, and the mean colors of 4 x 4 fields"""
    from PIL import Image
    image = image.convert("RGBA")
    small = image.resize((4, 4), Image.Resampling.BOX)
    clear = 100 - 100 * sum(image.getchannel("A").resize((16, 16), Image.Resampling.BOX).tobytes()) / 256 / 255
    dots = [small.getpixel((x, y)) for y in range(4) for x in range(4)]
    return [line(name, [f"{image.width} x {image.height}", *([f"~{clear:.0f} % see-through"] if clear >= 1 else [])]), *deeper(f"| {' '.join('#%02x%02x%02x' % dot[:3] for dot in dots[4 * y:4 * y + 4])}" for y in range(4))]


# ---- comparing ---------------------------------------------------------------------------------
class Line(NamedTuple):
    mark: str      # "", "-" or "|"
    key: str       # or all of its words, behind a mark
    facts: tuple
    inside: list


def facts_of(text):
    """The facts of a line. A comma in quotes or brackets parts nothing"""
    return tuple(one.strip() for one in re.findall(r'(?:"(?:[^"\\]|\\.)*"|\[[^\]]*\]|\([^)]*\)|[^,]|,(?! ))+', text) if one.strip())


def read(text):
    """[Line] of a digest"""
    top = Line("", "", (), [])
    stack = [(-1, top)]
    for row in text.splitlines():
        if not row.strip():
            continue
        deep = len(row) - len(row.lstrip(" "))
        words = row.strip() if row.lstrip()[0] != "|" else row.lstrip()
        while stack[-1][0] >= deep:
            stack.pop()
        if words[0] in "-|" and words[1:2] in (" ", ""):
            new = Line(words[0], words[2:], (), [])
        else:
            key, _, facts = words.partition(": ")
            new = Line("", key, facts_of(facts), [])
        stack[-1][1].inside.append(new)
        stack.append((deep, new))
    return top.inside


PART = re.compile(r"#[0-9a-f]{6}\b|~?(?<![\w.])-?\d+(?:\.\d+)?°?|[^\s\d#~-]+|\d+|\S")


def alike(one, other):
    """Whether two parts of a line say the same"""
    if one == other:
        return True
    if one[0] == other[0] == "#" and len(one) == len(other) == 7:
        return all(abs(int(one[k:k + 2], 16) - int(other[k:k + 2], 16)) <= STEPS for k in (1, 3, 5))
    a, b = (re.fullmatch(r"(~?)(-?\d+)(\.\d+)?(°?)", part) for part in (one, other))
    if not a or not b or a[1] != b[1] or a[4] != b[4] or len(a[3] or "") != len(b[3] or ""):
        return False
    first, second = (float(part.strip("~°")) for part in (one, other))
    away = abs(first - second)
    if a[4]:
        return min(away % 360, -away % 360) <= 1
    return away <= max(1, 0.03 * max(abs(first), abs(second))) if a[1] else bool(a[3]) and away <= 1.01 * 10 ** (1 - len(a[3]))


def same(one, other):
    """Whether two facts or sentences say the same: numbers may be off by a rounding"""
    if one == other:
        return True
    a, b = PART.findall(one), PART.findall(other)
    return len(a) == len(b) and all(map(alike, a, b))


def was(new, old):
    """"412 triangles, was 398": of the old one only what is different"""
    a, b = new.split(" "), old.split(" ")
    if len(a) == len(b) and '"' not in new + old:
        other = [k for k in range(len(a)) if not same(a[k], b[k])]
        return f"{new}, was {' '.join(b[k] for k in other)}"
    begin = 0
    while begin < min(len(a), len(b)) - 1 and a[begin] == b[begin]:
        begin += 1
    return f"{new}, was {' '.join(b[begin:])}"


def paired(old, new, fits):
    """Pairs what fits best, the first test before the second -> ([(old, new)], [old that are left], [new that are left])"""
    old, new, pairs = [*old], [*new], []
    for test in fits:
        for one in [*new]:
            hit = next((other for other in old if test(other, one)), None)
            if hit is not None:
                pairs.append((hit, one))
                old = [other for other in old if other is not hit]
                new = [other for other in new if other is not one]
    return pairs, old, new


def facts_differ(old, new):
    """["Str 14, was 10", "leather 2 is gone"]"""
    bones = lambda fact: re.sub(r"#[0-9a-f]{6}|\d+(?:\.\d+)?", "0", re.sub(r'"(?:[^"\\]|\\.)*"', '""', fact))
    word = lambda fact: fact.split(" ")[0]
    number = lambda fact: re.findall(r"\d+", fact)[:1]
    _, left, more = paired(old, new, (same,))
    pairs, gone, fresh = paired(left, more, (lambda a, b: bones(a) == bones(b) and number(a) == number(b), lambda a, b: bones(a) == bones(b) and not re.fullmatch(r"-?0", bones(a)), lambda a, b: " " in a and word(a) == word(b)))
    place = {id(fact): n for n, fact in enumerate(new)}
    return [*(was(b, a) for a, b in sorted(pairs, key=lambda pair: place.get(id(pair[1]), 0))), *(f"{fact} is gone" for fact in gone), *(f"{fact} is new" for fact in fresh)]


def told_short(one, most=5):
    """A line that is there only once, for "is new" and "is gone". A mere title tells the first of what stands below it"""
    facts = one.facts or [cut(line(below.key, below.facts)) for below in one.inside[:1]]
    return line(one.key, facts[:most]) + (" ..." if len(facts) > most else "")


def pieces(old, new):
    """Where two sentences differ, with the words around it"""
    a, b = old.split(" "), new.split(" ")
    out = []
    for kind, i, j, k, l in difflib.SequenceMatcher(None, a, b, False).get_opcodes():
        if kind == "equal" or j - i == l - k and all(map(same, a[i:j], b[k:l])):
            continue
        around = lambda row, start, end: " ".join(row[max(0, start - 2):end + 2])
        out.append(f"\"{around(b, k, l)}\", was \"{around(a, i, j)}\"")
    return out


def rows_differ(old, new):
    """What is told in an order, or counts in it: [Line] of the same mark"""
    a, b = [one.key for one in old], [one.key for one in new]
    if len(a) == len(b) and all(map(same, a, b)):
        return []
    cells = [(x.split(), y.split()) for x, y in zip(a, b)]
    if old and new and old[0].mark == "|" and len(a) == len(b) and all(len(x) == len(y) for x, y in cells) and all(re.fullmatch(r"\d+/\d+\S*|[a-zA-Z]|#\w{6}", cell) for x, y in cells for cell in (*x, *y)):
        other = [(n, k, x[k], y[k]) for n, (x, y) in enumerate(cells) for k in range(len(x)) if not same(x[k], y[k])]
        return [f"{len(other)} of {sum(len(x) for x, _ in cells)} differ: " + ", ".join(f"{now}, was {before}, in row {n + 1} place {k + 1}" for n, k, before, now in other[:4]) + (" ..." if len(other) > 4 else "")]
    out, known = [], []
    for one in a:  # equal but for a rounding counts as equal
        known.append(next((other for other in b if same(one, other)), one))
    for kind, i, j, k, l in difflib.SequenceMatcher(None, known, b, False).get_opcodes():
        if kind == "equal":
            continue
        pairs, gone, fresh = paired(a[i:j], b[k:l], (lambda x, y: difflib.SequenceMatcher(None, x.split(), y.split(), False).ratio() > 0.5,))
        for before, now in pairs:
            out += pieces(before, now)
        out += [f"gone: {cut(one)}" for one in gone] + [f"new: {cut(one)}" for one in fresh]
    return out


def cut(text, most=160):
    return text.strip() if len(text) <= most else f"{text.strip()[:most]} ..."


def compare(old, new):
    """[what differs between two digests, each with its place in front], [] if they say the same"""
    out = []

    def look(before, now, where):
        for mark in "-|":
            a, b = ([one for one in lines if one.mark == mark] for lines in (before, now))
            out.extend((where, one) for one in rows_differ(a, b))
        a, b = ([one for one in lines if not one.mark] for lines in (before, now))
        near = lambda x, y: sum(any(same(p, q) for q in y.facts) for p in x.facts) * 2 >= max(len(x.facts), len(y.facts))
        pairs, gone, fresh = paired(a, b, (lambda x, y: x.key == y.key and len(x.facts) == len(y.facts) and all(map(same, x.facts, y.facts)) and len(x.inside) == len(y.inside), lambda x, y: x.key == y.key and near(x, y),
                                           lambda x, y: x.key == y.key))
        for x, y in pairs:
            here = [*where, y.key]
            if words := facts_differ(x.facts, y.facts):
                out.append((here, "; ".join(words)))
            look(x.inside, y.inside, here)
        out.extend((where, f"{told_short(one)} is gone") for one in gone)
        out.extend((where, f"{told_short(one)} is new") for one in fresh)
    look(read(old), read(new), [])
    return [f"{' > '.join(where)}: {words}" if where else words for where, words in out]
