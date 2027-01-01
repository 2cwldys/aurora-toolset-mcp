// tileset.json format. Nothing here assumes a theme: the same fields describe
// a crypt, a forest cave or a starship deck.
import path from "node:path";
import { z } from "zod";
import { glbTriangles, measureModel } from "./glb.js";
import { LIQUIDS, SURFACES, STOCK_PREFIXES, TILE_SIZE, partRect, solidRect } from "./tiles.js";

const MIN_DOOR_WALL = 3.5;
const MAX_TRIANGLES = 20000;

const unit = z.number().min(0).max(1);
const color = z.array(unit).length(3).describe("RGB, each 0 to 1");

const Texture = z.strictObject({
  pattern: z.enum(["blocks", "planks", "panels", "rough", "solid"]).describe(
    "blocks: masonry, brick, paving, tile. planks: boards (walls and trim only). " +
    "panels: riveted plates. rough: dirt, sand, snow, concrete, bare rock. solid: plain colour.",
  ),
  size: z.literal([256, 512, 1024]).describe("Texture size in pixels"),
  rows: z.int().min(1).max(16).describe("Joints down one 5m texture repeat"),
  cols: z.int().min(1).max(16).describe("Joints across one 5m texture repeat"),
  stagger: z.boolean().describe("Offset alternate rows, like brickwork"),
  tint: color.describe("Main surface colour"),
  mortar: color.describe("Joint or speckle colour"),
  joint: z.int().min(1).max(12).describe("Joint width in pixels"),
  seed: z.int().min(1).max(9999),
});

const Geometry = z.strictObject({
  wallHeight: z.number().min(2).max(10).describe("Visible wall height in metres"),
  plinthHeight: z.number().min(0.1).max(1.5),
  plinthDepth: z.number().min(0.02).max(0.2),
  corniceHeight: z.number().min(0.05).max(1),
  corniceDepth: z.number().min(0.02).max(0.2),
  pillarRadius: z.number().min(0.1).max(0.45).describe("Half-width of the corner pillars"),
  pilasters: z.boolean().describe("Add a column to the middle of long walls"),
  glowStrip: z.strictObject({
    height: z.number().min(0.5).max(9.5).describe("Height of the strip on the wall"),
    color,
  }).nullable().describe("A self-lit strip along walls (lava seam, runes, neon), or null"),
});

const Core = {
  name: z.string().min(1).max(40).describe("Name shown in the toolset"),
  description: z.string().min(1).max(120),
  interior: z.boolean().describe("true for indoor or underground areas"),
  floorSurface: z.enum(Object.keys(SURFACES)).describe("Footstep sound and walkmesh surface"),
  doors: z.boolean().describe("Add doorway tiles, so areas can be split into rooms"),
  geometry: Geometry,
};

/** What the AI writes. Every field is required so nothing is left to chance. */
export const DesignSchema = z.strictObject({
  ...Core,
  textures: z.strictObject({ floor: Texture, wall: Texture, trim: Texture, cap: Texture }),
});

const UserTexture = Texture.extend({
  file: z.string().optional().describe("Your own image, relative to the tileset folder"),
  meters: z.union([z.literal(5), z.literal(10)]).optional().describe("How much one picture covers from side to side. 10 is a whole tile, for large shapes that one would see again every 5. Left out: 5"),
});

