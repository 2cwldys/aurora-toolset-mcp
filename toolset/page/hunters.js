// Enemies who come at whoever plays, as they do in the game, if that is wanted: they notice somebody who is near and to whom a way leads, run there and attack. What comes of the fight says the engine, as if the player had
// attacked them. While somebody talks, looks into a chest or fights another one they wait. Whoever has fought and is still there leaves the player alone until they have gone away once
const SEES = 14; // meters: so near they notice somebody
const ROUND = 1.6; // so much longer than the straight line the way may be, or a wall is between
const LOSES = 28; // meters: so far away they give up
const BLOW = 1.8; // meters: so near they strike
const RUNS = 3.3; // meters in a second: a player who runs gets away
const LOOKS = 0.5; // s between two looks for the way, for whoever they run after goes on, too
const TURNS = 8; // how quickly they turn to where they go

const far = ([x1, y1], [x2, y2]) => Math.hypot(x1 - x2, y1 - y2);
const long = (from, way) => way.reduce(([sum, last], to) => [sum + far(last, to), to], [0, from])[0];

export class Hunters {
  constructor(play) {
    Object.assign(this, { play, all: new Map() });
  }

  its(key) { return key.slice(this.play.area.length + 1); }

  /** Whether somebody walks by what stands here, and not on a round of theirs */
  has(key) { return Boolean(this.all.get(key)?.at); }

  /** Another area, or they leave the player alone from now on */
  anew() {
    for (const key of [...this.all.keys()]) this.ends(key);
  }

  /** Somebody or something has put one of them somewhere else. From there they go on */
  puts(key, [x, y]) {
    const one = this.all.get(key);
    if (one?.at) Object.assign(one, { at: [x, y], way: null, looks: 0 });
  }

  /** One of them leaves the player alone: a friend by now, too far away, or nobody shall come any more */
  ends(key) {
    const one = this.all.get(key);
    this.all.delete(key);
    if (one?.at && !this.play.comrades.all.has(key)) this.play.frees(key, one.at);
  }

  /** The picture was drawn anew, and with it whoever stands in it */
  again() {
    const { play } = this;
    for (const [key, one] of this.all) {
      const model = play.came.get(key) ?? play.modelOf(key);
      one.does = '';
      if (one.at && model) this.stands(key, one, model, false); // while the world is frozen nobody else would put them there
      if (one.goes) this.takes(key, one);
    }
  }

  /** What stands in an area can't run unless it has to */
  takes(key, one) {
    const { play } = this;
    play.fights.takes(key).then((body) => { if (body && this.all.get(key) !== one && !play.busy && !play.comrades.all.has(key)) play.fights.leaves(key); }).catch(play.wrong); // it came too late: they have given up
  }

  frame(passed) {
    const { play } = this, you = play.at.slice(0, 2), foes = play.now?.foes ?? [];
    for (const key of [...this.all.keys()]) if (!foes.includes(key)) this.ends(key);
    this.asked = false;
    for (const key of foes) {
      const model = play.came.get(key) ?? play.modelOf(key);
      if (!model || model.dead || model.root.userData.gone || play.comrades.all.has(key)) continue;
      if (!this.all.has(key)) this.all.set(key, { at: null, way: null, goes: false, had: false, looks: 0, does: '', turn: 0 });
      const one = this.all.get(key), at = one.at ?? play.placeOf(key), away = far(at, you);
      if (away > LOSES || (one.had && away > SEES)) { this.ends(key); continue; }
      one.looks -= passed;
      let runs = false;
      if (!play.busy && !play.front && !one.had) { // asked for each of them, for the one before may have begun just now
        if (!one.goes && away < SEES && one.looks <= 0 && !this.asked) this.notices(key, one, at, you);
        if (one.goes) runs = this.comes(key, one, away, you, passed);
      }
      if (one.at) this.stands(key, one, play.came.get(key) ?? play.modelOf(key), runs);
    }
  }

  notices(key, one, at, you) {
    const { play } = this, way = this.way(key, at, you);
    one.looks = LOOKS;
    if (!way || long(at, way) > this.most(at, you)) return;
    Object.assign(one, { goes: true, at: [at[0], at[1]], way, turn: play.modelOf(key)?.root.rotation.y ?? 0 });
    this.takes(key, one);
  }

  /** So long the way may be */
  most(at, you) { return Math.max(SEES, far(at, you) * ROUND); }

  /** They themselves are in nobody's way, least of all in their own. In each picture only one of them looks for a way, or many of them behind a wall would hold it up */
  way(key, at, you) {
    const { floor, area } = this.play;
    this.asked = true;
    if (!key.startsWith(`${area}/`)) return floor.way(at, you, '', this.most(at, you));
    const its = this.its(key), free = floor.free.has(its);
    floor.free.add(its);
    const way = floor.way(at, you, '', this.most(at, you));
    if (!way && !free && !this.all.get(key)?.at) floor.free.delete(its); // they stay where they are, and there they stand in the way
    return way;
  }

  /** One step nearer -> whether they run */
  comes(key, one, away, you, passed) {
    if (away < BLOW) {
      Object.assign(one, { goes: false, had: true }); // if this doesn't end it, they don't begin again and again
      this.play.attacks(key, one.at, true);
      return false;
    }
    if (one.looks <= 0 && !this.asked) Object.assign(one, { way: this.way(key, one.at, you), looks: LOOKS });
    let left = Math.min(passed * RUNS, away - BLOW * 0.8);
    if (!one.way?.length) return false;
    while (left > 0 && one.way.length) {
      const [to] = one.way, gap = far(one.at, to), part = Math.min(1, left / Math.max(gap, 0.001));
      if (gap > 0.01) { const face = Math.atan2(to[1] - one.at[1], to[0] - one.at[0]) - Math.PI / 2; one.turn += Math.atan2(Math.sin(face - one.turn), Math.cos(face - one.turn)) * Math.min(1, passed * TURNS); }
      one.at = [one.at[0] + (to[0] - one.at[0]) * part, one.at[1] + (to[1] - one.at[1]) * part];
      left -= gap;
      if (part === 1) one.way = one.way.slice(1);
    }
    return true;
  }

  stands(key, one, model, runs) {
    const { play } = this, { floor } = play, [x, y] = one.at, ground = key.startsWith(`${play.area}/`) && floor.things.get(this.its(key));
    if (ground) Object.assign(ground, { x, y });
    model.root.position.set(x, floor.up(x, y) ?? model.root.position.y, -y);
    if (runs) model.root.rotation.set(0, one.turn, 0);
    model.root.updateMatrixWorld(true);
    play.walked(key, one.at, model.root.rotation.y);
    if (play.busy && !runs && (model.fights || one.had)) { one.does = ''; return; } // in their fight the picture isn't ours, see Fights
    const does = runs ? 'run' : 'waits';
    if (one.does === does && one.model === model) return; // a body that can run has come in the place of whoever stood there
    Object.assign(one, { does, model });
    const name = (runs ? ['run', 'crun', 'walk', 'cwalk'] : ['nwreadyr', 'creadyr', 'pause1', 'cpause1']).find((its) => model.moves.some((move) => move.name === its));
    if (name) model.play(name);
  }
}
