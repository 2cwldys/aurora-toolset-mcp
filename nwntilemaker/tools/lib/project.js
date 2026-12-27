// Where things live, and finding tilesets on disk.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { parseTileset, starterDesign, texturesOf } from "./spec.js";

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
export const TILESETS = process.env.TILEFORGE_TILESETS ?? path.join(ROOT, "tilesets"); // the tests use a folder of their own
export const EXPORT = path.join(ROOT, "export");
export const MODEL_SCRIPT = "art/make_buildings.py";
export const BLENDER_SCRIPT = path.join(ROOT, "tools", "blender", "build_tileset.py");

/** Where Linux keeps it: the PATH, Snap, Flatpak, Steam, or unpacked from blender.org into the home folder, /opt or a folder of programs. */
export function blenderOnLinux(home = os.homedir(), onPath = process.env.PATH ?? "", root = "/") {
  const unpacked = (folder) => (fs.existsSync(folder) ? fs.readdirSync(folder).filter((name) => /^blender/i.test(name))
    .sort((a, b) => b.localeCompare(a, "en", { numeric: true })).map((name) => path.join(folder, name, "blender")) : []);
  return [
    ...onPath.split(path.delimiter).filter(Boolean).map((folder) => path.join(folder, "blender")),
    ...["usr/local/bin", "usr/bin", "snap/bin"].map((folder) => path.join(root, folder, "blender")),
    ...["opt", "usr/local"].flatMap((folder) => unpacked(path.join(root, folder))),
    ...["", "Applications", "Apps", "Programs", ".local/opt", ".local/share", "blender"].flatMap((folder) => unpacked(path.join(home, folder))),
    ...[".steam/steam", ".local/share/Steam"].map((folder) => path.join(home, folder, "steamapps/common/Blender/blender")),
    path.join(root, "var/lib/flatpak/exports/bin/org.blender.Blender"),
    path.join(home, ".local/share/flatpak/exports/bin/org.blender.Blender"),
  ].filter((file) => fs.existsSync(file) && fs.statSync(file).isFile());
}

/** Blender's usual places, the newest version first. */
function blenderGuesses() {
  if (process.platform === "linux") return blenderOnLinux();
  const programs = path.join(os.homedir(), "AppData", "Local", "Programs");
  const inside = (folder, wanted) => (fs.existsSync(folder) ? fs.readdirSync(folder).filter((name) => wanted.test(name)).sort()
    .reverse().map((name) => path.join(folder, name)) : []);
  const versions = (folder) => inside(folder, /^Blender \d/i).map((version) => path.join(version, "blender.exe"));
  return [
    ...versions("C:/Program Files/Blender Foundation"),
    ...inside(programs, /^Blender/i).flatMap((folder) => [path.join(folder, "blender.exe"), ...versions(path.join(folder, "Blender Foundation")), ...versions(folder)]),
    "C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe",
    "C:/Games/Steam/steamapps/common/Blender/blender.exe",
    "/Applications/Blender.app/Contents/MacOS/Blender",
  ];
}

export function blenderPath() {
  const found = [process.env.BLENDER_PATH, ...blenderGuesses()].find((p) => p && fs.existsSync(p));
  if (!found) throw new Error(`Blender not found. Install it from blender.org, or set BLENDER_PATH in .env to your ${process.platform === "win32" ? "blender.exe" : "blender"}.`);
  return found;
}

export function nwnHakFolder() {
  const home = os.homedir();
  const guesses = [...(process.platform === "linux" ? [path.join(home, ".local", "share")] : []), path.join(home, "OneDrive", "Documents"), path.join(home, "Documents")].map((p) => path.join(p, "Neverwinter Nights", "hak"));
  const folder = process.env.NWN_HAK_DIR ?? guesses.find((p) => fs.existsSync(p)) ?? guesses.at(-1);
  if (!fs.existsSync(folder)) throw new Error(`NWN hak folder not found: ${folder}. Set NWN_HAK_DIR in .env.`);
  return folder;
}

export const slugify = (text) =>
  text.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "").slice(0, 40) || "tileset";

/** The hak's filename without .hak: the tileset's theme, cut to the 16 character resref limit. */
export const hakName = (spec) => spec.hak ?? (slugify(spec.name).slice(0, 16).replace(/_+$/, "") || "tileset");

/** Long names can cut down to the same hak, and one would silently overwrite the other. */
export function hakClashes(specs) {
  const seen = new Map();
  const clashes = [];
  for (const spec of specs) {
    const name = hakName(spec);
    if (seen.has(name)) clashes.push(`${seen.get(name)} and ${spec.prefix} would both build ${name}.hak. Set "hak" in one tileset.json.`);
    else seen.set(name, spec.prefix);
  }
  return clashes;
}

export function loadTileset(folder) {
  const file = path.join(TILESETS, folder, "tileset.json");
  const dir = path.dirname(file);
  const raw = JSON.parse(fs.readFileSync(file, "utf8"));
  // Models aren't in git. A tileset with a script for them makes them when it is built; until then its design is read as it is.
  const unmade = fs.existsSync(path.join(dir, MODEL_SCRIPT))
    && (raw.features ?? []).some((f) => f.parts.some((p) => p.shape === "model" && !fs.existsSync(path.join(dir, p.file))));
  const spec = unmade ? raw : parseTileset(raw, file, dir);
  if (!folder.startsWith(`${spec.prefix}_`)) {
    throw new Error(`${file}: prefix ${spec.prefix} doesn't match its folder name`);
  }
  return { id: folder, dir, out: path.join(dir, "out"), spec, unmade };
}

