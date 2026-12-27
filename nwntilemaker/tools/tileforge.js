#!/usr/bin/env node
// tileforge: design, build, check and export Aurora tilesets in bulk.
import fs from "node:fs";
import path from "node:path";
import { parseArgs } from "node:util";
import { buildTileset, hakPath } from "./lib/build.js";
import {
  ROOT, allTilesets, loadTileset, nextPrefix, nwnHakFolder, pool, saveDesign, saveTileset, selectTilesets,
} from "./lib/project.js";
import { parseTileset, starterDesign } from "./lib/spec.js";
import { verifyTileset } from "./lib/verify.js";

if (fs.existsSync(path.join(ROOT, ".env"))) process.loadEnvFile(path.join(ROOT, ".env"));

const HELP = `tileforge: bulk tileset pipeline for NWN:EE

  new "<name>"            Create a starter tileset to edit by hand
  save <file.json>        Save {"design": .., "files": {"art/x.glb": "path"}}; what is left out
                          comes from the starter, or from the tileset with that prefix
  ai "<brief>"            Have AI write a tileset from a description
  auto "<brief>"          AI design, build, check, then AI review and rebuild
  list                    Show every tileset and its build state
  build [names]           Build models, textures, previews and .hak
  verify [names]          Check finished .hak files
  review [names]          AI critique of the renders (changes nothing)
  export [names]          Copy .hak files to your NWN hak folder

Options:
  --all                   Act on every tileset
  --file <path>           Read many briefs from a file, one per line (ai, auto)
  --prefix <ztf01>        Choose the prefix (new, or a single ai/auto brief)
  --jobs <n>              How many to run at once (default 2)
  --rounds <n>            Most review rounds for auto (default 2)
  --target <n>            Stop auto at this review score (default 7)
  --force                 Rebuild even if nothing changed
  --fast                  Quick previews: seconds in place of minutes
  --no-render             Skip preview renders
`;

const { values: flags, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    all: { type: "boolean" },
    file: { type: "string" },
    prefix: { type: "string" },
    jobs: { type: "string", default: "2" },
    rounds: { type: "string", default: "2" },
    target: { type: "string", default: "7" },
    force: { type: "boolean" },
    fast: { type: "boolean" },
    "no-render": { type: "boolean" },
    help: { type: "boolean", short: "h" },
  },
});

const [command, ...names] = positionals;
// Only these talk to the Claude API, so only they load its package.
const { applyRevision, designFromBrief, makeClient, reviewBuild } = ["ai", "auto", "review"].includes(command) ? await import("./lib/ai.js") : {};
const jobs = Math.max(1, Number(flags.jobs));
const render = flags["no-render"] ? "norender" : flags.fast ? "fast" : "render";

function readBriefs() {
  const briefs = flags.file
    ? fs.readFileSync(flags.file, "utf8").split(/\r?\n/).map((l) => l.trim()).filter((l) => l && !l.startsWith("#"))
    : names;
  if (!briefs.length) throw new Error('Give a brief in quotes, or --file briefs.txt');
  if (flags.prefix && briefs.length > 1) throw new Error("--prefix only works with a single brief.");
  return briefs;
}

/** Reserve prefixes up front so parallel jobs can't pick the same one. */
function assignPrefixes(briefs) {
  const reserved = new Set();
  return briefs.map((brief) => {
    const prefix = flags.prefix ?? nextPrefix(reserved);
    reserved.add(prefix);
    return { brief, prefix };
  });
}

async function designOne(client, { brief, prefix }) {
  const { result, usage } = await designFromBrief(client, brief);
  const spec = parseTileset({ prefix, ...result });
  const id = saveTileset(spec);
  fs.writeFileSync(path.join(loadTileset(id).dir, "brief.txt"), `${brief}\n`);
  console.log(`designed ${id} (${usage.input_tokens} in, ${usage.output_tokens} out)`);
  return id;
}

function reportVerify(tileset) {
  const { passed, failures, notes = [] } = tileset.unmade ? { failures: ["its buildings aren't made yet: build it first"] } : verifyTileset(tileset);
  if (failures.length) {
    console.log(`FAIL ${tileset.id}`);
    failures.forEach((f) => console.log(`     ${f}`));
    return false;
  }
  console.log(`ok   ${tileset.id} (${passed} checks)`);
  notes.forEach((note) => console.log(`LOOK ${note}`));
  return true;
}

function summarize(results, label) {
  const failed = results.filter((r) => !r.ok);
  failed.forEach((r) => console.error(`FAILED ${r.item.id ?? r.item.brief}: ${r.error.message}`));
  console.log(`${label}: ${results.length - failed.length} ok, ${failed.length} failed`);
  if (failed.length) process.exitCode = 1;
}

