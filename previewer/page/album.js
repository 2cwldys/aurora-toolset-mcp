// Pictures for the phone. The page of the hidden browser takes them: one of what is new or shown, and sheets of many small ones, so that a finger can turn a thing that isn't on the phone.
import * as THREE from 'three';
import { above } from './above.js';
import { bare, tint } from './colored.js';
import { lit } from './inside.js';
import { called, sorted } from './names.js';
import { Scan } from './scan.js';
import { spot } from './world.js';

const PHOTO = [1080, 864]; // of what is wide
const WIDE = [1080, 660]; // of what is very wide, such as six people side by side
const TALL = [1080, 1350];
const SMALL = [240, 160]; // for the list of all there is
const THING = { frames: 24, columns: 6, size: [576, 720] };
const GROUP = { frames: 24, columns: 6, size: [720, 540] };
const AREA = { frames: 20, columns: 5, size: [640, 640] }; // a square is as large as a phone held upright lets it be, and all of one size: else the page jumps under the finger
const WALK = { columns: 6, size: [640, 640] };
const INSIDE = { columns: 1, size: [960, 960] }; // what one sees first of an area inside
const ROOM = { columns: 1, size: [640, 640], most: 4 }; // the other rooms, and all of them from above
const STRIP = 36; // the degrees of the height of what the game shows while an area loads
const UPRIGHT = 64; // degrees that such a picture shows: a square with the 55 of the game shows too little to the sides
const CUT = 3.6; // meters above the floor: what is higher is left out from above, as if one had opened a doll's house. Arches and the tops of walls would lie across the rooms
const MOVE = { columns: 5, size: [432, 540], most: 6 };
const GOOD = 0.72; // how well a sheet is kept: below that, faces blur
const MOST = { photo: 200e3, still: 180e3, around: 480e3, walk: 1200e3, move: 200e3 }; // bytes of each
const LIGHT = { area: { day: 84, night: 54 }, thing: { day: 52, night: 36 } }; // of 255: so bright what is there shall be at least. A phone is looked at in daylight, and candles alone are a black hole there
const MAP = { day: 100, night: 58 }; // so bright is a map of what lies inside
const FILM = { columns: 2, size: [960, 540] }; // moments of a cutscene side by side
const NUMBERED = 16; // so many things get a number, if the user has set none
const ALIKE = 2; // and so many of one name
const PARTS = ['head_g', 'torso_g', 'pelvis_g', 'rhand', 'lhand', 'rhand_g', 'lhand_g', 'rshin_g', 'lfoot_g', 'cloak_g'];
const TELLING = ['pause1 cpause1', 'walk cwalk', 'run crun', 'tlknorm', 'ca1slashl 1hslashl 2hslashl nwslashl 2wslashl plslashl ccloseh bowshot', 'greeting', 'open close2open', 'on off2on', 'cdead kdbckdie die'];
const game = ({ x, y, z }) => [x, -z, y].map((v) => Math.round(v * 1000) / 1000);
const short = (v) => Math.round(v * 1000) / 1000;

export class Album {
  /** post(place, name, body): sends something to Python */
  constructor(world, flags, news, post, reel) { Object.assign(this, { world, flags, news, post, reel }); }

  /** photo: "news" or "view" or "film" or nothing. film: [the number of a cutscene, seconds after its beginning ...]. album: also the sheets. number: gives the things numbers. put: tags that the user set on the phone -> what Python has to know */
  async take(scene, { photo, album, number, put, film }) {
    const { world } = this;
    const told = { sheets: [] };
    this.scene = scene;
    this.eye = scene.eye;
    this.pieces = scene.tiles || world.models.length !== 1 ? null : new Map();
    world.soft = true;
    try {
      if (put) told.put = await this.put(put);
      if (number) told.flags = this.number();
      if (photo === 'film') await this.film(...film);
      else if (photo === 'strip') await (scene.strip?.above ? this.map() : this.strip());
      else if (photo) told.photo = await this.photo(photo);
      if (album) {
        this.from(null); // all around it no fog hides anything
        for (const room of world.stages.slice(0, ROOM.most + 1)) told.sheets.push(...await this.room(room, told.sheets.length));
        const lights = scene.fixed ? ['day'] : ['day', 'night'];
        for (const light of lights) told.sheets.push(await this.around(light, scene.fixed));
        if (world.rooms.length > 1) told.sheets.push(await this.whole());
        if (scene.way?.length > 2) told.sheets.push(await this.walk(scene.way));
        told.sheets.push(...await this.moves());
        if (this.pieces) told.pieces = [...this.pieces.keys()].map((names) => names.split(' '));
      }
    } finally {
      world.renderer.shadowMap.autoUpdate = true;
      world.soft = false;
      this.from(this.eye);
      world.lit('day');
      world.fit();
      world.view();
    }
    return told;
  }

