// Facts shared by every tileset, read from the stock game data.

// Corners run clockwise from top left. Doors name the tile edges with a door hook,
// always in T, R, B, L order, because hook _D01 pairs with DOOR0 and so on.
// Path nodes and orientations are the stock values for the same layout.
export const BASE_TILES = {
  a01: { corners: "WWWF", doors: "", pathNode: "H", orientation: "0" },
  a02: { corners: "FWWF", doors: "", pathNode: "I", orientation: "0" },
  a03: { corners: "FWFW", doors: "", pathNode: "A", orientation: "0" },
  a04: { corners: "WFFF", doors: "", pathNode: "A", orientation: "0" },
  a05: { corners: "FFFF", doors: "", pathNode: "A", orientation: "0" },
  a06: { corners: "WWWW", doors: "", pathNode: "T", orientation: "0" },
};

// The engine rotates tiles, so these nine shapes cover a door on any wall edge.
export const DOOR_TILES = {
  d01: { corners: "FWWF", doors: "R", pathNode: "A", orientation: "0" },
  d02: { corners: "WWWF", doors: "R", pathNode: "I", orientation: "90" },
  d03: { corners: "WWWF", doors: "T", pathNode: "I", orientation: "0" },
  d04: { corners: "WWWF", doors: "TR", pathNode: "A", orientation: "0" },
  d05: { corners: "WWWW", doors: "R", pathNode: "N", orientation: "270" },
  d06: { corners: "WWWW", doors: "TR", pathNode: "H", orientation: "180" },
  d07: { corners: "WWWW", doors: "TB", pathNode: "L", orientation: "0" },
  d08: { corners: "WWWW", doors: "TRB", pathNode: "I", orientation: "180" },
  d09: { corners: "WWWW", doors: "TRBL", pathNode: "A", orientation: "0" },
};

// Layouts where the ground changes level, with heights clockwise from top left. Floor and Wall
// stand in for Grass and Trees in stock ttr01, which gives these combinations and path nodes.
// A flat raised tile needs no entry: stock has no all-high tile, so it's a flat tile lifted.
const visible = (node, turn) => ({ visibilityNode: node, visibilityOrientation: turn });
export const HEIGHT_TILES = {
  h01: { corners: "FFFF", heights: "0110", doors: "", pathNode: "C", orientation: "0", ...visible("A", "0") },
  h02: { corners: "FFFF", heights: "1110", doors: "", pathNode: "B", orientation: "0", ...visible("A", "0") },
  h03: { corners: "FFFF", heights: "0101", doors: "", pathNode: "O", orientation: "0", ...visible("A", "0") },
  h04: { corners: "FFFF", heights: "1000", doors: "", pathNode: "B", orientation: "270", ...visible("A", "270") },
  h05: { corners: "FFFW", heights: "0110", doors: "", pathNode: "Q", orientation: "0", ...visible("A", "0") },
  h06: { corners: "FFWF", heights: "0100", doors: "", pathNode: "R", orientation: "180", ...visible("A", "180") },
  h07: { corners: "FFWW", heights: "0100", doors: "", pathNode: "S", orientation: "0", ...visible("I", "270") },
  h08: { corners: "FFWW", heights: "0110", doors: "", pathNode: "S", orientation: "0" },
  h09: { corners: "FWFF", heights: "0010", doors: "", pathNode: "Q", orientation: "180", ...visible("A", "180") },
  h10: { corners: "FFFW", heights: "1110", doors: "", pathNode: "A", orientation: "0" },
  h11: { corners: "FWWW", heights: "1000", doors: "", pathNode: "H", orientation: "270" },
  h12: { corners: "WFFF", heights: "0110", doors: "", pathNode: "R", orientation: "0", ...visible("A", "0") },
  h13: { corners: "WFFW", heights: "0110", doors: "", pathNode: "I", orientation: "180" },
  h14: { corners: "WFWF", heights: "0101", doors: "", pathNode: "A", orientation: "0" },
  h15: { corners: "WWFF", heights: "0010", doors: "", pathNode: "S", orientation: "180", ...visible("I", "90") },
  h16: { corners: "WWFF", heights: "0110", doors: "", pathNode: "S", orientation: "180", ...visible("I", "90") },
};

