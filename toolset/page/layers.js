// What the picture shows of an area, and how the mouse works in it: kinds that are hidden for a while, a grid, the angle of a turn, full screen. Nothing of it is written into the module
import * as THREE from 'three';
import { plan } from './ruler.js';
import { $, KINDS, element, notice, read, sign } from './small.js';

const ORDER = ['creature', 'placeable', 'door', 'item', 'store', 'waypoint', 'sound', 'trigger', 'encounter', 'start'];
const GRIDS = [[0, 'Free'], [0.5, '0.5 m'], [1, '1 m'], [2.5, '2.5 m'], [5, '5 m']];
const ANGLES = [5, 15, 45, 90];
const CUTS = [[0, 'Nothing'], [1, '1 m'], [2, '2 m'], [3, '3 m'], [6, '6 m']];

export class Layers {
  /** start(): goes to where players begin */
  constructor(middle, hands, start) {
    Object.assign(this, { middle, hands, start, walks: false, tiled: false, high: 0, cut: null });
    this.ground = new THREE.Group();
    middle.world.scene.add(this.ground);
    hands.ground.always = () => {
      if (!this.tiled || !middle.area) return false;
      hands.ground.size = () => hands.size(middle.area);
      return true;
    };
    middle.drawn = () => { this.lid(); hands.ground.grid(); return this.walk(); };
    this.box = element('div', undefined, { id: 'layers', hidden: true });
    this.box.setAttribute('role', 'group');
    this.box.setAttribute('aria-label', 'What the picture shows');
    $('tools').append(this.box);
    $('layered').addEventListener('click', () => this.open(this.box.hidden));
    addEventListener('pointerdown', (event) => { if (!event.target.closest('#layers, #layered')) this.open(false); }, true);
    this.box.addEventListener('keydown', (event) => { if (event.key === 'Escape') { this.open(false); $('layered').focus(); event.stopPropagation(); } });
  }

  open(on) {
    if (this.box.hidden !== on) return;
    this.box.hidden = !on;
    $('layered').setAttribute('aria-expanded', on);
    if (on) { this.draw(); this.box.querySelector('input, button')?.focus(); }
  }

  draw() {
    const { middle, hands } = this, there = new Map();
    for (const { key } of [...middle.things, ...middle.signs]) { const kind = key.split('/')[1]; there.set(kind, (there.get(kind) ?? 0) + 1); }
    const kinds = ORDER.filter((kind) => there.has(kind) || middle.hidden.has(kind));
    const list = element('div', undefined, { className: 'kinds' });
    for (const kind of kinds) {
      const row = element('label'), box = element('input', undefined, { type: 'checkbox', checked: !middle.hidden.has(kind) });
      box.dataset.kind = kind;
      box.addEventListener('change', () => this.hide(box.checked ? [...middle.hidden].filter((one) => one !== kind) : [...middle.hidden, kind]));
      row.append(box, sign(kind), element('span', KINDS[kind][1]), element('i', String(there.get(kind) ?? 0)));
      list.append(row);
    }
    if (!kinds.length) list.append(element('p', 'Nothing stands here yet.'));
    const both = element('div', undefined, { className: 'both' });
    for (const [words, those] of [['Show all', []], ['Hide all', kinds]]) both.append(this.button(words, () => { this.hide(those); this.draw(); }));
    const walk = this.tick('walk', 'Where one can walk', this.walks, (on) => { this.walks = on; this.walk(); this.draw(); }), { world } = middle, even = world.light === 'work';
    const lit = (what) => (on) => { Object.assign(what === 'fog' ? world : middle, { [what === 'fog' ? 'fogless' : 'shadeless']: !on }); world.lit(world.light); };
    const more = [this.tick('tiles', 'Tile edges', this.tiled, (on) => { this.tiled = on; hands.ground.grid(); }),
      ...[['shadows', 'Shadows', !middle.shadeless], ['fog', 'Fog', !world.fogless]].map(([what, words, on]) => this.tick(what, words, !even && on, lit(what), even && 'Bright has none. Choose Day, Dusk or Night below'))];
    const ticks = element('div', undefined, { className: 'ticks' }); // two in a row, for on a small screen all of the panel shall be seen
    ticks.append(more[1], more[2], more[0], walk);
    this.box.replaceChildren(element('h3', 'Show'), list, both, ticks, ...(this.walks ? [element('p', 'Green: people get there from where they come in. Red: they could stand there, but no way leads to it. Furniture isn\'t counted.', { className: 'key' })] : []),
      ...this.choice('Cut off what is higher than', CUTS, this.high, (value) => { this.high = value; this.lid(); this.told(); }),
      ...this.choice('Move in steps of', GRIDS, hands.grid, (value) => { hands.grid = value; }), ...this.choice('Turn in steps of', ANGLES.map((one) => [one, `${one}\u00b0`]), hands.step, (value) => { hands.step = value; }),
      this.pair(this.button('Measure a way', () => { this.open(false); this.hands.take({ key: 'ruler', kind: 'ruler', title: 'Measure' }); }), this.button('Full screen', () => { this.open(false); this.full(); })),
      this.pair(this.button('Where players begin', () => { this.open(false); this.start(); }), this.button('Map', () => { this.open(false); plan(this.middle, this.hands.size(this.middle.area)); }, 'All of it from above, as a picture to keep')));
  }

