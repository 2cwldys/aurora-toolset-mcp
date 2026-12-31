// A cutscene as players see it: the camera goes where the scene says, people speak, walk and act, and the screen gets dark. Python says what there is, see scenes.REELS and libraries/cutscenes/filming.py, reels():
// { name, when, lasts, black, actors: { number: [x, y, z] }, moments: [{ do, from, for, at, to, on, who, view: [way, down, away, high], ends: the same in the end, ... }] }. The script au_scene does the same in the game.
import * as THREE from 'three';
import { placed, spot } from './world.js';

const WIDE = 55; // degrees: so much the game's own camera sees
const WALKING = ['walk', 'cwalk'];
const RUNNING = ['run', 'crun', 'walk', 'cwalk'];
const WAITING = ['pause1', 'cpause1', 'default'];
const STEP = 0.1;
const HEAD = 2.0;
const SCREEN = 1080; // so many dots high is the screen for which the letters are drawn
const ROW = 32; // the bars are rows of blocks
const BARS = Math.floor(SCREEN * 0.12 / ROW);
const NAMES = '#e9bf62';
const mixed = (a, b, part) => a + (b - a) * part;
const softly = (part) => part * part * (3 - 2 * part); // it sets off and comes to rest, as in the script
/** Where somebody looks who goes from here to there, in degrees from north against the clock */
const towards = ([x, y], [a, b]) => THREE.MathUtils.radToDeg(Math.atan2(-(a - x), b - y));

export class Reel {
  /** messages: draws the texts, pane: the canvas over the picture */
  constructor(world, messages, pane) {
    Object.assign(this, { world, messages, pane, all: [], now: null, sheets: new Map(), dyed: new Map(), turned: () => {} });
  }

  /** Their letters are fetched at once, or the first title would come too late */
  async show(reels) {
    this.stop();
    this.all = reels ?? [];
    const wanted = new Set(this.all.flatMap(({ letters }) => Object.values(letters ?? {}).map(({ picture }) => picture)));
    for (const picture of wanted) if (!this.sheets.has(picture)) this.sheets.set(picture, Object.assign(new Image(), { src: `pictures/${picture}` }));
    await Promise.all([...wanted].map((picture) => this.sheets.get(picture).decode().catch(() => {})));
  }

  /** People and things of the scene: whoever stands nearest to the spot of an actor is meant */
  begin(reel) {
    const { models } = this.world;
    this.now = reel;
    this.actors = new Map(Object.entries(reel.actors).map(([number, at]) => {
      const far = (model) => Math.hypot(...[0, 1].map((n) => (model.about.at?.[n] ?? 1e6) - at[n]));
      const model = models.filter((one) => one.about?.at).sort((a, b) => far(a) - far(b))[0];
      return [number, model && far(model) < 0.6 ? { model, at: [...model.about.at], turn: model.about.turn ?? 0, does: null } : null];
    }).filter(([, one]) => one));
    Object.assign(this, { time: 0, next: 0, shot: null, veil: reel.black ? { from: 1, to: 1, begun: 0, lasts: 0 } : null, texts: [] });
  }

  play(reel) {
    this.stop();
    const { camera, controls } = this.world;
    this.had = { place: camera.position.clone(), target: controls.target.clone(), fov: camera.fov, near: camera.near };
    this.begin(reel);
    Object.assign(controls, { enabled: false });
    this.world.film = this;
    this.lens();
    this.act(0);
    this.turned(reel);
  }

  lens() {
    Object.assign(this.world.camera, { fov: WIDE, near: 0.1 });
    this.world.camera.updateProjectionMatrix();
  }

  /** All as it was before: where they stood, what they did, and from where the user looked */
  stop() {
    if (!this.now) return;
    for (const { model } of this.actors.values()) {
      placed(model.root, model.about);
      if (model.about.start) model.play(model.about.start);
    }
    const { camera, controls } = this.world;
    [this.now, this.world.film, this.held] = [null, null, false];
    controls.enabled = true;
    camera.position.copy(this.had.place);
    controls.target.copy(this.had.target);
    Object.assign(camera, { fov: this.had.fov, near: this.had.near });
    camera.updateProjectionMatrix();
    controls.update();
    this.pane.getContext('2d').clearRect(0, 0, this.pane.width, this.pane.height);
    this.turned(null);
  }

  /** The scene stands still so many seconds after its beginning, for a picture of it */
  at(reel, seconds) {
    this.play(reel);
    this.held = true;
    for (let n = 0; n < Math.round(seconds / STEP); n += 1) {
      this.act(STEP);
      for (const { model } of this.actors.values()) model.update(STEP);
    }
    this.look();
  }

