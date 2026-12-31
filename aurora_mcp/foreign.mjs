// Asks SMAK, the Studio Model Agent Kit (MIT, submodules/smak), what is in an .fbx or .obj, and lets it lay a picture on a model that has no layout.
// It is only read and called: nothing of it is copied. foreign.py starts this and makes a .glb of the answer.
//   node foreign.mjs read SMAK MODEL FOLDER [MATERIALS.mtl ...]   writes FOLDER/read.json, and the pictures that are inside the model beside it
//   node foreign.mjs lay SMAK TRIANGLES.json LAID.json            {"pieces": [[nine numbers for each triangle]], "side"} -> {"pieces": [[six for each]], "side"}, 0 to 1 from the top left
// SMAK's axes are +x forward, +y left, +z up; here a model looks to -y, as in Blender. Its lengths are the file's own, and it says how many meters one is.
import { readFileSync, writeFileSync } from "node:fs";
import { basename, extname, join } from "node:path";
import { pathToFileURL } from "node:url";

const [what, smak, from, to, ...libraries] = process.argv.slice(2);
const part = (name) => import(pathToFileURL(join(smak, name)).href);
const short = (value) => Math.round(value * 1e6) / 1e6;

async function read() {
  let model;
  if (extname(from).toLowerCase() === ".fbx") model = (await part("core/fbx.mjs")).readFbx(readFileSync(from));
  else {
    const { readObj, readMtl } = await part("check/obj.mjs");
    const { importedObj } = await part("core/import-shape.mjs");
    model = importedObj(readObj(readFileSync(from, "utf8"), { mtl: libraries.flatMap((file) => readMtl(readFileSync(file, "utf8"))) }));
  }
  const { mulAll, apply, IDENTITY } = await part("core/import-math.mjs");
  const metres = model.unit.metres, turned = ([x, y, z]) => [short(y * metres), short(-x * metres), short(z * metres)];
  const whole = [];
  const placeOf = (number) => (whole[number] ??= model.nodes[number].parent < 0 ? model.nodes[number].rest ?? IDENTITY : mulAll(placeOf(model.nodes[number].parent), model.nodes[number].rest ?? IDENTITY));

  // an object for each node that holds triangles, and which of the others it hangs on
  const objects = [], byNode = new Map(), skinned = new Set(model.meshes.filter((mesh) => mesh.skinned).map((mesh) => mesh.name));
  const objectOf = (group) => {
    const title = group.object || group.group || basename(from, extname(from)), node = skinned.has(group.object) ? `skin ${title}` : model.format === "obj" ? title : group.tris[0][0].node;
    if (!byNode.has(node)) {
      byNode.set(node, objects.length);
      objects.push({ name: title, node, origin: typeof node === "number" ? turned(apply(model.stand, apply(placeOf(node), [0, 0, 0]))) : [0, 0, 0] });
    }
    return byNode.get(node);
  };
  const groups = model.groups.filter((group) => group.tris.length).map((group) => {
    const known = new Map(), out = { object: objectOf(group), material: group.material, spots: [], normals: [], laid: [], faces: [], bare: true };
    for (const tri of group.tris)
      for (const { p, n, uv } of tri) {
        const spot = turned(p), way = n ? [short(n[1]), short(-n[0]), short(n[2])] : [0, 0, 0], laid = uv.given === false ? [0, 0] : [short(uv[0]), short(uv[1])], key = [spot, way, laid].join();
        if (uv.given !== false) out.bare = false;
        if (!known.has(key)) {
          known.set(key, out.spots.length);
          out.spots.push(spot);
          out.normals.push(way);
          out.laid.push(laid);
        }
        out.faces.push(known.get(key));
      }
    return out;
  });
  for (const one of objects) {
    let above = typeof one.node === "number" ? model.nodes[one.node].parent : -1;
    while (above >= 0 && !byNode.has(above)) above = model.nodes[above].parent;
    one.above = above >= 0 ? byNode.get(above) : null;
  }
  const images = model.images.map(({ name, bytes }, n) => {
    writeFileSync(join(to, `inside_${n}`), bytes);
    return { name, file: `inside_${n}` };
  });
  writeFileSync(join(to, "read.json"), JSON.stringify({
    objects: objects.map(({ name, above, origin }) => ({ name, above, origin })), groups, images, materials: model.materials.map(({ name, colour, picture, image }) => ({ name, colour, picture, image })),
    bones: model.joints.length, animations: model.animations.map(({ name, duration }) => ({ name, duration })), layers: Math.max(0, ...model.meshes.map((mesh) => mesh.uvSets)), metres, unit: model.unit.said, up: model.axes.up, warnings: model.warnings,
  }));
}

/** Every face gets a place of its own. How fine it can be, nobody knows before: it begins with what the surface needs and gets coarser until all fit on the page */
async function lay() {
  const { unwrap } = await part("make/unwrap.mjs"), asked = JSON.parse(readFileSync(from, "utf8")), side = asked.side;
  const pieces = asked.pieces.map((piece) => ({ tris: piece.map((t) => [t.slice(0, 3), t.slice(3, 6), t.slice(6, 9)]) }));
  const wide = ([a, b, c]) => {
    const u = b.map((v, i) => v - a[i]), w = c.map((v, i) => v - a[i]);
    return Math.hypot(u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]) / 2;
  };
  const surface = pieces.flatMap((piece) => piece.tris).reduce((sum, tri) => sum + wide(tri), 0);
  let density = side * Math.sqrt(0.85 / surface), laid, why;
  for (let n = 0; n < 24 && !laid; n++, density *= 0.9)
    try {
      laid = unwrap(pieces, { density, width: side, rows: side, margin: 2 });
    } catch (err) {
      why = err;
    }
  if (!laid) throw why;
  writeFileSync(to, JSON.stringify({ side, pieces: laid.pieces.map(({ uv }) => uv.map((tri) => tri.flatMap(([u, v]) => [short(u / side), short(v / side)]))) }));
}

try {
  await (what === "lay" ? lay() : read());
} catch (err) {
  console.error(`WHY ${String(err?.message ?? err).replace(/^\w+: /, "").split("\n")[0]}`);
  process.exit(1);
}
