// Somebody writes a text of the module's own talk table, reads its number and who shows it, changes it, and can't empty it as long as something shows it. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, begin } = atHand({ call, run, shot }, 'with_moduletexts');
  const out = {};
  const button = (words, where = '#ask') => run(`const one = [...document.querySelectorAll('${where} button')].find((one) => one.innerText === '${words}' && !one.disabled); if (!one) throw new Error('No button ${words}'); one.click()`);
  const grid = () => run("return [...document.querySelectorAll('.grid .cells')].map((one) => [...one.children].map((cell) => cell.innerText).join('|'))");
  const box = "document.querySelector('#right textarea')";
  const write = (words) => run(`const it = ${box}; it.value = ${JSON.stringify(words)}; it.dispatchEvent(new Event('change', { bubbles: true }))`);
  const right = () => run("return [document.querySelector('#right h2').innerText, document.querySelector('#right .word')?.innerText, document.querySelector('#right h3')?.innerText, [...document.querySelectorAll('#right .used button')].map((one) => [...one.children].map((part) => part.innerText).join('|'))]");
  const texts = async () => {
    await button('Haks', '#kit');
    await until("$('ask').open && document.querySelector('.haks.mine > div')");
    await button('Tables');
    await until("document.querySelector('#ask .pick [data-value=\"talk table\"]')");
    await run("document.querySelector('#ask .pick [data-value=\"talk table\"]').click()");
    await until("document.documentElement.dataset.shown === 'table:talk table' && document.querySelector('#read .grid')");
    await calm();
  };
  await begin(process.argv[5]);
  await texts();
  out.begins = [await grid(), await run("return [...document.querySelectorAll('#right .note')].map((one) => one.innerText)")];
  await worked(() => button('New text', '#read'));
  await until(`${box}?.value === 'New text' && document.activeElement === ${box}`);
  await worked(() => write('Tin folk\nof the hills'));
  await until("document.querySelector('.grid [data-at=\"1/0\"]')?.innerText.includes('Tin folk')");
  await calm();
  await until(`${box}?.value.startsWith('Tin folk')`);
  out.first = [await grid(), await right()];
  await shot('with_moduletexts_1');
  await run(`${box}.scrollIntoView(); const it = ${box}; it.value = ''; it.dispatchEvent(new Event('change', { bubbles: true }))`);
  await until("!$('notice').hidden && $('notice').innerText.includes('is used')");
  await until(`${box}?.value.startsWith('Tin folk')`); // it is said first, and a moment later the old text stands there again
  out.kept = [await run("return $('notice').innerText"), await run(`return ${box}.value`)];
  await calm();
  await run("document.querySelector('#right .used button').click()");
  await until("document.documentElement.dataset.shown === 'table:racialtypes' && document.querySelector('.grid .cells')");
  await calm();
  out.there = await grid();
  await texts();
  await run("document.querySelector('.grid [data-at=\"1/0\"]').click()");
  await until(`${box}?.value.startsWith('Tin folk')`);
  await worked(() => write('Brass folk'));
  await until("document.querySelector('.grid [data-at=\"1/0\"]')?.innerText === 'Brass folk'");
  await worked(() => button('Take it back', '#read'));
  await until("document.querySelector('.grid [data-at=\"1/0\"]')?.innerText.startsWith('Tin folk')");
  out.back = await grid();
  return out;
});
