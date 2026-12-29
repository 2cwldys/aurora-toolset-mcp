// A word that looks misspelled is said below its field, with the right one as a button, and the check lists all of them in the module. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const url = process.argv[5];

drive(async ({ call, run, shot }) => {
  const { until, calm, begin, opens, worked } = atHand({ call, run, shot }, 'with_spelling');
  const slips = () => run("return [...document.querySelectorAll('.fields .slips')].map((one) => [one.closest('.field').querySelector('[data-label]').dataset.label, one.textContent])");
  const value = (label) => run(`return document.querySelector('.fields [data-label="${label}"]').value`);
  const listed = () => run("return [...document.querySelectorAll('#faults section')].filter((one) => one.querySelector('h3').textContent.startsWith('Spelling')).flatMap((one) => [...one.children].map((row) => row.innerText.replace(/\\s+/g, ' ').trim()))");
  const looked = async (act) => {
    const before = await run("return document.documentElement.dataset.checked ?? ''");
    await act();
    await until(`document.documentElement.dataset.checked > '${before}'`);
  };
  const out = {};

  await begin(url);
  await run("document.querySelector('[data-key=\"in:hall/creature\"]').click()");
  await opens('thing:hall/creature/0');
  const tab = await run("return [...document.querySelectorAll('.tabs button')].map((one) => one.textContent)");
  for (const name of tab) { // the description stands where the original toolset has it
    await run(`[...document.querySelectorAll('.tabs button')].find((one) => one.textContent === '${name}').click()`);
    if (await run("return Boolean(document.querySelector('.fields [data-label=Description]'))")) break;
  }
  await until("document.querySelectorAll('.fields .slips').length === 2");
  out.below = await slips();
  await calm();
  await shot('with_spelling_field');
  await worked(() => run("document.querySelector('.fields .slips button').click()"));
  await until("document.querySelectorAll('.fields .slips').length === 1");
  out.righted = { text: await value('Description'), below: await slips(), undo: await run("return $('undo').title") };
  await run("document.querySelector('.fields .slips button:last-child').click()"); // it is right as it is
  await until("!document.querySelector('.fields .slips')");
  out.kept = await value('Description');

  await looked(() => run("$('check').click()"));
  out.found = await listed();
  await shot('with_spelling_check');
  await looked(() => worked(() => run("[...document.querySelectorAll('#faults .mends')].find((one) => one.textContent === 'Put it right').click()")));
  out.after = await listed();
  out.undo = await run("return $('undo').title");
  await looked(() => run("[...document.querySelectorAll('#faults .mends')].find((one) => one.textContent === 'It is right').click()"));
  out.none = await listed();
  return out;
});
