// Who walks about while somebody plays, see play.js: guards on their rounds, from station to station, as the game's own script lets them (libraries/waypoints/patrols.py), and people who go to bed when the day ends and
// back to their work in the morning (libraries/life/evenings.py). On a round they go to the nearest station first, then on to the last one and back again, with a moment of rest at each. They stop for whoever talks to
// them, and don't run into the player. Nothing of it is written into the module
const REST = 1; // s at each station, as in the game
const WAITS = 2; // s that they wait for somebody who stands in their way. Then they push past, or both would stand in a narrow corridor for ever
const NEAR = 0.8; // meters: so close they don't come to the player
const DOOR = 0.6; // meters before a door they open it
const LATER = 5; // s until they look once more for a way that isn't there
const HERE = 1.6; // meters: so close to the only station they are there already
const TURNS = 7; // how quickly they turn to where they go
const STEP = 0.1; // s. A slow computer shows few pictures, and nobody shall go through a door between two of them
const MOST = 2; // s that count at once. Whoever comes back to the page after an hour finds them where they were

const near = (one, [x, y]) => Math.hypot(one[0] - x, one[1] - y);

export class Rounds {
  /** model(key): who stands in the picture for "creature/3", or nothing. opens(door, who): somebody opens a door on their way */
  constructor({ model, opens }) {
    Object.assign(this, { model, opens, area: '', all: new Map(), placed: new Map() });
  }

  /** floor: a Floor whose walks are { "creature/3": { day: [station], night, pace } }, see ways.strolling in aurora_mcp/ways.py. Whoever was on their way in this area already goes on from there, unless somebody has put them somewhere else */
  begin(area, floor) {
    const had = this.area === area ? this.all : new Map();
    Object.assign(this, { area, floor, all: new Map(), ways: new Map() });
    for (const [key, its] of Object.entries(floor.walks)) {
      const ground = floor.things.get(key), model = this.model(key), home = ground ? [ground.x, ground.y] : null, was = had.get(key);
      if (!model || !home) continue;
      const goes = was && String(was.home) === String(home) && JSON.stringify(was.its) === JSON.stringify(its);
      const at = this.placed.get(`${area}/${key}`);
      this.all.set(key, goes ? Object.assign(was, { ground }) : { its, home, ground, at: at ?? home, turn: model.root.rotation.y, face: null, went: Boolean(at), goal: -1, back: false, when: '', way: null, rest: 0, waits: 0, knocks: 0, does: '', there: null, looks: model.root.rotation.y * 180 / Math.PI, comes: !at });
    }
    this.put();
  }

  /** The picture was drawn anew, and all of them stand where the module has them */
  put() {
    for (const [key, one] of this.all) { one.does = ''; this.stands(key, one); }
  }

  stands(key, one) {
    const model = this.model(key), [x, y] = one.at;
    if (one.ground) Object.assign(one.ground, { x, y });
    if (!model || !one.went) return; // they haven't gone a step yet
    model.root.position.set(x, (this.floor.up(x, y) ?? model.root.position.y - (one.up ?? 0)) + (one.there?.up ?? 0), -y);
    one.up = one.there?.up ?? 0; // on ground that carries nobody, such as a bed, they lie as high as they stood before it
    model.root.rotation.set(0, one.turn, 0);
    model.root.updateMatrixWorld(true);
  }

  /** A script has put somebody somewhere else: from there they go on. It is told each time that the picture is drawn anew, and counts once. anew: it has just happened, maybe once more to the same place */
  moved(area, key, at, anew = false) {
    if (!anew && String(this.placed.get(`${area}/${key}`)) === String([at[0], at[1]])) return;
    this.placed.set(`${area}/${key}`, [at[0], at[1]]);
    const one = area === this.area && this.all.get(key);
    if (one) Object.assign(one, { at: [at[0], at[1]], way: null, when: '', there: null, comes: false });
  }

  /** passed: s since the last picture. night: whether it is night there. you: where the player stands. talks: the key of whoever they talk to. along(key): whether they come along with the player */
  frame(passed, { night, you, talks, along }) {
    for (const [key, one] of this.all) {
      const model = this.model(key);
      if (!model || model.root.userData.gone || along?.(key)) continue;
      if (key === talks) { one.does = ''; continue; } // the picture of a talk is not ours, see Play.faces
      let on = false;
      for (let left = Math.min(passed, MOST); left > 0.0001; left -= STEP) on = this.goes(key, one, Math.min(left, STEP), night ? 'night' : 'day', you);
      this.moves(model, one, on);
      this.stands(key, one);
    }
  }

  moves(model, one, on) {
    const does = on ? 'walk' : one.there?.does || 'pause1';
    if (one.does === does) return;
    one.does = does;
    const name = one.went ? [does, `c${does}`, ...(does === 'deadbck' ? ['cdead'] : []), 'pause1', 'cpause1'].find((its) => model.moves.some((move) => move.name === its)) : model.about?.start; // whoever has got up doesn't sit in the air
    if (name) model.play(name);
  }

