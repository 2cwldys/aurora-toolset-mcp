// Pictures for the phone. The page of the hidden browser takes them: one of what is new or shown, and sheets of many small ones, so that a finger can turn a thing that isn't on the phone.
import * as THREE from 'three';
import { called, sorted } from './names.js';
import { Scan } from './scan.js';
import { spot } from './world.js';

const PHOTO = [1080, 864]; // of what is wide
const TALL = [1080, 1350];
const SMALL = [240, 160]; // for the list of all there is
const THING = { frames: 24, columns: 6, size: [576, 720] };
const AREA = { frames: 30, columns: 6, size: [720, 576] };
const WALK = { columns: 6, size: [720, 540] };
const INSIDE = { columns: 1, size: [1080, 864] }; // what one sees first of an area inside
const ROOM = { columns: 1, size: [720, 576], most: 4 }; // the other rooms
const MOVE = { columns: 5, size: [432, 540], most: 6 };
const GOOD = 0.72; // how well a sheet is kept: below that, faces blur
const DARK = 34; // of 255: a picture darker than that gets a little light lent
const NUMBERED = 16; // so many things get a number, if the user has set none
const ALIKE = 2; // and so many of one name
const PARTS = ['head_g', 'torso_g', 'pelvis_g', 'rhand', 'lhand', 'rhand_g', 'lhand_g', 'rshin_g', 'lfoot_g', 'cloak_g'];
const TELLING = ['pause1 cpause1', 'walk cwalk', 'run crun', 'tlknorm', 'ca1slashl 1hslashl 2hslashl nwslashl 2wslashl plslashl ccloseh bowshot', 'greeting', 'open close2open', 'on off2on', 'cdead kdbckdie die'];
const game = ({ x, y, z }) => [x, -z, y].map((v) => Math.round(v * 1000) / 1000);
const short = (v) => Math.round(v * 1000) / 1000;

export class Album {
  /** post(place, name, body): sends something to Python */
  constructor(world, flags, news, post) { Object.assign(this, { world, flags, news, post }); }

