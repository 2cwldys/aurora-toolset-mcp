// Somebody plays the hall and takes Ada along: she walks behind them to the far chest, comes through the gate into the cellar with them, and stays there when she is sent away. In a real browser without a window, see
// test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, begin } = atHand({ call, run, shot }, 'with_play_comrades');
  /** How many meters it is to somebody or something, as the list says it. 0: it isn't there */
  const far = (name) => run(`
    if (!document.querySelector('#game .opened')) document.querySelector('#game [data-opens=around]').click();
    const row = [...document.querySelectorAll('#game .opened li')].find((one) => one.innerText.includes('${name}'));
    const said = Number(/(\\d+) m/.exec(row?.innerText)?.[1] ?? 0);
    document.querySelector('#game [data-opens=around]').click();
    return said;`);
  const uses = (name) => run(`
    document.querySelector('#game [data-opens=around]').click();
    [...document.querySelectorAll('#game .opened button')].find((one) => one.innerText.includes('${name}')).click();`);
  const at = () => run("return $('game').dataset.at.split(' ').map(Number)");
  const place = () => run("return document.querySelector('#game header b').textContent");
  const says = (words) => until(`document.querySelector('#game .happened')?.innerText.includes('${words}')`);
  const pause = (ms) => new Promise((done) => { setTimeout(done, ms); });
  const out = { behind: [] };

  await begin(process.argv[5]);
  await run("$('plays').click()");
  await until("document.querySelector('#game header .gold')");
  const hall = await place();
  await uses('Ada');
  await says('comes along with you');
  out.joins = true;
  const from = await at();
  await uses('Far chest');
  await pause(1200); // she needs a moment to come after them
  let last = await at(), now = last;
  do { last = now; out.behind.push(await far('Ada')); if (out.behind.length === 2) await shot('with_play_comrades'); await pause(300); now = await at(); } while (String(now) !== String(last) || out.behind.length < 4);
  out.walked = Math.hypot(now[0] - from[0], now[1] - from[1]);
  const stops = Date.now() + 20000;
  do { await pause(200); out.stops = await far('Ada'); } while (out.stops > 3 && Date.now() < stops); // she comes to them once they stand
  await until("document.querySelector('#game .holds')");
  await run("[...document.querySelectorAll('#game .holds button')].at(-1).click()");
  await until("!document.querySelector('#game .holds')");
  await uses('Gate');
  await until("document.querySelector('#game header b').textContent === 'The cellar'");
  const till = Date.now() + 60000;
  do { await pause(200); out.there = [await place(), await far('Ada')]; } while (!out.there[1] && Date.now() < till); // her picture comes a moment later
  await shot('with_play_comrades_there');
  await uses('Ada');
  await says('stays here');
  await run("dispatchEvent(new Event('blur'))");
  const code = { type: 'keyDown', key: 's', code: 'KeyS', windowsVirtualKeyCode: 83 };
  await call('Input.dispatchKeyEvent', code);
  const walks = Date.now() + 30000;
  do { await pause(200); out.left = [await place(), await far('Ada')]; } while (out.left[1] < 4 && Date.now() < walks);
  await call('Input.dispatchKeyEvent', { ...code, type: 'keyUp' });
  await uses('Way back');
  await until(`document.querySelector('#game header b').textContent === ${JSON.stringify(hall)}`);
  await pause(500);
  out.home = [await place(), await far('Ada')];
  await run("$('plays').click()");
  await until("$('plays').textContent === 'Play' && $('game').hidden");
  return out;
});
