// Turn a tileset.json into models with Blender, then pack the .hak.
import { spawn } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { hakFile, minimapFile, paletteFile, setFile } from "./aurora.js";
import { BLENDER_SCRIPT, EXPORT, blenderPath, hakName } from "./project.js";
import { DEMO_DOORS, DEMO_MAP, DOOR_HOOKS, HEIGHT_DEMO, STREET_DEMO, SURFACES, tilesFor } from "./tiles.js";

const modelParts = (spec) => (spec.features ?? []).flatMap((f) => f.parts).filter((p) => p.shape === "model");

function artworkPaths(tileset) {
  return [...Object.values(tileset.spec.textures), ...modelParts(tileset.spec)]
    .filter((t) => t.file)
    .map((t) => path.resolve(tileset.dir, t.file));
}

/** Changes when anything that shapes the output changes, so unchanged sets can be skipped. */
function buildHash(tileset, render) {
  const hash = crypto.createHash("sha256");
  hash.update(JSON.stringify(tileset.spec));
  hash.update(String(render));
  for (const script of [BLENDER_SCRIPT, path.join(path.dirname(BLENDER_SCRIPT), "nwn_mdl.py")]) hash.update(fs.readFileSync(script));
  for (const file of artworkPaths(tileset)) hash.update(fs.readFileSync(file));
  return hash.digest("hex");
}

function blenderJob(tileset) {
  const { spec, dir } = tileset;
  const textures = Object.fromEntries(Object.entries(spec.textures).map(([key, t]) =>
    [key, t.file ? { ...t, file: path.resolve(dir, t.file) } : t]));
  const features = (spec.features ?? []).map((feature) => ({
    ...feature, parts: feature.parts.map((part) => (part.shape === "model" ? { ...part, file: path.resolve(dir, part.file) } : part)),
  }));
  return {
    ...spec,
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
    terrainSurfaceIds: (spec.terrains ?? []).map((t) => SURFACES[t.surface]),
  };
}

function runBlender(tileset, threads, render) {
  fs.mkdirSync(tileset.out, { recursive: true });
  const jobFile = path.join(tileset.out, "job.json");
  fs.writeFileSync(jobFile, JSON.stringify(blenderJob(tileset), null, 2));
  const logFile = path.join(tileset.out, "build.log");
  const log = fs.openSync(logFile, "w");
  const args = ["-b", "--factory-startup", "--python-exit-code", "1", "-t", String(threads),
    "--python", BLENDER_SCRIPT, "--", jobFile, tileset.out, render];
  return new Promise((resolve, reject) => {
    const child = spawn(blenderPath(), args, { stdio: ["ignore", log, log], windowsHide: true });
    child.on("error", reject);
    child.on("close", (code) => {
      fs.closeSync(log);
      const finished = fs.readFileSync(logFile, "utf8").includes("BUILD_OK");
      if (code === 0 && finished) resolve();
      else reject(new Error(`Blender failed for ${tileset.id} (exit ${code}). See ${logFile}`));
    });
  });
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
  const hashFile = path.join(tileset.out, ".buildhash");
  const hash = buildHash(tileset, render);
  const current = fs.existsSync(hashFile) && fs.readFileSync(hashFile, "utf8") === hash;
  if (current && !force && fs.existsSync(hakPath(tileset))) return "skipped";

  const threads = Math.max(1, Math.floor(os.availableParallelism() / jobs));
  await runBlender(tileset, threads, render);
  pack(tileset);
  fs.writeFileSync(hashFile, hash);
  return "built";
}
