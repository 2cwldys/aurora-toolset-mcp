// Somebody plays, without a browser and without an engine: node hunters_alone.mjs PAGE runs each case below and says what came of it, as JSON. The files of the page are the real ones (play.js, fights.js, hunters.js, comrades.js,
// rounds.js, floor.js). What stands in the picture only writes down what it is told, the clock goes on when a case says so, and `engine` knows as much of a fight as libraries/gamescripts/fought.py would say
import { readFile } from 'node:fs/promises';

const page = process.argv[2];
const A = 'hall/creature/0', B = 'hall/creature/1', C = 'hall/creature/2', STEP = 0.5, AWAY = 95;
const MOVES = ['pause1', 'walk', 'run', 'nwreadyr', 'nwslashl', 'nwslashr', 'nwstab', 'damages', 'kdbckdie', 'deadbck'];

// ---- a clock, and what a page has ------------------------------------------------------------------------------------
let now = 0, line = [];
globalThis.setTimeout = (run, ms = 0) => { const one = { at: now + ms, run }; line.push(one); return one; };
globalThis.clearTimeout = (one) => { line = line.filter((other) => other !== one); };
performance.now = () => now;
const settled = async () => { for (let n = 0; n < 3; n += 1) await new Promise((done) => { setImmediate(done); }); };
const passes = async (seconds) => {
  const till = now + seconds * 1000;
  for (;;) {
    await settled();
    line.sort((a, b) => a.at - b.at);
    if (!line.length || line[0].at > till) break;
    const one = line.shift();
    now = Math.max(now, one.at);
    one.run();
  }
  now = till;
};
class Spot {
  constructor(x = 0, y = 0, z = 0) { this.set(x, y, z); }
  set(x, y, z) { return Object.assign(this, { x, y, z }); }
  copy({ x, y, z }) { return this.set(x, y, z); }
  clone() { return new Spot(this.x, this.y, this.z); }
  add({ x, y, z }) { return this.set(this.x + x, this.y + y, this.z + z); }
  sub({ x, y, z }) { return this.set(this.x - x, this.y - y, this.z - z); }
  multiplyScalar(by) { return this.set(this.x * by, this.y * by, this.z * by); }
  distanceTo({ x, y, z }) { return Math.hypot(this.x - x, this.y - y, this.z - z); }
}
class Element extends EventTarget {
  dataset = {};
  classList = { toggle() {}, add() {}, remove() {} };
  setAttribute() {} append() {} prepend() {} before() {} remove() {} replaceChildren() {} contains() { return false; } querySelector() { return new Element(); } querySelectorAll() { return []; }
  get lastChild() { return new Element(); }
}
const element = (tag, words, more) => Object.assign(new Element(), more);
const parts = new Map(), $ = (id) => { if (!parts.has(id)) parts.set(id, element('div', '', { hidden: id === 'read' })); return parts.get(id); };
const bus = new EventTarget();
let heard = [];
globalThis.addEventListener = (name, run) => { heard.push([name, run]); bus.addEventListener(name, run); };
globalThis.requestAnimationFrame = () => {};
globalThis.document = { documentElement: { dataset: {} }, activeElement: null, createElement: () => new Element() };

const model = (name, x, y, start = '') => ({
  name, about: { name, model: name, start }, moves: MOVES.map((one) => ({ name: one, duration: 1 })), played: [], time: 0, speed: 1,
  root: { visible: true, userData: {}, position: new Spot(x, 0, -y), rotation: new Spot(), quaternion: { clone: () => 0, copy() {} }, updateMatrixWorld() {} },
  play(which) { this.played.push(which); }, update(passed) { this.time += passed; }, gone() {},
});