export function allTilesets() {
  if (!fs.existsSync(TILESETS)) return [];
  const tilesets = fs.readdirSync(TILESETS, { withFileTypes: true })
    .filter((e) => e.isDirectory() && fs.existsSync(path.join(TILESETS, e.name, "tileset.json")))
    .map((e) => loadTileset(e.name))
    .sort((a, b) => a.id.localeCompare(b.id));
  const clashes = hakClashes(tilesets.map((t) => t.spec));
  if (clashes.length) throw new Error(clashes.join("\n"));
  return tilesets;
}

/** Accepts prefixes or full folder names. */
export function selectTilesets(names, all) {
  const known = allTilesets();
  if (all) return known;
  if (!names.length) throw new Error("Name at least one tileset, or pass --all.");
  return names.map((name) => {
    const match = known.find((t) => t.id === name || t.spec.prefix === name);
    if (!match) throw new Error(`No tileset called ${name}. Run: tileforge list`);
    return match;
  });
}

export function nextPrefix(reserved = new Set()) {
  const used = new Set([...allTilesets().map((t) => t.spec.prefix), ...reserved]);
  for (let i = 1; i < 100; i++) {
    const prefix = `ztf${String(i).padStart(2, "0")}`;
    if (!used.has(prefix)) return prefix;
  }
  throw new Error("Out of ztf prefixes; pass --prefix.");
}

export function saveTileset(spec) {
  const id = `${spec.prefix}_${slugify(spec.name)}`;
  const dir = path.join(TILESETS, id);
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, "tileset.json"), `${JSON.stringify(spec, null, 2)}\n`);
  return id;
}

/**
 * Save a design that may leave things out: they come from the tileset with the same prefix, or from the starter.
 * files: {"art/house.glb": "where it is now"}. Nothing is written if the design has a problem.
 */
export function saveDesign(design, files = {}) {
  const old = design.prefix && fs.existsSync(TILESETS)
    ? fs.readdirSync(TILESETS).find((name) => name.startsWith(`${design.prefix}_`) && fs.existsSync(path.join(TILESETS, name, "tileset.json"))) : undefined;
  if (!old && !design.name) throw new Error("A new tileset needs a name.");
  const base = old ? JSON.parse(fs.readFileSync(path.join(TILESETS, old, "tileset.json"), "utf8")) : { ...starterDesign(design.name), paletteLabels: true };
  const spec = { ...base, ...design, prefix: design.prefix ?? nextPrefix() };
  for (const key of ["geometry", "textures"]) spec[key] = { ...base[key], ...design[key] };
  // a pattern said anew takes the place of a picture, and another picture needn't cover as much as the one before
  const filled = (before, texture) => {
    const { file, meters, ...rest } = before;
    const stays = file && !texture?.pattern && (texture?.file ?? file) === file;
    return { ...rest, ...(stays ? { file, ...(meters ? { meters } : {}) } : {}), ...texture };
  };
  for (const [name, texture] of Object.entries(design.textures ?? {})) spec.textures[name] = filled(base.textures[name] ?? {}, texture);
  for (const kind of ["crossers", "terrains"].filter((k) => Array.isArray(design[k]))) {
    spec[kind] = design[kind].map((item) => ({
      ...item, texture: filled(base[kind]?.find((one) => one.name === item.name)?.texture ?? starterDesign("x").textures.floor, item.texture),
    }));
  }

  const id = old ?? `${spec.prefix}_${slugify(spec.name)}`;
  const dir = path.join(TILESETS, id);
  const trial = fs.mkdtempSync(path.join(ROOT, ".trial-"));
  try {
    for (const name of old ? fs.readdirSync(dir, { recursive: true }).filter((n) => /^art[\\/].*\.\w+$/.test(n)) : []) {
      fs.cpSync(path.join(dir, name), path.join(trial, name));
    }
    for (const [name, source] of Object.entries(files)) {
      if (!/^art\/[\w-]+\.(glb|png|jpg|jpeg|tga)$/i.test(name)) throw new Error(`${name}: files go to art/NAME.glb, .png, .jpg or .tga`);
      fs.cpSync(source, path.join(trial, name));
    }
    const text = `${JSON.stringify(spec, null, 2)}\n`;
    const parsed = parseTileset(JSON.parse(text), "design", trial);
    const missing = texturesOf(parsed).filter(({ texture }) => texture.file && !fs.existsSync(path.join(trial, texture.file)));
    if (missing.length) throw new Error(missing.map(({ label, texture }) => `${label}: there is no ${texture.file} in the tileset's folder. Give it in files.`).join("\n"));
    const clash = allTilesets().find((t) => t.id !== id && hakName(t.spec) === hakName(parsed));
    if (clash) throw new Error(`${clash.id} already makes ${hakName(parsed)}.hak. Give this one another name, or a "hak" name.`);
    fs.mkdirSync(path.join(dir, "art"), { recursive: true });
    for (const name of Object.keys(files)) fs.cpSync(path.join(trial, name), path.join(dir, name));
    fs.writeFileSync(path.join(dir, "tileset.json"), text);
    return { id, prefix: parsed.prefix, hak: hakName(parsed) };
  } finally {
    fs.rmSync(trial, { recursive: true, force: true });
  }
}

/** Run an async job over items, at most `limit` at once. Failures don't stop the rest. */
export async function pool(items, limit, job) {
  const results = new Array(items.length);
  let next = 0;
  const worker = async () => {
    while (next < items.length) {
      const i = next++;
      try {
        results[i] = { item: items[i], ok: true, value: await job(items[i]) };
      } catch (error) {
        results[i] = { item: items[i], ok: false, error };
      }
    }
  };
  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, worker));
  return results;
}
