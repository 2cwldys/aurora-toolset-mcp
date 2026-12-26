// The page for the phone in a real browser without a window, with a real finger: node phone_taps.mjs BROWSER FOLDER. The folder has page.html with {data} in it. Tells as JSON what was seen.
// A made-up area: flat ground, a throne in its middle and a wall behind it. Four pictures from around it, and a second sheet by night.
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { NOTHING, drive, sleep } from './phone_browser.mjs';

const folder = process.argv[3];
const [WIDE, HIGH, NEAR, FAR, OPEN, ASPECT] = [45, 36, 2, 40, Math.tan(16 * Math.PI / 180), 1.25];
const BOXES = [[2, [-0.5, 0, -0.5], [0.5, 2, 0.5]], [3, [-3, 0, -2.2], [3, 3, -2]]]; // number, corners: x, up, z
const turn = ([x, y, z], [a, b, c, w]) => { const [p, q, r] = [2 * (b * z - c * y), 2 * (c * x - a * z), 2 * (a * y - b * x)]; return [x + w * p + b * r - c * q, y + w * q + c * p - a * r, z + w * r + a * q - b * p]; };
const TILT = -0.25;
const eyes = [0, 1, 2, 3].map((n) => {
  const side = n * Math.PI / 2;
  const [s, c, u, v] = [Math.sin(side / 2), Math.cos(side / 2), Math.sin(TILT / 2), Math.cos(TILT / 2)];
  const way = [c * u, s * v, -s * u, c * v];
  return [...turn([0, 0, 8], way).map((one, k) => one + [0, 1, 0][k]), ...way];
});

/** [number, how deep] of what the eye sees there */
function seen(eye, x, y) {
  const way = turn([(2 * x - 1) * OPEN * ASPECT, (1 - 2 * y) * OPEN, -1], eye.slice(3));
  let best = way[1] < 0 ? [1, -eye[1] / way[1]] : [0, Infinity];
  for (const [n, low, top] of BOXES) {
    let [from, to] = [0, Infinity];
    for (let k = 0; k < 3; k += 1) {
      const [a, b] = [(low[k] - eye[k]) / way[k], (top[k] - eye[k]) / way[k]];
      [from, to] = [Math.max(from, Math.min(a, b)), Math.min(to, Math.max(a, b))];
    }
    if (from < to && from < best[1]) best = [n, from];
  }
  return best;
}

/** The very point there, and where another eye has it in its picture */
const reached = (eye, x, y) => turn([(2 * x - 1) * OPEN * ASPECT, (1 - 2 * y) * OPEN, -1], eye.slice(3)).map((v, k) => eye[k] + v * seen(eye, x, y)[1]);
const from = (eye, at) => { const [x, y, z] = turn(at.map((v, k) => v - eye[k]), [...eye.slice(3, 6).map((v) => -v), eye[6]]); return [(1 - x / (z * OPEN * ASPECT)) / 2, (1 + y / (z * OPEN)) / 2]; };

/** The same packing as the previewer's own: its very lines */
async function packed() {
  const source = readFileSync(new URL('../previewer/page/scan.js', import.meta.url), 'utf8').replace(/\r/g, '');
  const rows = new Function('LEVELS', `return function ${source.match(/\n {2}(rows\(\) \{[\s\S]*?\n {2}\})\n/)[1]}`)(Number(source.match(/LEVELS = (\d+)/)[1]));
  const pages = eyes.map((eye) => {
    const dots = new Uint8Array(WIDE * HIGH * 4);
    for (let y = 0; y < HIGH; y += 1) {
      for (let x = 0; x < WIDE; x += 1) {
        const [n, deep] = seen(eye, (x + 0.5) / WIDE, (y + 0.5) / HIGH);
        const step = Math.round(Math.min(1, Math.max(0, (1 / deep - 1 / FAR) / (1 / NEAR - 1 / FAR))) * 65535);
        dots.set([step >> 8, step & 255, n, 0], ((HIGH - 1 - y) * WIDE + x) * 4);
      }
    }
    return rows.call({ wide: WIDE, high: HIGH, dots });
  });
  const one = WIDE * HIGH;
  const all = new Uint8Array(one * 3 * pages.length);
  pages.forEach((page, n) => { for (let k = 0; k < 3; k += 1) all.set(page.subarray(k * one, (k + 1) * one), (k * pages.length + n) * one); });
  const small = await new Response(new Blob([all]).stream().pipeThrough(new CompressionStream('deflate-raw'))).arrayBuffer();
  return { wide: WIDE, high: HIGH, near: NEAR, far: FAR, open: OPEN, aspect: ASPECT, eyes: eyes.flat(), data: Buffer.from(small).toString('base64') };
}

