// Breaks a real built hak on purpose, to prove each door check can actually fail.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { hakFile, readHak } from "../lib/aurora.js";
import { hakPath } from "../lib/build.js";
import { allTilesets } from "../lib/project.js";
import { tJunctions, verifyHak } from "../lib/verify.js";

const tileset = allTilesets().find((t) => t.spec.doors);
const hakFilePath = tileset && hakPath(tileset);
const skip = !tileset || !fs.existsSync(hakFilePath) ? "build a tileset with doors first" : false;

function failuresAfter(edit) {
  const hak = readHak(fs.readFileSync(hakFilePath));
  edit(hak);
  const resources = [...hak].map(([key, data]) => {
    const { name, ext } = path.parse(key);
    return { name, ext: ext.slice(1), data };
  });
  return verifyHak(hakFile(resources), tileset.spec).failures;
}

const replaceIn = (hak, key, from, to) => {
  const text = hak.get(key).toString("latin1");
  assert.ok(from instanceof RegExp ? from.test(text) : text.includes(from), `${from} not in ${key}`);
  hak.set(key, Buffer.from(text.replace(from, to), "latin1"));
};

test("an untouched hak passes", { skip }, () => {
  assert.deepEqual(failuresAfter(() => {}), []);
});

test("catches a missing door tile", { skip }, () => {
  const prefix = tileset.spec.prefix;
  const failures = failuresAfter((hak) => replaceIn(hak, `${prefix}.set`, "Top=Doorway\r\nRight=Doorway\r\nBottom=Doorway\r\nLeft=Doorway", "Top=Doorway\r\nRight=Doorway\r\nBottom=Doorway\r\nLeft="));
  assert.ok(failures.some((f) => f.includes("combinations missing")), failures.join("\n"));
});

test("catches a .set door entry on the wrong edge", { skip }, () => {
  const prefix = tileset.spec.prefix;
  const failures = failuresAfter((hak) => replaceIn(hak, `${prefix}.set`, "X=5.00\r\nY=0.00", "X=-5.00\r\nY=0.00"));
  assert.ok(failures.some((f) => f.includes("doesn't sit on edge")), failures.join("\n"));
});

test("catches a hook node that was lost", { skip }, () => {
  const prefix = tileset.spec.prefix;
  const failures = failuresAfter((hak) => replaceIn(hak, `${prefix}_d01_01.mdl`, `${prefix}_d01_01_D01`, `${prefix}_d01_01_X01`));
  assert.ok(failures.some((f) => f.includes("missing or misplaced")), failures.join("\n"));
});

test("catches a passage walled off in the walkmesh", { skip }, () => {
  const prefix = tileset.spec.prefix;
  const failures = failuresAfter((hak) => {
    const key = `${prefix}_d05_01.wok`;
    const lines = hak.get(key).toString("latin1").split("\n");
    const start = lines.findIndex((l) => l.trim().startsWith("faces"));
    const count = Number(lines[start].trim().split(/\s+/)[1]);
    for (let i = start + 1; i <= start + count; i++) {
      lines[i] = lines[i].replace(/\S+(\s*)$/, "7$1"); // every face becomes non-walkable
    }
    hak.set(key, Buffer.from(lines.join("\n"), "latin1"));
  });
  assert.ok(failures.some((f) => f.includes("no walkable floor at door")), failures.join("\n"));
});

