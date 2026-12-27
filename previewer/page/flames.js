// The game's flames, smoke, sparks and glows: small pictures that always face the eye, born at a node and on their way for a moment.
import * as THREE from 'three';
import { picture } from './model.js';

const MOST = 400;
const SQUARE = new THREE.PlaneGeometry(1, 1);
const numbers = (value, other) => (value === undefined ? other : Array.isArray(value) ? value : [value]);
const one = (value, other) => (value === undefined || Number.isNaN(Number(value)) ? other : Number(value));
const mix = (a, b, part) => a + (b - a) * part;

const BORN = `
  attribute vec4 place; attribute vec4 tone; attribute vec4 shape;
  uniform vec2 sheet; uniform float flat_; varying vec2 laid; varying vec4 color;
  void main() {
    float c = cos(shape.z), s = sin(shape.z);
    vec2 corner = mat2(c, s, -s, c) * (position.xy * shape.xy);
    vec4 seen;
    if (flat_ > 0.5) seen = viewMatrix * vec4(place.xyz + vec3(corner.x, 0.0, -corner.y), 1.0); // north is -z: the other way round it faces the ground, and nobody sees it
    else { seen = viewMatrix * vec4(place.xyz, 1.0); seen.xy += corner; }
    float number = floor(shape.w + 0.5);
    laid = (vec2(mod(number, sheet.x), sheet.y - 1.0 - floor(number / sheet.x)) + uv) / sheet;
    color = tone;
    gl_Position = projectionMatrix * seen;
  }`;
const SEEN = `
  uniform sampler2D map; varying vec2 laid; varying vec4 color;
  void main() {
    vec4 dot_ = texture2D(map, laid) * color;
    if (dot_.a < 0.004) discard;
    gl_FragColor = dot_;
  }`;

export class Flame {
  constructor(node, about) {
    this.node = node;
    this.about = { ...about };
    this.kind = String(about.update ?? 'Fountain').toLowerCase();
    this.goes = Boolean(one(about.inherit, 0)); // what is born goes along with the node, as the light around a weapon does
    this.life = [];
    this.owed = 0;
    this.sheet = [Math.max(1, one(about.xgrid, 1)), Math.max(1, one(about.ygrid, 1))];
    if (!about.file) return;
    const shape = new THREE.InstancedBufferGeometry();
    shape.index = SQUARE.index;
    shape.setAttribute('position', SQUARE.attributes.position);
    shape.setAttribute('uv', SQUARE.attributes.uv);
    this.rows = Object.fromEntries(['place', 'tone', 'shape'].map((name) => {
      const row = new THREE.InstancedBufferAttribute(new Float32Array(MOST * 4), 4).setUsage(THREE.DynamicDrawUsage);
      shape.setAttribute(name, row);
      return [name, row];
    }));
    shape.instanceCount = 0;
    const adds = String(about.blend ?? '').toLowerCase() === 'lighten';
    this.mesh = new THREE.Mesh(shape, new THREE.ShaderMaterial({
      uniforms: { map: { value: picture(about.file, false) }, sheet: { value: new THREE.Vector2(...this.sheet) }, flat_: { value: /world_z/i.test(about.render ?? '') ? 1 : 0 } },
      vertexShader: BORN, fragmentShader: SEEN, transparent: true, depthWrite: false, blending: adds ? THREE.AdditiveBlending : THREE.NormalBlending,
    }));
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 5;
  }

  /** Its picture belongs into the whole, not to the node, since what is born stays behind when the node moves on */
  on(scene) {
    if (this.mesh) scene.add(this.mesh);
  }

  again() {
    this.life = [];
    this.owed = 0;
  }

  change(what, time) {
    for (const [name, keys] of Object.entries(what)) {
      let [before, ...rest] = keys[0].slice(1);
      for (const key of keys) if (key[0] <= time) [before, ...rest] = key.slice(1);
      this.about[name] = rest.length ? [before, ...rest] : before;
    }
  }

  /** What an explosion gives off at once, when the movement says so */
  burst() {
    if (!this.mesh || this.kind !== 'explosion') return;
    const many = Math.min(Math.max(1, Math.round(one(this.about.birthrate, 0))), MOST - this.life.length);
    for (let n = 0; n < many; n += 1) this.life.push(this.born());
  }