  /** As a player who stands there sees it, or as somebody who looks at the whole */
  from(eye) {
    this.scene.eye = eye;
    this.world.size();
    this.world.lit(this.world.light);
  }

  /** Whether several stand side by side: they need a wide picture */
  get group() {
    const { x, y } = this.world.box.getSize(new THREE.Vector3());
    return !this.scene.tiles && x > y * 1.6;
  }

  size([wide, high]) {
    this.lift = 1;
    const { renderer, camera } = this.world;
    renderer.setPixelRatio(1);
    renderer.setSize(wide * 2, high * 2, false);
    camera.aspect = wide / high;
    camera.clearViewOffset();
    camera.updateProjectionMatrix();
  }

  /** One person stands in the middle and turns there, however long their blade is */
  view(from) {
    const { world, scene } = this;
    world.view(from);
    if (scene.things?.length !== 1 || !world.models[0].named.has('head_g')) return;
    const { camera, controls } = world;
    const aside = spot(...scene.things[0].at).sub(controls.target).setY(0);
    controls.target.add(aside);
    camera.position.add(aside);
    camera.updateMatrixWorld();
  }

  draw(pen, x, y, [wide, high]) {
    const { renderer, scene, camera, canvas } = this.world;
    renderer.render(scene, camera);
    if (this.lift > 1) pen.filter = `brightness(${this.lift})`;
    pen.drawImage(canvas, x, y, wide, high);
    pen.filter = 'none';
  }

  page(wide, high) {
    const page = Object.assign(document.createElement('canvas'), { width: wide, height: high });
    const pen = page.getContext('2d', { willReadFrequently: true });
    pen.imageSmoothingQuality = 'high';
    return [page, pen];
  }

  /** How bright that is which stands there, 0 to 255: the ground around it doesn't count. scan: knows where nothing is */
  bright(pen, [left, top], [wide, high], scan) {
    const { data } = pen.getImageData(left, top, wide, high);
    let [light, many] = [0, 0];
    for (let y = 4; y < high; y += 9) {
      for (let x = 4; x < wide; x += 9) {
        if (scan ? !scan.at(x / wide, y / high)[0] : y < high * 0.3 || x < wide * 0.15 || x > wide * 0.85) continue;
        const n = (y * wide + x) * 4;
        const own = data[n] * 0.3 + data[n + 1] * 0.55 + data[n + 2] * 0.15;
        if (this.calm && Math.abs(own - this.calm) < 3) continue; // the cut through a wall
        light += own;
        many += 1;
      }
    }
    return many ? light / many : 255;
  }

  /** Lends light from all sides to a picture that is too dark for a phone, in the tone that the light there has, made whiter. draws: draws it again. least: how bright it shall be, if not as for a phone */
  lent(pen, at, size, scan, draws, least = 0, white = 0.55) {
    const { around, sun, light } = this.world;
    const goal = least || LIGHT[this.scene.tiles ? 'area' : 'thing'][light === 'night' ? 'night' : 'day'];
    const tone = around.color.clone().add(sun.color);
    tone.multiplyScalar(1 / Math.max(0.01, tone.r, tone.g, tone.b)).lerp(new THREE.Color(1, 1, 1), white);
    let now = this.bright(pen, at, size, scan);
    for (let n = 0; n < 5 && now < goal * 0.95; n += 1) {
      around.color.add(tone.clone().multiplyScalar(Math.min(0.5, 0.05 + (goal - now) / 170)));
      for (const part of ['r', 'g', 'b']) around.color[part] = Math.min(1.15, around.color[part]);
      draws();
      now = this.bright(pen, at, size, scan);
    }
    if (now >= goal * 0.95) return;
    this.lift = Math.min(1.5, goal / Math.max(1, now)); // dark grass stays dark in any light
    draws();
  }