// ---- the engine: whoever is fought dies, if a case doesn't say otherwise in `ends` -------------------------------------
let engine, errors = []; // what the page would have shown in red
const fresh = () => ({ sent: [], ends: {}, foes: [], along: [], came: [], things: {}, talk: null, next: [], began: false });
const answers = (deeds) => {
  const said = { area: 'hall', at: [5, 5, 0], turn: 0, lines: [], changes: [], sounds: [], went: null, wrong: '', fight: null, left: [], things: engine.things, came: engine.came, talk: null };
  for (const [what, key, x, y, z, wins] of deeds) {
    if (what !== 'fights') { Object.assign(said, engine.next.shift()); continue; }
    const how = wins ? engine.ends[key] ?? 'dies' : 'wins';
    said.lines.push([0, `${key} fights`, 'does']);
    if (how === 'plot') continue; // nothing comes of it
    said.fight = { key, won: { dies: true, wins: false, yields: null }[how], at: 2.4, over: how === 'wins' ? 5.4 : 2.4 };
    if (how === 'wins') continue;
    engine.foes = engine.foes.filter((one) => one !== key);
    if (how === 'yields') { said.talk = { key, who: key, open: [] }; continue; }
    engine.things = { ...engine.things, [key]: { dead: true } };
    Object.assign(said, { things: engine.things, left: Object.keys(engine.things) });
    said.changes.push([2.4, key, { dead: true }]);
  }
  return { ...said, foes: engine.foes, along: engine.along, came: said.came.length ? said.came : engine.came };
};
const read = async (what, name) => {
  if (name === 'options') return { rows: [{ name: 'play', now: engine.how }] };
  const { deeds } = JSON.parse(name.slice(5));
  engine.sent.push(deeds);
  const said = answers(deeds);
  if (engine.slow) await new Promise((done) => { globalThis.setTimeout(done, engine.slow * 1000); });
  return said;
};

// ---- the files of the page, with all of this in the place of what they import -----------------------------------------
const gives = {
  $, element, read, notice() {}, KINDS: { creature: ['Creature'] }, lookOf: async (kind, code) => [{ name: code, model: code, start: '' }], thingsOf: async (key) => [{ name: key, model: key, start: '' }],
  Model: { of: async (name) => model(name, 0, 0) }, spot: (x, y, z) => new Spot(x, z, -y), timeOf: () => 'day', happened: element, question: element, THREE: { MathUtils: { degToRad: (one) => one * Math.PI / 180, radToDeg: (one) => one * 180 / Math.PI }, Vector3: Spot },
};
for (const file of ['floor', 'rounds', 'comrades', 'fights', 'hunters', 'passing', 'play']) {
  const text = await readFile(new URL(`${file}.js`, page), 'utf8');
  const wants = [...text.matchAll(/^import (?:\* as (\w+)|\{([^}]*)\}) from .*$/gm)].flatMap(([, whole, some]) => whole ?? some.split(',').map((one) => one.trim()));
  const makes = [...text.matchAll(/^export (?:async )?(?:class|function|const) (\w+)/gm)].map(([, name]) => name);
  const missing = wants.filter((name) => !(name in gives));
  if (missing.length) throw new Error(`${file}.js wants ${missing}: give it something in hunters_alone.mjs`);
  Object.assign(gives, new Function(...wants, `${text.replace(/^import .*$/gm, '').replace(/^export /gm, '')}\nreturn { ${makes} };`)(...wants.map((name) => gives[name])));
}
const { Floor, Play } = gives;
for (const name of ['hides', 'lines', 'follows', 'nearest']) Play.prototype[name] = () => {}; // what only a page shows

