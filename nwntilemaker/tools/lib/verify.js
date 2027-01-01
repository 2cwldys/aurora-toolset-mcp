// Checks a finished .hak without the game: references, walkmeshes, doors and wall facing.
import fs from "node:fs";
import { readHak } from "./aurora.js";
import { hakPath } from "./build.js";
import { faults, readTga } from "./pictures.js";
import { isSoft, texturesOf } from "./spec.js";
import { DOOR_HOOKS, HEIGHT_TILES, LIQUIDS, SURFACES, groupsOf, hooksOf, terrainLayouts, terrainNames, tilesFor } from "./tiles.js";

const MAX_SLOPE = 45; // the steepest walkable slope on stock stairs (tcm02)

const ascii = (buffer) => buffer.toString("ascii").replace(/\r/g, "");

function readBlock(lines, label) {
  const i = lines.findIndex((l) => l.trim().startsWith(`${label} `));
  const count = Number(lines[i].trim().split(/\s+/)[1]);
  return lines.slice(i + 1, i + 1 + count).map((l) => l.trim().split(/\s+/));
}

function parseMesh(text) {
  const lines = text.split("\n");
  const verts = readBlock(lines, "verts").map((p) => p.slice(0, 3).map(Number));
  const faces = readBlock(lines, "faces").map((p) => ({ v: p.slice(0, 3).map(Number), material: Number(p[7]) }));
  return { verts, faces };
}

function normal([a, b, c]) {
  const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
  const v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
  return [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
}

const rotate = ([x, y, z], turns) => {
  for (let i = 0; i < turns; i++) [x, y] = [-y, x];
  return [Math.round(x * 1000) / 1000 + 0, Math.round(y * 1000) / 1000 + 0, z];
};

/** Height profile of one tile edge, as a comparable string. Points on a flat stretch don't count. */
function edgeProfile(points, side) {
  const [axis, along, value] = { top: [1, 0, 5], bottom: [1, 0, -5], right: [0, 1, 5], left: [0, 1, -5] }[side];
  const levels = new Map();
  for (const p of points.filter((q) => q[axis] === value)) {
    levels.set(p[along], new Set([...(levels.get(p[along]) ?? []), p[2]]));
  }
  const steps = [...levels].sort(([a], [b]) => a - b).map(([at, zs]) => [at, [...zs].sort((a, b) => a - b).join("/")]);
  const has = (i, z) => steps[i][1].split("/").includes(z);
  return steps.filter(([, z], i) => i === 0 || i === steps.length - 1 || z.includes("/") || !has(i - 1, z) || !has(i + 1, z))
    .map(([at, z]) => `${at}:${z}`).join(" ");
}

/** Counter-clockwise quarter turns of a clockwise list of corners or edges. */
const turned = (list, turns) => list.slice(turns) + list.slice(0, turns);

function insideTriangle(p, [a, b, c]) {
  const side = (s, e) => (e[0] - s[0]) * (p[1] - s[1]) - (e[1] - s[1]) * (p[0] - s[0]);
  const signs = [side(a, b), side(b, c), side(c, a)];
  return signs.every((s) => s >= -1e-9) || signs.every((s) => s <= 1e-9);
}

/** Height of the highest upward surface at a point, or null if nothing covers it. */
function surfaceAt(mesh, x, y) {
  let top = null;
  for (const face of mesh.faces) {
    const [a, b, c] = face.v.map((i) => mesh.verts[i]);
    if (normal([a, b, c])[2] <= 1e-6 || !insideTriangle([x, y], [a, b, c])) continue;
    const d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]);
    const u = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d;
    const v = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d;
    const z = u * a[2] + v * b[2] + (1 - u - v) * c[2];
    if (top === null || z > top) top = z;
  }
  return top;
}

/** Surface number of the highest upward face at a point. */
function surfaceNumberAt(mesh, x, y) {
  let found = -1;
  let top = -Infinity;
  for (const face of mesh.faces) {
    const points = face.v.map((i) => mesh.verts[i]);
    const height = Math.max(...points.map((p) => p[2]));
    if (normal(points)[2] > 1e-6 && insideTriangle([x, y], points) && height > top) {
      top = height;
      found = face.material;
    }
  }
  return found;
}

/** Just inside each tile edge, so a road or terrain can be compared with its neighbour. */
function edgeSamples(mesh) {
  const inset = 4.95;
  const along = [-3.75, 0, 3.75];
  return [...along.map((a) => [a, inset]), ...along.map((a) => [a, -inset]), ...along.map((a) => [inset, a]), ...along.map((a) => [-inset, a])]
    .map(([x, y]) => [x, y, surfaceNumberAt(mesh, x, y)]);
}