  /** most: bytes, for all of it goes over mobile data. Grass and leaves need three times as many as a wall, so they are kept less well */
  async keep(page, name, kind, good, most) {
    let blob = null;
    for (const share of [1, 0.7, 0.5, 0.38]) {
      blob = await new Promise((done) => { page.toBlob(done, kind, good * share); });
      if (!blob) throw new Error('The picture is too large for this browser');
      if (blob.size <= most) break;
    }
    await this.post('album', name, blob);
  }

  async photo(how) {
    const { world, news, scene } = this;
    const box = world.box.getSize(new THREE.Vector3());
    const size = how === 'small' ? SMALL : how === 'view' && !scene.tiles && box.y > Math.max(box.x, box.z) * 1.1 ? TALL : how === 'view' && this.group ? WIDE : PHOTO;
    this.size(size);
    this.view();
    const [room] = world.stages;
    if (room) this.from([0, 0, 0, 0, 0, 0]); // as wide as an eye sees
    if (room) this.size(size);
    if (room && !world.into(room, size[0] / size[1])) this.from(null);
    if (scene.tiles && !scene.eye) this.near([scene.view?.[0] ?? -28, scene.view?.[1] ?? 38]);
    news.show(how === 'news' ? scene.news ?? {} : {});
    news.go();
    news.frame(60); // the flight is over at once, and so is the light around the new things
    const [page, pen] = this.page(...size);
    this.draw(pen, 0, 0, size);
    this.lent(pen, [0, 0], size, null, () => this.draw(pen, 0, 0, size));
    const looks = this.looks(room);
    if (how !== 'small') this.names(pen, size, how);
    await this.keep(page, 'photo', 'image/jpeg', 0.74, MOST.photo);
    news.clear();
    this.from(this.eye);
    world.lit('day');
    return { size, looks };
  }

  /** The wide strip that the game shows while an area loads, as large as scene.shot says: from within, where one sees most of it, in its own light and fog, and with nothing written on it */
  async strip() {
    const { world, scene } = this;
    const { at, light = 'day' } = scene.strip ?? {};
    const [room] = world.stages;
    world.soft = false; // black is black in the game
    world.light = light;
    this.from([0, 0, 0, 0, 0, 0]);
    this.size(scene.shot);
    world.camera.fov = STRIP;
    world.camera.updateProjectionMatrix();
    if (!room || !world.into(room, scene.shot[0] / scene.shot[1], at ?? null)) throw new Error('Nobody can stand in this area and see something');
    world.misty();
    const [page, pen] = this.page(...scene.shot);
    this.draw(pen, 0, 0, scene.shot);
    const { least, white } = lit(light, scene.inside);
    this.lent(pen, [0, 0], scene.shot, null, () => this.draw(pen, 0, 0, scene.shot), least, white);
    await this.keep(page, 'photo', 'image/jpeg', 0.95, Infinity);
  }

  /** Moments of a cutscene side by side, as players see them: for an agent, who can't watch a film */
  async film(number, ...times) {
    const { world, reel, scene } = this;
    const { columns, size: [wide, high] } = FILM;
    const [page, pen] = this.page(wide * Math.min(columns, times.length), high * Math.ceil(times.length / columns));
    world.soft = false;
    this.size([wide, high]);
    try {
      times.forEach((seconds, n) => {
        reel.at(scene.reels[number], seconds);
        world.camera.aspect = wide / high;
        world.camera.updateProjectionMatrix();
        world.misty();
        const [x, y] = [(n % columns) * wide, Math.floor(n / columns) * high];
        this.draw(pen, x, y, [wide, high]);
        pen.save();
        pen.beginPath();
        pen.rect(x, y, wide, high);
        pen.clip();
        pen.translate(x, y);
        reel.draw(pen, wide, high);
        Object.assign(pen, { font: '600 15px "Segoe UI", sans-serif', textAlign: 'left', fillStyle: '#f4ecd8', strokeStyle: 'rgb(12 14 20 / 85%)', lineWidth: 3.5 });
        const words = `${Math.round(seconds * 10) / 10} s`;
        pen.strokeText(words, 10, high - 12);
        pen.fillText(words, 10, high - 12);
        pen.restore();
      });
    } finally {
      reel.stop();
    }
    await this.keep(page, 'photo', 'image/jpeg', 0.9, Infinity);
  }