  /** off: why it can't be chosen now */
  tick(kind, words, now, does, off = '') {
    const row = element('label', undefined, { className: 'walk', title: off || '' }), box = element('input', undefined, { type: 'checkbox', checked: now, disabled: Boolean(off) });
    box.dataset.kind = kind;
    box.addEventListener('change', () => does(box.checked));
    row.append(box, element('span', words));
    return row;
  }

  /** Two of them side by side: on a small screen the panel has to end above its button */
  pair(...those) {
    const both = element('div', undefined, { className: 'both' });
    both.append(...those);
    return both;
  }

  button(words, does, title = '') {
    const made = element('button', words, { type: 'button', title });
    made.addEventListener('click', does);
    return made;
  }

  choice(title, rows, now, chosen) {
    const row = element('div', undefined, { className: 'choice' });
    row.setAttribute('role', 'radiogroup');
    row.setAttribute('aria-label', title);
    for (const [value, words] of rows) {
      const one = this.button(words, () => { chosen(value); for (const other of row.children) other.setAttribute('aria-checked', other === one); });
      one.setAttribute('role', 'radio');
      one.setAttribute('aria-checked', value === now);
      row.append(one);
    }
    return [element('h3', title), row];
  }

  /** Somebody who hides something and forgets it looks for it later, so the button says it as long as it is so */
  hide(kinds) {
    this.middle.hidden = new Set(kinds);
    this.middle.laid();
    this.told();
  }

  told() {
    const some = [...(this.middle.hidden.size ? [`${this.middle.hidden.size} hidden`] : []), ...(this.high ? [`cut at ${this.high} m`] : [])];
    $('layered').textContent = some.length ? `Show (${some.join(', ')})` : 'Show';
    $('layered').classList.toggle('some', some.length > 0);
  }

  /** Walls and roofs end at that height over the highest floor, so that one looks into the rooms. A place that is drawn anew is cut anew */
  lid() {
    this.cut?.close();
    this.cut = this.high && this.middle.area ? this.middle.world.opened(this.high) : null;
  }

  /** Green and red spots on the ground, as long as somebody wants them. After each change in the area they are asked for anew */
  async walk() {
    const { area } = this.middle, mine = this.asked = {};
    for (const one of this.ground.children) { one.geometry.dispose(); one.material.dispose(); }
    this.ground.clear();
    if (!this.walks || !area) return;
    const { step, there, cut } = await read('choices', `ways of ${area}`).catch(() => ({}));
    if (!there || mine !== this.asked || area !== this.middle.area) return;
    for (const [spots, color] of [[there, '#6fd08c'], [cut, '#f0705a']]) {
      const many = spots.length / 3, half = step / 2, at = new Float32Array(many * 12), corners = new Uint32Array(many * 6);
      for (let n = 0; n < many; n += 1) { // a flat square for each, so that they lie side by side like tiles
        const [x, y, z] = [spots[n * 3], spots[n * 3 + 2] + 0.06, -spots[n * 3 + 1]];
        at.set([x - half, y, z - half, x + half, y, z - half, x + half, y, z + half, x - half, y, z + half], n * 12);
        corners.set([0, 2, 1, 0, 3, 2].map((one) => n * 4 + one), n * 6);
      }
      const floor = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(at, 3)).setIndex(new THREE.BufferAttribute(corners, 1)), new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.38, depthWrite: false, toneMapped: false }));
      floor.frustumCulled = false;
      floor.raycast = () => {}; // a click means what stands there
      this.ground.add(floor);
    }
    this.ground.name = `${there.length / 3} ${cut.length / 3}`;
  }

  full() {
    return document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen().catch(() => notice('The browser keeps its window as it is. F11 may do it.'));
  }
}
