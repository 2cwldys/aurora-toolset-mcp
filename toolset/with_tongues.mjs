// Somebody gives a barrel, a quest and a line of a talk their words in German and Polish. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, worked, opens, begin } = atHand({ call, run, shot }, 'with_tongues');
  const out = {};
  const speak = (name, n = 0) => run(`const one = document.querySelectorAll('#right .tongue select')[${n}]; one.value = '${name}'; one.dispatchEvent(new Event('change'))`);
  const field = (name) => run(`const one = document.querySelector('#right [data-label="${name}"]'); return one && { says: one.value, behind: one.placeholder, called: one.closest('.field').querySelector('label').textContent }`);
  const write = (where, words) => worked(() => run(`const one = document.querySelector('#right ${where}'); one.focus(); one.value = '${words}'; one.dispatchEvent(new Event('change'))`));
  const has = () => run("return [...document.querySelector('#right .tongue select').options].filter((one) => one.textContent.includes('\\u2713')).map((one) => one.value)");
  const undo = () => run("return $('undo').title");
  await begin(process.argv[5]);
  await run("document.querySelector('#tree [data-key=\"in:hall/placeable\"]').click()");
  await opens('thing:hall/placeable/0', 'Basic');
  out.first = { name: await field('Name'), has: await has() };
  await speak('German');
  out.german = await field('Name in German');
  await write('[data-label="Name in German"]', 'Fäßchen');
  out.written = { name: await field('Name in German'), has: await has(), undo: await undo() };
  await speak('Polish');
  await write('[data-label="Name in Polish"]', 'Żółta beczka');
  await shot('with_tongues');
  out.room = await run("const dots = [...document.querySelectorAll('#right .field.colored .colors button')].map((one) => one.getBoundingClientRect()); return { round: dots.every(({ width, height }) => width === height), inside: Math.max(...dots.map(({ right }) => right)) <= document.querySelector('#right .fields').getBoundingClientRect().right }");
  out.polish = { name: await field('Name in Polish'), has: await has() };

  await run("document.querySelector('#tree [data-key=\"quests\"]').click()");
  await opens('quest:RATS', 'Entries'); // the language stays while one goes from one thing to the next
  out.entry = await run("const one = document.querySelector('#right .entry textarea'); return { says: one.value, behind: one.placeholder, its: document.querySelector('#right .tongue select').value }");
  await write('.entry textarea', 'Zabij szczury.');
  out.quest = { says: await run("return document.querySelector('#right .entry textarea').value"), undo: await undo(), main: await run("return document.querySelector('#right .entry textarea').placeholder") };

  await opens('thing:hall/placeable/0', 'Basic');
  await speak('English');
  out.last = { name: await field('Name'), has: await has() };
  await worked(() => run("$('undo').click()"));
  await opens('quest:RATS', 'Entries');
  out.back = await has();
  return out;
});
