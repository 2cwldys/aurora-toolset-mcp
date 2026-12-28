// How high something stands: with Alt held, the mouse takes what is chosen up from the ground and down again, instead of over it. The buttons Higher and Lower do the same by a hand's width, for a finger has
// no Alt. Near the ground it settles there by itself
import * as THREE from 'three';
import { counted } from './many.js';
import { $, notice, read, still } from './small.js';

const KINDS = ['placeable', 'item']; // the game sets people onto the ground by itself
const NEAR = 0.12; // meters above or below the ground, from where the mouse means the ground
const BY = 0.1; // meters for each press
const LATER = 700; // milliseconds after the last press, until all together are one step
const round = (value) => Math.round(value * 100) / 100;
const told = (high) => (Math.abs(high) < 0.005 ? 'on the ground' : `${Math.abs(high).toFixed(2)} m ${high > 0 ? 'above' : 'in'} the ground`);

export class Heights {
  constructor(hands) {
    Object.assign(this, { hands, parts: null, by: 0 });
    this.line = new THREE.Line(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: 0xf0b429 })); // from the ground up to it, else nobody sees above what it hangs
    this.line.visible = false;
    hands.middle.world.scene.add(this.line);
    addEventListener('keyup', (event) => { if (event.key === 'Alt' && this.of().length) event.preventDefault(); }); // else the browser goes to its menu
  }

  /** What of the chosen things can stand above the ground */
  of() {
    const { many } = this.hands, one = this.hands.chosen();
    const all = many.on ? many.parts() : one ? [{ ...one, was: one.root?.position.clone() }] : [];
    return all.filter(({ key, root }) => root && KINDS.includes(key.split('/')[1]));
  }

  /** key: the one that the height is told of -> whether there is any */
  take(key = this.hands.middle.picked) {
    if (!this.hands.many.on && this.hands.fixed(key, true)) return false;
    const parts = this.of();
    if (!parts.length) { notice('Only placeables and items can stand above the ground. The game puts everybody else onto it.', { bad: true }); return false; }
    const first = parts.find((one) => one.key === key) ?? parts[0];
    Object.assign(this, { parts, first, picked: this.hands.middle.picked, by: 0, moved: false, high: first.was.y - this.hands.floor(first.was, first.was.y) });
    return true;
  }

  begin(event, key) {
    if (!this.take(key)) return false;
    const { camera } = this.hands.middle.world, looks = camera.getWorldDirection(new THREE.Vector3());
    const pixel = (2 * this.first.was.distanceTo(camera.position) * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2))) / $('view').clientHeight;
    this.pixel = pixel / Math.max(0.35, Math.sqrt(1 - looks.y ** 2)); // seen from above it is short, and stays at the mouse nevertheless
    this.from = [event.clientX, event.clientY];
    return true;
  }

  drag(event) {
    if (!this.moved && still(event, this.from)) return;
    this.moved = true;
    const by = (this.from[1] - event.clientY) * this.pixel;
    this.lift(Math.abs(this.high + by) < NEAR ? -this.high : round(by));
    this.hands.says(event, this.words());
  }

  words() {
    return this.parts.length > 1 ? `${this.parts.length} things ${this.by < 0 ? 'lower' : 'higher'} by ${Math.abs(this.by).toFixed(2)} m` : `${this.first.name}: ${told(this.high + this.by)}`;
  }

  lift(by) {
    this.by = by;
    for (const { root, was } of this.parts) root.position.setY(was.y + by);
    const { x, y, z } = this.first.root.position;
    this.line.geometry.setFromPoints([new THREE.Vector3(x, y, z), new THREE.Vector3(x, this.first.was.y - this.high, z)]);
    this.line.visible = true;
    this.hands.middle.choose(this.hands.middle.picked);
  }

  /** ways: 1 or -1. Several presses are one step */
  press(ways) {
    if (this.from) return; // the mouse has it
    if (this.parts && this.picked !== this.hands.middle.picked) this.end().catch((err) => notice(err.message, { bad: true })); // that was somebody else
    if (!this.parts && !this.take()) return;
    this.lift(round(this.by + ways * BY));
    const { left, top, width, height } = $('view').getBoundingClientRect(), { x, y } = this.first.root.position.clone().project(this.hands.middle.world.camera);
    this.hands.says({ clientX: left + ((x + 1) / 2) * width, clientY: top + ((1 - y) / 2) * height }, this.words());
    clearTimeout(this.later);
    this.later = setTimeout(() => this.end().catch((err) => notice(err.message, { bad: true })), LATER);
  }

  stop() {
    clearTimeout(this.later);
    Object.assign(this, { parts: null, from: null });
    this.line.visible = false;
    $('name').hidden = true;
  }

  back(parts = this.parts) {
    for (const { root, was } of parts) root.position.copy(was);
    this.stop();
    this.hands.middle.choose(this.hands.middle.picked);
  }

  /** Writes how high they stand now */
  async end() {
    const { parts, by, first, high, hands } = this;
    this.stop();
    if (!parts || !by) return; // only a click
    const now = await Promise.all(parts.map(async ({ key }) => Number((await read('settings', key)).tabs.flatMap(({ fields }) => fields).find(({ name, label }) => (name ?? label) === 'Z')?.now ?? 0)));
    const steps = parts.map((one, n) => [hands.middle.said(one.key), { Z: one === first && Math.abs(high + by) < 0.005 ? 0 : round(now[n] + by) }]);
    const [[what, values]] = steps;
    const done = parts.length > 1 ? await hands.many.write(steps, `${counted(parts.map(({ key }) => key))} ${by > 0 ? 'higher' : 'lower'} by ${Math.abs(by).toFixed(2)} m`) : await hands.does('set_properties', { what, values }, `${first.name} ${told(values.Z)}`);
    if (!done) this.back(parts);
  }
}
