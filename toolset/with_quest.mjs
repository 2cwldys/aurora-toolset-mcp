// Somebody has a whole quest made from a few questions: from the journal, where they can also write the first entry themselves, and from Ada, who stands there and asks for it. In a real browser without a window,
// see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, begin } = atHand({ call, run, shot }, 'with_quest');
  const out = { asks: {} };
  await begin(process.argv[5]);
  await run("window.sent = []; const own = window.fetch; window.fetch = (to, more) => { if (to === 'call') window.sent.push(JSON.parse(more.body)); return own(to, more); }");
  const fill = (given) => run(`const form = document.querySelector('#ask form'); for (const [name, value] of Object.entries(${JSON.stringify(given)})) { const box = [...form.elements].find((one) => one.name === name && !one.matches(':disabled')); box.value = value; for (const kind of ['input', 'change']) box.dispatchEvent(new Event(kind, { bubbles: true })); }`);
  const seen = () => run("return [...document.querySelectorAll('#ask form [name]')].filter((one) => one.checkVisibility()).map((one) => one.name)");
  const send = () => run("document.querySelector('#ask .answers .first').click()");
  const quests = () => run("return import('./page/small.js').then(({ read }) => read('module')).then(({ quests }) => quests.map(([code, title]) => [code, title]))");
  const at = () => run("return [document.querySelector('#right h2')?.innerText ?? '', $('undo').disabled ? '' : $('undo').title, $('notice').classList.contains('bad') ? $('notice').innerText : '']");
  out.before = await quests();

  // from the journal: what is asked changes with what players shall do
  await run("document.querySelector('#tree [data-key=quests] .add').click()");
  await until("$('ask').open && document.querySelector('#ask form')");
  out.asks[''] = await seen();
  for (const goal of await run("return [...document.querySelector('#ask [name=goal]').options].map(({ value }) => value).filter(Boolean)")) {
    await fill({ goal });
    out.asks[goal] = await seen();
  }
  await fill({ goal: 'fetch', what: 'a silver ring', gold: '200' });
  await send();
  out.unnamed = await run("return $('ask').open"); // nobody was named who asks for it
  out.known = await run("return [...document.querySelectorAll('#quest_who option')].map(({ value }) => value)");
  await fill({ who: 'Zoltan' });
  await send();
  out.nobody = [await run("return $('ask').open"), await run("return document.querySelector('#ask [name=who]').validationMessage")];
  await fill({ who: 'Ada' });
  await run("document.querySelector('#ask .further').open = true");
  await fill({ name: 'The lost ring', begins: 'Have you seen my ring? It is gone, "stolen" I think.', level: '500' });
  await run("document.querySelector('#ask .further').open = false");
  await send();
  out.folded = await run("return [$('ask').open, document.querySelector('#ask .further').open]"); // what is wrong stands where nobody would see it
  await fill({ level: '3' });
  await calm();
  await shot('with_quest_form');
  await worked(send);
  await until("document.querySelector('#right h2')?.innerText === 'The lost ring'");
  out.made = [await at(), await quests()];
  out.told = await run("return $('notice').innerText");
  await calm();
  await shot('with_quest_made');

  // from whoever stands there: another one, which begins after the first
  const row = (key) => `document.querySelector('#tree [data-key="${key}"]')`;
  for (const [key, next] of [['area:hall', 'in:hall/creature'], ['in:hall/creature', 'thing:hall/creature/0']]) if (!await run(`return Boolean(${row(next)})`)) { await run(`${row(key)}.click()`); await until(row(next)); }
  await run(`${row('thing:hall/creature/0')}.click()`);
  await until("[...document.querySelectorAll('#right .acts button')].some((one) => one.innerText === 'Give a quest')");
  await run("[...document.querySelectorAll('#right .acts button')].find((one) => one.innerText === 'Give a quest').click()");
  await until("$('ask').open && document.querySelector('#ask form')");
  out.hers = [await run("return $('ask').querySelector('h2').innerText"), await run("return document.querySelector('#ask [name=who]').value"), await run("return document.querySelector('#ask [name=goal]').value")];
  await fill({ goal: 'kill', what: 'rats', many: '2', after: 'The lost ring' });
  await worked(send);
  out.second = [await at(), await quests()];
  out.sent = await run("return window.sent.map(({ tool, given }) => [tool, given])");
  for (let n = 0; n < 12 && !await run("return $('undo').disabled"); n += 1) await worked(() => run("$('undo').click()"));
  out.undone = await quests();
  return out;
});
