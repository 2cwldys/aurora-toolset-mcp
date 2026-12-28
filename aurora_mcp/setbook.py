"""A tileset file (.set) as five tables: its tiles, its groups, its grounds, the rules of its brushes and what counts for all of it. A window shows them like any other table, an agent reads and changes them with the
same words, and what nobody touched stays in the file letter for letter. Engine."""
import io
import re

from nwn import gff
from nwn.types import FileMagic

import colortext
import gfftree
import hakbox
import palette
import tablebook
import tilebook
from module_check import load_gff
from terrain import found_file

ASKED = re.compile(r"(?:tileset )?(\w{1,16})(?:\.set)?(?: (tiles|groups|grounds|rules|general))?", re.I)
PARTS = {"tiles": "Each tile: its model, what lies at its four corners and what runs over its four edges. Areas name tiles by their number, so none can go",
         "groups": "What is placed as one piece: houses, bridges, wells. Its tiles are told row by row, beginning in the south west",
         "grounds": "What one paints with: grounds such as grass and water, and crossers such as roads and walls",
         "rules": "What a brush changes beside the spot on which one paints, so that the ground still fits",
         "general": "What counts for the whole tileset: its name, its edge, its heights and its grass"}
SIDES, EDGES = ("TopLeft", "TopRight", "BottomLeft", "BottomRight"), ("Top", "Right", "Bottom", "Left")
MEANS = {
    "tiles": {"Model": "the model of the tile, 10 by 10 meters", "WalkMesh": "stays as it is: the game takes the .wok that is called like the model", **{side: f"the ground at this corner, {where}" for side, where in zip(SIDES, ("north west", "north east", "south west", "south east"))},
              **{f"{side}Height": "how many steps up that corner is" for side in SIDES}, **{side: f"the crosser that leaves over the {where} edge, or nothing" for side, where in zip(EDGES, ("north", "east", "south", "west"))},
              "Doors": "where doors hang: x, y, z in meters from the middle, the angle, and the kind, 0 for one of the usual doors. Several with a semicolon", "PathNode": "how creatures get through, a letter: A is open all around",
              "Orientation": "by how many degrees that letter is turned", "ImageMap2D": "the picture for the map", "Sounds": "no longer used", "VisibilityNode": "how far one can see through, a letter", "VisibilityOrientation": "by how many degrees that letter is turned",
              **{f"{kind}Light{n}": f"{words} {n}: 1 if there is one" for kind, words in (("Main", "main light"), ("Source", "small light")) for n in (1, 2)}, **{f"AnimLoop{n}": f"movement {n} of the model runs: 1" for n in (1, 2, 3)}},
    "groups": {"Name": "its name in the file", "StrRef": "the number of the text that people see", "Rows": "tiles from south to north", "Columns": "tiles from west to east", "Tiles": "the numbers of its tiles, row by row from the south west; -1 leaves a spot as it is"},
    "grounds": {"Kind": "terrain covers corners, crosser runs over edges", "Name": "the name that tiles and rules use", "StrRef": "the number of the text that people see"},
    "rules": {"Kind": "primary or secondary: the second ones are asked after the first", "Placed": "what one paints", "Adjacent": "what lies beside it", "Changed": "what that becomes",
              **{f"{one}Height": "its height in steps" for one in ("Placed", "Adjacent", "Changed")}},
    "general": {"Part": "the part of the file", "Setting": "what it is", "Value": "how it is set"}}
ORDER = {"tiles": ("Model", "WalkMesh", *(f"{side}{more}" for side in SIDES for more in ("", "Height")), *EDGES, "Doors", "PathNode", "Orientation", "ImageMap2D"), "groups": tuple(MEANS["groups"]), "grounds": tuple(MEANS["grounds"]),
         "rules": ("Kind", *(f"{one}{more}" for one in ("Placed", "Adjacent", "Changed") for more in ("", "Height")))}  # what stands first, and is there even if no part of a file says it