  /** A map of an area, see above.js: all of its ground and nothing around it. Inside, what is higher than a person reaches is left out, or arches would lie across the rooms */
  async map() {
    const { world, scene } = this, { above: tiles, light = 'day' } = scene.strip, { least, white } = scene.inside ? { least: MAP[light === 'night' ? 'night' : 'day'], white: 0.9 } : lit(light, false); // inside one looks for walls and doors on it, and candles color all alike
    world.light = light;
    this.lift = 1;
    this.from(null);
    const { tops, close } = world.opened(scene.inside ? CUT : 0), [, behind] = world.softly(); // rock and the tops of walls are left empty, as where no tile is
    this.calm = [0.3, 0.55, 0.15].reduce((sum, share, n) => sum + share * parseInt(behind.slice(1 + n * 2, 3 + n * 2), 16), 0);
    try {
      const draws = () => above(world, tiles, { aside: [this.news.group, world.person?.root, world.grid, world.shade, ...tops], fine: Math.max(...tiles) > 16 ? 1 : 2, behind });
      const page = draws(), pen = page.getContext('2d', { willReadFrequently: true });
      this.lent(pen, [0, 0], [page.width, page.height], null, () => pen.drawImage(draws(), 0, 0), least, white);
      await this.keep(page, 'photo', 'image/jpeg', 0.92, Infinity);
    } finally {
      this.calm = 0;
      close();
    }
  }

  /** What can be measured of this picture, so that a test sees when it gets worse: how many of the people one sees of how many there are, the share of the height that the tallest takes, and the share
      of the picture that a wall right before the eye takes. room: whose people count, or nothing for all */
  looks(room) {
    const { world, scene } = this;
    const { camera } = world;
    const own = room && new Set(room[2].map(String));
    let [seen, all, tall] = [0, 0, 0];
    (scene.things ?? []).forEach(({ is, at }, n) => {
      const body = is ? is[0] === 'creature' : world.models[n]?.named?.has('head_g');
      if (!body || own && !own.has(`${Math.floor(at[0] / 10)},${Math.floor(at[1] / 10)}`)) return;
      all += 1;
      const { min, max } = new THREE.Box3().setFromObject(world.models[n].root);
      const [foot, head] = [min.y, max.y].map((y) => new THREE.Vector3((min.x + max.x) / 2, y, (min.z + max.z) / 2));
      const chest = foot.clone().lerp(head, 0.75);
      const [low, high, middle] = [foot, head, chest].map((spot) => spot.clone().project(camera));
      if (middle.z > 1 || Math.abs(middle.x) > 0.97 || Math.abs(middle.y) > 0.97 || world.ground && world.hidden(camera.position, chest) !== Infinity) return;
      seen += 1;
      tall = Math.max(tall, Math.min(1, high.y) / 2 - Math.max(-1, low.y) / 2);
    });
    const [from, to] = [camera.position.clone(), world.controls.target.clone()];
    return { people: [seen, all], tall: short(tall), blocked: room ? short(world.blocked(from, to)) : 0 };
  }

  /** What is new gets its name into the picture, for a light around it would hide it. No name lies over another */
  names(pen, [wide, high], how) {
    const { world, scene } = this;
    const fresh = how === 'news' ? (scene.news?.marks ?? []).filter(([n]) => scene.things[n]?.name).slice(0, 12).map(([n]) => [scene.things[n].name, this.top(n), -14]) : [];
    const rows = [...fresh, ...(scene.tags ?? []).map(([x, y, z, name]) => [name, spot(x, y, z), 30])];
    const taken = [];
    Object.assign(pen, { font: '600 26px "Segoe UI", sans-serif', textAlign: 'center', lineJoin: 'round', lineWidth: 7, strokeStyle: 'rgb(12 14 20 / 82%)' });
    for (const [said, at, up] of rows) {
      const name = bare(said);
      at.project(world.camera);
      if (at.z > 1 || Math.abs(at.x) > 1 || Math.abs(at.y) > 1) continue;
      const half = pen.measureText(name).width / 2 + 8;
      const x = Math.min(Math.max((at.x + 1) / 2 * wide, half), wide - half);
      const first = Math.min(Math.max((1 - at.y) / 2 * high + up, 34), high - 14);
      const y = [0, 32, 64, 96, -32, -64, -96].map((away) => first + away) // above it, too: things that stand low in the picture have no room below
        .find((one) => one >= 34 && one <= high - 14 && !taken.some(([a, b, c]) => Math.abs(a - x) < c + half && Math.abs(b - one) < 32));
      if (y === undefined) continue;
      taken.push([x, y, half]);
      pen.strokeText(name, x, y);
      pen.fillStyle = tint(said, '#f6f1e4');
      pen.fillText(name, x, y);
    }
  }

