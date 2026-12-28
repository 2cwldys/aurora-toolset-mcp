// The camera with keys alone, as long as they are held: W, A, S, D or the arrows go over the ground, Q and E turn around what is in the middle, + and - come closer and go back, Page Up and Page Down look
// from higher up and from lower down. With Shift all of it is faster. By the place of the key, so that it is the same block of four on every keyboard
import * as THREE from 'three';

const WAYS = { KeyW: ['on', 1], ArrowUp: ['on', 1], KeyS: ['on', -1], ArrowDown: ['on', -1], KeyA: ['aside', -1], ArrowLeft: ['aside', -1], KeyD: ['aside', 1], ArrowRight: ['aside', 1], KeyQ: ['turn', -1], KeyE: ['turn', 1],
  PageUp: ['up', 1], PageDown: ['up', -1] };
const SIGNS = { '+': ['closer', 1], '=': ['closer', 1], '-': ['closer', -1], _: ['closer', -1] }; // these stand elsewhere on each keyboard, and one of them needs Shift
const FAST = { on: 0.8, aside: 0.8, turn: 1.3, closer: 1.1, up: 0.8 }; // in a second: shares of how far away one is, and radians
const SHIFT = 3;

export class Steer {
  /** middle: the picture. on(): whether an area or a thing is to be seen there */
  constructor(middle, on) {
    Object.assign(this, { middle, on, held: new Map(), quick: false });
    addEventListener('keyup', (event) => { this.quick = event.shiftKey; this.held.delete(event.code); });
    addEventListener('blur', () => this.held.clear()); // somebody went to another window with a key down, and it would never end
    const { world } = middle, before = world.onframe;
    let last = performance.now();
    world.onframe = (...all) => {
      const now = performance.now(), passed = Math.min(0.1, (now - last) / 1000);
      last = now;
      if (this.held.size) this.go(passed);
      middle.steers = this.held.size > 0;
      before?.(...all);
    };
  }

  /** Whether this key is one of them */
  key(event) {
    const way = WAYS[event.code] ?? SIGNS[event.key];
    if (!way || event.defaultPrevented || event.ctrlKey || event.altKey || event.metaKey || !this.on()) return false;
    if (/^(Arrow|Page)/.test(event.code) && event.target.closest?.('#left, #right, #kit')) return false; // there they go through the rows
    this.quick = event.shiftKey && !SIGNS[event.key];
    this.held.set(event.code, way);
    this.middle.news.flight = null;
    return true;
  }

  go(passed) {
    const { camera, controls } = this.middle.world, does = { on: 0, aside: 0, turn: 0, closer: 0, up: 0 };
    for (const [what, much] of this.held.values()) does[what] += much * FAST[what] * passed * (this.quick ? SHIFT : 1);
    const from = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target)), away = from.radius;
    const [east, south] = [Math.cos(from.theta), -Math.sin(from.theta)]; // to the right of whoever looks
    controls.target.add(new THREE.Vector3(east * does.aside + south * does.on, 0, south * does.aside - east * does.on).multiplyScalar(away));
    from.theta += does.turn;
    from.phi = Math.min(controls.maxPolarAngle, Math.max(0.02, from.phi - does.up));
    from.radius = Math.min(controls.maxDistance, Math.max(controls.minDistance, away * Math.exp(-does.closer)));
    camera.position.setFromSpherical(from).add(controls.target);
  }
}
