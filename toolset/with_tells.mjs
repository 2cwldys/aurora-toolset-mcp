// Somebody says to their agents what they would like changed, in the line below the picture: to nobody yet, to Claude, to a local agent and to both, with the keys only, and while they play. Two engines stand for the agents, and
// what each of them reads is told. In a real browser without a window, see test_by_hand.py
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand, withFingers } from './at_hand.mjs';
import { Engine } from './engine.mjs';

const [url, command, data] = process.argv.slice(5);
const agent = (name, env = {}) => new Engine(JSON.parse(command), { name, env: { AURORA_HAND: '', AURORA_TRIAL: '', AURORA_PREVIEW: 'address', ...env } });
const claude = agent('claude-code'), local = agent('local agent', { AURORA_PAGE_SAID: join(data, 'inbox', 'page-7') });

drive(async ({ call, run, shot }) => {
  const its = atHand({ call, run, shot }, 'with_tells'), { until, begin, opens, press, calm, screen } = its, { measured, pages } = withFingers({ call, run, shot }, its, 'with_tells');
  const line = () => run("return $('toldso').textContent");
  /** Waits for a line and reads it in the same moment: "has heard it" stays for nine seconds, and a slow computer needs longer to come back and read it */
  const shown = async (when) => {
    await until(`(window.lineThen = $('toldso').textContent) && ${when}`);
    return run('return window.lineThen');
  };
  const chips = () => run("return [...$('towhom').querySelectorAll('button')].map((one) => one.textContent)");
  const chosen = () => run("return [...$('towhom').querySelectorAll('[aria-pressed=true]')].map((one) => one.textContent)");
  const says = async (words) => { // with the keys: T goes there, and Enter sends it
    await run("document.activeElement.blur()");
    await press('t');
    await until("document.activeElement === $('tell')");
    await call('Input.insertText', { text: words });
    await press('Enter');
    await until("$('tell').value === ''");
  };
  const hears = async (whom) => (await whom.call('guide', { topic: 'start' })).text.split('THE USER SAYS').slice(1).map((one) => `THE USER SAYS${one}`).join('');
  const out = {};

  await begin(url);
  await until("$('toldso').textContent");
  out.nobody = { line: await line(), chips: await chips() };
  await run("$('towhom').querySelector('button').click()");
  await until("$('ask').open");
  out.nobody.asks = await run("return $('ask').innerText");
  await run("[...$('ask').querySelectorAll('button')].find((one) => one.textContent === 'Open the local agent').click()");
  await until("$('notice').textContent.startsWith('The local agent opens')");
  await says('a well in the yard');
  await until("$('toldso').className === 'waits'");
  out.nobody.waits = await line();
  await run("$('toldso').querySelector('button').click()");
  await until("$('toldso').className === 'none' && $('tell').value"); // the line knows it a moment before the words are back
  out.nobody.back = await run("return $('tell').value");
  await run("$('tell').value = ''");

  await claude.call('open_module', { module: join(readFileSync(join(data, 'where.txt'), 'utf8'), 'yard.mod') });
  await until("$('towhom').textContent === 'Claude'");
  const works = await shown("$('toldso').className === 'works'");
  await run("document.querySelector('#tree [data-key=\"in:hall/creature\"]').click()");
  await opens('thing:hall/creature/0');
  out.claude = { line: works, chips: await chips(), chosen: await chosen() };
  await says('give this one a green hat');
  await until("$('toldso').className === 'waits'");
  out.claude.waits = await line();
  await shot('tells_claude');
  out.claude.hears = await hears(claude);
  out.claude.line2 = await shown("$('toldso').className === 'heard'");

  await local.start();
  await until("$('towhom').children.length === 3");
  await hears(claude); // it is at work
  await run("$('towhom').lastElementChild.click()");
  await until("$('toldso').textContent.startsWith('Claude leads')");
  out.both = { chips: await chips(), chosen: await chosen() };
  await says('a hearth in the hall');
  await until("$('toldso').className === 'waits'");
  out.both.waits = await line();
  await shot('tells_both');
  out.both.local = await hears(local);
  out.both.claude = await hears(claude);
  out.both.line = await shown("$('toldso').textContent.startsWith('Claude has heard it and leads')");
  await screen(true); // on a phone the three buttons have a row of their own
  await until('innerWidth === 390');
  await measured('both');
  out.both.phone = pages.both.faults;
  await shot('tells_phone');
  await screen(false);
  await until('innerWidth === 1280');

  await run("$('towhom').firstElementChild.click()");
  await run("$('plays').click()");
  await until("document.querySelector('#game header .gold')?.innerText === '100 gold'");
  const at = () => run("return $('game').dataset.at");
  out.plays = { at: await at() };
  await press('t');
  await until("document.activeElement === $('tell')");
  for (const key of 'wasd') await call('Input.dispatchKeyEvent', { type: 'keyDown', key, code: `Key${key.toUpperCase()}`, text: key });
  for (const key of 'wasd') await call('Input.dispatchKeyEvent', { type: 'keyUp', key, code: `Key${key.toUpperCase()}` });
  await call('Input.insertText', { text: ' here a barrel' });
  await press('Enter');
  await until("$('toldso').className === 'waits'");
  await shot('tells_plays');
  out.plays.hears = await hears(claude);
  out.plays.still = await at();
  await calm();
  await local.stop();
  await until("$('towhom').children.length === 1", 60);
  out.gone = await chips();
  return out;
}).finally(() => Promise.all([claude.stop(), local.stop()]));
