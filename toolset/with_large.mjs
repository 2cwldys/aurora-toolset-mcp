// What stands in the palette is looked at large, from all sides, before it is taken: with the button at the end of its row and with a key. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const { until, calm, press, begin, opens, worked } = atHand({ call, run, shot }, 'with_large');
  await begin(url);
  await press('p');
  await until("document.querySelector('#palette .row')");
  await run("$('search').value = 'chest'; $('search').dispatchEvent(new Event('input'))");
  const row = "[...document.querySelectorAll('#palette .row')].find((one) => one.dataset.key.startsWith('put:placeable/'))";
  await until(`${row}?.querySelector('.see')`);
  const now = () => run("return { title: $('title').textContent, said: $('said').textContent, held: document.documentElement.dataset.inhand ?? '', seen: [...document.querySelectorAll('#palette .see')].map((one) => one.getAttribute('aria-pressed')).indexOf('true'), hears: $('hears').hidden, name: $('name').hidden }");
  const out = { before: await now(), row: await run(`return ${row}.querySelector('span').textContent`) };
  await run(`${row}.querySelector('.see').click()`);
  await until(`$('title').textContent !== ${JSON.stringify(out.before.title)}`);
  await calm();
  out.large = await now();
  await shot('with_large');
  await run(`${row}.querySelector('.see').click()`); // once more: the area is there again
  await until(`$('title').textContent === ${JSON.stringify(out.before.title)}`);
  await calm();
  out.back = await now();
  await run("$('palette').focus()");
  for (let n = 0; n < 12 && !await run(`return ${row}.classList.contains('at')`); n += 1) await press('ArrowDown');
  await press('v');
  await until(`$('title').textContent === ${JSON.stringify(out.large.title)}`);
  await calm();
  out.key = await now();
  await run(`${row}.click()`); // taken: it hangs at the mouse, over the area
  await until('document.documentElement.dataset.inhand');
  await calm();
  out.taken = await now();
  // From a second area, with a script open: the last area comes back, and not the first of the module
  await press('Escape');
  await run("$('search').value = ''; $('search').dispatchEvent(new Event('input'))");
  await opens('area:hall');
  await until("[...document.querySelectorAll('#right .acts button')].some((one) => one.innerText === 'Copy')");
  await run("[...document.querySelectorAll('#right .acts button')].find((one) => one.innerText === 'Copy').click()");
  await until("$('ask').open && document.querySelector('#ask [name=name]')");
  await run("document.querySelector('#ask [name=name]').value = 'North Hall'");
  await worked(() => run("document.querySelector('#ask .first').click()"));
  await until("$('title').textContent === 'North Hall'");
  await press('p'); // from the palette to what the module has
  await until("!$('tree').hidden");
  await run("$('search').value = 'greet'; $('search').dispatchEvent(new Event('input'))");
  await until("document.querySelector('#tree [data-key=\"script:greet.nss\"]')");
  await run("document.querySelector('#tree [data-key=\"script:greet.nss\"]').click()");
  await until("$('tools').hidden");
  await calm();
  await press('p');
  await run("$('search').value = 'chest'; $('search').dispatchEvent(new Event('input'))");
  await until(`${row}?.querySelector('.see')`);
  await run(`${row}.querySelector('.see').click()`);
  await until(`$('title').textContent === ${JSON.stringify(out.large.title)}`);
  await calm();
  await run(`${row}.querySelector('.see').click()`);
  await until(`$('title').textContent !== ${JSON.stringify(out.large.title)}`);
  out.last = await run("return $('title').textContent");
  return out;
});