  /** One step further -> whether they walk */
  goes(key, one, passed, when, you) {
    const stations = when === 'day' && !one.its.day.length ? [[...one.home, one.looks]] : one.its[when]; // whoever has none by day goes back to where they were put
    if (one.when !== when) this.begins(one, stations, when);
    if (!stations.length) return false; // they stay where the day has ended
    if (one.face !== null) this.turns(one, one.face, passed);
    if (one.rest > 0) { one.rest -= passed; return false; }
    if (!one.way) {
      if (stations.length === 1 && one.goal === 0) return false; // a post
      const from = one.goal, goal = this.next(one, stations);
      one.way = this.way(key, one, from, goal, stations);
      Object.assign(one, { goal, waits: 0, knocks: 0 });
      if (!one.way) { one.rest = LATER; if (stations.length === 1) one.goal = -1; return false; } // on a round they try the next one, as in the game
      Object.assign(one, { went: true, face: null, there: null });
    }
    let left = passed * one.its.pace;
    while (left > 0 && one.way.length) {
      const [x, y] = one.way[0], far = near(one.at, [x, y]), part = Math.min(1, left / Math.max(far, 0.001));
      const to = [one.at[0] + (x - one.at[0]) * part, one.at[1] + (y - one.at[1]) * part];
      if (near(to, you) < NEAR && near(to, you) < near(one.at, you) && one.waits < WAITS) { one.waits += passed; return false; }
      const door = this.doors().find((its) => !this.floor.free.has(its) && this.floor.from(its, to) < DOOR);
      if (door && one.knocks < WAITS) { if (!one.knocks) this.opens(door, key); one.knocks += passed; return false; }
      if (door) { Object.assign(one, { way: null, rest: LATER }); return false; } // it stays shut
      one.knocks = 0;
      if (far > 0.01) this.turns(one, Math.atan2(y - one.at[1], x - one.at[0]) - Math.PI / 2, passed);
      one.at = to;
      left -= far;
      if (part === 1) one.way = one.way.slice(1);
    }
    if (near(one.at, you) > NEAR * 1.5) one.waits = 0;
    if (one.way.length) return true;
    this.arrives(one, stations[one.goal]);
    return false;
  }

  /** The day or the night begins, or they themselves have just come into the picture */
  begins(one, stations, when) {
    const only = stations.length === 1 ? stations[0] : null, first = one.comes;
    Object.assign(one, { when, back: false, way: null, goal: -1, rest: 0, comes: false });
    if (only && !one.went && near(one.at, only) < HERE) one.goal = 0; // drawn there already, on their chair or before their anvil
    else if (only?.[3] && first && when === 'night') { // whoever comes in at night finds them in bed
      Object.assign(one, { went: true, goal: 0, at: this.floor.near(only[0], only[1], 3)?.slice(0, 2) ?? [only[0], only[1]] });
      this.arrives(one, only);
      one.turn = one.face ?? one.turn;
    }
  }

  arrives(one, [x, y, turn, its = null]) {
    const face = turn !== null ? turn * Math.PI / 180 : its ? Math.atan2(y - one.at[1], x - one.at[0]) - Math.PI / 2 : null; // before an anvil they look at it
    Object.assign(one, { way: null, rest: REST, there: its, face });
    if (its?.on) one.at = [x, y]; // onto the chair, for the way ends before it
  }

  turns(one, to, passed) {
    one.turn += Math.atan2(Math.sin(to - one.turn), Math.cos(to - one.turn)) * Math.min(1, passed * TURNS);
  }

  /** The number of the station to which they go now */
  next(one, stations) {
    if (one.goal < 0) return stations.reduce((best, its, n) => (near(its, one.at) < near(stations[best], one.at) ? n : best), 0);
    if (stations.length === 1) return 0;
    if (one.back ? one.goal === 0 : one.goal === stations.length - 1) one.back = !one.back;
    return one.goal + (one.back ? -1 : 1);
  }

  /** The doors that somebody can open on their way: what leads into another area isn't one of them */
  doors() {
    return [...this.floor.things.keys()].filter((key) => key.startsWith('door/') && !(key in this.floor.leads) && !this.floor.shut.has(key));
  }

  /** The way from one station to the next is the same each time. Whoever else walks about has gone on by then, and what they can open is in nobody's way */
  way(key, one, from, goal, stations) {
    const name = `${key} ${one.when} ${from} ${goal}`, there = from >= 0 && near(stations[from], one.at) < 0.3;
    if (there && this.ways.has(name)) return this.ways.get(name);
    const { free } = this.floor, mine = [...this.all.keys(), ...this.doors()].filter((its) => !free.has(its));
    for (const its of mine) free.add(its);
    if (this.floor.up(...one.at) === undefined || this.floor.blocks(...one.at)) one.at = this.floor.near(...one.at, 3)?.slice(0, 2) ?? one.at; // up from the chair or out of the bed, and beside it
    const way = near(stations[goal], one.at) < 0.1 ? [one.at] : this.floor.way(one.at, stations[goal]);
    for (const its of mine) free.delete(its);
    if (there) this.ways.set(name, way);
    return way;
  }
}
