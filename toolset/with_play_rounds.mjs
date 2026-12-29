// Somebody plays the hall while Ada walks her rounds in it: she goes from station to station, stands still for whoever talks to her where she is by then, and goes on afterwards. At night she has another post. When the game is over she stands where
// she was put. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, begin } = atHand({ call, run, shot }, 'with_play_rounds');
  /** How many meters it is to her, as the list says it */
  const far = () => run(`
    const open = document.querySelector('#game .opened');
    if (!open) document.querySelector('#game [data-opens=around]').click();
    const row = [...document.querySelectorAll('#game .opened li')].find((one) => one.innerText.includes('Ada'));
    const said = Number(/(\\d+) m/.exec(row?.innerText)?.[1] ?? 0);
    document.querySelector('#game [data-opens=around]').click();
    return said;`);
  const at = () => run("return $('game').dataset.at.split(' ').map(Number)");
  const pause = (ms) => new Promise((done) => { setTimeout(done, ms); });
  const out = { far: [] };

  await begin(process.argv[5]);
  await run("$('plays').click()");
  await until("document.querySelector('#game header .gold')");
  out.began = await at();
  const till = Date.now() + 60000;
  do { out.far.push(await far()); await pause(300); } while (out.far.at(-1) < 12 && Date.now() < till);
  await shot('with_play_rounds');
  await run("document.querySelector('#game [data-opens=around]').click()");
  await run("[...document.querySelectorAll('#game .opened button')].find((one) => one.innerText.includes('Ada')).click()");
  await until("document.querySelector('#game .speaks')");
  out.met = await at();
  await shot('with_play_rounds_talk');
  const near = await far();
  await pause(2500);
  out.stands = [near, await far()];
  await run("[...document.querySelectorAll('#game .answers button')].at(-1).click()");
  await until("!document.querySelector('#game .speaks')");
  const again = Date.now() + 60000;
  do { await pause(300); out.goes = await far(); } while (out.goes < 5 && Date.now() < again);
  await run("[...document.querySelectorAll('button')].find((one) => one.textContent.trim() === 'Night').click()");
  const dark = Date.now() + 60000, last = [];
  do { await pause(700); last.push(await far()); } while ((last.length < 4 || new Set(last.slice(-4)).size > 1 || last.at(-1) < 14) && Date.now() < dark);
  out.night = last.slice(-4);
  await run("$('plays').click()");
  await until("$('plays').textContent === 'Play' && $('game').hidden");
  return out;
});