async function buildMany(tilesets) {
  const active = Math.min(jobs, tilesets.length);
  const results = await pool(tilesets, jobs, async (tileset) => {
    const started = Date.now();
    const state = await buildTileset(tileset, { jobs: active, render, force: flags.force });
    console.log(`${state.padEnd(7)} ${tileset.id} (${((Date.now() - started) / 1000).toFixed(0)}s)`);
    return state;
  });
  summarize(results, "build");
  return results;
}

/** Design, build and verify, then let review refine the design until it scores well. */
async function autoOne(client, entry) {
  const id = await designOne(client, entry);
  const rounds = Number(flags.rounds);
  const target = Number(flags.target);
  for (let round = 0; ; round++) {
    const tileset = loadTileset(id);
    await buildTileset(tileset, { jobs, render: flags.fast ? "fast" : "render", force: flags.force });
    if (!reportVerify(tileset)) throw new Error("build failed its checks");
    if (round >= rounds) return `${id}: stopped after ${rounds} review rounds`;

    const { result } = await reviewBuild(client, tileset, entry.brief);
    const reviews = path.join(tileset.dir, "reviews");
    fs.mkdirSync(reviews, { recursive: true });
    fs.writeFileSync(path.join(reviews, `round${round + 1}.json`), `${JSON.stringify(result, null, 2)}\n`);
    console.log(`review  ${id}: ${result.score}/10`);
    result.problems.forEach((p) => console.log(`        - ${p}`));
    if (result.score >= target) return `${id}: scored ${result.score}/10`;

    const revised = applyRevision(tileset.spec, result.revised);
    const backup = path.join(reviews, `round${round + 1}.before.json`);
    fs.copyFileSync(path.join(tileset.dir, "tileset.json"), backup);
    fs.writeFileSync(path.join(tileset.dir, "tileset.json"), `${JSON.stringify(parseTileset(revised), null, 2)}\n`);
  }
}

async function main() {
  if (flags.help || !command) {
    console.log(HELP);
    return;
  }
  switch (command) {
    case "new": {
      if (!names[0]) throw new Error('Give it a name: tileforge new "Crystal Caves"');
      const spec = parseTileset({ prefix: flags.prefix ?? nextPrefix(), ...starterDesign(names[0]) });
      console.log(`created tilesets/${saveTileset(spec)}/tileset.json`);
      break;
    }
    case "save": {
      const { design, files } = JSON.parse(fs.readFileSync(names[0], "utf8"));
      console.log(JSON.stringify(saveDesign(design, files)));
      break;
    }
    case "ai": {
      const client = makeClient();
      const results = await pool(assignPrefixes(readBriefs()), jobs, (entry) => designOne(client, entry));
      summarize(results, "design");
      break;
    }
    case "auto": {
      const client = makeClient();
      const results = await pool(assignPrefixes(readBriefs()), jobs, async (entry) => {
        const outcome = await autoOne(client, entry);
        console.log(`done    ${outcome}`);
      });
      summarize(results, "auto");
      break;
    }
    case "list": {
      for (const t of allTilesets()) {
        const built = fs.existsSync(hakPath(t)) ? "built" : "not built";
        const file = path.basename(hakPath(t));
        console.log(`${t.id.padEnd(40)} ${(t.spec.interior ? "interior" : "exterior").padEnd(9)} ${file.padEnd(21)} ${built}`);
      }
      break;
    }
    case "build":
      await buildMany(selectTilesets(names, flags.all));
      break;
    case "verify": {
      const ok = selectTilesets(names, flags.all).map(reportVerify);
      if (ok.includes(false)) process.exitCode = 1;
      break;
    }
    case "review": {
      const client = makeClient();
      const results = await pool(selectTilesets(names, flags.all), jobs, async (tileset) => {
        const briefFile = path.join(tileset.dir, "brief.txt");
        const brief = fs.existsSync(briefFile) ? fs.readFileSync(briefFile, "utf8").trim() : undefined;
        const { result } = await reviewBuild(client, tileset, brief);
        console.log(`${tileset.id}: ${result.score}/10`);
        result.problems.forEach((p) => console.log(`  - ${p}`));
      });
      summarize(results, "review");
      break;
    }
    case "export": {
      const folder = nwnHakFolder();
      for (const tileset of selectTilesets(names, flags.all)) {
        if (!reportVerify(tileset)) {
          process.exitCode = 1;
          continue;
        }
        const file = path.basename(hakPath(tileset));
        fs.copyFileSync(hakPath(tileset), path.join(folder, file));
        console.log(`exported ${file} to ${folder}`);
      }
      break;
    }
    default:
      throw new Error(`Unknown command ${command}. Run tileforge --help`);
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