SETTINGS = {"Interior": "1 for rooms, 0 for the open", "HasHeightTransition": "1 if the ground can be raised", "Transition": "how many meters one step up is", "DisplayName": "the number of the text with its name, -1 if it has none",
            "UnlocalizedName": "its name if there is no such number", "Border": "what lies around an area", "Default": "what a new area is full of", "Floor": "what stands for bare floor", "EnvMap": "the picture that mirrors in it", "SelectorHeight": "how high the frame of the mouse is",
            "Grass": "1 if grass grows", "Density": "how thick the grass is", "Height": "how high the grass is, in meters"}
KINDS = {"terrain": ("TERRAIN TYPES", "TERRAIN"), "crosser": ("CROSSER TYPES", "CROSSER"), "primary": ("PRIMARY RULES", "PRIMARY RULE"), "secondary": ("SECONDARY RULES", "SECONDARY RULE")}
OWN = {"tiles": ("TILES", "TILE"), "groups": ("GROUPS", "GROUP")}
NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
MEASURED = re.compile(r"Transition|SelectorHeight|Density|Height|(?:Ambient|Diffuse)(?:Red|Green|Blue)")  # settings that are a number: with a word in one of them nobody can read the file any more


def meant(table):
    """("ttr01", "tiles") if that is a table of a tileset, or None. "ttr01.set" alone is its tiles"""
    hit = ASKED.fullmatch(str(table).strip())
    return (hit[1].lower(), (hit[2] or "tiles").lower()) if hit and (hit[2] or ".set" in str(table).lower()) else None


def sections(data):
    """[[name, its lines]] in the order of the file. The first one is what stands above them. A name is found as terrain.Tileset finds it: what stands behind it is a comment, and gets a line of its own"""
    parts = re.split(r"(?m)^\[(.+)\]([^\n]*)(?:\n|\Z)", (data if isinstance(data, str) else data.decode(colortext.WHOLE)).replace("\r\n", "\n").replace("\r", "\n"))
    return [["", parts[0]], *([name, (f"; {more.strip().lstrip(';# ')}\n" if more.strip() else "") + body] for name, more, body in zip(parts[1::3], parts[2::3], parts[3::3]))]


def joined(parts):
    return "".join(f"[{name}]\n{body}" if name else body for name, body in parts).replace("\n", "\r\n").encode(colortext.WHOLE, "replace")


def entry(name, resref):
    return gff.Struct(0, NAME=gff.CExoString(name), RESREF=gff.ResRef(resref))


def palette_with(data, new, hide):
    """The palette with more buildings, and without some: they stay in the tileset, because areas may have them."""
    root, _ = load_gff(data)
    top = {palette.text_of(int(row.get("STRREF", 0xFFFFFFFF))) or str(row.get("NAME", "")): row for row in root["MAIN"]}

    def prune(rows, path):
        keep = []
        for row in rows:
            name = palette.plain(row.get("NAME", "")) or palette.text_of(int(row.get("STRREF", 0xFFFFFFFF)))
            if "LIST" in row:
                row["LIST"] = gff.List(prune(row["LIST"], [*path, name]))
            if not ("RESREF" in row and (tuple([*path, name]), str(row["RESREF"]).lower()) in hide):
                keep.append(row)
        return keep
    root["MAIN"] = gff.List(prune(root["MAIN"], []))
    top = {palette.text_of(int(row.get("STRREF", 0xFFFFFFFF))) or str(row.get("NAME", "")): row for row in root["MAIN"]}
    for folder, name, resref in new:
        row = top.get(folder)
        if row is None or any("LIST" in below for below in row.get("LIST", [])):  # its features are sorted into folders: these get their own
            used = {int(r.get("ID", 0)) for r in root["MAIN"]}
            row = top.get("Added")
            if row is None:
                row = gff.Struct(0, NAME=gff.CExoString("Added"), ID=gff.Byte(next(n for n in range(3, 255) if n not in used)), LIST=gff.List([]))
                root["MAIN"].append(row)
                top["Added"] = row
        if "LIST" not in row:
            row["LIST"] = gff.List([])
        row["LIST"].append(entry(name, resref))
    out = io.BytesIO()
    gfftree.write(out, root, FileMagic(b"ITP "))
    return out.getvalue()