  /** Looks at an area from there, as near as all its ground fits in. far: from no nearer than that -> how far away it is. Its box would do, but rooms leave most of it empty */
  near([side, down], far = 0, all = false) {
    const { world, scene } = this;
    this.ground ??= new Map();
    const [room] = all ? [] : world.rooms;
    const key = `${scene.id} ${room?.[0] ?? ''}`;
    if (!this.ground.has(key)) {
      if (this.ground.size > 4) this.ground.clear();
      const own = room && new Set(room[2].map(String)); // of several rooms that one which matters fills the picture, or nobody sees anything
      const points = scene.tiles.flatMap(({ spots }) => spots.filter(([x, y]) => !own || own.has(`${Math.floor(x / 10)},${Math.floor(y / 10)}`)).flatMap(([x, y, z]) => [[-5, -5, 0], [5, -5, 0], [-5, 5, 0], [5, 5, 0], [0, 0, 3]].map(([a, b, c]) => spot(x + a, y + b, z + c))));
      this.ground.set(key, [points, new THREE.Box3().setFromPoints(points).getCenter(new THREE.Vector3())]);
    }
    const [points, middle] = this.ground.get(key);
    const { camera, controls } = world;
    const [turn, tilt] = [side, down].map(THREE.MathUtils.degToRad);
    const to = new THREE.Vector3(Math.sin(turn) * Math.cos(tilt), Math.sin(tilt), Math.cos(turn) * Math.cos(tilt));
    const right = new THREE.Vector3(Math.cos(turn), 0, -Math.sin(turn));
    const up = new THREE.Vector3().crossVectors(to, right);
    const open = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * 0.95;
    const way = new THREE.Vector3();
    const away = points.reduce((most, point) => {
      way.copy(point).sub(middle);
      return Math.max(most, way.dot(to) + Math.max(Math.abs(way.dot(right)) / (open * camera.aspect), Math.abs(way.dot(up)) / open));
    }, far);
    controls.target.copy(middle);
    camera.position.copy(middle).addScaledVector(to, away);
    camera.lookAt(middle);
    camera.updateMatrixWorld();
    return away;
  }

  async around(light, fixed) {
    const { world, scene } = this;
    const { frames, columns, size } = scene.tiles ? AREA : this.group ? GROUP : THING;
    this.size(size);
    world.lit(light);
    const down = scene.tiles ? Math.max(30, scene.view?.[1] ?? 38) : scene.view?.[1] ?? 14;
    const side = scene.view?.[0] ?? -28;
    const sides = Array.from({ length: frames }, (_, n) => side + n * 360 / frames);
    const far = Math.max(...sides.map((one) => { if (scene.tiles) return this.near([one, down]); this.view([one, down]); return world.camera.position.distanceTo(world.controls.target); })); // else it would grow and shrink while it turns
    const look = (n) => {
      if (scene.tiles) { this.near([sides[n], down], far); return; }
      this.view([sides[n], down]);
      const { camera, controls } = world;
      camera.position.sub(controls.target).setLength(far).add(controls.target);
      camera.updateMatrixWorld();
    };
    const wide = world.box.getSize(new THREE.Vector3()).length() / (world.rooms.length > 1 ? 1 : 2) + (scene.tiles ? 20 : 1); // the middle of a room may be at the edge of it all
    const close = this.opened(scene.inside ? CUT : 0);
    this.lift = 1;
    const made = await this.sheet({ name: light, kind: 'around', word: scene.tiles && light === 'day' && (scene.inside || world.stages.length) ? 'From above' : fixed ? 'All around' : light === 'day' ? 'Day' : 'Night', light, frames, columns, size, ...(scene.inside ? { cut: true } : {}) }, look, true, light === 'day' ? [Math.max(scene.tiles ? 1 : 0.05, far - wide), far + wide] : 'day');
    close();
    return made;
  }

  opened(high) {
    const { close, calm } = this.world.opened(high);
    this.calm = calm;
    return () => { this.calm = 0; close(); };
  }

  /** All rooms at once from high above, as on a plan */
  async whole() {
    const { world } = this;
    this.size(ROOM.size);
    world.lit('day');
    const close = this.opened(CUT);
    const far = this.near([0, 66], 0, true);
    const made = await this.sheet({ name: 'whole', kind: 'still', word: 'All rooms', frames: 1, ...ROOM, cut: true }, () => {}, true, [Math.max(1, far - world.wide * 2), far + world.wide * 2]);
    close();
    return made;
  }

