// What one does to the ground with the mouse: water, trees, a hill, a road, a house. What it would touch is marked at once, and as soon as one lets go it is made, as one step for Undo.
// Terrain and heights belong to the corners of the tiles, everything else to the tiles themselves: the same numbers that an agent gives to shape_terrain and place, see docs of these tools
import * as THREE from 'three';

export const TILE = 10;
const CORNERS = new Set(['paint', 'raise', 'lower', 'level']);
const DONE = { raise: 'Ground raised', lower: 'Ground lowered', level: 'Ground made flat', erase: 'Roads and walls taken away', remove: 'Buildings taken away', look: 'Another look of the tile', clear: 'Tiles made plain' };
const [GOLD, RED] = [0xe8b84f, 0xe0553c];
const LONG = 7000; // milliseconds that one sees where it was refused

/** All cells on the way from one to the other, so that a quick mouse leaves no gaps */
function between([x1, y1], [x2, y2]) {
  const steps = Math.max(Math.abs(x2 - x1), Math.abs(y2 - y1));
  return Array.from({ length: steps }, (_, n) => [Math.round(x1 + ((x2 - x1) * (n + 1)) / steps), Math.round(y1 + ((y2 - y1) * (n + 1)) / steps)]);
}

export class Ground {
  constructor(world) {
    this.world = world;
    this.group = new THREE.Group();
    this.house = new THREE.Group(); // the building that one has in the hand
    this.lines = new THREE.Group();
    this.thin = new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.22, depthWrite: false });
    world.scene.add(this.group, this.house, this.lines);
    this.shape = new THREE.PlaneGeometry(TILE * 0.96, TILE * 0.96).rotateX(-Math.PI / 2);
    [this.paint, this.wrong] = [GOLD, RED].map((color) => new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.38, depthTest: false, depthWrite: false }));
    this.ray = new THREE.Raycaster();
    this.made = [];
    this.clear();
  }

  /** one: {do, what, title, columns, rows} as the palette has it. size() -> [tiles from west to east, from south to north]. room() -> where it can stand, as "x,y,turns" */
  take(one, size, room) {
    this.clear();
    Object.assign(this, { one, size, room, turns: 0 });
    this.asked = null;
    this.grid();
  }

  /** Where the tiles lie, with something for the ground in the hand or as long as somebody wants to see it (always()). It follows the hills, and in a cave it shows the rock that isn't drawn */
  grid() {
    for (const one of this.lines.children) one.geometry.dispose();
    this.lines.clear();
    if (!this.one && !this.always?.()) return;
    const [w, h] = this.size();
    const at = (x, y) => new THREE.Vector3(x * TILE, this.high(x * TILE + 0.3, -y * TILE - 0.3) + 0.15, -y * TILE);
    const spots = [];
    for (let x = 0; x <= w; x += 1) for (let y = 0; y <= h; y += 1) {
      if (x < w) spots.push(at(x, y), at(x + 1, y));
      if (y < h) spots.push(at(x, y), at(x, y + 1));
    }
    this.lines.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(spots), this.thin));
  }

  clear() {
    this.house.clear();
    this.house.visible = false;
    this.one = this.at = null;
    this.stop();
    this.grid();
  }

  /** The corner or the tile below a spot. A building has the mouse in its middle */
  cell({ x, z }) {
    const [w, h] = this.size();
    if (CORNERS.has(this.one.do)) return [Math.min(w, Math.max(0, Math.round(x / TILE))), Math.min(h, Math.max(0, Math.round(-z / TILE)))];
    const [wide, deep] = this.wide();
    return [Math.min(w - wide, Math.max(0, Math.round(x / TILE - wide / 2))), Math.min(h - deep, Math.max(0, Math.round(-z / TILE - deep / 2)))];
  }

  /** Whether what is in the hand belongs to the corners of the tiles */
  get cornered() { return CORNERS.has(this.one?.do); }

  /** How many tiles a building takes, as it is turned now */
  wide() {
    const { columns = 1, rows = 1 } = this.one;
    return this.turns % 2 ? [rows, columns] : [columns, rows];
  }

  /** The mouse is there, and no button is held -> what it says beside the mouse */
  over(spot) {
    const at = this.cell(spot);
    if (!this.first) this.draw(this.all(at));
    this.at = at;
    return this.words();
  }

  words() {
    return `${this.one.title}: ${CORNERS.has(this.one.do) ? 'corner' : 'tile'} ${this.at.join(', ')}${this.fits(this.at) ? '' : '. It has no room here'}`;
  }

  /** How the building looks: its tiles, the first of them at [5, 5] meters */
  stands(models) {
    for (const root of models) root.position.add(new THREE.Vector3(-TILE / 2, 0, TILE / 2));
    this.house.add(...models);
    if (this.at) this.draw(this.all(this.at));
  }

  /** Whether the building can stand there. As long as nobody knows, it can */
  fits(at) {
    return this.one.do !== 'building' || !this.asked?.room || this.asked.room.has([...this.root(at), this.turns].join());
  }

  /** Why it wasn't done names tiles: these are red for a while */
  refused(why) {
    const tiles = [...why.matchAll(/tile \((\d+), (\d+)\):/g)].map(([, x, y]) => [Number(x), Number(y)]);
    if (tiles.length) this.shown(tiles);
  }

  /** These tiles are red for a while */
  shown(tiles) {
    const marks = new THREE.Group();
    this.world.scene.add(marks);
    this.mark(marks, tiles, TILE / 2, this.wrong);
    setTimeout(() => marks.removeFromParent(), LONG);
  }

  /** The tile that place asks for: the one where the first tile of the building comes to lie. It is its southwest corner only as long as nobody turns it */
  root([x, y]) {
    const [wide, deep] = this.wide();
    return [x + ([1, 2].includes(this.turns) ? wide - 1 : 0), y + ([2, 3].includes(this.turns) ? deep - 1 : 0)];
  }

  /** A quarter counterclockwise, or clockwise with -1. Only a building has sides */
  turn(by) {
    if (this.one.do !== 'building') return;
    this.turns = (this.turns + by + 4) % 4;
    this.again();
  }

  /** It is turned, or by now it is known where it has room: the mouse need not move for that */
  again() {
    if (!this.at) return;
    this.draw(this.all(this.at));
    this.news?.(this.words());
  }

  /** What was begun is not done */
  stop() {
    this.first = this.last = null;
    this.cells = new Map();
    this.draw([]);
  }

  all([x, y]) {
    if (this.one.do !== 'building') return [[x, y]];
    const [wide, deep] = this.wide();
    return Array.from({ length: wide * deep }, (_, n) => [x + (n % wide), y + Math.floor(n / wide)]);
  }

  begin(spot) {
    this.first = this.last = this.cell(spot);
    this.cells = new Map([[this.first.join(), this.first]]);
    this.draw(this.all(this.first));
  }

  /** whole: all between where one has begun and here */
  drag(spot, whole) {
    const at = this.cell(spot);
    if (this.one.do === 'building') { this.begin(spot); return; }
    if (whole || this.one.do === 'light') {
      const [[x1, y1], [x2, y2]] = [this.first, at];
      this.cells = new Map();
      for (let x = Math.min(x1, x2); x <= Math.max(x1, x2); x += 1) for (let y = Math.min(y1, y2); y <= Math.max(y1, y2); y += 1) this.cells.set(`${x},${y}`, [x, y]);
    } else for (const cell of between(this.last, at)) this.cells.set(cell.join(), cell);
    this.last = at;
    this.draw([...this.cells.values()]);
  }

  /** It is let go -> [the tool, what it is called with, what was done in words]. area: where. The marks stay until faded() takes them away, for the ground needs a moment until it looks so */
  end(area) {
    const { one, turns } = this;
    const cells = [...this.cells.values()];
    const [x, y] = one.do === 'building' ? this.root(cells[0]) : [];
    this.made.push(this.group);
    this.group = new THREE.Group();
    this.world.scene.add(this.group);
    this.stop();
    if (one.do === 'building') return ['place', { area, things: [{ kind: 'building', what: one.what, x, y, turns, prepare: true }] }, `${one.title} put there`];
    const step = { do: one.do, ...(one.what ? { what: one.what } : {}), [CORNERS.has(one.do) ? 'corners' : 'tiles']: cells };
    return ['shape_terrain', { area, steps: [step] }, DONE[one.do] ?? `${one.title} ${one.do === 'path' ? 'drawn' : 'painted'}`];
  }

  /** The tiles that were only pointed at, from the southwest one to the northeast one. Nothing is changed by that */
  pointed() {
    const cells = [...this.cells.values()], [xs, ys] = [0, 1].map((n) => cells.map((cell) => cell[n]));
    this.stop();
    return [[Math.min(...xs), Math.min(...ys)], [Math.max(...xs), Math.max(...ys)]];
  }

  /** The first of what was let go is done, or was refused. The ground is another one now, so it is asked anew where there is room, also for a mouse that stays where it is */
  faded() {
    this.made.shift()?.removeFromParent();
    if (this.one && this.world.ground) this.known(this.world.ground);
  }

  /** What is known of the ground, until it is another one: how high it is, and where the building has room */
  known(ground) {
    if (this.asked?.ground === ground) return;
    const asked = { ground, high: new Map(), room: null };
    if (this.asked) queueMicrotask(() => this.grid()); // a hill has grown
    this.asked = asked;
    if (this.one?.do !== 'building') return;
    this.asking = this.room().then((room) => {
      asked.room = room;
      if (this.asked === asked) this.again();
    }).catch(() => {}); // then it says so when they click
  }

  /** How high the ground is there. In the middle of a tile a tree may stand, so it is asked from above what looks up */
  high(x, z) {
    const { ground } = this.world;
    this.known(ground);
    const key = `${x} ${z}`;
    if (!this.asked.high.has(key)) {
      this.ray.set(new THREE.Vector3(x, 200, z), new THREE.Vector3(0, -1, 0));
      this.asked.high.set(key, (ground ? this.ray.intersectObject(ground, true) : []).at(-1)?.point.y ?? 0);
    }
    return this.asked.high.get(key);
  }

  /** A frame around these tiles, which follows the hills, as a surface that a graphics card can draw */
  frame([[x1, y1], [x2, y2]]) {
    const spots = [], wide = 0.35;
    const at = (x, y, dx, dy) => new THREE.Vector3(x * TILE + dx * wide, this.high(x * TILE + (dx || 0.3), -y * TILE - (dy || 0.3)) + 0.14, -(y * TILE + dy * wide));
    /** One side of one tile, with its inner edge: in and by are the directions to the inside at both ends */
    const side = (a, b, [ax, ay], [bx, by]) => { const [p, q, r, s] = [at(...a, 0, 0), at(...b, 0, 0), at(...b, bx, by), at(...a, ax, ay)]; spots.push(p, q, r, p, r, s); };
    for (let x = x1; x <= x2; x += 1) for (const [y, dy] of [[y1, 1], [y2 + 1, -1]]) side([x, y], [x + 1, y], [x === x1 ? 1 : 0, dy], [x === x2 ? -1 : 0, dy]);
    for (let y = y1; y <= y2; y += 1) for (const [x, dx] of [[x1, 1], [x2 + 1, -1]]) side([x, y], [x, y + 1], [dx, y === y1 ? 1 : 0], [dx, y === y2 ? -1 : 0]);
    return new THREE.BufferGeometry().setFromPoints(spots);
  }

  draw(cells) {
    const off = this.one && CORNERS.has(this.one.do) ? 0 : TILE / 2;
    this.group.clear();
    this.house.visible = Boolean(cells.length && this.house.children.length);
    if (this.house.visible) {
      const [x, y] = this.root(cells[0]);
      const middle = [x * TILE + TILE / 2, -(y * TILE + TILE / 2)];
      this.house.position.set(middle[0], this.high(...middle), middle[1]);
      this.house.rotation.y = this.turns * Math.PI / 2;
    }
    this.mark(this.group, cells, off, !cells.length || this.fits(cells[0]) ? this.paint : this.wrong);
  }

  mark(group, cells, off, paint) {
    for (const [x, y] of cells) {
      const one = new THREE.Mesh(this.shape, paint);
      one.renderOrder = 4;
      const [east, south] = [x * TILE + off, -(y * TILE + off)];
      one.position.set(east, this.high(east + 0.3, south - 0.3) + 0.12, south);
      group.add(one);
    }
  }
}
