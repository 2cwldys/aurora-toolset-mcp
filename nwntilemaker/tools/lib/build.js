// Turn a tileset.json into models with Blender, then pack the .hak.
import { spawn } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { hakFile, minimapFile, paletteFile, setFile } from "./aurora.js";
import { BLENDER_SCRIPT, EXPORT, MODEL_SCRIPT, blenderPath, hakName, loadTileset } from "./project.js";
import { isSoft, texturesOf } from "./spec.js";
import { DEMO_DOORS, DEMO_MAP, DOOR_HOOKS, HEIGHT_DEMO, LIQUIDS, STREET_DEMO, SURFACES, tilesFor } from "./tiles.js";

const modelParts = (spec) => (spec.features ?? []).flatMap((f) => f.parts).filter((p) => p.shape === "model");

function artworkPaths(tileset) {
  return [...texturesOf(tileset.spec).map((t) => t.texture), ...modelParts(tileset.spec), ...(tileset.spec.terrains ?? []).flatMap((t) => [t.liquid, t.liquid?.deck])]
    .filter((t) => t?.file)
    .map((t) => path.resolve(tileset.dir, t.file));
}

/** Changes when anything that shapes the output changes, so unchanged sets can be skipped. */
function buildHash(tileset, render) {
  const hash = crypto.createHash("sha256");
  hash.update(JSON.stringify(tileset.spec));
  hash.update(String(render));
  for (const script of [BLENDER_SCRIPT, ...["edges.py", "nwn_mdl.py"].map((name) => path.join(path.dirname(BLENDER_SCRIPT), name))]) hash.update(fs.readFileSync(script));
  for (const file of artworkPaths(tileset)) hash.update(fs.readFileSync(file));
  return hash.digest("hex");
}

function blenderJob(tileset) {
  const { spec, dir } = tileset;
  const placed = (t) => (t.file ? { ...t, file: path.resolve(dir, t.file) } : t);
  const textures = Object.fromEntries(Object.entries(spec.textures).map(([key, t]) => [key, placed(t)]));
  const grounds = Object.fromEntries(["crossers", "terrains"].filter((kind) => spec[kind])
    .map((kind) => [kind, spec[kind].map((item) => ({
      ...item, texture: placed(item.texture), edge: isSoft(item) ? "soft" : "straight", ...(item.liquid ? { liquid: { ...placed(item.liquid), ...(item.liquid.deck ? { deck: placed(item.liquid.deck) } : {}) } } : {}),
    }))]));
  const features = (spec.features ?? []).map((feature) => ({
    ...feature, parts: feature.parts.map((part) => (part.shape === "model" ? { ...part, file: path.resolve(dir, part.file) } : part)),
  }));
  return {
    ...spec,
    ...grounds,
    features,
    textures,
    floorSurfaceId: SURFACES[spec.floorSurface],
    tiles: Object.fromEntries(Object.entries(tilesFor(spec)).map(([k, t]) => {
      const { corners, doors, heights, feature, hooks, solids, featureIndex, col, row, cols, rows,
        painted, roadEdges, crosser, ramp, base } = t;
      return [k, { corners, doors, heights, feature, hooks, solids, featureIndex, col, row, cols, rows,
        painted, roadEdges, crosser, ramp, base }];
    })),
    doorHooks: DOOR_HOOKS,
    demoMap: DEMO_MAP,
    demoDoors: spec.doors ? DEMO_DOORS : {},
    heightDemo: HEIGHT_DEMO,
    streetDemo: STREET_DEMO,
    crosserSurfaceIds: (spec.crossers ?? []).map((c) => SURFACES[c.surface]),
    deckSurfaceIds: (spec.terrains ?? []).map((t) => SURFACES[t.liquid?.deck?.surface] ?? null),
    terrainSurfaceIds: (spec.terrains ?? []).map((t) => (t.liquid ? LIQUIDS[t.liquid.kind] : SURFACES[t.surface])),
  };
}

function runBlender(tileset, threads, script, args, logName, sign) {
  fs.mkdirSync(tileset.out, { recursive: true });
  const logFile = path.join(tileset.out, logName);
  const log = fs.openSync(logFile, "w");
  args = ["-b", "--factory-startup", "--python-exit-code", "1", "-t", String(threads), "--python", script, "--", ...args];
  return new Promise((resolve, reject) => {
    const child = spawn(blenderPath(), args, { stdio: ["ignore", log, log], windowsHide: true });
    child.on("error", reject);
    child.on("close", (code) => {
      fs.closeSync(log);
      const finished = fs.readFileSync(logFile, "utf8").includes(sign);
      if (code === 0 && finished) resolve();
      else reject(new Error(`Blender failed for ${tileset.id} (exit ${code}). See ${logFile}`));
    });
  });
}

/** The tileset's own script makes its buildings, if they aren't there yet. */
async function makeBuildings(tileset, threads) {
  await runBlender(tileset, threads, path.join(tileset.dir, MODEL_SCRIPT), [], "buildings.log", "");
  const made = loadTileset(tileset.id);
  if (made.unmade) throw new Error(`${MODEL_SCRIPT} of ${tileset.id} didn't make every model that tileset.json names.`);
  return Object.assign(tileset, made);
}

export function pack(tileset) {
  const { spec, out } = tileset;
  const resources = [
    { name: spec.prefix, ext: "set", data: setFile(spec) },
    { name: `${spec.prefix}palstd`, ext: "itp", data: paletteFile(spec) },
  ];
  for (const [key, { corners, doors, heights, solids }] of Object.entries(tilesFor(spec))) {
    resources.push({ name: `mi${spec.prefix}_${key}`, ext: "tga", data: minimapFile(corners, doors, heights, solids) });
  }
  for (const folder of ["models", "textures"]) {
    for (const file of fs.readdirSync(path.join(out, folder)).sort()) {
      const { name, ext } = path.parse(file);
      resources.push({ name, ext: ext.slice(1), data: fs.readFileSync(path.join(out, folder, file)) });
    }
  }
  fs.mkdirSync(EXPORT, { recursive: true });
  const hak = hakPath(tileset);
  fs.writeFileSync(hak, hakFile(resources));
  return hak;
}

export const hakPath = (tileset) => path.join(EXPORT, `${hakName(tileset.spec)}.hak`);

/** render: "render", "fast" (quick previews) or "norender". Returns "built" or "skipped". */
export async function buildTileset(tileset, { jobs = 1, render = "render", force = false } = {}) {
  const threads = Math.max(1, Math.floor(os.availableParallelism() / jobs));
  if (tileset.unmade) await makeBuildings(tileset, threads);
  const hashFile = path.join(tileset.out, ".buildhash");
  const hash = buildHash(tileset, render);
  const current = fs.existsSync(hashFile) && fs.readFileSync(hashFile, "utf8") === hash;
  if (current && !force && fs.existsSync(hakPath(tileset))) return "skipped";

  fs.mkdirSync(tileset.out, { recursive: true });
  const jobFile = path.join(tileset.out, "job.json");
  fs.writeFileSync(jobFile, JSON.stringify(blenderJob(tileset), null, 2));
  await runBlender(tileset, threads, BLENDER_SCRIPT, [jobFile, tileset.out, render], "build.log", "BUILD_OK");
  pack(tileset);
  fs.writeFileSync(hashFile, hash);
  return "built";
}