function edgeSurfaces(samples, side) {
  const [axis, along, value] = { top: [1, 0, 4.95], bottom: [1, 0, -4.95], right: [0, 1, 4.95], left: [0, 1, -4.95] }[side];
  return samples.filter((p) => p[axis] === value).sort((a, b) => a[along] - b[along]).map((p) => p[2]).join(",");
}

/** Sample points across a tile that fall outside a footprint, away from every grid line. */
function pointsOutside([x0, y0, x1, y1]) {
  const points = [];
  for (let x = -4.875; x < 5; x += 0.25) {
    for (let y = -4.875; y < 5; y += 0.25) {
      if (x < x0 || x > x1 || y < y0 || y > y1) points.push([x, y]);
    }
  }
  return points;
}

/** Does the line from p to q pass through triangle t? */
function lineHits(p, q, t) {
  const sub = (u, v) => [u[0] - v[0], u[1] - v[1], u[2] - v[2]];
  const cross = (u, v) => [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
  const dot = (u, v) => u[0] * v[0] + u[1] * v[1] + u[2] * v[2];
  const d = sub(q, p);
  const e1 = sub(t[1], t[0]);
  const e2 = sub(t[2], t[0]);
  const h = cross(d, e2);
  const det = dot(e1, h);
  if (Math.abs(det) < 1e-9) return false;
  const s = sub(p, t[0]);
  const u = dot(s, h) / det;
  const c = cross(s, e1);
  const v = dot(d, c) / det;
  const along = dot(e2, c) / det;
  return u >= 0 && v >= 0 && u + v <= 1 && along >= 0 && along <= 1;
}

/** Places on a tile where a road or a plaza with a soft edge ends without its strip, or where a strip has no ground under it. */
function bareEdges(body, floors, soft) {
  const meshes = [...body.matchAll(/node trimesh \S+\n([\s\S]*?)endnode/g)].map(([, block]) => {
    const mesh = parseMesh(block);
    const flat = mesh.faces.map((f) => f.v.map((i) => mesh.verts[i])).filter((t) => normal(t)[2] > 1e-6 && t.every((p) => p[2] === t[0][2]));
    return { texture: /bitmap (\S+)/.exec(block)?.[1], over: block.includes("transparencyhint 1"), flat };
  });
  const grounds = meshes.filter((m) => !m.over && floors.includes(m.texture));
  const strips = meshes.filter((m) => m.over);
  const lies = (list, x, y) => {
    for (const { texture, flat } of list) {
      const under = flat.find((t) => insideTriangle([x, y], t));
      if (under) return { texture, z: under[0][2] };
    }
    return null;
  };
  let bare = 0;
  let empty = 0;
  for (let x = -4.93; x < 5; x += 0.25) {
    for (let y = -4.93; y < 5; y += 0.25) {
      const here = lies(grounds, x, y);
      const over = lies(strips, x, y);
      if (over && !here) empty++;
      if (!here) continue;
      for (const [dx, dy] of [[0.25, 0], [0, 0.25]]) {
        const there = lies(grounds, x + dx, y + dy);
        if (!there || there.z !== here.z || there.texture === here.texture || !soft.includes(here.texture > there.texture ? here.texture : there.texture)) continue;
        if (!over && !lies(strips, x + dx, y + dy)) bare++;
      }
    }
  }
  return { bare, empty };
}

/** How many metres of the ground one picture covers in a mesh, the least and the most. */
function covers(block) {
  const lines = block.split("\n");
  const { verts } = parseMesh(block);
  const away = (a, b) => Math.hypot(...a.map((v, k) => v - b[k]));
  const uvs = readBlock(lines, "tverts").map((p) => p.slice(0, 2).map(Number));
  const sizes = [];
  for (const face of readBlock(lines, "faces").map((p) => p.slice(0, 7).map(Number))) {
    if (face.slice(0, 3).some((i) => verts[i][2] !== verts[face[0]][2])) continue;
    for (const [i, j] of [[0, 1], [1, 2], [2, 0]]) {
      const metres = away(verts[face[i]], verts[face[j]]);
      if (metres > 0.5) sizes.push(metres / away(uvs[face[4 + i]], uvs[face[4 + j]]));
    }
  }
  return [Math.min(...sizes), Math.max(...sizes)];
}

/** Count separate walkable areas, joining triangles that share an edge. */
function floorRegions(faces) {
  const parent = faces.map((_, i) => i);
  const find = (i) => (parent[i] === i ? i : (parent[i] = find(parent[i])));
  const edges = new Map();
  faces.forEach((face, i) => {
    for (let k = 0; k < 3; k++) {
      const key = [face.v[k], face.v[(k + 1) % 3]].sort((a, b) => a - b).join("-");
      if (edges.has(key)) parent[find(i)] = find(edges.get(key));
      else edges.set(key, i);
    }
  });
  return new Set(faces.map((_, i) => find(i))).size;
}

/** Vertices lying part way along another triangle's edge can trap pathfinding. */
export function tJunctions({ verts, faces }) {
  const used = new Set(faces.flatMap((f) => f.v));
  const onEdge = (p, a, b) => {
    const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    const t = ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1] + (p[2] - a[2]) * d[2]) / (d[0] ** 2 + d[1] ** 2 + d[2] ** 2);
    if (t <= 1e-6 || t >= 1 - 1e-6) return false;
    return Math.hypot(a[0] + t * d[0] - p[0], a[1] + t * d[1] - p[1], a[2] + t * d[2] - p[2]) < 1e-6;
  };
  let count = 0;
  for (const face of faces) {
    for (let k = 0; k < 3; k++) {
      const a = verts[face.v[k]];
      const b = verts[face.v[(k + 1) % 3]];
      for (const i of used) if (onEdge(verts[i], a, b)) count++;
    }
  }
  return count;
}

