// The engine of the window dies while a line of a conversation is being written, read again, or its settings are fetched. Nothing stays at work, and the next line is written as if nothing had been.
// In a real browser without a window, see test_by_hand.py
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const [folder, url] = [process.argv[3], process.argv[5]];

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, begin } = atHand({ call, run, shot }, 'with_dying');
  const engine = () => Number(readFileSync(join(folder, 'data', 'engine.txt'), 'utf-8'));
  const lines = () => run("return [...document.querySelectorAll('#read .line')].map((one) => one.innerText.replace(/\\s+/g, ' ').trim())");
  const out = { after: [] };
  await begin(url);
  await run("document.querySelector('#tree [data-key=\"talks\"] .add').click()");
  await until("$('ask').open && document.querySelector('#ask [name=text]')");
  await run("document.querySelector('#ask [name=name]').value = 'The bed'; document.querySelector('#ask [name=text]').value = 'Welcome! A bed?'");
  await worked(() => run("document.querySelector('#ask .first').click()"));
  await until("document.documentElement.dataset.shown === 'talk:the_bed.dlg'");
  await calm();
  // the page asks for this, and holds the question back until the engine is gone, or is about to go
  await run("const real = window.fetch; window.fetch = async (what, ...more) => { if (window.stop && String(what).includes(window.stop)) { window.stop = ''; await new Promise((go) => { window.go = go; }); } return real(what, ...more); }");
  for (const [place, first] of [['call', false], ['choices/lines', true], ['settings/', true]]) {
    await run("document.querySelector('#read [data-way=\"1\"]').click()");
    await calm();
    await run("[...document.querySelectorAll('#read button, #right button')].find((one) => one.innerText === 'Add an answer').click()");
    await until("document.activeElement?.closest('.line.new')");
    await call('Input.insertText', { text: `Said at ${place}` });
    await run(`window.go = null; window.stop = '${place}'; document.activeElement.closest('form').requestSubmit()`);
    await until('window.go');
    const was = engine();
    if (first) process.kill(was);
    await until(first ? "$('notice').innerText.startsWith('The engine has ended')" : 'true');
    await run("window.go(); $('notice').innerText = ''");
    if (!first) process.kill(was);
    await calm();
    await run("return import('./page/small.js').then(({ read }) => read('module')).then(() => true)"); // the next engine is there, with the same module
    while (engine() === was) await sleep(100);
    await run("document.querySelector('#tree [data-key=\"talk:the_bed.dlg\"]').click()");
    await calm();
    out.after.push([place, await lines()]);
  }
  await shot('with_dying');
  return out;
});
