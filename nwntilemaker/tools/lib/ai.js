// The AI steps: turn a written brief into a design, and critique renders of a build.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import Anthropic from "@anthropic-ai/sdk";
import { betaZodOutputFormat } from "@anthropic-ai/sdk/helpers/beta/zod";
import { z } from "zod";
import { DesignSchema, designProblems } from "./spec.js";

const MODEL = process.env.TILEFORGE_MODEL ?? "claude-opus-5-5";
const ATTEMPTS = 3;

const DESIGN_RULES = `You design tilesets for Neverwinter Nights: Enhanced Edition. A pipeline turns your
design into 3D tiles and procedural textures, so you only choose parameters.

What gets built: 10x10m tiles, painted in the toolset as two terrains, Wall and Floor.
Walls are solid blocks with a plinth at the base, a cornice at the top, square pillars at
corners and optional pilasters. The "cap" texture covers the flat top of solid wall areas,
which players look down on, so keep it very dark and quiet. Textures repeat every 5m.

Set doors to true unless the brief is an open space with no rooms. Doors are 3m tall, and
the game's standard doors fit them, so walls must be at least 3.5m high when doors are on.

Work in any genre the brief asks for. Pick materials that fit it:
- blocks: masonry, brick, paving, tiles. Set stagger for brickwork.
- planks: timber walls or trim. Not allowed on floors.
- panels: riveted metal or hull plates.
- rough: earth, sand, snow, concrete, bare rock. mortar is the speckle colour.
- solid: plain painted or plastered surfaces.

Rules:
- Floor blocks and panels need rows equal to cols with stagger false, so joints meet when tiles rotate.
- Colours are 0 to 1. Keep tints between 0.05 and 0.75 so surfaces don't clip under game lighting.
- Keep contrast between floor and wall so players can read the room.
- Use glowStrip only where the brief suits a self-lit seam, such as lava, runes or neon. Otherwise null.
- Use a different seed for each texture.`;

const ReviewSchema = z.strictObject({
  score: z.int().min(1).max(10).describe("10 is ready to ship, 7 is good enough to use"),
  problems: z.array(z.string()).describe("Specific visual problems, most serious first"),
  revised: DesignSchema.describe("The full design with your fixes applied"),
});

const REVIEW_RULES = `${DESIGN_RULES}

You are reviewing renders of a build. The first image shows the six tiles apart. The second
shows them painted into a sample map. Lighting in these renders is only an approximation of
the game, so judge materials, colour, contrast, scale and how well the set fits its brief.
Fix problems by changing parameters. If the set already works, leave the design unchanged.`;

/** One structured request. Bad output is sent back to the model with the reason attached. */
async function askForDesign(client, { system, content, schema, pickDesign }) {
  const { type, schema: jsonSchema } = betaZodOutputFormat(schema);
  let feedback = "";
  let problems = [];
  for (let attempt = 1; attempt <= ATTEMPTS; attempt++) {
    const response = await client.beta.messages.create({
      model: MODEL,
      max_tokens: 16000,
      betas: ["server-side-fallback-2026-07-01"],
      fallbacks: "default",
      system,
      messages: [{ role: "user", content: feedback ? [...content, { type: "text", text: feedback }] : content }],
      output_config: { effort: "high", format: { type, schema: jsonSchema } },
    });
    if (response.stop_reason === "refusal") {
      throw new Error(`The model declined this request: ${response.stop_details?.explanation ?? "no reason given"}`);
    }
    if (response.stop_reason === "max_tokens") {
      throw new Error("The reply was cut off before it finished.");
    }
    const text = response.content.find((block) => block.type === "text")?.text ?? "";
    const parsed = schema.safeParse(parseJson(text));
    problems = parsed.success ? designProblems(pickDesign(parsed.data)) : [z.prettifyError(parsed.error)];
    if (!problems.length) return { result: parsed.data, usage: response.usage };
    feedback = `Your previous design was rejected. Fix these and send the whole design again:\n${problems.join("\n")}`;
  }
  throw new Error(`No valid design after ${ATTEMPTS} attempts:\n${problems.join("\n")}`);
}

function parseJson(text) {
  try {
    return JSON.parse(text);
  } catch {
    return undefined;
  }
}

export function makeClient() {
  const profile = path.join(os.homedir(), ".config", "anthropic");
  if (!process.env.ANTHROPIC_API_KEY && !process.env.ANTHROPIC_AUTH_TOKEN && !fs.existsSync(profile)) {
    throw new Error("No Claude API key found. Copy .env.example to .env and add your ANTHROPIC_API_KEY.");
  }
  return new Anthropic();
}

export async function designFromBrief(client, brief) {
  return askForDesign(client, {
    system: DESIGN_RULES,
    content: [{ type: "text", text: `Design a tileset for this brief:\n\n${brief}` }],
    schema: DesignSchema,
    pickDesign: (design) => design,
  });
}

const image = (file) => ({
  type: "image",
  source: { type: "base64", media_type: "image/jpeg", data: fs.readFileSync(file).toString("base64") },
});

export async function reviewBuild(client, tileset, brief) {
  const previews = ["preview_tiles.jpg", "preview_demo_layout.jpg"].map((f) => path.join(tileset.out, f));
  const missing = previews.find((f) => !fs.existsSync(f));
  if (missing) throw new Error(`${missing} not found. Build without --no-render first.`);

  const { prefix, textures, ...rest } = tileset.spec;
  const design = {
    ...rest,
    textures: Object.fromEntries(Object.entries(textures).map(([key, { file, ...t }]) => [key, t])),
  };
  const text = `Brief: ${brief ?? tileset.spec.description}\n\nCurrent design:\n${JSON.stringify(design, null, 2)}`;
  return askForDesign(client, {
    system: REVIEW_RULES,
    content: [...previews.map(image), { type: "text", text }],
    schema: ReviewSchema,
    pickDesign: (review) => review.revised,
  });
}

/** Keeps the parts of the tileset the AI never sees: its prefix and any user artwork. */
export function applyRevision(spec, revised) {
  const textures = Object.fromEntries(Object.entries(revised.textures).map(([key, t]) =>
    [key, spec.textures[key].file ? { ...t, file: spec.textures[key].file } : t]));
  return { prefix: spec.prefix, ...revised, textures };
}
