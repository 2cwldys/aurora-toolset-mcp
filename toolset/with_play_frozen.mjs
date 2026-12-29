// Somebody plays the hall and freezes the world, to build in peace: Ada stops on her round, nothing answers, and they themselves can walk about. Then it goes on. Their agent freezes it, too, and lets enemies attack by
// themselves: a rat that has only waited until now comes and fights. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';
import { Engine } from './engine.mjs';

const [url, command] = process.argv.slice(5);
const agent = new Engine(JSON.parse(command), { env: { AURORA_HAND: '', AURORA_TRIAL: '', AURORA_PREVIEW: 'address' } });

drive(async ({ call, run, shot }) => {
  const { until, begin } = atHand({ call, run, shot }, 'with_play_frozen');
  const pause = (ms) => new Promise((done) => { setTimeout(done, ms); });
  const opens = (name) => run(`document.querySelector('#game [data-opens=${name}]').click()`);
  const key = async (code, long = 0) => {
    const its = { key: code.at(-1).toLowerCase(), code, windowsVirtualKeyCode: code.charCodeAt(3) };
    await call('Input.dispatchKeyEvent', { type: 'keyDown', ...its });
    if (long) await pause(long);
    await call('Input.dispatchKeyEvent', { type: 'keyUp', ...its });
  };
  /** Where all stand who can go anywhere, and which moment of their movement is to be seen */
  const all = () => run(`return window.drawnWorld.models.filter(({ about }) => /Ada|rat/.test(about.name)).map(({ root, now }) => [root.position.x, root.position.z, now?.action.time ?? 0].map((one) => Math.round(one * 100) / 100))`);
  const ice = () => run("const one = document.querySelector('#game .frozen'); return [!one.hidden, document.querySelector('#game .freezes').getAttribute('aria-pressed'), document.querySelector('#game .uses').hidden]");
  const at = () => run("return $('game').dataset.at");
  const told = () => run("return document.querySelector('#game .happened').innerText");
  const does = async (tool, given) => (await agent.call(tool, given)).text;
  const out = {};

  await begin(url);
  await run("import(new URL('view/world.js', document.baseURI)).then(({ World }) => { const { upward } = World.prototype; World.prototype.upward = function (...all) { window.drawnWorld = this; return upward.apply(this, all); }; })");
  await run("$('plays').click()");
  await until("document.querySelector('#game header .gold')");
  await until('window.drawnWorld');
  const [first] = await all();
  for (const till = Date.now() + 60000; String((await all())[0].slice(0, 2)) === String(first.slice(0, 2)) && Date.now() < till; await pause(100)) ; // she is on her way
  await key('KeyF');
  await until("!document.querySelector('#game .frozen').hidden");
  await pause(300);
  out.ice = await ice();
  out.stands = [await all()];
  const began = await at();
  await key('KeyW', 700);
  out.walked = began !== await at();
  await key('KeyE');
  out.answers = await told();
  await pause(1500);
  out.stands.push(await all());
  await shot('with_play_frozen');
  await run("document.querySelector('#game .frozen button').click()");
  await until("document.querySelector('#game .frozen').hidden");
  for (const till = Date.now() + 60000; String((await all())[0].slice(0, 2)) === String(out.stands[1][0].slice(0, 2)) && Date.now() < till; await pause(100)) ;
  out.goes = await all();
  out.thawed = await ice();

  out.said = await does('prefer', { what: 'play', choice: 'frozen' });
  await until("!document.querySelector('#game .frozen').hidden");
  await does('prefer', { what: 'play', choice: 'calm' });
  await until("document.querySelector('#game .frozen').hidden");
  out.calm = await told(); // the rat has seen them all the time, and only waits
  await opens('behind');
  out.asks = await run("return [...document.querySelectorAll('#game .opened label')].map((one) => [one.innerText.trim(), one.querySelector('input').checked])");
  await opens('behind');
  const speaks = () => run("return document.querySelector('#game .speaks p')?.innerText ?? ''");
  await opens('around');
  await run("[...document.querySelectorAll('#game .opened button')].find((one) => one.innerText.includes('Ada')).click()");
  await until("document.querySelector('#game .speaks')");
  out.talk = [await speaks()];
  await key('KeyF');
  await until("!document.querySelector('#game .frozen').hidden");
  out.talk.push(await speaks()); // it waits with the world
  await key('KeyF');
  await until("document.querySelector('#game .frozen').hidden");
  out.talk.push(await speaks());
  await call('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
  await until("!document.querySelector('#game .speaks')");
  await does('prefer', { what: 'play', choice: 'as in the game' });
  await until("document.querySelector('#game .happened').innerText.includes('Gray rat attacks you')");
  await until("document.querySelector('#game .happened').innerText.includes('Gray rat is dead')");
  await shot('with_play_frozen_attacked');
  out.fought = await told();
  await run("$('plays').click()");
  await until("$('plays').textContent === 'Play' && $('game').hidden");
  await pause(400);
  const [still] = await all();
  await pause(400);
  out.over = String(still) !== String((await all())[0]); // all of it moves again after the game
  return out;
}).finally(() => agent.stop());
