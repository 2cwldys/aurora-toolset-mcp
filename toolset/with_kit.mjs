// Somebody who has never been here builds with the buttons above the area: each opens its palette, a chest is put there, and the ground is painted. In a real browser without a window, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, press, mouse, begin } = atHand({ call, run, shot }, 'with_kit');
  const out = { opened: {} };
  const lit = () => run("return [...document.querySelectorAll('#kit button')].filter((one) => getComputedStyle(one).backgroundColor !== 'rgba(0, 0, 0, 0)').map((one) => one.innerText)");
  const click = async (at) => { await mouse('mouseMoved', at); await sleep(120); await mouse('mousePressed', at); await mouse('mouseReleased', at); };
  await begin(process.argv[5]);
  out.buttons = await run("return [...document.querySelectorAll('#kit button')].map((one) => one.innerText)");
  out.cut = await run("const { left, right } = $('kit').getBoundingClientRect(); return [...document.querySelectorAll('#kit button')].filter((one) => { const at = one.getBoundingClientRect(); return at.left < left - 1 || at.right > right + 1 || one.querySelector('span').scrollWidth > one.clientWidth + 1; }).map((one) => one.innerText)");
  out.begins = await lit();
  await shot('with_kit_1');
  const open = async (name) => { await run(`[...document.querySelectorAll('#kit button')].find((one) => one.innerText === '${name}').click()`); await until(`document.querySelector('#kit [aria-pressed=true]')?.innerText === '${name}' && !$('palette').hidden`); await calm(); };
  for (const name of out.buttons.slice(1, -2)) {
    await open(name);
    out.opened[name] = { pressed: await lit(), rows: await run("return document.querySelectorAll('#palette .row').length"), none: await run("return document.querySelector('#palette .none')?.innerText ?? ''"), search: await run("return $('search').placeholder") };
  }
  const [left, top, wide, high] = await run("const at = $('view').getBoundingClientRect(); return [at.left, at.top, at.width, at.height]");
  const at = (x, y) => [Math.round(left + wide * x), Math.round(top + high * y)];
  const take = async (key) => { await run("$('search').value = ''; $('search').dispatchEvent(new Event('input')); for (const one of document.querySelectorAll('#palette .row[aria-expanded=false]')) one.click()"); await run(`document.querySelector('#palette .row[data-key^="${key}"]').click()`); await until('document.documentElement.dataset.inhand'); };
  await open('Placeables');
  const chests = () => run("return import('./page/small.js').then(({ read }) => read('module')).then(({ areas }) => areas.find(({ code }) => code === 'hall').things.filter(([kind]) => kind === 'placeable').length)");
  const before = await chests();
  await take('put:placeable/plc_chest1');
  await worked(() => click(at(0.42, 0.55)));
  out.chest = await chests() - before;
  out.placed = await run("return $('undo').title");
  await open('Ground');
  await take('put:ground/paint');
  await shot('with_kit_2');
  await worked(() => click(at(0.33, 0.6)));
  out.painted = await run("return $('undo').title");
  await run("document.querySelector('#kit [data-kit=\"\"]').click()");
  out.free = await run("return document.documentElement.dataset.held ?? ''");
  await run("document.querySelector('[data-side=palette]').click()");
  await calm();
  out.all = await run("return document.querySelectorAll('#palette .row:not([style*=\"--deep-in: 1\"], [style*=\"--deep-in: 2\"])').length");
  await press('Escape');
  return out;
});
