// Somebody looks for a text in the whole module, opens where it stands, and says it in other words everywhere. In a real browser without a window, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, begin } = atHand({ call, run, shot }, 'with_search');
  const out = {};
  await begin(process.argv[5]);
  const look = async (words) => {
    await run(`$('search').value = ${JSON.stringify(words)}; $('search').dispatchEvent(new Event('input'))`);
    await until("document.querySelector('#tree [data-key=\"found:0\"]')");
  };
  const found = () => run("return [...document.querySelectorAll('#tree .found')].map((one) => [one.querySelector('span').innerText, one.querySelector('i').innerText]).filter(([, where]) => !where.startsWith('au_life'))"); // which came along with Ada and says it in the name of a constant
  await look('hello');
  out.found = await found();
  out.head = await run("return document.querySelector('#tree [data-key=texts]').innerText.replace(/\\s+/g, ' ')");
  await shot('with_search_1');
  const open = async (words) => { await run(`[...document.querySelectorAll('#tree .found')].find((one) => one.innerText.includes(${JSON.stringify(words)})).click()`); await sleep(150); await calm(); };
  await open('line 3');
  await until("document.activeElement?.matches('textarea')");
  out.line = await run('const box = document.activeElement; return box.value.slice(box.selectionStart, box.selectionEnd)');
  await shot('with_search_2');
  await run("document.querySelector('#tree [data-key=texts] .add').click()");
  await until("$('ask').open");
  await run("$('ask').querySelector('[name=now]').value = 'Welcome'; $('ask').querySelector('[name=old]').value = 'Hello'");
  await shot('with_search_3');
  await worked(() => run("$('ask').querySelector('.first').click()"));
  out.undo = await run("return $('undo').title");
  await until("document.querySelector('#tree .found') && !document.querySelector('#tree').innerText.includes('greet, line')"); // a script that came along with Ada says hello, too, and as a part of a longer word
  await look('welcome');
  out.now = await found();
  await worked(() => run("$('undo').click()"));
  await look('hello');
  out.back = await found();
  await run("$('search').value = ''; $('search').dispatchEvent(new Event('input'))");
  await sleep(400);
  out.left = await run("return document.querySelectorAll('#tree .found').length");
  out.said = await run("return $('notice').classList.contains('bad') ? $('notice').innerText : ''");
  return out;
});
