// Numbered flags that the user puts on things and spots, so that "my 3rd tag" is a place both sides know. On the page they are called tags.
import * as THREE from 'three';

const MOST = 30;
const FLAG = '<svg viewBox="0 0 30 42" aria-hidden="true"><path class="pole" d="M3 41V2"/><path class="cloth" d="M3 3h25l-6 8.5 6 8.5H3z"/></svg>';
const COLORS = { pole: '#f1e8d2', cloth: '#dcb767', ink: '#241b07', edge: 'rgb(12 14 20 / 80%)' };
const game = ({ x, y, z }) => [x, -z, y].map((v) => Math.round(v * 1000) / 1000);
const page = ([x, y, z]) => new THREE.Vector3(x, z, -y);

/** Where the corners of a face are now, also if bones move them or many copies of it lie there */
export function corners(mesh, face, copy) {
  const place = mesh.isInstancedMesh ? new THREE.Matrix4() : null;
  if (place) mesh.getMatrixAt(copy, place);
  return face.map((n) => {
    const at = mesh.getVertexPosition(n, new THREE.Vector3());
    if (place) at.applyMatrix4(place);
    return at.applyMatrix4(mesh.matrixWorld);
  });
}

export function meshes(root) {
  const all = [];
  root.traverse((node) => { if (node.isMesh) all.push(node); });
  return all;
}

export class Flags {
  /** holder: the element over the picture, note: the one with the words of a flag. told: is called whenever something changed. free: -> how far right and down
      nothing lies over the picture */
  constructor(world, holder, note, told, free) {
    Object.assign(this, { world, holder, note, told, free, all: [], chosen: null });
    const under = world.ondraw; // others draw into a picture, too
    world.ondraw = (pen, wide, high) => { under(pen, wide, high); this.draw(pen, wide, high); };
    note.addEventListener('submit', (event) => { event.preventDefault(); this.choose(null); });
    note.addEventListener('keydown', (event) => { if (event.key === 'Escape') this.choose(null); });
    note.elements.about.addEventListener('change', () => this.write());
    note.elements.gone.addEventListener('click', () => this.remove(this.chosen));
  }

  /** Those that a scene has already */
  show(rows) {
    this.choose(null); // what was just written belongs to the old ones
    this.removed = new Set();
    this.all = (rows ?? []).map((row) => ({ ...row }));
    this.built();
  }

  /** Those of the user in the next picture of the same place. rows: as Python carried them over. What was set, written or removed since then is only known here */
  carried(rows = [], before, now) {
    const own = (one) => `${one?.is} ${one?.name}`;
    const known = rows.filter(({ n }) => !this.removed.has(n)).map((row) => ({ ...row, words: this.all.find(({ n }) => n === row.n)?.words ?? row.words }));
    return [...known, ...this.rows.filter(({ n }) => !rows.some((row) => row.n === n)).map((mine) => {
      const old = before.things?.[mine.thing];
      if (!old) return mine;
      const far = (one) => (own(one) === own(old) ? Math.hypot(...one.at.map((v, n) => v - old.at[n])) : Infinity);
      const next = (now.things ?? []).reduce((best, one, n, all) => (far(one) < (best < 0 ? Infinity : far(all[best])) ? n : best), -1);
      if (next >= 0) return { ...mine, thing: next, at: mine.at.map((v, n) => v + now.things[next].at[n] - old.at[n]) };
      const { thing, on, part, ...rest } = mine;
      return rest; // it is gone: the flag stays at its place
    })].sort((a, b) => a.n - b.n);
  }

  /** A new one on what is under a point of the picture, -1 to 1 -> it, or null */
  put(x, y) {
    const hit = this.all.length < MOST ? this.world.under(x, y) : null;
    if (!hit) return null;
    const flag = this.of(hit);
    this.all.push(flag);
    this.built();
    this.choose(flag);
    this.told('new', flag);
    return flag;
  }

  /** What is kept of it. hit: see World.under */
  of(hit, n = Math.max(0, ...this.all.map((one) => one.n)) + 1) {
    return { n, words: '', at: game(hit.at), up: game(hit.up), look: hit.look, part: hit.part, ...(hit.thing >= 0 ? { thing: hit.thing, on: { mesh: hit.mesh, face: hit.face, share: hit.share } } : {}) };
  }

  remove(flag) {
    for (const { n } of flag ? [flag] : this.all) this.removed.add(n);
    this.all = flag ? this.all.filter((one) => one !== flag) : [];
    this.choose(null);
    this.built();
    this.told('gone');
  }

  /** Opens the words of a flag, or closes them */
  choose(flag) {
    if (this.chosen) this.write();
    this.chosen = flag;
    this.note.hidden = !flag;
    for (const one of this.all) one.button?.setAttribute('aria-expanded', one === flag);
    if (!flag) return;
    this.note.querySelector('b').textContent = flag.n;
    this.note.querySelector('span').textContent = this.called(flag);
    this.note.elements.about.value = flag.words;
    this.note.elements.about.focus({ preventScroll: true });
  }

