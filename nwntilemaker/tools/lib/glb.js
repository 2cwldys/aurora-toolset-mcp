// Reads the shape of a .glb file, so that a model's size and footprint are known before Blender runs.
import fs from "node:fs";

const FLOAT = 5126;
const INDEX = { 5121: ["getUint8", 1], 5123: ["getUint16", 2], 5125: ["getUint32", 4] };

function chunks(data, file) {
  if (data.length < 20 || data.readUInt32LE(0) !== 0x46546c67) throw new Error(`${file} isn't a .glb file. In Blender: File > Export > glTF 2.0, format glTF Binary.`);
  let json, bin;
  for (let at = 12; at + 8 <= data.length;) {
    const size = data.readUInt32LE(at);
    const body = data.subarray(at + 8, at + 8 + size);
    if (data.readUInt32LE(at + 4) === 0x4e4f534a) json = JSON.parse(body.toString("utf8"));
    else bin ??= body;
    at += 8 + size;
  }
  if (!json || !bin) throw new Error(`${file} has no shapes in it.`);
  return { json, bin };
}

/** Column-major 4x4 matrices, as glTF stores them. */
function multiply(a, b) {
  const out = new Array(16).fill(0);
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) out[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k];
  return out;
}

function nodeMatrix(node) {
  if (node.matrix) return node.matrix;
  const [x, y, z, w] = node.rotation ?? [0, 0, 0, 1];
  const [sx, sy, sz] = node.scale ?? [1, 1, 1];
  const [tx, ty, tz] = node.translation ?? [0, 0, 0];
  return [
    (1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + z * w) * sx, 2 * (x * z - y * w) * sx, 0,
    2 * (x * y - z * w) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + x * w) * sy, 0,
    2 * (x * z + y * w) * sz, 2 * (y * z - x * w) * sz, (1 - 2 * (x * x + y * y)) * sz, 0,
    tx, ty, tz, 1,
  ];
}

/** Every triangle of the file as three [x, y, z] in metres, with z up and -y the front, as Blender shows it. */
export function glbTriangles(file) {
  const { json, bin } = chunks(fs.readFileSync(file), file);
  const view = new DataView(bin.buffer, bin.byteOffset, bin.byteLength);
  const triangles = [];

  const start = (accessor) => {
    const buffer = json.bufferViews[accessor.bufferView];
    return [(buffer.byteOffset ?? 0) + (accessor.byteOffset ?? 0), buffer.byteStride];
  };

  const visit = (index, parent) => {
    const node = json.nodes[index];
    const m = multiply(parent, nodeMatrix(node));
    for (const primitive of node.mesh === undefined ? [] : json.meshes[node.mesh].primitives) {
      if ((primitive.mode ?? 4) !== 4) continue;
      const accessor = json.accessors[primitive.attributes.POSITION];
      if (accessor.bufferView === undefined || accessor.componentType !== FLOAT) {
        throw new Error(`${file} is compressed. Export it from Blender without compression.`);
      }
      const [from, stride = 12] = start(accessor);
      const points = Array.from({ length: accessor.count }, (_, i) => {
        const [x, y, z] = [0, 4, 8].map((o) => view.getFloat32(from + i * stride + o, true));
        const [gx, gy, gz] = [0, 1, 2].map((r) => m[r] * x + m[4 + r] * y + m[8 + r] * z + m[12 + r]);
        return [gx, -gz, gy];
      });
      let order = points.map((_, i) => i);
      if (primitive.indices !== undefined) {
        const list = json.accessors[primitive.indices];
        const [read, size] = INDEX[list.componentType];
        const [at] = start(list);
        order = Array.from({ length: list.count }, (_, i) => view[read](at + i * size, true));
      }
      for (let i = 0; i + 2 < order.length; i += 3) triangles.push([points[order[i]], points[order[i + 1]], points[order[i + 2]]]);
    }
    for (const child of node.children ?? []) visit(child, m);
  };
  const identity = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  for (const index of json.scenes[json.scene ?? 0].nodes ?? []) visit(index, identity);
  if (!triangles.length) throw new Error(`${file} has no shapes in it.`);
  return triangles;
}

/** Lowest and highest point, the ground it covers from above, and the ground it covers up to head height. */
export function measureModel(part, triangles, headroom = 2) {
  const turn = (part.turn * Math.PI) / 180;
  const [c, s] = [Math.cos(turn) * part.scale, Math.sin(turn) * part.scale];
  const place = ([x, y, z]) => [part.x + c * x - s * y, part.y + s * x + c * y, part.z + z * part.scale];
  const all = [];
  const low = [];
  for (const corners of triangles) {
    const placed = corners.map(place);
    all.push(...placed);
    placed.forEach((p, i) => {     // the part of each edge below head height
      const q = placed[(i + 1) % 3];
      if (p[2] <= headroom) low.push(p);
      if ((p[2] <= headroom) !== (q[2] <= headroom)) {
        const t = (headroom - p[2]) / (q[2] - p[2]);
        low.push([p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])]);
      }
    });
  }
  const limits = (points) => points.reduce((b, p) => [Math.min(b[0], p[0]), Math.min(b[1], p[1]), Math.max(b[2], p[0]), Math.max(b[3], p[1])],
    [Infinity, Infinity, -Infinity, -Infinity]);
  const heights = all.reduce((b, p) => [Math.min(b[0], p[2]), Math.max(b[1], p[2])], [Infinity, -Infinity]);
  return { rect: limits(all), footprint: low.length ? limits(low) : null, bottom: heights[0], top: heights[1], triangles: triangles.length };
}
