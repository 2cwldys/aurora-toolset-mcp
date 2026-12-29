// Who comes along with somebody who plays: whom a script has made a henchman (libraries/gamescripts/comrades.py). They go where the player has gone, so they come around each corner and through each door, and stop a little
// behind. In the next area they stand beside the player, and whoever is sent away stays where they are
const CLOSE = 1.6; // meters behind the player, and each further one so much more
const ASIDE = 0.9; // and so much to the left or to the right of where the player went, or they would stand between the player and whoever looks
const EACH = 0.3; // so often the player leaves a trace
const HURRY = 4; // meters: whoever is farther behind runs, and as soon as the player does
const QUICK = 2.5; // meters in a second: so the player runs
const FASTER = 1.25; // and a little quicker than the player, or they would never catch up
const SAME = 3; // meters between where they stand here and where the engine has them
const TURNS = 8; // how quickly they turn to where they go

const far = ([x1, y1], [x2, y2]) => Math.hypot(x1 - x2, y1 - y2);

export class Comrades {
  /** paces: [walking, running], in meters a second */
  constructor(play, paces) {
    Object.assign(this, { play, paces, all: new Map(), stayed: new Map(), last: null });
  }

  /** Another game, or another area */
  anew() {
    this.all.clear();
    this.last = this.was = null;
  }

  its(key) { return key.slice(this.play.area.length + 1); }

  /** They look for the way anew: they stood still while the player went on */
  finds() {
    this.last = this.was = null;
    for (const one of this.all.values()) one.way = null;
  }

  /** keys: those who come along by now */
  shows(keys = []) {
    const { play } = this;
    for (const [key, one] of this.all) {
      if (keys.includes(key)) continue;
      this.all.delete(key);
      if (one.at) { this.stayed.set(key, one.at); play.frees(key, one.at); } else if (key.startsWith(`${play.area}/`)) play.floor.free.delete(this.its(key));
    }
    for (const key of keys) {
      if (this.all.has(key)) continue;
      this.all.set(key, { at: null, way: null, does: '', turn: 0 });
      this.stayed.delete(key);
      if (key.startsWith(`${play.area}/`)) play.fights.takes(key).catch(play.wrong); // what stands in an area can't walk unless it has to
    }
  }

  /** The picture was drawn anew, and with it whoever stands in it */
  again() {
    const { play } = this;
    for (const [key, one] of this.all) {
      const model = play.came.get(key) ?? play.modelOf(key);
      one.does = '';
      if (one.at && model) this.stands(key, one, model); // while the world is frozen nobody else would put them there
      if (key.startsWith(`${play.area}/`)) play.fights.takes(key).catch(play.wrong);
    }
  }

  /** The player was put somewhere else, and they with them */
  jumps() {
    const { play } = this;
    this.last = this.was = null;
    [...this.all.values()].forEach((one, n) => {
      const back = play.turn + Math.PI, near = play.floor.near(play.at[0] + Math.cos(back) * CLOSE * (n + 1), play.at[1] + Math.sin(back) * CLOSE * (n + 1), 2);
      Object.assign(one, { at: this.beside((near ?? play.at).slice(0, 2), n + 1), way: [], turn: play.turn - Math.PI / 2 });
    });
  }

  /** A little to one side of a spot on the way of the player, if somebody can stand there. n: the first goes on the right, the second on the left */
  beside([x, y], n) {
    const { floor, turn } = this.play, side = turn + (n % 2 ? -1 : 1) * Math.PI / 2, there = [x + Math.cos(side) * ASIDE, y + Math.sin(side) * ASIDE];
    return floor.up(...there) === undefined || floor.blocks(...there) ? [x, y] : there;
  }

  /** Where somebody stands of whom the engine says that they are there: they may have stopped a step beside it */
  place(key, at) {
    const here = this.all.get(key)?.at ?? this.stayed.get(key);
    return here && far(here, at) < SAME ? [...here, at[2]] : at;
  }

  frame(passed) {
    const { play } = this, you = play.at.slice(0, 2);
    if (!this.all.size) return;
    const steps = !this.last || far(this.last, you) > EACH, quick = Boolean(this.was) && far(this.was, you) > QUICK * passed;
    this.was = you;
    if (steps) this.last = you;
    let n = 0;
    for (const [key, one] of this.all) {
      const model = play.came.get(key) ?? play.modelOf(key), room = CLOSE * ++n;
      if (!model || model.root.userData.gone) continue;
      one.at ??= play.placeOf(key);
      if (!one.way) { play.floor.free.add(this.its(key)); one.way = play.floor.way(one.at, you) ?? [you]; } // from where they stood
      else if (steps) one.way.push(this.beside(you, n));
      let left = one.way.reduce(([sum, from], to) => [sum + far(from, to), to], [0, one.at])[0] - room;
      const goes = left > (one.goes ? 0.05 : 0.5), runs = left > (one.runs || quick ? 0.5 : HURRY), pace = runs ? this.paces[1] * FASTER : this.paces[0]; // not each little step of the player is one of theirs
      Object.assign(one, { goes, runs: goes && runs });
      if (goes) this.steps(one, Math.min(left, passed * pace), passed);
      if (play.heads?.key === key) { one.does = ''; continue; } // the picture of a talk is not ours, see Play.faces
      this.moves(model, one, goes ? runs ? 'run' : 'walk' : 'pause1');
      this.stands(key, one, model);
    }
  }

  steps(one, left, passed) {
    while (left > 0 && one.way.length) {
      const [to] = one.way, gap = far(one.at, to), part = Math.min(1, left / Math.max(gap, 0.001));
      if (gap > 0.01) { const face = Math.atan2(to[1] - one.at[1], to[0] - one.at[0]) - Math.PI / 2; one.turn += Math.atan2(Math.sin(face - one.turn), Math.cos(face - one.turn)) * Math.min(1, passed * TURNS); }
      one.at = [one.at[0] + (to[0] - one.at[0]) * part, one.at[1] + (to[1] - one.at[1]) * part];
      left -= gap;
      if (part === 1) one.way.shift();
    }
  }

  moves(model, one, does) {
    if (one.does === does && one.model === model) return; // a body that can walk has come in the place of whoever stood there
    Object.assign(one, { does, model });
    const name = [does, `c${does}`].find((its) => model.moves.some((move) => move.name === its));
    if (name) model.play(name);
  }

  stands(key, one, model) {
    const { floor } = this.play, [x, y] = one.at, ground = key.startsWith(`${this.play.area}/`) && floor.things.get(this.its(key));
    if (ground) Object.assign(ground, { x, y });
    model.root.position.set(x, floor.up(x, y) ?? model.root.position.y, -y);
    model.root.rotation.set(0, one.turn, 0);
    model.root.updateMatrixWorld(true);
    this.play.walked(key, one.at, one.turn);
  }
}
