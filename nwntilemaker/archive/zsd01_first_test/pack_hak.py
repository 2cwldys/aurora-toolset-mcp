"""Generate the .set, palette and minimaps for zsd01, then pack everything into a .hak.

Run after build_tileset.py:
    python pack_hak.py <output_dir>
"""
import os
import struct
import sys
import time

PREFIX = "zsd01"
DISPLAY_NAME = "Stone Dungeon (zsd01): Six-tile wall and floor test tileset"

# name: corners TL, TR, BR, BL, and the stock path node for that same layout
TILES = {
    "a01": ("WWWF", "H"),
    "a02": ("FWWF", "I"),
    "a03": ("FWFW", "A"),
    "a04": ("WFFF", "A"),
    "a05": ("FFFF", "A"),
    "a06": ("WWWW", "T"),
}
TERRAIN = {"W": "Wall", "F": "Floor"}
STRREF_WALL, STRREF_FLOOR, STRREF_ERASER = 63301, 63459, 63291
STRREF_FEATURES, STRREF_GROUPS, STRREF_TERRAIN = 63261, 63262, 8282

RESTYPE = {"tga": 3, "mdl": 2002, "set": 2013, "wok": 2016, "itp": 2030}


def set_text():
    lines = [
        "; NEVERWINTER NIGHTS TILESET FILE",
        "",
        "[GENERAL]",
        f"Name={PREFIX.upper()}",
        "Type=SET",
        "Version=V1.0",
        "Interior=1",
        "HasHeightTransition=0",
        "EnvMap=tde01__ref01",
        "Transition=3",
        "DisplayName=-1",
        f"UnlocalizedName={DISPLAY_NAME}",
        "Border=Wall",
        "Default=Wall",
        "Floor=Floor",
        "",
        "[GRASS]",
        "Grass=0",
        "",
        "[TERRAIN TYPES]",
        "Count=2",
        "",
        "[TERRAIN0]",
        "Name=Wall",
        f"StrRef={STRREF_WALL}",
        "",
        "[TERRAIN1]",
        "Name=Floor",
        f"StrRef={STRREF_FLOOR}",
        "",
        "[CROSSER TYPES]",
        "Count=0",
        "",
        "[PRIMARY RULES]",
        "Count=4",
        "",
    ]
    rules = [("Wall", "Wall", "Wall"), ("Wall", "Floor", "Floor"),
             ("Floor", "Wall", "Wall"), ("Floor", "Floor", "Floor")]
    for i, (placed, adjacent, changed) in enumerate(rules):
        lines += [f"[PRIMARY RULE{i}]", f"Placed={placed}", "PlacedHeight=0",
                  f"Adjacent={adjacent}", "AdjacentHeight=0",
                  f"Changed={changed}", "ChangedHeight=0", ""]
    lines += ["[SECONDARY RULES]", "Count=0", "", "[TILES]", f"Count={len(TILES)}", ""]
    for i, (key, (corners, path_node)) in enumerate(TILES.items()):
        tl, tr, br, bl = (TERRAIN[c] for c in corners)
        lines += [
            f"[TILE{i}]",
            f"Model={PREFIX}_{key}_01",
            "WalkMesh=msb01",
            f"TopLeft={tl}", "TopLeftHeight=0",
            f"TopRight={tr}", "TopRightHeight=0",
            f"BottomLeft={bl}", "BottomLeftHeight=0",
            f"BottomRight={br}", "BottomRightHeight=0",
            "Top=", "Right=", "Bottom=", "Left=",
            "MainLight1=1", "MainLight2=1", "SourceLight1=1", "SourceLight2=1",
            "AnimLoop1=1", "AnimLoop2=1", "AnimLoop3=1",
            "Doors=0", "Sounds=0",
            f"PathNode={path_node}",
            "Orientation=0",
            f"ImageMap2D=mi{PREFIX}_{key}",
            "",
        ]
    lines += ["[GROUPS]", "Count=0", ""]
    return "\r\n".join(lines).encode("ascii")   # the toolset crashes on unix line endings


