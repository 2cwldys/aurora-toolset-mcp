import assert from "node:assert/strict";
import http from "node:http";
import { after, before, test } from "node:test";
import Anthropic from "@anthropic-ai/sdk";
import { designFromBrief } from "../lib/ai.js";
import { hakFile, minimapFile, paletteFile, readHak, setFile } from "../lib/aurora.js";
import { hakClashes, hakName } from "../lib/project.js";
import { designProblems, parseTileset, starterDesign } from "../lib/spec.js";
import { BASE_TILES, groupTiles, groupsOf, terrainLayouts, tilesFor } from "../lib/tiles.js";

const starter = () => ({ prefix: "ztf99", ...starterDesign("Test Set") });

test("hak is named after the theme and fits the resref limit", () => {
  assert.equal(hakName({ name: "Timber Hall" }), "timber_hall");
  assert.equal(hakName({ name: "Neon Back-Alley: Upper Level" }), "neon_back_alley");
  assert.equal(hakName({ name: "Timber Hall", hak: "my_hall" }), "my_hall");
  assert.ok(hakName({ name: "A".repeat(40) }).length <= 16);
});

test("two tilesets can't build the same hak", () => {
  const market = { prefix: "ztf10", name: "Moonlight Street Market" };
  const alley = { prefix: "ztf11", name: "Moonlight Street Alley" };
  assert.equal(hakClashes([market, alley]).length, 1);
  assert.deepEqual(hakClashes([market, { ...alley, hak: "moon_alley" }]), []);
});

test("a hak name the game can't load is refused", () => {
  assert.throws(() => parseTileset({ ...starter(), hak: "Has Spaces" }));
  assert.throws(() => parseTileset({ ...starter(), hak: "a_name_longer_than_sixteen" }));
  assert.equal(parseTileset({ ...starter(), hak: "ok_name" }).hak, "ok_name");
});

test("hak round trip keeps names and contents", () => {
  const resources = [
    { name: "b_model", ext: "mdl", data: Buffer.from("two") },
    { name: "a_set", ext: "set", data: Buffer.from("one") },
  ];
  const hak = readHak(hakFile(resources));
  assert.equal(hak.get("a_set.set").toString(), "one");
  assert.equal(hak.get("b_model.mdl").toString(), "two");
});

test("hak refuses names the game can't load", () => {
  assert.throws(() => hakFile([{ name: "a_name_longer_than_sixteen", ext: "mdl", data: Buffer.alloc(1) }]));
  assert.throws(() => hakFile([{ name: "UPPER", ext: "mdl", data: Buffer.alloc(1) }]));
});

test(".set has CRLF endings and a colon-safe display name", () => {
  const text = setFile({ ...starter(), name: "Ruins: Upper", description: "Old stone" }).toString("ascii");
  assert.ok(!text.replace(/\r\n/g, "").includes("\n"));
  assert.match(text, /UnlocalizedName=Ruins - Upper \(ztf99\): Old stone\r\n/);
});

test("heights turn on the stock raise/lower setup", () => {
  const text = setFile({ ...starter(), interior: false, heights: { step: 4 } }).toString("ascii");
  assert.match(text, /HasHeightTransition=1\r\n/);
  assert.match(text, /Transition=4\r\n/);
  assert.match(text, /Border=Floor\r\nDefault=Floor\r\n/);
  assert.match(text, /\[PRIMARY RULES\]\r\nCount=13/);
  assert.match(text, /\[GROUPS\]\r\nCount=2/);
  assert.match(text, /Name=Stairs\r\nStrRef=63483/);
  assert.match(text, /Name=Lift\r\nStrRef=63327/);
  assert.match(text, /Z=4\.00\r\nOrientation=90\.0/);
  const palette = paletteFile({ doors: true, heights: { step: 4 }, prefix: "ztf99" });
  for (const name of ["raiselower", "ztf99_s01_01", "ztf99_l01_01"]) assert.ok(palette.includes(name), name);
});

