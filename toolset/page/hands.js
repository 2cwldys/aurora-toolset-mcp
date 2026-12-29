// What one does in the picture with the mouse: put something there, move it, turn it. It follows the mouse at once, and is written into the module when one lets it go: one step for Undo
import * as THREE from 'three';
import { Card, Model } from '../view/model.js';
import { looksTo, placed } from '../view/world.js';
import { Corners, EDGE } from './corners.js';
import { Ground, TILE } from './ground.js';
import { Heights } from './heights.js';
import { Many } from './many.js';
import { once } from './once.js';
import { HINT, Ruler } from './ruler.js';
import { MOST, Scatter } from './scatter.js';
import { $, element, lookOf, notice, quieten, read, still, tilesOf } from './small.js';

const STEP = 15; // degrees for each press of a key
const LATER = 700; // milliseconds after the last of them, until all together are one step
const FLAT = ['sound', 'trigger', 'encounter']; // they have no front
const UP = new THREE.Vector3(0, 1, 0);
const { degToRad } = THREE.MathUtils;
const round = (value) => Math.round(value * 100) / 100;
/** All that this pointer does goes to the picture until it is let go. The keys (aim.js) are no pointer */
const holds = (event) => { if (!event.keys) event.target.setPointerCapture?.(event.pointerId); };

export class Hands {
  /** does(tool, given, words): a step in the module -> whether it was done */
  constructor(middle, does) {
    Object.assign(this, { middle, does, held: null, drag: null, turned: 0, facing: 180, grid: 0, step: STEP });
    this.ghost = new THREE.Group();
    this.ghost.visible = false;
    middle.world.scene.add(this.ghost);
    this.ground = new Ground(middle.world);
    middle.framing = (tiles) => this.ground.frame(tiles);
    this.ground.news = (words) => { if (!$('name').hidden) this.says(this.mouse, words); };
    this.corners = new Corners(middle.world);
    this.ruler = new Ruler(middle.world);
    this.scatter = new Scatter(middle.world);
    this.ray = new THREE.Raycaster();
    this.many = new Many(this);
    this.heights = new Heights(this);
    const stage = $('stage');
    stage.addEventListener('pointerdown', (event) => this.down(event), true); // before the camera hears of it
    stage.addEventListener('pointermove', (event) => { this.last = event; this.over(event); }, true);
    this.watch();
    stage.addEventListener('pointerup', (event) => this.up(event), true);
    stage.addEventListener('click', (event) => { if (this.ruler.on && event.target.closest('#signs')) event.stopPropagation(); }, true); // it is a corner of the way, and nobody wants to choose what stands there
    stage.addEventListener('contextmenu', (event) => {
      if (!this.held) return;
      event.preventDefault();
      if (this.from && Math.hypot(event.clientX - this.from[0], event.clientY - this.from[1]) < 5) this.free(); // else they have turned the picture with it
    });
  }

  /** The camera flew somewhere, and the mouse lay still: then something else is below it than before, and what is in the hand goes there */
  watch() {
    const { world, news } = this.middle, before = world.onframe;
    world.onframe = (...all) => {
      before?.(...all);
      const flies = Boolean(news.flight || this.middle.steers); // by itself, or with the keys of steer.js
      if (document.documentElement.hasAttribute('data-flies') === flies) return;
      document.documentElement.toggleAttribute('data-flies', flies);
      if (!flies && this.aim?.works) this.aim.again(); else if (!flies && this.held && this.last?.target.closest('#view, #signs')) this.over(this.last);
    };
  }

  /** What Ctrl+C or Ctrl+X has taken along */
  get kept() { return this.carried ?? null; }
  set kept(one) { this.carried = one; this.keeps?.(one); }