// A feature modifies terrain: it replaces the plain `base` tile with a copy changed only inside
// `footprint` (x0, y0, x1, y1), so the ground around it stays as painted. verify enforces this.
// Each is a 1x1 group, placed from the palette and not painted at random. These two sit on the
// stock Ramp corners, low on the left and high on the right.
// A lift is two door hooks on one tile, joined in the toolset with a same-area door transition.
export const FEATURE_TILES = {
  s01: {
    ...HEIGHT_TILES.h01, pathNode: "F", base: "h01", footprint: [-3.5, -1.5, 2.5, 1.5],
    feature: "stairs", group: "Stairs", strref: 63483,
  },
  l01: {
    ...HEIGHT_TILES.h01, base: "h01", footprint: [2.5, -1.5, 4, 1.5],
    feature: "lift", group: "Lift", strref: 63327,
    hooks: [{ x: 2.5, y: 0, level: 0, orientation: 270, out: [-1, 0] }, { x: 4, y: 0, level: 1, orientation: 90, out: [1, 0] }],
  },
};

export const TILE_SIZE = 10;
const DOOR_SIDES = {
  N: { out: [0, 1], orientation: 0 }, E: { out: [1, 0], orientation: 270 },
  S: { out: [0, -1], orientation: 180 }, W: { out: [-1, 0], orientation: 90 },
};

/** The ground a part takes up, in metres from the centre of its group. */
export function partRect(part) {
  if (part.shape === "model") return part.measured.rect;
  const half = part.shape === "cylinder"
    ? [Math.max(part.radius, part.radiusTop), Math.max(part.radius, part.radiusTop)]
    : [part.width / 2, part.depth / 2];
  const grow = part.shape === "roof" ? part.overhang : 0;
  return [part.x - half[0] - grow, part.y - half[1] - grow, part.x + half[0] + grow, part.y + half[1] + grow];
}

/** The ground nobody can walk on because of a part. A roof or a treetop above head height leaves it free. */
export const solidRect = (part) => (part.shape === "model" ? part.measured.footprint : partRect(part));

/** Where a door sits on the face of its box. Offset runs along x or y from the middle of the face. */
export function doorSpot(feature, door) {
  const [x0, y0, x1, y1] = solidRect(feature.parts[door.part]);
  const { out, orientation } = DOOR_SIDES[door.side];
  const x = out[0] ? (out[0] > 0 ? x1 : x0) : (x0 + x1) / 2 + door.offset;
  const y = out[1] ? (out[1] > 0 ? y1 : y0) : (y0 + y1) / 2 + door.offset;
  return { x, y, out, orientation, level: 0 };
}

/**
 * Tiles for the features in tileset.json. Each replaces a plain Floor tile, changed only by its
 * parts. Stock lists a group's tiles from the bottom row up, left to right, and buildings on flat
 * ground use path node A, so these keep the values of the tile they replace.
 */