test("names the seam of somebody's own picture, and nothing fails for it", { skip }, () => {
  const { prefix } = tileset.spec;
  const spec = structuredClone(tileset.spec);
  spec.textures.floor.file = spec.textures.wall.file = "art/mine.png";
  const side = 64;
  const picture = (shade) => {
    const data = Buffer.alloc(18 + side * side * 3);
    data[2] = 2;
    data.writeUInt16LE(side, 12);
    data.writeUInt16LE(side, 14);
    data[16] = 24;
    for (let y = 0; y < side; y++) for (let x = 0; x < side; x++) data.fill(shade(x, y), 18 + (y * side + x) * 3, 21 + (y * side + x) * 3);
    return data;
  };
  const wave = (at, times) => Math.round(128 + 90 * Math.cos(((at + 0.5) / side) * 2 * Math.PI * times));
  const verified = (floor, wall) => {
    const hak = readHak(fs.readFileSync(hakFilePath));
    hak.set(`${prefix}_floor.tga`, picture(floor)).set(`${prefix}_wall.tga`, picture(wall));
    return verifyHak(hakFile([...hak].map(([key, data]) => ({ name: path.parse(key).name, ext: path.parse(key).ext.slice(1), data }))), spec);
  };
  assert.deepEqual(verified((x, y) => (wave(x, 8) + wave(y, 8)) / 2, (x) => wave(x, 1)).notes, []);
  const seen = verified((x) => wave(x, 1), (x) => x * 4);
  assert.deepEqual(seen.failures, []);
  assert.deepEqual(seen.notes.map((n) => n.split(",")[0]), ["textures.floor", "textures.wall"]);
  assert.match(seen.notes.join("\n"), /turns with its tiles[^]*begins anew/);
  assert.deepEqual(verifyHak(fs.readFileSync(hakFilePath), tileset.spec).notes, [], "a painted pattern is not looked at");
});

test("catches a palette without the doorway brush", { skip }, () => {
  const prefix = tileset.spec.prefix;
  const failures = failuresAfter((hak) => replaceIn(hak, `${prefix}palstd.itp`, "doorway", "xxxxxxx"));
  assert.ok(failures.some((f) => f.includes("palette doorway")), failures.join("\n"));
});

test("catches a wall face turned backwards", { skip }, () => {
  const prefix = tileset.spec.prefix;
  const failures = failuresAfter((hak) => {
    const key = `${prefix}_d01_01.mdl`;
    const text = hak.get(key).toString("latin1").replace(/\r/g, "");
    const at = text.indexOf("_wall_lo\n");
    const facesAt = text.indexOf("faces ", at);
    const lineStart = text.indexOf("\n", facesAt) + 1;
    const lineEnd = text.indexOf("\n", lineStart);
    const parts = text.slice(lineStart, lineEnd).trim().split(/\s+/);
    [parts[0], parts[1]] = [parts[1], parts[0]];
    hak.set(key, Buffer.from(text.slice(0, lineStart) + parts.join(" ") + text.slice(lineEnd), "latin1"));
  });
  assert.ok(failures.some((f) => f.includes("pointing away")), failures.join("\n"));
});

// Height checks need a tileset with heights, so these break that hak instead.
const raised = allTilesets().find((t) => t.spec.heights);
const raisedSkip = !raised || !fs.existsSync(hakPath(raised)) ? "build a tileset with heights first" : false;

function raisedFailuresAfter(edit) {
  const hak = readHak(fs.readFileSync(hakPath(raised)));
  edit(hak, raised.spec.prefix);
  const resources = [...hak].map(([key, data]) => {
    const { name, ext } = path.parse(key);
    return { name, ext: ext.slice(1), data };
  });
  return verifyHak(hakFile(resources), raised.spec).failures;
}

/** Rewrite the walkmesh verts of one .wok through a function of [x, y, z]. */
function moveVerts(hak, key, change) {
  const lines = hak.get(key).toString("latin1").split("\n");
  const start = lines.findIndex((l) => l.trim().startsWith("verts"));
  const count = Number(lines[start].trim().split(/\s+/)[1]);
  for (let i = start + 1; i <= start + count; i++) {
    lines[i] = `      ${change(lines[i].trim().split(/\s+/).map(Number)).join(" ")}`;
  }
  hak.set(key, Buffer.from(lines.join("\n"), "latin1"));
}

const expectFailure = (failures, text) => assert.ok(failures.some((f) => f.includes(text)), failures.join("\n"));

test("an untouched height hak passes", { skip: raisedSkip }, () => {
  assert.deepEqual(raisedFailuresAfter(() => {}), []);
});

test("catches a palette without the Raise/Lower brush", { skip: raisedSkip }, () => {
  const failures = raisedFailuresAfter((hak, prefix) => replaceIn(hak, `${prefix}palstd.itp`, "raiselower", "xxxxxxxxxx"));
  expectFailure(failures, "Raise/Lower");
});

test("catches a .set with height transitions switched off", { skip: raisedSkip }, () => {
  const failures = raisedFailuresAfter((hak, prefix) => replaceIn(hak, `${prefix}.set`, "HasHeightTransition=1", "HasHeightTransition=0"));
  expectFailure(failures, "HasHeightTransition");
});

