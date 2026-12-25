// Buildings from .glb files, designs saved for an agent, and the comparison of models.
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { after, test } from "node:test";
import "./own_folder.js";
import { glbTriangles, measureModel } from "../lib/glb.js";
import { modelDifferences, treeProblems } from "../lib/models.js";
import { ROOT, TILESETS, blenderOnLinux, saveDesign } from "../lib/project.js";
import { parseTileset, starterDesign } from "../lib/spec.js";
import { groupTiles } from "../lib/tiles.js";

const folder = fs.mkdtempSync(path.join(os.tmpdir(), "tileforge-"));
after(() => {
  fs.rmSync(folder, { recursive: true, force: true });
  fs.rmSync(TILESETS, { recursive: true, force: true });
});

/** A box as Blender exports it: y up, with a node that moves it. Sizes are in Blender's x, y and z. */
function writeBox(file, [x0, y0, z0], [x1, y1, z1], translation = [0, 0, 0]) {
  const points = [];
  for (const x of [x0, x1]) for (const y of [y0, y1]) for (const z of [z0, z1]) points.push([x, z, -y]);
  const order = [0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3];
  const bin = Buffer.concat([Buffer.from(new Float32Array(points.flat()).buffer), Buffer.from(new Uint16Array(order).buffer)]);
  const json = JSON.stringify({
    asset: { version: "2.0" }, scenes: [{ nodes: [0] }], nodes: [{ children: [1], translation }, { mesh: 0 }],
    meshes: [{ primitives: [{ attributes: { POSITION: 0 }, indices: 1 }] }],
    accessors: [{ bufferView: 0, componentType: 5126, count: 8, type: "VEC3" }, { bufferView: 1, componentType: 5123, count: 36, type: "SCALAR" }],
    bufferViews: [{ buffer: 0, byteOffset: 0, byteLength: 96 }, { buffer: 0, byteOffset: 96, byteLength: 72 }], buffers: [{ byteLength: bin.length }],
  });
  const text = Buffer.from(json.padEnd(Math.ceil(json.length / 4) * 4));
  const head = Buffer.alloc(20);
  head.writeUInt32LE(0x46546c67, 0);
  head.writeUInt32LE(2, 4);
  head.writeUInt32LE(28 + text.length + bin.length, 8);
  head.writeUInt32LE(text.length, 12);
  head.writeUInt32LE(0x4e4f534a, 16);
  const next = Buffer.alloc(8);
  next.writeUInt32LE(bin.length, 0);
  next.writeUInt32LE(0x004e4942, 4);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, Buffer.concat([head, text, next, bin]));
}

const hut = path.join(folder, "art", "hut.glb");
writeBox(hut, [-3, -2, 0], [3, 2, 4]);
writeBox(path.join(folder, "art", "roof.glb"), [-4, -4, 3], [4, 4, 5]);
fs.writeFileSync(path.join(folder, "art", "no.glb"), "nothing like it");

const near = (a, b) => assert.ok(a.length === b.length && a.every((v, i) => Math.abs(v - b[i]) < 1e-5), `${a} is not ${b}`);
const withParts = (parts, extra = {}) => ({ prefix: "ztf99", ...starterDesign("Test"), features: [{ name: "Hut", parts, ...extra }] });
const parse = (raw) => parseTileset(raw, "test", folder);

test("a .glb is measured the way Blender shows it", () => {
  const moved = path.join(folder, "moved.glb");
  writeBox(moved, [-3, -2, 0], [3, 2, 4], [1, 0, 0]);
  const size = measureModel({ x: 0, y: 0, z: 0, turn: 0, scale: 1 }, glbTriangles(moved));
  near(size.rect, [-2, -2, 4, 2]);
  near([size.bottom, size.top], [0, 4]);
  near(measureModel({ x: 1, y: 0, z: 0, turn: 90, scale: 0.5 }, glbTriangles(hut)).rect, [0, -1.5, 2, 1.5]);
});

test("a model blocks the ground it stands on, and carries a door", () => {
  const spec = parse(withParts([{ shape: "model", file: "art/hut.glb" }], { doors: [{ part: 0, side: "S" }] }));
  const [tile] = Object.values(groupTiles(spec));
  near(tile.solids[0], [-3, -2, 3, 2]);
  assert.deepEqual([tile.hooks[0].x, tile.hooks[0].y, tile.hooks[0].orientation], [0, -2, 180]);
  assert.ok(!JSON.stringify(spec).includes("measured"), "what was measured isn't saved");
});

test("what hangs above head height leaves the ground free", () => {
  assert.throws(() => parse(withParts([{ shape: "model", file: "art/roof.glb" }])), /nothing of it is near the ground/);
  const spec = parse(withParts([{ shape: "model", file: "art/roof.glb", solid: false }, { shape: "blocker", x: 2, y: 0, width: 2, depth: 3 }], { doors: [{ part: 1, side: "W" }] }));
  const [tile] = Object.values(groupTiles(spec));
  assert.deepEqual(tile.solids, [[1, -1.5, 3, 1.5]]);
  assert.deepEqual([tile.hooks[0].x, tile.hooks[0].y], [1, 0]);
});