const material = z.enum(["floor", "wall", "trim", "cap", "glow"]);
const place = {
  x: z.number().describe("Metres from the centre of the group, x to the right"),
  y: z.number().describe("Metres from the centre of the group, y up the map"),
  z: z.number().min(0).max(30).default(0).describe("Height of the part's underside"),
  material,
};
const Part = z.discriminatedUnion("shape", [
  z.strictObject({
    shape: z.literal("box"), ...place,
    width: z.number().min(0.05).max(40), depth: z.number().min(0.05).max(40), height: z.number().min(0.05).max(30),
    solid: z.boolean().default(true).describe("Blocks walking"),
  }),
  z.strictObject({
    shape: z.literal("cylinder"), ...place,
    radius: z.number().min(0).max(20), radiusTop: z.number().min(0).max(20), height: z.number().min(0.05).max(30),
    sides: z.number().int().min(3).max(24).default(8),
    solid: z.boolean().default(true).describe("Blocks walking"),
  }),
  z.strictObject({
    shape: z.literal("roof"), ...place,
    width: z.number().min(0.05).max(40), depth: z.number().min(0.05).max(40), height: z.number().min(0.05).max(30),
    ridge: z.enum(["x", "y"]).describe("Which way the ridge runs"),
    overhang: z.number().min(0).max(2).default(0.3),
    solid: z.boolean().default(false).describe("Blocks walking"),
  }),
  z.strictObject({
    shape: z.literal("model"),
    file: z.string().regex(/^[^:]+\.glb$/i).describe("A .glb made in Blender, relative to the tileset folder. In metres, standing on z=0, -y is the front"),
    x: place.x.default(0), y: place.y.default(0), z: place.z,
    turn: z.number().default(0).describe("Degrees counterclockwise"),
    scale: z.number().min(0.001).max(1000).default(1),
    solid: z.boolean().default(true).describe("Blocks walking on the ground it covers up to 2m high. For other shapes: false, and blockers"),
  }),
  z.strictObject({
    shape: z.literal("blocker"), x: place.x, y: place.y,
    width: z.number().min(0.05).max(40), depth: z.number().min(0.05).max(40),
  }).transform((part) => ({ ...part, z: 0, height: MIN_DOOR_WALL, solid: true }))
    .describe("Invisible: ground nobody can walk on. A door of a model can sit on its side"),
]);