  /** What one sees of a room who stands in it -> [its sheet of one picture]. n: 0 for the room that matters */
  async room(room, n) {
    const { world } = this;
    const how = n ? ROOM : INSIDE;
    this.from([0, 0, 0, 0, 0, 0]);
    world.camera.fov = UPRIGHT;
    this.size(how.size);
    const there = world.into(room, how.size[0] / how.size[1]);
    const word = room[1] && room[1][0].toUpperCase() + room[1].slice(1);
    const made = there ? [await this.sheet({ name: n ? `room${room[0]}` : 'inside', kind: 'still', word: word || (n ? `Room ${room[0]}` : this.scene.inside ? 'Inside' : 'Up close'), frames: 1, ...how }, () => {}, true, [0.3, 80])] : [];
    this.from(null);
    return made;
  }

  async walk(way) {
    const { world } = this;
    this.from([...way[0], 0, 0]);
    world.camera.fov = UPRIGHT;
    this.size(WALK.size);
    const look = (n) => {
      const [x, y, z, turn] = way[n];
      const angle = THREE.MathUtils.degToRad(turn);
      world.camera.position.copy(spot(x, y, z + 1.7));
      world.camera.lookAt(spot(x - Math.sin(angle) * 4, y + Math.cos(angle) * 4, z + 1.35));
      world.camera.updateMatrixWorld();
    };
    const made = await this.sheet({ name: 'walk', kind: 'walk', word: 'Walk through', frames: way.length, ...WALK }, look, true, [0.3, 80]);
    this.from(null);
    return made;
  }

  async moves() {
    const { world, scene } = this;
    const mover = scene.tiles ? null : world.models.find((model) => model.moves.length > 1);
    if (!mover) return [];
    const there = mover.moves.map(({ name }) => name);
    const first = TELLING.map((names) => names.split(' ').find((name) => there.includes(name))).filter(Boolean);
    world.lit('day');
    const out = [];
    for (const name of [...new Set([...first, ...sorted(there).known])].slice(0, MOVE.most)) {
      const all = world.models.filter((model) => model.moves.some((move) => move.name === name));
      for (const model of all) {
        model.mixer.stopAllAction(); // else it would glide over from the last one
        model.now = null;
        model.play(name);
      }
      const seconds = all[0].now.seconds || 1;
      const frames = THREE.MathUtils.clamp(Math.round(seconds * 10), 6, 20);
      const size = this.group ? [540, 405] : MOVE.size;
      this.size(size);
      const [side = -28, down = 14] = scene.view ?? [];
      this.view([side, down, 1.22]); // room for arms and blades
      const away = world.camera.position.distanceTo(world.controls.target);
      const look = (n) => { for (const model of all) model.at(n / frames * (model.now.seconds || 1)); };
      out.push(await this.sheet({ name: `move${out.length + 1}`, kind: 'move', move: name, word: called(name), seconds: short(seconds), frames, ...MOVE, size }, look, false, [Math.max(0.05, away - 4), away + 4]));
    }
    this.stand();
    return out;
  }

  /** Everybody is as at the beginning */
  stand() {
    for (const model of this.world.models) {
      model.mixer.stopAllAction();
      model.now = null;
      if (model.about.start) model.play(model.about.start);
    }
  }