def gff_palette():
    """ITP V3.2 file with empty feature and group lists plus the terrain brushes."""
    labels = ["MAIN", "STRREF", "ID", "LIST", "RESREF"]
    structs, fields = [], []
    field_data, field_indices, list_indices = bytearray(), bytearray(), bytearray()

    def add_field(ftype, label, value):
        fields.append((ftype, labels.index(label), value))
        return len(fields) - 1

    def add_struct(sid, field_ids):
        if len(field_ids) == 1:
            structs.append((sid, field_ids[0], 1))
        else:
            structs.append((sid, len(field_indices), len(field_ids)))
            for f in field_ids:
                field_indices.extend(struct.pack("<I", f))
        return len(structs) - 1

    def add_list(struct_ids):
        offset = len(list_indices)
        list_indices.extend(struct.pack("<I", len(struct_ids)))
        for s in struct_ids:
            list_indices.extend(struct.pack("<I", s))
        return offset

    def add_resref(text):
        offset = len(field_data)
        field_data.extend(bytes([len(text)]) + text.encode("ascii"))
        return offset

    structs.append(None)   # the top level struct must be first; filled in below
    sections = []
    brushes = [(STRREF_ERASER, "eraser"), (STRREF_FLOOR, "floor"), (STRREF_WALL, "wall")]
    for section_id, (strref, items) in enumerate(
            [(STRREF_FEATURES, []), (STRREF_GROUPS, []), (STRREF_TERRAIN, brushes)]):
        entries = [add_struct(0, [add_field(4, "STRREF", ref), add_field(11, "RESREF", add_resref(name))])
                   for ref, name in items]
        sections.append(add_struct(0, [add_field(4, "STRREF", strref),
                                       add_field(0, "ID", section_id),
                                       add_field(15, "LIST", add_list(entries))]))
    structs[0] = (0xFFFFFFFF, add_field(15, "MAIN", add_list(sections)), 1)

    struct_bytes = b"".join(struct.pack("<III", *s) for s in structs)
    field_bytes = b"".join(struct.pack("<III", *f) for f in fields)
    label_bytes = b"".join(l.encode("ascii").ljust(16, b"\0") for l in labels)
    offset = 56
    header = [b"ITP ", b"V3.2"]
    numbers = []
    for block, count in ((struct_bytes, len(structs)), (field_bytes, len(fields)),
                         (label_bytes, len(labels)), (field_data, len(field_data)),
                         (field_indices, len(field_indices)), (list_indices, len(list_indices))):
        numbers += [offset, count]
        offset += len(block)
    return (b"".join(header) + struct.pack("<12I", *numbers) + struct_bytes + field_bytes
            + label_bytes + bytes(field_data) + bytes(field_indices) + bytes(list_indices))


def minimap(corners):
    """16x16 TGA for the in-game map, from the same 3x3 grid as the tile."""
    tl, tr, br, bl = (c == "W" for c in corners)
    grid = {(0, 2): tl, (2, 2): tr, (2, 0): br, (0, 0): bl,
            (1, 2): tl and tr, (2, 1): tr and br, (1, 0): bl and br, (0, 1): tl and bl,
            (1, 1): tl and tr and br and bl}
    band = lambda p: 0 if p < 4 else (1 if p < 12 else 2)
    pixels = bytearray()
    for y in range(16):          # bottom row first
        for x in range(16):
            value = 40 if grid[(band(x), band(y))] else 150
            pixels.extend((value, value, value))
    return struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, 16, 16, 24, 0) + bytes(pixels)


def write_hak(path, resources):
    """ERF V1.0 archive. resources is a list of (resref, extension, bytes)."""
    resources = sorted(resources, key=lambda r: (r[0], RESTYPE[r[1]]))
    count = len(resources)
    key_offset = 160
    res_offset = key_offset + count * 24
    data_offset = res_offset + count * 8
    now = time.gmtime()
    header = struct.pack("<4s4sIIIIIIIII", b"HAK ", b"V1.0", 0, 0, count, key_offset, key_offset,
                         res_offset, now.tm_year - 1900, now.tm_yday - 1, 0xFFFFFFFF)
    keys, table, blobs = bytearray(), bytearray(), bytearray()
    for i, (name, ext, data) in enumerate(resources):
        assert len(name) <= 16 and name == name.lower(), name
        keys.extend(name.encode("ascii").ljust(16, b"\0") + struct.pack("<IHH", i, RESTYPE[ext], 0))
        table.extend(struct.pack("<II", data_offset + len(blobs), len(data)))
        blobs.extend(data)
    with open(path, "wb") as f:
        f.write(header.ljust(160, b"\0") + keys + table + blobs)


def main():
    out = os.path.abspath(sys.argv[1])
    resources = [(PREFIX, "set", set_text()), (f"{PREFIX}palstd", "itp", gff_palette())]
    for key, (corners, _) in TILES.items():
        resources.append((f"mi{PREFIX}_{key}", "tga", minimap(corners)))
    for folder in ("models", "textures"):
        for filename in sorted(os.listdir(os.path.join(out, folder))):
            name, ext = os.path.splitext(filename)
            with open(os.path.join(out, folder, filename), "rb") as f:
                resources.append((name, ext[1:], f.read()))
    for name, ext, data in resources:
        if ext in ("set", "itp"):
            with open(os.path.join(out, f"{name}.{ext}"), "wb") as f:
                f.write(data)
    write_hak(os.path.join(out, f"{PREFIX}.hak"), resources)
    print(f"packed {len(resources)} resources into {PREFIX}.hak")


main()
