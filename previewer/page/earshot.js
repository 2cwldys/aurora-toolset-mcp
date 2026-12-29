// All that is heard in an area at once: its music, what is in the air, and each sound that lies there, the louder the nearer the picture looks. The preview page and our own toolset both use it.
// What there is to hear comes from the engine, see aurora_mcp/earshot.py
const LOOKS = 200; // ms between two looks at where the picture is
const SOFTLY = 0.12; // s in which something gets louder or goes away, so that nothing cracks
const MUSIC = 0.45; // against all the rest. Players have a slider for it
const LATER = 3000; // ms until a file that didn't come is asked for again
const LEAST = 0.015; // what is softer isn't told of
const ONCE = { loud: 0.8, near: 4, far: 32 }; // a door, a greeting: how far it is heard, in meters
const SILENT = { day: {}, night: {}, placed: [], wait: 0 }; // an area in which nothing is heard
const STEPS = [7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494,
  544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487,
  12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767];

/** A .wav as the game packs it (IMA ADPCM: 4 bits say how far it is to the next number) -> { rate, lanes }, or null for any other, which a browser reads itself. data: an ArrayBuffer */
export function unpacked(data) {
  const view = new DataView(data);
  const word = (at) => String.fromCharCode(...new Uint8Array(data, at, 4));
  if (view.byteLength < 44 || word(0) !== 'RIFF') return null;
  let head = 0;
  let body = null;
  for (let at = 12; at + 8 <= view.byteLength; at += 8 + view.getUint32(at + 4, true) + view.getUint32(at + 4, true) % 2) {
    if (word(at) === 'fmt ') head = at + 8;
    else if (word(at) === 'data' && !body) body = [at + 8, Math.min(view.byteLength, at + 8 + view.getUint32(at + 4, true))];
  }
  if (!head || !body || view.getUint16(head, true) !== 17 || view.getUint16(head + 14, true) !== 4) return null;
  const [many, rate, block] = [view.getUint16(head + 2, true), view.getUint32(head + 4, true), view.getUint16(head + 12, true)];
  if (!many || block <= 4 * many) return null; // it says of itself what can't be
  const lanes = Array.from({ length: many }, () => []);
  for (let start = body[0]; start + 4 * many < body[1]; start += block) {
    const end = Math.min(start + block, body[1]);
    for (const [lane, out] of lanes.entries()) {
      let now = view.getInt16(start + 4 * lane, true);
      let step = Math.min(88, view.getUint8(start + 4 * lane + 2));
      out.push(now / 32768);
      for (let four = start + 4 * (many + lane); four < end; four += 4 * many) {
        for (let at = four; at < Math.min(four + 4, end); at += 1) {
          for (const code of [view.getUint8(at) & 15, view.getUint8(at) >> 4]) {
            const size = STEPS[step];
            const by = (size >> 3) + (code & 4 ? size : 0) + (code & 2 ? size >> 1 : 0) + (code & 1 ? size >> 2 : 0);
            now = code & 8 ? Math.max(-32768, now - by) : Math.min(32767, now + by);
            out.push(now / 32768);
            step = Math.max(0, Math.min(88, step + (code & 4 ? (code & 7) * 2 - 6 : -1)));
          }
        }
      }
    }
  }
  return { rate, lanes: lanes.map((lane) => Float32Array.from(lane)) };
}

/** How loud a sound is from so many meters away, 0 to 1: all of it up to its inner radius, nothing from its outer one on */
export function loud({ loud: own, everywhere, near, far }, away) {
  if (everywhere) return own;
  return away >= far ? 0 : own * Math.min(1, near / Math.max(away, 0.1)) * Math.min(1, (far - away) / (far * 0.25));
}

/** Where it is heard, -1 left to 1 right. at: from the place that is looked at, right: where the right side of the picture is */
export const side = ([x, y], [rx, ry]) => { const away = Math.hypot(x, y); return away < 0.5 ? 0 : (Math.min(1, away / 4) * 0.8 * (x * rx + y * ry)) / away; };

/** By which of its two times an area is heard under a light of the picture */
export const timeOf = (light) => (['dusk', 'night', 'torch'].includes(light) ? 'night' : 'day');

/** What a 3D view looks at, as Earshot asks for it. world: a World, see world.js */
export const seen = (world) => {
  const { target } = world.controls;
  const right = world.camera.matrixWorld.elements;
  const wide = Math.hypot(right[0], right[2]) || 1;
  return { at: [target.x, -target.z, target.y], right: [right[0] / wide, -right[2] / wide], time: timeOf(world.light) };
};