  /** Real tags of what a finger touched on the phone: it looks from exactly there, at exactly that point. rows: [{n, name, pieces of that name, x and y from 0 to 1, eye, open, aspect, move, part of it, light}] -> what
      Python has to keep of each, or null where nothing is, and where that is no picture shows it either */
  async put(rows) {
    const { world, flags, scene } = this;
    const { camera } = world;
    const out = [];
    const open = camera.fov;
    for (const { n, name, pieces, x, y, eye, open: wide, aspect, move, part, light, cut } of rows) {
      this.from(null);
      const size = aspect > 1 ? [720, Math.round(720 / aspect)] : [Math.round(720 * aspect), 720];
      this.size(size);
      const all = world.models.filter((model) => move && model.moves.some((one) => one.name === move));
      for (const model of all) {
        model.mixer.stopAllAction();
        model.now = null;
        model.play(move);
        model.at(part * (model.now.seconds || 1));
      }
      world.lit(light === 'night' ? 'night' : 'day');
      camera.fov = THREE.MathUtils.radToDeg(Math.atan(wide)) * 2;
      camera.aspect = aspect;
      camera.position.fromArray(eye);
      camera.quaternion.fromArray(eye, 3);
      camera.updateProjectionMatrix();
      camera.updateMatrixWorld();
      world.scene.updateMatrixWorld(true);
      const close = this.opened(cut ? CUT : 0); // it was tagged where the arches are left out
      const hit = this.touched(x * 2 - 1, 1 - y * 2, name, pieces ?? []);
      out.push(hit && flags.of(hit, n));
      if (hit) {
        flags.show([...flags.rows.filter((one) => one.n !== n), out.at(-1)]);
        const [page, pen] = this.page(...size);
        this.draw(pen, 0, 0, size);
        this.lent(pen, [0, 0], size, null, () => this.draw(pen, 0, 0, size));
        flags.draw(pen, ...size);
        out.at(-1).seen = flags.seen(1, 1).filter(([, , , there]) => there).map(([one]) => one.n);
        out.at(-1).shot = `${scene.id}-tag${n}`;
        await new Promise((done, failed) => { page.toBlob((blob) => this.post('picture', `tag${n}`, blob).then(done, failed), 'image/jpeg', 0.86); });
      }
      close();
      if (all.length) this.stand();
    }
    camera.fov = open;
    return out;
  }

  /** What the finger meant. The page of the phone knows it only roughly and has said a name, so right beside the point that thing counts */
  touched(x, y, name, pieces) {
    const { world, scene } = this;
    const first = world.under(x, y);
    const named = (hit) => (pieces.length ? pieces.includes(hit?.part.join(' ')) : scene.things?.[hit?.thing]?.name === name);
    if (named(first) || !pieces.length && !scene.things?.some((one) => one.name === name)) return first;
    for (const far of [0.02, 0.04, 0.06]) { // a cell of its grid is so wide
      for (let n = 0; n < 8; n += 1) {
        const hit = world.under(x + far * Math.cos(n * Math.PI / 4), y + far * Math.sin(n * Math.PI / 4));
        if (named(hit)) return hit;
      }
    }
    return first;
  }

  /** Many pictures beside each other. look(n) sets up each. still: only the camera moves, so shadows stay, and tags are told. near, far: what lies between them can get a
      tag of the user on the phone, see scan.js. Or the name of the sheet that knows it, for by night all stands where it did */
  async sheet({ name, columns, frames, size, most, ...about }, look, still, reach) {
    const scan = Array.isArray(reach) ? new Scan(this.world, size, reach, this.pieces) : null;
    const { shadowMap } = this.world.renderer;
    const rows = Math.ceil(frames / columns);
    const [page, pen] = this.page(size[0] * columns, size[1] * rows);
    const tags = !still ? [] : scan ? this.marks().map(({ n }) => ({ n, at: [] })) : this.tagged; // by night all stands where it did
    this.tagged = tags;
    shadowMap.autoUpdate = !still;
    shadowMap.needsUpdate = true;
    for (let n = 0; n < frames; n += 1) {
      const [x, y] = [(n % columns) * size[0], Math.floor(n / columns) * size[1]];
      look(n);
      this.draw(pen, x, y, size);
      scan?.take();
      if (!n) this.lent(pen, [x, y], size, scan, () => this.draw(pen, x, y, size));
      if (scan && tags.length) this.marks().forEach((mark, k) => tags[k].at.push(this.seen(mark, about.kind === 'around', scan)));
      if (n % 6 === 5) await new Promise((done) => { setTimeout(done); });
    }
    this.world.lit(this.world.light);
    await this.keep(page, name, 'image/webp', GOOD, MOST[about.kind]);
    return { name, frames, columns, rows, size, ...about, scan: scan ? await scan.done() : reach, tags: tags.filter(({ at }) => at.some(Boolean)) };
  }

  top(n) {
    const box = new THREE.Box3().setFromObject(this.world.models[n].root);
    return box.isEmpty() ? spot(...this.scene.things[n].at) : box.getCenter(new THREE.Vector3()).setY(box.max.y);
  }

  /** Where the numbers stand: over a thing, or exactly there */
  marks() {
    return this.flags.all.map((flag) => {
      if (!flag.auto || flag.on || !this.world.models[flag.thing]) return { n: flag.n, at: this.flags.spot(flag) };
      flag.over ??= this.top(flag.thing);
      return { n: flag.n, at: flag.over.clone() };
    });
  }

