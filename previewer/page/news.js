// What is new in a picture: it stands in a light for some seconds, and the camera goes there if the user likes to follow
import * as THREE from 'three';
import { spot } from './world.js';

const LASTS = 8; // seconds
const BEAT = 1.6; // seconds from bright to bright
const LONG = 1.5; // seconds of a flight
const TILE = 10; // meters
const NEAR = 0.12; // of half the window's height: a thing that looks so large is seen well enough
const SIDES = [0, 25, -25, 50, -50, 80, -80, 115, -115, 150, -150, 180].map(THREE.MathUtils.degToRad); // from where it is looked at, the nearest first
const SAMPLES = 5; // so many of the new things are looked for
const POINTS = [[0, 0.85, 0], [0, 0.3, 0], [0.8, 0.55, 0], [-0.8, 0.55, 0], [0, 0.55, 0.8], [0, 0.55, -0.8]]; // on each of them: a pillar must not cover half of somebody
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const ray = new THREE.Raycaster();

const COLUMN = new THREE.CylinderGeometry(1, 1, 1, 48, 1, true).translate(0, 0.5, 0);
const WALL = new THREE.PlaneGeometry(TILE, 1).translate(0, 0.5, 0);
const shine = new THREE.ShaderMaterial({
  uniforms: { tint: { value: new THREE.Color('#e8c274') }, light: { value: 0 } },
  vertexShader: 'varying float up; void main() { up = uv.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: 'uniform vec3 tint; uniform float light; varying float up; void main() { float left = 1.0 - up; gl_FragColor = vec4(tint * light * (left * left * 0.55 + smoothstep(0.965, 1.0, left) * 0.6), 1.0); }',
  transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending });

/** Where the camera is that looks at middle: so far away, turned from the south, tilted from the ground */
const eye = ({ middle, turn, tilt, away }) => new THREE.Vector3(Math.sin(turn) * Math.cos(tilt), Math.sin(tilt), Math.cos(turn) * Math.cos(tilt)).multiplyScalar(away).add(middle);

export class News {
  constructor(world) {
    Object.assign(this, { world, group: new THREE.Group(), age: LASTS, box: null, flight: null });
    world.scene.add(this.group);
    world.news = this;
  }

  clear() {
    this.group.clear();
    this.age = LASTS;
    this.box = null;
    this.flight = null;
  }

  /** Light around what is new. marks: [[the number of the thing or -1, x, y, z, the corners [x, y, z] of what is only an outline on the ground, such as a trigger]], tiles: [[x, y, meters up]] */
  show({ marks = [], tiles = [] }) {
    this.clear();
    if (!marks.length && !tiles.length) return;
    this.box = new THREE.Box3();
    const spots = [];
    this.large = tiles.length ? TILE / 2 : 0; // meters from the middle of the largest thing to its edge
    for (const [n, x, y, z, outline] of marks) {
      if (outline) {
        this.around(outline.map((corner) => spot(...corner)), spots);
        continue;
      }
      const box = new THREE.Box3();
      if (this.world.models[n]) box.setFromObject(this.world.models[n].root);
      if (box.isEmpty()) box.setFromCenterAndSize(spot(x, y, z + 0.6), new THREE.Vector3(0.8, 1.2, 0.8)); // a sound or a waypoint has no picture
      this.box.union(box);
      const size = box.getSize(new THREE.Vector3());
      this.large = Math.max(this.large, size.length() / 2);
      const wide = THREE.MathUtils.clamp(Math.hypot(size.x, size.z) * 0.46, 0.35, 6);
      const foot = box.getCenter(new THREE.Vector3()).setY(box.min.y);
      spots.push(POINTS.map(([side, up, deep]) => new THREE.Vector3(side * wide * 0.8, up * size.y, deep * wide * 0.8).add(foot)));
      this.light(COLUMN, foot.setY(foot.y + 0.03), [wide, Math.max(1.4, size.y * 1.25), wide]);
    }
    const own = new Set(tiles.map(([x, y]) => `${x},${y}`));
    for (const [x, y, up] of tiles) {
      this.box.expandByPoint(spot(x * TILE, y * TILE, up)).expandByPoint(spot((x + 1) * TILE, (y + 1) * TILE, up + 2));
      spots.push([spot((x + 0.5) * TILE, (y + 0.5) * TILE, up + 1.5)]);
      for (const [east, north] of [[0, -1], [0, 1], [-1, 0], [1, 0]]) { // only around all of them
        if (!own.has(`${x + east},${y + north}`)) this.light(WALL, spot((x + 0.5 + east / 2) * TILE, (y + 0.5 + north / 2) * TILE, up + 0.05), [1, 3, 1], east ? Math.PI / 2 : 0);
      }
    }
    this.spots = spots.filter((_, n) => n % Math.ceil(spots.length / SAMPLES) === 0).flat();
    this.strong = Math.max(0.35, 1 - marks.length / 40); // many lights are as bright as one
    this.age = 0;
  }