const DOT = 'data:image/gif;base64,R0lGODlhAQABAIAAAFVmd////yH5BAAAAAAALAAAAAABAAEAAAICRAEAOw==';
const sheet = (name, more) => ({ name, kind: 'around', word: name, frames: 4, columns: 2, rows: 2, size: [720, 576], file: DOT, tags: [{ n: 3, at: [[0.11, 0.1, 9], 0, 0, 0] }, { n: 1, at: [[0.1, 0.1, 5], 0, 0, 0] }, { n: 2, at: [[0.9, 0.1], 0, 0, 0] }], ...more });
const asked = ['a tall throne', 'a rug', 'a lamp', 'two chests', 'a bench', 'four pillars', 'a banner', 'a priest', 'a cook'].map((words) => ({ words, state: 'there', why: '', area: 'hall', about: '' }));
asked.push({ words: 'blue', state: 'wrong', why: "Guard 2: outfit isn't <b>blue</b>", area: 'hall', about: 'two guards' }, { words: 'a dog', state: 'missing', why: '', area: '', about: '' }, { words: 'it "sings"', state: 'open', why: 'no library knows', area: '', about: '' },
  { words: 'a cat', state: 'crossed out', why: '', area: '', about: '' }, { words: 'scary', state: 'for your eyes', why: '', area: '', about: '' });
const preview = { asked, scene: 'hall-1', title: 'Hall', said: '', number: 1, state: 'preview', photo: DOT, tags: [{ n: 1, what: 'Lamp' }, { n: 2, what: 'Chest', words: 'from the PC', own: true }], names: ['Throne', 'Wall rug'],
  inside: true, ground: true, places: [], facts: [], notes: [], sheets: [sheet('day', { scan: await packed() }), sheet('night', { scan: 'day' }), sheet('move1', { kind: 'move', seconds: 1, scan: await packed(), tags: [] })] };
const page = readFileSync(join(folder, 'page.html'), 'utf8').replace('{data}', () => JSON.stringify({ previews: [preview, { ...preview, scene: 'hall-0', asked: [], title: 'Before', sheets: [sheet('day', { tags: [{ n: 3, at: [0, 0, 0, 0] }], scan: undefined })], tags: [{ n: 3, what: 'Door' }] }], built: [], all: null }).replace(/</g, '\\u003c'));
// what claude.ai gives a page that has a store. The real one is slow, tells each change again, and its answers are frozen
const STORE = `<script>{ const docs = new Map(JSON.parse(localStorage.getItem('store') ?? '[]')); let next; window.writes = []; window.docs = docs;
const tell = () => { localStorage.setItem('store', JSON.stringify([...docs])); setTimeout(() => next?.({ docs: [...docs].map(([id, body]) => ({ id, exists: true, data: () => Object.freeze(JSON.parse(body)) })), metadata: { fromCache: false } }), 40); };
window.claude = { use: async (name) => { await new Promise((done) => { setTimeout(done, 300); }); return name === 'db' ? Object.freeze({ doc: (path) => ({ set: async (body) => { writes.push(path); await new Promise((done) => { setTimeout(done, 60); });
  docs.set(path.split('/')[1], JSON.stringify(body)); tell(); }, delete: async () => { docs.delete(path.split('/')[1]); tell(); } }), collection: () => ({ onSnapshot: (heard) => { next = heard; tell(); return () => {}; } }) }) : null; } }; }</script>`;
for (const [name, more] of [['alone.html', NOTHING], ['store.html', NOTHING + STORE]]) writeFileSync(join(folder, name), page.replace('<script type="application/json"', () => `${more}<script type="application/json"`));

