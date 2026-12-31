// Somebody plays the module right here, while it is being built: they walk about in the area with the keys or a click, open doors and chests, talk, buy, and go on to the next area. What is changed meanwhile, by hand or
// by an agent, is there at once, and they stand where they stood. The ground comes from the walk maps of the tiles (aurora_mcp/ways.py), and what comes of each deed from the engine, which plays the scripts and
// the talks (libraries/gamescripts/playthrough.py). Nothing of it is written into the module, and "Stop" puts all of it back as it was
import * as THREE from 'three';
import { Model } from '../view/model.js';
import { spot } from '../view/world.js';
import { Comrades } from './comrades.js';
import { Fights } from './fights.js';
import { Floor, inside } from './floor.js';
import { Hunters } from './hunters.js';
import { timeOf } from '../view/earshot.js';
import { Passing } from './passing.js';
import { Rounds } from './rounds.js';
import { $, KINDS, element, lookOf, notice, read, thingsOf } from './small.js';
import { happened, question } from './try.js';

const EYES = 1.5; // meters over the ground: what the camera looks at
const RUNS = 4, WALKS = 1.7; // meters in a second, as in creaturespeed.2da of the game
const REACH = 3.2; // so near one stands to use something
const TURNS = 9; // how quickly they turn to where they go, and the camera follows a little
const [FAR, DOWN] = [7.5, 27]; // the camera at first: meters behind them, degrees down
const AFTER = [['Walk', 'W A S D, or a click on the ground'], ['Use what is near, or attack an enemy', 'E, or a click on it'], ['Walk slowly', 'Shift'], ['Freeze the world, or let it go on', 'F'], ['Say something to your agent', 'T'], ['Look around', 'Drag, or Q and Z. The wheel comes closer']];
const WAYS = { KeyW: [1, 0], ArrowUp: [1, 0], KeyS: [-1, 0], ArrowDown: [-1, 0], KeyA: [0, -1], ArrowLeft: [0, -1], KeyD: [0, 1], ArrowRight: [0, 1] };
const SIGNS = ['waypoint', 'sound', 'trigger', 'encounter', 'store', 'start']; // what players don't see
const DOES = { creature: 'Talk to', door: 'Open', placeable: 'Use', item: 'Take' };
const OPENS = { true: ['opening1', 'close2open', 'opened1', 'open'], false: ['closing1', 'open2close', 'closed', 'close'] };
const CLOSE = 1.2; // meters: nearer to them the camera doesn't come
const HOLDS = 1.3; // so long the camera stays close after something was between, or it would sway under each beam
const SIDE = 1.05; // in a fight one looks from so far beside them, in radians
const SLOW = 4; // seconds at most before a script that leads them away does so, or they would stand there and couldn't do anything
const ICE = 'The world is frozen. F lets it go on.';
const LINES = 7; // so many of what has happened last stand in the picture

const quicker = (now, to, share) => now + Math.atan2(Math.sin(to - now), Math.cos(to - now)) * share; // the short way around

export class Play {
  /** go(area): shows that area. start(): where players begin, [area, x, y, z, east, north] */
  constructor(middle, { go, start, wrong }) {
    Object.assign(this, { middle, go, start, wrong, on: false, held: new Map(), came: new Map(), known: new Map(), sound: false, row: Promise.resolve(), wait: new Set(), how: 'calm' });
    this.box = element('section', undefined, { id: 'game', hidden: true });
    this.box.setAttribute('aria-label', 'You play');
    this.fights = new Fights(this);
    this.comrades = new Comrades(this, [WALKS, RUNS]);
    this.hunters = new Hunters(this);
    $('stage').append(this.box);
    addEventListener('keyup', (event) => { this.slow = event.shiftKey; this.held.delete(event.code); });
    addEventListener('blur', () => this.held.clear());
    addEventListener('hearing', () => { if (this.on) { this.sound ||= middle.ears.ear.on; this.draw(); } }); // it began or ended. Whoever looks at something else for a moment still wants to hear the game afterwards
    this.box.addEventListener('pointerdown', () => { this.tabs = false; }); // with a mouse in the hand the arrows walk, whatever was clicked last
    $('hears').addEventListener('click', () => { if (this.on) this.sound = !this.sound; });
    $('view').addEventListener('pointerdown', () => { this.drags = true; }); // while they turn the picture themselves the camera doesn't turn it back
    for (const over of ['pointerup', 'pointercancel']) addEventListener(over, () => { this.drags = false; });
    $('view').addEventListener('wheel', () => { if (this.on) requestAnimationFrame(() => { if (!this.near) this.far = this.away(); }); }, { passive: true });
    $('plays').addEventListener('click', () => (this.on ? this.stop() : this.begin()).catch(wrong));
    const { world } = middle, frame = world.onframe, drawn = middle.drawn;
    let last = performance.now();
    world.onframe = (...all) => {
      const now = performance.now(), passed = Math.min(1, (now - last) / 1000);
      last = now;
      if (this.on) this.frame(passed);
      frame?.(...all);
    };
    middle.drawn = () => { const before = drawn?.(); if (this.on) this.again().catch(wrong); return before; };
    middle.plays = (event, thing) => this.on && this.here && this.click(event, thing);
  }

