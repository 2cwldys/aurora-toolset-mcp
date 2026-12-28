// While somebody only looks, what their next step will need is got ready: the engine reads its tables and the ground of the area, and the creatures of an encounter in the hand are loaded before it is drawn.
// It goes in small pieces, each asked for by itself, and only while nobody clicks, types or waits for something. Without it all works the same, only the first step takes longer
import { pale } from '../view/coming.js';
import { Model } from '../view/model.js';
import { read } from './small.js';

const STILL = 600; // ms after the last click or key: whoever does one step after the other has all of the engine for themselves
const LATER = 3000; // ms: a game runs, or something heavy is at work
const wait = (ms) => new Promise((done) => setTimeout(done, ms));

export class Ahead {
  /** world: where models are drawn. busy(): whether a step is at work */
  constructor(world, busy) {
    Object.assign(this, { world, busy, wanted: new Map(), next: new Map(), failed: new Set(), at: false, last: performance.now(), down: false });
    for (const type of ['pointerdown', 'pointerup', 'pointercancel', 'keydown', 'wheel']) addEventListener(type, () => { this.last = performance.now(); if (type.startsWith('pointer')) this.down = type === 'pointerdown'; }, { capture: true, passive: true });
  }

  /** From now on this is what they look at, or hold. key: "area:harbor", "encounter:nw_goblins". Of each kind only the last one counts, and what is in the hand goes first */
  want(key) {
    this.wanted.set(key.split(':')[0], key);
    this.work();
  }

  /** Another module has other places, also where they are called the same */
  clear() {
    this.wanted.clear();
    this.next.clear();
    this.failed.clear();
  }

  /** The engine has ended, and one that begins anew knows nothing of all this. What it fell over is left out, or it would fall again and again */
  fell() {
    for (const key of [...this.next.keys()]) if (!this.failed.has(key)) this.next.delete(key);
    this.work();
  }

  async work() {
    if (this.at) return;
    this.at = true;
    for (;;) {
      const key = ['encounter', 'area'].map((kind) => this.wanted.get(kind)).find((one) => one && this.next.get(one) !== null);
      if (!key) break;
      if (this.busy() || this.down || document.hidden || performance.now() - this.last < STILL) { await wait(100); continue; }
      const got = await read('ready', `${key}/${this.next.get(key) ?? 0}`).catch(() => { this.failed.add(key); return { next: null }; }); // what is wrong with it is told where somebody needs it
      if (got.wait) { await wait(LATER); continue; }
      this.next.set(key, got.next);
      for (const file of got.models ?? []) await this.model(file).catch(() => {});
    }
    this.at = false;
    document.documentElement.dataset.ahead = [...this.wanted.values()].join(' ');
  }

  /** One of an encounter is in the memory of the page and of the graphics card before anybody sees them. They are drawn pale there, and for that the card needs programs of their own: to make those took longer than all else */
  async model(file) {
    const { renderer, camera, scene } = this.world;
    const { root } = await Model.of(file);
    pale(root);
    await renderer.compileAsync(root, camera, scene);
    const maps = new Set();
    root.traverse(({ material }) => { if (material?.map) maps.add(material.map); });
    for (const map of maps) renderer.initTexture(map);
  }
}
