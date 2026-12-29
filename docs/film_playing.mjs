// Somebody plays an area, tells their agent what they want there, sees it come, stops, and goes on building: by hand and in words. See make_film.py, which starts this.
// Time goes by only from one picture to the next, so the film is as smooth on a slow computer as on a fast one.
import { mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { drive, goes as goer, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from '../toolset/at_hand.mjs';
import { Engine } from '../toolset/engine.mjs';
const [url, command, into, module, area] = process.argv.slice(5);
const agent = new Engine(JSON.parse(command), { name: 'claude-code', env: { AURORA_HAND: '', AURORA_PREVIEW: 'address' } });
const RATE = 10;
rmSync(into, { recursive: true, force: true }); mkdirSync(into, { recursive: true });
drive(async ({ call, run, shot }) => {
  const { until, calm, press, screen } = atHand({ call, run, shot }, 'film');
  const say = (...words) => process.stderr.write(`${new Date().toTimeString().slice(0, 8)} ${words.join(' ')}\n`);
  const does = async (tool, given) => { const got = (await agent.call(tool, given)).text; say(tool, got.replace(/\s+/g, ' ').slice(0, 400)); return got; };
  await does('open_module', { module });
  await does('fast_mode', { on: true });
  await screen(false); await goer(call)(url); await until('document.documentElement?.dataset.ready');
  if (!await run(`return Boolean(document.querySelector('#tree [data-key="area:${area}"]'))`)) await run("[...document.querySelectorAll('#first .rows button')].find((one) => one.innerText.toLowerCase().startsWith('played')).click()");
  await until(`document.querySelector('#tree [data-key="area:${area}"]')`); await calm();
  await run(`document.querySelector('#tree [data-key="area:${area}"]').click()`);
  await until(`document.documentElement.dataset.shown === 'area:${area}' && !$('plays').hidden`); await calm();
  await until("$('towhom').textContent === 'Claude'");
  let n = 0;
  await run(`window.film = { t: performance.now(), q: [] }; const real = requestAnimationFrame.bind(window);
    performance.now = () => film.t; window.requestAnimationFrame = (run) => { film.q.push(run); return film.q.length; }; film.real = real;
    film.step = (ms) => { film.t += ms; for (const one of film.q.splice(0)) one(film.t); };
    const hand = document.createElement('div'); hand.id = 'hand_'; hand.innerHTML = '<svg viewBox="0 0 24 24" width="24" height="24"><path d="M5 2l14 11-6 1 4 7-3 1.500-4-7-5 4z" fill="#fff" stroke="#111" stroke-width="1.400"/></svg>';
    Object.assign(hand.style, { position: 'fixed', left: '0', top: '0', zIndex: 99999, pointerEvents: 'none', transform: 'translate(640px, 700px)' }); document.body.append(hand); film.hand = [640, 700];`);
  const frame = async () => {
    await run(`film.step(${500 / RATE}); film.step(${500 / RATE}); return new Promise((done) => film.real(() => done()))`);
    const { data } = await call('Page.captureScreenshot', { format: 'jpeg', quality: 92 });
    writeFileSync(join(into, `${String(n).padStart(4, '0')}.jpg`), Buffer.from(data, 'base64')); n += 1;
  };
  const film = async (seconds) => { for (let k = 0; k < Math.round(seconds * RATE); k += 1) await frame(); };
  /** The hand goes there in so many seconds, and presses */
  const goes = async (words, seconds = 0.6, click = true) => {
    const [x, y] = await run(`const { left, top, width, height } = (${words}).getBoundingClientRect(); return [left + width / 2, top + height / 2]`), from = await run('return film.hand'), many = Math.round(seconds * RATE);
    for (let k = 1; k <= many; k += 1) { const part = (1 - Math.cos(Math.PI * k / many)) / 2, at = [0, 1].map((i) => from[i] + ([x, y][i] - from[i]) * part); await run(`film.hand = [${at}]; $('hand_').style.transform = 'translate(${at[0]}px, ${at[1]}px)'`); await frame(); }
    if (click) await run(`(${words}).click()`);
  };
  const key = (type, code, k) => call('Input.dispatchKeyEvent', { type, code, key: k });
  const types = async (words, each = 2) => { for (let k = 0; k < words.length; k += each) { await call('Input.insertText', { text: words.slice(k, k + each) }); await frame(); } };
  const answered = async () => { for (let k = 0; k < 600; k += 1) { await sleep(100); if (!await run("return $('work').classList.contains('busy')")) return; await run('film.step(1)'); } };

  await film(0.6);
  await goes("$('plays')");
  for (let k = 0; k < 400 && !await run("return Boolean(document.documentElement.dataset.plays && $('game').querySelector('header'))"); k += 1) { await sleep(50); await run('film.step(20)'); }
  await film(0.8);
  await run('document.activeElement.blur()');
  await key('keyDown', 'KeyW', 'w'); await film(1.6); await key('keyUp', 'KeyW', 'w');
  say('stands at', await run("return $('game').dataset.at"));
  await film(0.3);
  await press('t');
  await types('a round table with candles and stools here');
  await film(0.3);
  await press('Enter');
  for (let k = 0; k < 100 && await run("return $('toldso').className") !== 'waits'; k += 1) await sleep(50);
  await film(0.5);
  await shot('film_tells');
  await run("$('tell').blur()");
  await key('keyDown', 'KeyD', 'd'); await film(1.2);
  const at = await run("return $('game').dataset.at.split(' ').map(Number)"), text = await does('area_map', { area });
  say('hears', text.split('THE USER SAYS')[1]?.slice(0, 500) ?? 'NOTHING');
  await key('keyUp', 'KeyD', 'd');
  const spot = /stand at ([\d.]+), ([\d.]+)/.exec(text)?.slice(1).map(Number) ?? at;
  await does('furnish', { area, what: 'a round table with three candles, two mugs and three stools', where: `at ${spot.map(Math.round).join(', ')}` });
  await answered(); await sleep(2500); await answered();
  await film(1.6);
  await does('make_person', { who: 'Lark, a young bard in a green tunic who makes music by the fire', area });
  await answered(); await sleep(2500); await answered();
  await key('keyDown', 'KeyA', 'a'); await film(1.0); await key('keyUp', 'KeyA', 'a');
  await film(0.8);
  await goes("$('plays')");
  await answered(); await film(0.8);
  // and on they work, by hand and in words
  const row = (key) => `document.querySelector('#tree [data-key="${key}"]')`, there = (what) => run(`return Boolean(${what})`);
  if (!await there(row(`in:${area}/placeable`))) { await run(`${row(`area:${area}`)}.click()`); await answered(); }
  if (!await there(`document.querySelector('#tree [data-key^="thing:${area}/placeable"]')`)) { await goes(row(`in:${area}/placeable`), 0.8); await answered(); }
  await film(0.2);
  const table = `[...document.querySelectorAll('#tree [data-key^="thing:${area}/placeable"]')].filter((one) => /table/i.test(one.innerText)).at(-1)`;
  say('tables', await run(`return ${table}?.dataset.key + ' ' + ${table}?.innerText`));
  await run(`${table}.scrollIntoView({ block: 'center' })`);
  await goes(table, 0.7);
  await answered(); await film(1.8);
  await goes("[...document.querySelectorAll('#does button')].find((one) => one.innerText === 'Turn right')", 0.7); await answered(); await film(0.4);
  await run('document.activeElement.blur()');
  await press('t');
  await types('a barrel beside this one', 2);
  await press('Enter');
  for (let k = 0; k < 100 && await run("return $('toldso').className") !== 'waits'; k += 1) await sleep(50);
  await film(0.8);
  const [x, y] = spot;
  say('hears', (await does('place', { area, things: [{ kind: 'placeable', what: 'barrel', x: Math.round(x) + 1.5, y: Math.round(y) + 1 }] })).split('THE USER SAYS')[1]?.slice(0, 400) ?? 'NOTHING');
  await answered(); await sleep(2500); await answered();
  await film(2);
  await shot('film_end');
  say(n, 'pictures');
  return { n };
}).finally(() => agent.stop());