test("catches a Transition that doesn't match the models", { skip: raisedSkip }, () => {
  const failures = raisedFailuresAfter((hak, prefix) => replaceIn(hak, `${prefix}.set`, "\r\nTransition=5", "\r\nTransition=4"));
  expectFailure(failures, "Transition isn't");
});

test("catches a missing height layout", { skip: raisedSkip }, () => {
  const failures = raisedFailuresAfter((hak, prefix) => {
    const text = hak.get(`${prefix}.set`).toString("latin1");
    const at = text.indexOf(`Model=${prefix}_h14_01`);
    const end = text.indexOf("BottomRightHeight=", at);
    hak.set(`${prefix}.set`, Buffer.from(text.slice(0, end) + text.slice(end).replace("BottomRightHeight=0", "BottomRightHeight=1"), "latin1"));
  });
  expectFailure(failures, "height layouts missing");
});

test("catches a group pointing at the wrong tile", { skip: raisedSkip }, () => {
  const failures = raisedFailuresAfter((hak, prefix) => {
    const text = hak.get(`${prefix}.set`).toString("latin1");
    const stairs = /(Name=Stairs\r\nStrRef=63483\r\nRows=1\r\nColumns=1\r\nTile0=)\d+/;
    hak.set(`${prefix}.set`, Buffer.from(text.replace(stairs, "$10"), "latin1"));
  });
  expectFailure(failures, "group Stairs");
});

test("catches a feature the palette doesn't offer", { skip: raisedSkip }, () => {
  const failures = raisedFailuresAfter((hak, prefix) => replaceIn(hak, `${prefix}palstd.itp`, `${prefix}_s01_01`, `${prefix}_x01_01`));
  expectFailure(failures, "palette doesn't offer");
});

test("catches a cliff that doesn't line up with its neighbour", { skip: raisedSkip }, () => {
  const failures = raisedFailuresAfter((hak, prefix) => moveVerts(hak, `${prefix}_h02_01.wok`, ([x, y, z]) => [x, y, z === 5 ? 4 : z]));
  expectFailure(failures, "neighbour edges don't match");
});

test("catches stairs that don't connect the levels", { skip: raisedSkip }, () => {
  const failures = raisedFailuresAfter((hak, prefix) => {
    const key = `${prefix}_s01_01.wok`;
    const lines = hak.get(key).toString("latin1").split("\n");
    const vertsAt = lines.findIndex((l) => l.trim().startsWith("verts"));
    const start = lines.findIndex((l) => l.trim().startsWith("faces"));
    const count = Number(lines[start].trim().split(/\s+/)[1]);
    const z = (i) => Number(lines[vertsAt + 1 + i].trim().split(/\s+/)[2]);
    for (let i = start + 1; i <= start + count; i++) {
      const [a, b, c] = lines[i].trim().split(/\s+/).map(Number);
      if (z(a) !== z(b) || z(b) !== z(c)) lines[i] = lines[i].replace(/\S+(\s*)$/, "7$1"); // the slope stops being walkable
    }
    hak.set(key, Buffer.from(lines.join("\n"), "latin1"));
  });
  expectFailure(failures, "stairs don't connect");
});

test("catches stairs too steep to climb", { skip: raisedSkip }, () => {
  const failures = raisedFailuresAfter((hak, prefix) => moveVerts(hak, `${prefix}_s01_01.wok`, ([x, y, z]) => [x, y, x > 0 && Math.abs(y) <= 1.5 && z > 0 && x < 2.6 ? z * 3 : z]));
  expectFailure(failures, "walkable slope");
});

test("catches a lift hook left at the wrong height", { skip: raisedSkip }, () => {
  const failures = raisedFailuresAfter((hak, prefix) => replaceIn(hak, `${prefix}.set`, "Z=5.00", "Z=0.00"));
  expectFailure(failures, "isn't where the feature puts it");
});