/** Models are measured from their files. The result stays out of what is saved. */
function measureModels(spec, dir) {
  const problems = [];
  for (const feature of spec.features ?? []) {
    feature.parts.forEach((part, i) => {
      if (part.shape !== "model") return;
      const label = `features.${feature.name}: part ${i}`;
      const file = path.resolve(dir ?? ".", part.file);
      if (dir && path.relative(dir, file).startsWith("..")) {
        problems.push(`${label}: ${part.file} has to be inside the tileset's folder.`);
        return;
      }
      try {
        Object.defineProperty(part, "measured", { value: measureModel(part, glbTriangles(file)), enumerable: false });
      } catch (error) {
        problems.push(`${label}: ${error.code === "ENOENT" ? `there is no ${part.file} in the tileset's folder` : error.message}`);
        return;
      }
      const { bottom, footprint, triangles } = part.measured;
      if (triangles > MAX_TRIANGLES) problems.push(`${label}: ${triangles} triangles. At most ${MAX_TRIANGLES}, and a few thousand is better.`);
      if (bottom < -2) problems.push(`${label}: it reaches ${(-bottom).toFixed(1)}m below the ground. Put its floor at z=0 in Blender.`);
      if (part.solid && !footprint) problems.push(`${label}: it is solid but nothing of it is near the ground.`);
    });
  }
  return problems;
}

/** A building, plant or prop placed from the palette. It replaces plain Floor tiles. */
const Feature = z.strictObject({
  name: z.string().regex(/^[A-Za-z0-9 _-]{1,32}$/).describe("Name inside the .set"),
  strref: z.number().int().min(0).default(63344).describe("Stock text shown in the palette without paletteLabels, such as 63344 for House"),
  size: z.tuple([z.number().int().min(1).max(4), z.number().int().min(1).max(4)]).default([1, 1]).describe("Columns and rows of tiles"),
  parts: z.array(Part).min(1).max(40),
  strewn: z.boolean().optional().describe("One more look of the plain floor, which the toolset paints at random, and nothing for the palette. Only for what people walk over"),
  doors: z.array(z.strictObject({
    part: z.number().int().min(0).describe("Index of the box the door is cut into"),
    side: z.enum(["N", "E", "S", "W"]),
    offset: z.number().default(0).describe("Metres along the face from its middle"),
  })).max(8).optional(),
});

const reserved = new Set(["wall", "floor", "doorway", "eraser", "raiselower"]);
const brushName = z.string().regex(/^[A-Za-z]{1,16}$/).describe("Single word. The palette brush uses it in lowercase");

/** Loose stones and earth end as they like, what was laid with a line ends as cut. */
const Edge = z.enum(["soft", "straight"]).optional()
  .describe("soft: single stones stick out and the ground creeps in. straight: as cut with a ruler. Left out: soft for pictures, blocks and rough");
export const isSoft = (item) => (item.edge ?? (item.texture.file || ["blocks", "rough"].includes(item.texture.pattern) ? "soft" : "straight")) === "soft";

/** A road or similar strip, painted from tile edge to tile edge. */
const Crosser = z.strictObject({
  name: brushName,
  strref: z.number().int().min(0).describe("Stock text shown in the palette, such as 63641 for Road"),
  width: z.number().min(1).max(4.5).default(4).describe("Metres across"),
  surface: z.enum(Object.keys(SURFACES)).describe("Footstep sound and walkmesh surface"),
  texture: UserTexture,
  edge: Edge,
});

/** Water, lava or the like in a bed. The ground around it goes down to the bed, and nobody walks in. */
const Liquid = z.strictObject({
  kind: z.enum(Object.keys(LIQUIDS)).describe("lava shines by itself"),
  file: z.string().describe("Its picture, relative to the tileset folder"),
  game: z.string().regex(/^[a-z0-9_]{1,16}$/).optional().describe("The game's own picture that the models name, such as ttr01_water01, which moves by itself. file is only for the previews then"),
  depth: z.number().min(0.4).max(5).default(1.2).describe("Metres from the ground to the bed"),
  level: z.number().min(0.05).max(2).default(0.2).describe("Metres from the ground down to the liquid"),
  deck: z.strictObject({
    file: z.string().describe("Its picture, relative to the tileset folder"),
    surface: z.enum(Object.keys(SURFACES)).describe("Footstep sound and walkmesh surface"),
  }).optional().describe("What the bridges are made of where roads go over the liquid. Left out: they look like the road"),
});

/** Another ground, such as a plaza or grass, or a liquid. */
const Terrain = z.strictObject({
  name: brushName,
  strref: z.number().int().min(0).describe("Stock text shown in the palette, such as 9312 for Plaza"),
  surface: z.enum(Object.keys(SURFACES)).describe("Footstep sound and walkmesh surface"),
  texture: UserTexture.describe("With a liquid: its bed and its banks"),
  edge: Edge,
  liquid: Liquid.optional(),
});

/** Rules for roads and terrains that a schema can't express. */
function groundProblems(spec) {
  const problems = [];
  const lists = [...(spec.crossers ?? []).map((c) => [`crossers.${c.name}`, c]), ...(spec.terrains ?? []).map((t) => [`terrains.${t.name}`, t])];
  const seen = new Set();
  for (const [label, item] of lists) {
    const name = item.name.toLowerCase();
    if (reserved.has(name) || seen.has(name)) problems.push(`${label}: this name is already in use.`);
    seen.add(name);
    if (!item.texture.file) problems.push(...floorTextureProblems(item.texture, `${label}.texture`));
  }
  for (const { name, liquid } of spec.terrains ?? []) {
    if (liquid && name !== spec.terrains.find((t) => t.liquid).name) problems.push(`terrains.${name}: one liquid for each tileset, for two of them would meet without a shore.`);
    if (liquid && liquid.level > liquid.depth - 0.2) problems.push(`terrains.${name}: the liquid must stand at least 0.2m over its bed.`);
  }
  if (spec.terrains?.length && spec.heights) {
    problems.push("terrains: extra terrains don't work with heights yet, because there are no cliff tiles for them.");
  }
  return problems;
}

const EDGE_CLEARANCE = 0.5;
const DOOR_CLEARANCE = 1.35;
const DOOR_DEPTH = 2;

/** Rules for features that a schema can't express. */
function featureProblems(spec) {
  const problems = [];
  const names = new Set();
  (spec.features ?? []).forEach((feature) => {
    const label = `features.${feature.name}`;
    if (names.has(feature.name)) problems.push(`${label}: two features share this name.`);
    names.add(feature.name);
    if (feature.strewn && (feature.size[0] * feature.size[1] !== 1 || feature.doors?.length || feature.parts.some((part) => part.solid && solidRect(part) !== null))) {
      problems.push(`${label}: what is strewn over the floor is one tile large and has no door, and people walk over all of it.`);
    }
    const halfX = (feature.size[0] * TILE_SIZE) / 2;
    const halfY = (feature.size[1] * TILE_SIZE) / 2;
    feature.parts.forEach((part, i) => {
      if (part.solid && solidRect(part) === null) return;
      const [x0, y0, x1, y1] = partRect(part);
      const [sx0, sy0, sx1, sy1] = part.solid ? solidRect(part) : [0, 0, 0, 0];
      // tiles can't draw past their edges, so anything further out would be cut off
      if (x0 < -halfX || y0 < -halfY || x1 > halfX || y1 > halfY) problems.push(`${label}: part ${i} runs outside the group.`);
      if (part.solid && (sx0 < -halfX + EDGE_CLEARANCE || sy0 < -halfY + EDGE_CLEARANCE
        || sx1 > halfX - EDGE_CLEARANCE || sy1 > halfY - EDGE_CLEARANCE)) {
        problems.push(`${label}: solid part ${i} must stay ${EDGE_CLEARANCE}m inside the group, so the ground around it isn't changed.`);
      }
      if (part.material === "glow" && !spec.geometry.glowStrip) problems.push(`${label}: part ${i} uses glow, which needs geometry.glowStrip.`);
    });
    const sides = new Set();
    (feature.doors ?? []).forEach((door, i) => {
      const part = feature.parts[door.part];
      const key = `${door.part}${door.side}`;
      if (sides.has(key)) problems.push(`${label}: door ${i} shares a face with another door.`);
      sides.add(key);
      const cut = ["box", "blocker"].includes(part?.shape) && part.z === 0 && part.height >= MIN_DOOR_WALL;
      if (!part?.solid || !(cut || part.shape === "model")) {
        problems.push(`${label}: door ${i} needs a solid box on the ground at least ${MIN_DOOR_WALL}m tall, a solid model or a blocker.`);
        return;
      }
      const [x0, y0, x1, y1] = solidRect(part);
      const [along, through] = door.side === "N" || door.side === "S" ? [x1 - x0, y1 - y0] : [y1 - y0, x1 - x0];
      if (Math.abs(door.offset) + DOOR_CLEARANCE > along / 2) problems.push(`${label}: door ${i} doesn't fit on its face.`);
      if (through < DOOR_DEPTH) problems.push(`${label}: door ${i} needs a box at least ${DOOR_DEPTH}m deep.`);
    });
  });
  return problems;
}

/** Every texture of a design, with the name that its file in the hak ends with, and whether it lies on the ground, where tiles are turned. */
export const texturesOf = (spec) => [
  ...Object.entries(spec.textures).map(([key, texture]) => ({ key, label: `textures.${key}`, texture, ground: key === "floor" })),
  ...(spec.crossers ?? []).map((c, i) => ({ key: `x${i}`, label: `crossers.${c.name}`, texture: c.texture, ground: true })),
  ...(spec.terrains ?? []).map((t, i) => ({ key: `t${i}`, label: `terrains.${t.name}`, texture: t.texture, ground: true })),
];

/** What sits on disk: the same design plus the prefix and optional artwork. */
export const TilesetSchema = z.strictObject({
  prefix: z.string().regex(/^[a-z][a-z0-9]{2}\d{2}$/, "five characters such as ztf01"),
  hak: z.string().regex(/^[a-z0-9_]{1,16}$/, "lowercase letters, digits and underscores, at most 16")
    .optional().describe("Hak filename without .hak. Defaults to the tileset name"),
  heights: z.strictObject({
    step: z.number().int().min(2).max(6).describe("Metres per raise. Stock uses 5, and 6 keeps stairs at 45 degrees"),
  }).optional().describe("Adds the Raise/Lower brush, cliff tiles, stairs and a lift"),
  features: z.array(Feature).max(60).optional().describe("Buildings, plants and props for the palette"),
  crossers: z.array(Crosser).max(3).optional().describe("Roads and similar strips, each with its own brush"),
  terrains: z.array(Terrain).max(2).optional().describe("Extra walkable grounds, each with its own brush"),
  paletteLabels: z.boolean().optional().describe("Show each feature's own name in the palette, not the stock text of its strref"),
  ...Core,
  textures: z.strictObject({ floor: UserTexture, wall: UserTexture, trim: UserTexture, cap: UserTexture }),
});

/** Ground textures turn with their tiles, so they have to look the same after a quarter turn. */
function floorTextureProblems(texture, label) {
  const problems = [];
  if (texture.pattern === "planks") {
    problems.push(`${label}: planks change direction when a tile rotates, so seams show. Use blocks, panels, rough or solid.`);
  }
  if (["blocks", "panels"].includes(texture.pattern) && (texture.rows !== texture.cols || texture.stagger)) {
    problems.push(`${label}: rows must equal cols with no stagger, or the joints won't line up when tiles rotate.`);
  }
  return problems;
}

/** Rules a schema can't express. Returns a list of problems. */
export function designProblems(design) {
  const problems = [];
  const floor = design.textures.floor;
  if (!floor.file) problems.push(...floorTextureProblems(floor, "textures.floor"));
  const g = design.geometry;
  if ((design.doors || design.heights) && g.wallHeight < MIN_DOOR_WALL) {
    problems.push(`geometry.wallHeight: doors are 3m tall, so walls need to be at least ${MIN_DOOR_WALL}m.`);
  }
  if (g.plinthHeight + g.corniceHeight >= g.wallHeight - 0.5) {
    problems.push("geometry: plinth and cornice leave no room for the wall.");
  }
  if (g.glowStrip && g.glowStrip.height >= g.wallHeight - g.corniceHeight) {
    problems.push("geometry.glowStrip: the strip must sit below the cornice.");
  }
  if (g.glowStrip && g.glowStrip.height <= g.plinthHeight) {
    problems.push("geometry.glowStrip: the strip must sit above the plinth.");
  }
  return problems;
}

/** dir: the tileset's folder, which the files of its models are relative to. */
export function parseTileset(raw, label = "tileset.json", dir = undefined) {
  const result = TilesetSchema.safeParse(raw);
  if (!result.success) {
    throw new Error(`${label}:\n${z.prettifyError(result.error)}`);
  }
  const broken = measureModels(result.data, dir);
  if (broken.length) throw new Error(`${label}:\n${broken.join("\n")}`);
  const problems = [...designProblems(result.data), ...featureProblems(result.data), ...groundProblems(result.data)];
  if (STOCK_PREFIXES.has(result.data.prefix)) {
    problems.push(`prefix ${result.data.prefix} belongs to a stock game tileset.`);
  }
  if (problems.length) throw new Error(`${label}:\n${problems.join("\n")}`);
  return result.data;
}

const stone = (size, rows, cols, stagger, tint, mortar, joint, seed) => ({
  pattern: "blocks", size, rows, cols, stagger, tint, mortar, joint, seed,
});

/** Neutral starting point for `tileforge new`. */
export function starterDesign(name) {
  return {
    name,
    description: "Wall and floor tileset",
    interior: true,
    floorSurface: "Stone",
    doors: true,
    geometry: {
      wallHeight: 5, plinthHeight: 0.4, plinthDepth: 0.12, corniceHeight: 0.25,
      corniceDepth: 0.1, pillarRadius: 0.3, pilasters: true, glowStrip: null,
    },
    textures: {
      floor: stone(1024, 4, 4, false, [0.5, 0.46, 0.41], [0.13, 0.12, 0.1], 4, 11),
      wall: stone(1024, 8, 4, true, [0.47, 0.46, 0.46], [0.11, 0.11, 0.12], 4, 23),
      trim: stone(512, 2, 2, false, [0.66, 0.63, 0.58], [0.14, 0.13, 0.12], 5, 37),
      cap: stone(256, 2, 2, false, [0.05, 0.05, 0.055], [0.02, 0.02, 0.025], 3, 41),
    },
  };
}
