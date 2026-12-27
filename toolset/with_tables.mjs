// Somebody looks into a hak, opens a table of it, finds a row and changes a cell. It goes into a hak of their own, which comes above the others. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, press, begin } = atHand({ call, run, shot }, 'with_tables');
  const out = {};
  const keys = async (key) => { for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key }); };
  const button = (words, where = '#ask') => run(`const one = [...document.querySelectorAll('${where} button')].find((one) => one.innerText === '${words}' && !one.disabled); if (!one) throw new Error('No button ${words}'); one.click()`);
  const open = async () => { await button('Haks', '#kit'); await until("$('ask').open && document.querySelector('.haks.mine > div')"); };
  const picks = () => run("return [...document.querySelectorAll('#ask .pick button')].map((one) => one.innerText.replace(/\\s+/g, ' ').trim())");
  const grid = () => run("return [...document.querySelectorAll('.grid .cells')].map((one) => [...one.children].map((cell) => cell.innerText).join('|'))");
  const cell = (at) => run(`return document.querySelector('.grid [data-at="${at}"]')?.className`);
  await begin(process.argv[5]);

  await open();
  await button('Look');
  await until("document.querySelector('#ask .pick button')");
  out.inside = await picks();
  await shot('with_tables_1');
  await run("document.querySelector('#ask .pick [data-value=\"lamps.2da\"]').click()");
  await until("document.documentElement.dataset.shown === 'table:lamps' && document.querySelector('.grid .cells')");
  await calm();
  out.lamps = await grid();

  await run("document.querySelector('.grid [data-at=\"1/1\"]').click()");
  await until("document.querySelector('#right h2').innerText === 'Row 1'");
  await keys('7'); // typing begins with the first letter
  await until("document.querySelector('.grid input')");
  await keys('Enter');
  await until("$('ask').open && document.querySelector('#ask .named input')");
  out.named = await run("return document.querySelector('#ask .named input').value");
  await shot('with_tables_2');
  await worked(() => button('Go on'));
  await until("document.querySelector('.grid [data-at=\"1/1\"]')?.innerText === '7'");
  await calm();
  out.changed = [await grid(), await run("return document.querySelector('#right .means')?.innerText"), await run("const { read } = await import('./page/small.js'); return (await read('choices', 'haks')).rows.map(([name]) => name)")];
  await run("document.querySelector('.grid').focus()");
  await keys('ArrowUp');
  await keys('Enter');
  await until("document.querySelector('.grid input')");
  await run("document.querySelector('.grid input').value = '9'");
  await worked(() => keys('Enter'));
  out.again = await grid(); // nobody is asked for a name any more
  await worked(() => button('Take it back', '#read'));
  out.back = await grid();
  await worked(() => button('New row like this', '#read'));
  await calm();
  out.fresh = [await grid(), await run("return document.querySelector('.grid .at i')?.innerText")];
  await shot('with_tables_3');

  await open();
  await button('Tables');
  await until("document.querySelector('#ask .pick button')");
  out.tables = (await picks()).slice(0, 2);
  await run("const find = document.querySelector('#ask [type=search]'); find.value = 'placeab'; find.dispatchEvent(new Event('input'))");
  await shot('with_tables_4');
  await run("document.querySelector('#ask .pick [data-value=placeables]').click()");
  await until("document.documentElement.dataset.shown === 'table:placeables' && document.querySelector('.grid .cells')");
  await calm();
  out.whole = await run("const grid = document.querySelector('.grid'); return [grid.querySelectorAll('.cells').length < 80, document.querySelector('#read .note').innerText]");
  await run("const find = document.querySelector('#read [type=search]'); find.value = 'chest'; find.dispatchEvent(new Event('input'))");
  out.straight = await run("const grid = document.querySelector('.grid'), left = (one) => Math.round(one.getBoundingClientRect().left); return [...grid.querySelector('.head').children].every((one, n) => left(one) === left(grid.querySelector('.cells').children[n]))"); // each cell stands below its heading
  out.found = await run("return document.querySelector('#read .note').innerText");
  await run("document.querySelector('.grid [data-at]').click()");
  await until("document.querySelector('#right .means dt')");
  await shot('with_tables_5');
  await run("document.querySelector('#tree [data-key=\"area:hall\"]').click()"); // the area is there again, and the words at the right are its own
  await until("document.querySelector('#right h2')?.innerText === 'Hall' && $('read').hidden");
  await calm();
  out.said = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  await press('Escape');
  return out;
});