def leaves(rows):
    """What can be placed in a palette, in the order of tilebook.walked"""
    for row in rows:
        if "RESREF" in row:
            yield row
        yield from leaves(row.get("LIST", ()))


def faces(data):
    """[(its row, what people call it, the model of its first tile or "")] of each group"""
    groups, out = Book(data, "groups"), []
    for one in groups.rows:
        its = dict(zip(groups.columns, one))
        first = next((tile for tile in (its["Tiles"] or "").split() if tile != "-1"), "")
        out.append((its, called(its), next((value.lower() for key, value in groups.body(f"TILE{first}").items() if key.lower() == "model"), "")))
    return out


def gone_along(name, haks, was, now, data):
    """A palette finds a building by the model of its first tile, and has a name of its own for it. was, now: the tileset before and after a change -> (its palette after it, what was done there)"""
    before, after, said = faces(was), faces(now), []
    other = [n for n, (old, new) in enumerate(zip(before, after)) if old[1:] != new[1:]]
    said += [f"people still see \"{new[1]}\", which is the text with the number {new[0]['StrRef']}. Without a StrRef its Name counts" for n, (old, new) in enumerate(zip(before, after)) if n not in other and old[0]["Name"] != new[0]["Name"]]
    if not other:
        return data, said
    tileset, (root, _), places = tilebook.read(name, haks, {f"{name}.set": was, f"{name}palstd.itp": data}), load_gff(data), {}
    rest = [*tileset.entries]
    for row, (path, model) in zip(leaves(root["MAIN"]), tilebook.walked(root["MAIN"], [])):
        if rest and rest[0]["path"] == path and model in {tileset.models.get(tile) for tile in tileset.group_tiles[rest[0]["group"]]}:
            places.setdefault(rest.pop(0)["group"], []).append(row)
    for n in other:
        (_, had, _), (its, title, model) = before[n], after[n]
        if not model:
            said.append(f"LOOK: {title} has no tile any more, so nobody can place it")
        elif n not in places:
            said.append(f"{title} has no entry in the palette, so nothing was changed there")
        else:
            for row in places[n]:
                row["RESREF"] = gff.ResRef(model)
                if title != had:
                    number = its["StrRef"] or ""
                    new = {"STRREF": gff.Dword(int(number))} if number.isdigit() and palette.text_of(int(number)) else {"NAME": gff.CExoString(title)}
                    for key in ("NAME", "STRREF"):
                        row.pop(key, None)
                    row |= new
            said.append(f"its entry in the palette goes along: {title}")
    out = io.BytesIO()
    gfftree.write(out, root, FileMagic(b"ITP "))
    return out.getvalue(), said


def values(body):
    """[(key, value)] of a part, as they are written"""
    return [(key.strip(), value.strip()) for line in body.split("\n") if not line.lstrip().startswith((";", "#")) for key, equals, value in (line.partition("="),) if equals]


