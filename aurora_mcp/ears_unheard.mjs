// What is heard in an area (previewer/page/earshot.js), without a browser and without a sound: node ears_unheard.mjs EARSHOT CASE. All that makes a sound is a stand-in that writes down what it is told. See test_ears.py
import { readFile } from 'node:fs/promises';

const [page, which] = process.argv.slice(2);
const LOOPS = 2000; // so many numbers no sound here has

// ---- the stand-ins -------------------------------------------------------------------------------------------------
const heard = []; // [{ file, level, stops }] of each sound that has begun: how loud its lane is told to be, and after how many seconds it is told to end
const asked = []; // the files that were asked for
let broken = () => false; // whether the line breaks for this file

class Param {
  constructor(value) { this.value = value; }
  setTargetAtTime(value) { this.value = value; return this; }
  setValueAtTime(value) { return this.setTargetAtTime(value); }
  linearRampToValueAtTime(value) { return this.setTargetAtTime(value); }
  exponentialRampToValueAtTime(value) { return this.setTargetAtTime(value); }
  cancelScheduledValues() { return this; }
}
const node = (more = {}) => ({ connect(to) { this.to = to; return to; }, disconnect() {}, ...more });
globalThis.AudioContext = class {
  currentTime = 0;
  destination = node();
  resume() { return Promise.resolve(); }
  close() { return Promise.resolve(); }
  createAnalyser() { return node({ fftSize: 8 }); }
  createGain() { return node({ gain: new Param(1) }); }
  createStereoPanner() { return node({ pan: new Param(0) }); }
  decodeAudioData(data) { return Promise.resolve({ file: new TextDecoder().decode(data) }); }
  createBufferSource() {
    const its = {};
    return node({ start() { heard.push(Object.assign(its, { file: this.buffer.file, gain: this.to.gain, stops: null })); }, stop(at = 0) { its.stops = at; } });
  }
};
globalThis.fetch = async (file) => {
  asked.push(file);
  if (broken(file)) throw new TypeError('Failed to fetch');
  return { ok: true, arrayBuffer: async () => new TextEncoder().encode(file).buffer };
};
const bus = new EventTarget();
globalThis.addEventListener = bus.addEventListener.bind(bus);
globalThis.dispatchEvent = bus.dispatchEvent.bind(bus);
globalThis.setInterval = () => 0; // see looks()
globalThis.clearInterval = () => {};
const element = () => Object.assign(new EventTarget(), { setAttribute(name, value) { this[name] = String(value); } });
globalThis.document = { createElement: element };

const { hearsIt, unpacked } = await import(`data:text/javascript;base64,${Buffer.from(await readFile(page)).toString('base64')}`); // as text, or an older Node takes a .js for another kind of file

// ---- an area, and whoever listens there ------------------------------------------------------------------------------
const area = (tune, ...placed) => ({ day: tune ? { music: [tune, tune], loud: 0 } : { loud: 0 }, night: { loud: 0 }, placed, wait: 0 });
const birds = { name: 'Birds', at: [50, 0, 0], files: ['tweet'], when: ['day', 'night'], loud: 1, everywhere: false, near: 1, far: 5, loops: true, again: true, mixed: false, wait: [0, 0], strays: [0, 0] };
const world = { controls: { target: { x: 0, y: 0, z: 0 } }, camera: { matrixWorld: { elements: [1, 0, 0] } }, light: 'day' };
let there = async () => area('A tune'); // what the engine says of the area
const button = element();
const ears = hearsIt(button, world, () => there(), () => {}, () => true);
const settled = () => new Promise((done) => { setImmediate(done); });
const looks = async () => { for (let n = 0; n < 3; n += 1) { await settled(); ears.ear.look(); } await settled(); };
const goes = async (its) => { there = async () => its; await ears.again(); await looks(); return ears.line.textContent; };
/** An answer that comes when it is let go */
const late = (its) => { let go; const comes = new Promise((done) => { go = () => done(its); }); there = () => comes; return go; };
const told = () => heard.map(({ file, gain, stops }) => ({ file, level: gain.value, stops }));

const CASES = {
  async leaves() { // into an area with other music
    await ears.begins(); await looks();
    await goes(area('Another tune'));
    return told();
  },
  async stays() { // the same music goes on there
    await ears.begins(); await looks();
    await goes(area('A tune', birds));
    return told();
  },
  async words() {
    await ears.begins(); await looks();
    return [ears.line.textContent, await goes(area('', birds)), await goes({}), await goes(area('', birds)), await goes(area('A tune'))];
  },
  async overtaken() { // two questions at once, and the first one is answered last
    await ears.begins(); await looks();
    const go = late(area('The old tune')), first = ears.again();
    await goes(area('The new tune'));
    go();
    await first; await looks();
    return ears.line.textContent;
  },
  async crossed() { // it is switched on, and they go through a door before the answer has come
    const go = late(area('The hall')), begins = ears.begins();
    await goes(area('The cellar'));
    go();
    await begins; await looks();
    return { line: ears.line.textContent, heard: heard.map(({ file }) => file) };
  },
  async ended() { // somebody ends it before the first answer has come
    const go = late(area('A tune')), begins = ears.begins();
    ears.off();
    go();
    await begins; await looks();
    return { on: ears.ear.on, button: button['aria-pressed'], line: !ears.line.hidden, heard: heard.length };
  },
  async dropped() { // the line breaks once
    await ears.begins(); await looks();
    let times = 0;
    broken = (file) => file === 'door' && (times += 1) === 1;
    for (let n = 0; n < 3; n += 1) { await ears.ear.once('door'); await settled(); }
    return { asked: asked.filter((file) => file === 'door').length, heard: heard.filter(({ file }) => file === 'door').length };
  },
  async endless() { // a packed .wav whose head says that a block has 0 bytes, and the same with 36
    const Real = DataView;
    let reads = 0;
    globalThis.DataView = class extends Real { getInt16(...more) { if ((reads += 1) > LOOPS) throw new Error('It never ends'); return super.getInt16(...more); } };
    return [36, 0].map((block) => {
      const view = new Real(new ArrayBuffer(84)), put = (at, words) => [...words].forEach((one, n) => view.setUint8(at + n, one.charCodeAt(0)));
      put(0, 'RIFF'); put(8, 'WAVEfmt '); put(40, 'data');
      view.setUint32(16, 20, true); view.setUint32(44, 36, true);
      view.setUint32(24, 8000, true);
      for (const [at, number] of [[20, 17], [22, 1], [32, block], [34, 4]]) view.setUint16(at, number, true);
      try { return unpacked(view.buffer)?.lanes[0].length ?? null; } catch (err) { return err.message; }
    });
  },
};

console.log(JSON.stringify(await CASES[which]()));
process.exit(0);
