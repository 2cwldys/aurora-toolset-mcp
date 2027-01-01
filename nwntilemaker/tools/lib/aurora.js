// Writers and readers for the Aurora file formats a tileset needs.
import { HEIGHT_RULES, cellIsWall, groupsOf, hooksOf, terrainNames, tilesFor } from "./tiles.js";

const RESTYPE = { tga: 3, mdl: 2002, set: 2013, wok: 2016, txi: 2022, itp: 2030 };
const EXTENSION = Object.fromEntries(Object.entries(RESTYPE).map(([k, v]) => [v, k]));

const STRREF = {
  wall: 63301, floor: 63459, doorway: 63463, eraser: 63291, features: 63261, groups: 63262, terrain: 8282,
  raiseLower: 63292,
};

/** The toolset reads "name: description", so a colon would split the name. */
function displayName(tileset) {
  const clean = (text) => text.replace(/[^\x20-\x7e]/g, " ").replace(/:/g, " -").trim();
  return `${clean(tileset.name)} (${tileset.prefix}): ${clean(tileset.description)}`;
}

export function setFile(tileset) {
  const { prefix, heights } = tileset;
  // stock exteriors with heights start as open ground, so there's something to raise
  const openGround = (heights || tileset.crossers?.length) && !tileset.interior;
  const ground = openGround ? "Floor" : "Wall";
  const terrain = terrainNames(tileset);
  const terrains = [
    ["Wall", STRREF.wall], ["Floor", STRREF.floor],
    ...(tileset.terrains ?? []).map((t) => [t.name, t.strref]),
  ];
  // stock: whatever is placed, the neighbouring terrain stays as it was
  const flatRules = terrains.flatMap(([placed]) => terrains.map(([adjacent]) => [placed, 0, adjacent, 0, adjacent, 0]));
  const rules = heights ? HEIGHT_RULES : flatRules;
  const crossers = [
    ...(tileset.doors ? [["Doorway", STRREF.doorway]] : []),
    ...(tileset.crossers ?? []).map((c) => [c.name, c.strref]),
  ];
  const lines = [
    "; NEVERWINTER NIGHTS TILESET FILE", "",
    "[GENERAL]", `Name=${prefix.toUpperCase()}`, "Type=SET", "Version=V1.0",
    `Interior=${tileset.interior ? 1 : 0}`, `HasHeightTransition=${heights ? 1 : 0}`, "EnvMap=tde01__ref01",
    `Transition=${heights ? heights.step : 3}`, "DisplayName=-1", `UnlocalizedName=${displayName(tileset)}`,
    `Border=${ground}`, `Default=${ground}`, "Floor=Floor", "",
    "[GRASS]", "Grass=0", "",
    "[TERRAIN TYPES]", `Count=${terrains.length}`, "",
    ...terrains.flatMap(([name, strref], i) => [`[TERRAIN${i}]`, `Name=${name}`, `StrRef=${strref}`, ""]),
    "[CROSSER TYPES]", `Count=${crossers.length}`, "",
    ...crossers.flatMap(([name, strref], i) => [`[CROSSER${i}]`, `Name=${name}`, `StrRef=${strref}`, ""]),
    "[PRIMARY RULES]", `Count=${rules.length}`, "",
  ];
  rules.forEach(([placed, placedHeight, adjacent, adjacentHeight, changed, changedHeight], i) => {
    lines.push(`[PRIMARY RULE${i}]`, `Placed=${placed}`, `PlacedHeight=${placedHeight}`, `Adjacent=${adjacent}`,
      `AdjacentHeight=${adjacentHeight}`, `Changed=${changed}`, `ChangedHeight=${changedHeight}`, "");
  });
  const tiles = tilesFor(tileset);
  const crosser = ({ doors, roadEdges, crosser: index }, edge) => {
    if (doors.includes(edge)) return "Doorway";
    return roadEdges?.includes(edge) ? tileset.crossers[index].name : "";
  };
  lines.push("[SECONDARY RULES]", "Count=0", "", "[TILES]", `Count=${Object.keys(tiles).length}`, "");
  Object.entries(tiles).forEach(([key, tile], i) => {
    const { corners, doors, pathNode, orientation, visibilityNode, visibilityOrientation } = tile;
    const [tl, tr, br, bl] = [...corners].map((c) => terrain[c]);
    const [tlh, trh, brh, blh] = tile.heights ?? "0000";
    const hooks = hooksOf(tile);
    lines.push(
      `[TILE${i}]`, `Model=${prefix}_${key}_01`, "WalkMesh=msb01",
      `TopLeft=${tl}`, `TopLeftHeight=${tlh}`, `TopRight=${tr}`, `TopRightHeight=${trh}`,
      `BottomLeft=${bl}`, `BottomLeftHeight=${blh}`, `BottomRight=${br}`, `BottomRightHeight=${brh}`,
      `Top=${crosser(tile, "T")}`, `Right=${crosser(tile, "R")}`,
      `Bottom=${crosser(tile, "B")}`, `Left=${crosser(tile, "L")}`,
      "MainLight1=1", "MainLight2=1", "SourceLight1=1", "SourceLight2=1",
      "AnimLoop1=1", "AnimLoop2=1", "AnimLoop3=1", `Doors=${hooks.length}`, "Sounds=0",
      `PathNode=${pathNode}`, `Orientation=${orientation}`,
      ...(visibilityNode ? [`VisibilityNode=${visibilityNode}`, `VisibilityOrientation=${visibilityOrientation}`] : []),
      `ImageMap2D=mi${prefix}_${key}`, "",
    );
    hooks.forEach(({ x, y, level, orientation: facing }, door) => {
      // Type 0 is the generic door, so any door from the palette fits the hook.
      const z = level * (heights?.step ?? 0);
      lines.push(`[TILE${i}DOOR${door}]`, "Type=0", `X=${x.toFixed(2)}`, `Y=${y.toFixed(2)}`,
        `Z=${z.toFixed(2)}`, `Orientation=${facing.toFixed(1)}`, "");
    });
  });
  const keys = Object.keys(tiles);
  const groups = groupsOf(tileset);
  lines.push("[GROUPS]", `Count=${groups.length}`, "");
  groups.forEach((group, i) => {
    lines.push(`[GROUP${i}]`, `Name=${group.name}`, `StrRef=${group.strref}`, `Rows=${group.rows}`, `Columns=${group.cols}`,
      ...group.keys.map((key, n) => `Tile${n}=${keys.indexOf(key)}`), "");
  });
  return Buffer.from(lines.join("\r\n"), "ascii"); // the toolset crashes on unix line endings
}