class Book:
    """One table of one tileset"""
    def __init__(self, data, part):
        self.parts, self.part = sections(data), part
        self.at = {name.upper(): n for n, (name, _) in enumerate(self.parts)}
        self.rows, self.whose = [], []  # whose: the part of the file, or (its number, key), that a row stands for
        make = {"tiles": self.numbered, "groups": self.numbered, "general": self.general}.get(part, self.of_kinds)
        self.columns = make()

    def body(self, name):
        return dict(values(self.parts[self.at[name]][1])) if name in self.at else {}

    def fields(self, names, first=(), own=lambda name, found: found):
        """The parts of these names as rows. Whatever one of them has is a column"""
        every = [own(name, self.body(name)) for name in names]
        columns = {}
        for one in ({key: "" for key in first}, *every):
            for key in one:
                columns.setdefault(key.lower(), key)
        for name, one in zip(names, every):
            small = {key.lower(): value for key, value in one.items()}
            self.rows.append([small.get(key) or None for key in columns])
            self.whose.append(name)
        return [*columns.values()]

    def many(self, stem):
        return sorted((name for name in self.at if re.fullmatch(rf"{stem}\d+", name)), key=lambda name: int(re.search(r"\d+$", name)[0]))

    def doors(self, tile):
        return "; ".join(", ".join(small.get(key, "0") or "0" for key in ("x", "y", "z", "orientation", "type")) for name in self.many(f"{tile}DOOR") for small in ({key.lower(): value for key, value in self.body(name).items()},))

    def numbered(self):
        _, stem = OWN[self.part]
        names = self.many(stem)
        if gap := next((n for n, name in enumerate(names) if name != f"{stem}{n}"), None):
            raise ValueError(f"This tileset file skips [{stem}{gap}], so its numbers can't be trusted. Nothing was changed.")
        if self.part == "tiles":
            return self.fields(names, ORDER["tiles"], lambda name, found: {**found, "Doors": self.doors(name)})

        def group(_, found):
            tiles = sorted((key for key in found if re.fullmatch(r"tile\d+", key, re.I)), key=lambda key: int(key[4:]))
            return {**{key: value for key, value in found.items() if key not in tiles}, "Tiles": " ".join(found[key] or "-1" for key in tiles)}
        return self.fields(names, ORDER["groups"], group)

    def of_kinds(self):
        kinds = ("terrain", "crosser") if self.part == "grounds" else ("primary", "secondary")
        names = [(kind, name) for kind in kinds for name in self.many(KINDS[kind][1])]
        its = dict((name, kind) for kind, name in names)
        return self.fields([name for _, name in names], ORDER[self.part], lambda name, found: {"Kind": its[name], **found})

    def general(self):
        numbered = re.compile(rf"(?:{'|'.join(stem for _, stem in (*OWN.values(), *KINDS.values()))})\d+(?:DOOR\d+)?|{'|'.join(count for count, _ in (*OWN.values(), *KINDS.values()))}")
        for name, body in self.parts[1:]:
            if not numbered.fullmatch(name.upper()):
                for key, value in values(body):
                    self.rows.append([name, key, value or None])
                    self.whose.append((name.upper(), key))
        return ["Part", "Setting", "Value"]

    # ---- what is changed -----------------------------------------------------------------
    def named(self, kind):
        return {str(self.body(name).get("Name", "")).lower(): str(self.body(name).get("Name", "")) for name in self.many(KINDS[kind][1])}

    def column(self, name):
        at = next((n for n, column in enumerate(self.columns) if column.lower() == str(name).strip().lower()), None)
        if at is None:
            raise ValueError(f"There is no column {name}. There are {', '.join(self.columns)}. Nothing was changed.")
        return at

    def change(self, changes, exists):
        """changes: as change_2da takes them. exists(file): whether the module's haks or the game have it -> [what was done]"""
        said = []
        for one in changes:
            which, like = hakbox.row_number(one.get("row", "new")), hakbox.row_number(one.get("copy_of"), "copy_of")
            cells = {self.column(name): self.cell(value) for name, value in (one.get("set") or {}).items()}
            if which == "new":
                if self.part == "general":
                    raise ValueError("Here every line has its place, and none can be added. Nothing was changed.")
                if like is not None and not 0 <= int(like) < len(self.rows):
                    raise ValueError(f"copy_of: there is no row {like}. Nothing was changed.")
                which, before = len(self.rows), [None] * len(self.columns)
                self.rows.append([*self.rows[int(like)]] if like is not None else before)
                self.whose.append(None)
            elif not 0 <= int(which) < len(self.rows):
                raise ValueError(f"There is no row {which}: there are rows 0 to {len(self.rows) - 1}. A row is added with \"row\": \"new\". Nothing was changed.")
            if not cells and like is None:
                raise ValueError(f"Row {which}: set says what to change, such as {{\"{self.columns[-1]}\": \"...\"}}. Nothing was changed.")
            row, was = self.rows[int(which)], [*self.rows[int(which)]]
            if self.part == "general" and {*cells} - {2}:
                raise ValueError("Only the Value can be changed here. Nothing was changed.")
            for at, value in cells.items():
                row[at] = value
            self.fits(int(which), {self.columns[at] for at in cells} if one.get("row", "new") != "new" or like is not None else {*self.columns}, exists)  # what comes from the row that is copied stays as it is
            said.append(f"row {which}: " + ", ".join(f"{self.columns[at]} {was[at] or 'empty'} -> {row[at] or 'empty'}" for at in cells) + (f" (a copy of row {like})" if like is not None else ""))
            self.write(int(which), {self.columns[at] for at in cells} if self.whose[int(which)] else {*self.columns})
        return said

    @staticmethod
    def cell(value):
        value = "" if value is None else colortext.writable(str(value).strip())
        if re.search(r"[\n\r\[\]=]", value):
            raise ValueError(f"A line of a tileset can't hold brackets, = or line breaks: {value!r}. Nothing was changed.")
        return value or None

    def fits(self, n, touched, exists):
        """What the game or the toolset would trip over is refused here, with what there is instead"""
        its = {column: value or "" for column, value in zip(self.columns, self.rows[n])}
        no = lambda words: ValueError(f"Row {n}: {words}. Nothing was changed.")
        grounds, crossers = self.named("terrain"), self.named("crosser")

        def one_of(column, those, what, empty=False):
            if column in touched and its.get(column, "").lower() not in ({*those, ""} if empty else those):
                raise no(f"{column} is {its[column] or 'empty'}, and this tileset has {what} {', '.join(those.values()) or 'none'}")

        def whole(column, low=0, high=10 ** 9):
            if column in touched and column in its and not (re.fullmatch(r"-?\d+", its[column]) and low <= int(its[column]) <= high):
                raise no(f"{column} takes a whole number{f' from {low} to {high}' if high < 10 ** 9 else ''}, not {its[column] or 'nothing'}")
        if "StrRef" in touched and not re.fullmatch(r"-1|\d*", its.get("StrRef", "")):
            raise no(f"StrRef is the number of a text, or -1, not {its['StrRef']}. A name in words goes into Name")
        if self.part == "tiles":
            if "Model" in touched and not (its["Model"] and exists(f"{its['Model'].lower()}.mdl")):
                raise no(f"there is no model {its['Model'] or 'without a name'} in the module's haks or the game. A tile without one breaks every area that has it. Put the model into your hak first" if its["Model"] else "a tile needs a model, and none can go: areas name tiles by their number")
            for side in SIDES:
                one_of(side, grounds, "the grounds")
                whole(f"{side}Height", 0, 20)
            for side in EDGES:
                one_of(side, crossers, "the crossers", True)
            for column in ("Orientation", "VisibilityOrientation"):
                if column in touched and its.get(column, "") not in ("", "0", "90", "180", "270"):
                    raise no(f"{column} is 0, 90, 180 or 270")
            if "Doors" in touched and its["Doors"] and not all(len(spot) == 5 and all(NUMBER.fullmatch(value) for value in spot) and spot[4].isdigit() for spot in self.spots(its["Doors"])):
                raise no('Doors takes "x, y, z, angle, kind" for each, such as "0, -5, 0, 180, 0", with a semicolon between two')
        elif self.part == "groups":
            whole("Rows", 1, 32)
            whole("Columns", 1, 32)
            tiles, many = its["Tiles"].split(), len(self.many("TILE"))
            if wrong := next((one for one in tiles if "Tiles" in touched and (not re.fullmatch(r"-1|\d+", one) or int(one) >= many)), None):
                raise no(f"there is no tile {wrong}, they go from 0 to {many - 1}, and -1 leaves a spot as it is")
            if {"Rows", "Columns", "Tiles"} & touched and len(tiles) != int(its["Rows"] or 1) * int(its["Columns"] or 1):
                raise no(f"{its['Rows']} rows of {its['Columns']} take {int(its['Rows'] or 1) * int(its['Columns'] or 1)} tiles, not {len(tiles)}. Set Rows, Columns and Tiles in one step")
        elif self.part == "grounds":
            one_of("Kind", {"terrain": "terrain", "crosser": "crosser"}, "the kinds")
            if not its["Name"] and (not self.whose[n] or "Name" in touched):
                raise no("it needs a name, for tiles and rules use that")
            if self.whose[n] and {"Kind", "Name"} & touched:
                raise no("its kind and its name stay, for tiles and rules use them. What people see is the text with the number StrRef")
            if not self.whose[n] and its["Name"].lower() in {**grounds, **crossers}:
                raise no(f"there is a {its['Name']} already")
        elif self.part == "rules":
            one_of("Kind", {"primary": "primary", "secondary": "secondary"}, "the kinds")
            if self.whose[n] and "Kind" in touched:
                raise no("its kind stays. Make a new one of the other kind")
            for column in ("Placed", "Adjacent", "Changed"):
                one_of(column, {**grounds, **crossers}, "the grounds")
                whole(f"{column}Height", 0, 20)
        elif its["Setting"] in ("Border", "Default", "Floor") and its["Value"].lower() not in grounds:
            raise no(f"{its['Setting']} is one of {', '.join(grounds.values())}")
        elif its["Setting"] in ("Interior", "HasHeightTransition", "Grass") and its["Value"] not in ("0", "1"):
            raise no(f"{its['Setting']} is 0 or 1")
        elif MEASURED.fullmatch(its["Setting"]) and not (NUMBER.fullmatch(its["Value"]) and (its["Setting"] != "Transition" or float(its["Value"]) > 0)):
            raise no(f"{its['Setting']} is a number{' of meters above 0' if its['Setting'] == 'Transition' else ''}, such as {'5' if its['Setting'] == 'Transition' else '0.5'}, not {its['Value'] or 'nothing'}")
        elif its["Setting"] == "DisplayName" and not re.fullmatch(r"-1|\d+", its["Value"]):
            raise no(f"DisplayName is the number of a text, or -1. A name in words goes into UnlocalizedName, not {its['Value'] or 'nothing'}")
        elif its["Setting"] in ("Name", "Type", "Version"):
            raise no(f"{its['Setting']} belongs to the file itself")

    @staticmethod
    def spots(said):
        return [[value.strip() for value in one.split(",")] for one in said.split(";") if one.strip()]

    def write(self, n, touched):
        """What was touched of a row goes into its part of the file: some files count their doors wrongly, and that is none of our business. What is new comes after the last one like it, and is counted"""
        row, whose = dict(zip(self.columns, self.rows[n])), self.whose[n]
        if self.part == "general":
            name, key = whose
            self.lines(name, {key: row["Value"]})
            return
        count, stem = OWN.get(self.part) or KINDS[row["Kind"].lower()]
        if whose is None:
            self.counted(count, stem)
            name = whose = self.whose[n] = f"{stem}{len(self.many(stem))}"
            last = self.last(count, stem)
            self.parts[last][1] = self.parts[last][1].rstrip("\n") + "\n\n"
            self.insert(last + 1, [name, ""])
            self.lines(count, {"Count": str(len(self.many(stem)))})
        given = {key: value for key, value in row.items() if key in touched and key not in ("Kind", "Tiles", "Doors")}
        if self.part == "groups" and "Tiles" in touched:
            tiles = row["Tiles"].split()
            body = self.parts[self.at[whose]][1]
            self.parts[self.at[whose]][1] = "".join(line + "\n" for line in body.rstrip("\n").split("\n") if line and not re.match(r"\s*tile\d+\s*=", line, re.I)) + "\n"
            given |= {f"Tile{k}": tile for k, tile in enumerate(tiles)}
        if self.part == "tiles" and "Doors" in touched:
            spots = self.spots(row["Doors"] or "")
            for name in self.many(f"{whose}DOOR"):
                self.parts.pop(self.at[name])
                self.index()
            for k, spot in enumerate(spots):
                self.insert(self.at[whose] + 1 + k, [f"{whose}DOOR{k}", "".join(f"{key}={value}\n" for key, value in zip(("Type", "X", "Y", "Z", "Orientation"), (spot[4], *spot[:4]))) + "\n"])
            given["Doors"] = str(len(spots))
        self.lines(whose, given)

    def last(self, count, stem):
        """Where the last part of this kind stands, or None"""
        return max((at for at, (its, _) in enumerate(self.parts) if re.fullmatch(rf"{stem}\d+(?:DOOR\d+)?|{count}", its.upper())), default=None)

    def counted(self, count, stem):
        """A file without buildings, second rules or crossers often leaves out the part that counts them. It comes in front of the first one, or behind what stands before it in every other file"""
        if count in self.at:
            return
        before = [*KINDS.values(), *OWN.values()]
        at = min((self.at[name] for name in self.many(stem)), default=None)
        if at is None:
            at = next((there + 1 for one in reversed(before[:before.index((count, stem))]) if (there := self.last(*one)) is not None), len(self.parts))
        self.parts[at - 1][1] = self.parts[at - 1][1].rstrip("\n") + "\n\n" if at > 1 else self.parts[at - 1][1]
        self.insert(at, [count, f"Count={len(self.many(stem))}\n\n"])

    def index(self):
        self.at = {name.upper(): n for n, (name, _) in enumerate(self.parts)}

    def insert(self, at, part):
        self.parts.insert(at, part)
        self.index()

    def lines(self, name, given):
        """Sets lines of a part. One that isn't there is added at its end, unless it would be empty"""
        body = self.parts[self.at[name]][1]
        for key, value in given.items():
            line = f"{key}={value or ''}"
            changed, there = re.subn(rf"(?mi)^([ \t]*){re.escape(key)}[ \t]*=.*$", lambda hit: hit[1] + line, body, count=1)
            body = changed if there else body.rstrip("\n") + f"\n{line}\n\n" if value else body
        self.parts[self.at[name]][1] = body.lstrip("\n")

    def data(self):
        return joined(self.parts)


