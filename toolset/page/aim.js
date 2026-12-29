// All that the mouse does in the picture, with keys alone: a cross lies on the floor, the arrows move it, and the space bar is the left button of a mouse that stands there. hands.js hears of it as if it was one.
// So whatever can be put down, moved, painted, drawn or measured with the mouse can be with the keys, too, also what comes later
import * as THREE from 'three';
import { looksTo } from '../view/world.js';
import { TILE } from './ground.js';
import { $, adds } from './small.js';

const WAYS = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] };
const STEP = 0.5, FINE = 0.1, FAR = 5; // meters for each press, the same with Ctrl, and how many of them with Shift
const NEAR = 1; // meters: what stands so near to the cross is what it points at
const EDGE = 0.7; // so far from the middle of the picture to its edge, and then the camera comes along
const QUARTER = Math.PI / 2;
const round = (value, step) => Math.round(value / step) * step;

export class Aim {
  /** hands: they do it. on(): whether an area is to be seen. leaves(): it is over, and nothing hung at it */
  constructor(hands, on) {
    Object.assign(this, { hands, middle: hands.middle, on, works: false, down: false, moved: false, at: null, bare: false, area: '', back: null, byKey: false, turned: null });
    this.ray = new THREE.Raycaster();
    this.cross = new THREE.Group();
    this.cross.visible = false;
    this.dots = [];
    this.through = []; // what of it lies behind something shines through
    for (const [color, more, order] of [['#1c140a', 0.09, 1], ['#ffffff', 0, 2]]) for (const depthTest of [false, true]) { // light on dark: it is seen on snow and in a cellar
      const paint = new THREE.MeshBasicMaterial({ color, transparent: true, depthTest, depthWrite: false });
      if (!depthTest) this.through.push(paint);
      const parts = [new THREE.RingGeometry(0.55 - more, 0.7 + more, 40), ...[0, 1, 2, 3].map((n) => new THREE.PlaneGeometry(0.16 + 2 * more, 0.62 + 2 * more).translate(0, 0.95, 0).rotateZ(n * QUARTER)), new THREE.CircleGeometry(0.1 + more, 16)];
      for (const part of parts) {
        const one = new THREE.Mesh(part.rotateX(-QUARTER), paint);
        one.renderOrder = 900 + order;
        this.cross.add(one);
        if (part.type === 'CircleGeometry') this.dots.push(one);
      }
    }
    const { world } = this.middle, before = world.onframe;
    world.scene.add(this.cross);
    let held = '';
    world.onframe = (...all) => {
      if (this.works) this.sized();
      const now = document.documentElement.dataset.inhand ?? '';
      if (now !== held) { held = now; if (this.works) this.again(); } // what was taken is there by now
      before?.(...all);
    };
    addEventListener('keydown', () => { this.byKey = true; }, true);
    addEventListener('pointerdown', () => { this.byKey = false; this.mouse(); }, true);
    let last = null;
    $('stage').addEventListener('pointermove', ({ clientX, clientY }) => { // the page moved below a mouse that lies still: that is nobody's hand
      if (last && Math.hypot(clientX - last[0], clientY - last[1]) > 3) this.mouse();
      last = [clientX, clientY];
    }, true);
    addEventListener('keyup', (event) => { if (event.code === 'Space' && this.down) { event.preventDefault(); this.release(event); } });
    addEventListener('blur', () => this.stops());
  }

  /** As large from far away as from near. What hangs there stands in the middle of it, and nothing covers that */
  sized() {
    const { ghost, held } = this.hands, { camera } = this.middle.world, around = held && ghost.visible ? ghost.children[0]?.scale.x ?? 0 : 0;
    this.cross.scale.setScalar(Math.max(0.3, camera.position.distanceTo(this.cross.position) * 0.012, around * 2.2));
    for (const dot of this.dots) dot.visible = !around;
    for (const paint of this.through) paint.opacity = around ? 0.25 : 1;
  }

  // ---- when it is there --------------------------------------------------------------------
  /** Something is taken into the hand. With a key, in a list or with a button: then the keys go on in the picture, and come back there afterwards */
  takes() {
    if (!this.byKey || document.activeElement.matches('#view, body')) return;
    if (this.works) $('view').focus(); else this.start(); // else the list from which it came would still get the next key
  }

  start() {
    const { hands, middle } = this, one = !hands.held && hands.chosen(), from = document.activeElement;
    this.back = from.matches('#view, body') ? null : from;
    this.works = true;
    this.turned = null;
    this.lies(one ? (one.root?.position ?? one.mark.at) : this.at && this.area === middle.area && this.seen(this.at) ? this.at : this.center(), !one);
    this.cross.visible = true;
    $('view').focus();
    hands.at = this.bare ? null : this.at.clone();
    this.again();
  }

