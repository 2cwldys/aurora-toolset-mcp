// Guards on their rounds (page/rounds.js) without a browser: node rounds_alone.mjs ROUNDS FLOOR CASE. The ground is a hall of 20 × 10 meters, and what stands in the picture only writes down what it is told
const [rounds, floors, which] = process.argv.slice(2);
const { Rounds } = await import(rounds);
const { Floor } = await import(floors);

const STEP = 0.5, PACE = 2;
const there = [];
const doors = ['door', 'shut', 'locked'].includes(which);
const wall = (x, y) => doors && Math.abs(x - 10) < 0.6 && Math.abs(y - 5) > 1; // with one gap, in which the door hangs
for (let x = STEP / 2; x < 20; x += STEP) for (let y = STEP / 2; y < 10; y += STEP) if (!wall(x, y)) there.push(x, y, 0);

const model = (start, names = ['pause1', 'walk']) => ({
  about: { start }, moves: names.map((name) => ({ name })), played: [],
  root: { userData: {}, rotation: { y: 0, set(x, y) { this.y = y; } }, position: { x: 0, y: 0, z: 0, set(x, y, z) { Object.assign(this, { x, y, z }); } }, updateMatrixWorld() {} },
  play(name) { this.played.push(name); },
});
const guard = { day: [[4, 5, null], [10, 5, null], [16, 5, 90]], night: [[4, 5, null], [10, 5, null], [16, 5, 90]], pace: PACE };
const smith = { day: [[4, 5, null, { does: 'getmid', on: false, up: 0 }]], night: [[15, 5, 90, { does: 'deadbck', on: true, up: 0.6 }]], pace: PACE };
const walks = {
  there: { 'creature/0': guard }, post: { 'creature/0': { ...guard, day: [[12, 5, 180]] } }, night: { 'creature/0': { ...guard, night: [[10, 9, null]] } }, stays: { 'creature/0': { ...guard, night: [] } },
  beast: { 'creature/0': guard }, sits: { 'creature/0': guard }, talks: { 'creature/0': guard }, meets: { 'creature/0': guard }, door: { 'creature/0': guard }, shut: { 'creature/0': guard }, locked: { 'creature/0': guard }, changed: { 'creature/0': guard },
  evening: { 'creature/0': smith }, inbed: { 'creature/0': smith }, home: { 'creature/0': { ...smith, day: [] } },
  jumps: { 'creature/0': guard }, two: { 'creature/0': guard, 'creature/1': guard }, sleeps: { 'creature/0': guard },
  along: { 'creature/0': guard }, sent: { 'creature/0': guard },
  wide: { 'creature/0': guard }, nearest: { 'creature/0': { ...guard, day: [[16, 5, null], [4, 5, null], [10, 5, null]] } }, gone: { 'creature/0': guard },
}[which];
const people = Object.keys(walks), home = [3, 5];
const made = (more = {}) => new Floor({ step: STEP, there, things: [...people.map((key) => [key, ...home, 0, -0.3, -0.3, 0.3, 0.3]), ...(doors ? [['door/0', 10, 5, Math.PI / 2, -1.1, -0.15, 1.1, 0.15]] : []), ['placeable/0', 15, 5, 0, -0.6, -1, 0.6, 1]].slice(0, ['evening', 'inbed', 'home'].includes(which) ? 9 : -1), walks, shut: which === 'locked' ? ['door/0'] : [], ...more });
const floor = made(), stand = new Map(people.map((key) => [key, model({ sits: 'sit', evening: 'getmid' }[which] ?? 'pause1', which === 'beast' ? ['cpause1', 'cwalk'] : ['pause1', 'walk', 'sit', 'getmid', 'deadbck'])]));
for (const one of stand.values()) one.root.position.set(home[0], 0, -home[1]);
const opened = [], far = [-50, -50];
const its = new Rounds({ model: (key) => stand.get(key), opens: (door, who) => { opened.push([door, who]); if (which === 'door') setTimeout(() => floor.free.add(door)); } });
its.begin('hall', floor);