export function groupTiles(spec) {
  const tiles = {};
  let number = 0;
  (spec.features ?? []).forEach((feature, featureIndex) => {
    const [cols, rows] = feature.size;
    for (let row = 0; row < rows; row++) {
      for (let col = 0; col < cols; col++) {
        const cx = (col - (cols - 1) / 2) * TILE_SIZE;
        const cy = (row - (rows - 1) / 2) * TILE_SIZE;
        const half = TILE_SIZE / 2;
        const solids = feature.parts.filter((p) => p.solid).map(solidRect).map(([x0, y0, x1, y1]) =>
          [Math.max(x0 - cx, -half), Math.max(y0 - cy, -half), Math.min(x1 - cx, half), Math.min(y1 - cy, half)])
          .filter(([x0, y0, x1, y1]) => x0 < x1 && y0 < y1);
        const hooks = (feature.doors ?? []).map((door) => doorSpot(feature, door))
          .filter((d) => d.x >= cx - half && d.x < cx + half && d.y >= cy - half && d.y < cy + half)
          .map((d) => ({ ...d, x: d.x - cx, y: d.y - cy }));
        const footprint = solids.length
          ? [Math.min(...solids.map((s) => s[0])), Math.min(...solids.map((s) => s[1])),
            Math.max(...solids.map((s) => s[2])), Math.max(...solids.map((s) => s[3]))]
          : [0, 0, 0, 0];
        number++;
        tiles[`g${String(number).padStart(2, "0")}`] = {
          ...BASE_TILES.a05, heights: "0000", base: "a05", footprint, feature: "group",
          featureIndex, col, row, cols, rows, solids, hooks,
        };
      }
    }
  });
  return tiles;
}

// Placed, its height, adjacent, its height, what the corner becomes, and its height.
// Stock ttr01 rules for Grass and Trees, with Floor and Wall in their place.
export const HEIGHT_RULES = [
  ["Floor", 0, "Floor", 0, "Floor", 0], ["Floor", 0, "Floor", 1, "Floor", 1],
  ["Floor", 0, "Wall", 0, "Wall", 0], ["Floor", 0, "Wall", 1, "Floor", 1],
  ["Floor", 1, "Floor", 0, "Floor", 0], ["Floor", 1, "Floor", 1, "Floor", 1],
  ["Floor", 1, "Wall", 0, "Wall", 0], ["Wall", 0, "Floor", 0, "Floor", 0],
  ["Wall", 0, "Floor", 1, "Floor", 1], ["Wall", 0, "Wall", 0, "Wall", 0],
  ["Wall", 0, "Wall", 1, "Wall", 1], ["Wall", 1, "Floor", 0, "Floor", 1],
  ["Wall", 1, "Wall", 0, "Wall", 0],
];

export const tilesFor = (spec) => ({
  ...BASE_TILES,
  ...(spec.doors ? DOOR_TILES : {}),
  ...(spec.heights ? { ...HEIGHT_TILES, ...FEATURE_TILES } : {}),
  ...groupTiles(spec),
  ...terrainTiles(spec),
  ...roadTiles(spec),
});

const TERRAIN_LETTERS = "abc";

/** Corner letter for each terrain name. Extra terrains get lowercase letters. */
export function terrainNames(spec) {
  const names = { W: "Wall", F: "Floor" };
  (spec.terrains ?? []).forEach((terrain, i) => { names[TERRAIN_LETTERS[i]] = terrain.name; });
  return names;
}

const rotations = (text) => [0, 1, 2, 3].map((k) => text.slice(k) + text.slice(0, k));

/** Every corner layout a set of terrains can make, once each, ignoring rotation. */
export function terrainLayouts(spec) {
  const letters = Object.keys(terrainNames(spec));
  const layouts = new Set();
  for (const a of letters) for (const b of letters) for (const c of letters) for (const d of letters) {
    layouts.add(rotations(a + b + c + d).sort()[0]);
  }
  return [...layouts];
}

/**
 * Tiles for layouts that use an extra terrain. Only Wall and liquids block walking, and both fill
 * the same cells, so each one borrows the path node of the base tile with the same shape of walls, turned to line up with it.
 */
