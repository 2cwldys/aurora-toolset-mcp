// Several things at once: chosen one after the other with Shift or Ctrl, or all in a frame, and then moved, turned, copied or taken away together. However many they are, it is one step for Undo
import * as THREE from 'three';
import { forFingers, small } from './narrow.js';
import { $, KINDS, element, read } from './small.js';

const UP = new THREE.Vector3(0, 1, 0);
const { degToRad } = THREE.MathUtils;
const kindOf = (key) => key.split('/')[1];
const round = (value) => Math.round(value * 100) / 100;
const full = (angle) => ((angle % 360) + 360) % 360;
const FLAT = ['sound', 'trigger', 'encounter', 'door']; // they have no front that one turns
const RIM = 0.25; // meters: what stands on the line of a frame that lies on the floor is in it, too
export const MOST = 300; // the engine takes no more in one step

/** "3 placeables and 1 creature" */
export function counted(keys) {
  const words = [...Map.groupBy(keys, kindOf)].map(([kind, those]) => `${those.length} ${KINDS[kind][those.length > 1 ? 1 : 0].toLowerCase()}`);
  return words.length > 1 ? `${words.slice(0, -1).join(', ')} and ${words.at(-1)}` : words[0] ?? '';
}

/** The key that a click with Shift or Ctrl adds, or takes out again. those: what is chosen by now */
export function toggled(those, key) {
  if (!key.startsWith('thing:') || kindOf(key) === 'start') return those; // there is only one beginning
  const here = those.filter((one) => kindOf(one) !== 'start' && one.split('/')[0] === key.split('/')[0]); // what stands in another area can't be moved together with it
  return here.includes(key) ? here.filter((one) => one !== key) : [...here, key];
}

/** Whole areas, or blueprints: the other kind isn't what one means then */
export const alike = (keys, key) => keys.filter((one) => one.split(':')[0] === key.split(':')[0]);
export const flipped = (those, key) => (those.includes(key) ? those.filter((one) => one !== key) : [...alike(those, key), key]);
export const BUNCH = 200; // their names go into one address, and that has an end

export class Many {
  /** hands: they know what of a thing can be moved, and does(tool, given, words) */
  constructor(hands) {
    Object.assign(this, { hands, middle: hands.middle, turns: null, first: null, from: null, to: null });
    this.frame = element('div', undefined, { id: 'frame', hidden: true });
    $('stage').append(this.frame);
  }

  get on() { return this.middle.many.length > 1; }

  /** All of them that can be moved: a door stays in its doorway, and what is fixed where it is */
  parts() {
    return this.middle.many.filter((key) => kindOf(key) !== 'door' && !this.hands.fixed(key)).map((key) => this.hands.part(key)).filter(Boolean).map((one) => ({ ...one, was: (one.mark ? one.mark.at : one.root.position).clone(), stood: one.root?.quaternion.clone() }));
  }

  place(one, at) {
    if (one.mark) one.mark.at.copy(at); else one.root.position.copy(at);
  }

  back(parts) {
    for (const one of parts) { this.place(one, one.was); one.root?.quaternion.copy(one.stood); }
    this.middle.choose(this.middle.picked);
  }

  /** steps: [[key, values]] -> whether all of it was done */
  write(steps, words) {
    return this.hands.does('do_steps', { steps: steps.map(([what, values]) => ({ tool: 'set_properties', what, values })) }, words);
  }

  // ---- a frame around them -----------------------------------------------------------------
  /** With the mouse it is drawn on the screen. With the keys it lies on the floor, from one place to another: the picture is seen from a corner most of the time, and as far to the right as down is a line there */
  begin(event) {
    this.first = [event.clientX, event.clientY];
    if (!event.keys) return;
    this.from = event.spot.clone();
    this.floor = new THREE.Group();
    this.middle.world.scene.add(this.floor);
  }

