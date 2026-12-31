// The stage: light, ground, camera, and whatever stands on it. The game counts x to the east, y to the north and z up; here y is up and north is away from you.
import * as THREE from 'three';
import { OrbitControls } from 'three/controls/OrbitControls.js';
import { Acting } from './acting.js';
import { ghostly, pale } from './coming.js';
import { burning, laid, shared } from './light.js';
import { corners, meshes } from './flags.js';
import { Heaven } from './heaven.js';
import { eyes, heights, moonlit, places, standing, weight } from './inside.js';
import { Card, Model } from './model.js';
import { Routes } from './routes.js';

THREE.ColorManagement.enabled = false; // the game multiplies the colors of its pictures as they are
const strong = Math.PI; // three.js divides by this, the game doesn't
const EYES = 1.4; // meters over the ground is what a camera behind a player looks at
const LEVEL = 1.62; // from straight above, in radians: as far as the camera goes down, a little below the horizon
const [LINE, LETTER] = [17, 6.7]; // dots: a line of the names, and about one letter of them
const BLACK = new THREE.Color(0, 0, 0);
const SLOW = 80; // ms for one picture. Then the next one waits, see rests
export const spot = (x, y, z) => new THREE.Vector3(x, z, -y);

// around: from everywhere; sun: from one side; sky: above and below behind it all; shade: how much of the sun a shadow takes away
export const LIGHTS = {
  day: { around: '#8f949c', sun: '#a59c8a', from: [-0.55, 1, 0.7], sky: ['#66758c', '#2b313c'], grid: '#ffffff' },
  dusk: { around: '#63586c', sun: '#c07a4a', from: [-1, 0.42, 0.35], sky: ['#5a4560', '#a5653f'], grid: '#ffe2c4' },
  night: { around: '#343d5c', sun: '#4e5f8a', from: [0.5, 1, 0.3], sky: ['#0d1222', '#1b2338'], grid: '#a9bcff' },
  torch: { around: '#1d1915', sun: '#000000', from: [0, 1, 0], sky: ['#0b0a0a', '#1a1410'], grid: '#ffcf9a', torch: true },
};

const GRID = `
  uniform float step_; uniform float reach; uniform vec3 tint; varying vec3 there;
  float lines(vec2 at, float wide) { vec2 near = abs(fract(at - 0.5) - 0.5) / fwidth(at); return 1.0 - min(min(near.x, near.y) / wide, 1.0); }
  void main() {
    float seen = max(lines(there.xz / step_, 1.0) * 0.16, lines(there.xz / (step_ * 10.0), 1.4) * 0.34) * (1.0 - smoothstep(reach * 0.35, reach, length(there.xz)));
    if (seen < 0.003) discard;
    gl_FragColor = vec4(tint, seen);
  }`;

/** Puts a thing where the area's file has it, as large, tilted and moved as in the toolset's window Adjust Location */
export function placed(root, { at: [x = 0, y = 0, z = 0] = [], turn = 0, scale: [wide, deep, high] = [1, 1, 1], tilt = [0, 0, 0], off = [0, 0, 0] }) {
  const { degToRad } = THREE.MathUtils;
  root.quaternion.setFromAxisAngle(new THREE.Vector3(0, 1, 0), degToRad(turn));
  root.position.copy(spot(...off)).applyQuaternion(root.quaternion).add(spot(x, y, z));
  const axes = [[0, 1, 0], [1, 0, 0], [0, 0, -1]]; // what the toolset calls rotation X turns it like a top, Y leans it forward, and Z to its left
  axes.forEach((axis, n) => root.quaternion.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(...axis), degToRad(tilt[n]))));
  root.scale.set(wide, high, deep);
}

const blacks = new WeakMap();
/** Whether the picture of a material is nothing but black. Tilesets put such a one on the tops of walls */
function black({ map, opacity }) {
  const image = map?.image;
  if (!image?.width || opacity < 0.05) return false;
  if (!blacks.has(image)) {
    const pen = Object.assign(document.createElement('canvas'), { width: 8, height: 8 }).getContext('2d', { willReadFrequently: true });
    try { pen.drawImage(image, 0, 0, 8, 8); blacks.set(image, pen.getImageData(0, 0, 8, 8).data.every((v, n) => n % 4 === 3 || v < 14)); } catch { blacks.set(image, false); }
  }
  return blacks.get(image);
}

/** The names of a piece and of all that it hangs on */
export function namesOf(piece, whole) {
  const names = [];
  for (let node = piece; node && node !== whole && names.length < 8; node = node.parent) if (node.name) names.push(node.name);
  return names;
}

/** make(), as soon as this browser can draw. Right after the program with which it draws has fallen it can't for some seconds, and a page that asked only once stayed empty for good, without a word.
 * slow(words): what to say if it takes long, and slow('') as soon as it goes */
