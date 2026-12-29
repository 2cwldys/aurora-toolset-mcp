// The middle: the area in 3D, or a blueprint, or what there is to read. The world itself is the one of the preview page
import * as THREE from 'three';
import { hearsIt } from '../view/earshot.js';
import { News } from '../view/news.js';
import { read as leaf } from '../view/reading.js';
import { World, spot } from '../view/world.js';
import { EDGE, dots } from './corners.js';
import { $, KINDS, adds, asks, element, notice, read, sign, still, tilesIn } from './small.js';

const GOLD = new THREE.Color('#ffd27a');
const FROM = [-14, 50, 0.94]; // degrees around, degrees down, how near
const AROUND = [0, 30, -30, 60, -60, 95, -95, 135, -135, 180]; // degrees from straight before a thing
const DOWN = [20, 30, 44, 60, 74];
const SEEN = 5.5; // meters above and below it that one sees at least, so that one knows where it stands
const GRID = [-0.8, -0.4, 0, 0.4, 0.8].flatMap((x) => [-0.9, -0.5, -0.1, 0.3, 0.7].map((y) => new THREE.Vector2(x, y)));
const { degToRad } = THREE.MathUtils;

export class Middle {
  /** chosen(key, more): something in the picture was clicked. more: with Shift or Ctrl, so it comes to what is chosen already */
  constructor(chosen) {
    this.chosen = chosen;
    this.hidden = new Set(); // kinds that nobody wants to see for a while
    this.world = new World($('view'));
    const lit = this.world.lit.bind(this.world);
    this.world.lit = (name) => this.bright(name, lit);
    this.ears = hearsIt($('hears'), this.world, async () => (await read('heard', `area:${this.area}`)).sounds, (words) => notice(words, { long: 7000 }), () => Boolean(this.walks));
    $('said').after(this.ears.line);
    this.news = new News(this.world);
    this.frame = new THREE.Box3Helper(new THREE.Box3(), GOLD);
    Object.assign(this.frame.material, { depthTest: false, transparent: true, opacity: 0.9 });
    this.frame.renderOrder = 5;
    this.frames = new THREE.Group(); // the same around each of the others, if several are chosen
    this.lines = new THREE.Group();
    this.tiles = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial({ color: GOLD, transparent: true, opacity: 0.9, depthTest: false, side: THREE.DoubleSide })); // around tiles that are chosen
    this.tiles.renderOrder = 5;
    this.ring = new THREE.Group(); // around the feet of somebody, for a box would be as wide as they hold their axe
    for (const [depthTest, opacity] of [[true, 0.95], [false, 0.35]]) this.ring.add(new THREE.Mesh(new THREE.RingGeometry(0.88, 1, 72).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: GOLD, transparent: true, opacity, depthTest, depthWrite: false })));
    this.lamp = new THREE.DirectionalLight(0xffffff, this.world.sun.intensity * 0.5); // goes along with the eye
    this.lamp.target.position.set(0, 0, -1);
    this.world.camera.add(this.lamp, this.lamp.target);
    this.world.scene.add(this.world.camera, this.frame, this.ring, this.frames, this.lines, this.tiles);
    this.clear();
    this.world.onframe = () => this.follow();
    this.world.unseen = () => !$('read').hidden || !$('shown').hidden || !$('view').checkVisibility({ visibilityProperty: true }); // on a phone the tree or the settings fill the screen
    new ResizeObserver(() => this.world.fit()).observe($('stage'));
    this.hands();
  }

  clear() {
    this.ears.off();
    Object.assign(this, { light: this.light ?? 'work', key: '', scene: '', things: [], marks: [], signs: [], picked: '', many: [] });
    this.frame.visible = this.ring.visible = this.tiles.visible = false;
    this.frames.clear();
    this.lines.clear();
    $('signs').replaceChildren();
  }

  /** Shows an area or a blueprint. If it looks as before, nothing is drawn anew */
  async show(key) {
    const look = await read('look', key);
    const flew = this.key === key && this.news.flight; // something was changed while the camera was still on its way to it
    $('read').hidden = true;
    $('tools').hidden = false;
    const had = this.key === key && this.scene ? new Set(this.world.models.map(({ about }) => JSON.stringify(about))) : null;
    if (this.scene !== look.scene) {
      const scene = await asks(`scenes/${look.scene}.json`, { cache: 'no-store' }).then((got) => got.json());
      await this.world.show(scene);
      this.about = scene;
      if (this.key !== key) { this.home(key); this.lit(this.light); }
      this.news.clear();
    }
    const area = key.startsWith('area:') ? key.slice(5) : '';
    const goes = area && (this.key === key || this.walks); // whoever plays hears the next area as soon as they are there
    if (!goes) this.ears.off();
    $('hears').hidden = $('plays').hidden = !area;
    Object.assign(this, { key, scene: look.scene, area, marks: look.marks ?? [], things: (look.things ?? []).map(([at, kind, n]) => ({ at, key: `thing:${area}/${kind}/${n}` })) });
    if (goes) this.ears.again();
    this.fresh = had ? this.things.filter(({ at }) => !had.has(JSON.stringify(this.world.models[at].about))).map((one) => one.key) : []; // new, or not as it was
    $('title').textContent = this.about.title;
    $('said').textContent = (this.about.facts ?? []).slice(0, 2).map(([name, words]) => `${name}: ${words}`).join(' \u00b7 ');
    this.draw();
    this.choose(this.picked, Boolean(flew));
    this.drawn?.();
    document.documentElement.dataset.shown = key;
  }

  /** What is read and not looked at */
  async page(key, go) {
    const { title, parts } = await read('page', key);
    this.sheet(key, title);
    leaf($('read'), parts, () => true, go);
    document.documentElement.dataset.shown = key;
  }

  /** The place for what has no look */
  sheet(key, title, words = '') {
    this.key = key;
    this.ears.off();
    $('title').textContent = title;
    $('said').textContent = words;
    $('does').hidden = true; // who was chosen before stands in no conversation
    $('tools').hidden = true;
    $('read').hidden = false;
  }

  /** Signs for what has no model, and lines around what is a piece of ground */
  draw() {
    this.lines.clear();
    const [where, x, y, z = 0] = this.begins ?? [];
    this.signs = [...this.marks, ...(where && where === this.area ? [{ kind: 'start', n: 0, name: 'here', at: [x, y, z] }] : [])].map((mark) => {
      const key = `thing:${this.area}/${mark.kind}/${mark.n}`;
      if (mark.round) {
        const corners = mark.round.map(([x, y, z]) => spot(x, y, z + 0.06));
        const line = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(corners), new THREE.LineBasicMaterial({ color: EDGE[mark.kind] ?? '#ffffff', transparent: true, opacity: 0.85, depthTest: false })); // also where a tree stands before it
        line.name = key;
        this.lines.add(line);
      }
      if (mark.spots?.length) { const those = dots(mark.spots, EDGE[mark.kind]); those.name = key; this.lines.add(those); } // where its creatures appear
      const button = element('button', undefined, { type: 'button', title: `${KINDS[mark.kind][0]}: ${mark.name}` });
      button.setAttribute('aria-label', button.title);
      button.append(sign(mark.kind));
      button.addEventListener('click', (event) => this.chosen(key, adds(event)));
      const middle = mark.round ? mark.round.reduce((all, [x, y, z]) => all.add(spot(x, y, z)), new THREE.Vector3()).divideScalar(mark.round.length) : spot(...mark.at);
      return { key, button, at: middle.setY(middle.y + 0.1) };
    });
    $('signs').replaceChildren(...this.signs.map(({ button }) => button));
  }

  /** Whether one sees it now: what is chosen always, or nobody would know what they move */
  shows(key) {
    return !this.hidden.has(key.split('/')[1]) || key === this.picked || this.many.includes(key);
  }

  laid() {
    for (const { at, key } of this.things) this.world.models[at].root.visible = this.shows(key);
    for (const line of this.lines.children) line.visible = this.shows(line.name);
  }

  /** The signs go along with the camera */
  follow() {
    if (!this.signs.length || !$('read').hidden) return;
    const { clientWidth: wide, clientHeight: high } = $('view');
    const at = new THREE.Vector3();
    for (const one of this.signs) {
      at.copy(one.at).project(this.world.camera);
      const seen = this.shows(one.key) && at.z < 1 && Math.abs(at.x) < 1.05 && Math.abs(at.y) < 1.05;
      one.button.style.display = seen ? '' : 'none';
      if (seen) one.button.style.transform = `translate(${((at.x + 1) / 2) * wide}px, ${((1 - at.y) / 2) * high}px)`;
    }
  }

  /** A frame around it. go: the camera flies there if one doesn't see it well */
  choose(key, go = false) {
    this.picked = key;
    if (!this.many.includes(key)) this.many = [];
    this.laid();
    for (const one of this.signs) one.button.setAttribute('aria-pressed', one.key === key || this.many.includes(one.key));
    this.around(this.many.filter((one) => one !== key));
    const thing = this.things.find((one) => one.key === key);
    const mark = this.signs.find((one) => one.key === key);
    const somebody = key.split('/')[1] === 'creature';
    this.frame.visible = Boolean(thing) && !somebody;
    this.ring.visible = Boolean(thing) && somebody;
    this.goal = null;
    $('does').hidden = !thing && !mark;
    $('does').dataset.kind = this.many.length > 1 ? 'many' : key.split('/')[1] ?? '';
    if (thing) {
      const { root, about } = this.world.models[thing.at];
      const box = new THREE.Box3().setFromObject(root);
      const { x, y, z } = box.getSize(new THREE.Vector3());
      const wide = this.framed(box, root, this.frame.box, this.ring);
      const middle = somebody ? root.position.clone().setY((box.min.y + box.max.y) / 2) : box.getCenter(new THREE.Vector3());
      this.goal = { middle, size: somebody ? Math.max(y / 2, wide) : box.getSize(new THREE.Vector3()).length() / 2, high: y / 2, looks: about.looks, root };
    } else if (mark) this.goal = { middle: mark.at.clone(), size: 1.6, high: 0.2 };
    const tiles = tilesIn(key, this.area);
    this.tiles.visible = Boolean(tiles && this.framing);
    if (tiles && this.light === 'work') { this.lit('day'); this.dimmed = true; } else if (!tiles && this.dimmed) this.lit('work'); // the bright light swallows the colors that one gives to a tile
    if (this.tiles.visible) {
      this.tiles.geometry.dispose();
      this.tiles.geometry = this.framing(tiles);
      this.goal = this.across(tiles);
    }
    if (this.many.length > 1) {
      const all = new THREE.Box3();
      for (const one of this.many) { const thing = this.things.find((other) => other.key === one), mark = this.signs.find((other) => other.key === one); if (thing) all.expandByObject(this.world.models[thing.at].root); else if (mark) all.expandByPoint(mark.at); }
      if (!all.isEmpty()) this.goal = { middle: all.getCenter(new THREE.Vector3()), size: Math.max(1.6, all.getSize(new THREE.Vector3()).length() / 2), high: 0.2 };
    }
    if (go) this.near();
  }

  /** The camera goes to these tiles: [[from the west, from the south]] */
  over(tiles) {
    this.goal = this.across([Math.min, Math.max].map((most) => [0, 1].map((n) => most(...tiles.map((one) => one[n])))));
    this.near();
  }

  /** Where the camera looks for all tiles from the southwest one to the northeast one */
  across([[x1, y1], [x2, y2]]) {
    return { middle: spot((x1 + x2 + 1) * 5, (y1 + y2 + 1) * 5, 0), size: Math.max(x2 - x1, y2 - y1) * 5 + 8, high: 0.2 };
  }

  /** A box or a ring gets the size of a thing -> how wide the ring is */
  framed(box, root, frame, ring) {
    const { x, z } = box.getSize(new THREE.Vector3()), wide = Math.max(0.42, Math.min(x, z) / 2);
    frame?.copy(box).expandByScalar(0.04);
    ring?.position.copy(root.position).setY(root.position.y + 0.04);
    ring?.scale.setScalar(wide);
    return wide;
  }

  around(keys) {
    this.frames.clear();
    for (const key of keys) {
      const thing = this.things.find((one) => one.key === key);
      if (!thing) continue; // a sign shows it by itself
      const { root } = this.world.models[thing.at], somebody = key.split('/')[1] === 'creature';
      const one = somebody ? this.ring.clone() : new THREE.Box3Helper(new THREE.Box3(), GOLD);
      if (!somebody) { one.material.dispose(); one.material = this.frame.material; one.renderOrder = 5; }
      this.framed(new THREE.Box3().setFromObject(root), root, one.box, somebody ? one : null);
      one.visible = true;
      this.frames.add(one);
    }
  }

  /** Light around what an agent has just made, and the camera goes there -> whether something of it is in this picture */
  glow(keys) {
    if (!$('read').hidden) return false;
    const mine = new Set(keys);
    const middle = (round) => [0, 1, 2].map((n) => round.reduce((all, one) => all + one[n], 0) / round.length);
    const marks = [...this.things.filter(({ key }) => mine.has(key)).map(({ at }) => [at, 0, 0, 0]),
      ...this.marks.filter(({ kind, n }) => mine.has(`thing:${this.area}/${kind}/${n}`)).map(({ at, round }) => [-1, ...(round ? middle(round) : at)])];
    this.news.show({ marks });
    if (!this.walks) this.news.go(); // the camera stays with whoever plays
    return marks.length > 0;
  }

  near() {
    if (!this.goal || this.walks) return; // the camera goes with whoever plays, see play.js
    const { camera, controls } = this.world;
    const way = camera.position.clone().sub(controls.target);
    const from = { middle: controls.target.clone(), turn: Math.atan2(way.x, way.z), tilt: Math.atan2(way.y, Math.hypot(way.x, way.z)), away: way.length() };
    const to = this.seat(this.goal, from.turn);
    to.turn = from.turn + Math.atan2(Math.sin(to.turn - from.turn), Math.cos(to.turn - from.turn)); // the short way around
    this.news.flight = { from, to, share: 0 };
    document.documentElement.toggleAttribute('data-flies', true); // from now on, and not only from the next picture on. hands.js takes it away again
  }

  /** From where one sees it well: from before it and a little above, if nothing is between and no leaves or walls fill the picture. Else from the next best side, and at last from high up */
  seat({ middle, size, high, looks, root }, now) {
    const { ground, camera, controls, models } = this.world;
    const front = looks === undefined ? now : degToRad(looks) + Math.PI;
    const away = Math.max(Math.max(size * 1.7, SEEN) / Math.tan(degToRad(camera.fov / 2)) / Math.min(1, camera.aspect), controls.minDistance * 1.02);
    const seats = AROUND.flatMap((side) => DOWN.map((down) => ({ side, down, cost: Math.abs(side) / 180 * 0.35 + Math.abs(down - 24) / 90 * 0.5 }))).sort((one, other) => one.cost - other.cost);
    const spots = [0.85, 0, -0.7].map((share) => middle.clone().setY(middle.y + high * share)); // the head, the middle, the feet
    const eye = camera.clone(false);
    eye.clearViewOffset();
    const ray = new THREE.Raycaster();
    const others = models.map((one) => one.root).filter((one) => one !== root);
    const floor = middle.y - high + 0.4; // what is lower than that hides nobody
    const hits = (far, those) => { ray.far = far; return those.some((one) => one && ray.intersectObject(one, true).some(({ point }) => point.y > floor)) ? 1 : 0; };
    let best = null;
    for (const { side, down, cost } of seats) {
      if (best && cost >= best.cost) break; // no other can be better
      const [turn, tilt] = [front + degToRad(side), degToRad(down)];
      eye.position.set(Math.sin(turn) * Math.cos(tilt), Math.sin(tilt), Math.cos(turn) * Math.cos(tilt)).multiplyScalar(away).add(middle);
      eye.lookAt(middle);
      eye.updateMatrixWorld();
      let bad = cost;
      for (const at of spots) {
        const line = at.clone().sub(eye.position);
        const far = line.length() - 0.15;
        ray.set(eye.position, line.normalize());
        bad += hits(far, [ground, ...others]) * 0.6;
      }
      for (const at of GRID) {
        if (best && bad >= best.cost) break;
        ray.setFromCamera(at, eye);
        bad += (hits(away * 0.72, [ground]) * 1.6) / GRID.length;
      }
      if (!best || bad < best.cost) best = { turn, tilt, cost: bad };
    }
    return { middle, away, turn: best.turn, tilt: best.tilt };
  }

  /** All of it: an area as on a map, seen from the south and from high up, for the window is higher than wide */
  home(key = this.key) {
    if (this.walks) return;
    this.news.flight = null;
    this.world.view(key.startsWith('area:') ? FROM : undefined);
  }

  /** The light to work in: even, from above and from the eye, with no fog and no shadows. The others are what players see */
  bright(name, lit) {
    const { world } = this;
    const work = name === 'work';
    lit(work ? 'day' : name);
    world.light = name;
    world.sun.castShadow = !work && !this.shadeless;
    this.lamp.visible = work;
    if (!work) return;
    Object.assign(world, { mist: null, misted: false });
    world.scene.fog = null;
    world.camera.far = (world.wide ?? 1) * 60 + 200;
    world.camera.updateProjectionMatrix();
    world.around.color.set('#c0c4cc');
    world.sun.color.set('#949086');
    world.sun.visible = true;
    world.sun.position.copy(world.sun.target.position).add(new THREE.Vector3(0.25, 1, 0.45).multiplyScalar((world.wide ?? 1) * 4 + 1));
    world.sky(['#3b4454', '#22262f']);
  }

  lit(name) {
    this.light = name;
    this.dimmed = false;
    this.world.lit(name);
    for (const button of document.querySelectorAll('#tools [data-light]')) button.setAttribute('aria-pressed', button.dataset.light === name);
  }

  /** Where players begin: [area, x, y, z, east, north] -> it is drawn, if that is here */
  start(begins) {
    const same = JSON.stringify(begins) === JSON.stringify(this.begins);
    this.begins = begins;
    if (!same && this.area && this.about) { this.draw(); this.choose(this.picked); }
  }

  /** What an engine's tool calls the thing with this key: "hall > placeable/3" */
  said(key) {
    const [area, kind, n] = key.slice(key.indexOf(':') + 1).split('/');
    return `${area} > ${kind}/${n}`;
  }

  /** The thing under the mouse, or nothing */
  thingAt(event) {
    if (event.keys) return event.thing;
    const view = $('view');
    const hit = this.world.under((event.offsetX / view.clientWidth) * 2 - 1, 1 - (event.offsetY / view.clientHeight) * 2);
    return hit && this.things.find(({ at }) => at === hit.thing);
  }

  hands() {
    const view = $('view');
    let down = null;
    view.addEventListener('pointerdown', (event) => { down = [event.clientX, event.clientY]; this.news.flight = null; });
    view.addEventListener('wheel', () => { this.news.flight = null; }, { passive: true });
    view.addEventListener('pointerup', (event) => {
      if (!down || event.button || document.documentElement.dataset.held || !still(event, down)) return;
      const thing = this.thingAt(event);
      if (this.plays?.(event, thing)) return; // somebody walks about there, see play.js
      const more = adds(event);
      if (thing) this.chosen(thing.key, more);
      else if (this.area && !more) this.chosen(`area:${this.area}`); // who misses one of many by a hair doesn't lose the others
    });
    let asked = 0;
    view.addEventListener('pointermove', (event) => {
      cancelAnimationFrame(asked);
      if (event.buttons) { $('name').hidden = true; return; }
      asked = requestAnimationFrame(() => {
        if (document.documentElement.dataset.held) return;
        const thing = this.thingAt(event);
        const name = thing && this.world.models[thing.at].about.name;
        $('name').hidden = !name;
        view.style.cursor = name ? 'pointer' : '';
        if (!name) return;
        $('name').textContent = name;
        Object.assign($('name').style, { left: `${event.offsetX}px`, top: `${event.offsetY}px` });
      });
    });
    view.addEventListener('pointerleave', () => { if (!document.documentElement.dataset.held) $('name').hidden = true; }); // a sign lies above it, and what is in the hand goes on there
    $('stage').addEventListener('pointerleave', () => { $('name').hidden = true; });
    for (const button of document.querySelectorAll('#tools [data-light]')) button.addEventListener('click', () => this.lit(button.dataset.light));
    $('near').addEventListener('click', () => this.near());
    $('home').addEventListener('click', () => this.home());
  }
}