  /** The two edges of it on the floor: [the least x, the most, the least z, the most] */
  edges() {
    const { from, to } = this;
    return [Math.min(from.x, to.x) - RIM, Math.max(from.x, to.x) + RIM, Math.min(from.z, to.z) - RIM, Math.max(from.z, to.z) + RIM];
  }

  lies(to) {
    this.to = to.clone();
    this.bare();
    const [west, east, north, south] = this.edges(), y = Math.max(this.from.y, to.y) + 0.06, gold = { color: '#ffd27a', depthTest: false, transparent: true };
    const line = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints([[west, north], [east, north], [east, south], [west, south]].map(([x, z]) => new THREE.Vector3(x, y, z))), new THREE.LineBasicMaterial(gold));
    const inner = new THREE.Mesh(new THREE.PlaneGeometry(east - west, south - north).rotateX(-Math.PI / 2).translate((west + east) / 2, y, (north + south) / 2), new THREE.MeshBasicMaterial({ ...gold, opacity: 0.14, depthWrite: false }));
    line.renderOrder = 890;
    inner.renderOrder = 889;
    this.floor.add(inner, line);
  }

  bare() {
    for (const one of [...this.floor.children]) { one.removeFromParent(); one.geometry.dispose(); one.material.dispose(); }
  }

  drag(event) {
    if (this.from) { this.lies(event.spot); return; }
    const { left, top } = $('stage').getBoundingClientRect(), [x, y] = this.first;
    this.frame.hidden = Math.hypot(event.clientX - x, event.clientY - y) < 5;
    Object.assign(this.frame.style, { left: `${Math.min(x, event.clientX) - left}px`, top: `${Math.min(y, event.clientY) - top}px`, width: `${Math.abs(event.clientX - x)}px`, height: `${Math.abs(event.clientY - y)}px` });
  }

  /** The keys of all whose middle is in the frame, or null: it was only a click */
  end() {
    const { frame, middle } = this, laid = this.to && this.edges(), drawn = laid || !frame.hidden, at = frame.getBoundingClientRect();
    if (this.from) { this.bare(); this.floor.removeFromParent(); }
    this.first = this.from = this.to = null;
    frame.hidden = true;
    if (!drawn) return null;
    const { left, top, width, height } = $('view').getBoundingClientRect();
    const inside = laid ? ({ x, z }) => x >= laid[0] && x <= laid[1] && z >= laid[2] && z <= laid[3] : (spot) => {
      const { x, y, z } = spot.clone().project(middle.world.camera);
      const [across, down] = [left + ((x + 1) / 2) * width, top + ((1 - y) / 2) * height];
      return z < 1 && across >= at.left && across <= at.right && down >= at.top && down <= at.bottom;
    };
    const seen = ({ key }) => middle.shows(key);
    return [...middle.things.filter(seen).filter((one) => inside(new THREE.Box3().setFromObject(middle.world.models[one.at].root).getCenter(new THREE.Vector3()))), ...middle.signs.filter(seen).filter((one) => inside(one.at))].map(({ key }) => key).filter((key) => kindOf(key) !== 'start');
  }

  // ---- together ----------------------------------------------------------------------------
  /** by: how far the one under the mouse has come. Each of the others stands as high above its own ground as before */
  shift(parts, by) {
    for (const one of parts) {
      const at = one.was.clone().add(by);
      at.y = this.hands.floor(at, one.was.y) + one.was.y - (one.ground ??= this.hands.floor(one.was, one.was.y));
      this.place(one, at);
    }
  }

  async moved(parts) {
    const done = await this.write(parts.map((one) => { const at = one.mark ? one.mark.at : one.root.position; return [this.middle.said(one.key), { X: round(at.x), Y: round(-at.z) }]; }), `${counted(parts.map(({ key }) => key))} moved`);
    if (!done) this.back(parts);
  }

  /** Around the middle of all of them, as if they stood on one plate */
  turn(by) {
    const parts = this.turns?.parts ?? this.parts();
    if (!parts.length) return;
    this.turns ??= { parts, by: 0, around: new THREE.Box3().setFromPoints(parts.map(({ was }) => was)).getCenter(new THREE.Vector3()) };
    this.turns.by += by;
    const angle = degToRad(this.turns.by);
    for (const one of parts) {
      this.place(one, one.was.clone().sub(this.turns.around).applyAxisAngle(UP, angle).add(this.turns.around).setY(one.was.y));
      one.root?.quaternion.copy(one.stood).premultiply(new THREE.Quaternion().setFromAxisAngle(UP, angle));
    }
    this.middle.choose(this.middle.picked);
  }

  async flush() {
    const { turns } = this;
    this.turns = null;
    if (!turns) return;
    if (!(turns.by % 360)) { this.back(turns.parts); return; }
    const steps = await Promise.all(turns.parts.map(async (one) => {
      const at = one.mark ? one.mark.at : one.root.position;
      return [this.middle.said(one.key), { X: round(at.x), Y: round(-at.z), ...(FLAT.includes(kindOf(one.key)) ? {} : { Facing: full(await this.facing(one.key) + turns.by) }) }];
    }));
    if (!await this.write(steps, `${counted(turns.parts.map(({ key }) => key))} turned by ${full(turns.by)} degrees`)) this.back(turns.parts);
  }

  async facing(key) {
    return (await read('settings', key)).tabs.flatMap(({ fields }) => fields).find(({ name, label }) => (name ?? label) === 'Facing')?.now ?? 0;
  }

  /** How they stand to each other is worked out by aurora_mcp/lining.py, for an agent as for a hand. What was chosen last is named last: it stays where it is */
  async arrange(how) {
    const { many, picked } = this.middle, those = [...many.filter((key) => key !== picked), ...many.filter((key) => key === picked)].filter((key) => kindOf(key) !== 'door');
    if (those.length > 1) await this.hands.does('set_properties', { what: [this.middle.said(those[0]), ...those.slice(1).map((key) => key.split('/').slice(1).join('/'))].join('; '), values: { Arrange: how } }, `${counted(those)} ${how}`);
  }

  /** The highest number first: the others keep theirs */
  away() {
    const keys = this.middle.many.filter((key) => !this.hands.fixed(key, true)).sort((one, other) => other.split('/')[2] - one.split('/')[2]);
    return keys.length && this.write(keys.map((key) => [this.middle.said(key), { Remove: true }]), `${counted(keys)} taken away`);
  }

  /** What hangs at the mouse for a copy of all of them: each with its place around their middle */
  async asked() {
    const parts = this.parts();
    if (!parts.length) return null;
    const around = new THREE.Box3().setFromPoints(parts.map(({ was }) => was)), middle = around.getCenter(new THREE.Vector3()).setY(around.min.y);
    const { models } = this.middle.world;
    const those = parts.map((one) => ({ ...this.hands.asked(one), off: one.was.clone().sub(middle) }));
    const facings = await Promise.all(those.map((one) => (FLAT.includes(one.kind) ? null : this.facing(one.key))));
    const things = those.flatMap((one) => {
      const thing = this.middle.things.find(({ key }) => key === one.key);
      return thing ? [{ ...models[thing.at].about, at: [one.off.x, -one.off.z, one.off.y] }] : [];
    });
    return { key: 'thing:many', kind: 'many', title: counted(parts.map(({ key }) => key)), parts: those.map(({ kind, what, off }, n) => ({ kind, what, off, facing: facings[n] })), things };
  }

  /** Another one of each, around this spot, and if they were cut out, the old ones go. turned: by how many degrees all of it was turned at the mouse */
  put({ parts, title, cut }, at, turned, area) {
    const steps = parts.map(({ what, off, facing }) => {
      const { x, z } = off.clone().applyAxisAngle(UP, degToRad(turned)).add(at);
      return { tool: 'set_properties', what, values: { 'Copy To': `${area} at ${round(x)}, ${round(-z)}`, ...(facing === null || !turned ? {} : { Facing: full(facing + turned) }) } };
    });
    if (cut) steps.push(...parts.map(({ what }) => ({ tool: 'set_properties', what, values: { Remove: true } })));
    return this.hands.does('do_steps', { steps }, cut ? `${title} moved to another place` : `Another ${title}`, true);
  }
}

