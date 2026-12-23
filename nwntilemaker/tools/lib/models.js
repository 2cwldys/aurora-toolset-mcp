// Compares ASCII models by what they mean: order and spacing may differ, shapes and settings may not.

const NEAR = 3e-4;
const PASSIVE = new Set(["verts", "tverts", "faces", "aabb", "endnode"]);

function readNodes(text) {
  const nodes = new Map();
  let node;
  let table;
  for (const line of text.split(/\r?\n/)) {
    const words = line.trim().split(/\s+/);
    if (words[0] === "node") {
      node = { type: words[1], fields: {}, verts: [], tverts: [], faces: [], aabb: [] };
      nodes.set(words[2], node);
      table = null;
    } else if (words[0] === "endnode") node = null;
    else if (!node || words[0] === "") continue;
    else if (words[0] === "aabb") {
      table = node.aabb;
      table.push(words.slice(1).map(Number));
    } else if (/^[-\d.]/.test(words[0])) table?.push(words.map(Number));
    else if (PASSIVE.has(words[0])) table = node[words[0]];
    else if (words[1] !== "null") node.fields[words[0]] = words.slice(1);   // "texture1 null" says nothing
  }
  return nodes;
}

/** A triangle without an area can't be seen or walked on. */
const flat = ({ corners: [a, b, c] }) => {
  const [u, v] = [b, c].map((p) => [0, 1, 2].map((k) => p[k] - a[k]));
  return Math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]) < 1e-9;
};

/** Each triangle as nine positions, then six texture positions or its surface. */
const triangles = (node) => node.faces.map((f) => ({
  corners: [0, 1, 2].map((k) => [...node.verts[f[k]], ...(node.tverts.length ? node.tverts[f[4 + k]].slice(0, 2) : [])]),
  surface: node.type === "aabb" ? f[7] : 0,
})).filter((t) => !flat(t));

const sameTriangle = (a, b) => a.surface === b.surface && [0, 1, 2].some((turn) =>
  a.corners.every((corner, k) => corner.every((value, i) => Math.abs(value - b.corners[(k + turn) % 3][i]) < NEAR)));

function sameRotation(a, b) {
  const vector = ([x, y, z, angle]) => [x, y, z].map((v) => v * angle);
  const [p, q] = [vector(a), vector(b)];
  const full = (v) => Math.abs(Math.hypot(...v) - Math.PI) < NEAR;   // half a turn is the same both ways
  return p.every((v, i) => Math.abs(v - q[i]) < NEAR) || (full(p) && full(q) && p.every((v, i) => Math.abs(v + q[i]) < NEAR));
}

/** Every triangle has to be in one leaf, and every box has to hold what is below it. */
export function treeProblems(text) {
  const problems = [];
  for (const [name, node] of readNodes(text)) {
    if (node.type !== "aabb") continue;
    let at = 0;
    const found = [];
    const walk = () => {
      const row = node.aabb[at++];
      if (!row) return problems.push(`${name}: its tree ends too early`) && [];
      const inside = row[6] >= 0 ? node.faces[row[6]].slice(0, 3).map((i) => node.verts[i]) : [...walk(), ...walk()];
      if (row[6] >= 0) found.push(row[6]);
      if (inside.some((p) => p.some((v, k) => v < row[k] - NEAR || v > row[k + 3] + NEAR))) problems.push(`${name}: a box is too small`);
      return inside;
    };
    walk();
    if (at !== node.aabb.length || new Set(found).size !== node.faces.length || found.length !== node.faces.length) problems.push(`${name}: its tree doesn't list each face once`);
  }
  return problems;
}

/** -> what differs between two .mdl or .wok files. */
export function modelDifferences(before, after) {
  const [a, b] = [readNodes(before), readNodes(after)];
  const out = [];
  for (const name of new Set([...a.keys(), ...b.keys()])) {
    const [p, q] = [a.get(name), b.get(name)];
    if (!p || !q || p.type !== q.type) {
      out.push(`${name} is ${p ? (q ? "another type" : "missing") : "new"}`);
      continue;
    }
    for (const field of new Set([...Object.keys(p.fields), ...Object.keys(q.fields)])) {
      const [x, y] = [p.fields[field] ?? [], q.fields[field] ?? []];
      const same = field === "orientation" ? sameRotation(x.map(Number), y.map(Number))
        : x.length === y.length && x.every((v, i) => v === y[i] || Math.abs(Number(v) - Number(y[i])) < NEAR);
      if (!same) out.push(`${name}: ${field} was ${x.join(" ")}, is ${y.join(" ")}`);
    }
    const rest = triangles(q);
    const lost = triangles(p).filter((t) => {
      const i = rest.findIndex((other) => sameTriangle(t, other));
      if (i >= 0) rest.splice(i, 1);
      return i < 0;
    });
    if (lost.length || rest.length) out.push(`${name}: ${lost.length} triangles missing, ${rest.length} new`);
  }
  return [...out, ...treeProblems(after)];
}
