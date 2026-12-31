// Somebody plays the hall and takes a book out of the chest: "Look" in the bag shows what stands on it, and "Use" opens it as a talk with oneself. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, begin } = atHand({ call, run, shot }, 'with_play_bag');
  const press = (words) => run(`[...document.querySelectorAll('#game button')].find((one) => one.innerText === '${words}').click()`);
  const open = (name) => run(`document.querySelector('#game [data-opens=${name}]').click()`);
  const rows = () => run("return document.querySelector('#game .opened').innerText.split('\\n').filter(Boolean)");
  const out = {};

  await begin(process.argv[5]);
  await run("$('plays').click()");
  await until("document.querySelector('#game header .gold')");
  await open('around');
  await run("[...document.querySelectorAll('#game .opened button')].find((one) => one.innerText.includes('Chest')).click()");
  await until("document.querySelector('#game .holds .answers button')");
  await run("document.querySelector('#game .holds .answers button').click()");
  await until("document.querySelector('#game [data-opens=bag]').textContent.includes('(1)')");
  out.puts = await run("return document.querySelector('#game .holds').innerText.split('\\n').filter(Boolean)");
  await shot('with_play_bag_puts');
  await run("document.querySelector('#game .holds .bag button').click()");
  await until("!document.querySelector('#game .holds .bag')");
  await run("document.querySelector('#game .holds .answers button').click()"); // and out again
  await until("document.querySelector('#game [data-opens=bag]').textContent.includes('(1)')");
  await press('Close');
  await until("!document.querySelector('#game .holds')");
  await open('bag');
  out.bag = await rows();
  await press('Look');
  out.looks = await rows();
  await shot('with_play_bag');
  await press('Put away');
  out.away = await rows();
  await press('Use');
  await until("document.querySelector('#game .speaks p')");
  out.reads = await run("return document.querySelector('#game .speaks').innerText.split('\\n').filter(Boolean)");
  await shot('with_play_bag_book');
  return out;
});