test("models that can't work are refused with the reason", () => {
  const model = (changes) => () => parse(withParts([{ shape: "model", file: "art/hut.glb", ...changes }]));
  assert.throws(model({ scale: 2 }), /outside the group/);
  assert.throws(model({ x: 1.8 }), /stay 0.5m inside/);
  assert.throws(model({ z: -1 }), /z/);
  assert.throws(model({ file: "art/none.glb" }), /there is no art\/none.glb/);
  assert.throws(model({ file: "art/no.glb" }), /isn't a .glb/);
  assert.throws(model({ file: "../../x.glb" }), /inside the tileset's folder/);
  assert.throws(model({ file: "C:/x.glb" }), /file/);
});

test("a design is saved with what it left out, and changed by its prefix", () => {
  const first = saveDesign({ prefix: "ztf98", name: "Save Trial", features: [{ name: "Hut", parts: [{ shape: "model", file: "art/hut.glb" }] }] }, { "art/hut.glb": hut });
  assert.deepEqual(first, { id: "ztf98_save_trial", prefix: "ztf98", hak: "save_trial" });
  const read = () => JSON.parse(fs.readFileSync(path.join(TILESETS, first.id, "tileset.json"), "utf8"));
  assert.equal(read().paletteLabels, true);
  assert.equal(read().textures.wall.pattern, "blocks");
  saveDesign({ prefix: "ztf98", floorSurface: "Sand", textures: { floor: { tint: [1, 0.9, 0.6] } } });
  assert.deepEqual([read().floorSurface, read().features.length, read().textures.floor.tint, read().textures.floor.pattern], ["Sand", 1, [1, 0.9, 0.6], "blocks"]);
  assert.throws(() => saveDesign({ prefix: "ztf98", floorSurface: "Cheese" }), /floorSurface/);
  assert.equal(read().floorSurface, "Sand", "a design with a problem changes nothing");
  assert.throws(() => saveDesign({ name: "Trial", prefix: "ztf97" }, { "art/../../x.glb": hut }), /files go to art/);
  assert.throws(() => saveDesign({ name: "Save Trial", prefix: "ztf97" }), /already makes save_trial.hak/);
  assert.throws(() => saveDesign({}), /needs a name/);
});

// Generated models aren't in git: the proven one if it is here, or the one built last.
const PROVEN = [["archive", "zsd01_first_test", "proven"], ["tilesets", "zsd01_stone_dungeon", "out", "models"]]
  .map((where) => path.join(ROOT, ...where, "zsd01_a02_01.mdl")).find((file) => fs.existsSync(file));
const skip = PROVEN ? false : "build zsd01 first";

test("models are compared by what they mean", { skip }, () => {
  const model = fs.readFileSync(PROVEN, "latin1");
  assert.deepEqual(modelDifferences(model, model), []);
  assert.match(modelDifferences(model, model.replace(/tilefade 1/, "tilefade 0"))[0], /tilefade was 1, is 0/);
  assert.match(modelDifferences(model, model.replace(/2\.50000 -5\.00000 {2}5\.00000/, "2.60000 -5.00000  5.00000"))[0], /triangles missing/);
  assert.deepEqual(modelDifferences(model, model.replace("position  0.00000", "position -0.00000")), []);
});

test("a broken walkmesh tree is noticed", { skip }, () => {
  const model = fs.readFileSync(PROVEN, "latin1");
  assert.deepEqual(treeProblems(model), []);
  const lines = model.split("\r\n");
  const at = lines.findIndex((l) => /^\s+[-\d. ]+\s{2,}0$/.test(l) && l.trim().split(/\s+/).length === 7);
  assert.ok(at > 0);
  assert.notDeepEqual(treeProblems(lines.map((l, i) => (i === at ? l.replace(/0$/, "1") : l)).join("\r\n")), []);
});

test("a Blender of Linux is found on the PATH, unpacked and from Steam, the newest first", () => {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), "tileforge-"));
  const put = (name) => {
    fs.mkdirSync(path.dirname(path.join(home, name)), { recursive: true });
    fs.writeFileSync(path.join(home, name), "");
    return path.join(home, name);
  };
  try {
    fs.mkdirSync(path.join(home, "me", "blender-notes"), { recursive: true }); // no Blender in it
    const steam = put("me/.local/share/Steam/steamapps/common/Blender/blender");
    const old = put("opt/blender-4.2.1-linux-x64/blender");
    const newer = put("opt/blender-4.10.0-linux-x64/blender");
    const own = put("tools/blender");
    assert.deepEqual(blenderOnLinux(path.join(home, "me"), path.join(home, "tools"), home), [own, newer, old, steam]);
  } finally {
    fs.rmSync(home, { recursive: true, force: true });
  }
});