  /** Turns to one that is out of the picture, and opens it */
  look(flag) {
    if (!this.seen(1, 1).find(([one]) => one === flag)?.[3]) {
      const { camera, controls } = this.world;
      const way = this.spot(flag).sub(controls.target);
      controls.target.add(way);
      camera.position.add(way);
      controls.update();
    }
    this.choose(flag);
  }

  write() {
    const words = this.note.elements.about.value.trim().slice(0, 300);
    if (!this.chosen || words === this.chosen.words) return;
    this.chosen.words = words;
    this.told('words', this.chosen);
  }

  /** What a new one would stand on */
  under(x, y) {
    const hit = this.world.under(x, y);
    return hit ? this.called({ thing: hit.thing, at: game(hit.at), up: game(hit.up) }) : '';
  }

  /** What it stands on, for the user */
  called({ thing, up, at }) {
    const { things = [], places = [] } = this.world.about ?? {};
    const house = places.find(([x1, y1, x2, y2]) => at[0] >= x1 && at[0] <= x2 && at[1] >= y1 && at[1] <= y2)?.[4];
    return things[thing]?.name || house || (Math.abs(up[2]) < 0.6 ? 'Wall' : up[2] < 0 ? 'Ceiling' : this.world.about?.inside ? 'Floor' : 'Ground');
  }

  built() {
    this.holder.replaceChildren(...this.all.map((flag) => {
      const button = Object.assign(document.createElement('button'), { type: 'button', className: 'flag', innerHTML: FLAG });
      button.append(Object.assign(document.createElement('b'), { textContent: flag.n }));
      button.setAttribute('aria-label', `Tag ${flag.n}: ${this.called(flag)}`);
      button.addEventListener('click', () => this.choose(this.chosen === flag ? null : flag));
      flag.button = button;
      return button;
    }));
  }

  /** Where it is now: whoever moves takes it along */
  spot(flag) {
    const model = flag.on && this.world.models[flag.thing];
    const mesh = model && meshes(model.root)[flag.on.mesh];
    const at = page(flag.at);
    if (!mesh || flag.on.face.some((n) => n >= mesh.geometry.attributes.position.count)) return at;
    const [a, b, c] = corners(mesh, flag.on.face);
    const [u, v, w] = flag.on.share;
    const now = a.multiplyScalar(u).addScaledVector(b, v).addScaledVector(c, w);
    return now.distanceTo(at) < 3 ? now : at; // else it is another model than the one it was put on
  }

  /** [[flag, x, y, whether it is before the camera]] in a picture of this size */
  seen(wide, high) {
    return this.all.map((flag) => {
      const at = this.spot(flag).project(this.world.camera);
      return [flag, (at.x + 1) / 2 * wide, (1 - at.y) / 2 * high, at.z < 1 && Math.abs(at.x) <= 1 && Math.abs(at.y) <= 1];
    });
  }

  update(wide, high) {
    if (!this.all.length) return;
    for (const [flag, x, y, there] of this.seen(wide, high)) {
      Object.assign(flag.button.style, { transform: `translate(${Math.round(x)}px, ${Math.round(y)}px)`, visibility: there ? '' : 'hidden' });
      if (flag !== this.chosen || !there) continue;
      const [right, under] = this.free();
      const [w, h] = [this.note.offsetWidth, this.note.offsetHeight];
      let [side, top] = [x + 34, y - 52];
      if (side + w > right) side = Math.min(x - 14, right) - w; // to the other side of the flag
      if (side < 8) [side, top] = [Math.min(Math.max(8, x - w / 2), right - w), y - 50 - h > 8 ? y - 50 - h : y + 14]; // a narrow window: over it, or under it
      this.note.style.transform = `translate(${Math.round(side)}px, ${Math.round(Math.max(8, Math.min(top, under - h - 8)))}px)`;
    }
  }

  /** The same into a picture for the agent */
  draw(pen, wide, high) {
    pen.save();
    Object.assign(pen, { font: '700 15px "Segoe UI", sans-serif', textAlign: 'center', textBaseline: 'middle', lineJoin: 'round' });
    for (const [flag, x, y, there] of this.seen(wide, high)) {
      if (!there) continue;
      const cloth = new Path2D(`M${x} ${y - 38}h25l-6 8.5 6 8.5h-25z`);
      const pole = new Path2D(`M${x} ${y}v-39`);
      Object.assign(pen, { strokeStyle: COLORS.edge, lineWidth: 5 });
      pen.stroke(pole);
      pen.stroke(cloth);
      Object.assign(pen, { strokeStyle: COLORS.pole, lineWidth: 2, fillStyle: COLORS.cloth });
      pen.stroke(pole);
      pen.fill(cloth);
      pen.fillStyle = COLORS.ink;
      pen.fillText(flag.n, x + 10, y - 29);
    }
    pen.restore();
  }

  /** What Python keeps of them. seen: those that are in the picture from here */
  get rows() {
    return this.all.map(({ button, ...flag }) => flag);
  }
}