// ---- a hall of 100 x 20 meters: the player at x = 5, and those whom a case wants --------------------------------------
const there = [];
for (let x = STEP / 2; x < 100; x += STEP) for (let y = STEP / 2; y < 20; y += STEP) there.push(x, y, 0);
/** x: where A, B and C stand, and how: 'calm', 'as in the game'. round: A goes from there to ten meters farther and back */
async function hall(x, { how = 'calm', round = false, foes = [A, B, C], ground = there, y = 5, more = {} } = {}) {
  for (const [name, run] of heard) bus.removeEventListener(name, run);
  now = 0; line = []; heard = []; errors = []; parts.clear();
  const all = [0, 1, 2].map((n) => x[n] ?? AWAY + n), draws = () => all.map((one, n) => model(`body ${n}`, one, y));
  engine = { ...fresh(), foes: [...foes], how, ...more };
  const camera = Object.assign(element(), { position: new Spot(), fov: 50, near: 0.1, updateProjectionMatrix() {} });
  const world = { models: draws(), moving: true, scene: { add() {} }, camera, controls: { target: new Spot(5, 0, -5) }, onframe() {} };
  const things = all.map((one, n) => ({ key: `thing:hall/creature/${n}`, at: n }));
  const middle = { world, things, area: 'hall', key: 'hall', light: 'day', hidden: new Set(), news: {}, marks: [], ears: { ear: { on: false }, off() {} }, choose() {}, lit() {}, laid() {}, home() {}, show: async () => {} };
  const game = new Play(middle, { go: async (area) => { middle.area = area; world.models = [model('cook', 3, 3), model('cat', 4, 4)]; middle.things = [0, 1].map((n) => ({ key: `thing:${area}/creature/${n}`, at: n })); middle.drawn(); }, start: () => ['hall', 5, 5, 0, 1, 0], wrong: (err) => errors.push(String(err)) });
  game.floorOf = async () => new Floor({ step: STEP, there: ground, uses: ['creature/0', 'creature/1', 'creature/2'], things: all.map((one, n) => [`creature/${n}`, one, y, 0, -0.3, -0.3, 0.3, 0.3]), walks: round ? { 'creature/0': { day: [[x[0], y, null], [x[0] + 10, y, null]], night: [], pace: 1.5 } } : {} });
  game.says = (words) => said.push([Math.round(now / 100) / 10, words]);
  const said = [], its = {
    game, middle, world, said, all,
    /** So many seconds go by, with a picture each `step` */
    async plays(seconds, each, step = 0.05) { for (let n = 0; n < Math.round(seconds / step); n += 1) { world.onframe(); if (world.moving) for (const one of world.models) one.update(step); each?.(n); await passes(step); } },
    /** An agent has changed something: all stand where the module has them. moved: {number: x} of whom it has put somewhere else */
    async redrawn(moved = {}) { for (const [n, one] of Object.entries(moved)) all[n] = one; world.models = draws(); middle.drawn(); await settled(); },
    body: (key) => game.came.get(key) ?? game.modelOf(key),
    at(key) { const { x: east, z } = its.body(key).root.position; return [east, -z].map((one) => Math.round(one * 10) / 10); },
    does: (key) => its.body(key).played.at(-1) ?? '',
    fights: () => engine.sent.map((deeds) => deeds.filter(([what]) => what === 'fights').map(([, key]) => key)).filter((some) => some.length),
    till: async (goes, most = 20) => { for (let n = 0; n < most * 20 && !goes(); n += 1) await its.plays(0.05); return goes(); },
  };
  await Promise.all([game.begin(), passes(0.05)]);
  await its.plays(0.1);
  return its;
}
const wild = { how: 'as in the game' }, gap = ([a, b], [c, d]) => Math.round(Math.hypot(a - c, b - d) * 10) / 10;
const goblin = (n, x) => ({ key: `new/${n}`, kind: 'creature', code: 'goblin', name: 'Goblin', at: [x, 5, 0], turn: 0, since: 0 });
const comes = (...all) => { engine.came = all; engine.foes = [...engine.foes, ...all.map(({ key }) => key)]; };

