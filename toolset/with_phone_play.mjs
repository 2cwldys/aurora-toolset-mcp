// The same on a phone: somebody taps on "Play", on what is around, on an answer and on the ground, and no button is too small for a finger. In a real browser without a window, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand, withFingers } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const its = atHand({ call, run, shot }, 'with_phone_play'), { until, begin } = its;
  const { tap, touch, pages, measured } = withFingers({ call, run, shot }, its, 'with_phone_play');
  const out = {};
  await begin(url, true);
  await tap('#plays');
  await until("document.querySelector('#game header .gold')?.innerText === '100 gold'");
  await measured('begins');
  await tap('#game [data-opens=around]');
  await until("document.querySelector('#game .opened')");
  await measured('around');
  await tap('#game .opened li:first-child button');
  await until("document.querySelector('#game .speaks')");
  await measured('talk');
  await tap('#game .answers li:last-child button');
  await until("!document.querySelector('#game .speaks')");
  const [x, y, was] = await run("const { left, top, width, height } = $('view').getBoundingClientRect(); return [Math.round(left + width * 0.25), Math.round(top + height * 0.6), $('game').dataset.at]");
  await touch([x, y]);
  await until(`$('game').dataset.at !== '${was}'`);
  await sleep(300);
  await tap('#plays');
  await until("$('plays').innerText === 'Play'");
  out.pages = pages;
  return out;
});
