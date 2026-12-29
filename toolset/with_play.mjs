// Somebody plays the hall while it is being built: they walk to Ada with the keys, buy a bed, and Ada gets another name meanwhile. A click leads them to the chest, and through the gate to the other door. "Stop" puts
// all of it back. In a real browser without a window, see test_by_hand.py
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const { until, calm, begin, press, opens, worked } = atHand({ call, run, shot }, 'with_play');
  const game = (what) => `document.querySelector('#game ${what}')`;
  const shows = () => run("return [...document.querySelectorAll('#game > *')].filter((one) => one.checkVisibility()).flatMap((one) => one.innerText.split('\\n')).map((one) => one.trim()).filter(Boolean)");
  const key = (type, code, letter) => call('Input.dispatchKeyEvent', { type, code, key: letter, windowsVirtualKeyCode: letter.toUpperCase().charCodeAt(0) });
  const taps = async (code, letter) => { await key('keyDown', code, letter); await key('keyUp', code, letter); };
  const at = () => run("return $('game').dataset.at.split(' ').map(Number)");
  const camera = () => run("return [$('plays').innerText, $('game').hidden, 'plays' in document.documentElement.dataset, $('undo').disabled]");
  const uses = (words) => until(`${game('.uses')} && !${game('.uses')}.hidden && ${game('.uses')}.innerText.includes('${words}')`);
  const opened = async (which) => { await run(`${game(`[data-opens=${which}]`)}.click()`); const all = await run(`return ${game('.opened')}.innerText.split('\\n').filter(Boolean)`); await run(`${game(`[data-opens=${which}]`)}.click()`); return all; };
  const out = {};

  await begin(url);
  out.before = await camera();
  await run("$('plays').click()");
  await until(`${game('header .gold')} && ${game('header .gold')}.innerText === '100 gold'`);
  out.begins = { shows: await shows(), at: await at(), is: await camera() };
  await run("$('view').focus()");
  await key('keyDown', 'KeyW', 'w');
  await uses('Ada');
  await key('keyUp', 'KeyW', 'w');
  out.near = await at();
  await taps('KeyE', 'e');
  await until(game('.speaks'));
  out.talk = await shows();
  await shot('with_play_talk');
  await taps('Digit1', '1');
  await until(`${game('header .gold')}.innerText === '40 gold' && [...document.querySelectorAll('#game .happened li')].some((one) => one.innerText.includes('Fresh sheets'))`);
  out.paid = await shows();
  await taps('Digit1', '1');
  await until(`!${game('.speaks')}`);

  // meanwhile somebody works on her
  await run("document.querySelector('#tree [data-key=\"in:hall/creature\"]').click()");
  await opens('thing:hall/creature/0');
  await until("document.querySelector('.fields [data-label=\"First Name\"]')?.value === 'Ada'");
  await worked(() => run("const one = document.querySelector('.fields [data-label=\"First Name\"]'); one.value = 'Berta'; one.dispatchEvent(new Event('change', { bubbles: true }))"));
  await uses('Berta');
  out.changed = { shows: await shows(), at: await at() };
  await run("$('view').focus()");

  // a click on the ground leads there, and one on a row of "Around" to the chest
  const [x, y] = await run("const { left, top, width, height } = $('view').getBoundingClientRect(); return [left + width * 0.3, top + height * 0.62].map(Math.round)"), stood = await at();
  for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await call('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' ? 'none' : 'left', clickCount: 1 });
  await until(`$('game').dataset.at !== '${stood.map((one) => one.toFixed(1)).join(' ')}'`);
  await sleep(400);
  out.clicked = Math.hypot(...(await at()).map((one, n) => one - stood[n]));
  const goes = async (words) => {
    await run(`${game('[data-opens=around]')}.click()`);
    out.around ??= await run(`return ${game('.opened')}.innerText.split('\\n').filter(Boolean)`);
    const met = await run(`const all = [...document.querySelectorAll('#game .opened button')], one = all.find((one) => one.innerText.includes('${words}')); one?.click(); return one ? '' : all.map((one) => one.innerText).join(' | ')`);
    if (met) throw new Error(`no row with ${words}, only: ${met}`);
  };
  await goes('Chest');
  await until(game('.holds'));
  out.chest = { shows: await shows(), at: await at() };
  await shot('with_play_chest');
  // whoever is quick closes it and opens it again, before the next picture is drawn
  await run(`
    new MutationObserver((_, watch) => {
      if (document.querySelector('#game .holds')) return;
      watch.disconnect();
      window.quick = true;
      document.body.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyE', key: 'e', bubbles: true, cancelable: true }));
    }).observe($('game'), { childList: true });
    [...document.querySelectorAll('#game .holds button')].find((one) => one.innerText === 'Close').click();`);
  await until(`window.quick && ${game('.holds')}`);
  await press('Escape');
  await until(`!${game('.holds')}`);
  await taps('KeyE', 'e');
  await until(game('.holds'));
  await taps('Digit1', '1');
  await until(`${game('[data-opens=bag]')}.innerText === 'Bag (1)'`);
  await press('Escape');
  await until(`!${game('.holds')}`);
  out.bag = await opened('bag');
  out.journal = await opened('journal');
  out.behind = await opened('behind');

  // through the gate
  await goes('Gate');
  await until("$('game').dataset.at.startsWith('44.')");
  await sleep(300);
  out.through = { at: await at(), says: (await shows()).filter((one) => /Gate|open/i.test(one)) };
  await shot('with_play_door');

  await run("$('plays').click()");
  await until("$('plays').innerText === 'Play'");
  await calm();
  out.after = await camera();
  out.steps = await run("return $('undo').title");
  return out;
});
