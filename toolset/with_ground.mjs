// Somebody changes the ground of a hall with the mouse, in a real browser without a window: a pool, a corridor, a building, another one where there is no room, both are taken away again, and all of it is undone.
// It tells what they saw, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const until = async (what, seconds = 60) => {
    for (const end = Date.now() + seconds * 1000; Date.now() < end; await sleep(50)) if (await run(`return Boolean(${what})`)) return;
    await shot('with_ground_stuck');
    throw new Error(`never: ${what}. The page says: ${await run("return [$('work'), $('notice'), $('hint'), $('undo')].map((one) => one.textContent || one.title).join(' / ')")}`);
  };
  const calm = async () => { await sleep(50); await until("!$('work').classList.contains('busy')"); };
  const press = async (key) => { for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key }); };
  const mouse = (type, [x, y], more = {}) => call('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' && !more.buttons ? 'none' : 'left', clickCount: 1, ...more });
  const says = () => run("return $('name').hidden ? '' : $('name').innerText");
  const lies = () => run("const [a, b] = [$('name'), $('stage')].map((one) => one.getBoundingClientRect()); return [a.left - b.left, b.right - a.right, a.top - b.top, b.bottom - a.bottom, a.right]");
  const map = () => run("const { call } = await import('./page/small.js'); return call('area_map', { area: 'hall' })");
  const state = async () => ({ undo: await run("return $('undo').disabled ? '' : $('undo').title"), told: await run("return $('notice').classList.contains('on') ? $('notice').innerText : ''"), held: await run("return document.documentElement.dataset.held ?? ''") });
  const out = { cut: [], beside: 0 };

  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await call('Emulation.setDeviceMetricsOverride', { width: 1280, height: 800, deviceScaleFactor: 1, mobile: false });
  await call('Page.navigate', { url });
  await until("document.documentElement.dataset.ready");
  await run("[...document.querySelectorAll('#first .rows button')].find((one) => one.innerText.startsWith('yard')).click()");
  await until("document.documentElement.dataset.shown === 'area:hall'");
  await calm();
  await press('p');
  await until("document.querySelector('#palette .row')");
  await calm();
  await run("document.querySelector('#palette [data-key=\"put:ground\"]').click()");
  out.first = await run("return [...document.querySelectorAll('#palette .row')].slice(0, 6).map((one) => one.querySelector('span:not(.fold)').innerText)");
  out.map = await map();

  const [left, top, wide, high] = await run("const at = $('view').getBoundingClientRect(); return [at.left, at.top, at.width, at.height]");
  /** Takes it and finds out where which corner or tile is */
  const take = async (words) => {
    await run(`$('search').value = '${words}'; $('search').dispatchEvent(new Event('input'))`);
    await run("[...document.querySelectorAll('#palette .row')].find((one) => one.dataset.key.startsWith('put:ground/')).click()");
    await until("document.documentElement.dataset.inhand");
    const spots = {};
    Object.assign(out, { full: {}, free: {} });
    for (let v = 0.15; v < 0.95; v += 0.05) for (let u = 0.05; u < 0.95; u += 0.05) {
      const at = [Math.round(left + wide * u), Math.round(top + high * v)];
      await mouse('mouseMoved', at);
      const words = await says(), sides = words ? await lies() : [];
      if (sides.slice(0, 4).some((room) => room < -1)) out.cut.push([words, ...sides]);
      if (sides[4] < at[0]) out.beside += 1;
      const cell = words.match(/(\d+, \d+)(\. It has no room here)?$/);
      if (cell) spots[cell[1]] = at;
      if (cell) (cell[2] ? out.full : out.free)[cell[1]] = at;
    }
    return spots;
  };
  const stroke = async (name, those, modifiers = 0) => {
    await mouse('mouseMoved', those[0]);
    await mouse('mousePressed', those[0]);
    for (const spot of those.slice(1)) await mouse('mouseMoved', spot, { buttons: 1, button: 'left', modifiers });
    await shot(`with_ground_${name}`);
    await mouse('mouseReleased', those.at(-1));
    await calm();
    out[name] = { ...await state(), map: await map() };
  };

  let spots = await take('water');
  out.corners = Object.keys(spots);
  out.hint = await run("return $('hint').innerText");
  await stroke('pool', [spots['1, 1'], spots['2, 2']], 8);
  spots = await take('corridor');
  out.tiles = Object.keys(spots);
  await stroke('wrong', [spots['1, 1'], spots['2, 1']]);
  await stroke('way', [spots['4, 0'], spots['5, 0']]);

  await mouse('mouseMoved', spots['1, 1']);
  await mouse('mousePressed', spots['1, 1']);
  await mouse('mouseMoved', spots['0, 1'], { buttons: 1, button: 'left' });
  await press('Escape');
  await mouse('mouseReleased', spots['0, 1']);
  await calm();
  out.stopped = await state();
  await press('Escape');
  out.empty = await state();

  await take('stairs');
  out.room = [Object.keys(out.free), Object.keys(out.full)];
  const there = out.free[out.room[0][0]];
  await stroke('stairs', [there]);
  await stroke('twice', [there]);
  out.red = await run("return $('notice').classList.contains('bad')");
  spots = await take('features and');
  await stroke('gone', [spots[out.room[0][0]]]);
  spots = await take('corridors');
  await stroke('rubbed', [spots['4, 0'], spots['5, 0']]);
  await press('Escape');

  await run("document.querySelector('[data-side=tree]').click()");
  for (const _ of [1, 2, 3, 4, 5]) { await run("$('undo').click()"); await calm(); }
  out.undone = { ...await state(), map: await map() };
  return out;
});
