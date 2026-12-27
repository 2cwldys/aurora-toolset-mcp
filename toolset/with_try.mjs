// The tab "Try" of something in an area: what a script does that hangs at it, and a spell that is cast at it. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, begin } = atHand({ call, run, shot }, 'with_try');
  const said = () => run("return [...document.querySelectorAll('#right .trial li')].map((one) => one.innerText.replace(/\\s+/g, ' ').trim())");
  const out = {};
  await begin(process.argv[5]);
  const choose = async (kind) => {
    await run(`document.querySelector('#tree [data-key="in:hall/${kind}"]').click()`);
    await run(`document.querySelector('#tree [data-key="thing:hall/${kind}/0"]').click()`);
    await until("[...document.querySelectorAll('#right .tabs button')].some((one) => one.innerText === 'Try')");
    await calm();
    await run("[...document.querySelectorAll('#right .tabs button')].find((one) => one.innerText === 'Try').click()");
    await until("document.querySelector('#right .tries input')");
  };
  await choose('trigger');
  out.hung = await run("return [...document.querySelectorAll('#right .tries > button')].map((one) => one.innerText.replace(/\\s+/g, ' '))");
  await run("document.querySelector('#right .tries > button').click()");
  await until("document.querySelector('#right .trial li')");
  out.entered = await said();
  await choose('creature');
  await run("document.querySelector('#right .tries input').focus()");
  await call('Input.insertText', { text: 'spark' });
  await until("document.querySelector('#right .spells button')");
  out.found = await run("return [...document.querySelectorAll('#right .spells button')].map((one) => one.innerText.replace(/\\s+/g, ' '))");
  await run("document.querySelector('#right .spells button').click()");
  await until("document.querySelector('#right .trial li')");
  out.cast = await said();
  await shot('with_try');
  await run("[...document.querySelectorAll('#right .trial label')].find((one) => one.innerText.includes('save')).querySelector('input').click()");
  await until("[...document.querySelectorAll('#right .trial li')].some((one) => one.innerText.includes('loses 5'))");
  out.saved = await said();
  return out;
});