test("catches a lift with no floor at its door", { skip: raisedSkip }, () => {
  const failures = raisedFailuresAfter((hak, prefix) => {
    const key = `${prefix}_l01_01.wok`;
    const lines = hak.get(key).toString("latin1").split("\n");
    const start = lines.findIndex((l) => l.trim().startsWith("faces"));
    const count = Number(lines[start].trim().split(/\s+/)[1]);
    for (let i = start + 1; i <= start + count; i++) lines[i] = lines[i].replace(/\S+(\s*)$/, "7$1");
    hak.set(key, Buffer.from(lines.join("\n"), "latin1"));
  });
  expectFailure(failures, "no floor to stand on");
});

test("catches a lift doorway filled in by a wall", { skip: raisedSkip }, () => {
  const failures = raisedFailuresAfter((hak, prefix) => {
    const key = `${prefix}_l01_01.mdl`;
    const text = hak.get(key).toString("latin1").replace(/\r/g, "");
    const wall = "node trimesh blocker\n  verts 3\n    2.5 -3 -1\n    2.5 3 -1\n    2.5 0 6\n  faces 1\n    0 1 2 1 0 0 0 0\nendnode\n";
    hak.set(key, Buffer.from(text.replace("node trimesh", `${wall}node trimesh`), "latin1"));
  });
  expectFailure(failures, "is blocked by model faces");
});

test("catches a feature that reshapes the ground around it", { skip: raisedSkip }, () => {
  const failures = raisedFailuresAfter((hak, prefix) => moveVerts(hak, `${prefix}_l01_01.wok`, ([x, y, z]) => [x, y, x === 5 && z === 5 ? 6 : z]));
  expectFailure(failures, "outside its footprint");
});

test("catches a feature built on different corners from its base", { skip: raisedSkip }, () => {
  const failures = raisedFailuresAfter((hak, prefix) => {
    const text = hak.get(`${prefix}.set`).toString("latin1");
    const at = text.indexOf(`Model=${prefix}_l01_01`);
    hak.set(`${prefix}.set`, Buffer.from(text.slice(0, at) + text.slice(at).replace("TopLeftHeight=0", "TopLeftHeight=1"), "latin1"));
  });
  expectFailure(failures, "different corners");
});

test("catches a cliff face turned into the ground", { skip: raisedSkip }, () => {
  const failures = raisedFailuresAfter((hak, prefix) => {
    const key = `${prefix}_h01_01.mdl`;
    const text = hak.get(key).toString("latin1").replace(/\r/g, "");
    const at = text.indexOf("_cliff\n");
    const facesAt = text.indexOf("faces ", at);
    const lineStart = text.indexOf("\n", facesAt) + 1;
    const lineEnd = text.indexOf("\n", lineStart);
    const parts = text.slice(lineStart, lineEnd).trim().split(/\s+/);
    [parts[0], parts[1]] = [parts[1], parts[0]];
    hak.set(key, Buffer.from(text.slice(0, lineStart) + parts.join(" ") + text.slice(lineEnd), "latin1"));
  });
  expectFailure(failures, "cliff faces pointing into the ground");
});

// Group checks need a tileset with features.
const featured = allTilesets().find((t) => t.spec.features && !t.spec.paletteLabels);
const featuredSkip = !featured || !fs.existsSync(hakPath(featured)) ? "build a tileset with features first" : false;

function featuredFailuresAfter(edit) {
  const hak = readHak(fs.readFileSync(hakPath(featured)));
  edit(hak, featured.spec.prefix);
  const resources = [...hak].map(([key, data]) => {
    const { name, ext } = path.parse(key);
    return { name, ext: ext.slice(1), data };
  });
  return verifyHak(hakFile(resources), featured.spec).failures;
}

test("an untouched hak with features passes", { skip: featuredSkip }, () => {
  assert.deepEqual(featuredFailuresAfter(() => {}), []);
});

test("catches a group with its tiles in the wrong order", { skip: featuredSkip }, () => {
  const failures = featuredFailuresAfter((hak, prefix) => {
    const text = hak.get(`${prefix}.set`).toString("latin1");
    const [, first] = /Tile0=(\d+)/.exec(text);
    const [, second] = /Tile1=(\d+)/.exec(text);
    hak.set(`${prefix}.set`, Buffer.from(text.replace(`Tile0=${first}`, `Tile0=${second}`).replace(`Tile1=${second}`, `Tile1=${first}`), "latin1"));
  });
  expectFailure(failures, "doesn't point at its tiles");
});

