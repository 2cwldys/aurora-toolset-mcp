// Somebody presses Delete twice, quicker than the engine writes: only the first of them counts, for what comes next has its number by then. In a real browser without a window, see test_by_hand.py
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, opens, begin } = atHand({ call, run, shot }, 'with_twice');
  const out = {};
  const engine = (tool, given) => run(`return import('./page/small.js').then(({ call }) => call(${JSON.stringify(tool)}, ${JSON.stringify(given)}, { hand: 'made for this' }))`);
  const things = () => run("return [...document.querySelectorAll('#tree [data-key^=\"thing:hall/placeable/\"]')].map((one) => one.innerText.trim())");
  const twice = (on) => worked(() => run(`for (let n = 0; n < 2; n += 1) ${on}.dispatchEvent(new KeyboardEvent('keydown', { key: 'Delete', bubbles: true, cancelable: true }))`));
  const undo = () => run("return $('undo').title");
  await begin(process.argv[5]);
  await run("document.querySelector('#tree [data-key=\"in:hall/placeable\"]').click()");
  await calm();

  await engine('write_conversation', { name: 'twice', lines: [{ text: 'Well?', replies: [{ text: 'One.' }, { text: 'Two.' }, { text: 'Three.' }] }], speaker: 'ADA' }); // the tree shows it after the next step
  out.had = await things();
  await opens('thing:hall/placeable/0');
  await twice("$('view')");
  out.left = [await things(), await undo()];
  await worked(() => run("$('undo').click()"));
  out.back = await things();

  await opens('thing:hall/placeable/0', 'Raw');
  await until("document.querySelector('#right .raws')");
  await opens('area:hall', 'Raw');
  const fold = (path) => `document.querySelector('#right .raws [data-raw="${path}"]')`;
  await until(fold('hall.git/Placeable List'));
  await run(`${fold('hall.git/Placeable List')}.click()`);
  await until(fold('hall.git/Placeable List/0'));
  await worked(() => run(`const button = ${fold('hall.git/Placeable List/0')}.parentElement.querySelector('.away'); button.click(); button.click()`));
  out.raw = [await things(), await undo()];
  await worked(() => run("$('undo').click()"));

  await run("document.querySelector('#tree [data-key=\"talks\"]').click()");
  await until("document.querySelector('#tree [data-key=\"talk:twice.dlg\"]')");
  await run("document.querySelector('#tree [data-key=\"talk:twice.dlg\"]').click()");
  const line = (way) => `document.querySelector('#read .line[data-way="${way}"]')`;
  await until(line('1.1'));
  await calm();
  await run(`${line('1.1')}.click()`);
  await calm();
  await twice("$('read')");
  out.talk = await run("return [...document.querySelectorAll('#read .line')].map((one) => one.innerText.replace(/\\s+/g, ' ').trim())");
  return out;
});
