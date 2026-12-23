// Confirms that the stone dungeon still matches the first tileset that was proven in Aurora.
//   node tools/regress.js                        zsd01 against archive/zsd01_first_test/proven
//   node tools/regress.js ztf01 <older .hak>     any tileset against a .hak built earlier
// Models and walkmeshes are compared by shape and settings, everything else byte by byte.
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { readHak } from "./lib/aurora.js";
import { hakPath } from "./lib/build.js";
import { modelDifferences } from "./lib/models.js";
import { ROOT, selectTilesets } from "./lib/project.js";

const [name = "zsd01", older] = process.argv.slice(2);
const sha = (data) => crypto.createHash("sha256").update(data).digest("hex");

function proven() {
  const folder = path.join(ROOT, "archive", "zsd01_first_test", "proven");
  if (!fs.existsSync(path.join(folder, "zsd01_a01_01.mdl"))) {
    console.error(`The proven models aren't in ${folder}: generated files are not in git.\nCompare with a .hak you built before your change: node tools/regress.js ${name} <older .hak>`);
    process.exit(1);
  }
  const files = new Map(fs.readdirSync(folder).filter((f) => f !== "sha256.json").map((f) => [f, fs.readFileSync(path.join(folder, f))]));
  return { files, hashes: JSON.parse(fs.readFileSync(path.join(folder, "sha256.json"), "utf8")) };
}

const { files, hashes } = older ? { files: readHak(fs.readFileSync(older)), hashes: {} } : proven();
const current = hakPath(selectTilesets([name])[0]);
if (!fs.existsSync(current)) {
  console.error(`${current} not found. Run: node tools/tileforge.js build ${name}`);
  process.exit(1);
}
const after = readHak(fs.readFileSync(current));
const names = [...new Set([...files.keys(), ...Object.keys(hashes), ...after.keys()])].sort();
let changed = 0;
for (const file of names) {
  const now = after.get(file);
  const before = files.get(file);
  let differs = [];
  if (!now) differs = ["is missing"];
  else if (!before && !hashes[file]) differs = ["is new"];
  else if (/\.(mdl|wok)$/.test(file)) differs = modelDifferences(before.toString("latin1"), now.toString("latin1"));
  else if (sha(now) !== (hashes[file] ?? sha(before))) differs = ["has other contents"];
  if (differs.length) changed++;
  differs.slice(0, 6).forEach((what) => console.log(`DIFFERS ${file}: ${what}`));
}
console.log(`${names.length - changed} of ${names.length} files match`);
if (changed) process.exitCode = 1;