export class Earshot {
  /** where(): see seen(). told(rows): hears what is heard now, [[what, meters or null, how loud]], each time that it is something else */
  constructor(where, told = () => {}) {
    Object.assign(this, { where, told, air: null, lanes: [], kept: new Map(), last: '' });
  }

  get on() { return Boolean(this.air); }

  /** all: as the engine gives it, see earshot.py. Only after a click, for no page may make a noise by itself */
  begin(all) {
    this.end();
    this.air = new AudioContext();
    this.air.resume().catch(() => {});
    this.out = this.air.createGain();
    this.meter = this.air.createAnalyser();
    this.out.connect(this.meter).connect(this.air.destination);
    this.takes(all);
    this.looks = setInterval(() => this.look(), LOOKS);
    this.look();
  }

  /** What there is to hear is another now, for somebody has changed the area. What was heard before goes on, or its music would begin anew with each chair */
  takes(all) {
    this.all = all;
    this.last = ''; // the line says what is heard from now on, also if it is as little as before
    const name = (one) => JSON.stringify([one.name, one.files, one.when, one.loops, one.again]);
    const had = [...this.lanes];
    this.lanes = [...['day', 'night'].flatMap((time) => [['music', MUSIC], ['around', all[time].loud]].filter(([what]) => all[time][what]).map(([what, own]) => (
      { what, name: all[time][what][0], files: [all[time][what][1]], when: [time], loud: own, everywhere: true, loops: what === 'around', again: true, wait: [what === 'music' ? all.wait : 0, 0], strays: [0, 0], at: [0, 0, 0] }))),
    ...all.placed].map((one) => {
      const at = had.findIndex((lane) => name(lane.one) === name(one));
      return at < 0 ? { one, turn: 0, busy: false, off: [0, 0] } : Object.assign(had.splice(at, 1)[0], { one });
    });
    for (const lane of had) this.stop(lane, true);
  }

  end() {
    clearInterval(this.looks);
    for (const lane of this.lanes) this.stop(lane);
    this.air?.close().catch(() => {});
    this.kept.clear();
    [this.air, this.lanes, this.last] = [null, [], ''];
  }

  /** How loud it is now, 0 to 1: for tests, which have no ears */
  level() {
    const waves = new Float32Array(this.meter.fftSize);
    this.meter.getFloatTimeDomainData(waves);
    return Math.max(...waves.map(Math.abs));
  }

  look() {
    if (!this.on) return;
    const { at, right, time } = this.where();
    const rows = [];
    for (const lane of this.lanes) {
      const { one } = lane;
      const way = [one.at[0] + lane.off[0] - at[0], one.at[1] + lane.off[1] - at[1], one.at[2] - at[2]];
      const now = one.when.includes(time) ? loud(one, Math.hypot(...way)) : 0;
      if (now && !lane.busy) this.play(lane);
      else if (!now && lane.busy && lane.source) this.stop(lane, true);
      if (lane.gain) {
        lane.gain.gain.setTargetAtTime(now, this.air.currentTime, SOFTLY);
        lane.pan.pan.setTargetAtTime(one.everywhere ? 0 : side(way, right), this.air.currentTime, SOFTLY);
      }
      if (now > LEAST) rows.push([one.name, one.everywhere ? null : Math.round(Math.hypot(...way)), Math.round(now * 100) / 100]);
    }
    const said = JSON.stringify(rows.map(([name, away]) => [name, away]));
    if (said !== this.last) { this.last = said; this.told(rows); }
  }

  /** The sound of a file, unpacked once */
  data(file) {
    if (!this.kept.has(file)) {
      this.kept.set(file, fetch(file).then((answer) => answer.arrayBuffer()).catch((err) => { this.kept.delete(file); throw Object.assign(err, { lost: true }); }).then((data) => {
        const own = unpacked(data);
        if (!own) return this.air.decodeAudioData(data);
        const made = this.air.createBuffer(own.lanes.length, own.lanes[0].length, own.rate);
        own.lanes.forEach((lane, n) => made.copyToChannel(lane, n));
        return made;
      }));
    }
    return this.kept.get(file);
  }

  async play(lane) {
    const { one } = lane;
    const air = this.air;
    lane.busy = true;
    lane.off = one.strays.map((far) => (Math.random() * 2 - 1) * far);
    const file = one.files[one.mixed ? Math.floor(Math.random() * one.files.length) : lane.turn++ % one.files.length];
    try {
      const data = await this.data(file);
      if (air !== this.air || !lane.busy) return;
      lane.gain ??= air.createGain();
      if (!lane.pan) { lane.gain.gain.value = 0; lane.pan = air.createStereoPanner(); lane.gain.connect(lane.pan).connect(this.out); }
      lane.source = Object.assign(air.createBufferSource(), { buffer: data, loop: one.loops });
      lane.source.connect(lane.gain);
      lane.source.onended = () => this.ended(lane, air);
      lane.source.start();
    } catch (err) { // a file that this browser can't read is silent, and the others are heard
      if (air === this.air && lane.busy && err.lost) lane.next = setTimeout(() => { lane.busy = false; }, LATER);
    }
  }