  /** A low fence of light along an outline: nobody sees that ground in the game, and here one has to know where it lies */
  around(corners, spots) {
    const box = new THREE.Box3().setFromPoints(corners);
    this.large = Math.max(this.large, box.getSize(new THREE.Vector3()).length() / 2);
    this.box.union(box.expandByPoint(box.max.clone().setY(box.max.y + 1.2)));
    corners.forEach((from, n) => {
      const way = corners[(n + 1) % corners.length].clone().sub(from);
      this.light(WALL, from.clone().addScaledVector(way, 0.5), [Math.hypot(way.x, way.z) / TILE, 1.2, 1], Math.atan2(-way.z, way.x));
    });
    spots.push([box.getCenter(new THREE.Vector3())]);
  }

  light(form, at, size, turn = 0) {
    const mesh = new THREE.Mesh(form, shine);
    mesh.position.copy(at);
    mesh.scale.set(...size);
    mesh.rotation.y = turn;
    this.group.add(mesh);
  }

  /** How many of the points no wall hides from there */
  free(from) {
    const { ground } = this.world;
    return this.spots.filter((at) => {
      const way = at.clone().sub(from);
      ray.far = way.length() - 0.2;
      ray.set(from, way.normalize());
      return !ground || !ray.intersectObject(ground, true).length;
    }).length;
  }

  /** Whether one sees it well from here */
  get seen() {
    if (!this.box) return true;
    const { camera } = this.world;
    const middle = this.box.getCenter(new THREE.Vector3());
    const at = middle.clone().project(camera);
    return at.z < 1 && Math.abs(at.x) < 0.75 && Math.abs(at.y) < 0.75 && this.large / (camera.position.distanceTo(middle) * this.open) > NEAR && this.free(camera.position) === this.spots.length;
  }

  get open() {
    return Math.tan(THREE.MathUtils.degToRad(this.world.camera.fov / 2));
  }

  /** The camera goes there. It looks from the side it looks from now, or from the nearest one where no wall is in the way, and from above enough */
  go() {
    if (!this.box) return;
    const { camera, controls } = this.world;
    const way = camera.position.clone().sub(controls.target);
    const from = { middle: controls.target.clone(), turn: Math.atan2(way.x, way.z), tilt: Math.atan2(way.y, Math.hypot(way.x, way.z)), away: way.length() };
    const size = Math.max(1.6, this.box.getSize(new THREE.Vector3()).length() / 2);
    const to = { middle: this.box.getCenter(new THREE.Vector3()), tilt: THREE.MathUtils.clamp(from.tilt, 0.7, 1.15),
      away: Math.max(size / this.open * 1.9 / Math.min(1, camera.aspect), controls.minDistance * 1.02) };
    let best = -1;
    for (const side of SIDES) {
      const many = this.free(eye({ ...to, turn: from.turn + side }));
      if (many > best) [best, to.turn] = [many, from.turn + side];
      if (many === this.spots.length) break;
    }
    this.flight = { from, to, share: 0 };
  }

  /** Before each picture. passed: seconds */
  frame(passed) {
    if (this.age < LASTS) {
      this.age += passed;
      const beat = calm.matches ? 0.8 : 0.7 + 0.3 * Math.cos(this.age / BEAT * 2 * Math.PI);
      shine.uniforms.light.value = this.strong * beat * Math.min(1, this.age / 0.4) * Math.max(0, Math.min(1, (LASTS - this.age) / 1.5));
      if (this.age >= LASTS) this.group.clear(); // the box stays: "Show me" still goes there
    }
    if (!this.flight) return;
    const { camera, controls } = this.world;
    const { from, to } = this.flight;
    const share = this.flight.share = calm.matches ? 1 : Math.min(1, this.flight.share + passed / LONG);
    const eased = share * share * (3 - 2 * share);
    const now = Object.fromEntries(['turn', 'tilt', 'away'].map((name) => [name, THREE.MathUtils.lerp(from[name], to[name], eased)]));
    controls.target.lerpVectors(from.middle, to.middle, eased);
    camera.position.copy(eye({ ...now, middle: controls.target }));
    if (share === 1) this.flight = null;
  }
}
