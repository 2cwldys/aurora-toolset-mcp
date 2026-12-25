# NWN tile maker

**tileforge**, a Node.js tool by Gryphoth that designs, builds, checks and exports Aurora tilesets in bulk.
Here it is part of the Aurora toolset MCP, which runs it through `aurora_mcp/libraries/tilesets/tilesets.py`.

Status and stock game facts: @docs/CONTEXT.md

## Commands

Call `node` directly. PowerShell's script policy can block `npm`, so use `npm.cmd` if you need it.

```bash
node tools/tileforge.js list
node tools/tileforge.js build --all --jobs 2     # --force, --fast, --no-render
node tools/tileforge.js verify --all
node tools/regress.js                            # zsd01 against the hak proven in Aurora
node --test "tools/test/*.test.js"
```

`ai`, `auto` and `review` call the Claude API and cost money. `export` writes to the user's real
NWN hak folder. Run those only when the user asks.

## Layout

| Path | Purpose |
|---|---|
| `tools/tileforge.js` | CLI |
| `tools/lib/tiles.js` | Tile tables, door hooks, surfaces, stock prefixes |
| `tools/lib/spec.js` | `tileset.json` schema and design rules |
| `tools/lib/glb.js` | Reads the size and footprint of a `.glb` |
| `tools/lib/models.js` | Compares models by shape and settings, for `regress.js` |
| `tools/lib/aurora.js` | `.set`, `.itp`, minimap and `.hak` writers and reader |
| `tools/lib/build.js` | Runs Blender headless, packs the hak, skips unchanged builds |
| `tools/lib/verify.js` | Checks a finished hak without the game |
| `tools/lib/ai.js` | Claude API calls: design from a brief, review renders |
| `tools/blender/build_tileset.py` | Geometry, walkmeshes, textures, imported models and previews, driven by `job.json` |
| `tools/blender/nwn_mdl.py` | Writes `.mdl` and `.wok`. Plain Python, so it works with any Blender |
| `tools/research/` | Readers for stock game files, used to look up real values |
| `tilesets/<prefix>_<name>/` | `tileset.json`, optional `art/`, generated `out/` |
| `export/` | Finished haks (generated, not in git), named after the theme, such as `timber_hall.hak` |
| `archive/zsd01_first_test/` | First working build. `regress.js` compares against its `proven/` folder. Those files are generated, so not in git; without them give it an older `.hak` |

## Rules

- **Keep tileforge theme-agnostic.** It should work for any kind of tileset. Theme
  belongs in `tileset.json`, never in the tools or the AI prompts.
- **Take format values from stock files, not from memory.** Extract them with `tools/research/`,
  and keep extracted game files outside this repo.
- **Keep `zsd01` the same.** Run `node tools/regress.js` after changing the tools. Models are compared by
  shape and settings, all else byte by byte. If a change must alter it, say so and get agreement.
- **Look at the renders.** After changing geometry or textures, view the previews. `verify` can't
  see visual bugs such as z-fighting or texture repetition, and both have happened here.
- **Prove new checks can fail.** `tools/test/verify.test.js` breaks real haks on purpose. Add a case
  for each new check.
- **Features are modifiers.** A feature replaces a plain tile and changes as little as it can. Give it
  a `base` tile and a `footprint` in `FEATURE_TILES`. `verify` fails if it differs outside that
  footprint or if anything fills a doorway. An opening has to be cut, never drawn on a solid wall.
- **Report what was really tested.** Passing `verify` doesn't mean a tileset works in Aurora. Say
  which results came from the toolset or the game and which didn't.

## Format rules that break things

- `.set` files need CRLF line endings, or the toolset crashes when creating an area.
- Resrefs are lowercase and at most 16 characters. Model node names are at most 32.
- Do not give models a `renderhint` without real normal and specular maps.
- Build walkmeshes as triangles in the script. The AABB tree and the face list must use the same
  triangles, and walkmeshes must have no T-junctions.
- Floor textures must look the same after a 90 degree turn, because tiles rotate.
- `cellIsWall` exists in both `tiles.js` and `build_tileset.py`. Change them together.
- Don't route flat tiles through the height builders. Sets without `heights` must stay byte-identical.
- Stock height walkmeshes use a node offset, so raw verts run -2.5 to 2.5, not 0 to 5. Read the
  `position` line before trusting z values from a stock `.wok`.

## Claude API code

`tools/lib/ai.js` uses `@anthropic-ai/sdk` with `claude-opus-5-5`, `client.beta.messages.create`,
structured output through `output_config.format`, and server-side fallbacks (`fallbacks: "default"`
with beta `server-side-fallback-2026-07-01`). The API changes quickly, so check the current docs
before changing these calls. Never put a key in a file other than `.env`, which is gitignored.

## Windows notes

- Paths can contain spaces, so quote them.