  /** -> [x, y from 0 to 1, how far away], or 0 if one can't see it from here */
  seen({ at }, whole, scan) {
    const { camera, models } = this.world;
    const deep = -at.clone().applyMatrix4(camera.matrixWorldInverse).z;
    const on = at.clone().project(camera);
    if (on.z > 1 || Math.abs(on.x) > 0.98 || Math.abs(on.y) > 0.98) return 0;
    const way = at.clone().sub(camera.position);
    if (!whole && way.length() > 25) return 0; // on a walk only what is near
    if (whole && !this.scene.tiles) { // whether the thing itself is in the way. In an area one looks from above
      const ray = new THREE.Raycaster(camera.position, way.clone().normalize(), 0, way.length() - 0.12);
      if (models.some((model) => ray.intersectObject(model.root, true).length)) return 0;
    }
    const [x, y] = [(on.x + 1) / 2, (1 - on.y) / 2];
    if (this.scene.tiles && [-0.012, 0.012].every((aside) => scan.at(x + aside, y)[1] < deep - 0.6)) return 0; // behind a wall, or behind something large
    return [short(x), short(y), short(deep)];
  }

  /** Numbers for what is there, so that somebody without a mouse can say "make #3 bigger". Those of the user stay alone -> the rows as Python keeps them */
  number() {
    const { flags, world, scene } = this;
    if (flags.all.some(({ auto }) => !auto)) return undefined;
    const rows = flags.rows;
    const next = () => Math.max(0, ...rows.map(({ n }) => n)) + 1;
    const add = (more) => rows.push({ n: next(), words: '', up: [0, 0, 1], look: '', part: [], auto: true, ...more });
    const things = scene.things ?? [];
    const single = things.length === 1 ? world.models[0] : null;
    if (single?.named.has('head_g')) {
      if (!rows.length) this.parts().forEach(add);
    } else {
      const known = new Set(rows.map(({ thing }) => thing));
      const fresh = new Set((scene.news?.marks ?? []).map(([n]) => n));
      const large = (n) => new THREE.Box3().setFromObject(world.models[n].root).getSize(new THREE.Vector3()).length();
      const worth = (n) => (fresh.has(n) ? 200 : 0) + ({ creature: 100, coming: 50, door: -100 }[things[n].is?.[0]] ?? 0) + Math.min(99, large(n));
      const many = {};
      const ordered = things.map((_, n) => n).filter((n) => things[n].name).map((n) => [n, worth(n)]).sort((a, b) => (scene.tiles ? b[1] - a[1] : a[0] - b[0]));
      for (const [thing] of ordered) {
        many[things[thing].name] = (many[things[thing].name] ?? 0) + 1;
        if (rows.length < NUMBERED && !known.has(thing) && many[things[thing].name] <= ALIKE) add({ thing, at: things[thing].at });
      }
      if (!things.some(({ name }) => name)) for (const [a, b, c, d] of (scene.places ?? []).slice(0, NUMBERED)) add({ at: [(a + c) / 2, (b + d) / 2, 0] });
    }
    flags.show(rows);
    return rows;
  }

  /** The pieces of somebody, each where one sees it from the front */
  parts() {
    const { world } = this;
    this.size(THING.size);
    world.view();
    const found = new Map();
    for (let y = -0.95; y < 1; y += 0.05) {
      for (let x = -0.8; x < 0.81; x += 0.05) {
        const hit = world.under(x, y);
        const part = hit?.thing === 0 && hit.part.map((name) => name.toLowerCase()).find((name) => PARTS.includes(name));
        if (part) found.set(part, [...found.get(part) ?? [], [x, y, hit]]);
      }
    }
    return PARTS.filter((part) => found.has(part)).map((part) => {
      const all = found.get(part);
      const [mx, my] = [0, 1].map((k) => all.reduce((sum, one) => sum + one[k], 0) / all.length);
      const [, , hit] = all.reduce((best, one) => (Math.hypot(one[0] - mx, one[1] - my) < Math.hypot(best[0] - mx, best[1] - my) ? one : best));
      return { at: game(hit.at), up: game(hit.up), look: hit.look, part: hit.part, thing: 0, on: { mesh: hit.mesh, face: hit.face, share: hit.share } };
    }).slice(0, 10);
  }
}
