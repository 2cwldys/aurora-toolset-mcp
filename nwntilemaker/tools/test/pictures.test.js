// Pictures that are laid side by side with themselves, and designs that bring their own.
import "./own_folder.js";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { test } from "node:test";
import { APART, SEEN, apart, faults, readTga, seam, woven } from "../lib/pictures.js";
import { TILESETS, saveDesign } from "../lib/project.js";
import { parseTileset, starterDesign, texturesOf } from "../lib/spec.js";

/** A TGA as the tile maker writes it: bottom row first. shade(x, y) from the top: [red, green, blue]. */
export function tga(side, shade, bits = 24) {
  const head = Buffer.alloc(18);
  head[2] = 2;
  head.writeUInt16LE(side, 12);
  head.writeUInt16LE(side, 14);
  head[16] = bits;
  const body = [];
  for (let y = side - 1; y >= 0; y--) for (let x = 0; x < side; x++) body.push(...shade(x, y).toReversed(), ...(bits === 32 ? [255] : []));
  return Buffer.concat([head, Buffer.from(body)]);
}
const wave = (at, side) => 128 + 60 * Math.sin((at / side) * 2 * Math.PI * 6);
const gray = (value) => [value, value, value].map(Math.round);

test("a TGA is read from its top", () => {
  for (const bits of [24, 32]) {
    const picture = readTga(tga(8, (x, y) => [x, y, 7], bits));
    assert.deepEqual([picture.width, picture.at(3, 1), picture.at(0, 7)], [8, [7, 1, 3], [7, 7, 0]]);
  }
  assert.throws(() => readTga(Buffer.alloc(40)), /not an uncompressed TGA/);
});

test("a picture that goes on has no seam, and one with light from one side has", () => {
  const side = 48;
  const picture = (shade) => readTga(tga(side, shade));
  const good = picture((x, y) => gray((wave(x, side) + wave(y, side)) / 2));
  assert.ok(seam(good) < 0.3);
  assert.deepEqual(faults(good, true), []);
  for (const lit of [picture((x) => gray(x * 5)), picture((x, y) => gray(y * 5))]) {
    assert.ok(seam(lit) > SEEN);
    assert.match(faults(lit, false).join(), /begins anew/);
  }
  const joint = picture((x, y) => gray(x === 0 || y === 0 ? 20 : 150));
  assert.ok(seam(joint) < SEEN, "a joint at the edge is no seam");
});

test("squares that end right at the edge are no seam", () => {
  const board = readTga(tga(64, (x, y) => gray((Math.floor(x / 8) + Math.floor(y / 8)) % 2 ? 230 : 40)));
  assert.ok(seam(board) > SEEN && woven(board));
  assert.deepEqual(faults(board, false), []);
  const cut = readTga(tga(60, (x, y) => gray((Math.floor(x / 8) + Math.floor(y / 8)) % 2 ? 230 : 40)));
  assert.match(faults(cut, false).join(), /begins anew/);
});

test("what goes on at its sides may still show lines where tiles are turned", () => {
  const side = 48;
  const dark = readTga(tga(side, (x) => gray(128 + 90 * Math.cos((x / side) * 2 * Math.PI))));
  assert.ok(seam(dark) < SEEN && apart(dark) > APART);
  assert.deepEqual(faults(dark, false), []);
  assert.match(faults(dark, true).join(), /turns with its tiles/);
});

test("a road and another ground take a picture, too, and a design may say nothing else about it", () => {
  const picture = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "tileforge-picture-")), "road.tga");
  fs.writeFileSync(picture, tga(8, () => [9, 9, 9]));
  const road = { name: "Road", strref: 63641, surface: "Dirt", texture: { file: "art/road.tga" } };
  const plaza = { name: "Plaza", strref: 9312, surface: "Stone", texture: { file: "art/plaza.tga" } };
  const made = saveDesign({ prefix: "ztf96", name: "Own Roads", crossers: [road], terrains: [plaza] }, { "art/road.tga": picture, "art/plaza.tga": picture });
  const read = () => JSON.parse(fs.readFileSync(path.join(TILESETS, made.id, "tileset.json"), "utf8"));
  assert.deepEqual([read().crossers[0].texture.file, read().crossers[0].texture.pattern, read().crossers[0].width], ["art/road.tga", "blocks", undefined]);
  assert.deepEqual(texturesOf(parseTileset(read())).map((t) => `${t.key}${t.ground ? " ground" : ""}`), ["floor ground", "wall", "trim", "cap", "x0 ground", "t0 ground"]);
  saveDesign({ prefix: "ztf96", crossers: [{ ...road, texture: { pattern: "rough" } }] });
  assert.deepEqual([read().crossers[0].texture.file, read().crossers[0].texture.pattern], [undefined, "rough"], "a pattern takes the place of a picture");
  const laid = (texture) => {
    saveDesign({ prefix: "ztf96", terrains: [{ ...plaza, texture }] }, { "art/plaza.tga": picture, "art/other.tga": picture });
    return read().terrains[0].texture;
  };
  assert.equal(laid({ file: "art/plaza.tga", meters: 10 }).meters, 10);
  assert.equal(laid({ joint: 2 }).meters, 10, "the same picture still covers a whole tile");
  assert.equal(laid({ file: "art/other.tga" }).meters, undefined, "another picture needn't");
  assert.throws(() => laid({ file: "art/plaza.tga", meters: 7 }), /meters/);
  assert.throws(() => saveDesign({ prefix: "ztf96", textures: { wall: { file: "art/none.png" } } }), /textures.wall: there is no art\/none.png/);
});

test("the joints of a painted road still have to fit after a turn", () => {
  const design = { ...starterDesign("x"), prefix: "ztf95", crossers: [{ name: "Road", strref: 1, surface: "Dirt", texture: { ...starterDesign("x").textures.wall } }] };
  assert.throws(() => parseTileset(design), /rows must equal cols/);
  design.crossers[0].texture.file = "art/road.png";
  assert.equal(parseTileset(design).crossers[0].texture.file, "art/road.png");
});
