// Somebody steps into the boat in the hall: the screen gets dark, they are in the cellar, it gets bright again, and what the script has put off for longer comes by itself. In a real browser without a window, see
// test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const { until, begin } = atHand({ call, run, shot }, 'with_play_passage');
  const told = "[...document.querySelectorAll('#game .happened li')].map((one) => one.innerText)";
  const now = () => run(`return { title: document.querySelector('#game header b').innerText, dark: Boolean(document.querySelector('.veil.on')), told: ${told}, at: performance.now() }`);
  const out = {};

  await begin(url);
  await run("$('plays').click()");
  await until("document.querySelector('#game header .gold')?.innerText === '100 gold'");
  out.before = await now();
  await run("window.seen = []; new MutationObserver(() => window.seen.push([document.querySelector('.veil').classList.contains('on'), document.querySelector('#game header b').innerText])).observe(document.querySelector('.veil'), { attributeFilter: ['class'] })");
  await run("document.querySelector('#game [data-opens=around]').click()");
  await run("[...document.querySelectorAll('#game .opened button')].find((one) => one.innerText.includes('Boat')).click()");
  await until("document.querySelector('.veil.on')");
  out.leaves = await now();
  await shot('with_play_passage_dark');
  await until("document.querySelector('#game header b').innerText === 'The cellar'");
  await until("!document.querySelector('.veil.on')");
  out.comes = await now();
  await until(`${told}.some((one) => one.includes('Land ahead!'))`);
  out.lands = await now();
  await shot('with_play_passage_there');
  out.seen = await run('return window.seen');
  await run("$('plays').click()");
  await until("$('game').hidden");
  out.veils = await run("return document.querySelectorAll('.veil').length");
  return out;
});
