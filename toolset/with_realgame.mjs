// The module in the real game: the button behind "Hand over" and behind "File". The game here is a small program that writes down how it was started. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const { until, begin, screen } = atHand({ call, run, shot }, 'with_realgame');
  const out = {};
  const press = async (words) => { const its = `[...document.querySelectorAll('#ask button')].find((one) => (one.querySelector('b') ?? one).innerText === '${words}')`; await until(its); await run(`${its}.click()`); };
  const asks = async (title) => { await until(`document.querySelector('#ask h2')?.innerText === '${title}'`); return run("return $('ask').innerText"); };
  const told = async () => { await until("$('notice').innerText.startsWith('The game starts')"); return run("const said = $('notice').innerText; $('notice').innerText = ''; return said"); };
  await begin(url);
  await run("$('hand').click()");
  out.hand = await asks('Hand over');
  await press('Play it in the game');
  out.asks = await asks('Play it in the game');
  await shot('with_realgame');
  await press('Back');
  await asks('Hand over');
  await press('Play it in the game');
  await asks('Play it in the game');
  await press('Play it');
  out.first = await told();
  await run("$('file').click()");
  await press('Play it in the game');
  await asks('Play it in the game');
  await screen(true);
  out.phone = await run("return $('ask').scrollWidth <= $('ask').clientWidth");
  await shot('with_realgame_phone');
  await screen(false);
  await press('Choose a character');
  out.second = await told();
  return out;
});