  /** Something is heard once, such as a door that opens or somebody who greets. place: [x, y, z], or null if it is heard everywhere alike. from: as where() gives it, if it began a while ago */
  async once(file, place = null, from = this.where()) {
    const { air } = this;
    if (!air) return;
    const { at, right } = from;
    const way = place && [place[0] - at[0], place[1] - at[1], (place[2] ?? at[2]) - at[2]];
    const own = way ? loud(ONCE, Math.hypot(...way)) : ONCE.loud;
    if (!own) return;
    try {
      const data = await this.data(file);
      if (air !== this.air) return;
      const [gain, pan] = [air.createGain(), air.createStereoPanner()];
      gain.gain.value = own;
      pan.pan.value = way ? side(way, right) : 0;
      gain.connect(pan).connect(this.out);
      const source = Object.assign(air.createBufferSource(), { buffer: data });
      source.connect(gain);
      source.onended = () => pan.disconnect();
      source.start();
    } catch { /* a file that this browser can't read is silent */ }
  }

  /** Once is once. What comes again waits as long as it says */
  ended(lane, air) {
    lane.source = null;
    if (!lane.one.again || air !== this.air) return;
    const [wait, more] = lane.one.wait;
    lane.next = setTimeout(() => { lane.busy = false; }, Math.max(0, wait + (Math.random() * 2 - 1) * more) * 1000);
  }

  stop(lane, softly = false) {
    clearTimeout(lane.next);
    const { source } = lane;
    if (source) {
      source.onended = null;
      if (softly) lane.gain?.gain.setTargetAtTime(0, this.air.currentTime, SOFTLY);
      try { source.stop(softly ? this.air.currentTime + SOFTLY * 5 : 0); } catch { /* it had ended by itself */ }
    }
    Object.assign(lane, { source: null, busy: false });
  }
}

/** The button that begins and ends it, and the line that says what is heard. all(): a promise of what there is, or of nothing. put(line): takes the line in. notice(words): says something to the person.
 *  stays(): whether it goes on where nothing is heard, for somebody walks about there and it may be another place soon */
export function hearsIt(button, world, all, notice, stays = () => false) {
  const line = document.createElement('p');
  line.className = 'earshot';
  line.hidden = true;
  const ear = new Earshot(() => seen(world), (rows) => {
    const far = ear.all.placed.length - rows.filter(([, away]) => away !== null).length;
    line.textContent = [...rows.map(([name, away]) => (away === null ? name : `${name}, ${away ? `${away} m` : 'right here'}`)), far && !rows.some(([, away]) => away !== null) ? 'Come closer to hear what lies here and there' : ''].filter(Boolean).join(' · ') || 'Silence';
  });
  const says = (on) => { line.hidden = !on; button.setAttribute('aria-pressed', on); dispatchEvent(new Event('hearing')); };
  let turn = 0; // of several questions only the answer to the last one counts
  let waits = false; // whether it is to begin, and what there is isn't known yet
  const off = () => { turn += 1; waits = false; ear.end(); says(false); };
  const begins = async () => {
    const mine = ++turn;
    waits = true;
    let its;
    try { its = await all(); } catch (err) { if (mine === turn) { waits = false; throw err; } }
    if (mine !== turn) return;
    waits = false;
    if (!its?.placed && stays()) its = SILENT;
    if (!its?.placed) { notice('Nothing is heard here. An area gets its music and its background in its settings, and sounds are placed like things.'); return; }
    dispatchEvent(new Event('hearsall')); // a single sound that is just played ends
    ear.begin(its);
    says(true);
  };
  button.setAttribute('aria-pressed', 'false');
  button.addEventListener('click', () => (ear.on ? off() : begins().catch((err) => { off(); notice(err.message); })));
  addEventListener('hearsone', off);
  /** The area was changed: what is heard follows, and nothing begins anew */
  const again = async () => {
    if (waits) { await begins().catch((err) => { off(); notice(err.message); }); return; } // it was to begin somewhere else
    if (!ear.on) return;
    const mine = ++turn, its = await all().catch(() => null);
    if (mine !== turn || !ear.on) return;
    if (its?.placed) ear.takes(its); else if (stays()) ear.takes(SILENT); else off();
  };
  return { line, off, begins, ear, again };
}