const u32 = (...values) => {
  const buffer = Buffer.alloc(values.length * 4);
  values.forEach((v, i) => buffer.writeUInt32LE(v, i * 4));
  return buffer;
};

/** ITP V3.2 palette: features, groups and the terrain brushes. */
export function paletteFile(tileset) {
  const { doors, heights, prefix, paletteLabels } = tileset;
  const labels = ["MAIN", "STRREF", "ID", "LIST", "RESREF", ...(paletteLabels ? ["NAME"] : [])];
  const FIELD = { byte: 0, dword: 4, text: 10, resref: 11, list: 15 };
  const structs = [null]; // the top level struct has to come first
  const fields = [];
  const fieldData = [];
  const fieldIndices = [];
  const listIndices = [];
  const size = (parts) => parts.reduce((n, p) => n + p.length, 0);

  const field = (type, label, value) => fields.push([type, labels.indexOf(label), value]) - 1;
  const struct = (id, ids) => {
    if (ids.length === 1) return structs.push([id, ids[0], 1]) - 1;
    const offset = size(fieldIndices);
    fieldIndices.push(u32(...ids));
    return structs.push([id, offset, ids.length]) - 1;
  };
  const list = (ids) => {
    const offset = size(listIndices);
    listIndices.push(u32(ids.length, ...ids));
    return offset;
  };
  const resref = (text) => {
    const offset = size(fieldData);
    fieldData.push(Buffer.concat([Buffer.from([text.length]), Buffer.from(text, "ascii")]));
    return offset;
  };
  const string = (text) => {
    const offset = size(fieldData);
    fieldData.push(Buffer.concat([u32(text.length), Buffer.from(text, "ascii")]));
    return offset;
  };

  const brushes = [
    ...(doors ? [[STRREF.doorway, "doorway"]] : []),
    [STRREF.eraser, "eraser"], [STRREF.floor, "floor"],
    ...(heights ? [[STRREF.raiseLower, "raiselower"]] : []),
    [STRREF.wall, "wall"],
    ...[...(tileset.crossers ?? []), ...(tileset.terrains ?? [])].map((c) => [c.strref, c.name.toLowerCase()]),
  ].sort((a, b) => (a[1] < b[1] ? -1 : 1)); // stock keeps brushes in alphabetical order
  // stock lists 1x1 groups under features and larger ones under groups, by their first tile's model
  const placed = groupsOf(tileset).map((g) => ({ ...g, entry: [g.strref, `${prefix}_${g.keys[0]}_01`, g.label] }));
  const features = placed.filter((g) => g.keys.length === 1).map((g) => g.entry);
  const groups = placed.filter((g) => g.keys.length > 1).map((g) => g.entry);
  const sections = [[STRREF.features, features], [STRREF.groups, groups], [STRREF.terrain, brushes]].map(([ref, items], id) => {
    const entries = items.map(([strref, name, label]) => struct(0, [
      label ? field(FIELD.text, "NAME", string(label)) : field(FIELD.dword, "STRREF", strref),
      field(FIELD.resref, "RESREF", resref(name)),
    ]));
    return struct(0, [field(FIELD.dword, "STRREF", ref), field(FIELD.byte, "ID", id), field(FIELD.list, "LIST", list(entries))]);
  });
  structs[0] = [0xffffffff, field(FIELD.list, "MAIN", list(sections)), 1];

  const blocks = [
    [Buffer.concat(structs.map((s) => u32(...s))), structs.length],
    [Buffer.concat(fields.map((f) => u32(...f))), fields.length],
    [Buffer.concat(labels.map((l) => Buffer.from(l.padEnd(16, "\0"), "ascii"))), labels.length],
    [Buffer.concat(fieldData), size(fieldData)],
    [Buffer.concat(fieldIndices), size(fieldIndices)],
    [Buffer.concat(listIndices), size(listIndices)],
  ];
  let offset = 56;
  const header = [];
  for (const [block, count] of blocks) {
    header.push(offset, count);
    offset += block.length;
  }
  return Buffer.concat([Buffer.from("ITP V3.2", "ascii"), u32(...header), ...blocks.map(([b]) => b)]);
}