const cases = {
  // ---- frozen
  async walks_to_an_enemy() { const { game, plays, fights, world } = await hall([15]); game.uses(A); await plays(1); game.freezes(); await plays(5); return { at: Math.round(game.at[0]), fights: fights(), moves: world.moving }; },
  async an_answer_on_its_way() {
    const { game, plays, said, at } = await hall([AWAY]);
    engine.slow = 0.5; engine.next = [{ lines: [[0, 'first'], [0, 'second'], [2, 'third']], changes: [[0, A, { at: [40, 5, 0], area: 'hall' }]] }];
    game.deed('steps', 'x'); await plays(0.2); game.freezes(); await plays(4);
    const ice = [said.map(([, words]) => words), at(A)]; game.freezes(); await plays(3);
    return { ice, then: [said.map(([, words]) => words), at(A)] };
  },
  async in_a_fight() { const { game, plays, body, world } = await hall([6.5]); game.uses(A); await plays(1); game.freezes(); const during = game.busy; await plays(4); return { during, dead: Boolean(body(A).dead), busy: game.busy, moves: world.moving }; },
  async while_they_lie_there() { const { game, plays, world } = await hall([6.5], { more: { ends: { [A]: 'wins' } } }); game.uses(A); await plays(4); const { down } = game; game.freezes(); await plays(4); return { down, up: !game.down && !game.busy, moves: world.moving }; },
  async at_once() { const { game, plays, world } = await hall([15]); await plays(1); game.freezes(); return { moves: world.moving }; },
  /** A script makes it bright again after three seconds, and this computer needs five to draw where they go. slow: false, one that has it at once */
  async a_slow_crossing(slow = true) {
    const { game, plays } = await hall([AWAY]), { go } = game, seen = [];
    let there = 'hall';
    game.go = async (area) => { if (slow) await new Promise((done) => { globalThis.setTimeout(done, 5000); }); await go(area); there = area; };
    Object.assign(game.passing.veil, { style: {}, classList: { toggle: (_, dark) => seen.push([Math.round(now / 1000), dark, there]) } });
    engine.next = [{ area: 'cellar', at: [5, 5, 0], went: 1, veils: [[0, true, 0.1], [3, false, 0.1]] }];
    game.deed('uses', 'boat'); await plays(12);
    return seen;
  },
  async a_quick_crossing() { return cases.a_slow_crossing(false); },
  async what_was_put_off() {
    const { game, plays, said } = await hall([AWAY]), waits = () => engine.sent.map((deeds) => deeds.filter(([what]) => what === 'waits').map(([, long]) => long)).filter((some) => some.length);
    engine.next = [{ lines: [[0, 'cast off']], more: 6 }, { lines: [[6, 'land ahead']] }];
    game.deed('steps', 'x'); await plays(2); game.freezes(); await plays(20);
    const ice = [waits(), said.map(([, words]) => words)]; game.freezes(); await plays(3);
    const soon = waits(); await plays(4);
    return { ice, soon, then: [waits(), said.map(([, words]) => words)] };
  },
  async onto_a_trigger() {
    const { game, plays } = await hall([AWAY]), its = () => engine.sent.flat().filter(([what]) => what !== 'begins').map(([what]) => what);
    game.within = ([x]) => new Set(x > 10 && x < 12 ? ['hall/trigger/0'] : []);
    game.freezes(); game.walks([11, 5]); await plays(3); const ice = its(); game.freezes(); await plays(1); return { ice, then: its() };
  },
  async stops() { const { game, plays, world } = await hall([15]); game.freezes(); await plays(1); const still = !world.moving; await game.stop(); return { still, moves: world.moving, waits: game.wait.size }; },
  async another_area() { const { game, plays, world, middle } = await hall([AWAY]); engine.slow = 0.5; engine.next = [{ area: 'cellar', at: [20, 5, 0], went: 0 }]; game.deed('uses', 'hall/door/0'); await plays(0.2); game.freezes(); await plays(3); return { area: game.area, shown: middle.area, posed: world.models.every(({ time }) => time > 0), moves: world.moving }; },
  async looks_elsewhere() {
    const { game, plays, world, middle } = await hall([AWAY]); game.freezes(); await plays(1);
    middle.area = 'cellar'; world.models = [model('cook', 3, 3)]; middle.drawn(); await plays(2); const posed = world.models[0].time > 0;
    game.goesOn('calm'); const had = world.models[0].time; await plays(2); return { posed, lives: world.models[0].time - had > 1 };
  },
  async friend_drawn_anew() { const its = await hall([8], { foes: [] }), { game, plays, at } = its; engine.along = [A]; game.deed('steps', 'x'); await plays(1); game.walks([30, 5]); await plays(9); const before = at(A); game.freezes(); await plays(0.5); await its.redrawn(); await plays(1); return { near: gap(before, game.at) < 4, jumped: gap(before, at(A)) }; },
  async enemy_drawn_anew() { const its = await hall([15], { ...wild, more: { ends: { [A]: 'wins' } } }), { game, plays, at } = its; await its.till(() => its.fights().length); await plays(7); const before = at(A); game.freezes(); await plays(0.5); await its.redrawn(); await plays(1); return { came: before[0] < 8, jumped: gap(before, at(A)) }; },
  async frozen_and_then_calm() { const { game, plays, at, does } = await hall([15], { ...wild, round: true }); await plays(1); game.goesOn('frozen'); await plays(1); const had = at(A); game.goesOn('calm'); await plays(9); return { goes: gap(had, at(A)) > 1, runs: does(A) === 'run' }; },
  async goes_on_running() { const { game, plays, at, fights } = await hall([15], wild); await plays(1); game.freezes(); await plays(0.1); const had = at(A); await plays(3); const ice = at(A); game.freezes(); await plays(5); return { stood: gap(had, ice), fights: fights() }; },
  async a_talk() {
    const out = {}, open = { key: A, who: 'A', open: [{ way: '0', words: 'Yes' }] };
    for (const [name, x] of [['near', 8], ['far', 20]]) {
      const { game, plays, said } = await hall([6.5]), its = () => engine.sent.flat().map(([what]) => what).filter((what) => what !== 'begins');
      engine.next = [{ talk: open }]; game.deed('uses', A); await plays(0.5); const before = game.front;
      game.freezes(); await plays(0.2); const ice = game.front; game.deed('says', '0'); game.walks([x, 8]); await plays(5);
      const sent = its(); game.freezes(); await plays(0.5);
      out[name] = { before, ice, sent, told: said.length > 0, then: game.front, does: its().slice(sent.length) };
    }
    return out;
  },
  // ---- enemies who come by themselves
  async runs() { const { plays, does, at, till } = await hall([15], wild); await till(() => at(A)[0] < 12); await plays(0.1); return does(A); },
  async tick_is_gone() { const { game, plays, at, till } = await hall([15], { ...wild, round: true }); await till(() => at(A)[0] < 12); game.goesOn('calm'); await plays(0.1); const had = at(A); await plays(9); return { goes: gap(had, at(A)) > 1, there: had[0] < 12.5 }; },
  async tick_is_gone_no_round() { const { game, plays, at, does, till } = await hall([15], wild); await till(() => at(A)[0] < 12); await plays(0.2); game.goesOn('calm'); await plays(0.1); const had = at(A); await plays(2); return { stands: gap(had, at(A)) === 0, runs: does(A) === 'run' }; },
  async plot() { const { game, plays, fights } = await hall([12], { ...wild, more: { ends: { [A]: 'plot' } } }); await plays(20); const first = fights().length; game.at = [45, 5, 0]; await plays(1); game.at = [5, 5, 0]; await plays(8); return { first, again: fights().length }; },
  async back_to_the_round() {
    const out = {};
    for (const how of ['plot', 'wins']) { const { game, plays, at, till, fights } = await hall([15], { ...wild, round: true, more: { ends: { [A]: how } } }); await till(() => fights().length); await plays(7); const had = at(A); game.at = [60, 5, 0]; await plays(6); out[how] = { goes: gap(had, at(A)) > 1, blocks: !game.floor.free.has('creature/0') }; }
    return out;
  },
  async yields() { const out = []; for (const round of [false, true]) { const { plays, at, till, fights, game } = await hall([15], { ...wild, round, more: { ends: { [A]: 'yields' } } }); await till(() => fights().length); await plays(1); const had = at(A); await plays(3); out.push({ talks: game.heads?.key === A, jumped: gap(had, at(A)) }); } return out; },
  async friend_on_the_way() { const { game, plays, at, till } = await hall([15], { ...wild, round: true }); await till(() => at(A)[0] < 12); engine.foes = []; const had = at(A); game.deed('steps', 'x'); await plays(0.3); const near = gap(had, at(A)); await plays(9); return { near: near < 1.5, goes: gap(had, at(A)) > 2 }; },
  async made_friend_on_the_way() { const { game, plays, at, does, till } = await hall([AWAY], wild); comes(goblin(9, 15)); game.deed('steps', 'x'); await plays(0.2); await till(() => at('new/9')[0] < 12); engine.foes = []; game.deed('steps', 'y'); await plays(0.3); const had = at('new/9'); await plays(2); return { stands: gap(had, at('new/9')) === 0, runs: does('new/9') === 'run' }; },
  async two_at_once() { const out = []; for (const step of [0.05, 0.2]) { const { game, plays, fights, body } = await hall([40, 60], wild); game.at = [50, 5, 0]; await plays(12, null, step); out.push({ fights: fights(), dead: [A, B].map((key) => Boolean(body(key).dead)), hurt: [A, B].map((key) => body(key).played.includes('damages')) }); } return out; },
  async waits_for_a_turn() { const { game, plays, at, does, till } = await hall([AWAY], wild); comes(goblin(8, 12), goblin(9, 18)); game.deed('steps', 'x'); await plays(0.2); await till(() => game.acts); await plays(0.2); const had = at('new/9'); await plays(1); return { busy: game.busy, stands: gap(had, at('new/9')) === 0, runs: does('new/9') === 'run' }; },
  async of_an_encounter() { const { game, plays, fights, body } = await hall([AWAY], wild); comes(goblin(9, 15)); game.deed('steps', 'x'); await plays(12); return { fights: fights(), dead: Boolean(body('new/9').dead) }; },
  async dead_drawn_anew() { const its = await hall([15], wild); await its.till(() => its.fights().length); await its.plays(5); const had = its.at(A); await its.redrawn(); await its.plays(1); return { came: had[0] < 8, dead: Boolean(its.body(A).dead), jumped: gap(had, its.at(A)) }; },
  async put_elsewhere() { // both have run to the player and lost nothing by it. Then an agent moves one of them, and a script the other one
    const out = {};
    for (const who of ['agent', 'agent, with a round', 'script']) {
      const its = await hall([15], { ...wild, round: who.endsWith('round'), more: { ends: { [A]: 'plot' } } }), { game, plays, at } = its;
      await its.till(() => its.fights().length); await plays(1); const came = at(A)[0] < 8;
      if (who !== 'script') await its.redrawn({ 0: 40 }); else { engine.things = { [A]: { at: [40, 5, 0], area: 'hall' } }; engine.next = [{ things: engine.things, changes: [[0, A, engine.things[A]]] }]; game.deed('steps', 'x'); await plays(0.5); out.at_once = at(A); await its.redrawn(); }
      await plays(1); out[who] = { came, at: at(A) };
    }
    return out;
  },
  async talk_after_blows() { const { game, plays, till } = await hall([15], { ...wild, more: { ends: { [A]: 'yields' } } }); await till(() => game.acts); await plays(1); const during = [Boolean(game.now.talk), game.front]; await plays(3); return { during, then: game.front }; },
  async no_way() { // a wall between, and twenty who see the player: how much of the ground they look at in one picture, and one look at all of it
    const ground = []; for (let n = 0; n < there.length; n += 3) if (Math.abs(there[n] - 9) > 1) ground.push(there[n], there[n + 1], 0);
    const { game, plays } = await hall([12], { ...wild, ground }), { floor } = game; let looks = 0, most = 0;
    comes(...Array.from({ length: 20 }, (_, n) => goblin(n + 10, 11 + n / 10))); game.deed('steps', 'x');
    const { blocks } = Floor.prototype;
    floor.blocks = function (...spot) { looks += 1; return blocks.apply(this, spot); };
    floor.way([12, 5], [5, 5]); const one = looks; looks = 0;
    await plays(3, () => { most = Math.max(most, looks); looks = 0; });
    return { one: one > 1000, looked: most > 0, times: Math.round(most / one * 100) / 100 };
  },
};
const out = {};
for (const [name, run] of Object.entries(cases)) out[name] = await run().then((said) => { if (errors.length) throw new Error(errors.join('; ')); return said; }).catch((err) => ({ failed: String(err?.stack ?? err).slice(0, 400) }));
process.stdout.write(JSON.stringify(out));
process.exit(0);
