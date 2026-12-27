// A conversation is played with the scripts behind its lines: a bed is paid, the answer that is hidden is named, and another answer to "What if?" changes it. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const { until, calm, begin } = atHand({ call, run, shot }, 'with_played');
  const stage = () => run("return [...document.querySelectorAll('#read .play > *:not(ol):not(ul):not(.asks), #read .play li, #read .play label')].map((one) => one.innerText.replace(/\\s+/g, ' ').trim())");
  const out = {};

  await begin(url);
  await run("document.querySelector('#tree [data-key=\"talks\"]').click(); document.querySelector('#tree [data-key=\"talk:talk.dlg\"]').click()");
  await until("document.querySelector('#read .line')");
  await calm();
  await run("[...document.querySelectorAll('#read .acts button')].find((one) => one.innerText === 'Play it through').click()");
  await until("document.querySelector('#read .play')");
  out.first = await stage();
  await run("document.querySelector('#read .play li button').click()");
  await until("document.querySelector('#read .play .happened')");
  out.paid = await stage();
  await shot('with_played');
  await run("[...document.querySelectorAll('#read .play .acts button, #read .acts button')].find((one) => one.innerText === 'From the start').click()");
  await until("!document.querySelector('#read .play .happened')");
  await run("const gold = [...document.querySelectorAll('#read .play label')].find((one) => one.innerText.includes('gold')).querySelector('input'); gold.value = 5; gold.dispatchEvent(new Event('change'))");
  await until("document.querySelectorAll('#read .play .hidden li').length === 2");
  out.poor = await stage();
  await shot('with_played_poor');
  await run("$('read').focus()");
  await call('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape' });
  await until("document.querySelector('#read .talk')");
  out.back = await run("return document.documentElement.dataset.shown");
  return out;
});
