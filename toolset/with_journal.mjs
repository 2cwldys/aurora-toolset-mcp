// Somebody makes a second quest like the first, takes an entry over into it, and gives another entry a new number. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, worked, opens, begin } = atHand({ call, run, shot }, 'with_journal');
  const out = {};
  const click = (words, n) => run(`[...document.querySelectorAll('#right .entry')].find((one) => one.querySelector('b')?.innerText === 'Entry ${n}').querySelectorAll('button').forEach((one) => { if (one.innerText === '${words}') one.click(); })`);
  const entries = () => run("return [...document.querySelectorAll('#right .entry textarea')].slice(0, -1).map((one) => [one.getAttribute('aria-label'), one.value, one.closest('.entry').querySelector('[type=checkbox]').checked])");
  const undo = () => run("return $('undo').title");
  const number = () => run("return document.querySelector('#right .put input')?.value ?? null");
  const put = () => worked(() => run("document.querySelector('#right .put [type=submit]').click()"));
  await begin(process.argv[5]);
  await run("document.querySelector('#tree [data-key=\"quests\"]').click()");
  await opens('quest:RATS', 'Entries');
  out.begins = await entries();
  out.heading = await run("return $('title').textContent");

  await run("[...document.querySelectorAll('#right .acts button')].find((one) => one.innerText === 'Copy').click()");
  await until("$('ask').open && document.querySelector('#ask [name=name]')");
  out.offers = await run("return document.querySelector('#ask [name=name]').value");
  await run("document.querySelector('#ask [name=name]').value = 'Wolves'");
  await worked(() => run("document.querySelector('#ask .first').click()"));
  await until("$('right').dataset.of === 'quest:Wolves'");
  out.copied = { at: await run("return document.documentElement.dataset.shown"), entries: await entries(), undo: await undo() };

  await opens('quest:RATS', 'Entries');
  const first = out.begins[0][0].slice(6);
  await click('Copy', first);
  out.free = await number(); // its own number is taken here
  await opens('quest:Wolves', 'Entries');
  await run("document.querySelector('#right .put input').value = '77'");
  await shot('with_journal');
  await put();
  out.over = { entries: await entries(), undo: await undo(), still: await number() };

  await click('Cut', 77);
  await run("document.querySelector('#right .put input').value = '5'");
  await put();
  out.moved = { entries: await entries(), undo: await undo(), still: await number() };
  await worked(() => run("$('undo').click()"));
  out.back = (await entries()).map(([label]) => label);
  return out;
});
