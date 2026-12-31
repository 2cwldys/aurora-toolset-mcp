// Somebody plays the hall and uses a thing of the bag that wants to know on what: on themselves, and on the ground. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, begin } = atHand({ call, run, shot }, 'with_play_aims');
  const press = (words) => run(`[...document.querySelectorAll('#game button')].find((one) => one.innerText === '${words}').click()`);
  const open = (name) => run(`document.querySelector('#game [data-opens=${name}]').click()`);
  const out = {};

  await begin(process.argv[5]);
  await run("$('plays').click()");
  await until("document.querySelector('#game header .gold')");
  await open('around');
  await run("[...document.querySelectorAll('#game .opened button')].find((one) => one.innerText.includes('Chest')).click()");
  await until("document.querySelector('#game .holds .answers button')");
  await run("document.querySelector('#game .holds .answers button').click()");
  await until("document.querySelector('#game [data-opens=bag]').textContent.includes('(1)')");
  await press('Close');
  await until("!document.querySelector('#game .holds')");
  for (const [name, words, ends] of [['self', 'Yourself', 'on yourself'], ['ground', 'The ground here', 'on the ground']]) {
    await open('bag');
    await press('Use');
    out.asks = await run("return document.querySelector('#game .opened').innerText.split('\\n').filter(Boolean)");
    await shot('with_play_aims');
    await press(words);
    await open('behind');
    await until(`document.querySelector('#game .opened').innerText.includes('${ends}')`);
    out[name] = await run("return document.querySelector('#game .opened').innerText");
    await open('behind');
  }
  return out;
});