  // ---- where the mouse is ----------------------------------------------------------------
  /** The spot on the ground below the mouse: what looks up there, so a wall gives the floor behind it only if nothing else is there */
  spot(event) {
    if (event.keys) return event.bare ? null : event.spot.clone();
    const { left, top, width, height } = $('view').getBoundingClientRect();
    const { world } = this.middle;
    if (!world.ground) return null;
    world.camera.updateMatrixWorld(); // it may stand somewhere else since the last picture was drawn, and on a slow computer that is long ago
    this.ray.setFromCamera(new THREE.Vector2(((event.clientX - left) / width) * 2 - 1, 1 - ((event.clientY - top) / height) * 2), world.camera);
    const hits = this.ray.intersectObject(world.ground, true).filter(({ face, point }) => face && !world.renderer.clippingPlanes.some((plane) => plane.distanceToPoint(point) < 0)); // what is cut off is no ground
    return (hits.find((one) => looksTo(one).y > 0.5) ?? hits[0])?.point ?? null;
  }

  /** The tile below the mouse, [from the west, from the south], or null beside the area */
  tile(event) {
    const spot = this.land(event), [wide, high] = this.size(this.middle.area);
    return spot && [[spot.x, wide], [-spot.z, high]].map(([at, most]) => Math.min(most - 1, Math.max(0, Math.floor(at / TILE))));
  }

  /** The next spot of the grid, if there is one, on the ground that is there */
  snapped(at) {
    if (!at || !this.grid) return at;
    const [x, z] = [at.x, at.z].map((value) => Math.round(value / this.grid) * this.grid), there = new THREE.Vector3(x, at.y, z);
    return there.setY(this.floor(there, at.y));
  }

  /** The same for somebody who paints: the solid rock of a cave isn't drawn, and there most new rooms begin */
  land(event) {
    const spot = this.spot(event);
    if (spot || event.keys) return spot ?? event.spot.clone();
    const [wide, high] = this.size(this.middle.area).map((side) => side * 10);
    const at = this.ray.ray.intersectPlane(new THREE.Plane(UP, 0), new THREE.Vector3());
    return at && at.x > -5 && at.x < wide + 5 && -at.z > -5 && -at.z < high + 5 ? at : null;
  }

  says(event, words) {
    const { left, top } = $('stage').getBoundingClientRect();
    $('name').hidden = false;
    $('name').textContent = words;
    this.mouse = event;
    const { offsetWidth: wide, offsetHeight: high } = $('name'), x = event.clientX - left, y = event.clientY - top;
    const beside = x + wide + 20 > $('stage').clientWidth, above = y + high + 20 > $('stage').clientHeight; // at the edge it would be cut off, so it changes to the other side of the mouse
    Object.assign($('name').style, { left: `${beside ? Math.max(0, x - wide - 24) : x}px`, top: `${above ? y - high - 28 : y}px` });
  }