  /** The mouse was moved, so it does the work from now on */
  mouse() {
    if (!this.works) return;
    this.stops();
    this.works = this.cross.visible = false;
    if (this.hands.held) this.hands.hints(this.hands.hinted); else $('hint').hidden = $('name').hidden = true;
  }

  end() {
    this.mouse();
    if (this.back?.isConnected && this.back.checkVisibility()) this.back.focus();
    this.back = null;
  }

  /** The button is let go without having done anything */
  stops() {
    if (!this.down) return;
    this.down = false;
    this.hands.key({ key: 'Escape' });
  }

  // ---- where it is -------------------------------------------------------------------------
  /** Whether it goes by whole tiles: the ground is in the hand */
  get tiled() { return this.hands.held?.kind === 'ground'; }

  get step() { return this.tiled ? TILE : this.hands.grid || STEP; }

  /** The floor in the middle of the picture, or what the camera turns around */
  center() {
    const { left, top, width, height } = $('view').getBoundingClientRect();
    return this.hands.spot({ clientX: left + width / 2, clientY: top + height / 2 }) ?? this.middle.world.controls.target.clone().setY(0);
  }

  /** It lies there from now on, on the floor that is nearest to where it was: below a roof, not on it. neat: on a whole step. With the ground in the hand always in the middle of a tile, or on a corner */
  lies(at, neat = false) {
    const [wide, high] = this.hands.size(this.middle.area).map((tiles) => tiles * TILE), { step, tiled } = this, half = this.hands.ground.cornered ? 0 : TILE / 2;
    const to = (value, most) => { const there = Math.min(most, Math.max(0, value)); return tiled ? Math.min(most - half, round(there - half, TILE) + half) : neat ? round(there, step) : there; };
    const { world } = this.middle, x = to(at.x, wide), z = -to(-at.z, high);
    this.ray.set(new THREE.Vector3(x, at.y + 100, z), new THREE.Vector3(0, -1, 0));
    const floors = this.ray.intersectObject(world.ground, true).filter((one) => one.face && looksTo(one).y > 0.5 && !world.renderer.clippingPlanes.some((plane) => plane.distanceToPoint(one.point) < 0));
    const y = floors.map(({ point }) => point.y).sort((a, b) => Math.abs(a - at.y) - Math.abs(b - at.y))[0];
    this.bare = y === undefined; // solid rock isn't drawn, and new rooms begin there
    this.at = new THREE.Vector3(x, y ?? 0, z);
    this.area = this.middle.area;
    this.cross.position.copy(this.at).setY(this.at.y + 0.05);
  }

  /** Where that is in the picture, from -1 to 1. on: only if one sees it there */
  shown(at) {
    const { camera } = this.middle.world;
    camera.updateMatrixWorld();
    return at.clone().project(camera);
  }

  seen(at, edge = 1) {
    const { x, y, z } = this.shown(at);
    return z < 1 && Math.abs(x) < edge && Math.abs(y) < edge;
  }

  /** What it points at: {key, root or mark}. The nearest one, or something large that stands around it */
  near() {
    const { hands, middle } = this, far = ({ x, z }) => Math.hypot(x - this.at.x, z - this.at.z);
    const [best] = [...middle.things.map(({ key, at }) => [key, middle.world.models[at].root.position]), ...middle.signs.map(({ key, at }) => [key, at])]
      .filter(([key, at]) => far(at) < NEAR && middle.shows(key)).sort(([, a], [, b]) => far(a) - far(b));
    if (best) return hands.part(best[0]);
    const { x, y } = this.shown(this.at), hit = middle.world.under(x, y), thing = hit && middle.things.find(({ at }) => at === hit.thing);
    if (!thing || !middle.shows(thing.key)) return null;
    const { min, max } = new THREE.Box3().setFromObject(middle.world.models[thing.at].root);
    return min.x < this.at.x && this.at.x < max.x && min.z < this.at.z && this.at.z < max.z ? hands.part(thing.key) : null; // else it only stands in front of it
  }

  /** The same words as a mouse that is there */
  event(more = {}) {
    const { left, top, width, height } = $('view').getBoundingClientRect(), { x, y } = this.shown(this.at), one = this.hands.held ? null : this.near();
    return { keys: true, spot: this.at, bare: this.bare, moved: this.moved, thing: one?.root ? one : null, target: one?.mark?.button ?? $('view'), clientX: left + ((x + 1) / 2) * width, clientY: top + ((1 - y) / 2) * height,
      button: 0, buttons: this.down ? 1 : 0, shiftKey: false, ctrlKey: false, altKey: false, timeStamp: performance.now(), stopPropagation() {}, preventDefault() {}, ...more };
  }

