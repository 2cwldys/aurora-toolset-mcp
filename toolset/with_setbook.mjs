// Somebody opens the tables of a tileset, reads what one of its tiles is, writes a ground that isn't there, changes a letter of it, looks at the grounds, and makes a tileset of their own out of it. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, begin } = atHand({ call, run, shot }, 'with_setbook');
  const out = {};
  const button = (words, where = '#ask') => run(`const one = [...document.querySelectorAll('${where} button')].find((one) => one.innerText === '${words}' && !one.disabled); if (!one) throw new Error('No button ${words}'); one.click()`);
  const column = (name) => run(`return [...document.querySelectorAll('.grid .head b')].findIndex((one) => one.textContent === '${name}') - 1`);
  const cell = (n, c) => `document.querySelector('.grid [data-at="${n}/${c}"]')`;
  /** Writes into a cell as somebody does who types */
  const write = async (n, c, words) => {
    await run(`${cell(n, c)}.click()`);
    await until(`${cell(n, c)}?.getAttribute('aria-selected') === 'true'`);
    await run("document.querySelector('.grid').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }))");
    await until("document.querySelector('.grid input')");
    await run(`const it = document.querySelector('.grid input'); it.value = '${words}'; it.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }))`);
  };
  await begin(process.argv[5]);
  await button('Haks', '#kit');
  await until("$('ask').open && document.querySelector('.haks')");
  await button('Tilesets');
  await until("document.querySelector('#ask .pick [data-value=\"tkeep\"]')");
  out.listed = await run("return [...document.querySelectorAll('#ask .pick button')].map((one) => one.innerText)");
  await run("document.querySelector('#ask .pick [data-value=\"tkeep\"]').click()");
  await until("document.documentElement.dataset.shown === 'table:tkeep tiles' && document.querySelector('.grid .cells')");
  await calm();
  out.tabs = await run("return [...document.querySelectorAll('#read .tabs button')].map((one) => one.innerText)");
  out.tiles = await run("return Number(document.querySelector('#read .acts .note').innerText.split(' ')[0])");
  await run(`${cell(1, 0)}.click()`);
  await until("document.querySelector('#right > .tile .face')");
  out.right = await run("return $('right').innerText");
  out.picture = await run("const seen = document.querySelector('#right > .tile .face'), dots = seen.getContext('2d').getImageData(0, 0, seen.width, seen.height).data; return dots.some((dot, n) => n % 4 === 3 && dot > 200)");
  const [corner, node] = [await column('TopLeft'), await column('PathNode')];
  await write(1, corner, 'Moss');
  await until("$('ask').open && document.querySelector('#ask .named')"); // the name of the hak is asked for once
  await button('Go on');
  await until("$('notice').textContent.includes('Moss')");
  out.wrong = await run("return $('notice').textContent");
  await calm();
  await write(1, node, 'Q');
  await until("$('ask').open && document.querySelector('#ask .named')");
  await worked(() => button('Go on'));
  await until(`${cell(1, node)}?.innerText === 'Q'`);
  await calm();
  out.cell = await run(`return ${cell(1, node)}.innerText`);
  out.marked = await run(`return ${cell(1, node)}.className`);
  await shot('with_setbook_tiles');
  await button('Groups', '#read .tabs');
  await until("document.documentElement.dataset.shown === 'table:tkeep groups' && document.querySelector('.grid .cells')");
  await calm();
  await run(`${cell(1, 0)}.click()`);
  await until("document.querySelector('#right > .tile .face')");
  out.group = await run("return $('right').innerText");
  await button('Grounds', '#read .tabs');
  await until("document.documentElement.dataset.shown === 'table:tkeep grounds' && document.querySelector('.grid .cells')");
  await calm();
  out.grounds = await run("return [...document.querySelectorAll('.grid .cells')].map((one) => [...one.children].slice(0, 3).map((cell) => cell.innerText).join('|'))");
  await shot('with_setbook_grounds');
  await button('New tileset', '#read');
  await until("$('ask').open && document.querySelectorAll('#ask .named input').length");
  out.asks = await run("return [...document.querySelectorAll('#ask .named')].map((one) => `${one.innerText.trim()}: ${one.querySelector('input').value}`)");
  await run("const it = document.querySelector('#ask .named input'); it.value = 'Lantern Keep'");
  await worked(() => button('Make it'));
  await until("document.documentElement.dataset.shown === 'table:mykeep01 grounds' && document.querySelector('.grid .cells')");
  await calm();
  out.twin = await run("return [$('title').innerText, document.querySelector('#right p').innerText, $('notice').textContent]");
  return out;
});