test("catches a group with the wrong size", { skip: featuredSkip }, () => {
  const failures = featuredFailuresAfter((hak, prefix) => replaceIn(hak, `${prefix}.set`, "Rows=2", "Rows=3"));
  expectFailure(failures, "has the wrong size");
});

test("catches a building that doesn't meet itself at a seam", { skip: featuredSkip }, () => {
  const failures = featuredFailuresAfter((hak, prefix) => moveVerts(hak, `${prefix}_g01_01.wok`, ([x, y, z]) => [x, y, x === 5 && z === 3 ? 2 : z]));
  expectFailure(failures, "the rest of its group");
});

test("catches a building that changes the ground at its outer edge", { skip: featuredSkip }, () => {
  const failures = featuredFailuresAfter((hak, prefix) => moveVerts(hak, `${prefix}_g01_01.wok`, ([x, y, z]) => [x, y, x === -5 ? 1 : z]));
  expectFailure(failures, "plain ground");
});

test("catches a building doorway filled in by a wall", { skip: featuredSkip }, () => {
  const failures = featuredFailuresAfter((hak, prefix) => {
    const key = `${prefix}_g01_01.mdl`;
    const text = hak.get(key).toString("latin1").replace(/\r/g, "");
    const wall = "node trimesh blocker\n  verts 3\n    -3 -0.2 -1\n    8 -0.2 -1\n    2.5 -0.2 9\n  faces 1\n    0 1 2 1 0 0 0 0\nendnode\n";
    hak.set(key, Buffer.from(text.replace("node trimesh", `${wall}node trimesh`), "latin1"));
  });
  expectFailure(failures, "is blocked by model faces");
});

test("catches a building door hook that was lost", { skip: featuredSkip }, () => {
  const failures = featuredFailuresAfter((hak, prefix) => replaceIn(hak, `${prefix}_g01_01.mdl`, `${prefix}_g01_01_D01`, `${prefix}_g01_01_X01`));
  expectFailure(failures, "missing or misplaced");
});

test("catches a feature the palette doesn't list", { skip: featuredSkip }, () => {
  const failures = featuredFailuresAfter((hak, prefix) => replaceIn(hak, `${prefix}palstd.itp`, `${prefix}_g01_01`, `${prefix}_x01_01`));
  expectFailure(failures, "palette doesn't offer");
});

// Road and terrain checks need sets that use them.
const streets = allTilesets().find((t) => t.spec.crossers && t.spec.terrains);
const hillRoad = allTilesets().find((t) => t.spec.crossers && t.spec.heights);
const roadSkip = !streets || !hillRoad || !fs.existsSync(hakPath(streets)) || !fs.existsSync(hakPath(hillRoad)) ? "build the road tilesets first" : false;

function failuresIn(tileset, edit) {
  const hak = readHak(fs.readFileSync(hakPath(tileset)));
  edit(hak, tileset.spec.prefix);
  const resources = [...hak].map(([key, data]) => {
    const { name, ext } = path.parse(key);
    return { name, ext: ext.slice(1), data };
  });
  return verifyHak(hakFile(resources), tileset.spec).failures;
}

/** Change the surface of the walkmesh faces a test picks. */
function changeFaces(hak, key, pick, surface) {
  const lines = hak.get(key).toString("latin1").split("\n");
  const vertsAt = lines.findIndex((l) => l.trim().startsWith("verts"));
  const start = lines.findIndex((l) => l.trim().startsWith("faces"));
  const count = Number(lines[start].trim().split(/\s+/)[1]);
  const vert = (i) => lines[vertsAt + 1 + i].trim().split(/\s+/).map(Number);
  for (let i = start + 1; i <= start + count; i++) {
    const parts = lines[i].trim().split(/\s+/).map(Number);
    if (pick(parts.slice(0, 3).map(vert), parts[parts.length - 1])) lines[i] = lines[i].replace(/\S+(\s*)$/, `${surface}$1`);
  }
  hak.set(key, Buffer.from(lines.join("\n"), "latin1"));
}

test("untouched road haks pass", { skip: roadSkip }, () => {
  assert.deepEqual(failuresIn(streets, () => {}), []);
  assert.deepEqual(failuresIn(hillRoad, () => {}), []);
});