function tgaHeader(width, height) {
  const header = Buffer.alloc(18);
  header[2] = 2;
  header.writeUInt16LE(width, 12);
  header.writeUInt16LE(height, 14);
  header[16] = 24;
  return header;
}

/** 16x16 in-game map image, bottom row first like the stock files. */
export function minimapFile(corners, doors = "", heights = "0000", solids = []) {
  const highCorners = [...heights].map((h) => (h === "1" ? "W" : "F")).join("");
  const metres = (p) => ((p + 0.5) * 10) / 16 - 5;
  const blocked = (x, y) => solids.some(([x0, y0, x1, y1]) =>
    metres(x) >= x0 && metres(x) <= x1 && metres(y) >= y0 && metres(y) <= y1);
  const band = (p) => (p < 4 ? 0 : p < 12 ? 1 : 2);
  const narrow = (p) => p >= 6 && p < 10; // the 2m passage
  const passage = (x, y) => {
    const up = narrow(x) && ((doors.includes("T") && y >= 8) || (doors.includes("B") && y < 8));
    const across = narrow(y) && ((doors.includes("R") && x >= 8) || (doors.includes("L") && x < 8));
    return up || across || (doors && narrow(x) && narrow(y));
  };
  const pixels = Buffer.alloc(16 * 16 * 3);
  for (let y = 0; y < 16; y++) {
    for (let x = 0; x < 16; x++) {
      const wall = (cellIsWall(corners, band(x), band(y)) && !passage(x, y)) || blocked(x, y);
      const high = cellIsWall(highCorners, band(x), band(y));
      pixels.fill(wall ? 40 : high ? 195 : 150, (y * 16 + x) * 3, (y * 16 + x) * 3 + 3);
    }
  }
  return Buffer.concat([tgaHeader(16, 16), pixels]);
}

/** ERF V1.0 archive from [{name, ext, data}]. */
export function hakFile(resources, now = new Date()) {
  const sorted = [...resources].sort((a, b) =>
    a.name < b.name ? -1 : a.name > b.name ? 1 : RESTYPE[a.ext] - RESTYPE[b.ext]);
  const keyOffset = 160;
  const tableOffset = keyOffset + sorted.length * 24;
  let dataOffset = tableOffset + sorted.length * 8;
  const dayOfYear = Math.floor((now - Date.UTC(now.getUTCFullYear(), 0, 1)) / 86400000);

  const header = Buffer.alloc(160);
  header.write("HAK V1.0", 0, "ascii");
  [0, 0, sorted.length, keyOffset, keyOffset, tableOffset, now.getUTCFullYear() - 1900, dayOfYear, 0xffffffff]
    .forEach((v, i) => header.writeUInt32LE(v, 8 + i * 4));

  const keys = [];
  const table = [];
  sorted.forEach(({ name, ext, data }, i) => {
    if (name.length > 16 || name !== name.toLowerCase() || !(ext in RESTYPE)) {
      throw new Error(`invalid resource ${name}.${ext}`);
    }
    const key = Buffer.alloc(24);
    key.write(name, 0, "ascii");
    key.writeUInt32LE(i, 16);
    key.writeUInt16LE(RESTYPE[ext], 20);
    keys.push(key);
    table.push(u32(dataOffset, data.length));
    dataOffset += data.length;
  });
  return Buffer.concat([header, ...keys, ...table, ...sorted.map((r) => r.data)]);
}

/** Returns a Map of "name.ext" to file contents. */
export function readHak(buffer) {
  if (buffer.toString("ascii", 0, 8) !== "HAK V1.0") throw new Error("not a V1.0 hak");
  const count = buffer.readUInt32LE(16);
  const keys = buffer.readUInt32LE(24);
  const table = buffer.readUInt32LE(28);
  const out = new Map();
  for (let i = 0; i < count; i++) {
    const at = keys + i * 24;
    const name = buffer.toString("ascii", at, at + 16).replace(/\0+$/, "");
    const id = buffer.readUInt32LE(at + 16);
    const type = buffer.readUInt16LE(at + 20);
    const offset = buffer.readUInt32LE(table + id * 8);
    const length = buffer.readUInt32LE(table + id * 8 + 4);
    out.set(`${name}.${EXTENSION[type]}`, buffer.subarray(offset, offset + length));
  }
  return out;
}
