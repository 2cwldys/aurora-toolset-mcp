// Somebody plays with their ears: "Sound" begins the place around them, Ada greets, her coins ring, and through the gate they hear the cellar at once. In the next game all of it is heard from the beginning.
// In a real browser without a window, and muted. See test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, begin, mouse } = atHand({ call, run, shot }, 'with_play_ears');
  const game = (what) => `document.querySelector('#game ${what}')`;
  const line = () => run("return document.querySelector('.earshot').hidden ? '' : document.querySelector('.earshot').textContent");
  const says = (words) => until(`!document.querySelector('.earshot').hidden && document.querySelector('.earshot').textContent.includes(${JSON.stringify(words)})`);
  const state = async () => ({ line: await line(), sound: await run(`return ${game('.sound')}?.getAttribute('aria-pressed')`), bar: await run("return $('hears').getAttribute('aria-pressed')"), air: await run('return window.air?.state') });
  const click = async (what) => { // a browser plays nothing before somebody has really clicked
    const at = await run(`const { x, y, width, height } = ${what}.getBoundingClientRect(); return [x + width / 2, y + height / 2]`);
    for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await mouse(type, at);
  };
  const goes = async (words) => {
    await run(`${game('[data-opens=around]')}.click()`);
    await run(`[...document.querySelectorAll('#game .opened button')].find((one) => one.innerText.includes('${words}')).click()`);
  };
  const heard = (long) => until(`window.starts.includes(${long})`);
  const out = {};

  await begin(process.argv[5]);
  await run(`window.starts = [];
    const { createAnalyser } = AudioContext.prototype, { start } = AudioBufferSourceNode.prototype;
    AudioContext.prototype.createAnalyser = function () { window.air = this; return createAnalyser.call(this); };
    AudioBufferSourceNode.prototype.start = function (...more) { window.starts.push(Math.round(this.buffer.duration * 100) / 100); return start.apply(this, more); };`);
  await run("const real = window.fetch; window.dropped = 0; window.fetch = (path, ...more) => { if (!window.dropped && String(path).startsWith('read/look/player')) { window.dropped += 1; return Promise.reject(new TypeError('Failed to fetch')); } return real(path, ...more); }"); // a line that breaks once
  await run(`const real = window.fetch; Object.assign(window, { lose: 0, deaf: 0 });
    window.fetch = (path, ...more) => {
      const asks = decodeURIComponent(String(path));
      if (window.lose && asks.startsWith('read/choices/play ')) { window.lose -= 1; return Promise.resolve(new Response('{"lost":0}')); }
      if (window.deaf && asks.startsWith('read/heard/area:')) { window.deaf -= 1; return Promise.reject(new TypeError('Failed to fetch')); }
      return real(path, ...more);
    };`); // an engine that was started anew, and sounds that can't be read
  await click("$('plays')");
  await until(`${game('header .gold')}?.innerText === '100 gold'`);
  out.dropped = await run('return [window.dropped, $("notice").textContent]');
  out.quiet = { ...await state(), starts: await run('return window.starts.length') };
  await click(game('.sound'));
  await says('A tune');
  out.on = await state();
  await goes('Ada');
  await until(game('.speaks'));
  await heard(0.37);
  await shot('with_play_ears');
  const said = () => run("return [...document.querySelectorAll('#game .happened li')].map((one) => one.innerText)");
  for (let n = 0; n < 3; n += 1) await call('Input.dispatchKeyEvent', { type: 'keyDown', code: 'KeyE', key: 'e', windowsVirtualKeyCode: 69, autoRepeat: true });
  await call('Input.dispatchKeyEvent', { type: 'keyUp', code: 'KeyE', key: 'e', windowsVirtualKeyCode: 69 });
  out.held = await run(`return [${game('header .gold')}.innerText, document.querySelectorAll('#game .answers button').length]`);
  await run(`window.starts.length = 0; ${game('.sound')}.focus()`);
  await run(`${game('.answers button')}.click()`);
  await until(`${game('header .gold')}.innerText === '40 gold'`);
  await heard(0.23);
  out.paid = await run('return window.starts.filter((long) => long < 1)');
  out.focus = await run('return document.activeElement.innerText');
  const before = await said();
  await run('window.starts.length = 0; window.lose = 1');
  await run("[...document.querySelectorAll('#game .answers button')].at(-1).click()");
  await until(`!${game('.speaks')} && !window.lose`);
  out.lost = { gold: await run(`return ${game('header .gold')}.innerText`), twice: (await said()).filter((line, n, all) => before.includes(line) && all.indexOf(line) !== n), starts: await run('return window.starts.filter((long) => long < 1)') };
  for (const one of ['talks', 'talk:talk.dlg']) await run(`document.querySelector('#tree [data-key="${one}"]').click()`); // they look something up
  await until("$('game').classList.contains('away') && document.querySelector('.earshot').hidden");
  await run(`[...document.querySelectorAll('#game .elsewhere button')].at(-1).click()`);
  await says('A tune');
  out.back = await state();
  await goes('Gate');
  await until(`${game('header b')}.innerText === 'Cellar'`);
  await says('Wind');
  out.below = await state();
  await click("$('plays')"); // Stop
  await until("$('game').hidden");
  out.stopped = await state();
  await click("$('plays')");
  await until(`!$('game').hidden && ${game('header .gold')}?.innerText === '100 gold'`);
  await until(`${game('.sound')}.getAttribute('aria-pressed') === 'true'`);
  out.again = await state();
  await click("$('plays')"); // Stop, and the next time its sounds can't be read
  await until("$('game').hidden");
  await run('window.deaf = 2');
  await click("$('plays')");
  await until(`!$('game').hidden && ${game('header .gold')}?.innerText === '100 gold'`);
  out.deaf = { ...await state(), title: await run(`return ${game('header b')}.innerText`), left: await run('return window.deaf') };
  await click(game('.sound'));
  await says('Wind');
  await click("$('hears')");
  out.off = await state();
  return out;
});