function keeping(keep) {
  const box = element('div', undefined, { className: 'acts' }), button = element('button', 'Keep as a set', { type: 'button', title: 'To place all of them again as they stand, in any area of any module' });
  button.addEventListener('click', keep);
  box.append(button);
  return box;
}

/** What stands for all of them in the store: "camp = hall > placeable/0; creature/1" */
export const asSet = (name, keys) => `${name} = ${keys[0].replace(/^thing:/, '').split('/')[0]} > ${keys.map((key) => key.split('/').slice(1).join('/')).join('; ')}`;

const WAYS = [['in one row', 'In one row', 'All stand in one line with the one that was chosen last'], ['evenly apart', 'Evenly apart', 'The first and the last stay, and the others stand between them with the same gaps'],
  ['facing one way', 'Face one way', 'All look where the one looks that was chosen last'], ['mirrored', 'Mirror', 'Left becomes right, as in a mirror'], ['in a circle', 'In a circle', 'Around their middle, all looking at it, such as seats around a fire']];

function arranging(arrange) {
  const box = element('div', undefined, { className: 'arrange' });
  for (const [how, words, title] of WAYS) {
    const button = element('button', words, { type: 'button', title });
    button.addEventListener('click', () => arrange(how));
    box.append(button);
  }
  return box;
}