  /** One line about what the mouse does now. "[,]" in it is drawn as a key, "[Enter]" too */
  hints(words) {
    this.hinted = words;
    if (this.aim?.works && this.held) words += this.corners.one || this.ruler.on ? ' With keys alone: the arrows, and [Space] is the click.' : this.held.kind === 'ground' ? ' With keys alone: the arrows, and [Space] paints, for a longer way held down.' : ' With keys alone: the arrows move it, [Enter] puts it there.';
    $('hint').replaceChildren(...words.split(/\[([^\]]+)\]/).map((part, n) => (n % 2 ? element('kbd', part) : part)));
    $('hint').hidden = false;
  }

  // ---- something new ---------------------------------------------------------------------
  /** From now on it hangs at the mouse. one: {kind, code, title} of a palette, or {key, kind, title, things} of what stands there and shall be there twice */
  async take(one) {
    this.empty();
    if (one.key.startsWith('thing:')) this.freed?.(); // it isn't what is chosen in the palette
    this.taken?.(one);
    this.held = one;
    if (one.kind === 'ground') { await this.brush(one); return; }
    if (one.kind === 'ruler') { this.ruler.take(true); this.hints(HINT); document.documentElement.dataset.held = document.documentElement.dataset.inhand = one.key; return; }
    if (one.kind in EDGE && !one.key.startsWith('thing:') || one.anew) { this.outline(one); return; }
    this.hints(one.kind === 'start' ? 'Click where players shall begin. The keys [,] and [.] turn them. Esc ends it.' : one.kind === 'wish' ? 'Click where that shall be. Esc ends it.' : `Click where ${one.title} shall ${one.kind === 'sound' ? 'be heard' : one.kind in EDGE ? 'lie' : 'stand'}.${one.kind === 'door' ? ' It goes into the nearest doorway.' : FLAT.includes(one.kind) ? '' : ` The keys [,] and [.] turn ${one.parts ? 'them' : 'it'}.`}${Scatter.can(one) ? ' With [Shift], drag to scatter many.' : ''} Esc ends it.`);
    document.documentElement.dataset.held = one.key;
    const things = one.things ?? await lookOf(one.kind, one.code).catch(() => []); // then only the ring shows where it will be
    if (this.held !== one) return;
    const models = await Promise.all(things.map(async (thing) => {
      const model = thing.card ? new Card(thing) : await Model.of(thing.model);
      placed(model.root, thing);
      if (thing.start) { model.play(thing.start); model.update(0); } // people stand as they do in the game
      return [model.root, thing];
    }));
    if (this.held !== one) return;
    const ring = this.middle.ring.clone();
    ring.position.set(0, 0.04, 0);
    ring.visible = true;
    ring.scale.setScalar(0.5);
    this.ghost.clear();
    this.ghost.add(ring, ...models.map(([root]) => root));
    this.looks = models.find(([, thing]) => thing.looks !== undefined)?.[1].looks ?? 180;
    if (one.parts || one.kind === 'set') this.looks = this.facing = 0; // all of it is turned from how it stands now
    else if (one.key.startsWith('thing:') && models.length) this.facing = Math.round(this.looks + 360) % 360; // it looks where the other one looks
    if (models.length) {
      const { x, z } = new THREE.Box3().setFromObject(this.ghost).getSize(new THREE.Vector3());
      ring.scale.setScalar(Math.max(0.42, Math.min(x, z) / 2));
    }
    this.ghost.rotation.y = degToRad(this.facing - this.looks);
    if (this.at) this.ghost.position.copy(this.at);
    this.ghost.visible = Boolean(this.at);
    document.documentElement.dataset.inhand = one.key;
  }

  /** Something for the ground: it isn't put somewhere once, one paints with it until Esc. So the left button paints, and the right one turns the picture */
  async brush(one) {
    const { ground, middle } = this;
    ground.take(one, () => this.size(middle.area), async () => new Set((await read('choices', `room in ${middle.area} for ${one.what}`)).rows.map(String)));
    const how = { building: 'Click where it shall stand. The keys [,] and [.] turn it.', remove: 'Click on what shall go.', erase: 'Click or drag over what shall go.', path: 'Drag the way it shall go.', light: 'Click on a tile, or drag over several. Its light and what moves in it stand with the settings.', look: 'Click on a tile, as often as you like. With Shift it is all between.' }[one.do] ?? 'Click or drag. With Shift it is all between.';
    this.hints(`${how} The right button turns the picture, Esc ends it.`);
    middle.world.controls.mouseButtons.RIGHT = THREE.MOUSE.ROTATE;
    document.documentElement.dataset.held = one.key;
    if (one.do === 'building') {
      const models = await Promise.all((await lookOf('ground', one.look).catch(() => [])).map(async (thing) => { // then the marked tiles have to do
        const { root } = await Model.of(thing.model);
        placed(root, thing);
        return root;
      }));
      if (this.held !== one) return;
      ground.stands(models);
      await ground.asking;
      if (this.held !== one) return;
    }
    document.documentElement.dataset.inhand = one.key;
  }

  /** A trigger or an encounter is no thing that stands somewhere: one draws where it lies */
  outline(one) {
    this.corners.take(one);
    this.click = null; // the one that ended the outline before is no half of a double click
    this.hints(this.corners.hint());
    document.documentElement.dataset.held = document.documentElement.dataset.inhand = one.key;
  }

  /** What the last click or Enter gave: why it can't be, true if all is told, or '' */
  async drawn(got) {
    if (typeof got === 'string') { if (got) notice(got, { bad: true }); else quieten(); this.hints(this.corners.hint()); return; }
    if (!got) return;
    const { held, corners } = this, step = corners.end(this.middle.area);
    if (await this.does(...step, !held.anew) && this.held === held) { if (held.anew) this.free(); else this.outline(held); } // what was refused can be mended: its corners are still there
  }

  /** The chosen one gets another outline */
  anew() {
    const one = this.chosen();
    if (one) this.take({ ...this.asked(one), what: this.middle.said(one.key), anew: true }).catch((err) => notice(err.message, { bad: true }));
  }

  like(key) {
    const thing = this.middle.things.find((one) => one.key === key);
    return thing ? [{ ...this.middle.world.models[thing.at].about, at: [0, 0, 0] }] : [];
  }

  free() {
    this.empty();
    this.freed?.();
  }

  empty() {
    this.held = null;
    this.ghost.visible = false;
    this.ghost.clear();
    this.ground.clear();
    this.corners.take(null);
    this.ruler.take(false);
    this.scatter.stop();
    this.middle.world.controls.mouseButtons.RIGHT = THREE.MOUSE.PAN;
    this.middle.world.controls.enabled = true;
    $('hint').hidden = $('name').hidden = true;
    delete document.documentElement.dataset.held;
    delete document.documentElement.dataset.inhand;
  }

  async put(at) {
    if (this.held.parts) {
      const { held, facing } = this;
      if (held.cut) this.free(); // it is there once, so it is put somewhere once
      if (await this.many.put(held, at, facing, this.middle.area) && held.cut) this.kept = null;
      return;
    }
    const { kind, code, key, title, what } = this.held;
    const [x, y] = [round(at.x), round(-at.z)];
    if (kind === 'start') { const facing = this.facing; this.free(); await this.begin(x, y, facing); return; }
    if (kind === 'set') { await this.does('store', { do: 'take', what: `${code} at ${this.middle.area} ${x}, ${y}, facing ${Math.round(this.facing + 360) % 360}` }, `${title} put there`, true); return; }
    if (kind === 'wish') { const wish = this.held; this.free(); await this.wished(wish, x, y); return; }
    const facing = ['sound', 'door', 'item'].includes(kind) ? {} : { facing: this.facing };
    if (key.startsWith('thing:')) await this.does('set_properties', { what, values: { 'Copy To': `${this.middle.area} at ${x}, ${y}`, ...(FLAT.includes(kind) ? {} : { Facing: this.facing }) } }, `Another ${title}`, true);
    else await this.does('place', { area: this.middle.area, things: [{ kind, what: code, x, y, ...facing }] }, `${title} put there`, true);
  }

  /** Players begin there from now on -> whether it was done */
  begin(x, y, facing) {
    return this.does('set_properties', { what: 'module', values: { Start: `${this.middle.area} at ${x}, ${y}, facing ${Math.round(facing + 360) % 360}` } }, `Players begin at ${x}, ${y}`);
  }

  /** Where they look now, in degrees counterclockwise from north */
  get begins() {
    const [, , , , east = 0, north = 1] = this.middle.begins ?? [];
    return THREE.MathUtils.radToDeg(Math.atan2(-east, north));
  }

  // ---- what stands there already -----------------------------------------------------------
  /** What of the chosen thing can be moved: its model, or its sign */
  chosen() {
    return this.part(this.middle.picked);
  }

  /** Somebody has fixed it in place: whether it is so, and with say what one does about it */
  fixed(key, say = false) {
    const its = this.called?.(key);
    if (its?.fixed && say) notice(`${its.title} is fixed in place. The right mouse button on it and "Let it be moved" lets it go.`, { bad: true });
    return Boolean(its?.fixed);
  }

  part(picked) {
    const { things, signs, world } = this.middle;
    const thing = things.find(({ key }) => key === picked);
    const mark = signs.find(({ key }) => key === picked);
    return thing ? { key: picked, root: world.models[thing.at].root, name: world.models[thing.at].about.name } : mark ? { key: picked, mark, name: mark.button.title } : null;
  }

  down(event) {
    this.flush();
    this.from = [event.clientX, event.clientY];
    if (event.button || !this.middle.area || !$('read').hidden || event.target.closest('#tools, #does, #fingers')) return;
    if (this.held?.kind === 'ground') {
      const spot = this.land(event);
      if (!spot) return;
      this.ground.begin(spot);
      this.middle.world.controls.enabled = false;
      holds(event);
      return;
    }
    if ((event.shiftKey || this.whole) && Scatter.can(this.held) && this.ghost.children.length) {
      const spot = this.spot(event);
      if (!spot) return;
      const { things, world } = this.middle;
      this.scatter.begin(this.ghost, this.looks, things.map((one) => world.models[one.at].root.position), spot);
      world.controls.enabled = false;
      holds(event);
      return;
    }
    if (this.held) return;
    if (event.shiftKey && event.target === $('view')) {
      this.many.begin(event);
      this.middle.world.controls.enabled = false;
      holds(event);
      return;
    }
    const under = this.many.on && (event.target === $('view') ? this.middle.thingAt(event) : this.middle.signs.find(({ button }) => button === event.target.closest('button')))?.key;
    const one = this.middle.many.includes(under) ? this.part(under) : this.chosen(); // each of them takes the others along
    const on = one?.mark ? event.target.closest('button') === one.mark.button : one && event.target === $('view') && this.middle.thingAt(event)?.key === one.key;
    if (on && this.fixed(one.key)) { this.stuck = one.key; return; } // the mouse turns the picture then, as beside it
    if (on && event.altKey) {
      if (!this.heights.begin(event, one.key)) return;
      this.middle.world.controls.enabled = false;
      holds(event);
      return;
    }
    const spot = on && this.spot(event);
    if (!spot || one.key.split('/')[1] === 'door') return; // a door stays in its doorway
    const at = one.mark ? one.mark.at : one.root.position;
    this.drag = { ...one, was: at.clone(), by: at.clone().sub(spot).setY(0), high: at.y - spot.y, moved: false, all: this.many.on ? this.many.parts() : null };
    this.middle.world.controls.enabled = false;
    holds(event);
  }

  /** How high the ground is there, or what stands for it */
  floor(at, otherwise) {
    this.ray.set(at.clone().setY(at.y + 3), UP.clone().negate());
    return this.ray.intersectObject(this.middle.world.ground, true)[0]?.point.y ?? otherwise;
  }

  over(event) {
    if (this.many.first) { this.many.drag(event); event.stopPropagation(); return; }
    if (this.heights.from) { this.heights.drag(event); event.stopPropagation(); return; }
    if (this.stuck && event.buttons && !still(event, this.from)) { this.fixed(this.stuck, true); this.stuck = null; }
    if (this.held?.kind === 'ground') {
      const spot = (!event.buttons || this.ground.first) && this.land(event);
      if (event.buttons && !this.ground.first) return; // they turn the picture
      event.stopPropagation();
      if (!spot) {
        if (!this.ground.first) { this.ground.draw([]); this.ground.at = null; }
        $('name').hidden = true;
        return;
      }
      if (this.ground.first) this.ground.drag(spot, event.shiftKey || this.whole);
      this.says(event, this.ground.over(spot));
    } else if (this.scatter.on) {
      const spot = this.spot(event);
      event.stopPropagation();
      this.ghost.visible = false;
      if (spot) this.scatter.drag(spot, (at) => this.floor(at));
      const many = this.scatter.things.length;
      this.says(event, `${this.held.title}: ${many}${many === MOST ? ', and no more in one stroke' : ''}`);
    } else if (this.held) {
      if (event.buttons) return;
      const spot = this.snapped(this.spot(event));
      event.stopPropagation();
      this.at = spot;
      if (this.ruler.on) {
        this.ruler.draw(spot);
        if (spot) this.says(event, this.ruler.words(spot)); else $('name').hidden = true;
        return;
      }
      if (this.corners.one) {
        this.corners.draw(spot);
        if (spot) this.says(event, this.corners.words(spot)); else if (event.target.closest('#view, #signs')) this.says(event, 'There is no ground');
        return;
      }
      this.ghost.visible = Boolean(spot);
      if (!spot) { if (event.target.closest('#view, #signs')) this.says(event, 'There is no ground'); return; } // it doesn't stay behind, as if a click put it there
      this.ghost.position.copy(spot);
      this.says(event, `${this.held.title}: ${spot.x.toFixed(1)}, ${(-spot.z).toFixed(1)}`);
    } else if (this.drag) {
      if (!this.drag.moved && still(event, this.from)) return;
      const spot = this.spot(event);
      if (!spot) return;
      this.drag.moved = true;
      const at = this.snapped(spot.clone().add(this.drag.by));
      at.y = this.floor(at, spot.y) + this.drag.high;
      if (this.drag.all) this.many.shift(this.drag.all, at.clone().sub(this.drag.was).setY(0));
      else if (this.drag.mark) this.drag.mark.at.copy(at); else this.drag.root.position.copy(at);
      this.middle.choose(this.drag.all ? this.middle.picked : this.drag.key);
      this.says(event, `${this.drag.all ? `${this.drag.all.length} things: ` : ''}${at.x.toFixed(1)}, ${(-at.z).toFixed(1)}`);
      event.stopPropagation();
    }
  }

  async up(event) {
    if (event.button) return;
    if (this.held?.kind === 'ground') { await this.painted(); return; }
    if (this.many.first) {
      const keys = this.many.end();
      this.middle.world.controls.enabled = true;
      if (keys) this.gathered([...new Set([...this.middle.many, ...(this.many.on || !this.chosen() ? [] : [this.middle.picked]), ...keys])]);
      return;
    }
    if (this.scatter.on) { await this.scattered(); return; }
    if (this.heights.from) { this.middle.world.controls.enabled = true; await this.heights.end(); return; }
    this.stuck = null;
    const stays = this.from && still(event, this.from);
    if (this.held) {
      const spot = stays && !event.target.closest('#tools, #does, #fingers') && this.snapped(this.spot(event));
      if (this.ruler.on) { if (spot) { this.ruler.add(spot); this.says(event, this.ruler.words(spot)); } return; }
      if (spot && this.corners.one) {
        const twice = event.timeStamp - (this.click?.at ?? -1e9) < 400 && still(event, [this.click.x, this.click.y]); // that a pointer was quick only a mouse event would say
        this.click = twice ? null : { at: event.timeStamp, x: event.clientX, y: event.clientY };
        await this.drawn(this.corners.add(spot, twice));
        return;
      }
      if (spot) await this.put(spot); // the camera hears of it, too: one that never does takes every later move for a turn
      return;
    }
    const { drag } = this;
    if (!drag) return;
    this.stop();
    if (!drag.moved) return; // it was a click, and that goes its usual way
    if (drag.all) { await this.many.moved(drag.all); return; }
    const at = drag.mark ? drag.mark.at : drag.root.position;
    const done = drag.key.split('/')[1] === 'start' ? await this.begin(round(at.x), round(-at.z), this.begins) : await this.does('set_properties', { what: this.middle.said(drag.key), values: { X: round(at.x), Y: round(-at.z) } }, `${drag.name} moved to ${round(at.x)}, ${round(-at.z)}`);
    if (!done) this.back(drag);
  }

  /** Shift was held, and the button is let go. What was no stroke but a click puts one there, as without Shift */
  async scattered() {
    const { held, middle } = this, things = this.scatter.end();
    middle.world.controls.enabled = true;
    this.ghost.visible = Boolean(this.at);
    try {
      if (!things.length && this.at) await this.put(this.at);
      else if (things.length) await this.does('place', { area: middle.area, things: things.map((one) => ({ kind: held.kind, what: held.code, ...one })) }, `${things.length} × ${held.title} scattered`);
    } finally { if (!this.scatter.on) this.scatter.stop(); }
  }

  async painted() {
    this.middle.world.controls.enabled = true;
    if (!this.ground.first) return;
    if (this.held.do === 'light') { this.pointed(tilesOf(this.middle.area, ...this.ground.pointed())); return; }
    try { await this.does(...this.ground.end(this.middle.area)); } finally { this.ground.faded(); }
  }

  stop() {
    this.drag = null;
    this.middle.world.controls.enabled = true;
    $('name').hidden = true;
  }

  back({ key, mark, root, was, all }) {
    if (all) { this.many.back(all); return; }
    if (mark) mark.at.copy(was); else root.position.copy(was);
    this.middle.choose(key);
  }

  /** by: degrees, counterclockwise as seen from above. Several presses are one step */
  turn(by) {
    if (this.held?.kind === 'ground') {
      this.ground.turn(Math.sign(by));
      return;
    }
    if (this.held) {
      this.facing = (this.facing + by + 360) % 360;
      this.ghost.rotation.y = degToRad(this.facing - this.looks);
      return;
    }
    if (this.many.on) {
      if (this.turns) this.flush();
      this.many.turn(by);
      clearTimeout(this.later);
      this.later = setTimeout(() => this.flush(), LATER);
      return;
    }
    const one = this.chosen();
    if (!one || ['door', 'sound', 'trigger', 'encounter'].includes(one.key.split('/')[1]) || this.fixed(one.key, true)) return;
    if (this.turns && this.turns.key !== one.key) this.flush();
    this.turns ??= { ...one, by: 0, quaternion: one.root?.quaternion.clone() };
    this.turns.by += by;
    one.root?.quaternion.premultiply(new THREE.Quaternion().setFromAxisAngle(UP, degToRad(by)));
    this.middle.choose(one.key);
    clearTimeout(this.later);
    this.later = setTimeout(() => this.flush(), LATER);
  }

  /** Writes what was turned by now */
  async flush() {
    clearTimeout(this.later);
    if (this.heights.parts && !this.heights.from) { await this.heights.end(); return; }
    if (this.many.turns) { await this.many.flush(); return; }
    const { turns } = this;
    this.turns = null;
    if (!turns || !(turns.by % 360)) return;
    if (turns.key.split('/')[1] === 'start') { const { at } = turns.mark; await this.begin(round(at.x), round(-at.z), this.begins + turns.by); return; }
    const about = await read('settings', turns.key);
    const now = about.tabs.flatMap(({ fields }) => fields).find(({ name, label }) => (name ?? label) === 'Facing')?.now ?? 0;
    const facing = (((now + turns.by) % 360) + 360) % 360;
    if (!await this.does('set_properties', { what: this.middle.said(turns.key), values: { Facing: facing } }, `${turns.name} turned to ${facing} degrees`) && turns.root) turns.root.quaternion.copy(turns.quaternion);
  }

  /** Whether the key was for what is in the hand or chosen */
  key(event) {
    if (event.key === 'Escape') {
      if (this.many.first) { this.many.end(); this.middle.world.controls.enabled = true; } else if (this.scatter.on) { this.scatter.stop(); this.middle.world.controls.enabled = true; } else if (this.ground.first) { this.ground.stop(); this.middle.world.controls.enabled = true; } else if (this.corners.points.length) this.outline(this.held); else if (this.held) this.free(); // half an outline goes first
      else if (this.heights.parts) { this.heights.back(); this.middle.world.controls.enabled = true; } else if (this.drag) { this.back(this.drag); this.stop(); } else if (this.many.on) this.gathered([]); else return false;
      return true;
    }
    if (this.ruler.on) { if (event.key !== 'Backspace') return false; this.ruler.back(); return true; }
    if (this.corners.one && event.key === 'Enter') { this.drawn(this.corners.enter()); return true; }
    if (this.corners.one && event.key === 'Backspace') { this.corners.back(); this.click = null; this.hints(this.corners.hint()); return true; }
    const by = { ',': this.step, '.': -this.step }[event.key];
    if (by && !this.corners.one && (this.held || this.chosen())) { this.turn(by); return true; }
    if (event.ctrlKey && event.key.toLowerCase() === 'v' && this.kept) { this.copy(this.kept); return true; }
    if (event.ctrlKey && event.key.toLowerCase() === 'a' && this.middle.area && $('read').hidden) { this.gathered([...this.middle.things, ...this.middle.signs].map(({ key }) => key).filter((key) => this.middle.shows(key)).filter((key) => key.split('/')[1] !== 'start')); return true; }
    const one = this.chosen();
    if (event.key === 'Alt') return !this.held && this.heights.of().length > 0; // it is for the mouse, and the browser would go to its menu
    if (event.altKey && ['PageUp', 'PageDown'].includes(event.key) && one && !this.held) { this.heights.press(event.key === 'PageUp' ? 1 : -1); return true; }
    if (!one || one.key.split('/')[1] === 'start') return false; // nobody takes it away or has it twice
    if (event.key === 'Delete') { this.away(); return true; }
    const held = event.ctrlKey && event.key.toLowerCase();
    if (held === 'c' && this.many.on) { this.many.asked().then((all) => { this.kept = all; if (all) notice(`${all.title}: Ctrl+V puts all of them somewhere once more, also in another area`); }).catch((err) => notice(err.message, { bad: true })); return true; }
    if (held === 'c') { this.kept = this.asked(one); notice(`${one.name}: Ctrl+V puts another one like it somewhere, also in another area`); return true; }
    if (held === 'x') { this.cut(one).catch((err) => notice(err.message, { bad: true })); return true; }
    if (held === 'd') { this.copy(); return true; }
    return false;
  }

  /** A door stays in its doorway, and opens to the other side then */
  async around() {
    const one = this.chosen();
    if (one) await this.does('set_properties', { what: this.middle.said(one.key), values: { Facing: (await this.many.facing(one.key) + 180) % 360 } }, `${one.name} turned around`);
  }

  away = once(() => {
    if (this.many.on) return this.many.away();
    const one = this.chosen();
    return one && !this.fixed(one.key, true) && this.does('set_properties', { what: this.middle.said(one.key), values: { Remove: true } }, `${one.name} taken away`);
  });

  /** It stays where it is until Ctrl+V has put it somewhere else: so nothing is lost if somebody changes their mind */
  async cut(one) {
    if (!this.many.on && this.fixed(one.key, true)) return;
    const all = this.many.on ? await this.many.asked() : { ...this.asked(one), key: 'thing:many', kind: 'many', parts: [{ ...this.asked(one), off: new THREE.Vector3(), facing: await this.many.facing(one.key) }] };
    if (!all) return;
    if (all.parts.some(({ kind }) => kind === 'door')) { notice('A door stays in its doorway. It can be taken away with Delete.', { bad: true }); return; }
    this.kept = { ...all, cut: true };
    notice(`${all.title}: Ctrl+V moves ${all.parts.length > 1 ? 'all of them' : 'it'} to where you click, also into another area`, { long: 7000 });
  }

  /** What take() wants to know of a thing that stands there. Its look is kept with it, for in another area nobody could ask for that. what: found by its tag and its spot, because its number is that of
      another one as soon as something before it is taken away */
  asked(one) {
    const { x, z } = one.root?.position ?? one.mark.at;
    const { tag, title } = this.called?.(one.key) ?? {};
    const area = this.middle.said(one.key).split(' > ')[0];
    return { key: one.key, kind: one.key.split('/')[1], title: one.name, things: this.like(one.key), what: tag || title ? `${area} > ${tag || title} at ${round(x)}, ${round(-z)}` : this.middle.said(one.key) };
  }

  copy(one = this.many.on ? null : this.chosen() && this.asked(this.chosen())) {
    if (!one && this.many.on) { this.many.asked().then((all) => all && this.take(all)).catch((err) => notice(err.message, { bad: true })); return; }
    if (one && one.kind !== 'door') this.take(one).catch((err) => notice(err.message, { bad: true }));
  }

  /** The row of buttons for what is chosen */
  buttons() {
    const row = $('does');
    for (const [name, words, title, run] of [['left', 'Turn left', ',', () => this.turn(this.step)], ['right', 'Turn right', '.', () => this.turn(-this.step)], ['higher', 'Higher', 'Alt and drag, or Alt+Page Up', () => this.heights.press(1)], ['lower', 'Lower', 'Alt and drag, or Alt+Page Down', () => this.heights.press(-1)], ['copy', 'Copy', 'Ctrl+D', () => this.copy()], ['anew', 'Draw it anew', 'its corners', () => this.anew()], ['around', 'Turn around', 'its other side comes to the front', () => this.around().catch((err) => notice(err.message, { bad: true }))], ['away', 'Take away', 'Delete', () => this.away()]]) {
      const button = document.createElement('button');
      Object.assign(button, { type: 'button', textContent: words, title: `${words} (${title})` });
      button.dataset.does = name;
      button.addEventListener('click', run);
      row.append(button);
    }
  }
}