export async function onceItDraws(make, slow) {
  const words = "Your browser can't draw at this moment, so there is nothing to see yet. It is tried again and again. If it stays so, close this page and open it anew, and look in the settings of the browser whether graphics acceleration is on.";
  for (let n = 1; ; n += 1) {
    try {
      const made = make();
      if (n > 4) slow('');
      return made;
    } catch (err) {
      if (!/WebGL context/.test(err?.message)) throw err;
    }
    if (n === 4) slow(words);
    if (n === 14) console.error(`UNDRAWN: ${words}`); // who drives this browser takes another one
    const canvas = document.getElementById('view');
    canvas.replaceWith(canvas.cloneNode()); // what failed on it still listens there
    await new Promise((done) => { setTimeout(done, Math.min(n * 300, 2000)); });
  }
}

const TURN = new THREE.Matrix4();
/** Where the face looks that a ray has met. Of many equal tiles there is one model, and each of them has a turn of its own that its matrixWorld doesn't know */
export function looksTo({ face, object, instanceId }) {
  const way = face.normal.clone();
  if (instanceId !== undefined) { object.getMatrixAt(instanceId, TURN); way.transformDirection(TURN); }
  return way.transformDirection(object.matrixWorld);
}

const FLOOR = 0.75; // so much of a wall counts free floor before the eye, see blocked