/** The same words for fingers, which have a button for what Ctrl is */
const told = (words) => (small.matches ? `${forFingers(words)} With "Pick several" each tap adds one more.` : words);

/** The right side for several: who they are, each with a button that leaves it out. rows: [{key, title, tag, where}] */
export function about(rows, leave, go, arrange, keep) {
  const words = 'Drag one of them, and all come along. The buttons below the picture are for all of them, too. Shift or Ctrl and a click adds one more, and Shift with the mouse held down draws a frame.';
  return [heading(rows, [rows[0].where, counted(rows.map(({ key }) => key))].filter(Boolean).join(' \u00b7 ')), element('p', told(words), { className: 'word' }), arranging(arrange), keeping(keep), listed(rows, leave, go)];
}

/** The same for whole areas, or for blueprints. away: takes all of them away, null where that isn't offered */
export function bunched(rows, leave, go, away) {
  const what = rows[0].key.startsWith('area:') ? 'areas' : 'blueprints', out = [heading(rows, `${rows.length} ${what}`)];
  out.push(element('p', told(`What you set below is set in all of them, and one Undo takes it back. Ctrl and a click at the left adds one more, Shift takes all up to there.${away ? ' Who stands in an area already changes, too.' : ''}`), { className: 'word' }));
  if (away) {
    const box = element('div', undefined, { className: 'acts' }), button = element('button', 'Take all away', { type: 'button' });
    button.addEventListener('click', away);
    box.append(button);
    out.push(box);
  }
  return [...out, listed(rows, leave, go)];
}

function heading(rows, words) {
  const head = element('header');
  head.append(element('h2', `${rows.length} chosen`), element('p', words));
  return head;
}

function listed(rows, leave, go) {
  const list = element('div', undefined, { className: 'many' });
  for (const one of rows) {
    const row = element('div'), name = element('button', undefined, { type: 'button', title: 'Choose only this one' }), out = element('button', '\u00d7', { type: 'button', title: 'Leave it out' });
    name.append(element('b', one.title), element('span', one.tag ?? ''));
    out.setAttribute('aria-label', `Leave out ${one.title}`);
    name.addEventListener('click', () => go(one.key));
    out.addEventListener('click', () => leave(one.key));
    row.append(name, out);
    list.append(row);
  }
  return list;
}