export function verifyHak(buffer, spec) {
  const failures = [];
  let passed = 0;
  const check = (ok, message) => {
    if (ok) passed++;
    else failures.push(message);
  };

  const hak = readHak(buffer);
  const walkable = new Set([spec.floorSurface, ...[...(spec.crossers ?? []), ...(spec.terrains ?? [])].flatMap((c) => [c.surface, ...(c.liquid?.deck ? [c.liquid.deck.surface] : [])])]
    .map((name) => SURFACES[name]));
  const set = hak.get(`${spec.prefix}.set`);
  check(!!set, ".set file present");
  check(hak.has(`${spec.prefix}palstd.itp`), "palette present");
  if (!set) return { passed, failures, notes: [] };

  // somebody's own picture may be as they like it, so a seam is named and nothing fails
  const notes = [];
  for (const { key, label, texture, ground } of texturesOf(spec).filter((t) => t.texture.file)) {
    const picture = hak.get(`${spec.prefix}_${key}.tga`);
    check(!!picture, `${label}: its picture isn't in the hak`);
    if (picture) notes.push(...faults(readTga(picture), ground).map((what) => `${label}, ${texture.file}: ${what}`));
  }

  const stock = new Set((spec.terrains ?? []).map((t) => t.liquid?.game));
  for (const [i, { name, liquid }] of (spec.terrains ?? []).entries()) {
    if (!liquid) continue;
    const own = `${spec.prefix}_l${i}`;
    check(liquid.game ? !hak.has(`${own}.tga`) : hak.has(`${own}.tga`), `${name}: its picture is ${liquid.game ? "the game's, and it is in the hak all the same" : "not in the hak"}`);
    check(!liquid.deck || hak.has(`${spec.prefix}_d${i}.tga`), `${name}: the picture of its bridges isn't in the hak`);
    check(liquid.game || liquid.kind !== "water" || hak.has(`${own}.txi`), `${name}: nothing says how it moves`);
  }

  // the strips of a soft edge: there at the side of the road, and gone at the side of the grass
  const floors = texturesOf(spec).filter((t) => t.ground);
  const soft = [...(spec.crossers ?? []).map((c, i) => [`x${i}`, c]), ...(spec.terrains ?? []).map((t, i) => [`t${i}`, t])].filter(([, item]) => isSoft(item));
  for (const [key, { name }] of soft) {
    const [strips, corners] = ["e", "c"].map((letter) => hak.get(`${spec.prefix}_${key}${letter}.tga`));
    check(strips && corners, `${name}: the picture of its soft edge isn't in the hak`);
    if (!strips) continue;
    const picture = readTga(strips);
    const row = (from, want) => [...Array(picture.width).keys()].every((x) => picture.there(x, picture.height - 1 - from) === want);
    const quarter = picture.height / 4;
    const right = [0, 1, 2, 3].every((n) => row(n * quarter, n % 2 ? 255 : 0) && row((n + 1) * quarter - 1, n % 2 ? 0 : 255));
    check(picture.holes && right, `${name}: its soft edge ends in a line`);
  }

  const setBytes = set.toString("latin1");
  check(setBytes.includes("\r\n") && !setBytes.replace(/\r\n/g, "").includes("\n"), ".set uses CRLF only");

  const sections = setBytes.split(/\r\n(?=\[)/);
  const fields = (s) => Object.fromEntries(s.split("\r\n").filter((l) => l.includes("=")).map((l) => l.split(/=(.*)/s).slice(0, 2)));
  const tiles = sections.filter((s) => /^\[TILE\d+\]/.test(s)).map(fields);
  const hooks = (n) => sections.filter((s) => s.startsWith(`[TILE${n}DOOR`)).map(fields);
  const count = Number(/\[TILES\]\r\nCount=(\d+)/.exec(setBytes)?.[1]);
  const expected = Object.keys(tilesFor(spec)).length;
  check(count === tiles.length && count === expected, `.set tile count is ${count}, expected ${expected}`);
  const crosserCount = (spec.doors ? 1 : 0) + (spec.crossers?.length ?? 0);
  check(setBytes.includes(`[CROSSER TYPES]\r\nCount=${crosserCount}\r\n`), `.set should have ${crosserCount} crossers`);
  const names = terrainNames(spec);
  const terrainCount = Object.keys(names).length;
  check(setBytes.includes(`[TERRAIN TYPES]\r\nCount=${terrainCount}\r\n`), `.set should have ${terrainCount} terrains`);
  if (!spec.heights) {
    check(setBytes.includes(`[PRIMARY RULES]\r\nCount=${terrainCount ** 2}\r\n`), `.set should have ${terrainCount ** 2} rules`);
  }
  const palette = hak.get(`${spec.prefix}palstd.itp`);
  check(palette.includes("doorway") === spec.doors, "palette doorway brush doesn't match the doors setting");
  const step = spec.heights?.step ?? 0;
  check(palette.includes("raiselower") === !!spec.heights, "palette Raise/Lower brush doesn't match the heights setting");
  check(setBytes.includes(`HasHeightTransition=${spec.heights ? 1 : 0}\r\n`), "HasHeightTransition doesn't match the heights setting");
  check(setBytes.includes(`Transition=${step || 3}\r\n`), `Transition isn't ${step || 3}`);
  for (const brush of [...(spec.crossers ?? []), ...(spec.terrains ?? [])]) {
    check(palette.includes(brush.name.toLowerCase()), `palette has no ${brush.name} brush`);
  }

  const letters = Object.fromEntries(Object.entries(names).map(([letter, name]) => [name, letter]));
  const patterns = tiles.map((t) => ["TopLeft", "TopRight", "BottomRight", "BottomLeft"].map((k) => letters[t[k]]).join(""));
  const heights = tiles.map((t) => ["TopLeft", "TopRight", "BottomRight", "BottomLeft"].map((k) => t[`${k}Height`]).join(""));
  const doorEdges = tiles.map((t) => ["Top", "Right", "Bottom", "Left"].map((k, i) => (t[k] === "Doorway" ? "TRBL"[i] : "-")).join(""));
  const roadEdges = tiles.map((t) => ["Top", "Right", "Bottom", "Left"].map((k, i) => (t[k] && t[k] !== "Doorway" ? "TRBL"[i] : "-")).join(""));
  const plainRoad = (n) => roadEdges[n] === "----";
  const defs = Object.values(tilesFor(spec));

  // a group's tile must exist, and the palette must offer it, or it can never be placed
  const groups = sections.filter((s) => /^\[GROUP\d+\]/.test(s)).map(fields);
  const wantedGroups = groupsOf(spec);
  const tileKeys = Object.keys(tilesFor(spec));
  check(groups.length === wantedGroups.length, `.set has ${groups.length} groups, expected ${wantedGroups.length}`);
  wantedGroups.forEach((want) => {
    const group = groups.find((g) => g.Name === want.name);
    const listed = want.keys.map((_, n) => Number(group?.[`Tile${n}`]));
    check(group && listed.every((index, n) => index === tileKeys.indexOf(want.keys[n])), `group ${want.name} doesn't point at its tiles`);
    check(group && Number(group.Rows) === want.rows && Number(group.Columns) === want.cols, `group ${want.name} has the wrong size`);
    const first = tiles[listed[0]];
    check(first && (want.label ? palette.includes(want.label) : true) && palette.includes(first.Model), `palette doesn't offer group ${want.name}`);
  });

  // every layout the Raise/Lower rules can paint needs a plain tile, outside any group
  const grouped = new Set(groups.flatMap((g) => Object.entries(g).filter(([k]) => /^Tile\d+$/.test(k)).map(([, v]) => Number(v))));
  const missingHeights = Object.values(HEIGHT_TILES).filter((want) => !patterns.some((p, n) =>
    !grouped.has(n) && plainRoad(n) && p === want.corners && heights[n] === want.heights));
  check(!spec.heights || missingHeights.length === 0,
    `height layouts missing: ${missingHeights.map((t) => `${t.corners}/${t.heights}`).join(", ")}`);

  // every painted combination must be reachable by rotating some tile
  const missing = [];
  for (let i = 0; i < 16; i++) {
    const target = [0, 1, 2, 3].map((b) => "WF"[(i >> b) & 1]).join("");
    const wallEdges = [0, 1, 2, 3].filter((e) => target[e] === "W" && target[(e + 1) % 4] === "W");
    const subsets = spec.doors ? 1 << wallEdges.length : 1;
    for (let mask = 0; mask < subsets; mask++) {
      const wanted = [0, 1, 2, 3].map((e) => {
        const bit = wallEdges.indexOf(e);
        return bit >= 0 && (mask >> bit) & 1 ? "TRBL"[e] : "-";
      }).join("");
      const flags = (d) => [...d].map((c) => (c === "-" ? "0" : "1")).join("");
      const found = patterns.some((p, n) => heights[n] === "0000" && !grouped.has(n) && plainRoad(n) && [0, 1, 2, 3].some((k) =>
        turned(p, k) === target && turned(flags(doorEdges[n]), k) === flags(wanted)));
      if (!found) missing.push(`${target}/${wanted}`);
    }
  }
  check(missing.length === 0, `tile combinations missing: ${missing.join(", ")}`);

  // every way of painting the terrains has to have a tile, or the brush gets stuck
  const missingLayouts = terrainLayouts(spec).filter((layout) => !patterns.some((p, n) =>
    heights[n] === "0000" && !grouped.has(n) && plainRoad(n) && doorEdges[n] === "----"
    && [0, 1, 2, 3].some((k) => turned(p, k) === layout)));
  check(missingLayouts.length === 0, `terrain layouts missing: ${missingLayouts.join(", ")}`);

  // every road shape on open ground, or a road can't be drawn through a junction
  if (spec.crossers?.length) {
    const flags = (n) => [...roadEdges[n]].map((c) => (c === "-" ? "0" : "1")).join("");
    const missingRoads = ["1000", "1100", "1010", "1110", "1111"].filter((want) => !patterns.some((p, n) =>
      p === "FFFF" && heights[n] === "0000" && !grouped.has(n) && [0, 1, 2, 3].some((k) => turned(flags(n), k) === want)));
    check(missingRoads.length === 0, `road shapes missing: ${missingRoads.join(", ")}`);
  }

  const edges = [];
  const profiles = [];
  tiles.forEach((tile, n) => {
    const model = tile.Model;
    const mdl = hak.get(`${model}.mdl`);
    const wok = hak.get(`${model}.wok`);
    check(mdl && wok, `${model} needs both mdl and wok`);
    check(model.length <= 16, `${model} is longer than 16 characters`);
    check(hak.has(`${tile.ImageMap2D}.tga`), `${tile.ImageMap2D} minimap missing`);
    if (!mdl || !wok) return;

    const body = ascii(mdl);
    for (const [, texture] of body.matchAll(/bitmap (\S+)/g)) {
      check(hak.has(`${texture}.tga`) || stock.has(texture), `${model} uses missing texture ${texture}`);
    }
    check(!body.includes("renderhint"), `${model} has a renderhint but no normal maps`);
    check(/node aabb/.test(body), `${model} has no aabb node`);
    check(["ml1", "ml2", "sl1", "sl2"].every((s) => body.includes(s)), `${model} lacks ml/sl nodes`);
    check([...body.matchAll(/^node \w+ (\S+)/gm)].every(([, name]) => name.length <= 32), `${model} node name over 32 characters`);

    const walk = parseMesh(ascii(wok));
    const def = defs[n] ?? { doors: "" };
    const mixed = heights[n] !== "0000";
    let area = 0;
    let bad = 0;
    let steepest = 0;
    const floorTriangles = [];
    const wetTriangles = [];
    const floorFaces = [];
    const surfaces = [];
    for (const face of walk.faces) {
      const points = face.v.map((i) => walk.verts[i]);
      const [nx, ny, nz] = normal(points);
      if (Math.hypot(nx, ny, nz) < 1e-6) bad++;
      if (Math.abs(nz) > 1e-6) {
        area += Math.abs(nz) / 2;
        if (nz < 0) bad++;
        surfaces.push(points);
        if (Object.values(LIQUIDS).includes(face.material)) wetTriangles.push(points);
      }
      if (walkable.has(face.material)) {
        const level = points.every((p) => p[2] === points[0][2]);
        if (mixed) {
          if (level && points[0][2] !== 0 && points[0][2] !== step) bad++;
          if (!level && def.feature !== "stairs" && !def.ramp) bad++;
          steepest = Math.max(steepest, (Math.atan2(Math.hypot(nx, ny), nz) * 180) / Math.PI);
        } else if (points[0][2] !== 0) bad++;
        floorTriangles.push(points);
        floorFaces.push(face);
      }
    }
    check(Math.abs(area - 100) < 1e-3, `${model} walkmesh covers ${area.toFixed(2)} sq m, not 100`);
    check(bad === 0, `${model} has ${bad} bad walkmesh faces`);
    check(tJunctions(walk) === 0, `${model} walkmesh has T-junctions`);
    check(steepest <= MAX_SLOPE + 0.01, `${model} has a walkable slope of ${steepest.toFixed(1)} degrees`);
    // a building can split a tile's floor, and its outer edges are checked below instead
    if (!mixed && def.feature !== "group") {
      check(floorFaces.length === 0 || floorRegions(floorFaces) === 1, `${model} floor is split into separate areas`);
    }
    // the whole point of stairs: one unbroken walk from the low ground to the high ground
    if (def.feature === "stairs" || def.ramp) {
      const zs = floorTriangles.flat().map((p) => p[2]);
      check(floorRegions(floorFaces) === 1 && Math.min(...zs) === 0 && Math.max(...zs) === step,
        `${model} stairs don't connect the two levels`);
    }
    // a lift crosses by door, so walking between its levels would mean the cliff has a hole
    if (def.feature === "lift") check(floorRegions(floorFaces) === 2, `${model} lift levels should be separate floors`);

    // a feature is a modifier: outside its footprint it must be the tile it replaces
    if (def.base) {
      const baseWok = hak.get(`${spec.prefix}_${def.base}_01.wok`);
      const baseIndex = Object.keys(tilesFor(spec)).indexOf(def.base);
      check(patterns[n] === patterns[baseIndex] && heights[n] === heights[baseIndex], `${model} has different corners from ${def.base}`);
      if (baseWok) {
        const base = parseMesh(ascii(baseWok));
        const changed = pointsOutside(def.footprint).filter(([x, y]) =>
          Math.abs(surfaceAt(walk, x, y) - surfaceAt(base, x, y)) > 1e-3);
        check(changed.length === 0, `${model} changes the terrain outside its footprint at ${changed.length} points`);
      }
    }

    // door hooks: the .set, the model node and the walkable gap must all agree
    const doors = doorEdges[n].replaceAll("-", "");
    const wantedHooks = hooksOf(def);
    check(Number(tile.Doors) === wantedHooks.length, `${model} Doors= doesn't match its door hooks`);
    const entries = hooks(n);
    check(entries.length === wantedHooks.length, `${model} has ${entries.length} door sections for ${wantedHooks.length} doors`);
    (def.hooks ?? []).forEach((want, k) => {
      const i = doors.length + k;
      const entry = entries[i] ?? {};
      const z = want.level * step;
      const near = (a, b) => Math.abs(a - b) < 0.006; // .set files keep two decimals
      check(near(Number(entry.X), want.x) && near(Number(entry.Y), want.y) && Number(entry.Z) === z
        && Number(entry.Orientation) === want.orientation, `${model} DOOR${i} isn't where the feature puts it`);
      const node = `${model}_D${String(i + 1).padStart(2, "0")}`;
      const block = new RegExp(`node dummy ${node}\\n[\\s\\S]*?position\\s+(\\S+)\\s+(\\S+)\\s+(\\S+)`).exec(body);
      check(block && near(Number(block[1]), want.x) && near(Number(block[2]), want.y) && near(Number(block[3]), z),
        `${model} hook ${node} is missing or misplaced`);
      // you stand in front of a door to use it
      const [outX, outY] = want.out;
      const front = [want.x + outX * 0.2, want.y + outY * 0.2];
      const standing = floorTriangles.some((t) => t[0][2] === z && insideTriangle(front, t));
      check(standing, `${model} has no floor to stand on at hook ${node}`);

      // an open door must show the way through, not a wall behind it
      const meshes = [...body.matchAll(/node trimesh \S+\n([\s\S]*?)endnode/g)].map(([, block]) => parseMesh(block));
      const triangles = meshes.flatMap((m) => m.faces.map((f) => f.v.map((v) => m.verts[v])));
      const blocked = [-0.7, 0, 0.7].flatMap((side) => [0.5, 1.5, 2.5].map((up) => [side, z + up])).filter(([side, height]) => {
        const x = want.x + Math.abs(outY) * side;
        const y = want.y + Math.abs(outX) * side;
        return triangles.some((t) => lineHits([x + outX * 0.01, y + outY * 0.01, height], [x - outX * 1.2, y - outY * 1.2, height], t));
      });
      check(blocked.length === 0, `${model} doorway at ${node} is blocked by model faces`);
    });
    [...doors].forEach((edge, i) => {
      const want = DOOR_HOOKS[edge];
      const entry = entries[i] ?? {};
      check(Number(entry.X) === want.x && Number(entry.Y) === want.y && Number(entry.Orientation) === want.orientation,
        `${model} DOOR${i} doesn't sit on edge ${edge}`);
      check(entry.Type === "0", `${model} DOOR${i} isn't a generic door`);
      const node = `${model}_D${String(i + 1).padStart(2, "0")}`;
      const block = new RegExp(`node dummy ${node}\\n[\\s\\S]*?position\\s+(\\S+)\\s+(\\S+)\\s+(\\S+)`).exec(body);
      check(block && Number(block[1]) === want.x && Number(block[2]) === want.y, `${model} hook ${node} is missing or misplaced`);
      const probe = [want.x * 0.98, want.y * 0.98];
      check(floorTriangles.some((t) => insideTriangle(probe, t)), `${model} has no walkable floor at door ${edge}`);
    });

    // with heights, any tile can also sit one level up, so test it there as well
    const border = walk.verts.filter((v) => Math.abs(v[0]) === 5 || Math.abs(v[1]) === 5);
    const sides = ["top", "right", "bottom", "left"];
    const samples = edgeSamples(walk);
    profiles[n] = Object.fromEntries(sides.map((side) => [side, edgeProfile(border, side)]));
    const multiTile = def.feature === "group" && def.cols * def.rows > 1;
    for (const lift of multiTile ? [] : spec.heights ? [0, 1] : [0]) {
      for (let turns = 0; turns < 4; turns++) {
        const rotated = border.map((v) => rotate(v, turns)).map(([x, y, z]) => [x, y, z + lift * step]);
        const turnedSamples = samples.map((p) => rotate(p, turns));
        const profile = Object.fromEntries(sides.map((s) => [s, `${edgeProfile(rotated, s)} on ${edgeSurfaces(turnedSamples, s)}`]));
        const flags = [...doorEdges[n]].map((c) => (c === "-" ? "0" : "1")).join("");
        const levels = [...heights[n]].map((h) => Number(h) + lift).join("");
        const roads = [...roadEdges[n]].map((c) => (c === "-" ? "0" : "1")).join("");
        edges.push({ model, corners: turned(patterns[n], turns), doors: turned(flags, turns), roads: turned(roads, turns), levels: turned(levels, turns), profile });
      }
    }

    const { bare, empty } = bareEdges(body, floors.map((f) => `${spec.prefix}_${f.key}`), soft.map(([key]) => `${spec.prefix}_${key}`));
    check(bare === 0, `${model} has a soft edge that is cut off at ${bare} places`);
    check(empty === 0, `${model} has nothing under its soft edge at ${empty} places`);

    for (const { key, label, texture } of floors.filter((f) => f.texture.meters)) {
      const meshes = [...body.matchAll(/node trimesh \S+\n([\s\S]*?)endnode/g)].filter(([, block]) => block.includes(`bitmap ${spec.prefix}_${key}\n`) || block.includes(`bitmap ${spec.prefix}_${key}\r`));
      const wrong = meshes.map(([, block]) => covers(block)).find((sizes) => Number.isFinite(sizes[0]) && sizes.some((size) => Math.abs(size - texture.meters) > 0.1));
      check(!wrong, `${model}: ${label} covers ${wrong?.[0].toFixed(1)} m of the ground, not ${texture.meters}`);
    }

    // every wall face must look at walkable floor, or backface culling hides it
    let backwards = 0;
    for (const [, block] of body.matchAll(/node trimesh \S+_wall_(?:lo|hi)\n([\s\S]*?)endnode/g)) {
      const mesh = parseMesh(block);
      for (const face of mesh.faces) {
        const points = face.v.map((i) => mesh.verts[i]);
        const [nx, ny] = normal(points);
        const length = Math.hypot(nx, ny);
        const x = (points[0][0] + points[1][0] + points[2][0]) / 3 + (nx / length) * 0.5;
        const y = (points[0][1] + points[1][1] + points[2][1]) / 3 + (ny / length) * 0.5;
        if (![...floorTriangles, ...wetTriangles].some((t) => insideTriangle([x, y], t))) backwards++;
      }
    }
    check(backwards === 0, `${model} has ${backwards} wall faces pointing away from the floor`);

    // a cliff face must look out over lower ground
    let inward = 0;
    for (const [, block] of body.matchAll(/node trimesh \S+_cliff\n([\s\S]*?)endnode/g)) {
      const mesh = parseMesh(block);
      for (const face of mesh.faces) {
        const points = face.v.map((i) => mesh.verts[i]);
        const [nx, ny] = normal(points);
        const length = Math.hypot(nx, ny);
        const x = (points[0][0] + points[1][0] + points[2][0]) / 3 + (nx / length) * 0.5;
        const y = (points[0][1] + points[1][1] + points[2][1]) / 3 + (ny / length) * 0.5;
        const top = Math.max(...points.map((p) => p[2]));
        if (!surfaces.some((t) => insideTriangle([x, y], t) && Math.max(...t.map((p) => p[2])) < top)) inward++;
      }
    }
    check(inward === 0, `${model} has ${inward} cliff faces pointing into the ground`);
  });

  // a multi-tile group meets itself at its seams, and leaves plain ground along its outer edges
  defs.forEach((def, n) => {
    if (def.feature !== "group" || def.cols * def.rows === 1 || !profiles[n]) return;
    const plain = profiles[tileKeys.indexOf(def.base)];
    for (const [side, opposite, dc, dr] of [["top", "bottom", 0, 1], ["right", "left", 1, 0], ["bottom", "top", 0, -1], ["left", "right", -1, 0]]) {
      const partner = defs.findIndex((d) => d.featureIndex === def.featureIndex && d.col === def.col + dc && d.row === def.row + dr);
      const want = partner >= 0 ? profiles[partner]?.[opposite] : plain?.[side];
      check(profiles[n][side] === want, `${tiles[n].Model} ${side} edge doesn't match ${partner >= 0 ? "the rest of its group" : "plain ground"}`);
    }
  });

  // edges clockwise are T, R, B, L; a door on one side needs a door on the other
  let pairs = 0;
  let mismatched = 0;
  const examples = new Set();
  const mismatch = (a, edgeA, b, edgeB) => {
    mismatched++;
    if (examples.size < 4) examples.add(`${a.model} [${edgeA}] against ${b.model} [${edgeB}]`);
  };
  for (const a of edges) {
    for (const b of edges) {
      if (a.corners[1] === b.corners[0] && a.corners[2] === b.corners[3] && a.doors[1] === b.doors[3] && a.roads[1] === b.roads[3]
        && a.levels[1] === b.levels[0] && a.levels[2] === b.levels[3]) {
        pairs++;
        if (a.profile.right !== b.profile.left) mismatch(a, a.profile.right, b, b.profile.left);
      }
      if (a.corners[0] === b.corners[3] && a.corners[1] === b.corners[2] && a.doors[0] === b.doors[2] && a.roads[0] === b.roads[2]
        && a.levels[0] === b.levels[3] && a.levels[1] === b.levels[2]) {
        pairs++;
        if (a.profile.top !== b.profile.bottom) mismatch(a, a.profile.top, b, b.profile.bottom);
      }
    }
  }
  check(pairs > 0 && mismatched === 0, `${mismatched} of ${pairs} neighbour edges don't match: ${[...examples].join("; ")}`);
  return { passed, failures, pairs, notes };
}

export function verifyTileset(tileset) {
  return verifyHak(fs.readFileSync(hakPath(tileset)), tileset.spec);
}