await drive(async ({ call, run, until, touch, shot, open: go }) => {
  /** A finger at a point of the picture, 0 to 1; to: it goes on to there */
  const finger = async (x, y, to) => {
    const [left, top, wide, high] = await run('scrollTo(0, 0); const box = $("turn").getBoundingClientRect(); return [box.left, box.top, box.width, box.height]');
    const [a, b] = [left + x * wide, top + y * high];
    await touch('touchStart', a, b);
    for (let n = 1; to && n <= 6; n += 1) await touch('touchMove', a + (to - x) * wide * n / 6, b);
    await touch('touchEnd');
    await sleep(120);
  };
  /** A tap that sets tag n. The page reads the grid of the picture first, which takes a slow computer longer than any fixed time */
  const set = async (n, x, y) => { await finger(x, y); await until(`[...document.querySelectorAll(".tag.own")].some((one) => one.n === ${n})`); };
  const press = (words) => run(`[...document.querySelectorAll('button')].find((one) => one.textContent === '${words}').click()`);
  const open = (name) => go(name, 'document.querySelector(".tag")');
  const write = async (words) => { await run('$("about").focus(); $("about").select()'); await call('Input.insertText', { text: words }); await call('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13, text: '\r' }); await sleep(80); };
  const flags = () => run('return [...document.querySelectorAll(".tag.own")].map((one) => [one.n, one.hidden ? null : [one.style.left, one.style.top].map((v) => Number.parseFloat(v) / 100)])');
  const out = {};
  await open('alone.html');
  out.first = await flags(); // that of the PC looks like one of the user
  const numbers = () => run('return [...document.querySelectorAll(".tag")].filter((one) => !one.hidden).map((one) => one.n).sort()');
  out.numbers = [await numbers()];
  await press('Numbers');
  out.numbers.push(await numbers());
  await press('Numbers');
  await finger(0.5, 0.45);
  out.untouched = await run('return $("mine").hidden'); // nothing without the button
  await press('Tag something');
  await set(4, 0.5, 0.45);
  out.named = await run('return $("one").querySelector("p").textContent');
  await write('make it {gold}, "please"');
  await set(5, 0.5, 0.9); // the floor
  await set(6, 0.12, 0.35); // the wall
  out.before = await flags();
  await finger(0.8, 0.5, 0.525); // turns by a quarter, and sets none
  out.turned = [await run('return $("turn").getAttribute("aria-valuenow")'), await flags()];
  await finger(0.8, 0.5, 0.525);
  out.behind = await flags();
  out.right = [[0.5, 0.9006], [0.1205, 0.3494]].map(([x, y]) => from(eyes[1], reached(eyes[0], x, y)));
  await press('night');
  await until('$("views").querySelector("[data-name=night]").getAttribute("aria-pressed") === "true"');
  out.night = await flags();
  await press('move1');
  await until('$("turn").getAttribute("aria-label") === "move1"');
  out.moving = await flags();
  await run('$("far").value = 0; $("far").dispatchEvent(new Event("input"))'); // else a slow computer taps another picture of it
  await set(7, 0.5, 0.45);
  await run('[...document.querySelectorAll("#mine li button")].find((one) => one.textContent.startsWith("#5")).click()');
  await sleep(200);
  await run('$("gone").click(); [...document.querySelectorAll(".tag")].find((one) => one.n === 1).click()');
  await write('off at night');
  await run('$("copy").click()');
  await sleep(100);
  out.line = await run('return $("line").value');
  out.way = await run('return $("way").textContent');
  out.low = await run('return [...document.querySelectorAll("button, input")].filter((one) => one.offsetParent && one.getBoundingClientRect().height < 44).map((one) => one.outerHTML.slice(0, 90))');
  out.wide = await run('return document.documentElement.scrollWidth');
  await run('$("one").scrollIntoView()');
  for (const theme of ['light', 'dark']) { await run(`document.documentElement.dataset.theme = '${theme}'`); await shot(theme); }
  await open('alone.html');
  out.again = await run('return $("mine").innerText'); // after a reload
  // the list of what was asked for: what is there waits behind a tap, and what is crossed out can be taken back until the agent has read it
  const asks = () => run('return [$("asks").querySelector("b").textContent, [...$("asks").querySelectorAll(":scope > ul > li")].map((one) => [one.dataset.state, one.innerText.replace(/\\s+/g, " ")]), $("asks").querySelector("summary").textContent]');
  const leave = (words) => run(`[...document.querySelectorAll('#asks li')].find((one) => one.querySelector('span').textContent === '${words}').querySelector('button').click()`);
  out.asks = await asks();
  await leave('a dog');
  await leave('scary');
  await leave('scary');
  await run('$("asks").querySelector("details").open = true');
  await leave('a cook');
  out.left = [await asks(), await run('return $("asks").querySelector("details").open')];
  await run('$("outs").querySelector("button").click()');
  await sleep(100);
  out.outs = await run('return [$("outs").querySelector("textarea").value, $("outs").innerText]');
  await run('$("asks").scrollIntoView()');
  for (const theme of ['light', 'dark']) { await run(`document.documentElement.dataset.theme = '${theme}'`); await shot(`asked_${theme}`); }
  out.asks_low = await run('return [...document.querySelectorAll("#asks button, #asks summary, #outs button")].filter((one) => one.getBoundingClientRect().height < 44).length + document.documentElement.scrollWidth - 390');
  await open('alone.html');
  out.outs_stay = (await asks())[0];
  await run('localStorage.clear()');

  await open('store.html');
  await press('Tag something');
  await set(4, 0.5, 0.45); // sooner than the store is there
  await write('silver');
  await until('docs.size === 1 && JSON.parse([...docs.values()][0]).words === "silver"');
  out.stored = await run('return [[...docs.keys()], JSON.parse([...docs.values()][0]), $("way").textContent]');
  await run('localStorage.removeItem("tags"); docs.set("old-1-7", JSON.stringify({ scene: "old-1", n: 7, set: 5 })); docs.set("hall-1-8", JSON.stringify({ scene: "hall-1", n: 8, what: "<b>Lamp</b>", words: 5, set: Date.now(), sheet: "day", frame: 0, x: 0.3, y: 0.3, at: "x" })); localStorage.setItem("store", JSON.stringify([...docs]))');
  await open('store.html');
  await until('!docs.has("old-1-7")');
  await sleep(200);
  out.reloaded = [await run('return writes'), await run('return $("mine").innerText'), await flags()];
  await run('[...document.querySelectorAll(".tag")].find((one) => one.n === 4).click()');
  await run('$("gone").click()');
  await until('JSON.parse(docs.get("hall-1-4")).gone');
  out.gone = await run('return JSON.parse(docs.get("hall-1-4")).line');
  // a tap right after a swipe has no click, one with the mouse has, and the right button means something else: each time one tag, and it is the chosen one
  const newest = () => run('return [[...document.querySelectorAll(".tag.own")].map((one) => one.n).filter((n) => n > 8), $("one").hidden, $("about").dataset.n]');
  out.quick = [];
  await press('Tag something');
  for (const wait of [0, 60, 120]) {
    await finger(0.8, 0.5, 0.525);
    await sleep(wait);
    await set(9 + out.quick.length, 0.2 + out.quick.length * 0.3, 0.9);
    out.quick.push(await newest());
  }
  const [left, top, wide, high] = await run('const box = $("turn").getBoundingClientRect(); return [box.left, box.top, box.width, box.height]');
  for (const button of ['right', 'left']) for (const type of ['mousePressed', 'mouseReleased']) await call('Input.dispatchMouseEvent', { type, button, clickCount: 1, x: left + wide * 0.35, y: top + high * 0.8 });
  await until('[...document.querySelectorAll(".tag.own")].some((one) => one.n === 12)');
  await sleep(200);
  out.mouse = await newest();
  await leave('a dog');
  await until('[...docs.keys()].some((id) => id.startsWith("out-"))');
  out.outs_kept = await run('return [JSON.parse([...docs].find(([id]) => id.startsWith("out-"))[1]).line, $("outs").innerText]');
  await leave('a dog');
  await until('![...docs.keys()].some((id) => id.startsWith("out-"))');
  return out;
});
