// Somebody adds two haks, puts the lower one on top, finds what they brought in the palette, and takes all of it back. In a real browser without a window, see test_by_hand.py
import { copyFileSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, press, begin } = atHand({ call, run, shot }, 'with_haks');
  const out = {};
  await begin(process.argv[5]);
  const open = async () => { await run("[...document.querySelectorAll('#kit button')].find((one) => one.innerText === 'Haks').click()"); await until("$('ask').open && document.querySelector('.haks.rest')"); };
  const list = (which) => run(`return [...document.querySelectorAll('.haks.${which} > div')].map((one) => one.innerText.replace(/\\s+/g, ' ').trim())`);
  const button = (title) => run(`[...document.querySelectorAll('#ask button')].find((one) => one.title.startsWith('${title}') || one.innerText === '${title}').click()`);
  await open();
  out.empty = [await list('mine'), await list('rest')];
  await button('oak into');
  await button('ash into');
  out.added = await list('mine');
  await button('oak further up');
  out.order = await list('mine');
  await shot('with_haks_1');
  await worked(() => button('Take these'));
  out.undo = await run("return $('undo').title");
  const chests = async () => {
    await run("document.querySelector('#kit [data-kit=placeable]').click()");
    await until("!$('palette').hidden");
    await calm();
    await run("$('search').value = 'chest'; $('search').dispatchEvent(new Event('input'))");
    return run("return [...document.querySelectorAll('#palette .row span:not(.fold)')].map((one) => one.innerText).filter((one) => /^(Oak|Ash|Elm) Chest$/.test(one))");
  };
  out.oak = await chests();
  await shot('with_haks_2');
  await open();
  out.now = await list('mine');
  await button('ash further up');
  await worked(() => button('Take these'));
  out.ash = await chests();
  const folder = join(readFileSync(join(process.argv[3], 'data', 'where.txt'), 'utf-8'), '..', 'hak');
  copyFileSync(join(folder, 'elm.hak'), join(folder, 'ash.hak')); // its author has sent a newer one
  await open();
  await worked(() => button('Read again'));
  out.newer = await chests();
  for (let n = 0; n < 3; n += 1) await worked(() => run("$('undo').click()"));
  out.none = await chests();
  out.said = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  await open();
  out.back = await list('mine');
  await button('Cancel');
  await press('Escape');
  return out;
});
