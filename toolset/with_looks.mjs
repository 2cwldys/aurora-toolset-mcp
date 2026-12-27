// The open floor of this hall has two looks. A click on a tile shows the other one, once more brings back the first, and all tiles between two are made plain. In a real browser without a window, see test_by_hand.py
import { copyFileSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const [folder, url] = [process.argv[3], process.argv[5]];

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, press, mouse, begin } = atHand({ call, run, shot }, 'with_looks');
  const says = () => run("return $('name').hidden ? '' : $('name').innerText");
  const out = {};
  await begin(url);
  await press('p');
  await until("document.querySelector('#palette .row')");
  await calm();
  const take = async (words) => {
    await run(`$('search').value = '${words}'; $('search').dispatchEvent(new Event('input'))`);
    await run("[...document.querySelectorAll('#palette .row')].find((one) => one.dataset.key.startsWith('put:ground/')).click()");
    await until("document.documentElement.dataset.inhand");
  };
  const [left, top, wide, high] = await run("const at = $('view').getBoundingClientRect(); return [at.left, at.top, at.width, at.height]");
  /** One stroke, and what the module holds then */
  const stroke = async (name, those, modifiers = 0) => {
    await mouse('mouseMoved', those[0]);
    await mouse('mousePressed', those[0]);
    for (const spot of those.slice(1)) await mouse('mouseMoved', spot, { buttons: 1, button: 'left', modifiers });
    await worked(() => mouse('mouseReleased', those.at(-1)));
    out[name] = await run("return { undo: $('undo').disabled ? '' : $('undo').title, told: $('notice').classList.contains('on') ? $('notice').innerText : '' }");
    copyFileSync(join(readFileSync(join(folder, 'data', 'where.txt'), 'utf-8'), 'yard_agent.mod'), join(folder, `${name}.mod`));
    await shot(`with_looks_${name}`);
  };

  await take('another tile');
  out.hint = await run("return $('hint').innerText");
  const spots = {};
  for (let v = 0.15; v < 0.95; v += 0.05) for (let u = 0.05; u < 0.95; u += 0.05) {
    const at = [Math.round(left + wide * u), Math.round(top + high * v)];
    await mouse('mouseMoved', at);
    const cell = (await says()).match(/tile (\d+, \d+)$/);
    if (cell) spots[cell[1]] = at;
  }
  await stroke('once', [spots['1, 1']]);
  await stroke('twice', [spots['1, 1']]);
  await stroke('four', [spots['1, 1'], spots['2, 2']], 8);
  await stroke('alone', [spots['4, 0']]);
  await press('Escape');
  await take('plain, without');
  await stroke('plain', [spots['1, 1'], spots['2, 1']], 8);
  await press('Escape');
  return out;
});
