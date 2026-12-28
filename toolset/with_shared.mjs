// Somebody chooses two chests, locks both with one tick, gives both the same tag and undoes that. In a real browser without a window, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, worked, begin } = atHand({ call, run, shot }, 'with_shared');
  const out = {};
  await begin(process.argv[5]);
  const row = (key, more = '') => run(`document.querySelector('#tree [data-key="${key}"]').dispatchEvent(new MouseEvent('click', { bubbles: true${more} }))`);
  const [one, two] = ['thing:hall/placeable/0', 'thing:hall/placeable/1'];
  /** What the engine says of both */
  const both = (label) => run(`return import('./page/small.js').then(async ({ read }) => { const all = []; for (const key of ['${one}', '${two}']) all.push((await read('settings', key)).tabs.flatMap(({ fields }) => fields).find((field) => field.label === '${label}').now); return all; })`);
  const tab = async (name) => { await until(`[...document.querySelectorAll('.tabs button')].some((each) => each.innerText === '${name}')`); await run(`[...document.querySelectorAll('.tabs button')].find((each) => each.innerText === '${name}').click()`); };
  const input = (label) => `document.querySelector('.field input#f_${label.replace(/\W+/g, '_')}, [data-label="${label}"] input, input[data-label="${label}"]')`;
  if (!await run(`return Boolean(document.querySelector('#tree [data-key="${one}"]'))`)) await row('in:hall/placeable');
  await row(one);
  await row(two, ', ctrlKey: true');
  await until("$('right').dataset.of?.startsWith('things:')"); // the page of the first one has the same tabs
  await tab('Basic');
  out.head = await run("return document.querySelector('#right header h2').innerText");
  out.tabs = await run("return [...document.querySelectorAll('.tabs button')].map((each) => each.innerText)");
  out.tag = await run(`return [${input('Tag')}.value, ${input('Tag')}.placeholder]`);
  await shot('with_shared_1');
  await tab('Lock');
  out.before = await both('Locked');
  await worked(() => run(`${input('Locked')}.click()`));
  out.locked = await both('Locked');
  out.undo = await run("return $('undo').title");
  await until(`${input('Locked')}?.checked`);
  out.still = await run("return document.querySelector('#right header h2').innerText");
  await shot('with_shared_2');
  await tab('Basic');
  await worked(() => run(`{ const at = ${input('Tag')}; at.value = 'LOOT'; at.dispatchEvent(new Event('change')); }`));
  out.tags = await both('Tag');
  await worked(() => run("$('undo').click()"));
  await sleep(200);
  out.back = await both('Tag');
  out.said = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  return out;
});