  /** From world.frame(), instead of what the user does with the camera */
  frame(passed) {
    if (!this.held) this.act(passed);
    if (!this.now) return;
    this.look();
    this.paint();
  }

  act(passed) {
    this.time += passed;
    const { moments } = this.now;
    while (this.next < moments.length && moments[this.next].from <= this.time) {
      this.does(moments[this.next]);
      this.next += 1;
    }
    for (const one of this.actors.values()) this.lives(one);
    this.texts = this.texts.filter(({ begun, lasts }) => this.time < begun + lasts);
    if (this.time >= this.now.lasts && !this.held) this.stop();
  }

  moves(one, names, once = false) {
    const name = names.find((wanted) => one.model.moves?.some((move) => move.name === wanted));
    if (name && one.moving !== name) one.model.play(name, once);
    one.moving = name;
  }

  does(moment) {
    const one = this.actors.get(moment.who);
    const goal = (moment.on && this.actors.get(moment.on)?.at) || moment.at;
    if (moment.do === 'shot') this.shot = { ...moment, begun: this.time, at: ((!moment.to && this.actors.get(moment.on)?.at) || moment.at).slice() };
    else if (moment.do === 'dark' || moment.do === 'bright') this.veil = { from: this.veiled(), to: moment.do === 'dark' ? 1 : 0, begun: this.time, lasts: moment.for };
    else if (moment.do === 'text') this.texts.push({ row: moment.shows, begun: this.time, lasts: moment.for || moment.shows.seconds });
    else if (moment.film) this.texts.push({ film: moment.film, begun: this.time, lasts: moment.for });
    else if (moment.do === 'says') this.texts.push({ row: { text: moment.text, how: 'above', chat: false }, over: moment.who, begun: this.time, lasts: moment.for });
    if (!one) return;
    if (moment.do === 'walks') {
      one.does = { from: [...one.at], to: moment.at, begun: this.time, lasts: moment.for };
      one.turn = towards(one.at, moment.at);
      this.moves(one, moment.run ? RUNNING : WALKING);
      return;
    }
    if (goal && Math.hypot(goal[0] - one.at[0], goal[1] - one.at[1]) > 0.2) one.turn = towards(one.at, goal);
    if (moment.move) {
      one.moving = null;
      this.moves(one, [moment.move, `c${moment.move}`]);
      one.does = { begun: this.time, lasts: moment.for };
    }
  }

  /** Whoever walks is somewhere on the way, and whoever has done their part stands again */
  lives(one) {
    if (one.does) {
      const part = Math.min(1, (this.time - one.does.begun) / Math.max(0.1, one.does.lasts));
      if (one.does.to) one.at = one.does.from.map((v, n) => mixed(v, one.does.to[n], part));
      if (part >= 1) {
        one.does = null;
        this.moves(one, WAITING);
      }
    }
    placed(one.model.root, { ...one.model.about, at: one.at, turn: one.turn });
  }

  /** Where the camera is at this moment. In the game it is that of an unseen player, who stands at what is looked at */
  look() {
    const { shot, world } = this;
    if (!shot) return;
    const part = Math.min(1, (this.time - shot.begun) / Math.max(0.1, shot.for));
    const eased = shot.even ? part : softly(part);
    const [way, down, away, high] = shot.view.map((v, n) => mixed(v, shot.ends[n], eased));
    const [x, y, z] = (shot.follow && this.actors.get(shot.on)?.at) || (shot.to ? shot.at.map((v, n) => mixed(v, shot.to[n], part)) : shot.at);
    const [turn, tilt] = [way, down].map(THREE.MathUtils.degToRad);
    world.controls.target.copy(spot(x, y, z + high));
    world.camera.position.copy(world.controls.target).addScaledVector(spot(Math.sin(turn) * Math.cos(tilt), -Math.cos(turn) * Math.cos(tilt), Math.sin(tilt)), away);
    world.camera.lookAt(world.controls.target);
    world.camera.updateMatrixWorld();
  }

  /** The black bars above and below close in, row by row. They have the same rows as in the script, on a screen that is 1080 high */
  bars(pen, wide, high) {
    if (!this.now.bars) return;
    const size = high / SCREEN;
    const rows = Math.min(BARS, Math.floor(this.time / 0.08) + 1);
    pen.fillStyle = '#000';
    pen.fillRect(0, 0, wide, rows * ROW * size);
    pen.fillRect(0, high - rows * ROW * size, wide, rows * ROW * size);
  }

