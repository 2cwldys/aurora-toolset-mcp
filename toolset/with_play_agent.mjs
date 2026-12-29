// Somebody plays the hall and has paid for a bed, and their agent goes on building meanwhile: it gives Ada other words and puts somebody beside her. Both are there without a click, and nothing that was done is lost.
// Then the agent plays the same module itself. In a real browser without a window, see test_by_hand.py
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';
import { Engine } from './engine.mjs';

const [url, command, where] = process.argv.slice(5);
const agent = new Engine(JSON.parse(command), { env: { AURORA_HAND: '', AURORA_TRIAL: '', AURORA_PREVIEW: 'address' } });

drive(async ({ call, run, shot }) => {
  const { until, begin } = atHand({ call, run, shot }, 'with_play_agent');
  const does = async (tool, given) => (await agent.call(tool, given)).text;
  const now = () => run("return { gold: document.querySelector('#game .gold').innerText, at: $('game').dataset.at, talk: document.querySelector('#game .speaks > p')?.innerText }");
  const around = async () => {
    await run("document.querySelector('#game [data-opens=around]').click()");
    const all = await run("return [...document.querySelectorAll('#game .opened button')].map((one) => one.firstChild.textContent)");
    await run("document.querySelector('#game [data-opens=around]').click()");
    return all.sort();
  };
  const goes = async (words) => {
    await run("document.querySelector('#game [data-opens=around]').click()");
    await run(`[...document.querySelectorAll('#game .opened button')].find((one) => one.innerText.includes('${words}')).click()`);
  };
  const out = {};

  await begin(url);
  await run("$('plays').click()");
  await until("document.querySelector('#game header .gold')?.innerText === '100 gold'");
  await goes('Ada');
  await until("document.querySelector('#game .speaks')");
  await run("document.querySelector('#game .answers button').click()");
  await until("document.querySelector('#game .gold').innerText === '40 gold'");
  await run("[...document.querySelectorAll('#game .answers button')].at(-1).click()");
  await until("!document.querySelector('#game .speaks')");
  out.before = { ...await now(), around: await around() };

  await run("window.flew = 0; new MutationObserver(() => { window.flew += 'flies' in document.documentElement.dataset; }).observe(document.documentElement, { attributeFilter: ['data-flies'] })");
  await does('open_module', { module: join(readFileSync(where, 'utf8'), 'yard.mod') });
  out.said = await does('set_properties', { what: 'conversation > talk > 1', values: { Text: 'The beds are all taken.' } });
  out.placed = await does('place', { area: 'Hall', things: [{ kind: 'creature', what: 'ada', x: 23, y: 22 }] });
  await until("[...document.querySelectorAll('#tree .row')].some((one) => one.dataset.key === 'in:hall/creature' && /2/.test(one.innerText))");
  await until("!$('work').classList.contains('busy')");
  await run("document.querySelector('#game [data-opens=around]').click()"); // the ground is read once more before somebody can be talked to
  await until("[...document.querySelectorAll('#game .opened button')].filter((one) => one.innerText.includes('Ada')).length === 2");
  await run("document.querySelector('#game [data-opens=around]').click()");
  out.flew = await run('return window.flew');
  out.after = { ...await now(), around: await around() };
  await goes('Ada');
  await until("document.querySelector('#game .speaks')");
  out.talk = await now();
  await shot('with_play_agent');
  out.played = await does('inspect_module', { name: 'play: talk to Ada' });
  out.still = await now();
  return out;
}).finally(() => agent.stop());