  /** From where players begin, if this is that area. Else from the middle of the picture */
  async begin() {
    const { middle } = this, { world } = middle, { camera, controls } = world;
    if (this.on || !middle.area) return;
    $('plays').disabled = true;
    try {
      await this.over?.catch(() => {}); // the picture of the last game goes first, or it would lead the camera away from this one
      const [[body], floor, { rows }] = await Promise.all([thingsOf('player:'), this.floorOf(middle.area), read('choices', 'options')]);
      const [area, x, y, , east = 0, north = 1] = this.start() ?? [], here = area === middle.area;
      const at = floor.near(...(here ? [x, y] : [controls.target.x, -controls.target.z]));
      if (!at) { notice('Nobody can stand in this area, so nobody can walk there.', { bad: true }); return; }
      this.body = await Model.of(body.model);
      this.before = { light: middle.light, hidden: middle.hidden, fov: camera.fov, close: camera.near, zoom: controls.zoomToCursor, pan: controls.enablePan, least: controls.minDistance, most: controls.maxDistance, eye: camera.position.clone(), target: controls.target.clone() };
      this.before.hears = middle.ears.ear.on;
      this.sound ||= middle.ears.ear.on;
      middle.walks = true;
      Object.assign(this, { on: true, area: middle.area, floor, id: Math.random().toString(36).slice(2, 10), deeds: [], told: 0, answers: {}, now: null, log: [], behind: [], open: '', front: false, seen: new Set(), known: new Map(), far: FAR, near: 0, way: null, heads: null, acts: false, down: false, wins: true, still: false, unseen: false, spots: new Map(), was: 'calm', froze: at, how: rows.find(({ name }) => name === 'play')?.now ?? 'calm' });
      this.comrades = new Comrades(this, [WALKS, RUNS]);
      this.hunters = new Hunters(this);
      this.passing = new Passing(this, this.box);
      this.rounds = new Rounds({ model: (key) => this.modelOf(`${this.area}/${key}`), opens: (door, who) => this.deed('opens', `${this.area}/${door}`, `${this.area}/${who}`) });
      this.homes = this.placed();
      this.rounds.begin(this.area, floor);
      world.scene.add(this.body.root);
      this.hides();
      middle.choose('');
      middle.lit('day');
      document.documentElement.dataset.plays = 'on';
      this.stand(at, Math.atan2(north, east));
      this.draw();
      if (this.sound && !middle.ears.ear.on) await this.listens(true).catch(this.wrong); // a game without its sounds is still a game
      await this.deed('begins', this.area, ...this.at.map((one) => Math.round(one * 100) / 100), Math.round(THREE.MathUtils.radToDeg(this.turn)));
    } finally {
      $('plays').disabled = false;
      $('plays').setAttribute('aria-pressed', this.on);
      $('plays').textContent = this.on ? 'Stop' : 'Play';
    }
  }

  /** All of it is as it was before. draws: false if another module is there by now */
  async stop(draws = true) {
    const { middle, before } = this, { world } = middle;
    if (!this.on) return;
    this.on = middle.walks = false;
    for (const one of this.wait) clearTimeout(one.timer);
    this.wait.clear();
    world.moving = true;
    this.lasts?.();
    this.passing.over();
    this.fights.bodies.clear();
    for (const one of [this.body, ...this.came.values()]) one?.gone?.();
    this.came.clear();
    this.held.clear();
    delete document.documentElement.dataset.plays;
    this.box.hidden = true;
    $('plays').setAttribute('aria-pressed', false);
    $('plays').textContent = 'Play';
    if (!before.hears) middle.ears.off();
    middle.hidden = before.hidden;
    Object.assign(world.camera, { fov: before.fov, near: before.close });
    world.camera.updateProjectionMatrix();
    Object.assign(world.controls, { zoomToCursor: before.zoom, enablePan: before.pan, minDistance: before.least, maxDistance: before.most });
    middle.lit(before.light);
    middle.scene = ''; // doors were opened, and somebody was led away: it is drawn anew
    if (!draws || !middle.key) return;
    this.over = (async () => {
      await middle.show(middle.key);
      if (middle.area === this.area) { world.camera.position.copy(before.eye); world.controls.target.copy(before.target); } else middle.home();
    })();
    await this.over;
  }

  async floorOf(area) {
    return new Floor(await read('choices', `floor of ${area}`));
  }

  /** Whether the picture shows the area in which they are */
  get here() {
    return this.middle.area === this.area && $('read').hidden;
  }

  hides() {
    const { middle } = this;
    middle.hidden = new Set([...middle.hidden, ...SIGNS]);
    middle.laid();
    this.lens();
  }

  /** The lens of whoever plays. A new scene, such as after an agent has built something, comes with the one for a whole area, and that pushes the camera far away */
  lens() {
    const { camera, controls } = this.middle.world;
    if (controls.minDistance === CLOSE) return;
    if (this.stood) camera.position.sub(controls.target).setLength(this.stood).add(controls.target);
    Object.assign(controls, { zoomToCursor: false, enablePan: false, minDistance: CLOSE, maxDistance: 40 });
    camera.fov = 50;
    camera.updateProjectionMatrix();
  }

  /** They stand there now, and the camera behind them */
  stand([x, y, z], turn = this.turn) {
    const { camera, controls } = this.middle.world;
    Object.assign(this, { at: [x, y, z], turn, way: null, after: null, high: z, inside: this.within([x, y]) });
    const tilt = THREE.MathUtils.degToRad(DOWN);
    controls.target.copy(spot(x, y, z + EYES));
    camera.position.copy(controls.target).add(spot(-Math.cos(turn) * Math.cos(tilt), -Math.sin(turn) * Math.cos(tilt), Math.sin(tilt)).multiplyScalar(this.far));
    this.middle.news.flight = null;
    this.put();
    this.tellsWhere();
  }

  /** For whoever looks at the page and not at the picture, such as a test */
  tellsWhere() {
    this.box.dataset.at = this.at.slice(0, 2).map((one) => one.toFixed(1)).join(' ');
  }

  put() {
    const { root } = this.body, [x, y] = this.at;
    root.position.copy(spot(x, y, this.high));
    root.rotation.set(0, this.turn - Math.PI / 2, 0);
    root.updateMatrixWorld(true);
  }

  away() {
    const { camera, controls } = this.middle.world;
    return camera.position.distanceTo(controls.target);
  }

  // ---- walking ---------------------------------------------------------------------------------------------------
  frame(passed) {
    this.body.root.visible = this.here;
    this.box.classList.toggle('away', !this.here);
    for (const { root } of this.came.values()) root.visible = this.here && !root.userData.gone;
    this.middle.world.moving = !this.here || !this.still; // frozen is only the game, not what else they look at meanwhile
    if (!this.here) return;
    const still = this.how === 'frozen' && !this.busy; // a blow that is falling falls
    if (still !== this.still) this.stills(still);
    const from = [...this.at];
    for (let left = passed; left > 0; left -= 0.05) this.step(Math.min(left, 0.05)); // a slow computer shows few pictures, and nobody shall go through a wall between two of them
    const far = Math.hypot(this.at[0] - from[0], this.at[1] - from[1]);
    const goes = far / Math.max(passed, 0.001) >= 0.2;
    if (goes || !this.acts) this.moves(goes ? this.slow ? 'walk' : 'run' : 'pause1');
    this.high += (this.at[2] - this.high) * Math.min(1, passed * 12); // stairs are a slope for whoever looks
    this.put();
    this.body.update(passed);
    if (!still) this.lives(passed); else for (const one of this.came.values()) if (!one.posed) { one.update(0.5); one.posed = true; } // or whoever has just come would stand there with stretched arms
    this.follows(from, passed);
    if (far) { if (!still) this.meets(); this.tellsWhere(); }
    this.nearest();
  }