  /** A title or a line of somebody, in the letters that lie in the hak */
  film(pen, { lines, name, below, at, color }, since, lasts, wide, high) {
    const seen = Math.min(1, since / 0.35) * (lasts - since < 1 ? Math.max(0, lasts - since) : 1); // it comes, stays, and goes again
    const size = high / SCREEN;
    const { slot, tall } = this.now.letters[name ? 'small' : 'big'];
    const bar = BARS * ROW;
    const middle = (codes) => Math.round((wide / size - codes.length * slot) / 2);
    const top = name ? SCREEN - (lines.length + Math.floor(bar / tall) + 1) * tall : at === 'top' ? (Math.floor(bar / tall) + 1) * tall : at === 'bottom' ? SCREEN - (lines.length + 1 + Math.floor(bar / tall)) * tall : SCREEN / 2 - Math.floor((lines.length + 1) / 2) * tall;
    const all = [...(name ? [[name, NAMES]] : []), ...lines.map((codes) => [codes, color]), ...(below ? [[below, color]] : [])];
    const page = Object.assign(document.createElement('canvas'), { width: Math.ceil(wide / size), height: all.length * tall }); // whole at first, and then made smaller at once: letter by letter their edges would get rough
    const whole = page.getContext('2d');
    all.forEach(([codes, tint], n) => this.spelled(whole, codes, name ? 'small' : 'big', tint, middle(codes), n * tall));
    pen.save();
    Object.assign(pen, { globalAlpha: seen, imageSmoothingEnabled: true, imageSmoothingQuality: 'high' });
    pen.drawImage(page, 0, (name ? top - tall : top) * size, page.width * size, page.height * size);
    pen.restore();
  }

  /** The letters are white with a dark edge, and get their color as in the game: each dot times the color */
  spelled(pen, codes, kind, color, x, y) {
    const sheet = this.now.letters[kind];
    const picture = this.sheets?.get(sheet.picture);
    if (!picture?.complete || !picture.naturalWidth) return;
    const name = `${sheet.picture} ${color}`;
    if (!this.dyed.has(name)) {
      const page = Object.assign(document.createElement('canvas'), { width: picture.naturalWidth, height: picture.naturalHeight });
      const dye = page.getContext('2d');
      dye.drawImage(picture, 0, 0);
      Object.assign(dye, { globalCompositeOperation: 'multiply', fillStyle: color });
      dye.fillRect(0, 0, page.width, page.height);
      dye.globalCompositeOperation = 'destination-in';
      dye.drawImage(picture, 0, 0);
      this.dyed.set(name, page);
    }
    [...codes].forEach((code, n) => {
      const at = sheet.spots[code];
      if (at) pen.drawImage(this.dyed.get(name), at[0], at[1], sheet.slot, sheet.tall, x + n * sheet.slot, y, sheet.slot, sheet.tall);
    });
  }

  /** How dark it is, 0 to 1 */
  veiled() {
    if (!this.veil) return 0;
    const { from, to, begun, lasts } = this.veil;
    return mixed(from, to, lasts ? Math.min(1, (this.time - begun) / lasts) : 1);
  }

  paint() {
    const { clientWidth, clientHeight } = this.pane;
    const sharp = Math.min(2, window.devicePixelRatio || 1);
    [this.pane.width, this.pane.height] = [clientWidth * sharp, clientHeight * sharp];
    const pen = this.pane.getContext('2d');
    pen.scale(sharp, sharp);
    this.draw(pen, clientWidth, clientHeight);
  }

  /** All that lies over the picture: the dark, and the texts upon it */
  draw(pen, wide, high) {
    const dark = this.veiled();
    if (dark > 0) {
      pen.save();
      Object.assign(pen, { globalAlpha: dark, fillStyle: '#000' });
      pen.fillRect(0, 0, wide, high);
      pen.restore();
    }
    this.bars(pen, wide, high);
    for (const { row, film, over, begun, lasts } of this.texts) {
      if (film) this.film(pen, film, this.time - begun, lasts, wide, high);
      if (film) continue;
      const at = this.actors.get(over)?.at;
      if (over && dark > 0.8) continue;
      this.messages.one(pen, { ...row, how: row.how === 'black' ? 'screen' : row.how, ...(at ? { spot: at, high: HEAD } : {}) }, over ? 0.1 : Math.min(1, (this.time - begun) / lasts), wide, high, [0, 0, wide, high]);
    }
  }
}
