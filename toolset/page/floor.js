// The ground of an area for somebody who walks about there, see play.js: which spots carry them, how high it is, what stands in the way, and the shortest way from here to there. The spots come from the walk maps of the
// tiles (aurora_mcp/ways.py). They already keep the room that somebody needs around them, so whoever stands on one touches no wall
const WIDE = 0.28; // meters around them, for what stands on the ground
const STEEP = 1.6; // meters up or down for each meter on the ground. More than that is a cliff
const BESIDE = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];
const ROW = 8192;

/** Whether a spot lies within these corners */
export function inside([x, y], corners) {
  let within = false;
  corners.forEach(([x1, y1], n) => {
    const [x2, y2] = corners[(n + corners.length - 1) % corners.length];
    if (y1 > y !== y2 > y && x < ((x2 - x1) * (y - y1)) / (y2 - y1) + x1) within = !within;
  });
  return within;
}

export class Floor {
  /** there and cut: [x, y, z, ...], things: [[its key, x, y, turn, left, low, right, high]], uses: the keys of what one can click on, leads: {key of a door: the area behind it}. free: keys of what is in nobody's way now, such as an open door */
  constructor({ step, there = [], cut = [], things = [], uses = [], leads = {}, walks = {}, shut = [] }) {
    Object.assign(this, { step, leads, walks, high: new Map(), uses: new Set(uses), free: new Set(), shut: new Set(shut) });
    for (const spots of [there, cut]) for (let n = 0; n < spots.length; n += 3) this.high.set(this.cell(spots[n], spots[n + 1]), spots[n + 2]);
    this.things = new Map(things.map(([key, x, y, turn, ...ground]) => [key, { x, y, cos: Math.cos(turn), sin: Math.sin(turn), ground, reach: Math.hypot(...ground) }]));
  }

  cell(x, y) {
    return Math.floor(x / this.step) * ROW + Math.floor(y / this.step);
  }

  middle(cell) {
    return [(Math.floor(cell / ROW) + 0.5) * this.step, ((cell % ROW) + 0.5) * this.step];
  }

  /** How much ground lies on this side of a spot: behind a door there is a little, too, but the room is wide */
  wide([x, y], way) {
    let many = 0;
    for (let on = 0.5; on < 10; on += 1) for (let aside = -9.5; aside < 10; aside += 1) if (this.up(x + Math.cos(way) * on - Math.sin(way) * aside, y + Math.sin(way) * on + Math.cos(way) * aside) !== undefined) many += 1;
    return many;
  }

  /** How high it is there, evenly between the four spots around it. undefined: nobody can stand there */
  up(x, y) {
    const here = this.high.get(this.cell(x, y));
    if (here === undefined) return undefined;
    const [a, b] = [x / this.step - 0.5, y / this.step - 0.5], [col, row] = [Math.floor(a), Math.floor(b)];
    let [all, sum] = [0, 0];
    for (const [n, m] of [[0, 0], [1, 0], [0, 1], [1, 1]]) {
      const high = this.high.get((col + n) * ROW + row + m), share = (n ? a - col : 1 - a + col) * (m ? b - row : 1 - b + row);
      if (high !== undefined && Math.abs(high - here) < 1) [all, sum] = [all + share, sum + share * high];
    }
    return all ? sum / all : here;
  }

  /** How many meters it is from a spot to the ground that a thing takes up, 0 within it. undefined: it takes none */
  from(key, [x, y]) {
    const one = this.things.get(key);
    if (!one) return undefined;
    const [left, low, right, high] = one.ground, a = (x - one.x) * one.cos + (y - one.y) * one.sin, b = (y - one.y) * one.cos - (x - one.x) * one.sin;
    return Math.hypot(Math.max(left - a, 0, a - right), Math.max(low - b, 0, b - high));
  }

  /** What stands in the way of somebody there */
  blocks(x, y) {
    for (const [key, one] of this.things) if (!this.free.has(key) && Math.hypot(x - one.x, y - one.y) < one.reach + WIDE && this.from(key, [x, y]) < WIDE) return key;
    return '';
  }

  /** One small step from here. Along a wall it goes on sideways -> where they are then, [x, y, z] */
  go([x, y, z], [dx, dy]) {
    const within = this.blocks(x, y); // somebody was put here, and has to get out again
    for (const [a, b] of [[dx, dy], [dx, 0], [0, dy]]) {
      if (!a && !b) continue;
      const high = this.up(x + a, y + b), wall = high !== undefined && this.blocks(x + a, y + b);
      if (high !== undefined && Math.abs(high - z) < Math.max(0.6, STEEP * Math.hypot(a, b)) && (!wall || wall === within)) return [x + a, y + b, high];
    }
    return [x, y, z];
  }