const first = stand.get('creature/0'), at = () => [first.root.position.x, -first.root.position.z].map((one) => Math.round(one * 10) / 10);
const turned = () => ((Math.round(first.root.rotation.y * 180 / Math.PI) % 360) + 360) % 360;
/** So many seconds go by -> where they are then */
const goes = (seconds, given = {}) => { for (let n = 0; n < seconds * 20; n += 1) its.frame(0.05, { night: false, you: far, talks: undefined, ...given }); return at(); };
/** Where they rest, one spot after the other */
const rests = (seconds, given) => { const out = []; for (let n = 0; n < seconds * 10; n += 1) { goes(0.1, given); if (first.played.at(-1) !== 'walk' && String(out.at(-1)) !== String(at())) out.push(at()); } return out; };
/** How far to the east they come in so many seconds */
const farthest = (seconds) => { let far = 0; for (let n = 0; n < seconds * 10; n += 1) far = Math.max(far, goes(0.1)[0]); return far; };

const cases = {
  there: () => ({ rests: rests(30), played: [...new Set(first.played)], ground: [Math.round(floor.things.get('creature/0').x), Math.round(floor.things.get('creature/0').y)] }),
  post: () => ({ at: goes(8), then: goes(20), turn: turned() }),
  night: () => ({ day: goes(1.5), night: goes(12, { night: true }), still: goes(5, { night: true }), again: goes(3)[1] < 9 }),
  stays: () => ({ day: goes(2), night: goes(9, { night: true }) }),
  beast: () => { goes(2); return [...new Set(first.played)]; },
  sits: () => { const before = [...first.played]; goes(1.2); return { before, after: first.played }; },
  talks: () => { goes(2); const had = at(), many = first.played.length; return { had, talks: goes(6, { talks: 'creature/0' }), told: first.played.length - many, then: goes(2)[0] > had[0] }; },
  meets: () => { const you = [7, 5], stops = goes(3.2, { you }); return { stops: stops[0], past: goes(8, { you })[0] > 8 }; },
  door: async () => { const before = goes(4.6); await new Promise((done) => { setTimeout(done, 5); }); return { before: before[0], opened, then: goes(5)[0] > 11 }; },
  shut: () => ({ far: farthest(40), asked: opened.length, whom: [...new Set(opened.map(String))] }), // whoever is asked opens nothing
  locked: () => ({ far: farthest(40), asked: opened.length }),
  wide: () => [0, Math.PI, Math.PI / 2].map((way) => floor.wide([17, 5], way)),
  nearest: () => ({ rests: rests(40) }),
  along: () => { const had = goes(2), many = first.played.length, along = (key) => key === 'creature/0'; return { had, then: goes(5, { along }), told: first.played.length - many, again: goes(2) }; },
  sent: () => { const there = [], on = []; for (let n = 0; n < 2; n += 1) { goes(2); on.push(at()); its.moved('hall', 'creature/0', [15, 2, 0], true); there.push(goes(0.05)); } return { on, there }; },
  gone: () => { const had = goes(2), many = first.played.length; first.root.userData.gone = true; return { had, then: goes(6), told: first.played.length - many }; },
  changed: () => {
    const had = goes(2);
    its.begin('hall', made()); // the same guard, and something else was changed
    const same = at();
    first.root.position.set(...[home[0], 0, -home[1]]); // the picture was drawn anew
    its.put();
    const drawn = at();
    const other = made();
    Object.assign(other.things.get('creature/0'), { x: 15, y: 8 });
    first.root.position.set(15, 0, -8);
    its.begin('hall', other); // somebody has put him somewhere else
    return { had, same, drawn, moved: at() };
  },
  evening: () => {
    const works = [goes(3), first.played.at(-1)], bed = goes(20, { night: true }), lies = [first.root.position.y, first.played.slice(-2), turned()];
    const up = goes(0.1), away = goes(20);
    return { works, bed, lies, up: Math.hypot(up[0] - bed[0], up[1] - bed[1]), again: [away, first.root.position.y, first.played.at(-1)] };
  },
  inbed: () => ({ first: goes(0.05, { night: true }), played: first.played, turn: turned() }),
  home: () => ({ day: [goes(5), [...first.played]], night: goes(20, { night: true }), again: [goes(20), first.played.at(-1), turned()] }),
  jumps: () => { goes(2); its.moved('hall', 'creature/0', [15, 2, 0]); const there = goes(0.05); goes(2); const on = at(); its.moved('hall', 'creature/0', [15, 2, 0]); return { there, on, told: goes(0.05) }; }, // it is told with each deed
  two: () => { goes(3); const [a, b] = people.map((key) => stand.get(key).root.position.x); return { together: Math.abs(a - b) < 0.01, far: a > 6 }; },
  sleeps: () => { its.frame(3600, { night: false, you: far }); return at(); },
};
process.stdout.write(JSON.stringify(await cases[which]()));