test("a tileset without heights keeps the flat setup", () => {
  const text = setFile(starter()).toString("ascii");
  assert.match(text, /HasHeightTransition=0\r\n/);
  assert.match(text, /Transition=3\r\n/);
  assert.match(text, /\[PRIMARY RULES\]\r\nCount=4/);
  assert.match(text, /\[GROUPS\]\r\nCount=0/);
  assert.ok(!paletteFile({ doors: true }).includes("raiselower"));
});

test("a height step outside the safe range is refused", () => {
  assert.throws(() => parseTileset({ ...starter(), heights: { step: 7 } }));
  assert.throws(() => parseTileset({ ...starter(), heights: { step: 1 } }));
  assert.equal(parseTileset({ ...starter(), heights: { step: 5 } }).heights.step, 5);
});

const house = () => ({
  name: "House", strref: 63344, size: [2, 2],
  parts: [{ shape: "box", x: 0, y: 0, width: 12, depth: 10, height: 4, material: "wall" }],
  doors: [{ part: 0, side: "S", offset: 0 }],
});
const withFeature = (feature) => ({ ...starter(), features: [feature] });

test("a feature becomes one tile per cell, bottom row first", () => {
  const spec = parseTileset(withFeature(house()));
  const [group] = groupsOf(spec);
  assert.deepEqual([group.rows, group.cols, group.keys.length], [2, 2, 4]);
  const tiles = groupTiles(spec);
  assert.deepEqual(group.keys.map((key) => [tiles[key].col, tiles[key].row]), [[0, 0], [1, 0], [0, 1], [1, 1]]);
  assert.deepEqual(tiles.g01.solids, [[-1, 0, 5, 5]].map(([a, b, c, d]) => [a, b, c, d]));
  assert.match(setFile(spec).toString("ascii"), /Name=House\r\nStrRef=63344\r\nRows=2\r\nColumns=2\r\nTile0=\d+\r\nTile1=\d+\r\nTile2=\d+\r\nTile3=\d+\r\n/);
});

test("a door lands on the tile holding it, on its face", () => {
  const tiles = groupTiles(parseTileset(withFeature(house())));
  const hooks = Object.values(tiles).flatMap((t) => t.hooks);
  assert.equal(hooks.length, 1);
  assert.deepEqual([hooks[0].y, hooks[0].orientation, hooks[0].out], [0, 180, [0, -1]]);
});

test("palette puts 1x1 features and larger groups in their stock sections", () => {
  const spec = parseTileset({ ...starter(), features: [house(), { ...house(), name: "Hut", size: [1, 1], doors: undefined, parts: [{ shape: "box", x: 0, y: 0, width: 4, depth: 4, height: 3, material: "wall" }] }] });
  const palette = paletteFile(spec);
  assert.ok(palette.includes("ztf99_g01_01"));
  assert.ok(palette.includes("ztf99_g05_01"));
  assert.ok(!palette.includes("ztf99_g02_01"), "only a group's first tile is listed");
});

test("custom palette names only appear when asked for", () => {
  const spec = parseTileset(withFeature(house()));
  assert.ok(!paletteFile(spec).includes("NAME"));
  const labelled = paletteFile({ ...spec, paletteLabels: true });
  assert.ok(labelled.includes("NAME") && labelled.includes("House"));
});

test("features that would break the ground around them are refused", () => {
  const parts = (part) => withFeature({ ...house(), doors: undefined, parts: [part] });
  const box = { shape: "box", x: 0, y: 0, width: 4, depth: 4, height: 3, material: "wall" };
  assert.throws(() => parseTileset(parts({ ...box, width: 19.5 })), /stay 0.5m inside/);
  assert.throws(() => parseTileset(parts({ ...box, x: 12 })), /outside the group/);
  assert.throws(() => parseTileset(parts({ ...box, material: "glow" })), /needs geometry.glowStrip/);
});

