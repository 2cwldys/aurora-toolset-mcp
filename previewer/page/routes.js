// Ways over the ground: who walks where, each in a color of its own, with a light that walks along. They are seen through roofs and walls, for one asks for them to see where they lead.
import * as THREE from 'three';

export const COLORS = ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef']; // in this order neighbors can be told apart, by the color-blind, too. Red is for what is wrong
const [WRONG, EDGE, PALE] = ['#ff4b4b', '#0c1017', '#ffffff'];
const [WIDE, ROUND, OVER] = [0.34, 0.62, 0.12]; // meters: a way, a station, and how far above the ground both lie
const [PACE, WAITS] = [1.75, 1]; // meters a second, and seconds at each station, as the game has them
const up = new THREE.Vector3(0, 1, 0);
const spot = ([x, y, z]) => new THREE.Vector3(x, z + OVER, -y);

export const color = (n) => COLORS[n % COLORS.length];

const flat = (shade, opacity = 1) => new THREE.MeshBasicMaterial({ color: shade, transparent: true, opacity, depthTest: false, depthWrite: false, side: THREE.DoubleSide, fog: false, toneMapped: false });

/** A band along these spots. dashed: every second meter of it, as for a way that somebody walks only by night */
function band(spots, wide, dashed) {
  const sides = spots.map((at, n) => {
    const along = spots[Math.min(n + 1, spots.length - 1)].clone().sub(spots[Math.max(n - 1, 0)]).setY(0).normalize();
    const across = along.cross(up).multiplyScalar(wide / 2);
    return [at.clone().add(across), at.clone().sub(across)];
  });
  const at = sides.slice(1).flatMap(([c, d], n) => (dashed && n % 2 ? [] : [sides[n][0], sides[n][1], c, c, sides[n][1], d]));
  return new THREE.BufferGeometry().setFromPoints(at);
}

const disc = (at, wide) => new THREE.CircleGeometry(wide, 28).rotateX(-Math.PI / 2).translate(at.x, at.y, at.z);

/** Where somebody looks who stands there: a wedge at the edge of the disc. turn: degrees from north against the clock */
function wedge(at, turn) {
  const [ahead, half] = [ROUND * 1.95, ROUND * 0.62];
  const shape = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(-half, 0, -ROUND * 0.95), new THREE.Vector3(half, 0, -ROUND * 0.95), new THREE.Vector3(0, 0, -ahead)]);
  return shape.rotateY(turn * Math.PI / 180).translate(at.x, at.y, at.z);
}

export class Routes {
  /** rows: the lines of a scene, see scenes.LINES */
  constructor(rows) {
    this.group = new THREE.Group();
    this.walkers = [];
    rows.forEach(({ ways = [], gaps = [], stops = [], lost = [], night }, n) => {
      const shade = color(n);
      for (const way of ways) this.line(way.map(spot), shade, night);
      for (const gap of gaps) this.line(gap.map(spot), WRONG, true);
      for (const [x, y, z, , turn] of stops) {
        const at = spot([x, y, z]);
        this.put(disc(at, ROUND * 1.22), EDGE, 7, 0.8);
        if (turn !== undefined) this.put(wedge(at, turn), shade, 8);
        this.put(disc(at, ROUND), shade, 8);
        this.put(disc(at, ROUND * 0.45), night ? EDGE : PALE, 9);
      }
      for (const [x, y, z] of lost) {
        const at = spot([x, y, z]);
        for (const side of [1, -1]) {
          const ends = [-1, 1].map((end) => at.clone().add(new THREE.Vector3(end * ROUND, 0, end * side * ROUND)));
          this.put(band(ends, WIDE * 1.7), EDGE, 7, 0.8);
          this.put(band(ends, WIDE), WRONG, 8);
        }
      }
      if (ways.length) this.walkers.push(this.walker(ways, shade));
    });
    this.update(0);
  }

  put(shape, shade, order, opacity) {
    const mesh = new THREE.Mesh(shape, flat(shade, opacity));
    mesh.renderOrder = order;
    mesh.raycast = () => {}; // a click goes to what stands there
    this.group.add(mesh);
    return mesh;
  }

  line(spots, shade, dashed) {
    if (spots.length < 2) return;
    this.put(band(spots, WIDE * 1.8), EDGE, 5, 0.62);
    this.put(band(spots, WIDE, dashed), shade, 6);
  }

  /** The light that goes there and back, and rests at each station, as the script of the game has it */
  walker(ways, shade) {
    const steps = [];
    let time = 0;
    ways.forEach((way, first) => {
      const spots = way.map(spot);
      steps.push({ time, at: spots[0] });
      time += first ? WAITS : WAITS / 2; // both ends are passed twice, there and back
      steps.push({ time, at: spots[0] });
      for (let n = 1; n < spots.length; n += 1) steps.push({ time: time += spots[n].distanceTo(spots[n - 1]) / PACE, at: spots[n] });
    });
    const mesh = this.put(new THREE.SphereGeometry(0.3, 20, 14), PALE, 10);
    const edge = this.put(new THREE.SphereGeometry(0.42, 20, 14), shade, 9);
    return { steps, long: time + WAITS / 2, marks: [mesh, edge] };
  }

  update(seconds) {
    this.time = (this.time ?? 0) + seconds;
    for (const { steps, long, marks } of this.walkers) {
      const gone = this.time % (2 * long);
      const now = gone < long ? gone : 2 * long - gone;
      const n = steps.findIndex(({ time }) => time > now);
      const [from, to] = n < 1 ? [steps.at(-1), steps.at(-1)] : [steps[n - 1], steps[n]];
      const at = from.at.clone().lerp(to.at, to.time > from.time ? (now - from.time) / (to.time - from.time) : 0);
      for (const mark of marks) mark.position.set(at.x, at.y + 0.3, at.z);
    }
  }

  gone() {
    this.group.removeFromParent();
    this.group.traverse((mesh) => { mesh.geometry?.dispose(); mesh.material?.dispose(); });
  }
}
