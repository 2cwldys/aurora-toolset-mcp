// A script in an editor of the person's own: it lies as a file, what is saved there comes back and is compiled, what changes in the window goes there, and one press ends it. The editor is played by this
// script, for no program is started in a test. In a real browser without a window, see test_by_hand.py
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { drive } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from './at_hand.mjs';

const [folder, url] = [process.argv[3], process.argv[5]];

drive(async ({ call, run, shot }) => {
  const { until, calm, worked, begin } = atHand({ call, run, shot }, 'with_other_editor');
  const out = {}, root = join(folder, 'data', 'outside'), box = "document.querySelector('#read .code textarea')";
  const other = "[...document.querySelectorAll('#read .acts button')].find((one) => one.innerText === 'Other editor')";
  const told = () => run("return $('notice').classList.contains('on') ? $('notice').innerText : ''");
  const choose = async (name) => { await run(`document.querySelector('#tree [data-key="script:${name}.nss"]').click()`); await until(`document.documentElement.dataset.shown === 'script:${name}.nss' && ${box}`); await calm(); };
  await begin(url);
  await run("document.querySelector('#tree [data-key=scripts]').click()");
  await choose('greet');
  await run(`${other}.click()`);
  await until(`${other}.getAttribute('aria-pressed') === 'true'`);
  await until("$('notice').innerText.includes('opens in your other editor')");
  const file = join(root, readdirSync(root)[0], 'greet.nss');
  out.lent = { same: readFileSync(file, 'utf8').replaceAll('\r\n', '\n').trimEnd() === await run(`return ${box}.value.trimEnd()`), told: await told() };
  await shot('with_other_editor_open');

  const save = (code) => worked(() => writeFileSync(file, code));
  await save('void main()\r\n{\r\n    SpeakString("From my own editor");\r\n}\r\n');
  await until(`${box}.value.includes('From my own editor')`);
  out.saved = { told: await told(), undo: await run("return $('undo').title") };
  await save('void main()\n{\n    SpeakString("Half a line"\n}\n');
  await until("document.querySelector('#read .faults:not([hidden])')");
  out.broken = await run("return [...document.querySelectorAll('#read .faults > *')].map((one) => one.innerText)");
  await run("document.querySelector('#tree [data-key=\"area:hall\"]').click()"); // it comes back as well while something else is looked at
  await until("document.documentElement.dataset.shown === 'area:hall'");
  await calm();
  await save('void main()\n{\n    SpeakString("Mended");\n}\n');
  await until("$('notice').innerText.includes('greet')");
  out.away = await told();

  await choose('greet');
  await run(`const box = ${box}; box.focus(); box.value = box.value.replace('Mended', 'Typed here'); box.dispatchEvent(new Event('input'))`);
  await worked(() => run("[...document.querySelectorAll('#read .acts button')].find((one) => one.innerText === 'Save and compile').click()"));
  for (let n = 0; n < 200 && !readFileSync(file, 'utf8').includes('Typed here'); n += 1) await new Promise((done) => setTimeout(done, 50));
  out.follows = readFileSync(file, 'utf8').includes('Typed here');
  await worked(() => run("$('undo').click()"));
  for (let n = 0; n < 200 && !readFileSync(file, 'utf8').includes('Mended'); n += 1) await new Promise((done) => setTimeout(done, 50));
  out.undone = readFileSync(file, 'utf8').includes('Mended');
  await run(`${other}.click()`);
  await until(`${other}.getAttribute('aria-pressed') === 'false'`);
  for (let n = 0; n < 100 && existsSync(file); n += 1) await new Promise((done) => setTimeout(done, 50));
  out.ended = !existsSync(file);
  return out;
});