export class World {
  constructor(canvas) {
    this.canvas = canvas;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, stencil: true, powerPreference: 'high-performance' });
    this.renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
    this.renderer.toneMapping = THREE.NoToneMapping;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(32, 1, 0.02, 2000);
    this.controls = new OrbitControls(this.camera, canvas);
    Object.assign(this.controls, { enableDamping: true, dampingFactor: 0.09, maxPolarAngle: LEVEL, autoRotateSpeed: 1.6, zoomToCursor: true });
    this.around = new THREE.AmbientLight(0xffffff, strong);
    this.sun = new THREE.DirectionalLight(0xffffff, strong);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    this.torch = new THREE.PointLight(0xffa858, 0, 0, 0.6);
    this.scene.add(this.around, this.sun, this.sun.target, this.torch);
    this.grid = new THREE.Mesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({
      uniforms: { step_: { value: 1 }, reach: { value: 10 }, tint: { value: new THREE.Color('#ffffff') } }, transparent: true, depthWrite: false,
      vertexShader: 'varying vec3 there; void main() { vec4 at = modelMatrix * vec4(position, 1.0); there = at.xyz; gl_Position = projectionMatrix * viewMatrix * at; }', fragmentShader: GRID }));
    this.shade = new THREE.Mesh(this.grid.geometry, new THREE.ShadowMaterial({ opacity: 0.34, depthWrite: false }));
    this.shade.receiveShadow = true;
    this.grid.renderOrder = -2;
    this.shade.renderOrder = -1;
    this.scene.add(this.grid, this.shade);
    this.models = [];
    this.lamps = [];
    this.still = [];
    this.light = 'day';
    this.moving = true;
    this.aside = 0; // so many pixels at the right are covered, and what is played shall not happen behind them
    this.clock = new THREE.Timer();
    this.onframe = () => {};
    this.unseen = () => false; // whether something lies over all of it. Then nothing is drawn: without a graphics card that would take the processor from what one does there
    this.ondraw = () => {};
    this.ray = new THREE.Raycaster();
    this.lit('day');
    addEventListener('resize', () => this.fit());
    this.fit();
    [this.rests, canvas.pictures] = [0, 0];
    this.renderer.setAnimationLoop(() => {
      const began = performance.now();
      if (began < this.rests) return;
      this.frame();
      canvas.pictures += 1; // whoever wants to know whether something still moves counts these, for the clock goes on while nothing is drawn
      const now = performance.now();
      this.rests = now - began > SLOW ? now + Math.min(now - began, 1000) : 0; // without a graphics card a picture takes half a second. All else on the page gets as long as that, or nobody could click
    });
  }

  fit() {
    const { clientWidth: wide, clientHeight: high } = this.canvas.parentElement;
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.renderer.setSize(wide, high, false);
    this.camera.aspect = wide / Math.max(1, high);
    this.covered = Math.min(high * 0.09, 74); // half of what the tools below cover
    this.camera.setViewOffset(wide, high, this.aside / 2, this.covered, wide, high);
    this.camera.updateProjectionMatrix();
  }

  /** Everything of a scene, loaded before anything of the old one goes, so that nothing flickers */
  async show(scene) {
    const wanted = await Promise.all((scene.things ?? []).map(async (thing) => {
      const model = thing.card ? new Card(thing) : await Model.of(thing.model);
      model.about = thing;
      placed(model.root, thing);
      if (thing.comes) pale(model.root);
      else if (thing.clear) ghostly(model.root);
      return model;
    }));
    const [tiles, heaven] = await Promise.all([this.tiles(scene.tiles ?? []), Heaven.of(scene.light)]);
    this.clear();
    this.heaven = heaven;
    for (const dome of heaven.domes.values()) this.scene.add(dome);
    this.models = wanted;
    this.ground = tiles.group;
    if (tiles.group) this.scene.add(tiles.group);
    if (scene.lines) this.scene.add((this.routes = new Routes(scene.lines)).group);
    for (const model of [...wanted, ...tiles.models]) {
      if (!tiles.models.includes(model)) this.scene.add(model.root);
      model.root.updateMatrixWorld(true);
      for (const flame of model.flames) flame.on(this.scene);
    }
    this.burning = tiles.models;
    this.lamps = [...wanted, ...tiles.models].flatMap((model) => model.lights);
    for (const lamp of this.lamps) lamp.update();
    this.still = (scene.lamps ?? []).map(([x, y, z, r, g, b, radius]) => ({ at: spot(x, y, z), color: new THREE.Color(r, g, b), radius })); // those of the tiles, in the colors of the area
    this.about = scene;
    this.seats = null;
    this.size();
    laid([...this.lamps, ...this.still], this.box.clone().expandByScalar(this.wide * 0.3));
    this.grid.visible = this.shade.visible = scene.ground !== 'none';
    this.lit(this.light);
    this.begin();
    if (!scene.magic) for (let n = 0; n < 30; n += 1) for (const model of [...this.models, ...this.burning]) for (const flame of model.flames) flame.update(0.05); // a fire that already burns
  }

  /** Each movement from its beginning; the light of a spell in the middle of it, for it is over soon */
  begin() {
    this.acting = this.about.round ? new Acting(this.models, this.about.round) : null;
    if (this.acting) {
      this.acting.at(this.about.magic === true ? 0 : this.about.magic || 0);
      return;
    }
    for (const model of this.models) if (model.about.start) model.play(model.about.start);
    const long = this.about.magic === true ? 0.45 : this.about.magic || 0; // or so many seconds after its beginning
    for (const model of this.models) for (let n = 0; long && n < Math.round((long + (model.about.since ?? 0)) / 0.05); n += 1) model.update(0.05);
  }

  /** Each tile once, drawn wherever it lies */
  async tiles(rows) {
    if (!rows.length) return { group: null, models: [] };
    const group = new THREE.Group();
    const models = [];
    const turn = new THREE.Quaternion();
    const up = new THREE.Vector3(0, 1, 0);
    await Promise.all(rows.map(async ({ model: file, spots }) => {
      const model = await Model.of(file);
      model.root.updateMatrixWorld(true);
      const places = spots.map(([x, y, z, turns]) => new THREE.Matrix4().compose(spot(x, y, z), turn.clone().setFromAxisAngle(up, turns * Math.PI / 2), new THREE.Vector3(1, 1, 1)));
      const meshes = [];
      model.root.traverse((node) => { if (node.isMesh) meshes.push(node); });
      for (const mesh of meshes) {
        const many = new THREE.InstancedMesh(mesh.geometry, mesh.material, places.length);
        places.forEach((place, n) => many.setMatrixAt(n, place.clone().multiply(mesh.matrixWorld)));
        many.name = mesh.name;
        many.castShadow = mesh.castShadow;
        many.receiveShadow = true;
        many.computeBoundingSphere();
        group.add(many);
      }
      if (!model.flames.length && !model.lights.length) return;
      for (const place of places) { // flames and lights burn on every one of them
        const one = await Model.of(file);
        const bare = [];
        one.root.traverse((node) => { if (node.isMesh) bare.push(node); });
        for (const mesh of bare) mesh.removeFromParent();
        one.root.applyMatrix4(place);
        one.root.updateMatrixWorld(true);
        group.add(one.root);
        models.push(one);
      }
    }));
    return { group, models };
  }

  clear() {
    for (const model of [...this.models, ...(this.burning ?? [])]) model.gone();
    this.ground?.removeFromParent();
    this.routes?.gone();
    this.routes = null;
    this.heaven?.gone();
    this.models = [];
    this.burning = [];
    this.lamps = [];
    this.ground = null;
    if (this.person) this.person.root.visible = false;
  }

  /** How large it all is, for camera, shadows and grid */
  size() {
    const box = new THREE.Box3();
    if (this.about.size) {
      const [low, high] = this.about.size;
      box.expandByPoint(spot(...low)).expandByPoint(spot(...high));
    } else {
      for (const model of this.models) box.expandByObject(model.root);
      if (this.ground) box.expandByObject(this.ground);
    }
    if (box.isEmpty()) box.set(new THREE.Vector3(-1, 0, -1), new THREE.Vector3(1, 2, 1));
    this.box = box;
    this.middle = box.getCenter(new THREE.Vector3());
    this.wide = Math.max(0.05, box.getSize(new THREE.Vector3()).length() / 2);
    const reach = Math.max(this.wide * 5, 0.8);
    const { step_, reach: far } = this.grid.material.uniforms;
    step_.value = this.wide < 0.8 ? 0.1 : this.wide < 40 ? 1 : 10;
    far.value = reach;
    for (const flat of [this.grid, this.shade]) {
      flat.scale.setScalar(reach * 2.2);
      flat.position.set(0, -0.002 - this.wide * 0.0005, 0);
    }
    const eye = Boolean(this.about.eye);
    Object.assign(this.controls, { minDistance: eye ? 1 : this.wide * 0.25, maxDistance: this.wide * 14 });
    this.camera.fov = eye ? 55 : 32; // the game's own is that wide
    this.camera.near = eye ? 0.2 : Math.max(0.01, this.wide / 60);
    this.camera.far = this.wide * 60 + 200;
    this.camera.updateProjectionMatrix();
  }

  /** Like the camera of a player who stands there: their spot, where they look to in degrees counterclockwise from north, how far down, and from how far behind */
  behind([x, y, z, way, down, away]) {
    const [turn, tilt] = [way, down].map(THREE.MathUtils.degToRad);
    this.controls.target.copy(spot(x, y, z + EYES));
    this.camera.position.copy(this.controls.target).addScaledVector(spot(Math.sin(turn) * Math.cos(tilt), -Math.cos(turn) * Math.cos(tilt), Math.sin(tilt)), away);
    this.camera.updateProjectionMatrix();
    this.camera.lookAt(this.controls.target);
    this.upward();
    this.controls.update();
  }

  /** Behind a player the camera may look up to the sky, as long as it stays over the ground: the nearer it is to them, the higher */
  upward() {
    const far = this.camera.position.distanceTo(this.controls.target);
    this.controls.maxPolarAngle = this.about?.eye ? Math.max(LEVEL, Math.PI / 2 + Math.asin(Math.min(1, (EYES - 0.2) / far))) : LEVEL;
  }

  /** How far from a spot the wall is that hides it from an eye there, or Infinity if none does. From the spot to the eye, for walls have only an inner side */
  hidden(eye, at) {
    const way = eye.clone().sub(at);
    const far = way.length();
    this.ray.set(at, way.normalize());
    const hit = this.ray.intersectObject(this.ground, true).find(({ object }) => object.visible && object.material.opacity !== 0);
    return hit && hit.distance < far ? hit.distance : Infinity;
  }

  /** In a room the camera stays before the wall behind the player, or the wall fills the picture */
  closer() {
    const { target } = this.controls;
    const far = this.hidden(this.camera.position, target);
    if (far === Infinity) return;
    const way = this.camera.position.clone().sub(target).normalize();
    this.camera.position.copy(target).addScaledVector(way, Math.max(2.5, far - 0.4));
    this.controls.update();
  }

  /** Looks at the heart of a scene from where the walls hide least of it. at: its middle, points: what matters there */
  open(heart) {
    if (!heart.eye) {
      const target = spot(...heart.at).add(new THREE.Vector3(0, 1, 0));
      const points = heart.points.map((at) => spot(...at));
      const found = [];
      for (let turn = 0; turn < 360; turn += 22.5) {
        for (const tilt of [16, 27, 40]) {
          for (const away of [7, 10, 14]) {
            const [a, b] = [turn, tilt].map(THREE.MathUtils.degToRad);
            const eye = target.clone().add(new THREE.Vector3(Math.sin(a) * Math.cos(b), Math.sin(b), Math.cos(a) * Math.cos(b)).multiplyScalar(away));
            if (this.hidden(eye, target) !== Infinity) continue; // it would look through a wall
            const seen = points.filter((at) => this.hidden(eye, at) === Infinity).length / points.length;
            found.push({ eye, rank: 3 * seen - Math.abs(away - 10) * 0.03 - Math.abs(tilt - 27) * 0.01 });
          }
        }
      }
      found.sort((one, other) => other.rank - one.rank);
      const best = found.slice(0, 24).map(({ eye, rank }) => [rank - 3 * this.blocked(eye, target), eye]).sort(([one], [other]) => other - one)[0];
      heart.eye = best?.[1] ?? this.camera.position.clone();
      heart.to = target;
    }
    this.controls.target.copy(heart.to);
    this.camera.position.copy(heart.eye);
    this.camera.lookAt(heart.to);
    this.controls.update();
  }

  /** The rooms of an area inside as [number, what it is, its tiles], first the one that matters */
  get rooms() {
    const { inside, eye, rooms, room } = this.about ?? {};
    return inside && !eye && this.ground && rooms ? [...rooms].sort((one, other) => (other[0] === room) - (one[0] === room)) : [];
  }

  /** The places that one looks at from within, see inside.js */
  get stages() {
    return this.ground && !this.about?.lines ? places(this.about, this.rooms) : []; // ways through an area are looked at from above
  }

  /** Looks into a room from within, from where one sees most of what it is about: the people, a throne, an altar. wide: the width of the picture / its height, goal: what shall be in its middle */
  into(room, wide, goal = null) {
    this.seats ??= new Map();
    const key = wide > 2 || goal ? `${[room[0], wide, goal]}` : room[0]; // the same for each form of picture, so that all show one and the same. Only a strip is something else
    if (!this.seats.has(key)) {
      const up = heights(this.about.tiles);
      const boxes = this.models.map(({ root }) => { const { x, y, z } = new THREE.Box3().setFromObject(root).getSize(new THREE.Vector3()); return Number.isFinite(y) ? [Math.max(x, z) / 2, y] : null; });
      const there = standing(this.about.things, boxes, room[2]);
      const heavy = weight(there, room[2]);
      const found = eyes(there, room[2].map(([x, y]) => [x, y, up.get(`${x},${y}`) ?? 0]), wide, Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2)), goal).map(({ eye, to, rank }) => {
        const [from, at] = [spot(...eye), spot(...to)];
        return { from, at, rank: rank / heavy - this.blocked(from, at, 9) * 1.5 };
      }).sort((one, other) => other.rank - one.rank).slice(0, 30); // to look for each single thing takes longer
      for (const one of found) {
        const lost = there.reduce((sum, [x, y, z, worth, , , tall]) => sum + (this.hidden(one.from, spot(x, y, z + Math.min(1.5, tall * 0.8))) === Infinity ? 0 : worth), 0);
        one.rank -= lost / heavy;
      }
      this.seats.set(key, found.sort((one, other) => other.rank - one.rank)[0]);
    }
    const best = this.seats.get(key);
    if (!best) return false;
    this.controls.target.copy(best.at);
    this.camera.position.copy(best.from);
    this.camera.lookAt(best.at);
    this.camera.updateMatrixWorld();
    return true;
  }

  /** Opens the rooms from above: what is higher than that over the highest floor is not drawn, and what is all black, as the tops of walls are, gets a tone near that of the background -> {close(), tops: what that is, calm: how bright that tone is} */
  opened(high) {
    const back = [];
    let calm = 0; // how bright the cut is, 0 to 255
    if (high && this.ground) {
      const floor = Math.max(...this.about.tiles.flatMap(({ spots }) => spots.map(([, , z]) => z)));
      this.renderer.clippingPlanes = [new THREE.Plane(new THREE.Vector3(0, -1, 0), floor + high)];
      const tone = new THREE.MeshBasicMaterial({ color: new THREE.Color(this.softly()[1]).multiplyScalar(1.25), fog: false });
      calm = (tone.color.r * 0.3 + tone.color.g * 0.55 + tone.color.b * 0.15) * 255;
      this.ground.traverse((node) => {
        if (!node.isMesh || !black(node.material)) return;
        back.push([node, node.material]);
        tone.side = node.material.side;
        node.material = tone;
      });
    }
    return { calm, tops: back.map(([node]) => node), close: () => { this.renderer.clippingPlanes = []; for (const [node, material] of back) node.material = material; } };
  }

  /** What is behind it all in a picture for the phone, above and below: dark, in the tone of the light there. Pure black looks like a broken picture */
  softly() {
    const tone = this.around.color.clone().add(this.sun.color);
    tone.multiplyScalar(1 / Math.max(0.01, tone.r, tone.g, tone.b)).lerp(new THREE.Color(1, 1, 1), 0.35);
    return [0.13, 0.25].map((share) => `#${tone.clone().multiplyScalar(share).getHexString()}`);
  }

  /** The share of the picture from there that shows nothing: the top of a wall, something right before the eye, or no ground at all. near: a wall or a pillar closer than so many meters counts, too, the more the closer it is, and free floor
      a little less: whoever has much of it before them stands too close and looks down, and what the room is about is at the edge or outside */
  blocked(eye, target, near = 0) {
    this.camera.position.copy(eye);
    this.camera.lookAt(target);
    this.camera.updateMatrixWorld();
    let [bad, all] = [0, 0];
    const step = near ? 0.45 : 0.36;
    for (let x = -0.9; x < 1; x += step) {
      for (let y = -0.9; y < 0.6; y += step) {
        this.ray.setFromCamera(new THREE.Vector2(x, y), this.camera);
        const [hit] = this.ray.intersectObject(this.ground, true);
        const up = hit?.face ? looksTo(hit).y : 0, top = hit?.face && hit.point.y > target.y + 1.5 && up > 0.7;
        all += 1;
        const close = near && hit?.face ? Math.max(0, 1 - hit.distance / near) * (Math.abs(up) < 0.7 ? 1 : FLOOR) : 0;
        bad += !hit || hit.distance < (near ? 1.5 : 3) || top ? 1 : close;
      }
    }
    return bad / all;
  }

  /** Where the eye is: degrees around it, counted from the south, and down; near: 1 fills the window */
  view(from) {
    if (!from && this.about?.eye) {
      this.behind(this.about.eye);
      if (this.about.heart && this.ground) this.open(this.about.heart);
      else if (this.about.inside && this.ground) this.closer();
      return;
    }
    const [side = -28, down = 14, near = 1] = from ?? this.about?.view ?? [];
    const [turn, tilt] = [side, down].map(THREE.MathUtils.degToRad);
    const to = new THREE.Vector3(Math.sin(turn) * Math.cos(tilt), Math.sin(tilt), Math.cos(turn) * Math.cos(tilt));
    const right = new THREE.Vector3(Math.cos(turn), 0, -Math.sin(turn));
    const up = new THREE.Vector3().crossVectors(to, right);
    const open = Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2));
    const free = this.camera.view?.enabled ? 1 - 2.5 * this.covered / this.canvas.clientHeight : 0.94; // of the height: the tools stand below
    const across = this.camera.aspect * (1 - this.aside / this.canvas.clientWidth);
    let away = this.wide * 0.6;
    for (let n = 0; n < 8; n += 1) { // each corner of the box has to be inside of the picture
      const { min, max } = this.box;
      const at = new THREE.Vector3(n & 1 ? max.x : min.x, n & 2 ? max.y : min.y, n & 4 ? max.z : min.z).sub(this.middle);
      away = Math.max(away, at.dot(to) + Math.max(Math.abs(at.dot(right)) / (open * across * 0.9), Math.abs(at.dot(up)) / (open * free * 0.94)));
    }
    this.controls.target.copy(this.middle);
    this.camera.position.copy(this.middle).addScaledVector(to, away * near);
    this.camera.lookAt(this.middle);
    this.controls.update();
  }

  /** Whether the camera stands where the fog is. Whoever looks at a whole area from far away sees none, or all of it would vanish in it */
  within() {
    return Boolean(this.mist) && this.camera.position.distanceTo(this.controls.target) < this.mist.to * 0.7;
  }

  /** The fog comes and goes with the way of the camera */
  misty() {
    if (this.within() !== this.misted) this.lit(this.light);
  }

  lit(name) {
    this.light = name;
    const wide = this.wide ?? 1;
    const base = LIGHTS[name];
    const own = this.about?.light?.[name] ?? {};
    const now = { ...base, ...own };
    this.around.color.set(now.around);
    this.sun.color.set(now.sun);
    this.sun.visible = now.sun !== '#000000';
    this.mist = this.about?.eye && !this.fogless ? now.fog ?? null : null; // fogless: somebody wants to see through it
    this.misted = this.within();
    if (this.about?.tiles && !this.about.inside && !this.misted && !base.torch) this.around.color.setRGB(...moonlit(this.around.color.toArray(), this.sun.color.toArray())); // who walks there has it as dark as it is
    const fog = this.misted ? this.mist : null;
    const soft = this.soft && this.about?.inside ? this.softly() : null;
    this.heaven?.at(name);
    this.sky(soft ?? (fog && !fog.sky ? [fog.color, fog.color] : now.sky));
    this.scene.fog = fog ? new THREE.Fog(new THREE.Color(soft?.[1] ?? fog.color), fog.from, fog.to) : null;
    this.camera.far = fog ? fog.to : wide * 60 + 200;
    this.camera.updateProjectionMatrix();
    this.grid.material.uniforms.tint.value.set(now.grid ?? base.grid);
    this.torch.intensity = base.torch ? strong * 1.15 : 0;
    const middle = this.middle ?? new THREE.Vector3();
    const from = new THREE.Vector3(...now.from).normalize();
    this.sun.position.copy(middle).addScaledVector(from, wide * 4 + 1);
    this.sun.target.position.copy(middle);
    const eye = this.sun.shadow.camera;
    Object.assign(eye, { left: -wide * 1.5, right: wide * 1.5, top: wide * 1.5, bottom: -wide * 1.5, near: 0.01, far: wide * 9 + 3 });
    eye.updateProjectionMatrix();
    this.sun.shadow.normalBias = wide * 0.004;
    this.sun.shadow.intensity = now.shade ?? 1;
    this.sun.shadow.bias = -0.0004;
  }

  sky([above, below]) {
    const page = document.createElement('canvas');
    [page.width, page.height] = [4, 256];
    const pen = page.getContext('2d');
    const shades = pen.createLinearGradient(0, 0, 0, 256);
    shades.addColorStop(0, above);
    shades.addColorStop(1, below);
    pen.fillStyle = shades;
    pen.fillRect(0, 0, 4, 256);
    this.scene.background?.dispose?.();
    this.scene.background = new THREE.CanvasTexture(page);
  }

  /** Somebody next to it, to see how large it is */
  async scale(on) {
    if (on && this.about?.person && (!this.person || this.person.file !== this.about.person)) {
      this.person?.gone();
      this.person = await Model.of(this.about.person);
      this.person.file = this.about.person;
      this.person.root.traverse((node) => {
        if (node.isMesh) node.material = new THREE.MeshLambertMaterial({ color: 0x4a5160, transparent: true, opacity: 0.78 });
      });
      this.scene.add(this.person.root);
    }
    if (!this.person) return;
    this.person.root.visible = Boolean(on && this.about?.person);
    this.person.root.position.set(this.box.min.x - 0.55, 0, this.middle.z);
    this.person.root.rotation.y = Math.PI;
  }

  plain(how) {
    this.scene.overrideMaterial = how === 'shape' ? new THREE.MeshLambertMaterial({ color: 0xb9bcc4, side: THREE.DoubleSide }) : how === 'lines' ? new THREE.MeshBasicMaterial({ color: 0xd8b25f, wireframe: true }) : null;
  }

  frame(passed) {
    if (passed === undefined) {
      this.clock.update();
      passed = Math.min(0.1, this.clock.getDelta());
    }
    if (this.moving) {
      shared.time.value += passed;
      this.acting?.update(passed * (this.models[0]?.speed ?? 1));
      for (const model of this.models) model.update(passed);
      this.routes?.update(passed);
      for (const model of this.burning ?? []) for (const flame of model.flames) flame.update(passed);
    }
    if (this.lamps.length && this.moving) {
      for (const lamp of this.lamps) lamp.update();
      burning([...this.lamps.map((lamp) => (lamp.off ? { ...lamp, color: BLACK } : lamp)), ...this.still]);
    }
    this.news?.frame(passed);
    if (this.film) this.film.frame(this.moving ? passed : 0); // a cutscene has the camera, see reel.js
    if (!this.film) {
      this.upward();
      this.controls.update();
    }
    this.misty();
    if (this.torch.intensity) this.torch.position.copy(this.camera.position).lerp(this.middle ?? this.camera.position, 0.45).add(new THREE.Vector3(0, (this.wide ?? 1) * 0.5, 0));
    if (!this.unseen()) this.renderer.render(this.scene, this.camera);
    this.onframe();
  }

  /** What is under a point of the picture, -1 to 1: {at, up, the number of the thing among those of the scene or -1, its mesh, face and the share of each corner, the names of
      the part and of all it hangs on, its picture}, or null. At glows and at what is hidden one looks past */
  under(x, y, others = []) {
    this.camera.updateMatrixWorld(); // it may stand somewhere else since the last picture was drawn, and on a slow computer that is long ago
    this.ray.setFromCamera(new THREE.Vector2(x, y), this.camera);
    const { ray } = this.ray;
    const solid = ({ object, face, point }) => {
      if (!face || this.renderer.clippingPlanes.some((plane) => plane.distanceToPoint(point) < 0) || object.material.blending === THREE.AdditiveBlending || object.material.opacity < 0.05) return false;
      for (let node = object; node; node = node.parent) if (!node.visible) return false;
      return true;
    };
    const first = (root) => {
      for (const mesh of meshes(root)) if (mesh.isSkinnedMesh) Object.assign(mesh, { boundingBox: null, boundingSphere: null }); // it has moved since
      return this.ray.intersectObject(root, true).find(solid);
    };
    const hits = [...this.models.map(({ root }, thing) => [first(root), thing]), ...others.map((root) => [first(root), -1, root]), [this.ground && first(this.ground), -1]].filter(([hit]) => hit);
    const [hit, thing, other] = hits.sort(([a], [b]) => a.distance - b.distance)[0] ?? [];
    if (!hit) {
      const at = this.about?.ground === 'none' ? null : ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), new THREE.Vector3());
      return at && at.distanceTo(this.middle) < this.wide * 5 ? { at, up: new THREE.Vector3(0, 1, 0), thing: -1, part: [], look: '' } : null;
    }
    const face = [hit.face.a, hit.face.b, hit.face.c];
    const [a, b, c] = corners(hit.object, face, hit.instanceId);
    const up = new THREE.Triangle(a, b, c).getNormal(new THREE.Vector3());
    if (up.dot(ray.direction) > 0) up.negate();
    const share = THREE.Triangle.getBarycoord(hit.point, a, b, c, new THREE.Vector3()) ?? new THREE.Vector3(1, 0, 0);
    return { at: hit.point, up, thing, other, mesh: thing < 0 ? -1 : meshes(this.models[thing].root).indexOf(hit.object), face, share: share.toArray(), part: namesOf(hit.object, this.scene), look: hit.object.material.name };
  }

  /** Where the names stand in a picture of this size: whole, and of two that would lie on one another the second goes below the first. seen: whether what they are for is in the picture */
  names(wide, high) {
    const at = new THREE.Vector3();
    const rows = (this.about?.tags ?? []).map(([x, y, z, name]) => {
      at.copy(spot(x, y, z)).project(this.camera);
      const half = Math.min(name.length * LETTER, wide) / 2;
      return { x: Math.min(Math.max((at.x + 1) / 2 * wide, half), wide - half), y: (1 - at.y) / 2 * high, name, half, seen: at.z < 1 && Math.abs(at.x) < 1 && Math.abs(at.y) < 1 };
    });
    rows.forEach((row, n) => {
      const before = rows.slice(0, n).filter(({ seen }) => seen && row.seen);
      for (let k = 0; k < n && before.some(({ x, y, half }) => Math.abs(y - row.y) < LINE && Math.abs(x - row.x) < half + row.half); k += 1) row.y += LINE;
    });
    return rows;
  }

  /** A picture for the agent and for the row of earlier ones. The page may be hidden meanwhile. Where it is dark, a little light is lent. here: as the user sees it now */
  picture([wide, high] = this.about?.shot ?? [640, 480], here = false) {
    if (here) {
      const { clientWidth, clientHeight } = this.canvas;
      const size = 960 / Math.max(clientWidth, clientHeight, 1);
      [wide, high] = [clientWidth * size, clientHeight * size].map((side) => Math.max(8, Math.round(side)));
    }
    if (this.news) this.news.group.visible = false; // an agent would take the light around new things for a part of them
    this.renderer.setPixelRatio(1);
    this.renderer.setSize(wide * 2, high * 2, false);
    this.camera.aspect = wide / high;
    if (here) this.camera.setViewOffset(wide, high, 0, this.covered * high / Math.max(1, this.canvas.clientHeight), wide, high);
    else this.camera.clearViewOffset();
    const [place, target] = [this.camera.position.clone(), this.controls.target.clone()];
    const { fov } = this.camera;
    if (this.film) this.camera.updateProjectionMatrix();
    else if (!here) this.view();
    const [room] = here || this.film ? [] : this.stages; // of an area inside the agent sees what the user sees on their phone: a room with its people, and not a plan of it from far above
    if (room) {
      this.camera.fov = 60;
      this.camera.updateProjectionMatrix();
      this.into(room, wide / high);
    }
    this.misty();
    const page = document.createElement('canvas');
    [page.width, page.height] = [wide, high];
    const pen = page.getContext('2d', { willReadFrequently: true });
    pen.imageSmoothingQuality = 'high';
    const drawn = () => {
      this.renderer.render(this.scene, this.camera);
      pen.drawImage(this.canvas, 0, 0, wide, high);
    };
    drawn();
    const dots = pen.getImageData(wide * 0.2, high * 0.2, wide * 0.6, high * 0.6).data;
    let light = 0;
    for (let n = 0; n < dots.length; n += 64) light = light + dots[n] + dots[n + 1] + dots[n + 2];
    if (light / (dots.length / 64) / 3 < 34) {
      this.around.color.addScalar(0.4);
      drawn();
      this.lit(this.light);
    }
    pen.font = '600 13px "Segoe UI", sans-serif';
    pen.textAlign = 'center';
    pen.lineWidth = 3.5;
    pen.strokeStyle = 'rgb(12 14 20 / 85%)';
    pen.fillStyle = '#f4ecd8';
    for (const { x, y, name } of (this.film ? [] : this.names(wide, high)).filter(({ seen }) => seen)) {
      pen.strokeText(name, x, y + 15);
      pen.fillText(name, x, y + 15);
    }
    if (this.film) this.film.draw(pen, wide, high);
    else this.ondraw(pen, wide, high);
    if (this.news) this.news.group.visible = true;
    this.camera.fov = fov;
    this.fit();
    this.camera.position.copy(place);
    this.controls.target.copy(target);
    if (!this.film) this.controls.update();
    this.misty();
    this.renderer.render(this.scene, this.camera);
    return page;
  }
}