def opened(name, part, haks):
    try:
        return Book(found_file(f"{name}.set", haks)[0], part)
    except (ValueError, OSError) as err:
        if "Nothing was changed" in str(err):
            raise
        raise ValueError(f"There is no tileset {name} in the module's haks or the game") from None


def title(name, haks):
    its = dict((key.lower(), value) for key, value in values(next((body for part, body in sections(found_file(f"{name}.set", haks)[0]) if part.upper() == "GENERAL"), "")))
    number = its.get("displayname", "")
    return (palette.text_of(int(number)) if number.isdigit() else "") or its.get("unlocalizedname") or name


def one(name, part, haks, module=""):
    """The same answer as tablebook.one, for a table of a tileset"""
    import rulebook
    book, shelf, file = opened(name, part, haks), rulebook.Shelf(haks), f"{name}.set"
    holders, changed = shelf.holders(file), {}
    try:
        game = Book(found_file(file, ())[0], part) if holders else None
    except (ValueError, OSError):
        game = None
    if game:
        both = [(at, game.columns.index(column)) for at, column in enumerate(book.columns) if column in game.columns]
        for n, row in enumerate(book.rows):
            if n >= len(game.rows):
                changed[n] = []
            elif cells := [at for at, there in both if row[at] != game.rows[n][there]]:
                changed[n] = cells
    hak, there = tablebook.into(file, haks, module)
    its = title(name, haks)
    return {"name": f"{name} {part}", "title": its, "about": PARTS[part], "columns": [[column, MEANS[part].get(column, "")] for column in book.columns], "rows": book.rows, "of": holders[0] if holders else "", "also": holders[1:],
            "changed": changed, "notes": [], "into": hak, "there": there, "haks": [*haks], "set": name, "part": part, "parts": [*PARTS], "code": free_code(name, haks)}