  /** What all others do meanwhile */
  lives(passed) {
    for (const one of this.came.values()) { one.update(passed); one.posed = true; }
    this.rounds.frame(passed, { night: timeOf(this.middle.light) === 'night', you: this.at, talks: this.heads?.key.slice(this.area.length + 1), along: (key) => this.comrades.all.has(`${this.area}/${key}`) || this.hunters.has(`${this.area}/${key}`) });
    this.comrades.frame(passed);
    if (this.how === 'as in the game') this.hunters.frame(passed);
  }

  /** Nobody and nothing moves any more, and what a script has put off waits with it. Or all of it goes on from there */
  stills(still) {
    const now = performance.now();
    this.still = still;
    this.middle.world.moving = !still;
    for (const one of this.wait) if (still) { clearTimeout(one.timer); one.left = Math.max(0, one.till - now); } else this.starts(one);
    if (still) return;
    this.comrades.finds(); // the player may have gone anywhere meanwhile
    this.meets(); // and may stand on something that knows of it only now
  }

  /** how: 'frozen', 'calm', or 'as in the game', where enemies come at the player. As aurora_mcp/settings.py has it under "play" */
  goesOn(how) {
    if (!this.on || this.how === how) return;
    const ice = this.how === 'frozen';
    if (how === 'calm') this.hunters.anew();
    if (how === 'frozen') Object.assign(this, { was: this.how, froze: this.at });
    this.how = how;
    if (how === 'frozen' && this.here && !this.busy && !this.still) this.stills(true); // at once: until the next picture was through everybody had moved on by it, on a slow computer a tenth of a second
    if (ice && Math.hypot(this.at[0] - this.froze[0], this.at[1] - this.froze[1]) > REACH * 2) this.leaves(); // nobody talks across the whole hall
    this.draw();
    if (this.front) this.held.clear();
  }

  freezes() { this.goesOn(this.how === 'frozen' ? this.was ?? 'calm' : 'frozen'); }

  /** What they did in a fight is over */
  rests() {
    this.acts = false;
    this.does = '';
  }

  /** which: as the models of people call it. Animals have a c before it */
  moves(which, once = false) {
    const name = [which, `c${which}`].find((one) => this.body.moves.some((move) => move.name === one));
    if (name && (once || this.does !== name)) this.body.play(name, once);
    this.does = name;
  }

  step(passed) {
    if (this.busy) return;
    const [on, aside] = [...this.held.values()].reduce((all, one) => [all[0] + one[0], all[1] + one[1]], [0, 0]);
    let way = null, left = Infinity;
    if (on || aside) {
      this.way = this.after = null;
      const { camera, controls } = this.middle.world, look = Math.atan2(-(controls.target.z - camera.position.z), controls.target.x - camera.position.x);
      way = look + Math.atan2(-aside, on);
    } else if (this.way?.length) {
      const [x, y] = this.way[0];
      left = Math.hypot(x - this.at[0], y - this.at[1]);
      if (left < 0.12) { this.way.shift(); if (!this.way.length) this.arrives(); return; }
      way = Math.atan2(y - this.at[1], x - this.at[0]);
    }
    if (way === null) return;
    this.turn = quicker(this.turn, way, Math.min(1, passed * TURNS));
    const far = Math.min(left, passed * (this.slow ? WALKS : RUNS)), had = this.at;
    this.at = this.floor.go(this.at, [Math.cos(way) * far, Math.sin(way) * far]);
    if (this.way && Math.hypot(this.at[0] - had[0], this.at[1] - had[1]) < far * 0.2) this.arrives(); // somebody stands in the way
  }

  arrives() {
    const { after } = this;
    this.way = this.after = null;
    after?.();
  }

  /** The camera goes along, comes a little behind them, and nearer if a wall is between */
  follows([x, y], passed) {
    const { camera, controls, ground, ray } = this.middle.world;
    const target = spot(this.at[0], this.at[1], this.high + EYES), moved = target.clone().sub(controls.target);
    controls.target.copy(target);
    camera.position.add(moved);
    this.lens();
    const from = new THREE.Spherical().setFromVector3(camera.position.clone().sub(target)), far = Math.hypot(this.at[0] - x, this.at[1] - y);
    const spin = (this.spin ?? 0) * passed * 1.9;
    if (spin) from.theta += spin; else if (this.acts && !this.drags) { // from behind one would hide the other
      const back = this.turn - Math.PI / 2 - from.theta, [aside] = [-SIDE, SIDE].map((one) => Math.atan2(Math.sin(back + one), Math.cos(back + one))).sort((a, b) => Math.abs(a) - Math.abs(b));
      from.theta += aside * Math.min(1, passed * 2.5);
    } else if (far && !this.drags) { const aside = Math.sin(this.turn + Math.PI / 2 - from.theta + Math.PI); from.theta += aside * Math.min(1, passed) * 0.9; }
    this.holds = (this.holds ?? 0) - passed;
    if (ground) { // with each picture, for while the camera turns something new comes between them
      const near = this.between(target, from);
      if (near && (!this.near || near < this.near + 0.5)) Object.assign(this, { near: Math.min(near, this.near || near), holds: HOLDS }); else if (this.holds <= 0) this.near = near;
    }
    const goal = this.near || this.far;
    if (this.near || from.radius < this.far - 0.05) from.radius += (goal - from.radius) * Math.min(1, passed * (goal < from.radius ? 6 : 3));
    this.stood = from.radius;
    camera.position.setFromSpherical(from).add(target);
    camera.near = Math.max(0.15, from.radius * 0.45, this.near && from.radius - this.near); // a beam or a branch right before the eye would fill the picture, so what is that close isn't drawn. Nor is what stands between, until the camera has come past it
    camera.updateProjectionMatrix();
  }