function terrainTiles(spec) {
  if (!spec.terrains?.length) return {};
  const tiles = {};
  const base = Object.values(BASE_TILES);
  const wet = liquidLetters(spec);
  const walls = (corners) => [...corners].map((c) => (c === "W" || wet.includes(c) ? "W" : "F")).join("");
  terrainLayouts(spec).filter((layout) => /[a-z]/.test(layout)).forEach((layout, i) => {
    const corners = rotations(layout).find((r) => base.some((t) => t.corners === walls(r)));
    const shape = base.find((t) => t.corners === walls(corners));
    tiles[`t${String(i + 1).padStart(2, "0")}`] = { ...shape, corners, heights: "0000", painted: true };
  });
  return tiles;
}

// Each base tile with the edges a road can use, since a road runs between two Floor corners.
// The first row is every shape stock has on open ground: dead end, bend, straight, T and cross.
const ROAD_LAYOUTS = [
  ["a05", ["T", "TR", "TB", "TRB", "TRBL"]],
  ["a04", ["R", "B", "RB"]],
  ["a02", ["L"]],
];
// On a straight cliff a road can end at either side, or climb it. Stock has no others, because
// the road would have to change level in the middle of a junction.
const ROAD_CLIFF_LAYOUTS = ["L", "R", "LR"];

/** Road tiles for each crosser. Each is a plain tile with a strip painted on it. */
function roadTiles(spec) {
  const tiles = {};
  let number = 0;
  (spec.crossers ?? []).forEach((crosser, index) => {
    const half = crosser.width / 2;
    const add = (baseKey, base, roadEdges, extra) => {
      const reach = (edge, far) => (roadEdges.includes(edge) ? far : 0);
      number++;
      tiles[`r${String(number).padStart(2, "0")}`] = {
        ...base, heights: base.heights ?? "0000", base: baseKey, crosser: index, roadEdges,
        footprint: [Math.min(-half, reach("L", -5)), Math.min(-half, reach("B", -5)),
          Math.max(half, reach("R", 5)), Math.max(half, reach("T", 5))],
        ...extra,
      };
    };
    for (const [key, shapes] of ROAD_LAYOUTS) {
      for (const shape of shapes) add(key, BASE_TILES[key], shape, { painted: true });
    }
    // a bridge: from the land into the liquid, and over it. Its path nodes are those of a door in a wall of that shape
    for (const [key, tile] of Object.entries(terrainTiles(spec))) {
      const wet = [0, 1, 2, 3].map((i) => tile.corners[i] === tile.corners[(i + 1) % 4] && liquidLetters(spec).includes(tile.corners[i]));
      const land = [0, 1, 2, 3].map((i) => tile.corners[i] === "F" && tile.corners[(i + 1) % 4] === "F");
      if (wet.every(Boolean)) add(key, tile, "TB", { pathNode: DOOR_TILES.d07.pathNode, orientation: DOOR_TILES.d07.orientation });
      else if (wet.some((over, i) => over && land[(i + 2) % 4])) {
        add(key, tile, wet[0] || wet[2] ? "TB" : "RL", { pathNode: DOOR_TILES.d01.pathNode, orientation: DOOR_TILES.d01.orientation });
      }
    }
    if (spec.heights) {
      for (const shape of ROAD_CLIFF_LAYOUTS) {
        add("h01", HEIGHT_TILES.h01, shape, shape === "LR" ? { ramp: true, pathNode: "F" } : {});
      }
    }
  });
  return tiles;
}

/** Everything placed from the palette, with its tile keys in stock order. */
export function groupsOf(spec) {
  const builtIn = spec.heights
    ? Object.entries(FEATURE_TILES).map(([key, t]) => ({ name: t.group, strref: t.strref, rows: 1, cols: 1, keys: [key] }))
    : [];
  const tiles = Object.entries(groupTiles(spec));
  const custom = (spec.features ?? []).map((feature, index) => ({
    name: feature.name,
    strref: feature.strref,
    label: spec.paletteLabels ? feature.name : undefined,
    rows: feature.size[1],
    cols: feature.size[0],
    keys: tiles.filter(([, t]) => t.featureIndex === index).map(([key]) => key),
  })).filter((_, index) => !spec.features[index].strewn); // in no group, so the toolset takes it for plain floor
  return [...builtIn, ...custom];
}

