// Somebody changes the ground of a hall with the mouse, in a real browser without a window: a pool, a corridor, a building, another one where there is no room, both are taken away again, and all of it is undone.
// It tells what they saw, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, press, mouse, begin } = atHand({ call, run, shot }, 'with_ground');
  const says = () => run("return $('name').hidden ? '' : $('name').innerText");
  const lies = () => run("const [a, b] = [$('name'), $('stage')].map((one) => one.getBoundingClientRect()); return [a.left - b.left, b.right - a.right, a.top - b.top, b.bottom - a.bottom, a.right]");
  const map = () => run("const { call } = await import('./page/small.js'); return call('area_map', { area: 'hall' })");
  const state = async () => ({ undo: await run("return $('undo').disabled ? '' : $('undo').title"), told: await run("return $('notice').classList.contains('on') ? $('notice').innerText : ''"), held: await run("return document.documentElement.dataset.held ?? ''") });
  const out = { cut: [], beside: 0 };

  await begin(url);
  await press('p');
  await until("document.querySelector('#palette .row')");
  await calm();
  await run("document.querySelector('#palette [data-key=\"put:ground\"]').click()");
  out.first = await run("return [...document.querySelectorAll('#palette .row')].slice(0, 6).map((one) => one.querySelector('span:not(.fold)').innerText)");
  out.map = await map();

  const [left, top, wide, high] = await run("const at = $('view').getBoundingClientRect(); return [at.left, at.top, at.width, at.height]");
  /** Takes it from the palette into the hand */
  const take = async (words) => {
    await run(`$('search').value = '${words}'; $('search').dispatchEvent(new Event('input'))`);
    await run("[...document.querySelectorAll('#palette .row')].find((one) => one.dataset.key.startsWith('put:ground/')).click()");
    await until("document.documentElement.dataset.inhand");
  };
  /** Where which corner or tile is. The camera stays, so once for the corners and once for the tiles is enough: it asks at 290 places */
  const scan = async () => {
    const spots = {};
    for (let v = 0.15; v < 0.95; v += 0.05) for (let u = 0.05; u < 0.95; u += 0.05) {
      const at = [Math.round(left + wide * u), Math.round(top + high * v)];
      await mouse('mouseMoved', at);
      const words = await says(), sides = words ? await lies() : [];
      if (sides.slice(0, 4).some((room) => room < -1)) out.cut.push([words, ...sides]);
      if (sides[4] < at[0]) out.beside += 1;
      const cell = words.match(/(\d+, \d+)(\. It has no room here)?$/);
      if (cell) spots[cell[1]] = at;
    }
    return spots;
  };
  const stroke = async (name, those, modifiers = 0) => {
    await mouse('mouseMoved', those[0]);
    await mouse('mousePressed', those[0]);
    for (const spot of those.slice(1)) await mouse('mouseMoved', spot, { buttons: 1, button: 'left', modifiers });
    await shot(`with_ground_${name}`);
    await worked(() => mouse('mouseReleased', those.at(-1)));
    out[name] = { ...await state(), map: await map() };
  };

  await take('water');
  let spots = await scan();
  out.corners = Object.keys(spots);
  out.hint = await run("return $('hint').innerText");
  await stroke('pool', [spots['1, 1'], spots['2, 2']], 8);
  await take('corridor');
  spots = await scan();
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
  out.room = [[], []];
  for (const [cell, at] of Object.entries(spots)) {
    await mouse('mouseMoved', at);
    out.room[(await says()).endsWith('It has no room here') ? 1 : 0].push(cell);
  }
  const there = spots[out.room[0][0]];
  await stroke('stairs', [there]);
  await until("$('name').innerText.endsWith('It has no room here')"); // also for a mouse that stays where it is
  await stroke('twice', [there]);
  out.red = await run("return $('notice').classList.contains('bad')");
  await take('features and');
  await stroke('gone', [spots[out.room[0][0]]]);
  await take('corridors');
  await stroke('rubbed', [spots['4, 0'], spots['5, 0']]);
  await press('Escape');

  await run("document.querySelector('[data-side=tree]').click()");
  for (const _ of [1, 2, 3, 4, 5]) await worked(() => run("$('undo').click()"));
  out.undone = { ...await state(), map: await map() };
  return out;
});