  /** How close to them the camera has to come so that nothing hides them: 0 if nothing does. Tiles and what somebody has put there count, people don't: they go on again */
  between(target, from) {
    const { ground, ray, models } = this.middle.world, all = this.middle.things.filter(({ key }) => /\/(placeable|door)\//.test(key)).map(({ at }) => models[at]?.root).filter((root) => root?.visible);
    const eye = target.clone().add(new THREE.Vector3().setFromSpherical(new THREE.Spherical(this.far, from.phi, from.theta))); // from the eye to them, for a wall that one sees from behind isn't drawn
    const back = eye.clone().sub(target).normalize(), solid = ({ object, face }) => face && object.visible && object.material.opacity > 0.4 && object.material.blending !== THREE.AdditiveBlending;
    const near = [0, 0.6].map((low) => { // their head, and their body: under a beam one would see only the head
      const to = target.clone().setY(target.y - low), way = to.clone().sub(eye);
      ray.set(eye, way.clone().normalize());
      ray.far = way.length() - 0.4;
      const hit = ray.intersectObjects([ground, ...all], true).filter(solid).at(-1);
      return hit ? Math.max(1.4, hit.point.sub(target).dot(back) - 0.35) : Infinity;
    });
    ray.far = Infinity;
    return Math.min(...near) === Infinity ? 0 : Math.min(...near);
  }

  // ---- who has walked away ---------------------------------------------------------------------------------------
  /** {key: "x,y"} of whoever stands in the picture, as it was drawn just now */
  placed() {
    return new Map(this.middle.things.map(({ key }) => [key.slice(6), String(this.placeOf(key.slice(6)))]));
  }

  /** Somebody walks by themselves, and the engine doesn't know of it: from now on they are there. told: where the engine has them */
  walked(key, at, turn) {
    this.spots.set(key, { at: [at[0], at[1]], turn, home: this.homes?.get(key), told: String(this.now?.things?.[key]?.at ?? '') });
  }

  /** They had come along with the player, or run after them, and go on by themselves from where they are */
  frees(key, at) {
    const body = this.came.get(key);
    if (key.startsWith(`${this.area}/`)) {
      this.floor.free.delete(key.slice(this.area.length + 1));
      this.rounds.moved(this.area, key.slice(this.area.length + 1), at, true);
    }
    if (!body || body.dead || (this.busy && body.fights)) return; // a fight ends first, see Fights
    if (this.heads?.key === key) this.heads = null; // whoever stands there now talks on
    if (body.stood) { this.fights.leaves(key); return; }
    const rests = ['pause1', 'cpause1'].find((name) => body.moves.some((move) => move.name === name));
    if (rests) body.play(rests);
  }

  /** The picture was drawn anew, and all of them stand where the module has them. Whoever has walked away is still there, unless somebody has put them somewhere else */
  returns() {
    this.homes = this.placed();
    for (const [key, { at: [x, y], turn, home }] of this.spots) {
      const model = this.homes.has(key) && this.modelOf(key);
      if (!model) continue;
      if (home !== this.homes.get(key)) { this.spots.delete(key); this.rounds.placed.delete(key); this.hunters.puts(key, this.placeOf(key)); continue; }
      model.root.position.copy(spot(x, y, this.floor.up(x, y) ?? model.root.position.y));
      model.root.rotation.set(0, turn, 0);
      model.root.updateMatrixWorld(true);
    }
  }

  // ---- what is around them ---------------------------------------------------------------------------------------
  /** The triggers in which a spot lies */
  within([x, y]) {
    return new Set(this.middle.marks.filter(({ kind, round }) => round && ['trigger', 'encounter'].includes(kind) && inside([x, y], round)).map(({ kind, n }) => `${this.area}/${kind}/${n}`));
  }

  meets() {
    const now = this.within(this.at), before = this.inside ?? new Set();
    this.inside = now;
    for (const key of before) if (!now.has(key) && key.includes('/trigger/')) this.deed('leaves', key, ...this.at);
    for (const key of now) if (!before.has(key)) this.deed('steps', key, ...this.at);
  }

  /** [key, its kind, its name, how far] of all in this area that can be used */
  usable() {
    const { models } = this.middle.world, all = [];
    for (const { key, at } of this.middle.things) {
      const its = key.slice(6), kind = its.split('/')[1], model = models[at];
      if (!(kind in DOES) || !this.floor.uses.has(`${kind}/${its.split('/')[2]}`) || !model || model.root.userData.gone) continue;
      all.push([its, kind, model.about.name ?? '', this.floor.from(its.slice(this.area.length + 1), this.at) ?? Math.hypot(model.root.position.x - this.at[0], -model.root.position.z - this.at[1])]);
    }
    for (const [key, model] of this.came) if (!model.root.userData.gone && model.kind in DOES && (model.dead ? this.left(key) : !model.fights)) all.push([key, model.kind, model.name, Math.hypot(model.root.position.x - this.at[0], -model.root.position.z - this.at[1])]);
    return all;
  }

  /** The same of what they can use from where they stand, what lies before them first */
  around() {
    const all = this.usable();
    const ahead = ([key]) => { const [x, y] = this.placeOf(key) ?? this.at; return Math.cos(Math.atan2(y - this.at[1], x - this.at[0]) - this.turn); };
    return all.filter((one) => one[3] < REACH && (one[3] < 0.8 || ahead(one) > -0.2)).sort((a, b) => a[3] - ahead(a) - b[3] + ahead(b)); // what lies behind them isn't meant
  }

  nearest() {
    const [one] = this.busy || this.how === 'frozen' || this.now?.talk || this.now?.holds || this.now?.shop ? [] : this.around(), said = one ?? null;
    if (said?.[0] === this.close?.[0] && Boolean(said) === !this.use.hidden) return;
    this.close = said;
    this.use.hidden = !said;
    if (said && this.foe(said[0])) this.fights.fetches(said[0]);
    if (said) this.use.replaceChildren(element('kbd', 'E'), ` ${this.called(said)}`);
  }

  /** Whoever fights does nothing else until it is over, or lies there */
  get busy() { return this.acts || this.down || this.strikes; }

  /** Whether one attacks them, and whether there is something left to take from a dead one */
  foe(key) { return Boolean(this.now?.foes?.includes(key)); }
  left(key) { return Boolean(this.now?.left?.includes(key)); }

  called([key, kind, name]) {
    const leads = this.floor.leads[key.slice(this.area.length + 1)];
    return `${this.left(key) ? 'Search' : this.foe(key) ? 'Attack' : DOES[kind]} ${name || KINDS[kind][0].toLowerCase()}${leads ? ` to ${leads}` : ''}`;
  }

  /** They go to it and use it */
  uses(key) {
    const place = this.placeOf(key);
    if (!place || this.busy) return;
    if (this.how === 'frozen') { this.walks(place, null, key); return; } // one can go there and look
    if (this.foe(key)) this.fights.fetches(key);
    const does = () => { this.turn = Math.atan2(place[1] - this.at[1], place[0] - this.at[0]); if (this.foe(key)) this.attacks(key, place); else this.deed('uses', key, ...this.at); };
    const far = (this.floor.from(key.slice(this.area.length + 1), this.at) ?? Math.hypot(place[0] - this.at[0], place[1] - this.at[1]));
    if (far < REACH * 0.7) { does(); return; }
    this.walks(place, key.slice(this.area.length + 1) in this.floor.walks ? () => this.uses(key) : does, key); // whoever walks about has gone on meanwhile
  }

  /** How it ends goes along, for whoever loses from now on has still won what they have won. place: where the other one stands by now. theirs: they have begun it */
  attacks(key, place, theirs = false) {
    if (this.how === 'frozen') { this.says(ICE, 'no'); return; } // they were on their way there when it froze
    this.strikes = true;
    this.way = this.after = null;
    this.deed('fights', key, ...this.at, this.wins, ...place, ...(theirs ? [true] : [])).finally(() => { this.strikes = false; });
  }

  /** Whoever stands in the picture for "hall/creature/3" */
  modelOf(key) {
    return this.middle.world.models[this.middle.things.find((one) => one.key === `thing:${key}`)?.at];
  }

  placeOf(key) {
    const root = this.came.get(key)?.root ?? this.middle.world.models[this.middle.things.find((one) => one.key === `thing:${key}`)?.at]?.root;
    return root && [root.position.x, -root.position.z];
  }

  /** On the shortest way over the ground. near: something stands there, and next to it is enough */
  walks(place, after = null, near = '') {
    const way = this.floor.way(this.at, place, near ? near.slice(this.area.length + 1) : '');
    if (!way) { this.says('No way leads there.', 'no'); return; }
    Object.assign(this, { way, after });
  }

  click(event, thing) {
    if (event.ctrlKey || event.shiftKey) return false; // that chooses, also while one plays
    const world = this.middle.world, view = $('view');
    if ((this.now?.talk && this.front) || this.busy) return true; // first one answers
    if (thing && this.floor.uses.has(thing.key.slice(7 + this.area.length))) { this.uses(thing.key.slice(6)); return true; }
    const hit = world.under((event.offsetX / view.clientWidth) * 2 - 1, 1 - (event.offsetY / view.clientHeight) * 2, [...this.came.values()].map(({ root }) => root));
    const [met] = [...this.came].find(([, { root }]) => root === hit?.other) ?? [];
    if (met && this.usable().some(([key]) => key === met)) this.uses(met); else if (hit) this.walks([hit.at.x, -hit.at.z]);
    return true;
  }

  key(event) {
    if (!this.on || !this.here || event.ctrlKey || event.altKey || event.metaKey) return false;
    const { code, key } = event, talk = this.now?.talk, { front } = this;
    this.slow = event.shiftKey;
    if (key === 'Tab') this.tabs = true;
    if (event.repeat && !(code in WAYS)) return ['KeyE', 'KeyF', 'KeyQ', 'KeyZ', 'Escape'].includes(code) || /^Digit[1-9]$/.test(code); // a key that is held a little too long isn't a second answer, and it stays with the game
    if (/^Digit[1-9]$/.test(code) || /^[1-9]$/.test(key)) { const button = this.box.querySelectorAll('.speaks .answers button')[(/\d/.exec(code)?.[0] ?? key) - 1]; button?.click(); return Boolean(button); }
    if (key === 'Escape') { if (front) this.leaves(); else if (this.open) { this.open = ''; this.draw(); } else return false; return true; }
    if (code in WAYS) {
      if (/^Arrow/.test(code) && event.target.closest?.(this.tabs ? '#left, #right, #kit, #game' : '#left, #right, #kit')) return false; // there they go through the rows
      if (front && event.repeat) return true; // it was held already when the window came
      if (front) this.leaves();
      this.held.set(code, WAYS[code]);
      return true;
    }
    if (code === 'KeyT') { this.held.clear(); return false; } // to the line below the picture. They stand still meanwhile
    if (code === 'KeyF') { this.freezes(); return true; }
    if (code === 'KeyE' && this.how === 'frozen' && !front) { this.says(ICE, 'no'); return true; }
    if (code === 'KeyE') { if (talk) { this.box.querySelector('.speaks .answers button')?.click(); } else { this.nearest(); if (this.close) this.uses(this.close[0]); } return true; } // what was drawn anew just now knows it only with the next picture
    if (code === 'KeyQ' || code === 'KeyZ') { this.spin = code === 'KeyQ' ? 1 : -1; addEventListener('keyup', () => { this.spin = 0; }, { once: true }); return true; }
    return false;
  }

  // ---- what comes of it ------------------------------------------------------------------------------------------
  /** One after the other, as they were done */
  deed(...what) {
    if (this.how === 'frozen' && what[0] !== 'begins' && !this.busy) { this.says(ICE, 'no'); return Promise.resolve(); }
    if (what[0] !== 'waits') this.passing.does();
    this.deeds.push(what.map((one) => (typeof one === 'number' ? Math.round(one * 100) / 100 : one)));
    this.row = this.row.then(() => this.tell()).catch((err) => { if (this.on) this.wrong(err); });
    return this.row;
  }

  async tell(anew = false) {
    if (!this.on) return;
    let known = 0; // so many deeds were told of before the engine was started anew
    while (anew || this.told < this.deeds.length) {
      anew = false;
      const id = this.id, old = this.told < known, some = this.deeds.slice(this.told, Math.min(this.told + 40, old ? known : Infinity));
      const said = await read('choices', `play ${JSON.stringify({ id, at: this.told, deeds: some, ...(Object.keys(this.answers).length ? { 'what if': this.answers } : {}) })}`);
      if (!this.on || id !== this.id) return;
      if (said.lost !== undefined) { known = Math.max(known, this.told); this.told = said.lost; continue; } // the engine was started anew meanwhile, and hears all of it once more
      this.told += some.length;
      await this.shows(old ? { ...said, lines: [], sounds: [], changes: [], veils: [], wrong: '', went: null, fight: null, anew: true } : Passing.since(said, some)); // and what a player has read and heard once isn't told again
    }
  }

  /** What the engine says of it: lines, doors, people who come and go, another place */
  async shows(said) {
    const { lines = [], changes = [], wrong } = said, { front } = this;
    this.now = said;
    if (said.anew) this.settle(said);
    const at = (seconds, run) => this.later(seconds, run), { id } = this;
    if (said.fight) this.fights.shows(said.fight).catch(this.wrong);
    this.fights.looks();
    for (const [seconds, words, kind] of lines) at(seconds, () => this.says(words, kind));
    if (wrong) this.says(wrong, 'wrong');
    for (const [seconds, key, what] of changes) at(seconds, () => this.become(key, what));
    this.comrades.shows(said.along);
    const from = this.area, hears = (here) => { for (const [seconds, key, place, area] of said.sounds ?? []) if ((!area || area === from) === here) at(seconds, () => { if (!area || area === this.area) this.heard(key, place); }); }; // whoever has gone on by then hears nothing of it
    hears(true);
    this.travels = typeof said.went === 'number' && said.area !== from;
    this.passing.shows(said.veils);
    const first = said.fight && (said.fight.won === false || said.talk) ? (said.fight.won === false ? said.fight.over : said.fight.at) : Math.min(said.went ?? 0, SLOW);
    if (first > 0.05) { // they lie there before they stand somewhere else, whoever gives up talks when the last blow has fallen, and it gets dark before a ship sails
      this.unseen = true;
      await new Promise((done) => { this.lasts = done; this.later(first, done); });
      if (!this.on || id !== this.id) return;
      this.unseen = false;
    }
    try { await this.arrive(said); } finally { this.travels = false; }
    hears(false); // what is in the area to which they have come
    for (const one of said.came ?? []) if (!this.came.has(one.key)) at(said.anew ? 0 : one.since, () => this.comes(one).catch(this.wrong));
    if (said.talk) this.faces(said.talk.key); else this.faces('');
    this.draw();
    this.passing.arrived();
    if (this.front && !front) this.held.clear(); // whoever ran into it stands still now
    this.passing.goesOn(said);
  }

  /** In so many seconds, if they still play then -> what waits */
  later(seconds, run) {
    if (seconds < 0.05 && !this.still) { run(); return; }
    const one = { run, left: seconds * 1000 };
    this.wait.add(one);
    if (!this.still) this.starts(one);
    return one;
  }

  starts(one) {
    one.till = performance.now() + one.left;
    one.timer = setTimeout(() => { this.wait.delete(one); if (this.on) one.run(); }, one.left);
  }

  /** The place around them, and what happens there. The window remembers it for the next time */
  async listens(on) {
    const { ears } = this.middle;
    this.sound = on;
    if (!on) { ears.off(); return; }
    try { await ears.begins(); } catch (err) { this.sound = false; throw err; }
  }

  /** A door, a greeting, a coin: heard once, and only by whoever listens. key: as aurora_mcp/hearing.py knows it */
  async heard(key, place) {
    const { ear } = this.middle.ears;
    if (!ear.on) return;
    const from = ear.where(), { known } = this; // where they stand now, and not when the file has come
    if (!known.has(key)) known.set(key, read('heard', key).then(({ sounds }) => sounds.flatMap(([, files]) => files)).catch(() => { known.delete(key); return []; })); // not everybody has a voice
    const who = /^thing:(.+\/creature\/\d+)~/.exec(key)?.[1], at = who && this.placeOf(who); // people may have walked away from where they were put
    if (at && place) place = [...at, place[2]];
    const files = await known.get(key);
    if (files.length && this.on) ear.once(files[Math.floor(Math.random() * files.length)], place, from);
  }

  /** A script or a door has led them somewhere else */
  async arrive({ area, at, turn, went, door }) {
    if (went === null || went === undefined) return;
    if (area !== this.area) {
      this.hunters.anew();
      this.area = area;
      for (const one of this.came.values()) one.gone();
      this.came.clear();
      this.fights.anew();
      this.comrades.anew();
      await this.go(area);
      this.floor = await this.floorOf(area);
      this.settle(this.now);
      this.comrades.shows(this.now.along);
      this.rounds.begin(area, this.floor);
    }
    this.hides();
    const place = this.floor.near(at[0], at[1]) ?? at, aside = Math.hypot(place[0] - at[0], place[1] - at[1]);
    const looks = THREE.MathUtils.degToRad(turn), back = looks + Math.PI;
    this.stand(place, aside > 0.6 ? Math.atan2(place[1] - at[1], place[0] - at[0]) : door && this.floor.wide(place, back) > this.floor.wide(place, looks) ? back : looks); // before a door one looks away from it
    this.comrades.jumps();
  }

  /** The area was drawn anew, for something in it was changed: doors stand as they stood, and what was changed counts from now on */
  async again() {
    if (!this.here) { this.box.classList.add('away'); return; }
    this.hides();
    this.fights.anew();
    this.returns();
    this.settle(this.now);
    this.rounds.put();
    this.comrades.again();
    this.hunters.again();
    if (this.still) for (const model of this.middle.world.models) model.update(0.5); // the same for what was drawn anew
    this.known = new Map(); // somebody may have another voice by now
    if (this.sound && !this.middle.ears.ear.on) this.listens(true).catch(this.wrong); // they have looked at something else meanwhile
    const area = this.area, floor = await this.floorOf(area);
    if (!this.on || area !== this.area) return;
    this.floor = floor;
    for (const [key, what] of Object.entries(this.now?.things ?? {})) this.ways(key, what);
    this.rounds.begin(area, floor);
    this.row = this.row.then(() => this.tell(true)).catch(this.wrong);
    await this.row;
  }

  /** Doors and people as they are by now, without a movement */
  settle(said) {
    for (const [key, what] of Object.entries(said?.things ?? {})) this.become(key, what, true);
  }

  ways(key, { open, gone, dead }) {
    if (!key.startsWith(`${this.area}/`)) return;
    const its = key.slice(this.area.length + 1);
    if (gone || dead && !its.startsWith('door/') || (open && its.startsWith('door/'))) this.floor.free.add(its); else if (open === false) this.floor.free.delete(its);
  }

  become(key, what, still = false) {
    this.ways(key, what);
    const model = this.came.get(key) ?? this.middle.world.models[this.middle.things.find((one) => one.key === `thing:${key}`)?.at];
    if (!model) return;
    const away = Boolean(what.area) && what.area !== this.area && key.startsWith(`${this.area}/`), { userData } = model.root; // somebody of this area who is in another one now
    if (away) this.floor.free.add(key.slice(this.area.length + 1));
    if (what.gone || away) { model.root.visible = false; Object.assign(userData, { gone: true, away: away && !what.gone }); } else if (userData.away && what.area) { model.root.visible = true; delete userData.gone; delete userData.away; }
    if (what.at && what.area === this.area) {
      const was = this.spots.get(key), at = still && was?.told === String(what.at) ? [...was.at, this.floor.up(...was.at) ?? what.at[2]] : this.comrades.place(key, what.at); // they have walked on since then
      if (!still) { this.spots.delete(key); this.hunters.puts(key, at); }
      if (key.startsWith(`${this.area}/`)) this.rounds.moved(this.area, key.slice(this.area.length + 1), at, !still);
      model.root.position.copy(spot(...at));
      model.root.updateMatrixWorld(true);
    }
    if (what.dead && !key.includes('/door/')) { this.fights.falls(key, still).catch(this.wrong); return; } // a broken door is only an open one
    if (what.dead === false) this.fights.rises(key);
    if (what.stays === false) this.fights.fades(key);
    if (typeof what.open === 'boolean') {
      const names = OPENS[what.open], name = (still ? names.slice(2) : names).find((one) => model.moves.some((move) => move.name === one));
      if (name) model.play(name, true);
      if (name && still) model.update(10);
    }
  }

  async comes({ key, kind, code, name, at, turn }) {
    const [one] = key.startsWith('new/') ? await lookOf(kind, code) : await thingsOf(`fights:${key}`); // somebody of another area who has come along
    if (!one || !this.on || this.came.has(key)) return;
    const model = await Model.of(one.model);
    if (!this.on || this.came.has(key)) return;
    const high = this.floor.up(at[0], at[1]) ?? at[2];
    model.root.position.copy(spot(at[0], at[1], high));
    model.root.rotation.y = THREE.MathUtils.degToRad(turn - 90);
    Object.assign(model, { name: name || one.name, kind, about: one });
    if (one.start) model.play(one.start);
    this.came.set(key, model);
    this.middle.world.scene.add(model.root);
    if (this.now?.things?.[key]) this.become(key, this.now.things[key], true); // they are dead by now, or somewhere else
  }

  /** Whoever one talks to turns around and talks. '': the talk is over, and they look where they looked */
  faces(key) {
    if (this.heads?.key === key) return;
    const back = this.heads;
    this.heads = null;
    if (back) { back.model.root.quaternion.copy(back.was); if (back.start) back.model.play(back.start); }
    const model = key && (this.came.get(key) ?? this.middle.world.models[this.middle.things.find((one) => one.key === `thing:${key}`)?.at]);
    if (!model || !key.includes('/creature/') && model.kind !== 'creature') return;
    this.heads = { key, model, was: model.root.quaternion.clone(), start: model.about.start };
    model.root.rotation.set(0, Math.atan2(this.at[1] + model.root.position.z, this.at[0] - model.root.position.x) - Math.PI / 2, 0);
    if (model.moves.some(({ name }) => name === 'tlknorm')) model.play('tlknorm');
  }

  // ---- what stands in the picture --------------------------------------------------------------------------------
  says(words, kind) {
    const quiet = ['note', 'call', 'light'].includes(kind);
    (quiet ? this.behind : this.log).push([0, words, kind]);
    this[quiet ? 'behind' : 'log'].splice(0, Math.max(0, (quiet ? this.behind : this.log).length - 200));
    if (this.tells) this.lines();
  }

  lines() {
    this.tells.replaceChildren(...happened(this.log.slice(-LINES), '').children);
    this.tells.hidden = !this.log.length;
  }

  leaves() {
    if (this.now?.talk) this.deed('ends'); else if (this.now?.holds || this.now?.shop) this.deed('closes');
  }

  button(words, does, more = {}) {
    const made = element('button', words, { type: 'button', ...more });
    made.dataset.said = words;
    made.addEventListener('click', does);
    return made;
  }

  /** What was opened of these three, or closed again */
  side(name, title, many) {
    const made = this.button(many ? `${title} (${many})` : title, () => { this.open = this.open === name ? '' : name; this.draw(); });
    made.dataset.opens = made.dataset.said = name;
    made.setAttribute('aria-expanded', this.open === name);
    return made;
  }

  draw() {
    const { now } = this, had = this.box.contains(document.activeElement) ? document.activeElement.dataset.said : '';
    const top = element('header');
    top.append(element('b', now?.title || this.middle.about?.title || ''), element('span', `${now?.gold ?? 0} gold`, { className: 'gold' }), ...(now?.xp ? [element('span', `${now.xp} experience`)] : []),
      this.side('around', 'Around', 0), this.side('bag', 'Bag', now?.items?.length), this.side('journal', 'Journal', now?.quests?.length), this.side('behind', 'Behind it', 0), this.button('Freeze', () => this.freezes(), { className: 'freezes', title: 'Nobody moves and no script runs. You can walk about and go on building (F)' }), this.button('Sound', () => this.listens(!this.middle.ears.ear.on).catch(this.wrong), { className: 'sound', title: 'Hear the place, who greets you, and the doors' }), this.side('help', 'Keys', 0));
    top.querySelector('.sound').setAttribute('aria-pressed', this.middle.ears.ear.on);
    top.querySelector('.freezes').setAttribute('aria-pressed', this.how === 'frozen');
    const ice = element('p', 'The world is frozen. You can walk about and build. ', { className: 'frozen', hidden: this.how !== 'frozen' });
    ice.append(this.button('Let it go on', () => this.freezes(), { className: 'first' }));
    ice.lastChild.prepend(element('kbd', 'F'), ' ');
    this.tells = element('ol', undefined, { className: 'happened' });
    this.tells.setAttribute('aria-live', 'polite');
    this.use = this.button('', () => { if (this.close) this.uses(this.close[0]); }, { className: 'uses first', hidden: true });
    this.close = null;
    const back = element('p', 'You look at something else. ', { className: 'elsewhere' });
    back.append(this.button('Back to the game', () => this.go(this.area).catch(this.wrong), { className: 'first' }));
    this.front = Boolean(now?.talk || now?.holds || now?.shop) && !this.unseen && this.how !== 'frozen'; // while the last blows of a fight fall nobody has seen it yet, and in a frozen world it waits like all else
    this.box.replaceChildren(top, ...(this.open ? [this.opened()] : []), element('i'), this.tells, this.use, ice, ...(this.front ? now.talk ? this.talks() : this.goods() : []), back); // the shop that somebody has opened in a talk stands behind it
    this.box.hidden = false;
    this.lines();
    if (had) ([...this.box.querySelectorAll('button')].find((one) => one.dataset.said === had) ?? this.box.querySelector('.speaks button'))?.focus({ preventScroll: true }); // whoever goes through the buttons with Tab keeps their place
  }

  opened() {
    const { now } = this, box = element('div', undefined, { className: 'opened' });
    const none = (words) => box.append(element('p', words, { className: 'note' }));
    if (this.open === 'around') {
      const all = this.usable().sort((a, b) => a[3] - b[3]).slice(0, 40), list = element('ol', undefined, { className: 'answers' });
      const n = this.aims; // the thing of the bag that is to be used on one of these
      if (n !== undefined) none(`Use ${now?.items?.[n]?.[0] ?? 'it'} on what?`);
      for (const [words, key] of n === undefined ? [] : [['Yourself', 'yourself'], ['The ground here', '']]) {
        const row = element('li');
        row.append(this.button(words, () => { this.open = ''; this.aims = undefined; this.draw(); this.deed('employs', n, key); }));
        list.append(row);
      }
      for (const one of all) {
        const row = element('li'), button = this.button(this.called(one), () => { this.open = ''; this.aims = undefined; this.draw(); if (n === undefined) this.uses(one[0]); else this.deed('employs', n, one[0]); });
        button.append(element('em', `${Math.max(1, Math.round(one[3]))} m`));
        row.append(button);
        list.append(row);
      }
      if (list.children.length) box.append(list); else none('Nothing here can be used, and nobody is here to talk to.');
    } else if (this.open === 'bag') {
      for (const [n, [name, many]] of (now?.items ?? []).entries()) {
        const row = element('p', many > 1 ? `${name} (${many})` : name), [how, about] = now.uses?.[n] ?? ['', ''];
        if (how) row.append(' ', this.button('Use', () => { this.open = how === 'other' ? 'around' : ''; this.aims = how === 'other' ? n : undefined; this.draw(); if (how === 'self') this.deed('employs', n); }));
        if (about.trim()) row.append(' ', this.button(this.looks === name ? 'Put away' : 'Look', () => { this.looks = this.looks === name ? '' : name; this.draw(); }));
        box.append(row);
        if (about.trim() && this.looks === name) for (const line of about.split('\n').filter((one) => one.trim())) box.append(element('p', line, { className: 'note' }));
      }
      if (!now?.items?.length) none('You carry nothing yet.');
    } else if (this.open === 'journal') {
      for (const [name, words, over] of now?.quests ?? []) box.append(element('h3', over ? `${name} (done)` : name), element('p', words));
      if (!now?.quests?.length) none('Nothing stands in your journal yet.');
    } else if (this.open === 'help') for (const [words, keys] of AFTER) box.append(element('p', `${words}: ${keys}`));
    else {
      box.append(element('h3', 'What the scripts do that no player sees'), happened(this.behind.slice(-40), ''));
      box.append(element('h3', 'What if?'), question({ key: 'wins', words: 'Do you win your fights?', kind: 'yes', now: this.wins }, (value) => { this.wins = Boolean(value); }));
      if (this.how !== 'frozen') box.append(question({ key: 'theirs', words: 'Do enemies attack you by themselves?', kind: 'yes', now: this.how === 'as in the game' }, (value) => this.goesOn(value ? 'as in the game' : 'calm')));
      if (now?.asked?.length) box.append(...now.asked.map((one) => question(one, (value) => { this.answers[one.key] = value; this.row = this.row.then(() => this.tell(true)).catch(this.wrong); })));
    }
    return box;
  }

  talks() {
    const talk = this.now?.talk;
    if (!talk) return [];
    const box = element('div', undefined, { className: 'speaks' }), list = element('ol', undefined, { className: 'answers' });
    box.append(element('b', (talk.says?.who || talk.who).replace(/^you$/, 'You')), element('p', talk.says?.words || '...'), list);
    for (const { way, words } of talk.open) { const row = element('li'); row.append(this.button(words || 'Continue', () => this.deed('says', way))); list.append(row); }
    if (!talk.open.length) { const row = element('li'); row.append(this.button('(the talk ends)', () => this.deed('ends'))); list.append(row); }
    if (talk.hidden) box.append(element('p', talk.hidden === 1 ? 'One answer is hidden: its condition says no.' : `${talk.hidden} answers are hidden: their conditions say no.`, { className: 'note' }));
    return [box];
  }

  /** What lies in a chest, or what a shop sells */
  goods() {
    const { holds, shop } = this.now ?? {}, its = holds ?? shop;
    if (!its) return [];
    const box = element('div', undefined, { className: 'speaks holds' }), list = element('ol', undefined, { className: 'answers' });
    box.append(element('b', its.name), list);
    const rows = holds ? holds.items.map(([name, many], n) => [many > 1 ? `${name} (${many})` : name, 'Take', () => this.deed('takes', n)]) : shop.goods.map(([name, price], n) => [name, `${price} gold`, () => this.deed('buys', n)]);
    for (const [name, words, does] of rows) { const row = element('li'), button = this.button(name, does); button.append(element('em', words)); row.append(button); list.append(row); }
    if (holds?.takes && this.now.items?.length) { // a chest that keeps things is of no use to whoever can only take
      list.after(element('b', 'Your bag'), element('ol', undefined, { className: 'answers bag' }));
      this.now.items.forEach(([name, many], n) => { const row = element('li'), button = this.button(many > 1 ? `${name} (${many})` : name, () => this.deed('puts', n)); button.append(element('em', 'Put in')); row.append(button); box.lastChild.append(row); });
    }
    if (!rows.length) list.append(element('li', holds ? 'It is empty.' : 'It sells nothing yet.', { className: 'note' }));
    const both = element('div', undefined, { className: 'both' });
    if (holds?.items.length > 1) both.append(this.button('Take all', () => this.deed('takes', null)));
    both.append(this.button('Close', () => this.leaves()));
    box.append(both);
    return [box];
  }
}
