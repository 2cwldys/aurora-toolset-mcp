// Three things are put in one row, evenly apart, looking one way and as in a mirror. Then somebody looks where one can walk, and makes a list wider. In a real browser without a window, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, mouse, begin } = atHand({ call, run, shot }, 'with_rows');
  const out = {};
  await begin(process.argv[5]);
  const keys = ['thing:hall/creature/0', 'thing:hall/placeable/0', 'thing:hall/placeable/1']; // the last one is the one that stays
  for (const kind of ['creature', 'placeable']) if (!await run(`return Boolean(document.querySelector('#tree [data-key="thing:hall/${kind}/0"]'))`)) await run(`document.querySelector('[data-key="in:hall/${kind}"]').click()`);
  for (const [n, key] of keys.entries()) { await run(`document.querySelector('#tree [data-key="${key}"]').dispatchEvent(new MouseEvent('click', { bubbles: true, ctrlKey: ${n > 0} }))`); await calm(); }
  await until("document.querySelector('.arrange')");
  const spots = () => run(`return import('./page/small.js').then(async ({ read }) => { const all = []; for (const key of ${JSON.stringify(keys)}) { const got = (await read('settings', key)).tabs.flatMap(({ fields }) => fields); all.push(['X', 'Y', 'Facing'].map((name) => got.find((one) => (one.name ?? one.label) === name)?.now)); } return all; })`);
  const press = async (words) => { await worked(() => run(`[...document.querySelectorAll('.arrange button')].find((one) => one.innerText === '${words}').click()`)); return spots(); };
  out.begins = await spots();
  await shot('with_rows_1');
  out.line = await press('In one row');
  out.even = await press('Evenly apart');
  await shot('with_rows_2');
  out.face = await press('Face one way');
  out.mirror = await press('Mirror');
  out.undo = await run("return $('undo').title");
  await run("$('layered').click()");
  await run("document.querySelector('#layers [data-kind=walk]').click()");
  await until("document.querySelector('#layers .key')");
  await sleep(600);
  await run("$('home').click()");
  await sleep(900);
  await shot('with_rows_3');
  await run("$('layered').click()");
  await sleep(150);
  await shot('with_rows_5');
  const wide = () => run("return ['left', 'right'].map((side) => Math.round($(side).getBoundingClientRect().width))");
  out.wide = [await wide()];
  await mouse('mouseMoved', [296, 400]);
  await mouse('mousePressed', [296, 400]);
  await mouse('mouseMoved', [396, 400], { buttons: 1 });
  await mouse('mouseReleased', [396, 400]);
  out.wide.push(await wide());
  await run("$('wide-right').focus()");
  await call('Input.dispatchKeyEvent', { type: 'keyDown', key: 'ArrowLeft' });
  out.wide.push(await wide());
  await run("$('wide-left').dispatchEvent(new MouseEvent('dblclick'))");
  out.wide.push(await wide());
  await shot('with_rows_4');
  out.said = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  return out;
});