test("catches a missing road junction", { skip: roadSkip }, () => {
  const failures = failuresIn(streets, (hak, prefix) => replaceIn(hak, `${prefix}.set`, "Top=Road\r\nRight=Road\r\nBottom=Road\r\nLeft=Road", "Top=Road\r\nRight=Road\r\nBottom=Road\r\nLeft="));
  expectFailure(failures, "road shapes missing");
});

test("catches a palette without the road brush", { skip: roadSkip }, () => {
  const failures = failuresIn(streets, (hak, prefix) => replaceIn(hak, `${prefix}palstd.itp`, "road", "xxxx"));
  expectFailure(failures, "no Road brush");
});

test("catches a terrain layout with no tile", { skip: roadSkip }, () => {
  const failures = failuresIn(streets, (hak, prefix) => {
    const text = hak.get(`${prefix}.set`).toString("latin1");
    const at = text.indexOf(`Model=${prefix}_t01_01`);
    const line = /TopLeft=\w+/.exec(text.slice(at))[0];
    hak.set(`${prefix}.set`, Buffer.from(text.slice(0, at) + text.slice(at).replace(line, line.endsWith("Plaza") ? "TopLeft=Wall" : "TopLeft=Plaza"), "latin1"));
  });
  expectFailure(failures, "terrain layouts missing");
});

test("catches a wrong number of terrain rules", { skip: roadSkip }, () => {
  const failures = failuresIn(streets, (hak, prefix) => replaceIn(hak, `${prefix}.set`, "[PRIMARY RULES]\r\nCount=9", "[PRIMARY RULES]\r\nCount=8"));
  expectFailure(failures, "should have 9 rules");
});

test("catches a road that stops being road at a tile edge", { skip: roadSkip }, () => {
  const stone = 4;
  const sand = 20;
  const failures = failuresIn(streets, (hak, prefix) => changeFaces(hak, `${prefix}_r03_01.wok`, (_, surface) => surface === stone, sand));
  expectFailure(failures, "neighbour edges don't match");
});

test("catches a road whose soft edge is missing", { skip: roadSkip }, () => {
  const failures = failuresIn(streets, (hak, prefix) => replaceIn(hak, `${prefix}_r03_01.mdl`, /node trimesh \S+_kitx0e_lo[\s\S]*?endnode\r?\n/, ""));
  expectFailure(failures, "soft edge that is cut off");
});

test("catches a picture that covers another size of ground than the design says", { skip: roadSkip }, () => {
  const spec = structuredClone(streets.spec);
  spec.crossers[0].texture.meters = 10;
  const failures = verifyHak(fs.readFileSync(hakPath(streets)), spec).failures;
  expectFailure(failures, "covers 5.0 m of the ground, not 10");
});

test("catches a soft edge with nothing under it", { skip: roadSkip }, () => {
  const failures = failuresIn(streets, (hak, prefix) => replaceIn(hak, `${prefix}_r03_01.mdl`, /node trimesh \S+_floor[\s\S]*?endnode\r?\n/, ""));
  expectFailure(failures, "nothing under its soft edge");
});

test("catches a soft edge that ends in a line", { skip: roadSkip }, () => {
  const failures = failuresIn(streets, (hak, prefix) => {
    const picture = Buffer.from(hak.get(`${prefix}_x0e.tga`));
    for (let at = 18 + 3; at < picture.length; at += 4) picture[at] = 255;
    hak.set(`${prefix}_x0e.tga`, picture);
  });
  expectFailure(failures, "ends in a line");
});

test("catches a road ramp that doesn't connect the levels", { skip: roadSkip }, () => {
  const failures = failuresIn(hillRoad, (hak, prefix) => changeFaces(hak, `${prefix}_r12_01.wok`, (points) => new Set(points.map((p) => p[2])).size > 1, 7));
  expectFailure(failures, "don't connect");
});

test("spots a vertex sitting part way along another edge", () => {
  const verts = [[0, 0, 0], [2, 0, 0], [2, 2, 0], [1, 0, 0], [1, -1, 0]];
  const faces = [{ v: [0, 1, 2] }, { v: [0, 3, 4] }];
  assert.equal(tJunctions({ verts, faces }), 1);
  assert.equal(tJunctions({ verts, faces: [{ v: [0, 1, 2] }] }), 0);
});
