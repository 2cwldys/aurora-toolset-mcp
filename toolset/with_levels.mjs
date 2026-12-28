// Somebody writes the heights of an area as numbers into a table: two terraces, a number that no tile has, and one step back. In the browser that this computer has. node with_levels.mjs BROWSER FOLDER PICTURES
// URL, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, begin, worked } = atHand({ call, run, shot }, 'with_levels');
  const out = {};
  const button = (words, where = '#ask') => run(`[...document.querySelectorAll('${where} button')].find((one) => one.innerText === ${JSON.stringify(words)}).click()`);
  const opened = () => until("$('ask').open && document.querySelector('#ask .levels input')");
  const all = () => run("return [...document.querySelectorAll('#ask .levels tr')].slice(1).map((row) => [...row.querySelectorAll('input')].map((one) => one.value).join(' '))");
  const write = (x, y, high) => run(`{ const box = document.querySelector('#ask .levels input[aria-label="Height at ${x} from the west and ${y} from the south"]'); box.value = ${high}; box.dispatchEvent(new Event('input')); }`);

  await begin(process.argv[5]);
  await run("document.querySelector('#tree [data-key=\"area:hall\"] span:not(.fold)').click()");
  await until("$('right').dataset.of === 'area:hall'");
  await calm();
  await button('Heights', '#right .acts');
  await opened();
  out.flat = await all();
  out.says = await run("return document.querySelector('#ask .word').innerText");
  out.stands = await run("return [...document.querySelectorAll('#ask .levels input:disabled')].map((one) => one.title)");
  await write(2, 3, 1);
  await write(3, 3, 2);
  out.marked = await run("return document.querySelectorAll('#ask .levels td.new').length");
  await shot('with_levels_1');
  await worked(() => button('Shape it'));
  out.undo = await run("return $('undo').title");
  await calm();
  await shot('with_levels_2');

  await button('Heights', '#right .acts');
  await opened();
  out.hill = await all();
  await run("document.querySelector('#ask .levels input[aria-label=\"Height at 2 from the west and 3 from the south\"]').focus()");
  await run("document.activeElement.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true }))");
  out.beside = await run("return document.activeElement.ariaLabel");
  await write(4, 3, 5); // three more than the corner beside it, which was written as well
  await write(3, 3, 1);
  out.steep = await run("return [...document.querySelectorAll('#ask .levels td.bad input')].map((one) => one.dataset.at)");
  await shot('with_levels_3');
  await button('Shape it');
  await opened();
  await until("$('notice').innerText");
  out.refused = await run("return $('notice').innerText");
  out.kept = await all();
  await button('Leave it');
  await worked(() => run("$('undo').click()"));
  await button('Heights', '#right .acts');
  await opened();
  out.back = await all();
  await button('Leave it');
  return out;
});