  /** The camera has moved, or something else hangs there: what stands beside it is told anew */
  again() {
    const { hands } = this;
    if (this.tiled) this.lies(this.at);
    if (hands.held) { hands.over(this.event()); hands.hints(hands.hinted); return; }
    const event = this.event(), one = this.near();
    hands.says(event, `${one ? `${one.name}: ` : ''}${this.at.x.toFixed(1)}, ${(-this.at.z).toFixed(1)}`);
    if (!this.down) hands.hints(`The arrows move the cross, with [Shift] ${FAR} times as far, with [Ctrl] only a little. [Space] chooses what is there, and held down it takes it along. [Esc] ends it.`);
  }

  // ---- what the keys do --------------------------------------------------------------------
  /** Which way the arrows go: up is away from whoever looks, but always along the edges of the tiles. Mostly one looks from a corner, right between two of them, and by itself the smallest movement of the camera
   *  would turn left into up. So it stays as it is until the camera was really turned, and as long as something is held */
  way() {
    const { camera, controls } = this.middle.world, now = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target)).theta / QUARTER;
    const off = this.turned === null ? 9 : Math.abs(((now - this.turned + 6) % 4) - 2);
    if (off > 0.6 && !(this.down && off < 9)) this.turned = Math.round(now - 0.05);
    return this.turned * QUARTER;
  }

  move([dx, dz], { shiftKey, ctrlKey }) {
    const { hands, middle } = this, { camera, controls } = middle.world, was = this.at.clone();
    const turned = this.way();
    const far = this.tiled ? TILE : ctrlKey ? FINE : this.step * (shiftKey && !this.down ? FAR : 1);
    this.lies(new THREE.Vector3(was.x + far * Math.round(dx * Math.cos(turned) + dz * Math.sin(turned)), was.y, was.z + far * Math.round(dz * Math.cos(turned) - dx * Math.sin(turned))));
    const by = this.at.clone().sub(was);
    if (!by.lengthSq()) return; // it is at the edge of the area
    this.moved = true;
    if (!this.down) hands.click = null; // two corners in two places are no double click
    if (!this.seen(this.at, EDGE)) {
      middle.news.flight = null;
      if (!this.seen(this.at)) by.copy(this.at).sub(controls.target).setY(0);
      controls.target.add(by);
      camera.position.add(by);
    }
    if (hands.held || this.down) hands.over(this.event({ shiftKey })); else this.again();
    if (hands.many.first) $('name').hidden = true;
  }

  press(event) {
    this.moved = false;
    const one = !this.hands.held && !event.shiftKey && this.near(), at = one && (one.root?.position ?? one.mark.at);
    if (at) this.lies(at); // so what is moved goes on from where it stands, in whole steps
    this.down = true;
    this.hands.down(this.event({ shiftKey: event.shiftKey }));
  }

  release({ shiftKey = false, ctrlKey = false } = {}) {
    const { hands, middle, moved } = this, { held } = hands, event = this.event({ shiftKey, ctrlKey, buttons: 0 }), one = held ? null : this.near();
    this.down = false;
    const done = hands.up(event).catch(() => {}).then(() => { if (this.works && !this.down) this.again(); }); // what went wrong is told where it was asked for
    if (held || moved) return done;
    if (one) middle.chosen(one.key, adds(event)); else if (middle.area && !adds(event)) middle.chosen(`area:${middle.area}`);
    this.again();
    return done;
  }

  /** Whether the key was for it */
  key(event) {
    const { hands, middle } = this;
    if (event.defaultPrevented || event.altKey || event.metaKey || !middle.area || !this.on()) return false;
    if (event.key.toLowerCase() === 'm' && !event.ctrlKey) { if (this.works) this.end(); else this.start(); return true; }
    if (!this.works || event.target.closest?.('button, #left, #right, #kit')) return false; // there they mean something else
    if (this.area !== middle.area) this.lies(this.center(), true);
    if (event.key === 'Escape') {
      const { held } = hands, was = hands.key(event);
      this.down = false;
      if (!was || held && !hands.held) this.end(); else if (!held) this.again();
      return true;
    }
    if (WAYS[event.key]) { this.move(WAYS[event.key], event); return true; }
    if (event.code === 'Space' || event.key === ' ') { if (!event.repeat && !this.down) this.press(event); return true; }
    if (event.key === 'Enter' && !hands.corners.one && !this.down) { if (!event.repeat) { this.press(event); this.release(event); } return true; }
    return false;
  }
}