def free_code(name, haks):
    """A code for a tileset that begins as this one: myr01 for ttr01, or the next number if that is taken"""
    stem = "my" + re.sub(r"\d+$", "", name)[1:5]
    for n in range(1, 100):
        try:
            found_file(f"{stem}{n:02d}.set", haks)
        except (ValueError, OSError):
            return f"{stem}{n:02d}"
    return ""


def row(name, part, n, haks):
    """{"lines": [..]}: each cell of a row in words, as tablebook.row says it, and which groups have this tile"""
    book = opened(name, part, haks)
    if not 0 <= n < len(book.rows):
        raise ValueError(f"There is no row {n}")
    its, lines = dict(zip(book.columns, book.rows[n])), [f"{name} {part}, row {n}"]
    if part == "tiles":
        groups = opened(name, "groups", haks)
        at = groups.column("Tiles")
        those = [called(dict(zip(groups.columns, one))) for one in groups.rows if str(n) in (one[at] or "").split()]
        lines.append(f"Part of {', '.join(those)}." if those else "A brush uses it: it is no part of a group.")
    for column, value in its.items():
        if value is None:
            continue
        means = SETTINGS.get(its.get("Setting"), "") if part == "general" and column == "Value" else MEANS[part].get(column, "")
        shown = f"{value}, \"{palette.text_of(int(value))}\"" if column == "StrRef" and value.isdigit() and palette.text_of(int(value)) else value
        lines.append(f"- {column} = {shown}{f': {means}' if means else ''}")
    return {"lines": lines}