/** Every door hook on a tile: one per Doorway edge, then any set by a feature. */
export const hooksOf = (tile) => [
  ...[...tile.doors].map((edge) => ({ ...DOOR_HOOKS[edge], level: 0 })),
  ...(tile.hooks ?? []),
];

// Hook position and facing per edge, from stock tiles.
export const DOOR_HOOKS = {
  T: { x: 0, y: 5, orientation: 0 },
  R: { x: 5, y: 0, orientation: 270 },
  B: { x: 0, y: -5, orientation: 180 },
  L: { x: -5, y: 0, orientation: 90 },
};

// Sample painted map for the demo render: one letter per tile corner.
export const DEMO_MAP = [
  "WWWWWWWW",
  "WFFFWWWW",
  "WFFFWFFW",
  "WFFFFFFW",
  "WWWWFWFW",
  "WWFFWFFW",
  "WWWWWWWW",
];

// Demo doorways as "row,col": edges. Each door lists both tiles that share it.
export const DEMO_DOORS = { "1,3": "R", "1,4": "L", "3,2": "B", "4,2": "T" };

// Sample map for the height preview, one character per tile corner.
export const HEIGHT_DEMO = {
  terrain: [
    "FFFFFFFF",
    "FFFFFFFF",
    "FFFFFFFF",
    "FFFFFFFF",
    "FFFFFFFF",
    "FFFFFFFF",
  ],
  levels: [
    "00000000",
    "00111100",
    "00111100",
    "00111100",
    "00111100",
    "00000000",
  ],
  // "row,col": tile placed in place of the plain cliff
  features: { "2,1": "s01", "2,5": "l01" },
};

// Sample street map. Roads are per tile, terrain per corner. Lowercase needs an extra terrain.
export const STREET_DEMO = {
  roads: [
    "...#...",
    "...#...",
    "#######",
    "...#.#.",
    "...##..",
  ],
  terrain: [
    "WWWFFaaa",
    "WWWFFaaa",
    "FFFFFFFF",
    "FFFFFFFF",
    "FFFFFFFF",
    "FFFFFFFF",
  ],
};

// Walkable rows of surfacemat.2da.
export const SURFACES = {
  Dirt: 1, Grass: 3, Stone: 4, Wood: 5, Carpet: 9, Metal: 10, Puddles: 11,
  Swamp: 12, Mud: 13, Leaves: 14, Snow: 19, Sand: 20,
};

// And rows that nobody walks on. Stock water and lava use them.
export const LIQUIDS = { water: 17, lava: 15 };

/** The corner letters of the grounds that are a liquid. */
export const liquidLetters = (spec) => (spec.terrains ?? []).flatMap((t, i) => (t.liquid ? [TERRAIN_LETTERS[i]] : []));

export const STOCK_PREFIXES = new Set([
  "dag01", "tbw01", "tcm02", "tcn01", "tdc01", "tde01", "tdm01", "tdr01", "tdt01", "tib01", "tic01",
  "tid01", "tii01", "tin01", "tms01", "tni01", "tni02", "tno01", "trm02", "trs02", "tds01", "tss13",
  "tsw01", "ttd01", "tti01", "ttf01", "ttf02", "ttr01", "tts01", "tts02", "ttu01", "ttz01", "twc03",
]);

/** Same 3x3 grid as build_tileset.py; col/row 0 is bottom left. */
export function cellIsWall(corners, col, row) {
  const [tl, tr, br, bl] = [...corners].map((c) => c === "W");
  const grid = {
    "0,2": tl, "2,2": tr, "2,0": br, "0,0": bl,
    "1,2": tl && tr, "2,1": tr && br, "1,0": bl && br, "0,1": tl && bl,
    "1,1": tl && tr && br && bl,
  };
  return grid[`${col},${row}`];
}
