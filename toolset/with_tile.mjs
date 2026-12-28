// The lights and movements of single tiles: with the brush for it, with the right mouse button on the ground, and for all between two. In a real browser without a window, see test_by_hand.py
import { copyFileSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const [folder, url] = [process.argv[3], process.argv[5]];

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, tab, press, mouse, begin, drawn } = atHand({ call, run, shot }, 'with_tile');
  const out = {}, right = { button: 'right', buttons: 2 };
  const kept = (name) => copyFileSync(join(readFileSync(join(folder, 'data', 'where.txt'), 'utf-8'), 'yard_agent.mod'), join(folder, `${name}.mod`));
  const title = () => run("return document.querySelector('#right h2').innerText");
  const settings = async (key) => { await until(`$('right').dataset.of === '${key}'`); await calm(); };
  await begin(url);
  await press('p');
  await until("document.querySelector('#palette .row')");
  await calm();
  await run("$('search').value = 'light and movement'; $('search').dispatchEvent(new Event('input'))");
  await run("[...document.querySelectorAll('#palette .row')].find((one) => one.dataset.key.startsWith('put:ground/light')).click()");
  await until("document.documentElement.dataset.inhand");
  out.hint = await run("return $('hint').innerText");
  const [left, top, wide, high] = await run("const at = $('view').getBoundingClientRect(); return [at.left, at.top, at.width, at.height]"), spots = {};
  for (let v = 0.15; v < 0.95; v += 0.05) for (let u = 0.05; u < 0.95; u += 0.05) {
    const at = [Math.round(left + wide * u), Math.round(top + high * v)];
    await mouse('mouseMoved', at);
    const cell = (await run("return $('name').hidden ? '' : $('name').innerText")).match(/tile (\d+, \d+)$/);
    if (cell) (spots[cell[1]] ??= []).push(at);
  }
  const middle = (cell) => spots[cell][Math.floor(spots[cell].length / 2)];

  await mouse('mousePressed', middle('1, 1'));
  await mouse('mouseReleased', middle('1, 1'));
  await settings('tile:hall/1,1');
  out.tile = await run("return { title: document.querySelector('#right h2').innerText, tabs: [...document.querySelectorAll('#right .tabs button')].map((one) => one.innerText).slice(0, 2), fields: [...document.querySelectorAll('#right .fields button.dye')].map((one) => one.closest('.field').innerText.split('\\n')[0]), undo: $('undo').disabled }");
  await shot('with_tile_chosen');
  const board = async (n) => { await run(`document.querySelectorAll('#right .fields button.dye')[${n}].click()`); await until("document.querySelector('#ask .chart button')"); };
  await board(0);
  const red = "document.querySelector('#ask .chart [aria-label=\"red\"]')";
  await run(`${red}.focus()`);
  out.board = await run(`const all = [...document.querySelectorAll('#ask .chart button')], under = all[0].getBoundingClientRect().top; return { many: all.length, columns: all.filter((one) => Math.abs(one.getBoundingClientRect().top - under) < 2).length, names: [all[0].title, all[27].title], under: document.querySelector('#ask .chart + p').innerText }`);
  await shot('with_tile_board');
  await worked(() => run(`${red}.click()`));
  await settings('tile:hall/1,1');
  await until("document.querySelector('#right .fields button.dye').innerText.trim() === 'red'");
  out.red = await run("return { undo: $('undo').title, now: document.querySelector('#right .fields button.dye').innerText.trim() }");
  kept('brushed');
  const light = () => run("return document.querySelector('#tools [data-light][aria-pressed=true]').dataset.light");
  out.light = [await light()];
  await run("document.querySelector('#tools [data-light=work]').click()"); // who wants it bright gets it
  out.light.push(await light());
  await shot('with_tile_red');
  await press('Escape');

  const menu = async (at) => {
    await drawn();
    await mouse('mouseMoved', at); await mouse('mousePressed', at, right); await mouse('mouseReleased', at, right);
    await until("!document.querySelector('#can').hidden");
    return run("return [...document.querySelectorAll('#can button')].map((one) => [...one.childNodes].map((part) => part.textContent).join(' '))");
  };
  const pick = (words) => run(`[...document.querySelectorAll('#can button')].find((one) => one.firstChild.textContent === '${words}').click()`);
  /** Where nothing stands on that tile: the menu of the bare ground names it */
  const bare = async (cell) => {
    await run("$('home').click()"); // the camera went to what was chosen
    await drawn();
    await until("!('flies' in document.documentElement.dataset)");
    for (const at of [...spots[cell]].sort(([a, b], [c, d]) => Math.hypot(a - middle(cell)[0], b - middle(cell)[1]) - Math.hypot(c - middle(cell)[0], d - middle(cell)[1]))) {
      const rows = await menu(at);
      if (rows.includes(`Light and movement of this tile ${cell}`)) return rows;
      await press('Escape');
    }
    throw new Error(`there is no bare ground on tile ${cell}`);
  };
  out.menu = await bare('2, 2');
  await shot('with_tile_menu');
  await pick('Light and movement of this tile');
  await settings('tile:hall/2,2');
  out.second = await title();
  out.light.push(await light());
  await tab('Movement');
  await worked(() => run("document.querySelector('#right .fields input[type=checkbox]').click()"));
  kept('clicked');

  await run("document.querySelector('#right .tabs button').click()");
  await bare('1, 1');
  await pick('Light and movement of this tile');
  await settings('tile:hall/1,1');
  out.more = await bare('2, 2');
  await pick('The same for all from the chosen one to here');
  await settings('tile:hall/1,1-2,2');
  await until("document.querySelector('#right .fields button.dye')");
  out.all = { title: await title(), mixed: await run("return document.querySelector('#right .fields button.dye').innerText.trim()") };
  await board(0);
  await worked(() => run("document.querySelector('#ask .chart [aria-label=\"blue\"]').click()"));
  kept('many');
  await shot('with_tile_many');
  await worked(() => run("$('undo').click()"));
  kept('undone');
  await run("document.querySelector('#tree [data-key=\"area:hall\"]').click()");
  await until("$('right').dataset.of === 'area:hall'");
  out.light.push(await light());
  return out;
});