  /** The nearest spot where somebody can stand, [x, y, z], or null */
  near(x, y, most = 12) {
    let best = null;
    const [col, row, many] = [Math.floor(x / this.step), Math.floor(y / this.step), Math.ceil(most / this.step)];
    for (let a = -many; a <= many; a += 1) for (let b = -many; b <= many; b += 1) {
      const cell = (col + a) * ROW + row + b, high = this.high.get(cell);
      if (high === undefined) continue;
      const [east, north] = a || b ? this.middle(cell) : [x, y], far = Math.hypot(east - x, north - y);
      if (far <= most && (!best || far < best.far) && !this.blocks(east, north)) best = { far, at: [east, north, high] };
    }
    return best?.at ?? null;
  }

  /** The spots at which they turn on the shortest way, the goal last, or null if no way leads there. beside: the goal stands on the ground itself, and next to it is enough. most: a longer way doesn't count, and isn't looked for */
  way(from, to, beside = '', most = Infinity) {
    const begin = this.cell(from[0], from[1]), goal = beside ? null : this.near(to[0], to[1], 3);
    if (!beside && !goal) return null;
    const end = goal && this.cell(goal[0], goal[1]), left = ([x, y]) => (beside ? Math.max(0, (this.from(beside, [x, y]) ?? Math.hypot(x - to[0], y - to[1]) - 0.8) - 0.5) : Math.hypot(x - goal[0], y - goal[1]));
    const far = new Map([[begin, 0]]), back = new Map(), done = new Set(), todo = [[left(from), begin]];
    const push = (one) => { let n = todo.push(one) - 1; while (n) { const up = (n - 1) >> 1; if (todo[up][0] <= one[0]) break; todo[n] = todo[up]; n = up; } todo[n] = one; };
    const pull = () => {
      const [first] = todo, last = todo.pop();
      if (!todo.length) return first;
      let n = 0;
      for (;;) { let next = 2 * n + 1; if (next + 1 < todo.length && todo[next + 1][0] < todo[next][0]) next += 1; if (next >= todo.length || todo[next][0] >= last[0]) break; todo[n] = todo[next]; n = next; }
      todo[n] = last;
      return first;
    };
    let here = null, near = null;
    while (todo.length) {
      [, here] = pull();
      if (done.has(here)) continue;
      done.add(here);
      const spot = this.middle(here), rest = left(spot);
      if (!near || rest < near.rest) near = { rest, here };
      if (beside ? rest < 0.3 : here === end) break;
      const high = this.high.get(here) ?? from[2];
      for (const [a, b] of BESIDE) {
        const next = here + a * ROW + b, up = this.high.get(next), long = Math.hypot(a, b) * this.step;
        if (up === undefined || done.has(next) || Math.abs(up - high) > STEEP * long) continue;
        if (a && b && (this.high.get(here + a * ROW) === undefined || this.high.get(here + b) === undefined)) continue; // not across a corner
        const so = far.get(here) + long;
        if (so >= (far.get(next) ?? Infinity)) continue;
        const at = this.middle(next), all = so + left(at);
        if (all > most || this.blocks(...at)) continue;
        far.set(next, so);
        back.set(next, here);
        push([all, next]);
      }
    }
    if (beside ? near.rest > 1.6 : here !== end) return null;
    const cells = [];
    for (let one = beside ? near.here : end; one !== undefined && one !== begin; one = back.get(one)) cells.push(this.middle(one));
    cells.reverse();
    if (goal) cells.splice(-1, 1, [goal[0], goal[1]]);
    return this.straight([from[0], from[1]], cells);
  }

  /** Only the corners of a way stay, where the straight line would go through something */
  straight(from, cells) {
    const out = [];
    let at = from;
    for (let n = 0; n < cells.length; n += 1) {
      let last = n;
      while (last + 1 < cells.length && this.clear(at, cells[last + 1])) last += 1;
      n = last;
      at = cells[n];
      out.push(at);
    }
    return out;
  }

  clear([x1, y1], [x2, y2]) {
    const many = Math.ceil(Math.hypot(x2 - x1, y2 - y1) / 0.25);
    let before = this.up(x1, y1);
    for (let n = 1; n <= many; n += 1) {
      const [x, y] = [x1 + (x2 - x1) * n / many, y1 + (y2 - y1) * n / many], high = this.up(x, y);
      if (high === undefined || before !== undefined && Math.abs(high - before) > 0.6 || this.blocks(x, y)) return false;
      before = high;
    }
    return true;
  }
}
