// Loads a model that Python took from the game and gives it back what a .glb has no words for: metal that mirrors, flames, lights, water, and things that fade or glow.
import * as THREE from 'three';
import { GLTFLoader } from 'three/loaders/GLTFLoader.js';
import { clone } from 'three/utils/SkeletonUtils.js';
import { Flame } from './flames.js';
import { lightAsInGame, shared } from './light.js';
import { oncemore } from './oncemore.js';

export { shared };

const loader = new GLTFLoader();
const pictures = new THREE.TextureLoader();
const files = new Map();
const around = new Map();

export function picture(file, repeat = true) {
  if (!around.has(file)) {
    const map = pictures.load(`pictures/${file}`);
    if (repeat) map.wrapS = map.wrapT = THREE.RepeatWrapping;
    map.anisotropy = 8;
    around.set(file, map);
  }
  return around.get(file);
}

/** What Python wrote beside a material, as one of three.js */
export function material(old) {
  const about = old.userData ?? {};
  const map = old.map ?? null;
  if (map) {
    map.colorSpace = THREE.NoColorSpace;
    map.anisotropy = 8;
  }
  const made = new THREE.MeshLambertMaterial({ map, color: map ? 0xffffff : old.color, vertexColors: old.vertexColors, name: old.name });
  made.userData = { ...about };
  if (about.kind === 'holes') Object.assign(made, { alphaTest: 0.42, alphaToCoverage: true });
  if (about.kind === 'clear') Object.assign(made, { transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  if (about.kind === 'add') Object.assign(made, { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
  if (about.alpha !== undefined) Object.assign(made, { transparent: true, opacity: about.alpha, depthWrite: about.alpha > 0.9 });
  if (about.lit) made.emissive.setRGB(...about.lit);
  const mirrors = map && about.around && (about.mirror || about.flows);
  return lightAsInGame(made, mirrors ? { mirror: about.mirror ? picture(about.mirror) : null, around: picture(about.around), flows: Boolean(about.flows) } : {});
}

async function load(file) {
  if (!files.has(file)) {
    files.set(file, oncemore(() => loader.loadAsync(file)).then((read) => {
      const known = new Map();
      read.scene.traverse((node) => {
        if (!node.isMesh) return;
        if (!known.has(node.material)) known.set(node.material, material(node.material));
        node.material = known.get(node.material);
        node.castShadow = !['add', 'clear'].includes(node.material.userData.kind);
        node.receiveShadow = true;
        node.frustumCulled = !node.isSkinnedMesh;
      });
      for (const clip of read.animations) clip.duration = Math.max(clip.userData?.seconds ?? clip.duration, 0.05); // the game counts to the end of a movement, also without a key there
      return read;
    }));
    files.get(file).catch(() => files.delete(file));
  }
  return files.get(file);
}

/** One model on the stage, with its movements, flames and lights */
export class Model {
  static async of(file) {
    const read = await load(file);
    return new Model(clone(read.scene), read.animations);
  }

  constructor(root, moves) {
    this.root = root;
    this.moves = moves;
    this.mixer = new THREE.AnimationMixer(root);
    this.flames = [];
    this.lights = [];
    this.now = null;
    this.speed = 1;
    this.named = new Map();
    this.own = new Set();
    root.traverse((node) => {
      this.named.set(node.name, node);
      if (node.userData.flame) this.flames.push(new Flame(node, node.userData.flame));
      if (node.userData.light) this.lights.push(new Lamp(node, node.userData.light));
    });
  }

  /** once: it happens once and stays as it ends, like a blow. All else goes on and on */
  play(name, once = false) {
    const clip = this.moves.find((move) => move.name === name);
    const before = this.now;
    if (!clip) {
      this.now = null;
      this.mixer.stopAllAction();
      return;
    }
    const action = this.mixer.clipAction(clip);
    action.reset().setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat, once ? 1 : Infinity).play();
    action.clampWhenFinished = once;
    if (before && before.action !== action) before.action.crossFadeTo(action, 0.25, false);
    this.now = { action, clip, other: clip.userData?.other ?? {}, seconds: clip.userData?.seconds || clip.duration };
    for (const flame of this.flames) flame.again();
  }

  /** Not there yet in a scene that is played, or no more */
  hide(hidden) {
    this.hidden = hidden;
    this.root.visible = !hidden;
    for (const lamp of this.lights) lamp.off = hidden;
    for (const flame of this.flames) flame.over = hidden;
  }

  /** It is over: what one sees of it goes, and the sparks that are on their way burn down */
  ends() {
    if (this.ended) return;
    this.hide(true);
    this.ended = true;
  }

  get time() {
    return this.now ? this.now.action.time : 0;
  }

  /** The same within the movement */
  get within() {
    const long = this.now?.seconds || 1;
    return this.now?.action.clampWhenFinished ? Math.min(this.time, long - 0.001) : this.time % long;
  }

  at(seconds) {
    if (!this.now) return;
    this.now.action.time = seconds;
    this.mixer.update(0);
    this.others();
  }

  update(passed) {
    if (this.hidden) {
      for (const flame of this.flames) if (flame.life.length) flame.update(passed * Math.min(1, this.speed || 0));
      return;
    }
    const before = this.within;
    const fresh = this.time === 0;
    this.mixer.update(passed * this.speed);
    this.others();
    const after = this.within;
    for (const [time, event] of this.now?.clip.userData?.events ?? []) {
      if (event === 'detonate' && passed && (before <= after ? (time > before || fresh && time >= before) && time <= after : time > before || time <= after)) for (const flame of this.flames) flame.burst();
    }
    for (const flame of this.flames) flame.update(passed * Math.min(1, this.speed || 0));
  }

  /** What fades, glows or burns differently in a movement */
  others() {
    if (!this.now) return;
    for (const [name, what] of Object.entries(this.now.other)) {
      const node = this.named.get(name) ?? this.named.get(THREE.PropertyBinding.sanitizeNodeName(name));
      if (!node) continue;
      const time = this.within;
      if (node.isMesh || node.children.some((c) => c.isMesh)) {
        node.traverse((mesh) => {
          if (!mesh.isMesh) return;
          if (!this.own.has(mesh)) {
            mesh.material = again(mesh.material);
            this.own.add(mesh);
          }
          if (what.alpha) {
            const [alpha] = value(what.alpha, time);
            mesh.material.opacity = alpha * (mesh.material.userData.seen ?? 1);
            mesh.material.transparent = true;
            mesh.visible = alpha > 0.01;
          }
          if (what.lit) mesh.material.emissive.setRGB(...value(what.lit, time));
        });
      }
      for (const flame of this.flames) if (flame.node === node) flame.change(what, time);
      for (const lamp of this.lights) if (lamp.node === node) lamp.change(what, time);
    }
  }

  gone() {
    this.mixer.stopAllAction();
    this.root.removeFromParent();
    for (const flame of this.flames) flame.gone();
  }
}

/** The same material once more, for one mesh alone */
export function again(old) {
  const made = old.clone();
  made.onBeforeCompile = old.onBeforeCompile;
  made.customProgramCacheKey = old.customProgramCacheKey;
  return made;
}

/** The value of [[time, ...]] at a moment */
export function value(keys, time) {
  let next = keys.findIndex((key) => key[0] > time);
  if (next < 0) next = keys.length;
  if (next === 0 || next === keys.length) return keys[Math.min(next, keys.length - 1)].slice(1);
  const [before, after] = [keys[next - 1], keys[next]];
  const part = (time - before[0]) / (after[0] - before[0] || 1);
  return before.slice(1).map((v, n) => v + (after[n + 1] - v) * part);
}

export class Lamp {
  constructor(node, about) {
    this.node = node;
    this.color = new THREE.Color(...(about.color ?? [1, 1, 1]));
    this.own = this.color.clone();
    this.radius = Number(about.radius ?? 10);
    this.strong = Number(about.multiplier ?? 1);
    this.only = Boolean(about.ambientonly);
    this.at = new THREE.Vector3();
  }

  /** Where it is now, and its color with all its strength */
  update() {
    this.node.getWorldPosition(this.at);
    this.color.copy(this.own).multiplyScalar(this.strong);
  }

  change(what, time) {
    if (what.color) this.own.setRGB(...value(what.color, time));
    if (what.radius) [this.radius] = value(what.radius, time);
    if (what.multiplier) [this.strong] = value(what.multiplier, time);
  }
}

/** Something that has only a picture: it stands there like a card */
export class Card {
  constructor({ card, wide, high }) {
    const map = picture(card, false);
    this.root = new THREE.Group();
    const flat = new THREE.Mesh(new THREE.PlaneGeometry(wide, high), new THREE.MeshBasicMaterial({ map, transparent: true, side: THREE.DoubleSide }));
    flat.position.y = high / 2 + 0.03;
    this.root.add(flat);
    Object.assign(this, { moves: [], flames: [], lights: [], now: null });
  }

  play() {}

  at() {}

  update() {}

  hide(hidden) {
    this.hidden = hidden;
    this.root.visible = !hidden;
  }

  ends() {
    this.hide(true);
    this.ended = true;
  }

  gone() {
    this.root.removeFromParent();
  }
}