test("doors that can't be cut are refused", () => {
  const door = (changes, part = {}) => withFeature({ ...house(), parts: [{ ...house().parts[0], ...part }], doors: [{ ...house().doors[0], ...changes }] });
  assert.throws(() => parseTileset(door({ offset: 5.5 })), /doesn't fit/);
  assert.throws(() => parseTileset(door({}, { depth: 1.5 })), /deep/);
  assert.throws(() => parseTileset(door({}, { height: 3 })), /solid box/);
  assert.throws(() => parseTileset(door({ part: 4 })), /solid box/);
});

const paving = { pattern: "blocks", size: 256, rows: 4, cols: 4, stagger: false, tint: [0.4, 0.4, 0.4], mortar: [0.2, 0.2, 0.2], joint: 2, seed: 1 };
const road = () => ({ name: "Road", strref: 63641, surface: "Stone", texture: paving });
const plaza = () => ({ name: "Plaza", strref: 9312, surface: "Stone", texture: paving });

test("a road adds its crosser, brush and every shape", () => {
  const spec = parseTileset({ ...starter(), interior: false, crossers: [road()] });
  const text = setFile(spec).toString("ascii");
  assert.match(text, /\[CROSSER TYPES\]\r\nCount=2\r\n\r\n\[CROSSER0\]\r\nName=Doorway/);
  assert.match(text, /\[CROSSER1\]\r\nName=Road\r\nStrRef=63641/);
  assert.match(text, /Border=Floor\r\nDefault=Floor/);
  const tiles = Object.values(tilesFor(spec)).filter((t) => t.roadEdges);
  assert.equal(tiles.length, 9);
  assert.ok(tiles.every((t) => [...t.roadEdges].every((edge) => {
    const ends = { T: [0, 1], R: [1, 2], B: [2, 3], L: [3, 0] }[edge];
    return ends.every((i) => t.corners[i] === "F");
  })), "a road only crosses an edge between two Floor corners");
  assert.ok(paletteFile(spec).includes("road"));
});

test("with heights, a road can also climb a cliff", () => {
  const spec = parseTileset({ ...starter(), interior: false, crossers: [road()], heights: { step: 5 } });
  const ramps = Object.values(tilesFor(spec)).filter((t) => t.ramp);
  assert.equal(ramps.length, 1);
  assert.deepEqual([ramps[0].roadEdges, ramps[0].pathNode, ramps[0].heights], ["LR", "F", "0110"]);
});

test("an extra terrain gets every layout and the stock rule table", () => {
  const spec = parseTileset({ ...starter(), terrains: [plaza()] });
  assert.equal(terrainLayouts(spec).length, 24);
  assert.equal(Object.values(tilesFor(spec)).filter((t) => t.painted).length, 18);
  const text = setFile(spec).toString("ascii");
  assert.match(text, /\[TERRAIN TYPES\]\r\nCount=3/);
  assert.match(text, /\[PRIMARY RULES\]\r\nCount=9/);
  assert.match(text, /Placed=Plaza\r\nPlacedHeight=0\r\nAdjacent=Wall\r\nAdjacentHeight=0\r\nChanged=Wall/);
  assert.ok(paletteFile(spec).includes("plaza"));
});

test("terrain tiles keep the path node of their wall shape", () => {
  const spec = parseTileset({ ...starter(), terrains: [plaza()] });
  for (const tile of Object.values(tilesFor(spec)).filter((t) => t.painted)) {
    const shape = Object.values(BASE_TILES).find((t) => t.corners === tile.corners.replace(/[^W]/g, "F"));
    assert.equal(tile.pathNode, shape.pathNode, tile.corners);
  }
});

test("grounds that can't work are refused", () => {
  const grain = { ...paving, pattern: "planks" };
  assert.throws(() => parseTileset({ ...starter(), crossers: [{ ...road(), texture: grain }] }), /planks/);
  assert.throws(() => parseTileset({ ...starter(), terrains: [{ ...plaza(), name: "Floor" }] }), /already in use/);
  assert.throws(() => parseTileset({ ...starter(), crossers: [road()], terrains: [{ ...plaza(), name: "Road" }] }), /already in use/);
  assert.throws(() => parseTileset({ ...starter(), terrains: [plaza()], heights: { step: 5 } }), /don't work with heights/);
});

const lake = (more = {}) => ({ ...plaza(), name: "Water", strref: 5631, surface: "Mud", liquid: { kind: "water", file: "art/water.png", game: "ttr01_water01", ...more } });

test("a liquid blocks the same cells as a wall, so its tiles take the path nodes of that shape", () => {
  const spec = parseTileset({ ...starter(), terrains: [lake(), plaza()] });
  const tiles = Object.values(tilesFor(spec)).filter((t) => t.painted);
  for (const tile of tiles) {
    const shape = Object.values(BASE_TILES).find((t) => t.corners === tile.corners.replace(/[^Wa]/g, "F").replaceAll("a", "W"));
    assert.equal(tile.pathNode, shape?.pathNode, tile.corners);
  }
  assert.ok(tiles.some((t) => t.corners === "aaaa" && t.pathNode === BASE_TILES.a06.pathNode), "nobody swims through a lake");
});

test("a road goes over a liquid on a bridge, from the land and back to it", () => {
  const bridges = (spec) => Object.values(tilesFor(spec)).filter((t) => t.roadEdges && /a/.test(t.corners));
  const found = bridges(parseTileset({ ...starter(), interior: false, crossers: [road()], terrains: [lake()] }));
  assert.equal(found.length, 2);
  assert.ok(found.some((t) => t.corners === "aaaa" && t.roadEdges === "TB"));
  const head = found.find((t) => t.corners !== "aaaa");
  const ends = { T: [0, 1], R: [1, 2], B: [2, 3], L: [3, 0] };
  assert.deepEqual([...head.roadEdges].map((edge) => ends[edge].map((i) => head.corners[i]).join("")).sort(), ["FF", "aa"]);
  assert.ok(found.every((t) => t.pathNode !== BASE_TILES.a06.pathNode), "one can walk over it");
  assert.equal(bridges(parseTileset({ ...starter(), interior: false, crossers: [road()], terrains: [plaza()] })).length, 0);
});

test("liquids that can't work are refused", () => {
  assert.throws(() => parseTileset({ ...starter(), terrains: [lake(), { ...lake({ kind: "lava" }), name: "Lava" }] }), /one liquid/);
  assert.throws(() => parseTileset({ ...starter(), terrains: [lake({ depth: 1, level: 0.9 })] }), /over its bed/);
  assert.throws(() => parseTileset({ ...starter(), terrains: [lake({ kind: "beer" })] }), /kind/);
  assert.equal(parseTileset({ ...starter(), terrains: [lake()] }).terrains[0].liquid.depth, 1.2);
});

test("what is strewn over the floor is one more look of it, and nothing for the palette", () => {
  const tuft = (more = {}) => ({ name: "Tuft", strewn: true, parts: [{ shape: "box", x: 0, y: 0, width: 1, depth: 1, height: 0.1, material: "trim", solid: false }], ...more });
  const spec = parseTileset({ ...starter(), features: [tuft(), { ...tuft(), name: "Stone", strewn: false }] });
  assert.deepEqual(groupsOf(spec).filter((group) => ["Tuft", "Stone"].includes(group.name)).map((group) => [group.name, group.keys]), [["Stone", ["g02"]]]);
  assert.equal(tilesFor(spec).g01.corners, "FFFF");
  assert.equal(tilesFor(spec).g01.pathNode, BASE_TILES.a05.pathNode);
  assert.throws(() => parseTileset({ ...starter(), features: [tuft({ size: [2, 1] })] }), /one tile large/);
  const wall = tuft(); delete wall.parts[0].solid;
  assert.throws(() => parseTileset({ ...starter(), features: [wall] }), /walk over all of it/);
});

test("exterior flag reaches the .set", () => {
  assert.match(setFile({ ...starter(), interior: false }).toString("ascii"), /Interior=0/);
});

test("palette and minimap have the expected shape", () => {
  assert.equal(paletteFile({ doors: false }).toString("ascii", 0, 8), "ITP V3.2");
  assert.equal(minimapFile("WWWF").length, 18 + 16 * 16 * 3);
});

test("doors add the crosser, hooks and palette brush", () => {
  const text = setFile(starter()).toString("ascii");
  assert.match(text, /\[CROSSER0\]\r\nName=Doorway\r\nStrRef=63463/);
  assert.match(text, /\[TILES\]\r\nCount=15/);
  assert.match(text, /\[TILE14\][\s\S]*Top=Doorway\r\nRight=Doorway\r\nBottom=Doorway\r\nLeft=Doorway/);
  assert.match(text, /\[TILE6DOOR0\]\r\nType=0\r\nX=5\.00\r\nY=0\.00\r\nZ=0\.00\r\nOrientation=270\.0/);
  assert.ok(paletteFile({ doors: true }).includes("doorway"));
});

test("doors can be left out", () => {
  const text = setFile({ ...starter(), doors: false }).toString("ascii");
  assert.match(text, /\[CROSSER TYPES\]\r\nCount=0/);
  assert.match(text, /\[TILES\]\r\nCount=6/);
  assert.ok(!text.includes("Doorway"));
  assert.ok(!paletteFile({ doors: false }).includes("doorway"));
});

test("door passages open up the minimap", () => {
  const pixel = (image, x, y) => image[18 + (y * 16 + x) * 3];
  assert.equal(pixel(minimapFile("WWWW"), 15, 8), 40);
  assert.equal(pixel(minimapFile("WWWW", "R"), 15, 8), 150);
  assert.equal(pixel(minimapFile("WWWW", "R"), 0, 8), 40);
});

test("walls must clear the door", () => {
  const design = starterDesign("x");
  design.geometry.wallHeight = 3;
  assert.equal(designProblems(design).length, 1);
  design.doors = false;
  assert.deepEqual(designProblems(design), []);
});

test("spec rules reject layouts that would show seams", () => {
  const design = starterDesign("x");
  assert.deepEqual(designProblems(design), []);
  design.textures.floor.rows = 3;
  assert.equal(designProblems(design).length, 1);
  design.textures.floor.rows = 4;
  design.textures.floor.pattern = "planks";
  assert.equal(designProblems(design).length, 1);
});

test("your own floor art skips the procedural rules", () => {
  const design = starterDesign("x");
  design.textures.floor.pattern = "planks";
  design.textures.floor.file = "art/floor.png";
  assert.deepEqual(designProblems(design), []);
});

test("stock prefixes are refused", () => {
  assert.throws(() => parseTileset({ ...starter(), prefix: "tcn01" }), /stock/);
});

// A local stand-in for the API, so the request and retry logic can run without a key.
let server;
let client;
const seen = [];
let replies = [];

before(async () => {
  server = http.createServer((req, res) => {
    let body = "";
    req.on("data", (chunk) => (body += chunk));
    req.on("end", () => {
      seen.push({ headers: req.headers, body: JSON.parse(body) });
      res.setHeader("content-type", "application/json");
      res.end(JSON.stringify({
        id: "msg_test", type: "message", role: "assistant", model: "claude-opus-5-5",
        stop_reason: "end_turn", stop_sequence: null,
        content: [{ type: "text", text: JSON.stringify(replies.shift()) }],
        usage: { input_tokens: 10, output_tokens: 20 },
      }));
    });
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  client = new Anthropic({ apiKey: "test", baseURL: `http://127.0.0.1:${server.address().port}`, maxRetries: 0 });
});

after(() => server.close());

test("designFromBrief sends the expected request", async () => {
  seen.length = 0;
  replies = [starterDesign("Wooden Hall")];
  const { result } = await designFromBrief(client, "a timber mead hall");
  assert.equal(result.name, "Wooden Hall");
  const { headers, body } = seen[0];
  assert.equal(body.model, "claude-opus-5-5");
  assert.equal(body.fallbacks, "default");
  assert.equal(body.output_config.effort, "high");
  assert.equal(body.output_config.format.type, "json_schema");
  assert.match(headers["anthropic-beta"], /server-side-fallback-2026-07-01/);
  assert.match(JSON.stringify(body.messages), /timber mead hall/);
});

test("a design that breaks the rules goes back with the reason", async () => {
  seen.length = 0;
  const bad = starterDesign("Bad");
  bad.textures.floor.pattern = "planks";
  replies = [bad, starterDesign("Good")];
  const { result } = await designFromBrief(client, "anything");
  assert.equal(result.name, "Good");
  assert.equal(seen.length, 2);
  assert.match(JSON.stringify(seen[1].body.messages), /planks change direction/);
});

test("gives up after repeated bad designs", async () => {
  const bad = starterDesign("Bad");
  bad.textures.floor.rows = 3;
  replies = [bad, bad, bad];
  await assert.rejects(designFromBrief(client, "anything"), /No valid design/);
});