def called(group):
    number = group.get("StrRef") or ""
    return (palette.text_of(int(number)) if number.isdigit() else "") or group.get("Name") or "a group without a name"


def shown(name, part, haks, contains="", rows=None, columns=None, most=60):
    """The table for an agent, as text"""
    book = opened(name, part, haks)
    keep = [book.column(one) for one in columns] if columns else range(len(book.columns))
    low, high = (rows[0], rows[-1]) if rows else (0, len(book.rows) - 1)
    those = [n for n, one in enumerate(book.rows) if low <= n <= high and contains.lower() in " ".join(filter(None, one)).lower()]
    lines = [f"{title(name, haks)} ({name}.set), {part}: {len(book.rows)} rows. {PARTS[part]}.", "row | " + " | ".join(book.columns[at] for at in keep)]
    lines += [f"{n} | " + " | ".join(book.rows[n][at] or "****" for at in keep) for n in those[:most]]
    if len(those) > most:
        lines.append(f"... {len(those) - most} more rows. contains, rows or columns make it shorter")
    others = [f'"{name} {one}"' for one in PARTS if one != part]
    return "\n".join([*lines, f"Its other tables: {', '.join(others)}."])


def changed(name, part, changes, hak, haks):
    """-> ({file: bytes} for the hak, what was done). Starts from the hak itself if the module doesn't use it yet"""
    file, own = f"{name}.set", hakbox.hak_path(hak)
    mine = hakbox.contents(own) if own.is_file() and hakbox.ours(own) else {}
    used = own.stem.lower() in [one.lower() for one in haks]
    book = Book(mine[file], part) if file in mine and not used else opened(name, part, haks)

    def exists(wanted):
        try:
            return wanted in mine or bool(found_file(wanted, haks))
        except (ValueError, OSError):
            return False
    had, was = len(book.rows), book.data()
    said = book.change(changes, exists)
    files = {file: book.data()}
    if part not in ("tiles", "groups"):
        return files, said
    pal = f"{name}palstd.itp"
    try:
        old = mine[pal] if pal in mine and not used else found_file(pal, haks)[0]
    except (ValueError, OSError):
        return files, said
    data, more = gone_along(name, haks, was, files[file], old)
    if part == "groups" and len(book.rows) > had:  # else nobody could place it
        rows = faces(files[file])[had:]
        new = [("Groups" if len(its["Tiles"].split()) > 1 else "Features", title, model) for its, title, model in rows if model]
        data = palette_with(data, new, ()) if new else data
        more += [f"{title} stands in the palette below {folder} or Added" for folder, title, _ in new] + [f"LOOK: {title} has no tile that is there, so nobody can place it" for _, title, model in rows if not model]
    return files | ({pal: data} if data != old else {}), said + more