  born() {
    const a = this.about;
    const wide = [one(a.xsize, 0) / 100, one(a.ysize, 0) / 100];
    const spot = new THREE.Vector3((Math.random() - 0.5) * wide[0], (Math.random() - 0.5) * wide[1], 0);
    const turn = Math.random() * 2 * Math.PI;
    const lean = Math.random() * one(a.spread, 0) / 2;
    const fast = one(a.velocity, 0) + Math.random() * one(a.randvel, 0);
    const way = new THREE.Vector3(Math.sin(lean) * Math.cos(turn), Math.sin(lean) * Math.sin(turn), Math.cos(lean));
    if (!this.goes) {
      spot.applyMatrix4(this.node.matrixWorld);
      way.transformDirection(this.node.matrixWorld);
    }
    way.multiplyScalar(fast);
    return { spot, way, age: 0, long: Math.max(0.05, one(a.lifeexp, 1)), turn: Math.random() * 6.28 * (one(a.particlerot, 0) ? 1 : 0), first: Math.random() };
  }

  update(passed) {
    if (!this.mesh || !passed) return;
    const a = this.about;
    this.node.updateWorldMatrix(true, false);
    const rate = this.over ? 0 : Math.max(0, one(a.birthrate, 0));
    if (this.over && this.kind === 'single') this.life = [];
    if (this.kind === 'single') {
      if (!this.life.length && rate > 0) this.life.push({ ...this.born(), long: Infinity });
    } else if (this.kind === 'fountain') {
      this.owed = Math.min(this.owed + rate * passed, MOST);
      while (this.owed >= 1 && this.life.length < MOST) {
        this.life.push(this.born());
        this.owed -= 1;
      }
    }
    const pull = new THREE.Vector3(0, -1, 0);
    if (this.goes) pull.transformDirection(this.node.matrixWorld.clone().invert());
    pull.multiplyScalar((one(a.mass, 0) * 9.8 + one(a.grav, 0)) * passed);
    for (const spark of this.life) {
      spark.age += passed;
      spark.way.add(pull);
      spark.way.multiplyScalar(Math.max(0, 1 - one(a.drag, 0) * passed));
      spark.spot.addScaledVector(spark.way, passed);
      spark.turn += one(a.particlerot, 0) * 6.28 * passed;
      if (this.kind === 'single' && !this.goes) spark.spot.setFromMatrixPosition(this.node.matrixWorld);
    }
    this.life = this.life.filter((spark) => spark.age < spark.long);
    this.drawn();
  }

  drawn() {
    const a = this.about;
    const [from, to] = [numbers(a.colorstart, [1, 1, 1]), numbers(a.colorend, numbers(a.colorstart, [1, 1, 1]))];
    const [first, last] = [one(a.framestart, 0), one(a.frameend, 0)];
    const at = new THREE.Vector3();
    this.life.forEach((spark, n) => {
      at.copy(spark.spot);
      if (this.goes) at.applyMatrix4(this.node.matrixWorld);
      const part = spark.long === Infinity ? 0 : spark.age / spark.long;
      const wide = mix(one(a.sizestart, 1), one(a.sizeend, one(a.sizestart, 1)), part);
      const high = one(a.sizestart_y, 0) > 0 ? mix(one(a.sizestart_y, 1), one(a.sizeend_y, one(a.sizestart_y, 1)), part) : wide;
      const count = Math.max(1, last - first + 1);
      const frame = first + (one(a.fps, 0) > 0 ? Math.floor(spark.age * one(a.fps, 0) + (a.random ? spark.first * count : 0)) % count : Math.min(count - 1, Math.floor(part * count)));
      this.rows.place.setXYZW(n, at.x, at.y, at.z, 0);
      this.rows.tone.setXYZW(n, mix(from[0], to[0], part), mix(from[1], to[1], part), mix(from[2], to[2], part), mix(one(a.alphastart, 1), one(a.alphaend, one(a.alphastart, 1)), part));
      this.rows.shape.setXYZW(n, wide, high, spark.turn, frame);
    });
    for (const row of Object.values(this.rows)) row.needsUpdate = true;
    this.mesh.geometry.instanceCount = this.life.length;
  }

  gone() {
    if (!this.mesh) return;
    this.mesh.removeFromParent();
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
  }
}
