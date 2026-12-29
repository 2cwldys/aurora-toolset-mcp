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

  /** Another area, or they leave the player alone from now on: whoever had a round goes on with it from where they are */
  anew(area = this.play.area) {
    for (const [key, one] of this.all) {
      if (!one.at || !key.startsWith(`${area}/`)) continue;
      const its = key.slice(area.length + 1);
      this.play.floor.free.delete(its);
      this.play.rounds.moved(area, its, one.at, true);
    }
    this.all.clear();
  }

  /** The picture was drawn anew, and with it whoever stands in it */
  again() {
    for (const [key, one] of this.all) { one.does = ''; if (one.goes) this.play.fights.takes(key).catch(this.play.wrong); }
  }

  frame(passed) {
    const { play } = this, you = play.at.slice(0, 2), waits = play.busy || play.front, foes = play.now?.foes ?? [];
    for (const key of this.all.keys()) if (!foes.includes(key)) this.all.delete(key);
    for (const key of foes) {
      const model = play.came.get(key) ?? play.modelOf(key);
      if (!model || model.dead || model.root.userData.gone || play.comrades.all.has(key)) continue;
      if (!this.all.has(key)) this.all.set(key, { at: null, way: null, goes: false, had: false, looks: 0, does: '', turn: 0 });
      const one = this.all.get(key), at = one.at ?? play.placeOf(key), away = far(at, you);
      if (away > LOSES || (one.had && away > SEES)) {
        Object.assign(one, { had: false, goes: false });
        if (one.at && key.startsWith(`${play.area}/`) && play.rounds.all.has(this.its(key))) { play.rounds.moved(play.area, this.its(key), one.at, true); this.all.delete(key); continue; } // back to their round
      }
      one.looks -= passed;
      let runs = false;
      if (!waits && !one.had) {
        if (!one.goes && away < SEES && one.looks <= 0) this.notices(key, one, at, you);
        if (one.goes) runs = this.comes(key, one, away, you, passed);
      }
      if (one.at) this.stands(key, one, play.came.get(key) ?? play.modelOf(key), runs);
    }
  }

  notices(key, one, at, you) {
    const { play } = this, way = this.way(key, at, you);
    one.looks = LOOKS;
    if (!way || long(at, way) > Math.max(SEES, far(at, you) * ROUND)) return;
    Object.assign(one, { goes: true, at: [at[0], at[1]], way, turn: play.modelOf(key)?.root.rotation.y ?? 0 });
    play.fights.takes(key).catch(play.wrong); // what stands in an area can't run unless it has to
  }

  /** They themselves are in nobody's way, least of all in their own */
  way(key, at, you) {
    const { floor, area } = this.play;
    if (key.startsWith(`${area}/`)) floor.free.add(this.its(key));
    return floor.way(at, you);
  }

  /** One step nearer -> whether they run */
  comes(key, one, away, you, passed) {
    if (away < BLOW) {
      Object.assign(one, { goes: false, had: true }); // if this doesn't end it, they don't begin again and again
      this.play.attacks(key, one.at, true);
      return false;
    }
    if (one.looks <= 0) Object.assign(one, { way: this.way(key, one.at, you), looks: LOOKS });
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
    if (play.busy && !runs) { one.does = ''; return; } // in a fight the picture isn't ours, see Fights
    const does = runs ? 'run' : 'waits';
    if (one.does === does) return;
    one.does = does;
    const name = (runs ? ['run', 'crun', 'walk', 'cwalk'] : ['nwreadyr', 'creadyr', 'pause1', 'cpause1']).find((its) => model.moves.some((move) => move.name === its));
    if (name) model.play(name);
  }
}
