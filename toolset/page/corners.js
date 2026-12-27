// The outline of a trigger or an encounter is drawn corner by corner on the ground, as in the Aurora toolset: a click for each, and it is done with a click on the first one, a double click or Enter.
// An encounter is asked for the spots, too, where its creatures appear. What the engine would refuse is said while one draws (aurora_mcp/outlines.py has the same rules), so nobody draws ten corners for nothing
import * as THREE from 'three';

const NEAR = 0.8, ABOVE = 0.08; // meters: a click so near to the first corner closes it, and the line lies so high above the ground
export const EDGE = { trigger: '#79b8ff', encounter: '#ff8f79' };
const BAD = '#ffd166';
const round = (value) => Math.round(value * 100) / 100;

const side = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
/** Whether two edges that aren't neighbors meet */
export function crossed(points) {
  const edges = points.map((one, n) => [one, points[(n + 1) % points.length]]);
  return edges.some(([a, b], n) => edges.some(([c, d], k) => k > n + 1 && !(n === 0 && k === edges.length - 1) && side(a, b, c) * side(a, b, d) < 0 && side(c, d, a) * side(c, d, b) < 0));
}

/** In square meters */
export const wide = (points) => Math.abs(points.reduce((all, [x, y], n) => { const [u, v] = points[(n + 1) % points.length]; return all + x * v - u * y; }, 0)) / 2;

/** Dots on the ground. at: [[x, y, z]] in meters */
export const dots = (at, color, size = 9) => new THREE.Points(new THREE.BufferGeometry().setFromPoints(at.map(([x, y, z]) => new THREE.Vector3(x, z + ABOVE, -y))),
  new THREE.PointsMaterial({ color, size, sizeAttenuation: false, depthTest: false, transparent: true }));

export class Corners {
  constructor(world) {
    this.line = new THREE.Group();
    world.scene.add(this.line);
    this.take(null);
  }

  /** one: {kind, title, key} of the palette, or with anew: true one that lies there and gets another outline */
  take(one) { Object.assign(this, { one, points: [], spots: [], closed: false }); this.draw(); }

  /** Why these corners are no outline yet, or '' */
  lacks(points = this.points) {
    if (points.length < 3) return `${3 - points.length} more corner${points.length === 2 ? '' : 's'} at least`;
    if (crossed(points)) return 'Its edges cross each other';
    return wide(points) < 0.25 ? 'It is too narrow to walk into' : '';
  }

  /** A click there. twice: it was the second of a double click -> what is wrong with it, true: all of it is told, or '' */
  add(spot, twice = false) {
    if (twice) return this.enter();
    const all = this.closed ? this.spots : this.points;
    if (!this.closed && this.closes(spot)) return this.enter();
    all.push([spot.x, -spot.z, spot.y]);
    this.draw(spot);
    return '';
  }

  /** It is done with that, and goes on with the next: an encounter still has to know where its creatures come */
  enter() {
    if (this.closed) return true;
    if (!(this.one.anew && !this.points.length)) { const why = this.lacks(); if (why) return why; }
    if (this.one.kind !== 'encounter') return this.points.length > 0;
    this.closed = true;
    this.draw();
    return '';
  }

  /** The last click is taken back -> whether there was one */
  back() {
    if (this.closed && !this.spots.length) this.closed = false; else if (!(this.closed ? this.spots : this.points).pop()) return false;
    this.draw();
    return true;
  }

  closes({ x, z }) { return this.points.length > 2 && Math.hypot(this.points[0][0] - x, this.points[0][1] + z) < NEAR; }

  hint() {
    const { kind, title, anew } = this.one;
    if (this.closed) return `Now click where its creatures shall appear, out of sight if you can. [Enter] or a double click ends it${this.spots.length ? '' : anew ? ', and without a click they come where they came' : ', and without a click they come in the middle'}.`;
    return `Click each corner of ${title}. The first one again, a double click or [Enter] ends it, [Backspace] takes one back.${anew && kind === 'encounter' ? ' [Enter] at once keeps the outline, and only asks where they appear.' : ''} Esc puts it away.`;
  }

  /** What stands at the mouse */
  words(spot) {
    if (this.closed) return `They appear here: ${spot.x.toFixed(1)}, ${(-spot.z).toFixed(1)}`;
    if (this.closes(spot)) return this.lacks() || 'Click: the outline is done';
    const crosses = this.points.length > 2 && crossed([...this.points, [spot.x, -spot.z]]);
    return `Corner ${this.points.length + 1}: ${spot.x.toFixed(1)}, ${(-spot.z).toFixed(1)}${crosses ? '. The edges cross each other so' : ''}`;
  }

  /** The line up to the mouse, and back to the first corner */
  draw(spot) {
    for (const one of this.line.children) { one.geometry.dispose(); one.material.dispose(); }
    this.line.clear();
    if (!this.one) return;
    const all = [...this.points, ...(spot && !this.closed && !this.closes(spot) ? [[spot.x, -spot.z, spot.y]] : [])];
    const color = all.length > 3 && crossed(all) ? BAD : EDGE[this.one.kind];
    if (all.length > 1) {
      const at = all.map(([x, y, up]) => new THREE.Vector3(x, up + ABOVE, -y));
      this.line.add(new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(at), new THREE.LineBasicMaterial({ color, depthTest: false, transparent: true })));
    }
    if (this.points.length) this.line.add(dots(this.points, color, 8));
    const come = [...this.spots, ...(spot && this.closed ? [[spot.x, -spot.z, spot.y]] : [])];
    if (come.length) this.line.add(dots(come, '#ffffff', 13), dots(come, color, 9));
  }

  /** What the engine is asked for -> [tool, given, words for Undo] */
  end(area) {
    const { one } = this, [corners, spawns] = [this.points, this.spots].map((some) => some.map(([x, y]) => [round(x), round(y)])), said = (some) => some.map((at) => at.join(', ')).join('; ');
    if (one.anew) return ['set_properties', { what: one.what, values: { ...(corners.length ? { Corners: said(corners) } : {}), ...(spawns.length ? { Spawns: said(spawns) } : {}) } }, corners.length ? `${one.title} drawn anew` : `Where ${one.title} appear`];
    const step = { area, things: [{ kind: one.kind, what: one.code, corners, ...(spawns.length ? { spawns } : {}), ...(one.tag ? { tag: one.tag } : {}) }] };
    if (one.values) return ['do_steps', { steps: [{ tool: 'place', ...step }, { tool: 'set_properties', what: `${area} > ${one.tag}`, values: one.values }] }, `${one.title} drawn`]; // what was asked before it was drawn, see wizards.js
    return ['place', step, `${one.title} drawn`];
  }
}