  /** photo: "news" or "view" or nothing. album: also the sheets. number: gives the things numbers. put: tags that the user set on the phone -> what Python has to know */
  async take(scene, { photo, album, number, put }) {
    const { world } = this;
    const told = { sheets: [] };
    this.scene = scene;
    this.eye = scene.eye;
    this.pieces = scene.tiles || world.models.length !== 1 ? null : new Map();
    try {
      if (put) told.put = await this.put(put);
      if (number) told.flags = this.number();
      if (photo) told.photo = await this.photo(photo);
      if (album) {
        this.from(null); // all around it no fog hides anything
        for (const room of world.rooms.slice(0, ROOM.most + 1)) told.sheets.push(...await this.room(room, told.sheets.length));
        const lights = scene.fixed ? ['day'] : ['day', 'night'];
        for (const light of lights) told.sheets.push(await this.around(light, scene.fixed));
        if (scene.way?.length > 2) told.sheets.push(await this.walk(scene.way));
        told.sheets.push(...await this.moves());
        if (this.pieces) told.pieces = [...this.pieces.keys()].map((names) => names.split(' '));
      }
    } finally {
      world.renderer.shadowMap.autoUpdate = true;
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

  size([wide, high]) {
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
    pen.drawImage(canvas, x, y, wide, high);
  }

  page(wide, high) {
    const page = Object.assign(document.createElement('canvas'), { width: wide, height: high });
    const pen = page.getContext('2d', { willReadFrequently: true });
    pen.imageSmoothingQuality = 'high';
    return [page, pen];
  }

  /** Lends light to a picture that is too dark to see anything -> whether it did */
  lent(pen, [wide, high]) {
    const dots = pen.getImageData(wide * 0.2, high * 0.2, wide * 0.6, high * 0.6).data;
    let light = 0;
    for (let n = 0; n < dots.length; n += 64) light = light + dots[n] + dots[n + 1] + dots[n + 2];
    const dark = light / (dots.length / 64) / 3 < DARK;
    if (dark) this.world.around.color.addScalar(this.world.light === 'night' ? 0.2 : 0.4);
    return dark;
  }

  keep(page, name, kind, good) {
    return new Promise((done, failed) => {
      page.toBlob((blob) => (blob ? this.post('album', name, blob).then(done, failed) : failed(new Error('The picture is too large for this browser'))), kind, good);
    });
  }

  async photo(how) {
    const { world, news, scene } = this;
    const box = world.box.getSize(new THREE.Vector3());
    const size = how === 'small' ? SMALL : how === 'view' && !scene.tiles && box.y > Math.max(box.x, box.z) * 1.1 ? TALL : PHOTO;
    this.size(size);
    this.view();
    const [room] = world.rooms;
    if (room) this.from([0, 0, 0, 0, 0, 0]); // as wide as an eye sees
    if (room) this.size(size);
    if (room && !world.into(room, size[0] / size[1])) this.from(null);
    if (scene.tiles && !scene.eye) this.near([scene.view?.[0] ?? -28, scene.view?.[1] ?? 38]);
    news.show(how === 'news' ? scene.news ?? {} : {});
    news.go();
    news.frame(60); // the flight is over at once, and so is the light around the new things
    const [page, pen] = this.page(...size);
    this.draw(pen, 0, 0, size);
    if (this.lent(pen, size)) this.draw(pen, 0, 0, size);
    if (how !== 'small') this.names(pen, size, how);
    await this.keep(page, 'photo', 'image/jpeg', 0.74);
    news.clear();
    this.from(this.eye);
    world.lit('day');
    return { size };
  }

  /** What is new gets its name into the picture, for a light around it would hide it. No name lies over another */
  names(pen, [wide, high], how) {
    const { world, scene } = this;
    const rows = how === 'news' ? (scene.news?.marks ?? []).filter(([n]) => scene.things[n]?.name).slice(0, 12).map(([n]) => [scene.things[n].name, this.top(n), -14])
      : (scene.tags ?? []).map(([x, y, z, name]) => [name, spot(x, y, z), 30]);
    const taken = [];
    Object.assign(pen, { font: '600 26px "Segoe UI", sans-serif', textAlign: 'center', lineJoin: 'round', lineWidth: 7, strokeStyle: 'rgb(12 14 20 / 82%)', fillStyle: '#f6f1e4' });
    for (const [name, at, up] of rows) {
      at.project(world.camera);
      if (at.z > 1 || Math.abs(at.x) > 1 || Math.abs(at.y) > 1) continue;
      const half = pen.measureText(name).width / 2 + 8;
      const [x, y] = [Math.min(Math.max((at.x + 1) / 2 * wide, half), wide - half), Math.min(Math.max((1 - at.y) / 2 * high + up, 34), high - 14)];
      if (taken.some(([a, b, c]) => Math.abs(a - x) < c + half && Math.abs(b - y) < 32)) continue;
      taken.push([x, y, half]);
      pen.strokeText(name, x, y);
      pen.fillText(name, x, y);
    }
  }

  /** Looks at an area from there, as near as all its ground fits in. far: from no nearer than that -> how far away it is. Its box would do, but rooms leave most of it empty */
  near([side, down], far = 0) {
    const { world, scene } = this;
    this.ground ??= new Map();
    if (!this.ground.has(scene.id)) {
      this.ground.clear();
      const points = scene.tiles.flatMap(({ spots }) => spots.flatMap(([x, y, z]) => [[-5, -5, 0], [5, -5, 0], [-5, 5, 0], [5, 5, 0], [0, 0, 3]].map(([a, b, c]) => spot(x + a, y + b, z + c))));
      this.ground.set(scene.id, [points, new THREE.Box3().setFromPoints(points).getCenter(new THREE.Vector3())]);
    }
    const [points, middle] = this.ground.get(scene.id);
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
    const { frames, columns, size } = scene.tiles ? AREA : THING;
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
    const wide = world.box.getSize(new THREE.Vector3()).length() / 2 + (scene.tiles ? 20 : 1);
    return this.sheet({ name: light, kind: 'around', word: scene.inside && light === 'day' ? 'From above' : fixed ? 'All around' : light === 'day' ? 'Day' : 'Night', light, frames, columns, size }, look, true, light === 'day' ? [Math.max(0.05, far - wide), far + wide] : 'day');
  }

  /** What one sees of a room who stands in it -> [its sheet of one picture]. n: 0 for the room that matters */
  async room(room, n) {
    const { world } = this;
    const how = n ? ROOM : INSIDE;
    this.from([0, 0, 0, 0, 0, 0]);
    this.size(how.size);
    const there = world.into(room, how.size[0] / how.size[1]);
    const word = room[1] && room[1][0].toUpperCase() + room[1].slice(1);
    const made = there ? [await this.sheet({ name: n ? `room${room[0]}` : 'inside', kind: 'still', word: word || (n ? `Room ${room[0]}` : 'Inside'), frames: 1, ...how }, () => {}, true, [0.3, 80])] : [];
    this.from(null);
    return made;
  }

  async walk(way) {
    const { world } = this;
    this.from([...way[0], 0, 0]);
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
      this.size(MOVE.size);
      const [side = -28, down = 14] = scene.view ?? [];
      this.view([side, down, 1.22]); // room for arms and blades
      const away = world.camera.position.distanceTo(world.controls.target);
      const look = (n) => { for (const model of all) model.at(n / frames * (model.now.seconds || 1)); };
      out.push(await this.sheet({ name: `move${out.length + 1}`, kind: 'move', move: name, word: called(name), seconds: short(seconds), frames, ...MOVE }, look, false, [Math.max(0.05, away - 4), away + 4]));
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
    for (const { n, name, pieces, x, y, eye, open: wide, aspect, move, part, light } of rows) {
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
      const hit = this.touched(x * 2 - 1, 1 - y * 2, name, pieces ?? []);
      out.push(hit && flags.of(hit, n));
      if (hit) {
        flags.show([...flags.rows.filter((one) => one.n !== n), out.at(-1)]);
        const [page, pen] = this.page(...size);
        this.draw(pen, 0, 0, size);
        if (this.lent(pen, size)) this.draw(pen, 0, 0, size);
        flags.draw(pen, ...size);
        out.at(-1).seen = flags.seen(1, 1).filter(([, , , there]) => there).map(([one]) => one.n);
        out.at(-1).shot = `${scene.id}-tag${n}`;
        await new Promise((done, failed) => { page.toBlob((blob) => this.post('picture', `tag${n}`, blob).then(done, failed), 'image/jpeg', 0.86); });
      }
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
    const tags = still ? this.marks().map(({ n }) => ({ n, at: [] })) : [];
    shadowMap.autoUpdate = !still;
    shadowMap.needsUpdate = true;
    for (let n = 0; n < frames; n += 1) {
      const [x, y] = [(n % columns) * size[0], Math.floor(n / columns) * size[1]];
      look(n);
      this.draw(pen, x, y, size);
      if (!n && this.lent(pen, size)) this.draw(pen, x, y, size);
      scan?.take();
      if (tags.length) this.marks().forEach((mark, k) => tags[k].at.push(this.seen(mark, about.kind === 'around')));
      if (n % 6 === 5) await new Promise((done) => { setTimeout(done); });
    }
    this.world.lit(this.world.light);
    await this.keep(page, name, 'image/webp', GOOD);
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

  /** -> [x, y] from 0 to 1, or 0 if one can't see it from here */
  seen({ at }, whole) {
    const { camera, models } = this.world;
    const on = at.clone().project(camera);
    if (on.z > 1 || Math.abs(on.x) > 0.98 || Math.abs(on.y) > 0.98) return 0;
    const way = at.clone().sub(camera.position);
    if (!whole && way.length() > 25) return 0; // on a walk only what is near
    if (whole && !this.scene.tiles) { // whether the thing itself is in the way. In an area one looks from above
      const ray = new THREE.Raycaster(camera.position, way.clone().normalize(), 0, way.length() - 0.12);
      if (models.some((model) => ray.intersectObject(model.root, true).length)) return 0;
    }
    return [short((on.x + 1) / 2), short((1 - on.y) / 2)];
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
      const worth = (n) => (fresh.has(n) ? 200 : 0) + ({ creature: 100, door: -100 }[things[n].is?.[0]] ?? 0) + Math.min(99, large(n));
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
